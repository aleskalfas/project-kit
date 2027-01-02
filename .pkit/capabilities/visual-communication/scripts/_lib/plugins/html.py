"""The HTML renderer: a language's scenes drawn as page files, each holding the sizes a window's
width tells apart and the modes a reader's signal names, each page real HTML text over SVG
shapes (visual-communication DEC-020 points 1 to 4, DEC-023, DEC-031 points 1 to 4, DEC-026
points 1 to 6, DEC-039 points 1 to 4, DEC-100 point 3, DEC-102 points 1 to 4, DEC-005 points 4,
5, 9 and 10).

- **What it draws** is its declaration (`html_declaration.py`): every primitive the SVG
  renderer draws. It draws only what it declares, so the losses the capability reads from
  the declaration before it runs are the ones it makes.
- **One call for a file.** `render` is handed the format, every key the file holds with its
  combination, the first naming the file, and each key's scene, colours and pictures (DEC-023
  point 2). The keys of one size share one scene, and each key's colours are its own size's.
- **A drawing for each size** (DEC-102 points 1 and 2): that size's pages, which the window
  widths it is given show, and what the drawings share, outside them all
  (`_lib/page_drawings.py`).
- **Each page scales whole on a screen** (DEC-102 point 3): one element holds all the rest of
  the page, laid out at the page's own size (`_lib/page_scaling.py`).
- **The shapes** are the canvas's (`_lib/canvas.py`), with their arrowheads and their
  pictures as the SVG renderer writes them. Only how a paint is written differs, in methods
  of this module's own.
- **A paint is a custom property** (DEC-023 point 3): one for each colour role the file
  paints, in the CSS writer's spelling (`css.name_of`), which the renderer shares and never
  reads the writer's output for. A span's colour and a shape's fill and stroke read the same
  property, so an arrowhead lies once for each role, and a colour's alpha lies in its value.
  A role with no colour in one key takes `transparent` there, so it draws nothing, and that
  key reports the loss. A role with no colour in any key is written as no role is. A step of
  an order the file paints takes a custom property of its own, `--_step-<n>`, numbered in
  the order the file first paints it, a name no role's spelling can take, and its value in
  each key is the one that comes with the scene among that key's colours (DEC-032 point 5).
- **A paint with a gradient in some key** (DEC-095 points 3 and 7) takes a custom property of
  its own, `--_gradient-<n>`, numbered in the order the file first paints it, since its
  gradient lies in its part's own coordinates. In each key the property names that key's
  gradient, which the file defines once beside its arrowheads, or holds that key's plain
  colour. The arrowhead of a line drawn so takes such a property too, for the colour at its
  end. A line the engine marks as one that can carry no gradient draws plain, and is
  reported once, since the mark holds in every key.
- **The reader's system picks a mode** (DEC-023 point 4). The plain rule holds the first key's
  values. Each other key's lie in a rule under the signals that part it from the first, after
  every rule of fewer, so a reader's signals always meet one key. Where the file holds several
  sizes, each drawing's own rules, its values in each mode among them, lie under the window widths
  that show it, and in a file of one size under none (DEC-102 point 2). The file holds no control
  and no script. CSS's `color-scheme` names the scheme of each mode the file holds that pairs with
  `prefers-color-scheme`, so a page with no ground lies on the browser's ground for that mode
  (DEC-023 point 7).
- **A box's shadow** (DEC-098 point 5) is drawn once, before its box. The stops of its gradients
  read the colour of their layer from a custom property of its own, so a mode swaps that alone.
  Under forced colours it is not drawn.
- **A box of glass** (DEC-100 point 3) is a layer of its own: a *pane*, an element laid over the
  box as the box is laid on the page, and over it the box itself. On a screen that can blur, and
  outside forced colours, the pane blurs what lies behind it and lays the tint over that, and the
  box gives up its fill, keeping its edge. Anywhere else the pane is not shown, so the box stands
  in its plain colour and is read as any opaque fill. The blur, a share of the page's width, the
  tint and the fill each lie in a custom property of their own, so a mode swaps them, and a key
  that gives the box no glass draws its plain fill under a clear pane. The blur is asked for
  without a browser's prefix, so an older Safari, which knows only its own, shows the plain colour.
- **Under forced colours** one rule gives each line, stroke and arrowhead the reader's text
  colour, and each fill opaque in every key the reader's background colour, with an edge
  where it has no stroke of its own, as the declaration names (DEC-023 point 7). A fill with a
  gradient is opaque where all its stops are. The fill of a box or an ellipse see-through in
  some key draws nothing there, so none of the reader's colours hides what lies under it, and
  a sign takes what an opaque fill does, see-through or not, since its outline still tells
  concepts apart (DEC-095 point 5, DEC-036 point 4). That edge
  lies inside the fill (DEC-039 point 4). A box or an ellipse takes the text colour, and
  over it the same shape inset by the edge's width, marked `data-inset`, in the background
  colour; one no thicker than twice the edge's width takes no inset shape, so it is drawn
  solid. A path takes its edge twice as wide, clipped to its own shape, so only its inner
  half shows: its geometry lies once in the file, as a definition that a `use` draws, and
  the clip holds a second `use` of it, its `clip-rule` the shape's `fill-rule`. The `use`
  is marked `data-clip` with the clip's number, which a rule under forced colours alone
  clips by. A run's sign is clipped so too. Outside forced colours the inset shape is
  hidden and no clip applies, so the layers draw as the SVG renderer draws them.
- **A line's ground** under forced colours (DEC-039 points 1 to 3). Each line takes no
  backplate, its spans the reader's colours, and lies on a ground the file draws in the
  reader's background colour, an element of its own marked `data-ground` with its text's
  trace id, which takes no pointer. The grounds of a run of texts, texts that follow one
  another among the page's leaves with no layer between them, all lie before the run's
  first text, so beneath all of its lines. A ground covers its line from its start to its
  end, as the engine measured it, widened at each end by the declared margin, and from the
  highest ascent to the lowest descent of its runs' faces, read from the committed font
  files as the engine reads them, and each sign's square on the line. A run's ground lies
  in its line's ground there, so its span draws none of its own. Outside forced colours a
  ground draws nothing.
- **A picture** switches with the reader's mode as a colour does (DEC-097 point 5, DEC-023 point
  8): each picture the file's keys show in a place is drawn there, a PNG or a JPEG with the
  colour profile it carries, and a rule shows the reader's (`_lib/mode_canvas.py`). The file
  holds each picture once, however many places show it (`_lib/held_pictures.py`). A key handed
  no picture there reports the loss, which names that key where the file holds several.
- **A picture of a 3D scene** (DEC-099 points 3 and 4) may run past each side of its frame: a
  window wider than the page shows more of it, up to the window's edge, and the page is no wider
  for it, and no window scrolls sideways. Print ends it at the page's edge. The title such a
  picture draws is the page's real text, transparent over it. Under forced colours the picture is
  not shown, and the title is painted, as it is where the file is handed no picture.
- **The tree's order is the file's.** The renderer walks a page's tree in order. Each text
  is written where it comes, and each run of shapes between two texts is one layer, split where
  a box of glass or a picture that runs past its frame lies in it: an `svg` the size of the
  page, which takes no pointer. A group is no element of the page. A shape keeps its groups'
  moves in a `g`, and a text's left and top sum them.
- **A text** is one element at its frame: its left, top and width. Each of its lines is a
  child placed alone, which never wraps, and takes its alignment from the text's anchor. A
  strut opens each line. It is an empty inline block a whole number of page px high, whose
  foot sits on the baseline, so the line's top is its baseline less that height and the
  font's metrics place nothing. Each span follows the one before it, at the browser's own
  widths. A line's own font size and every line height are 0, so only the strut holds the
  line up.
- **A run's sign and ground** (DEC-036 points 3 and 4) lie in the run's span, so they keep
  to it at the browser's widths (DEC-020 point 2). The ground is drawn by the span's
  `::before`, over the span's box in its role, with the room the engine gave it as padding
  where the ground starts and ends, and its corners rounded there. Each text is a stacking
  context of its own and the ground lies beneath its lines, so no run's ground covers a line
  of its own text above it (DEC-039 point 3). Its height is the browser's, the span's font's
  ascent and descent. The sign is an inline `svg` before the span's text, as wide as the run's font
  size, raised as the engine placed it, with the gap as its margin, its outline in the
  run's paint. A reader's tools pass over it. The strut rises as high as a sign does.
  Under forced colours a sign takes the rules a shape's fill takes, and the run's ground
  lies in its line's ground (DEC-039 point 3).
- **Lengths** on a page are shares of its width, so a page printed at another width keeps its
  proportions. A share is written in `cqw`, but for a box laid on the page, a text's frame or a
  line's ground, and for a line's strut. Those are percentages of the width of the box they lie
  in: the page's for a frame and a ground, and the line's for its strut. A left and a width are
  `left` and `width`, a top is a top margin under `top:0`, and a height a top padding, since CSS
  takes a margin's and a padding's percentage of that width too. In Firefox's print a length in
  `cqw` there takes the paper area's width at a scale of 1 for the page's width, so a text left
  its shapes on a page that printed narrower or wider than that (DEC-026 point 2,
  project-kit#3012). A strut whose line has no width keeps `cqw`. A run's font size keeps it too,
  since no other unit of CSS takes a font's size from a box's width, and so does its sign's size,
  which keeps to the run's: so in Firefox's print a run is laid out at the size the paper area
  gives, and painted at the page's. A share is written to more places than a length of px is,
  since 1/100 of it is over 1/10 px on a wide page.
- **The file** holds all it needs: each face once, subset to every character the file draws
  in it, each arrowhead once for its role, and every picture once. It asks for nothing. Its
  head declares its encoding, its language and its viewport. Its pages follow each other
  down the document, and in print down the sheets, with the gap the declaration names.
- **The ground around the pages** (DEC-102 point 4) is the pages' own on a screen, in each mode,
  where a box covers each page whole in one opaque colour (`_lib/page_ground.py`). Otherwise,
  around fixed pages, under forced colours and in print, the file sets no colour value of a brand
  around them.
- **Fixed pages** (DEC-031 points 1 to 4). Where the scene's root says its pages are fixed
  pages, as a deck's slides are, the file shows each inside a keyline, on a backdrop that
  fills the window around and between them, as the declaration's `pages.fixed` names them.
  Each is a mix of the browser's text colour into its ground colour, so it follows the
  scheme the file names, and a browser that cannot mix keeps the text colour for the
  keyline and the ground for the backdrop. The keyline is an outline, so it takes no room
  and keeps its width in px as a page shrinks. Inside it each page lies on the browser's
  ground. The backdrop shows at the gutter on every side, which narrows with the window, and
  a page shrinks with the room the gutter leaves it. Under more contrast the keyline takes
  the text colour, and under forced colours the backdrop and each page take the reader's
  background colour, and the keyline their text colour. These rules are for a screen alone.
  In print the keyline is the page's border instead, in the same colours, and the page's
  window is the sheet's area less the keyline on each side. Only the sheet gains these
  rules, and no element changes. A file of other pages holds none of them.
- **Print** (DEC-026 points 1 to 5). Every file asks the browser to keep each page whole on
  one sheet, so a page that does not fit the rest of a sheet moves to the next, and one
  taller than a sheet runs on. Each page lies on the browser's ground, and the file asks the
  browser to print it in its own colours, never adjusted for paper. The document around
  the pages takes no such rule, so the sheet around them prints as the reader's setting for
  backgrounds says. The sheet's area is the window, so a page shrinks with it as with a
  narrow window. The file holds no page rule, and no rule on where a page that runs on
  breaks, so the reader picks the sheet and the browser the break. The screen's rules hold
  nothing of print, and these nothing of the screen.
- **The text of the file** is HTML and well-formed XML alike. Whatever a brand or a piece
  names is escaped, so it can neither end the style element nor start another element.

Output is fixed for a version: the same scene and values give the same bytes. A change that
could give another output, here or in the canvas, raises the version, and the reference
outputs pinned to it in the tests catch one made without it (DEC-005 point 9).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import cached_property
from html import escape
from pathlib import Path
from typing import Any

from fontTools.ttLib import TTFont

from _lib import (
    colour_steps,
    drawn_titles,
    glass,
    gradient_laying,
    gradients,
    page_drawings,
    page_ground,
    page_scaling,
)
from _lib.canvas import (
    ANCHORED,
    ENDS,
    NORMAL,
    Lay,
    Spans,
    attribute_text,
    box_frame,
    colour_text,
    find,
    font_families,
    number,
)
from _lib.env import UnreadableFont
from _lib.mode_canvas import ModeCanvas
from _lib.plugins import seam
from _lib.plugins.css import name_of
from _lib.plugins.html_declaration import DECLARATION, MARKS
from _lib.shadows import Layers
from _lib.svg_shadows import HIDDEN, Shade

NAME: str = DECLARATION["name"]
VERSION: str = DECLARATION["version"]

#: How many decimals a share of a page's width is written to: within 0.01 px of the engine's
#: length on any page under 200 000 px wide.
PLACES = 5

#: The CSS value of `text-align` for each anchor but the start, which is the browser's own.
ALIGNED = {"middle": "center", "end": "end"}

#: What the head says of the window, so no browser draws the page in a wider one of its own.
VIEWPORT = "width=device-width,initial-scale=1"

#: The reader's signal whose values CSS's `color-scheme` names: a scheme of the browser's own.
SCHEMES = "prefers-color-scheme"

#: The paint of a role with no colour in one key: it draws nothing there.
NOTHING = "transparent"

#: The start of the custom property of a step of an order the file paints, which its number
#: ends (DEC-023 point 3).
STEP = "--_step-"

#: The start of the custom property of a paint with a gradient in some key, which its number
#: ends (DEC-095 point 7).
OWN_PAINT = "--_gradient-"

#: The browser's own colours, CSS's system colours: its text colour and its ground colour. A
#: fixed page's keyline and backdrop mix them (DEC-031 point 3).
TEXT_COLOUR = "CanvasText"
GROUND_COLOUR = "Canvas"

#: The attribute that marks the inset shape over an opaque fill, and the `use` a clip takes
#: under forced colours, with the clip's number (DEC-039 point 4).
INSET = "data-inset"
CLIP = "data-clip"

#: The custom property that holds a run's ground on its span. The span's own `::before` draws
#: it, beneath all the lines of its text (DEC-039 point 3).
RUN_GROUND = "--_ground"

#: The ids of a clipped shape's geometry and of its clip, each ended by the clip's number.
SHAPE_ID = "pkit-shape-"
CLIP_ID = "pkit-clip-"

#: The mark of a box of glass, and the custom property its element holds its fill in while the
#: pane under it shows (DEC-100 point 3).
CLEARED = "data-cleared"
CLEAR_FILL = "--_clear"

#: The rules a file that draws glass holds (DEC-100 point 3): the pane of each box, shown in
#: place of the box's fill on a screen that can blur and forces no colours.
GLASS_SHEET = "".join(
    (
        f"[{MARKS['glass']}]{{position:absolute;top:0;display:none;pointer-events:none}}",
        "@media screen and (forced-colors:none){@supports (backdrop-filter:blur(1px)){",
        f"[{MARKS['glass']}]{{display:block}}[{CLEARED}]{{fill:var({CLEAR_FILL})}}}}}}",
    )
)

#: The rules every page file holds, after its faces. None sets a colour or clips anything: a
#: line's ground and the inset shape draw nothing outside forced colours (DEC-039). A text's
#: frame and a line's ground lie from the page's top, which their top margin moves them down
#: from.
SHEET = "".join(
    (
        "body{margin:0}",
        f"[{MARKS['page']}]{{position:relative;container-type:inline-size;margin:0 auto}}",
        f"[{MARKS['page']}]~[{MARKS['page']}]{{margin-top:{DECLARATION['pages']['gap']}px}}",
        f"[{MARKS['layer']}]{{position:absolute;left:0;top:0;width:100%;height:100%;"
        "pointer-events:none}",
        f"[{MARKS['text']}]{{position:absolute;top:0;isolation:isolate}}",
        f"[{MARKS['line']}]{{position:absolute;left:0;width:100%;font-size:0;line-height:0;"
        "white-space:pre}",
        f"[{MARKS['strut']}]{{display:inline-block;width:0}}",
        f"[{MARKS['span']}]{{position:relative}}",
        f"[{MARKS['span']}]::before{{content:'';position:absolute;inset:0;z-index:-1;"
        f"border-radius:inherit;background:var({RUN_GROUND})}}",
        f"[{MARKS['ground']}]{{position:absolute;top:0;display:none;pointer-events:none}}",
        f"[{INSET}]{{display:none}}",
        page_scaling.SCALED_SHEET,
    )
)


#: What every page file holds under forced colours, whatever it draws, as the declaration's
#: `forced-colours` names it (DEC-039 points 1, 3 and 4): each line's ground shown in its
#: colour; each line kept out of the browser's backplate, and its spans left to forcing, each
#: with no ground of its own; and each inset shape shown, in the reader's background colour.
FORCED_SHEET = "".join(
    (
        f"[{MARKS['ground']}]{{display:block;"
        f"background:{DECLARATION['forced-colours']['grounds']['colour']}}}",
        f"[{MARKS['line']}]{{forced-color-adjust:none}}",
        f"[{MARKS['span']}]{{forced-color-adjust:auto;background:none!important}}",
        f"[{MARKS['span']}]::before{{display:none}}",
        f"[{INSET}]{{display:inline;fill:{DECLARATION['forced-colours']['opaque-fills']}}}",
    )
)

#: The shapes whose fill takes the text colour under an inset shape where it has an edge
#: (DEC-039 point 4): a box, a rounded box among them, and an ellipse.
INSET_SHAPES = ("rect", "ellipse")

#: The elements that draw a sign's path: whole, and clipped to its own shape.
SIGN_SHAPES = ("path", "use")

#: The ascent and the descent of each committed font file, in ems, by its path.
_REACH: dict[str, tuple[float, float]] = {}


def face_reach(path: Path) -> tuple[float, float]:
    """How far the face of the font file `path` reaches above its baseline and below it, in
    ems, as the engine reads it: its `hhea` table's ascent and descent over its units per em
    (DEC-039 point 2). Raises `UnreadableFont` where it cannot be read as a font."""
    key = str(path)
    if key not in _REACH:
        try:
            with TTFont(key, lazy=True) as font:
                upem = font["head"].unitsPerEm
                _REACH[key] = (font["hhea"].ascent / upem, -font["hhea"].descent / upem)
        except Exception as exc:  # the font library has no one error for a file it cannot read
            raise UnreadableFont(path, exc) from exc
    return _REACH[key]


#: CSS's value of `print-color-adjust` that prints colours as they are, never adjusted for
#: paper. The prefixed property is the one an older Chrome or Safari reads.
EXACT = "-webkit-print-color-adjust:exact;print-color-adjust:exact"

#: The rules every page file holds for print, after the rules above (DEC-026 points 1 and 5):
#: each page kept whole on one sheet where it fits, on the browser's ground, and printed in
#: its own colours. The property that keeps them passes to what the page holds, and the
#: document around the pages takes none of it.
PRINT_SHEET = (
    f"@media print{{[{MARKS['page']}]{{break-inside:avoid;background:{GROUND_COLOUR};{EXACT}}}}}"
)


#: The rules of a file that shows a picture past the page's sides (DEC-099 point 4): on a screen its
#: layer draws past the page, and the body, as wide as the window, clips it there, so nothing
#: scrolls sideways. The root names its own overflow, so a browser leaves the body's on the body. A
#: browser without `clip` hides the rest as well. In print the layer ends at the page's edge.
WIDE_SHEET = (
    f"@media screen{{html{{overflow-y:auto}}body{{overflow-x:hidden;overflow-x:clip}}"
    f"[{MARKS['wide']}]{{overflow:visible}}}}"
)


def mixed(share: float) -> str:
    """`share` percent of the browser's text colour mixed into its ground colour, in sRGB."""
    return f"color-mix(in srgb,{TEXT_COLOUR} {number(share)}%,{GROUND_COLOUR})"


