"""Numbered exports of a piece, and their record (visual-communication DEC-006 point 7,
DEC-018 points 1 to 4).

- **What a run makes.** Each format the piece declares under `exports`, in each of its
  languages and each combination of modes it names, drawn from the scene of its key over
  the size axes by the renderer of that format (`RENDERERS`). `svg` makes one file for
  each page, language and combination; `pdf` one file for each language and combination,
  which holds every page in order (`DOCUMENTS`). `html` makes one file for each language
  and each set of combinations that share a file, which holds every page in order: those
  that differ only in modes a reader's signal names, or in sizes a window's width tells
  apart, as the HTML renderer's declaration names both (`shared_files.files_of`, DEC-023
  point 1, DEC-102 point 1). A combination whose value mode no signal names, or of any other
  size, takes a file of its own. `svg-modes` makes one
  switching file for each page, language and set of combinations that share one, grouped
  by the SVG renderer's pairs alike (DEC-018 points 1 and 2). A piece with no page in one
  of its languages is refused.
- **Formats a piece cannot take** (`same_names`, `unpaired`). `svg-modes` and `svg` write
  files of one name, so a piece that names both is refused. So is one in `svg-modes` whose
  combinations differ in a value axis's mode of no pair the format reads, since no file of
  it could hold both (DEC-018 points 2 and 4). The check fails both.
- **A switching file matches the one-key file** (`Differing`). Each switching file, read in
  each combination it holds, is held to the file `svg` would draw of that combination,
  element by element, with no browser (`switching.differences`). A difference stops the run,
  naming the element, unless the person names that element to let it through; the record
  keeps each element let through. An element named that differs nowhere is said.
- **A number for each run.** Version `N` is one more than the highest the piece's
  `exports.yaml` records or a file of the piece carries in any folder of the clone's local
  exports folder, whatever position it carries (`next_number`), shared by every file the
  run makes; each file is named `<piece>.v<N>.<language>.<key>.<format>`, and a file of one
  page of a piece of more than one page adds the page's number, from 1:
  `<piece>.v<N>.<language>.<key>.<n>.<format>`. A file that holds several combinations
  takes the first key it serves, in key order (DEC-004 point 3). The files lie in the
  clone's local exports folder, never committed; no export overwrites another, and a file
  a failed run left there refuses no later run.
- **A piece in a series** (DEC-085 point 3). Each file's name carries the piece's position
  before it, `<position>-<piece>.v<N>.…`, and the version's files lie in the folder named
  by the series, which its pieces share; a piece in no series keeps a folder of its own and
  its names. The position is the series' when the run plans, and the record keeps the
  series and the position as a number. A run refuses while a series that lists the piece
  fails the check, naming each finding (`series_standing`). The series file is no input of
  the fingerprint, so a change of order makes nothing stale.
- **What a preview fills** (`preview_filling`). The facts of the next export on this clone:
  its next number and the date of the run. A final piece, which takes no export, and a
  record of exports that cannot be read give none, so those take the stand-ins and say why
  (DEC-016 point 5).
- **No stale output.** A run stops on a produced picture whose record no longer verifies,
  naming what changed, unless the person names it to be used as it is; it stops on a
  picture that is missing whatever is named, and on a picture file a drawn image shows that
  is missing or cannot be read, the piece's or a library's (DEC-025 point 9). Naming an
  output the piece does not declare is refused; one that is not stale is used as it is, and
  the command says so.
- **What an export fills** (`FILLED`). One number and one date, those its record keeps, in
  every file of the version: its number, and the date of the time it records. The scenes
  it draws are computed again with them, where a scene shows either (DEC-016 point 5). The
  scenes the findings rest on keep the stand-ins (`Planned.results`), and the fingerprint
  reads none of these facts, so a new number makes nothing stale.
- **No number or date that overflows** (`overflows`). The run measures, in the scenes it
  draws, each element that shows a fact it fills, and each component around it, as the
  check does, from a font file. It stops on a text that overflows its width, and on a
  component that gets less than it asks for, naming the fact, its text and the element,
  whether or not the stand-in overflowed too, and in any library (DEC-016 point 6). A
  person names the fact to use its text as it is; a fact nobody named still stops, and
  the record keeps each text let through. An overflow measured from a table or by an
  estimate stops nothing, and the run says it. The language and the state come from
  files, which the check measures as they stand, so naming either is refused.
- **The record.** `exports.yaml` keeps, for each version, the fingerprint of every file
  its scenes were computed from and of the formats it made (form 1), the hash of each file
  it made, and what is only recorded: when, the piece's state, the capability's release,
  the renderers' versions, each produced output the scenes used with the version used
  (the `value` of its record's fingerprint, by which the check knows it), those used
  while stale (DEC-006 point 7), each number or date let through, where one was, and
  each element of a switching file let through, where one was.
- **The current copy.** A published piece's run also makes a copy of each file of the
  version, in its folder or at the place it names, and the record names the version that
  wrote it (`current_copy`). Each file keeps the piece's position where the piece's top,
  read under the run's lock, declares that its copy carries it (`layout.carries_position`),
  so a change of order, a piece put into a series or taken out, a widening of the
  positions, or a top or a lock that changes the declaration renames the copy (DEC-085
  point 3). The run names each file of the last copy it left behind. A piece in any other
  state writes none, and the record keeps what it named. `plan` refuses an entry the
  schema refuses, in every state, so no run writes it back. What stops an export a person
  runs on a lock that differs from the copy's lies in `export.py`, outside `plan` and
  `add`, since a run that proposes a move of the lock shares these.
- **Refused before any write.** Everything that can refuse a run, a file reached through
  a link included, is checked by `plan`, so a refused run writes nothing.
- **Written as one change.** The files, the current copy, then the record (`write`): where
  a write fails, every file is put back as it was before the run, the files the run wrote
  removed, or each it could not put back is named. A run that writes more in that change
  adds the export to it (`add`), and takes it itself.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _lib import (
    current_copy,
    drawing_outputs,
    fingerprint,
    framing,
    layout,
    records,
    series,
    series_standing,
    shown_drawings,
    switching,
)
from _lib import pipeline as pl
from _lib.env import MissingFont, UnreadableComponent
from _lib.files import Change
from _lib.libraries import Held, installed_release
from _lib.plugins import seam
from _lib.reading import is_sha256, sha256
from _lib.root import LOCAL
from _lib.scene import Element, Scene, SceneResult
from _lib.text import MEASURED

#: The renderer that draws each format a piece may export in format 1.
RENDERERS = {"svg": "svg", "svg-modes": "svg", "pdf": "pdf", "html": "html"}

#: Each format of switching files, with the format of its renderer's one-key file, which it
#: is held to, element by element, and whose files take the same names (DEC-018 points 1
#: and 2).
SWITCHING = {"svg-modes": "svg"}

#: The formats whose file holds every page of a scene, in order: one file for each
#: language and each set of combinations its renderer holds in one file, one combination
#: where it holds no modes. Every other format makes one file for each page.
DOCUMENTS = frozenset({"pdf", "html"})

#: Where each piece's exports lie, relative to the project root: a folder of each piece's
#: own, or of each series, which its pieces share (DEC-085 point 3).
FOLDER = f"{LOCAL}/exports"

#: The facts an export fills that no file holds, so it measures their text where it fills
#: them: those a stand-in takes the place of in every other scene (DEC-016 points 5 and 6).
FILLED = tuple(layout.STAND_INS)

#: The scene's findings by which a fact's text does not fit: a text wider than its width,
#: and a component that gets less than it asks for (DEC-005 point 14).
OVERFLOWS = "text-overflow"
GETS_LESS = "gets-less"

#: The comment that opens the record, a line each.
HEADER = (
    "The record of the piece's exports (visual-communication DEC-006 point 7): each",
    "numbered export, the fingerprint of what it was made from, each file it made with its",
    "hash, and what is only recorded. `pkit visual export` rewrites it; commit it.",
)


@dataclass(frozen=True)
class Overflow:
    """A fact an export fills whose text does not fit (DEC-016 point 6): the fact, its text,
    and the element a scene finds it at, either the text, which overflows its width, or a
    component around it that gets less than it asks for, as `short` says. `component` is
    the component that element lies in, and `version` that component's library version,
    empty for the piece's own. `measured` says whether each run of the text is measured
    from a font file, and not from a table or by an estimate."""

    fact: str
    text: str
    element: str
    component: str
    version: str
    short: bool
    measured: bool

    @property
    def said(self) -> str:
        """The overflow in words: the fact, its text, the element, its component, and why."""
        why = "gets less than it asks for" if self.short else "overflows its width"
        return (
            f"`{self.fact}` as `{self.text}` at `{self.element}` in `{self.component}`, which {why}"
        )

    @property
    def entry(self) -> dict[str, Any]:
        """What the record of exports keeps of the text once a person lets it through: the
        fact, the text, the element and its component, with the component's library version
        where it lies in a library."""
        kept = {
            "fact": self.fact,
            "text": self.text,
            "element": self.element,
            "component": self.component,
        }
        if self.version:
            kept["version"] = self.version
        return kept


@dataclass(frozen=True)
class Differing:
    """An element of a switching file that paints a combination it holds otherwise than its
    renderer's file of that combination (DEC-018 point 1): the file, the combination's key,
    the element's trace id, and what differs."""

    file: str
    key: str
    element: str
    why: str

    @property
    def said(self) -> str:
        """The difference in words: the element, the file, the key, and what differs."""
        return f"`{self.element}` of `{self.file}` in `{self.key}`: {self.why}"

    @property
    def entry(self) -> dict[str, str]:
        """What the record of exports keeps of the element once a person lets it through: the
        file, the key and the element."""
        return {"file": self.file, "key": self.key, "element": self.element}


