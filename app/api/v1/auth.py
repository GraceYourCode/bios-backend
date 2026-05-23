"""
==============================================================================
app/api/v1/auth.py — Authentication HTTP Endpoints
==============================================================================

WHAT BELONGS HERE:
    Only HTTP concerns — request validation, status codes, response shapes.
    All actual logic lives in app/services/auth_service.py.

ENDPOINTS:
    POST /api/v1/auth/register   → Create new account
    POST /api/v1/auth/login      → Get tokens
    POST /api/v1/auth/refresh    → Renew access token
    GET  /api/v1/auth/me         → Get current user info
"""

from fastapi import APIRouter, status

from app.dependencies import CurrentUser, DbSession
from app.schemas.auth import (
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user and organization",
)
async def register(data: RegisterRequest, db: DbSession) -> RegisterResponse:
    """
    Create a new user account. The user automatically becomes the admin of
    a newly created organization.
    """
    service = AuthService(db)
    user, access_token, refresh_token = await service.register(data)

    return RegisterResponse(
        user=UserResponse.model_validate(user),
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=service.access_token_lifetime_seconds(),
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in with email and password",
)
async def login(data: LoginRequest, db: DbSession) -> TokenResponse:
    """Authenticate and receive access + refresh tokens."""
    service = AuthService(db)
    _user, access_token, refresh_token = await service.login(data)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=service.access_token_lifetime_seconds(),
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Exchange refresh token for new access token",
)
async def refresh(data: RefreshTokenRequest, db: DbSession) -> TokenResponse:
    """
    Use a refresh token to get a new access token without re-entering
    credentials.
    """
    service = AuthService(db)
    _user, access_token, refresh_token = await service.refresh_access_token(
        data.refresh_token,
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=service.access_token_lifetime_seconds(),
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the currently authenticated user",
)
async def get_me(current_user: CurrentUser) -> UserResponse:
    """Return information about the currently logged-in user."""
    return UserResponse.model_validate(current_user)
