"""How a comparison of a change knows a piece and a series across the renames on each side
since the change left the default branch (visual-communication DEC-085 point 6, "It knows an
entry by its piece").

- **An identity.** Each piece and each series is known by its name where the change left the
  default branch, the *fork*. A name a side holds is that identity read back through the
  side's renames (`Renames.piece`, `Renames.series`). A name a side gives something new is
  its own identity, unless the side renamed the fork's holder of that name away: then it
  names another thing, and takes an identity no other side shares.
- **A piece's rename** (`piece_renames`) is read only for a piece that was final at the fork,
  its version handed out named. It is that piece under the new name only where the new
  folder keeps that version handed out: its number, and each of its files in `handed-out/`
  byte for byte. A piece exported anew never keeps them, a copy among them, so its old entry
  counts as taken out. The fork's piece and the side's folder must each be the other's only
  match. A piece that was not final at the fork held no pin there, so its rename moves no
  number, and none is read.
- **A series' rename** (`series_renames`) is a series the side removed and one it added, each
  the other's only match among those removed or added by the pieces they list, read through
  the side's piece renames first. So a series joined with another, or split in two, is no
  rename, nor is one renamed in the change that moves a piece of it into a series the change
  adds.
- **Renames it cannot match** (`clashes`): a piece or a series renamed otherwise on each
  side, or renamed on one side and removed on the other.

Decides only: it reads the sides it is handed (`series_states.Side`).
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass

from _lib import series as sr
from _lib.series_states import Side

#: What joins a name to the side that gave it, in an identity no other side shares. No
#: piece's or series' name holds it.
APART = "@"


@dataclass(frozen=True)
class Renames:
    """One side's renames since the fork, each a fork name mapped to the side's name, and
    the word that names the side in an identity of its own."""

    side: str
    pieces: Mapping[str, str]
    series: Mapping[str, str]

    def piece(self, name: str) -> str:
        """The identity of the piece the side names `name`."""
        return _identity(name, self.pieces, self.side)

    def series_id(self, name: str) -> str:
        """The identity of the series the side names `name`."""
        return _identity(name, self.series, self.side)

    def piece_name(self, identity: str) -> str | None:
        """The name the side gives the piece known as `identity`; None where the identity is
        another side's own."""
        return _name(identity, self.pieces, self.side)

    def series_name(self, identity: str) -> str | None:
        """The name the side gives the series known as `identity`; None where the identity
        is another side's own."""
        return _name(identity, self.series, self.side)


NONE = Renames("fork", {}, {})


def renames(fork: Side, side: Side, word: str) -> Renames:
    """`side`'s renames since `fork`: its pieces' first, then its series', read through
    them. `word` names the side in an identity of its own."""
    pieces = piece_renames(fork, side)
    partial = Renames(word, pieces, {})
    return Renames(word, pieces, series_renames(fork, side, partial))


def piece_renames(fork: Side, side: Side) -> dict[str, str]:
    """Each piece final at the fork, its version handed out named, that `side` holds under
    another name, by the version it keeps handed out, mapped to that name."""
    gone = [
        piece
        for piece in sorted(fork.pieces - side.pieces)
        if fork.handed(piece).version is not None
    ]
    new = sorted(side.pieces - fork.pieces)
    found = {piece: [other for other in new if _keeps(fork, piece, side, other)] for piece in gone}
    return _one_to_one(found)


def series_renames(fork: Side, side: Side, through: Renames) -> dict[str, str]:
    """Each series the fork holds and `side` does not, that `side` holds under another name:
    one series it added, each the other's only match by the pieces they list, `through` the
    side's piece renames."""
    removed = sorted(set(fork.series) - set(side.series))
    added = sorted(set(side.series) - set(fork.series))
    listed = {name: _listed(fork.series[name], lambda piece: piece) for name in removed}
    now = {name: _listed(side.series[name], through.piece) for name in added}
    found = {name: [other for other in added if listed[name] & now[other]] for name in removed}
    return _one_to_one(found)


@dataclass(frozen=True)
class Clash:
    """A rename the two sides give that cannot be matched: the kind, `piece` or `series`, the
    fork's name, and what each side did, in words."""

    kind: str
    name: str
    said: str


def clashes(head: Renames, base: Renames, head_side: Side, base_side: Side) -> list[Clash]:
    """Each rename the two sides give that cannot be matched: a piece or a series renamed
    otherwise on each side, or renamed on one and removed on the other."""
    found = [
        _clash("piece", name, head.pieces, base.pieces, head_side.pieces, base_side.pieces)
        for name in sorted(set(head.pieces) | set(base.pieces))
    ]
    found += [
        _clash("series", name, head.series, base.series, head_side.series, base_side.series)
        for name in sorted(set(head.series) | set(base.series))
    ]
    return [each for each in found if each is not None]


def _clash(
    kind: str,
    name: str,
    head: Mapping[str, str],
    base: Mapping[str, str],
    head_held: Collection[str],
    base_held: Collection[str],
) -> Clash | None:
    """The clash of the renames of the `kind` the fork names `name`, or None."""
    on_head, on_base = head.get(name), base.get(name)
    said = ""
    if on_head is not None and on_base is not None and on_head != on_base:
        said = f"renamed `{on_head}` on this branch and `{on_base}` on the default branch"
    elif on_head is not None and on_base is None and name not in base_held:
        said = f"renamed `{on_head}` on this branch and removed on the default branch"
    elif on_base is not None and on_head is None and name not in head_held:
        said = f"renamed `{on_base}` on the default branch and removed on this branch"
    return Clash(kind, name, said) if said else None


def _keeps(fork: Side, piece: str, side: Side, other: str) -> bool:
    """Whether `side`'s piece `other` keeps the fork's piece `piece`'s version handed out: its
    number, and each of its files handed out byte for byte."""
    handed = side.handed(other)
    if handed.version is None or handed.version != fork.handed(piece).version:
        return False
    return side.handed_files(other) == fork.handed_files(piece)


def _listed(series: sr.Series | None, identity: Callable[[str], str]) -> set[str]:
    """The identities of the pieces `series` lists; none where it cannot be read."""
    return set() if series is None else {identity(entry.piece) for entry in series.entries}


def _one_to_one(found: Mapping[str, Iterable[str]]) -> dict[str, str]:
    """Each key of `found` with one match that matches no other key."""
    matches = {key: list(each) for key, each in found.items()}
    taken: dict[str, int] = {}
    for each in matches.values():
        for other in each:
            taken[other] = taken.get(other, 0) + 1
    return {key: each[0] for key, each in matches.items() if len(each) == 1 and taken[each[0]] == 1}


def _identity(name: str, renamed: Mapping[str, str], side: str) -> str:
    for old, new in renamed.items():
        if new == name:
            return old
    return f"{name}{APART}{side}" if name in renamed else name


def _name(identity: str, renamed: Mapping[str, str], side: str) -> str | None:
    if identity in renamed:
        return renamed[identity]
    name, apart, whose = identity.partition(APART)
    if not apart:
        return identity
    return name if whose == side else None
