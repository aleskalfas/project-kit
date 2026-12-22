"""A data point as the backbone resolves it, read by its keys (ADR-097 point 3): the
document `pkit connections resolve <point> --json` prints. What a point's outcome means
is its reader's: `_lib.bundles` for the floor's slot, `_lib.practice_source` for the pages
of good practice and the kinds."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Mapping
from typing import Any, Callable

from _lib import backbone

#: The version of the document this reading understands.
RESOLVE_DOCUMENT_VERSION = 1

Runner = Callable[..., "subprocess.CompletedProcess[Any]"]


class PointUnreadable(Exception):
    """The point cannot be read, or does not resolve: its reader cannot tell its value."""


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
