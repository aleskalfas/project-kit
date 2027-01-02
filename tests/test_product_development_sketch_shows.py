"""What a sketch request says it shows (product-development DEC-015 point 1): how something real
was, with each real element, the real thing it shows and the models meant, or an idea. No request is
written without it, the question says it, and an idea that names something of the field is warned
of; a thing a field place holds is named there; a redraw keeps it; one written before anyone was
asked stays valid and reads *not asked*; the check finds a used thing and a model that do not
resolve; and `show` and the sketch explorer tell it. The café, its field places and its models are
those of the tests of a field's models, and what is real in it is as much an order called out as a
knob that is turned."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_drawings import page, part, saves, starts
from tests.product_development_field_place import BAR, GAUGE, HANDLE, LEVER, ORDER, PLACE
from tests.product_development_models import FAEMA, GAGGIA, SHORT, UNKNOWN, with_models
from tests.product_development_review import (
    blocks,
    claims,
    judge,
    judging,
    left_out,
    place_of,
    reviewed,
)
from tests.product_development_viewer import PRODUCT, Viewer
from tests.product_development_world import DECIDED, World, kept, ok, set_up_once, snapshot, write
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_explore import WORDS, left, until
from tests.test_product_development_sketch_requests import errors, refused

HOME = f"{pd.LOCATION}/products/{PRODUCT}"
ELEMENTS = ("old-machine", "steam-knob", "barista", "called-order")
MACHINE, KNOB, BARISTA, CALL = (
    f"{PRODUCT}--el-{number:03d}-{name}" for number, name in enumerate(ELEMENTS, 1)
)
REQUEST = f"{PRODUCT}--rq-001-steam"
AGAIN = f"{PRODUCT}--rq-002-again"
SKETCH = f"{PRODUCT}--sk-001-steam"
PLAIN_PRODUCT = "dance-school"

HOW = ("--shows", "how-it-was")
IDEA = ("--shows", "an-idea")
KNOB_REAL = ("--real", KNOB, LEVER, FAEMA)
CALL_REAL = ("--real", CALL, ORDER, "not-said")

#: How a request keeps each of those two.
KNOB_KEPT = {"element": f"[element:{KNOB}]", "used-thing": LEVER, "models": [FAEMA]}
CALL_KEPT = {"element": f"[element:{CALL}]", "used-thing": ORDER, "models": "not-said"}


@pytest.fixture(autouse=True)
def no_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page is read from its text alone, as where no browser is found."""
    monkeypatch.setattr(pd.LIB["browser"], "KNOWN", ())


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The café with its field places and models, and an old machine with its knob, a barista and an
    order called out in its element tree."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    world = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_models(world)
    with_elements(world)
    return world


@set_up_once
def with_elements(here: World) -> None:
    within = {"steam-knob": ("--container", MACHINE)}
    for name in ELEMENTS:
        words = ("--name", name, "--mark", "scene", "--purpose", "Makes coffee")
        ok(here, "element_new", PRODUCT, *words, *within.get(name, ()), DECIDED)


def asking(
    *more: str, elements: tuple[str, ...] = (MACHINE, CALL), product: str = PRODUCT
) -> tuple[str, ...]:
    words = ("--slug", "steam", "--kind", "sketch", "--serves", product, "--question", "How?")
    return (product, *words, "--elements", *elements, *more)


@set_up_once
def requested(here: World, *more: str) -> Any:
    if HOW[1] in more:
        reviewed(here, "sketch_request_new", *asking(*more))
    else:
        ok(here, "sketch_request_new", *asking(*more), DECIDED)
    return data_of(here, REQUEST)


def redrawing(*more: str) -> tuple[str, ...]:
    return (SKETCH, "--version", "1", "--slug", "again", "--asks", "Make it wider", *more)


@set_up_once
def sketched(here: World, *more: str) -> None:
    """The machine with its knob, and the order called out, asked for with `more` words, drawn and
    saved."""
    requested(here, *more)
    drawn(here)


