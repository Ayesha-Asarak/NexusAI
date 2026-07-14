"""Redis connection and utilities."""

import json
from typing import Any

import redis.asyncio as aioredis

from core.config import get_settings

settings = get_settings()

redis_client: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    global redis_client
    if redis_client is None:
        redis_client = aioredis.from_url(
            str(settings.redis_url),
            encoding="utf-8",
            decode_responses=True,
        )
    return redis_client


async def close_redis() -> None:
    global redis_client
    if redis_client:
        await redis_client.close()
        redis_client = None


class RedisCache:
    def __init__(self, prefix: str = "nexusai") -> None:
        self.prefix = prefix

    def _key(self, key: str) -> str:
        return f"{self.prefix}:{key}"

    async def get(self, key: str) -> Any | None:
        client = await get_redis()
        value = await client.get(self._key(key))
        if value is None:
            return None
        return json.loads(value)

    async def set(self, key: str, value: Any, ttl: int = 3600) -> None:
        client = await get_redis()
        await client.set(self._key(key), json.dumps(value, default=str), ex=ttl)

    async def delete(self, key: str) -> None:
        client = await get_redis()
        await client.delete(self._key(key))

    async def increment(self, key: str, amount: int = 1) -> int:
        client = await get_redis()
        return await client.incrby(self._key(key), amount)
