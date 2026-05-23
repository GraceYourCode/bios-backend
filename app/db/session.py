"""
==============================================================================
app/db/session.py — Database Connection Management
==============================================================================

WHAT THIS FILE DOES:
    Manages the connection pool to PostgreSQL and provides sessions for each
    request.

WHY A CONNECTION POOL?
    Opening a new DB connection for every request is slow. A pool keeps a set
    of connections open and reuses them — much faster.

WHY ASYNC?
    FastAPI is async. While one request is waiting for the DB, another request
    can be processed. This dramatically increases throughput vs sync.

KEY CONCEPTS:
    - Engine: the connection pool manager (one per app)
    - Session: a single conversation with the database (one per request)
    - Base: the parent class all our ORM models inherit from
"""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


# ------------------------------------------------------------------------------
# The Engine — manages the connection pool
# ------------------------------------------------------------------------------
# pool_pre_ping: tests connections before using them (avoids "stale connection" errors)
# echo: logs all SQL statements (useful in dev, noisy in prod)
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    echo=settings.is_development,
    pool_size=10,        # Number of connections kept open
    max_overflow=20,     # Extra connections allowed during traffic spikes
)


# ------------------------------------------------------------------------------
# Session Factory — creates new sessions on demand
# ------------------------------------------------------------------------------
# expire_on_commit=False: ORM objects remain usable after commit (avoid extra queries)
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


# ------------------------------------------------------------------------------
# Base — parent class for all ORM models
# ------------------------------------------------------------------------------
# Every database table (User, Document, etc.) inherits from this.
# This is how SQLAlchemy knows which classes are tables.
class Base(DeclarativeBase):
    """Base class for all database models."""

    pass


# ------------------------------------------------------------------------------
# Dependency: get_db — used in API routes
# ------------------------------------------------------------------------------
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Yields a database session for the lifetime of a request.

    Usage in a FastAPI route:
        @router.get("/items")
        async def list_items(db: AsyncSession = Depends(get_db)):
            ...

    The session is automatically closed after the request completes,
    even if an exception is raised.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            # If anything goes wrong, roll back any pending changes
            await session.rollback()
            raise
        finally:
            await session.close()
