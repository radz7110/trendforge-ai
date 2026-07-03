"""TrendForge AI — Trend signal model for Google Trends data."""

from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from apps.warehouse.models.base import BaseModel


class TrendSignal(BaseModel):
    """Google Trends data point for a keyword on a specific date in a region."""

    __tablename__ = "trend_signals"
    __table_args__ = (
        UniqueConstraint("keyword", "date", "region", name="uq_trend_signal_kw_date_region"),
    )

    keyword: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    region: Mapped[str] = mapped_column(String(100), nullable=False, default="worldwide")
    interest_score: Mapped[float] = mapped_column(Float, nullable=False)
    category: Mapped[str | None] = mapped_column(String(255), nullable=True)
    related_queries: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON string
    related_topics: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON string
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source: Mapped[str] = mapped_column(
        String(50), nullable=False, default="google_trends"
    )

    def __repr__(self) -> str:
        return (
            f"TrendSignal(keyword={self.keyword!r}, date={self.date}, "
            f"score={self.interest_score}, region={self.region!r})"
        )
