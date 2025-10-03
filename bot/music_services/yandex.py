"""Yandex Music service integration."""

from __future__ import annotations

import importlib
from typing import Dict, Iterable, List, Optional, Tuple

from .base import MusicService, Track


class YandexMusicService(MusicService):
    service_name = "yandex"

    def __init__(self, config) -> None:
        super().__init__(config)
        self._client = None
        self._playlist_cache: Dict[str, object] = {}

    def authenticate(self) -> None:
        yandex_module = _require_module("yandex_music")
        token = self.config.access_token
        if not token:
            raise RuntimeError(
                "Yandex Music token is required. Set YANDEX_MUSIC_TOKEN environment variable."
            )
        self._client = yandex_module.Client(token).init()

    def list_saved_tracks(self) -> Iterable[Track]:
        assert self._client is not None
        likes = self._client.users_likes_tracks()
        if not likes:
            return []
        track_ids = [track.track_id for track in likes.tracks]
        for chunk in _chunk(track_ids, 50):
            yandex_tracks = self._client.tracks(chunk)
            for item in yandex_tracks:
                artists = getattr(item, "artists", []) or []
                artist_name = ", ".join(
                    artist.name for artist in artists if getattr(artist, "name", None)
                )
                album_title = None
                albums = getattr(item, "albums", []) or []
                if albums:
                    album_title = getattr(albums[0], "title", None)
                yield Track(
                    title=getattr(item, "title", ""),
                    artist=artist_name,
                    album=album_title,
                    isrc=getattr(item, "content_warning", None),
                )

    def create_playlist(self, name: str, description: str | None = None) -> str:
        assert self._client is not None
        playlist = self._client.users_playlists_create(name, visibility="private")
        if not playlist:
            raise RuntimeError("Failed to create playlist on Yandex Music")
        playlist_id = _playlist_key(playlist.uid, playlist.kind)
        self._playlist_cache[playlist_id] = playlist
        return playlist_id

    def add_tracks_to_playlist(self, playlist_id: str, tracks: Iterable[Track]) -> None:
        assert self._client is not None
        playlist = self._get_playlist(playlist_id)
        track_list = list(tracks)
        for chunk in _chunk(track_list, 20):
            matched = [self._search_track(track) for track in chunk]
            for result in matched:
                if not result:
                    continue
                track_id, album_id = result
                playlist = playlist.insert_track(track_id=track_id, album_id=album_id)
                if playlist:
                    self._playlist_cache[playlist_id] = playlist

    def _get_playlist(self, playlist_id: str):
        playlist = self._playlist_cache.get(playlist_id)
        if playlist is not None:
            return playlist
        assert self._client is not None
        uid, kind = _parse_playlist_key(playlist_id)
        playlist = self._client.users_playlists(kind=kind, user_id=uid)
        if isinstance(playlist, list):
            playlist = playlist[0]
        self._playlist_cache[playlist_id] = playlist
        return playlist

    def _search_track(self, track: Track) -> Optional[Tuple[int, int]]:
        assert self._client is not None
        search_result = self._client.search(track.search_query, type_="track")
        if not search_result or not search_result.tracks or not search_result.tracks.results:
            return None
        track_obj = search_result.tracks.results[0]
        album_id = None
        if getattr(track_obj, "albums", None):
            album = track_obj.albums[0]
            album_id = getattr(album, "id", None)
        if album_id is None:
            album_id = getattr(track_obj, "albums_ids", [None])[0]
        if album_id is None:
            return None
        return int(track_obj.id), int(album_id)


def _chunk(items: Iterable, size: int) -> List[list]:
    chunk: List = []
    chunks: List[list] = []
    for item in items:
        chunk.append(item)
        if len(chunk) >= size:
            chunks.append(chunk)
            chunk = []
    if chunk:
        chunks.append(chunk)
    return chunks


def _playlist_key(uid: int | str, kind: int | str) -> str:
    return f"{uid}:{kind}"


def _parse_playlist_key(value: str) -> Tuple[int, int]:
    uid, kind = value.split(":", 1)
    return int(uid), int(kind)


def _require_module(name: str):
    if importlib.util.find_spec(name) is None:  # type: ignore[attr-defined]
        raise RuntimeError(
            f"Python package '{name}' is required for Yandex Music integration. Install it first."
        )
    return importlib.import_module(name)
