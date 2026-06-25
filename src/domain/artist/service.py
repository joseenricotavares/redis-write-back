from typing import Optional, Any

from src.cache.strategies.base import CacheStrategy
from src.domain.artist import Artist
from src.domain.artist import ArtistStore
from src.services.base import DomainService

class ArtistService(DomainService):

    ARTIST_TTL = 60

    def __init__(self, strategy: CacheStrategy, artist_store: ArtistStore) -> None:
        self.strategy = strategy
        self.artist_store = artist_store

    def get_artist_by_id(self, artist_id: int) -> Optional[str]:
        artist = self.strategy.read(
            key=f"artist:{artist_id}",
            loader=lambda: self.artist_store.get_by_id(artist_id),
            ttl=self.ARTIST_TTL,
        )
        return artist.name if artist is not None else None

    def update_artist_name(self, artist_id: int, name: str) -> str:
        artist = Artist(artist_id=artist_id, name=name)
        self.strategy.write(
            key=f"artist:{artist_id}",
            value=artist,
            operation="update_artist",
            payload={"artist_id": artist_id, "name": name},
            writer=lambda: self.artist_store.update(artist_id, name),
            ttl=self.ARTIST_TTL,
        )
        return "OK"

    def execute(self, operation: str, payload: dict[str, Any]) -> None:
        if operation == "update_artist":
            self.artist_store.update(payload["artist_id"], payload["name"])
            return
        
        elif operation == "batch":
            for event in payload.get("events", []):
                self.execute(event.get("operation"), event.get("payload"))
            return
        raise ValueError(f"Unknown operation: {operation}")