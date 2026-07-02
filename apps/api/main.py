"""TrendForge AI — FastAPI application factory and lifecycle management."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.routers import ingestion
from apps.warehouse.database import close_db
from shared.config import settings
from shared.logging import get_logger, setup_logging

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: startup and shutdown events."""
    # Startup
    setup_logging(settings.log_level)
    logger.info(
        f"Starting TrendForge AI API",
        environment=settings.app_env,
        host=settings.api_host,
        port=settings.api_port,
    )

    yield

    # Shutdown
    logger.info("Shutting down TrendForge AI API")
    await close_db()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="TrendForge AI",
        description="AI-Powered Fashion Intelligence Platform",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS — allow frontend dev server
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",  # Vite dev server
            "http://localhost:3000",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routers
    app.include_router(ingestion.router)
    app.include_router(ingestion.health_router)

    return app


# Application instance
app = create_app()
