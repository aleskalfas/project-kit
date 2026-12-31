#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
#   "uharfbuzz==0.57.0",
#   "fonttools==4.68.0",
#   "uniseg==0.10.1",
# ]
# ///
"""visual-communication capability — render: compute a piece's scenes, keep what they found,
and draw its previews (DEC-003 point 8, DEC-005 points 5, 9, 13 and 14, DEC-087).

- **Moves a draft's lock** to the newest versions the project holds that the installed
  capability reads and that fit together, within the lines the lock names, and writes it
  into `piece.yaml`, every other byte kept. Versions under which an item clashes, or a tie
  loses an end, where neither happens under the lock, do not fit: it judges each whole
  combination it reaches by placing the piece under it (`pipeline.Fit`). A pinned draft's
  lock is checked, never moved, and so is a final or a published piece's, `pinned` set or
  not.
- **States** each version it held back, with the item and the key or the tie and the
  end, each library it moved below the version the lock named, and a search that stopped
  at its bound and kept the lock, each a fact at the lock (DEC-010 point 9, DEC-011 point
  8). The findings record keeps none: its key covers only the versions the lock names.
- **Names what does not follow a new brand,** where the lock it writes names another brand
  than the lock the piece held: each picture file of the piece a scene shows, and each picture
  role a part shows that the new brand gives no file, in each language, with its trace id
  (`rebranding`, DEC-025 point 8). No record keeps it.
- **Computes every scene:** one for each language the piece lists and each key over the
  size axes it names, each with the stand-in for a version's number and its date, so a
  render on any clone finds the same (DEC-016 point 5). A font with no file, or a character
  no family measures, refuses the render before anything is laid out.
- **Writes the piece's findings record,** `findings.yaml`, keyed by a fingerprint of every
  file the scenes were computed from: what the check reads while the key verifies. A final
  piece's render writes none, since the check reads none, and a record left from before
  stays (DEC-017 point 3).
- **Draws the previews** with the SVG renderer, one file for each page, language and
  combination of modes the piece names, under
  `.pkit/capabilities/visual-communication/project/local/previews/<piece>/`, local to the
  clone and never committed. A preview fills what this clone's next export would: its next
  number and the date of the run (`exports.preview_filling`). So a piece that shows either
  has its scenes computed again for its previews, and one that shows neither only once.
- **Draws a PDF preview when asked,** by `--pdf`: one file for each language and combination
  of modes, which holds every page in order, from the same scenes, beside the SVG previews,
  named `<piece>.preview.<language>.<key>.pdf` and marked a preview in its own data (DEC-087
  points 1 to 3). Any piece may draw one, whatever it exports. It takes no number, writes
  nothing to the record of exports and makes no current copy, so no library version counts
  as handed out.
- **Replaces the previews whole:** every file in the piece's previews folder from before
  that the render does not draw again is removed, a PDF preview among them, and the render
  says so of each PDF preview it removes (DEC-087 point 5).
- **Prints** what the renderer loses that the piece does not accept, and the findings.
  Where a preview takes the stand-ins, as a final piece's does, which has no next export,
  or one whose record of exports cannot be read, it prints each it shows, and why (DEC-016
  point 5, DEC-017 point 3). It prints what a fact's real text finds in a preview that the
  stand-ins do not, such as a number that overflows, and no record keeps that.
- **Prints, with `--pdf`,** the path of each PDF preview, and what the PDF renderer loses:
  a loss the piece accepts is left out only where the piece exports PDF, since a loss is
  accepted only where its output is declared. The findings record keeps none of them for the
  flag, so the same files give the same record with it or without it (DEC-087 point 4).

It writes in the location, so where the configuration records none it takes `visual/` and
records it before its first write, or the path `--location` names. Every check that can
refuse runs before that first write, the findings record's key taken over `piece.yaml` as
the render writes it, so a refused render writes nothing, the location included. It
writes the previews, then removes the old ones, then `piece.yaml` and the findings record,
as one change: a write that fails leaves the previews, the records and the configuration
as they were before the run. A PDF renderer that fails, that is, stops without drawing a
preview, refuses the whole render before that first write, and names the failure (DEC-087
point 6). A loss it reports is no failure.

Usage:
  pkit visual render <piece> [--pdf] [--location <path>]

Exit codes:
  0  rendered; findings, if any, are printed and kept in the findings record
  1  refused: the piece, its lock, its brand or its fonts cannot be drawn, the search for
     its lock stopped at its bound, the PDF renderer failed, or the location cannot be used;
     nothing is written. A refusal of a final or a published piece's lock says its state.
     Or a write failed: it names the file, and every file is as it was before the run, or
     each it could not put back is named
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import (
    checks,
    copies,
    drawing_outputs,
    exports,
    files,
    framing,
    libraries,
    location,
    rebranding,
    rendering,
    shown_drawings,
    tokens,
)
from _lib import pipeline as pl
from _lib.env import MissingFont
from _lib.findings import FACT, Finding
from _lib.plugins import seam
from _lib.root import LOCAL, project_root
from _lib.scene import SceneResult

#: The scenes of a piece, by language.
Results = Sequence[tuple[str, SceneResult]]

#: Where the previews of each piece lie, relative to the project root.
PREVIEWS = f"{LOCAL}/previews"

#: The renderer that draws the previews of every piece.
SVG = "svg"

#: The renderer that draws a piece's PDF previews, when asked (DEC-087 point 1).
PDF = "pdf"


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit visual render",
        description="Compute a piece's scenes, keep their findings and draw its previews.",
    )
    parser.add_argument("piece", help="the piece's name: its folder under the location's pieces/")
    parser.add_argument(
        "--pdf",
        action="store_true",
        help="also draw a PDF preview for each language and combination of modes, which takes "
        "no number and records no export",
    )
    parser.add_argument("--location", help="the location to take and record, where none is")
    args = parser.parse_args()
    root = project_root()
    try:
        return _render(root, args.piece, args.location, pdf=args.pdf)
    except (
        pl.Refused,
        location.LocationRefused,
        location.GitFailed,
        files.WriteFailed,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _render(root: Path, name: str, given: str | None, *, pdf: bool = False) -> int:
    where = location.for_writing(root, given)
    piece = pl.read_piece(root, where.path, name)
    held = libraries.Held(root, where.path)
    for line in libraries.unplaced_said(held):
        print(line)
    moved = _moved(piece, held)
    lock = moved.lock
    try:
        project = pl.Project(piece, lock, held)
    except tokens.TokenError as exc:
        _print(exc.findings)
        raise pl.Refused(f"the brand of `{name}` cannot be read") from exc
    filling = exports.preview_filling(piece)
    try:
        results = project.scenes(facts=piece.stand_ins)
        previewed = _previewed(project, results, filling)
    except MissingFont as exc:
        raise pl.Refused(
            f"the render of `{name}` is refused before anything is laid out: {exc}"
        ) from exc
    found = checks.scene_findings(project, results)
    real = [] if previewed is results else _real(project, previewed, found)
    lost = _known(project, previewed, SVG)
    pdfs = _pdf_previews(project, previewed, asked=pdf)
    previews = {**_draw(project, previewed, lost), **pdfs.files}
    # What can refuse is checked before the first write, so a refusal writes nothing: the
    # key is taken over `piece.yaml` as the render writes it.
    change = files.Change(root)
    said = location.record(change, where)
    locked = pl.locked(piece, lock)
    # No check reads a final piece's record, so its render keeps none, and one left stays.
    drawings = shown_drawings.needed(results, piece.exports)
    record = None if piece.final else rendering.record(project, found, drawings, locked)
    folder = root / PREVIEWS / name
    for path in (
        *(() if record is None else (piece.folder / pl.FINDINGS_FILE,)),
        *(folder / file for file in previews),
    ):
        pl.writable(root, path)
    # The previews first, the old ones removed once the new are in place; the records last.
    for file, data in previews.items():
        change.write(folder / file, data)
    # Every file from before that this render does not draw again goes, a PDF preview among
    # them, so the folder never holds a preview of another render (DEC-087 point 5).
    gone = [old for old in _held(folder) if old.name not in previews]
    for old in gone:
        change.remove(old)
    if locked is not None:
        change.write(piece.folder / pl.PIECE_FILE, locked)
    if record is not None:
        change.write(piece.folder / pl.FINDINGS_FILE, rendering.record_text(record))
    change.commit()
    if said is not None:
        print(said)
    if locked is not None:
        print(f"lock: {held.lock_said(lock)}")
    _print(_stated(piece, moved))
    brands = rebranding.moved(held, piece.lock, lock)
    if brands is not None:
        was, now = (held.said(brand) for brand in brands)
        for line in rebranding.said(was, now, rebranding.unfollowed(results)):
            print(line)
    print(f"previews: {len(previews)} file(s) in {PREVIEWS}/{name}/")
    for line in pdfs.said(f"{PREVIEWS}/{name}", gone):
        print(line)
    said = filling.said(exports.shown_stand_ins(previewed))
    if said:
        print(f"preview: {said}")
    for finding in real:
        print(f"preview: {finding.level}: {checks.place(finding)}: {checks.said(finding)}")
    for loss in lost:
        if not checks.accepted(loss, piece.accepted_losses):
            print(f"loss: {checks.loss_finding(loss).message}")
    for line in pdfs.losses_said(piece):
        print(line)
    _print(project.brand.findings)
    _print(checks.rooted(finding, piece, held) for finding in found if finding.code != "loss")
    if not piece.final:
        wanting = drawing_outputs.to_make(drawing_outputs.findings(project, drawings))
        if wanting:
            said = ", ".join(f"`{output}`" for output in wanting)
            print(
                f"pictures to make: {said}: run `{framing.PRODUCE} {name}`, then render again to "
                f"see them"
            )
    if record is None:
        print(f"findings: {len(found)} kept in no record: `{name}` is final ({piece.why_final})")
    else:
        print(f"findings: {len(found)} kept in {piece.file(pl.FINDINGS_FILE)}")
    return 0


def _moved(piece: pl.Piece, held: libraries.Held) -> libraries.Moved:
    """The lock the render leaves (DEC-003 point 8). No render moves a final or a published
    piece's, `pinned` set or not: `move_lock` checks it as a pinned draft's, and a refusal
    says the piece's state. Such a piece with no lock has no pin to take off, so that
    refusal says what to do instead. Raises Refused."""
    stays = piece.lock_stays
    shown = piece.file(pl.PIECE_FILE)
    if stays:
        state = copies.FINAL if piece.final else piece.state
        shown += f": the piece is {state}, so no render moves its lock"
        if not piece.lock:
            raise pl.Refused(f"{shown}: {copies.no_lock(piece.final)}")
    try:
        return libraries.move_lock(
            held,
            pl.needed(piece),
            piece.lock,
            pinned=stays or piece.pinned,
            judge=pl.fit(piece, held),
        )
    except libraries.LockRefused as exc:
        raise pl.Refused(f"{shown}: {exc}") from exc


#: The fact the render states of a version it held back, by the rule it would break.
HELD = {"clash": "held-clash", "end": "held-end"}


def _stated(piece: pl.Piece, moved: libraries.Moved) -> list[Finding]:
    """What the search for the lock states, each a fact at the piece's lock (DEC-010 point
    9, DEC-011 point 8): each version it held back, for each rule, with the item and the
    key, or the tie and the end; each library it moved below the version the lock named;
    and a search that stopped at its bound of combinations judged and kept the lock.
    Each is computed from a version the lock it writes does not name, which the findings
    record's key does not cover, so the record keeps none of them."""
    file = piece.file(pl.PIECE_FILE)
    found = []
    for held in moved.held_back:
        for rule, code in HELD.items():
            said = [reason.said for reason in held.reasons if reason.rule == rule]
            if said:
                message = f"the render held back {held.shown}: under it, {'; '.join(said)}"
                found.append(Finding(code, FACT, message, file=file, where="lock"))
    found.extend(Finding("lock-below", FACT, said, file=file, where="lock") for said in moved.below)
    if moved.kept:
        found.append(Finding("lock-kept", FACT, moved.kept, file=file, where="lock"))
    return found


