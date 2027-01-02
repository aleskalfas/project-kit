"""How a sketch of how something was takes its words from the research model, and one of an idea
from the product model (product-development DEC-020 points 5 and 6; DEC-021 points 2, 4 and 5):
which lines come by themselves, which the person adds and drops, what a more general level may say
and how that is told, what is refused and why, and what is told once the research model changed. The
real thing is an oil lamp whose knob raises its wick, and the element that shows the knob has words
of its own that no sketch of how it was may use."""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_lamp as lamp
from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_brings import reads
from tests.product_development_drawings import hand_back, page, part
from tests.product_development_field_place import lay
from tests.product_development_lamp import SMALL, TALL, WICKED, said, with_a_lamp
from tests.product_development_layers import Backed, Signal, page_of, shown, thing
from tests.product_development_place_review import judgeable
from tests.product_development_place_review import reviewed as reviewed_place
from tests.product_development_review import claims, judge, place_of, reviewed
from tests.product_development_viewer import FOLDER, PRODUCT, Viewer
from tests.product_development_world import DECIDED, World, kept, ok, set_up_once, write
from tests.test_product_development_sketch_check import FOLDER as HANDED
from tests.test_product_development_sketch_check import WHY
from tests.test_product_development_sketch_check import drawn as handed_in
from tests.test_product_development_sketch_requests import errors, refused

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


