"""
==============================================================================
app/models/user.py — User Model
==============================================================================

DESIGN NOTES:

  - email is stored as CITEXT (case-insensitive). "John@x.com" and "john@x.com"
    are treated as the same email — avoids duplicate accounts via case.

  - We store password_hash, NEVER the password itself. Hashing is one-way:
    we can verify "is this the right password?" but cannot recover the original.

  - role is an enum-like field for RBAC (Role-Based Access Control).
    For Phase 1 we keep it simple: admin / analyst / viewer.

  - is_active lets us disable accounts without deleting them
    (preserves audit history).
"""

from typing import TYPE_CHECKING
from uuid import UUID as PyUUID

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.dialects.postgresql import CITEXT, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.organization import Organization


class UserRole:
    """Role constants — using a class instead of Enum for simplicity."""

    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"


class User(BaseModel):
    """A user account in BIOS."""

    __tablename__ = "users"

    # ---- Identity ----
    email: Mapped[str] = mapped_column(
        CITEXT,  # Case-insensitive text
        unique=True,
        index=True,
        nullable=False,
    )

    full_name: Mapped[str] = mapped_column(String(255), nullable=False)

    # ---- Authentication ----
    # NEVER store the plaintext password. This is the bcrypt hash.
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    # ---- Authorization ----
    role: Mapped[str] = mapped_column(
        String(32),
        default=UserRole.ANALYST,
        nullable=False,
    )

    # ---- Status ----
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # ---- Tenancy ----
    organization_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ---- Relationships ----
    organization: Mapped["Organization"] = relationship(
        "Organization",
        back_populates="users",
    )

    # ---- Helper methods ----
    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r} role={self.role}>"
