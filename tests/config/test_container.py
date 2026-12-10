import pytest

from stock_advisor.adapters.mock.predictors import (
    MockChwConsumptionPredictor,
    MockSupervisorResupplyPredictor,
)
from stock_advisor.config.container import AdapterNotAvailable, build_container
from stock_advisor.config.settings import Settings


def test_mocks_are_the_default() -> None:
    container = build_container(Settings())

    assert isinstance(container.supervisor_resupply_predictor, MockSupervisorResupplyPredictor)
    assert isinstance(container.chw_consumption_predictor, MockChwConsumptionPredictor)


@pytest.mark.parametrize(
    "field", ["supervisor_resupply_predictor_adapter", "chw_consumption_predictor_adapter"]
)
def test_selecting_real_fails_at_startup(field: str) -> None:
    settings = Settings.model_validate({field: "real"})

    with pytest.raises(AdapterNotAvailable, match="real"):
        build_container(settings)


def test_settings_read_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPERVISOR_RESUPPLY_PREDICTOR_ADAPTER", "real")
    monkeypatch.setenv("DEFAULT_REALLOCATION_MARGIN", "4")
    monkeypatch.setenv("TRIAL_CREDENTIAL", "s3cret")

    settings = Settings()

    assert settings.supervisor_resupply_predictor_adapter == "real"
    assert settings.chw_consumption_predictor_adapter == "mock"
    assert settings.default_reallocation_margin == 4
    assert settings.trial_credential is not None
    assert settings.trial_credential.get_secret_value() == "s3cret"


def test_default_margin_cannot_be_negative() -> None:
    with pytest.raises(ValueError):
        Settings(default_reallocation_margin=-1)
