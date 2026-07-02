"""TrendForge AI — Weather record model."""

from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from apps.warehouse.models.base import BaseModel


class WeatherRecord(BaseModel):
    """Daily weather data for a city."""

    __tablename__ = "weather_records"

    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    country: Mapped[str] = mapped_column(String(50), nullable=False, default="US")
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    temp_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    temp_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    temp_avg: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidity: Mapped[float | None] = mapped_column(Float, nullable=True)
    precipitation: Mapped[float | None] = mapped_column(Float, nullable=True)
    wind_speed: Mapped[float | None] = mapped_column(Float, nullable=True)
    conditions: Mapped[str | None] = mapped_column(String(255), nullable=True)
    weather_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # Composite unique constraint will be added via __table_args__ in migration
    # (city, date) must be unique

    def __repr__(self) -> str:
        return (
            f"WeatherRecord(city={self.city!r}, date={self.date}, "
            f"temp_avg={self.temp_avg}, conditions={self.conditions!r})"
        )