def _previewed(project: pl.Project, results: Results, filling: exports.Filling) -> Results:
    """The scenes the previews draw (DEC-016 point 5). They are `results`, computed with the
    stand-ins, where the filling takes those too, or no scene shows a version's number or its
    date. Otherwise they are computed again, with what the filling fills. So only a piece
    that shows such a fact is computed twice."""
    if filling.facts == project.piece.stand_ins or not exports.shown_stand_ins(results):
        return results
    return project.scenes(facts=filling.facts)


def _real(project: pl.Project, previewed: Results, found: Sequence[Finding]) -> list[Finding]:
    """What the previews' scenes find that the scenes computed with the stand-ins, `found`,
    do not: what a fact's real text finds, such as a number that overflows. The render says
    it, and no record keeps it (DEC-016 point 5)."""
    piece = project.piece
    return [
        checks.rooted(finding, piece, project.held)
        for finding in checks.scene_findings(project, previewed)
        if finding not in found
    ]


def _draw(project: pl.Project, results: Results, lost: list[seam.Loss]) -> dict[str, bytes]:
    """Each SVG preview's file name and bytes; what the renderer loses drawing them is added
    to `lost`."""
    name = project.piece.name
    previews: dict[str, bytes] = {}
    for language, (key,), drawn in pl.drawn(project, results, SVG):
        for file, text in pl.preview_files(name, language, key, drawn.pages):
            previews[file] = text.encode("utf-8")
        lost.extend(loss for loss in drawn.losses if loss not in lost)
    return previews


