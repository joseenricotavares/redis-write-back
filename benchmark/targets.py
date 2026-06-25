import sys
import time
from dataclasses import dataclass
from typing import Any, Callable
import redis
import psycopg2

from src.cache import CacheStrategyFactory
from src.cache.backends import RedisBackend
from src.cache.strategies.base import CacheStrategy
from src.services import ServiceBuilder


@dataclass
class TargetContext:
    strategy: CacheStrategy
    writer_func: Callable[[int, str], None]
    cleanup: Callable[[], None]


class MockExecutor:    
    def execute(self, operation: str, payload: dict[str, Any]) -> None:
        time.sleep(0.01)  # simulates execution time


def _create_redis_client() -> redis.Redis:
    try:
        client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=False)
        client.ping()
        return client
    except Exception as e:
        print(f"Error connecting to Redis: {e}")
        sys.exit(1)

def _create_postgres_connection() -> psycopg2.extensions.connection:
    try:
        return psycopg2.connect(
            dbname="chinook",
            user="user",
            password="password",
            host="localhost",
            port="5432",
        )
    except Exception as e:
        print(f"Error connecting to PostgreSQL: {e}")
        sys.exit(1)


def setup_target(target: str, cache_mode: str, **strategy_kwargs) -> TargetContext:
    """Set up the target for benchmarking."""
    
    redis_client = _create_redis_client()
    redis_client.flushdb()

    if target == "mock":
        backend = RedisBackend(redis_client)
        executor = MockExecutor()
        factory = CacheStrategyFactory(backend=backend, cache_mode=cache_mode)
        strategy = factory.build(executor=executor, **strategy_kwargs)
        
        def writer_func(key: str, val: Any) -> None:
            time.sleep(0.01) # simulates write time

        def cleanup() -> None:
            redis_client.close()

        return TargetContext(strategy, writer_func, cleanup)

    elif target == "artist_service":
        db_conn = _create_postgres_connection()
        builder = ServiceBuilder(
            cache_mode=cache_mode, 
            db_conn=db_conn, 
            redis_client=redis_client
        )
        services = builder.build_services()
        artist_service = services.artist
        strategy = artist_service.strategy
        
        def writer_func(artist_id: int, name: str) -> None:
            artist_service.artist_store.update(artist_id, name)

        def cleanup() -> None:
            redis_client.close()
            db_conn.close()

        return TargetContext(strategy, writer_func, cleanup)
    
    else:
        redis_client.close()
        raise ValueError(f"Unknown target: {target}")