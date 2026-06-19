"""Pydantic schemas for species endpoints."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class SpeciesBase(BaseModel):
    """Base species schema."""
    scientific_name: str = Field(..., min_length=1, max_length=200)
    common_name: str = Field(..., min_length=1, max_length=200)
    edibility_rating: int = Field(..., ge=1, le=5)
    habitat_preferences: Optional[str] = None
    fruiting_season: Optional[str] = Field(None, max_length=100)
    cap_color: Optional[str] = Field(None, max_length=100)
    spore_print_color: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    warnings: Optional[str] = None


class SpeciesCreate(SpeciesBase):
    """Schema for creating a new species."""
    pass


class SpeciesUpdate(BaseModel):
    """Schema for updating species."""
    common_name: Optional[str] = Field(None, min_length=1, max_length=200)
    edibility_rating: Optional[int] = Field(None, ge=1, le=5)
    habitat_preferences: Optional[str] = None
    fruiting_season: Optional[str] = Field(None, max_length=100)
    cap_color: Optional[str] = Field(None, max_length=100)
    spore_print_color: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    warnings: Optional[str] = None


class Species(SpeciesBase):
    """Schema for species response."""
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SpeciesList(BaseModel):
    """Paginated list of species."""
    items: list[Species]
    total: int
    page: int
    page_size: int
    pages: int
