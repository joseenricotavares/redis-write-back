import json
import pickle
import threading
from collections import defaultdict
from typing import Any, Callable

from ..backends.base import CacheBackend, Payload, BackendConnectionError
from .base import CacheStrategy


class WriteBackBasic(CacheStrategy):
    """Basic write-back strategy: write to cache immediately and persist asynchronously."""
    
    name = "write_back_basic"
    requires_executor = True

    def __init__(self, backend: CacheBackend, executor: Any) -> None:
        super().__init__()
        self.backend = backend
        self.executor = executor
        self.worker = threading.Thread(target=self._consume, daemon=True)
        self.worker.start()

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
        self.backend.set(key, value, ttl)
        self.backend.enqueue({ "key": key, "operation": operation, "payload": payload})

    def _consume(self) -> None:
        while True:
            try:
                _, raw = self.backend.dequeue()
                event = json.loads(raw)
                self.executor.execute(event["operation"], event["payload"])
                self._persist_complete(event["key"])
            except BackendConnectionError:
                break
            except Exception as e:
                print(f"Unexpected error in write-back consumer: {e}")
                break

    def wait_until_idle(self):
        self._wait_for_idle_default()


class WriteBackVersioned(CacheStrategy):
    """Write-back strategy that attaches a monotonically increasing version
    to each key and drops older events at persistence time (last-write-wins).
    """
    name = "write_back_versioned"
    requires_executor = True


    def __init__(self, backend: CacheBackend, executor: Any) -> None:
        super().__init__()
        self.backend = backend
        self.executor = executor
        self._versions: dict[str, int] = defaultdict(int)
        self._lock = threading.Lock()
        self.worker = threading.Thread(target=self._consume, daemon=True)
        self.worker.start()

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
        with self._lock:
            self._versions[key] = self._versions.get(key, 0) + 1
            version = self._versions[key]

        self.backend.set(key, {"value": value, "version": version}, ttl)

        payload_with_version = dict(payload)
        payload_with_version["key"] = key
        payload_with_version["value"] = value
        payload_with_version["version"] = version

        self.backend.enqueue({
            "operation": operation,
            "payload": payload_with_version,
            "key": key,
            "version": version,
        })

    def _consume(self) -> None:
        while True:
            try:
                msg = self.backend.dequeue()
                if not msg:
                    continue
                _, raw = msg
                event = json.loads(raw)
                key = event.get("key")
                ev_version = event.get("version", 0)

                # try to read current cached object version
                current = None
                if hasattr(self.backend, "get_object"):
                    try:
                        current = self.backend.get_object(key)
                    except Exception:
                        current = None
                else:
                    try:
                        rawv = self.backend.get(key)
                        current = None if rawv is None else pickle.loads(rawv)
                    except Exception:
                        current = None

                current_version = 0 if current is None else int(current.get("version", 0))

                # persist only if this event is the latest (or cache empty)
                if ev_version >= current_version:
                    self.executor.execute(event.get("operation"), event.get("payload"))

                self._persist_complete(key)
            except BackendConnectionError:
                break
            except Exception as e:
                print(f"Unexpected error in write-back consumer: {e}")
                break

    def wait_until_idle(self):
        self._wait_for_idle_default()

class WriteBackBatch(CacheStrategy):
    """Batching write-back: collect events into batches and persist together.
    Note: this implementation flushes when `batch_size` is reached (it is not time-based).
    """
    
    name = "write_back_batch"
    requires_executor = True

    def __init__(self, backend: CacheBackend, executor: Any, batch_size: int = 10) -> None:
        super().__init__()
        self.backend = backend
        self.executor = executor
        self._batch: list[dict[str, Any]] = []
        self.batch_size = batch_size
        self._batch_lock = threading.Lock()
        self.worker = threading.Thread(target=self._consume, daemon=True)
        self.worker.start()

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
        self.backend.set(key, value, ttl)
        self.backend.enqueue({"key": key, "operation": operation, "payload": payload})

    def _consume(self) -> None:
        while True:
            try:
                msg = self.backend.dequeue()
                if not msg:
                    continue
                _, raw = msg
                event = json.loads(raw)
                should_flush = False
                with self._batch_lock:
                    self._batch.append(event)
                    if len(self._batch) >= self.batch_size:
                        should_flush = True
                if should_flush:
                    self._flush_remaining_batch()
            except BackendConnectionError:
                break
            except Exception as e:
                print(f"Unexpected error in write-back consumer: {e}")
                break

    def _flush_remaining_batch(self) -> None:
        with self._batch_lock:
            if not self._batch:
                return
            events = self._batch
            self._batch = []
        try:
            self.executor.execute(
                "batch",
                {"events": events},
            )
        finally:
            for event in events:
                self._persist_complete(event["key"])

    def wait_until_idle(self):
        self._flush_remaining_batch()
        self._wait_for_idle_default()