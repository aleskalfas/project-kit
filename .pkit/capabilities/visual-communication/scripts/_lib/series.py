"""A series: pieces listed in reading order, and each one's position in it
(visual-communication DEC-085 points 1, 2 and 5, DEC-002 points 1, 3, 4 and 5).

- **The file** is `series/<name>.yaml` in the location (format `series`), beside `pieces/`.
  Its name is the file's name, and takes a piece's name's shape. A piece it lists may share
  its name, and no piece outside it may (DEC-085 point 1). It lists its pieces in `pieces`,
  in the order they are read: each a piece's name, or a pinned entry, `{piece, pin}`: a
  final piece's, its pin the position its version handed out carries, or one a removed
  final piece left reserved, whose piece the location lacks (DEC-085 point 4). An entry may
  also say `shared: true`, a person's word that both pins of a pair at one number are kept;
  `true` is its one value, and no command adds it or takes it off (DEC-085 point 1).
- **A position** is counted from 1 along the list, each piece taking the next number after
  the one before it that no pin holds, and a pinned piece its pin (`numbers`). Its text is
  zero-padded to two digits, or to as many as the series' last position needs (DEC-085
  point 2). A piece that the series name more than once, in one or in two, has no position
  (`positions`): the check fails it, and no number is chosen for it.
- **The findings** (DEC-085 point 5). Fail: a series file whose name breaks a piece name's
  shape; a series whose name a piece outside it takes; a piece the location lacks, other
  than in a reserved entry; a piece one series names twice; a piece two series name; an
  order that leaves a piece no free number before a later pin. Ask for attention: a series
  with no piece, whose fix names removing the file only where the comparison of a change
  passes it (DEC-085 point 6). A reserved entry is no finding. A file that cannot be read,
  or is not bound to `series`, is the check's binding rule's to report, and gets none here
  but the one on its name, which a file's name takes whatever the file holds. One of another
  shape gets none but that one either: the core's data validation reports it. A fix names
  the command of `pkit visual series` that mends it, where one does.
- **The pins' order** (`crowded`, `out_of_order`), read by the check and by the commands
  that write a series, which refuse an order that leaves either (DEC-085 point 4).

Reads the location's files alone.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import location as loc
from _lib.files import FileError, binding_problem, load_bound
from _lib.findings import ATTENTION, FAILS, Finding
from _lib.names import is_name, name_problem
from _lib.reading import ReadError, read_yaml

#: The folder of the location that holds the series, one file each.
FOLDER = "series"

#: The kind of file a series is, and its schema's.
KIND = "series"

#: The fewest digits a position's text takes, so `01` sorts before `10`.
WIDTH = 2

#: Who acts on a finding that asks for attention.
WHO = "the project, which keeps the series"

#: The keys a mapping entry of `pieces` may hold (DEC-085 point 1).
ENTRY_KEYS = frozenset({"piece", "pin", "shared"})


@dataclass(frozen=True)
class Entry:
    """A piece a series lists: its name, its pin where it is a final piece's, and whether
    a person wrote `shared: true` on it, keeping both pins of a pair at one number."""

    piece: str
    pin: int | None = None
    shared: bool = False


@dataclass(frozen=True)
class Series:
    """A series, as `series/<name>.yaml` gives it: `file` is its path, relative to the
    project root."""

    name: str
    file: str
    entries: tuple[Entry, ...]


@dataclass(frozen=True)
class Position:
    """Where a piece stands in its series: its number, from 1, and the width of the series'
    positions."""

    series: str
    number: int
    width: int

    @property
    def text(self) -> str:
        """The number, zero-padded to the series' width, such as `01` or `100`."""
        return f"{self.number:0{self.width}d}"


def file_of(location: str, name: str) -> str:
    """The series `name`'s path, relative to the project root."""
    return f"{location}/{FOLDER}/{name}.yaml"


