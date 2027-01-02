"""The viewing step: a piece's drawn pages as images a person or an agent reads
(visual-communication DEC-015, DEC-020 point 5, DEC-027).

It is no plugin, no render and no export. It uses the seam from the engine's side, as
render and export do, and adds nothing to it. Only a person or an agent reads what it
writes, never a check, an export or a producer. So nothing here moves a lock, keeps a
finding or takes a number, no helper or producer runs, and a produced picture is drawn as it
stands, stale or not. Its scenes fill an export's facts as a preview's do: the next number
is read, and none is used up (DEC-016 point 5).

- **Under the lock.** It reads the piece's own file with its lock and computes the scenes
  under it. A piece with no lock, or a lock that does not hold, is refused (`opened`). A
  version not yet released stops no drawing.
- **What it draws.** The caller picks pages, languages, keys and the renderer (`Asked`). By
  default it draws every page in the source language, in the first key in the order a
  picture's variant uses (`keys.variant_key`), through the renderer `renderer_of` gives.
- **The SVG renderer's pages.** `viewing_tool` draws each page, at `LONG_EDGE` pixels on its
  long edge, or more where the page's smallest text would land under `SMALLEST_TEXT`. The
  tool may draw a picture without the colour profile it carries, so the report names each
  picture a page shows with one (`with_profiles`, DEC-025 point 5).
- **Bands** (DEC-022 point 7). A page too tall for one such image is drawn in bands, strips
  of its height each as wide as the page, at one scale (`bands`). The step computes them
  once, from the scene's frames, and each tool's module draws the regions it is handed, so
  both routes cut a page alike. Beside each band lie the frames of the elements it shows, in
  its own pixels. A page too wide for one image whose smallest text reads is drawn as wide as
  `LONG_EDGE` allows, and the report says its smallest text may not read (`page_scale`,
  `too_wide`). Text drawn to nothing is still read on the whole page, once.
- **The first screen** (DEC-080). A page of a top whose layouts are its pages' forms and
  which asks for no height has a screen at each size: as wide as the page, and as tall as the
  share of that width `SCREEN_SHARES` gives the size (`has_screen`, `screen_height`). Where
  the page is taller than its screen, the step draws its first screen too, the strip from its
  top as tall as its screen, at the page's scale, under no forced palette, and in bands where
  it is too tall for one image, cut as a page's are (`first_screen`). Beside it lie the frames
  of what it shows, and it takes its page's findings, as a band does. The report lists those
  images apart from the pages' (`FIRST_SCREENS`), and gives each page that has a screen, at
  each key, its screen's height and whether it holds the page whole (`SCREENS`).
- **The HTML renderer's pages.** `viewing_browser` draws each page file as the renderer wrote
  it. A file may hold several sizes, of which a window shows one (DEC-102 point 2). So each
  size the caller picks a key of takes a browser start of its own, in a window as wide as that
  size with the gutter, its pages at one device scale, the largest any of them asks, as
  far as the widest fits `LONG_EDGE` (`device_scale`). Where a larger size lies so close that
  this window would show it, the run stops and names both (`_too_close`, DEC-102 point 5).
  A file holds every key its group gives it, whichever keys the caller picks, save those of a
  size whose scene could not be computed, and a start draws each key picked of its size, with no
  reload: the step takes each key's signals from the renderer's declaration (`signals_of`)
  and the browser's module sets them (DEC-023 point 6). Its `dropped` names too each span the
  page does not show in full, cut by its page's edge or covered on it, with the share of its
  strong ink each cause loses (DEC-037), and `island` where the cause takes an island of the
  span's ink, leaving none of it showing at its level (DEC-054). Through the SVG renderer the
  tool's module reads cover and cut too, and its entries take the same fields (DEC-045).
  The browser is the one the configuration names (`browser_named`), or else the first found
  where Chrome and Chromium install themselves. Its profile lies in the clone's local folder,
  and the module removes it.
- **Under forced colours,** where the caller asks (DEC-027). After a file's start, a second
  start draws it in each of the browser's forced palettes, at the same device scale. The step
  reads from the declaration's signal pairs which key the file holds for each palette's
  signals (`key_shown`), and that key names the image. Each palette's images lie in a folder
  of their own in the renderer's folder (`FORCED_FOLDER`), under the names any image takes,
  and the report names the palette in a field of its own (`FORCED`), in each image and each
  entry that lies on one. resvg knows no forced colours, so a run through the SVG renderer
  that asks for them is refused.
- **Beside them,** in the renderer's own folder of `FOLDER` (`folder_of`): each image's
  frames, a text's naming too its anchor, its count of lines and whether its component gave
  it its width, as the scene's code reads them for the checks (`text_facts`, DEC-077), one
  report of what the images cannot show as the renderer set it (DEC-015 point 3), and for
  the HTML renderer each page file, for a person to open in their own browser.
- **A stop.** Where no browser runs, or one stops part way, or its first read fails, the
  run gives the page files and a report that says what stopped it, and no image (DEC-020
  point 8). Every refusal comes before that. The report names the ways on, in the order of
  DEC-024 point 4 (`ways_on`), and what an agent does where it stops (DEC-024 point 6).
- **What the checks found** (DEC-062). The step computes the scene findings by the code a
  render runs (`checks.found_in`), over scenes it computes itself under the lock, filled as
  its images are: each key over the size axes of each language it draws, and of every
  language where a check compares languages (`measured`). It still draws only what was
  asked. The report gives each image the findings that hold on it, a band as its page, and
  lists apart those it gives to no image drawn. For each image it names, by their ids, the
  checks that state a reach and measured it, and each such check that did not, with why: a
  check of colour measures no forced image, and none measures an image where the checks'
  code stopped on its scene, or on a scene a check compares with it. It carries each
  check's reach as the code that ran states it, and the capability's version. Each finding
  is read as validation reads it where it lies, its level by whether its version is released,
  and a failure the scene shows inside a released version of the project's own library at the
  piece's lock (DEC-079 point 4), save that every overlap reads as `box-overlap`, whatever
  names the pair (`checks.Reading`, DEC-066 point 2). A loss the report lists in its own list
  is not given again. The findings record is not read, and none is kept (`_Made.checked`).
- **A run replaces** what an earlier run left in its renderer's folder, as one change
  (`write`), and leaves the other renderer's folder where it lies.
"""

from __future__ import annotations

import json
import math
import tempfile
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any, NamedTuple

from _lib import (
    checks,
    drawn_titles,
    files,
    keys,
    layout,
    libraries,
    location,
    page_drawings,
    pictures,
    shared_files,
    tokens,
    viewing_browser,
    viewing_tool,
    window_sizes,
)
from _lib import pipeline as pl
from _lib.browser_choice import browser_named
from _lib.checks import draws_ground
from _lib.env import MissingFont
from _lib.plugins import seam
from _lib.root import CAPABILITY, LOCAL
from _lib.scene import SceneResult, anchor, given_width, line_count
from _lib.scene_checks import LANGUAGES, SIZES, Found, SceneCheck

#: Where the images of each piece lie, relative to the project root.
FOLDER = f"{LOCAL}/look"

#: The file beside the images that says what they cannot show.
REPORT = "report.json"

#: How long an image's long edge is, in pixels: a page's smallest text reads at it.
LONG_EDGE = 1568

#: The size a page's smallest text keeps in its image, in pixels, on a page so large that
#: `LONG_EDGE` would set it smaller.
SMALLEST_TEXT = 10.0

#: The renderers a run reads a piece through: the SVG renderer's pages through resvg, and the
#: HTML renderer's page files through a browser (DEC-020 point 5).
SVG = "svg"
HTML = "html"
RENDERERS = (SVG, HTML)

#: What the report says of an image whose page draws no ground: through the SVG renderer it
#: lies on white, and through the HTML renderer on the browser's own ground in the mode drawn
#: (DEC-015 point 5, DEC-023 point 7).
ON_WHITE = "on-white"
ON_BROWSER_GROUND = "on-browser-ground"

#: What the report says of an image of a page too wide for its smallest text to read at
#: `LONG_EDGE` pixels wide (DEC-022 point 7).
TOO_WIDE = "too-wide"

#: The flag of the command that asks for the forced palettes, and the field of the report
#: that names the one an image, or an entry that lies on it, was drawn in, empty for none
#: (DEC-027 points 1 and 5).
ASK_FORCED = "--forced-colours"
FORCED = "forced"

#: The folder of each forced palette's images inside the renderer's folder: a name with no
#: `.`, which no image, frames, page file or report takes, since each of theirs holds one.
FORCED_FOLDER = "forced-{}"