@dataclass(frozen=True)
class Planned:
    """An export computed and not yet written: its number, each file's name and bytes, the
    record's versions with the new one last, the produced outputs used while stale, those
    named to be used while stale that were not, the current copy it writes, if any, what
    the record held of one before the run, the piece's own among it, where it writes one,
    and the scenes with the stand-ins, which the findings rest on (DEC-016 point 5). Then
    what it filled its facts with, each text it let through, each overflow measured
    otherwise than from a font file, and each fact named to be let through that did not
    overflow. Then each element of a switching file it let through, and each element named
    to be let through that differs nowhere (DEC-018 point 1). Last, the position the piece
    takes in its series, None for a piece in no series (DEC-085 point 3)."""

    piece: pl.Piece
    number: int
    files: dict[str, bytes]
    versions: list[dict[str, Any]]
    used_stale: list[str]
    not_stale: list[str]
    copy: current_copy.Copy | None
    kept_copy: Mapping[str, Any] | None
    own_copy: Mapping[str, Any] | None
    results: Sequence[tuple[str, SceneResult]]
    facts: layout.Facts
    let_through: tuple[Overflow, ...]
    estimated: tuple[Overflow, ...]
    not_overflowing: tuple[str, ...]
    differing: tuple[Differing, ...] = ()
    not_differing: tuple[str, ...] = ()
    position: series.Position | None = None

    @property
    def folder(self) -> Path:
        """The folder the version's files lie in."""
        return self.piece.root / FOLDER / self.folder_name

    @property
    def folder_name(self) -> str:
        """The name of that folder within the exports folder (`folder_of`)."""
        return folder_of(self.piece.name, None if self.position is None else self.position.series)

    @property
    def named_copy(self) -> Mapping[str, Any] | None:
        """What the record names of a current copy once this export is written."""
        return self.kept_copy if self.copy is None else self.copy.entry

    @property
    def left_behind(self) -> list[str]:
        """Each file of the last current copy this export leaves where it lies."""
        return current_copy.left_behind(self.piece, self.own_copy, self.copy)


