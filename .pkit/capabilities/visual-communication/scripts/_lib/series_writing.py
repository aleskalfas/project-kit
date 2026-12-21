"""Writing a series: making one, adding, moving, taking out and renaming a piece in it, and
writing its pins back from the records of exports (visual-communication DEC-085 points 1 and
4, DEC-017 point 7, DEC-002 point 9).

- **What each does.** `make` writes a new series file, listing its first pieces in the
  order given. `add` puts a piece into a series, last, or after or before a piece it lists;
  `move` puts a piece it lists after or before another; `take_out` takes a piece out; and
  `rename` follows a piece's rename in each series that lists it, a pinned entry keeping its
  pin. `pin` pins a piece's entry at the position it takes, which marking the piece final
  writes in its own change (`stage`, DEC-085 point 4). `write_pins` gives each entry of a
  piece the location holds the pin its record of exports gives: a final piece's the
  position its version handed out carries, any other piece's none. It leaves alone an entry
  the location lacks, whose pin is a removed final piece's reserved number, and one whose
  record gives nothing to read, saying so (`Planned.left`). A pair at one number that the
  records give it writes as they give it, naming it where not each of its entries says
  `shared: true` (`Planned.left`). Every command keeps an entry's `shared: true` where it
  stands, and none adds it or takes it off (DEC-085 point 1).
- **What each refuses** (`SeriesRefused`), each naming the way out, before anything is
  written: a name that breaks a piece's name's shape; a series that exists, for `make`, or
  that does not or cannot be read, for the others; a piece the location lacks, put into a
  series; a piece another series, or this one, lists already; a final piece put into a
  series, since its files went out under names that carry no position, so it has nothing to
  pin; a final piece's entry, or a pinned one, moved or taken out, since its number never
  moves; a series made under the name of a piece outside it, and the piece that shares a
  series' name taken out while the location holds it (DEC-085 point 1); and an order that
  leaves pins out of order or a piece no free number before a later pin, naming a place the
  piece may take, such as after the later pin. A series that leaves a piece no free number
  already takes an order that leaves fewer short, so the moves the check names for it go
  through one at a time, and refuses one that leaves as many or more. Writing the pins
  back refuses where the pins the records give are out of order, since it mends nothing the
  records themselves give, and where it would change nothing; it refuses nothing for a pair
  at one number, so a series that holds one keeps a writer of its pins. A pin it leaves as
  it is listed is none the records give: where it clashes so with another, writing back
  names the clash for a person to mend (`Planned.left`).
- **How it writes.** A new series file is written whole: its binding, then `pieces`. A change
  writes `pieces` again in its place, every other byte of the file kept, its comments and
  line endings among them (`records.with_value`); a comment inside the list is not kept. The
  file must read back as the series the command means, or it is refused. A command writes
  its files as one change (`write`); one that writes more in that change stages them in it
  (`stage`), and takes it itself.

Reads the location's files alone: the pieces' folders, each piece's own file and record of
exports, as finality asks, and the series.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from _lib import location as loc
from _lib import records, series_pins
from _lib import series as sr
from _lib.copies import PIECES, take_up_command
from _lib.files import Change, FileError, binding, refuse_links
from _lib.names import name_problem

#: What one entry of a series' list holds, in a refusal to rewrite it.
EACH = "piece's name, or a mapping of `piece` and `pin`"


class SeriesRefused(Exception):
    """A series command refused: the message says why, and the way out."""


@dataclass(frozen=True)
class Planned:
    """A series file to write: the series as it will read, the file's text, what the command
    did, in words, and what it leaves for a person to mend, a line each."""

    series: sr.Series
    text: str
    did: str
    left: tuple[str, ...] = ()


@dataclass(frozen=True)
class Held:
    """What the location holds that a series command reads: its pieces, by name, and each
    series that can be read."""

    root: Path
    location: str
    pieces: frozenset[str]
    every: tuple[sr.Series, ...]

    @classmethod
    def read(cls, root: Path, location: str) -> Held:
        prefix = f"{location}/{PIECES}/"
        listed = loc.files(root, prefix[:-1])
        pieces = frozenset(rel[len(prefix) :].split("/")[0] for rel in listed)
        return cls(root, location, pieces, tuple(sr.read_all(root, location)))

    def holder(self, piece: str, but: str = "") -> str | None:
        """The name of a series, other than `but`, that lists `piece`, or None."""
        return next(
            (
                each.name
                for each in self.every
                if each.name != but and any(entry.piece == piece for entry in each.entries)
            ),
            None,
        )

    def why_final(self, piece: str) -> str:
        """Why the location's piece `piece` is final, in words; empty where it is not, or the
        location lacks it (`series_pins.why_final`)."""
        if piece not in self.pieces:
            return ""
        return series_pins.why_final(self.root, self.location, piece)


# --- the commands -------------------------------------------------------------------------------


def make(held: Held, name: str, pieces: Sequence[str]) -> Planned:
    """A new series `name`, listing `pieces` in the order given."""
    _require_name(name, "a series'")
    rel = sr.file_of(held.location, name)
    path = held.root / rel
    if path.exists() or path.is_symlink():
        raise SeriesRefused(
            f"the series `{name}` exists already, at {rel}: add a piece to it with "
            f"{sr.add_command(name)}"
        )
    for place, piece in enumerate(pieces):
        if piece in pieces[:place]:
            raise SeriesRefused(
                f"`{piece}` is named twice, and a piece stands at one position: name it once"
            )
        _joinable(held, piece, name)
    if name in held.pieces and name not in pieces:
        raise SeriesRefused(
            f"the piece `{name}` takes the name `{name}`, and a series shares its name only with "
            f"a piece it lists, since its pieces export into one folder named by the series: "
            f"make the series with `{name}` among its first pieces, give the piece another "
            f"name, or give the series another name"
        )
    _refuse_links(held, rel)
    series = sr.Series(name, rel, tuple(sr.Entry(piece) for piece in pieces))
    text = records.text({**binding(sr.KIND), "pieces": list(pieces)}, [], apart=False)
    shown = ", ".join(f"`{piece}`" for piece in pieces)
    return Planned(series, text, f"made the series `{name}` with {shown}")


def add(
    held: Held, name: str, piece: str, *, after: str | None = None, before: str | None = None
) -> Planned:
    """`piece` put into the series `name`: after `after`, before `before`, or last."""
    series, text = _existing(held, name)
    _joinable(held, piece, name)
    at = _beside(series, piece, after, before) if after or before else len(series.entries)
    entries = (*series.entries[:at], sr.Entry(piece), *series.entries[at:])
    _ordered(series, entries, piece, at)
    return _planned(series, text, entries, f"added `{piece}` to the series `{name}`")


def move(
    held: Held, name: str, piece: str, *, after: str | None = None, before: str | None = None
) -> Planned:
    """`piece`, which the series `name` lists, put after `after` or before `before`."""
    series, text = _existing(held, name)
    place = _listed(series, piece)
    _unpinned(held, series, place, "moves")
    rest = series.entries[:place] + series.entries[place + 1 :]
    shorter = sr.Series(series.name, series.file, rest)
    at = _beside(shorter, piece, after, before)
    entries = (*rest[:at], series.entries[place], *rest[at:])
    if entries == series.entries:
        raise SeriesRefused(f"`{piece}` stands there already in the series `{name}`")
    _ordered(series, entries, piece, at)
    return _planned(series, text, entries, f"moved `{piece}` in the series `{name}`")


def take_out(held: Held, name: str, piece: str) -> Planned:
    """`piece` taken out of the series `name`, which lists it once, with no pin."""
    series, text = _existing(held, name)
    place = _listed(series, piece)
    _unpinned(held, series, place, "takes out")
    if piece == name and piece in held.pieces:
        raise SeriesRefused(
            f"`{piece}` shares its name with the series `{name}`, and no piece outside a series "
            f"may, since the series' pieces export into one folder named by it: give the piece "
            f"another name, or give the series another name, first"
        )
    entries = series.entries[:place] + series.entries[place + 1 :]
    _ordered(series, entries, piece, None)
    return _planned(series, text, entries, f"took `{piece}` out of the series `{name}`")


def rename(held: Held, old: str, new: str) -> list[Planned]:
    """The rename of the piece `old` to `new` followed in each series that lists `old`, each
    entry keeping its pin."""
    _require_name(old, "a piece's")
    _require_name(new, "a piece's")
    if old == new:
        raise SeriesRefused(f"`{old}` is the name it would take: name the piece's new name")
    if old in held.pieces:
        raise SeriesRefused(
            f"the location still holds the piece `{old}`: rename its folder to `{new}` first, "
            f"then follow the rename"
        )
    if new not in held.pieces:
        raise SeriesRefused(
            f"the location holds no piece `{new}`: rename the folder of `{old}` to `{new}` first"
        )
    holder = held.holder(new)
    if holder is not None:
        raise SeriesRefused(
            f"the series `{holder}` lists `{new}` already, and a piece lies in one series at "
            f"most: take it out there first, with {sr.take_out_command(holder, new)}"
        )
    found: list[Planned] = []
    for listed in held.every:
        if any(entry.piece == old for entry in listed.entries):
            series, text = _existing(held, listed.name)
            entries = tuple(
                replace(entry, piece=new) if entry.piece == old else entry
                for entry in series.entries
            )
            did = f"followed the rename of `{old}` to `{new}` in the series `{series.name}`"
            found.append(_planned(series, text, entries, did))
    if not found:
        raise SeriesRefused(f"no series lists `{old}`, so no series has a rename to follow")
    return found


def pin(held: Held, name: str, piece: str) -> Planned:
    """The series `name` with the entry of `piece`, which it lists once, pinned at the
    position the piece takes in it, as marking the piece final writes it: so no position in
    the series moves (DEC-085 point 4)."""
    series, text = _existing(held, name)
    place = _listed(series, piece)
    at = sr.standing(series)[place][1]
    pinned = replace(series.entries[place], pin=at.number)
    entries = (*series.entries[:place], pinned, *series.entries[place + 1 :])
    return _planned(series, text, entries, f"pinned `{piece}` at {at.text} in the series `{name}`")


def write_pins(held: Held, name: str) -> Planned:
    """The series `name` with each pin written back from the records of exports (DEC-085
    point 4): each final piece it lists pinned at the position its version handed out
    carries, and the pin taken off each piece the location holds that has none to give, its
    `shared: true` kept. Refuses where the pins the records give are out of order, or where
    nothing would change. A pair at one number they give is written so, and named where its
    entries lack `shared: true`. A pin it leaves as it is listed takes no part in that
    refusal, and each clash it makes is left for a person to mend."""
    series, text = _existing(held, name)
    listed = {entry.piece for entry in series.entries if entry.piece in held.pieces}
    final = series_pins.finals(held.root, held.location, listed)
    backs = [_written_back(held, entry, final) for entry in series.entries]
    entries = tuple(entry for entry, _ in backs)
    left = [note for _, note in backs if note]
    stays = frozenset(piece for piece in listed if series_pins.left_as_listed(piece, final))
    _recorded_pins_hold(
        series, [replace(entry, pin=None) if entry.piece in stays else entry for entry in entries]
    )
    left += _clashes_left(entries, stays)
    left += _pairs_left(entries, stays)
    if entries == series.entries:
        rest = "".join(f"; {note}" for note in left)
        raise SeriesRefused(
            f"writing back from the records of exports changes no pin of the series `{name}`, "
            f"so nothing is written{rest}"
        )
    left += [
        f"in that order, {fault}: move each piece short of a number after the pin, as "
        f"`pkit visual check` names it"
        for fault in _shortfalls(entries)
    ]
    done = "; ".join(_pins_changed(series, entries))
    did = f"wrote back the pins of the series `{name}` from the records of exports: {done}"
    return replace(_planned(series, text, entries, did), left=tuple(left))


def _pins_changed(series: sr.Series, entries: Sequence[sr.Entry]) -> list[str]:
    """Each pin `entries` changes of `series`' own, in words."""
    standing = sr.standing(sr.Series(series.name, series.file, tuple(entries)))
    changed: list[str] = []
    for old, (new, at) in zip(series.entries, standing, strict=True):
        if old.pin == new.pin:
            continue
        if new.pin is None:
            changed.append(f"took the pin off `{old.piece}`")
        elif old.pin is None:
            changed.append(f"put back the pin of `{new.piece}` at {at.text}")
        else:
            changed.append(f"put back the pin of `{new.piece}` at {at.text}, in place of {old.pin}")
    return changed