#: What the report says the forced images do not show (DEC-027 point 6), after the browser
#: that drew them.
FORCED_UNSHOWN = (
    "forced palette, not a reader's own, which may hold other colours, such as a link's. Each "
    "palette is drawn with the scheme of its darkness and more contrast, so a reader whose "
    "browser reports another scheme or contrast beside its forced palette meets a pairing no "
    "image shows"
)


#: How many decimals the share of a span's strong ink that a cause loses keeps in the report.
SHARE_PLACES = 3

#: The key of a cut or covered entry, through either renderer, whose cause takes an island of
#: the span's ink, such as a dot, leaving none of it showing at its level. Another entry holds
#: no such key (DEC-045 point 2, DEC-054 point 3).
ISLAND = "island"

#: How many decimals a browser's device scale keeps, rounded up, so its flag names it whole.
SCALE_PLACES = 3

#: How many decimals of a px a band's edge keeps, as the scene's lengths do.
BAND_PLACES = 2

#: The share of a band the overlap with the next may take at most. Bands of about one height
#: then each start well below the one before, even on a page whose tallest line is as tall
#: as a band.
MOST_OVERLAP = 1 / 4

#: How tall a page's screen is at each size, as a share of the page's width: the words of
#: `RS-GRAPHIC-001`, which a test holds these to (DEC-080 point 1).
SCREEN_SHARES = {
    "desktop": Fraction(9, 16),
    "projector": Fraction(9, 16),
    "tablet": Fraction(5, 4),
    "phone": Fraction(16, 9),
}

#: The size whose share a page takes where it is drawn at no size, or at a size
#: `SCREEN_SHARES` gives none (DEC-080 point 1).
SCREEN_DEFAULT = "desktop"

#: The field of the frames of an image of a page's first screen, given and true there alone;
#: the report's list of those images, kept apart from `images`, so that a band there is a
#: page's alone; and its list of the screens of the pages drawn (DEC-080 point 4).
FIRST_SCREEN = "first-screen"
FIRST_SCREENS = "first-screens"
SCREENS = "screens"

#: The report's list of each title a 3D scene's picture draws, which no read asks for its ink.
BY_PICTURE = "drawn-by-picture"

#: The name a build pipeline keeps a commit's drawings under, and the page that says how one
#: draws them and how they are fetched (DEC-024 point 5).
DRAWINGS = "visual-drawings-<commit>"
DRAWINGS_PAGE = ".pkit/capabilities/visual-communication/outputs.md"
DRAWINGS_SECTION = "A pipeline's drawings"

#: The scenes of a piece, by language.
Results = Sequence[tuple[str, SceneResult]]


@dataclass(frozen=True)
class Asked:
    """What a run draws: its languages and keys, each page by its number or trace id, every
    page where none is named, the renderer it reads them through, and whether it draws each
    page file in the browser's forced palettes too."""

    languages: tuple[str, ...]
    keys: tuple[str, ...]
    pages: tuple[str, ...] = ()
    renderer: str = SVG
    forced: bool = False


@dataclass(frozen=True)
class Viewed:
    """What a run gives: each file of the renderer's folder, by name, and its report.
    `stopped` is whether a browser drew nothing, so the files hold no image."""

    files: dict[str, bytes]
    report: dict[str, Any]
    stopped: bool = False


def opened(root: Path, name: str) -> pl.Project:
    """The piece `name` under the lock its `piece.yaml` holds. Raises Refused where it has
    no lock, its lock does not hold, or its brand cannot be read. A version not yet released
    under a final or a published piece's lock holds, and draws."""
    found = location.for_reading(root)
    if found is None:
        raise pl.Refused(f"the project holds no visual work, so no piece `{name}`")
    piece = pl.read_piece(root, found.path, name)
    held = libraries.Held(root, found.path)
    faults = [
        finding
        for finding in checks.lock_findings(held, piece)
        if finding.code != checks.LOCK_NOT_RELEASED
    ]
    if faults:
        said = "; ".join(checks.said(finding) for finding in faults)
        raise pl.Refused(f"the lock of {piece.file(pl.PIECE_FILE)} cannot be drawn: {said}")
    try:
        return pl.Project(piece, piece.lock, held)
    except tokens.TokenError as exc:
        said = "; ".join(finding.message for finding in exc.findings)
        raise pl.Refused(f"the brand of `{name}` cannot be read: {said}") from exc


def scenes(
    project: pl.Project,
    languages: Sequence[str],
    keys: Sequence[str] | None = None,
    *,
    facts: layout.Facts,
) -> list[tuple[str, SceneResult]]:
    """The scenes of `languages`, computed under the lock: one for each key over the size
    axes, or each that serves one of the combinations `keys`. `facts` fills the facts of
    its export, as a preview's do (`exports.preview_filling`, DEC-016 point 5). Raises
    Refused where a font cannot measure the text."""
    try:
        return project.scenes(languages, keys, facts=facts)
    except MissingFont as exc:
        raise pl.Refused(f"`{project.piece.name}` cannot be drawn: {exc}") from exc


@dataclass(frozen=True)
class Measured:
    """What the scene checks found over the scenes a run computes for them (DEC-062 point 1):
    each finding as its check gives it, scene by scene; each scene that could not be
    computed, by its language and its key over the size axes, with why; each scene the
    checks' code stopped on, the same way; the capability's version that ran; and each scene
    computed of a language drawn, at every size, since one page file may hold them all
    (DEC-102 point 1)."""

    found: tuple[Found, ...]
    uncomputed: Mapping[tuple[str, str], str]
    stopped: Mapping[tuple[str, str], str]
    version: str
    scenes: Results = ()


def measured(
    project: pl.Project, wanted: Asked, *, facts: layout.Facts
) -> tuple[list[tuple[str, SceneResult]], Measured]:
    """The scenes a run draws, and what the scene checks find over the scenes the step
    computes for them (DEC-062 point 1). It computes each key over the size axes of each
    language it draws, as a render does, since a check may compare a piece's sizes, and of
    every language where a check compares languages (`SceneCheck.compares`), each filled by
    `facts` as its images are. The checks run as a render runs them (`checks.found_in`). A
    scene it computes only for the findings that cannot be computed, and a scene the checks'
    code stops on, stop no image of the keys asked for. Raises Refused where a font cannot
    measure the text of a scene it draws."""
    compared = {axis for check in checks.SCENE_CHECKS for axis in check.compares}
    piece = project.piece
    languages = [
        language
        for language in piece.languages
        if language in wanted.languages or LANGUAGES in compared
    ]
    drawn_sizes = {project.size_key(key) for key in wanted.keys}
    results: list[tuple[str, SceneResult]] = []
    uncomputed: dict[tuple[str, str], str] = {}
    for language in languages:
        for size in project.size_keys:
            serving = next(key for key in project.keys if project.size_key(key) == size)
            try:
                results.extend(project.scenes([language], [serving], facts=facts))
            except MissingFont as exc:
                if language in wanted.languages and size in drawn_sizes:
                    raise pl.Refused(f"`{piece.name}` cannot be drawn: {exc}") from exc
                uncomputed[language, size] = str(exc)
    stopped: dict[tuple[str, str], str] = {}
    found = checks.found_in(project, results, stopped)
    drawn = [
        (language, result)
        for language, result in results
        if language in wanted.languages and result.scene.size_key in drawn_sizes
    ]
    version = ".".join(str(part) for part in libraries.installed_release())
    held = tuple(each for each in results if each[0] in wanted.languages)
    return drawn, Measured(tuple(found), uncomputed, stopped, version, held)


def first_key(project: pl.Project) -> str:
    """The key drawn by default: the first in the order a picture's variant uses, so the
    combination of defaults wherever the piece names it (DEC-015 point 5)."""
    return keys.variant_key(project.keys)


def asked(
    project: pl.Project,
    *,
    languages: Sequence[str] = (),
    every_language: bool = False,
    named_keys: Sequence[str] = (),
    every_key: bool = False,
    pages: Sequence[str] = (),
    renderer: str | None = None,
    forced: bool = False,
) -> Asked:
    """What a caller's choices ask of `project`. Raises Refused for a language or a key the
    piece does not name, naming those it does, for a renderer the step does not read, and for
    forced colours through the SVG renderer, naming the HTML renderer's where the piece goes
    through the SVG renderer by default (DEC-027 point 1)."""
    piece = project.piece
    if renderer is not None and renderer not in RENDERERS:
        raise pl.Refused(
            f"the viewing step reads no renderer `{renderer}`: it reads "
            f"{' and '.join(f'`{each}`' for each in RENDERERS)}"
        )
    through = renderer or renderer_of(piece)
    if forced and through == SVG:
        said = (
            f"resvg draws the SVG renderer's pages and knows no forced colours, so `{ASK_FORCED}` "
            f"draws only the HTML renderer's"
        )
        if renderer is None:
            said += (
                f". `{piece.name}` goes through the SVG renderer by default: `pkit visual look "
                f"{piece.name} --renderer {HTML} {ASK_FORCED}` draws its HTML renderer's pages"
            )
        raise pl.Refused(said)
    held = piece.languages
    chosen = _chosen(languages, held, "language", piece.name, every_language) or held[:1]
    named = _chosen(named_keys, project.keys, "key", piece.name, every_key)
    return Asked(tuple(chosen), tuple(named or [first_key(project)]), tuple(pages), through, forced)