def drawn(here: World, *notes: str) -> None:
    """Draw and save the first request, with the marks of its `notes`."""
    starts(here, REQUEST)
    machine, knob, call = (f"vw-001-el-00{number}-a" for number in (1, 2, 4))
    machines = part("old-machine", machine, part("steam-knob", knob))
    whole = page(machines, part("called-order", call), *notes)
    saves(here, REQUEST, whole, {each: {"shows": "It"} for each in (machine, knob, call)})


def data_of(here: World, request: str) -> Any:
    return kept(here, f"{HOME}/{request}.yaml")


def lay(here: World, request: str, data: Any) -> None:
    """Lay down the request's file as `data`, as a hand edit does."""
    write(here.root, f"{HOME}/{request}.yaml", data)


def as_written_before(here: World, request: str) -> None:
    """Leave the request as one written before the capability asked."""
    lay(here, request, {k: v for k, v in data_of(here, request).items() if k not in SAID})


SAID = ("shows", "real")


def document(here: World) -> dict[str, Any]:
    """What the sketch explorer's page would hold."""
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    return pd.LIB["explorer_document"].of(here.root, held, PRODUCT, None)


# --- asked, and written ---------------------------------------------------------------------------


def test_a_request_that_does_not_say_what_it_shows_is_refused(
    here: World, capsys: pytest.CaptureFixture[str]
) -> None:
    before = snapshot(here.root)
    with pytest.raises(SystemExit) as ended:
        here.run("sketch_request_new", *asking(), DECIDED)
    assert ended.value.code == 2 and "--shows" in capsys.readouterr().err
    assert snapshot(here.root) == before


def test_how_it_was_names_each_real_thing_and_the_models_meant(here: World) -> None:
    judge(here, "sketch_request_new", *asking(*HOW, *KNOB_REAL, *CALL_REAL))
    waiting = here.run("sketch_request_new", *asking(*HOW, *KNOB_REAL, *CALL_REAL))
    assert waiting.code == 3 and "showing how it was" in waiting.out
    assert f"`{KNOB}` real: Brewing lever (`{LEVER}`), of Faema E61" in waiting.out
    assert f"`{CALL}` real: The called order (`{ORDER}`), model not said" in waiting.out

    data = requested(here, *HOW, *KNOB_REAL, *CALL_REAL)

    assert data["shows"] == "how-it-was"
    assert data["real"] == [KNOB_KEPT, CALL_KEPT]
    assert errors(here) == []


def test_a_model_is_given_by_its_name_too(here: World) -> None:
    real = ("--real", KNOB, LEVER, "Gaggia Classica", FAEMA, "Faema E61")
    assert requested(here, *HOW, *real)["real"][0]["models"] == [GAGGIA, FAEMA]


def test_an_idea_names_nothing_real(here: World) -> None:
    waiting = here.run("sketch_request_new", *asking(*IDEA))
    assert "showing an idea" in waiting.out and "not reviewed" not in waiting.out
    data = requested(here, *IDEA)
    assert data["shows"] == "an-idea" and "real" not in data
    assert errors(here) == []