def names(root: Path, location: str) -> list[str]:
    """The names of the location's series files, as git sees them, in name order: each YAML
    file directly in its `series/` folder, whatever its name."""
    prefix = f"{location}/{FOLDER}/"
    found = []
    for rel in loc.files(root, f"{location}/{FOLDER}"):
        rest = rel[len(prefix) :]
        if "/" not in rest and rest.endswith(".yaml"):
            found.append(rest[: -len(".yaml")])
    return sorted(found)


def read_all(root: Path, location: str) -> list[Series]:
    """Each series of the location that can be read as one, in name order: one whose name
    takes the shape, bound to `series`, and of its shape."""
    found = []
    for name in names(root, location):
        series = read(root, location, name)
        if series is not None:
            found.append(series)
    return found


def read(root: Path, location: str, name: str) -> Series | None:
    """The series `name` of the location, or None where its name breaks the shape, or its
    file is missing, cannot be read, is not bound to `series` or is not of its shape, each
    of which the check reports."""
    if not is_name(name):
        return None
    return _read(root, file_of(location, name), name)


def numbers(entries: Sequence[Entry]) -> tuple[int, ...]:
    """Each entry's position, from 1: a pinned entry's is its pin, and each other's the next
    number after the one before it that no pin holds (DEC-085 point 2)."""
    pinned = {entry.pin for entry in entries if entry.pin is not None}
    given: list[int] = []
    previous = 0
    for entry in entries:
        if entry.pin is not None:
            number = entry.pin
        else:
            number = previous + 1
            while number in pinned:
                number += 1
        given.append(number)
        previous = max(previous, number)
    return tuple(given)


def width(given: Sequence[int]) -> int:
    """The digits each position of a series takes: two, or as many as its last needs."""
    return max(WIDTH, *(len(str(number)) for number in given)) if given else WIDTH


def standing(series: Series) -> list[tuple[Entry, Position]]:
    """Each entry of `series` in reading order, with the position it takes."""
    given = numbers(series.entries)
    wide = width(given)
    return [
        (entry, Position(series.name, number, wide))
        for entry, number in zip(series.entries, given, strict=True)
    ]


def positions(root: Path, location: str) -> dict[str, Position]:
    """Each piece's position, by the piece's name, from the location's series. A piece the
    series name more than once has none, since the check fails it."""
    every = read_all(root, location)
    named = Counter(entry.piece for series in every for entry in series.entries)
    return {
        entry.piece: at
        for series in every
        for entry, at in standing(series)
        if named[entry.piece] == 1
    }


@dataclass(frozen=True)
class Crowded:
    """A pin that pieces listed before it take numbers past: the pinned entry's place in the
    list, from 1, its entry, and the pieces left no free number before it, in list order."""

    place: int
    entry: Entry
    pieces: tuple[str, ...]


def crowded(entries: Sequence[Entry]) -> list[Crowded]:
    """Each pin of `entries` that the order leaves a piece listed before it no free number
    below, since that piece takes a number past the pin (DEC-085 points 4 and 5)."""
    given = numbers(entries)
    found: list[Crowded] = []
    for place, (entry, pin) in enumerate(zip(entries, given, strict=True), 1):
        if entry.pin is None:
            continue
        before = tuple(
            each.piece
            for each, number in zip(entries[: place - 1], given, strict=False)
            if each.pin is None and number > pin
        )
        if before:
            found.append(Crowded(place, entry, before))
    return found


def out_of_order(entries: Sequence[Entry]) -> list[tuple[Entry, Entry]]:
    """Each pin of `entries` lower than a pin listed before it, as (the earlier entry, the
    later one), since positions grow along the list (DEC-085 point 4). Two entries pinned at
    one number are no such pair."""
    found: list[tuple[Entry, Entry]] = []
    highest: tuple[Entry, int] | None = None
    for entry in entries:
        if entry.pin is None:
            continue
        if highest is not None and entry.pin < highest[1]:
            found.append((highest[0], entry))
        else:
            highest = (entry, entry.pin)
    return found


