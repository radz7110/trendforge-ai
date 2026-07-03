"""TrendForge AI — Reddit data collector.

Fetches posts and comments from fashion-related subreddits
using the PRAW (Python Reddit API Wrapper) library.

Requires Reddit API credentials (free):
    https://www.reddit.com/prefs/apps
    Create a "script" type application.
"""

from collections.abc import Sequence
from datetime import datetime
from typing import Any

from apps.ingestion.base import DataCollector
from shared.config import settings
from sqlalchemy.ext.asyncio import AsyncSession
from shared.exceptions import DataCollectionError, DataValidationError
from shared.logging import get_logger

logger = get_logger(__name__)

# Default fashion subreddits
DEFAULT_SUBREDDITS = [
    "streetwear",
    "femalefashionadvice",
    "malefashionadvice",
    "Sneakers",
    "fashion",
    "RawDenim",
    "ThriftStoreHauls",
    "FashionReps",
    "japanesestreetwear",
    "womensstreetwear",
    "TechWear",
    "SustainableFashion",
    "FrugalFemaleFashion",
    "FashionDesigner",
    "lesbianfashionadvice",
]

# Post limit per subreddit per run
POST_LIMIT = 50

# Number of top comments to fetch per high-engagement post
COMMENT_LIMIT = 10

# Minimum score to fetch comments for a post
COMMENT_THRESHOLD = 50


