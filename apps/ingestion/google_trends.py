"""TrendForge AI — Google Trends data collector.

Fetches search interest over time, by region, and related queries
using the pytrends library (unofficial Google Trends API).
"""

import json
import time as time_module
from collections.abc import Sequence
from datetime import date, datetime
from typing import Any

from pytrends.request import TrendReq
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession

from apps.ingestion.base import DataCollector
from shared.exceptions import DataCollectionError, DataValidationError
from shared.logging import get_logger

logger = get_logger(__name__)

# Default fashion keywords to track
DEFAULT_KEYWORDS = [
    "streetwear",
    "sustainable fashion",
    "y2k fashion",
    "minimalist style",
    "athleisure",
    "vintage clothing",
    "cottagecore",
    "dark academia",
    "gorpcore",
    "quiet luxury",
    "barbiecore",
    "balletcore",
    "gorpcore",
    "techwear",
    "coquette aesthetic",
]

# Default regions for regional breakdown
DEFAULT_REGIONS = [
    "US",
    "GB",
    "FR",
    "IT",
    "JP",
    "KR",
    "DE",
    "CA",
    "AU",
    "BR",
]


class GoogleTrendsCollector(DataCollector):
    """Collects fashion trend data from Google Trends.

    Uses pytrends to fetch:
    - Interest over time (daily/weekly)
    - Interest by region (for top fashion markets)
    - Related queries (rising and top)
    - Related topics
    """

    name = "google_trends"

    def __init__(
        self,
        keywords: list[str] | None = None,
        regions: list[str] | None = None,
        hl: str = "en-US",
        tz: int = 0,
    ) -> None:
        super().__init__()
        self.keywords = keywords or DEFAULT_KEYWORDS
        self.regions = regions or DEFAULT_REGIONS
        self.hl = hl
        self.tz = tz
        self._pytrends: TrendReq | None = None

    @property
    def pytrends(self) -> TrendReq:
        """Lazy-initialize pytrends client with rate-limiting backoff."""
        if self._pytrends is None:
            self._pytrends = TrendReq(hl=self.hl, tz=self.tz, retries=3, backoff_factor=0.5)
        return self._pytrends

    async def collect(
        self, params: dict[str, Any] | None = None
    ) -> Sequence[dict[str, Any]]:
        """Fetch Google Trends data for each keyword.

        Google Trends allows up to 5 keywords per request,
        so we batch in groups of 5.
        """
        params = params or {}
        keywords = params.get("keywords", self.keywords)
        timeframe = params.get("timeframe", "today 12-m")
        geo = params.get("geo", "")
        batch_size = 5
        all_records: list[dict[str, Any]] = []

        for i in range(0, len(keywords), batch_size):
            batch = keywords[i : i + batch_size]
            self.logger.info(
                f"Fetching batch {i // batch_size + 1}/"
                f"{(len(keywords) - 1) // batch_size + 1}: {batch}"
            )

            try:
                records = await self._fetch_batch(batch, timeframe, geo)
                all_records.extend(records)
            except Exception as exc:
                self.logger.error(f"Failed to fetch batch {batch}: {exc}")
                raise DataCollectionError(
                    f"Google Trends collection failed for batch {batch}: {exc}"
                ) from exc

            # Rate limiting between batches
            if i + batch_size < len(keywords):
                time_module.sleep(2)

        return all_records

    async def _fetch_batch(
        self, keywords: list[str], timeframe: str, geo: str
    ) -> list[dict[str, Any]]:
        """Fetch trends for a single batch of up to 5 keywords."""
        records: list[dict[str, Any]] = []
        fetched_at = datetime.utcnow()

        try:
            # Build payload
            self.pytrends.build_payload(
                kw_list=keywords,
                timeframe=timeframe,
                geo=geo,
            )

            # Interest over time
            interest_df = self.pytrends.interest_over_time()
            if not interest_df.empty and "isPartial" in interest_df.columns:
                interest_df = interest_df.drop(columns=["isPartial"])

            for dt, row in interest_df.iterrows():
                dt_date: date = dt.date() if hasattr(dt, "date") else dt
                for kw in keywords:
                    if kw in row and row[kw] > 0:
                        records.append(
                            {
                                "keyword": kw,
                                "date": dt_date,
                                "region": geo or "worldwide",
                                "interest_score": float(row[kw]),
                                "category": "fashion",
                                "related_queries": None,
                                "related_topics": None,
                                "fetched_at": fetched_at,
                                "source": "google_trends",
                            }
                        )

            # Interest by region
            if geo in ("", "US"):
                region_df = self.pytrends.interest_by_region(
                    resolution="COUNTRY", inc_low_vol=True, inc_geo_code=False
                )
                if not region_df.empty:
                    for idx, row in region_df.iterrows():
                        region_name = idx if isinstance(idx, str) else str(idx)
                        record_date = fetched_at.date()
                        for kw in keywords:
                            if kw in row and row[kw] > 0:
                                records.append(
                                    {
                                        "keyword": kw,
                                        "date": record_date,
                                        "region": region_name,
                                        "interest_score": float(row[kw]),
                                        "category": "fashion",
                                        "related_queries": None,
                                        "related_topics": None,
                                        "fetched_at": fetched_at,
                                        "source": "google_trends",
                                    }
                                )

            # Related queries
            try:
                related_queries = self.pytrends.related_queries()
                for kw in keywords:
                    if kw in related_queries:
                        queries_data = related_queries[kw]
                        if queries_data is not None:
                            for qt in ("top", "rising"):
                                if qt in queries_data and queries_data[qt] is not None:
                                    for _, rq_row in queries_data[qt].iterrows():
                                        records.append(
                                            {
                                                "keyword": kw,
                                                "date": fetched_at.date(),
                                                "region": geo or "worldwide",
                                                "interest_score": float(
                                                    rq_row.get("value", 0)
                                                ),
                                                "category": "fashion",
                                                "related_queries": json.dumps(
                                                    {
                                                        "query": rq_row.get("query", ""),
                                                        "value": rq_row.get("value", 0),
                                                        "type": qt,
                                                    }
                                                ),
                                                "related_topics": None,
                                                "fetched_at": fetched_at,
                                                "source": "google_trends",
                                            }
                                        )
            except Exception:
                self.logger.warning("Failed to fetch related queries", exc_info=True)

        except Exception as exc:
            self.logger.error(f"Error in _fetch_batch: {exc}")
            raise

        return records

    async def validate(
        self, data: Sequence[dict[str, Any]]
    ) -> Sequence[dict[str, Any]]:
        """Validate trend records.

        Ensures required fields are present and interest_score is reasonable.
        Interest over time scores are 0-100. Related query values can be
        larger (raw search volume), so we skip the range check for those.
        """
        if not data:
            raise DataValidationError("No trend data collected")

        validated: list[dict[str, Any]] = []
        for record in data:
            # Required fields
            if not record.get("keyword") or not record.get("date"):
                self.logger.warning(f"Skipping record missing keyword/date: {record}")
                continue

            score = record.get("interest_score", 0)

            # For interest_over_time records, score should be 0-100
            # For related_queries records, accept any positive value
            is_related_query = record.get("related_queries") is not None

            if not is_related_query:
                # Regular trend data: normalize to 0-100
                if float(score) > 100:
                    self.logger.debug(
                        f"Capping interest_score {score} to 100 for {record['keyword']}"
                    )
                    record["interest_score"] = 100.0
                elif float(score) < 0:
                    record["interest_score"] = 0.0
            else:
                # Related query data: accept any positive value
                if float(score) < 0:
                    continue

            validated.append(record)

        self.logger.info(
            f"Validated {len(validated)}/{len(data)} records "
            f"({len(data) - len(validated)} dropped)"
        )
        return validated

    async def save(
        self, records: Sequence[dict[str, Any]], session: AsyncSession
    ) -> int:
        """Save trend records to the database.

        Uses check-then-insert to avoid duplicates (works with SQLite).
        """
        from sqlalchemy import select
        from apps.warehouse.models.trends import TrendSignal

        saved = 0
        skipped = 0

        for record in records:
            try:
                # Check if this record already exists
                existing = await session.execute(
                    select(TrendSignal).where(
                        TrendSignal.keyword == record["keyword"],
                        TrendSignal.date == record["date"],
                        TrendSignal.region == record["region"],
                    )
                )
                if existing.scalar_one_or_none() is not None:
                    skipped += 1
                    continue

                # Insert new record
                trend = TrendSignal(
                    keyword=record["keyword"],
                    date=record["date"],
                    region=record["region"],
                    interest_score=float(record.get("interest_score", 0)),
                    category=record.get("category", "fashion"),
                    related_queries=record.get("related_queries"),
                    related_topics=record.get("related_topics"),
                    fetched_at=record["fetched_at"],
                    source=record.get("source", "google_trends"),
                )
                session.add(trend)
                saved += 1
            except Exception as exc:
                self.logger.debug(f"Skipping record: {exc}")
                skipped += 1
                continue

        self.logger.info(f"Saved {saved} records, skipped {skipped} duplicates")
        return saved
