"""
==============================================================================
app/main.py — FastAPI Application Entry Point
==============================================================================

WHAT THIS FILE DOES (in order):
    1. Creates the FastAPI app instance
    2. Configures CORS (which frontends can call this API)
    3. Registers global exception handlers (turn errors into JSON)
    4. Registers all API routes
    5. Defines startup/shutdown lifecycle events
    6. Provides a health check endpoint

WHY ASYNC LIFESPAN?
    The `lifespan` context manager handles startup AND shutdown logic.
    Anything before `yield` runs at startup; anything after runs at shutdown.
    This is the modern replacement for @app.on_event("startup").
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from app.api.v1.router import api_router
from app.config import settings
from app.core.exceptions import BIOSException


# ------------------------------------------------------------------------------
# Lifespan — runs at app startup and shutdown
# ------------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage the app's lifecycle. Runs once at start and once at shutdown."""
    # ----- STARTUP -----
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")

    yield

    # ----- SHUTDOWN -----
    logger.info(f"Shutting down {settings.APP_NAME}")


# ------------------------------------------------------------------------------
# Create the FastAPI application
# ------------------------------------------------------------------------------
app = FastAPI(
    title=settings.APP_NAME,
    description=settings.APP_DESCRIPTION,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    # Auto-generated docs will appear at these URLs:
    docs_url="/docs",            # Swagger UI — interactive API explorer
    redoc_url="/redoc",          # ReDoc — alternative documentation view
    openapi_url="/openapi.json", # Machine-readable API spec
)


# ------------------------------------------------------------------------------
# CORS Middleware — controls which origins can call this API
# ------------------------------------------------------------------------------
# Without this, browsers block frontend-to-backend calls in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ------------------------------------------------------------------------------
# Global Exception Handlers
# ------------------------------------------------------------------------------
# Convert our custom exceptions into consistent JSON responses.
@app.exception_handler(BIOSException)
async def handle_bios_exception(request: Request, exc: BIOSException) -> JSONResponse:
    """All BIOS exceptions return JSON with consistent shape."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.error_code,
                "message": exc.message,
                "details": exc.details,
            }
        },
    )


@app.exception_handler(Exception)
async def handle_unexpected_exception(
    request: Request, exc: Exception
) -> JSONResponse:
    """Catch-all for unexpected errors. Don't leak internals in production."""
    logger.exception(f"Unhandled exception on {request.url}: {exc}")

    # In development, return the actual error message for debugging
    # In production, return a generic message
    message = str(exc) if settings.is_development else "An unexpected error occurred"

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": "internal_error",
                "message": message,
            }
        },
    )


# ------------------------------------------------------------------------------
# Register API Routes
# ------------------------------------------------------------------------------
app.include_router(api_router)


# ------------------------------------------------------------------------------
# Health Check Endpoints
# ------------------------------------------------------------------------------
@app.get("/", tags=["Health"])
async def root() -> dict:
    """Root endpoint — useful sanity check that the API is running."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "operational",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """
    Health check endpoint.

    Used by:
      - Docker healthchecks
      - Kubernetes liveness/readiness probes
      - Load balancers
      - Uptime monitoring
    """
    return {"status": "healthy"}
