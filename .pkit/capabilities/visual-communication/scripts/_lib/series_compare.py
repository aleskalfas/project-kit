"""The comparison of a change with what the default branch holds, series by series: the first
mark to land keeps its number (visual-communication DEC-085 point 6, DEC-017 points 2 and 5).

**What it reads.** Three states of each series (`series_states`): the default branch, or the
base a run names in its place, *the base*; the change's head, the working tree; and the base
where the change left it, *the fork*, which the backbone answers (`settled`). It knows each
entry by its piece, across the renames on each side (`series_matching`).

**Which series.** Those whose file the change adds, edits or removes, between the fork and the
head. A series the change leaves as it was can only pass. Where neither the head nor the base
holds a series, nothing is compared, and the fork is never read.

**What a change does to an entry.** It *brings an entry to* a number where the head pins a
piece there that the fork did not pin there; it *puts one back* where that piece is one the
base holds final, its version handed out carrying that number, so the number is already its
own. It *drops the pin* of an entry the fork pinned where the head no longer pins that piece
at that number. *The merge* pins at a number each entry the base pins there, less each whose
pin the change drops, and with each the change brings or puts back there. No text of two
series files is merged.

**What fails** (`Compared.fails`):

- *a second entry at a number*: the change brings an entry to a number where the merge pins
  an entry of another piece too;
- *a pinned entry taken out*: the fork pinned it, and the head lists its piece in that series
  no more, or lists it with its pin dropped, unless the fork held the piece and the head holds
  it no longer final, as undoing a mark and writing the pins back leave it; and no other
  entry the base pins at that number there keeps it;
- *renames it cannot match*, of a piece or a series of the series compared;
- *a series file the head cannot read*; and *one the base or the fork cannot read*, where the
  change did not leave the base at its tip. Where it did, the head's file is read in place of
  the base's, and the fork's as holding no entry, so the change that mends the file passes
  unless its head pins two pieces at one number, entries that each say `shared: true` aside.

Each failure names its way out. **What it warns of** (`Compared.warnings`): where the base is
not the default branch, each entry the change brings to a number where the default branch
pins another piece in the series of the head's name, which fails once the base merges into the
default branch.

Decides only what the sides it reads give; the command says it (`series.py`).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from _lib import series as sr
from _lib import series_matching as sm
from _lib.series_states import Side, State
from _lib.settled import Settled

#: As much of a commit as a person needs to find it.
SHORT = 12

#: The words naming each side in an identity of its own.
HEAD, BASE = "head", "base"

#: The way out of a rename the comparison cannot match, or of a file it reads apart.
TAKE_IN = (
    "take the default branch into the branch, after which only this change's own renames "
    "and files are read"
)


@dataclass(frozen=True)
class Compared:
    """What the comparison found: the names of the series it compared, what fails, what it
    warns of, and what it read otherwise than as it stands, each a line of words; and what it
    says of the whole run."""

    compared: tuple[str, ...] = ()
    fails: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()
    said: str = ""

    @property
    def passed(self) -> bool:
        return not self.fails


@dataclass
class _Found:
    fails: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def compare(root: Path, location: str, settled: Settled) -> Compared:
    """The comparison of the change at `root`, its location `location`, with the base
    `settled` answers. Raises location.GitFailed and OSError where git or a file cannot be
    read."""
    if settled.tip is None:
        if settled.unborn:
            return Compared(said="the default branch has no commit yet, so it holds no number")
        return Compared(fails=(_unresolved(settled),), said="the base resolves to no commit")
    base_said = f"{settled.ref} at {settled.tip[:SHORT]}"
    head = Side.read(State(root, None, "this change's head"), location)
    base = Side.read(State(root, settled.tip, base_said), location)
    if not head.texts and not base.texts:
        return Compared(
            said=f"neither this change nor {base_said} holds a series, so none is compared"
        )
    if settled.fork is None:
        return Compared(
            fails=(_no_fork(settled),), said="where this change left the base is unknown"
        )
    at_tip = settled.fork == settled.tip
    fork = base if at_tip else Side.read(State(root, settled.fork, "the fork"), location)
    touched = _touched(fork, head)
    if not touched:
        return Compared(said="this change touches no series file, so none is compared")
    on_head = sm.renames(fork, head, HEAD)
    on_base = sm.renames(fork, base, BASE) if not at_tip else sm.Renames(BASE, {}, {})
    identities = sorted(
        {name for name in touched if name in fork.texts}
        | {on_head.series_id(name) for name in touched if name in head.texts}
    )
    found = _Found()
    pairs = _Pairs(fork, head, base, on_head, on_base, at_tip)
    for identity in identities:
        pairs.compare(identity, found)
    found.fails[:0] = _clashes(pairs, identities)
    if settled.default is not None and settled.default != settled.tip:
        found.warnings += _with_default(root, location, settled.default, pairs.brought)
    names = tuple(pairs.named(identity) for identity in identities)
    shown = ", ".join(f"`{name}`" for name in names)
    said = f"compared the series {shown} with {base_said}"
    if not at_tip:
        said += f", where this change left it at {settled.fork[:SHORT]}"
    return Compared(names, tuple(found.fails), tuple(found.warnings), tuple(found.notes), said)


def _unresolved(settled: Settled) -> str:
    why = settled.problem or f"the base `{settled.ref}` resolves to no commit"
    return (
        f"{why}: the comparison cannot tell whether this change took a series out, so it "
        f"fails rather than pass without comparing"
    )


def _no_fork(settled: Settled) -> str:
    why = settled.problem or f"where this change left `{settled.ref}` cannot be read here"
    return (
        f"{why}: a series is there to compare, so the comparison fails rather than pass "
        f"without it. Fetch the history back to where this branch left the base, as a clone "
        f"too shallow to hold it needs"
    )


def _touched(fork: Side, head: Side) -> list[str]:
    """The names of the series files the change adds, edits or removes, on either side."""
    names = set(fork.texts) | set(head.texts)
    return sorted(name for name in names if fork.texts.get(name) != head.texts.get(name))


def _clashes(pairs: _Pairs, identities: Sequence[str]) -> list[str]:
    """Each rename the two sides give that cannot be matched, of a series compared or of a
    piece one of them lists where the change left the base, in words with its way out."""
    listed = {
        entry.piece
        for identity in identities
        for entry in pairs.entries(pairs.fork, identity, sm.Renames("fork", {}, {}))
    }
    return [
        f"the {each.kind} `{each.name}` is {each.said}, so the comparison cannot tell its "
        f"entries apart: {TAKE_IN}"
        for each in sm.clashes(pairs.on_head, pairs.on_base, pairs.head, pairs.base)
        if (each.kind == "series" and each.name in identities)
        or (each.kind == "piece" and each.name in listed)
    ]


@dataclass(frozen=True)
class Brought:
    """An entry the change brings to a number: its series and its piece, by the head's
    names, and the number."""

    series: str
    piece: str
    pin: int


class _Pairs:
    """The three sides of one comparison, and the renames that join them."""

    def __init__(
        self,
        fork: Side,
        head: Side,
        base: Side,
        on_head: sm.Renames,
        on_base: sm.Renames,
        at_tip: bool,
    ) -> None:
        self.fork, self.head, self.base = fork, head, base
        self.on_head, self.on_base = on_head, on_base
        self.at_tip = at_tip
        self.brought: list[Brought] = []

    def named(self, identity: str) -> str:
        """The series `identity` by the head's name, else the base's or the fork's."""
        for side, renames in ((self.head, self.on_head), (self.base, self.on_base)):
            name = renames.series_name(identity)
            if name is not None and name in side.texts:
                return name
        return identity.partition(sm.APART)[0]

    def entries(self, side: Side, identity: str, renames: sm.Renames) -> tuple[sr.Entry, ...]:
        """The entries the series `identity` lists at `side`, none where the side does not
        hold it or cannot read it."""
        name = renames.series_name(identity)
        series = None if name is None else side.series.get(name)
        return () if series is None else series.entries

    def compare(self, identity: str, found: _Found) -> None:
        """Compare the series `identity`, adding to `found`."""
        series = self.named(identity)
        rel = sr.file_of(self.head.location, series)
        fork_said = sm.Renames("fork", {}, {})
        if self._unreadable(self.head, identity, self.on_head):
            found.fails.append(
                f"{rel} cannot be read as a series on {self.head.state.said}: mend it with an "
                f"edit of this change, as `pkit visual check` names it"
            )
            return
        unread = [
            side
            for side, renames in ((self.base, self.on_base), (self.fork, fork_said))
            if self._unreadable(side, identity, renames)
        ]
        head = self.entries(self.head, identity, self.on_head)
        on_head = self._pins(head, self.on_head)
        if unread and not self.at_tip:
            found.fails.append(
                f"{rel} cannot be read as a series on {unread[0].state.said}, and this change "
                f"did not leave the default branch at its tip, so the comparison cannot read "
                f"what it holds: {TAKE_IN}"
            )
            return
        if unread:
            found.notes.append(
                f"{rel} cannot be read as a series on {self.base.state.said}, so its file on "
                f"{self.head.state.said} is read in its place, and where this change left the "
                f"default branch it is read as holding no entry"
            )
            self._judge(series, head, set(), on_head, on_head, found, read_apart=True)
            return
        fork = self._pins(self.entries(self.fork, identity, fork_said), fork_said)
        base = self._pins(self.entries(self.base, identity, self.on_base), self.on_base)
        self._judge(series, head, fork, on_head, base, found, read_apart=False)

    def _unreadable(self, side: Side, identity: str, renames: sm.Renames) -> bool:
        """Whether `side` holds a file of the series `identity` that cannot be read as one."""
        name = renames.series_name(identity)
        return name is not None and name in side.texts and side.series.get(name) is None

    @staticmethod
    def _pins(entries: Sequence[sr.Entry], renames: sm.Renames) -> set[tuple[str, int]]:
        """Each pinned entry of `entries`, as its piece's identity and its pin."""
        return {(renames.piece(e.piece), e.pin) for e in entries if e.pin is not None}

    def _judge(
        self,
        series: str,
        head: Sequence[sr.Entry],
        on_fork: set[tuple[str, int]],
        on_head: set[tuple[str, int]],
        on_base: set[tuple[str, int]],
        found: _Found,
        *,
        read_apart: bool,
    ) -> None:
        """Judge the series `series` from its pinned entries at each side, `head` being its
        entries at the head: each entry the change brings to a number where the merge pins
        another piece's entry, and each pinned entry it takes out that no other entry the
        base pins keeps. Where the series' file is `read_apart`, the head's read in place of
        the base's, every pin of the head's is brought, none put back, and a number where
        every entry the head pins says `shared: true` passes: the one place the comparison
        reads that word."""
        listed = {self.on_head.piece(entry.piece) for entry in head}
        dropped = on_fork - on_head
        new = on_head - on_fork
        back = set() if read_apart else {(p, pin) for p, pin in new if self._own(p, pin)}
        kept = on_base - dropped
        merge = kept | new
        for piece, pin in sorted(new - back, key=_order):
            self.brought.append(Brought(series, self._head_name(piece), pin))
            others = sorted({each for each, at in merge if at == pin and each != piece})
            shared = all(entry.shared for entry in head if entry.pin == pin)
            if others and not (read_apart and shared):
                landed = set() if read_apart else kept
                found.fails.append(self._second(series, piece, pin, others, landed, back))
        for piece, pin in sorted(dropped, key=_order):
            if piece in listed and self._undone(piece):
                continue
            if any(each != piece and at == pin for each, at in kept):
                continue
            found.fails.append(
                self._taken_out(series, piece, pin, piece in listed, (piece, pin) in on_base)
            )

    def _own(self, piece: str, pin: int) -> bool:
        """Whether the base holds `piece` final, its version handed out carrying `pin`."""
        name = self.on_base.piece_name(piece)
        if name is None:
            return False
        handed = self.base.handed(name)
        return handed.version is not None and handed.position == pin

    def _undone(self, piece: str) -> bool:
        """Whether the fork held `piece` and the head holds it no longer final, as undoing a
        mark and writing the pins back leave it."""
        name = self.on_head.piece_name(piece)
        return (
            piece in self.fork.pieces
            and name is not None
            and name in self.head.pieces
            and not self.head.handed(name).final
        )

    def _head_name(self, piece: str) -> str:
        return self.on_head.piece_name(piece) or piece.partition(sm.APART)[0]

    def _base_name(self, piece: str) -> str:
        return self.on_base.piece_name(piece) or piece.partition(sm.APART)[0]

    def _second(
        self,
        series: str,
        piece: str,
        pin: int,
        others: Sequence[str],
        on_base: set[tuple[str, int]],
        back: set[tuple[str, int]],
    ) -> str:
        """A second entry at a number, in words, with its way out (DEC-085 point 6)."""
        shown = []
        for other in others:
            if (other, pin) in on_base:
                shown.append(f"`{self._base_name(other)}`, which the default branch pins there")
            elif (other, pin) in back:
                shown.append(
                    f"`{self._head_name(other)}`, which this change puts back at its own number"
                )
            else:
                shown.append(f"`{self._head_name(other)}`, which this change brings there too")
        named = self._head_name(piece)
        return (
            f"the series `{series}`: this change brings `{named}` to {pin}, where the merge "
            f"pins {' and '.join(shown)}, and a number is the piece's whose mark lands first on "
            f"the default branch. The number on this branch was never `{named}`'s: undo its mark "
            f"here, reverting only the mark, take the default branch into the branch, export "
            f"`{named}` anew, which takes the next free number, and mark that version final. A "
            f"file of it sent out under {pin} goes out again under its new number"
        )

    def _taken_out(self, series: str, piece: str, pin: int, still: bool, base: bool) -> str:
        """A pinned entry taken out, in words, with its ways out (DEC-085 point 6)."""
        how = (
            f"lists `{piece}` there with its pin dropped"
            if still
            else f"lists `{piece}` in that series no more"
        )
        ways = [
            "Keep the entry in its series, its pin reserved where its piece is gone",
            "where this change reverts one that both made the piece and marked it final, "
            "revert only the mark",
        ]
        if not base:
            ways.append(
                "the default branch no longer pins the entry there, so take the default branch "
                "into the branch, after which this change takes out nothing it still pins"
            )
        return (
            f"the series `{series}`: this change takes out `{piece}`, pinned at {pin}: its head "
            f"{how}, and no other entry the default branch pins at {pin} there keeps the "
            f"number, so it would be free for another piece, though files went out under it. "
            f"{'; '.join(ways)}"
        )


def _order(pinned: tuple[str, int]) -> tuple[int, str]:
    return (pinned[1], pinned[0])


def _with_default(root: Path, location: str, commit: str, brought: Sequence[Brought]) -> list[str]:
    """A warning for each entry the change brings to a number where the default branch, at
    `commit`, pins another piece in the series of the head's name: it fails once the base
    merges into the default branch (DEC-085 point 6)."""
    if not brought:
        return []
    default = Side.read(State(root, commit, f"the default branch at {commit[:SHORT]}"), location)
    found: list[str] = []
    for each in brought:
        series = default.series.get(each.series)
        if series is None:
            continue
        others = [
            entry.piece
            for entry in series.entries
            if entry.pin == each.pin and entry.piece != each.piece
        ]
        if others:
            shown = " and ".join(f"`{other}`" for other in others)
            found.append(
                f"the series `{each.series}`: this change brings `{each.piece}` to {each.pin}, "
                f"where {default.state.said} pins {shown}. The base passes it, and the merge of "
                f"the base into the default branch fails it: undo the mark early, as that "
                f"failure will name"
            )
    return found
