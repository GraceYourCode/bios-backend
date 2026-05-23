"""
==============================================================================
app/core/security.py — Password Hashing & JWT Token Management
==============================================================================

WHAT'S IN HERE:
    1. Password hashing (bcrypt) — convert plaintext password to secure hash
    2. Password verification — check if plaintext matches a hash
    3. JWT creation — issue access and refresh tokens
    4. JWT verification — validate and decode tokens

SECURITY CONCEPTS EXPLAINED:

  BCRYPT (password hashing):
    - One-way: you can't reverse a hash to get the password
    - Slow on purpose: makes brute-force attacks expensive
    - Salted: same password produces different hashes for different users
    - Industry standard for password storage

  JWT (JSON Web Token):
    - A signed token containing user info (id, role, etc.)
    - Signature ensures it can't be tampered with
    - Self-contained: server doesn't need to look it up in a DB on every request
    - Has expiration to limit damage if stolen

  ACCESS vs REFRESH TOKENS:
    - Access token: short-lived (30 min), used to authorize API calls
    - Refresh token: long-lived (7 days), used to get new access tokens
    - This balances security (short access) with UX (no constant re-login)
"""

import bcrypt
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from uuid import UUID

from jose import JWTError, jwt

from app.config import settings
from app.core.exceptions import InvalidTokenError


# ------------------------------------------------------------------------------
# Password Hashing Setup
# ------------------------------------------------------------------------------
# bcrypt is the algorithm; we configure passlib to use it.
# "deprecated=auto" handles future hash migrations automatically.

def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed_bytes = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed_bytes.decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(
        plain_password.encode('utf-8'), 
        hashed_password.encode('utf-8')
    )

# ------------------------------------------------------------------------------
# JWT Token Generation
# ------------------------------------------------------------------------------
def _create_token(
    subject: str,
    token_type: str,
    expires_delta: timedelta,
    extra_claims: Optional[dict[str, Any]] = None,
) -> str:
    """
    Internal helper to create a signed JWT.

    Args:
        subject: The user identifier (we use user.id as a string)
        token_type: "access" or "refresh" — encoded in the token
        expires_delta: How long until this token expires
        extra_claims: Additional data to embed (role, org_id, etc.)

    Returns:
        A signed JWT string.
    """
    now = datetime.now(timezone.utc)
    expire = now + expires_delta

    payload: dict[str, Any] = {
        "sub": subject,            # "subject" — standard JWT claim
        "iat": now,                # "issued at" — standard JWT claim
        "exp": expire,             # "expiration" — standard JWT claim
        "type": token_type,        # Our custom claim to distinguish token types
    }

    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_access_token(
    user_id: UUID,
    role: str,
    organization_id: UUID,
) -> str:
    """Create a short-lived access token for API authorization."""
    return _create_token(
        subject=str(user_id),
        token_type="access",
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        extra_claims={
            "role": role,
            "org_id": str(organization_id),
        },
    )


def create_refresh_token(user_id: UUID) -> str:
    """Create a long-lived refresh token for getting new access tokens."""
    return _create_token(
        subject=str(user_id),
        token_type="refresh",
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )


# ------------------------------------------------------------------------------
# JWT Token Verification
# ------------------------------------------------------------------------------
def decode_token(token: str, expected_type: str = "access") -> dict[str, Any]:
    """
    Verify a JWT's signature, expiration, and type. Return its payload.

    Raises InvalidTokenError if:
      - Signature is invalid (tampered with)
      - Token has expired
      - Token type doesn't match expected (access vs refresh confusion)
      - Token is malformed

    This is the gate that protects every authenticated endpoint.
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
    except JWTError as e:
        raise InvalidTokenError(f"Token decode failed: {str(e)}")

    # Verify token type — prevents using a refresh token as an access token
    if payload.get("type") != expected_type:
        raise InvalidTokenError(
            f"Expected {expected_type} token, got {payload.get('type')}"
        )

    return payload
