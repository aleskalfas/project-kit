"""What changed in a variant's specification since the version its folder held before
(lean-business DEC-007 point 2, "What changed since the version before").

- **Listed** (`between`): each subject the specification holds (`specification.subjects`)
  that was added, removed or changed, by its kind and its id, a subject changed where its
  serialized form differs; and for an assumption, a move in rank, since the rank bounds
  what is built. A change that only moves an assumption is a move; one that moves it and
  changes it otherwise is a change, with its move.
- **The first version** (`first`) says it is the first.
- **Cannot be listed** (`unlisted`): where the folder held no specification of the variant,
  or one whose version cannot be read, the section says so, and why.
- **Carried over** (`carried`): written again under the same version, a specification
  takes the section its folder's `.json` file holds, as it stands.

The comparison is written only into the specification, never into the idea's files.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib import fingerprint, specification
from _lib.reading import as_mapping

#: How a subject changed.
ADDED = "added"
REMOVED = "removed"
CHANGED = "changed"
MOVED = "moved"

#: Each kind of subject, in words.
KIND_WORDS = {
    "variant": "the variant",
    "goal": "the goal",
    "entry": "the canvas entry",
    "inputs": "the estimate's inputs",
    "traction": "the traction target",
    "verdict": "the verdict on",
    "assumption": "the assumption",
    "experiment": "the experiment",
    "cycle": "the cycle",
    "research-note": "the research note",
    "finding": "the check's finding",
}

#: The kinds a specification holds one subject of, named without their id.
ONE_OF_A_KIND = ("goal", "inputs", "traction")


@dataclass(frozen=True)
class Change:
    """A subject that changed: its kind, its id, how, and for an assumption whose rank moved,
    the rank it held and the rank it holds."""

    kind: str
    id: str
    change: str
    rank_from: int | None = None
    rank_to: int | None = None

    def as_data(self) -> dict[str, Any]:
        moved = (
            {"rank": {"from": self.rank_from, "to": self.rank_to}}
            if self.rank_from is not None or self.rank_to is not None
            else {}
        )
        return {"kind": self.kind, "id": self.id, "change": self.change, **moved}

    def words(self) -> str:
        what = KIND_WORDS.get(self.kind, self.kind)
        named = what if self.kind in ONE_OF_A_KIND else f"{what} `{self.id}`"
        rank = (
            f", from rank {self.rank_from} to {self.rank_to}"
            if self.rank_from is not None or self.rank_to is not None
            else ""
        )
        return f"{self.change}: {named}{rank}"


@dataclass(frozen=True)
class Changes:
    """The section: the version it lists the changes since, and each change; or that the
    version is the first; or why the changes cannot be listed."""

    since: int | None = None
    items: tuple[Change, ...] | None = None
    first: bool = False
    why: str | None = None

    def as_data(self) -> dict[str, Any]:
        return {
            "first": self.first,
            "since": self.since,
            "items": [item.as_data() for item in self.items] if self.items is not None else None,
            "why": self.why,
        }

    def heading(self) -> str:
        if self.since is not None:
            return f"What changed since version {self.since}"
        return "What changed"

    def lines(self) -> list[str]:
        """The section's lines, in words."""
        if self.first:
            return ["This is the first version handed over."]
        if self.items is None:
            return [f"The changes cannot be listed: {self.why}."]
        if not self.items:
            return ["Nothing the specification holds changed."]
        return [item.words() for item in self.items]


def first() -> Changes:
    return Changes(first=True)


def unlisted(why: str) -> Changes:
    return Changes(why=why)


def between(before: Mapping[str, Any], after: Mapping[str, Any], since: int) -> Changes:
    """What changed from the specification `before`, the content of version `since`, to
    `after`."""
    old, new = specification.subjects(before), specification.subjects(after)
    items: list[Change] = []
    for key in sorted(set(old) | set(new)):
        kind, named = key
        if key not in old:
            items.append(Change(kind, named, ADDED))
        elif key not in new:
            items.append(Change(kind, named, REMOVED))
        else:
            items.extend(_changed(kind, named, old[key], new[key]))
    return Changes(since=since, items=tuple(items))


def _changed(kind: str, named: str, old: Any, new: Any) -> list[Change]:
    if kind != "assumption":
        return [] if _text(old) == _text(new) else [Change(kind, named, CHANGED)]
    rank_from, rank_to = as_mapping(old).get("rank"), as_mapping(new).get("rank")
    moved = rank_from != rank_to
    rest_old = {k: v for k, v in as_mapping(old).items() if k != "rank"}
    rest_new = {k: v for k, v in as_mapping(new).items() if k != "rank"}
    changed = _text(rest_old) != _text(rest_new)
    if not moved and not changed:
        return []
    ranks = (_rank(rank_from), _rank(rank_to)) if moved else (None, None)
    return [Change(kind, named, CHANGED if changed else MOVED, *ranks)]


def _rank(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _text(value: Any) -> str:
    """The serialized form a subject is compared by: its canonical text, or its `repr` where
    it has none, so a value with no text still differs from another."""
    try:
        return fingerprint.canonical_text(value)
    except fingerprint.FingerprintError:
        return repr(value)


def carried(held: object) -> Changes | None:
    """The section a specification's `.json` file holds, as it stands, or None where it holds
    none that reads."""
    data = as_mapping(held)
    if not data:
        return None
    since = data.get("since")
    since = since if isinstance(since, int) and not isinstance(since, bool) else None
    why = data.get("why") if isinstance(data.get("why"), str) else None
    if data.get("first") is True:
        return first()
    listed = data.get("items")
    if not isinstance(listed, list):
        return unlisted(why) if why is not None else None
    items: list[Change] = []
    for entry in listed:
        held_item = as_mapping(entry)
        kind, named, change = held_item.get("kind"), held_item.get("id"), held_item.get("change")
        if not all(isinstance(value, str) for value in (kind, named, change)):
            return None
        rank = as_mapping(held_item.get("rank"))
        items.append(
            Change(
                str(kind), str(named), str(change), _rank(rank.get("from")), _rank(rank.get("to"))
            )
        )
    return Changes(since=since, items=tuple(items))
