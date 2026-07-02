"""TrendForge AI — Abstract data collector interface.

All data collectors inherit from this base class.
"""

from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import Any

from shared.logging import get_logger
from shared.types import CollectorStatus


class DataCollector(ABC):
    """Abstract base class for all data collection pipelines.

    Each collector (Google Trends, Reddit, Weather, etc.) implements
    the collect, validate, and transform methods.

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

    async def run(self, params: dict[str, Any] | None = None) -> int:
        """Execute the full collect → validate → transform pipeline.

        Args:
            params: Optional collector-specific parameters.

        Returns:
            Number of records collected and validated.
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
            count = len(transformed_data)

            self._status.records_collected += count
            self._status.last_success_at = __import__("datetime").datetime.utcnow()
            self._status.last_error = None

            elapsed = time.time() - start_time
            self.logger.info(
                f"Collection run complete: {self.name} — "
                f"{count} records in {elapsed:.2f}s"
            )
            return count

        except Exception as exc:
            self._status.last_error = str(exc)
            self.logger.exception(f"Collection run failed: {self.name}")
            raise

        finally:
            self._status.is_running = False
            self._status.last_run_at = __import__("datetime").datetime.utcnow()
