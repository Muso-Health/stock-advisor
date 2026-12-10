"""Guards on the deploy scripts. They are only ever run as dry runs here, with gcloud and curl
replaced by stubs that fail the test if called: no cloud command can run from a test."""

import os
import re
import subprocess
from pathlib import Path

import pytest

from stock_advisor.config.settings import Settings

ROOT = Path(__file__).resolve().parents[2]
PROMOTE = ROOT / "scripts/deploy/promote.sh"
SMOKE = ROOT / "scripts/deploy/smoke.sh"
CONFIG = ROOT / "scripts/deploy/config"
SCRIPTS = [PROMOTE, SMOKE]
SECRET = "stock-advisor-trial-credential"


def text() -> str:
    return PROMOTE.read_text()


def smoke_text() -> str:
    return SMOKE.read_text()


def config_values(environment: str) -> dict[str, str]:
    lines = (CONFIG / f"{environment}.env").read_text().splitlines()
    pairs = (line.split("=", 1) for line in lines if line and not line.startswith("#"))
    return {key: value for key, value in pairs}


def env_var(field: str) -> str:
    assert field in Settings.model_fields
    return field.upper()


@pytest.fixture
def stubbed_path(tmp_path: Path) -> tuple[dict[str, str], Path]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    calls = tmp_path / "calls"
    for tool in ("gcloud", "curl", "docker"):
        stub = bin_dir / tool
        stub.write_text(f'#!/bin/sh\necho "{tool} $*" >> "{calls}"\nexit 97\n')
        stub.chmod(0o755)
    env = {
        key: value for key, value in os.environ.items() if key not in {"DRY_RUN", "CONFIRM_PROD"}
    }
    env["PATH"] = f"{bin_dir}:/usr/bin:/bin"
    return env, calls


def run(
    script: Path, args: list[str], env: dict[str, str], **extra: str
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(script), *args],
        env={**env, **extra},
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
def test_the_script_is_executable_and_parses(script: Path) -> None:
    assert os.access(script, os.X_OK)
    subprocess.run(["bash", "-n", str(script)], check=True)
    assert "set -euo pipefail" in script.read_text()


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
@pytest.mark.parametrize("args", [[], ["staging"], ["production"]])
def test_an_unknown_environment_is_refused_with_usage(
    script: Path, args: list[str], stubbed_path: tuple[dict[str, str], Path]
) -> None:
    env, calls = stubbed_path

    result = run(script, args, env, DRY_RUN="1")

    assert result.returncode == 2
    assert "usage" in result.stderr
    assert not calls.exists()


@pytest.mark.parametrize("dry_run", ["0", "1"])
def test_prod_is_refused_without_confirmation_even_as_a_dry_run(
    dry_run: str, stubbed_path: tuple[dict[str, str], Path]
) -> None:
    env, calls = stubbed_path

    result = run(PROMOTE, ["prod"], env, DRY_RUN=dry_run)

    assert result.returncode == 1
    assert "ERROR: prod needs CONFIRM_PROD=yes" in result.stderr
    assert not calls.exists()


def test_prod_guard_comes_before_any_command() -> None:
    body = text()
    guard = body.index('CONFIRM_PROD:-}" != "yes"')
    assert guard < min(body.index(word) for word in ("source ", "run gcloud", '/smoke.sh"'))


@pytest.mark.parametrize(
    ("environment", "extra"), [("test", {}), ("prod", {"CONFIRM_PROD": "yes"})]
)
def test_a_dry_run_runs_nothing_and_prints_every_step(
    environment: str, extra: dict[str, str], stubbed_path: tuple[dict[str, str], Path]
) -> None:
    env, calls = stubbed_path
    tag = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--short=12", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    image = f"europe-west1-docker.pkg.dev/musohealth/services/stock-advisor:{tag}"
    service = f"stock-advisor-{environment}"

    result = run(PROMOTE, [environment], env, DRY_RUN="1", **extra)

    assert result.returncode == 0, result.stderr
    assert not calls.exists(), calls.read_text()
    out = result.stdout
    assert f"gcloud builds submit {ROOT} --tag={image} --project=musohealth" in out
    assert "already built" not in out
    assert f"gcloud run deploy {service} --image={image}" in out
    assert out.index("gcloud builds submit") < out.index("gcloud run deploy")
    assert out.index("gcloud run deploy") < out.index(f"Smoke-check {service}")
    assert out.rstrip().endswith(f"{service} runs {image}")