def fixed_sheet(fixed: Mapping[str, Any]) -> str:
    """The rules a file of fixed pages holds, as `fixed`, the declaration's `pages.fixed`,
    names them (DEC-031 points 1 to 4, DEC-026 point 3). On screen the backdrop is the
    document's background, and the gutter the body's padding. Each page lies on the browser's
    ground inside its keyline, an outline. In print the keyline is the page's border, in the
    same colours, and the page is at most the sheet's area less the keyline on each side. A
    browser that cannot mix colours keeps the plain colour written before each mix."""
    page = f"[{MARKS['page']}]"
    keyline, backdrop, gutter = fixed["keyline"], fixed["backdrop"], fixed["gutter"]
    width, colour = number(keyline["width"]), mixed(keyline["share"])
    plain = "".join(
        (
            f"html{{background:{GROUND_COLOUR};background:{mixed(backdrop['share'])}}}",
            f"body{{padding:min({number(gutter['width'])}px,{number(gutter['window-share'])}vw)}}",
            f"{page}{{background:{GROUND_COLOUR};"
            f"outline:{width}px solid {TEXT_COLOUR};"
            f"outline-color:{colour}}}",
        )
    )
    more = f"{page}{{outline-color:{TEXT_COLOUR}}}"
    forced = f"html,{page}{{background:{GROUND_COLOUR}}}{page}{{outline-color:{TEXT_COLOUR}}}"
    printed = (
        f"{page}{{border:{width}px solid {TEXT_COLOUR};border-color:{colour};"
        f"max-width:calc(100% - {number(2 * float(keyline['width']))}px)}}"
    )
    printed_more = f"{page}{{border-color:{TEXT_COLOUR}}}"
    return (
        f"@media screen{{{plain}}}"
        f"@media screen and (prefers-contrast:more){{{more}}}"
        f"@media screen and (forced-colors:active){{{forced}}}"
        f"@media print{{{printed}}}"
        f"@media print and (prefers-contrast:more){{{printed_more}}}"
        f"@media print and (forced-colors:active){{{printed_more}}}"
    )


