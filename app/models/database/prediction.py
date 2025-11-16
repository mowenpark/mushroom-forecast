"""Prediction database model for caching ML predictions."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import String, Integer, Float, DateTime, Date, ForeignKey, Index, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from geoalchemy2 import Geography

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.database.species import Species


class Prediction(Base):
    """ML prediction model for species occurrence probabilities."""

    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    species_id: Mapped[int] = mapped_column(Integer, ForeignKey("species.id"), nullable=False, index=True)

    # Region for prediction - using a bounding box or polygon
    # Store as geography type for spatial queries
    region_center: Mapped[str] = mapped_column(
        Geography(geometry_type="POINT", srid=4326),
        nullable=False
    )

    # Bounding box coordinates (for rectangular regions)
    bbox_north: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_south: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_east: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_west: Mapped[float] = mapped_column(Float, nullable=False)

    # Prediction metadata
    prediction_date: Mapped[datetime] = mapped_column(Date, nullable=False, index=True)
    target_date: Mapped[datetime] = mapped_column(Date, nullable=True)  # When the prediction is for

    # Grid resolution (meters between grid points)
    grid_resolution_meters: Mapped[int] = mapped_column(Integer, nullable=False, default=1000)

    # Probability grid stored as JSONB for efficiency
    # Format: {"grid": [[lat1, lon1, prob1], [lat2, lon2, prob2], ...]}
    # or {"grid": {"cells": [...], "resolution": 1000, "bounds": [...]}}
    probability_grid: Mapped[dict] = mapped_column(JSON, nullable=False)

    # Weather conditions at time of prediction
    weather_conditions: Mapped[dict] = mapped_column(JSON, nullable=True)

    # Model metadata
    model_version: Mapped[str] = mapped_column(String(50), nullable=True)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)  # When to invalidate cache

    # Relationships
    species: Mapped["Species"] = relationship("Species", back_populates="predictions")

    # Indexes for efficient queries
    __table_args__ = (
        Index("idx_prediction_region_center", "region_center", postgresql_using="gist"),
        Index("idx_prediction_species_date", "species_id", "prediction_date"),
        Index("idx_prediction_target_date", "target_date"),
        Index("idx_prediction_expires_at", "expires_at"),
    )

    def __repr__(self) -> str:
        return f"<Prediction(id={self.id}, species_id={self.species_id}, date={self.prediction_date})>"
