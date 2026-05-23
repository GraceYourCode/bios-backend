"""
==============================================================================
app/dependencies.py — Shared FastAPI Dependencies
==============================================================================

WHAT'S A "DEPENDENCY" IN FASTAPI?
    A function FastAPI calls before your route runs. Its return value gets
    injected into your route as a parameter.

    Common uses:
      - Get the database session
      - Verify the user is authenticated
      - Verify the user has the right role

EXAMPLE:
    @router.get("/me")
    async def me(current_user: User = Depends(get_current_user)):
        return current_user

    FastAPI sees `Depends(get_current_user)` and:
      1. Calls get_current_user()
      2. Passes the result as `current_user`
      3. If get_current_user raises an exception → returns error before route runs

WHY THIS PATTERN?
    - Reusable: every protected endpoint just adds Depends(get_current_user)
    - Composable: dependencies can depend on other dependencies
    - Testable: easy to override in tests
"""

from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import InvalidTokenError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User, UserRole
from app.services.auth_service import AuthService


# Re-export for convenience
DbSession = Annotated[AsyncSession, Depends(get_db)]


# ------------------------------------------------------------------------------
# Extract and verify the Bearer token from the Authorization header
# ------------------------------------------------------------------------------
async def get_current_user(
    db: DbSession,
    authorization: Annotated[str | None, Header()] = None,
) -> User:
    """
    Extracts the JWT from the Authorization header, validates it, and loads
    the corresponding user from the database.

    Use this on any endpoint that requires login:
        async def my_endpoint(user: User = Depends(get_current_user)):
            ...

    Returns:
        The authenticated User object.

    Raises:
        HTTPException 401 if the token is missing, invalid, or the user no
        longer exists.
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Expected format: "Bearer <token>"
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Authorization header format. Expected: 'Bearer <token>'",
        )

    token = parts[1]

    try:
        payload = decode_token(token, expected_type="access")
    except InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=e.message,
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = UUID(payload["sub"])

    auth_service = AuthService(db)
    user = await auth_service.get_user_by_id(user_id)

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )

    return user


# ------------------------------------------------------------------------------
# Role-based access control helpers
# ------------------------------------------------------------------------------
def require_role(*allowed_roles: str):
    """
    Factory that creates a dependency requiring a specific role.

    Usage:
        admin_only = require_role(UserRole.ADMIN)

        @router.delete("/users/{id}")
        async def delete_user(user: User = Depends(admin_only)):
            ...
    """

    async def _check_role(
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This action requires one of: {', '.join(allowed_roles)}",
            )
        return current_user

    return _check_role


# Common pre-built dependencies
require_admin = require_role(UserRole.ADMIN)


# Type alias for use in route signatures (cleaner than writing Depends() inline)
CurrentUser = Annotated[User, Depends(get_current_user)]
