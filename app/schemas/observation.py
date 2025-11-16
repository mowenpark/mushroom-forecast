"""Pydantic schemas for observation endpoints."""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator, ConfigDict


class Point(BaseModel):
    """GeoJSON Point representation."""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class ObservationBase(BaseModel):
    """Base observation schema."""
    species_id: int = Field(..., gt=0)
    location: Point
    observed_date: date
    coordinate_uncertainty_meters: Optional[float] = Field(None, ge=0)
    quality_grade: Optional[str] = Field(None, max_length=50)
    observer_name: Optional[str] = Field(None, max_length=200)
    photo_url: Optional[str] = Field(None, max_length=500)
    notes: Optional[str] = Field(None, max_length=1000)


class ObservationCreate(ObservationBase):
    """Schema for creating a new observation."""
    pass


class Observation(ObservationBase):
    """Schema for observation response."""
    id: int
    source: str
    external_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ObservationWithSpecies(Observation):
    """Observation with species details."""
    species_scientific_name: str
    species_common_name: str


class ObservationQuery(BaseModel):
    """Query parameters for observations."""
    species_id: Optional[int] = Field(None, gt=0)
    species_name: Optional[str] = Field(None, min_length=1)

    # Bounding box: [west, south, east, north]
    bbox: Optional[str] = Field(None, description="Bounding box: west,south,east,north")

    # Date range
    start_date: Optional[date] = None
    end_date: Optional[date] = None

    # Pagination
    page: int = Field(1, ge=1)
    page_size: int = Field(50, ge=1, le=500)

    # Source filter
    source: Optional[str] = Field(None, pattern="^(inaturalist|gbif|manual)$")

    @field_validator("bbox")
    @classmethod
    def validate_bbox(cls, v):
        """Validate bounding box format."""
        if v is None:
            return v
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


class ObservationList(BaseModel):
    """Paginated list of observations."""
    items: list[ObservationWithSpecies]
    total: int
    page: int
    page_size: int
    pages: int


class ObservationFetchRequest(BaseModel):
    """Request to fetch observations from external APIs."""
    species_name: str = Field(..., min_length=1)
    bbox: str = Field(..., description="Bounding box: west,south,east,north")
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    sources: list[str] = Field(default=["inaturalist", "gbif"])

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
            return v
        except (ValueError, AttributeError) as e:
            raise ValueError(f"Invalid bounding box format: {e}")
