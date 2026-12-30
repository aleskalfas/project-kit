"""A brand's house style's schema, format 1 (visual-communication DEC-096 points 1 to 3 and 5):
its finish one of three words, its wishes each the person's words, perhaps with what they were
said of and the piece they are of, and its way of drawing in words; each of the three optional;
and no key it does not declare, at its top or within a wish. Each case varies the reference
instance in memory and validates it as the capability's schema tests do."""

from __future__ import annotations

import copy
from typing import Any

import pytest

from tests.in_process import load
from tests.visual_communication_project import SCHEMAS

files, reading = load("visual-communication", "files", "reading")


def style(**parts: Any) -> dict[str, Any]:
    """The reference instance with each of `parts` set at its top, or removed where its
    value is `...`."""
    found = copy.deepcopy(reading.read_yaml(SCHEMAS / "house-style.yaml"))
    for key, value in parts.items():
        name = key.replace("_", "-")
        if value is ...:
            del found[name]
        else:
            found[name] = value
    return found


def refused(data: Any) -> list[str]:
    return files.shape_problems(data, "house-style")


@pytest.mark.parametrize(
    ("data", "pointer"),
    [
        pytest.param(style(finish="glossy"), "/finish", id="a-finish-of-no-known-word"),
        pytest.param(style(colour="#112233"), "/", id="a-value-at-the-top"),
        pytest.param(style(wishes="less shine"), "/wishes", id="wishes-as-one-line"),
        pytest.param(style(wishes=["less shine"]), "/wishes/0", id="a-wish-as-one-line"),
        pytest.param(style(wishes=[{"piece": "game-box"}]), "/wishes/0", id="a-wish-with-no-words"),
        pytest.param(style(wishes=[{"words": " "}]), "/wishes/0/words", id="a-wish-of-blank-words"),
        pytest.param(
            style(wishes=[{"words": "less shine", "colour": "blue"}]),
            "/wishes/0",
            id="a-value-in-a-wish",
        ),
        pytest.param(
            style(wishes=[{"words": "less shine", "piece": "Game box"}]),
            "/wishes/0/piece",
            id="a-piece-of-no-pieces-name",
        ),
        pytest.param(style(way_of_drawing=""), "/way-of-drawing", id="an-empty-way-of-drawing"),
        pytest.param(
            style(way_of_drawing={"light": "top left"}),
            "/way-of-drawing",
            id="a-way-of-drawing-in-keys",
        ),
    ],
)
def test_a_house_style_of_another_shape_is_refused_where_it_breaks(
    data: dict[str, Any], pointer: str
) -> None:
    problems = refused(data)
    assert problems != []
    assert {problem.split(": ", 1)[0] for problem in problems} == {pointer}


@pytest.mark.parametrize(
    "data",
    [
        pytest.param(style(finish="flat"), id="flat"),
        pytest.param(style(finish="full"), id="full"),
        pytest.param(style(finish=..., way_of_drawing=...), id="wishes-alone"),
        pytest.param(style(finish=..., wishes=...), id="a-way-of-drawing-alone"),
        pytest.param(style(wishes=..., way_of_drawing=...), id="a-finish-alone"),
        pytest.param(style(wishes=[]), id="no-wish-left"),
        pytest.param(
            style(wishes=[{"words": "this blue, #1a2b9c", "said-of": "the header"}]),
            id="a-value-in-the-persons-words",
        ),
    ],
)
def test_a_house_style_of_its_shape_is_taken(data: dict[str, Any]) -> None:
    assert refused(data) == []