# --- the commands that write a series, as a fix names them ----------------------------------------


def add_command(series: str) -> str:
    return f"`pkit visual series add {series} <piece>`"


def move_command(series: str, piece: str, after: str) -> str:
    return f"`pkit visual series move {series} {piece} --after {after}`"


def take_out_command(series: str, piece: str) -> str:
    return f"`pkit visual series take-out {series} {piece}`"


def rename_command(piece: str) -> str:
    return f"`pkit visual series rename {piece} <new>`"


def write_pins_command(series: str) -> str:
    return f"`pkit visual series write-pins {series}`"


# --- the findings -------------------------------------------------------------------------------


def findings(root: Path, location: str, pieces: Collection[str]) -> list[Finding]:
    """What the check finds about the location's series (DEC-085 point 5), `pieces` being
    the names of the pieces the location holds."""
    found: list[Finding] = []
    read: list[Series] = []
    for name in names(root, location):
        rel = file_of(location, name)
        problem = name_problem(name, "a series'")
        if problem is not None:
            found.append(
                Finding(
                    "series-name",
                    FAILS,
                    f"`{name}.yaml` names no series: {problem}",
                    file=rel,
                    fix="rename the file to a name of a piece's name's shape",
                )
            )
            continue
        series = _read(root, rel, name)
        if series is not None:
            read.append(series)
            found.extend(_name_taken(series, pieces))
            found.extend(_findings_of(series, pieces))
    found.extend(_in_two(read))
    return found


def _name_taken(series: Series, pieces: Collection[str]) -> list[Finding]:
    """The finding on a series whose name a piece outside it takes, since a series' pieces
    export into one folder named by the series, and it would hold two stories (DEC-085
    point 1). A piece it lists may share its name."""
    if series.name not in pieces or any(entry.piece == series.name for entry in series.entries):
        return []
    return [
        Finding(
            "series-name-taken",
            FAILS,
            f"the piece `{series.name}` takes the name of the series `{series.name}`, which "
            f"does not list it, and a series shares its name only with a piece it lists",
            file=series.file,
            fix="give the piece another name, or the series another name",
        )
    ]


def _findings_of(series: Series, pieces: Collection[str]) -> list[Finding]:
    if not series.entries:
        return [
            Finding(
                "series-empty",
                ATTENTION,
                f"the series `{series.name}` lists no piece",
                file=series.file,
                where="pieces",
                fix=f"add its pieces in reading order with {add_command(series.name)}, or "
                f"remove the file, which `pkit visual series compare` passes only where no "
                f"pinned entry was taken out of it",
                who=WHO,
            )
        ]
    found: list[Finding] = []
    first: dict[str, int] = {}
    for place, entry in enumerate(series.entries, 1):
        if entry.piece in first:
            found.append(_twice(series, entry.piece, first[entry.piece], place))
            continue
        first[entry.piece] = place
        if entry.piece not in pieces and entry.pin is None:
            found.append(_absent(series, entry, place))
    found.extend(_crowded(series))
    return found


def _twice(series: Series, piece: str, first: int, place: int) -> Finding:
    return Finding(
        "series-piece-twice",
        FAILS,
        f"the series `{series.name}` lists `{piece}` at {first} and again at {place}, and a "
        f"piece stands at one position",
        file=series.file,
        where=f"pieces#{place}",
        fix=f"take one `{piece}` out of `pieces`",
    )


def _absent(series: Series, entry: Entry, place: int) -> Finding:
    """The finding on an entry with no pin whose piece the location does not hold. A pinned
    one is the number a removed final piece left reserved, and no finding (DEC-085 points 4
    and 5)."""
    return Finding(
        "series-piece-missing",
        FAILS,
        f"the series `{series.name}` lists `{entry.piece}`, a piece the location does not hold",
        file=series.file,
        where=f"pieces#{place}",
        fix=f"take `{entry.piece}` out with {take_out_command(series.name, entry.piece)}, or, "
        f"where the piece was renamed, follow the rename with {rename_command(entry.piece)}",
    )


