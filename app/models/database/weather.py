"""Weather data database model."""

from datetime import datetime, date as date_

from sqlalchemy import String, Integer, Float, DateTime, Date, Index, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from geoalchemy2 import Geography

from app.db.base import Base


class WeatherData(Base):
    """Weather data model for daily aggregated meteorological information."""

    __tablename__ = "weather_data"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Geospatial data - using Geography for distance calculations
    location: Mapped[str] = mapped_column(
        Geography(geometry_type="POINT", srid=4326),
        nullable=False
    )

    # Temporal data - daily aggregation
    date: Mapped[date_] = mapped_column(Date, nullable=False, index=True)

    # Temperature data (Celsius)
    temperature_mean_c: Mapped[float] = mapped_column(Float, nullable=True)
    temperature_min_c: Mapped[float] = mapped_column(Float, nullable=True)
    temperature_max_c: Mapped[float] = mapped_column(Float, nullable=True)

    # Precipitation (millimeters)
    precipitation_mm: Mapped[float] = mapped_column(Float, nullable=True, default=0.0)

    # Humidity (percentage)
    humidity_mean_percent: Mapped[float] = mapped_column(Float, nullable=True)

    # Soil moisture (percentage, if available)
    soil_moisture_percent: Mapped[float] = mapped_column(Float, nullable=True)

    # Additional useful metrics
    cloud_cover_percent: Mapped[float] = mapped_column(Float, nullable=True)
    wind_speed_kmh: Mapped[float] = mapped_column(Float, nullable=True)

    # Data source and quality
    source: Mapped[str] = mapped_column(String(50), nullable=False, default="open-meteo")
    data_quality: Mapped[str] = mapped_column(String(20), nullable=True)  # e.g., "complete", "partial"

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Indexes for efficient geospatial and temporal queries
    __table_args__ = (
        Index("idx_weather_location", "location", postgresql_using="gist"),
        Index("idx_weather_date", "date"),
        Index("idx_weather_location_date", "location", "date"),
        # Ensure we don't duplicate weather data for same location and date
        # Note: Can't use unique constraint on geography type, so we'll handle this in application logic
        CheckConstraint("precipitation_mm >= 0", name="check_precipitation_positive"),
        CheckConstraint("humidity_mean_percent >= 0 AND humidity_mean_percent <= 100", name="check_humidity_range"),
        CheckConstraint("soil_moisture_percent >= 0 AND soil_moisture_percent <= 100", name="check_soil_moisture_range"),
    )

    def __repr__(self) -> str:
        return f"<WeatherData(id={self.id}, date={self.date}, temp={self.temperature_mean_c}°C, precip={self.precipitation_mm}mm)>"
