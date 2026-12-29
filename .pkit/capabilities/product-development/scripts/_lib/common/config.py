"""The capability's own configuration, which records the location and the origin, each once, at the
first command that needs it (DEC-002 points 1 and 6; COR-049 point 5), and the person's word whether
others can read the project (DEC-010 point 6): read here, and its text with a value recorded, every
other key kept, in the one layout the commands write."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib.common import emitting, ids
from _lib.common.reading import ReadError, as_mapping, as_text, load_yaml, read_yaml
from _lib.common.root import CAPABILITY, CONFIG

#: The keys the configuration records.
LOCATION = "location"
ORIGIN = "origin"
VISIBILITY = "visibility"

#: What the visibility records: whether others can read the project, and who said so and the day.
STATE = "state"
BY = "by"
ON = "on"
PUBLIC = "public"
PRIVATE = "private"
VISIBILITIES = (PUBLIC, PRIVATE)

#: The configuration's schema.
SCHEMA = f"{CAPABILITY}:config"


class ConfigRefused(Exception):
    """The configuration cannot be read, or records a value the rules refuse."""


@dataclass(frozen=True)
class Visibility:
    """The person's word on who can read the project: `public`, others than those who work on it, or
    `private`, nobody else; who gave it and the day."""

    state: str
    by: str
    on: str

    @property
    def public(self) -> bool:
        return self.state == PUBLIC

    def as_data(self) -> dict[str, str]:
        """It as the configuration writes it."""
        return {STATE: self.state, BY: self.by, ON: self.on}

    def said(self) -> str:
        """It in words, with whose it is."""
        who = (
            "others can read this project"
            if self.public
            else "nobody but those who work on this project can read it"
        )
        return f"{who}, by the word of {self.by} on {self.on}"


@dataclass(frozen=True)
class Settings:
    """What the configuration records: the location, the origin and the visibility, each None until
    recorded."""

    location: str | None = None
    origin: str | None = None
    visibility: Visibility | None = None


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
    return Settings(_value(data, LOCATION), origin, _visibility(data))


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


def _visibility(data: dict[str, object]) -> Visibility | None:
    if VISIBILITY not in data:
        return None
    held = as_mapping(data[VISIBILITY])
    state, by, on = (as_text(held.get(key)) for key in (STATE, BY, ON))
    if state not in VISIBILITIES or not by or not on:
        raise ConfigRefused(
            f"{CONFIG} records under `{VISIBILITY}` no answer whether others can read the project, "
            f"with who gave it and the day: `pkit product record-visibility public|private` "
            f"records one, once those lines are removed"
        )
    return Visibility(state, by, on)


def with_values(existing: str | None, values: Mapping[str, Any]) -> str:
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
