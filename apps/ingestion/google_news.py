"""TrendForge AI — Google News collector.

Fetches fashion news from Google News RSS feeds across multiple
regions and languages. No API key required.

Google News provides aggregated news from thousands of publishers
worldwide, making it an excellent source for fashion trend signals.
"""

import hashlib
import re
from collections.abc import Sequence
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote

import feedparser
import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.ingestion.base import DataCollector
from apps.warehouse.models.social import SocialPost
from shared.exceptions import DataValidationError
from shared.logging import get_logger

logger = get_logger(__name__)

# Google News RSS base URL
GNEWS_BASE = "https://news.google.com/rss/search"

# Fashion queries across multiple angles
FASHION_NEWS_QUERIES = [
    # General fashion
    "fashion",
    "fashion trend",
    "fashion week",
    "runway show",
    # Luxury
    "luxury fashion",
    "luxury brand",
    # Segments
    "streetwear",
    "sustainable fashion",
    "fast fashion",
    # Specific topics
    "fashion designer",
    "fashion collection",
    "fashion retail",
    "fashion technology",
    # Business
    "fashion brand",
    "fashion industry",
    "apparel industry",
    # Seasonal
    "spring fashion",
    "summer fashion",
    "fall fashion",
    "winter fashion",
]

# Regions for localized fashion news
NEWS_REGIONS = [
    ("US", "en-US"),
    ("GB", "en-GB"),
    ("FR", "fr-FR"),
    ("IT", "it-IT"),
    ("JP", "ja-JP"),
]


def _clean_html(text: str) -> str:
    """Strip HTML tags from text."""
    return re.compile(r"<.*?>").sub("", text).strip()


def _compute_news_id(feed_name: str, link: str) -> str:
    """Generate unique post ID."""
    content = f"{feed_name}:{link}"
    return f"gnews_{hashlib.sha256(content.encode()).hexdigest()[:16]}"


def _compute_sentiment(text: str) -> tuple[float, str]:
    """Compute VADER sentiment."""
    try:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        analyzer = SentimentIntensityAnalyzer()
        scores = analyzer.polarity_scores(text)
        compound = scores["compound"]
        if compound >= 0.05:
            return compound, "positive"
        elif compound <= -0.05:
            return compound, "negative"
        return compound, "neutral"
    except Exception:
        return 0.0, "neutral"


class GoogleNewsCollector(DataCollector):
    """Collects fashion news from Google News RSS feeds.

    Searches across multiple fashion queries and regions.
    No API key required — Google News RSS is publicly accessible.
    """

    name = "google_news"

    def __init__(
        self,
        queries: list[str] | None = None,
        regions: list[tuple[str, str]] | None = None,
        max_articles_per_query: int = 20,
    ) -> None:
        super().__init__()
        self.queries = queries or FASHION_NEWS_QUERIES
        self.regions = regions or NEWS_REGIONS
        self.max_articles = max_articles_per_query
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(30.0),
                follow_redirects=True,
                headers={
                    "User-Agent": (
                        "TrendForgeAI/0.1.0 News Reader "
                        "(fashion intelligence research)"
                    )
                },
            )
        return self._client

    async def collect(
        self, params: dict[str, Any] | None = None
    ) -> Sequence[dict[str, Any]]:
        """Fetch fashion news from Google News RSS."""
        params = params or {}
        queries = params.get("queries", self.queries)
        regions = params.get("regions", self.regions)
        max_articles = params.get("max_articles", self.max_articles)

        all_records: list[dict[str, Any]] = []
        client = await self._get_client()
        fetched_at = datetime.now(timezone.utc)

        for region_code, hl in regions:
            for query in queries:
                encoded_query = quote(query)
                url = (
                    f"{GNEWS_BASE}"
                    f"?q={encoded_query}"
                    f"&hl={hl}"
                    f"&ceid={region_code}:{hl.replace('-','')}"
                )

                try:
                    response = await client.get(url)
                    response.raise_for_status()
                    feed = feedparser.parse(response.text)

                    if feed.bozo and not feed.entries:
                        continue

                    articles_added = 0
                    for entry in feed.entries:
                        if articles_added >= max_articles:
                            break

                        title = entry.get("title", "").strip()
                        link = entry.get("link", "")

                        if not title or not link:
                            continue

                        # Google News source is embedded in the title sometimes
                        source = entry.get("source", {})
                        source_name = (
                            source.get("title", "Google News")
                            if isinstance(source, dict)
                            else "Google News"
                        )

                        summary = _clean_html(
                            entry.get("summary", "")
                            or entry.get("description", "")
                        )

                        # Published date
                        published = fetched_at
                        if hasattr(entry, "published_parsed") and entry.published_parsed:
                            published = datetime(
                                *entry.published_parsed[:6], tzinfo=timezone.utc
                            )

                        full_text = f"{title} {summary}"
                        sentiment_score, sentiment_label = _compute_sentiment(full_text)

                        record = {
                            "platform": "google_news",
                            "subreddit": f"{source_name} ({region_code})",
                            "post_id": _compute_news_id("gnews", link),
                            "title": title[:500],
                            "body": summary[:5000] if summary else "",
                            "url": link,
                            "author": source_name,
                            "score": 0,
                            "num_comments": 0,
                            "upvote_ratio": None,
                            "flair": f"{query}|{region_code}",
                            "created_utc": published,
                            "fetched_at": fetched_at,
                            "sentiment_score": sentiment_score,
                            "sentiment_label": sentiment_label,
                            "keywords": query,
                            "image_url": None,
                            "thumbnail_url": None,
                        }
                        all_records.append(record)
                        articles_added += 1

                    if articles_added > 0:
                        self.logger.debug(
                            f"Google News '{query}' ({region_code}): {articles_added} articles"
                        )

                except httpx.HTTPError as exc:
                    self.logger.warning(
                        f"HTTP error for '{query}' ({region_code}): {exc}"
                    )
                    continue
                except Exception as exc:
                    self.logger.warning(
                        f"Error for '{query}' ({region_code}): {exc}"
                    )
                    continue

                # Brief pause between queries
                import asyncio
                await asyncio.sleep(0.3)

        return all_records

    async def validate(
        self, data: Sequence[dict[str, Any]]
    ) -> Sequence[dict[str, Any]]:
        """Validate and deduplicate news articles."""
        if not data:
            raise DataValidationError("No Google News articles collected")

        validated: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        seen_titles: set[str] = set()

        for record in data:
            post_id = record.get("post_id", "")
            title = (record.get("title", "") or "").lower().strip()

            if post_id in seen_ids:
                continue
            # Also skip near-duplicate titles
            if title in seen_titles:
                continue
            if not record.get("title") or not record.get("url"):
                continue

            seen_ids.add(post_id)
            seen_titles.add(title)
            validated.append(record)

        self.logger.info(
            f"Validated {len(validated)}/{len(data)} news articles "
            f"({len(data) - len(validated)} duplicates/dropped)"
        )
        return validated

    async def save(
        self, records: Sequence[dict[str, Any]], session: AsyncSession
    ) -> int:
        """Save news articles to the database."""
        saved = 0
        for record in records:
            existing = await session.execute(
                select(SocialPost).where(SocialPost.post_id == record["post_id"])
            )
            if existing.scalar_one_or_none() is not None:
                continue

            post = SocialPost(**record)
            session.add(post)
            saved += 1

        self.logger.info(
            f"Saved {saved} articles, skipped {len(records) - saved} duplicates"
        )
        return saved
