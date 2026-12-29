"""The pins of the location's series, held to the final pieces' records of exports
(visual-communication DEC-085 points 4 and 5, DEC-017 point 2).

- **What a version carries** (`carried`): the series and the position the record of exports
  keeps for it, a number, or neither where it was made in no series. A final piece's files
  carry the position its version handed out was made under (`Final`).
- **The findings.** A pin is the position its own piece's version handed out carries, or the
  number a removed final piece left reserved, whose piece the location lacks. They fail: any
  other pin, such as one on a piece that is not final (`series-pin-differs`); a final piece
  whose version carries a position, listed with no pin or by no series
  (`series-final-unpinned`); a final piece whose version carries none, listed in a series
  (`series-final-no-position`); two pins with one number that are no pair at one number
  (`series-pin-shared`); and pins out of order along the list (`series-pins-out-of-order`).
  A *pair at one number*, two pins or more with one number that are each a final piece's
  own or a reserved number, fails on none of its entries, since only a merge or a hand edit
  gives one and its files went out under it (DEC-085 point 4). It asks for attention until
  each of its entries says `shared: true`, naming keeping both pins or undoing one of the
  two marks (`series-pin-shared-handed-out`), and then states a fact
  (`series-pin-shared-kept`). A `shared: true` on an entry that shares no pin with another
  asks for attention, naming its removal (`series-shared-alone`). Each fix names writing the
  pins back from the records of exports, with `pkit visual series write-pins`, where that
  mends it, and renaming the piece where it took a removed final piece's name.
- **What it leaves to others.** A piece whose state is final with no version handed out has
  no position to hold, so only a pin on it is found. A record that cannot be read, or keeps
  its version's series and position in another shape, is another check's, and its piece
  takes none of these findings.

Reads the location's files alone: each piece's own file and record of exports, and the series.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import copies, records
from _lib import series as sr
from _lib.findings import ATTENTION, FACT, FAILS, Finding
from _lib.names import is_name
from _lib.reading import ReadError, read_yaml


@dataclass(frozen=True)
class Carried:
    """The series and the position a version was made under, as its record of exports keeps
    them: both None for a version made in no series."""

    series: str | None = None
    position: int | None = None

    def said(self) -> str:
        """Where the version was made, in words."""
        if self.series is None:
            return "in no series"
        return f"at position {self.position} in the series `{self.series}`"


@dataclass(frozen=True)
class Final:
    """A final piece: the version its record of exports names as handed out, None where its
    state alone makes it final, and what that version carries."""

    version: int | None
    made: Carried


def carried(version: Mapping[str, Any]) -> Carried | None:
    """The series and the position the record of exports keeps for `version`, or None where
    it keeps them in no shape this reads: a series' name and a position from 1, both or
    neither (DEC-085 point 3)."""
    recorded = version.get("recorded")
    if not isinstance(recorded, Mapping):
        return Carried()
    named, position = recorded.get("series"), recorded.get("position")
    if named is None and position is None:
        return Carried()
    if (
        not is_name(named)
        or not isinstance(position, int)
        or isinstance(position, bool)
        or position < 1
    ):
        return None
    return Carried(named, position)


def why_final(root: Path, location: str, piece: str) -> str:
    """Why the location's piece `piece` is final, in words; empty where it is not
    (`copies.why_final`). A `piece.yaml` that cannot be read says nothing of its state, and
    its record of exports still may."""
    folder = root / location / copies.PIECES / piece
    try:
        data = read_yaml(folder / copies.PIECE_FILE)
    except ReadError:
        data = {}
    return copies.why_final(data if isinstance(data, Mapping) else {}, folder)


def finals(root: Path, location: str, pieces: Collection[str]) -> dict[str, Final | None]:
    """Each final piece of `pieces`, by name, with what its version handed out carries; None
    where its record of exports cannot be read so, which another check reports. A piece that
    is not final is not among them."""
    found: dict[str, Final | None] = {}
    for piece in pieces:
        if why_final(root, location, piece):
            found[piece] = _final(root / location / copies.PIECES / piece)
    return found


def _final(folder: Path) -> Final | None:
    try:
        number = copies.handed_out(folder)
        if number is None:
            return Final(None, Carried())
        record = records.read(folder / copies.EXPORTS_FILE, "exports")
    except records.RecordError:
        return None
    return final_of(record, number)


def final_of(record: Mapping[str, Any], number: int) -> Final | None:
    """A final piece whose version `number` is handed out, as `record`, its record of
    exports, keeps that version; None where it keeps no such version, or keeps its series and
    position in no shape `carried` reads."""
    versions = record.get("versions")
    version = next(
        (
            each
            for each in (versions if isinstance(versions, list) else [])
            if isinstance(each, Mapping) and each.get("version") == number
        ),
        None,
    )
    made = None if version is None else carried(version)
    return None if made is None else Final(number, made)


def left_as_listed(piece: str, final: Mapping[str, Final | None]) -> bool:
    """Whether writing the pins back leaves the entry of the location's piece `piece` as it
    is listed, `final` being what `finals` reads: a final piece whose record of exports cannot
    be read, or whose version handed out carries no position, gives no pin to put back, and
    none to take off."""
    if piece not in final:
        return False
    handed = final[piece]
    return handed is None or (handed.version is not None and handed.made.position is None)


# --- the findings -------------------------------------------------------------------------------


def findings(root: Path, location: str, pieces: Collection[str]) -> list[Finding]:
    """What the check finds of the pins of the location's series (DEC-085 point 5), `pieces`
    being the names of the pieces the location holds."""
    final = finals(root, location, pieces)
    found: list[Finding] = []
    listed: set[str] = set()
    for series in sr.read_all(root, location):
        for place, entry in enumerate(series.entries, 1):
            listed.add(entry.piece)
            if entry.piece in pieces:
                found.extend(_held_to_record(series, place, entry, final))
        found.extend(_shared(series, pieces, final))
        found.extend(_shared_alone(series))
        found.extend(_out_of_order(series))
    found.extend(_in_no_series(location, final, listed))
    return found


def _held_to_record(
    series: sr.Series, place: int, entry: sr.Entry, final: Mapping[str, Final | None]
) -> list[Finding]:
    """The finding on the entry at `place` of a piece the location holds, where its pin is
    not the position its version handed out carries."""
    piece, pin = entry.piece, entry.pin
    if piece not in final:
        if pin is None:
            return []
        why = (
            f"`{piece}` is not final, and only marking a piece final and writing the pins back "
            f"from the records of exports write a pin"
        )
        off = (
            f"take the pin off with {sr.write_pins_command(series.name)}, which lists it as "
            f"`{piece}`"
        )
        return [_differs(series, place, entry, why, off)]
    handed = final[piece]
    if handed is None:
        return []
    position = handed.made.position
    if handed.version is None:
        if pin is None:
            return []
        why = f"the final `{piece}` has no version handed out, so no file carries the number"
        return [
            _differs(
                series,
                place,
                entry,
                why,
                f"take the pin off with {sr.write_pins_command(series.name)}, which lists it as "
                f"`{piece}`, and name the version handed out with "
                f"`pkit visual mark-final {piece} <version>`, which writes its pin",
            )
        ]
    version = handed.version
    if position is None:
        out = (
            f"take `{piece}` out of `pieces` by hand: version {version} went out under names "
            f"that carry no position, so it joins no series, and no command takes a final "
            f"piece out. A copy taken up with {copies.take_up_command(piece)} may join"
        )
        if pin is None:
            return [
                Finding(
                    "series-final-no-position",
                    FAILS,
                    f"the series `{series.name}` lists the final `{piece}`, whose version "
                    f"{version} handed out carries no position",
                    file=series.file,
                    where=f"pieces#{place}",
                    fix=out,
                )
            ]
        why = f"version {version} of the final `{piece}`, handed out, carries no position"
        return [_differs(series, place, entry, why, out)]
    back = _write_back(series.name, piece, version, position)
    if pin is None:
        return [
            Finding(
                "series-final-unpinned",
                FAILS,
                f"the series `{series.name}` lists the final `{piece}` with no pin, though "
                f"version {version} handed out carries position {position}",
                file=series.file,
                where=f"pieces#{place}",
                fix=back,
            )
        ]
    if pin != position:
        why = f"version {version} of the final `{piece}`, handed out, carries {position}"
        return [_differs(series, place, entry, why, back)]
    return []


def _write_back(series: str, piece: str, version: int, position: int) -> str:
    """The fix that writes a final piece's pin back from its record of exports, in the series
    `series`, with the command that does it."""
    return (
        f"write the pin back from the record of exports, which gives version {version} "
        f"position {position}, with {sr.write_pins_command(series)}, which lists it as "
        f"`{{piece: {piece}, pin: {position}}}`"
    )


def _differs(series: sr.Series, place: int, entry: sr.Entry, why: str, fix: str) -> Finding:
    """The finding on a pin other than the position its own piece's version handed out
    carries. Its fix names renaming the piece too, since a person may have given it the name
    of a removed final piece, whose number the pin keeps (DEC-085 point 5)."""
    return Finding(
        "series-pin-differs",
        FAILS,
        f"the series `{series.name}` pins `{entry.piece}` at {entry.pin}, though {why}",
        file=series.file,
        where=f"pieces#{place}",
        fix=f"{fix}; or, where `{entry.piece}` took the name of a removed final piece, whose "
        f"number the pin keeps, give the piece's folder another name and leave the entry as it "
        f"is",
    )


def _own(entry: sr.Entry, pieces: Collection[str], final: Mapping[str, Final | None]) -> bool:
    """Whether `entry`'s pin is a number files went out under: a removed final piece's
    reserved number, or the position its final piece's version handed out carries."""
    if entry.piece not in pieces:
        return True
    handed = final.get(entry.piece)
    return handed is not None and handed.made.position == entry.pin


