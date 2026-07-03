"""TrendForge AI — Stack Exchange / Stack Overflow collector.

Fetches fashion-related questions from Stack Exchange sites
using the free Stack Exchange API. No API key required for
limited usage (300 requests/day without key).

Sites: Stack Overflow (fashion-tech), UX Stack Exchange (fashion UX),
       Data Science (fashion analytics)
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

# Stack Exchange API — free, no auth for low volume
SE_API = "https://api.stackexchange.com/2.3"

# Sites and queries relevant to fashion
STACK_SITES = [
    {
        "site": "stackoverflow",
        "queries": [
            "fashion MNIST",
            "fashion app development",
            "fashion API",
            "fashion recommendation",
            "clothing detection",
            "virtual try on",
            "fashion ecommerce",
            "garment",
            "textile",
        ],
    },
    {
        "site": "datascience",
        "queries": [
            "fashion",
            "clothing",
            "retail analytics",
            "trend prediction",
            "recommendation system clothing",
        ],
    },
    {
        "site": "ai",
        "queries": [
            "fashion",
            "clothing",
            "garment generation",
            "virtual try on",
            "fashion image generation",
        ],
    },
]


def _clean_html(text: str) -> str:
    return re.compile(r"<.*?>").sub("", text).strip()


def _compute_se_id(site: str, question_id: int) -> str:
    return f"se_{site}_{question_id}"


def _compute_sentiment(text: str) -> tuple[float, str]:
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


class StackExchangeCollector(DataCollector):
    """Collects fashion-related Q&A from Stack Exchange sites.

    Uses the free Stack Exchange API (no key needed for <300 req/day).
    Searches across Stack Overflow, Data Science, and AI sites.
    """

    name = "stackexchange"

    def __init__(
        self,
        sites: list[dict] | None = None,
        max_per_query: int = 15,
    ) -> None:
        super().__init__()
        self.sites = sites or STACK_SITES
        self.max_per_query = max_per_query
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
        """Fetch fashion-related questions from Stack Exchange."""
        params = params or {}
        sites = params.get("sites", self.sites)
        max_per = params.get("max_per_query", self.max_per_query)

        all_records: list[dict[str, Any]] = []
        client = await self._get_client()
        fetched_at = datetime.now(timezone.utc)

        for site_config in sites:
            site = site_config["site"]
            queries = site_config.get("queries", [])

            for query in queries:
                try:
                    response = await client.get(
                        f"{SE_API}/search/advanced",
                        params={
                            "site": site,
                            "q": query,
                            "pagesize": max_per,
                            "order": "desc",
                            "sort": "activity",
                            "filter": "withbody",
                        },
                    )
                    response.raise_for_status()
                    data = response.json()

                    items = data.get("items", [])
                    for item in items:
                        title = item.get("title", "").strip()
                        body = _clean_html(item.get("body", "") or "")
                        question_id = item.get("question_id", 0)
                        link = item.get("link", "")
                        owner = item.get("owner", {})
                        author = owner.get("display_name", "unknown") if owner else "unknown"
                        score = item.get("score", 0)
                        answer_count = item.get("answer_count", 0)
                        tags = item.get("tags", [])
                        created_date = datetime.fromtimestamp(
                            item.get("creation_date", 0), tz=timezone.utc
                        )

                        full_text = f"{title} {body}"
                        sentiment_score, sentiment_label = _compute_sentiment(full_text)

                        record = {
                            "platform": "stackexchange",
                            "subreddit": f"Stack Exchange: {site}",
                            "post_id": _compute_se_id(site, question_id),
                            "title": title[:500],
                            "body": body[:5000],
                            "url": link,
                            "author": author,
                            "score": score,
                            "num_comments": answer_count,
                            "upvote_ratio": None,
                            "flair": ",".join(tags[:5]) if tags else query,
                            "created_utc": created_date,
                            "fetched_at": fetched_at,
                            "sentiment_score": sentiment_score,
                            "sentiment_label": sentiment_label,
                            "keywords": ",".join(tags) if tags else None,
                            "image_url": None,
                            "thumbnail_url": None,
                        }
                        all_records.append(record)

                    if items:
                        self.logger.debug(
                            f"SE {site} '{query}': {len(items)} questions"
                        )

                except httpx.HTTPError as exc:
                    self.logger.warning(f"HTTP error SE {site} '{query}': {exc}")
                    continue
                except Exception as exc:
                    self.logger.warning(f"Error SE {site} '{query}': {exc}")
                    continue

                # Respect rate limits (30 req/sec with key, lower without)
                import asyncio
                await asyncio.sleep(1.0)

        return all_records

    async def validate(
        self, data: Sequence[dict[str, Any]]
    ) -> Sequence[dict[str, Any]]:
        """Validate and deduplicate Stack Exchange questions."""
        if not data:
            raise DataValidationError("No Stack Exchange questions collected")

        validated: list[dict[str, Any]] = []
        seen_ids: set[str] = set()

        for record in data:
            post_id = record.get("post_id", "")
            if post_id in seen_ids:
                continue
            if not record.get("title"):
                continue
            seen_ids.add(post_id)
            validated.append(record)

        self.logger.info(
            f"Validated {len(validated)}/{len(data)} SE questions"
        )
        return validated

    async def save(
        self, records: Sequence[dict[str, Any]], session: AsyncSession
    ) -> int:
        """Save Stack Exchange questions to the database."""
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
            f"Saved {saved} SE questions, skipped {len(records) - saved} duplicates"
        )
        return saved
