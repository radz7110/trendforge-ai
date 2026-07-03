"""Smoke tests — verify all packages import correctly."""


def test_shared_imports() -> None:
    """Verify shared package imports."""
    from shared.config import Settings, settings
    from shared.exceptions import TrendForgeError
    from shared.storage import LocalStorage
    from shared.types import HealthCheck, PaginatedResponse

    assert settings.app_env == "development"
    assert HealthCheck().status == "ok"
    assert PaginatedResponse(total=100, page=1, page_size=50, total_pages=2, has_next=True, has_prev=False)


def test_warehouse_models_import() -> None:
    """Verify all warehouse models import and register with Base."""
    from apps.warehouse.database import Base
    from apps.warehouse.models import (
        Product,
        ReturnRecord,
        SalesRecord,
        SocialPost,
        TrendSignal,
        WeatherRecord,
    )

    table_names = {t.name for t in Base.metadata.sorted_tables}
    assert "trend_signals" in table_names
    assert "social_posts" in table_names
    assert "weather_records" in table_names
    assert "products" in table_names
    assert "sales_records" in table_names
    assert "return_records" in table_names


def test_ingestion_imports() -> None:
    """Verify ingestion module imports."""
    from apps.ingestion.base import DataCollector
    from apps.ingestion.google_trends import GoogleTrendsCollector
    from apps.ingestion.reddit import RedditCollector
    from apps.ingestion.weather import WeatherCollector
    from apps.ingestion.scheduler import COLLECTORS

    assert GoogleTrendsCollector.name == "google_trends"
    assert RedditCollector.name == "reddit"
    assert WeatherCollector.name == "weather"
    expected = {
        "google_trends", "rss_feeds", "google_news", "hackernews",
        "arxiv", "stackexchange", "weather", "reddit",
    }
    assert set(COLLECTORS.keys()) == expected


def test_api_imports() -> None:
    """Verify API application imports."""
    from apps.api.main import app

    assert app.title == "TrendForge AI"
    assert app.version == "0.1.0"


def test_settings_defaults() -> None:
    """Verify default settings are sensible."""
    from shared.config import settings

    assert settings.app_env == "development"
    assert settings.api_port == 8000
    assert settings.storage_backend == "local"
    assert settings.log_level in ("DEBUG", "INFO", "WARNING", "ERROR")