def test_the_deploy_command_maps_settings_and_the_pinned_secret(
    stubbed_path: tuple[dict[str, str], Path],
) -> None:
    env, _ = stubbed_path

    out = run(PROMOTE, ["test"], env, DRY_RUN="1").stdout
    deploy = next(line for line in out.splitlines() if "gcloud run deploy" in line)

    assert "--region=europe-west1" in deploy
    assert "--project=musohealth" in deploy
    assert "--service-account=stock-advisor-run@musohealth.iam.gserviceaccount.com" in deploy
    assert "--allow-unauthenticated" in deploy
    adapters = env_var("supervisor_resupply_predictor_adapter")
    consumption = env_var("chw_consumption_predictor_adapter")
    margin = env_var("default_reallocation_margin")
    margin_default = Settings.model_fields["default_reallocation_margin"].default
    expected_vars = f"{adapters}=mock\\,{consumption}=mock\\,{margin}={margin_default}"
    assert f"--set-env-vars={expected_vars}" in deploy
    assert f"--set-secrets={env_var('trial_credential')}={SECRET}:1" in deploy
    for flag in ("--memory", "--cpu", "--min-instances", "--max-instances", "--ingress"):
        assert flag not in deploy


def test_the_secret_mapping_is_written_from_the_pinned_config() -> None:
    assert (
        '--set-secrets="TRIAL_CREDENTIAL='
        '${TRIAL_CREDENTIAL_SECRET}:${TRIAL_CREDENTIAL_SECRET_VERSION}"'
    ) in text()


@pytest.mark.parametrize("path", [*SCRIPTS, *CONFIG.glob("*.env")], ids=lambda p: p.name)
def test_no_secret_is_ever_read_or_mounted_at_latest(path: Path) -> None:
    assert "latest" not in path.read_text()


@pytest.mark.parametrize("environment", ["test", "prod"])
def test_each_environment_has_its_config(environment: str) -> None:
    values = config_values(environment)

    assert values == {
        "PROJECT_ID": "musohealth",
        "REGION": "europe-west1",
        "SERVICE": f"stock-advisor-{environment}",
        "REGISTRY": "europe-west1-docker.pkg.dev/musohealth/services",
        "IMAGE_NAME": "stock-advisor",
        "SERVICE_ACCOUNT": "stock-advisor-run@musohealth.iam.gserviceaccount.com",
        "SUPERVISOR_RESUPPLY_PREDICTOR_ADAPTER": "mock",
        "CHW_CONSUMPTION_PREDICTOR_ADAPTER": "mock",
        "DEFAULT_REALLOCATION_MARGIN": str(
            Settings.model_fields["default_reallocation_margin"].default
        ),
        "TRIAL_CREDENTIAL_SECRET": SECRET,
        "TRIAL_CREDENTIAL_SECRET_VERSION": "1",
    }


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
def test_every_cloud_command_goes_through_the_dry_run_wrapper_or_a_dry_run_check(
    script: Path,
) -> None:
    lines = [line.strip() for line in script.read_text().splitlines()]
    for index, line in enumerate(lines):
        if re.match(r"(\S+=\"?\$\()?(gcloud|curl|docker) ", line):
            assert any("DRY_RUN" in before for before in lines[max(0, index - 6) : index]), line
    assert 'DRY_RUN="${DRY_RUN:-0}"' in script.read_text()


