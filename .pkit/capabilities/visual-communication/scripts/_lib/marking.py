"""Marking a piece final: the version handed out named, its lock put back, its files kept
with the piece, and its position pinned in its series (visual-communication DEC-017 points 1,
2 and 8, DEC-085 point 4).

- **It takes the version named, whatever changed since.** A file that went out is a fact, so
  no change of the piece stops the run, and the piece is read from its own file alone
  (`pipeline.read_piece_file`). What refuses is what keeps the version from being read: a
  fingerprint that gives no lock, or a file of the version that is missing or differs.
- **It puts back the lock,** read from the version's fingerprint (`current_copy.version_lock`),
  whatever lock the piece holds, a published piece's included, and only the lock.
- **It says what else changed** (`Planned.changed`), reading "changed" as an export's reading
  does (DEC-016 point 1), with the lock put back and the state as it stood, so neither of the
  run's own writes counts. A version made before that reading read a file whole, and the run
  says which (`Planned.read_whole`). It names each number or date the version let through,
  and each element of a switching file it let through, and stops on none
  (`Planned.let_through`, `Planned.differing`, DEC-017 point 1): nothing mends a file that
  went out.
- **A lock that no longer holds refuses nothing.** The run says what the check will find of
  it (`Planned.lock_faults`), read as the check reads a final piece's, and goes on.
- **A lock of another brand.** Where the lock put back names another brand than the lock it
  replaces, the run names what does not follow that brand (`Planned.rebranded`, DEC-025 point
  8). It reads the piece's content as it lies, under that brand, and where no scene can be
  computed, says why and stops nothing.
- **One version, whole.** Every file of the version moves from the clone's local folder into
  the piece's `handed-out/`, under the name it carries. It moves from the folder its run
  wrote it into, the series' where the record keeps the series the version was made under,
  whatever series the piece lies in now (`exports.folder_of`, DEC-085 point 3). One field of
  the record of exports names the version, at the record's end, so two branches that mark two
  versions conflict on merge. A piece with a version handed out refuses a second.
- **A current copy stays.** The run says so where the version named did not write it.
- **The pin.** The version's files carry the position it was made under, which the record of
  exports keeps with its series. Where it differs from the position the piece takes today, a
  number, or none where it lies in no series, the run refuses and names the export that
  makes the version anew. Only the position compares, never the series (DEC-085 point 4):
  the files carry the number alone, so a version made at 2 in one series is pinned at 2 in
  the series the piece lies in today. Positions compare as numbers, so a version made as
  `05` passes once the series has widened past 99. It refuses too while a series that
  lists the piece fails the check (`series_standing`). Otherwise it writes that position
  into the series as the piece's pin (`series_writing.pin`), so no position moves.
- **Refused before any write.** Everything that can refuse is checked by `plan`.
- **Written as one change** (`write`): the files, then `piece.yaml`, then the record, then the
  series. Where a write fails, every file is put back as it was before the run, or each it
  could not put back is named, so a final piece never stands without its pin. In the piece's
  own file only `state` and `lock` change, in the record only its last line is new, and in
  the series only `pieces`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import (
    asset_inputs,
    checks,
    copies,
    current_copy,
    exports,
    fingerprint,
    rebranding,
    records,
    series_pins,
    series_standing,
    tokens,
)
from _lib import pipeline as pl
from _lib import series_writing as sw
from _lib.env import MissingFont
from _lib.files import Change
from _lib.fingerprint import HANDED_OUT
from _lib.libraries import Held
from _lib.names import name_problem
from _lib.reading import sha256


@dataclass(frozen=True)
class Planned:
    """A mark checked and not yet written: the version's number and its lock; the name of each
    of its files, and the folder of the clone's local folder they lie in; the bytes of
    `piece.yaml`, None where it stays as it is, and of the record of exports; each input that
    still does not verify; each file the version read whole, of those an export now reads in
    part; what no longer holds of the lock, a line each; the version that wrote the piece's
    current copy, where another did; each number or date the version let through, in words;
    where the lock put back names another brand, what does not follow it, a line each; each
    element of a switching file the version let through, in words; and the series file that
    takes the piece's pin, None where the version carries no position."""

    piece: pl.Piece
    number: int
    lock: dict[str, str]
    files: tuple[str, ...]
    local: Path
    piece_file: bytes | None
    record: bytes
    changed: tuple[str, ...]
    read_whole: tuple[str, ...]
    lock_faults: tuple[str, ...]
    copy_writer: int | None
    let_through: tuple[str, ...]
    rebranded: tuple[str, ...] = ()
    differing: tuple[str, ...] = ()
    pin: sw.Planned | None = None