def renderer_of(piece: pl.Piece) -> str:
    """The renderer a run reads `piece` through by default: the HTML renderer where it declares
    `html`, since a reviewer of a web page should see that page, and the SVG renderer
    otherwise (DEC-020 point 5)."""
    return HTML if HTML in piece.exports else SVG


def folder_of(name: str, renderer: str) -> str:
    """The folder of the piece `name`'s images through `renderer`, relative to the project
    root: `<piece>/` for the SVG renderer's, and `<piece>.<renderer>/` beside it for another's,
    a name no piece can take, since a piece's name holds no `.` (DEC-020 point 5)."""
    return f"{FOLDER}/{name}" if renderer == SVG else f"{FOLDER}/{name}.{renderer}"


def browser_found(root: Path) -> dict[str, Any]:
    """The browser a run would draw the HTML renderer's pages through: its program, or None,
    whether the configuration names it, where the step looked where it found none, and the
    forced palettes it can draw where asked (DEC-027 point 2). Starts nothing. Raises Refused
    where the configuration cannot be read."""
    named = browser_named(root)
    palettes = [palette.name for palette in viewing_browser.PALETTES]
    found: dict[str, Any] = {"program": None, "named": named is not None, "looked": []}
    try:
        found["program"] = str(viewing_browser.find(named))
    except viewing_browser.Stopped as stop:
        found["looked"] = list(stop.looked)
    return {**found, "forced-palettes": palettes}


def _chosen(
    given: Sequence[str], held: Sequence[str], what: str, piece: str, every: bool
) -> list[str]:
    """The ones of `held` a caller named, each once, in `held`'s order, or all of them."""
    unknown = [each for each in given if each not in held]
    if unknown:
        raise pl.Refused(
            f"`{piece}` has no {what} `{unknown[0]}`: it has {', '.join(f'`{h}`' for h in held)}"
        )
    return list(held) if every else [each for each in held if each in given]


