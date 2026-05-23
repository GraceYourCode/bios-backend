"""
==============================================================================
app/models/organization.py — Organization (Tenant) Model
==============================================================================

WHY ORGANIZATIONS?
    BIOS is multi-tenant: multiple customer companies use the same instance,
    but their data is strictly isolated. The "organization" is the unit of
    isolation.

    Every other entity (users, documents, entities) belongs to an organization.
    All queries filter by org_id to prevent data leakage between tenants.
"""

from typing import TYPE_CHECKING, List

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    # Avoids circular imports while preserving type hints
    from app.models.user import User


class Organization(BaseModel):
    """A tenant in the BIOS system. Each customer = one organization."""

    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False)

    # JSONB allows flexible per-org configuration without schema changes
    settings: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    # ---- Relationships ----
    # back_populates lets you traverse: user.organization or org.users
    users: Mapped[List["User"]] = relationship(
        "User",
        back_populates="organization",
        cascade="all, delete-orphan",  # Deleting an org deletes its users
    )

    def __repr__(self) -> str:
        return f"<Organization id={self.id} name={self.name!r}>"
