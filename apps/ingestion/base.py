"""TrendForge AI — Abstract data collector interface.

All data collectors inherit from this base class.
"""

from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from apps.warehouse.database import async_session_factory
from shared.logging import get_logger
from shared.types import CollectorStatus


class DataCollector(ABC):
    """Abstract base class for all data collection pipelines.

    Each collector (Google Trends, Reddit, Weather, etc.) implements
    the collect, validate, and save methods.

    The run() pipeline is: collect → validate → transform → save

    Attributes:
        name: Unique collector name (e.g., "google_trends", "reddit").
    """

    name: str

    def __init__(self) -> None:
        self.logger = get_logger(f"ingestion.{self.name}")
        self._status = CollectorStatus(name=self.name)

    @property
    def status(self) -> CollectorStatus:
        return self._status

    @abstractmethod
    async def collect(self, params: dict[str, Any] | None = None) -> Sequence[dict[str, Any]]:
        """Fetch data from the source.

        Args:
            params: Optional collector-specific parameters.

        Returns:
            A sequence of raw data records as dictionaries.
        """
        ...

    @abstractmethod
    async def validate(self, data: Sequence[dict[str, Any]]) -> Sequence[dict[str, Any]]:
        """Validate raw collected data.

        Args:
            data: Raw data records from collect().

        Returns:
            Validated/cleaned records. Invalid records are dropped.

        Raises:
            DataValidationError: If all records are invalid.
        """
        ...

    def transform(self, raw: Sequence[dict[str, Any]]) -> Sequence[dict[str, Any]]:
        """Transform raw data into the database-ready format.

        Override in subclasses if transformation is needed.
        Default is a pass-through.

        Args:
            raw: Validated records.

        Returns:
            Transformed records ready for database insertion.
        """
        return raw

    @abstractmethod
    async def save(
        self, records: Sequence[dict[str, Any]], session: AsyncSession
    ) -> int:
        """Save transformed records to the database.

        Args:
            records: Transformed records ready for insertion.
            session: SQLAlchemy async session.

        Returns:
            Number of records saved.
        """
        ...

    async def run(self, params: dict[str, Any] | None = None) -> int:
        """Execute the full collect → validate → transform → save pipeline.

        Args:
            params: Optional collector-specific parameters.

        Returns:
            Number of records saved to the database.
        """
        import time

        self.logger.info(f"Starting collection run: {self.name}")
        self._status.is_running = True
        start_time = time.time()

        try:
            raw_data = await self.collect(params)
            self.logger.info(f"Collected {len(raw_data)} raw records")

            validated_data = await self.validate(raw_data)
            self.logger.info(f"Validated {len(validated_data)} records")

            transformed_data = self.transform(validated_data)

            # Save to database
            async with async_session_factory() as session:
                saved_count = await self.save(transformed_data, session)
                await session.commit()

            self._status.records_collected += saved_count
            self._status.last_success_at = datetime.utcnow()
            self._status.last_error = None

            elapsed = time.time() - start_time
            self.logger.info(
                f"Collection run complete: {self.name} — "
                f"{saved_count} records saved in {elapsed:.2f}s"
            )
            return saved_count

        except Exception as exc:
            self._status.last_error = str(exc)
            self.logger.exception(f"Collection run failed: {self.name}")
            raise

        finally:
            self._status.is_running = False
            self._status.last_run_at = datetime.utcnow()
