"""Sketches as the tests of product-development's kept views have them drawn: a product whose panel
contains a dial that contains a knob, beside a rider, and pages of a few plain views, each drawn for
a request and saved by the commands (DEC-008). A page is saved unopened, as where no browser is
found."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from tests import product_development_world as pd
from tests.product_development_world import DECIDED, World, kept, ok, set_up_once
from tests.test_product_development_sketch_check import (
    FOLDER,
    PRODUCT,
    WHY,
    drawn,
    view,
    with_elements,
)

HOME = f"{pd.LOCATION}/products/{PRODUCT}"
ELEMENTS = (("panel", 0), ("dial", 1), ("knob", 2), ("rider", 0))
PANEL, DIAL, KNOB, RIDER = (
    f"{PRODUCT}--el-{number:03d}-{name}" for number, (name, _) in enumerate(ELEMENTS, 1)
)

#: The first sketch, of the panel, in which the dial and the knob stand.
FIRST = f"{PRODUCT}--sk-001-panel"
PANEL_A, DIAL_A, KNOB_A = "vw-001-el-001-a", "vw-001-el-002-a", "vw-001-el-003-a"

Words = Mapping[str, Mapping[str, Any]]


def part(name: str, code: str, *inside: str, beside: str = "", line: str = "M0 9H40") -> str:
    """A part that shows the element `name` by the view `code`, which holds the parts `inside`; the
    marks `beside` stand in the part, outside the view."""
    number = re.findall(r"el-\d+", code)[0]
    drawing = view(code, f'<path class="{code}-line" d="{line}"/>{"".join(inside)}')
    return f'<g data-part="{name}" data-element="{number}-{name}">{beside}{drawing}</g>'


def plain(name: str, number: int, *inside: str) -> str:
    """A part that shows the element `name` with no view of its own, holding the parts `inside`, or
    a line where there are none."""
    held = "".join(inside) or '<path d="M0 9H20"/>'
    return f'<g data-part="{name}" data-element="el-{number:03d}-{name}">{held}</g>'


def page(*parts: str) -> str:
    return (
        "<!DOCTYPE html>\n<html>\n<head><title>A sketch</title></head>\n<body>\n"
        f'<svg data-drawing viewBox="0 0 1600 900">{"".join(parts)}</svg>\n</body>\n</html>\n'
    )


def hand_back(request: str, views: Words) -> str:
    """The hand-back for `request`, which tells of `views`, each code with its words."""
    told = "".join(
        f"  {code}:\n" + "".join(f"    {key}: {value}\n" for key, value in words.items())
        for code, words in views.items()
    )
    return (
        "pkit_schema: product-development:sketch-hand-back\nschema_version: 1\n"
        f"request: {request}\n" + (f"views:\n{told}" if told else "")
    )


#: The panel as the first sketch draws it, with the dial in it and the knob in that.
WHOLE_PANEL = part("panel", PANEL_A, part("dial", DIAL_A, part("knob", KNOB_A)))
TOLD = {
    PANEL_A: {"shows": "From the front", "undescribed": "[A small lamp]"},
    DIAL_A: {"shows": "At rest"},
    KNOB_A: {"shows": "Large"},
}


@set_up_once
def asks(here: World, slug: str, elements: Sequence[str], *more: str) -> str:
    """Ask for a new sketch of `elements` and record a sketcher's start on it; the request's id."""
    words = ("--slug", slug, "--kind", "sketch", "--serves", PRODUCT, "--question", "How?")
    done = ok(
        here,
        "sketch_request_new",
        PRODUCT,
        *words,
        *pd.AN_IDEA,
        "--elements",
        *elements,
        *more,
        DECIDED,
    )
    request = str(re.findall(rf"{PRODUCT}--rq-\d+-{slug}", done)[0])
    starts(here, request)
    return request


@set_up_once
def asks_again(here: World, sketch: str, version: int, *more: str) -> str:
    """Ask for `sketch` to be drawn again and record a sketcher's start on it; the request's id."""
    words = ("--version", str(version), "--slug", "again", "--asks", "Draw it again")
    done = ok(here, "sketch_request_redraw", sketch, *words, *more, DECIDED)
    request = str(re.findall(rf"{PRODUCT}--rq-\d+-again", done)[0])
    starts(here, request)
    return request


@set_up_once
def starts(here: World, request: str) -> None:
    ok(here, "sketch_request_record_start", request, "--sketcher", "product-sketcher", DECIDED)


@set_up_once
def saves(here: World, request: str, drawing: str, views: Words) -> None:
    """Save the page `drawing`, drawn for `request`, whose hand-back tells of `views`."""
    drawn(here, drawing, hand_back(request, views))
    done = here.run("sketch_add", request, "--from", str(here.root / FOLDER))
    assert done.code == 0, done.out + done.err


def found(here: World, request: str, drawing: str, views: Words) -> list[Any]:
    """What the check finds in the page `drawing`, drawn for `request`, by its label and words."""
    drawn(here, drawing, hand_back(request, views))
    done = here.run("sketch_check", request, "--from", str(here.root / FOLDER))
    pairs = re.findall(r"^  error +\S+  \[([\w-]+)\]\n    (.*)$", done.out, re.MULTILINE)
    assert done.code == (1 if pairs else 0), done.out + done.err
    return pairs


@set_up_once
def with_a_panel_drawn(here: World) -> None:
    """The product, and its first sketch, which nothing is kept of."""
    with_elements(here, ELEMENTS)
    saves(here, asks(here, "panel", [PANEL]), page(WHOLE_PANEL), TOLD)


@set_up_once
def keeps(here: World, sketch: str, *views: Sequence[str]) -> None:
    """Keep each of `views` from `sketch`, its code, its short name and, where given, its words."""
    given = [word for each in views for word in ("--view", *each)]
    ok(here, "view_keep", sketch, *given, DECIDED)


ALL = ((PANEL_A, "front"), (DIAL_A, "at-rest"), (KNOB_A, "large"))
PANEL_KEPT, DIAL_KEPT, KNOB_KEPT = (
    f"{element}--vw-001-a-{name}"
    for element, (_, name) in zip((PANEL, DIAL, KNOB), ALL, strict=True)
)


#: The second sketch, of three dials, each drawn following the one before it, and the last kept.
SECOND = f"{PRODUCT}--sk-002-second"
FIRST_DIAL, SECOND_DIAL, LAST_DIAL = (f"vw-002-el-002-{letter}" for letter in "abc")
LAST_DIAL_KEPT = f"{DIAL}--vw-002-c-last"


@set_up_once
def with_a_line_of_dials(here: World) -> None:
    """The first sketch's dial kept, and a second sketch of three dials: one that followed it, one
    that followed that, and one that followed this, which alone is kept."""
    keeps(here, FIRST, *ALL[1:])
    dials = zip((FIRST_DIAL, SECOND_DIAL, LAST_DIAL), ("dial", "dial-2", "dial-3"), strict=True)
    drawing = "".join(part("dial", code).replace('"dial"', f'"{name}"') for code, name in dials)
    told = {
        FIRST_DIAL: {"shows": "Small", "follows": f"[{DIAL_A}]"},
        SECOND_DIAL: {"shows": "Smaller", "follows": f"[{FIRST_DIAL}]"},
        LAST_DIAL: {"shows": "Smallest", "follows": f"[{SECOND_DIAL}]"},
    }
    saves(here, asks(here, "second", [DIAL]), page(drawing), told)
    keeps(here, SECOND, (LAST_DIAL, "last"))


def file_of(record: str) -> str:
    """The file of a kept view or of another record of the product, or a sketch's in its folder."""
    folder = f"{record}/" if "--sk-" in record else ""
    return f"{HOME}/{folder}{record}.yaml"


def data_of(here: World, record: str) -> Any:
    return kept(here, file_of(record))


def retires(here: World, view_id: str, *why: str) -> str:
    return ok(here, "view_retire", view_id, *(why or WHY), DECIDED)


def takes_up(here: World, view_id: str) -> str:
    return ok(here, "view_take_up", view_id, *WHY, DECIDED)


def rewords(here: World, element: str, purpose: str = "Is for something else") -> str:
    return ok(here, "element_change", element, "--purpose", purpose, *WHY, DECIDED)


def looks(here: World) -> dict[str, list[str]]:
    """The names of the reasons each drawing needs a look for, in the order `status` lists them."""
    listed = ok(here, "status").partition("needs a look:")[2]
    named = [line.split("  ")[0] for line in re.findall(r"^      (\S.*)$", listed, re.MULTILINE)]
    return {
        each: re.findall(r"needs a look: `([^`]+)`", ok(here, "show", each))
        for each in named
        if "--sk-" in each or "--vw-" in each
    }


def page_text(here: World, view_id: str) -> str:
    return (Path(here.root) / f"{HOME}/{view_id}.html").read_text(encoding="utf-8")
