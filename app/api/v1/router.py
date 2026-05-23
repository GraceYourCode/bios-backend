"""
==============================================================================
app/api/v1/router.py — Combines All v1 Routes Into One Router
==============================================================================

WHY VERSIONED APIS?
    URLs like /api/v1/... let you introduce breaking changes in /api/v2/...
    without breaking existing clients. Critical for any public-facing API.

WHEN YOU ADD A NEW MODULE (documents.py, intelligence.py, etc.):
    1. Import its router here
    2. Include it below
    3. It's automatically registered
"""

from fastapi import APIRouter

from app.api.v1 import auth

api_router = APIRouter(prefix="/api/v1")

# Register all v1 route modules here
api_router.include_router(auth.router)

# Future modules will be added like:
# api_router.include_router(documents.router)
# api_router.include_router(intelligence.router)
# api_router.include_router(entities.router)