def test_a_product_with_nothing_kept_of_its_field_is_told_to_write_it_there_first(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    here = pd.world(tmp_path, monkeypatch)
    pd.started(here, PLAIN_PRODUCT)
    turn = f"{PLAIN_PRODUCT}--el-001-first-turn"
    words = ("--name", "first-turn", "--mark", "scene", "--purpose", "Opens the dance")
    ok(here, "element_new", PLAIN_PRODUCT, *words, DECIDED)
    real = ("--real", turn, "first turn of the village waltz")
    asked = asking(*HOW, *real, elements=(turn,), product=PLAIN_PRODUCT)

    said = refused(here, "sketch_request_new", *asked, "--judge")

    assert f"no field place holds the `{real[2]}`" in said and "`pkit product place draft`" in said


@pytest.mark.parametrize(
    ("given", "why"),
    [
        (HOW, "what in it is real"),
        ((*IDEA, *KNOB_REAL), "an idea has no real element"),
        ((*HOW, "--real", KNOB), "takes after nothing"),
        ((*HOW, "--real", KNOB, "steam knob", FAEMA), "`pkit product place draft`"),
        ((*HOW, *KNOB_REAL, *KNOB_REAL), "twice"),
        ((*HOW, "--real", BARISTA, "barista", "not-said"), "among the elements the request brings"),
        ((*HOW, "--real", KNOB, LEVER), "the field has models"),
        ((*HOW, "--real", KNOB, LEVER, f"{PRODUCT}--mo-009-lost"), "list lacks"),
        ((*HOW, "--real", KNOB, LEVER, SHORT), f"name `{FAEMA}`"),
        ((*HOW, "--real", KNOB, LEVER, UNKNOWN), "is set aside"),
        ((*HOW, "--real", KNOB, "Brewing LEVER", FAEMA), LEVER),
        ((*HOW, "--real", KNOB, "the lever group", GAGGIA), f"{PLACE}--ut-005"),
        ((*HOW, "--real", KNOB, HANDLE, FAEMA), f"`{LEVER}` takes its place"),
        ((*HOW, "--real", KNOB, f"{PLACE}--ut-009", FAEMA), "no field place"),
        ((*HOW, "--real", KNOB, f"{PLACE}--ut-1", FAEMA), "no used thing's id"),
        (
            (*HOW, "--real", KNOB, LEVER.replace(PRODUCT, "teahouse", 1), FAEMA),
            "of the product `teahouse`",
        ),
    ],
    ids=[
        "nothing-real",
        "real-in-an-idea",
        "no-thing",
        "held-at-no-place",
        "given-twice",
        "not-brought",
        "no-model",
        "model-not-held",
        "model-set-aside-for-another",
        "model-set-aside",
        "held-at-a-place",
        "held-there-by-another-name",
        "used-thing-set-aside",
        "used-thing-not-held",
        "an-id-gone-wrong",
        "another-products",
    ],
)
def test_what_does_not_say_what_is_real_is_refused(
    here: World, given: tuple[str, ...], why: str
) -> None:
    assert why in refused(here, "sketch_request_new", *asking(*given), DECIDED)


@pytest.mark.parametrize(
    ("more", "named"),
    [
        (("--annotation", "An arrow as on the faema e61"), "the model Faema E61"),
        (("--note", f"It turns as on {GAGGIA}", KNOB), "the model Gaggia Classica"),
        (("--field-picture", BAR, "The lever"), f"the field picture `{BAR}`"),
    ],
    ids=["a-model-by-its-name", "a-model-by-its-id", "a-picture"],
)
def test_an_idea_that_names_something_of_the_field_is_warned_of(
    here: World, more: tuple[str, ...], named: str
) -> None:
    waiting = here.run("sketch_request_new", *asking(*IDEA, *more))
    for said in (waiting.out, ok(here, "sketch_request_new", *asking(*IDEA, *more), DECIDED)):
        assert f"is not reviewed against what research found, though this one names {named}" in said


def test_how_it_was_is_not_warned_of(here: World) -> None:
    told = ("--annotation", "An arrow as on the Faema E61", "--field-picture", BAR, "The lever")
    judge(here, "sketch_request_new", *asking(*HOW, *KNOB_REAL, *told))
    waiting = here.run("sketch_request_new", *asking(*HOW, *KNOB_REAL, *told))
    assert waiting.code == 3 and "is not reviewed against" not in waiting.out


# --- drawn again ----------------------------------------------------------------------------------


def test_a_redraw_keeps_what_the_sketch_shows(here: World) -> None:
    sketched(here, *HOW, *KNOB_REAL, *CALL_REAL)
    judge(here, "sketch_request_redraw", *redrawing())
    waiting = here.run("sketch_request_redraw", *redrawing())
    assert "showing how it was" in waiting.out and f"`{KNOB}` real: Brewing lever" in waiting.out
    assert "stays so" in refused(here, "sketch_request_redraw", *redrawing(*IDEA), DECIDED)

    ok(here, "sketch_request_redraw", *redrawing(), DECIDED)

    again = data_of(here, AGAIN)
    assert (again["shows"], again["real"]) == ("how-it-was", [KNOB_KEPT, CALL_KEPT])
    assert errors(here) == []


def test_a_redraw_gives_one_anew_drops_one_and_leaves_out_what_it_no_longer_brings(
    here: World,
) -> None:
    sketched(here, *HOW, *KNOB_REAL, *CALL_REAL)
    machine = ("--real", MACHINE, LEVER, FAEMA)
    knob = ("--real", KNOB, GAUGE, GAGGIA)
    narrower = redrawing("--elements", MACHINE, *machine, *knob)

    judge(here, "sketch_request_redraw", *narrower)
    asked = here.run("sketch_request_redraw", *narrower).out
    assert f"`{CALL}` no longer called real, since the sketch no longer draws it" in asked
    assert f"`{KNOB}` no longer" not in asked
    ok(here, "sketch_request_redraw", *narrower, DECIDED)
    told = {each["element"]: each["used-thing"] for each in data_of(here, AGAIN)["real"]}
    assert told == {
        f"[element:{KNOB}]": GAUGE,
        f"[element:{MACHINE}]": LEVER,
    }

    dropping = redrawing("--drop-real", CALL)
    judge(here, "sketch_request_redraw", *dropping)
    assert f"`{CALL}` no longer called real" in here.run("sketch_request_redraw", *dropping).out
    ok(here, "sketch_request_redraw", *dropping, DECIDED)
    assert data_of(here, f"{PRODUCT}--rq-003-again")["real"] == [KNOB_KEPT]


@pytest.mark.parametrize(
    ("more", "why"),
    [
        (("--drop-real", MACHINE), "does not call"),
        (("--drop-real", KNOB, CALL), "what in it is real"),
        (("--drop-real", KNOB, *KNOB_REAL), "do one"),
    ],
    ids=["not-real", "none-left", "both"],
)
def test_a_redraw_cannot_drop_what_was_not_real_or_all_that_was(
    here: World, more: tuple[str, ...], why: str
) -> None:
    sketched(here, *HOW, *KNOB_REAL, *CALL_REAL)
    assert why in refused(here, "sketch_request_redraw", *redrawing(*more), DECIDED)


def test_a_redraw_keeps_no_retired_element_as_real(here: World) -> None:
    sketched(here, *HOW, *KNOB_REAL, *CALL_REAL)
    ok(here, "element_retire", KNOB, "--why", "It has none.", DECIDED)
    without = redrawing("--changes-for", "el-002:place")

    said = refused(here, "sketch_request_redraw", *without, DECIDED)
    assert f"`{KNOB}` real, which is retired" in said and f"`--drop-real {KNOB}`" in said

    reviewed(here, "sketch_request_redraw", *without, "--drop-real", KNOB)
    assert data_of(here, AGAIN)["real"] == [CALL_KEPT]
    starts(here, AGAIN)


def test_a_redraw_of_an_idea_stays_one_and_names_nothing_real(here: World) -> None:
    sketched(here, *IDEA)
    said = refused(here, "sketch_request_redraw", *redrawing(*KNOB_REAL), DECIDED)
    assert "an idea has no real element" in said
    ok(here, "sketch_request_redraw", *redrawing(), DECIDED)
    assert data_of(here, AGAIN)["shows"] == "an-idea"


#: How a page draws a note: its number, the element it names, and its words; and two of these.
NOTE = '<g data-note="{}" data-elements="{}"><text>{}</text></g>'
NOTED = (
    ("el-002-steam-knob", "It stays where it is left"),
    ("el-004-called-order", "Called once"),
)


def test_a_redraw_is_judged_with_all_it_brings_along(here: World) -> None:
    note = [
        w for (_, words), of in zip(NOTED, (KNOB, CALL), strict=True) for w in ("--note", words, of)
    ]
    requested(here, *HOW, *KNOB_REAL, *CALL_REAL, *note)
    drawn(here, *(NOTE.format(number, *each) for number, each in enumerate(NOTED, start=1)))
    more = redrawing("--annotation", "An arrow to the left")
    assert "`--judge`" in refused(here, "sketch_request_redraw", *more, DECIDED)
    # What the written request would be refused for is refused before a run is paid for.
    paid = len(here.pkit.handed)
    new_style = refused(here, "sketch_request_redraw", *more, "--new-style", "--judge", DECIDED)
    assert "leave `--new-style` out" in new_style and len(here.pkit.handed) == paid

    judge(here, "sketch_request_redraw", *more)

    handed = here.pkit.handed[-1]
    told = {place_of(handed, number): words for number, words in claims(handed).items()}
    assert told["what to change"] == "Make it wider"
    assert told["the question"] == "How?"
    assert told["note 1"] == "It stays where it is left"
    assert told["annotation 1"] == "An arrow to the left"
    assert "note 2" in told and "what el-003 is for" not in told
    ok(here, "sketch_request_redraw", *more, DECIDED)
    assert errors(here) == []


def test_what_an_agent_saw_in_the_pictures_named_is_given_to_the_run(here: World) -> None:
    judge(
        here, "sketch_request_new", *asking(*HOW, *KNOB_REAL, "--field-picture", BAR, "The lever")
    )
    handed = here.pkit.handed[-1]
    [seen] = blocks(handed, "picture").values()
    assert "An agent saw:" in seen
    places = {place_of(handed, number): words for number, words in claims(handed).items()}
    assert places[f"what to take from the picture {BAR}"] == "The lever"


def test_status_lists_a_sketch_of_how_it_was_that_was_not_reviewed(here: World) -> None:
    sketched(here, *HOW, *KNOB_REAL, *CALL_REAL)
    listed = "sketches of how something real was, not reviewed"
    assert listed not in ok(here, "status")
    rel = f"{HOME}/{REQUEST}.fact-review.yaml"
    held = kept(here, rel)
    [review] = held["reviews"]
    late = {"why": "timed-out", "words": "the run did not end in its time"}
    given_up = {"at": review["at"], "judged": review["judged"], "not-reviewed": late}
    write(here.root, rel, {**held, "reviews": [review, given_up]})
    assert errors(here) == []
    assert f"{SKETCH}  {late['words']}" in ok(here, "status").partition(listed)[2]
    assert f"not reviewed: {late['words']}" in ok(here, "show", SKETCH)


# --- written before anyone was asked --------------------------------------------------------------


def test_a_request_written_before_stays_valid_and_reads_not_asked(here: World) -> None:
    sketched(here, *IDEA)
    as_written_before(here, REQUEST)

    assert errors(here) == []
    for told in (REQUEST, SKETCH):
        assert "  shows: not asked\n" in ok(here, "show", told)
    assert document(here)["requests"][REQUEST]["shows"] == "not asked"

    assert "nothing says yet" in refused(here, "sketch_request_redraw", *redrawing(), DECIDED)
    reviewed(here, "sketch_request_redraw", *redrawing(*HOW, *KNOB_REAL))
    assert data_of(here, AGAIN)["real"] == [KNOB_KEPT]


# --- once written ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("change", "found"),
    [
        ({"used-thing": f"{PLACE}--ut-009"}, ("refers", "used-thing")),
        ({"used-thing": LEVER.replace(PRODUCT, "teahouse", 1)}, ("product", "used-thing")),
        (
            {"used-thing": LEVER, "models": [FAEMA, f"{PRODUCT}--mo-009-lost"]},
            ("refers", "models/1"),
        ),
        (
            {"used-thing": LEVER, "models": [FAEMA.replace(PRODUCT, "teahouse", 1)]},
            ("product", "models/0"),
        ),
    ],
    ids=["used-thing-lost", "used-thing-of-another", "model-lost", "model-of-another"],
)
def test_the_check_finds_a_real_thing_that_does_not_resolve(
    here: World, change: dict[str, Any], found: tuple[str, str]
) -> None:
    data = requested(here, *HOW, *KNOB_REAL)
    lay(here, REQUEST, {**data, "real": [{"element": f"[element:{KNOB}]", **change}]})
    label, where = found
    assert errors(here) == [(label, f"{HOME}/{REQUEST}.yaml#/real/0/{where}")]


