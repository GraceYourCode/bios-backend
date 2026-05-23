"""
==============================================================================
app/core/exceptions.py — Custom Exception Hierarchy
==============================================================================

WHY CUSTOM EXCEPTIONS?
    Built-in Python exceptions (ValueError, KeyError) are generic.
    Custom exceptions let us:
      - Map specific errors to specific HTTP status codes
      - Add context (error_code, details) for the frontend
      - Make code self-documenting (raise UserNotFound() vs ValueError("user not found"))

USAGE:
    raise UserNotFoundError("No user with that email")

    FastAPI exception handlers (in main.py) catch these and return JSON.
"""

from typing import Any, Optional


class BIOSException(Exception):
    """Base class for all BIOS application exceptions."""

    status_code: int = 500
    error_code: str = "internal_error"
    message: str = "An internal error occurred"

    def __init__(
        self,
        message: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ):
        self.message = message or self.message
        self.details = details or {}
        super().__init__(self.message)


# ------------------------------------------------------------------------------
# Authentication errors (401)
# ------------------------------------------------------------------------------
class AuthenticationError(BIOSException):
    status_code = 401
    error_code = "authentication_failed"
    message = "Authentication failed"


class InvalidCredentialsError(AuthenticationError):
    error_code = "invalid_credentials"
    message = "Invalid email or password"


class InvalidTokenError(AuthenticationError):
    error_code = "invalid_token"
    message = "Invalid or expired token"


# ------------------------------------------------------------------------------
# Authorization errors (403)
# ------------------------------------------------------------------------------
class AuthorizationError(BIOSException):
    status_code = 403
    error_code = "authorization_failed"
    message = "You don't have permission to perform this action"


# ------------------------------------------------------------------------------
# Resource errors (404)
# ------------------------------------------------------------------------------
class NotFoundError(BIOSException):
    status_code = 404
    error_code = "not_found"
    message = "Resource not found"


class UserNotFoundError(NotFoundError):
    error_code = "user_not_found"
    message = "User not found"


# ------------------------------------------------------------------------------
# Validation errors (400)
# ------------------------------------------------------------------------------
class ValidationError(BIOSException):
    status_code = 400
    error_code = "validation_error"
    message = "Validation failed"


class EmailAlreadyExistsError(ValidationError):
    status_code = 409
    error_code = "email_already_exists"
    message = "An account with this email already exists"
