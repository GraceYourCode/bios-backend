"""
==============================================================================
app/services/auth_service.py — Authentication Business Logic
==============================================================================

WHAT BELONGS HERE:
    The "how" of authentication. NOT the HTTP layer (that's in api/).
    NOT the database layer (that's in models/). The orchestration layer.

EXAMPLE FLOW (register_user):
    1. Validate email doesn't already exist
    2. Create a new Organization
    3. Hash the password
    4. Create the User linked to that Organization
    5. Issue access and refresh tokens
    6. Return everything

The API route just calls service.register_user() — it doesn't care HOW
that happens. This separation makes the code testable and replaceable.
"""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import (
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    UserNotFoundError,
)
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.schemas.auth import LoginRequest, RegisterRequest


class AuthService:
    """Handles registration, login, and token operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    # --------------------------------------------------------------------------
    # Registration
    # --------------------------------------------------------------------------
    async def register(self, data: RegisterRequest) -> tuple[User, str, str]:
        """
        Create a new user and organization.

        Returns:
            Tuple of (user, access_token, refresh_token)
        """
        # 1. Check email isn't already taken
        existing = await self._get_user_by_email(data.email)
        if existing:
            raise EmailAlreadyExistsError()

        # 2. Create organization (the first user becomes admin of their org)
        organization = Organization(name=data.organization_name)
        self.db.add(organization)
        await self.db.flush()  # flush() assigns the ID without committing

        # 3. Create user
        user = User(
            email=data.email,
            full_name=data.full_name,
            password_hash=hash_password(data.password),
            role=UserRole.ADMIN,  # First user in an org is the admin
            organization_id=organization.id,
            is_active=True,
            is_verified=False,  # Email verification can be added later
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)

        # 4. Issue tokens
        access_token = create_access_token(
            user_id=user.id,
            role=user.role,
            organization_id=user.organization_id,
        )
        refresh_token = create_refresh_token(user_id=user.id)

        return user, access_token, refresh_token

    # --------------------------------------------------------------------------
    # Login
    # --------------------------------------------------------------------------
    async def login(self, data: LoginRequest) -> tuple[User, str, str]:
        """
        Authenticate a user and issue tokens.

        Returns:
            Tuple of (user, access_token, refresh_token)
        """
        user = await self._get_user_by_email(data.email)

        # IMPORTANT: We give the same error for "user doesn't exist" and
        # "wrong password" — leaking which one is true helps attackers
        # enumerate valid emails.
        if not user or not verify_password(data.password, user.password_hash):
            raise InvalidCredentialsError()

        if not user.is_active:
            raise InvalidCredentialsError("Account is disabled")

        access_token = create_access_token(
            user_id=user.id,
            role=user.role,
            organization_id=user.organization_id,
        )
        refresh_token = create_refresh_token(user_id=user.id)

        return user, access_token, refresh_token

    # --------------------------------------------------------------------------
    # Refresh
    # --------------------------------------------------------------------------
    async def refresh_access_token(self, refresh_token: str) -> tuple[User, str, str]:
        """Exchange a refresh token for a new access token (and new refresh token)."""
        payload = decode_token(refresh_token, expected_type="refresh")
        user_id = UUID(payload["sub"])

        user = await self.db.get(User, user_id)
        if not user or not user.is_active:
            raise InvalidCredentialsError()

        new_access = create_access_token(
            user_id=user.id,
            role=user.role,
            organization_id=user.organization_id,
        )
        new_refresh = create_refresh_token(user_id=user.id)

        return user, new_access, new_refresh

    # --------------------------------------------------------------------------
    # Helpers
    # --------------------------------------------------------------------------
    async def _get_user_by_email(self, email: str) -> User | None:
        """Lookup a user by email (returns None if not found)."""
        result = await self.db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: UUID) -> User:
        """Lookup a user by ID, raising if not found."""
        user = await self.db.get(User, user_id)
        if not user:
            raise UserNotFoundError()
        return user

    @staticmethod
    def access_token_lifetime_seconds() -> int:
        """How long (in seconds) an access token is valid."""
        return settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