@pytest.mark.parametrize(
    "said",
    [
        {"shows": "how-it-was"},
        {"shows": "an-idea", "real": [KNOB_KEPT]},
        {"real": [KNOB_KEPT]},
        {"shows": "how-it-was", "real": [{"element": f"[element:{KNOB}]"}]},
        {"shows": "how-it-was", "real": [{**KNOB_KEPT, "used-thing": LEVER}]},
    ],
    ids=["nothing-real", "real-in-an-idea", "unsaid", "no-thing", "named-twice-over"],
)
def test_a_file_that_says_it_by_halves_is_an_error(here: World, said: dict[str, Any]) -> None:
    data = requested(here, *IDEA)
    lay(here, REQUEST, {**{k: v for k, v in data.items() if k not in SAID}, **said})
    assert errors(here) != []


def test_a_real_element_is_renamed_in_the_request_and_refuses_a_start_once_moved_out(
    here: World,
) -> None:
    requested(here, *HOW, *KNOB_REAL)
    why = ("--why", "The trade says tap.", DECIDED)
    ok(here, "element_rename", KNOB, "--name", "steam-tap", *why)
    tap = f"{PRODUCT}--el-002-steam-tap"
    assert data_of(here, REQUEST)["real"][0]["element"] == f"[element:{tap}]"
    assert errors(here) == []

    ok(here, "element_move", tap, "--container", BARISTA, *why)
    start = ("sketch_request_record_start", REQUEST, "--sketcher", "product-sketcher", DECIDED)
    said = refused(here, *start)
    assert tap in said and "is called real" in said


