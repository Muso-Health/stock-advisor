from hmac import compare_digest
from typing import Annotated

from fastapi import Depends
from fastapi.security import APIKeyHeader

from stock_advisor.api.dependencies import ContainerDep
from stock_advisor.api.schemas import ErrorCode, ErrorResponse

TRIAL_CREDENTIAL_HEADER = "X-Api-Key"

_trial_key = APIKeyHeader(name=TRIAL_CREDENTIAL_HEADER, scheme_name="TrialApiKey", auto_error=False)


class NotAuthenticated(Exception):
    pass


def require_trial_key(
    container: ContainerDep, given: Annotated[str | None, Depends(_trial_key)]
) -> None:
    expected = container.settings.trial_credential
    if expected is None:
        return
    if not compare_digest((given or "").encode(), expected.get_secret_value().encode()):
        raise NotAuthenticated


UNAUTHORIZED: dict[int | str, dict[str, object]] = {
    401: {"model": ErrorResponse, "description": "Missing or wrong trial credential"}
}


def unauthorized_body() -> ErrorResponse:
    return ErrorResponse(
        code=ErrorCode.NOT_AUTHENTICATED,
        message=f"A valid {TRIAL_CREDENTIAL_HEADER} header is required.",
    )
