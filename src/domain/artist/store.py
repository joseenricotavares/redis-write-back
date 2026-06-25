import psycopg2
from typing import Optional
from psycopg2.extensions import connection as PGConnection

from src.domain.artist.model import Artist


class ArtistStore:

    def __init__(self, conn: PGConnection) -> None:
        self.conn = conn

    def get_by_id(self, artist_id: int) -> Optional[Artist]:
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT artist_id, name
                    FROM artist
                    WHERE artist_id = %s
                    """,
                    (artist_id,),
                )
                row = cur.fetchone()
                if row is None:
                    return None
                return Artist(artist_id=row[0], name=row[1])
        except psycopg2.Error:
            self.conn.rollback()
            raise

    def update(self, artist_id: int, name: str) -> None:
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE artist
                    SET name = %s
                    WHERE artist_id = %s
                    """,
                    (name, artist_id),
                )
            self.conn.commit()
        except psycopg2.Error:
            self.conn.rollback()
            raise
