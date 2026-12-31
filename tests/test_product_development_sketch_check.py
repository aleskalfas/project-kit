"""The check of a sketch's page against its request, from the page's text (product-development
DEC-007 point 8; DEC-008 point 8): each thing it finds, on a page that has it and on one that comes
near and does not, through `pkit product sketch check`, where no browser is found; that it lists
everything at once, writes nothing and says that the page was not opened, and why; the sketcher's
folder and hand-back document it reads; and the limits, with the allowance beside each (DEC-009
point 1)."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_library import LIB
from tests.product_development_world import DECIDED, World, ok, set_up_once, snapshot

PRODUCT = "bike-repair"
SKETCHES = ".agent-workspace/product-development/sketches"
FOLDER = f"{SKETCHES}/booking"
REQUEST = f"{PRODUCT}--rq-001-booking"
NOTE = "choosing a slot books it"
WHY = ("--why", "It changed.")


@pytest.fixture(autouse=True)
def no_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    """These tests read the page's text alone, as where no browser is found."""
    monkeypatch.setattr(pd.LIB["browser"], "KNOWN", ())


#: A view's own first rule, which every view of the page has.
BASE = ".{code}{{fill:none;stroke:none;font:19px sans-serif}}"


def view(code: str, inside: str, style: str = "", more: str = "") -> str:
    """A view of the markup's form, 200 units wide and 100 high, that holds `inside`."""
    return (
        f'<svg class="{code}" data-view="{code}"{more} width="200" height="100" '
        f'viewBox="0 0 200 100"><style>{BASE.format(code=code)}{style}</style>{inside}</svg>'
    )