@dataclass(frozen=True)
class Drawn:
    """What one scene drawn in one combination gives: the page file, which holds every
    page; the trace id of each page it holds, in order; and what the renderer could not
    draw as given."""

    document: bytes
    pages: list[str]
    losses: list[seam.Loss]


def render(
    *,
    scenes: Mapping[str, Mapping[str, Any]],
    form: str,
    keys: Mapping[str, Mapping[str, str]],
    colours: Mapping[str, Mapping[str, Mapping[str, Any]]],
    font_file: Callable[[str], Path],
    pictures: Mapping[str, Mapping[str, seam.Shown]],
    shadows: Mapping[str, Mapping[str, Layers]] | None = None,
) -> Drawn:
    """One page file of the format `form`, holding each of `keys`: each key with its combination,
    every axis's mode, in key order, the first naming the file. By key, `scenes` gives the scene
    that serves it (`Scene.to_dict()`), one for all the keys of a size, `colours` gives each
    colour role's value, in canonical form, and
    `pictures` the picture each image shows there, by the image's trace id (`seam.Shown`),
    whatever its source, and `shadows` the layers of each shadow role the brand gives there, none
    by default; `font_file` gives
    the committed file of a font family. Raises ValueError for a format the declaration does
    not name, keys of one size that differ in a mode it pairs with no signal, or sizes no
    window's width tells apart."""
    if not keys:
        raise ValueError(f"a file of the format `{form}` holds at least one key")
    sizes = page_drawings.by_size(scenes, keys)
    by_name = {size: scenes[held[0]] for size, held in sizes.items()}
    places = page_drawings.placed(by_name)
    shared = page_drawings.Shared()
    drawings, traces = [], []
    for size, held in sizes.items():
        scene = by_name[size]
        drawing = PageFile(
            shared,
            places[size],
            DECLARATION,
            scene,
            form,
            {key: keys[key] for key in held},
            colours,
            font_file,
            pictures,
            shadows,
        )
        for trace in scene.get("pages", []):
            element = find(scene.get("children", []), trace)
            if element is not None:
                drawing.add(element)
                traces.append(trace)
        drawings.append(drawing)
    lost = page_drawings.losses([(list(each.keys), each.losses) for each in drawings])
    return Drawn(_document(drawings, shared), list(dict.fromkeys(traces)), lost)


