"""Configuration utilities for the Telegram music transfer bot.

This module centralises loading environment variables and runtime
configuration required for authenticating with supported music services
and the Telegram bot API token. Using a dedicated configuration module
keeps the rest of the code base decoupled from the underlying storage of
secrets and makes it easier to plug other configuration providers in the
future (dotenv files, Hashicorp Vault, etc.).
"""

from __future__ import annotations

import dataclasses
import os
from typing import Dict, Optional


@dataclasses.dataclass(frozen=True)
class OAuthCredentials:
    """Represents a pair of OAuth client credentials."""

    client_id: str
    client_secret: str


@dataclasses.dataclass(frozen=True)
class ServiceConfig:
    """Holds configuration parameters required for a music service."""

    oauth: Optional[OAuthCredentials] = None
    username: Optional[str] = None
    password: Optional[str] = None
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None


@dataclasses.dataclass(frozen=True)
class AppConfig:
    """Container for configuration values used by the bot."""

    telegram_token: str
    services: Dict[str, ServiceConfig]


def _optional_env(key: str) -> Optional[str]:
    value = os.getenv(key)
    if value:
        return value.strip()
    return None


def load_config() -> AppConfig:
    """Load configuration from environment variables.

    The environment variables follow the pattern ``{SERVICE}_{FIELD}`` and
    are defined for all supported services. Only the values that are
    required for a particular service need to be set before running the
    bot.
    """

    telegram_token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not telegram_token:
        raise RuntimeError(
            "Environment variable TELEGRAM_BOT_TOKEN must be set with the bot token."
        )

    services = {
        "spotify": ServiceConfig(
            oauth=_load_oauth("SPOTIFY"),
            access_token=_optional_env("SPOTIFY_ACCESS_TOKEN"),
            refresh_token=_optional_env("SPOTIFY_REFRESH_TOKEN"),
        ),
        "yandex": ServiceConfig(
            username=_optional_env("YANDEX_MUSIC_USERNAME"),
            password=_optional_env("YANDEX_MUSIC_PASSWORD"),
            access_token=_optional_env("YANDEX_MUSIC_TOKEN"),
        ),
        "vk": ServiceConfig(
            username=_optional_env("VK_USERNAME"),
            password=_optional_env("VK_PASSWORD"),
            access_token=_optional_env("VK_ACCESS_TOKEN"),
        ),
        "sberzvuk": ServiceConfig(
            username=_optional_env("SBERZVUK_USERNAME"),
            password=_optional_env("SBERZVUK_PASSWORD"),
            access_token=_optional_env("SBERZVUK_TOKEN"),
        ),
    }

    return AppConfig(telegram_token=telegram_token, services=services)


def _load_oauth(prefix: str) -> Optional[OAuthCredentials]:
    client_id = _optional_env(f"{prefix}_CLIENT_ID")
    client_secret = _optional_env(f"{prefix}_CLIENT_SECRET")
    if client_id and client_secret:
        return OAuthCredentials(client_id=client_id, client_secret=client_secret)
    return None
