from dataclasses import dataclass


@dataclass(slots=True)
class Artist:
    artist_id: int
    name: str
