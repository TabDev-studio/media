"""High level music transfer orchestration."""

from __future__ import annotations

from typing import Dict

from .music_services import SERVICE_REGISTRY, MusicService


class TransitManager:
    """Coordinates reading music from a source and writing to a destination."""

    def __init__(self, services_config: Dict[str, object]) -> None:
        self._services_config = services_config
        self._instances: Dict[str, MusicService] = {}

    def transfer(self, source_name: str, destination_name: str, playlist_name: str) -> int:
        source = self._get_service(source_name)
        destination = self._get_service(destination_name)

        source.authenticate()
        destination.authenticate()

        tracks = list(source.list_saved_tracks())
        if not tracks:
            return 0

        playlist_id = destination.ensure_playlist(
            name=playlist_name,
            description=f"Transit playlist imported from {source_name}",
        )
        destination.add_tracks_to_playlist(playlist_id, tracks)
        return len(tracks)

    def _get_service(self, name: str) -> MusicService:
        normalized = name.lower()
        if normalized in self._instances:
            return self._instances[normalized]
        if normalized not in SERVICE_REGISTRY:
            raise KeyError(f"Unknown music service '{name}'")
        config = self._services_config.get(normalized)
        service = SERVICE_REGISTRY[normalized](config)
        self._instances[normalized] = service
        return service


__all__ = ["TransitManager"]
