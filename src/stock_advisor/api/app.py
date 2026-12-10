from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from stock_advisor.api.auth import NotAuthenticated, unauthorized_body
from stock_advisor.api.routers import health, manifest, predict, reallocation
from stock_advisor.api.version import API_VERSION
from stock_advisor.config.container import build_container
from stock_advisor.config.settings import Settings


async def _not_authenticated(_: Request, __: Exception) -> JSONResponse:
    return JSONResponse(status_code=401, content=unauthorized_body().model_dump(mode="json"))


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(
        title="stock-advisor",
        version=API_VERSION,
        description="Deterministic stock tools: reallocation decision and consumption predictors.",
    )
    app.state.container = build_container(settings or Settings())
    app.add_exception_handler(NotAuthenticated, _not_authenticated)
    for module in (reallocation, predict, health, manifest):
        app.include_router(module.router)
    return app
