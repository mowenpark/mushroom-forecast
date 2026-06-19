"""Species database model."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import String, Integer, Float, DateTime, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.database.observation import Observation
    from app.models.database.prediction import Prediction


class Species(Base):
    """Edible mushroom species model."""

    __tablename__ = "species"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    scientific_name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    common_name: Mapped[str] = mapped_column(String(200), nullable=False)

    # Edibility rating: 1-5 (1=toxic, 2=inedible, 3=edible with caution, 4=good edible, 5=choice edible)
    edibility_rating: Mapped[int] = mapped_column(Integer, nullable=False)

    # Habitat and ecology information (stored as text for flexibility)
    habitat_preferences: Mapped[str] = mapped_column(Text, nullable=True)
    fruiting_season: Mapped[str] = mapped_column(String(100), nullable=True)  # e.g., "Spring-Fall"

    # Physical characteristics for identification
    cap_color: Mapped[str] = mapped_column(String(100), nullable=True)
    spore_print_color: Mapped[str] = mapped_column(String(100), nullable=True)

    # Additional metadata
    description: Mapped[str] = mapped_column(Text, nullable=True)
    warnings: Mapped[str] = mapped_column(Text, nullable=True)  # Safety warnings, lookalikes, etc.

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    observations: Mapped[list["Observation"]] = relationship("Observation", back_populates="species")
    predictions: Mapped[list["Prediction"]] = relationship("Prediction", back_populates="species")

    # Indexes for efficient queries
    __table_args__ = (
        Index("idx_species_edibility", "edibility_rating"),
        Index("idx_species_scientific_name_trgm", "scientific_name"),  # For text search
    )

    def __repr__(self) -> str:
        return f"<Species(id={self.id}, scientific_name='{self.scientific_name}', common_name='{self.common_name}')>"
