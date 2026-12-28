"""A variant's hand-offs, as their records lie beside its canvas, and what the status says
of them (lean-business DEC-007 point 4; DEC-002 points 2 and 15).

- **One record for each version** (`Recorded`), read from the hand-offs folder the layout
  gives the variant (`layout.Variant.hand_offs`): who handed it over, when, the folder the
  specification was written into, the fingerprint of what was handed over, and its purpose
  where one was named (DEC-008 point 3). A record whose file does not read is the check's to
  report, and is passed over here; its number still counts, so the next version takes the
  number after the highest the folder holds (`next_version`).
- **A new record** (`record`), written as the person's act, bound to `lean-business:hand-off`,
  holding its purpose only where one was named.
- **Where the latest stands** (`Standing`): every version, the latest last, and whether the
  specification worked out now differs from the latest. A fingerprint whose form is not the
  one the specification is taken with now differs, and where the recorded form is older,
  a release changed what the specification covers. The status names no other cause: a
  release may also change how a reading is worked out, which it cannot tell from the
  person's own edit (point 4).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from _lib import editing, fingerprint, handoff_purpose, layout
from _lib.fingerprint import Fingerprint
from _lib.handoff_purpose import Purpose
from _lib.reading import as_text
from _lib.root import CAPABILITY

#: The schema a hand-off's record is bound to.
SCHEMA = f"{CAPABILITY}:hand-off"


@dataclass(frozen=True)
class Recorded:
    """A hand-off's record that reads: its version, its file, who handed the variant over and
    when, the folder, and the fingerprint, each None where its value does not read; and its
    purpose, as the record holds it."""

    version: int
    rel: str
    by: str | None
    when: str | None
    folder: str | None
    taken: Fingerprint | None
    purpose: handoff_purpose.Read = handoff_purpose.NONE_NAMED

    def as_data(self) -> dict[str, Any]:
        return {"version": self.version, "by": self.by, "when": self.when, "folder": self.folder}


def of_variant(variant: layout.Variant) -> list[Recorded]:
    """The records of `variant`'s hand-offs whose files read, by version."""
    found: list[Recorded] = []
    for version, file in sorted(variant.hand_offs.items()):
        if file.data is None:
            continue
        data = file.data
        found.append(
            Recorded(
                version,
                file.rel,
                as_text(data.get("by")),
                as_text(data.get("when")),
                as_text(data.get("folder")),
                fingerprint.read(data.get("fingerprint")),
                handoff_purpose.of_record(data),
            )
        )
    return found


def next_version(variant: layout.Variant) -> int:
    """The number a new hand-off of `variant` takes: one after the highest its folder holds,
    a record that does not read counted."""
    return max(variant.hand_offs, default=0) + 1


def record(
    by: str, when: date, folder: str, taken: Fingerprint, purpose: Purpose | None
) -> editing.Doc:
    """A new hand-off's record, with its purpose where one was named."""
    named = {"purpose": purpose.as_record()} if purpose is not None else {}
    return editing.new(
        SCHEMA,
        {"by": by, "when": when, "folder": folder, **named, "fingerprint": taken.as_data()},
    )


@dataclass(frozen=True)
class Standing:
    """Where a variant's hand-offs stand: each version recorded, the latest last; whether the
    specification worked out now differs from the latest, None where that cannot be told;
    and whether the latest was taken under an older form than the specification's now."""

    versions: tuple[Recorded, ...]
    differs: bool | None
    form_older: bool = False

    @property
    def latest(self) -> Recorded:
        return self.versions[-1]

    def as_data(self) -> dict[str, Any]:
        return {
            "versions": [each.as_data() for each in self.versions],
            "differs": self.differs,
            "form_older": self.form_older,
        }

    def words(self) -> str:
        """What the variant's line says of its hand-offs."""
        latest = self.latest
        named = f"hand-off version {latest.version}"
        day = f" of {latest.when}" if latest.when is not None else ""
        if self.differs is None:
            return (
                f"{named}{day}: whether it differs from what would be handed over now cannot "
                f"be told"
            )
        if not self.differs:
            return f"{named}{day} matches what would be handed over now"
        why = ", since a release changed what the specification covers" if self.form_older else ""
        return f"{named}{day} differs from what would be handed over now{why}"


def standing(versions: list[Recorded], worked_out: Fingerprint | None) -> Standing | None:
    """Where `versions` stand against `worked_out`, the fingerprint of the specification as
    the idea's files stand, None where it cannot be worked out; None where nothing was
    handed over."""
    if not versions:
        return None
    kept = versions[-1].taken
    if kept is None or worked_out is None:
        return Standing(tuple(versions), None)
    if kept.form != worked_out.form:
        return Standing(tuple(versions), True, form_older=kept.form < worked_out.form)
    return Standing(tuple(versions), kept.sha256 != worked_out.sha256)
