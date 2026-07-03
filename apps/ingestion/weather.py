"""TrendForge AI — OpenWeatherMap data collector.

Fetches current weather and 5-day forecasts for fashion capital cities.
Uses the free tier of OpenWeatherMap API.

Requires API key (free):
    https://openweathermap.org/api
"""

from collections.abc import Sequence
from datetime import date, datetime
from typing import Any

import httpx

from apps.ingestion.base import DataCollector
from shared.config import settings
from sqlalchemy.ext.asyncio import AsyncSession
from shared.exceptions import DataCollectionError, DataValidationError
from shared.logging import get_logger

logger = get_logger(__name__)

# OpenWeatherMap API base URL
OWM_BASE_URL = "https://api.openweathermap.org/data/2.5"

# Fashion capital cities (city, country_code)
DEFAULT_CITIES = [
    ("New York", "US"),
    ("Los Angeles", "US"),
    ("London", "GB"),
    ("Paris", "FR"),
    ("Milan", "IT"),
    ("Tokyo", "JP"),
    ("Seoul", "KR"),
    ("Shanghai", "CN"),
    ("Berlin", "DE"),
    ("Copenhagen", "DK"),
    ("São Paulo", "BR"),
    ("Sydney", "AU"),
    ("Mumbai", "IN"),
    ("Lagos", "NG"),
    ("Dubai", "AE"),
]

# OpenWeatherMap condition code → readable label
WEATHER_CONDITIONS: dict[int, str] = {
    200: "Thunderstorm",
    300: "Drizzle",
    500: "Rain",
    600: "Snow",
    700: "Mist/Fog",
    800: "Clear",
    801: "Partly Cloudy",
    802: "Scattered Clouds",
    803: "Broken Clouds",
    804: "Overcast",
}


