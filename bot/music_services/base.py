"""Base classes and models for music service integrations."""

from __future__ import annotations

import abc
from dataclasses import dataclass
from typing import Iterable, List


@dataclass
class Track:
    """Represents a single track entry that can be transferred."""

    title: str
    artist: str
    album: str | None = None
    isrc: str | None = None

    @property
    def search_query(self) -> str:
        """Build a human readable query for searching the track."""

        bits = [self.title, self.artist]
        if self.album:
            bits.append(self.album)
        return " - ".join(bit for bit in bits if bit)


class MusicService(abc.ABC):
    """Abstract base class implemented by every music service."""

    service_name: str

    def __init__(self, config) -> None:
        self.config = config

    @abc.abstractmethod
    def authenticate(self) -> None:
        """Authenticate with the remote service."""

    @abc.abstractmethod
    def list_saved_tracks(self) -> Iterable[Track]:
        """Return an iterable of tracks available in the user's library."""

    @abc.abstractmethod
    def create_playlist(self, name: str, description: str | None = None) -> str:
        """Create a playlist and return its identifier."""

    @abc.abstractmethod
    def add_tracks_to_playlist(self, playlist_id: str, tracks: Iterable[Track]) -> None:
        """Append tracks to an existing playlist."""

    def ensure_playlist(self, name: str, description: str | None = None) -> str:
        """Create the playlist if required.

        Many services expose playlist lookup methods, but to keep the
        interface minimal we simply attempt to create the playlist and fall
        back to returning the created identifier.
        """

        return self.create_playlist(name=name, description=description)

    def chunk_tracks(self, tracks: Iterable[Track], size: int) -> List[List[Track]]:
        """Utility generator splitting tracks in batches supported by APIs."""

        chunk: List[Track] = []
        batches: List[List[Track]] = []
        for track in tracks:
            chunk.append(track)
            if len(chunk) >= size:
                batches.append(chunk)
                chunk = []
        if chunk:
            batches.append(chunk)
        return batches