def _pinned_at(series: sr.Series) -> dict[int, list[tuple[int, sr.Entry]]]:
    """Each number `series` pins, with each entry pinned there and its place, from 1."""
    at: dict[int, list[tuple[int, sr.Entry]]] = defaultdict(list)
    for place, entry in enumerate(series.entries, 1):
        if entry.pin is not None:
            at[entry.pin].append((place, entry))
    return at


def _shared(
    series: sr.Series, pieces: Collection[str], final: Mapping[str, Final | None]
) -> list[Finding]:
    """A finding for each number two or more entries are pinned at, at the second of them.
    It fails, unless each pin at that number is one files went out under, a pair at one
    number, which fails on none of its entries (DEC-085 points 4 and 5)."""
    found: list[Finding] = []
    for pin, held in _pinned_at(series).items():
        if len(held) < 2:
            continue
        if all(_own(entry, pieces, final) for _, entry in held):
            found.append(_pair(series, pin, held, pieces))
            continue
        shown = " and ".join(f"`{entry.piece}`" for _, entry in held)
        found.append(
            Finding(
                "series-pin-shared",
                FAILS,
                f"the series `{series.name}` pins {shown} each at {pin}, and two pieces take one "
                f"position only where both went out under it",
                file=series.file,
                where=f"pieces#{held[1][0]}",
                fix=_shared_fix(series.name, [entry.piece for _, entry in held], final),
            )
        )
    return found