def _crowded(series: Series) -> list[Finding]:
    """A finding at each pin that a piece listed before it takes a number past, since the
    order leaves that piece no free number before the pin (DEC-085 points 4 and 5)."""
    found: list[Finding] = []
    for each in crowded(series.entries):
        shown = ", ".join(f"`{piece}`" for piece in each.pieces)
        found.append(
            Finding(
                "series-no-free-number",
                FAILS,
                f"the series `{series.name}` leaves {shown} no free number before the pin of "
                f"`{each.entry.piece}` at {each.entry.pin}",
                file=series.file,
                where=f"pieces#{each.place}",
                fix=f"put {shown} after `{each.entry.piece}`, with "
                + " and ".join(
                    move_command(series.name, piece, each.entry.piece) for piece in each.pieces
                ),
            )
        )
    return found


def _in_two(read: Sequence[Series]) -> list[Finding]:
    """A finding at each series past the first, in name order, that lists a piece another
    series lists, since a piece lies in one series at most (DEC-085 point 2)."""
    holders: dict[str, list[tuple[Series, int]]] = {}
    for series in read:
        seen: set[str] = set()
        for place, entry in enumerate(series.entries, 1):
            if entry.piece not in seen:
                seen.add(entry.piece)
                holders.setdefault(entry.piece, []).append((series, place))
    found: list[Finding] = []
    for piece, held in holders.items():
        first = held[0][0].name
        for series, place in held[1:]:
            found.append(
                Finding(
                    "series-piece-in-two",
                    FAILS,
                    f"the series `{series.name}` lists `{piece}`, which the series `{first}` "
                    f"lists too, and a piece lies in one series at most",
                    file=series.file,
                    where=f"pieces#{place}",
                    fix=f"take `{piece}` out of every series but one, as with "
                    f"{take_out_command(series.name, piece)}",
                )
            )
    return found


# --- reading ------------------------------------------------------------------------------------


def _read(root: Path, rel: str, name: str) -> Series | None:
    """The series at `rel`, or None where it cannot be read, is not bound to `series`, or is
    not of its shape, each of which another check reports."""
    try:
        data = read_yaml(root / rel)
    except ReadError:
        return None
    if binding_problem(data, KIND) is not None:
        return None
    return _parsed(name, rel, data)


def parse(name: str, rel: str, data: bytes) -> Series | None:
    """The series `name` whose file, at `rel`, holds `data`, as at a commit; None where its
    name breaks the shape, or the bytes cannot be read, are not bound to `series` or are not
    of its shape, as `read` reads a file on disk."""
    if not is_name(name):
        return None
    try:
        bound = load_bound(data, rel, KIND)
    except (ReadError, FileError):
        return None
    return _parsed(name, rel, bound)


def _parsed(name: str, rel: str, data: Mapping[str, Any]) -> Series | None:
    listed = data.get("pieces")
    if not isinstance(listed, list):
        return None
    entries = [_entry(each) for each in listed]
    if any(entry is None for entry in entries):
        return None
    return Series(name, rel, tuple(entry for entry in entries if entry is not None))


def _entry(given: Any) -> Entry | None:
    """An entry of `pieces`: a name, or a mapping of `piece` with a `pin`, a `shared: true`
    or both, the shapes the schema takes."""
    if is_name(given):
        return Entry(given)
    if not isinstance(given, Mapping) or "piece" not in given or not set(given) <= ENTRY_KEYS:
        return None
    piece, pin, shared = given["piece"], given.get("pin"), given.get("shared")
    if not is_name(piece) or (pin is None and shared is None):
        return None
    if pin is not None and (not isinstance(pin, int) or isinstance(pin, bool) or pin < 1):
        return None
    if shared is not None and shared is not True:
        return None
    return Entry(piece, pin, shared is True)