def plan(piece: pl.Piece, held: Held, number: int) -> Planned:
    """The mark of the version `number` of `piece`, read from its own file alone, every file it
    writes checked. Raises Refused, naming what stops it, so `write` refuses nothing."""
    record = _record(piece)
    versions = exports.recorded_versions(piece, record)
    version = _version(piece, versions, number)
    lock = _lock(piece, version)
    local = _local(piece, version)
    pin = _pin(piece, version)
    files = _files(piece, version, local)
    folder = piece.folder / HANDED_OUT
    if folder.exists() or folder.is_symlink():
        raise pl.Refused(
            f"{piece.file(HANDED_OUT)} lies in the piece's folder, though no version is handed "
            f"out, and the version's files go there: move it"
        )
    before = (piece.folder / pl.PIECE_FILE).read_bytes()
    locked = pl.locked(piece, lock) or before
    marked = _marked(piece, locked)
    planned = Planned(
        piece,
        number,
        lock,
        files,
        local,
        None if marked == before else marked,
        _record_with(piece, number),
        tuple(_changed(piece, held, lock, version["fingerprint"], locked)),
        tuple(fingerprint.read_whole(version["fingerprint"])),
        tuple(_lock_faults(piece, held, lock)),
        _copy_writer(piece, record, number),
        tuple(current_copy.let_through_said(each) for each in current_copy.let_through(version)),
        _rebranded(piece, held, lock),
        tuple(current_copy.differing_said(each) for each in current_copy.differing(version)),
        pin,
    )
    _writable(planned)
    return planned


def _local(piece: pl.Piece, version: Mapping[str, Any]) -> Path:
    """The folder of the clone's local folder that `version`'s files lie in, the one its run
    wrote them into: the series' where the record keeps the series it was made under
    (`exports.folder_of`). Raises Refused where the record names that series by no series'
    name, since the folder lies under it."""
    recorded = version.get("recorded")
    named = recorded.get("series") if isinstance(recorded, Mapping) else None
    problem = None if named is None else name_problem(named, "a series'")
    if problem is not None:
        raise pl.Refused(
            f"{piece.file(pl.EXPORTS_FILE)} names `{named}` as the series of version "
            f"{version['version']}, which is not a series' name: {problem}. Mend it, or name "
            f"another version"
        )
    return piece.root / exports.FOLDER / exports.folder_of(piece.name, named)


def _pin(piece: pl.Piece, version: Mapping[str, Any]) -> sw.Planned | None:
    """The series file that takes the piece's pin, the position `version` carries; None where
    it carries none. Raises Refused where the position it was made under differs from the one
    the piece takes today, whatever series each lies in, since the files carry the number
    alone; or a series that lists the piece fails the check, or the series cannot take the
    pin (DEC-085 point 4)."""
    made = series_pins.carried(version)
    number = version["version"]
    if made is None:
        raise pl.Refused(
            f"{piece.file(pl.EXPORTS_FILE)} keeps the series and the position of version "
            f"{number} in no shape it reads: mend it, or name another version"
        )
    today = series_standing.position(piece)
    now = series_pins.Carried()
    if today is not None:
        now = series_pins.Carried(today.series, today.number)
    if made.position != now.position:
        raise pl.Refused(
            f"version {number} of `{piece.name}` was made {made.said()}, and `{piece.name}` "
            f"stands {now.said()} today, so its files would not carry its pin: run "
            f"`pkit visual export {piece.name}`, which makes the version anew, and mark that one"
        )
    if today is None:
        return None
    try:
        return sw.pin(sw.Held.read(piece.root, piece.location), today.series, piece.name)
    except sw.SeriesRefused as exc:
        raise pl.Refused(str(exc)) from exc


def write(planned: Planned, change: Change) -> None:
    """Write a planned mark as the next steps of `change`, and take it: the version's files
    into their folder, then each removed from the clone's local folder, then `piece.yaml`, then
    the record, then the series that takes the pin. Raises WriteFailed where a write fails,
    every file then as it was before the run, or named."""
    piece = planned.piece
    local = {name: planned.local / name for name in planned.files}
    change.add_folder(piece.folder / HANDED_OUT, local)
    for path in local.values():
        change.remove(path)
    if planned.piece_file is not None:
        change.write(piece.folder / pl.PIECE_FILE, planned.piece_file)
    change.write(piece.folder / pl.EXPORTS_FILE, planned.record)
    if planned.pin is not None:
        sw.stage([planned.pin], change)
    change.commit()


