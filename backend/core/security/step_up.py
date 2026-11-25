"""Step-up authentication hooks for sensitive administrative mutations."""

from rest_framework.request import Request

from core.errors.catalog import StepUpRequiredError


def verify_step_up_authorization(request: Request, action: str) -> None:
    """
    Validates step-up authorization header for high-impact actions (e.g. tenant suspension).

    Stub hook:
    - If request carries 'X-Step-Up-Token: invalid-step-up', raises StepUpRequiredError (403).
    - If request has 'X-Require-Step-Up: 1' but lacks a valid 'X-Step-Up-Token', raises 403.
    - Otherwise permits operation.
    """
    require_step_up = request.META.get("HTTP_X_REQUIRE_STEP_UP") == "1"
    token = request.META.get("HTTP_X_STEP_UP_TOKEN")

    if token == "invalid-step-up":  # noqa: S105
        raise StepUpRequiredError(detail="Step-up verification failed or token is invalid.")

    if require_step_up and (not token or token != "valid-step-up"):  # noqa: S105
        raise StepUpRequiredError(
            detail=f"Step-up verification token is required to perform '{action}'."
        )
