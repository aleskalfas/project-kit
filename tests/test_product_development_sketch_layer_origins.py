"""Where the things of a sketch of an idea come from, as its page with layers tells it (DEC-018
point 7): the card with the real thing's words, its level and its bars, what is new and what was
left out; the section with the pieces and the quotes, and none of a passage that addresses an AI;
what a thing acts on and what acts on it; and an origin, words or research that changed since the
drawing. The storyboard is of a café, after an old oil lamp."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_field_place import lay
from tests.product_development_lamp import KNOB, WICK, said
from tests.product_development_layers import named_since, page_of, shown
from tests.product_development_layers import thing as of_the_page
from tests.product_development_origins_drawn import (
    BY_HAND,
    EVIDENCE,
    NEW,
    TO_AN_AI,
    TURNED,
    an_idea_at,
    laid_review,
    place,
)
from tests.product_development_storyboard import BELL, LAMP, PRODUCT, WHEEL
from tests.product_development_world import DECIDED, World, ok, snapshot
from tests.test_product_development_sketch_layers import SKETCH, sections

markup = pd.LIB["markup"]
Extent, Backed = pd.LIB["layer_origins"].Extent, pd.LIB["layer_statements"].Backed
WHY = ("--why", "So it is")


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return an_idea_at(tmp_path / "repo", monkeypatch)


def card(here: World, number: int) -> Any:
    """The card of a thing, as the page's template holds it."""
    [found, *_] = [
        each
        for each in markup.read(page_of(here)).root.all()
        if each.get("data-card") == f"el-{number:03d}"
    ]
    return found


def rests(here: World, number: int) -> Any:
    """What the card of a thing says while the third layer is on."""
    return next(each for each in card(here, number).all() if "sketch-layers-rests" in each.classes)


def test_each_thing_has_the_circle_of_where_it_comes_from(here: World) -> None:
    assert {each.name: each.origin.extent for each in shown(here).things} == {
        "Order wheel": Extent.FULL,
        "Ready lamp": Extent.INVENTED,
        "Table bell": Extent.PARTLY,
        "Guest thumb": Extent.NOT_SAID,
    }
    told = sections(page_of(here))
    assert "Based on something real" in told["el-001"] and "Invented" in told["el-002"]
    assert "Partly based on something real" in told["el-003"]
    assert "Nobody has said yet where it comes from" in told["el-004"]


def test_the_card_says_what_it_takes_from_which_thing_and_level_in_that_things_words(
    here: World,
) -> None:
    words = rests(here, 1).words
    for told in (
        "After a real thing: The knob, of Tall lamp",
        f"What it takes: {TURNED}",
        "What it was for (Tall lamp): It set how bright the lamp burned.",
        "How it was worked or ran (Tall lamp; only for Lamps before 1900)",
        f"The wick: {BY_HAND}",
    ):
        assert told in words
    assert "It was pressed" not in words, "said of a model that is not meant"
    # What is said of its pieces, and every quote, stand in the section alone.
    assert "It held the knob" not in words and "An oil lamp is set by its knob" not in words
    section = sections(page_of(here))["el-001"]
    assert "The brass ring, what it was for (Tall lamp): It held the knob." in section
    assert "An oil lamp is set by its knob" in section and "maker.example" in section
    assert f"New or different: {NEW}" in rests(here, 3).words
    assert "The flame, in general" in rests(here, 3).words


def test_each_of_its_words_has_bars_of_its_own_and_what_its_review_found(here: World) -> None:
    [knob] = of_the_page(shown(here), "Order wheel").origin.after
    found = {each.statement.words: each.statement for each in knob.said}
    backed = {words: (each.backed, each.doubtful) for words, each in found.items()}
    assert backed == {
        "It set how bright the lamp burned.": (Backed.TWO, False),
        "It was turned to the right.": (Backed.ONE, False),
        "It raised the wick.": (Backed.NONE, True),
        "It broke off.": (Backed.ONE, False),
        "It held the knob.": (Backed.ONE, False),
    }
    assert found["It set how bright the lamp burned."].found.startswith("2 websites say so")
    assert found["It broke off."].found.startswith("One website says so")
    contested = found["It raised the wick."]
    assert contested.found.startswith("Contested: says more than its source")
    assert contested.reason == "It tells of another lamp"


