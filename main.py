import os
import psycopg2
import redis
from src.api import create_app

CACHE_MODE = os.getenv("CACHE_MODE", "write_back_basic")
APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = int(os.getenv("APP_PORT", 5555))

db_conn = psycopg2.connect(
    dbname="chinook",
    user="user",
    password="password",
    host="localhost",
    port="5432",
)

redis_client = redis.Redis(
    host="localhost",
    port=6379,
    db=0,
)

def main() -> None:
    app = create_app(
        cache_mode=CACHE_MODE,
        db_conn=db_conn,
        redis_client=redis_client,
    )
    app.run(
        host=APP_HOST,
        port=APP_PORT,
        debug=True,
    )

if __name__ == "__main__":
    main()