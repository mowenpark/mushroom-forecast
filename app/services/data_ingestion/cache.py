"""Caching utilities for API responses."""

import json
from typing import Optional, Any
from functools import wraps
import hashlib

import redis.asyncio as redis

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


# kwargs whose values are live service objects (Redis client, DB session
# etc.) — their repr is non-deterministic (memory addresses) so they must
# be excluded from cache key generation.
_NON_KEY_KWARGS = frozenset({"redis_client", "db", "session", "db_session"})


def generate_cache_key(*args, **kwargs) -> str:
    """Generate a cache key from arguments, excluding live service objects."""
    stable_kwargs = {k: v for k, v in kwargs.items() if k not in _NON_KEY_KWARGS}
    key_data = json.dumps(
        {"args": args, "kwargs": stable_kwargs}, sort_keys=True, default=str
    )
    return hashlib.md5(key_data.encode()).hexdigest()


class CacheService:
    """Service for caching API responses with Redis."""

    def __init__(self, redis_client: Optional[redis.Redis] = None):
        self.redis_client = redis_client
        self.enabled = settings.CACHE_ENABLED and redis_client is not None

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        if not self.enabled:
            return None

        try:
            value = await self.redis_client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.warning("Cache get failed", key=key, error=str(e))
            return None

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache with optional TTL."""
        if not self.enabled:
            return False

        try:
            ttl = ttl or settings.CACHE_TTL_SECONDS
            serialized = json.dumps(value, default=str)
            await self.redis_client.setex(key, ttl, serialized)
            return True
        except Exception as e:
            logger.warning("Cache set failed", key=key, error=str(e))
            return False

    async def delete(self, key: str) -> bool:
        """Delete value from cache."""
        if not self.enabled:
            return False

        try:
            await self.redis_client.delete(key)
            return True
        except Exception as e:
            logger.warning("Cache delete failed", key=key, error=str(e))
            return False

    async def clear_pattern(self, pattern: str) -> int:
        """Clear all keys matching a pattern."""
        if not self.enabled:
            return 0

        try:
            keys = await self.redis_client.keys(pattern)
            if keys:
                return await self.redis_client.delete(*keys)
            return 0
        except Exception as e:
            logger.warning("Cache clear pattern failed", pattern=pattern, error=str(e))
            return 0


def cached(ttl: Optional[int] = None, key_prefix: str = ""):
    """
    Decorator for caching function results.

    Usage:
        @cached(ttl=3600, key_prefix="weather")
        async def get_weather(lat, lon):
            ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract redis client from kwargs if available
            redis_client = kwargs.get("redis_client")
            cache = CacheService(redis_client)

            if not cache.enabled:
                return await func(*args, **kwargs)

            # Generate cache key
            cache_key = f"{key_prefix}:{func.__name__}:{generate_cache_key(*args, **kwargs)}"

            # Try to get from cache
            cached_value = await cache.get(cache_key)
            if cached_value is not None:
                logger.debug("Cache hit", key=cache_key)
                return cached_value

            # Call function and cache result
            logger.debug("Cache miss", key=cache_key)
            result = await func(*args, **kwargs)

            if result is not None:
                await cache.set(cache_key, result, ttl)

            return result

        return wrapper
    return decorator