def test_a_passage_no_one_reviewed_is_told_as_that_without_a_quote(here: World) -> None:
    changed = place()
    changed["used-things"][4]["purpose"] = [said("It warmed the hand.")]
    lay(here, changed)
    [flame] = of_the_page(shown(here), "Table bell").origin.after
    [words] = flame.said
    assert words.statement.backed is Backed.NOT_CHECKED and words.statement.quotes == ()
    assert words.statement.found.startswith("Not reviewed")


def test_no_passage_that_addresses_an_ai_nor_what_rests_on_one_is_shown(here: World) -> None:
    page = page_of(here)
    assert TO_AN_AI not in page and "robots.example" not in page
    assert "he robot says so" not in page
    assert "Some passages address an AI" in page


def test_a_passage_held_back_counts_as_no_website_of_a_real_things_line(here: World) -> None:
    named_since(here, "lamp-book")
    [knob] = of_the_page(shown(here), "Order wheel").origin.after
    found = {each.statement.words: each.statement for each in knob.said}
    alone = found["It was turned to the right."]
    assert (alone.backed, alone.doubtful, alone.quotes) == (Backed.NONE, True, ())
    assert alone.found.startswith("No website that counts says so") and alone.held_back == 1
    beside = found["It set how bright the lamp burned."]
    assert (beside.backed, beside.doubtful) == (Backed.ONE, False)
    assert beside.found.startswith("One website says so")
    assert beside.held_back == 1 and len(beside.quotes) == 1


def test_no_page_is_built_where_nothing_says_which_passages_address_an_ai(here: World) -> None:
    (here.root / EVIDENCE).write_text("records: [", encoding="utf-8")
    with pytest.raises(pd.LIB["writes"].Refused, match="which holds the passages, cannot be read"):
        page_of(here)


def test_all_that_is_left_out_is_named_though_no_thing_takes_after_its_neighbour(
    here: World,
) -> None:
    ok(here, "left_out_new", PRODUCT, "--left-out", f"{KNOB[:-3]}001", DECIDED)
    told = sections(page_of(here))["left-out"]
    assert f"The wick: {BY_HAND}" in told and "The oil lamp, no reason given" in told
    assert "The oil lamp" not in rests(here, 1).words


# --- what acts on what ----------------------------------------------------------------------------


def test_a_card_names_both_ends_and_leads_to_the_one_that_is_drawn(here: World) -> None:
    def leads(number: int) -> dict[str, str]:
        every = rests(here, number).all()
        return {each.get("data-to"): each.words for each in every if each.has("data-near")}

    assert leads(1) == {"el-002": "Ready lamp (lights)"}
    assert "Till (rings), not drawn here" in rests(here, 1).words
    assert leads(2) == {"el-001": "Order wheel (lights)"}
    assert "What acts on it" in rests(here, 2).words and leads(3) == {}


def test_a_kind_shows_the_acts_and_the_origin_of_its_general_one(here: World) -> None:
    ok(
        here,
        *("element_new_together", PRODUCT, "--element", "small-wheel", "product", ""),
        *("--kind-of", "small-wheel", WHEEL, DECIDED),
    )
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    small = held.element(f"{PRODUCT}--el-006-small-wheel").data
    passages = pd.LIB["layer_passages"].of_product(here.root, pd.LOCATION, PRODUCT)
    origins = pd.LIB["layer_origins"].Origins(here.root, held, PRODUCT, passages, "", None)
    of = origins.of(small)
    assert (of.extent, of.whose) == (Extent.FULL, "Order wheel")
    assert [each.name for each in of.after] == ["The knob"]
    acts = pd.LIB["layer_acts"].of_product(held, PRODUCT, {}, {2})
    assert [(each.name, each.drawn) for each in acts[6].on] == [("Ready lamp", 2), ("Till", None)]
    assert [each.name for each in acts[2].by] == ["Order wheel", "Small wheel"]


