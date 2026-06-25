from abc import ABC, abstractmethod
from typing import Any

Payload = dict[str, Any]
QueueMessage = tuple[bytes, bytes] | None


class BackendConnectionError(Exception):
    """Raised when the cache backend cannot be connected."""
    pass


class CacheBackend(ABC):

    @abstractmethod
    def get(self, key: str) -> bytes | None:
        pass

    @abstractmethod
    def set(self, key: str, value: Any, ttl: int) -> None:
        pass

    @abstractmethod
    def delete(self, key: str) -> None:
        pass

    @abstractmethod
    def enqueue(self, payload: Payload) -> None:
        pass

    @abstractmethod
    def dequeue(self) -> QueueMessage:
        pass