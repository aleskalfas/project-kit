"""product-development's page of field places as it shows the research model (DEC-020 point 6;
DEC-021 point 5), from an oil lamp: pieces opened one into another, and what each is a piece of;
what acted on a thing and what it acted on, each a way to the other; the choice of a level on a
thing's card, its own lines first and each more general level under them by name, with what nobody
knows; the table with a line at each depth; all of it on a phone, by a finger and by a key, and with
a circle a hand edit made; and a product with neither pieces nor models as it was."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import LEVER, lay, with_a_place
from tests.product_development_lamp import (
    BURNER,
    FLAME,
    KNOB,
    LAMP,
    LAMPS,
    LIST_FILE,
    SETTING,
    SMALL,
    TABLE,
    TALL,
    WICK,
    WICKED,
    levels,
    said,
    table,
    thing,
    with_a_lamp,
)
from tests.product_development_pages import LONG, UNBROKEN, WINDOWS, amiss
from tests.product_development_place_review import reviewed
from tests.product_development_viewer import Viewer
from tests.product_development_world import World, ok, write
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_comparison_page import classed, control
from tests.test_product_development_places_page import (
    at,
    in_the_open,
    leads,
    markup_of,
    page_of,
    parts,
    read,
    those,
)
from tests.test_product_development_sketch_page_sizes import Shown

MADE_OF = "What it was made of"
PIECE_OF = "What it was a piece of"
ACTED_ON_BY = "What acted on it"
SHOWED_EFFECT_OF = "What it showed the effect of"
ONE_MODEL = "One model alone, its own lines first"
ASIDE = {"state": "set-aside", "why": "double", "by": pd.PERSON, "at": "2026-12-13T10:00:00+01:00"}


@pytest.fixture
def bare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A project with no file of the capability's yet."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    return World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))


@pytest.fixture
def here(bare: World) -> World:
    with_a_lamp(bare)
    return bare


def turned_knob() -> dict[str, Any]:
    """The knob, with something said of it at each level."""
    once = said("It was turned by two fingers.", WICKED, **{"holds-for": "Lamps before 1900"})
    return thing(
        3,
        "The knob",
        had_none=[said("The small lamp had no knob.", SMALL)],
        purpose=[said("It set how bright the lamp burned.", LAMPS)],
        how_worked=[once, said("It was turned to the right.", TALL)],
        acted_on=[said("It raised the wick.", TALL, **{"used-things": [WICK]})],
        showed_effect=[said("It clicked.", BURNER)],
    )


def folds(part: Any) -> dict[str, Any]:
    """What each level's fold in `part` holds, by the line that opens it."""
    [every] = part.tags
    return {read(those(each, "summary")[0]): each for each in every.tags}


def of_level(here: World, thing_id: str, name: str) -> Any:
    """The fold of the level named `name` on the card of a thing."""
    every = folds(parts(at(markup_of(here), thing_id))[ONE_MODEL])
    [found] = [each for says, each in every.items() if says.startswith(name)]
    return found


# --- its pieces ---------------------------------------------------------------------------------


def test_pieces_are_opened_one_into_another_each_leading_to_its_card(here: World) -> None:
    made_of = parts(at(markup_of(here), LAMP))[MADE_OF]
    assert in_the_open(made_of) == "Setting the light Made of 2 things The flame"
    assert leads(made_of) == {
        "Setting the light": f"#{SETTING}",
        "The knob": f"#{KNOB}",
        "The wick": f"#{WICK}",
        "The flame": f"#{FLAME}",
    }
    [fold] = those(made_of, "details")
    assert list(leads(fold).values()) == [f"#{KNOB}", f"#{WICK}"]


def test_a_piece_of_several_things_leads_to_each(here: World) -> None:
    lay(here, table(thing(2, "Setting the light", pieces=[KNOB, WICK, FLAME])))
    root = markup_of(here)
    piece_of = parts(at(root, FLAME))[PIECE_OF]
    assert leads(piece_of) == {"The oil lamp": f"#{LAMP}", "Setting the light": f"#{SETTING}"}
    assert PIECE_OF not in parts(at(root, LAMP))