@pytest.fixture(autouse=True)
def no_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page is read from its text alone, as where no browser is found."""
    monkeypatch.setattr(pd.LIB["browser"], "KNOWN", ())


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The lamp, with what its knob was for, how it was worked, what it acted on and what went wrong
    with it, and the new product's own dial, strip, light and sitter."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    world = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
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


def drawn(here: World, request: str = REQUEST) -> None:
    """Draw the dial and the sitter for `request`, and save the sketch."""
    ok(here, "sketch_request_record_start", request, "--sketcher", "product-sketcher", DECIDED)
    dial, sitter = "vw-001-el-001-a", "vw-001-el-004-a"
    told = {each: {"shows": "It"} for each in (dial, sitter)}
    whole = page(part("dial", dial), part("sitter", sitter))
    handed_in(here, whole, hand_back(request, told))
    saved = here.run("sketch_add", request, "--from", str(here.root / HANDED))
    assert saved.code == 0, saved.out + saved.err


def start(here: World, request: str = REQUEST) -> tuple[str, ...]:
    return ("sketch_request_record_start", request, "--sketcher", "product-sketcher", DECIDED)


# --- what a real element shows --------------------------------------------------------------------


def test_an_element_given_alone_shows_the_one_thing_it_takes_after(here: World) -> None:
    taken(here, KNOB, TRUE_KNOB, TALL)
    told = question(here, *asking("--real", KNOB))
    assert f"`{KNOB}` real: The knob (`{TRUE_KNOB}`), of Tall lamp" in told
    assert says(requested(here, *asking("--real", KNOB))[1]) == [
        SET_THE_LIGHT["words"],
        TURNED["words"],
    ]


def test_an_element_given_alone_that_takes_after_none_or_several_is_refused(here: World) -> None:
    argv = (*asking("--real", KNOB), "--judge")
    assert "takes after nothing" in refused(here, NEW, *argv)
    taken(here, KNOB, TRUE_KNOB, TALL)
    taken(here, KNOB, TRUE_WICK, TALL)
    said_of_both = refused(here, NEW, *argv)
    assert TRUE_KNOB in said_of_both and TRUE_WICK in said_of_both


def test_a_thing_research_says_too_little_of_is_refused_with_what_is_missing(here: World) -> None:
    lay(here, place(purpose=None, how_worked=None))
    before = len(here.pkit.handed)

    told = refused(here, NEW, *asking(), "--judge")

    assert "says too little of The knob" in told and "`pkit product place draft`" in told
    assert "what it was for, not written yet" in told
    assert len(here.pkit.handed) == before, "refused before a run is paid for"
    # What went wrong with it is enough, once the person names it.
    stuck = name_of(told.replace("\n", " "), STUCK["words"]) if "named" in told else None
    stuck = stuck or re.findall(r"(went-wrong-[0-9a-f]+)", told)[0]
    named = requested(here, *asking("--real-also", KNOB, stuck))
    assert says(named[1]) == [STUCK["words"]]


# --- what a request brings ------------------------------------------------------------------------


def test_the_research_models_words_come_and_the_elements_own_do_not(here: World) -> None:
    told = question(here, *asking())
    handed = here.pkit.handed[-1]
    judged = {place_of(handed, number): words for number, words in claims(handed).items()}
    assert judged["what el-001 is for"] == SET_THE_LIGHT["words"]
    assert judged["how el-001 works"] == TURNED["words"]
    assert SET_THE_LIGHT["words"] in told and OWN_WORDS not in told
    assert f'not given, and may be, by `--real-also`: what went wrong, "{STUCK["words"]}"' in told
    requested(here, *asking())
    shown = ok(here, "show", REQUEST)
    assert SET_THE_LIGHT["words"] in shown and OWN_WORDS not in shown


def test_what_acted_on_what_comes_only_where_both_are_drawn(here: World) -> None:
    assert RAISED["words"] not in says(requested(here, *asking())[1])
    both = asking(*real(), *real(WICK, TRUE_WICK), elements=(KNOB, WICK))
    reviewed(here, NEW, *both)
    brought = of_file(here, f"{FOLDER}/{PRODUCT}--rq-002-evening.takes-after.yaml")
    assert RAISED["words"] in says(brought[1])


def test_the_person_adds_a_line_and_drops_one_which_is_kept_and_told(here: World) -> None:
    told = question(here, *asking())
    stuck, turned = name_of(told, STUCK["words"]), name_of(told, TURNED["words"])
    given = asking("--real-also", KNOB, stuck, "--real-without", KNOB, turned)

    assert f'dropped by you, and kept as that: how it was worked or ran, "{TURNED["words"]}"' in (
        question(here, *given)
    )
    of = requested(here, *given)[1]

    assert says(of) == [SET_THE_LIGHT["words"], STUCK["words"]]
    assert says(of, "dropped") == [TURNED["words"]]
    assert f'dropped by the person: how it was worked or ran, "{TURNED["words"]}"' in (
        ok(here, "show", REQUEST)
    )
    ok(here, *start(here))
    [started] = kept(here, f"{FOLDER}/{REQUEST}.yaml")["starts"]
    assert TURNED["words"] not in str(started), "no sketcher is given what was dropped"


@pytest.mark.parametrize(
    ("given", "why"),
    [
        (("--real-also", KNOB, "went-wrong-000000"), "no line the research model offers"),
        (("--real-also", HAND, "went-wrong-000000"), "does not show as a real thing"),
        (("--real-also", KNOB), "and no line"),
        (("--real-also", KNOB, "x", "--real-without", KNOB, "x"), "do one"),
    ],
    ids=["no-such-line", "not-real", "no-line", "both"],
)
def test_a_line_that_cannot_be_meant_is_refused(
    here: World, given: tuple[str, ...], why: str
) -> None:
    assert why in refused(here, NEW, *asking(*given), "--judge")


def test_with_every_line_dropped_nothing_is_left_to_draw_from(here: World) -> None:
    told = question(here, *asking())
    every = [name_of(told, each["words"]) for each in (SET_THE_LIGHT, TURNED)]
    said_so = refused(here, NEW, *asking("--real-without", KNOB, *every), "--judge")
    assert "is dropped" in said_so


# --- levels, limits, and none ---------------------------------------------------------------------


def test_a_general_line_names_its_level_and_only_what_it_was_for_comes_by_itself(
    here: World,
) -> None:
    lay(
        here,
        place(
            purpose=[said("It set the light.", WICKED)],
            went_wrong=[said("It broke. It bent.", WICKED)],
        ),
    )
    broke = "Lamps with a wick in general: It broke. Lamps with a wick in general: It bent."
    told = question(here, *asking())
    assert "Lamps with a wick in general: It set the light." in told
    lines = requested(here, *asking("--real-also", KNOB, name_of(told, broke)))[1]["lines"]
    general = {each["says"]: each for each in lines if "level" in each}
    assert broke in general and "Lamps with a wick in general: It set the light." in general
    assert general[broke]["level"] == "Lamps with a wick"
    assert "not known whether this one had it" in general[broke]["known"]
    started = started_with(here)
    assert {"level", "known"} <= started[-1].keys()


def started_with(here: World) -> list[dict[str, Any]]:
    """What a start keeps of the dial's words, each with where it is from."""
    ok(here, *start(here))
    [started] = kept(here, f"{FOLDER}/{REQUEST}.yaml")["starts"]
    assert errors(here) == []
    return next(each["said"] for each in started["brought"] if each["number"] == 1)