def test_promote_exports_dry_run_to_smoke() -> None:
    body = text()
    assert "export DRY_RUN" in body
    assert '"${DEPLOY_DIR}/smoke.sh" "${ENVIRONMENT}"' in body
    assert body.index("\nbuild\n") < body.index("\ndeploy\n") < body.index("\nsmoke\n")


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
def test_secrets_are_never_printed(script: Path) -> None:
    body = script.read_text()
    assert not re.search(r"(echo|printf)[^\n]*\$\{?(credential|CREDENTIAL\b)", body)


def test_smoke_dry_run_checks_public_paths_then_posts_with_the_key_redacted(
    stubbed_path: tuple[dict[str, str], Path],
) -> None:
    env, calls = stubbed_path

    result = run(SMOKE, ["test"], env, DRY_RUN="1")

    assert result.returncode == 0, result.stderr
    assert not calls.exists()
    out = result.stdout
    url = "https://\\<stock-advisor-test-url\\>"
    expected = [
        f"{url}/health",
        f"{url}/health/ready",
        f"{url}/.well-known/ai-system-manifest/reallocation.json",
        f"{url}/.well-known/ai-system-manifest/supervisor-resupply-predictor.json",
        f"{url}/.well-known/ai-system-manifest/chw-consumption-predictor.json",
        f"gcloud secrets versions access 1 --secret={SECRET} --project=musohealth",
        f"{url}/v1/reallocation",
        f"{url}/v1/predict/supervisor-resupply",
        f"{url}/v1/predict/chw-consumption",
    ]
    positions = [out.index(item) for item in expected]
    assert positions == sorted(positions)
    assert out.count("--fail --silent --show-error --max-redirs 0") == 5
    assert out.count("X-Api-Key:\\ \\<redacted\\>") == 3


def test_smoke_uses_the_given_url(stubbed_path: tuple[dict[str, str], Path]) -> None:
    env, _ = stubbed_path

    out = run(SMOKE, ["test", "https://example.run.app"], env, DRY_RUN="1").stdout

    assert "https://example.run.app/health" in out
    assert "<stock-advisor-test-url>" not in out


def test_smoke_looks_up_the_service_url_otherwise() -> None:
    assert (
        'gcloud run services describe "${SERVICE}" --region="${REGION}" \\\n'
        "    --project=\"${PROJECT_ID}\" --format='value(status.url)'"
    ) in smoke_text()


def test_smoke_reads_the_credential_at_its_pinned_version_and_sends_it_on_stdin() -> None:
    body = smoke_text()
    assert (
        'gcloud secrets versions access "${TRIAL_CREDENTIAL_SECRET_VERSION}"'
        ' --secret="${TRIAL_CREDENTIAL_SECRET}"'
    ) in body
    assert "--header @-" in body
    assert '<<<"X-Api-Key: ${credential}"' in body
    assert "--max-redirs 0" in body[body.index("post_check() {") :]


def test_smoke_skips_the_post_checks_without_a_credential() -> None:
    body = smoke_text()
    guard = body.index('if [[ -z "${credential}" ]]; then')
    notice = body.index("SKIP", guard)
    assert body.index("return 0", notice) < body.index("post_check ", guard)


def test_smoke_asserts_status_and_shape_of_each_tool() -> None:
    body = smoke_text()
    assert '"${status}" != "200"' in body
    assert 'isinstance(b.get("transfers"), list) and isinstance(b.get("covered"), bool)' in body
    assert body.count('isinstance(b.get("predictions"), list)') == 2


def test_smoke_sample_bodies_are_valid_requests() -> None:
    from fastapi.testclient import TestClient

    from stock_advisor.api.app import create_app

    http = TestClient(create_app(Settings()))
    lines = smoke_text().splitlines()
    for index, line in enumerate(lines):
        if line.strip().startswith("post_check /v1/"):
            path = line.split()[1]
            body = lines[index + 1].strip().rstrip("\\").strip().strip("'")
            assert (
                http.post(
                    path, content=body, headers={"content-type": "application/json"}
                ).status_code
                == 200
            ), path