def _document(drawings: Sequence[PageFile], shared: page_drawings.Shared) -> bytes:
    """The page file that holds `drawings`, the first's first key naming it. Its faces, its
    arrowheads and what else they share are those their pages recorded, so it is written after
    every page."""
    first = drawings[0]
    head = attribute_text(
        [
            ("lang", first.scene.get("language")),
            ("data-piece", first.scene.get("piece")),
            ("data-key", first.key),
            ("data-renderer", f"{NAME} {VERSION}"),
        ]
    )
    pictures, pages = shared.pictures.written("".join(each.held_pages() for each in drawings))
    title = escape(str(first.scene.get("piece", "")), quote=False)
    sheets = [
        first.font_faces(),
        *(each.place.rules(f"{each.modes()}{each.place.hiding()}") for each in drawings),
        SHEET,
        GLASS_SHEET if any(each.glazed for each in drawings) else "",
        PRINT_SHEET,
        fixed_sheet(DECLARATION["pages"]["fixed"]) if first.fixed() else "",
        WIDE_SHEET if any(each.wide for each in drawings) else "",
        page_ground.GROUND_SHEET if any(each.grounded for each in drawings) else "",
        *(each.place.rules(each.forced()) for each in drawings),
    ]
    return (
        "<!DOCTYPE html>\n"
        f"<html {head}>\n"
        "<head>\n"
        '<meta charset="utf-8"/>\n'
        f'<meta name="viewport" content="{VIEWPORT}"/>\n'
        f"<title>{title}</title>\n"
        f"<style>{''.join(sheets)}</style>\n"
        "</head>\n"
        f"<body>{first.definitions(pictures)}{pages}</body>\n"
        "</html>\n"
    ).encode()


def _style(pairs: list[tuple[str, Any]]) -> str:
    """CSS declarations, as the value of a `style` attribute."""
    return ";".join(f"{name}:{value}" for name, value in pairs if value is not None)


def _percent(length: float, whole: float) -> str:
    """`length` as a percentage of `whole`, both in px of the page."""
    return f"{number(length / whole * 100, PLACES)}%"


def _leaves(
    element: Mapping[str, Any], x: float, y: float
) -> Iterator[tuple[Mapping[str, Any], float, float]]:
    """Each element under `element` that is no group, in the tree's order, with the move of
    the groups around it, which starts at (`x`, `y`)."""
    for child in element.get("children", []):
        if child.get("type") == "group":
            moved_x, moved_y = x + float(child.get("x", 0)), y + float(child.get("y", 0))
            yield from _leaves(child, moved_x, moved_y)
        else:
            yield child, x, y


def _moved(drawn: str, x: float, y: float) -> str:
    """A shape as written, inside the move of its groups."""
    if not drawn or not (x or y):
        return drawn
    return f'<g transform="translate({number(x)},{number(y)})">{drawn}</g>'


def _strut(line: Mapping[str, Any], spans: Spans) -> int:
    """The height of a line's strut, in whole px of the page: the largest font size among
    its runs, rounded up. A run's line height is 0, so it rises half of what its ascent
    passes its descent by, well within its font size. Where a sign rises higher above the
    baseline, the strut rises as high, so the sign moves no line (DEC-036 point 3)."""
    largest = max((float(run.get("font-size", 0)) for _, run in spans), default=0.0)
    signs = [span["sign"] for span, _ in spans if "sign" in span]
    rise = max((float(line["baseline"]) - float(sign["top"]) for sign in signs), default=0.0)
    return max(math.ceil(largest), math.ceil(rise), 1)


def _value(colour: Mapping[str, Any] | None) -> str:
    """A colour's value as a custom property holds it: `#rrggbb`, its alpha after it where it is
    translucent, as the canvas rounds an opacity, or `NOTHING` for no colour."""
    if colour is None:
        return NOTHING
    text, alpha = colour_text(colour)
    return text if alpha >= 1 else f"{text}{round(float(number(alpha)) * 255):02x}"


def _opaque(colour: Mapping[str, Any] | None) -> bool:
    return colour is not None and colour_text(colour)[1] >= 1


@dataclass(frozen=True)
class _Fill:
    """What the file paints a box's or an ellipse's fill with, over the keys it holds: whether
    it covers what lies under it in every key, and whether it lets that show in some."""

    covers: bool
    see_through: bool

    @classmethod
    def of(cls, colours: Sequence[Mapping[str, Any] | None]) -> _Fill:
        shown = [colour for colour in colours if colour is not None]
        clear = [colour for colour in shown if not gradients.opaque(colour)]
        return cls(len(shown) == len(colours) and not clear, bool(clear))


