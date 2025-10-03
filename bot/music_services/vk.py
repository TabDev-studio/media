"""VK Music service integration."""

from __future__ import annotations

import importlib
from typing import Iterable, List, Optional

from .base import MusicService, Track


class VKMusicService(MusicService):
    service_name = "vk"

    def __init__(self, config) -> None:
        super().__init__(config)
        self._session = None
        self._api = None
        self._audio = None
        self._user_id: Optional[int] = None

    def authenticate(self) -> None:
        vk_module = _require_module("vk_api")
        if self.config.access_token:
            self._session = vk_module.VkApi(token=self.config.access_token)
        else:
            if not self.config.username or not self.config.password:
                raise RuntimeError(
                    "VK credentials missing. Set VK_ACCESS_TOKEN or VK_USERNAME/VK_PASSWORD."
                )
            self._session = vk_module.VkApi(
                login=self.config.username,
                password=self.config.password,
                auth_handler=_two_factor_handler,
            )
            self._session.auth()
        self._api = self._session.get_api()
        audio_module = importlib.import_module("vk_api.audio")
        self._audio = audio_module.VkAudio(self._session)
        self._user_id = self._audio.user_id

    def list_saved_tracks(self) -> Iterable[Track]:
        assert self._audio is not None
        for item in self._audio.get_iter(owner_id=self._user_id):
            yield Track(
                title=item.get("title", ""),
                artist=item.get("artist", ""),
                album=(item.get("album", {}) or {}).get("title"),
                isrc=item.get("isrc"),
            )

    def create_playlist(self, name: str, description: str | None = None) -> str:
        assert self._api is not None and self._user_id is not None
        response = self._api.audio.addPlaylist(
            owner_id=self._user_id,
            title=name,
            description=description or "",
        )
        playlist_id = response.get("playlist_id") or response.get("id") or response
        return str(playlist_id)

    def add_tracks_to_playlist(self, playlist_id: str, tracks: Iterable[Track]) -> None:
        assert self._api is not None and self._audio is not None and self._user_id is not None
        audio_ids: List[str] = []
        for track in tracks:
            result = self._search_track(track)
            if result:
                owner_id, track_id = result
                audio_ids.append(f"{owner_id}_{track_id}")
        if not audio_ids:
            return
        self._api.audio.addToPlaylist(
            owner_id=self._user_id,
            playlist_id=int(playlist_id),
            audio_ids=",".join(audio_ids),
        )

    def _search_track(self, track: Track) -> Optional[tuple[int, int]]:
        assert self._audio is not None
        iterator = self._audio.search(track.search_query, count=1)
        for result in iterator:
            owner_id = result.get("owner_id")
            track_id = result.get("id")
            if owner_id and track_id:
                return int(owner_id), int(track_id)
        return None


def _require_module(name: str):
    if importlib.util.find_spec(name) is None:  # type: ignore[attr-defined]
        raise RuntimeError(
            f"Python package '{name}' is required for VK integration. Install it first."
        )
    return importlib.import_module(name)


def _two_factor_handler():  # pragma: no cover - interactive helper
    """Prompt user for a 2FA code when VK requests it."""

    code = input("Enter VK verification code: ")
    remember = True
    return code, remember
