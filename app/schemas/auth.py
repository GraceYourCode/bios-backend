"""
==============================================================================
app/schemas/auth.py — Authentication Request/Response Shapes
==============================================================================

WHAT IS A "SCHEMA"?
    A Pydantic class that defines the shape of data going IN or OUT of the API.

    SQLAlchemy models = database tables
    Pydantic schemas  = API contracts

    They serve different purposes and should not be confused.

WHY SEPARATE THEM?
    - DB models have things you should never expose (password_hash)
    - API responses might combine data from multiple tables
    - Input validation rules differ from storage rules
    - Future-proofing: API contract can stay stable even if DB schema changes
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ------------------------------------------------------------------------------
# Input schemas (data the client sends to us)
# ------------------------------------------------------------------------------
class RegisterRequest(BaseModel):
    """What a user submits to create an account."""

    email: EmailStr  # Pydantic validates the email format automatically
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)
    organization_name: str = Field(min_length=1, max_length=255)


class LoginRequest(BaseModel):
    """What a user submits to log in."""

    email: EmailStr
    password: str


class RefreshTokenRequest(BaseModel):
    """What a client submits to exchange a refresh token for a new access token."""

    refresh_token: str


# ------------------------------------------------------------------------------
# Output schemas (data we send back to the client)
# ------------------------------------------------------------------------------
class TokenResponse(BaseModel):
    """Response when login or token refresh succeeds."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # Standard for JWT
    expires_in: int  # Seconds until access_token expires


class UserResponse(BaseModel):
    """Safe user data to expose to the client. NEVER includes password_hash."""

    model_config = ConfigDict(from_attributes=True)  # Allow loading from ORM objects

    id: UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    is_verified: bool
    organization_id: UUID
    created_at: datetime


class RegisterResponse(BaseModel):
    """Response after successful registration."""

    user: UserResponse
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