def report(planned: Planned, held: Held) -> list[str]:
    """What a mark says, a line each: each file kept, the lock put back, what does not follow
    its brand where it names another, what else changed, each text and each element of a
    switching file let through, what no longer holds of the lock, the current copy, the pin
    written, and the version recorded. `held` names each version the lock puts back by its
    place too."""
    piece, number = planned.piece, planned.number
    locked = held.lock_said(planned.lock)
    said = [f"handed out: {piece.file(f'{HANDED_OUT}/{name}')}" for name in planned.files]
    said.append(f"lock of version {number} put back: {locked}")
    said.extend(planned.rebranded)
    said.extend(f"changed since version {number}: {change}" for change in planned.changed)
    said.extend(
        f"read whole: version {number} read `{file}` whole, made before an export left fields "
        f"out of it, so a pin or a change of state reads as a change"
        for file in planned.read_whole
    )
    said.extend(
        f"let through: version {number} shows {text}, which does not fit, and no check judges "
        f"it once the piece is final"
        for text in planned.let_through
    )
    said.extend(
        f"let through: version {number}'s switching file paints {element} otherwise than the "
        f"SVG renderer's file of that combination, and no check judges it once the piece is final"
        for element in planned.differing
    )
    said.extend(planned.lock_faults)
    if planned.copy_writer is not None:
        said.append(
            f"current copy: version {planned.copy_writer} wrote it, not version {number}. It "
            f"stays, a page goes on showing it, and no export mends it"
        )
    commit = "commit the piece's folder, which holds its files"
    if planned.pin is not None:
        said.append(f"pinned: wrote {planned.pin.series.file}: {planned.pin.did}")
        commit = f"{commit}, and {planned.pin.series.file}"
    said.append(
        f"final: `{piece.name}`, version {number} named as handed out in "
        f"{piece.file(pl.EXPORTS_FILE)}: {commit}"
    )
    return said


def _record(piece: pl.Piece) -> dict[str, Any]:
    """What the piece's `exports.yaml` holds, nothing where it is absent. Raises Refused where
    it cannot be read, or names a version handed out already: a piece holds one lock."""
    try:
        kept = copies.handed_out(piece.folder)
    except records.RecordError as exc:
        raise pl.Refused(f"{exc}: mend it, then name the version") from exc
    if kept is not None:
        raise pl.Refused(
            f"{piece.file(pl.EXPORTS_FILE)} names version {kept} as handed out, and a piece holds "
            f"one: for new work, run {copies.take_up_command(piece.name)}, which takes it up "
            f"again as a new draft. A mark made in error is undone by reverting its change"
        )
    return exports.recorded(piece)


def _version(
    piece: pl.Piece, versions: Sequence[Mapping[str, Any]], number: int
) -> Mapping[str, Any]:
    """What the record keeps of the version `number`. Raises Refused where it keeps none."""
    version = next((each for each in versions if each["version"] == number), None)
    if version is None:
        held = ", ".join(str(each["version"]) for each in versions) or "none"
        raise pl.Refused(
            f"{piece.file(pl.EXPORTS_FILE)} records no version {number}: it holds {held}"
        )
    return version


def _lock(piece: pl.Piece, version: Mapping[str, Any]) -> dict[str, str]:
    """The lock `version` was made under. Raises Refused where its fingerprint is missing, or
    no longer matches its own inputs, naming the record."""
    try:
        return current_copy.version_lock(version)
    except fingerprint.UnreadableFingerprint as exc:
        raise pl.Refused(
            f"{piece.file(pl.EXPORTS_FILE)} gives no lock of version {version['version']}: {exc}. "
            f"Mend it, or name another version"
        ) from exc


def _files(piece: pl.Piece, version: Mapping[str, Any], folder: Path) -> tuple[str, ...]:
    """The name of each file of `version`. Raises Refused, naming each, where a file is missing
    from `folder`, the folder of the clone's local folder they lie in, or its hash differs from
    the record's: a version is marked where its files lie as they were made."""
    held = version.get("files")
    if not isinstance(held, Mapping) or not held:
        raise pl.Refused(
            f"{piece.file(pl.EXPORTS_FILE)} names no file of version {version['version']}"
        )
    faults = []
    for name, hashed in held.items():
        shown = f"{exports.FOLDER}/{folder.name}/{name}"
        if "/" in name or name in (".", ".."):
            faults.append(f"`{name}` names no file of that folder")
        elif not (folder / name).is_file():
            faults.append(f"{shown} is missing")
        elif sha256((folder / name).read_bytes()) != hashed:
            faults.append(f"{shown} differs from the hash the record keeps")
    if faults:
        raise pl.Refused(
            f"version {version['version']} of `{piece.name}` cannot be marked, since each of its "
            f"files must lie in this clone as it was made: {'; '.join(faults)}"
        )
    return tuple(held)


