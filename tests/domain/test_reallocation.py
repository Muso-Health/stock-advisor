import pytest

from stock_advisor.domain.reallocation import Holder, Transfer, plan_reallocation


def test_floor_is_need_plus_margin_and_removable_is_the_excess() -> None:
    holder = Holder(chw_id="chw-1", on_hand=20, need=8, margin=2)

    assert holder.floor == 10
    assert holder.removable == 10


def test_removable_never_goes_below_zero() -> None:
    holder = Holder(chw_id="chw-1", on_hand=5, need=8, margin=2)

    assert holder.removable == 0


@pytest.mark.parametrize(("on_hand", "need", "margin"), [(-1, 0, 0), (0, -1, 0), (0, 0, -1)])
def test_holder_rejects_negative_quantities(on_hand: int, need: int, margin: int) -> None:
    with pytest.raises(ValueError):
        Holder(chw_id="chw-1", on_hand=on_hand, need=need, margin=margin)


def test_full_cover_pulls_from_the_highest_removable_first() -> None:
    plan = plan_reallocation(
        product_id="amoxicillin",
        required_quantity=12,
        holders=[
            Holder(chw_id="chw-a", on_hand=15, need=10, margin=0),
            Holder(chw_id="chw-b", on_hand=30, need=10, margin=2),
            Holder(chw_id="chw-c", on_hand=12, need=3, margin=1),
        ],
    )

    assert plan.covered is True
    assert plan.shortfall == 0
    assert plan.transfers == (Transfer(from_chw_id="chw-b", quantity=12),)
    assert [(a.chw_id, a.floor, a.removable) for a in plan.assessments] == [
        ("chw-a", 10, 5),
        ("chw-b", 12, 18),
        ("chw-c", 4, 8),
    ]
    assert "amoxicillin" in plan.rationale
    assert "fully covered" in plan.rationale


def test_cover_spans_several_holders_in_removable_order() -> None:
    plan = plan_reallocation(
        product_id="ors",
        required_quantity=10,
        holders=[
            Holder(chw_id="chw-a", on_hand=6, need=2, margin=0),
            Holder(chw_id="chw-b", on_hand=9, need=2, margin=0),
        ],
    )

    assert plan.covered is True
    assert plan.transfers == (
        Transfer(from_chw_id="chw-b", quantity=7),
        Transfer(from_chw_id="chw-a", quantity=3),
    )


def test_partial_cover_reports_the_shortfall() -> None:
    plan = plan_reallocation(
        product_id="ors",
        required_quantity=20,
        holders=[
            Holder(chw_id="chw-a", on_hand=6, need=2, margin=0),
            Holder(chw_id="chw-b", on_hand=9, need=2, margin=1),
        ],
    )

    assert plan.covered is False
    assert plan.shortfall == 10
    assert sum(t.quantity for t in plan.transfers) == 10
    assert "short by 10" in plan.rationale


def test_zero_removable_yields_no_transfer_and_full_shortfall() -> None:
    plan = plan_reallocation(
        product_id="zinc",
        required_quantity=5,
        holders=[
            Holder(chw_id="chw-a", on_hand=3, need=3, margin=0),
            Holder(chw_id="chw-b", on_hand=1, need=2, margin=1),
        ],
    )

    assert plan.transfers == ()
    assert plan.covered is False
    assert plan.shortfall == 5
    assert all(a.removable == 0 for a in plan.assessments)
    assert "no holder" in plan.rationale


def test_margin_reduces_what_can_be_removed() -> None:
    holders_without = [Holder(chw_id="chw-a", on_hand=10, need=4, margin=0)]
    holders_with = [Holder(chw_id="chw-a", on_hand=10, need=4, margin=3)]

    without = plan_reallocation(product_id="p", required_quantity=6, holders=holders_without)
    with_margin = plan_reallocation(product_id="p", required_quantity=6, holders=holders_with)

    assert without.covered is True
    assert with_margin.transfers == (Transfer(from_chw_id="chw-a", quantity=3),)
    assert with_margin.shortfall == 3


def test_ties_break_on_chw_id_for_determinism() -> None:
    plan = plan_reallocation(
        product_id="p",
        required_quantity=3,
        holders=[
            Holder(chw_id="chw-z", on_hand=5, need=0, margin=0),
            Holder(chw_id="chw-a", on_hand=5, need=0, margin=0),
        ],
    )

    assert plan.transfers == (Transfer(from_chw_id="chw-a", quantity=3),)


def test_zero_required_quantity_is_trivially_covered() -> None:
    plan = plan_reallocation(
        product_id="p",
        required_quantity=0,
        holders=[Holder(chw_id="chw-a", on_hand=5, need=0, margin=0)],
    )

    assert plan.covered is True
    assert plan.transfers == ()


def test_rejects_negative_required_quantity() -> None:
    with pytest.raises(ValueError):
        plan_reallocation(product_id="p", required_quantity=-1, holders=[])


def test_rejects_duplicate_holders() -> None:
    holder = Holder(chw_id="chw-a", on_hand=5, need=0, margin=0)

    with pytest.raises(ValueError, match="duplicate"):
        plan_reallocation(product_id="p", required_quantity=1, holders=[holder, holder])
