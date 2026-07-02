"""TrendForge AI — Social post model for Reddit and other platforms."""

from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from apps.warehouse.models.base import BaseModel


class SocialPost(BaseModel):
    """A social media post collected from Reddit (and later Instagram, TikTok, etc.)."""

    __tablename__ = "social_posts"

    platform: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    subreddit: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    post_id: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True, unique=True
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    body: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    author: Mapped[str | None] = mapped_column(String(255), nullable=True)
    score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    num_comments: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    upvote_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    flair: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # NLP precomputed fields
    sentiment_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    sentiment_label: Mapped[str | None] = mapped_column(String(20), nullable=True)
    keywords: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON array

    # Media
    image_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    thumbnail_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)

    def __repr__(self) -> str:
        return f"SocialPost(platform={self.platform!r}, subreddit={self.subreddit!r}, title={self.title[:50]!r})"