def _written_back(
    held: Held, entry: sr.Entry, final: Mapping[str, series_pins.Final | None]
) -> tuple[sr.Entry, str]:
    """`entry` with the pin its piece's record of exports gives, and what it leaves for a
    person to mend, in words, empty where nothing. An entry the location lacks keeps its
    pin, a removed final piece's reserved number, with no record left to read it from; so
    does one whose record cannot be read, or whose version carries no position."""
    piece = entry.piece
    if piece not in held.pieces:
        return entry, ""
    if piece not in final:
        return replace(entry, pin=None), ""
    handed = final[piece]
    if handed is None:
        return entry, (
            f"the record of exports of the final `{piece}` cannot be read, so its entry stays "
            f"as it is: `pkit visual check` names what to mend"
        )
    if handed.version is None:
        return replace(entry, pin=None), ""
    if handed.made.position is None:
        return entry, (
            f"version {handed.version} of the final `{piece}`, handed out, carries no "
            f"position, so it joins no series: take it out of `pieces` by hand"
        )
    return replace(entry, pin=handed.made.position), ""


def _recorded_pins_hold(series: sr.Series, entries: Sequence[sr.Entry]) -> None:
    """Refuse the pins the records give, `entries`, where they are out of order along the
    list: the records give them so, and nothing written back mends them (DEC-085 point 4).
    `entries` carries the pins written back and the reserved numbers alone, each pin left as
    it is listed taken off (`series_pins.left_as_listed`). A pair at one number that the
    records give is written as they give it, and refuses nothing (`_pairs_left`). Names the
    check's finding and its way out."""
    found = [
        f"[series-pins-out-of-order] the pin of `{later.piece}` at {later.pin} comes after the "
        f"pin of `{earlier.piece}` at {earlier.pin}, though positions grow along the list: put "
        f"the pinned entries in the order of their pins by hand in `pieces`, such as "
        f"`{later.piece}` before `{earlier.piece}`, each keeping its pin"
        for earlier, later in sr.out_of_order(entries)
    ]
    if found:
        raise SeriesRefused(
            f"the records of exports give the series `{series.name}` pins that writing them "
            f"back does not mend, so nothing is written: {'; '.join(found)}"
        )


