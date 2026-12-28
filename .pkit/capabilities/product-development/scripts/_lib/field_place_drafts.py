"""A draft of a field place between being shown and the person's yes (product-development DEC-012
point 3): kept in product-development's folder of the agent workspace, one for each place, by the
command that shows it. So a place's many statements are handed over once, and the yes names the
draft alone. Beside the words as they were handed over stands a digest of all that was shown, by
which the write tells that what it would write is what the person saw."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from _lib import ids, writes
from _lib.reading import as_mapping, as_text
from _lib.writes import Refused

#: The folder the drafts lie in.
WORKSPACE = ".agent-workspace/product-development/places"


@dataclass(frozen=True)
class Kept:
    """A draft as it was shown: the document handed over, and the digest of what was shown."""

    document: str
    shown: str


def digest(shown: Sequence[str]) -> str:
    """The digest of the lines `shown`."""
    return hashlib.sha256("\n".join(shown).encode("utf-8")).hexdigest()


def lies_at(place_id: str) -> str:
    """Where the draft of the field place `place_id` lies, relative to the project. Raises Refused
    for an id of another form, so no path is built from anything else."""
    named = ids.named(place_id)
    if named is None or named.kind != ids.FIELD_PLACE_NAMESPACE:
        raise Refused(
            f"`{place_id}` is no field place's id, such as `cafe--fp-001-baristas-side`, which "
            f"`pkit product place draft` prints"
        )
    return f"{WORKSPACE}/{place_id}.json"


def keep(root: Path, place_id: str, document: str, shown: Sequence[str]) -> None:
    """Keep the draft `document` of the place `place_id`, of which the lines `shown` were shown, in
    place of an earlier one."""
    kept = {"document": document, "shown": digest(shown)}
    writes.commit(root, {lies_at(place_id): json.dumps(kept, indent=2) + "\n"})


def read(root: Path, place_id: str) -> Kept:
    """The draft kept of the place `place_id`. Raises Refused where none is, or it cannot be
    read."""
    rel = lies_at(place_id)
    again = "draft it with `pkit product place draft`, which shows it"
    if not (root / rel).is_file():
        raise Refused(f"no draft of `{place_id}` waits in this checkout: {again}")
    try:
        data = as_mapping(json.loads((root / rel).read_bytes()))
    except (OSError, ValueError) as exc:
        raise Refused(f"the draft `{rel}` cannot be read: {exc}. Again, {again}") from exc
    document, shown = as_text(data.get("document")), as_text(data.get("shown"))
    if document is None or shown is None:
        raise Refused(f"the draft `{rel}` is not as it was kept: {again}")
    return Kept(document, shown)


def remove(root: Path, place_id: str) -> None:
    """Remove the draft of the place `place_id`, where one waits: it is written, or a later draft
    would change nothing."""
    (root / lies_at(place_id)).unlink(missing_ok=True)
