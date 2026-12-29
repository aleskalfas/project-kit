"""A data point as the backbone resolves it, read by its keys (ADR-097 point 3): the
document `pkit connections resolve <point> --json` prints. What a point's outcome means
is its reader's: `_lib.bundles` for the floor's slot, `_lib.libraries_registry` for the readers
of package registries, `_lib.practice_source` for the pages of good practice and the kinds."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Callable

from _lib import backbone

#: The version of the document this reading understands.
RESOLVE_DOCUMENT_VERSION = 1

#: How a resolution ends where no filler is declared and the point has no default.
UNFILLED = "unfilled"

Runner = Callable[..., "subprocess.CompletedProcess[Any]"]


class PointUnreadable(Exception):
    """The point cannot be read, or does not resolve: its reader cannot tell its value."""


@dataclass(frozen=True)
class Entry:
    """One entry of a point: its id, where it came from, and its value."""

    id: str
    origin: str
    value: Mapping[str, Any]


@dataclass(frozen=True)
class Entries:
    """An additive point as it resolved: its entries, the project's removals, and the
    project's entries resolution set aside."""

    entries: list[Entry] = field(default_factory=list)
    removals: list[Mapping[str, Any]] = field(default_factory=list)
    set_aside: list[Mapping[str, Any]] = field(default_factory=list)


def command(point: str) -> str:
    """The command that resolves `point`, as a message names it."""
    return f"`pkit connections resolve {point} --json`"


def resolve(point: str, run: Runner = backbone.run, **options: Any) -> Mapping[str, Any]:
    """The document the backbone prints for `point`, resolved or not, `run` given
    `options`, such as the folder to run in. No document, one of a version this reading does
    not know, or a `timeout` passed raises `PointUnreadable`."""
    argv = ["pkit", "connections", "resolve", point, "--json"]
    try:
        proc = run(argv, capture_output=True, text=True, check=False, **options)
    except FileNotFoundError as exc:
        raise PointUnreadable("`pkit` is not on PATH") from exc
    except subprocess.TimeoutExpired as exc:
        raise PointUnreadable(f"{command(point)} did not answer in {exc.timeout:g} s") from exc
    try:
        document = json.loads(proc.stdout or "")
    except ValueError:
        document = None
    if not isinstance(document, Mapping) or "resolved" not in document:
        detail = (proc.stderr or "").strip().splitlines()
        raise PointUnreadable(
            f"{command(point)} exited {proc.returncode} without its document"
            + (f": {detail[-1]}" if detail else "")
        )
    version = document.get("schema_version")
    if type(version) is not int or version != RESOLVE_DOCUMENT_VERSION:
        raise PointUnreadable(
            f"{command(point)} answered schema_version {version!r}; this command reads "
            f"{RESOLVE_DOCUMENT_VERSION}"
        )
    return document


def objects(
    document: Mapping[str, Any], key: str, command: str, *, required: bool = True
) -> list[Mapping[str, Any]]:
    """The list of objects `document` holds under `key`, none where it is absent and not
    `required`."""
    value = document.get(key)
    if value is None and not required:
        return []
    if not isinstance(value, list) or not all(isinstance(v, Mapping) for v in value):
        raise PointUnreadable(f"{command} answered `{key}` that is not a list of objects")
    return list(value)


def entries(point: str, run: Runner = backbone.run) -> Entries:
    """The additive point `point`, none of it where nothing fills it. One that does not
    resolve for any other reason raises `PointUnreadable` with why."""
    document = resolve(point, run)
    asked = command(point)
    if document.get("resolved") is not True:
        if document.get("defined") is True and document.get("outcome") == UNFILLED:
            return Entries()
        raise PointUnreadable(
            f"{point} does not resolve: {document.get('why') or 'no reason given'}"
        )
    found: list[Entry] = []
    for entry in objects(document, "entries", asked):
        entry_id, value = entry.get("id"), entry.get("value")
        if not isinstance(entry_id, str) or not isinstance(value, Mapping):
            raise PointUnreadable(f"{asked} answered an entry without its id or its value")
        found.append(Entry(entry_id, str(entry.get("origin", "")), value))
    return Entries(
        entries=found,
        removals=objects(document, "removals", asked),
        set_aside=objects(document, "set_aside", asked, required=False),
    )
