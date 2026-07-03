"""TrendForge AI — RSS Feed collector.

Collects fashion articles from public RSS feeds.
No API key required — RSS feeds are publicly accessible.

Sources: Vogue, Hypebeast, Highsnobiety, WWD, Fashionista,
         Business of Fashion, Refinery29, Who What Wear, etc.
"""

import hashlib
import re
from collections.abc import Sequence
from datetime import datetime, timezone
from typing import Any

import feedparser
import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.ingestion.base import DataCollector
from apps.warehouse.models.social import SocialPost
from shared.exceptions import DataValidationError
from shared.logging import get_logger

logger = get_logger(__name__)

# Fashion RSS feeds — all public, no auth required
FASHION_RSS_FEEDS = [
    {
        "name": "Vogue",
        "url": "https://www.vogue.com/feed/rss",
        "category": "high_fashion",
    },
    {
        "name": "Hypebeast",
        "url": "https://hypebeast.com/feed",
        "category": "streetwear",
    },
    {
        "name": "Highsnobiety",
        "url": "https://www.highsnobiety.com/feeds/rss",
        "category": "streetwear",
    },
    {
        "name": "WWD",
        "url": "https://wwd.com/feed/",
        "category": "industry_news",
    },
    {
        "name": "Fashionista",
        "url": "https://fashionista.com/.rss/feed/28e21eb8-20ac-4617-a448-e845081591ca.xml",
        "category": "industry_news",
    },
    {
        "name": "Business of Fashion",
        "url": "https://www.businessoffashion.com/arc/outboundfeeds/rss/?outputType=xml",
        "category": "industry_news",
    },
    {
        "name": "Who What Wear",
        "url": "https://www.whowhatwear.com/feed",
        "category": "trends",
    },
    {
        "name": "Fashion United",
        "url": "https://fashionunited.com/feed",
        "category": "industry_news",
    },
    {
        "name": "The Cut - Style",
        "url": "https://www.thecut.com/feed/style",
        "category": "lifestyle",
    },
    {
        "name": "Dazed Digital",
        "url": "https://www.dazeddigital.com/feed/rss",
        "category": "youth_culture",
    },
    {
        "name": "NSS Magazine",
        "url": "https://www.nssmag.com/en/feed",
        "category": "streetwear",
    },
]


def _clean_html(text: str) -> str:
    """Strip HTML tags from text."""
    clean = re.compile(r"<.*?>")
    return re.sub(clean, "", text).strip()


def _compute_post_id(feed_name: str, link: str) -> str:
    """Generate a unique post ID from feed name and link."""
    content = f"{feed_name}:{link}"
    return f"rss_{hashlib.sha256(content.encode()).hexdigest()[:16]}"


def _compute_sentiment(text: str) -> tuple[float, str]:
    """Compute VADER sentiment. Returns (compound_score, label)."""
    try:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

        analyzer = SentimentIntensityAnalyzer()
        scores = analyzer.polarity_scores(text)
        compound = scores["compound"]

        if compound >= 0.05:
            label = "positive"
        elif compound <= -0.05:
            label = "negative"
        else:
            label = "neutral"

        return compound, label
    except Exception:
        return 0.0, "neutral"


