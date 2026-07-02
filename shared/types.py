"""TrendForge AI — Shared type definitions and Pydantic models."""

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


# ── Enums ────────────────────────────────────────────────────


class Platform(StrEnum):
    """Social media and data platforms."""

    REDDIT = "reddit"
    INSTAGRAM = "instagram"
    PINTEREST = "pinterest"
    TIKTOK = "tiktok"
    GOOGLE_TRENDS = "google_trends"


class Sentiment(StrEnum):
    """Sentiment classification."""

    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    MIXED = "mixed"


class ProductCategory(StrEnum):
    """Fashion product categories."""

    APPAREL = "apparel"
    FOOTWEAR = "footwear"
    ACCESSORIES = "accessories"
    BAGS = "bags"
    JEWELRY = "jewelry"
    BEAUTY = "beauty"


class SalesChannel(StrEnum):
    """Sales channels."""

    ONLINE = "online"
    IN_STORE = "in_store"
    MARKETPLACE = "marketplace"
    WHOLESALE = "wholesale"


class ReturnReason(StrEnum):
    """Common return reasons."""

    SIZE_TOO_SMALL = "size_too_small"
    SIZE_TOO_LARGE = "size_too_large"
    NOT_AS_DESCRIBED = "not_as_described"
    QUALITY = "quality"
    CHANGED_MIND = "changed_mind"
    DEFECTIVE = "defective"
    WRONG_ITEM = "wrong_item"
    OTHER = "other"


# ── Shared Models ────────────────────────────────────────────


class TimestampMixin(BaseModel):
    """Mixin for created/updated timestamps."""

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class PaginationParams(BaseModel):
    """Standard pagination parameters."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=500)


class PaginatedResponse(BaseModel):
    """Standard paginated response wrapper."""

    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_prev: bool


class HealthCheck(BaseModel):
    """Health check response."""

    status: str = "ok"
    version: str = "0.1.0"
    environment: str = "development"


class CollectorStatus(BaseModel):
    """Status of a data collector."""

    name: str
    last_run_at: datetime | None = None
    last_success_at: datetime | None = None
    last_error: str | None = None
    records_collected: int = 0
    is_running: bool = False