def test_pieces_that_many_things_share_are_opened_once_and_lead_on_after(here: World) -> None:
    # Two things to a layer, each made of both of the next: opened along each way, 4096.
    layers = [(number, number + 1) for number in range(10, 34, 2)]
    shared = [
        thing(number, f"Part {number}", pieces=[f"{TABLE}--ut-{each:03}" for each in beneath])
        for layer, beneath in zip(layers, [*layers[1:], ()], strict=True)
        for number in layer
    ]
    for each in shared[-2:]:
        del each["pieces"]
    lay(here, table(thing(1, "The oil lamp", pieces=[f"{TABLE}--ut-010"]), *shared))
    made_of = parts(at(markup_of(here), LAMP))[MADE_OF]
    assert len(leads(made_of)) == 23
    assert len(those(made_of, "li")) < 2 * 24


def test_a_piece_met_a_second_time_says_that_it_has_pieces(here: World) -> None:
    both = thing(1, "The oil lamp", pieces=[SETTING, KNOB])
    knob = thing(3, "The knob", pieces=[WICK, FLAME])
    lay(here, table(both, thing(2, "Setting the light", pieces=[KNOB, WICK]), knob))
    made_of = parts(at(markup_of(here), LAMP))[MADE_OF]
    assert "The knob , made of 2 things, listed on its own card" in in_the_open(made_of)
    assert read(made_of).count("listed on its own card") == 1


def test_a_piece_set_aside_or_not_held_is_named_so_and_leads_nowhere(here: World) -> None:
    place = table(thing(1, "The oil lamp", pieces=[SETTING, FLAME, f"{TABLE}--ut-009"]))
    place["used-things"][4]["states"].append(ASIDE)
    lay(here, place)
    made_of = parts(at(markup_of(here), LAMP))[MADE_OF]
    assert "The flame, set aside" in in_the_open(made_of)
    assert "which the product does not hold" in in_the_open(made_of)
    assert f"#{FLAME}" not in leads(made_of).values()


def test_a_circle_a_hand_edit_made_ends_and_keeps_every_thing_on_the_page(here: World) -> None:
    lay(here, table(thing(3, "The knob", pieces=[LAMP])))
    root = markup_of(here)
    for each in (LAMP, SETTING, KNOB, WICK, FLAME):
        assert at(root, each).name == "article"
    for each in (LAMP, SETTING, KNOB):
        assert control(root, each).name == "section"


# --- what is contested ----------------------------------------------------------------------------


def test_a_contested_line_never_stands_above_one_that_holds_on_the_card_or_in_show(
    here: World,
) -> None:
    pulled, turned = said("It was pulled.", TALL), said("It was turned.", TALL)
    lay(here, table(thing(3, "The knob", how_worked=[pulled, turned])))
    against = {"verdict": "contradicted", "why": "It did not."}
    reviewed(here, TABLE, {"/used-things/2/how-worked/0": against})
    card = in_the_open(parts(at(markup_of(here), KNOB))["How it was worked or ran"])
    shown = ok(here, "show", KNOB)
    for told in (card, shown):
        assert told.index("It was turned.") < told.index("It was pulled.")


# --- what acted on what ---------------------------------------------------------------------------


def test_what_a_thing_acted_on_and_what_acted_on_it_lead_to_each_other(here: World) -> None:
    reviewed(here, TABLE)
    root = markup_of(here)
    knob = parts(at(root, KNOB))
    assert leads(knob["What it acted on"])["The wick"] == f"#{WICK}"
    assert leads(knob["What showed the effect"])["The flame"] == f"#{FLAME}"
    wick, flame = parts(at(root, WICK)), parts(at(root, FLAME))
    assert leads(wick[ACTED_ON_BY]) == {"The knob": f"#{KNOB}"}
    assert in_the_open(wick[ACTED_ON_BY]) == (
        "The knob Turning it raised the wick, never the flame. Which model: Tall lamp Not reviewed "
        "Whether this very thing is meant: Not judged"
    )
    assert leads(flame[SHOWED_EFFECT_OF]) == {"The knob": f"#{KNOB}"}
    assert ACTED_ON_BY not in flame and SHOWED_EFFECT_OF not in wick


def test_a_thing_set_aside_that_a_statement_names_leads_nowhere(here: World) -> None:
    place = table()
    place["used-things"][3]["states"].append(ASIDE)
    lay(here, place)
    root = markup_of(here)
    acted = parts(at(root, KNOB))["What it acted on"]
    assert "The wick, set aside" in in_the_open(acted)
    ids = {tag.get("id") for tag in root.all() if tag.has("id")}
    ways = {each[1:] for each in leads(root).values() if each.startswith("#")}
    assert ways <= ids


# --- one level alone ------------------------------------------------------------------------------


