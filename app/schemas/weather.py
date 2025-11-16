"""Pydantic schemas for weather endpoints."""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class WeatherDataBase(BaseModel):
    """Base weather data schema."""
    location: dict = Field(..., description="Point with latitude and longitude")
    date: date
    temperature_mean_c: Optional[float] = None
    temperature_min_c: Optional[float] = None
    temperature_max_c: Optional[float] = None
    precipitation_mm: Optional[float] = Field(None, ge=0)
    humidity_mean_percent: Optional[float] = Field(None, ge=0, le=100)
    soil_moisture_percent: Optional[float] = Field(None, ge=0, le=100)
    cloud_cover_percent: Optional[float] = Field(None, ge=0, le=100)
    wind_speed_kmh: Optional[float] = Field(None, ge=0)


class WeatherDataCreate(WeatherDataBase):
    """Schema for creating weather data."""
    source: str = Field(default="open-meteo", max_length=50)
    data_quality: Optional[str] = Field(None, max_length=20)


class WeatherData(WeatherDataBase):
    """Schema for weather data response."""
    id: int
    source: str
    data_quality: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WeatherQuery(BaseModel):
    """Query parameters for weather data."""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    start_date: date
    end_date: date

    # Optional radius for nearby weather stations (meters)
    radius_meters: int = Field(default=50000, ge=1000, le=200000)


class WeatherList(BaseModel):
    """List of weather data points."""
    items: list[WeatherData]
    total: int


class WeatherFetchRequest(BaseModel):
    """Request to fetch weather data from external API."""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    start_date: date
    end_date: date
