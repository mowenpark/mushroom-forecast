"""Database initialization utilities."""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger

logger = get_logger(__name__)


async def init_db(session: AsyncSession) -> None:
    """Initialize database with required extensions and initial data."""

    # Enable PostGIS extension
    try:
        await session.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        await session.execute(text("CREATE EXTENSION IF NOT EXISTS postgis_topology"))
        await session.commit()
        logger.info("PostGIS extensions enabled successfully")
    except Exception as e:
        logger.error("Failed to enable PostGIS extensions", error=str(e))
        raise


async def check_db_connection(session: AsyncSession) -> bool:
    """Check if database connection is healthy."""
    try:
        await session.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.error("Database connection check failed", error=str(e))
        return False
