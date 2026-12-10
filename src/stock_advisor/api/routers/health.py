from fastapi import APIRouter

from stock_advisor.api.dependencies import ContainerDep
from stock_advisor.api.schemas import AdaptersOut, HealthResponse, ReadyResponse
from stock_advisor.api.version import API_VERSION

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Liveness")
def health() -> HealthResponse:
    return HealthResponse(version=API_VERSION)


@router.get("/health/ready", response_model=ReadyResponse, summary="Readiness")
def ready(container: ContainerDep) -> ReadyResponse:
    settings = container.settings
    return ReadyResponse(
        adapters=AdaptersOut(
            supervisor_resupply_predictor=settings.supervisor_resupply_predictor_adapter,
            chw_consumption_predictor=settings.chw_consumption_predictor_adapter,
        )
    )
