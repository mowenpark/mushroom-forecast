"""Pydantic schemas for prediction endpoints."""

from datetime import date, datetime
from typing import Optional, Any

from pydantic import BaseModel, Field, field_validator, ConfigDict


class PredictionRequest(BaseModel):
    """Request to generate a prediction."""
    species_id: int = Field(..., gt=0)
    bbox: str = Field(..., description="Bounding box: west,south,east,north")
    target_date: Optional[date] = Field(None, description="Date to predict for (defaults to today)")
    grid_resolution_meters: int = Field(default=1000, ge=100, le=10000)

    @field_validator("bbox")
    @classmethod
    def validate_bbox(cls, v):
        """Validate bounding box format."""
        try:
            coords = [float(x) for x in v.split(",")]
            if len(coords) != 4:
                raise ValueError("Bounding box must have 4 coordinates")
            west, south, east, north = coords
            if not (-180 <= west <= 180 and -180 <= east <= 180):
                raise ValueError("Longitude must be between -180 and 180")
            if not (-90 <= south <= 90 and -90 <= north <= 90):
                raise ValueError("Latitude must be between -90 and 90")
            if west >= east:
                raise ValueError("West must be less than east")
            if south >= north:
                raise ValueError("South must be less than north")
            return v
        except (ValueError, AttributeError) as e:
            raise ValueError(f"Invalid bounding box format: {e}")


class PredictionBase(BaseModel):
    """Base prediction schema."""
    species_id: int
    bbox_north: float
    bbox_south: float
    bbox_east: float
    bbox_west: float
    prediction_date: date
    target_date: Optional[date] = None
    grid_resolution_meters: int
    probability_grid: dict[str, Any]
    weather_conditions: Optional[dict[str, Any]] = None
    model_version: Optional[str] = None
    confidence_score: Optional[float] = Field(None, ge=0, le=1)


class Prediction(PredictionBase):
    """Schema for prediction response."""
    id: int
    created_at: datetime
    expires_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class PredictionWithSpecies(Prediction):
    """Prediction with species details."""
    species_scientific_name: str
    species_common_name: str


class PredictionList(BaseModel):
    """List of predictions."""
    items: list[PredictionWithSpecies]
    total: int


class HeatmapResponse(BaseModel):
    """Response for heatmap data."""
    prediction_id: int
    species_id: int
    species_name: str
    bbox: dict[str, float]
    grid: list[dict[str, float]]  # List of {lat, lon, probability}
    created_at: datetime
    metadata: dict[str, Any]
