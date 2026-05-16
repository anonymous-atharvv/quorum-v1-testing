"""Quorum Exceptions — structured error handling."""

from fastapi import HTTPException, status


class QuorumException(HTTPException):
    """Base exception for all Quorum API errors."""

    def __init__(
        self, code: str, message: str, status_code: int = 400, details: dict | None = None
    ):
        super().__init__(
            status_code=status_code,
            detail={"error": {"code": code, "message": message, "details": details or {}}},
        )


class NotFoundError(QuorumException):
    def __init__(self, resource: str, resource_id: str):
        super().__init__(
            code=f"{resource.upper()}_NOT_FOUND",
            message=f"No {resource} found with ID {resource_id} in your organization",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ForbiddenError(QuorumException):
    def __init__(self, message: str = "You do not have permission to perform this action"):
        super().__init__(code="FORBIDDEN", message=message, status_code=status.HTTP_403_FORBIDDEN)


class ConflictError(QuorumException):
    def __init__(self, message: str):
        super().__init__(code="CONFLICT", message=message, status_code=status.HTTP_409_CONFLICT)


class ValidationError(QuorumException):
    def __init__(self, message: str, details: dict | None = None):
        super().__init__(
            code="VALIDATION_ERROR",
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details=details,
        )


class RateLimitError(QuorumException):
    def __init__(self):
        super().__init__(
            code="RATE_LIMIT_EXCEEDED",
            message="Too many requests. Please try again later.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )


class InsufficientResponsesError(QuorumException):
    def __init__(self, response_rate: float):
        super().__init__(
            code="INSUFFICIENT_RESPONSES",
            message=f"Survey response rate ({response_rate:.0%}) is below the minimum threshold for generating a tension map.",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details={"response_rate": response_rate, "minimum_required": 0.30},
        )
