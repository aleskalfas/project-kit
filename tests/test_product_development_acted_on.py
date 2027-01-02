"""What acted on what among product-development's used things (DEC-020 point 2): a statement names
the things it says so of, the other end is worked out and told, and it is gone with its statement;
named in a draft, held to the check, and judged again once a thing is named."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import LEVER, lay
from tests.product_development_lamp import (
    FLAME,
    KNOB,
    SMALL,
    TABLE,
    TABLE_FILE,
    TALL,
    WICK,
    knob,
    said,
    table,
    thing,
    with_a_lamp,
)
from tests.product_development_place_review import judgeable, reviewed
from tests.product_development_viewer import PRODUCT, Viewer
from tests.product_development_world import World, ok
from tests.test_product_development_field_places import errors
from tests.test_product_development_place_models import drafted

ACTED = "/used-things/2/acted-on/0"


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    here = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_a_lamp(here)
    return here


def acts(here: World) -> Any:
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    places = pd.LIB["field_places"].of_product(here.root, held, PRODUCT)
    sureness = pd.LIB["field_place_sureness"].of_product(here.root, held, PRODUCT)
    return pd.LIB["acts"].of(places, sureness)


def shown(here: World, thing_id: str) -> list[str]:
    return [line.strip() for line in ok(here, "show", thing_id).splitlines()]


def test_what_acted_on_a_thing_is_worked_out_from_the_statement_that_names_it(here: World) -> None:
    [by_knob] = acts(here).on(WICK)
    assert (by_knob.by.id, by_knob.part, by_knob.statement.of.names) == (
        KNOB,
        "acted-on",
        ("Tall lamp",),
    )
    assert [(each.on.id, each.part) for each in acts(here).of(KNOB)] == [
        (WICK, "acted-on"),
        (FLAME, "showed-effect"),
    ]


def test_show_tells_both_ends_with_the_statement_and_that_nobody_judged_the_thing_named(
    here: World,
) -> None:
    told = shown(here, WICK)
    at = told.index(f"acted on by: {KNOB} The knob")
    assert told[at + 1 : at + 3] == [
        "- Turning it raised the wick, never the flame.  (of: Tall lamp)  (not reviewed)",
        f"says so of: {WICK} The wick  (that one meant: not judged)",
    ]
    assert f"showed the effect of: {KNOB} The knob" in shown(here, FLAME)
    assert f"says so of: {WICK} The wick  (that one meant: not judged)" in shown(here, KNOB)


def test_nothing_acts_on_anything_without_a_statement_that_names_it(here: World) -> None:
    lay(here, knob(acted_on=[said("It raised the wick.", TALL)]))
    assert acts(here).every == ()
    assert not [line for line in shown(here, WICK) if line.startswith("acted on by")]


def test_what_acted_goes_with_the_thing_that_says_so(here: World) -> None:
    place = table()
    aside = {"state": "set-aside", "why": "Double.", "by": pd.PERSON, "at": "2027-01-01T10:00:00Z"}
    place["used-things"][2]["states"].append(aside)
    lay(here, place)
    assert acts(here).every == ()


def test_it_is_as_sure_as_its_statement_and_keeps_its_limit(here: World) -> None:
    named = said(
        "It raised the wick.", TALL, **{"holds-for": "Lamps before 1905", "used-things": [WICK]}
    )
    lay(here, knob(acted_on=[named]))
    reviewed(here, TABLE, {ACTED: {"verdict": "contradicted", "why": "It lowered it."}})
    [act] = acts(here).on(WICK)
    assert (act.sure.state, act.statement.holds_for, act.judged) == (
        "contested",
        "Lamps before 1905",
        "not-judged",
    )
    assert any("(holds for: Lamps before 1905)" in line for line in shown(here, WICK))


# --- what may be named ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("named", "label"),
    [(f"{TABLE}--ut-008", "refers"), (WICK.replace(PRODUCT, "tea-house", 1), "product")],
)
def test_a_thing_named_that_the_product_lacks_is_an_error(
    here: World, named: str, label: str
) -> None:
    lay(here, knob(acted_on=[said("It raised it.", TALL, **{"used-things": [named]})]))
    assert errors(here) == [(label, f"{TABLE_FILE}#{ACTED}/used-things/0")]


def test_a_statement_may_name_a_thing_at_another_place(here: World) -> None:
    lay(here, knob(acted_on=[said("It raised it.", TALL, **{"used-things": [LEVER]})]))
    assert errors(here) == []


@pytest.mark.parametrize("part", ["purpose", "how_worked", "went_wrong"])
def test_no_other_part_names_used_things(here: World, part: str) -> None:
    lay(here, knob(**{part: [said("It raised it.", TALL, **{"used-things": [WICK]})]}))
    assert ("data", TABLE_FILE) in [(label, at.partition("#")[0]) for label, at in errors(here)]


def test_a_draft_names_a_thing_by_its_name_even_one_written_after_it(here: World) -> None:
    acted = {
        "words": "It raised the wick.",
        "sources": ["lamp-book"],
        "used-things": ["Its wick", LEVER],
    }
    draft = {
        "name": "The hall",
        "used-things": [{"name": "Its knob", "acted-on": [acted]}, {"name": "Its wick"}],
    }
    done = drafted(here, draft, PRODUCT, "--slug", "hall")
    assert done.code == 0, done.err
    hall = f"{PRODUCT}--fp-003-hall"
    assert f"says so of: {hall}--ut-002 Its wick" in done.out
    assert f"says so of: {LEVER} Brewing lever" in done.out


def test_a_draft_that_names_a_thing_nobody_holds_is_refused(here: World) -> None:
    acted = {"words": "It raised it.", "sources": ["lamp-book"], "used-things": ["The coat"]}
    draft = {"name": "The hall", "used-things": [{"name": "Its knob", "acted-on": [acted]}]}
    done = drafted(here, draft, PRODUCT, "--slug", "hall")
    assert done.code == 1
    assert (
        "what it acted on, of `Its knob`, statement 1, names the used thing `The coat`" in done.err
    )


def test_setting_a_named_thing_aside_says_what_still_names_it(here: World) -> None:
    done = here.run("place_set_aside", "--unreviewed", WICK, "--why", "Double.")
    assert f"The knob (`{KNOB}`) still names it under what it acted on" in done.out


# --- its review ----------------------------------------------------------------------------------


def test_a_statement_is_judged_again_once_it_names_another_thing(here: World) -> None:
    raised = "It raised the wick."
    lay(here, knob(acted_on=[said(raised, TALL)]))
    without = judgeable(here, TABLE)[ACTED].key
    lay(here, knob(acted_on=[said(raised, TALL, **{"used-things": [WICK]})]))
    one = judgeable(here, TABLE)[ACTED].key
    lay(here, knob(acted_on=[said(raised, TALL, **{"used-things": [WICK, FLAME]})]))
    both = judgeable(here, TABLE)[ACTED].key
    lay(here, knob(acted_on=[said(raised, TALL, **{"used-things": [FLAME, WICK]})]))
    assert judgeable(here, TABLE)[ACTED].key == both, "their order tells nothing"
    assert len({without.sha256, one.sha256, both.sha256}) == 3


def test_what_was_kept_against_its_review_is_of_it_only_while_it_names_the_same(
    here: World,
) -> None:
    words = said("It raised the wick.", SMALL, **{"used-things": [WICK]})
    kept = {
        "part": "acted-on",
        **words,
        "why": "I saw it.",
        "by": pd.PERSON,
        "at": "2027-01-01T10:00:00Z",
    }
    lay(here, table(thing(3, "The knob", acted_on=[words], **{"kept-against": [kept]})))
    assert errors(here) == []
    assert any("because I saw it." in line for line in shown(here, KNOB))
    other = {**words, "used-things": [FLAME]}
    lay(here, table(thing(3, "The knob", acted_on=[other], **{"kept-against": [kept]})))
    assert not any("because I saw it." in line for line in shown(here, KNOB))