def _marked(piece: pl.Piece, locked: bytes) -> bytes:
    """The bytes of `piece.yaml`, `locked` once its lock is put back, with its state final.
    Raises Refused where its text cannot take that state."""
    if piece.state == copies.FINAL:
        return locked
    try:
        text = records.with_value(locked.decode("utf-8"), [], "state", copies.FINAL, each="field")
    except records.RecordError as exc:
        raise pl.Refused(
            f"{piece.file(pl.PIECE_FILE)} cannot take the state `{copies.FINAL}` as text: {exc}"
        ) from exc
    return text.encode("utf-8")


def _record_with(piece: pl.Piece, number: int) -> bytes:
    """The bytes of `exports.yaml` once its last line names the version handed out. Raises
    Refused where its text cannot take it."""
    text = (piece.folder / pl.EXPORTS_FILE).read_bytes().decode("utf-8")
    try:
        marked = records.with_entry(text, [], copies.HANDED_OUT_FIELD, number, each="field")
    except records.RecordError as exc:
        raise pl.Refused(
            f"{piece.file(pl.EXPORTS_FILE)} cannot name the version handed out as text: {exc}"
        ) from exc
    return marked.encode("utf-8")


def _changed(
    piece: pl.Piece, held: Held, lock: Mapping[str, str], kept: Mapping[str, Any], locked: bytes
) -> list[str]:
    """Each input of the fingerprint `kept` that does not verify with the lock put back and
    `piece.yaml` as `locked` holds it, its state as it stood: a version that read the whole
    file read that too."""
    fonts = pl.recorded_fonts(piece.root, piece.location, kept)
    shown = asset_inputs.recorded(piece.root, piece.location, kept)
    sources = pl.findings_key_sources(piece.root, held, piece, lock, fonts, shown)
    written = {piece.folder / pl.PIECE_FILE: locked}
    return fingerprint.verify(kept, "export", said=held.said, **sources, written=written)


def _lock_faults(piece: pl.Piece, held: Held, lock: Mapping[str, str]) -> list[str]:
    """What the check will find of the lock put back on the piece once it is final, a line
    each (DEC-017 point 2)."""
    data = {**piece.data, "lock": dict(lock), "state": copies.FINAL}
    marked = pl.Piece(piece.root, piece.location, piece.name, data, {})
    found = [*checks.lock_findings(held, marked), *checks.changed_versions(held, lock)]
    return [f"{each.level}: {checks.place(each)}: {checks.said(each)}" for each in found]


def _rebranded(piece: pl.Piece, held: Held, lock: Mapping[str, str]) -> tuple[str, ...]:
    """What the lock put back says where it names another brand than the lock the piece holds
    (DEC-025 point 8): what the scenes under it show that does not follow that brand, a line
    each. They read the piece's content as it lies, under the brand the lock names, since the
    run puts back the lock alone. Where they cannot be computed, it says why."""
    brands = rebranding.moved(held, piece.lock, lock)
    if brands is None:
        return ()
    was, now = (held.said(brand) for brand in brands)
    try:
        read = pl.read_piece(piece.root, piece.location, piece.name)
        under = pl.Piece(
            read.root, read.location, read.name, {**read.data, "brand": brands[1]}, read.contents
        )
        results = pl.Project(under, lock, held).scenes(facts=under.stand_ins)
    except (pl.Refused, tokens.TokenError, MissingFont) as exc:
        return tuple(rebranding.said(was, now, (), why=str(exc)))
    return tuple(rebranding.said(was, now, rebranding.unfollowed(results)))


def _copy_writer(piece: pl.Piece, record: Mapping[str, Any], number: int) -> int | None:
    """The version that wrote the piece's own current copy, where another than `number` did."""
    copy = current_copy.own(piece, record)
    return None if copy is None or copy["version"] == number else copy["version"]


def _writable(planned: Planned) -> None:
    """Raise Refused where a planned mark could not be written: a file it writes or removes is
    reached through a link."""
    piece = planned.piece
    for path in (
        *(piece.folder / HANDED_OUT / name for name in planned.files),
        *(planned.local / name for name in planned.files),
        piece.folder / pl.PIECE_FILE,
        piece.folder / pl.EXPORTS_FILE,
        *(() if planned.pin is None else (piece.root / planned.pin.series.file,)),
    ):
        pl.writable(piece.root, path)