@dataclass(frozen=True)
class _PdfPreviews:
    """The PDF previews a render draws, only where it is asked for them (DEC-087), and what it
    says of them."""

    asked: bool
    #: Each PDF preview's file name and bytes.
    files: dict[str, bytes]
    #: What the PDF renderer loses drawing them.
    lost: list[seam.Loss]

    def said(self, shown: str, gone: Iterable[Path]) -> list[str]:
        """The path of each PDF preview drawn, and of each from before among the files `gone`
        that the render removes (DEC-087 point 5), under `shown`, the previews folder as
        printed. Only a render not asked for a PDF says how to draw one again."""
        again = "" if self.asked else ": render with --pdf to draw it again"
        return [
            *(f"pdf preview: {shown}/{file}" for file in self.files),
            *(
                f"pdf preview removed: {shown}/{old.name}, which this render did not draw{again}"
                for old in gone
                if old.suffix == f".{PDF}"
            ),
        ]

    def losses_said(self, piece: pl.Piece) -> list[str]:
        """Each loss of the PDF renderer that `piece` does not accept. A loss is accepted only
        where its output is declared, so a piece that does not export PDF accepts none of the
        PDF renderer's (DEC-087 point 4)."""
        accepts = PDF in checks.renderers(piece)
        return [
            f"loss: {checks.loss_finding(loss).message}"
            for loss in self.lost
            if not (accepts and checks.accepted(loss, piece.accepted_losses))
        ]


