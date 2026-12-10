import json
from pathlib import Path
from typing import Any

from scripts.dump_openapi import CONTRACT, render, write
from tests.api.support import client

ROOT = Path(__file__).resolve().parents[2]


def _ref(name: str) -> dict[str, str]:
    return {"$ref": f"#/components/schemas/{name}"}


def _openapi() -> dict[str, Any]:
    document: dict[str, Any] = client().get("/openapi.json").json()
    return document


def test_every_post_declares_typed_request_and_response_models() -> None:
    paths = _openapi()["paths"]

    for path, request, answer in (
        ("/v1/reallocation", "ReallocationRequest", "ReallocationResponse"),
        (
            "/v1/predict/supervisor-resupply",
            "SupervisorResupplyRequest",
            "SupervisorResupplyResponse",
        ),
        ("/v1/predict/chw-consumption", "ChwConsumptionRequest", "ChwConsumptionResponse"),
    ):
        post = paths[path]["post"]
        assert post["requestBody"]["content"]["application/json"]["schema"] == _ref(request)
        assert post["responses"]["200"]["content"]["application/json"]["schema"] == _ref(answer)
        assert post["responses"]["401"]["content"]["application/json"]["schema"] == _ref(
            "ErrorResponse"
        )
        assert post["security"] == [{"TrialApiKey": []}]


def test_trial_key_scheme_is_declared() -> None:
    schemes = _openapi()["components"]["securitySchemes"]

    assert schemes["TrialApiKey"] == {"type": "apiKey", "in": "header", "name": "X-Api-Key"}


def test_predictions_are_a_discriminated_union_by_status() -> None:
    prediction = _openapi()["components"]["schemas"]["PredictionOut"]

    assert set(prediction["discriminator"]["mapping"]) == {"predicted", "no_prediction"}


def test_the_committed_contract_is_in_sync_with_the_app() -> None:
    committed = (ROOT / CONTRACT).read_text(encoding="utf-8")

    assert committed == render(), "contract/openapi.json is stale: run scripts/dump_openapi.py"


def test_the_dump_script_writes_the_contract(tmp_path: Path) -> None:
    target = tmp_path / "openapi.json"

    write(target)

    assert json.loads(target.read_text(encoding="utf-8"))["openapi"].startswith("3.")
