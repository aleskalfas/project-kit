"""The capability's own configuration, which records the location and the origin, each once, at the
first command that needs it (DEC-002 points 1 and 6; COR-049 point 5): read here, and its text with
a value recorded, every other key kept, in the one layout the commands write."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from _lib import emitting, ids
from _lib.reading import ReadError, load_yaml, read_yaml
from _lib.root import CAPABILITY, CONFIG

#: The keys the configuration records.
LOCATION = "location"
ORIGIN = "origin"

#: The configuration's schema.
SCHEMA = f"{CAPABILITY}:config"


class ConfigRefused(Exception):
    """The configuration cannot be read, or records a value the rules refuse."""


@dataclass(frozen=True)
class Settings:
    """What the configuration records: the location and the origin, each None until recorded."""

    location: str | None = None
    origin: str | None = None


def read(root: Path) -> Settings:
    """What the configuration at `root` records. Raises ConfigRefused where it cannot be read, or
    holds a key with no text."""
    path = root / CONFIG
    if not path.is_file():
        return Settings()
    try:
        data = read_yaml(path, CONFIG)
    except ReadError as exc:
        raise ConfigRefused(str(exc)) from exc
    if data is None:
        return Settings()
    if not isinstance(data, dict):
        raise ConfigRefused(f"{CONFIG} is not a mapping")
    origin = _value(data, ORIGIN)
    if origin is not None and not ids.is_segment(origin):
        raise ConfigRefused(
            f"{CONFIG} records the origin `{origin}`, which is no lower-case words joined by "
            f"single hyphens"
        )
    return Settings(_value(data, LOCATION), origin)


def _value(data: dict[str, object], key: str) -> str | None:
    if key not in data:
        return None
    value = data[key]
    if not isinstance(value, str) or not value:
        raise ConfigRefused(
            f"{CONFIG} records `{key}: {value!r}`, which is no text: write one there, or remove "
            f"the line"
        )
    return value


def with_values(existing: str | None, values: dict[str, str]) -> str:
    """The configuration's text with `values` recorded and every other key kept, a new file bound to
    its schema where `existing` is None or empty. Raises ConfigRefused where it is not a mapping."""
    data: dict[str, object] = {}
    if existing is not None and existing.strip():
        try:
            loaded = load_yaml(existing, CONFIG)
        except ReadError as exc:
            raise ConfigRefused(str(exc)) from exc
        if not isinstance(loaded, dict):
            raise ConfigRefused(f"{CONFIG} is not a mapping")
        data.update(loaded)
    data.setdefault("pkit_schema", SCHEMA)
    data.setdefault("schema_version", 1)
    data.update(values)
    return emitting.text(data)