class PageFile(ModeCanvas):
    """The pages of one scene in the combinations `keys` holds, as one drawing of a page file,
    which holds one for each of its sizes. The roles painted gather over the drawing's pages,
    and the faces, the arrowheads and what else a file holds once over every drawing, in
    `shared`. The canvas draws in the first key."""

    #: The width of the page being written, of which every length on it is a share.
    _page_width: float = 1.0

    def __init__(
        self, shared: page_drawings.Shared, place: page_drawings.Placed, *held: Any
    ) -> None:
        super().__init__(*held)
        self.place = place
        self._faces = shared.faces
        self._arrows = shared.arrows
        self._gradients = shared.gradients
        self._shown = shared.pictures
        self._cast = shared.shadows
        # Each page added, as it is written, and as its scene holds it.
        self._pages: list[str] = []
        self._elements: list[Mapping[str, Any]] = []
        # The roles the file paints, those a shape fills, and those a run's sign fills, by
        # their names.
        self._painted: set[str] = set()
        self._filled: set[str] = set()
        self._signed: set[str] = set()
        # Each paint with a gradient in some key, as every key writes it, in key order: its
        # custom property.
        self._own: dict[tuple[str, ...], str] = {}
        # What each custom property a box's or an ellipse's fill reads draws, and the roles of
        # the paths' fills, which are signs.
        self._shapes: dict[str, _Fill] = {}
        self._outlined: set[str] = set()
        # The custom property of each step of an order the file paints, by the step's name,
        # numbered in the order the file first paints it (DEC-023 point 3, DEC-032 point 5).
        self._steps: dict[str, str] = {}
        # Each image whose picture draws a title, and whether the file shows a picture past the
        # page's sides (DEC-099 points 3 and 4).
        self._titled: set[str] = set()
        self.wide = False
        # The number of each shape the drawing clips under forced colours, numbered in the order
        # the file writes it (DEC-039 point 4).
        self._clips: list[int] = []
        self._clip_numbers = shared.clips
        # Whether the file draws a box of glass.
        self.glazed = False

    # -- paint

    def _role(self, what: str, prop: str, role: str | None) -> str | None:
        """`role`, the paint `prop` of `what`, where some key gives it a colour, and None where
        none does. Each key that gives it none reports the loss."""
        if role is None:
            return None
        if self._unpainted(what, prop, role):
            return None
        self._painted.add(role)
        return role

    def _unpainted(self, what: str, prop: str, role: str) -> bool:
        """Whether no key gives `role`, the paint `prop` of `what`, a colour. Each key that gives
        it none reports the loss."""
        missing = [key for key in self.keys if self.colours_of[key].get(role) is None]
        for key in missing:
            self._lose_in(
                key,
                what,
                seam.LEFT_OUT,
                f"the brand gives the role `{role}` of its {prop} no colour in `{key}`",
            )
        return len(missing) == len(self.keys)

    def _paint(self, element: Mapping[str, Any], prop: str) -> list[tuple[str, Any]]:
        return self._paint_attributes(prop, self._role(element["id"], prop, element.get(prop)))

    def _property(self, paint: str) -> str:
        """The custom property a paint reads: a colour role's in the CSS writer's spelling
        (`css.name_of`), and a step's of an order its own, `--_step-<n>`, numbered in the order
        the file first paints it. A role's spelling joins lower-case words by hyphens, so it
        never holds `_`, and no role's property takes a step's name (DEC-023 point 3)."""
        if not colour_steps.is_step(paint):
            return name_of(paint)
        if paint not in self._steps:
            self._steps[paint] = f"{STEP}{len(self._steps) + 1}"
        return self._steps[paint]

    def _paint_attributes(self, prop: str, role: str | None) -> list[tuple[str, Any]]:
        """A shape's paint: its role's custom property, so each key's value reaches it. With no
        `role`, a fill of none, and nothing for a stroke."""
        if role is None:
            return [(prop, "none")] if prop == "fill" else []
        if prop == "fill":
            self._filled.add(role)
        return [(prop, f"var({self._property(role)})")]

    def _lit(
        self, element: Mapping[str, Any], prop: str, laid_of: Lay
    ) -> list[tuple[str, Any]] | None:
        """The paint `prop` of `element` where some key gives its colour a gradient: a custom
        property of its own, which names each key's gradient, or holds that key's plain
        colour."""
        laid = {key: laid_of(element, self.colours_of[key]) for key in self.keys}
        if not any(laid.values()):
            return None
        role = element[prop]
        self._unpainted(element["id"], prop, role)
        held = self._held(
            _value(self.colours_of[key].get(role))
            if each is None
            else f"url(#{self._defined(each)})"
            for key, each in laid.items()
        )
        return [(prop, f"var({held})")]

    def _held(self, values: Iterable[str]) -> str:
        """The custom property of a paint every key writes as `values` gives, in key order."""
        return self._own.setdefault(tuple(values), f"{OWN_PAINT}{len(self._own) + 1}")

    def _shaded(self, role: str, place: int, shade: Shade) -> list[tuple[str, Any]]:
        """The paint of a piece of a shadow, its layer's colour in the custom property that holds
        it in each key."""
        colour = self._held(_value(self.shadows_of[key][role][place]["color"]) for key in self.keys)
        fill, opacity = shade(f"var({colour})", 1.0)
        return [("fill", fill), ("fill-opacity", opacity if opacity != "1" else None)]

    def _fill(self, element: Mapping[str, Any]) -> list[tuple[str, Any]]:
        """The fill of a box or an ellipse, and what it draws under forced colours."""
        paint = super()._fill(element)
        if element.get("fill") is not None:
            self._shapes[dict(paint)["fill"]] = self._drawn_as(element)
        return paint

    def _drawn_as(self, element: Mapping[str, Any]) -> _Fill:
        role = element.get("fill")
        return _Fill.of([self.colours_of[key].get(role) for key in self.keys])

    def _head_property(self, line: Mapping[str, Any], end: str) -> str:
        """The custom property the arrowhead at `end` of a line reads: its stroke's role's, or,
        where some key draws the line in a gradient, one of its own, which holds the colour at
        that end in each such key and the line's plain colour in every other."""
        heads = {
            key: gradient_laying.head_colour(line, self.colours_of[key], end) for key in self.keys
        }
        if not any(heads.values()):
            return self._property(line["stroke"])
        return self._held(
            _value(head or self.colours_of[key].get(line["stroke"])) for key, head in heads.items()
        )

    def _markers(
        self, element: Mapping[str, Any], stroke: list[tuple[str, Any]]
    ) -> list[tuple[str, Any]]:
        """The arrowheads a line draws, each a marker the file defines once for its stroke's
        role, which paints it in each key, or, on a gradient, for the colours at the head's
        end. A line with no stroke draws none."""
        paint = dict(stroke)
        if "stroke" not in paint:
            return []
        found = []
        for which in ENDS:
            if element.get(f"marker-{which}") == "arrow":
                held = self._head_property(element, which)
                marker = f"pkit-arrow-{which}{held}"
                self._arrows[marker] = (which, f"var({held})", None)
                found.append((f"marker-{which}", f"url(#{marker})"))
        return found

    def _share(self, length: Any) -> str:
        """A length in px of the page, as a share of the page's width."""
        return f"{number(float(length) / self._page_width * 100, PLACES)}cqw"

    def _laid(
        self, left: float, top: float, width: float, height: float | None = None
    ) -> list[tuple[str, Any]]:
        """The place of a box laid on the page, as percentages of the page's width: its left and
        width, its top as a top margin under the sheet's `top:0`, and its height, where given,
        as a top padding (`Lengths` in the module's docstring)."""
        return [
            ("left", _percent(left, self._page_width)),
            ("margin-top", _percent(top, self._page_width)),
            ("width", _percent(width, self._page_width)),
            ("padding-top", _percent(height, self._page_width) if height is not None else None),
        ]

    # -- the drawing

    def add(self, page: Mapping[str, Any]) -> None:
        """Write `page` as the drawing's next."""
        self._pages.append(self.page(page))
        self._elements.append(page)

    def held_pages(self) -> str:
        """The drawing as the file holds it, its pages in order, with what stands between two
        that carry their ground on."""
        return self.place.held((page_ground.GAP if self.grounded else "").join(self._pages))

    @property
    def grounded(self) -> bool:
        """Whether the drawing carries its pages' ground on in some key (DEC-102 point 4). Asked
        once every page is added."""
        return any(ground is not None for ground in self._grounds_around.values())

    @cached_property
    def _grounds_around(self) -> dict[str, Mapping[str, Any] | None]:
        """The ground the drawing's pages share in each key, None where the browser's stays. A
        file of fixed pages keeps its backdrop."""
        return {
            key: None if self.fixed() else page_ground.ground(self._elements, self.colours_of[key])
            for key in self.keys
        }

    def font_faces(self) -> str:
        """The faces the file's drawings draw in, each once."""
        return self._font_faces()

    def fixed(self) -> bool:
        """Whether the scene's root says its pages are fixed pages (DEC-031 point 2). A root
        that does not say so holds none."""
        return self.scene.get("fixed-pages") is True

    def modes(self) -> str:
        """The values of every role the drawing paints in each key it holds: the plain rule the
        first key's, with the schemes of the drawing, and each other key's under the signals
        that part it from the first, fewer signals first, so the rule of a reader's own key
        comes after every other they meet. Nothing where the drawing paints nothing and names no
        scheme."""
        roles = sorted(self._painted)
        schemes = self._schemes()
        plain = [f"color-scheme:{' '.join(schemes)}"] if schemes else []
        painted = bool(roles or self._own)
        rules = [self._values(self.key, roles, plain)] if painted or plain else []
        others = sorted(
            (key for key in self.keys if key != self.key),
            key=lambda key: len(self._parted[key]),
        )
        for key in others if painted or self._apart else ():
            signals = " and ".join(
                f"({signal}:{value})" for signal, value in sorted(self._parted[key].items())
            )
            values = self._values(key, roles) if painted else ""
            rules.append(f"@media {signals}{{{values}{self._picture_rules(key)}}}")
        return "".join(rules)

    def _values(self, key: str, roles: list[str], first: list[str] | None = None) -> str:
        """A rule of the root holding `first`, then each of `roles` at its value in `key`, then
        each paint of a custom property of its own, such as one with a gradient in some key, as
        `key` writes it, then the ground the file carries on around its pages there."""
        colours = self.colours_of[key]
        place = list(self.keys).index(key)
        around = self._grounds_around[key]
        held = [
            *(first or []),
            *(f"{self._property(role)}:{_value(colours.get(role))}" for role in roles),
            *(f"{own}:{values[place]}" for values, own in self._own.items()),
            *(
                [f"{page_ground.AROUND}:{GROUND_COLOUR if around is None else _value(around)}"]
                if self.grounded
                else []
            ),
        ]
        return f":root{{{';'.join(held)}}}"

    def _schemes(self) -> list[str]:
        """The scheme of each mode the file holds that pairs with `SCHEMES`, in key order."""
        found: dict[str, None] = {}
        for combination in self.keys.values():
            for axis, mode in combination.items():
                pair = self.pairs.get(axis, {})
                if pair.get("signal") == SCHEMES and mode in pair.get("pairs", {}):
                    found[pair["pairs"][mode]] = None
        return list(found)

    def forced(self) -> str:
        """What the file gives its shapes and its texts under forced colours, as the declaration
        names it: each line, stroke and arrowhead the reader's text colour, and each fill opaque
        in every key the reader's background colour, with an edge inside it where it has no
        stroke of its own (DEC-039 point 4). A box or an ellipse takes the text colour under its
        inset shape; a clipped shape takes its edge twice as wide, clipped by its number. A box
        or an ellipse whose fill is see-through in some key draws no fill (DEC-095 point 5). A
        sign, a path or a run's, takes what an opaque shape's fill takes, whatever its alpha
        (DEC-036 point 4). Each line lies on its ground (`FORCED_SHEET`)."""
        forced = self.declaration["forced-colours"]
        layer, lines = f"[{MARKS['layer']}]", forced["lines"]
        rules = [f"{layer} [stroke]{{stroke:{lines}}}", f"marker path{{fill:{lines}}}"]
        read = {role: f'[fill="var({self._property(role)})"]' for role in self._painted}
        opaque = [
            (layer, read[role]) for role in sorted(self._filled) if self._opaque_in_every_key(role)
        ]
        lit = {f"var({own})" for own in self._own.values()}
        opaque += [
            (layer, f'[fill="{paint}"]')
            for paint, drawn in self._shapes.items()
            if paint in lit and drawn.covers
        ]
        clear_signs = [
            (layer, f"{shape}{read[role]}")
            for role in sorted(self._outlined & self._painted)
            if self._drawn_in_every_key(role) and not self._opaque_in_every_key(role)
            for shape in SIGN_SHAPES
        ]
        signs = [
            *clear_signs,
            *(
                (f"[{MARKS['sign']}]", read[role])
                for role in sorted(self._signed)
                if self._drawn_in_every_key(role)
            ),
        ]
        edge = forced["edge"]
        clear = [
            f'{layer} {shape}[fill="{paint}"]'
            for paint, drawn in self._shapes.items()
            if drawn.see_through
            for shape in INSET_SHAPES
        ]
        if clear:
            rules.append(f"{','.join(clear)}{{fill:{forced['translucent-fills']}}}")
        if opaque or signs:
            rules.append(
                f"{','.join(f'{within} {held}' for within, held in (*opaque, *signs))}"
                f"{{fill:{forced['opaque-fills']}}}"
            )
            # The selector names the shapes `_edged` gives an inset shape: such a shape, with
            # no stroke, whose fill is opaque in every key.
            inset = [
                f"{within} {shape}{held}:not([stroke])"
                for within, held in opaque
                for shape in INSET_SHAPES
            ]
            if inset:
                rules.append(f"{','.join(inset)}{{fill:{edge['colour']}}}")
        rules.append(FORCED_SHEET)
        if self._titled:
            rules.append(f"[{MARKS['titled']}]{{display:none!important}}")
        if self._cast.drawn:
            rules.append(HIDDEN)
        if self._clips:
            twice = number(2 * float(edge["width"]))
            rules.append(f"[{CLIP}]{{stroke:{edge['colour']};stroke-width:{twice}px}}")
            rules += [
                f'[{CLIP}="{each}"]{{clip-path:url(#{CLIP_ID}{each})}}' for each in self._clips
            ]
        return f"@media (forced-colors:active){{{''.join(rules)}}}"

    def _opaque_in_every_key(self, role: str | None) -> bool:
        """Whether `role` is an opaque colour in every key the file holds."""
        return role is not None and all(
            _opaque(self.colours_of[key].get(role)) for key in self.keys
        )

    def _drawn_in_every_key(self, role: str | None) -> bool:
        """Whether `role` has a colour in every key the file holds, opaque or not."""
        return role is not None and all(
            self.colours_of[key].get(role) is not None for key in self.keys
        )

    def _edged(self, element: Mapping[str, Any]) -> bool:
        """Whether `element` takes an edge under forced colours (DEC-023 point 7): its fill
        covers what lies under it in every key, or, on a sign's path, is drawn in every key
        (DEC-036 point 4); and it has no stroke of its own, as no key gives its stroke a
        colour."""
        if element.get("type") == "path":
            takes = self._drawn_in_every_key(element.get("fill"))
        else:
            takes = self._drawn_as(element).covers
        stroke = element.get("stroke")
        return takes and (
            stroke is None or all(self.colours_of[key].get(stroke) is None for key in self.keys)
        )

    def definitions(self, pictures: str) -> str:
        """The arrowheads, the gradients and what the shadows every drawing of the file draws point
        at, and `pictures`, the
        definitions of those it shows more than once, in an `svg` of no size. A layer reaches
        them by their ids, so each is defined once. Nothing where none is drawn."""
        defined = f"{self._gradient_definitions()}{self._cast.definitions()}"
        held = f"{self._arrow_markers()}{defined}{pictures}"
        if not held:
            return ""
        return f'<svg width="0" height="0" style="position:absolute"><defs>{held}</defs></svg>'

    # -- a page

    def page(self, element: Mapping[str, Any]) -> str:
        """A page: as wide as its frame, or as the window where that is narrower, and in the
        frame's proportions, its texts and layers in the tree's order. The grounds of each run
        of texts, texts with no layer between them, lie before the run's first text (DEC-039
        point 1). A picture that runs past its frame is a layer of its own, which a window wider
        than the page shows more of (DEC-099 point 4). A box of glass ends the run of shapes
        before it, its own shadow the last of them, and is a layer of its own (DEC-100 point
        3)."""
        self._page_width = float(element["width"])
        self._titled |= drawn_titles.title_images(element.get("children", []))
        width, height = number(element["width"]), number(element["height"])
        size = f"width:min(100%,{width}px);aspect-ratio:{width}/{height}"
        written: list[str] = []
        shapes: list[str] = []
        grounds: list[str] = []
        texts: list[str] = []
        for leaf, x, y in _leaves(element, 0.0, 0.0):
            if leaf.get("type") == "text":
                layer = self._layer(element, shapes)
                if layer:
                    written += [*grounds, *texts, layer]
                    grounds, texts = [], []
                shapes = []
                grounds.append(self._grounds(leaf, x, y))
                texts.append(self._text(leaf, x, y))
            elif drawn_titles.runs_past(leaf):
                before, wide = self._layer(element, shapes), _moved(self._element(leaf), x, y)
                written += [*grounds, *texts, before, self._layer(element, [wide], wide=True)]
                shapes, grounds, texts = [], [], []
            elif self._is_glass(leaf):
                shapes.append(_moved(self._shadow(leaf), x, y))
                written += [*grounds, *texts, self._layer(element, shapes)]
                shapes, grounds, texts = [], [], []
                written += [
                    self._pane(leaf, x, y),
                    self._layer(element, [self._glazing(leaf, x, y)]),
                ]
            else:
                shapes.append(_moved(self._element(leaf), x, y))
        written += [*grounds, *texts, self._layer(element, shapes)]
        head = attribute_text([(MARKS["page"], element["id"]), ("style", size)])
        return f"<div {head}>{page_scaling.scaled(width, height, ''.join(written))}</div>"

    # -- a box of glass (DEC-100 point 3)

    def _is_glass(self, element: Mapping[str, Any]) -> bool:
        """Whether some key gives the fill of `element`, a box, as glass."""
        fill = element.get("fill")
        return element.get("type") == "box" and any(
            glass.of(colours.get(fill)) is not None for colours in self.every_colours
        )

    def _pane(self, element: Mapping[str, Any], x: float, y: float) -> str:
        """The pane of a box of glass, which the groups around it move by (`x`, `y`): over what the
        box's fill covers, its corners rounded as that is, blurring what lies behind it and
        tinting it in each key as that key's glass says."""
        self.glazed = True
        left, top, width, height = box_frame(element)
        corner = float(element.get("rx") or 0)
        rounded = [
            _percent(min(corner, side / 2), side) for side in (width, height) if corner and side
        ]
        panes = [glass.of(colours.get(element["fill"])) for colours in self.every_colours]
        tint = self._held(NOTHING if pane is None else _value(pane["tint"]) for pane in panes)
        blur = self._held("0px" if pane is None else self._share(pane["blur"]) for pane in panes)
        style = _style(
            [
                *self._laid(x + left, y + top, width, height),
                ("border-radius", "/".join(rounded) or None),
                ("background", f"var({tint})"),
                ("backdrop-filter", f"blur(var({blur}))"),
            ]
        )
        return f"<div {attribute_text([(MARKS['glass'], element['id']), ('style', style)])}></div>"

    def _glazing(self, element: Mapping[str, Any], x: float, y: float) -> str:
        """A box of glass as it is drawn over its pane, moved by (`x`, `y`): as any box, and
        marked with the fill it keeps where the pane shows, none in a key that gives it glass."""
        plain = dict(self._fill(element))["fill"]
        kept = self._held(
            plain if glass.of(colours.get(element["fill"])) is None else NOTHING
            for colours in self.every_colours
        )
        marks = [(CLEARED, ""), ("style", f"{CLEAR_FILL}:var({kept})")]
        return _moved(self._edged_rect(element, self._rect(element, *marks)), x, y)

    def _layer(self, page: Mapping[str, Any], shapes: list[str], *, wide: bool = False) -> str:
        """A run of shapes as one layer, on the page's own coordinates, `wide` for one a screen
        shows past the page's sides. Nothing where the run drew nothing."""
        drawn = "".join(shapes)
        if not drawn:
            return ""
        view = f"0 0 {number(page['width'])} {number(page['height'])}"
        self.wide = self.wide or wide
        marks = [(MARKS["layer"], ""), (MARKS["wide"], "" if wide else None)]
        return f"<svg {attribute_text([*marks, ('viewBox', view)])}>{drawn}</svg>"

    def _clip_at_page(self) -> None:
        """None: a picture that runs past its frame lies in a layer that ends at the page's edge,
        or that a screen shows past it."""

    def _picture(
        self, element: Mapping[str, Any], shown: seam.Shown, *more: tuple[str, Any]
    ) -> str:
        """An image's picture, marked where it draws a title, which forced colours hide it by."""
        mark = (MARKS["titled"], "" if str(element["id"]) in self._titled else None)
        return super()._picture(element, shown, *more, mark)

    # -- a text

    def _text(self, element: Mapping[str, Any], x: float = 0.0, y: float = 0.0) -> str:
        """A text at its frame, which the groups around it move by (`x`, `y`). One a picture
        draws is transparent, so a search, a selection and a reader's tools still find it, and
        forced colours, which hide that picture, paint it (DEC-099 point 3)."""
        picture = drawn_titles.picture_of(element, self._shown_in_each())
        if picture is not None:
            element = drawn_titles.unpainted(element)
        style = _style(
            [
                *self._laid(x + float(element["x"]), y + float(element["y"]), element["width"]),
                ("text-align", ALIGNED.get(element.get("text-anchor", "start"))),
            ]
        )
        lines = "".join(
            self._text_line(element, baseline, line, spans)
            for baseline, line, spans in self._text_lines(element, 0.0)
        )
        marks = [(MARKS["text"], element["id"]), (MARKS["drawn"], picture)]
        head = attribute_text([*marks, ("style", style)])
        return f"<div {head}>{lines}</div>"

    def _grounds(self, element: Mapping[str, Any], x: float = 0.0, y: float = 0.0) -> str:
        """The ground of each line of a text, which the groups around it move by (`x`, `y`),
        drawn under forced colours alone (DEC-039 points 1 and 2). It covers the line from its
        start to its end, as the engine measured it and its anchor places it, widened at each
        end by the declared margin, and from the highest reach of its runs' faces above the
        baseline, and of its signs' squares, to the lowest below it."""
        margin = float(self.declaration["forced-colours"]["grounds"]["margin"])
        left, width = x + float(element["x"]), float(element["width"])
        before = ANCHORED.get(element.get("text-anchor", "start"), 0.0)
        grounds = []
        for baseline, line, spans in self._text_lines(element, y + float(element["y"])):
            high, low = self._reach(baseline, line, spans)
            start = left + before * (width - float(line["width"]))
            style = _style(
                self._laid(start - margin, high, float(line["width"]) + 2 * margin, low - high)
            )
            head = attribute_text([(MARKS["ground"], element["id"]), ("style", style)])
            grounds.append(f"<div {head}></div>")
        return "".join(grounds)

    def _reach(self, baseline: float, line: Mapping[str, Any], spans: Spans) -> tuple[float, float]:
        """How high and how low a line whose baseline lies at `baseline` on the page reaches:
        the highest ascent and the lowest descent of its runs' faces, read as the engine reads
        them, and each sign's square. A run whose scene names no face reaches its font size
        above the baseline."""
        highs, lows = [], [baseline]
        for span, run in spans:
            size = float(run.get("font-size", 0))
            reaches = [face_reach(self.font_file(face["family"])) for face in run.get("fonts", [])]
            highs.append(baseline - size * max((up for up, _ in reaches), default=1.0))
            lows.append(baseline + size * max((down for _, down in reaches), default=0.0))
            if "sign" in span:
                top = baseline - float(line["baseline"]) + float(span["sign"]["top"])
                highs.append(top)
                lows.append(top + float(span["sign"]["size"]))
        return min(highs, default=baseline), max(lows)

    def _text_line(
        self,
        element: Mapping[str, Any],
        baseline: float,
        line: Mapping[str, Any],
        spans: Spans,
    ) -> str:
        """A line whose baseline lies `baseline` below its text's top. A browser starts a
        line too wide for its box at the box's start, whatever its alignment, so the box of
        such a line grows to hold it, and the anchor keeps the place the engine gave it. Its
        strut's height is a top padding, a percentage of the line's box's width, or a share
        of the page's where that box has no width (`Lengths` in the module's docstring)."""
        strut = _strut(line, spans)
        width = float(element["width"])
        over = max(float(line["width"]) - width, 0.0)
        before = ANCHORED.get(element.get("text-anchor", "start"), 0.0)
        wider = before > 0 and over > 0
        style = _style(
            [
                ("top", self._share(baseline - strut)),
                ("left", self._share(-before * over) if wider else None),
                ("width", self._share(width + over) if wider else None),
            ]
        )
        box = width + over if wider else width
        held = f"padding-top:{_percent(strut, box)}" if box > 0 else f"height:{self._share(strut)}"
        opening = attribute_text([(MARKS["strut"], ""), ("style", held)])
        drawn = "".join(self._span(element, line, span, run) for span, run in spans)
        head = attribute_text([(MARKS["line"], ""), ("style", style)])
        return f"<div {head}><span {opening}></span>{drawn}</div>"

    def _span(
        self,
        element: Mapping[str, Any],
        line: Mapping[str, Any],
        span: Mapping[str, Any],
        run: Mapping[str, Any],
    ) -> str:
        """The part of a run on one line, each span written whole, in its run's font, size
        and paint, with the sign before its text and the ground behind it where it has them
        (DEC-036 point 3). It takes no place of its own."""
        weight = run.get("font-weight")
        style = _style(
            [
                ("font-family", font_families(run) or None),
                ("font-size", self._share(run.get("font-size", 0))),
                ("font-weight", weight if weight not in (None, NORMAL) else None),
                ("color", self._colour(element, run)),
                *self._ground(element, span, run),
            ]
        )
        sign = self._sign(element, line, span, run) if "sign" in span else ""
        head = attribute_text([(MARKS["span"], ""), ("style", style)])
        return f"<span {head}>{sign}{escape(span['text'], quote=False)}</span>"

    def _ground(
        self, element: Mapping[str, Any], span: Mapping[str, Any], run: Mapping[str, Any]
    ) -> list[tuple[str, Any]]:
        """The ground behind a span, held in the property its `::before` draws it from, in the
        run's ground's role, with the room the engine gave the ground before the span where it
        starts there, and after it where it ends there, and its corners rounded at those ends
        alone. Nothing where the span has no ground. Its height is the browser's, its font's
        ascent and descent."""
        ground = span.get("ground")
        if ground is None:
            return []
        role = self._role(element["id"], "ground", run.get("ground"))
        rounded = self._share(ground["rx"]) if float(ground.get("rx", 0)) else None
        before = rounded if "start" in ground else None
        after = rounded if "end" in ground else None
        corners = [before or "0", after or "0", after or "0", before or "0"]
        return [
            (RUN_GROUND, f"var({self._property(role)})" if role is not None else None),
            ("padding-left", self._share(ground["start"]) if "start" in ground else None),
            ("padding-right", self._share(ground["end"]) if "end" in ground else None),
            ("border-radius", " ".join(corners) if before or after else None),
        ]

    def _sign(
        self,
        element: Mapping[str, Any],
        line: Mapping[str, Any],
        span: Mapping[str, Any],
        run: Mapping[str, Any],
    ) -> str:
        """A run's sign before its span's text: an inline `svg` of its square, as wide as
        the run's font size, its foot raised above the baseline as the engine placed it, with
        the gap after it, and its outline filled by its rule in the run's paint. It is hidden
        from a reader's tools, since a sign takes no place in the reading order (DEC-036
        points 3 and 5). A paint drawn in every key takes an edge under forced colours, whatever
        its alpha, so the sign is then a clipped shape (DEC-036 point 4, DEC-039 point 4)."""
        sign = span["sign"]
        size = float(sign["size"])
        rise = float(line["baseline"]) - float(sign["top"]) - size
        role = self._role(element["id"], "fill", run.get("fill"))
        if role is not None:
            self._signed.add(role)
        rule = sign.get("fill-rule")
        rule = rule if rule == "evenodd" else None
        fill = [("fill", f"var({self._property(role)})" if role is not None else "none")]
        if self._drawn_in_every_key(role):
            drawn = self._clipped(None, sign["d"], rule, fill)
        else:
            drawn = f"<path {attribute_text([('d', sign['d']), ('fill-rule', rule), *fill])}/>"
        style = _style(
            [
                ("width", self._share(size)),
                ("height", self._share(size)),
                ("vertical-align", self._share(rise)),
                ("margin-right", self._share(sign["gap"])),
            ]
        )
        head = attribute_text(
            [
                (MARKS["sign"], ""),
                ("viewBox", f"0 0 {number(size)} {number(size)}"),
                ("aria-hidden", "true"),
                ("style", style),
            ]
        )
        return f"<svg {head}>{drawn}</svg>"

    def _colour(self, element: Mapping[str, Any], run: Mapping[str, Any]) -> str:
        """The CSS colour of a run: its fill's custom property. A run with no paint is
        transparent, so it never takes the browser's own colour."""
        role = self._role(element["id"], "fill", run.get("fill"))
        return NOTHING if role is None else f"var({self._property(role)})"

    # -- a fill's edge under forced colours (DEC-039 point 4)

    def _box(self, element: Mapping[str, Any]) -> str:
        """A box, and over it, where it takes an edge, the same box inset by the edge's width,
        its corners' radius less that width. A box no thicker than twice the edge's width
        takes none, so it is drawn solid."""
        return self._edged_rect(element, super()._box(element))

    def _edged_rect(self, element: Mapping[str, Any], drawn: str) -> str:
        """The box `element`, written as `drawn`, and the inset box over it where it takes one."""
        edge = self._edge_width()
        x, y, width, height = box_frame(element)
        if not self._edged(element) or min(width, height) <= 2 * edge:
            return drawn
        rx = float(element.get("rx") or 0)
        inset = attribute_text(
            [
                (INSET, ""),
                ("x", number(x + edge)),
                ("y", number(y + edge)),
                ("width", number(width - 2 * edge)),
                ("height", number(height - 2 * edge)),
                ("rx", number(rx - edge) if rx > edge else None),
            ]
        )
        return f"{drawn}<rect {inset}/>"

    def _ellipse(self, element: Mapping[str, Any]) -> str:
        """An ellipse, and over it, where it takes an edge, the same ellipse inset by the
        edge's width. One no thicker than twice the edge's width takes none."""
        drawn = super()._ellipse(element)
        edge = self._edge_width()
        width, height = float(element["width"]), float(element["height"])
        if not self._edged(element) or min(width, height) <= 2 * edge:
            return drawn
        inset = attribute_text(
            [
                (INSET, ""),
                ("cx", number(float(element["x"]) + width / 2)),
                ("cy", number(float(element["y"]) + height / 2)),
                ("rx", number(width / 2 - edge)),
                ("ry", number(height / 2 - edge)),
            ]
        )
        return f"{drawn}<ellipse {inset}/>"

    def _path(self, element: Mapping[str, Any]) -> str:
        """A path, a sign's, clipped to its own shape under forced colours where it takes an
        edge."""
        if element.get("fill") is not None:
            self._outlined.add(element["fill"])
        outline = element.get("d")
        if not self._edged(element) or not isinstance(outline, str) or not outline:
            return super()._path(element)
        rule = element.get("fill-rule")
        fill = self._paint(element, "fill")
        # No key gives the stroke a colour, so it draws nothing; asking for it still reports the
        # stroke's role left out in each key, as the path drawn whole does.
        self._stroke(element)
        return self._clipped(element["id"], outline, rule if rule == "evenodd" else None, fill)

    def _clipped(
        self, trace: str | None, outline: str, rule: str | None, fill: list[tuple[str, Any]]
    ) -> str:
        """A shape of `outline` filled by `rule` as a clipped shape: its geometry defined once,
        a clip that holds a `use` of it, its `clip-rule` the shape's fill rule, and the `use`
        that draws it in `fill`, marked with the clip's number, which a rule under forced
        colours alone clips by (`_forced`)."""
        number_of = next(self._clip_numbers)
        self._clips.append(number_of)
        shape = f"{SHAPE_ID}{number_of}"
        geometry = attribute_text([("id", shape), ("d", outline), ("fill-rule", rule)])
        clip = attribute_text([("href", f"#{shape}"), ("clip-rule", rule)])
        drawn = attribute_text(
            [("data-id", trace), (CLIP, number_of), ("href", f"#{shape}"), *fill]
        )
        return (
            f"<defs><path {geometry}/>"
            f'<clipPath id="{CLIP_ID}{number_of}"><use {clip}/></clipPath></defs>'
            f"<use {drawn}/>"
        )

    def _edge_width(self) -> float:
        """The width of the edge an opaque fill takes under forced colours, in px of the page."""
        return float(self.declaration["forced-colours"]["edge"]["width"])