def _clashes_left(entries: Sequence[sr.Entry], stays: frozenset[str]) -> list[str]:
    """What the pins written back, `entries`, leave out of order or sharing a number, in
    words, for a person to mend. The pins the records give hold among themselves
    (`_recorded_pins_hold`), so each clash takes in the pin of a piece of `stays`, whose entry
    is left as it is listed."""

    def mend(pieces: Sequence[str]) -> str:
        named = " and ".join(f"`{piece}`" for piece in dict.fromkeys(pieces) if piece in stays)
        return (
            f"the entry of {named} stays as it is, so mend it first, as `pkit visual check` "
            f"names it"
        )

    found = [
        f"the pin of `{later.piece}` at {later.pin} comes after the pin of `{earlier.piece}` at "
        f"{earlier.pin}, though positions grow along the list: "
        f"{mend((earlier.piece, later.piece))}"
        for earlier, later in sr.out_of_order(entries)
    ]
    found += [
        f"{_named(held)} each take {pin}: {mend([entry.piece for entry in held])}"
        for pin, held in _shared(entries).items()
        if any(entry.piece in stays for entry in held)
    ]
    return found


def _pairs_left(entries: Sequence[sr.Entry], stays: frozenset[str]) -> list[str]:
    """Each pair at one number the pins written back, `entries`, hold where not each of its
    entries says `shared: true`, in words, for a person to keep or undo (DEC-085 point 4).
    Each of its pins is one the records give, or a reserved number, so it is written as they
    give it; one that takes in a pin left as it is listed is a clash (`_clashes_left`)."""
    return [
        f"{_named(held)} each take {pin}, a pair at one number whose files each went out "
        f"under it: keep both pins by writing `shared: true` on each of their entries, or undo "
        f"one of the two marks in a change of its own, as `pkit visual check` names it"
        for pin, held in _shared(entries).items()
        if not any(entry.piece in stays for entry in held)
        and not all(entry.shared for entry in held)
    ]