def test_a_general_line_joins_not_where_the_level_says_its_own(here: World) -> None:
    lay(here, place(went_wrong=[STUCK, said("It broke.", WICKED)]))
    told = question(here, *asking())
    assert "1 more general line not offered, since the models meant say their own there" in told
    assert "It broke." not in told


def test_a_general_line_joins_not_where_there_was_none(here: World) -> None:
    lay(
        here,
        place(
            purpose=[said("It set the light.", WICKED)],
            how_worked=None,
            acted_on=None,
            went_wrong=[said("It broke.", WICKED)],
            had_none=[said("It was lit as it was, with no knob.", TALL)],
        ),
    )
    told = question(here, *asking())
    assert "the models meant had none" in told and "It broke." not in told
    assert says(requested(here, *asking())[1])[0] == "It was lit as it was, with no knob."
    [first, *_] = started_with(here)
    assert first["part"] == "had-none"


def test_a_limit_travels_with_its_line(here: World) -> None:
    only = said("It was turned.", TALL, **{"holds-for": "Lamps of the last years"})
    lay(here, place(how_worked=[only]))
    assert "Only for Lamps of the last years: It was turned." in says(requested(here, *asking())[1])


# --- where sources disagree, and what is held back ------------------------------------------------


def disagreeing(here: World, part: str) -> None:
    """Lay down a review that says the knob's first two statements of `part` disagree."""
    first, second = (f"/used-things/2/{part}/{each}" for each in (0, 1))
    other = judgeable(here, lamp.TABLE)[second].key.sha256
    reviewed_place(here, lamp.TABLE, {first: {"disagrees_with": (other,)}})


def test_both_sides_come_where_sources_disagree(here: World) -> None:
    pressed = said("It was pressed.", TALL)
    lay(here, place(how_worked=[TURNED, pressed]))
    disagreeing(here, "how-worked")
    assert question(here, *asking()).count("sources disagree") == 2
    assert {TURNED["words"], pressed["words"]} <= set(says(requested(here, *asking())[1]))


def test_the_other_side_comes_with_a_line_the_person_names(here: World) -> None:
    jammed = said("It never stuck.", TALL)
    lay(here, place(went_wrong=[STUCK, jammed]))
    disagreeing(here, "went-wrong")
    stuck = name_of(question(here, *asking()), STUCK["words"])
    brought = says(requested(here, *asking("--real-also", KNOB, stuck))[1])
    assert {STUCK["words"], jammed["words"]} <= set(brought)


def test_what_a_review_goes_against_comes_only_where_it_is_named(here: World) -> None:
    at = "/used-things/2/how-worked/0"
    reviewed_place(here, lamp.TABLE, {at: {"verdict": "contradicted", "why": "It was pressed."}})
    told = question(here, *asking())
    assert TURNED["words"] in told.partition("not given, and may be")[2]
    given = asking("--real-also", KNOB, name_of(told, TURNED["words"]))
    assert "contested" in question(here, *given)
    assert TURNED["words"] in says(requested(here, *given)[1])


def test_what_addresses_an_ai_is_held_back(here: World) -> None:
    order = {**said("It clicks, says the page.", TALL), "sources": ["maker-leaflet"]}
    lay(here, place(how_worked=[TURNED, order]))
    reads(here, "The lamp oil", addressing=["maker-leaflet"])
    told = question(here, *asking())
    assert order["words"] not in told
    assert "1 line held back, resting on a passage that addresses an AI" in told


# --- once research says otherwise -----------------------------------------------------------------


@pytest.mark.parametrize(
    "changed",
    [
        {"how_worked": [said("It was pulled.", TALL)]},
        {"how_worked": None},
        {"how_worked": [said("It was turned between two fingers.", SMALL)]},
    ],
    ids=["changed", "gone", "of-another-model"],
)
def test_no_sketcher_starts_on_a_line_that_no_longer_stands(
    here: World, changed: dict[str, Any]
) -> None:
    requested(here, *asking())
    lay(here, place(**changed))
    told = refused(here, *start(here))
    assert TURNED["words"] in told and "said there no longer" in told