def folder_of(piece: str, series_name: str | None) -> str:
    """The name of the folder within the exports folder that a version of `piece` lies in:
    the series' where the version was made in the series `series_name`, else the piece's own.
    A version's files stay where its run wrote them, so a command that reads them later names
    the series its record keeps, never the piece's series now (DEC-085 point 3)."""
    return piece if series_name is None else series_name


def file_name(
    piece: str,
    number: int,
    language: str,
    key: str,
    form: str,
    page: int | None = None,
    position: series.Position | None = None,
) -> str:
    """An exported file's name: the piece, the version, the language, the combination's
    key and the format's `extension`, with the page's number before it where `page` names
    one, as for the file of each page of a piece of more than one page. A file that holds
    every page, as a PDF or a page file does, names none. A file that holds several
    combinations names the first it serves. A piece in a series puts the text of its
    `position` before its name, such as `01-` (DEC-085 point 3)."""
    numbered = "" if page is None else f".{page}"
    placed = "" if position is None else f"{position.text}-"
    return f"{placed}{piece}.{version_text(number)}.{language}.{key}{numbered}.{extension(form)}"


def extension(form: str) -> str:
    """The extension of a file of the format `form`: its own name, but for a format of
    switching files, which takes its one-key format's, so the word and the extension part
    (DEC-018 point 1)."""
    return SWITCHING.get(form, form)


def formats_said() -> str:
    """Each format a piece may export in, in words: `svg`, `svg-modes`, `pdf` or `html`."""
    named = [f"`{form}`" for form in RENDERERS]
    return f"{', '.join(named[:-1])} or {named[-1]}"


def recorded(piece: pl.Piece) -> dict[str, Any]:
    """What the piece's `exports.yaml` holds; nothing where it is absent. Raises Refused
    when it cannot be read."""
    path = piece.folder / pl.EXPORTS_FILE
    if not path.is_file():
        return {}
    try:
        return records.read(path, "exports")
    except records.RecordError as exc:
        raise pl.Refused(f"{exc}: mend it before the next export") from exc


