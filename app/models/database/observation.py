"""Observation database model for mushroom sightings."""

from datetime import datetime, date as date_
from typing import TYPE_CHECKING

from sqlalchemy import String, Integer, Float, DateTime, Date, ForeignKey, Index, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from geoalchemy2 import Geography
import enum

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.database.species import Species


class ObservationSource(str, enum.Enum):
    """Source of observation data."""
    INATURALIST = "inaturalist"
    GBIF = "gbif"
    MANUAL = "manual"


class Observation(Base):
    """Mushroom observation/occurrence model."""

    __tablename__ = "observations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    species_id: Mapped[int] = mapped_column(Integer, ForeignKey("species.id"), nullable=False, index=True)

    # Geospatial data - using Geography type for accurate distance calculations
    # SRID 4326 = WGS 84 (standard lat/lon)
    location: Mapped[str] = mapped_column(
        Geography(geometry_type="POINT", srid=4326),
        nullable=False
    )

    # Temporal data
    observed_date: Mapped[date_] = mapped_column(Date, nullable=False, index=True)

    # Source tracking
    source: Mapped[ObservationSource] = mapped_column(
        Enum(ObservationSource),
        nullable=False,
        default=ObservationSource.MANUAL
    )
    external_id: Mapped[str] = mapped_column(String(100), nullable=True)  # ID from external API

    # Data quality
    coordinate_uncertainty_meters: Mapped[float] = mapped_column(Float, nullable=True)
    quality_grade: Mapped[str] = mapped_column(String(50), nullable=True)  # e.g., "research", "casual"

    # Additional metadata
    observer_name: Mapped[str] = mapped_column(String(200), nullable=True)
    photo_url: Mapped[str] = mapped_column(String(500), nullable=True)
    notes: Mapped[str] = mapped_column(String(1000), nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    species: Mapped["Species"] = relationship("Species", back_populates="observations")

    # Indexes for efficient geospatial and temporal queries
    __table_args__ = (
        Index("idx_observation_location", "location", postgresql_using="gist"),
        Index("idx_observation_date", "observed_date"),
        Index("idx_observation_species_date", "species_id", "observed_date"),
        Index("idx_observation_source_external_id", "source", "external_id", unique=True),
    )

    def __repr__(self) -> str:
        return f"<Observation(id={self.id}, species_id={self.species_id}, date={self.observed_date})>"
