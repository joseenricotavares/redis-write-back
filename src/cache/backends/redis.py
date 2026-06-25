import json
import pickle
from typing import Any

import redis

from .base import CacheBackend, BackendConnectionError

class RedisBackend(CacheBackend):

    QUEUE_NAME = "write-back-queue"

    def __init__(self, client: redis.Redis) -> None:
        self.client = client
        self.client.ping()

    def get(self, key: str) -> bytes | None:
        return self.client.get(key)

    def set(self, key: str, value: Any, ttl: int) -> None:
        self.client.set(key, pickle.dumps(value), ex=ttl)

    def delete(self, key: str) -> None:
        self.client.delete(key)

    def get_object(self, key: str) -> Any | None:
        value = self.get(key)
        return None if value is None else pickle.loads(value)

    def enqueue(self, payload: dict[str, Any]) -> None:
        self.client.rpush(self.QUEUE_NAME, json.dumps(payload))

    def dequeue(self) -> tuple[bytes, bytes] | None:
        try:
            return self.client.blpop(self.QUEUE_NAME, timeout=0)
        # avoiding errors due to the closure of strategies loops
        except (redis.exceptions.ConnectionError, OSError, ValueError, AttributeError): 
            raise BackendConnectionError("Failed to connect to Redis backend.")