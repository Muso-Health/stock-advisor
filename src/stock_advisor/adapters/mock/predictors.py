from stock_advisor.application.ports.predictors import (
    ChwConsumptionPredictorPort,
    SupervisorResupplyPredictorPort,
)
from stock_advisor.domain.prediction import (
    ChwScope,
    NoPrediction,
    PredictedQuantity,
    PredictionWindow,
    ProductPrediction,
)

NO_PREDICTION_PRODUCT_ID = "no-prediction"
MOCK_CHW_COUNT = 12
_SUPERVISOR_DAILY = {"amoxicillin": 6.0, "ors": 4.0, "zinc": 3.0}
_CHW_DAILY = {"amoxicillin": 0.5, "ors": 0.4, "zinc": 0.25}
_DEFAULT_SUPERVISOR_DAILY = 2.0
_DEFAULT_CHW_DAILY = 0.2
_SPREAD = 0.2


def _figure(product_id: str, quantity: float) -> ProductPrediction:
    if product_id == NO_PREDICTION_PRODUCT_ID:
        return NoPrediction(product_id=product_id, reason="mock: no history for this product")
    return PredictedQuantity(
        product_id=product_id,
        quantity=round(quantity, 2),
        lower=round(quantity * (1 - _SPREAD), 2),
        upper=round(quantity * (1 + _SPREAD), 2),
    )


class MockSupervisorResupplyPredictor(SupervisorResupplyPredictorPort):
    async def predict(
        self, window: PredictionWindow, products: tuple[str, ...]
    ) -> tuple[ProductPrediction, ...]:
        return tuple(
            _figure(p, _SUPERVISOR_DAILY.get(p, _DEFAULT_SUPERVISOR_DAILY) * window.days)
            for p in products
        )


class MockChwConsumptionPredictor(ChwConsumptionPredictorPort):
    async def predict(
        self, window: PredictionWindow, products: tuple[str, ...], scope: ChwScope
    ) -> tuple[ProductPrediction, ...]:
        chws = MOCK_CHW_COUNT if scope.all else len(scope.chw_ids)
        return tuple(
            _figure(p, _CHW_DAILY.get(p, _DEFAULT_CHW_DAILY) * window.days * chws) for p in products
        )
