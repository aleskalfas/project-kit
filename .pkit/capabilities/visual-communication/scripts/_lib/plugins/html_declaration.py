"""What the HTML renderer draws: its declaration, plain data (visual-communication DEC-005
points 9 and 10, DEC-020 points 1 to 4, DEC-023 points 2, 5 and 7, DEC-031 points 3 and 5,
DEC-026 point 6, DEC-039 points 1 to 4, DEC-078 points 1 and 2, DEC-100 point 3, DEC-102).

The HTML renderer writes one page file for each language, its pages in order at each size a
window's width tells apart, holding the modes a reader's signal names. So it draws, and only draws:
it updates nothing in place and reads nothing back. It names each drawn property. What no
element draws, such as which component drew a group, the check's list holds
(`checks.NOT_DRAWN`), and it declares none of it drawn. A primitive or a drawn property it
does not name here is a loss the capability knows before it runs: a primitive it refuses, a
property it leaves out. It draws in the default font profile, from the brand's committed
font files, calls no outside program and reaches no service. Writing a page file takes no
browser.

- `holds-modes`: each format of the renderer that holds several modes in one file, with the
  signal pairs it reads (DEC-023 point 5). For each value axis, the reader's signal that names
  its modes, a CSS media feature, and the value of that signal each of its modes pairs with.
  The first pair of each is the signal's value for a reader who names no preference. What
  hands the renderer its keys groups them by these pairs, and holds none of its own.
- `holds-sizes`: each format of the renderer that holds several sizes in one file, with the
  sizes it tells apart by the window's width, under their axis (DEC-102 point 1). What hands
  the renderer its keys groups them by these too, with each scene's width and whether its
  pages are fixed, and any other size takes a file of its own.
- `forced-colours`: what the file gives its shapes and its texts where a reader forces their
  own colours (DEC-023 point 7, DEC-039). Each line, stroke and arrowhead takes the reader's
  text colour. A fill opaque in every key the file holds takes the reader's background
  colour, with an edge of the width named, in px of the page, and the text colour, where it
  has no stroke of its own. That edge lies inside the fill (DEC-039 point 4). The fill of a
  box or an ellipse translucent in some key draws nothing, and a sign takes what an opaque
  fill does, whatever its alpha (DEC-095 point 5, DEC-036 point 4). No box's shadow is drawn
  (DEC-098 point 5). Under
  `grounds`, each line of a text lies on a ground of the colour named, beneath all the lines
  of its run of texts, widened at each end by the `margin` named, in px of the page, for the
  browser's own widths (DEC-039 points 1 and 2).
  Each colour is a system colour of CSS, the reader's, so the file adds none of its own.
- `pages`: each choice a scene leaves open that the medium needs (DEC-001 point 2): how
  pages lie, the gap between two of them, in px of the window, how a page scales,
  `shows-from`, the share of its own width a size shows from, where the file holds several
  (DEC-102 point 2), and what lies `around` the pages of a file whose pages are no fixed
  pages (DEC-102 point 4).
  Under `fixed`, how a file whose scene's root says its pages are fixed pages shows them
  (DEC-031 points 1 to 4): each inside a keyline, on a backdrop that fills the window around
  and between them. The keyline's `width` is in px of the window. Each `share` is the
  percent of the browser's text colour, CSS's `CanvasText`, mixed into its ground colour,
  `Canvas`, so the keyline and the backdrop follow the page's mode and the file writes no
  colour value for them. The keyline's share gives it a contrast of at least 3 to 1 against
  the backdrop and against the browser's ground (DEC-031 point 3). The gutter is the width
  of backdrop at each side of a page: `width` px, or `window-share` percent of the window's
  width where that is less. The viewing step widens its window by the gutter's `width` on
  each side, for every file (DEC-031 point 5). No project setting changes these values.
  Under `print`, how the file prints its pages (DEC-026 points 1 to 6), beside how they lie
  on screen: down the sheets with the same gap, each kept whole on one sheet where it fits;
  the sheet's area as the window; a fixed page inside its keyline, a border of the width and
  the share `fixed` names, as print has no value of its own; each page on the browser's
  ground in its own colours; and the sheet, and where a page breaks, left to the reader and
  the browser.
- `gradients`: whether its medium draws a colour's gradients (DEC-095 point 7). One that says
  no draws each in its plain colour, a loss the capability knows before it runs.
- `glass`: whether its medium blurs what lies behind a box of glass (DEC-100 point 3). A
  declaration that does not say so draws each in its plain colour, a loss the capability knows
  before it runs (`glass_losses`).
- `physical-size`: its format has no physical page of its own. A page file is read in a
  window, and prints on the sheets its reader picks, since it holds no page rule (DEC-026
  point 4), so it loses nothing of a top's physical size (DEC-034 point 3).
- `not-carried`: what the file does not carry yet. What a reader who does not see the page
  gets (DEC-005 point 5) comes with a later version.
- `marks`: the attribute that marks each thing the file holds (`MARKS`), so the viewing
  step reads the words the renderer writes. Each is a handle, which draws nothing, so it is
  named here, apart from what the renderer draws (DEC-078 point 2). A page and a text hold
  their trace id. A layer a screen shows past the page's sides is marked, as are a picture that
  draws a title and the title it draws (DEC-099 points 3 and 4). A shape keeps the canvas's
  `data-id`, so a text takes a mark of its own. A run's sign is marked within its span (DEC-036
  point 3). A line's ground holds its text's trace id (DEC-039 point 1), and a pane of glass its
  box's (DEC-100 point 3). One size's pages in a file of several are marked with their key over
  the size axes, the element a screen scales within each page is marked, and so is what stands
  between two pages that carry their ground on (DEC-102 points 1, 3 and 4).

Standard library only: the check and the viewing step read it without importing the
renderer.
"""

