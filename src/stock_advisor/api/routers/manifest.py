from dataclasses import dataclass
from typing import Literal

from fastapi import APIRouter, HTTPException, Request

from stock_advisor.api.auth import TRIAL_CREDENTIAL_HEADER
from stock_advisor.api.dependencies import ContainerDep
from stock_advisor.api.schemas import (
    Capabilities,
    ManifestIndex,
    ManifestIndexEntry,
    ToolManifest,
    TrialCapability,
)
from stock_advisor.api.version import API_VERSION
from stock_advisor.config.settings import Settings

router = APIRouter(tags=["catalog"])

MANIFEST_ROOT = "/.well-known/ai-system-manifest"


@dataclass(frozen=True, slots=True)
class _Tool:
    id: str
    name: str
    path: str
    system_type: Literal["deterministic", "predictive"]
    adapter_setting: str | None
    description: str


TOOLS = {
    t.id: t
    for t in (
        _Tool(
            id="reallocation",
            name="Stock reallocation",
            path="/v1/reallocation",
            system_type="deterministic",
            adapter_setting=None,
            description=(
                "Deterministic plan moving a product between CHWs: each candidate keeps a floor "
                "(need + margin); the required quantity is pulled from the largest excesses."
            ),
        ),
        _Tool(
            id="supervisor-resupply-predictor",
            name="Supervisor resupply predictor",
            path="/v1/predict/supervisor-resupply",
            system_type="predictive",
            adapter_setting="supervisor_resupply_predictor_adapter",
            description="Predicted resupply quantity per product, with a range, over a window.",
        ),
        _Tool(
            id="chw-consumption-predictor",
            name="CHW consumption predictor",
            path="/v1/predict/chw-consumption",
            system_type="predictive",
            adapter_setting="chw_consumption_predictor_adapter",
            description=(
                "Predicted CHW consumption per product, with a range, over a window and a scope "
                "of CHWs."
            ),
        ),
    )
}


def _base_url(settings: Settings, request: Request) -> str:
    if settings.public_base_url:
        return settings.public_base_url.rstrip("/")
    return f"https://{request.headers.get('host', request.url.netloc)}"


@router.get(f"{MANIFEST_ROOT}.json", response_model=ManifestIndex, summary="Tool manifests")
def manifest_index(request: Request, container: ContainerDep) -> ManifestIndex:
    base = _base_url(container.settings, request)
    return ManifestIndex(
        tools=[
            ManifestIndexEntry(id=t, manifest_url=f"{base}{MANIFEST_ROOT}/{t}.json") for t in TOOLS
        ]
    )


@router.get(
    MANIFEST_ROOT + "/{tool_id}.json",
    response_model=ToolManifest,
    responses={404: {"description": "Unknown tool"}},
    summary="One tool's AI-system manifest",
)
def tool_manifest(tool_id: str, request: Request, container: ContainerDep) -> ToolManifest:
    tool = TOOLS.get(tool_id)
    if tool is None:
        raise HTTPException(status_code=404, detail="unknown tool")
    settings = container.settings
    return ToolManifest(
        id=tool.id,
        name=tool.name,
        version=API_VERSION,
        system_type=tool.system_type,
        adapter=getattr(settings, tool.adapter_setting) if tool.adapter_setting else None,
        description=tool.description,
        capabilities=Capabilities(
            trial=TrialCapability(
                endpoint=f"{_base_url(settings, request)}{tool.path}",
                credential_header=TRIAL_CREDENTIAL_HEADER,
            )
        ),
    )
