import time
from flask import Flask, request
import psycopg2
import redis

from src.services import ServiceBuilder
from src.api.routes import RouteRegistry

def create_app(
    cache_mode: str,
    db_conn: psycopg2.extensions.connection,
    redis_client: redis.Redis,
) -> Flask:
    services = ServiceBuilder(
        cache_mode=cache_mode,
        db_conn=db_conn,
        redis_client=redis_client,
    ).build_services()

    app = Flask(__name__)
    RouteRegistry().register_routes(app, services)

    @app.before_request
    def before_request_func():
        request.start_time = time.time()

    @app.after_request
    def after_request_func(response):
        duration = time.time() - request.start_time
        print(f"Request to {request.path} took {duration:.4f} seconds")
        return response

    return app