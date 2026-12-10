import pytest

from stock_advisor.domain.prediction import (
    ChwScope,
    PredictedQuantity,
    PredictionWindow,
    WindowUnit,
)


def test_window_days_follow_the_unit() -> None:
    assert PredictionWindow(unit=WindowUnit.DAY, count=3).days == 3
    assert PredictionWindow(unit=WindowUnit.WEEK, count=2).days == 14
    assert PredictionWindow(unit=WindowUnit.MONTH, count=1).days == 30


def test_window_count_must_be_positive() -> None:
    with pytest.raises(ValueError):
        PredictionWindow(unit=WindowUnit.DAY, count=0)


def test_scope_is_either_all_or_explicit_chws() -> None:
    assert ChwScope.everyone().all is True
    assert ChwScope.of(["chw-1", "chw-2"]).chw_ids == ("chw-1", "chw-2")
    with pytest.raises(ValueError):
        ChwScope.of([])


def test_predicted_quantity_range_must_contain_the_figure() -> None:
    with pytest.raises(ValueError):
        PredictedQuantity(product_id="p", quantity=10.0, lower=11.0, upper=12.0)