from __future__ import annotations

#: What a renderer may do with a property (DEC-005 point 9).
DRAWS = "draws"

#: The properties each element of the scene holds whatever its type.
_FRAME = ("x", "y", "width", "height")

#: The properties of an image of every source (DEC-025 point 7): a produced output, with its
#: variants and its points; a picture file, by its name and where it lies; a picture role.
#: The renderer draws each from the picture it is handed, whatever its source.
IMAGE = (
    "preserveAspectRatio",
    "output",
    "variants",
    "points",
    "file",
    "library",
    "role",
    "overhang",
)

#: The attribute that marks each thing a page file holds.
MARKS = {
    "page": "data-page",
    "layer": "data-layer",
    "wide": "data-wide",
    "titled": "data-titled",
    "drawn": "data-drawn-by",
    "text": "data-text",
    "line": "data-line",
    "strut": "data-strut",
    "span": "data-span",
    "sign": "data-sign",
    "ground": "data-ground",
    "glass": "data-glass",
    "drawing": "data-drawing",
    "scaled": "data-scaled",
    "gap": "data-gap",
}

#: The format of the renderer that holds several modes in one file, and its signal pairs.
HOLDS_MODES = {
    "html": {
        "colour-scheme": {
            "signal": "prefers-color-scheme",
            "pairs": {"light": "light", "dark": "dark"},
        },
        "contrast": {
            "signal": "prefers-contrast",
            "pairs": {"standard": "no-preference", "high": "more"},
        },
    },
}

#: The sizes one file of that format tells apart by the window's width, by their axis.
HOLDS_SIZES = {"html": {"device": ("desktop", "tablet", "phone")}}

DECLARATION = {
    "name": "html",
    "kind": "renderer",
    "version": "1.15.0",
    "seam": 13,
    "module": "html",
    "about": (
        "A page file for each language, holding the sizes a window's width tells apart and the "
        "modes a reader's signal names: real text over SVG shapes."
    ),
    "profile": "default",
    "programs": [],
    "services": [],
    "holds-modes": HOLDS_MODES,
    "holds-sizes": HOLDS_SIZES,
    "forced-colours": {
        "lines": "CanvasText",
        "opaque-fills": "Canvas",
        "edge": {"colour": "CanvasText", "width": 1},
        "translucent-fills": "none",
        "grounds": {"colour": "Canvas", "margin": 1},
    },
    "pages": {
        "lie": "one under another, each in the middle of the window",
        "gap": 24,
        "scale": "shrinks whole with a narrower window and never grows",
        "shows-from": 0.75,
        "around": "the pages' own ground, on a screen, where they share one opaque ground",
        "fixed": {
            "keyline": {"width": 1, "share": 48},
            "backdrop": {"share": 7},
            "gutter": {"width": 32, "window-share": 4},
        },
        "print": {
            "lie": "one after another down the sheets, each kept whole on one sheet where it fits",
            "scale": "shrinks with the sheet's area and never grows",
            "fixed": "inside its keyline, a border, in the sheet's area less the keyline",
            "colours": "each page on the browser's ground, in its own colours exactly",
            "sheet": "the reader's",
            "breaks": "the browser's",
        },
    },
    "physical-size": {"page": False, "maps": False},
    "gradients": True,
    "glass": True,
    "not-carried": ["alternative text", "reading order", "structure"],
    "marks": MARKS,
    "draws": {
        "group": dict.fromkeys((*_FRAME, "page"), DRAWS),
        "box": dict.fromkeys((*_FRAME, "fill", "stroke", "stroke-width", "rx", "shadow"), DRAWS),
        "ellipse": dict.fromkeys((*_FRAME, "fill", "stroke", "stroke-width"), DRAWS),
        "line": dict.fromkeys(
            (
                *_FRAME,
                "x1",
                "y1",
                "x2",
                "y2",
                "stroke",
                "stroke-width",
                "rx",
                "marker-start",
                "marker-end",
                "points",
                "attached",
                "no-gradient",
            ),
            DRAWS,
        ),
        "text": dict.fromkeys(
            (
                *_FRAME,
                "text-anchor",
                "line-height",
                "text",
                "paragraphs",
                "lines",
                "measured-height",
                "overflow",
                "drawn-by",
            ),
            DRAWS,
        ),
        "image": dict.fromkeys((*_FRAME, *IMAGE), DRAWS),
        "path": dict.fromkeys(
            (*_FRAME, "d", "fill-rule", "fill", "stroke", "stroke-width"),
            DRAWS,
        ),
    },
}
