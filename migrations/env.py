"""
==============================================================================
migrations/env.py — Alembic Environment Configuration
==============================================================================

WHAT THIS DOES:
    Connects Alembic to:
      - Your database URL (from app settings)
      - Your SQLAlchemy models (so it can detect schema changes)

KEY CONCEPT: AUTOGENERATE
    When you run `alembic revision --autogenerate -m "..."`, Alembic compares
    your models to the live database schema and generates a migration file
    with the differences.

    For this to work, all models must be imported BEFORE Alembic introspects.
    That's what the `from app.models import *` line does below.
"""

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# Import settings to get the DB URL
from app.config import settings

# Import the Base metadata — this is what Alembic compares to the DB
from app.db.session import Base

# Import all models so they register with Base.metadata
# (without this, Alembic won't see new tables)
import app.models  # noqa: F401

# ------------------------------------------------------------------------------
# Alembic config
# ------------------------------------------------------------------------------
config = context.config

# Set the SQLAlchemy URL from our settings (instead of alembic.ini)
# Alembic needs the SYNC driver, so we convert asyncpg → psycopg2
sync_db_url = settings.DATABASE_URL.replace("+asyncpg", "+psycopg2")
config.set_main_option("sqlalchemy.url", sync_db_url)

# Configure Python logging from alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Target metadata = what we want the DB to look like
target_metadata = Base.metadata


# ------------------------------------------------------------------------------
# Offline mode — generates SQL without connecting to DB
# ------------------------------------------------------------------------------
def run_migrations_offline() -> None:
    """Run migrations without a live database connection."""
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


# ------------------------------------------------------------------------------
# Online mode — runs migrations against the live database
# ------------------------------------------------------------------------------
def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,             # Detect column type changes
        compare_server_default=True,   # Detect default value changes
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Connect to DB asynchronously and run migrations."""
    # Override URL to use async driver for the actual connection
    async_url = sync_db_url.replace("+psycopg2", "+asyncpg")
    connectable = async_engine_from_config(
        {"sqlalchemy.url": async_url},
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    asyncio.run(run_async_migrations())


# ------------------------------------------------------------------------------
# Dispatch
# ------------------------------------------------------------------------------
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
