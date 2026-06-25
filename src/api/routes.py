from flask import Flask, request
from src.domain.artist.service import ArtistService
from src.services.builder import Services

class RouteRegistry:
    def register_routes(self, app: Flask, services: Services) -> None:
        self._register_artist_routes(app, services.artist)

    def _register_artist_routes(
        self,
        app: Flask,
        artist_service: ArtistService,
    ) -> None:
        @app.route("/artists/<int:artist_id>", methods=["GET"])
        def get_artist(artist_id: int):
            return artist_service.get_artist_by_id(artist_id)

        @app.route("/artists/<int:artist_id>", methods=["PUT"])
        def update_artist(artist_id: int):
            body = request.json or {}
            return artist_service.update_artist_name(artist_id, body["name"])