class RedditCollector(DataCollector):
    """Collects fashion-related posts and metadata from Reddit.

    Fetches:
    - Hot posts from each subreddit
    - Top posts from the past week and month
    - Comments on high-engagement posts (score >= COMMENT_THRESHOLD)
    - Basic NLP: VADER sentiment scoring
    """

    name = "reddit"

    def __init__(
        self,
        subreddits: list[str] | None = None,
        post_limit: int = POST_LIMIT,
        comment_threshold: int = COMMENT_THRESHOLD,
    ) -> None:
        super().__init__()
        self.subreddits = subreddits or DEFAULT_SUBREDDITS
        self.post_limit = post_limit
        self.comment_threshold = comment_threshold
        self._reddit = None

    def _get_reddit(self):
        """Lazy-initialize PRAW Reddit instance."""
        if self._reddit is None:
            import praw

            if not settings.reddit_client_id or not settings.reddit_client_secret:
                raise DataCollectionError(
                    "Reddit API credentials not configured. "
                    "Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET in .env"
                )

            self._reddit = praw.Reddit(
                client_id=settings.reddit_client_id,
                client_secret=settings.reddit_client_secret,
                user_agent=settings.reddit_user_agent,
            )
        return self._reddit

    async def collect(
        self, params: dict[str, Any] | None = None
    ) -> Sequence[dict[str, Any]]:
        """Collect posts from all configured subreddits."""
        params = params or {}
        subreddits = params.get("subreddits", self.subreddits)
        post_limit = params.get("post_limit", self.post_limit)
        sort_methods = params.get("sort_methods", ["hot", "top"])

        all_records: list[dict[str, Any]] = []
        reddit = self._get_reddit()

        for subreddit_name in subreddits:
            self.logger.info(f"Fetching r/{subreddit_name}")
            try:
                subreddit = reddit.subreddit(subreddit_name)
                posts_added = 0

                for sort_method in sort_methods:
                    if sort_method == "hot":
                        posts = subreddit.hot(limit=post_limit)
                    elif sort_method == "top":
                        posts = subreddit.top(time_filter="week", limit=post_limit)
                    elif sort_method == "new":
                        posts = subreddit.new(limit=post_limit)
                    elif sort_method == "rising":
                        posts = subreddit.rising(limit=post_limit)
                    else:
                        continue

                    for post in posts:
                        record = self._post_to_record(post, subreddit_name)
                        all_records.append(record)
                        posts_added += 1

                        # Fetch comments for high-engagement posts
                        if post.score >= self.comment_threshold:
                            comment_records = await self._fetch_comments(post)
                            all_records.extend(comment_records)

                self.logger.info(
                    f"r/{subreddit_name}: collected {posts_added} posts"
                )

            except Exception as exc:
                self.logger.error(f"Failed to fetch r/{subreddit_name}: {exc}")
                continue  # Continue with next subreddit

        return all_records

    def _post_to_record(self, post, subreddit_name: str) -> dict[str, Any]:
        """Convert a PRAW post to a standardized record dict."""
        # Compute VADER sentiment on title + body
        sentiment = self._compute_sentiment(
            f"{post.title} {post.selftext or ''}"
        )

        return {
            "platform": "reddit",
            "subreddit": subreddit_name,
            "post_id": f"reddit_{post.id}",
            "title": post.title[:500],
            "body": (post.selftext or "")[:5000],
            "url": f"https://reddit.com{post.permalink}",
            "author": str(post.author) if post.author else "[deleted]",
            "score": post.score,
            "num_comments": post.num_comments,
            "upvote_ratio": post.upvote_ratio,
            "flair": post.link_flair_text,
            "created_utc": datetime.utcfromtimestamp(post.created_utc),
            "fetched_at": datetime.utcnow(),
            "sentiment_score": sentiment["compound"],
            "sentiment_label": sentiment["label"],
            "keywords": None,  # Could add keyword extraction here
            "image_url": post.url if hasattr(post, "post_hint") and post.post_hint == "image" else None,
            "thumbnail_url": post.thumbnail if post.thumbnail not in ("self", "default", "nsfw") else None,
        }

    async def _fetch_comments(self, post) -> list[dict[str, Any]]:
        """Fetch top-level comments on a post as separate records."""
        records: list[dict[str, Any]] = []
        try:
            post.comments.replace_more(limit=0)
            for comment in post.comments[:COMMENT_LIMIT]:
                if not hasattr(comment, "body"):
                    continue
                sentiment = self._compute_sentiment(comment.body)
                records.append({
                    "platform": "reddit",
                    "subreddit": str(post.subreddit),
                    "post_id": f"reddit_comment_{comment.id}",
                    "title": f"Comment on: {post.title[:200]}",
                    "body": comment.body[:5000],
                    "url": f"https://reddit.com{post.permalink}{comment.id}/",
                    "author": str(comment.author) if comment.author else "[deleted]",
                    "score": comment.score,
                    "num_comments": 0,
                    "upvote_ratio": None,
                    "flair": None,
                    "created_utc": datetime.utcfromtimestamp(comment.created_utc),
                    "fetched_at": datetime.utcnow(),
                    "sentiment_score": sentiment["compound"],
                    "sentiment_label": sentiment["label"],
                    "keywords": None,
                    "image_url": None,
                    "thumbnail_url": None,
                })
        except Exception:
            pass  # Comments are best-effort
        return records

    def _compute_sentiment(self, text: str) -> dict[str, Any]:
        """Compute VADER sentiment on text. Returns compound score and label."""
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

            return {"compound": compound, "label": label}
        except Exception:
            return {"compound": 0.0, "label": "neutral"}

    async def validate(
        self, data: Sequence[dict[str, Any]]
    ) -> Sequence[dict[str, Any]]:
        """Validate Reddit post records.

        Deduplicates by post_id and ensures required fields are present.
        """
        if not data:
            raise DataValidationError("No Reddit posts collected")

        validated: list[dict[str, Any]] = []
        seen_ids: set[str] = set()

        for record in data:
            post_id = record.get("post_id", "")
            if not post_id or post_id in seen_ids:
                continue
            if not record.get("title"):
                continue

            seen_ids.add(post_id)
            validated.append(record)

        self.logger.info(
            f"Validated {len(validated)}/{len(data)} posts "
            f"({len(data) - len(validated)} duplicates/dropped)"
        )
        return validated

    async def save(
        self, records: Sequence[dict[str, Any]], session: AsyncSession
    ) -> int:
        """Save Reddit posts to the database."""
        from sqlalchemy import select

        from apps.warehouse.models.social import SocialPost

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

        return saved
