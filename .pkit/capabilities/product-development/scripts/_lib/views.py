"""What the read-only commands share, `show` and `status`: the location as the check reads it, its
files read once, and a principle's verdicts put in words, each worked out from the files and never
stored (DEC-002 point 10). They read the location as it stands, recorded or the default, and record
nothing."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from _lib import config, listing, model, support
from _lib import location as locations
from _lib.writes import Refused


@dataclass(frozen=True)
class Seen:
    """The location read, and what it holds."""

    where: locations.Location
    held: model.Holdings


def seen(root: Path) -> Seen | None:
    """The location's files, or None where nothing is recorded and the default is no folder. Raises
    Refused where the configuration or the files cannot be read."""
    try:
        where = locations.for_reading(root)
    except config.ConfigRefused as exc:
        raise Refused(str(exc)) from exc
    if where is None:
        return None
    try:
        return Seen(where, model.read(root, where.path))
    except listing.ListingFailed as exc:
        raise Refused(f"the files of `{where.path}` cannot be listed: {exc}") from exc


def apart(found: Sequence[support.Verdict]) -> list[str]:
    """What the views show beside a principle's support: the studies found to go against it, and the
    verdicts taken against an earlier version of it."""
    said: list[str] = []
    against = support.against(found)
    if against:
        said.append(f"{_count(len(against), 'study', 'studies')} found to go against it")
    earlier = support.earlier(found)
    if earlier:
        said.append(f"{_count(len(earlier), 'verdict', 'verdicts')} given on an earlier version")
    return said


def _count(count: int, one: str, many: str) -> str:
    return f"{count} {one if count == 1 else many}"