def pages_of(scene: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The scene's pages, as groups, in order."""
    found = {element["id"]: element for element in _elements(scene)}
    return [found[trace] for trace in scene.get("pages", []) if trace in found]


def _elements(parent: Mapping[str, Any]) -> Iterator[Mapping[str, Any]]:
    """Every element under `parent`, in drawing order."""
    for child in parent.get("children", []):
        yield child
        yield from _elements(child)


def _numbers(scene: Mapping[str, Any], named: Sequence[str]) -> list[int]:
    """The page numbers, from 1, of the pages `named` by a number or a trace id, in order;
    every page where none is named. Raises Refused for one the scene does not hold."""
    traces = list(scene.get("pages", []))
    if not named:
        return list(range(1, len(traces) + 1))
    chosen = set()
    for page in named:
        if page in traces:
            chosen.add(traces.index(page) + 1)
        elif page.isdecimal() and 1 <= int(page) <= len(traces):
            chosen.add(int(page))
        else:
            raise pl.Refused(
                f"`{scene.get('piece')}` has no page `{page}` in `{scene.get('language')}`: it "
                f"has {len(traces)}, from 1, which `pkit visual pages {scene.get('piece')}` lists"
            )
    return sorted(chosen)


def view(project: pl.Project, results: Results, wanted: Asked, found: Measured) -> Viewed:
    """The images, the frames and the report of a run, through the renderer `wanted` names,
    the report giving each image what the checks `found` that holds on it. Writes only
    transient files, in a temporary folder of the clone's local folder, which it removes: the
    SVG renderer's faces (DEC-015 point 2), or the HTML renderer's page files and the
    browser's profile (DEC-020 point 5). Raises Refused for a page the scene does not hold,
    or that cannot be drawn."""
    shown = {
        (language, result.scene.size_key): (
            scene := result.scene.to_dict(),
            _numbers(scene, wanted.pages),
        )
        for language, result in results
    }
    local = project.root / LOCAL
    if wanted.renderer == HTML:
        return _through_a_browser(project, wanted, shown, local, found)
    local.mkdir(parents=True, exist_ok=True)
    made = _Made(project, SVG, found)
    with tempfile.TemporaryDirectory(prefix="faces-", dir=local) as faces:
        for language, (key,), drawn in pl.drawn(project, results, SVG, wanted.keys):
            scene, numbers = shown[language, project.size_key(key)]
            handed = project.env.handed(scene, key)
            for number in numbers:
                made.add(scene, language, key, number, drawn, Path(faces), handed)
            made.lost(scene, language, key, numbers, drawn.losses)
    return made.viewed()


#: Each scene, by its language and its key over the size axes, and the numbers of the pages
#: a run draws of it.
_Shown = Mapping[tuple[str, str], tuple[Mapping[str, Any], list[int]]]


@dataclass(frozen=True)
class _PageFile:
    """One size of a page file a run draws: the file's name, its language, the size's keys in
    it, the renderer's bytes, the width of the size's widest page, the size's scene with the
    numbers of the pages drawn of it, the device
    scale they share, the regions of each page drawn, by its number, the regions of the first
    screen of each page drawn, by its number, none where it has no image of its own (DEC-080
    point 4), each key drawn out of it with its signals, in the order of its keys, and the key
    each forced palette shows, by the palette's name, none where the run asks for none."""

    name: str
    language: str
    keys: tuple[str, ...]
    document: bytes
    width: float
    scene: Mapping[str, Any]
    numbers: list[int]
    scale: float
    bands: Mapping[int, tuple[Region, ...]]
    screens: Mapping[int, tuple[Region, ...]]
    modes: Mapping[str, Mapping[str, str]]
    forced: Mapping[str, str] = field(default_factory=dict[str, str])


def _through_a_browser(
    project: pl.Project,
    wanted: Asked,
    shown: _Shown,
    local: Path,
    found: Measured,
) -> Viewed:
    """The HTML renderer's page files, each drawn as it was written, in one browser start for
    each size drawn of it, and where the caller asks, in a second start in the browser's forced
    palettes (DEC-020 points 5 and 8, DEC-027 point 3, DEC-102 point 5). Every refusal
    comes before a file is written. A stop of any start gives the page files and a report that
    says what stopped it, and no image."""
    made = _Made(project, HTML, found, wanted.forced)
    planned = []
    close: list[str] = []
    for language, held, drawn in pl.drawn(project, found.scenes, HTML, wanted.keys):
        name = f"{project.piece.name}.{language}.{held[0]}.html"
        made.page_file(language, held, name, drawn.document)
        scenes = {
            result.scene.size_key: result.scene.to_dict()
            for at, result in found.scenes
            if at == language
        }
        sizes = page_drawings.by_size({key: scenes[project.size_key(key)] for key in held}, held)
        close += _too_close({size: scenes[size] for size in sizes}, language, wanted, sizes)
        for size, of_size in sizes.items():
            if not any(key in wanted.keys for key in of_size):
                continue
            scene, numbers = shown[language, size]
            each = _planned(project, made, wanted, name, language, of_size, drawn, scene, numbers)
            planned.append(each)
            drawn_in = [
                *((key, "") for key in each.modes),
                *((key, palette) for palette, key in each.forced.items()),
            ]
            for key, palette in drawn_in:
                lost = [loss for loss in drawn.losses if loss.key in (None, key)]
                made.lost(scene, language, key, numbers, lost, palette)
    named = browser_named(project.root)
    local.mkdir(parents=True, exist_ok=True)
    forcing = False
    try:
        if close:
            raise viewing_browser.Stopped("; ".join(close))
        program = viewing_browser.find(named)
        drawings = []
        with tempfile.TemporaryDirectory(prefix="page-files-", dir=local) as held:
            for each in planned:
                forcing = False
                drawing = _drawn(each, Path(held), program, local)
                forcing = bool(each.forced)
                forced_drawing = _drawn(each, Path(held), program, local, True) if forcing else None
                drawings.append((each, drawing, forced_drawing))
    except viewing_browser.Stopped as stop:
        return made.stopped(stop, forcing)
    for each, drawing, forced_drawing in drawings:
        made.through(each, drawing, program)
        if forced_drawing is not None:
            made.through(each, forced_drawing, program)
    return made.viewed()


def _planned(
    project: pl.Project,
    made: _Made,
    wanted: Asked,
    name: str,
    language: str,
    held: Sequence[str],
    drawn: Any,
    scene: Mapping[str, Any],
    numbers: list[int],
) -> _PageFile:
    """The size `scene` is drawn at in the page file `name`, as a run draws it: `held` its keys
    there, and `numbers` the pages drawn of it. Raises Refused for a page that cannot be
    drawn."""
    declared = seam.declaration(HTML, seam.RENDERER)
    combinations = dict(zip(project.keys, project.combinations, strict=True))
    every = pages_of(scene)
    scale = device_scale([every[number - 1] for number in numbers])
    regions = {number: bands(every[number - 1], scale) for number in numbers}
    for number in numbers:
        _refuse_a_size(project, every[number - 1], scale, regions[number])
    modes = {
        key: signals_of(declared, HTML, combinations[key]) for key in held if key in wanted.keys
    }
    forced = {
        palette.name: key_shown(
            declared, HTML, {key: combinations[key] for key in held}, palette.signals
        )
        for palette in (viewing_browser.PALETTES if wanted.forced else ())
    }
    screens = {}
    for number in numbers:
        heights = [made.screen(scene, language, key, number) for key in modes]
        height = heights[0] if heights else None
        screens[number] = () if height is None else first_screen(every[number - 1], scale, height)
    width = max(float(page["width"]) for page in every)
    return _PageFile(
        name,
        language,
        tuple(held),
        drawn.document,
        width,
        scene,
        numbers,
        scale,
        regions,
        screens,
        modes,
        forced,
    )


def _too_close(
    scenes: Mapping[str, Mapping[str, Any]],
    language: str,
    wanted: Asked,
    sizes: Mapping[str, Sequence[str]],
) -> Iterator[str]:
    """Each size a run draws out of the page file that holds `scenes`, by their keys over the
    size axes, that the window it is drawn in would not show, since a larger lies too close
    above it (DEC-102 point 5). `sizes` gives the keys the file holds of each."""
    shown = page_drawings.windows(scenes)
    for size, held in sizes.items():
        width = shared_files.page_width(scenes[size])
        if width is None or not any(key in wanted.keys for key in held):
            continue
        window = viewing_browser.window_width(width)
        other = window_sizes.shown_at(shown, window)
        if other != size:
            yield (
                f"in `{language}`, the sizes `{size}` and `{other}` lie too close: the window "
                f"that draws `{size}`, {window:g} px wide, shows `{other}`, whose pages are "
                f"{shared_files.page_width(scenes[other]):g} px wide, so no image shows `{size}`"
            )


def _drawn(
    planned: _PageFile, folder: Path, program: Path, local: Path, forced: bool = False
) -> viewing_browser.Drawing:
    """One page file through the browser `program`, written in `folder` under its own name
    with the renderer's bytes, so the browser reads it as the renderer wrote it: each key
    drawn in its signals, or where `forced`, in a start of its own, each forced palette. The
    browser's profile lies in `local`, which the module removes. Raises Stopped."""
    file = folder / planned.name
    file.write_bytes(planned.document)
    every = pages_of(planned.scene)
    pages = [
        browser_page(
            every[number - 1],
            planned.bands[number],
            () if forced else planned.screens.get(number, ()),
        )
        for number in planned.numbers
    ]
    signals = signals_read(seam.declaration(HTML, seam.RENDERER), HTML)
    if forced:
        return viewing_browser.draw_forced(
            file, pages, planned.scale, program, local, signals=signals, width=planned.width
        )
    modes = list(planned.modes.values())
    return viewing_browser.draw(
        file,
        pages,
        planned.scale,
        program,
        local,
        signals=signals,
        modes=modes,
        width=planned.width,
    )


def signals_read(declared: Mapping[str, Any], form: str) -> dict[str, tuple[str, ...]]:
    """Each reader's signal a file of the format `form` reads, as the renderer's declaration
    pairs its modes, with each value it pairs a mode with, the value of a reader with no
    preference first (DEC-023 point 5)."""
    pairs = declared.get("holds-modes", {}).get(form, {})
    return {pair["signal"]: tuple(pair["pairs"].values()) for pair in pairs.values()}


def signals_of(
    declared: Mapping[str, Any], form: str, combination: Mapping[str, str]
) -> dict[str, str]:
    """The signals a reader of the combination `combination` gives a file of the format `form`:
    every signal it reads (`signals_read`), each at the value its axis's mode there pairs with
    in the renderer's declaration (DEC-023 point 6). A mode that pairs with none lies in a
    file of its own, which no rule on that signal parts, so its signal takes the value of a
    reader with no preference."""
    pairs = declared.get("holds-modes", {}).get(form, {})
    found = {}
    for axis, pair in pairs.items():
        values = pair["pairs"]
        found[pair["signal"]] = values.get(combination.get(axis), next(iter(values.values())))
    return found


def key_shown(
    declared: Mapping[str, Any],
    form: str,
    held: Mapping[str, Mapping[str, str]],
    signals: Mapping[str, str],
) -> str:
    """The key of a file of the format `form` that a reader whose browser sets `signals` gets,
    of the keys `held`, each with its combination, the first naming the file (DEC-027 point 2).
    As the renderer writes the file, the first key's values hold under any signals, and each
    other key's hold where each signal that parts it from the first takes its value in
    `signals`, the rule of more such signals after the rule of fewer, so a later rule wins
    (DEC-023 point 4)."""
    given = {key: signals_of(declared, form, combination) for key, combination in held.items()}
    first = next(iter(given.values()))
    found, most = next(iter(given)), 0
    for key, each in given.items():
        parted = {signal: value for signal, value in each.items() if value != first[signal]}
        if len(parted) >= most and all(signals.get(s) == v for s, v in parted.items()):
            found, most = key, len(parted)
    return found


def browser_page(
    page: Mapping[str, Any], regions: Sequence[Region] = (), screen: Sequence[Region] = ()
) -> viewing_browser.Page:
    """`page` as the browser's reads take it: its trace id and size, each of its texts in the
    tree's order, with the spans of each line, the bands among `regions` it is drawn in, none
    where one image shows it whole, and the regions of its first screen `screen` is drawn in,
    none where it takes no image of its own (DEC-080 point 4)."""
    texts = tuple(
        viewing_browser.Text(
            element["id"],
            tuple(
                tuple(str(span["text"]) for span in line.get("spans", []))
                for line in element.get("lines", [])
            ),
        )
        for element in _elements(page)
        if element.get("type") == "text"
    )
    width, height = float(page["width"]), float(page["height"])
    shown = tuple((top, tall) for top, tall in screen)
    return viewing_browser.Page(page["id"], width, height, texts, _handed(regions), shown)


def _refuse_a_size(
    project: pl.Project, page: Mapping[str, Any], scale: float, regions: Sequence[Region]
) -> None:
    """Refuse a page with no size, or one whose image, or the image of one of its bands
    `regions` holds, takes more than `viewing_tool.MOST_PIXELS` at `scale` device pixels to a
    px, as the SVG renderer's pages are refused, before the browser is asked."""
    width, height = float(page["width"]), float(page["height"])
    most = viewing_tool.MOST_PIXELS
    tallest = max((region.height for region in regions), default=height)
    what = "the page" if len(regions) < 2 else "a band of the page"
    if min(width, height) <= 0:
        said = f"the page measures {width:g} by {height:g} px"
    elif width * tallest * scale**2 > most:
        said = f"at {scale:g} device pixels to a px {what} takes more than {most}"
    else:
        return
    raise _cannot_draw(project, page, "the browser", said)


def _cannot_draw(project: pl.Project, page: Mapping[str, Any], tool: str, said: str) -> pl.Refused:
    """The refusal of a page `tool` cannot draw, for the reason `said`."""
    piece = project.piece.name
    said = f"{tool} cannot draw page {page['id']} of `{piece}`: {said}"
    # The check reads no picture of a final piece (DEC-017 point 4).
    if not project.piece.final:
        said += f". `pkit visual check {piece}` names what the piece still owes"
    return pl.Refused(said)


class _Made:
    """What a run has drawn so far, through `renderer`, what the checks `found`, and whether
    it asks for the browser's forced palettes too."""

    def __init__(
        self, project: pl.Project, renderer: str, found: Measured, forced: bool = False
    ) -> None:
        self.project = project
        self.renderer = renderer
        self.found = found
        self.forced = forced
        self.document = project.values()
        self.files: dict[str, bytes] = {}
        self.tool: dict[str, Any] | None = viewing_tool.TOOL if renderer == SVG else None
        self.stop: dict[str, Any] | None = None
        self.page_files: list[dict[str, Any]] = []
        self.images: list[dict[str, Any]] = []
        self.first_screens: list[dict[str, Any]] = []
        self.words: list[dict[str, Any]] = []
        self.dropped: list[dict[str, Any]] = []
        self.by_picture: list[dict[str, Any]] = []
        self.otherwise: list[dict[str, Any]] = []
        self.profiles: list[dict[str, Any]] = []
        self.refused: list[dict[str, Any]] = []
        self.losses: list[dict[str, Any]] = []
        self.screens: list[dict[str, Any]] = []
        self._screened: bool | None = None

    def screen(
        self, scene: Mapping[str, Any], language: str, key: str, number: int
    ) -> float | None:
        """The height of the screen of page `number` of `scene` in the key `key`, entered in
        the report's list of screens, or None where the page has no screen (DEC-080 points 1
        and 4)."""
        if self._screened is None:
            self._screened = has_screen(self.project)
        if not self._screened:
            return None
        page = pages_of(scene)[number - 1]
        height = screen_height(page, self.project.size_of(self.project.size_key(key)))
        self.screens.append(
            {
                "language": language,
                "key": key,
                "page": page["id"],
                "number": number,
                "height": height,
                "holds-whole": holds_whole(page, height),
            }
        )
        return height

    def add(
        self,
        scene: Mapping[str, Any],
        language: str,
        key: str,
        number: int,
        drawn: Any,
        faces: Path,
        handed: Mapping[str, seam.Shown],
    ) -> None:
        """One page of the SVG renderer's, of one language and key: its image, or an image of
        each of its bands, with their frames, and what the report says of it, each picture
        `handed` that carries a colour profile among it."""
        page = pages_of(scene)[number - 1]
        at = {"language": language, "key": key, "page": page["id"]}
        drawn_at = page_scale(page)
        regions = bands(page, drawn_at)
        screen = self.screen(scene, language, key, number)
        screened = () if screen is None else first_screen(page, drawn_at, screen)
        try:
            image = viewing_tool.draw(
                drawn.pages[number - 1].svg,
                drawn_at,
                faces,
                line_widths(page),
                regions=_handed(regions),
                screen=tuple((top, height) for top, height in screened),
            )
        except viewing_tool.ToolFailed as exc:
            raise _cannot_draw(self.project, page, "the tool", str(exc)) from exc
        narrow = too_wide(page, drawn_at)
        for band, each in zip(_numbered(regions), image.images, strict=True):
            self._image(
                scene, language, key, number, each.image, each.width, each.height, band, narrow
            )
        if screened:
            for band, each in zip(_numbered(screened), image.screen, strict=True):
                self._image(
                    scene,
                    language,
                    key,
                    number,
                    each.image,
                    each.width,
                    each.height,
                    band,
                    narrow,
                    first=screened[0],
                )
        self.dropped.extend(
            {
                **at,
                "element": each.element,
                "text": each.text,
                "why": each.why,
                "whole": each.whole,
            }
            for each in image.dropped
        )
        self.dropped.extend(
            {
                **at,
                "element": each.element,
                "text": each.text,
                "why": each.why,
                "share": round(each.share, SHARE_PLACES),
                **({ISLAND: True} if each.island else {}),
            }
            for each in image.lost
        )
        self.by_picture.extend(
            {**at, "element": text["id"], "text": text["text"], "image": text["drawn-by"]}
            for text in _elements(page)
            if drawn_titles.picture_of(text, [handed]) is not None
        )
        self.otherwise.extend({**at, **each} for each in drawn_otherwise(page))
        self.profiles.extend({**at, **each} for each in with_profiles(page, handed))

    def page_file(self, language: str, keys: Sequence[str], name: str, document: bytes) -> None:
        """A page file the HTML renderer wrote, left beside the images as it was written: the
        keys it holds, the first naming it."""
        self.files[name] = document
        self.page_files.append(
            {"language": language, "key": keys[0], "keys": list(keys), "file": name}
        )

    def through(self, planned: _PageFile, drawing: viewing_browser.Drawing, program: Path) -> None:
        """The pages of one page file a browser drew, in each key drawn out of it, or in each
        forced palette, by the key it shows: each image and its frames, and what the report
        says of them (DEC-020 point 6, DEC-023 point 6, DEC-027 point 5)."""
        name, _, version = drawing.browser.partition("/")
        self.tool = {"name": name, "version": version, "program": str(program)}
        keys = iter(planned.modes)
        for shown in drawing.shown:
            key = planned.forced[shown.palette] if shown.palette else next(keys)
            self._through_in(planned, key, shown)

    def _through_in(self, planned: _PageFile, key: str, shown: viewing_browser.Shown) -> None:
        """The pages of one page file a browser drew in the key `key`, under the forced palette
        `shown` names, if any."""
        every = pages_of(planned.scene)
        numbers = {every[number - 1]["id"]: number for number in planned.numbers}
        for image in shown.images:
            number = numbers[image.page]
            screen = planned.screens.get(number, ()) if image.screen else ()
            regions = _numbered(screen or planned.bands[number])
            self._image(
                planned.scene,
                planned.language,
                key,
                number,
                image.image,
                image.width,
                image.height,
                regions[image.band - 1] if image.band else None,
                too_wide(every[number - 1], planned.scale),
                shown.palette,
                screen[0] if screen else None,
            )
        where = {"language": planned.language, "key": key, **self._forced_in(shown.palette)}
        read = shown.read
        self.words.extend(
            {
                **where,
                "page": each.page,
                "element": each.element,
                "scene": [list(line) for line in each.scene],
                "document": [[list(line) for line in held] for held in each.document],
            }
            for each in read.words
        )
        self.dropped.extend(
            {
                **where,
                "page": each.page,
                "element": each.element,
                "text": each.text,
                "why": each.why,
                **({} if each.share is None else {"share": round(each.share, SHARE_PLACES)}),
                **({ISLAND: True} if each.island else {}),
            }
            for each in read.dropped
        )
        texts = {each["id"]: each for page in every for each in _elements(page)}
        self.by_picture.extend(
            {
                **where,
                "page": page,
                "element": element,
                "text": texts[element]["text"],
                "image": texts[element]["drawn-by"],
            }
            for page, element in read.by_picture
        )
        self.otherwise.extend(
            {
                **where,
                "page": each.page,
                "element": each.element,
                "text": each.text,
                "why": viewing_browser.NO_FACE,
                "family": each.family,
                "weight": each.weight,
            }
            for each in read.no_face
        )
        self.otherwise.extend(
            {
                **where,
                "page": each.page,
                "element": each.element,
                "text": each.text,
                "why": viewing_browser.MACHINE_FONT,
                "fonts": list(each.fonts),
            }
            for each in read.machine_fonts
        )
        self.refused.extend({**where, "url": url} for url in read.refused)

    def _image(
        self,
        scene: Mapping[str, Any],
        language: str,
        key: str,
        number: int,
        image: bytes,
        width: int,
        height: int,
        band: _Band | None = None,
        narrow: bool = False,
        palette: str = "",
        first: Region | None = None,
    ) -> None:
        """One page's image, or one band's, its frames, and its entry in the report. `narrow`
        says the page is too wide for its smallest text to read (DEC-022 point 7). An image
        under the forced palette `palette` lies in that palette's folder (DEC-027 point 5).
        Given `first`, the strip its first screen's first image shows, it is an image of the
        page's first screen, or of a band of it, numbered among that screen's (DEC-080 point
        4)."""
        piece = self.project.piece.name
        every = pages_of(scene)
        page = every[number - 1]
        at = {"language": language, "key": key, "page": page["id"], **self._forced_in(palette)}
        stem = f"{piece}.{language}.{key}" + (f".{number}" if len(every) > 1 else "")
        stem += f".{FIRST_SCREEN}" if first else ""
        stem += f".band-{band.number}" if band else ""
        stem = f"{FORCED_FOLDER.format(palette)}/{stem}" if palette else stem
        held = {"band": band.said()} if band else {}
        region = band.region if band else first
        self.files[f"{stem}.png"] = image
        self.files[f"{stem}.frames.json"] = _json(
            {
                **at,
                "number": number,
                **({FIRST_SCREEN: True} if first else {}),
                **held,
                "image": f"{stem}.png",
                "pixels": {"width": width, "height": height},
                "lock": self.project.lock,
                "elements": frames(page, width, height, region),
            }
        )
        beside = self.project.beside_colours()
        ground = draws_ground(page, pl.colours_at(self.document, key, scene, beside))
        (self.first_screens if first else self.images).append(
            {
                **at,
                "number": number,
                **held,
                "image": f"{stem}.png",
                "frames": f"{stem}.frames.json",
                "pixels": {"width": width, "height": height},
                ON_WHITE if self.renderer == SVG else ON_BROWSER_GROUND: not ground,
                **({TOO_WIDE: True} if narrow else {}),
            }
        )

    def lost(
        self,
        scene: Mapping[str, Any],
        language: str,
        key: str,
        numbers: Sequence[int],
        losses: Sequence[seam.Loss],
        palette: str = "",
    ) -> None:
        """Each loss of the pages drawn, known before the renderer ran or reported as it
        drew, whether or not the piece accepts it (DEC-015 point 3), under the forced palette
        `palette`, if any."""
        declared = seam.declaration(self.renderer, seam.RENDERER)
        pages = pages_of(scene)
        owners = {
            element["id"]: pages[number - 1]["id"]
            for number in numbers
            for element in _elements(pages[number - 1])
        }
        colours = checks.colours_of(self.project, scene)
        known = checks.losses(scene, declared, colours)
        for loss in (*known, *(each for each in losses if each not in known)):
            if loss.what in owners:
                self.losses.append(
                    {
                        "language": language,
                        "key": key,
                        "page": owners[loss.what],
                        **self._forced_in(palette),
                        "plugin": loss.plugin,
                        "what": loss.what,
                        "did": loss.did,
                        "why": loss.why,
                        "accepted": checks.accepted(loss, self.project.piece.accepted_losses),
                    }
                )

    def _forced_in(self, palette: str) -> dict[str, Any]:
        """The field that names the forced palette an image, or an entry that lies on one, was
        drawn in: none for the SVG renderer's, and empty for an image under none."""
        return {FORCED: palette or None} if self.renderer == HTML else {}

    def stopped(self, stop: viewing_browser.Stopped, forcing: bool = False) -> Viewed:
        """What a stop gives: the page files, and a report that says what stopped the browser,
        what is missing and how to go on, and no image (DEC-020 point 8, DEC-024 point 4).
        `forcing` says it stopped a start that forced its colours, whose ways on name a run
        without forced colours too (DEC-027 point 4)."""
        self.stop = {
            "what": stop.what,
            "looked": list(stop.looked),
            "program": stop.program,
            "said": stop.said,
            "sandbox": stop.sandbox,
            "as-root": stop.as_root,
            "forcing": forcing,
            "go-on": ways_on(self.project.piece.name, forcing),
            "for-an-agent": FOR_AN_AGENT,
        }
        return self.viewed()

    def viewed(self) -> Viewed:
        declared = seam.declaration(self.renderer, seam.RENDERER)
        report: dict[str, Any] = {
            "piece": self.project.piece.name,
            "lock": self.project.lock,
            "renderer": {"name": self.renderer, "version": declared["version"]},
            "tool": self.tool,
            **self.checked(),
        }
        if self.renderer == SVG:
            report.update(images=self.images, dropped=self.dropped)
            report[FIRST_SCREENS] = self.first_screens
            report[SCREENS] = self.screens
            report["losses"] = self.losses
            report[BY_PICTURE] = self.by_picture
            report["drawn-otherwise"] = self.otherwise
            report["profiles"] = self.profiles
            return Viewed({**self.files, REPORT: _json(report)}, report)
        if self.stop is None and self.tool is not None:
            report["stands-for"] = (
                f"each image shows how {self.tool['name']} {self.tool['version']} drew the page, "
                f"and stands for no other browser"
            )
        report[FORCED] = self._forced_said()
        report["stopped"] = self.stop
        report["page-files"] = self.page_files
        report.update(images=self.images, words=self.words, dropped=self.dropped)
        report[FIRST_SCREENS] = self.first_screens
        report[SCREENS] = self.screens
        report["losses"] = self.losses
        report[BY_PICTURE] = self.by_picture
        report["drawn-otherwise"] = self.otherwise
        report["refused"] = self.refused
        return Viewed({**self.files, REPORT: _json(report)}, report, self.stop is not None)

    def checked(self) -> dict[str, Any]:
        """What the report says of the checks (DEC-062 points 1 and 2): the capability's
        version that ran, and the reach of each check that states one, by its id, as the code
        that ran states it; each image's findings, the checks that measured it and those
        that did not, with why, written into its entry; and the findings it gives to no
        image drawn, `on-no-image`, each once for each key it holds for."""
        reaching = [check for check in checks.SCENE_CHECKS if check.reach is not None]
        reading = checks.Reading(self.project.held)
        given: dict[int, set[str]] = {}
        for image in (*self.images, *self.first_screens):
            held: list[dict[str, Any]] = []
            for index, each in enumerate(self.found.found):
                key = _holds_on(self.project, each, image)
                if key is None:
                    continue
                given.setdefault(index, set()).add(key)
                if not self._listed(each, image):
                    held.append(_said_found(self.project, reading, each, key))
            image["findings"] = held
            unmeasured = {check.id: self._unmeasured(check, image) for check in reaching}
            image["measured-by"] = [check.id for check in reaching if not unmeasured[check.id]]
            image["not-measured"] = [
                {"check": id_, "why": why} for id_, why in unmeasured.items() if why
            ]
        apart = [
            _said_found(self.project, reading, each, key)
            for index, each in enumerate(self.found.found)
            for key in each.combinations or (each.size or "",)
            if key not in given.get(index, set())
        ]
        return {
            "capability": {"name": CAPABILITY, "version": self.found.version},
            "reaches": {check.id: check.reach_said() for check in reaching},
            "on-no-image": apart,
        }

    def _listed(self, found: Found, image: Mapping[str, Any]) -> bool:
        """Whether the report lists `found` on `image` in an entry of its own, as a loss in
        its list of losses, so it is not given again (DEC-062 point 1)."""
        extra = found.finding.extra
        return found.check is checks.LOSSES and any(
            entry["plugin"] == extra.get("plugin")
            and entry["what"] == extra.get("what")
            and all(entry.get(at) == image.get(at) for at in ("language", "key", "page", FORCED))
            for entry in self.losses
        )

    def _unmeasured(self, check: SceneCheck, image: Mapping[str, Any]) -> str:
        """Why `check` did not measure `image`, or "" where it did (DEC-062 point 2): the
        checks' code stopped on the image's scene, or on a scene the check compares with it,
        or a scene it compares could not be computed; or it is a check of colour, and the
        image a forced one."""
        language, size = image["language"], self.project.size_key(image["key"])
        stopped, uncomputed = self.found.stopped, self.found.uncomputed
        if (language, size) in stopped:
            return f"the checks' code stopped on this image's scene: {stopped[language, size]}"
        compared = [
            scene
            for scene in [*stopped, *uncomputed]
            if (SIZES in check.compares and scene[0] == language)
            or (LANGUAGES in check.compares and scene[1] == size)
        ]
        if compared:
            other, at = compared[0]
            if (other, at) in stopped:
                what = f"the checks' code stopped on it: {stopped[other, at]}"
            else:
                what = f"it could not be computed: {uncomputed[other, at]}"
            return f"it compares this image's scene with that of `{other}` at `{at}`, and {what}"
        if check.colour and image.get(FORCED):
            return (
                "it is a check of colour, and a forced image shows the browser's palette, which "
                "no check of colour measures"
            )
        return ""

    def _forced_said(self) -> dict[str, Any] | None:
        """What the report says of the forced palettes a run asks for: each one, the browser's
        flag that forced them, the folder of each, and what their images do not show (DEC-027
        points 5 and 6). None where it asks for none."""
        if not self.forced:
            return None
        names = [palette.name for palette in viewing_browser.PALETTES]
        tool = f"{self.tool['name']} {self.tool['version']}" if self.tool else "the browser"
        return {
            "palettes": names,
            "flag": viewing_browser.FORCING,
            "folders": {name: f"{FORCED_FOLDER.format(name)}/" for name in names},
            "does-not-show": f"each forced image shows {tool}'s own {FORCED_UNSHOWN}",
        }


def _holds_on(project: pl.Project, found: Found, image: Mapping[str, Any]) -> str | None:
    """The key `found` holds for on `image`, where it holds on it (DEC-062 point 1): the
    image's whole key for a finding of a check of colour that names its combination, else
    the key over the size axes it was found at, "" where its check gives it for every key.
    None where it holds in another language, at another key or on another page, and for a
    finding of colour that names a combination, on a forced image. A band is read as its
    page."""
    language, key, page = image["language"], image["key"], image["page"]
    if found.language not in (None, language):
        return None
    if found.size not in (None, project.size_key(key)) or found.page not in (None, page):
        return None
    if not found.combinations:
        return found.size or ""
    if image.get(FORCED) or key not in found.combinations:
        return None
    return key


def _said_found(
    project: pl.Project, reading: checks.Reading, found: Found, key: str
) -> dict[str, Any]:
    """A finding as the report gives it (DEC-062 point 1): its check's id where the check
    states a reach, else None; its label, level, location and message, as the viewing step
    reads it where it lies (`checks.Reading`), so every overlap as `box-overlap`, with nothing
    of a part's `lies-over` (DEC-066 point 2), and a failure the scene shows inside a released
    version of the project's own library at the piece's lock (DEC-079 point 4); its language,
    None where it holds in every language; the key it holds for, None where it holds at every
    key; and its page, None where its place lies on no page."""
    piece = project.piece
    finding, level = reading.read(
        checks.rooted(found.finding, piece, project.held), validation=False, piece=piece
    )
    return {
        "check": found.check.id or None,
        "label": finding.code,
        "level": level,
        "location": checks.place(finding),
        "message": finding.message,
        "language": found.language,
        "key": key or None,
        "page": found.page,
    }


#: What an agent does where a look stops: it opens no way out of the sandbox itself (DEC-024
#: point 6). It names no way out, as no stop does (DEC-024 point 4).
FOR_AN_AGENT = (
    "read a pipeline's drawings where you can reach them, or ask a person, naming these ways "
    "on. Never take this command out of the sandbox yourself, and never run a look over the "
    "folder a person's run left"
)


def ways_on(piece: str, forcing: bool = False) -> list[str]:
    """The ways on from a stop of `piece`'s HTML renderer's pages, in the order of DEC-024
    point 4: a build pipeline's drawings, a way a project may take, which show a pushed commit;
    the same look run by a person outside the sandbox, a line addressed to that person; and
    the SVG renderer's pages, which show the layout. Where the start that stopped forced its
    colours, a run without forced colours too (DEC-027 point 4)."""
    unforced = [
        f"`pkit visual look {piece} --renderer {HTML}`, without `{ASK_FORCED}`, draws the same "
        f"page files in their own colours, in a start that forces none"
    ]
    return [
        (
            f"a build pipeline's drawings, where the project has its pipeline draw each piece's "
            f"pages: read those of `{piece}`, kept as `{DRAWINGS}`. They show a pushed commit, "
            f'not the working tree ({DRAWINGS_PAGE}, "{DRAWINGS_SECTION}")'
        ),
        (
            f"for a person: run `pkit visual look {piece} --renderer {HTML}` once on a machine "
            f"with a browser, outside any sandbox, such as in your own terminal. It runs the "
            f"clone's scripts as they stand, with your rights"
        ),
        (
            f"`pkit visual look {piece} --renderer {SVG}` draws the same scenes through the SVG "
            f"renderer and resvg, whose images show the layout, never this page"
        ),
        *(unforced if forcing else []),
    ]


class Region(NamedTuple):
    """A strip of a page's height one image shows: its top and its height, in the page's px."""

    top: float
    height: float


@dataclass(frozen=True)
class _Band:
    """One band of a page drawn: its number, from 1, how many the page has, and its region."""

    number: int
    of: int
    region: Region

    def said(self) -> dict[str, Any]:
        """The band as the report and its frames name it."""
        top, height = self.region
        return {"number": self.number, "of": self.of, "top": top, "height": height}


def _numbered(regions: Sequence[Region]) -> list[_Band | None]:
    """Each of `regions` as an image of it is named: None for one that shows a page whole,
    and each band with its number otherwise."""
    if len(regions) < 2:
        return [None]
    return [_Band(number, len(regions), each) for number, each in enumerate(regions, 1)]


def _handed(regions: Sequence[Region]) -> tuple[tuple[float, float], ...]:
    """The regions a tool's module is handed: none for a page one image shows whole, so it
    draws that image as it always has, and each band otherwise."""
    return tuple((top, height) for top, height in regions) if len(regions) > 1 else ()


def pixels(length: float, scale: float) -> int:
    """How many pixels of an image `length` px take at `scale` pixels to a px, whole."""
    return math.ceil(round(length * scale, 6))


def _smallest_text(page: Mapping[str, Any]) -> float | None:
    """The size of `page`'s smallest text in px, or None where it holds none."""
    sizes = [
        float(run["font-size"])
        for element in _elements(page)
        for paragraph in element.get("paragraphs") or ()
        for run in paragraph
        if run.get("font-size")
    ]
    return min(sizes) if sizes else None


def scale(page: Mapping[str, Any]) -> float:
    """How many pixels of its image a px of `page` asks: `LONG_EDGE` on its long edge, or more
    where its smallest text would land under `SMALLEST_TEXT` (DEC-015 point 5). 1 for a page
    with no size, which is refused, naming its measure."""
    edge = max(float(page["width"]), float(page["height"]))
    if edge <= 0:
        return 1.0
    found = LONG_EDGE / edge
    smallest = _smallest_text(page)
    if smallest is not None:
        found = max(found, SMALLEST_TEXT / smallest)
    return found


def page_scale(page: Mapping[str, Any]) -> float:
    """How many pixels of its images a px of `page` takes through the SVG renderer: what it
    asks (`scale`), or, where its width would then pass `LONG_EDGE`, as many as let its width
    fill it, so its smallest text may not read (DEC-022 point 7)."""
    found = scale(page)
    width = float(page["width"])
    if width > 0 and pixels(width, found) > LONG_EDGE:
        return LONG_EDGE / width
    return found


def device_scale(pages: Sequence[Mapping[str, Any]]) -> float:
    """The device scale one browser start draws `pages` at: the largest `scale` any of them
    asks, since a browser's flag binds a whole start (DEC-020 point 5), rounded up to
    `SCALE_PLACES` decimals. Where the widest page would then pass `LONG_EDGE`, as many as let
    its width fit it, rounded down (DEC-022 point 7)."""
    places = 10**SCALE_PLACES
    found = math.ceil(round(max(scale(page) for page in pages) * places, 6)) / places
    widest = max(float(page["width"]) for page in pages)
    if widest > 0:
        fits = math.floor(round(LONG_EDGE / widest * places, 6)) / places
        found = min(found, max(fits, 1 / places))
    return found


def too_wide(page: Mapping[str, Any], scale: float) -> bool:
    """Whether `page` drawn at `scale` pixels to a px sets its smallest text under
    `SMALLEST_TEXT`: only a page too wide for one image whose smallest text reads is drawn so
    small (DEC-022 point 7)."""
    smallest = _smallest_text(page)
    return smallest is not None and round(smallest * scale, 6) < SMALLEST_TEXT


def bands(page: Mapping[str, Any], scale: float, height: float | None = None) -> tuple[Region, ...]:
    """The regions of `page` an image each shows at `scale` pixels to a px, top to bottom: the
    whole page, where its height fits `LONG_EDGE`, or else its bands (DEC-022 point 7). Given
    a `height`, the strip of the page from its top as tall as that, such as its first screen,
    whole or in bands, cut as the page's are (DEC-080 point 4).

    Each band is as wide as the page, and as tall as `LONG_EDGE` allows at most. The bands are
    of about one height, so none is a sliver. Each overlaps the next by the page's tallest
    line, and at most by `MOST_OVERLAP` of a band, so a line lies whole in one band. A band
    ends where the overlap holds a gap between elements, in the middle of the lowest gap
    there, and at the overlap's bottom otherwise. A gap is a strip no element's frame covers,
    but a page's ground."""
    height = float(page["height"]) if height is None else height
    if height <= 0 or pixels(height, scale) <= LONG_EDGE:
        return (Region(0.0, height),)
    most = _floored(LONG_EDGE / scale)
    overlap = min(_tallest_line(page), most * MOST_OVERLAP)
    covered = _covered(page)
    found = []
    top = 0.0
    while height - top > most:
        left = height - top
        count = math.ceil((left - overlap) / (most - overlap))
        bottom = top + min(most, (left + (count - 1) * overlap) / count)
        cut = _cut(covered, bottom - overlap, bottom)
        found.append(Region(top, round(cut - top, BAND_PLACES)))
        top = max(_floored(cut - overlap), top + 10**-BAND_PLACES)
    found.append(Region(top, round(height - top, BAND_PLACES)))
    return tuple(found)


def has_screen(project: pl.Project) -> bool:
    """Whether the pages of `project`'s piece have a screen (DEC-080 point 1): its top's
    layouts are its pages' forms, and it asks for no height, by a formula or through its
    physical size, so each page is as tall as its lowest part, as a site's is (DEC-022 point
    3). The files tell it, whichever renderer draws the pages: a page alone, and a page of a
    top that asks for a height, such as a deck's slide, have none."""
    size = project.size_keys[0]
    ctx = layout.Context(
        project.env.at(size),
        project.piece.languages[0],
        project.piece.stand_ins,
        pl.sizes_at(project.scope.axes, size),
    )
    top = ctx.component(project.piece.top)
    return top is not None and top.forms and not top.asks_for("height")


def screen_height(page: Mapping[str, Any], size: str | None) -> float:
    """How tall the screen of `page` is, drawn at the size `size`, in its px: the share of its
    width `SCREEN_SHARES` gives the size, or `SCREEN_DEFAULT`'s where it gives none, or where
    `size` is None, the page drawn at no size (DEC-080 point 1)."""
    share = SCREEN_SHARES.get(size or SCREEN_DEFAULT, SCREEN_SHARES[SCREEN_DEFAULT])
    return round(float(page["width"]) * share, BAND_PLACES)


def holds_whole(page: Mapping[str, Any], screen: float) -> bool:
    """Whether a screen `screen` px tall holds `page` whole, so a reader sees it at once: the
    line is the screen's height, with no margin (DEC-080 point 1)."""
    return round(float(page["height"]), BAND_PLACES) <= screen


def first_screen(page: Mapping[str, Any], scale: float, screen: float) -> tuple[Region, ...]:
    """The regions an image each shows of the first screen of `page`, `screen` px tall, at
    `scale` pixels to a px, the page's own: the strip whole where it fits `LONG_EDGE`, and its
    bands otherwise, cut as the page's are (DEC-080 point 4). None where the screen holds the
    page whole, since the page's own image shows its first screen."""
    if holds_whole(page, screen):
        return ()
    return bands(page, scale, screen)


def _floored(length: float) -> float:
    """`length` rounded down to `BAND_PLACES` decimals."""
    places = 10**BAND_PLACES
    return math.floor(round(length * places, 6)) / places


def _tallest_line(page: Mapping[str, Any]) -> float:
    """The line height of `page`'s tallest line, in px, 0 where it holds no text."""
    return max(
        (
            float(element.get("line-height") or 0)
            for element in _elements(page)
            if element.get("type") == "text"
        ),
        default=0.0,
    )


def _covered(page: Mapping[str, Any]) -> list[tuple[float, float]]:
    """The strips of `page`'s height the frames of its drawn elements cover, top to bottom, each
    from its top to its bottom, those that touch joined. A group draws nothing, and a box over
    the whole page is its ground, which covers no gap."""
    width, height = float(page["width"]), float(page["height"])
    spans = []
    for element, x, y in _placed(page):
        wide, tall = float(element.get("width", 0)), float(element.get("height", 0))
        ground = x <= 0 and y <= 0 and x + wide >= width and y + tall >= height
        if element.get("type") == "group" or (element.get("type") == "box" and ground):
            continue
        spans.append((y, y + tall))
    joined: list[tuple[float, float]] = []
    for top, bottom in sorted(spans):
        if joined and top <= joined[-1][1]:
            joined[-1] = (joined[-1][0], max(joined[-1][1], bottom))
        else:
            joined.append((top, bottom))
    return joined


def _cut(covered: Sequence[tuple[float, float]], low: float, high: float) -> float:
    """Where a band ends whose overlap with the next runs from `low` to `high`: in the middle
    of the lowest gap between `covered` strips there, or at `high` where it holds none."""
    gaps = []
    start = low
    for top, bottom in covered:
        if bottom < start:
            continue
        if top > high:
            break
        if top > start:
            gaps.append((start, top))
        start = max(start, bottom)
    if start < high:
        gaps.append((start, high))
    for begin, end in reversed(gaps):
        middle = _floored((begin + end) / 2)
        if begin < middle < end:
            return middle
    return _floored(high)


def line_widths(page: Mapping[str, Any]) -> dict[str, list[float]]:
    """The width the engine measured of each line of each text of `page`, by its trace id."""
    return {
        element["id"]: [float(line["width"]) for line in element["lines"]]
        for element in _elements(page)
        if element.get("lines")
    }


def _placed(page: Mapping[str, Any]) -> Iterator[tuple[Mapping[str, Any], float, float]]:
    """Each element of `page`, with where its frame's corner lies in the page: a scene
    holds a frame relative to its parent (`components.md`, What a scene holds)."""

    def walk(
        parent: Mapping[str, Any], x: float, y: float
    ) -> Iterator[tuple[Mapping[str, Any], float, float]]:
        for child in parent.get("children", []):
            left, top = x + float(child.get("x", 0)), y + float(child.get("y", 0))
            yield child, left, top
            yield from walk(child, left, top)

    return walk(page, 0.0, 0.0)


def frames(
    page: Mapping[str, Any], width: int, height: int, region: Region | None = None
) -> list[dict[str, Any]]:
    """Each element's frame in the pixels of an image of `width` by `height`, with its trace
    id, the page's own first, in drawing order (DEC-015 point 5). Of a band, `region`, each
    element the band shows, a part of it or the whole, in the band's own pixels, so a frame a
    cut crosses reaches past the image (DEC-022 point 7). A text's frame names too what
    `text_facts` gives (DEC-077 point 1)."""
    top, tall = (0.0, float(page["height"])) if region is None else region
    across, down = width / float(page["width"]), height / tall

    def frame(element: Mapping[str, Any], x: float, y: float) -> dict[str, Any]:
        box = {
            "id": element["id"],
            "type": element.get("type"),
            "x": round(x * across, 2),
            "y": round((y - top) * down, 2),
            "width": round(float(element.get("width", 0)) * across, 2),
            "height": round(float(element.get("height", 0)) * down, 2),
        }
        return {**box, **text_facts(element)} if element.get("type") == "text" else box

    def shows(element: Mapping[str, Any], y: float) -> bool:
        bottom, reach = top + tall, float(element.get("height", 0))
        return region is None or (y < bottom and y + reach > top if reach else top <= y <= bottom)

    placed = (frame(each, x, y) for each, x, y in _placed(page) if shows(each, y))
    return [frame(page, 0.0, 0.0), *placed]


def text_facts(text: Mapping[str, Any]) -> dict[str, Any]:
    """What a text's frame names beside its box, as the scene holds it (DEC-077 points 1 and
    2): its anchor, how many lines it has, and whether its component gave it its width. Each
    is the reading of the scene's code that the checks read (`scene.anchor`,
    `scene.line_count`, `scene.given_width`), and none is worked out here. None is a place,
    so a text names the same in every image and every band that shows it."""
    return {
        "text-anchor": anchor(text),
        "line-count": line_count(text),
        "given-width": given_width(text),
    }


def drawn_otherwise(page: Mapping[str, Any]) -> Iterator[dict[str, Any]]:
    """Each run of `page` the engine measured in more than one family, which the tool may
    draw otherwise than a browser does (DEC-015 point 2): it may set the whole run on a line
    in the family that holds the character the first one lacks."""
    for element in _elements(page):
        for paragraph in element.get("paragraphs") or ():
            for run in paragraph:
                families = [face.get("family") for face in run.get("fonts", [])]
                if len(set(families)) > 1:
                    yield {"element": element["id"], "text": run.get("text"), "families": families}


#: What the report says of a picture the SVG renderer's page shows with a colour profile.
WITHOUT_PROFILE = (
    "the tool may draw the picture without the colour profile it carries, so its colours "
    "may differ from those a browser draws by it"
)


def with_profiles(
    page: Mapping[str, Any], handed: Mapping[str, seam.Shown]
) -> Iterator[dict[str, Any]]:
    """Each picture `page` shows that carries a colour profile, as it is `handed` to the
    renderer, which the tool may draw without it (DEC-025 point 5, DEC-015 point 3): its
    image's trace id and the name of the file it shows. A file the reader cannot read names
    no profile here: the check names why."""
    for element in _elements(page):
        shown = handed.get(str(element.get("id"))) if element.get("type") == "image" else None
        if shown is None:
            continue
        try:
            read = pictures.read(shown.file.read_bytes(), shown.file.name)
        except (OSError, ValueError, pictures.Refused):
            continue
        if read.profile is not None:
            yield {"element": element["id"], "picture": shown.file.name, "why": WITHOUT_PROFILE}


def write(root: Path, folder: str, viewed: Viewed) -> str:
    """Replace `folder`, a renderer's folder relative to `root` (`folder_of`), by what `viewed`
    holds, as one change, and give it. No other folder is touched. Raises Refused where it is
    reached through a link, and WriteFailed."""
    path = root / folder
    pl.writable(root, path / REPORT)
    change = files.Change(root)
    if path.is_dir():
        change.replace_folder(path, viewed.files)
    else:
        change.add_folder(path, viewed.files)
    change.commit()
    return f"{folder}/"


def _json(data: Mapping[str, Any]) -> bytes:
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