def _pair(
    series: sr.Series, pin: int, held: list[tuple[int, sr.Entry]], pieces: Collection[str]
) -> Finding:
    """The finding on a pair at one number: a fact where each of its entries says `shared:
    true`, a person's word that both pins are kept; else a call for attention, naming
    keeping both pins or undoing one of the two marks (DEC-085 points 4 and 5)."""
    shown = " and ".join(f"`{entry.piece}`" for _, entry in held)
    place = held[1][0]
    if all(entry.shared for _, entry in held):
        return Finding(
            "series-pin-shared-kept",
            FACT,
            f"the series `{series.name}` pins {shown} each at {pin}, a pair at one number "
            f"whose pins a person keeps, as each of its entries says `shared: true`",
            file=series.file,
            where=f"pieces#{place}",
        )
    held_both = all(entry.piece in pieces for _, entry in held)
    undo = (
        "; or undo one of the two marks in a change of its own, as a mark made in error is "
        "undone, and export that piece anew under the next free number: the default branch's "
        "history shows which mark landed second, which the check, reading one state, cannot "
        "tell. Undoing it takes that piece's files off the default branch, so a link to them "
        "breaks"
        if held_both
        else ", which is the way here, since a piece of the pair was removed and its mark has "
        "no piece left to undo it on"
    )
    return Finding(
        "series-pin-shared-handed-out",
        ATTENTION,
        f"the series `{series.name}` pins {shown} each at {pin}, a pair at one number whose "
        f"files each went out under it, as a merge past the comparison of a change may leave",
        file=series.file,
        where=f"pieces#{place}",
        fix=f"keep both pins, by writing `shared: true` by hand on each of the pair's entries in "
        f"`pieces`{undo}",
        who=sr.WHO,
    )