def _named(held: Sequence[sr.Entry]) -> str:
    """The pieces of `held`, in words."""
    return " and ".join(f"`{entry.piece}`" for entry in held)


def _shared(entries: Sequence[sr.Entry]) -> dict[int, list[sr.Entry]]:
    """Each number two or more of `entries` are pinned at, with their entries in list
    order."""
    at: dict[int, list[sr.Entry]] = {}
    for entry in entries:
        if entry.pin is not None:
            at.setdefault(entry.pin, []).append(entry)
    return {pin: held for pin, held in at.items() if len(held) > 1}


# --- writing and saying -------------------------------------------------------------------------


def stage(planned: Sequence[Planned], change: Change) -> None:
    """Write each planned series file as the next steps of `change`, which its caller takes.
    Raises WriteFailed where a write fails, every file then as it was before the run, or
    named."""
    for each in planned:
        change.write(change.root / each.series.file, each.text.encode("utf-8"))


def write(planned: Sequence[Planned], change: Change) -> None:
    """Write each planned series file as the next steps of `change`, and take it. Raises
    WriteFailed where a write fails, every file then as it was before the run, or named."""
    stage(planned, change)
    change.commit()


def report(planned: Sequence[Planned]) -> list[str]:
    """What a command says, a line each: for each file it wrote, the file and what it did,
    then the series' pieces in reading order, each with its position, then what it leaves
    for a person to mend."""
    lines: list[str] = []
    for each in planned:
        lines.append(f"wrote {each.series.file}: {each.did}")
        lines.append(f"the series `{each.series.name}`, in reading order:")
        for entry, at in sr.standing(each.series):
            pinned = f", pinned at {entry.pin}" if entry.pin is not None else ""
            lines.append(f"  {at.text} {entry.piece}{pinned}")
        if not each.series.entries:
            add = sr.add_command(each.series.name)
            lines.append(f"  none: add a piece with {add}, or remove the file")
        lines.extend(f"left: {note}" for note in each.left)
    return lines


