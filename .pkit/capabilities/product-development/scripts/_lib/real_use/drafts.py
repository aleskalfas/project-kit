"""A draft of what is known of a field between being handed over and the person's yes
(product-development DEC-012 point 3; DEC-014 point 5): taken whole from standard input, and kept in
product-development's folder of the agent workspace by the command that shows it, so the yes names
the draft alone. Beside the words as they were handed over stands a digest of all that was shown, by
which the write tells that what it would write is what the person saw. Where the draft of one thing
lies is its own module's: `field_place_drafts` for a field place, `field_model_drafts` for a
product's list of models."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from _lib.common import writes
from _lib.common.reading import as_mapping, as_text
from _lib.common.writes import Refused
from _lib.records.acting import Context


@dataclass(frozen=True)
class Kept:
    """A draft as it was shown: the document handed over, and the digest of what was shown."""

    document: str
    shown: str


def handed(ctx: Context, command: str) -> str:
    """The draft on the standard input of `command`, as a person types it. Raises Refused where
    there is none."""
    given = "" if ctx.terminal else ctx.given()
    if not given.strip():
        raise Refused(
            f"nothing is on standard input: hand the draft over there, as `{command} --help` shows"
        )
    return given


def digest(shown: Sequence[str]) -> str:
    """The digest of the lines `shown`."""
    return hashlib.sha256("\n".join(shown).encode("utf-8")).hexdigest()


def keep(root: Path, rel: str, document: str, shown: Sequence[str]) -> None:
    """Keep the draft `document`, of which the lines `shown` were shown, in the file `rel`, in place
    of an earlier one."""
    kept = {"document": document, "shown": digest(shown)}
    writes.commit(root, {rel: json.dumps(kept, indent=2) + "\n"})


def read(root: Path, rel: str, of: str, command: str) -> Kept:
    """The draft kept in the file `rel` of what the id `of` names, which `command` shows. Raises
    Refused where none is, or it cannot be read."""
    again = f"draft it with `{command}`, which shows it"
    if not (root / rel).is_file():
        raise Refused(f"no draft of `{of}` waits in this checkout: {again}")
    try:
        data = as_mapping(json.loads((root / rel).read_bytes()))
    except (OSError, ValueError) as exc:
        raise Refused(f"the draft `{rel}` cannot be read: {exc}. Again, {again}") from exc
    document, shown = as_text(data.get("document")), as_text(data.get("shown"))
    if document is None or shown is None:
        raise Refused(f"the draft `{rel}` is not as it was kept: {again}")
    return Kept(document, shown)


def shown_otherwise(of: str, command: str) -> Refused:
    """That the draft of what the id `of` names would no longer write what `command` showed."""
    return Refused(
        f"the files changed since the draft of `{of}` was shown, so it would write something else "
        f"than was shown: hand it to `{command}` again, which shows it as it now is"
    )


def remove(root: Path, rel: str) -> None:
    """Remove the draft kept in the file `rel`, where one waits: it is written, or a later draft
    would change nothing."""
    (root / rel).unlink(missing_ok=True)