def test_a_level_tells_its_own_first_and_each_more_general_one_under_it_by_name(
    here: World,
) -> None:
    lay(here, table(turned_knob()))
    told = parts(of_level(here, KNOB, "Tall lamp"))
    assert in_the_open(told["How it was worked or ran"]) == (
        "It was turned to the right. Not reviewed "
        "Known of Lamps with a wick in general Not known whether this one had it "
        "Nobody can tell whether this one is among those it holds for "
        "The tie between them is not judged "
        "It was turned by two fingers. Only for: Lamps before 1900 Not reviewed"
    )
    purpose = in_the_open(told["What it was for"])
    assert purpose.startswith("Known of Oil lamps in general The tie between them is not judged")
    assert "Not known" not in purpose
    assert "Known of Round burner , which was built in" in in_the_open(
        told["What showed the effect"]
    )


def test_each_level_says_how_much_is_its_own_and_counts_the_rest_apart(here: World) -> None:
    lay(here, table(turned_knob()))
    card = parts(at(markup_of(here), KNOB))
    assert list(folds(card[ONE_MODEL])) == [
        "Oil lamps 1 line of its own, 1 seen in one of them",
        "Lamps with a wick 1 line of its own, 1 in general, 3 seen in one of them",
        "Tall lamp 2 lines of its own, 2 in general, 1 from a device built in",
        "Small lamp 1 line of its own",
        "The lamp in the museum nothing of its own, 4 in general",
        "Round burner 1 line of its own",
    ]


def test_a_level_that_had_none_says_so_first_and_hides_nothing(here: World) -> None:
    lay(here, table(turned_knob()))
    told = parts(of_level(here, KNOB, "Small lamp"))
    assert next(iter(told)) == "Where there was none"
    assert "The small lamp had no knob." in in_the_open(told["Where there was none"])
    assert "It was turned by two fingers." in in_the_open(told["How it was worked or ran"])


def test_a_contested_line_is_counted_as_nobodys_own(here: World) -> None:
    lay(here, table(turned_knob()))
    reviewed(here, TABLE, {"/used-things/2/how-worked/1": {"verdict": "contradicted"}})
    card = parts(at(markup_of(here), KNOB))
    [tall] = [each for each in folds(card[ONE_MODEL]) if each.startswith("Tall lamp")]
    assert tall.startswith("Tall lamp 1 line of its own") and tall.endswith("1 contested")


def test_a_level_can_be_chosen_where_no_model_is_compared(here: World) -> None:
    listed = levels()
    for each in listed["models"]:
        each["compared"] = False
    write(here.root, LIST_FILE, listed)
    told = parts(of_level(here, KNOB, "Tall lamp"))
    assert "Turning it raised the wick" in in_the_open(told["What it acted on"])


# --- the table ------------------------------------------------------------------------------------


def test_the_table_has_a_line_at_each_depth_that_says_what_it_is_a_piece_of(here: World) -> None:
    raising = thing(6, "Raising the wick", pieces=[WICK])
    setting = thing(2, "Setting the light", pieces=[KNOB, f"{TABLE}--ut-006"])
    lay(here, table(setting, raising))
    root = markup_of(here)
    [known] = those(root, "table")
    lines = [
        (read(head), classed(head, "places-table-deep")[0].get("style"))
        for line in those(known, "tr")[1:]
        for head in those(line, "th")
    ]
    assert lines[-3:] == [
        ("The oil lamp", "--places-deep:0"),
        ("Setting the light In The oil lamp", "--places-deep:1"),
        ("Raising the wick In Setting the light", "--places-deep:2"),
    ]
    assert leads(control(root, SETTING))["The oil lamp"] == f"#compared-{LAMP}"


# --- on a phone, and where there is nothing of it ---------------------------------------------


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module, since its start is slow."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as browser:
        yield browser


@pytest.mark.parametrize("window", WINDOWS.values(), ids=WINDOWS)
def test_it_works_on_a_phone_however_deep_the_pieces_and_however_long_the_names(
    here: World, shared: Any, window: Any
) -> None:
    deep = [f"{TABLE}--ut-{number:03}" for number in range(6, 13)]
    chain = [
        thing(number, UNBROKEN, pieces=[deep[number - 5]] if number < 12 else [KNOB])
        for number in range(6, 13)
    ]
    knob = turned_knob() | {"name": LONG}
    lay(here, table(thing(1, LONG, pieces=[SETTING, FLAME, deep[0]]), knob, *chain))
    assert amiss(shared, page_of(here), window) == []


