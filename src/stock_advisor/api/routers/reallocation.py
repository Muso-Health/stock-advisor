from fastapi import APIRouter, Depends

from stock_advisor.api.auth import UNAUTHORIZED, require_trial_key
from stock_advisor.api.dependencies import ContainerDep
from stock_advisor.api.schemas import (
    CandidateOut,
    ReallocationRequest,
    ReallocationResponse,
    TransferOut,
)
from stock_advisor.domain.reallocation import Holder, plan_reallocation

router = APIRouter(tags=["reallocation"], dependencies=[Depends(require_trial_key)])


@router.post(
    "/v1/reallocation",
    response_model=ReallocationResponse,
    responses=UNAUTHORIZED,
    summary="Plan a stock reallocation between CHWs",
)
def reallocate(body: ReallocationRequest, container: ContainerDep) -> ReallocationResponse:
    default_margin = container.settings.default_reallocation_margin
    plan = plan_reallocation(
        product_id=body.product_id,
        required_quantity=body.required_quantity,
        holders=[
            Holder(
                chw_id=c.chw_id,
                on_hand=c.on_hand,
                need=c.need,
                margin=default_margin if c.margin is None else c.margin,
            )
            for c in body.candidates
        ],
    )
    return ReallocationResponse(
        product_id=plan.product_id,
        required_quantity=plan.required_quantity,
        candidates=[
            CandidateOut(chw_id=a.chw_id, on_hand=a.on_hand, floor=a.floor, removable=a.removable)
            for a in plan.assessments
        ],
        transfers=[
            TransferOut(from_chw_id=t.from_chw_id, quantity=t.quantity) for t in plan.transfers
        ],
        covered=plan.covered,
        shortfall=plan.shortfall,
        rationale=plan.rationale,
    )
