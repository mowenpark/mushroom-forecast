"""API dependencies."""

from typing import AsyncGenerator, Optional
import redis.asyncio as redis

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db


# Redis client cache (initialized on first use)
_redis_client: Optional[redis.Redis] = None


async def get_redis() -> AsyncGenerator[Optional[redis.Redis], None]:
    """Get Redis client dependency."""
    global _redis_client

    if not settings.CACHE_ENABLED or not settings.REDIS_URL:
        yield None
        return

    if _redis_client is None:
        try:
            _redis_client = redis.from_url(
                str(settings.REDIS_URL),
                encoding="utf-8",
                decode_responses=True,
            )
        except Exception:
            # Fail open: caching is best-effort.
            yield None
            return

    yield _redis_client


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Get database session dependency."""
    async for session in get_db():
        yield session