# --- what refuses -------------------------------------------------------------------------------


def _require_name(name: str, of: str) -> None:
    problem = name_problem(name, of)
    if problem is not None:
        raise SeriesRefused(f"`{name}` is not {of} name: {problem}")


def _joinable(held: Held, piece: str, name: str) -> None:
    """Refuse `piece` put into the series `name` where it cannot join it."""
    _require_name(piece, "a piece's")
    if piece not in held.pieces:
        raise SeriesRefused(
            f"the location holds no piece `{piece}`: name a folder of {held.location}/{PIECES}/"
        )
    holder = held.holder(piece)
    if holder == name:
        raise SeriesRefused(
            f"the series `{name}` lists `{piece}` already: move it with "
            f"`pkit visual series move {name} {piece} --after <piece>`"
        )
    if holder is not None:
        raise SeriesRefused(
            f"the series `{holder}` lists `{piece}` already, and a piece lies in one series at "
            f"most: take it out there first, with {sr.take_out_command(holder, piece)}"
        )
    why = held.why_final(piece)
    if why:
        raise SeriesRefused(
            f"`{piece}` is final ({why}), so it joins no series: its files went out under names "
            f"that carry no position, so it has no number to pin. Take it up as a new piece, "
            f"with {take_up_command(piece)}, and put that into the series"
        )


def _existing(held: Held, name: str) -> tuple[sr.Series, str]:
    """The series `name` and its file's text. Refuses where it is missing or cannot be read
    as a series."""
    _require_name(name, "a series'")
    rel = sr.file_of(held.location, name)
    path = held.root / rel
    if not path.is_file():
        raise SeriesRefused(
            f"the location holds no series `{name}`, at {rel}: make it with "
            f"`pkit visual series make {name} <piece>...`"
        )
    series = sr.read(held.root, held.location, name)
    if series is None:
        raise SeriesRefused(
            f"{rel} cannot be read as a series: `pkit visual check` says why; mend it first"
        )
    _refuse_links(held, rel)
    return series, path.read_bytes().decode("utf-8")


def _refuse_links(held: Held, rel: str) -> None:
    try:
        refuse_links(held.root, held.root / rel)
    except FileError as exc:
        raise SeriesRefused(str(exc)) from exc


def _listed(series: sr.Series, piece: str) -> int:
    """The place in `series`' list, from 0, of the one entry of `piece`."""
    places = [at for at, entry in enumerate(series.entries) if entry.piece == piece]
    if not places:
        raise SeriesRefused(f"the series `{series.name}` does not list `{piece}`")
    if len(places) > 1:
        raise SeriesRefused(
            f"the series `{series.name}` lists `{piece}` {len(places)} times, and a piece "
            f"stands at one position: take all but one out of {series.file} by hand first"
        )
    return places[0]


def _unpinned(held: Held, series: sr.Series, place: int, does: str) -> None:
    """Refuse an entry whose number never moves: a final piece's, or a pinned one."""
    entry = series.entries[place]
    why = held.why_final(entry.piece)
    if why:
        raise SeriesRefused(
            f"`{entry.piece}` is final ({why}): its files went out under its number, which "
            f"never moves, so no command {does} it. Move the pieces around it instead"
        )
    if entry.pin is not None:
        kept = "a final piece's" if entry.piece in held.pieces else "a removed final piece's"
        raise SeriesRefused(
            f"`{entry.piece}` is pinned at {entry.pin}, {kept} number, which never moves, so "
            f"no command {does} it. Move the pieces around it instead"
        )


