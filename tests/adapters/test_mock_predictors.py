import asyncio

from stock_advisor.adapters.mock.predictors import (
    NO_PREDICTION_PRODUCT_ID,
    MockChwConsumptionPredictor,
    MockSupervisorResupplyPredictor,
)
from stock_advisor.application.ports.predictors import (
    ChwConsumptionPredictorPort,
    SupervisorResupplyPredictorPort,
)
from stock_advisor.domain.prediction import (
    ChwScope,
    NoPrediction,
    PredictedQuantity,
    PredictionWindow,
    WindowUnit,
)

WEEK = PredictionWindow(unit=WindowUnit.WEEK, count=1)


def test_mocks_implement_their_ports() -> None:
    assert isinstance(MockSupervisorResupplyPredictor(), SupervisorResupplyPredictorPort)
    assert isinstance(MockChwConsumptionPredictor(), ChwConsumptionPredictorPort)


def test_supervisor_mock_returns_one_figure_per_product_in_order() -> None:
    result = asyncio.run(MockSupervisorResupplyPredictor().predict(WEEK, ("amoxicillin", "ors")))

    assert [r.product_id for r in result] == ["amoxicillin", "ors"]
    for prediction in result:
        assert isinstance(prediction, PredictedQuantity)
        assert prediction.lower <= prediction.quantity <= prediction.upper


def test_supervisor_mock_is_deterministic_and_scales_with_the_window() -> None:
    predictor = MockSupervisorResupplyPredictor()
    week = asyncio.run(predictor.predict(WEEK, ("ors",)))[0]
    again = asyncio.run(predictor.predict(WEEK, ("ors",)))[0]
    two_weeks = asyncio.run(
        predictor.predict(PredictionWindow(unit=WindowUnit.WEEK, count=2), ("ors",))
    )[0]

    assert week == again
    assert isinstance(week, PredictedQuantity)
    assert isinstance(two_weeks, PredictedQuantity)
    assert two_weeks.quantity == 2 * week.quantity


def test_supervisor_mock_has_no_prediction_for_the_sentinel() -> None:
    result = asyncio.run(
        MockSupervisorResupplyPredictor().predict(WEEK, (NO_PREDICTION_PRODUCT_ID, "ors"))
    )

    assert isinstance(result[0], NoPrediction)
    assert result[0].product_id == NO_PREDICTION_PRODUCT_ID
    assert result[0].reason
    assert isinstance(result[1], PredictedQuantity)


def test_chw_mock_scales_with_the_number_of_chws_in_scope() -> None:
    predictor = MockChwConsumptionPredictor()
    one = asyncio.run(predictor.predict(WEEK, ("ors",), ChwScope.of(["chw-1"])))[0]
    two = asyncio.run(predictor.predict(WEEK, ("ors",), ChwScope.of(["chw-1", "chw-2"])))[0]
    everyone = asyncio.run(predictor.predict(WEEK, ("ors",), ChwScope.everyone()))[0]

    assert isinstance(one, PredictedQuantity)
    assert isinstance(two, PredictedQuantity)
    assert isinstance(everyone, PredictedQuantity)
    assert two.quantity == 2 * one.quantity
    assert everyone.quantity > two.quantity


def test_chw_mock_has_no_prediction_for_the_sentinel() -> None:
    result = asyncio.run(
        MockChwConsumptionPredictor().predict(
            WEEK, (NO_PREDICTION_PRODUCT_ID,), ChwScope.everyone()
        )
    )

    assert len(result) == 1
    assert isinstance(result[0], NoPrediction)
    assert result[0].product_id == NO_PREDICTION_PRODUCT_ID
