import threading
import time
from abc import ABC, abstractmethod
from typing import Any, Callable
from collections import defaultdict

Payload = dict[str, Any]


class CacheStrategy(ABC):
    requires_executor = False
    registry: dict[str, type["CacheStrategy"]] = {}

    name: str

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)

        if hasattr(cls, "name"):
            CacheStrategy.registry[cls.name] = cls

    def __init__(self) -> None:
        self.observer = None
        self._write_timestamps: dict[str, list[int]] = defaultdict(list)
        self._pending_count = 0
        self._pending_lock = threading.Lock()
        self._idle_event = threading.Event()
        self._idle_event.set()

    def attach_observer(self, observer: Any) -> None:
            self.observer = observer

    def read(self, key: str, loader: Callable[[], Any], ttl: int) -> Any:
        cached = self.backend.get_object(key)
        if cached is not None:
            return cached
        value = loader()
        if value is not None:
            self.backend.set(key, value, ttl)
        return value

    def write(self, *, key: str, value: Any,
        operation: str, payload: Payload,
        writer: Callable[[], None], ttl: int,
    ) -> None:
        write_ts = time.time_ns()

        with self._pending_lock:
            self._write_timestamps[key].append(write_ts)
            self._pending_count += 1
            self._idle_event.clear()

        self._do_write(
            key=key,
            value=value,
            operation=operation,
            payload=payload,
            writer=writer,
            ttl=ttl,
        )

    @abstractmethod
    def _do_write(self, *, key: str, value: Any,
        operation: str, payload: Payload,
        writer: Callable[[], None], ttl: int,
    ) -> None:
        """Subclasses implement persistence behavior."""
        pass

    def _persist_complete(self, key: str) -> None:
        """Subclass calls this when persistence is complete."""
        persist_ts = time.time_ns()
        write_ts = None

        with self._pending_lock:
            timestamps = self._write_timestamps.get(key)
            if timestamps:
                write_ts = timestamps.pop(0)
            self._pending_count -= 1
            if self._pending_count == 0:
                self._idle_event.set()
        if write_ts is not None and self.observer:
            self.observer.on_persist(key, write_ts, persist_ts)

    def _wait_for_idle_default(self) -> None:
        """Helper for async strategies"""
        self._idle_event.wait()

    @abstractmethod
    def wait_until_idle(self) -> None:
        pass