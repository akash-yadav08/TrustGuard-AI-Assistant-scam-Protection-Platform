"""Tiny cache with a Redis backend and an in-process fallback.

The fallback keeps development and tests working without Redis. It is per-process,
so in production run with REDIS_URL set (needed for shared rate limits and the
refresh-token denylist across workers).
"""
import json
import logging
import time
from typing import Any

import redis

from app.config import get_settings

log = logging.getLogger(__name__)


class Cache:
    def __init__(self) -> None:
        self._mem: dict[str, tuple[Any, float]] = {}
        self._redis: redis.Redis | None = None
        url = get_settings().redis_url
        if url:
            try:
                client = redis.Redis.from_url(url, socket_timeout=1, decode_responses=True)
                client.ping()
                self._redis = client
            except redis.RedisError as exc:
                log.warning("Redis unavailable (%s); using in-memory fallback", exc)

    @property
    def backend(self) -> str:
        return "redis" if self._redis else "memory"

    def get(self, key: str) -> Any | None:
        if self._redis:
            try:
                raw = self._redis.get(key)
                return json.loads(raw) if raw is not None else None
            except redis.RedisError:
                pass
        item = self._mem.get(key)
        if item and item[1] > time.time():
            return item[0]
        self._mem.pop(key, None)
        return None

    def set(self, key: str, value: Any, ttl: int) -> None:
        if self._redis:
            try:
                self._redis.set(key, json.dumps(value), ex=ttl)
                return
            except redis.RedisError:
                pass
        self._mem[key] = (value, time.time() + ttl)

    def incr_window(self, key: str, ttl: int) -> int:
        """Fixed-window counter; returns the count after incrementing."""
        if self._redis:
            try:
                pipe = self._redis.pipeline()
                pipe.incr(key)
                pipe.expire(key, ttl, nx=True)
                return int(pipe.execute()[0])
            except redis.RedisError:
                pass
        now = time.time()
        value, expires = self._mem.get(key, (0, now + ttl))
        if expires <= now:
            value, expires = 0, now + ttl
        value += 1
        self._mem[key] = (value, expires)
        return value


_cache: Cache | None = None


def get_cache() -> Cache:
    global _cache
    if _cache is None:
        _cache = Cache()
    return _cache
