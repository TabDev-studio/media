"""Service registry for supported music providers."""

from __future__ import annotations

from typing import Dict, Type

from .base import MusicService
from .spotify import SpotifyService
from .vk import VKMusicService
from .yandex import YandexMusicService
from .sberzvuk import SberZvukService

SERVICE_REGISTRY: Dict[str, Type[MusicService]] = {
    SpotifyService.service_name: SpotifyService,
    YandexMusicService.service_name: YandexMusicService,
    VKMusicService.service_name: VKMusicService,
    SberZvukService.service_name: SberZvukService,
}

__all__ = [
    "SERVICE_REGISTRY",
    "MusicService",
    "SpotifyService",
    "YandexMusicService",
    "VKMusicService",
    "SberZvukService",
]
