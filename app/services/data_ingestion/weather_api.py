"""Weather data API client for Open-Meteo."""

from datetime import date, timedelta
from typing import List, Dict, Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class OpenMeteoClient:
    """Client for Open-Meteo historical weather API (free tier)."""

    def __init__(self):
        self.base_url = str(settings.OPEN_METEO_API_URL)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def get_historical_weather(
        self,
        latitude: float,
        longitude: float,
        start_date: date,
        end_date: date,
    ) -> List[Dict[str, Any]]:
        """
        Fetch historical weather data for a location.

        Args:
            latitude: Latitude of location
            longitude: Longitude of location
            start_date: Start date for weather data
            end_date: End date for weather data

        Returns:
            List of daily weather data dictionaries
        """
        # Open-Meteo expects `daily` as a comma-separated string. Passing a
        # Python list serializes to repeated `daily=...&daily=...` params which
        # the API rejects.
        daily_parameters = [
            "temperature_2m_mean",
            "temperature_2m_min",
            "temperature_2m_max",
            "precipitation_sum",
            "relative_humidity_2m_mean",
            "soil_moisture_0_to_1cm_mean",
            "cloudcover_mean",
            "windspeed_10m_mean",
        ]
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "daily": ",".join(daily_parameters),
            "timezone": "UTC",
        }

        try:
            logger.info(
                "Fetching Open-Meteo weather data",
                latitude=latitude,
                longitude=longitude,
                start_date=start_date,
                end_date=end_date
            )

            # Use archive endpoint for historical data
            url = f"{self.base_url}/archive"

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()

            # Parse response
            daily_data = data.get("daily", {})
            dates = daily_data.get("time", [])

            weather_records = []
            for i, date_str in enumerate(dates):
                record = {
                    "date": date_str,
                    "latitude": latitude,
                    "longitude": longitude,
                    "temperature_mean_c": daily_data.get("temperature_2m_mean", [])[i],
                    "temperature_min_c": daily_data.get("temperature_2m_min", [])[i],
                    "temperature_max_c": daily_data.get("temperature_2m_max", [])[i],
                    "precipitation_mm": daily_data.get("precipitation_sum", [])[i],
                    "humidity_mean_percent": daily_data.get("relative_humidity_2m_mean", [])[i],
                    "soil_moisture_percent": daily_data.get("soil_moisture_0_to_1cm_mean", [])[i],
                    "cloud_cover_percent": daily_data.get("cloudcover_mean", [])[i],
                    "wind_speed_kmh": daily_data.get("windspeed_10m_mean", [])[i],
                    "source": "open-meteo",
                    "data_quality": "complete",
                }
                weather_records.append(record)

            logger.info(
                "Open-Meteo weather data fetched",
                count=len(weather_records)
            )

            return weather_records

        except httpx.HTTPError as e:
            logger.error("Open-Meteo API error", error=str(e), latitude=latitude, longitude=longitude)
            raise

    async def get_forecast(
        self,
        latitude: float,
        longitude: float,
        days: int = 7,
    ) -> List[Dict[str, Any]]:
        """
        Get weather forecast for a location.

        Args:
            latitude: Latitude of location
            longitude: Longitude of location
            days: Number of days to forecast (max 16)

        Returns:
            List of daily forecast dictionaries
        """
        daily_parameters = [
            "temperature_2m_mean",
            "temperature_2m_min",
            "temperature_2m_max",
            "precipitation_sum",
            "relative_humidity_2m_mean",
            "cloudcover_mean",
            "windspeed_10m_mean",
        ]
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "daily": ",".join(daily_parameters),
            "forecast_days": min(days, 16),
            "timezone": "UTC",
        }

        try:
            url = f"{self.base_url}/forecast"

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()

            # Parse response (similar to historical data)
            daily_data = data.get("daily", {})
            dates = daily_data.get("time", [])

            forecast_records = []
            for i, date_str in enumerate(dates):
                record = {
                    "date": date_str,
                    "latitude": latitude,
                    "longitude": longitude,
                    "temperature_mean_c": daily_data.get("temperature_2m_mean", [])[i],
                    "temperature_min_c": daily_data.get("temperature_2m_min", [])[i],
                    "temperature_max_c": daily_data.get("temperature_2m_max", [])[i],
                    "precipitation_mm": daily_data.get("precipitation_sum", [])[i],
                    "humidity_mean_percent": daily_data.get("relative_humidity_2m_mean", [])[i],
                    "cloud_cover_percent": daily_data.get("cloudcover_mean", [])[i],
                    "wind_speed_kmh": daily_data.get("windspeed_10m_mean", [])[i],
                    "source": "open-meteo",
                    "data_quality": "forecast",
                }
                forecast_records.append(record)

            logger.info("Open-Meteo forecast fetched", count=len(forecast_records))

            return forecast_records

        except httpx.HTTPError as e:
            logger.error("Open-Meteo forecast error", error=str(e))
            raise
