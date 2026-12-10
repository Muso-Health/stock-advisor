from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Holder:
    chw_id: str
    on_hand: int
    need: int
    margin: int

    def __post_init__(self) -> None:
        if min(self.on_hand, self.need, self.margin) < 0:
            raise ValueError("on_hand, need and margin must be non-negative")

    @property
    def floor(self) -> int:
        return self.need + self.margin

    @property
    def removable(self) -> int:
        return max(0, self.on_hand - self.floor)


@dataclass(frozen=True, slots=True)
class Assessment:
    chw_id: str
    on_hand: int
    floor: int
    removable: int


@dataclass(frozen=True, slots=True)
class Transfer:
    from_chw_id: str
    quantity: int


@dataclass(frozen=True, slots=True)
class ReallocationPlan:
    product_id: str
    required_quantity: int
    assessments: tuple[Assessment, ...]
    transfers: tuple[Transfer, ...]
    shortfall: int
    rationale: str

    @property
    def covered(self) -> bool:
        return self.shortfall == 0


def plan_reallocation(
    product_id: str, required_quantity: int, holders: Iterable[Holder]
) -> ReallocationPlan:
    if required_quantity < 0:
        raise ValueError("required_quantity must be non-negative")
    holders = tuple(holders)
    if len({h.chw_id for h in holders}) != len(holders):
        raise ValueError("duplicate chw_id among candidates")

    assessments = tuple(
        Assessment(chw_id=h.chw_id, on_hand=h.on_hand, floor=h.floor, removable=h.removable)
        for h in holders
    )
    remaining = required_quantity
    transfers: list[Transfer] = []
    for holder in sorted(holders, key=lambda h: (-h.removable, h.chw_id)):
        if remaining == 0 or holder.removable == 0:
            break
        quantity = min(holder.removable, remaining)
        transfers.append(Transfer(from_chw_id=holder.chw_id, quantity=quantity))
        remaining -= quantity

    return ReallocationPlan(
        product_id=product_id,
        required_quantity=required_quantity,
        assessments=assessments,
        transfers=tuple(transfers),
        shortfall=remaining,
        rationale=_rationale(product_id, required_quantity, transfers, remaining),
    )


def _rationale(product_id: str, required: int, transfers: list[Transfer], shortfall: int) -> str:
    moved = required - shortfall
    sources = ", ".join(f"{t.quantity} from {t.from_chw_id}" for t in transfers)
    if required == 0:
        return f"Nothing to cover for {product_id}."
    if not transfers:
        return (
            f"{product_id}: no holder has stock above its floor (need + margin); "
            f"short by {shortfall}."
        )
    if shortfall == 0:
        return (
            f"{product_id}: {required} fully covered by pulling from the holders with the most "
            f"stock above their floor ({sources})."
        )
    return (
        f"{product_id}: only {moved} of {required} removable above floors ({sources}); "
        f"short by {shortfall}."
    )
