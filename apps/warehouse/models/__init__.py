"""TrendForge AI — Warehouse ORM models.

Import all models here so Alembic and SQLAlchemy can discover them.
"""

from apps.warehouse.models.base import BaseModel, TimestampMixin
from apps.warehouse.models.products import Product
from apps.warehouse.models.sales import ReturnRecord, SalesRecord
from apps.warehouse.models.social import SocialPost
from apps.warehouse.models.trends import TrendSignal
from apps.warehouse.models.weather import WeatherRecord

__all__ = [
    "BaseModel",
    "TimestampMixin",
    "Product",
    "ReturnRecord",
    "SalesRecord",
    "SocialPost",
    "TrendSignal",
    "WeatherRecord",
]