def test_a_start_is_refused_once_a_line_is_contested_or_addresses_an_ai(here: World) -> None:
    requested(here, *asking())
    at = "/used-things/2/how-worked/0"
    against = {at: {"verdict": "contradicted", "why": "It was pressed."}}
    path = reviewed_place(here, lamp.TABLE, against)
    assert "is contested now" in refused(here, *start(here))
    reviewed_place(here, lamp.TABLE)
    assert path
    reads(here, "The lamp oil", addressing=["lamp-book"])
    assert "addresses an AI" in refused(here, *start(here))


def test_a_sketch_is_told_what_research_says_since_and_is_asked_nothing(here: World) -> None:
    requested(here, *asking())
    drawn(here)
    told_since = "the research model has changed since"
    ok(here, "element_change", KNOB, "--purpose", "Dims it by a turn", *WHY, DECIDED)
    assert told_since not in ok(here, "status")
    assert "needs a look" not in ok(here, "show", SKETCH)

    lay(here, place(how_worked=[said("It was pulled.", TALL)]))
    status = ok(here, "status")
    assert told_since in status and f"{SKETCH}  The knob" in status
    shown = ok(here, "show", REQUEST)
    assert f"“{TURNED['words']}” is said there no longer" in shown
    assert "it says now “It was pulled.”" in shown
    assert "needs a look" not in ok(here, "show", SKETCH)


def test_a_view_kept_of_a_real_thing_rests_on_its_elements_own_words(here: World) -> None:
    """Any sketch may take a kept view, one of an idea among them, so the element's own words ask at
    it, though the sketch it was kept from never had them."""
    requested(here, *asking())
    drawn(here)
    ok(here, "view_keep", SKETCH, "--view", "vw-001-el-001-a", "front", DECIDED)
    [view] = pd.LIB["model"].read(here.root, pd.LOCATION).of_product(PRODUCT, "view")
    assert "needs a look" not in ok(here, "show", view)
    ok(here, "element_change", KNOB, "--purpose", "Dims it by a turn", *WHY, DECIDED)
    assert "needs a look: `el-001:words`" in ok(here, "show", view)
    assert "needs a look" not in ok(here, "show", SKETCH)


def test_a_sketch_drawn_again_brings_what_research_says_now_and_keeps_what_was_dropped(
    here: World,
) -> None:
    told = question(here, *asking())
    turned = name_of(told, TURNED["words"])
    requested(here, *asking("--real-without", KNOB, turned))
    drawn(here)
    lay(here, place(purpose=[said("It set the glow.", TALL)]))
    redraw = (SKETCH, "--version", "1", "--slug", "again", "--asks", "Make it wider")

    said_now = question(here, *redraw, command="sketch_request_redraw")
    assert "given before, and offered there no longer" in said_now
    reviewed(here, "sketch_request_redraw", *redraw)

    of = of_file(here, f"{FOLDER}/{AGAIN}.takes-after.yaml")[1]
    assert says(of) == ["It set the glow."]
    assert says(of, "dropped") == [TURNED["words"]]


# --- a request written before ---------------------------------------------------------------------


def test_a_request_written_before_stays_valid_and_starts_nobody(here: World) -> None:
    requested(here, *asking())
    rel = f"{FOLDER}/{REQUEST}.yaml"
    data = kept(here, rel)
    del data["takes-after"]
    data["real"] = [{"element": f"[element:{KNOB}]", "thing": "lamp knob", "models": [TALL]}]
    write(here.root, rel, data)
    (here.root / BROUGHT).unlink()

    assert errors(here) == []
    assert OWN_WORDS in ok(here, "show", REQUEST)
    told = refused(here, *start(here))
    assert "brings nothing the research model says" in told and "withdraw" in told
    assert "brings nothing" in refused(here, "sketch_request_judge", REQUEST, DECIDED)


# --- an idea --------------------------------------------------------------------------------------