# --- told -----------------------------------------------------------------------------------------


def test_show_tells_what_a_request_and_its_sketch_show(here: World) -> None:
    sketched(here, *HOW, *KNOB_REAL, *CALL_REAL)
    for told in (REQUEST, SKETCH):
        said = ok(here, "show", told)
        assert "  shows: how it was\n" in said
        assert f"    {KNOB} real: Brewing lever (`{LEVER}`), of Faema E61\n" in said
        assert f"    {CALL} real: The called order (`{ORDER}`), model not said\n" in said
    assert f"      real there: {LEVER}\n" in ok(here, "show", KNOB)


def test_the_explorer_holds_what_a_request_shows(here: World) -> None:
    requested(here, *HOW, *KNOB_REAL, *CALL_REAL)
    held = document(here)["requests"][REQUEST]
    assert held["shows"] == "how it was"
    brought = ("lines", "dropped", "since")
    given = [each["lines"] for each in held["real"]]
    assert ["pressed the water" in lines[0]["says"] for lines in given] == [True, False]
    assert [{k: v for k, v in each.items() if k not in brought} for each in held["real"]] == [
        {"element": KNOB, "thing": "Brewing lever", "used_thing": LEVER, "models": "of Faema E61"},
        {
            "element": CALL,
            "thing": "The called order",
            "used_thing": ORDER,
            "models": "model not said",
        },
    ]


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as started:
        yield started


