from abc import ABC, abstractmethod

from stock_advisor.domain.prediction import ChwScope, PredictionWindow, ProductPrediction


class SupervisorResupplyPredictorPort(ABC):
    @abstractmethod
    async def predict(
        self, window: PredictionWindow, products: tuple[str, ...]
    ) -> tuple[ProductPrediction, ...]: ...


class ChwConsumptionPredictorPort(ABC):
    @abstractmethod
    async def predict(
        self, window: PredictionWindow, products: tuple[str, ...], scope: ChwScope
    ) -> tuple[ProductPrediction, ...]: ...