def _pdf_previews(project: pl.Project, results: Results, *, asked: bool) -> _PdfPreviews:
    """The PDF previews of `results`, none where the render is not asked for them. Raises
    Refused where the renderer fails (DEC-087 point 6)."""
    if not asked:
        return _PdfPreviews(asked=False, files={}, lost=[])
    lost = _known(project, results, PDF)
    return _PdfPreviews(asked=True, files=_draw_pdf(project, results, lost), lost=lost)


def _draw_pdf(project: pl.Project, results: Results, lost: list[seam.Loss]) -> dict[str, bytes]:
    """Each PDF preview's file name and bytes, one for each language and combination, marked
    a preview of the piece in its own data (DEC-087 points 1 and 2); what the renderer loses
    drawing them is added to `lost`. Raises Refused where the renderer fails, stopping without
    a preview, naming the failure, so the render writes nothing (DEC-087 point 6)."""
    name = project.piece.name
    previews: dict[str, bytes] = {}
    try:
        for language, (key,), drawn in pl.drawn(project, results, PDF, preview=name):
            previews[pl.pdf_preview_name(name, language, key)] = drawn.document
            lost.extend(loss for loss in drawn.losses if loss not in lost)
    except Exception as exc:  # the renderer's own failure, of whatever kind, refuses the render
        said = f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__
        raise pl.Refused(
            f"the PDF renderer failed on `{name}`, so the render writes nothing: {said}"
        ) from exc
    return previews


def _held(folder: Path) -> list[Path]:
    """Each file the previews folder holds, in name order: none where there is no folder."""
    if not folder.is_dir():
        return []
    return sorted(path for path in folder.iterdir() if not path.is_dir())


def _known(project: pl.Project, results: Results, renderer: str) -> list[seam.Loss]:
    """What `renderer` will lose of the scenes, known from its declaration before it runs
    (DEC-005 point 9)."""
    declared = seam.declaration(renderer, seam.RENDERER)
    found: list[seam.Loss] = []
    for _, result in results:
        scene = result.scene.to_dict()
        for loss in checks.losses(scene, declared, checks.colours_of(project, scene)):
            if loss not in found:
                found.append(loss)
    return found


def _print(found: Iterable[Finding]) -> None:
    for finding in found:
        print(f"{finding.level}: {checks.place(finding)}: {checks.said(finding)}")


if __name__ == "__main__":
    sys.exit(main())