def _beside(series: sr.Series, piece: str, after: str | None, before: str | None) -> int:
    """Where, in `series`' list, from 0, a piece put after `after` or before `before` goes."""
    other = after or before
    assert other is not None
    if other == piece:
        raise SeriesRefused(f"`{piece}` cannot stand beside itself: name another piece")
    places = [at for at, entry in enumerate(series.entries) if entry.piece == other]
    if not places:
        raise SeriesRefused(
            f"the series `{series.name}` does not list `{other}`, so nothing stands there"
        )
    return places[0] + 1 if after else places[0]


def _ordered(series: sr.Series, entries: Sequence[sr.Entry], piece: str, at: int | None) -> None:
    """Refuse an order, `entries`, that leaves pins out of order or a piece no free number
    before a later pin (DEC-085 point 4). Where the series already did, it takes an order
    that mends part of that (`_mends`), and refuses any other, naming what the series fails
    on; where the piece put in at `at` does, it names the first place after it that leaves
    neither."""
    faults = _faults(entries)
    if not faults:
        return
    left = "; ".join(faults)
    said = f"in that order, {left}"
    before = _faults(series.entries)
    if before:
        if _mends(series.entries, entries):
            return
        raise SeriesRefused(
            f"the series `{series.name}` fails on its pins already: {'; '.join(before)}. In "
            f"that order, {left}, no fewer pieces short of a number: move a piece that is short "
            f"after its pin, as `pkit visual check` says"
        )
    if at is not None:
        entry = entries[at]
        rest = (*entries[:at], *entries[at + 1 :])
        for later in range(at, len(rest)):
            if not _faults((*rest[: later + 1], entry, *rest[later + 1 :])):
                other = rest[later].piece
                raise SeriesRefused(
                    f"{said}: put `{piece}` after `{other}`, with `--after {other}`"
                )
    raise SeriesRefused(f"{said}: mend the series first")


def _mends(old: Sequence[sr.Entry], new: Sequence[sr.Entry]) -> bool:
    """Whether the order `new` leaves fewer pieces short of a number than `old` did, a piece
    counted at each pin it has no free number before, as the check names it there, and no
    pins out of order that `old` did not leave so."""
    return _short(new) < _short(old) and set(sr.out_of_order(new)) <= set(sr.out_of_order(old))


def _short(entries: Sequence[sr.Entry]) -> int:
    """How many pieces `entries` leaves no free number before a later pin, a piece counted at
    each such pin."""
    return sum(len(each.pieces) for each in sr.crowded(entries))


def _faults(entries: Sequence[sr.Entry]) -> list[str]:
    """What an order leaves wrong of its pins, in words."""
    found = _shortfalls(entries)
    found += [
        f"the pin of `{later.piece}` at {later.pin} comes after the pin of `{earlier.piece}` at "
        f"{earlier.pin}, though positions grow along the list"
        for earlier, later in sr.out_of_order(entries)
    ]
    return found


def _shortfalls(entries: Sequence[sr.Entry]) -> list[str]:
    """Each piece an order leaves no free number before a later pin, in words."""
    return [
        f"{', '.join(f'`{piece}`' for piece in each.pieces)} "
        f"{'has' if len(each.pieces) == 1 else 'have'} no free number before the pin of "
        f"`{each.entry.piece}` at {each.entry.pin}"
        for each in sr.crowded(entries)
    ]


def _written(entry: sr.Entry) -> Any:
    """`entry` as `pieces` lists it: its piece's name, or a mapping of its piece with its pin
    and its `shared: true`, each where it has one (DEC-085 point 1)."""
    if entry.pin is None and not entry.shared:
        return entry.piece
    written: dict[str, Any] = {"piece": entry.piece}
    if entry.pin is not None:
        written["pin"] = entry.pin
    if entry.shared:
        written["shared"] = True
    return written


def _planned(series: sr.Series, text: str, entries: Sequence[sr.Entry], did: str) -> Planned:
    """The series file of `series`, whose text is `text`, listing `entries` instead, every
    other byte kept. Refused where it would not read back so."""
    listed = [_written(entry) for entry in entries]
    try:
        written = records.with_value(text, [], "pieces", listed, each=EACH)
    except records.RecordError as exc:
        raise SeriesRefused(f"{series.file} cannot be rewritten: {exc}") from exc
    return Planned(sr.Series(series.name, series.file, tuple(entries)), written, did)
