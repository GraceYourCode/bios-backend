"""
==============================================================================
app/models/base.py — Common Base Model
==============================================================================

WHY THIS FILE EXISTS:
    Almost every table needs the same boilerplate columns:
      - id (primary key)
      - created_at (when this row was inserted)
      - updated_at (when this row was last modified)

    Instead of repeating these in every model, we define them once here.
    Every other model inherits from BaseModel.

DESIGN DECISION: UUID vs Integer IDs
    We use UUIDs (Universally Unique Identifiers) instead of auto-incrementing
    integers because:
      - Globally unique across all tables/databases (good for sharding)
      - Don't leak business info ("we have 47 users" via /users/47)
      - Safe to generate on the client without round-tripping to DB
      - Standard for modern APIs
"""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class TimestampMixin:
    """Adds created_at and updated_at to any model that inherits from it."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),  # Auto-updates when row is modified
        nullable=False,
    )


class BaseModel(Base, TimestampMixin):
    """
    Base for all application models.

    Provides:
      - UUID primary key
      - created_at / updated_at timestamps
    """

    __abstract__ = True  # SQLAlchemy: don't create a table for this class itself

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        nullable=False,
    )