def recorded_versions(piece: pl.Piece, record: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The versions `record`, what the piece's `exports.yaml` holds (`recorded`), keeps;
    none where it is absent. Raises Refused when it keeps no list of them."""
    if not record:
        return []
    versions = record.get("versions")
    if not isinstance(versions, list) or not all(
        isinstance(entry, Mapping) and isinstance(entry.get("version"), int) for entry in versions
    ):
        raise pl.Refused(f"{piece.file(pl.EXPORTS_FILE)} keeps no list of numbered versions")
    return [dict(entry) for entry in versions]


def stale_outputs(
    project: pl.Project,
    drawings: Mapping[str, shown_drawings.Pictured],
    held: Held | None = None,
) -> dict[str, list[str]]:
    """Each produced picture the piece's scenes read whose record no longer verifies, with
    what changed (DEC-006 point 5): its fingerprint, worked out again from the current
    files under its form by the producer's framing, and every combination the piece names
    that the record maps to no variant. The framing reads under the project's lock, whatever
    the piece's file holds. `drawings` holds each drawing the scenes show, whose picture's
    inputs the component that shows it declares. `held`, where it is given, is what it reads the
    library versions from (`framing.plan`)."""
    piece = project.piece
    stale: dict[str, list[str]] = {}
    for output in sorted(project.env.records):
        record = project.env.records[output]
        try:
            if output in drawings:
                current = drawing_outputs.plan(project, drawings[output])
            else:
                current = framing.plan(
                    piece.root, piece.location, piece.name, output, held, project.lock
                )
        except framing.Refused as exc:
            stale[output] = [str(exc)]
            continue
        kept = record.get("fingerprint")
        changes = (
            fingerprint.verify(kept, current.kind, **current.sources)
            if isinstance(kept, Mapping)
            else ["the record keeps no fingerprint"]
        )
        mapped = record.get("combinations") or {}
        changes += [
            f"the combination `{key}` has no variant" for key in project.keys if key not in mapped
        ]
        if changes:
            stale[output] = changes
    return stale


def plan(
    project: pl.Project,
    *,
    use_stale: Sequence[str] = (),
    use_overflowing: Sequence[str] = (),
    use_differing: Sequence[str] = (),
    now: datetime | None = None,
    written: Mapping[Path, bytes] | None = None,
    way_past_missing: Callable[[Mapping[str, str], Collection[str]], str] | None = None,
    way_past_stale: Callable[[Collection[str]], str] | None = None,
    way_past_overflow: Callable[[Collection[str]], str] | None = None,
    way_past_differing: Callable[[Collection[str]], str] | None = None,
) -> Planned:
    """The next export of the project's piece, computed: every file drawn, the record's
    new version written out, and every file it writes checked. `use_overflowing` names each
    fact whose text the run uses as it is, though it overflows, and `use_differing` each
    element of a switching file it writes as it is, though it differs from the one-key file.
    `now` is the time the record keeps, whose date the files show, by default this run's.
    `written` gives the bytes of each file the same change writes before it, such as
    `piece.yaml` with its lock moved, which the fingerprint reads in place of the file.
    `way_past_missing` says, from the lock the run takes and every picture missing, the way
    past them, and `way_past_stale`, `way_past_overflow` and `way_past_differing` say, from
    every output stale, every fact that overflows or every element that differs, the way past
    it, where a run takes another than an export's. Raises Refused, naming what stops it, so `write`
    refuses nothing."""
    piece = project.piece
    if not piece.exports:
        raise pl.Refused(
            f"{piece.file(pl.PIECE_FILE)} declares no format under `exports`: name "
            f"{formats_said()} there"
        )
    named = same_names(piece.exports)
    if named:
        one_key, form = named[0]
        raise pl.Refused(
            f"{piece.file(pl.PIECE_FILE)} names both `{one_key}` and `{form}` under `exports`, "
            f"which write files of one name: name one of them"
        )
    parting = unpaired(project)
    if parting:
        raise pl.Refused(f"{piece.file(pl.PIECE_FILE)}: {unpaired_said(parting)}")
    position = series_standing.position(piece)
    unfilled = sorted(set(use_overflowing) - set(FILLED))
    if unfilled:
        named = ", ".join(f"`--use-overflowing {word}`" for word in unfilled)
        raise pl.Refused(
            f"{named} {'names' if len(unfilled) == 1 else 'name'} no fact an export fills, "
            f"which are {' and '.join(f'`{word}`' for word in FILLED)}: the check measures the "
            f"language and the state as they stand"
        )
    try:
        results = project.scenes(facts=piece.stand_ins)
    except MissingFont as exc:
        raise pl.Refused(f"the scenes of `{piece.name}` cannot be drawn: {exc}") from exc
    drawings = shown_drawings.needed(results, piece.exports)
    declares = {*piece.produced, *drawings}
    undeclared = sorted(set(use_stale) - declares)
    if undeclared:
        named = ", ".join(f"`--use-stale {output}`" for output in undeclared)
        declared = ", ".join(f"`{output}`" for output in sorted(declares)) or "none"
        raise pl.Refused(
            f"{named} {'names' if len(undeclared) == 1 else 'name'} no produced output of "
            f"`{piece.name}`, which declares {declared}"
        )
    if project.env.missing:
        why = "; ".join(
            f"`{output}`: {reason} — run {pl.produce_command(piece.name, output)}"
            for output, reason in sorted(project.env.missing.items())
        )
        if way_past_missing is not None:
            why += f". {way_past_missing(project.lock, project.env.missing)}"
        raise pl.Refused(f"a produced picture the piece shows is missing: {why}")
    if project.env.refused:
        why = "; ".join(reason for _, reason in sorted(project.env.refused.items()))
        raise pl.Refused(f"a picture file the piece shows is missing or cannot be read: {why}")
    stale = stale_outputs(project, drawings)
    stopping = {output: why for output, why in stale.items() if output not in use_stale}
    if stopping:
        why = "; ".join(
            f"`{output}` ({'; '.join(changes)})" for output, changes in sorted(stopping.items())
        )
        way = (
            f"Run `pkit visual produce {piece.name} <output>` for each, or name it with "
            f"`--use-stale <output>` to export it as it is"
            if way_past_stale is None
            else way_past_stale(stale)
        )
        raise pl.Refused(f"a produced picture is stale: {why}. {way}")
    record = recorded(piece)
    versions = recorded_versions(piece, record)
    kept_copy = current_copy.recorded(piece, record)
    number = next_number(piece, versions)
    when = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    facts = layout.Facts(version_text(number), date_text(when), piece.state)
    try:
        drawn = _filled(project, results, facts)
    except MissingFont as exc:
        raise pl.Refused(f"the scenes of `{piece.name}` cannot be drawn: {exc}") from exc
    found = overflows(drawn)
    measured = tuple(overflow for overflow in found if overflow.measured)
    stopping = [overflow for overflow in measured if overflow.fact not in use_overflowing]
    if stopping:
        way = (
            "Give each room in its component, or name its fact with `--use-overflowing <fact>` "
            "to export its text as it is"
            if way_past_overflow is None
            else way_past_overflow({overflow.fact for overflow in measured})
        )
        said = "; ".join(overflow.said for overflow in stopping)
        raise pl.Refused(f"a number or a date the export fills does not fit: {said}. {way}")
    files, differing = _drawn(project, drawn, number, position)
    stopping_differing = [each for each in differing if each.element not in use_differing]
    if stopping_differing:
        way = (
            "Name each such element with `--use-differing <element>` to export its file as it "
            "is, and report it to whoever maintains the capability"
            if way_past_differing is None
            else way_past_differing({each.element for each in differing})
        )
        said = "; ".join(each.said for each in stopping_differing)
        raise pl.Refused(
            f"a switching file paints a combination otherwise than the SVG renderer's file of "
            f"that combination: {said}. {way}"
        )
    sources = pl.findings_key_sources(
        project.root,
        project.held,
        piece,
        project.lock,
        sorted(project.env.fonts_read),
        project.assets.hashes(project.assets.asked),
    )
    try:
        taken = fingerprint.fingerprint(fingerprint.export_inputs(**sources, written=written))
    except fingerprint.FingerprintError as exc:
        raise pl.Refused(f"the export's fingerprint cannot be taken: {exc}") from exc
    used_stale = sorted(stale)
    entry = {
        "version": number,
        "fingerprint": taken,
        "files": {name: sha256(data) for name, data in files.items()},
        "recorded": {
            "time": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "state": piece.state,
            "capability": ".".join(map(str, installed_release())),
            "renderers": {
                RENDERERS[form]: seam.declaration(RENDERERS[form], seam.RENDERER)["version"]
                for form in sorted(set(piece.exports))
            },
            "used": used_versions(project),
            "used-stale": used_stale,
        },
    }
    if position is not None:
        entry["recorded"]["series"] = position.series
        entry["recorded"]["position"] = position.number
    if measured:
        entry["recorded"]["let-through"] = [overflow.entry for overflow in measured]
    if differing:
        entry["recorded"]["differing"] = [each.entry for each in differing]
    not_stale = sorted(set(use_stale) - set(stale))
    copy = current_copy.made(piece, number, files, carries=_carries_position(project))
    planned = Planned(
        piece,
        number,
        files,
        [*versions, entry],
        used_stale,
        not_stale,
        copy,
        kept_copy,
        None if copy is None else current_copy.own(piece, record),
        results,
        facts,
        measured,
        tuple(overflow for overflow in found if not overflow.measured),
        tuple(sorted(set(use_overflowing) - {overflow.fact for overflow in found})),
        tuple(differing),
        tuple(sorted(set(use_differing) - {each.element for each in differing})),
        position,
    )
    writable(planned)
    return planned


def _carries_position(project: pl.Project) -> bool:
    """Whether the current copy of the project's piece carries its position: what the
    piece's top declares, under the project's lock (DEC-085 point 3). A top that cannot be
    read declares nothing, so the copy leaves the position out."""
    try:
        top = project.env.component(project.piece.top)
    except (KeyError, UnreadableComponent):
        return False
    return layout.carries_position(top)


def _filled(
    project: pl.Project, results: Sequence[tuple[str, SceneResult]], facts: layout.Facts
) -> Sequence[tuple[str, SceneResult]]:
    """The scenes an export draws: `results`, computed with the stand-ins, where no scene
    shows a fact the export fills, else computed again with `facts` (DEC-016 point 5). So
    only a piece that shows a version's number or its date is computed twice. Raises
    MissingFont."""
    if not shown_stand_ins(results):
        return results
    return project.scenes(facts=facts)


def overflows(results: Sequence[tuple[str, SceneResult]]) -> list[Overflow]:
    """Each fact of `FILLED` whose text does not fit in the scenes `results`, once, in order
    (DEC-016 point 6): a text that shows it and overflows its width, and a component around
    such a text that gets less than it asks for, found as the check finds them. Each says
    whether the text was measured from a font file."""
    found: dict[Overflow, None] = {}
    for _, result in results:
        shown = {
            trace: word
            for word, traces in result.facts.items()
            if word in FILLED
            for trace in traces
        }
        for finding in result.findings:
            if finding.code == OVERFLOWS and finding.where in shown:
                texts = [finding.where]
            elif finding.code == GETS_LESS:
                texts = [trace for trace in shown if _within(trace, finding.where)]
            else:
                continue
            for trace in texts:
                overflow = _overflow(
                    result.scene, shown[trace], trace, finding.where, finding.code == GETS_LESS
                )
                found.setdefault(overflow, None)
    return sorted(found, key=lambda overflow: (overflow.element, overflow.fact, overflow.text))


def _within(trace: str, around: str) -> bool:
    """Whether the element `trace` is the element `around`, or lies within it: a part, an
    item or a page of it."""
    rest = trace[len(around) :]
    return trace.startswith(around) and (not rest or rest[0] in "/[#")


def _overflow(scene: Scene, fact: str, trace: str, where: str, short: bool) -> Overflow:
    """The overflow of the fact `fact` that the text `trace` of `scene` shows, found at the
    element `where`: the text itself, or, where `short`, a component around it."""
    text = scene.find(trace)
    assert text is not None
    runs = [run for paragraph in text.properties["paragraphs"] for run in paragraph]
    group = _component_of(scene.children, where, None)
    component = "" if group is None else str(group.properties["component"])
    version = "" if group is None else str(group.properties.get("version", ""))
    return Overflow(
        fact,
        str(text.properties["text"]),
        where,
        component,
        version,
        short,
        all(run["measured"] == MEASURED for run in runs),
    )


def _component_of(
    elements: Sequence[Element], trace: str, around: Element | None
) -> Element | None:
    """The group that draws the component the element `trace` lies in, among `elements` and
    below them: the element itself where it is one, else the nearest group around it that
    names its component, `around` above `elements`. None where no element has that trace."""
    for element in elements:
        drawn = element if "component" in element.properties else around
        if element.id == trace:
            return drawn
        found = _component_of(element.children, trace, drawn)
        if found is not None:
            return found
    return None


def shown_stand_ins(results: Sequence[tuple[str, SceneResult]]) -> list[str]:
    """Each element the scenes show a stand-in at, with the fact it shows, in order."""
    return sorted(
        {
            f"`{word}` at `{trace}`"
            for _, result in results
            for word, traces in result.facts.items()
            if word in layout.STAND_INS
            for trace in traces
        }
    )


#: Why a final piece's preview takes the stand-ins (DEC-017 point 3).
NO_NEXT_EXPORT = "a final piece has no next export"


@dataclass(frozen=True)
class Filling:
    """What fills the facts of the scenes a person looks at: `facts`, and, where they are the
    stand-ins, why, in words. `why` is empty where they are what the piece's next export
    would fill (DEC-016 point 5)."""

    facts: layout.Facts
    why: str = ""

    def said(self, shown: Collection[str]) -> str:
        """What a run says of the stand-ins its scenes show, `shown` each element that shows
        a fact a stand-in fills (`shown_stand_ins`): why they show, and each such element;
        empty where this filling takes none, or no element shows one."""
        if not self.why or not shown:
            return ""
        return f"{self.why}, so a stand-in shows: {'; '.join(sorted(shown))}"


def preview_filling(piece: pl.Piece, now: datetime | None = None) -> Filling:
    """What a preview of `piece` fills its facts with: what its next export on this clone
    would, its next number and the date of `now`, by default this run's (DEC-016 point 5).
    Where the record of exports cannot be read, as one that conflicts on a merge, there is no
    next number, and a final piece has no next export (DEC-017 point 3). Each takes the
    stand-ins, and says why. The record is read first, since one that cannot be read makes
    the piece final."""
    try:
        versions = recorded_versions(piece, recorded(piece))
    except pl.Refused as exc:
        said = str(exc).replace(f"{piece.root}/", "")
        return Filling(piece.stand_ins, f"no next number can be read ({said})")
    if piece.final:
        return Filling(piece.stand_ins, NO_NEXT_EXPORT)
    when = now or datetime.now(timezone.utc)
    shown = layout.Facts(version_text(next_number(piece, versions)), date_text(when), piece.state)
    return Filling(shown)


def version_text(number: int) -> str:
    """A version's number as a scene shows it, and an exported file's name writes it."""
    return f"v{number}"


def date_text(when: datetime) -> str:
    """A version's date as a scene shows it, in every language (DEC-016 point 5)."""
    return when.strftime("%Y-%m-%d")


def next_number(piece: pl.Piece, versions: Sequence[Mapping[str, Any]]) -> int:
    """The number of the piece's next export: one more than the highest that the record's
    `versions` name or a file of the piece carries in any folder of the exports folder, its
    own and each series' (DEC-085 point 3), so no export overwrites another, and a file a
    failed run could not remove refuses no later run. A file is the piece's under any
    position, of any width, or none, and never another piece's: a piece's name begins with
    a letter and holds no `.`, so `01-pkit.v2.…` is `pkit`'s and `pkit-intro.v1.…` is not."""
    numbered = re.compile(rf"^(?:[0-9]+-)?{re.escape(piece.name)}\.v([0-9]+)\.")
    taken = [int(entry["version"]) for entry in versions]
    exported = piece.root / FOLDER
    folders = [each for each in exported.iterdir() if each.is_dir()] if exported.is_dir() else []
    for folder in folders:
        names = (numbered.match(path.name) for path in folder.iterdir())
        taken += [int(found.group(1)) for found in names if found is not None]
    return max(taken, default=0) + 1


def used_versions(project: pl.Project) -> dict[str, str]:
    """Each produced output the piece's scenes read, with the version used: the `value` of
    its record's fingerprint, by which the check knows that record (DEC-006 point 7). A
    record whose fingerprint has no value is stale, and named with the outputs used while
    stale alone."""
    used = {}
    for output, record in sorted(project.env.records.items()):
        kept = record.get("fingerprint")
        value = kept.get("value") if isinstance(kept, Mapping) else None
        if is_sha256(value):
            used[output] = value
    return used


def _drawn(
    project: pl.Project,
    results: Sequence[tuple[str, SceneResult]],
    number: int,
    position: series.Position | None,
) -> tuple[dict[str, bytes], list[Differing]]:
    """Each file of the export and its bytes, by its name, format by format as the piece
    declares them: for a format of `DOCUMENTS`, one for each language and each set of
    combinations its renderer holds in one file, which holds every page in order, named by
    the first key it serves (`pipeline.drawn`); for another, one for each page, language and
    combination, or set of combinations a switching file holds, the pages of each in order.
    Each name carries the piece's `position` where it lies in a series. Then each element of
    a switching file that paints a combination it holds otherwise than the one-key file of
    that combination (`held_to`). Raises Refused where a language has no page, since the
    version would hold no file in it."""
    piece = project.piece
    files: dict[str, bytes] = {}
    differing: list[Differing] = []
    for form in piece.exports:
        for language, served, drawn in pl.drawn(project, results, RENDERERS[form], form=form):
            key = served[0]
            if not drawn.pages:
                raise pl.Refused(
                    f"`{piece.name}` has no page in `{language}`, so the export would hold no "
                    f"file in that language"
                )
            if form in DOCUMENTS:
                name = file_name(piece.name, number, language, key, form, position=position)
                files[name] = drawn.document
                continue
            several = len(drawn.pages) > 1
            names = [
                file_name(
                    piece.name, number, language, key, form, index if several else None, position
                )
                for index in range(1, len(drawn.pages) + 1)
            ]
            for name, page in zip(names, drawn.pages, strict=True):
                files[name] = page.svg.encode("utf-8")
            if form in SWITCHING:
                differing.extend(held_to(project, results, form, language, served, names, drawn))
    return files, differing


def held_to(
    project: pl.Project,
    results: Sequence[tuple[str, SceneResult]],
    form: str,
    language: str,
    served: Sequence[str],
    names: Sequence[str],
    drawn: Any,
) -> list[Differing]:
    """Each element of the switching files `drawn`, of `form` in `language`, named `names` page
    by page, that paints a combination of `served` otherwise than the renderer's file of that
    combination, in the format `SWITCHING` names (DEC-018 point 1). Each file is read in each
    combination under the signals the renderer's declaration pairs with its modes."""
    renderer = RENDERERS[form]
    pairs = seam.declaration(renderer, seam.RENDERER)["holds-modes"][form]
    combinations = dict(zip(project.keys, project.combinations, strict=True))
    shown = [(each, result) for each, result in results if each == language]
    found = []
    for _, (key,), one in pl.drawn(project, shown, renderer, served, form=SWITCHING[form]):
        signals = signals_of(combinations[key], pairs)
        for name, page, expected in zip(names, drawn.pages, one.pages, strict=True):
            found.extend(
                Differing(name, key, difference.element, difference.why)
                for difference in switching.differences(page.svg, expected.svg, signals)
            )
    return found


def signals_of(
    combination: Mapping[str, str], pairs: Mapping[str, Mapping[str, Any]]
) -> dict[str, str]:
    """What a reader's signals hold in `combination`, as the signal `pairs` a renderer's
    declaration names for a format pair its modes: one for each axis of a pair."""
    return {
        pair["signal"]: pair["pairs"][combination[axis]]
        for axis, pair in pairs.items()
        if combination.get(axis) in pair.get("pairs", {})
    }


def same_names(formats: Sequence[str]) -> list[tuple[str, str]]:
    """Each two of `formats` that write files of one name, as a format of switching files and
    its renderer's one-key format do (DEC-018 point 2): the one-key format, then the other."""
    return [(one_key, form) for form, one_key in SWITCHING.items() if {form, one_key} <= {*formats}]


def unpaired(project: pl.Project) -> list[tuple[str, str, str]]:
    """Each format of switching files the piece exports in, with each value axis's mode of no
    pair that format reads that parts two combinations the piece names: the format, the axis
    and the mode (DEC-018 point 4). A switching file holds every mode of a value axis, so no
    file could hold such a mode beside another. A mode the combinations hold alike parts
    nothing, and a size axis's modes take files of their own."""
    piece = project.piece
    axes = project.brand.axes
    found = []
    for form in piece.exports:
        if form not in SWITCHING:
            continue
        pairs = seam.declaration(RENDERERS[form], seam.RENDERER)["holds-modes"][form]
        for axis in sorted({axis for combination in project.combinations for axis in combination}):
            if axes[axis].kind == "size":
                continue
            held = list(dict.fromkeys(combination[axis] for combination in project.combinations))
            paired = pairs.get(axis, {}).get("pairs", {})
            if len(held) > 1:
                found.extend((form, axis, mode) for mode in held if mode not in paired)
    return found


def unpaired_said(found: Sequence[tuple[str, str, str]]) -> str:
    """Why a piece's combinations do not fit its format of switching files, from `unpaired`."""
    named = "; ".join(
        f"`{form}` reads no pair of `{axis}`'s mode `{mode}`" for form, axis, mode in found
    )
    return (
        f"its combinations differ in a mode no switching file of its format can hold: {named}. "
        f"Draw that mode in a piece of its own, or export the piece as `svg`"
    )


def writable(planned: Planned) -> None:
    """Raise Refused where a planned export could not be written: a file it writes is
    reached through a link, or its current copy could not lie where it goes."""
    piece = planned.piece
    for path in (
        *(planned.folder / name for name in planned.files),
        piece.folder / pl.EXPORTS_FILE,
    ):
        pl.writable(piece.root, path)
    if planned.copy is not None:
        current_copy.writable(piece, planned.copy, planned.own_copy)


def write(planned: Planned, change: Change) -> None:
    """Write a planned export as the next steps of `change` (`add`), and take it. Raises
    Refused, writing nothing, where it could not be written (`writable`), which `plan`
    already checked; WriteFailed where a write fails, every file then put back as it was
    before the run, or named."""
    add(planned, change)
    change.commit()


def add(planned: Planned, change: Change) -> None:
    """Add to `change`, as its next steps, a planned export's files, its current copy where it
    makes one, then its record. Raises Refused, adding nothing, where it could not be written
    (`writable`), which `plan` already checked."""
    piece = planned.piece
    writable(planned)
    for name, data in planned.files.items():
        change.write(planned.folder / name, data)
    if planned.copy is not None:
        current_copy.write(piece, planned.copy, change)
    record: dict[str, Any] = {
        "pkit_schema": "visual-communication:exports",
        "schema_version": 1,
    }
    if planned.named_copy is not None:
        record[current_copy.FIELD] = planned.named_copy
    record["versions"] = [records.quoted_time(entry) for entry in planned.versions]
    change.write(piece.folder / pl.EXPORTS_FILE, records.text(record, HEADER).encode("utf-8"))


def report(planned: Planned) -> Iterator[str]:
    """What a run says of a planned export, a line each: each file, each file of the current
    copy, each it left behind, each picture used while stale or named and not stale, each
    text let through, each overflow measured otherwise than from a font file, each fact named
    that did not overflow, each element of a switching file let through or named and not
    differing, and the version recorded."""
    piece = planned.piece
    for file in planned.files:
        yield f"export: {FOLDER}/{planned.folder_name}/{file}"
    if planned.copy is not None:
        for path in planned.copy.entry["files"]:
            yield f"current copy: {current_copy.rooted(piece, path)}"
    for path in planned.left_behind:
        yield f"left behind: {path}: the run did not write it again, and only a person removes it"
    for output in planned.used_stale:
        yield f"used while stale: {output}"
    for output in planned.not_stale:
        yield f"not stale, so used as it is: {output}"
    for overflow in planned.let_through:
        yield f"let through: {overflow.said}"
    for overflow in planned.estimated:
        yield (
            f"stops nothing, measured otherwise than from a font file, from a table or by an "
            f"estimate: {overflow.said}"
        )
    for fact in planned.not_overflowing:
        yield f"not overflowing, so used as it is: {fact}"
    for each in planned.differing:
        yield f"let through: {each.said}"
    for element in planned.not_differing:
        yield f"not differing, so used as it is: {element}"
    yield f"export: version {planned.number} recorded in {piece.file(pl.EXPORTS_FILE)}"
