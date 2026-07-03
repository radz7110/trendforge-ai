"""TrendForge AI — arXiv research paper collector.

Fetches fashion-related AI/ML research papers from arXiv.
Free API, no authentication required.

Relevant categories:
- cs.CV (Computer Vision) — fashion recognition, virtual try-on
- cs.CL (Computation & Language) — fashion NLP, trend detection
- cs.LG (Machine Learning) — fashion forecasting, recommendation systems
- stat.AP (Applications) — fashion statistics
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

# arXiv API — free, no auth
ARXIV_API_URL = "https://export.arxiv.org/api/query"

# Fashion-related search queries for arXiv
FASHION_ARXIV_QUERIES = [
    "fashion AND computer vision",
    "fashion AND machine learning",
    "fashion AND neural network",
    "fashion AND recommendation system",
    "virtual try-on AND clothing",
    "fashion AND image generation",
    "apparel AND deep learning",
    "textile AND AI",
    "fashion AND natural language processing",
    "fashion AND trend prediction",
    "sustainable fashion AND technology",
    "fashion AND retrieval",
    "garment AND reconstruction",
    "fashion AND diffusion model",
]


def _clean_html(text: str) -> str:
    """Strip HTML tags from text."""
    return re.compile(r"<.*?>").sub("", text).strip()


def _compute_paper_id(arxiv_id: str) -> str:
    """Generate unique post ID from arXiv ID."""
    return f"arxiv_{arxiv_id}"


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


class ArxivCollector(DataCollector):
    """Collects fashion AI research papers from arXiv.

    Searches arXiv for computer vision, machine learning, and NLP
    papers related to fashion. No API key required.
    """

    name = "arxiv"

    def __init__(
        self,
        queries: list[str] | None = None,
        max_results_per_query: int = 15,
    ) -> None:
        super().__init__()
        self.queries = queries or FASHION_ARXIV_QUERIES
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
        """Fetch fashion AI papers from arXiv."""
        params = params or {}
        queries = params.get("queries", self.queries)
        max_results = params.get("max_results", self.max_results)

        all_records: list[dict[str, Any]] = []
        client = await self._get_client()
        fetched_at = datetime.now(timezone.utc)

        for query in queries:
            self.logger.debug(f"Searching arXiv: {query}")

            try:
                response = await client.get(
                    ARXIV_API_URL,
                    params={
                        "search_query": f"all:{query}",
                        "max_results": max_results,
                        "sortBy": "submittedDate",
                        "sortOrder": "descending",
                    },
                )
                response.raise_for_status()

                # Parse arXiv Atom XML response
                import xml.etree.ElementTree as ET

                ns = {
                    "atom": "http://www.w3.org/2005/Atom",
                    "arxiv": "http://arxiv.org/schemas/atom",
                }

                root = ET.fromstring(response.text)
                entries = root.findall("atom:entry", ns)

                for entry in entries:
                    title_el = entry.find("atom:title", ns)
                    summary_el = entry.find("atom:summary", ns)
                    id_el = entry.find("atom:id", ns)
                    published_el = entry.find("atom:published", ns)
                    authors = entry.findall("atom:author/atom:name", ns)
                    links = entry.findall("atom:link", ns)
                    categories = entry.findall("atom:category", ns)

                    title = (
                        _clean_html(title_el.text.strip())
                        if title_el is not None and title_el.text
                        else ""
                    )
                    summary = (
                        _clean_html(summary_el.text.strip())
                        if summary_el is not None and summary_el.text
                        else ""
                    )
                    arxiv_url = ""
                    for link in links:
                        if link.get("title") == "pdf":
                            arxiv_url = link.get("href", "")
                            break
                    if not arxiv_url:
                        arxiv_url = (
                            id_el.text.strip() if id_el is not None else ""
                        )

                    arxiv_id = ""
                    if id_el is not None and id_el.text:
                        # Extract ID from http://arxiv.org/abs/XXXX.XXXXX
                        arxiv_id = id_el.text.strip().split("/")[-1]

                    author_names = [a.text.strip() for a in authors if a.text]
                    cat_terms = [
                        c.get("term", "") for c in categories if c.get("term")
                    ]

                    # Parse published date
                    published = fetched_at
                    if published_el is not None and published_el.text:
                        try:
                            published = datetime.fromisoformat(
                                published_el.text.replace("Z", "+00:00")
                            )
                        except ValueError:
                            pass

                    # Sentiment on title + summary
                    full_text = f"{title} {summary}"
                    sentiment_score, sentiment_label = _compute_sentiment(full_text)

                    record = {
                        "platform": "arxiv",
                        "subreddit": "arXiv Fashion AI",
                        "post_id": _compute_paper_id(arxiv_id),
                        "title": title[:500],
                        "body": summary[:5000],
                        "url": arxiv_url,
                        "author": ", ".join(author_names[:5])
                        if author_names
                        else "Unknown",
                        "score": 0,
                        "num_comments": 0,
                        "upvote_ratio": None,
                        "flair": query.replace(" ", "_")[:100],
                        "created_utc": published,
                        "fetched_at": fetched_at,
                        "sentiment_score": sentiment_score,
                        "sentiment_label": sentiment_label,
                        "keywords": ",".join(cat_terms) if cat_terms else None,
                        "image_url": None,
                        "thumbnail_url": None,
                    }
                    all_records.append(record)

                self.logger.info(
                    f"arXiv '{query}': {len(entries)} papers"
                )

                # Be respectful to arXiv API
                import asyncio
                await asyncio.sleep(1.0)

            except httpx.HTTPError as exc:
                self.logger.error(
                    f"HTTP error searching arXiv '{query}': {exc}"
                )
                continue
            except Exception as exc:
                self.logger.error(f"Error searching arXiv '{query}': {exc}")
                continue

        return all_records

    async def validate(
        self, data: Sequence[dict[str, Any]]
    ) -> Sequence[dict[str, Any]]:
        """Validate and deduplicate arXiv papers."""
        if not data:
            raise DataValidationError("No arXiv papers collected")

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
            f"Validated {len(validated)}/{len(data)} arXiv papers "
            f"({len(data) - len(validated)} duplicates/dropped)"
        )
        return validated

    async def save(
        self, records: Sequence[dict[str, Any]], session: AsyncSession
    ) -> int:
        """Save arXiv papers to the database."""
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
            f"Saved {saved} papers, "
            f"skipped {len(records) - saved} duplicates"
        )
        return saved
