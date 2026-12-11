"""The location's files read once, and the one lookup from an id to its file (DEC-002 point 6): each
principle by the id written in it, wherever in the location its file lies, each research file by the
principle it names, and each folder's evidence slugs. A file that names no schema of the capability
is left out, and one that cannot be read is noted, so the check, the commands and the views read one
answer."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from _lib import ids, layout, listing
from _lib.reading import ReadError, as_list, as_mapping, read_yaml


@dataclass(frozen=True)
class Record:
    """A file of the location: its path relative to the project root, and its value."""

    rel: str
    data: Mapping[str, Any]


@dataclass
class Holdings:
    """What the location holds: its principles by their ids, the research files by the principle
    each names, the file of the ids given, and each file that could not be read, with why."""

    location: str
    principles: dict[str, Record] = field(default_factory=dict)
    research: dict[str, Record] = field(default_factory=dict)
    numbering: Record | None = None
    unreadable: list[tuple[str, str]] = field(default_factory=list)

    def principle(self, principle_id: str) -> Record | None:
        """The principle whose id is `principle_id`, or None where the location holds none."""
        return self.principles.get(principle_id)

    def research_of(self, principle_id: str) -> Record | None:
        """The research file that names the principle `principle_id`, or None."""
        return self.research.get(principle_id)

    def numbered(self) -> list[ids.Numbered]:
        """Each principle's id, read as its numbering and its number."""
        found = (ids.read_principle_id(principle_id) for principle_id in self.principles)
        return [numbered for numbered in found if numbered is not None]


def read(root: Path, location: str) -> Holdings:
    """The files of `location`, as git sees them. Raises listing.ListingFailed."""
    held = Holdings(location)
    if not (root / location).is_dir():
        return held
    for rel in listing.files(root, location):
        if listing.hidden(rel) or not rel.endswith(layout.SUFFIX):
            continue
        schema = layout.schema_named(root, rel)
        if schema is None:
            continue
        try:
            data = as_mapping(read_yaml(root / rel, rel))
        except ReadError as exc:
            held.unreadable.append((rel, str(exc)))
            continue
        _take(held, schema, Record(rel, data))
    return held


def _take(held: Holdings, schema: str, record: Record) -> None:
    if schema == layout.PRINCIPLE and isinstance(record.data.get("id"), str):
        held.principles.setdefault(record.data["id"], record)
    elif schema == layout.RESEARCH:
        named = ids.referred(record.data.get("principle"), ids.PRINCIPLE_NAMESPACE)
        if named is not None:
            held.research.setdefault(named, record)
    elif schema == layout.NUMBERED and held.numbering is None:
        held.numbering = record


def evidence_slugs(root: Path, evidence_rel: str) -> set[str] | None:
    """The slugs of the records the evidence file `evidence_rel` holds, read as YAML and nothing
    more, since its shape is the evidence capability's; None where there is no such file, or it
    cannot be read."""
    path = root / evidence_rel
    if not path.is_file():
        return None
    try:
        data = as_mapping(read_yaml(path, evidence_rel))
    except ReadError:
        return None
    records = (as_mapping(record).get("id") for record in as_list(data.get("records")))
    return {slug for slug in records if isinstance(slug, str)}


def outside(root: Path, location: str) -> list[str]:
    """Each file outside `location`, `.pkit/` and any hidden folder that names a schema of the
    location's files. Raises listing.ListingFailed."""
    found: list[str] = []
    for rel in listing.files(root):
        if rel.startswith((f"{location}/", ".pkit/")) or listing.hidden(rel):
            continue
        if (
            rel.endswith(layout.SUFFIX)
            and layout.schema_named(root, rel) in layout.LOCATION_SCHEMAS
        ):
            found.append(rel)
    return found