class RSSFeedCollector(DataCollector):
    """Collects fashion articles from public RSS feeds.

    No authentication required. Each RSS feed is fetched,
    parsed, and articles are stored with NLP sentiment analysis.
    """

    name = "rss_feeds"

    def __init__(
        self,
        feeds: list[dict[str, str]] | None = None,
        max_articles_per_feed: int = 30,
    ) -> None:
        super().__init__()
        self.feeds = feeds or FASHION_RSS_FEEDS
        self.max_articles = max_articles_per_feed
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Lazy-initialize HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(30.0),
                follow_redirects=True,
                headers={
                    "User-Agent": (
                        "TrendForgeAI/0.1.0 RSS Reader "
                        "(fashion intelligence research)"
                    )
                },
            )
        return self._client

    async def collect(
        self, params: dict[str, Any] | None = None
    ) -> Sequence[dict[str, Any]]:
        """Fetch articles from all configured RSS feeds."""
        params = params or {}
        feeds = params.get("feeds", self.feeds)
        max_articles = params.get("max_articles_per_feed", self.max_articles)

        all_records: list[dict[str, Any]] = []
        client = await self._get_client()
        fetched_at = datetime.now(timezone.utc)

        for feed_info in feeds:
            feed_name = feed_info["name"]
            feed_url = feed_info["url"]
            category = feed_info.get("category", "fashion")

            self.logger.info(f"Fetching RSS: {feed_name} ({feed_url})")

            try:
                response = await client.get(feed_url)
                response.raise_for_status()

                # Parse the RSS/Atom feed
                feed = feedparser.parse(response.text)

                if feed.bozo and not feed.entries:
                    self.logger.warning(
                        f"Failed to parse feed {feed_name}: {feed.bozo_exception}"
                    )
                    continue

                articles_added = 0
                for entry in feed.entries:
                    if articles_added >= max_articles:
                        break

                    title = entry.get("title", "").strip()
                    link = entry.get("link", "")
                    summary = _clean_html(entry.get("summary", "") or entry.get("description", ""))
                    author = entry.get("author", feed_name)

                    # Parse published date
                    published = None
                    if hasattr(entry, "published_parsed") and entry.published_parsed:
                        published = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
                    elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
                        published = datetime(*entry.updated_parsed[:6], tzinfo=timezone.utc)
                    else:
                        published = fetched_at

                    # Full text for sentiment
                    full_text = f"{title} {summary}"
                    sentiment_score, sentiment_label = _compute_sentiment(full_text)

                    # Extract keywords from tags/categories
                    tags = []
                    if hasattr(entry, "tags"):
                        for tag in entry.tags:
                            tag_term = tag.get("term", "")
                            if tag_term:
                                tags.append(tag_term)

                    # Get image if available
                    image_url = None
                    if hasattr(entry, "media_content") and entry.media_content:
                        image_url = entry.media_content[0].get("url")
                    elif hasattr(entry, "links"):
                        for link_obj in entry.links:
                            if link_obj.get("type", "").startswith("image"):
                                image_url = link_obj.get("href")
                                break

                    record = {
                        "platform": "rss",
                        "subreddit": feed_name,
                        "post_id": _compute_post_id(feed_name, link),
                        "title": title[:500],
                        "body": summary[:5000] if summary else "",
                        "url": link,
                        "author": author,
                        "score": 0,  # RSS feeds don't have scores
                        "num_comments": 0,
                        "upvote_ratio": None,
                        "flair": category,
                        "created_utc": published,
                        "fetched_at": fetched_at,
                        "sentiment_score": sentiment_score,
                        "sentiment_label": sentiment_label,
                        "keywords": ",".join(tags) if tags else None,
                        "image_url": image_url,
                        "thumbnail_url": image_url,
                    }

                    all_records.append(record)
                    articles_added += 1

                self.logger.info(
                    f"{feed_name}: collected {articles_added} articles"
                )

            except httpx.HTTPError as exc:
                self.logger.error(f"HTTP error fetching {feed_name}: {exc}")
                continue
            except Exception as exc:
                self.logger.error(f"Error fetching {feed_name}: {exc}")
                continue

        return all_records

    async def validate(
        self, data: Sequence[dict[str, Any]]
    ) -> Sequence[dict[str, Any]]:
        """Validate and deduplicate RSS articles."""
        if not data:
            raise DataValidationError("No RSS articles collected")

        validated: list[dict[str, Any]] = []
        seen_ids: set[str] = set()

        for record in data:
            post_id = record.get("post_id", "")

            # Skip duplicates within this batch
            if post_id in seen_ids:
                continue

            # Required fields
            if not record.get("title") or not record.get("url"):
                continue

            seen_ids.add(post_id)
            validated.append(record)

        self.logger.info(
            f"Validated {len(validated)}/{len(data)} articles "
            f"({len(data) - len(validated)} duplicates/dropped)"
        )
        return validated

    async def save(
        self, records: Sequence[dict[str, Any]], session: AsyncSession
    ) -> int:
        """Save RSS articles to the database."""
        saved = 0
        for record in records:
            # Check if this article already exists
            existing = await session.execute(
                select(SocialPost).where(SocialPost.post_id == record["post_id"])
            )
            if existing.scalar_one_or_none() is not None:
                continue

            post = SocialPost(**record)
            session.add(post)
            saved += 1

        self.logger.info(
            f"Saved {saved} articles, "
            f"skipped {len(records) - saved} duplicates"
        )
        return saved
