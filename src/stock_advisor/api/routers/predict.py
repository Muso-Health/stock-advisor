from collections.abc import Iterable

from fastapi import APIRouter, Depends

from stock_advisor.api.auth import UNAUTHORIZED, require_trial_key
from stock_advisor.api.dependencies import ContainerDep
from stock_advisor.api.schemas import (
    ChwConsumptionRequest,
    ChwConsumptionResponse,
    NoPredictionOut,
    PredictedOut,
    PredictionOut,
    ScopeOut,
    SupervisorResupplyRequest,
    SupervisorResupplyResponse,
    WindowModel,
)
from stock_advisor.domain.prediction import (
    ChwScope,
    PredictedQuantity,
    PredictionWindow,
    ProductPrediction,
)

router = APIRouter(tags=["predictors"], dependencies=[Depends(require_trial_key)])


def _window(model: WindowModel) -> PredictionWindow:
    return PredictionWindow(unit=model.unit, count=model.count)


def _out(predictions: Iterable[ProductPrediction]) -> list[PredictionOut]:
    return [
        PredictionOut(
            PredictedOut(product_id=p.product_id, quantity=p.quantity, lower=p.lower, upper=p.upper)
            if isinstance(p, PredictedQuantity)
            else NoPredictionOut(product_id=p.product_id, reason=p.reason)
        )
        for p in predictions
    ]


@router.post(
    "/v1/predict/supervisor-resupply",
    response_model=SupervisorResupplyResponse,
    responses=UNAUTHORIZED,
    summary="Predict a supervisor's resupply need per product",
)
async def supervisor_resupply(
    body: SupervisorResupplyRequest, container: ContainerDep
) -> SupervisorResupplyResponse:
    predictions = await container.supervisor_resupply_predictor.predict(
        _window(body.window), tuple(body.products)
    )
    return SupervisorResupplyResponse(window=body.window, predictions=_out(predictions))


@router.post(
    "/v1/predict/chw-consumption",
    response_model=ChwConsumptionResponse,
    responses=UNAUTHORIZED,
    summary="Predict CHW consumption per product over a scope of CHWs",
)
async def chw_consumption(
    body: ChwConsumptionRequest, container: ContainerDep
) -> ChwConsumptionResponse:
    scope = ChwScope.everyone() if body.scope.all else ChwScope.of(body.scope.chw_ids)
    predictions = await container.chw_consumption_predictor.predict(
        _window(body.window), tuple(body.products), scope
    )
    return ChwConsumptionResponse(
        window=body.window,
        scope=ScopeOut(all=scope.all, chw_ids=list(scope.chw_ids)),
        predictions=_out(predictions),
    )
