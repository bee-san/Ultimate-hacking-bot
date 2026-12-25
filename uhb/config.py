"""Settings: defaults from config.toml, overridden by environment variables.

Secrets are only read from the environment, so they can't end up in config.toml.
"""

import logging
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from uhb.errors import ConfigError

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "config.toml"

_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off"}


@dataclass(frozen=True)
class Config:
    # repr=False keeps the secrets out of logs and tracebacks.
    token: str = field(repr=False)
    description: str = "Ultimate hacking bot"
    hidden_replies: bool = False
    log_level: str = "INFO"
    guild_id: int | None = None
    shodan_api_key: str | None = field(default=None, repr=False)


def load_config(env: Mapping[str, str], path: Path = DEFAULT_PATH) -> Config:
    """Read the settings. An empty environment variable counts as not set."""
    try:
        settings = tomllib.loads(path.read_text(encoding="utf-8")).get("bot", {})
    except FileNotFoundError:
        settings = {}
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{path.name} is not valid TOML: {error}") from error

    env = {name: value.strip() for name, value in env.items() if value.strip()}

    token = env.get("DISCORD_TOKEN")
    if token is None:
        raise ConfigError("DISCORD_TOKEN is not set. See .env.example.")

    return Config(
        token=token,
        description=str(settings.get("description", Config.description)),
        hidden_replies=_boolean(
            "UHB_HIDDEN_REPLIES",
            env.get("UHB_HIDDEN_REPLIES", settings.get("hidden_replies", False)),
        ),
        log_level=_log_level(
            env.get("UHB_LOG_LEVEL", settings.get("log_level", Config.log_level))
        ),
        guild_id=_guild_id(env.get("UHB_GUILD_ID")),
        shodan_api_key=env.get("SHODAN_API_KEY"),
    )


def _boolean(name: str, value: object) -> bool:
    text = str(value).lower()
    if text in _TRUE:
        return True
    if text in _FALSE:
        return False
    raise ConfigError(f"{name} must be true or false, not {value!r}")


def _log_level(value: object) -> str:
    level = str(value).upper()
    if level not in logging.getLevelNamesMapping():
        raise ConfigError(f"Unknown log level {value!r}")
    return level


def _guild_id(value: str | None) -> int | None:
    if value is None:
        return None
    if not value.isdecimal():
        raise ConfigError(f"UHB_GUILD_ID must be a server ID, not {value!r}")
    return int(value)
