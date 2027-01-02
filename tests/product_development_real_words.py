"""The oil lamp of a sketch of how something was, as product-development's tests have it (DEC-020
point 5): its knob, whose place says what it was for, how it was worked, what it acted on and what
went wrong with it; the new product's own dial, strip, light and sitter; and what a request for a
sketch of them asks the person, keeps and is drawn from. A test gives it a browser or none."""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_lamp as lamp
from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_drawings import hand_back, page, part
from tests.product_development_field_place import lay
from tests.product_development_lamp import TALL, said, with_a_lamp
from tests.product_development_review import judge, reviewed
from tests.product_development_viewer import FOLDER, PRODUCT, Viewer
from tests.product_development_world import DECIDED, World, kept, ok, set_up_once
from tests.test_product_development_sketch_check import FOLDER as HANDED
from tests.test_product_development_sketch_check import drawn as handed_in
from tests.test_product_development_sketch_requests import errors

NEW = "sketch_request_new"
TRUE_KNOB, TRUE_WICK = lamp.KNOB, lamp.WICK
KNOB, WICK, LIGHT, HAND = (
    f"{PRODUCT}--el-{number:03d}-{name}"
    for number, name in enumerate(("dial", "glow-strip", "light", "sitter"), 1)
)
REQUEST, AGAIN = f"{PRODUCT}--rq-001-evening", f"{PRODUCT}--rq-002-again"
SKETCH = f"{PRODUCT}--sk-001-evening"
BROUGHT = f"{FOLDER}/{REQUEST}.takes-after.yaml"

#: The dial's own words, which are of the new product.
OWN_WORDS = "Dims the glow by a tap"

RAISED = said("Turning it raised the wick.", TALL, **{"used-things": [TRUE_WICK]})
SET_THE_LIGHT = said("It set how bright the lamp burned.", TALL)
TURNED = said("It was turned between two fingers.", TALL)
STUCK = said("It stuck when soot got in.", TALL)


def a_lamp_to_draw(root: Path, patch: pytest.MonkeyPatch) -> World:
    """A project at `root` with the lamp, what is said of its knob and its wick, and the new
    product's own dial, strip, light and sitter. Nothing in it opens a browser."""
    patch.setattr(pd.LIB["browser"], "KNOWN", ())
    patch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    pd.project(root)
    patch.chdir(root)
    world = World(root, route_pkit(patch, pd.LIB["backbone"], Viewer()))
    with_a_lamp(world)
    with_the_product(world)
    return world


@set_up_once
def with_the_product(here: World) -> None:
    lay(here, place())
    for name, mark, purpose in (
        ("dial", "product", OWN_WORDS),
        ("glow-strip", "product", "Glows behind the glass"),
        ("light", "product", "Fills the room"),
        ("sitter", "scene", "Reads by it"),
    ):
        words = ("--name", name, "--mark", mark, "--purpose", purpose)
        ok(here, "element_new", PRODUCT, *words, DECIDED)


def place(wick: Mapping[str, Any] | None = None, **knob: Any) -> dict[str, Any]:
    """The lamp's place, whose knob has those parts in place of its own, and whose `wick` has those
    given, or what it was for."""
    parts = {
        "purpose": [SET_THE_LIGHT],
        "how_worked": [TURNED],
        "acted_on": [RAISED],
        "went_wrong": [STUCK],
        **knob,
    }
    return lamp.table(
        lamp.thing(3, "The knob", **{k: v for k, v in parts.items() if v is not None}),
        lamp.thing(4, "The wick", **(wick or {"purpose": [said("It drew the oil up.", TALL)]})),
    )


def real(element: str = KNOB, thing: str = TRUE_KNOB, *models: str) -> tuple[str, ...]:
    return ("--real", element, thing, *(models or (TALL,)))


def asking(*more: str, elements: tuple[str, ...] = (KNOB, HAND)) -> tuple[str, ...]:
    """A request of how it was, whose knob is real unless `more` says what is."""
    of = () if "--real" in more else real()
    return (
        *(PRODUCT, "--slug", "evening", "--kind", "sketch", "--serves", PRODUCT),
        *("--question", "How was the light set?", "--elements", *elements),
        *("--shows", "how-it-was", *of, *more),
    )


def question(here: World, *argv: str, command: str = NEW) -> str:
    """What the person is asked before their yes."""
    judge(here, command, *argv)
    asked = here.run(command, *argv)
    assert asked.code == 3, asked.err
    return asked.out


def requested(here: World, *argv: str) -> Any:
    """What the request written keeps of its real things, each by its element's number."""
    reviewed(here, NEW, *argv)
    assert errors(here) == []
    return of_file(here, BROUGHT)


def of_file(here: World, rel: str) -> dict[int, Any]:
    return {each["element"]: each for each in kept(here, rel)["real"]}


def says(brought: Mapping[str, Any], key: str = "lines") -> list[str]:
    return [each["says"] for each in brought.get(key, ())]


def name_of(told: str, words: str) -> str:
    """The name by which the question lists the line of these `words`."""
    [found] = re.findall(rf"{re.escape(words)}[^\n]*?named `([a-z0-9-]+)`", told)
    return found


def taken(here: World, element: str, thing: str, *models: str) -> None:
    """Keep, as the person's yes, that `element` takes after `thing`."""
    of = ("--models", *models) if models else ()
    take = ("--take", "That it is turned")
    ok(here, "element_takes_after_new", element, thing, *take, *of, DECIDED)


def drawn(here: World, request: str = REQUEST, numbers: tuple[int, ...] = (1, 4)) -> None:
    """Draw for `request` the elements of these `numbers`, the dial and the sitter unless others are
    given, and save the sketch."""
    ok(here, "sketch_request_record_start", request, "--sketcher", "product-sketcher", DECIDED)
    views = {number: f"vw-001-el-{number:03d}-a" for number in numbers}
    told = {each: {"shows": "It"} for each in views.values()}
    names = {1: "dial", 2: "glow-strip", 3: "light", 4: "sitter"}
    whole = page(*(part(names[number], view) for number, view in views.items()))
    handed_in(here, whole, hand_back(request, told))
    saved = here.run("sketch_add", request, "--from", str(here.root / HANDED))
    assert saved.code == 0, saved.out + saved.err


def start(here: World, request: str = REQUEST) -> tuple[str, ...]:
    return ("sketch_request_record_start", request, "--sketcher", "product-sketcher", DECIDED)
