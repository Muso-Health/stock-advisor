from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

_DAYS = {"day": 1, "week": 7, "month": 30}


class WindowUnit(StrEnum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"


@dataclass(frozen=True, slots=True)
class PredictionWindow:
    unit: WindowUnit
    count: int

    def __post_init__(self) -> None:
        if self.count < 1:
            raise ValueError("window count must be at least 1")

    @property
    def days(self) -> int:
        return _DAYS[self.unit] * self.count


@dataclass(frozen=True, slots=True)
class ChwScope:
    all: bool
    chw_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.all == bool(self.chw_ids):
            raise ValueError("scope is either all CHWs or a non-empty list of chw_ids")

    @classmethod
    def everyone(cls) -> "ChwScope":
        return cls(all=True, chw_ids=())

    @classmethod
    def of(cls, chw_ids: Iterable[str]) -> "ChwScope":
        return cls(all=False, chw_ids=tuple(chw_ids))


@dataclass(frozen=True, slots=True)
class PredictedQuantity:
    product_id: str
    quantity: float
    lower: float
    upper: float

    def __post_init__(self) -> None:
        if not 0 <= self.lower <= self.quantity <= self.upper:
            raise ValueError("expected 0 <= lower <= quantity <= upper")


@dataclass(frozen=True, slots=True)
class NoPrediction:
    product_id: str
    reason: str


type ProductPrediction = PredictedQuantity | NoPrediction
