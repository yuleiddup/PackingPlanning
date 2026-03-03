"""
Redis Cache Manager with graceful fallback

Provides caching capabilities for frequently accessed data with automatic
fallback to database queries when Redis is unavailable.

Features:
- 5-minute TTL for reference data
- Explicit cache invalidation
- Graceful degradation when Redis unavailable
- Automatic serialization/deserialization
- Cache key generation utilities
"""

import json
import redis.asyncio as redis
from typing import Optional, Any, Callable
from datetime import timedelta
from app.core.config import settings
from app.utils.logger import logger


class CacheManager:
    """Redis cache manager with automatic fallback"""

    def __init__(self):
        self._redis: Optional[redis.Redis] = None
        self._enabled = False

    async def initialize(self):
        """Initialize Redis connection"""
        try:
            if not hasattr(settings, 'REDIS_URL') or not settings.REDIS_URL:
                logger.warning("REDIS_URL not configured, caching disabled")
                return

            self._redis = redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2
            )

            # Test connection
            await self._redis.ping()
            self._enabled = True
            logger.info("Redis cache initialized successfully")

        except Exception as e:
            logger.warning(f"Failed to initialize Redis cache: {e}. Caching disabled, using fallback.")
            self._redis = None
            self._enabled = False

    async def close(self):
        """Close Redis connection"""
        if self._redis:
            await self._redis.close()
            logger.info("Redis connection closed")

    def is_available(self) -> bool:
        """Check if cache is available"""
        return self._enabled and self._redis is not None

    async def get(
        self,
        key: str,
        fallback: Optional[Callable] = None
    ) -> Optional[Any]:
        """
        Get value from cache with optional fallback

        Args:
            key: Cache key
            fallback: Async function to call if cache miss or unavailable

        Returns:
            Cached value or fallback result
        """
        if not self.is_available():
            if fallback:
                return await fallback()
            return None

        try:
            value = await self._redis.get(key)
            if value is not None:
                logger.debug(f"Cache HIT: {key}")
                return json.loads(value)

            logger.debug(f"Cache MISS: {key}")
            if fallback:
                result = await fallback()
                if result is not None:
                    await self.set(key, result)
                return result

        except Exception as e:
            logger.error(f"Cache GET error for key '{key}': {e}")
            if fallback:
                return await fallback()

        return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: int = 300  # 5 minutes default
    ) -> bool:
        """
        Set value in cache with TTL

        Args:
            key: Cache key
            value: Value to cache (will be JSON serialized)
            ttl: Time to live in seconds (default 5 minutes)

        Returns:
            True if successful, False otherwise
        """
        if not self.is_available():
            return False

        try:
            serialized = json.dumps(value, ensure_ascii=False, default=str)
            await self._redis.setex(
                key,
                timedelta(seconds=ttl),
                serialized
            )
            logger.debug(f"Cache SET: {key} (TTL: {ttl}s)")
            return True

        except Exception as e:
            logger.error(f"Cache SET error for key '{key}': {e}")
            return False

    async def delete(self, key: str) -> bool:
        """
        Delete key from cache

        Args:
            key: Cache key to delete

        Returns:
            True if successful, False otherwise
        """
        if not self.is_available():
            return False

        try:
            await self._redis.delete(key)
            logger.debug(f"Cache DELETE: {key}")
            return True

        except Exception as e:
            logger.error(f"Cache DELETE error for key '{key}': {e}")
            return False

    async def invalidate_pattern(self, pattern: str) -> int:
        """
        Invalidate all keys matching pattern

        Args:
            pattern: Pattern to match (e.g., "projects:*")

        Returns:
            Number of keys deleted
        """
        if not self.is_available():
            return 0

        try:
            keys = await self._redis.keys(pattern)
            if keys:
                deleted = await self._redis.delete(*keys)
                logger.info(f"Cache INVALIDATE: {pattern} ({deleted} keys)")
                return deleted
            return 0

        except Exception as e:
            logger.error(f"Cache INVALIDATE error for pattern '{pattern}': {e}")
            return 0

    async def get_stats(self) -> dict:
        """
        Get cache statistics

        Returns:
            Dictionary with cache stats
        """
        if not self.is_available():
            return {"enabled": False, "available": False}

        try:
            info = await self._redis.info("stats")
            return {
                "enabled": True,
                "available": True,
                "hits": info.get("keyspace_hits", 0),
                "misses": info.get("keyspace_misses", 0),
                "hit_rate": self._calculate_hit_rate(
                    info.get("keyspace_hits", 0),
                    info.get("keyspace_misses", 0)
                )
            }

        except Exception as e:
            logger.error(f"Failed to get cache stats: {e}")
            return {"enabled": True, "available": False, "error": str(e)}

    @staticmethod
    def _calculate_hit_rate(hits: int, misses: int) -> float:
        """Calculate cache hit rate"""
        total = hits + misses
        return round((hits / total * 100) if total > 0 else 0, 2)

    # Convenience methods for common cache keys

    @staticmethod
    def key_projects_list() -> str:
        """Generate cache key for projects list"""
        return "projects:list"

    @staticmethod
    def key_project(project_id: int) -> str:
        """Generate cache key for single project"""
        return f"projects:{project_id}"

    @staticmethod
    def key_materials_categories() -> str:
        """Generate cache key for material categories"""
        return "materials:categories"

    @staticmethod
    def key_users_list() -> str:
        """Generate cache key for users list"""
        return "users:list"


# Global cache manager instance
cache = CacheManager()


async def init_cache():
    """Initialize cache on app startup"""
    await cache.initialize()


async def close_cache():
    """Close cache on app shutdown"""
    await cache.close()
