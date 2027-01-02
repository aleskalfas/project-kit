"""When a field place says the same twice of a thing an element takes after, each time from a source
of its own (product-development DEC-016 points 2 and 4, DEC-017 point 3): each counts by itself,
whichever stands first in the file. What is held back, or contested, takes no good one with it, and
the contest is told beside that one."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.product_development_brings import (
    ORDER,
    asked,
    asking,
    brought,
    cafe,
    name_of,
    reads,
    refused,
    requested,
    says,
    starts,
)
from tests.product_development_field_place import LEVER, PLACE
from tests.product_development_models import said_of
from tests.product_development_place_review import judgeable, reviewed
from tests.product_development_world import World, ok
from tests.test_product_development_takes_after import WHEEL, errors, in_part, links
from tests.test_product_development_takes_after_looks import listed, why_listed

WHEEL_LEVER = f"{WHEEL}:{LEVER}"
WORDS = "It was turned by hand."
GOOD, OTHER = "gaggia-page", "e61-manual"
ALSO = "another statement that says the same is contested"
AGAINST = {"verdict": "contradicted", "why": "It was pulled."}

either_first = pytest.mark.parametrize("good_first", [True, False], ids=["good", "other"])


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return cafe(tmp_path, monkeypatch)


def twins(here: World, good_first: bool) -> tuple[str, str]:
    """Say how the lever was worked twice in the same words, and return where the good one and the
    other lie."""
    sources = (GOOD, OTHER) if good_first else (OTHER, GOOD)
    in_part(here, "how-worked", *(said_of(WORDS, source) for source in sources))
    first, second = (at for at, each in judgeable(here, PLACE).items() if each.words == WORDS)
    return (first, second) if good_first else (second, first)


def the_line(here: World) -> tuple[str, ...]:
    return ("--brings", WHEEL_LEVER, name_of(says(here), WORDS))


@either_first
def test_a_good_statement_comes_though_one_that_says_the_same_is_held_back(
    here: World, good_first: bool
) -> None:
    twins(here, good_first)
    links(here, WHEEL, LEVER)
    reads(here, "Brewing lever", addressing=[OTHER])

    line = the_line(here)

    assert "1 line held back, since it rests on a passage that addresses an AI" in asked(
        here, *line
    )
    requested(here, *line)
    assert [each["words"] for each in brought(here)[0]["lines"]] == [WORDS]
    done = starts(here)
    assert done.code == 0, done.err


@either_first
def test_a_start_goes_on_though_one_that_says_the_same_is_held_back_since(
    here: World, good_first: bool
) -> None:
    twins(here, good_first)
    links(here, WHEEL, LEVER)
    requested(here, *the_line(here))

    reads(here, "Brewing lever", addressing=[OTHER])

    done = starts(here)
    assert done.code == 0, done.err


def test_nothing_comes_where_all_that_say_the_same_are_held_back(here: World) -> None:
    twins(here, good_first=True)
    links(here, WHEEL, LEVER)
    line = the_line(here)
    requested(here, *line)

    reads(here, "Brewing lever", addressing=[GOOD, OTHER])

    assert "rests on a passage that a reading says addresses an AI" in starts(here).err
    assert WORDS not in refused(here, "sketch_request_new", *asking(slug="once-more"))


@either_first
def test_a_good_statement_stands_and_the_contest_of_one_that_says_the_same_is_told(
    here: World, good_first: bool
) -> None:
    _, other = twins(here, good_first)
    reviewed(here, PLACE, {other: AGAINST})
    links(here, WHEEL, LEVER)

    line = the_line(here)

    assert f'"{WORDS}" (model not said; on one site; {ALSO})' in asked(here, *line)
    requested(here, *line)
    [kept] = brought(here)[0]["lines"]
    assert kept["sure"] == {"state": "sites", "sites": 1}
    assert kept["also-contested"] is True
    assert ALSO in ok(here, "show", ORDER)
    assert errors(here) == []
    assert starts(here).code == 0


@either_first
def test_a_link_needs_a_look_only_once_all_that_say_the_same_are_contested(
    here: World, good_first: bool
) -> None:
    good, other = twins(here, good_first)
    reviewed(here, PLACE)
    links(here, WHEEL, LEVER)
    requested(here, *the_line(here))
    assert "also-contested" not in brought(here)[0]["lines"][0]

    reviewed(here, PLACE, {other: AGAINST})

    assert listed(here) == {}
    assert starts(here).code == 0
    reviewed(here, PLACE, {other: AGAINST, good: AGAINST})
    assert WORDS in why_listed(here, WHEEL_LEVER)


@either_first
def test_a_link_written_while_one_of_two_was_contested_asks_once_the_other_is_too(
    here: World, good_first: bool
) -> None:
    good, other = twins(here, good_first)
    reviewed(here, PLACE, {other: AGAINST})
    links(here, WHEEL, LEVER)
    assert listed(here) == {}

    reviewed(here, PLACE, {other: AGAINST, good: AGAINST})

    assert WORDS in why_listed(here, WHEEL_LEVER)
