"""TrendForge AI — Hacker News collector.

Fetches fashion and fashion-tech related posts from Hacker News
using the free Algolia HN Search API. No API key required.

The Algolia API is public, free, and has generous rate limits.
"""

import hashlib
import re
from collections.abc import Sequence
from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.ingestion.base import DataCollector
from apps.warehouse.models.social import SocialPost
from shared.exceptions import DataValidationError
from shared.logging import get_logger

logger = get_logger(__name__)

# Hacker News Algolia API — free, no auth
HN_SEARCH_URL = "https://hn.algolia.com/api/v1/search"

# Fashion and adjacent search queries
FASHION_QUERIES = [
    "fashion",
    "wearable tech",
    "streetwear",
    "sustainable fashion",
    "luxury fashion",
    "fashion AI",
    "fashion tech",
    "textile",
    "apparel",
    "sneaker",
    "fashion design",
    "digital fashion",
    "fashion ecommerce",
    "supply chain fashion",
    "retail technology",
]


def _clean_html(text: str) -> str:
    """Strip HTML tags from text."""
    return re.compile(r"<.*?>").sub("", text).strip()


def _compute_post_id(object_id: str) -> str:
    """Generate unique post ID from HN object ID."""
    return f"hn_{object_id}"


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


class HackerNewsCollector(DataCollector):
    """Collects fashion-related posts from Hacker News via the Algolia API.

    Searches Hacker News for fashion, wearables, textile tech,
    and retail technology posts. No API key required.
    """

    name = "hackernews"

    def __init__(
        self,
        queries: list[str] | None = None,
        max_results_per_query: int = 25,
    ) -> None:
        super().__init__()
        self.queries = queries or FASHION_QUERIES
        self.max_results = max_results_per_query
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(30.0),
                headers={"User-Agent": "TrendForgeAI/0.1.0"},
            )
        return self._client

    async def collect(
        self, params: dict[str, Any] | None = None
    ) -> Sequence[dict[str, Any]]:
        """Fetch Hacker News posts matching fashion queries."""
        params = params or {}
        queries = params.get("queries", self.queries)
        max_results = params.get("max_results", self.max_results)

        all_records: list[dict[str, Any]] = []
        client = await self._get_client()
        fetched_at = datetime.now(timezone.utc)

        for query in queries:
            self.logger.debug(f"Searching HN: {query}")

            try:
                response = await client.get(
                    HN_SEARCH_URL,
                    params={
                        "query": query,
                        "tags": "story",
                        "hitsPerPage": max_results,
                    },
                )
                response.raise_for_status()
                data = response.json()

                hits = data.get("hits", [])
                for hit in hits:
                    # Skip posts with no title or URL
                    story_url = hit.get("url") or hit.get("story_url", "")
                    if not hit.get("title") or not story_url:
                        continue

                    title = hit.get("title", "").strip()
                    object_id = hit.get("objectID", "")
                    author = hit.get("author", "unknown")
                    points = hit.get("points", 0)
                    num_comments = hit.get("num_comments", 0)

                    # Parse created date
                    created_ts = hit.get("created_at_i", 0)
                    created_utc = datetime.fromtimestamp(created_ts, tz=timezone.utc)

                    # Comment text for sentiment
                    comment_text = hit.get("comment_text", "") or ""
                    full_text = f"{title} {comment_text}"
                    sentiment_score, sentiment_label = _compute_sentiment(full_text)

                    # Tags
                    tags = hit.get("_tags", [])
                    keywords = ",".join(tags) if tags else None

                    record = {
                        "platform": "hackernews",
                        "subreddit": "Hacker News",
                        "post_id": _compute_post_id(object_id),
                        "title": title[:500],
                        "body": (comment_text or "")[:5000],
                        "url": story_url,
                        "author": author,
                        "score": points,
                        "num_comments": num_comments,
                        "upvote_ratio": None,
                        "flair": query.replace(" ", "_"),
                        "created_utc": created_utc,
                        "fetched_at": fetched_at,
                        "sentiment_score": sentiment_score,
                        "sentiment_label": sentiment_label,
                        "keywords": keywords,
                        "image_url": None,
                        "thumbnail_url": None,
                    }
                    all_records.append(record)

                self.logger.info(
                    f"HN '{query}': {len(hits)} results"
                )

                # Be nice to the API
                import asyncio
                await asyncio.sleep(0.5)

            except httpx.HTTPError as exc:
                self.logger.error(f"HTTP error searching HN '{query}': {exc}")
                continue
            except Exception as exc:
                self.logger.error(f"Error searching HN '{query}': {exc}")
                continue

        return all_records

    async def validate(
        self, data: Sequence[dict[str, Any]]
    ) -> Sequence[dict[str, Any]]:
        """Validate and deduplicate HN posts."""
        if not data:
            raise DataValidationError("No Hacker News posts collected")

        validated: list[dict[str, Any]] = []
        seen_ids: set[str] = set()

        for record in data:
            post_id = record.get("post_id", "")
            if post_id in seen_ids:
                continue
            if not record.get("title") or not record.get("url"):
                continue
            seen_ids.add(post_id)
            validated.append(record)

        self.logger.info(
            f"Validated {len(validated)}/{len(data)} HN posts "
            f"({len(data) - len(validated)} duplicates/dropped)"
        )
        return validated

    async def save(
        self, records: Sequence[dict[str, Any]], session: AsyncSession
    ) -> int:
        """Save HN posts to the database."""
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
            f"Saved {saved} HN posts, "
            f"skipped {len(records) - saved} duplicates"
        )
        return saved
