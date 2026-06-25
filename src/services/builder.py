from dataclasses import dataclass
import redis
import psycopg2

from src.cache import RedisBackend, CacheStrategyFactory
from src.services.base import DomainService
from src.domain.artist import ArtistStore, ArtistService

@dataclass
class Services:
    artist: ArtistService

class ServiceBuilder:
    def __init__(
        self,
        cache_mode: str,
        db_conn: psycopg2.extensions.connection,
        redis_client: redis.Redis,
    ) -> None:
        self.cache_mode = cache_mode
        self.db_conn = db_conn
        self.redis_client = redis_client
        self.cache_backend = RedisBackend(redis_client)
        self.strategy_factory = CacheStrategyFactory(
            backend=self.cache_backend,
            cache_mode=self.cache_mode,
        )

    def build_services(self) -> Services:
        return Services(
            artist=self._build_artist_service(),
        )

    def _build_service_with_strategy(
        self,
        service_class,
        *args,
        **kwargs,
    ) -> DomainService:
        service = service_class(strategy=None, *args, **kwargs)
        strategy = self.strategy_factory.build(executor=service)
        service.strategy = strategy
        return service

    def _build_artist_service(self) -> ArtistService:
        return self._build_service_with_strategy(
            ArtistService,
            artist_store=ArtistStore(self.db_conn),
        )