#: The first thing that opens among the pieces of the lamp, and the way to the knob inside it.
FOLD = f"[id='{LAMP}'] .places-made-of summary"
TO_THE_KNOB = f"[id='{LAMP}'] .places-made-of details [href='#{KNOB}']"


@pytest.mark.parametrize("by", ["finger", "key"])
def test_a_piece_is_opened_by_a_finger_and_by_a_key_and_leads_on(
    here: World, shared: Any, by: str
) -> None:
    window = WINDOWS["phone"]
    page = shared.open(page_of(here), (window.width, window.height))
    shown = Shown(page, window)

    def press(what: str) -> None:
        to_it = "what => { const it = document.querySelector(what);"
        page.ask(f"{to_it} it.scrollIntoView({{ behavior: 'instant', block: 'center' }}); }}", what)
        if by == "finger":
            shown.press(what)
            return
        page.ask(f"{to_it} it.focus(); }}", what)
        key = {"key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13}
        shown._tell("Input.dispatchKeyEvent", type="keyDown", text="\r", **key)
        shown._tell("Input.dispatchKeyEvent", type="keyUp", **key)
        page.wait(0.3)

    press(FOLD)
    assert page.ask("what => document.querySelector(what).parentElement.open", FOLD)
    press(TO_THE_KNOB)
    assert page.ask("() => location.hash") == f"#{KNOB}"
    assert page.messages == []


def test_a_product_with_no_pieces_and_no_models_has_nothing_of_it(bare: World) -> None:
    with_a_place(bare)
    root = markup_of(bare)
    for what in (MADE_OF, PIECE_OF, ACTED_ON_BY, SHOWED_EFFECT_OF, ONE_MODEL):
        assert what not in parts(at(root, LEVER))


def test_the_page_says_what_its_words_on_levels_mean_with_no_model_compared(here: World) -> None:
    listed = levels()
    for each in listed["models"]:
        each["compared"] = False
    write(here.root, LIST_FILE, listed)
    shown = read(markup_of(here))
    assert "No agent compared with its source that the one model belongs to the other." in shown
    assert "A line may name the things it says so of." in shown


def test_the_page_explains_no_word_on_levels_it_does_not_use(bare: World) -> None:
    with_a_place(bare)
    shown = read(markup_of(bare))
    assert "Whether this very thing is meant" not in shown
    assert "The tie between them" not in shown


# --- what the review says of the things named, and of the level -----------------------------------

ACTED = "/used-things/2/acted-on/0"


@pytest.mark.parametrize(
    ("verdict", "said_so"),
    [
        ("holds", None),
        ("says-more", "Whether this very thing is meant: Contested, no passage it cites means it"),
        ("no-source", "Whether this very thing is meant: No passage of its own says it"),
        (None, "Whether this very thing is meant: Not judged"),
    ],
)
def test_both_ends_say_whether_the_passages_mean_the_thing_named(
    here: World, verdict: str | None, said_so: str | None
) -> None:
    reviews = pd.LIB["field_place_reviews"]
    named = (reviews.NamedJudged(WICK, "The wick", verdict),) if verdict else ()
    reviewed(here, TABLE, {ACTED: {"named": named, "level": "right"}})
    root = markup_of(here)
    for of, part in ((KNOB, "What it acted on"), (WICK, ACTED_ON_BY)):
        told = in_the_open(parts(at(root, of))[part])
        assert ("Whether this very thing is meant" in told) == (said_so is not None)
        assert said_so is None or said_so in told


@pytest.mark.parametrize(
    ("level", "said_so"),
    [
        ("right", None),
        ("too-general", "Said of more than its source speaks of"),
        ("too-narrow", "Said of less than its source speaks of"),
        (None, "Its level not judged"),
    ],
)
def test_a_statement_says_what_is_wrong_with_its_level_or_that_nobody_judged_it(
    here: World, level: str | None, said_so: str | None
) -> None:
    wrong = {"verdict": "says-more"} if level in ("too-general", "too-narrow") else {}
    every = {each: {"level": "right"} for each in (ACTED, "/used-things/2/showed-effect/0")}
    reviewed(here, TABLE, every | {ACTED: {"level": level, **wrong}})
    root = markup_of(here)
    told = in_the_open(parts(at(root, KNOB))["What it acted on"])
    for words in ("Said of more", "Said of less", "Its level"):
        assert (words in told) == (said_so is not None and said_so.startswith(words))
    assert said_so is None or said_so in told
    explained = "Its level not judged No agent compared whether" in read(root)
    assert explained == (said_so is not None)
