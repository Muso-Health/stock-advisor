import pytest

from tests.api.support import client

TOOLS = {
    "reallocation": "/v1/reallocation",
    "supervisor-resupply-predictor": "/v1/predict/supervisor-resupply",
    "chw-consumption-predictor": "/v1/predict/chw-consumption",
}


@pytest.mark.parametrize(("tool", "path"), TOOLS.items())
def test_each_tool_has_its_own_manifest_pointing_at_its_trial_endpoint(
    tool: str, path: str
) -> None:
    response = client().get(
        f"/.well-known/ai-system-manifest/{tool}.json", headers={"host": "stock.example"}
    )

    assert response.status_code == 200
    manifest = response.json()
    assert manifest["manifest_version"] == 1
    assert manifest["id"] == tool
    assert manifest["name"]
    assert manifest["description"]
    assert manifest["capabilities"]["trial"] == {
        "endpoint": f"https://stock.example{path}",
        "method": "POST",
        "input": "json",
        "output": "json",
        "credential_header": "X-Api-Key",
    }


def test_manifest_uses_the_configured_public_base_url() -> None:
    response = client(public_base_url="https://stock.internal/").get(
        "/.well-known/ai-system-manifest/reallocation.json"
    )

    assert response.json()["capabilities"]["trial"]["endpoint"] == (
        "https://stock.internal/v1/reallocation"
    )


def test_reallocation_is_deterministic_and_predictors_declare_mock_or_real() -> None:
    http = client()

    reallocation = http.get("/.well-known/ai-system-manifest/reallocation.json").json()
    predictor = http.get("/.well-known/ai-system-manifest/chw-consumption-predictor.json").json()

    assert reallocation["system_type"] == "deterministic"
    assert predictor["system_type"] == "predictive"
    assert predictor["adapter"] == "mock"


def test_unknown_tool_manifest_is_404() -> None:
    assert client().get("/.well-known/ai-system-manifest/nope.json").status_code == 404


def test_manifest_index_lists_every_tool() -> None:
    response = client().get("/.well-known/ai-system-manifest.json")

    assert response.status_code == 200
    assert sorted(t["id"] for t in response.json()["tools"]) == sorted(TOOLS)
