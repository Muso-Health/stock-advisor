from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, RootModel, StringConstraints, model_validator

from stock_advisor.domain.prediction import WindowUnit

Id = Annotated[str, StringConstraints(min_length=1, max_length=128)]
Quantity = Annotated[int, Field(ge=0)]


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ErrorCode(StrEnum):
    NOT_AUTHENTICATED = "NOT_AUTHENTICATED"


class ErrorResponse(BaseModel):
    code: ErrorCode
    message: str


class CandidateIn(_In):
    chw_id: Id
    on_hand: Quantity
    need: Quantity
    margin: Quantity | None = Field(
        default=None, description="Safety margin above need; defaults to the service setting"
    )


class ReallocationRequest(_In):
    product_id: Id
    required_quantity: Quantity
    candidates: list[CandidateIn] = Field(max_length=1000)

    @model_validator(mode="after")
    def _unique_chws(self) -> Self:
        ids = [c.chw_id for c in self.candidates]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate chw_id among candidates")
        return self


class CandidateOut(BaseModel):
    chw_id: str
    on_hand: int
    floor: int
    removable: int


class TransferOut(BaseModel):
    from_chw_id: str
    quantity: int


class ReallocationResponse(BaseModel):
    product_id: str
    required_quantity: int
    candidates: list[CandidateOut]
    transfers: list[TransferOut]
    covered: bool
    shortfall: int
    rationale: str


class WindowModel(_In):
    unit: WindowUnit
    count: Annotated[int, Field(ge=1, le=366)]


Products = Annotated[list[Id], Field(min_length=1, max_length=200)]


class SupervisorResupplyRequest(_In):
    window: WindowModel
    products: Products


class ScopeIn(_In):
    chw_ids: list[Id] = Field(default_factory=list, max_length=1000)
    all: bool = False

    @model_validator(mode="after")
    def _exactly_one(self) -> Self:
        if self.all == bool(self.chw_ids):
            raise ValueError("scope is either {all: true} or a non-empty chw_ids list")
        return self


class ScopeOut(BaseModel):
    all: bool
    chw_ids: list[str]


class ChwConsumptionRequest(_In):
    window: WindowModel
    products: Products
    scope: ScopeIn


class PredictedOut(BaseModel):
    status: Literal["predicted"] = "predicted"
    product_id: str
    quantity: float
    lower: float
    upper: float


class NoPredictionOut(BaseModel):
    status: Literal["no_prediction"] = "no_prediction"
    product_id: str
    reason: str


class PredictionOut(
    RootModel[Annotated[PredictedOut | NoPredictionOut, Field(discriminator="status")]]
):
    pass


class SupervisorResupplyResponse(BaseModel):
    window: WindowModel
    predictions: list[PredictionOut]


class ChwConsumptionResponse(BaseModel):
    window: WindowModel
    scope: ScopeOut
    predictions: list[PredictionOut]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    version: str


class AdaptersOut(BaseModel):
    supervisor_resupply_predictor: str
    chw_consumption_predictor: str


class ReadyResponse(BaseModel):
    status: Literal["ready"] = "ready"
    adapters: AdaptersOut


class TrialCapability(BaseModel):
    endpoint: str
    method: Literal["POST"] = "POST"
    input: Literal["json"] = "json"
    output: Literal["json"] = "json"
    credential_header: str


class Capabilities(BaseModel):
    trial: TrialCapability


class ToolManifest(BaseModel):
    manifest_version: Literal[1] = 1
    id: str
    name: str
    version: str
    system_type: Literal["deterministic", "predictive"]
    adapter: Literal["mock", "real"] | None
    description: str
    capabilities: Capabilities


class ManifestIndexEntry(BaseModel):
    id: str
    manifest_url: str


class ManifestIndex(BaseModel):
    manifest_version: Literal[1] = 1
    tools: list[ManifestIndexEntry]
