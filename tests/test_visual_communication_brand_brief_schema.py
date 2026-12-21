"""A brand's brief's schema, format 1 (visual-communication DEC-086 points 2 and 5): its three
parts of intent required, each the person's words or declined with their words, its lists of
brands possibly empty; its choice optional, and both its words and its label once written; and
no key it does not declare, at its top or within a part. Each case varies the reference
instance in memory and validates it as the capability's schema tests do."""

from __future__ import annotations

import copy
from typing import Any

import pytest

from tests.in_process import load
from tests.visual_communication_project import SCHEMAS

files, reading = load("visual-communication", "files", "reading")


def brief(**parts: Any) -> dict[str, Any]:
    """The reference instance with each of `parts` set at its top, or removed where its
    value is `...`."""
    found = copy.deepcopy(reading.read_yaml(SCHEMAS / "brand-brief.yaml"))
    for key, value in parts.items():
        if value is ...:
            del found[key]
        else:
            found[key] = value
    return found


def refused(data: Any) -> list[str]:
    return files.shape_problems(data, "brand-brief")


@pytest.mark.parametrize(
    ("data", "pointer"),
    [
        pytest.param(brief(feel=...), "/", id="no-feel"),
        pytest.param(brief(fele="playful but tidy"), "/", id="an-unknown-top-key"),
        pytest.param(brief(feel=""), "/feel", id="an-empty-feel"),
        pytest.param(
            brief(references={"admired": [{"name": "Ticket to Ride"}]}),
            "/references",
            id="references-without-disliked",
        ),
        pytest.param(
            brief(
                references={
                    "admired": [{"name": "Ticket to Ride", "liked": "the box art"}],
                    "disliked": [],
                }
            ),
            "/references",
            id="an-unknown-key-in-a-reference",
        ),
        pytest.param(
            brief(choice={"words": "the second one"}), "/choice", id="a-choice-unlabelled"
        ),
    ],
)
def test_a_brand_brief_of_another_shape_is_refused_where_it_breaks(
    data: dict[str, Any], pointer: str
) -> None:
    problems = refused(data)
    assert problems != []
    assert {problem.split(": ", 1)[0] for problem in problems} == {pointer}


@pytest.mark.parametrize(
    "data",
    [
        pytest.param(brief(choice=...), id="no-choice"),
        pytest.param(
            brief(
                audience={"declined": "you decide"},
                feel={"declined": "no idea yet"},
                references={"declined": "none come to mind"},
            ),
            id="every-part-declined",
        ),
        pytest.param(brief(references={"admired": [], "disliked": []}), id="no-brand-named"),
    ],
)
def test_a_brand_brief_of_its_shape_is_taken(data: dict[str, Any]) -> None:
    assert refused(data) == []
