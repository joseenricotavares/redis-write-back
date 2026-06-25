from typing import Optional
from src.cache.backends.base import CacheBackend
from src.cache.strategies import *

class Strategies:
    write_back_basic = WriteBackBasic
    write_back_versioned = WriteBackVersioned
    write_back_batch = WriteBackBatch
    write_through = WriteThrough

class CacheStrategyFactory:
    def __init__(self, backend: CacheBackend, cache_mode: str) -> None:
        self.backend = backend
        self.cache_mode = cache_mode

    @staticmethod
    def available_strategies() -> dict[str, type[CacheStrategy]]:
        return CacheStrategy.registry

    def build(self, executor: Optional[object] = None, **strategy_kwargs,) -> CacheStrategy:
        try:
            strategy_cls = CacheStrategy.registry[self.cache_mode]
        except KeyError:
            raise ValueError(f"Unknown cache mode: {self.cache_mode}")

        kwargs = {"backend": self.backend, **strategy_kwargs}

        if strategy_cls.requires_executor:
            if executor is None:
                raise ValueError(f"{self.cache_mode} requires an executor")
            kwargs["executor"] = executor

        return strategy_cls(**kwargs)