def _map_condition(weather_id: int) -> str:
    """Map OpenWeatherMap condition ID to a readable category."""
    base = (weather_id // 100) * 100
    return WEATHER_CONDITIONS.get(base, WEATHER_CONDITIONS.get(weather_id, "Unknown"))


class WeatherCollector(DataCollector):
    """Collects weather data from OpenWeatherMap for fashion hub cities.

    Fetches:
    - Current weather conditions
    - 5-day / 3-hour forecast
    - Temperature (min, max, avg), humidity, precipitation, wind
    """

    name = "weather"

    def __init__(self, cities: list[tuple[str, str]] | None = None) -> None:
        super().__init__()
        self.cities = cities or DEFAULT_CITIES
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Lazy-initialize HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=httpx.Timeout(30.0))
        return self._client

    @property
    def api_key(self) -> str:
        key = settings.openweathermap_api_key
        if not key:
            raise DataCollectionError(
                "OpenWeatherMap API key not configured. "
                "Set OPENWEATHERMAP_API_KEY in .env"
            )
        return key

    async def collect(
        self, params: dict[str, Any] | None = None
    ) -> Sequence[dict[str, Any]]:
        """Collect current weather + forecast for all configured cities."""
        params = params or {}
        cities = params.get("cities", self.cities)
        all_records: list[dict[str, Any]] = []

        client = await self._get_client()

        for city_name, country in cities:
            self.logger.info(f"Fetching weather for {city_name}, {country}")
            try:
                # Current weather
                current = await self._fetch_current_weather(client, city_name, country)
                if current:
                    all_records.append(current)

                # 5-day forecast
                forecasts = await self._fetch_forecast(client, city_name, country)
                all_records.extend(forecasts)

            except Exception as exc:
                self.logger.error(f"Failed to fetch weather for {city_name}: {exc}")
                continue  # Continue with next city

        return all_records

    async def _fetch_current_weather(
        self, client: httpx.AsyncClient, city: str, country: str
    ) -> dict[str, Any] | None:
        """Fetch current weather for a city."""
        url = f"{OWM_BASE_URL}/weather"
        params = {
            "q": f"{city},{country}",
            "appid": self.api_key,
            "units": "metric",
        }

        try:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            today = date.today()
            main = data.get("main", {})
            weather_list = data.get("weather", [{}])
            weather = weather_list[0] if weather_list else {}
            wind = data.get("wind", {})

            return {
                "city": city,
                "country": country,
                "date": today,
                "temp_min": main.get("temp_min"),
                "temp_max": main.get("temp_max"),
                "temp_avg": main.get("temp"),
                "humidity": main.get("humidity"),
                "precipitation": data.get("rain", {}).get("1h", 0.0),
                "wind_speed": wind.get("speed"),
                "conditions": weather.get("description", "").capitalize(),
                "weather_code": weather.get("id"),
                "fetched_at": datetime.utcnow(),
            }

        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 401:
                raise DataCollectionError("Invalid OpenWeatherMap API key") from exc
            if exc.response.status_code == 429:
                raise DataCollectionError("OpenWeatherMap rate limit exceeded") from exc
            self.logger.warning(f"HTTP {exc.response.status_code} for {city}")
            return None
        except Exception as exc:
            self.logger.warning(f"Error fetching current weather for {city}: {exc}")
            return None

    async def _fetch_forecast(
        self, client: httpx.AsyncClient, city: str, country: str
    ) -> list[dict[str, Any]]:
        """Fetch 5-day / 3-hour forecast for a city."""
        url = f"{OWM_BASE_URL}/forecast"
        params = {
            "q": f"{city},{country}",
            "appid": self.api_key,
            "units": "metric",
        }

        try:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            records: list[dict[str, Any]] = []
            fetched_at = datetime.utcnow()

            for entry in data.get("list", []):
                main = entry.get("main", {})
                weather_list = entry.get("weather", [{}])
                weather = weather_list[0] if weather_list else {}
                wind = entry.get("wind", {})
                dt = datetime.utcfromtimestamp(entry.get("dt", 0))

                records.append({
                    "city": city,
                    "country": country,
                    "date": dt.date(),
                    "temp_min": main.get("temp_min"),
                    "temp_max": main.get("temp_max"),
                    "temp_avg": main.get("temp"),
                    "humidity": main.get("humidity"),
                    "precipitation": entry.get("rain", {}).get("3h", 0.0),
                    "wind_speed": wind.get("speed"),
                    "conditions": weather.get("description", "").capitalize(),
                    "weather_code": weather.get("id"),
                    "fetched_at": fetched_at,
                })

            return records

        except httpx.HTTPStatusError as exc:
            self.logger.warning(f"HTTP {exc.response.status_code} fetching forecast for {city}")
            return []
        except Exception as exc:
            self.logger.warning(f"Error fetching forecast for {city}: {exc}")
            return []

    async def validate(
        self, data: Sequence[dict[str, Any]]
    ) -> Sequence[dict[str, Any]]:
        """Validate weather records.

        Ensures required fields and reasonable value ranges.
        """
        if not data:
            raise DataValidationError("No weather data collected")

        validated: list[dict[str, Any]] = []
        for record in data:
            if not record.get("city") or not record.get("date"):
                continue

            temp = record.get("temp_avg")
            if temp is not None and not (-60 <= float(temp) <= 60):
                self.logger.warning(f"Implausible temperature {temp} for {record['city']}")
                continue

            humidity = record.get("humidity")
            if humidity is not None and not (0 <= float(humidity) <= 100):
                self.logger.warning(f"Invalid humidity {humidity}")
                continue

            validated.append(record)

        self.logger.info(
            f"Validated {len(validated)}/{len(data)} weather records"
        )
        return validated

    async def save(
        self, records: Sequence[dict[str, Any]], session: AsyncSession
    ) -> int:
        """Save weather records to the database."""
        from sqlalchemy import select

        from apps.warehouse.models.weather import WeatherRecord

        saved = 0
        for record in records:
            existing = await session.execute(
                select(WeatherRecord).where(
                    WeatherRecord.city == record["city"],
                    WeatherRecord.date == record["date"],
                )
            )
            if existing.scalar_one_or_none() is not None:
                continue

            w = WeatherRecord(**record)
            session.add(w)
            saved += 1

        return saved
