from dataclasses import dataclass

from stock_advisor.adapters.mock.predictors import (
    MockChwConsumptionPredictor,
    MockSupervisorResupplyPredictor,
)
from stock_advisor.application.ports.predictors import (
    ChwConsumptionPredictorPort,
    SupervisorResupplyPredictorPort,
)
from stock_advisor.config.settings import Settings


class AdapterNotAvailable(RuntimeError):
    def __init__(self, port: str, choice: str) -> None:
        super().__init__(f"{port}: adapter '{choice}' is not available in this build")


@dataclass(frozen=True, slots=True)
class Container:
    settings: Settings
    supervisor_resupply_predictor: SupervisorResupplyPredictorPort
    chw_consumption_predictor: ChwConsumptionPredictorPort


def _supervisor_resupply(settings: Settings) -> SupervisorResupplyPredictorPort:
    choice = settings.supervisor_resupply_predictor_adapter
    if choice == "mock":
        return MockSupervisorResupplyPredictor()
    raise AdapterNotAvailable("SupervisorResupplyPredictorPort", choice)


def _chw_consumption(settings: Settings) -> ChwConsumptionPredictorPort:
    choice = settings.chw_consumption_predictor_adapter
    if choice == "mock":
        return MockChwConsumptionPredictor()
    raise AdapterNotAvailable("ChwConsumptionPredictorPort", choice)


def build_container(settings: Settings) -> Container:
    return Container(
        settings=settings,
        supervisor_resupply_predictor=_supervisor_resupply(settings),
        chw_consumption_predictor=_chw_consumption(settings),
    )