def _shared_alone(series: sr.Series) -> list[Finding]:
    """A finding at each entry that says `shared: true` and shares no pin with another
    entry: the word keeps a pair, and changes no position (DEC-085 points 4 and 5)."""
    at = _pinned_at(series)
    found: list[Finding] = []
    for place, entry in enumerate(series.entries, 1):
        if not entry.shared or (entry.pin is not None and len(at[entry.pin]) > 1):
            continue
        found.append(
            Finding(
                "series-shared-alone",
                ATTENTION,
                f"the series `{series.name}` says `shared: true` on `{entry.piece}`, which "
                f"shares no pin with another entry",
                file=series.file,
                where=f"pieces#{place}",
                fix="take `shared: true` off the entry, by hand in `pieces`: it keeps a pair at "
                "one number, and changes no position",
                who=sr.WHO,
            )
        )
    return found


def _shared_fix(series: str, sharing: list[str], final: Mapping[str, Final | None]) -> str:
    """The fix of two or more pins at one number, those of the pieces `sharing`. Writing the
    pins back mends them, unless it leaves one of their entries as it is listed, which is
    then mended first (`left_as_listed`)."""
    left = [piece for piece in dict.fromkeys(sharing) if left_as_listed(piece, final)]
    command = sr.write_pins_command(series)
    if not left:
        return (
            f"write the pins back from the records of exports, with {command}, which keeps the "
            f"pin of each final piece whose version handed out carries the number, and takes "
            f"the others off"
        )
    named = " and ".join(f"`{piece}`" for piece in left)
    return (
        f"mend the entry of {named} first, as the finding on it, or on its record of exports, "
        f"says, since {command} leaves it as it is listed; then run the check again"
    )


def _out_of_order(series: sr.Series) -> list[Finding]:
    """A finding at each pin lower than a pin listed before it, since positions grow along
    the list (DEC-085 point 4). Two pins at one number are not out of order."""
    found: list[Finding] = []
    for earlier, later in sr.out_of_order(series.entries):
        place = series.entries.index(later) + 1
        found.append(
            Finding(
                "series-pins-out-of-order",
                FAILS,
                f"the series `{series.name}` lists `{later.piece}`, pinned at {later.pin}, "
                f"after `{earlier.piece}`, pinned at {earlier.pin}, though positions grow "
                f"along the list",
                file=series.file,
                where=f"pieces#{place}",
                fix=f"put the pinned entries in the order of their pins, by hand in `pieces`, "
                f"such as `{later.piece}` before `{earlier.piece}`: each keeps its pin, so no "
                f"number moves",
            )
        )
    return found


def _in_no_series(
    location: str, final: Mapping[str, Final | None], listed: Collection[str]
) -> list[Finding]:
    """The finding on each final piece whose version carries a position, where no series
    lists it, at its record of exports."""
    found: list[Finding] = []
    for piece, handed in sorted(final.items()):
        if piece in listed or handed is None or handed.version is None:
            continue
        made = handed.made
        if made.series is None or made.position is None:
            continue
        found.append(
            Finding(
                "series-final-unpinned",
                FAILS,
                f"version {handed.version} of the final `{piece}`, handed out, carries "
                f"position {made.position}, and no series lists `{piece}`",
                file=f"{location}/{copies.PIECES}/{piece}/{copies.EXPORTS_FILE}",
                where=copies.HANDED_OUT_FIELD,
                fix=f"list `{piece}` by hand in a series at its place in the order, such as "
                f"`{made.series}`, which it went out from, then "
                f"{_write_back(made.series, piece, handed.version, made.position)}",
            )
        )
    return found
