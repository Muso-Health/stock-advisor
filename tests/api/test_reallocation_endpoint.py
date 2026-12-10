from tests.api.support import client


def test_reallocation_applies_the_default_margin_and_returns_the_plan() -> None:
    response = client(default_reallocation_margin=2).post(
        "/v1/reallocation",
        json={
            "product_id": "amoxicillin",
            "required_quantity": 10,
            "candidates": [
                {"chw_id": "chw-a", "on_hand": 20, "need": 5},
                {"chw_id": "chw-b", "on_hand": 9, "need": 3, "margin": 0},
            ],
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "product_id": "amoxicillin",
        "required_quantity": 10,
        "candidates": [
            {"chw_id": "chw-a", "on_hand": 20, "floor": 7, "removable": 13},
            {"chw_id": "chw-b", "on_hand": 9, "floor": 3, "removable": 6},
        ],
        "transfers": [{"from_chw_id": "chw-a", "quantity": 10}],
        "covered": True,
        "shortfall": 0,
        "rationale": response.json()["rationale"],
    }
    assert response.json()["rationale"]


def test_reallocation_reports_a_shortfall() -> None:
    response = client().post(
        "/v1/reallocation",
        json={
            "product_id": "ors",
            "required_quantity": 50,
            "candidates": [{"chw_id": "chw-a", "on_hand": 10, "need": 2, "margin": 0}],
        },
    )

    body = response.json()
    assert body["covered"] is False
    assert body["shortfall"] == 42
    assert body["transfers"] == [{"from_chw_id": "chw-a", "quantity": 8}]


def test_reallocation_rejects_invalid_input() -> None:
    http = client()

    negative = http.post(
        "/v1/reallocation",
        json={
            "product_id": "ors",
            "required_quantity": 5,
            "candidates": [{"chw_id": "chw-a", "on_hand": -1, "need": 2}],
        },
    )
    duplicate = http.post(
        "/v1/reallocation",
        json={
            "product_id": "ors",
            "required_quantity": 5,
            "candidates": [
                {"chw_id": "chw-a", "on_hand": 1, "need": 0},
                {"chw_id": "chw-a", "on_hand": 1, "need": 0},
            ],
        },
    )
    extra = http.post(
        "/v1/reallocation",
        json={"product_id": "ors", "required_quantity": 5, "candidates": [], "x": 1},
    )

    assert negative.status_code == 422
    assert duplicate.status_code == 422
    assert extra.status_code == 422
