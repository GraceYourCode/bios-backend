"""
Models package.

CRITICAL: Every model must be imported here so SQLAlchemy and Alembic
can detect them when generating migrations.

If you create a new model and forget to import it here, Alembic won't
know it exists and won't create its table.
"""

from app.models.base import BaseModel, TimestampMixin
from app.models.organization import Organization
from app.models.user import User, UserRole

__all__ = [
    "BaseModel",
    "TimestampMixin",
    "Organization",
    "User",
    "UserRole",
]
