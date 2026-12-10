from stock_advisor.adapters.mock.predictors import NO_PREDICTION_PRODUCT_ID
from tests.api.support import client


def test_supervisor_resupply_returns_predictions_and_no_prediction() -> None:
    response = client().post(
        "/v1/predict/supervisor-resupply",
        json={
            "window": {"unit": "week", "count": 2},
            "products": ["ors", NO_PREDICTION_PRODUCT_ID],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["window"] == {"unit": "week", "count": 2}
    predicted, missing = body["predictions"]
    assert predicted["status"] == "predicted"
    assert predicted["product_id"] == "ors"
    assert predicted["lower"] <= predicted["quantity"] <= predicted["upper"]
    assert missing == {
        "status": "no_prediction",
        "product_id": NO_PREDICTION_PRODUCT_ID,
        "reason": missing["reason"],
    }


def test_chw_consumption_accepts_explicit_chws() -> None:
    response = client().post(
        "/v1/predict/chw-consumption",
        json={
            "window": {"unit": "day", "count": 7},
            "products": ["ors"],
            "scope": {"chw_ids": ["chw-1", "chw-2"]},
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["scope"] == {"all": False, "chw_ids": ["chw-1", "chw-2"]}
    assert body["predictions"][0]["status"] == "predicted"


def test_chw_consumption_accepts_all_chws() -> None:
    response = client().post(
        "/v1/predict/chw-consumption",
        json={
            "window": {"unit": "month", "count": 1},
            "products": [NO_PREDICTION_PRODUCT_ID],
            "scope": {"all": True},
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["scope"] == {"all": True, "chw_ids": []}
    assert body["predictions"][0]["status"] == "no_prediction"


def test_chw_scope_must_be_exactly_one_of_all_or_chw_ids() -> None:
    http = client()
    base = {"window": {"unit": "day", "count": 1}, "products": ["ors"]}

    scopes: list[dict[str, object]] = [
        {},
        {"all": False},
        {"all": True, "chw_ids": ["chw-1"]},
        {"chw_ids": []},
    ]
    for scope in scopes:
        response = http.post("/v1/predict/chw-consumption", json={**base, "scope": scope})
        assert response.status_code == 422, scope


def test_predictions_reject_invalid_windows_and_empty_products() -> None:
    http = client()

    bad_unit = http.post(
        "/v1/predict/supervisor-resupply",
        json={"window": {"unit": "year", "count": 1}, "products": ["ors"]},
    )
    bad_count = http.post(
        "/v1/predict/supervisor-resupply",
        json={"window": {"unit": "day", "count": 0}, "products": ["ors"]},
    )
    no_products = http.post(
        "/v1/predict/supervisor-resupply",
        json={"window": {"unit": "day", "count": 1}, "products": []},
    )

    assert bad_unit.status_code == 422
    assert bad_count.status_code == 422
    assert no_products.status_code == 422
