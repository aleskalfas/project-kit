"""The deferrals a change drops (COR-085 point 2): each that is live at its base and whose
words no live deferral of the anchor holds at its head, with how it went.

The change check lists them and fails nothing on them: whether one is settled is the
judgement of the reviewer of the change's answers (point 3). They are told from the two
states alone, never from what the change says of itself, so an answer written by hand is
read as one a command wrote.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Any

from project_kit.answer_files import Answers, LiveDeferral
from project_kit.deferral_reasons import holds
from project_kit.friction_discovery import Anchor, Artefact


class Gone(Enum):
    """How a dropped deferral went. The values are the `how` field of an entry of the JSON
    output's `dropped`."""

    LEFT_OUT = "left-out"  # an answer replaced it, and does not re-state it
    REWORDED = "reworded"  # the anchor is still deferred, in other words
    ANCHOR_GONE = "anchor-gone"  # the artefact no longer declares the anchor
    # The artefact is no longer there, or its history starts again: removed, moved to
    # another collection file, or removed and added back.
    ARTEFACT_GONE = "artefact-gone"
    # The change removes the answer file that held it, or rewrites it.
    ANSWER_REMOVED = "answer-removed"


@dataclass(frozen=True)
class DroppedDeferral:
    """A deferral live at the base that the change drops.

    `artefact` and `location` are its artefact's, at the head where it is still there, else
    at the base. `reason` holds its words, whitespace folded, `now` the words the anchor is
    deferred with at the head where it was `reworded`. `moved_to` is where an artefact whose
    history starts again is at the head, so a reader finds what it says there.
    """

    artefact: str
    location: str
    anchor: Anchor
    reason: str | None
    how: Gone
    now: tuple[str, ...] = ()
    moved_to: str | None = None

    def as_json(self) -> dict[str, Any]:
        return {
            "artefact": self.artefact,
            "location": self.location,
            "anchor": {"kind": self.anchor.kind, "value": self.anchor.value},
            "reason": self.reason,
            "how": self.how.value,
            "now": list(self.now),
            "moved_to": self.moved_to,
        }


@dataclass(frozen=True)
class Across:
    """An artefact of the base, with its answers there, and what it is at the head: the
    artefact it is paired with, if any, whether that one's history goes on from it, and the
    answers there."""

    before: Artefact
    base: Answers
    after: Artefact | None
    goes_on: bool
    head: Answers


def dropped_deferrals(
    artefacts: Iterable[Across], gone_files: Collection[str]
) -> tuple[DroppedDeferral, ...]:
    """Each deferral of `artefacts` the change drops, in their order, then by anchor, a
    reason two deferrals of an anchor share once. `gone_files` names the base's answer files
    the change removes or rewrites."""
    found: list[DroppedDeferral] = []
    for across in artefacts:
        ordered = sorted(across.base.deferrals, key=lambda d: (d.anchor.kind, d.anchor.value))
        seen: set[tuple[Anchor, str | None]] = set()
        for deferral in ordered:
            key = (deferral.anchor, deferral.reason)
            if key not in seen:
                seen.add(key)
                dropped = _dropped(across, deferral, gone_files)
                if dropped is not None:
                    found.append(dropped)
    return tuple(found)


def _dropped(
    across: Across, deferral: LiveDeferral, gone_files: Collection[str]
) -> DroppedDeferral | None:
    """`deferral` as the change drops it, or `None` where the head still holds its words."""
    after = across.after
    if after is None or not across.goes_on:
        before = across.before
        moved_to = None if after is None else after.location
        return DroppedDeferral(
            before.id,
            before.location,
            deferral.anchor,
            deferral.reason,
            Gone.ARTEFACT_GONE,
            moved_to=moved_to if moved_to != before.location else None,
        )
    now = tuple(d.reason for d in across.head.deferrals if d.anchor == deferral.anchor)
    if any(holds(words, deferral.reason) for words in now):
        return None
    how = Gone.REWORDED if now else _how(after, across.head, deferral, gone_files)
    words = tuple(w for w in now if w is not None)
    return DroppedDeferral(
        after.id, after.location, deferral.anchor, deferral.reason, how, now=words
    )


def _how(
    after: Artefact, head: Answers, deferral: LiveDeferral, gone_files: Collection[str]
) -> Gone:
    """How a deferral of an artefact still there went, where nothing defers its anchor."""
    if deferral.anchor.value not in after.anchors.get(deferral.anchor.kind, ()):
        return Gone.ANCHOR_GONE
    naming = {e.file for e in head.liveness.entries} if head.liveness is not None else set[str]()
    if deferral.file is None:  # it was in the artefact's block
        return Gone.LEFT_OUT if naming else Gone.ANSWER_REMOVED
    if deferral.file in gone_files:
        return Gone.ANSWER_REMOVED
    # A file as it was that no longer names the artefact is older than where the artefact,
    # removed and added back, starts again (`answer_files.Starts`).
    return Gone.LEFT_OUT if deferral.file in naming else Gone.ARTEFACT_GONE


#: What the heading of the list says once: what its reviewer checks (COR-085 point 3).
DROPPED_QUESTION = (
    "each said a document is out of date; check that what it said is mended, or that another "
    "deferral still says it"
)

_HOW_WORDS = {
    Gone.LEFT_OUT: "an answer leaves it out",
    Gone.REWORDED: "given other words",
    Gone.ANCHOR_GONE: "the document no longer relies on that",
    Gone.ARTEFACT_GONE: "the document that carried it is gone",
    Gone.ANSWER_REMOVED: "this change removes the answer that held it",
}


def dropped_lines(dropped: Sequence[DroppedDeferral], named: Callable[[Anchor], str]) -> list[str]:
    """A line for each of `dropped`, its document, its anchor as `named` names it, how it
    went and its words in full, then the words that took their place, if any."""
    lines: list[str] = []
    for one in dropped:
        how = _HOW_WORDS[one.how]
        if one.moved_to is not None:
            how += f", moved to {one.moved_to}"
        words = "" if one.reason is None else f': "{one.reason}"'
        lines.append(
            f"{one.location} was out of date for changes to {named(one.anchor)} ({how}){words}"
        )
        lines.extend(f'  (now: "{reason}")' for reason in one.now)
    return lines
