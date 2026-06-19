"""SQLAlchemy base configuration."""

from sqlalchemy.ext.declarative import declarative_base

# Create base class for all models
Base = declarative_base()

# Import all models here for Alembic to detect them
# This needs to be updated when new models are added
