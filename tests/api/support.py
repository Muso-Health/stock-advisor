from typing import Any

from fastapi.testclient import TestClient

from stock_advisor.api.app import create_app
from stock_advisor.config.settings import Settings


def client(**overrides: Any) -> TestClient:
    return TestClient(create_app(Settings.model_validate(overrides)))