def test_a_browser_tells_it_on_the_requests_page_and_on_the_sketchs(
    here: World, shared: Any
) -> None:
    lacks = left_out("It stops at any opening", how="They take it for a <b>switch</b>.")
    given = asking(*HOW, *KNOB_REAL, *CALL_REAL)
    judge(here, "sketch_request_new", *given, answer=judging(left=[lacks]))
    why = ("--despite", "left-out-1", "The next one shows it.")
    ok(here, "sketch_request_new", *given, *why, DECIDED)
    drawn(here)
    ok(here, "explore", PRODUCT, "--no-open")
    built = here.root / f".agent-workspace/product-development/explorer/{PRODUCT}.html"
    opened = shared.open(built.read_text(encoding="utf-8"), (1400, 3000))
    for at in (REQUEST, SKETCH):
        opened.ask("at => { location.hash = at; }", at)
        until(opened, f"() => location.hash === '#{at}'")
        told = opened.ask(WORDS)
        for said in (
            *("how it was", "What in it is real", "Brewing lever, of Faema E61", ORDER),
            "It pressed the water through the coffee",
            *("Held against research", "claims held; 1 left out, and it would mislead"),
            *("What its fact review left open", "It stops at any opening"),
            *("They take it for a <b>switch</b>.", "Drawn all the same: The next one shows it."),
        ):
            assert said in told, (at, said)
    assert opened.messages == [] and left(opened) == []
