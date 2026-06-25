from typing import Any, Callable

from ..backends.base import CacheBackend, Payload
from .base import CacheStrategy


class WriteThrough(CacheStrategy):
    
    name = "write_through"
    requires_executor = False

    def __init__(self, backend: CacheBackend) -> None:
        super().__init__()
        self.backend = backend

    def _do_write(
        self,
        *,
        key: str,
        value: Any,
        operation: str,
        payload: Payload,
        writer: Callable[[], None],
        ttl: int,
    ) -> None:
        
        writer()
        self.backend.set(key, value, ttl)

        self._persist_complete(key)

    def wait_until_idle(self):
        pass