# --- since the sketch was drawn -------------------------------------------------------------------


def test_nothing_is_said_to_have_changed_where_nothing_did(here: World) -> None:
    before = snapshot(here.root)
    assert "changed since" not in page_of(here)
    assert snapshot(here.root) == before


@pytest.mark.parametrize(
    ("number", "change"),
    [
        (1, ("element_takes_after_drop", WHEEL, KNOB)),
        (1, ("element_invented_new", PRODUCT, "--invented", WHEEL, "It hums")),
        (2, ("element_invented_drop", LAMP)),
        (3, ("element_invented_change", BELL, "--new", "It hums")),
        (1, ("left_out_change", WICK, "--because", "It smokes")),
        (1, ("left_out_drop", WICK)),
    ],
)
def test_an_origin_that_changed_since_is_told_on_the_card(
    here: World, number: int, change: tuple[str, ...]
) -> None:
    why = () if change[0] == "element_invented_new" else WHY
    ok(here, *change, *why, DECIDED)
    for at in (1, 2, 3, 4):
        assert ("That changed since the sketch was drawn" in rests(here, at).words) == (
            at == number
        )
    assert "comes from changed since the sketch was drawn" in sections(page_of(here))["all"]


def test_a_retired_thing_of_an_idea_says_so_in_place_of_its_circle(here: World) -> None:
    ok(here, "element_retire", WHEEL, *WHY, DECIDED)
    [box] = [
        each
        for each in markup.read(page_of(here)).root.all()
        if each.get("data-box") == "el-001" and each.get("data-in") == "1"
    ]
    assert "Retired. Picks the drink" in box.words
    assert not [each for each in box.all() if "sketch-layers-sign" in each.classes]
    assert "retired from the product since the sketch was drawn" in rests(here, 1).words
    assert "Based on something real" not in sections(page_of(here))["el-001"]


def test_research_that_reads_otherwise_than_the_sketcher_was_given_is_told(here: World) -> None:
    changed = place()
    changed["used-things"][2]["purpose"][0]["words"] = "It set the smoke."
    lay(here, changed)
    assert "What research says of it changed since the sketch was drawn" in rests(here, 1).words
    assert "What research says" not in rests(here, 3).words


def test_research_that_changed_since_the_persons_answer_is_told_as_that(here: World) -> None:
    changed = place()
    changed["used-things"][2]["how-worked"][0]["words"] = "It was turned to the left."
    lay(here, changed)
    told = rests(here, 1).words
    assert "changed since you last said what to take from it" in told
    assert "since the sketch was drawn" not in told


def test_what_it_acts_on_is_a_part_of_its_words_which_changed(here: World) -> None:
    acts = ("--acts-on", BELL, LAMP, "dims")
    ok(here, "element_acts_on_new", PRODUCT, *acts, *WHY, DECIDED)
    assert "Its words changed since the sketch was drawn" in rests(here, 3).words
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    asked = pd.LIB["sketch_looks"].reasons(held, held.find(SKETCH).record.data)
    assert [each.name for each in asked] == ["el-003:words"], "the sketch is asked about as well"


def test_a_thing_named_that_no_passage_means_asks_for_a_look(here: World) -> None:
    judged = pd.LIB["field_place_reviews"].NamedJudged
    named = (judged(WICK, "The wick", "says-more"),)
    laid_review(here, verdict="holds", why="", level="right", named=named)
    [knob] = of_the_page(shown(here), "Order wheel").origin.after
    [raised] = [each.statement for each in knob.said if "raised" in each.statement.words]
    assert raised.doubtful and "no passage it cites means The wick" in raised.found