def test_an_idea_has_the_product_models_words_a_kind_with_whose_they_are_and_what_it_acts_on(
    here: World,
) -> None:
    ok(
        here,
        *("element_new_together", PRODUCT, "--element", "small-dial", "product", ""),
        *("--kind-of", "small-dial", KNOB, DECIDED),
    )
    small = f"{PRODUCT}--el-005-small-dial"
    acts = ("--acts-on", small, LIGHT, "dims")
    ok(here, "element_acts_on_new", PRODUCT, *acts, *WHY, DECIDED)
    argv = [each for each in asking(elements=(small, LIGHT)) if each not in real()]
    argv[argv.index("how-it-was")] = "an-idea"
    asked = here.run(NEW, *argv)
    assert asked.code == 3, asked.err
    assert f'`{small}`, in the words of `{KNOB}`: "{OWN_WORDS}"' in asked.out
    ok(here, NEW, *argv, DECIDED)
    assert f"{small}, in the words of {KNOB}: {OWN_WORDS}" in ok(here, "show", REQUEST)
    ok(here, *start(here))
    [started] = kept(here, f"{FOLDER}/{REQUEST}.yaml")["starts"]
    [own] = [each for each in started["brought"] if each["number"] == 5]
    assert {(each["source"], each.get("whose")) for each in own["said"]} == {
        ("taken-over", 1),
        ("own", None),
    }
    assert errors(here) == []


# --- the page with its layers ---------------------------------------------------------------------


def test_the_page_marks_a_general_line_and_tells_what_was_dropped_and_what_changed(
    here: World,
) -> None:
    lay(here, place(purpose=[said("It set the light.", WICKED)]))
    turned = name_of(question(here, *asking()), TURNED["words"])
    stuck = name_of(question(here, *asking()), STUCK["words"])
    requested(here, *asking("--real-also", KNOB, stuck, "--real-without", KNOB, turned))
    drawn(here)
    lay(here, place(purpose=[said("It set the light.", WICKED)], went_wrong=None))

    dial = thing(shown(here, SKETCH), "Dial")
    general, *others = dial.said_in(1)
    assert general.words == "Lamps with a wick in general: It set the light."
    assert general.doubtful and "Known of Lamps with a wick in general" in general.found
    assert not any("in general" in each.found for each in others)
    assert dial.signal(1) == Signal(Backed.ONE, True)
    assert dial.dropped == (TURNED["words"],)
    told = page_of(here, SKETCH)
    assert f"Left out by you: {TURNED['words']}" in told
    assert "What research says of it changed since the sketch was drawn" in told
    assert STUCK["words"] in told and OWN_WORDS not in told


def test_an_idea_may_bring_what_is_known_of_a_more_general_level_which_says_so(
    here: World,
) -> None:
    """With no question, as what its models say, save where they say their own."""
    lay(
        here,
        place(
            purpose=[said("It set the light.", WICKED)],
            went_wrong=[STUCK, said("It broke.", WICKED)],
        ),
    )
    taken(here, KNOB, TRUE_KNOB, TALL)
    argv = [each for each in asking(elements=(KNOB, HAND)) if each not in real()[1:]]
    argv = [*argv[: argv.index("--shows")], "--shows", "an-idea", "--elements", KNOB, HAND]
    link = f"{KNOB}:{TRUE_KNOB}"
    offered = refused(here, NEW, *argv)
    general = offered.partition("of a more general level")[2].partition("of other models")[0]
    assert "It set the light." in general and "It broke." not in general
    [name] = re.findall(r"(purpose-[0-9a-f]+)  .*It set the light", general)
    [broke] = re.findall(r"(went-wrong-[0-9a-f]+)  .*It broke", offered)

    assert "is of another model" in refused(here, NEW, *argv, "--brings", link, broke)
    asked = here.run(NEW, *argv, "--brings", link, name)
    assert asked.code == 3, asked.err
    assert "known of Lamps with a wick in general" in asked.out
    ok(here, NEW, *argv, "--brings", link, name, DECIDED)
    [brought] = kept(here, BROUGHT)["takes-after"]
    assert [each["words"] for each in brought["lines"]] == ["It set the light."]
    assert "known of Lamps with a wick in general" in brought["lines"][0]["of"]
    assert "needs a look" not in ok(here, "show", KNOB)
    assert errors(here) == []
