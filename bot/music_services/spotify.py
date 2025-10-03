"""Spotify service integration."""

from __future__ import annotations

import importlib
from typing import Iterable, List

from .base import MusicService, Track


class SpotifyService(MusicService):
    service_name = "spotify"

    def __init__(self, config) -> None:
        super().__init__(config)
        self._client = None
        self._user_id: str | None = None

    def authenticate(self) -> None:
        spotipy_module = _require_module("spotipy")
        oauth = None
        if self.config.oauth:
            oauth = spotipy_module.oauth2.SpotifyOAuth(
                client_id=self.config.oauth.client_id,
                client_secret=self.config.oauth.client_secret,
                redirect_uri="http://localhost:8888/callback",
                scope="user-library-read playlist-modify-public playlist-modify-private",
                cache_path=None,
            )
        token = self.config.access_token
        if oauth and not token:
            token_info = oauth.get_access_token(as_dict=True)
            token = token_info["access_token"]
        if not token:
            raise RuntimeError(
                "Spotify access token is required. Set SPOTIFY_ACCESS_TOKEN or configure OAuth."
            )
        self._client = spotipy_module.Spotify(auth=token)
        me = self._client.me()
        self._user_id = me["id"]

    def list_saved_tracks(self) -> Iterable[Track]:
        assert self._client is not None
        offset = 0
        limit = 50
        while True:
            results = self._client.current_user_saved_tracks(limit=limit, offset=offset)
            items = results.get("items", [])
            if not items:
                break
            for item in items:
                track_data = item.get("track", {})
                artists = track_data.get("artists", [])
                artist_name = ", ".join(artist.get("name") for artist in artists if artist.get("name"))
                yield Track(
                    title=track_data.get("name", ""),
                    artist=artist_name,
                    album=(track_data.get("album", {}) or {}).get("name"),
                    isrc=(track_data.get("external_ids", {}) or {}).get("isrc"),
                )
            offset += limit
            if offset >= results.get("total", 0):
                break

    def create_playlist(self, name: str, description: str | None = None) -> str:
        assert self._client is not None and self._user_id is not None
        playlist = self._client.user_playlist_create(
            user=self._user_id,
            name=name,
            public=False,
            description=description or "",
        )
        return playlist["id"]

    def add_tracks_to_playlist(self, playlist_id: str, tracks: Iterable[Track]) -> None:
        assert self._client is not None
        uri_batches: List[List[str]] = []
        for chunk in self.chunk_tracks(tracks, 50):
            uris = [self._search_track_uri(track) for track in chunk]
            filtered = [uri for uri in uris if uri]
            if filtered:
                uri_batches.append(filtered)
        for uris in uri_batches:
            self._client.playlist_add_items(playlist_id, uris)

    def _search_track_uri(self, track: Track) -> str | None:
        assert self._client is not None
        query = track.search_query
        results = self._client.search(q=query, type="track", limit=1)
        tracks = results.get("tracks", {}).get("items", [])
        if tracks:
            return tracks[0]["uri"]
        return None


def _require_module(name: str):
    if importlib.util.find_spec(name) is None:  # type: ignore[attr-defined]
        raise RuntimeError(
            f"Python package '{name}' is required for Spotify integration. Install it first."
        )
    return importlib.import_module(name)
