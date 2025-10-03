"""SberZvuk (Zvuk) service integration via the public web API."""

from __future__ import annotations

import importlib
from typing import Iterable, Optional

from .base import MusicService, Track

_GRAPHQL_URL = "https://zvuk.com/api/tiny/graphql"
_LOGIN_URL = "https://zvuk.com/api/tiny/auth/login"

_LIBRARY_QUERY = """
query LibraryTracks($limit: Int!, $offset: Int!) {
  viewer {
    library {
      tracks(limit: $limit, offset: $offset) {
        total
        items {
          id
          title
          isrc
          albums { title id }
          artists { name }
        }
      }
    }
  }
}
"""

_CREATE_PLAYLIST_MUTATION = """
mutation CreatePlaylist($title: String!, $description: String) {
  playlistCreate(input: {title: $title, description: $description}) {
    playlist { id }
  }
}
"""

_ADD_TRACK_MUTATION = """
mutation AddTrack($playlistId: ID!, $trackId: ID!) {
  playlistAddTrack(input: {playlistId: $playlistId, trackId: $trackId}) {
    playlist { id }
  }
}
"""

_SEARCH_TRACK_QUERY = """
query SearchTrack($query: String!) {
  search(query: $query, limit: 1) {
    tracks {
      items { id title albums { id title } artists { name } }
    }
  }
}
"""


class SberZvukService(MusicService):
    service_name = "sberzvuk"

    def __init__(self, config) -> None:
        super().__init__(config)
        self._session = None

    def authenticate(self) -> None:
        requests_module = _require_requests()
        self._session = requests_module.Session()
        if self.config.access_token:
            self._session.headers["Authorization"] = f"Bearer {self.config.access_token}"
        elif self.config.username and self.config.password:
            self._login(self.config.username, self.config.password)
        else:
            raise RuntimeError(
                "Provide SberZvuk access token or username/password credentials."
            )

    def list_saved_tracks(self) -> Iterable[Track]:
        assert self._session is not None
        offset = 0
        limit = 100
        total = None
        while total is None or offset < total:
            payload = {
                "query": _LIBRARY_QUERY,
                "variables": {"limit": limit, "offset": offset},
            }
            response = self._session.post(_GRAPHQL_URL, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()
            library = (((data or {}).get("data", {})).get("viewer", {}) or {}).get("library", {})
            tracks_data = library.get("tracks", {})
            total = tracks_data.get("total", 0)
            for item in tracks_data.get("items", []):
                artists = item.get("artists", [])
                artist_name = ", ".join(artist.get("name") for artist in artists if artist.get("name"))
                albums = item.get("albums", [])
                album_title = albums[0].get("title") if albums else None
                yield Track(
                    title=item.get("title", ""),
                    artist=artist_name,
                    album=album_title,
                    isrc=item.get("isrc"),
                )
            offset += limit
            if total == 0:
                break

    def create_playlist(self, name: str, description: str | None = None) -> str:
        assert self._session is not None
        payload = {
            "query": _CREATE_PLAYLIST_MUTATION,
            "variables": {"title": name, "description": description},
        }
        response = self._session.post(_GRAPHQL_URL, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        playlist = ((data.get("data", {}) or {}).get("playlistCreate", {}) or {}).get("playlist")
        if not playlist:
            raise RuntimeError("Failed to create playlist on SberZvuk")
        return str(playlist["id"])

    def add_tracks_to_playlist(self, playlist_id: str, tracks: Iterable[Track]) -> None:
        assert self._session is not None
        for track in tracks:
            track_id = self._search_track(track)
            if not track_id:
                continue
            payload = {
                "query": _ADD_TRACK_MUTATION,
                "variables": {"playlistId": playlist_id, "trackId": track_id},
            }
            response = self._session.post(_GRAPHQL_URL, json=payload, timeout=30)
            response.raise_for_status()

    def _login(self, username: str, password: str) -> None:
        assert self._session is not None
        response = self._session.post(
            _LOGIN_URL,
            json={"login": username, "password": password},
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        token = (data.get("data", {}) or {}).get("accessToken") or data.get("accessToken")
        if not token:
            raise RuntimeError("Unable to obtain SberZvuk access token")
        self._session.headers["Authorization"] = f"Bearer {token}"

    def _search_track(self, track: Track) -> Optional[str]:
        assert self._session is not None
        payload = {"query": _SEARCH_TRACK_QUERY, "variables": {"query": track.search_query}}
        response = self._session.post(_GRAPHQL_URL, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        tracks = (((data.get("data", {}) or {}).get("search", {}) or {}).get("tracks", {}) or {}).get("items", [])
        if not tracks:
            return None
        return str(tracks[0].get("id"))


def _require_requests():
    if importlib.util.find_spec("requests") is None:  # type: ignore[attr-defined]
        raise RuntimeError("Python package 'requests' is required for SberZvuk integration.")
    return importlib.import_module("requests")
