from tests.api.support import client


def test_health_is_ok() -> None:
    response = client().get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_ready_reports_the_selected_adapters() -> None:
    response = client().get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "adapters": {
            "supervisor_resupply_predictor": "mock",
            "chw_consumption_predictor": "mock",
        },
    }
