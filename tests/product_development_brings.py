"""A sketch request of an element that takes after a real thing, as product-development's tests have
one (DEC-016 point 2): the café with its models, its places and a hall, an order wheel and a repair
note, and a request for either; what the command that writes it says the field holds, by the names
that pick it; and a reading of the thing, by a stand-in for the agent that reads."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_review import PASSAGES_FILE, code_of
from tests.product_development_viewer import FINISHED, FOLDER, PRODUCT, Handed, Viewer
from tests.product_development_world import DECIDED, World, kept, ok, snapshot
from tests.test_product_development_takes_after import NOTE, WHEEL, with_two_elements

ORDER = f"{PRODUCT}--rq-001-order"
AGAIN = f"{PRODUCT}--rq-002-again"
SKETCH = f"{PRODUCT}--sk-001-order"
LINKS_FILE = f"{FOLDER}/{PRODUCT}--takes-after.yaml"

#: What a statement is named by: its part, and six characters of a digest.
NAMED = re.compile(r"^    ((?:[a-z]+-)+[0-9a-f]{6})  (.*)$", re.MULTILINE)


def cafe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The café, where a page is read from its text alone."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    monkeypatch.setattr(pd.LIB["browser"], "KNOWN", ())
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    world = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_two_elements(world)
    return world


def asking(*more: str, elements: Sequence[str] = (WHEEL,), slug: str = "order") -> tuple[str, ...]:
    """What `sketch request new` is given for an idea that draws `elements`."""
    words = ("--slug", slug, "--kind", "sketch", "--serves", PRODUCT, "--question", "How?")
    return (PRODUCT, *words, *pd.AN_IDEA, "--elements", *elements, *more)


def asked(here: World, *more: str, elements: Sequence[str] = (WHEEL,)) -> str:
    """The question the command asks before it writes the request, which writes nothing."""
    before = snapshot(here.root)
    done = here.run("sketch_request_new", *asking(*more, elements=elements))
    assert done.code == 3, done.err
    assert snapshot(here.root) == before
    return done.out


def requested(here: World, *more: str, elements: Sequence[str] = (WHEEL,)) -> str:
    return ok(here, "sketch_request_new", *asking(*more, elements=elements), DECIDED)


def refused(here: World, command: str, *argv: str) -> str:
    """Why a command that must write nothing refuses."""
    before = snapshot(here.root)
    done = here.run(command, *argv)
    assert done.code == 1, (done.out, done.err)
    assert snapshot(here.root) == before
    return done.err


def says(here: World, *more: str, elements: Sequence[str] = (WHEEL,)) -> dict[str, str]:
    """What the field says of the links nobody spoke of yet, as the refusal lists it: each statement
    by its name."""
    return dict(
        NAMED.findall(refused(here, "sketch_request_new", *asking(*more, elements=elements)))
    )


def name_of(said: dict[str, str], words: str) -> str:
    """The name of the one statement of `said` that holds `words`."""
    [name] = [name for name, statement in said.items() if words in statement]
    return name


def brought_file(request: str = ORDER) -> str:
    return f"{FOLDER}/{request}.takes-after.yaml"


def brought(here: World, request: str = ORDER) -> list[dict[str, Any]]:
    """What the request brings for each link, as the file it names holds it."""
    named = kept(here, f"{FOLDER}/{request}.yaml")["takes-after"]
    assert named == f"{request}.takes-after.yaml"
    return kept(here, brought_file(request))["takes-after"]


def starts(here: World, request: str = ORDER) -> pd.Run:
    return here.run(
        "sketch_request_record_start", request, "--sketcher", "product-sketcher", DECIDED
    )


def reads(
    here: World,
    thing: str,
    *answers: tuple[str, str, str],
    addressing: Sequence[str] = (),
    kind: str = "worked",
) -> None:
    """Have all that research quoted read for `thing`, by a run that gives `answers`, each the
    question's name, the passage and what it says, and names each passage of `addressing` as one
    that addresses an AI."""

    def answer(handed: Handed) -> dict[str, Any]:
        text = handed.files[PASSAGES_FILE].decode("utf-8")
        passages = dict(re.findall(r"^passage (\S+)\n    (.*)$", text, re.MULTILINE))
        given = [
            {
                **{"thing": 1, "question": question, "says": words, "passage": passage},
                "quote": " ".join(passages[passage].split()[:4]),
            }
            for question, passage, words in answers
        ]
        output = {"code": code_of(handed), "answers": given, "addressing": list(addressing)}
        return {**FINISHED, "output": json.dumps(output)}

    route = here.pkit
    assert isinstance(route, Viewer)
    before, route.answer = route.answer, answer
    try:
        given = ("--thing", thing, "is worked by hand", kind)
        # A yes answers the question before it, so the sum is asked for first.
        here.run("research_read_passages", PRODUCT, *given)
        ok(here, "research_read_passages", PRODUCT, *given, DECIDED)
    finally:
        route.answer = before


__all__ = ("NOTE", "WHEEL")
