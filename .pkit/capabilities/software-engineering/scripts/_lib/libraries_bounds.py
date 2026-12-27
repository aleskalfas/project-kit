"""The bounds the person sets for the chooser of libraries, as far as the check of libraries
reads them (COR-081 point 1; [software-engineering:DEC-016-technology-choices] point 3): the
licences allowed, the least age of a version, the libraries kept for the person by name, and
the place of the table.

The check takes them as one JSON document, and `parse` is the one place that reads it. The
kinds of library kept in words are the chooser's to judge, so they are not read here."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

#: The version of the document this reading understands.
VERSION = 1

#: The least age of a version in days, where the bounds state none (COR-081 point 1).
DEFAULT_AGE_DAYS = 7


class BoundsUnreadable(Exception):
    """The document is not one this reading understands: the message says why."""


@dataclass(frozen=True)
class Bounds:
    table: str
    licences: tuple[str, ...] = ()
    age_days: float = DEFAULT_AGE_DAYS
    kept: tuple[str, ...] = ()

    def document(self) -> dict[str, Any]:
        return {
            "schema_version": VERSION,
            "table": self.table,
            "licences": list(self.licences),
            "minimum_age_days": self.age_days,
            "kept": list(self.kept),
        }


def parse(text: str) -> Bounds:
    """The bounds the document `text` gives."""
    try:
        document = json.loads(text)
    except ValueError as exc:
        raise BoundsUnreadable(f"they are not one JSON document: {exc}") from exc
    if not isinstance(document, Mapping):
        raise BoundsUnreadable("they are not one JSON object")
    version = document.get("schema_version")
    if type(version) is not int or version != VERSION:
        raise BoundsUnreadable(f"schema_version {version!r}; this check reads {VERSION}")
    age = document.get("minimum_age_days", DEFAULT_AGE_DAYS)
    if type(age) not in (int, float) or not 0 <= age < float("inf"):
        raise BoundsUnreadable("`minimum_age_days` is not a number of days")
    return Bounds(
        _place(document.get("table")),
        _names(document, "licences"),
        age,
        _names(document, "kept"),
    )


def _place(value: object) -> str:
    """The table's path, which stays inside the repository."""
    if not isinstance(value, str) or not value.strip():
        raise BoundsUnreadable("`table` names no file")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or "\\" in value:
        raise BoundsUnreadable(f"`table` is no path inside the repository: {value}")
    return path.as_posix()


def _names(document: Mapping[str, Any], key: str) -> tuple[str, ...]:
    value = document.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
        raise BoundsUnreadable(f"`{key}` is not a list of names")
    return tuple(v.strip() for v in value)
