import hmac

import pytest

from stock_advisor.api import auth
from tests.api.support import client

REQUESTS = [
    (
        "/v1/reallocation",
        {"product_id": "ors", "required_quantity": 1, "candidates": []},
    ),
    (
        "/v1/predict/supervisor-resupply",
        {"window": {"unit": "day", "count": 1}, "products": ["ors"]},
    ),
    (
        "/v1/predict/chw-consumption",
        {"window": {"unit": "day", "count": 1}, "products": ["ors"], "scope": {"all": True}},
    ),
]


@pytest.mark.parametrize(("path", "body"), REQUESTS)
def test_posts_are_open_without_a_trial_credential(path: str, body: object) -> None:
    assert client().post(path, json=body).status_code == 200


@pytest.mark.parametrize(("path", "body"), REQUESTS)
def test_posts_require_the_key_when_a_trial_credential_is_set(path: str, body: object) -> None:
    http = client(trial_credential="s3cret")

    missing = http.post(path, json=body)
    wrong = http.post(path, json=body, headers={"X-Api-Key": "nope"})
    right = http.post(path, json=body, headers={"X-Api-Key": "s3cret"})

    assert missing.status_code == 401
    assert missing.json() == {"code": "NOT_AUTHENTICATED", "message": missing.json()["message"]}
    assert wrong.status_code == 401
    assert right.status_code == 200


def test_health_and_manifests_stay_public_with_a_trial_credential() -> None:
    http = client(trial_credential="s3cret")

    assert http.get("/health").status_code == 200
    assert http.get("/health/ready").status_code == 200
    assert http.get("/.well-known/ai-system-manifest/reallocation.json").status_code == 200


def test_the_check_is_constant_time(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[bytes, bytes]] = []
    original = hmac.compare_digest

    def spy(a: bytes, b: bytes) -> bool:
        calls.append((a, b))
        return original(a, b)

    monkeypatch.setattr(auth, "compare_digest", spy)
    client(trial_credential="s3cret").post(
        "/v1/predict/supervisor-resupply",
        json={"window": {"unit": "day", "count": 1}, "products": ["ors"]},
        headers={"X-Api-Key": "guess"},
    )

    assert calls == [(b"guess", b"s3cret")]
