"""TrendForge AI — Database engine, session factory, and utilities."""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from shared.config import settings
from shared.logging import get_logger

logger = get_logger(__name__)

# ── Engine ───────────────────────────────────────────────────

engine = create_async_engine(
    settings.database_url,
    echo=settings.app_env == "development",
    future=True,
)

# ── Session Factory ──────────────────────────────────────────

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# ── Declarative Base ─────────────────────────────────────────


class Base(DeclarativeBase):
    """Base for all SQLAlchemy ORM models."""

    pass


# ── Dependency ───────────────────────────────────────────────


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency: yields a database session per request."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            logger.exception("Database session rolled back due to error")
            raise


# ── Utilities ────────────────────────────────────────────────


async def init_db() -> None:
    """Create all tables. Use only for development — prefer Alembic migrations."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created")


async def close_db() -> None:
    """Dispose the database engine."""
    await engine.dispose()
    logger.info("Database engine disposed")