RIDER = view(
    "vw-001-el-001-a",
    '<g class="vw-001-el-001-a-figure"><path d="M0 0H40"/></g>',
    "@media (prefers-reduced-motion:no-preference){.vw-001-el-001-a-figure"
    "{animation:vw-001-el-001-a-sway 2s ease-in-out infinite}}"
    "@keyframes vw-001-el-001-a-sway{to{transform:rotate(2deg)}}",
)
PICKER = view(
    "vw-001-el-003-a",
    '<rect class="vw-001-el-003-a-slot" width="40" height="30"/>'
    "<script><![CDATA[(() => { const root = document.currentScript.parentNode; "
    "let open = false; const show = to => { open = to && 1 < 2; }; show(open); "
    "root.classList.toggle('vw-001-el-003-a-open', open); })();]]></script>",
    ".vw-001-el-003-a-open .vw-001-el-003-a-slot:hover{stroke:#3b3b3b}",
)
SCREEN = view(
    "vw-001-el-002-a",
    '<text class="vw-001-el-002-a-words">Book now</text>'
    '<g data-part="slot-picker" data-element="el-003-slot-picker" transform="scale(.8)">'
    f"{PICKER}</g>",
    ".vw-001-el-002-a-words{fill:#1f2937}",
)
PAGE = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Booking</title>
<style>.paper{{margin:0;background:#fafafa url("data:image/gif;base64,R0lGODlhAQABAAAAACw=")}}</style>
</head>
<body class="paper">
<svg data-drawing viewBox="0 0 1600 900">
<defs><pattern id="hatch" width="6" height="6"><path d="M0 0V6"/></pattern></defs>
<g data-title><text>How a rider books</text></g>
<g data-ground><path d="M0 800H1600"/></g>
<g data-part="stranded-rider" data-element="el-001-stranded-rider" transform="translate(100 200) scale(.9)">
<path fill="url(#hatch)" d="M0 100H200"/>
{RIDER}
</g>
<g data-part="booking-screen" data-element="el-002-booking-screen" transform="translate(700 100)">
{SCREEN}
</g>
<g data-label data-element="el-003-slot-picker"><text><tspan>Slot </tspan><tspan>picker</tspan></text></g>
<g data-annotation="1"><path d="M10 10L20 20"/></g>
<g data-note="1" data-elements="el-002-booking-screen el-003-slot-picker">
<text><tspan>choosing a slot </tspan><tspan>books it</tspan></text></g>
</svg>
<script>const drawing = document.querySelector('[data-drawing]'); drawing.dataset.state = 'ready';</script>
</body>
</html>
"""  # noqa: E501 - the markup of a page, a tag to a line

HAND_BACK = """\
pkit_schema: product-development:sketch-hand-back
schema_version: 1
request: bike-repair--rq-001-booking
views:
  vw-001-el-001-a:
    shows: From the side
  vw-001-el-002-a:
    shows: Before a slot is chosen
  vw-001-el-003-a:
    shows: Two slots
"""


# --- a request, and a page drawn for it -----------------------------------------------------------


def product(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, elements: Sequence[Any], name: str = PRODUCT
) -> World:
    """A product `name` with `elements`, each a name and the number of what contains it, if any,
    numbered in their order."""
    here = pd.world(tmp_path, monkeypatch)
    with_elements(here, elements, name)
    return here


@set_up_once
def with_elements(here: World, elements: Sequence[Any], name: str = PRODUCT) -> None:
    pd.started(here, name)
    ids = [f"{name}--el-{number:03d}-{each}" for number, (each, _) in enumerate(elements, 1)]
    for each, container in elements:
        within = ("--container", ids[container - 1]) if container else ()
        words = ("--name", each, "--mark", "product", "--purpose", f"Is the {each}.")
        ok(here, "element_new", name, *words, *within, DECIDED)


@set_up_once
def asked(here: World, kind: str, named: Sequence[str], *more: str, product: str = PRODUCT) -> str:
    """Write a request of `product` for the elements `named`, record a sketcher's start on it, and
    give its id."""
    words = ("--slug", "booking", "--kind", kind, "--serves", product, "--question", "How?")
    drawn = [f"{product}--{each}" for each in named]
    done = ok(
        here,
        "sketch_request_new",
        product,
        *words,
        *pd.AN_IDEA,
        "--elements",
        *drawn,
        *more,
        DECIDED,
    )
    request = str(re.findall(rf"{product}--rq-\d+-booking", done)[0])
    ok(here, "sketch_request_record_start", request, "--sketcher", "product-sketcher", DECIDED)
    return request


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A request that asks for a rider and a booking screen, which contains a slot picker and a
    retired map; a street it does not bring; and the page drawn for it."""
    world = pd.world(tmp_path, monkeypatch)
    with_a_booking_asked_for(world)
    drawn(world)
    return world


@set_up_once
def with_a_booking_asked_for(world: World) -> None:
    elements = [
        ("stranded-rider", 0),
        ("booking-screen", 0),
        ("slot-picker", 2),
        ("area-map", 2),
        ("breakdown-street", 0),
    ]
    with_elements(world, elements)
    ok(world, "element_retire", f"{PRODUCT}--el-004-area-map", *WHY, DECIDED)
    note = ("--note", NOTE, *(f"{PRODUCT}--{each}" for each in ("el-002-booking-screen", PICKED)))
    names = ("el-001-stranded-rider", "el-002-booking-screen")
    asked(world, "sketch", names, "--annotation", "A tap here hand", *note)


PICKED = "el-003-slot-picker"


def drawn(here: World, page: str | None = PAGE, hand_back: str | None = HAND_BACK) -> None:
    """The sketcher's folder, with its page and its hand-back document, each where given."""
    folder = here.root / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in (("page.html", page), ("hand-back.yaml", hand_back)):
        (folder / name).unlink(missing_ok=True)
        if text is not None:
            (folder / name).write_text(text, encoding="utf-8")


def checked(here: World, request: str = REQUEST, folder: str = FOLDER) -> pd.Run:
    """Run the check, which must write nothing."""
    before = snapshot(here.root)
    done = here.run("sketch_check", request, "--from", str(here.root / folder))
    assert snapshot(here.root) == before
    return done


def found(here: World, page: str | None = PAGE, hand_back: str | None = HAND_BACK) -> list[Any]:
    """What the check finds in `page`, each as its label and its message."""
    drawn(here, page, hand_back)
    done = checked(here)
    assert done.err == ""
    pairs = re.findall(r"^  error +\S+  \[([\w-]+)\]\n    (.*)$", done.out, re.MULTILINE)
    assert done.code == (1 if pairs else 0), done.out
    return pairs


def with_change(old: str, new: str, page: str = PAGE) -> str:
    assert page.count(old) == 1, (page.count(old), old)
    return page.replace(old, new)


# --- a page that fits, and one that does not ------------------------------------------------------


def test_a_page_that_draws_what_is_asked_has_nothing_to_mend(here: World) -> None:
    done = checked(here)
    assert done.code == 0, done.out
    assert "not opened: no browser" in done.out
    assert "error" not in done.out


def test_everything_wrong_is_listed_at_once_each_with_its_line_and_part(here: World) -> None:
    page = with_change("scale(.8)", "scale(.5)")
    page = with_change("<tspan>Slot </tspan>", "<tspan>Time </tspan>", page)
    page = with_change('<g data-annotation="1"><path d="M10 10L20 20"/></g>\n', "", page)
    drawn(here, page)

    done = checked(here)

    assert done.code == 1
    labels = re.findall(r"\[([\w-]+)\]", done.out)
    assert sorted(labels) == ["label", "missing", "placed"]
    line = page[: page.index("<tspan>Time")].count("\n") + 1
    assert f"{FOLDER}/page.html:{line}  [label]" in done.out
    assert "`booking-screen--slot-picker` stands at 0.5 " in done.out and "0.7" in done.out
    assert "3 things to mend" in done.out and "not opened" in done.out


SCRIPT = "drawing.dataset.state = 'ready';"
BEFORE_DRAWING = '<svg data-drawing viewBox="0 0 1600 900">'
RIDER_PART = 'data-part="stranded-rider" data-element="el-001-stranded-rider"'
ANNOTATION = '<g data-annotation="1">'
NOTED = '<g data-note="1" data-elements="el-002-booking-screen el-003-slot-picker">'
GROUND = '<g data-ground><path d="M0 800H1600"/></g>'
SLOT = '<rect class="vw-001-el-003-a-slot" width="40" height="30"/>'
FIGURE = '<g class="vw-001-el-001-a-figure">'
IN_PICKER = 'data-part="slot-picker" data-element="el-003-slot-picker"'


def held_in_pages(depth: int) -> str:
    """A picture from outside, in a page in a page, `depth` of them."""
    inner = '<img src="van.png">'
    for _ in range(depth):
        inner = (
            f"<iframe srcdoc='{inner.replace('&', '&amp;').replace(chr(39), '&#39;')}'></iframe>"
        )
    return f"<foreignObject>{inner}</foreignObject>"


#: Each thing the check finds: what of the page is changed, to what, its label, and what its message
#: must name.
WRONG = {
    # what loads from, or names an address, outside the page
    "a script's source": (
        "<script>const",
        '<script src="menu.js"></script><script>const',
        *("outside", "menu.js"),
    ),
    "a linked file": (
        "<title>",
        '<link rel="stylesheet" href="look.css"><title>',
        "outside",
        "look.css",
    ),
    "a picture": (SLOT, f'{SLOT}<image href="van.png"/>', "outside", "van.png"),
    "a style's url": ("margin:0;", "margin:0;cursor:url(hand.cur);", "outside", "hand.cur"),
    "an import": ("<style>.paper", "<style>@import 'look.css';.paper", "outside", "look.css"),
    "an attribute's url": ("url(#hatch)", "url(hatch.svg#hatch)", "outside", "hatch.svg"),
    "a link's address": (
        SLOT,
        f'<a href="https://example.org/slots">{SLOT}</a>',
        "outside",
        "example.org",
    ),
    "an older link's address": (
        SLOT,
        f'{SLOT}<use xlink:href="https://example.org/slots.svg#a"/>',
        *("outside", "example.org"),
    ),
    "a namespace of another's": (
        "<svg data-drawing",
        '<svg xmlns:shop="https://example.org/shop" data-drawing',
        *("outside", "example.org"),
    ),
    "a base": ("<title>", '<base target="_top"><title>', "outside", "base"),
    "a policy of its own": (
        "<title>",
        '<meta http-equiv="Content-Security-Policy" content="default-src *"><title>',
        *("outside", "policy"),
    ),
    "a refresh": (
        "<title>",
        '<meta http-equiv="Refresh" content="5"><title>',
        "outside",
        "refresh",
    ),
    "a frame's page": (
        SLOT,
        f'{SLOT}<foreignObject><iframe src="slots.html"></iframe></foreignObject>',
        *("outside", "slots.html"),
    ),
    "an embedded object": (
        SLOT,
        f'{SLOT}<foreignObject><object data="slots.pdf"></object></foreignObject>',
        *("outside", "slots.pdf"),
    ),
    "an address in a script": (
        SCRIPT,
        "const at = 'https://example.org/a';",
        "outside",
        "example.org",
    ),
    "a source set by a script": (
        SCRIPT,
        "drawing.lastChild.src = 'van.png';",
        "outside",
        "van.png",
    ),
    "a form": (SLOT, f"{SLOT}<foreignObject><form></form></foreignObject>", "outside", "form"),
    "an address in a page in a page": (SLOT, f"{SLOT}{held_in_pages(2)}", "outside", "van.png"),
    "a page too deep in others to read": (
        SLOT,
        f"{SLOT}{held_in_pages(300)}",
        *("outside", "too deep"),
    ),
    # a script's plain uses
    "a fetch": (SCRIPT, "fetch('data:,');", "script", "fetch"),
    "a socket": (SCRIPT, "new WebSocket(drawing.id);", "script", "WebSocket"),
    "a peer connection": (SCRIPT, "new RTCPeerConnection();", "script", "RTCPeerConnection"),
    "a beacon": (SCRIPT, "navigator.sendBeacon(drawing.id);", "script", "sendBeacon"),
    "a window opened": (SCRIPT, "window.open('');", "script", "window.open"),
    "a window opened beside a name of its own": (
        SCRIPT,
        "const open = 1; window.open('');",
        *("script", "window.open"),
    ),
    "the page moved": (SCRIPT, "location.href = drawing.id;", "script", "location.href"),
    "the page moved in a handler": (
        SLOT,
        SLOT.replace("/>", " onclick=\"location='#a'\"/>"),
        "script",
        "location",
    ),
    "a use a template fills in": (SCRIPT, "drawing.id = `a ${fetch(1)}`;", "script", "fetch"),
    # drawn outside a part, an annotation or the ground
    "a stray line": (GROUND, f'{GROUND}<path d="M0 0H9"/>', "unmarked", "path"),
    "a stray line in a group": (GROUND, f"{GROUND}<g><circle r='4'/></g>", "unmarked", "circle"),
    "a second ground": (GROUND, GROUND * 2, "unmarked", "ground"),
    "a thing beside the drawing": (
        "</svg>\n<script>const",
        "</svg>\n<p>Tap</p><script>const",
        "unmarked",
        "`p`",
    ),
    # asked for, and not shown
    "an annotation not drawn": (ANNOTATION, "<g data-label>", "missing", "annotation 1"),
    "a note not drawn": (NOTED, "<g data-title>", "missing", "note 1"),
    # a part
    "a part with no element": (
        f" {RIDER_PART}",
        ' data-part="stranded-rider"',
        "part",
        "stranded-rider",
    ),
    "a part with no name": (
        f" {RIDER_PART}",
        ' data-element="el-001-stranded-rider"',
        "part",
        "data-part",
    ),
    "an element's earlier name": (
        "el-001-stranded-rider",
        "el-001-lost-rider",
        "part",
        "el-001-stranded-rider",
    ),
    "an element not brought": (
        IN_PICKER,
        'data-part="breakdown-street" data-element="el-005-breakdown-street"',
        "part",
        "does not bring",
    ),
    "an element not held": (
        IN_PICKER,
        'data-part="bell" data-element="el-009-bell"',
        "part",
        "el-009-bell",
    ),
    "a retired element": (
        IN_PICKER,
        'data-part="area-map" data-element="el-004-area-map"',
        "part",
        "retired",
    ),
    # its name
    "another element's name": (
        'data-part="stranded-rider"',
        'data-part="rider"',
        "name",
        "stranded-rider",
    ),
    "a first showing numbered": (
        'data-part="stranded-rider"',
        'data-part="stranded-rider-2"',
        "name",
        "`stranded-rider`",
    ),
    "a showing numbered 1": (
        'data-part="stranded-rider"',
        'data-part="stranded-rider-1"',
        "name",
        "stranded-rider-1",
    ),
    "a name twice": (
        GROUND,
        f'{GROUND}<g data-part="stranded-rider" data-element="el-001-stranded-rider"></g>',
        *("name", "two parts"),
    ),
    "a showing left out": (
        GROUND,
        f'{GROUND}<g data-part="stranded-rider-3" data-element="el-001-stranded-rider"></g>',
        *("name", "`stranded-rider-2`"),
    ),
    # a label
    "a label of other words": (
        "<tspan>Slot </tspan>",
        "<tspan>The slot </tspan>",
        "label",
        "slot picker",
    ),
    "a label whose words run together": (
        "<tspan>Slot </tspan>",
        "<tspan>Slot</tspan>",
        "label",
        "Slotpicker",
    ),
    "a label of no element": (
        f'<g data-label data-element="{PICKED}">',
        "<g data-label>",
        "label",
        "Slot picker",
    ),
    # an annotation
    "an annotation with no number": (
        ANNOTATION,
        f"{ANNOTATION}</g><g data-annotation>",
        "annotation",
        "no number",
    ),
    "an annotation not asked for": (
        ANNOTATION,
        f'{ANNOTATION}</g><g data-annotation="2">',
        "annotation",
        "2",
    ),
    # a note
    "a note not held": (NOTED, f'<g data-note="2"></g>{NOTED}', "note", "note 2"),
    "a note's words changed": ("books it</tspan>", "holds it</tspan>", "note", NOTE),
    "a note of other elements": (
        NOTED,
        NOTED.replace("el-002-booking-screen ", ""),
        "note",
        "el-002-booking-screen",
    ),
    # frames
    "a frame in a sketch": (GROUND, f'{GROUND}<g data-frame="1"></g>', "frame", "sketch"),
    # a view
    "a view of another element": ("vw-001-el-001-a", "vw-001-el-005-a", "view", "el-005"),
    "a code of another request": ("vw-001-el-001-a", "vw-002-el-001-a", "view", "vw-001-el-001-a"),
    "a code of another form": ("vw-001-el-001-a", "rider", "view", "`vw-001-el-004-a`"),
    "a view set apart from its part": (RIDER, f"<g>{RIDER}</g>", "view", "vw-001-el-001-a"),
    "one code on two drawings": (
        GROUND,
        f'{GROUND}<g data-part="stranded-rider-2" data-element="el-001-stranded-rider">'
        + RIDER.replace("M0 0H40", "M0 0H50")
        + "</g>",
        *("view", "stranded-rider-2"),
    ),
    # how it is placed
    "a view too small": ("scale(.9)", "scale(.69)", "placed", "0.69"),
    "a view too large": ("scale(.9)", "scale(1.36)", "placed", "1.36"),
    "a view too small through what holds it": (
        "scale(.8)",
        "scale(.75) scale(.9)",
        "placed",
        "0.675",
    ),
    "a view in a group that shrinks it": (
        f"{RIDER}\n</g>",
        f"{RIDER}\n</g>".replace('width="200"', 'width="100"'),
        "placed",
        "0.45",
    ),
    "a view tilted": ("scale(.9)", "skewX(-20)", "placed", "tilted"),
    "a view squeezed": ("scale(.9)", "scale(.9 .8)", "placed", "tilted"),
    "lettering mirrored": (
        "translate(700 100)",
        "translate(700 100) scale(-1 1)",
        "placed",
        "mirrored",
    ),
    "lettering a script makes mirrored": (
        'scale(.8)">' + PICKER,
        'scale(-.8 .8)">' + PICKER.replace("show(open);", "make('text', 'Free');"),
        *("placed", "booking-screen--slot-picker"),
    ),
    "a transform that cannot be read": ("scale(.9)", "scale(90%)", "placed", "scale(90%)"),
    # inside a view
    "a label in a view": (SLOT, f"<g data-label></g>{SLOT}", "inside", "label"),
    "an annotation in a view": (SLOT, f'<g data-annotation="1"></g>{SLOT}', "inside", "annotation"),
    "a note in a view": (SLOT, f'<g data-note="1"></g>{SLOT}', "inside", "note"),
    "a frame in a view": (SLOT, f'<g data-frame="1"></g>{SLOT}', "inside", "frame"),
    "an id in a view": (SLOT, SLOT.replace("<rect", '<rect id="slot"'), "inside", "slot"),
    "a part its view's element does not contain": (
        FIGURE,
        f'<g data-part="booking-screen" data-element="el-002-booking-screen"></g>{FIGURE}',
        *("inside", "stranded-rider--booking-screen"),
    ),
    "a view not flat in one that is": (
        'data-view="vw-001-el-002-a"',
        'data-view="vw-001-el-002-a" data-flat',
        "inside",
        "slot-picker",
    ),
    # its names
    "a class not its own": (
        FIGURE,
        '<g class="vw-001-el-001-a-figure figure">',
        "own-names",
        "`figure`",
    ),
    "a class of a longer code": (
        FIGURE,
        '<g class="vw-001-el-001-ab">',
        "own-names",
        "vw-001-el-001-ab",
    ),
    "a rule on a tag": (
        ".vw-001-el-002-a-words{",
        ".vw-001-el-002-a-words, .vw-001-el-002-a text{",
        "own-names",
        ".vw-001-el-002-a text",
    ),
    "a rule that leans on the page": (
        ".vw-001-el-002-a-words{",
        ".paper .vw-001-el-002-a-words{",
        "own-names",
        "`paper`",
    ),
    "a rule its own class only denies": (
        ".vw-001-el-002-a-words{",
        ":not(.vw-001-el-002-a-words){",
        "own-names",
        ":not(",
    ),
    "an animation not its own": (
        "@keyframes vw-001-el-001-a-sway",
        "@keyframes sway",
        "own-names",
        "`sway`",
    ),
    "a class a script names": ("'vw-001-el-003-a-open'", "'open'", "own-names", "`open`"),
    # what the save puts in
    "a script before the head": (
        '<html lang="en">\n',
        '<html lang="en">\n<script></script>\n',
        "page",
        "<head>",
    ),
    "words after the body": ("</body>\n", "</body>\n<!-- drawn -->\n", "page", "</body>"),
    "a class of the shipped script's": (
        'class="paper"',
        'class="paper sketch-high"',
        "page",
        "sketch-high",
    ),
    "a drawing of another width": ("0 0 1600 900", "0 0 800 450", "page", "1600"),
    "another encoding": (
        '<meta charset="utf-8">',
        '<meta charset="windows-1250">',
        "page",
        "`windows-1250`, and it is saved as UTF-8",
    ),
    "another encoding in the older form": (
        '<meta charset="utf-8">',
        '<meta http-equiv="Content-Type" content="text/html; charset=iso-8859-2">',
        "page",
        "iso-8859-2",
    ),
}


@pytest.mark.parametrize("case", WRONG)
def test_the_check_finds_and_names(here: World, case: str) -> None:
    old, new, label, named = WRONG[case]
    page = PAGE.replace(old, new) if old in ("vw-001-el-001-a", "el-001-stranded-rider") else None
    seen = found(here, page or with_change(old, new))
    assert [message for its, message in seen if its == label and named in message], seen


#: What comes near to each of those, and is none.
FINE = {
    "a namespace's name": (
        SCRIPT,
        "document.createElementNS('http://www.w3.org/2000/svg', 'path');",
    ),
    "a namespace on a tag": (
        "<svg data-drawing",
        '<svg xmlns="http://www.w3.org/2000/svg" data-drawing',
    ),
    "the namespaces a drawing's markup uses": (
        "<svg data-drawing",
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        'xmlns:xml="http://www.w3.org/XML/1998/namespace" data-drawing',
    ),
    "an older link to a place in the page": (SLOT, f'{SLOT}<use xlink:href="#hatch"/>'),
    "a namespace declared by a script": (
        SCRIPT,
        "drawing.setAttributeNS('http://www.w3.org/2000/xmlns/', 'xmlns:xlink', "
        "'http://www.w3.org/1999/xlink');",
    ),
    "a picture as data": (
        SLOT,
        f'{SLOT}<image href="data:image/gif;base64,R0lGODlhAQABAAAAACw="/>',
    ),
    "words that read as a use": (SCRIPT, "const sign = 'open (till 8)', ask = \"fetch(it)\";"),
    "a comment that names an address": (SCRIPT, "/* https://example.org */ // fetch(it)"),
    "a name of the script's own": (SCRIPT, "const open = () => 1, at = { fetch() {} }; open(at);"),
    "a place read, not set": (
        SCRIPT,
        "const at = { location: 1 }; at.location = location.hash === '';",
    ),
    "a reload in a word": (SCRIPT, "const important = /[/'\"]/; drawing.id = important;"),
    "no encoding": ('<meta charset="utf-8">\n', ""),
    "the encoding in the older form": (
        '<meta charset="utf-8">',
        '<meta http-equiv="content-type" content="text/html; charset=UTF-8">',
    ),
    "a second showing": (
        GROUND,
        f'{GROUND}<g data-part="stranded-rider-2" data-element="el-001-stranded-rider">{RIDER}</g>',
    ),
    "a second showing at another size": (
        GROUND,
        f'{GROUND}<g data-part="stranded-rider-2" data-element="el-001-stranded-rider">'
        + RIDER.replace('width="200" height="100"', 'width="180" height="90"')
        + "</g>",
    ),
    "a group that only holds": (GROUND, f"<g>{GROUND}</g>"),
    "a wrapper around the drawing": (BEFORE_DRAWING, f"<main>{BEFORE_DRAWING}"),
    "a view at the least size": ("scale(.9)", "scale(.7)"),
    "a view a hair below it": ("scale(.9)", "scale(.6951)"),
    "a view at the most size": ("scale(.9)", "scale(1.35)"),
    "a view turned": ("scale(.9)", "rotate(30) scale(.9)"),
    "a view a hair uneven": ("scale(.9)", "scale(.9 .892)"),
    "a far view": (
        f'<g {RIDER_PART} transform="translate(100 200) scale(.9)">',
        f'<g {RIDER_PART} data-far transform="scale(.3)">',
    ),
    "what a far view holds": (
        'translate(700 100)">',
        'translate(700 100) scale(.3)" data-far>',
    ),
    "a view without lettering mirrored": ("scale(.9)", "scale(-.9 .9)"),
    "a view inside a mirrored turn": ("scale(.8)", "matrix(.8 0 0 .8 9 9)"),
    "a flat view tilted": ("scale(.9)", "skewY(20)"),
    "a rule of own classes in is()": (
        ".vw-001-el-002-a-words{",
        ".vw-001-el-002-a > :is(.vw-001-el-002-a-words, .vw-001-el-002-a-line)::before{",
    ),
}


@pytest.mark.parametrize("case", FINE)
def test_the_check_passes_over(here: World, case: str) -> None:
    old, new = FINE[case]
    page = with_change(old, new)
    if case == "a flat view tilted":
        page = with_change(
            'data-view="vw-001-el-001-a"', 'data-view="vw-001-el-001-a" data-flat', page
        )
    if case == "a wrapper around the drawing":
        page = with_change("</svg>\n<script>const", "</svg></main>\n<script>const", page)
    assert found(here, page) == []


def test_a_page_without_a_requested_element_or_with_no_view_of_it(here: World) -> None:
    start, end = PAGE.index(f"<g {RIDER_PART}"), PAGE.index('<g data-part="booking-screen"')
    gone = found(
        here,
        PAGE[:start] + PAGE[end:],
        HAND_BACK.replace("  vw-001-el-001-a:\n    shows: From the side\n", ""),
    )
    assert [label for label, _ in gone] == ["missing"]
    assert "el-001-stranded-rider" in gone[0][1] and "no part" in gone[0][1]

    plain = with_change(RIDER, '<path d="M0 0H40"/>')
    [(label, message)] = [each for each in found(here, plain) if each[0] != "hand-back"]
    assert label == "part" and "no view" in message and "el-001-stranded-rider" in message


def test_a_note_whose_element_no_part_shows(here: World) -> None:
    page = with_change(SCREEN, view("vw-001-el-002-a", '<path d="M0 0H9"/>'))
    seen = found(here, page)
    assert ("note", f"note 1 names `{PICKED}`, which the page does not show") in seen
    assert [
        message for label, message in seen if label == "label" and "no part shows it" in message
    ]


def test_a_page_with_no_drawing_says_so_alone(here: World) -> None:
    page = with_change("<svg data-drawing ", "<svg ")
    assert [label for label, _ in found(here, page) if label != "hand-back"] == ["page"]


# --- what a part that stands on the page itself holds ---------------------------------------------

VAN = view("vw-001-el-001-a", '<path d="M0 0H90"/>')
DRAWER = view("vw-001-el-002-a", '<path d="M0 0H30"/>')
MARK = '<path d="M0 90H80"/>'


def part(name: str, *inside: str) -> str:
    number = {"repair-van": 1, "spares-drawer": 2, "rider": 3}[name]
    return f'<g data-part="{name}" data-element="el-{number:03d}-{name}">{"".join(inside)}</g>'


@pytest.fixture
def van(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A request that asks for a repair van, which contains a spares drawer, and brings no rider."""
    world = product(tmp_path, monkeypatch, [("repair-van", 0), ("spares-drawer", 1), ("rider", 0)])
    asked(world, "sketch", ["el-001-repair-van"])
    return world


def found_in(van: World, drawn: str) -> list[Any]:
    """What the check finds in a page that draws `drawn` alone, with words for each view of it."""
    codes = sorted(set(re.findall(r'data-view="([^"]+)"', drawn)))
    told = "".join(f"\n  {code}: {{shows: As drawn}}" for code in codes) or " {}"
    head = HAND_BACK[: HAND_BACK.index("views:")]
    page = (
        "<!DOCTYPE html>\n<html>\n<head><title>Van</title></head>\n"
        f"<body>\n{BEFORE_DRAWING}{drawn}</svg>\n</body>\n</html>\n"
    )
    return found(van, page, f"{head}views:{told}\n")


@pytest.mark.parametrize(
    "drawn",
    [
        pytest.param(part("repair-van", MARK, VAN), id="a view with its shadow"),
        pytest.param(
            part("repair-van", VAN, part("spares-drawer", DRAWER)), id="a view beside a part"
        ),
        pytest.param(part("spares-drawer", part("repair-van", VAN)), id="a part that groups"),
        pytest.param(
            part(
                "spares-drawer",
                "<title>Van</title><g><a>",
                part("repair-van", VAN),
                "</a></g>",
                '<g data-label data-element="el-001-repair-van"><text>Repair van</text></g>',
            ),
            id="a part that groups through plain groups, with a label",
        ),
        pytest.param(
            part("repair-van", VAN.replace("</svg>", part("spares-drawer", MARK) + "</svg>")),
            id="a part in a view that draws its element itself",
        ),
        pytest.param(
            part("repair-van", VAN.replace("</svg>", part("spares-drawer") + "</svg>")),
            id="a part in a view that holds nothing",
        ),
    ],
)
def test_a_part_that_holds_what_it_may_has_nothing_to_mend(van: World, drawn: str) -> None:
    assert found_in(van, drawn) == []


@pytest.mark.parametrize(
    ("drawn", "label", "named"),
    [
        pytest.param(
            part("repair-van", VAN) + part("spares-drawer", MARK),
            *("part", ("`spares-drawer`", "a `path` of its own", "`el-002-spares-drawer`")),
            id="its own marks and no view",
        ),
        pytest.param(
            part("repair-van", VAN, part("spares-drawer", MARK)),
            *("part", ("`spares-drawer`", "a `path` of its own")),
            id="the same, in a part of the page's",
        ),
        pytest.param(
            part("spares-drawer", part("repair-van", VAN), f"<g>{MARK}</g>"),
            *("part", ("`spares-drawer`", "a `path` of its own", "only the parts")),
            id="its own marks beside the parts it groups",
        ),
        pytest.param(
            part("repair-van", VAN) + part("spares-drawer", "<g><title>Drawer</title></g>"),
            *("part", ("`spares-drawer`", "nothing", "`el-002-spares-drawer`")),
            id="nothing at all",
        ),
        pytest.param(
            part("repair-van", MARK),
            *("part", ("`repair-van`", "a `path` of its own")),
            id="a requested element's own marks",
        ),
        pytest.param(
            part("repair-van", part("spares-drawer", DRAWER)),
            *("missing", ("`el-001-repair-van`", "`repair-van` only groups")),
            id="a requested element that only groups",
        ),
        pytest.param(
            part("repair-van", MARK, DRAWER),
            *("view", ("`el-001`", "`el-002`")),
            id="a view of another element",
        ),
        pytest.param(
            part("repair-van", f"<g>{VAN}</g>"),
            *("view", ("vw-001-el-001-a",)),
            id="a view set apart from its part",
        ),
        pytest.param(
            part(
                "repair-van",
                f'<g class="vw-001-el-001-a" data-view="vw-001-el-001-a">'
                f"{part('spares-drawer', MARK)}</g>",
            ),
            *("view", ("is a `g`",)),
            id="a view that is no svg",
        ),
        pytest.param(
            part("repair-van", VAN) + part("rider", MARK),
            *("part", ("`el-003-rider`", "does not bring")),
            id="an element not brought",
        ),
    ],
)
def test_one_thing_wrong_in_a_part_is_said_once(
    van: World, drawn: str, label: str, named: Sequence[str]
) -> None:
    [(its, message)] = found_in(van, drawn)
    assert its == label
    assert all(each in message for each in named), message


def test_a_part_of_a_requested_element_is_not_told_to_only_group(van: World) -> None:
    [(label, message)] = found_in(van, part("repair-van", MARK, part("spares-drawer", DRAWER)))
    assert label == "part" and "as a view" in message and "only the parts" not in message


# --- the element tree as it stands ----------------------------------------------------------------


def test_the_check_reads_the_tree_as_it_stands(here: World) -> None:
    """A rename and a move while a sketcher draws are found on the page it then hands back."""
    ok(here, "element_rename", f"{PRODUCT}--{PICKED}", "--name", "slot-list", *WHY, DECIDED)
    seen = found(here)
    assert {label for label, _ in seen} == {"part", "name", "label", "note"}
    assert all("slot-list" in message or "slot list" in message for _, message in seen)


# --- a storyboard, and the reference drawing the capability ships ---------------------------------

#: The elements the shipped reference drawing shows, in the order of their numbers, each with the
#: number of what contains it.
SHOWN = [
    ("repair-van", 0),
    ("mechanic", 0),
    ("work-stand", 1),
    ("spares-drawer", 1),
    ("rider", 0),
    ("rider-bicycle", 0),
    ("repair-ticket", 0),
    ("street-houses", 0),
    ("van-awning", 1),
    ("fold-down-counter", 1),
    ("tool-wall", 1),
    ("roof-wheel", 1),
    ("van-name", 1),
]
REFERENCE = (LIB / "sketches/default-style.html").read_text(encoding="utf-8")
CODES = sorted(set(re.findall(r'data-view="([^"]+)"', REFERENCE)))
TOLD = "\n".join(
    [
        "pkit_schema: product-development:sketch-hand-back",
        "schema_version: 1",
        f"request: {REQUEST}",
        "views:",
        *(f"  {code}: {{shows: As drawn}}" for code in CODES),
    ]
)


@pytest.fixture
def storyboard(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A product whose elements are those of the shipped reference drawing, and a request that asks
    for what it shows."""
    world = product(tmp_path, monkeypatch, SHOWN)
    names = [f"el-{number:03d}-{name}" for number, (name, held) in enumerate(SHOWN, 1) if not held]
    note = "opening the spares drawer makes the mechanic look up"
    involves = [f"{PRODUCT}--{each}" for each in ("el-004-spares-drawer", "el-002-mechanic")]
    asked(world, "storyboard", names, "--annotation", "An arrow", "--note", note, *involves)
    return world


def test_the_reference_drawing_the_capability_ships_passes(storyboard: World) -> None:
    assert found(storyboard, REFERENCE, TOLD) == []


@pytest.mark.parametrize(
    ("old", "new", "named"),
    [
        ('data-frame="2"', 'data-frame="3"', "frame 2"),
        ("2. The same van, seen from behind", " ", "frame 2 has no caption"),
        ('<g data-frame="2">', "<g>", "`repair-van`"),
    ],
)
def test_a_storyboards_frames_are_held(storyboard: World, old: str, new: str, named: str) -> None:
    seen = found(storyboard, with_change(old, new, REFERENCE), TOLD)
    assert [message for label, message in seen if label == "frame" and named in message], seen


def test_a_part_that_draws_its_element_itself_in_a_frame_is_found(storyboard: World) -> None:
    mechanic = '<g data-part="mechanic" data-element="el-002-mechanic"><path d="M0 0V9"/></g>'
    page = with_change('<g data-frame="2">', f'<g data-frame="2">{mechanic}', REFERENCE)
    [(label, message)] = found(storyboard, page, TOLD)
    assert label == "part" and "`f2--mechanic`" in message


def test_a_storyboard_with_no_frame_is_none(storyboard: World) -> None:
    page = re.sub(r'data-frame="\d"', "", REFERENCE)
    assert "frame" in [label for label, _ in found(storyboard, page, TOLD)]


# --- the sketcher's folder and its hand-back ------------------------------------------------------


@pytest.mark.parametrize(
    ("hand_back", "named"),
    [
        (None, "no hand-back"),
        ("views: [", "no hand-back"),
        (HAND_BACK.replace("product-development:sketch-hand-back", "a"), "pkit_schema"),
        (HAND_BACK.replace("shows: Two slots", "words: Two slots"), "words"),
        (HAND_BACK.replace("rq-001-booking", "rq-002-street"), "rq-002-street"),
        (HAND_BACK + "not-drawn: It needs the booking rules running\n", "beside a page"),
        (HAND_BACK.replace("  vw-001-el-003-a:\n    shows: Two slots\n", ""), "vw-001-el-003-a"),
        (HAND_BACK + "  vw-001-el-003-b:\n    shows: One slot\n", "vw-001-el-003-b"),
    ],
)
def test_a_hand_back_that_does_not_fit_is_found(
    here: World, hand_back: str | None, named: str
) -> None:
    seen = found(here, hand_back=hand_back)
    assert {label for label, _ in seen} == {"hand-back"}
    assert any(named in message for _, message in seen), seen


def test_a_hand_back_may_say_all_its_schema_holds(here: World) -> None:
    more = """\
    follows: [vw-001-el-002-a]
    changed-from: [vw-001-el-001-a]
    undescribed: [A bell in the corner]
suggested-annotations: [An arrow to the slot chosen]
guessed-names:
  - element: el-003-slot-picker
    name: time-table
"""
    assert found(here, hand_back=HAND_BACK + more) == []


def test_a_view_said_to_be_drawn_from_one_nobody_could_find_is_found(here: World) -> None:
    [(label, said)] = found(here, hand_back=HAND_BACK + "    follows: [vw-001-el-002-b]\n")
    assert label == "hand-back" and "`vw-001-el-002-b`" in said and "nor kept" in said


def refused(here: World, request: str = REQUEST, folder: str = FOLDER) -> str:
    done = checked(here, request, folder)
    assert done.code == 1 and done.out == "", done.out
    return done.err


def test_a_sketcher_that_drew_nothing_is_told_with_its_reason(here: World) -> None:
    said = "It needs the booking rules running, which is a prototype's."
    drawn(here, None, f"request: {REQUEST}\nnot-drawn: {said}\n")
    assert said in refused(here)


def test_a_folder_is_read_only_from_its_place_and_through_no_link(here: World) -> None:
    outside = here.root / "drawn"
    outside.mkdir()
    (outside / "page.html").write_text(PAGE, encoding="utf-8")
    assert SKETCHES in refused(here, folder="drawn")
    assert SKETCHES in refused(here, folder=f"{FOLDER}/../../../../drawn")
    (here.root / SKETCHES / "linked").symlink_to(outside)
    assert SKETCHES in refused(here, folder=f"{SKETCHES}/linked")
    page = here.root / FOLDER / "page.html"
    page.unlink()
    page.symlink_to(outside / "page.html")
    assert "no page" in refused(here)
    refused(here, folder=SKETCHES)
    refused(here, folder=f"{SKETCHES}/none")


def test_a_request_nothing_can_be_saved_for_is_refused(here: World) -> None:
    assert f"{PRODUCT}--rq-009-none" in refused(here, f"{PRODUCT}--rq-009-none")

    words = ("--slug", "later", "--kind", "sketch", "--serves", PRODUCT, "--question", "How?")
    element = ("--elements", f"{PRODUCT}--el-005-breakdown-street")
    ok(here, "sketch_request_new", PRODUCT, *words, *pd.AN_IDEA, *element, DECIDED)
    assert "record-start" in refused(here, f"{PRODUCT}--rq-002-later")

    ok(here, "element_retire", f"{PRODUCT}--el-001-stranded-rider", *WHY, DECIDED)
    assert "el-001-stranded-rider" in refused(here)

    ok(here, "sketch_request_withdraw", REQUEST, *WHY, DECIDED)
    assert "withdrawn" in refused(here)


# --- the page as the save would write it ----------------------------------------------------------


def test_a_page_is_put_together_with_the_policy_first_and_the_words_last(here: World) -> None:
    """A `</body>` or a `<head>` in a script of the page's is none of the page's own."""
    page = with_change(SCRIPT, "const said = '</body></html>', head = '<head>';")
    words = {"el-004": {"purpose": "Holds </script><script>alert(1)</script> the spares"}}

    whole = pd.LIB["sketch_page"].put_together(page, words)

    assert "Content-Security-Policy" in whole and "data-outline-words" in whole
    policy = whole.index("Content-Security-Policy")
    assert whole[: whole.index("<meta")].rstrip().endswith("<head>")
    assert policy < whole.index("<style>") and whole.count("Content-Security-Policy") == 1
    held = whole.index("data-outline-words")
    style = (LIB / "sketches/saving/page.css").read_text(encoding="utf-8")
    script = (LIB / "sketches/saving/page.js").read_text(encoding="utf-8")
    assert whole.index("const said") < held < whole.index(style) < whole.index(script)
    assert whole.rstrip().endswith("</body>\n</html>")
    [kept] = re.findall(r"data-outline-words>(.*?)</script>", whole)
    assert json.loads(kept) == words


def test_the_words_put_in_are_those_the_latest_start_brought(here: World) -> None:
    change = ("--purpose", "Books a mechanic", "--how-it-works", "Shows two slots", *WHY)
    ok(here, "element_change", f"{PRODUCT}--el-002-booking-screen", *change, DECIDED)
    rel = f"{pd.LOCATION}/products/{PRODUCT}/{REQUEST}.yaml"
    words = pd.LIB["sketch_page"].outline_words

    before = words(here.read(rel)["starts"][-1])
    ok(here, "sketch_request_record_start", REQUEST, "--sketcher", "product-sketcher", DECIDED)
    after = words(here.read(rel)["starts"][-1])

    assert before["el-002"] == {"purpose": "Is the booking-screen."}
    assert after["el-002"] == {"purpose": "Books a mechanic", "how-it-works": "Shows two slots"}
    assert after["el-001"] == before["el-001"]


# --- the limits, and the schemas' patterns --------------------------------------------------------


def test_each_limit_gives_way_by_the_allowance_beside_it() -> None:
    text = (LIB / "sketches/checks/limits.yaml").read_text(encoding="utf-8")
    shipped = pd.YAML(typ="safe").load(text)
    limits = pd.LIB["sketch_limits"].read()
    for limit, given in ((limits.lettering, "lettering"), (limits.view_size, "view-size")):
        least, by = shipped[given]["at-least"], shipped[given]["allowance"]
        assert not limit.too_small(least - by)
        assert limit.too_small(least - by - 0.001)
        assert not limit.too_large(least)
    most, by = shipped["view-size"]["at-most"], shipped["view-size"]["allowance"]
    assert not limits.view_size.too_large(most + by)
    assert limits.view_size.too_large(most + by + 0.001)
    assert not limits.tilted(0.99, 1.0) and limits.tilted(0.989, 1.0)


def test_the_pages_patterns_are_the_schemas_own() -> None:
    ids = pd.LIB["ids"]
    text = (pd.CAPABILITY / "schemas/product-shapes.schema.json").read_text(encoding="utf-8")
    defs = json.loads(text)["$defs"]
    for name, constant in (("drawn-element", "DRAWN"), ("view-code", "VIEW")):
        pattern = getattr(ids, constant, constant)
        plain = re.sub(r"\(\?P<\w+>((?:[^()]|\((?:[^()]|\([^()]*\))*\))*)\)", r"\1", pattern)
        assert defs.get(name, {}).get("pattern") == f"^{plain}$(?!\\n)"
