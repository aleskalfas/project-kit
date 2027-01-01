"""What an element of product-development takes after (DEC-016 point 1): a link to a used thing of a
field place, a lever as well as a mend, a dance or a garment, written, changed and dropped only on
the person's yes, with who, when and why, and with what the field then says of the thing and its
pieces; what is refused, with nothing written; the link told from the element, from the thing and
whole; the file of links true, and untouched, whatever becomes of the element, and no fingerprint
of an element covering one; what the check finds; a split that takes none, and keeps the thing's
name; a statement that fills a gap, taken in by the write that brings it; and the file that waits
with what it names."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.adopter_repo import GitRepo
from tests.in_process import route_pkit
from tests.product_development_field_place import HANDLE, LEVER, PLACE, PLACE_FILE, lay
from tests.product_development_models import (
    FAEMA,
    GAGGIA,
    LEVERS,
    LIST_FILE,
    MOVED,
    PRESSING,
    PUMP,
    SHORT,
    SWITCH,
    TILL,
    TILL_FILE,
    UNKNOWN,
    models,
    said_of,
    side,
    till,
    with_models,
)
from tests.product_development_viewer import FOLDER, PRODUCT, Viewer
from tests.product_development_world import DECIDED, World, ok, write
from tests.test_product_development_sketch_check import PRODUCT as SKETCHED
from tests.test_product_development_sketch_check import product
from tests.test_product_development_sketch_save import (
    CONTAINED,
    with_a_page_to_save,
    with_its_page_saved,
)

WHEEL = f"{PRODUCT}--el-001-order-wheel"
NOTE = f"{PRODUCT}--el-002-repair-note"
FILE_ID = f"{PRODUCT}--takes-after"
FILE = f"{FOLDER}/{FILE_ID}.yaml"

PULL = "One slow pull, then it goes back by itself"
TAKE = ("--take", PULL)
WHY = ("--why", "The hand tells it so")

#: A place that holds no control: a hall where people mended, danced and dressed.
HALL = f"{PRODUCT}--fp-003-village-hall"
MEND, TURN, POCKET = (f"{HALL}--ut-00{number}" for number in (1, 2, 3))


def _thing(number: int, name: str, words: str) -> dict[str, Any]:
    states = [{"state": "active", "by": pd.PERSON, "at": "2026-12-12T11:00:00+01:00"}]
    purpose = [said_of(words, "bar-history")]
    return {"number": number, "name": name, "purpose": purpose, "states": states}


def hall() -> dict[str, Any]:
    """The hall, the caller's own to change."""
    things = [
        _thing(1, "The mend in sight", "It showed that the cup was worth keeping."),
        _thing(2, "The first turn", "It told the ring which way to go."),
        _thing(3, "The inner pocket", "It kept the letter dry."),
    ]
    states = [{"state": "active", "by": pd.PERSON, "at": "2026-12-12T11:00:00+01:00"}]
    place = {"id": HALL, "name": "The village hall", "used-things": things, "states": states}
    return {"pkit_schema": "product-development:field-place", "schema_version": 1, **place}


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The café with its models and its places, a hall, and two elements."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    world = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_two_elements(world)
    return world


@pd.set_up_once
def with_two_elements(here: World) -> None:
    with_models(here)
    lay(here, hall())
    ok(
        here,
        *("element_new_together", PRODUCT, DECIDED),
        *("--element", "order-wheel", "product", "Picks the drink"),
        *("--element", "repair-note", "product", "Says what was mended"),
    )


@pytest.fixture
def linked(here: World) -> World:
    """The same café, its order wheel taking after the brewing lever in general."""
    links(here, WHEEL, LEVER)
    return here


def links(here: World, element: str, thing: str, *more: str) -> str:
    return ok(here, "element_takes_after_new", element, thing, *TAKE, *more, DECIDED)


def links_file(here: World) -> Path:
    """The café's file of links, which a command must have written."""
    path = here.root / FILE
    assert path.is_file(), "no file of links was written"
    return path


def kept(here: World) -> list[dict[str, Any]]:
    return pd.kept(here, FILE)["links"]


def errors(here: World) -> list[tuple[str, str]]:
    """What the check and the backbone's data validation find wrong, as each one's label and
    place."""
    found = [
        *pd.LIB["checks"].check(here.root).findings,
        *pd.LIB["holding"].data_validation(here.root, here.root, pd.LOCATION),
    ]
    return [(each.label, each.location) for each in found if each.severity == "error"]


def said(out: str) -> list[str]:
    return [line.strip() for line in out.splitlines()]


def written(here: World, place: str, draft: dict[str, Any], *, who: str = pd.PERSON) -> str:
    """Draft a change to the field place `place` and say yes to it; what the write printed."""
    done = here.run("place_draft", place, given=json.dumps(draft))
    assert done.code == 0, done.err
    done = here.run("place_write", "--unreviewed", place, DECIDED, who=who)
    assert done.code == 0, done.err
    return done.out


def in_part(here: World, part: str, *statements: dict[str, Any], number: int = 1) -> str:
    """Write the part `part` of the used thing `number` of the barista's side anew."""
    return written(here, PLACE, {"used-things": [{"number": number, part: list(statements)}]})


# --- a new link -----------------------------------------------------------------------------------


def test_a_link_is_written_on_the_yes_with_who_when_and_what_the_field_says(here: World) -> None:
    out = links(here, WHEEL, LEVER)
    assert f"Wrote that `{WHEEL}` takes after `{LEVER}`: `{FILE}`." in out
    [link] = kept(here)
    assert (link["element"], link["used-thing"], link["take"]) == (1, LEVER, PULL)
    assert "models" not in link, "the lever in general is meant"
    [state] = link["states"]
    assert (state["state"], state["by"]) == ("active", pd.PERSON)
    assert state["at"].startswith("2026-12-11T09:")
    [lever] = link["said"]
    assert lever["used-thing"] == LEVER
    assert lever["how-worked"] == [
        {
            "words": "It was pulled down, and a spring drove it back up.",
            "holds-for": "Machines with a spring",
        },
        {"words": "It was held down, then pushed up by hand."},
    ]
    assert "showed-effect" not in lever, "a part marked not found holds no statement"
    assert errors(here) == []


def test_a_link_to_a_control_keeps_what_is_said_of_its_pieces_and_of_which_models(
    here: World,
) -> None:
    links(here, WHEEL, PRESSING, "--models", "Gaggia Classica", FAEMA)
    [link] = kept(here)
    assert link["models"] == [GAGGIA, FAEMA], "a model is given by its id or its name"
    assert [each["used-thing"] for each in link["said"]] == [
        *(PRESSING, MOVED, PUMP),
        f"{PLACE}--ut-007",
    ]
    whole, moved, *_ = link["said"]
    assert whole["purpose"][0]["models"] == "not-said"
    assert len(whole["worked-together"]) == 2
    assert moved["how-worked"][0] == {"words": "A long lever was pulled down.", "models": [GAGGIA]}
    assert errors(here) == []


@pytest.mark.parametrize(
    ("thing", "name", "take"),
    [
        (MEND, "The mend in sight", "The repair stays in sight"),
        (TURN, "The first turn", "One of them starts, and the others follow"),
        (POCKET, "The inner pocket", "What matters most lies closest"),
    ],
    ids=["a-repair", "a-dance", "a-garment"],
)
def test_an_element_takes_after_a_thing_of_any_kind(
    here: World, thing: str, name: str, take: str
) -> None:
    ok(here, "element_takes_after_new", NOTE, thing, "--take", take, DECIDED)
    assert f"{name} ({thing}), in general" in said(ok(here, "show", NOTE))
    assert f"{NOTE}, in general: {take}" in said(ok(here, "show", thing))
    assert errors(here) == []


def test_the_question_shows_the_words_beside_what_the_field_says_and_writes_nothing(
    here: World,
) -> None:
    done = here.run("element_takes_after_new", WHEEL, MOVED, *TAKE, "--models", GAGGIA)
    assert done.code == 3
    lines = said(done.out)
    assert f"{WHEEL} is to take after What the barista moved ({MOVED}), of Gaggia Classica" in lines
    assert f"what to take: {PULL}" in lines
    assert "- A long lever was pulled down.  (of: Gaggia Classica)  (not reviewed)" in lines
    assert "Write this link?" in lines
    assert not (here.root / FILE).exists()


def test_the_question_shows_what_the_notes_keep_open_where_the_thing_stood(here: World) -> None:
    """Neither the guess at one nor what a finding claims, and nothing of one answered. Another
    place, where a piece stood, keeps its own."""
    place = till()
    asks = {"number": 1, "question": "Who filled the pump?"}
    lay(here, {**place, "questions": [{**asks, "states": [{**_opened(), "state": "open"}]}]})
    kept_open = ['- "What was the second lever for?", at The barista\'s side']
    kept_open += ['- "How long did one cup take?", at The barista\'s side']
    argv = ("element_takes_after_new", WHEEL)
    lines = said(here.run(*argv, LEVER, *TAKE).out)
    at = lines.index("open in your notes there:")
    assert lines[at + 1 : at + 4] == [*kept_open, ""]
    assert not any("steam out" in each or "thirty seconds" in each for each in lines)
    whole = said(here.run(*argv, PRESSING, *TAKE).out)
    assert [*kept_open, '- "Who filled the pump?", at The till'] == [
        each for each in whole if ", at The " in each
    ]
    assert "open in your notes" not in here.run(*argv, MEND, *TAKE).out

    links(here, WHEEL, LEVER)
    changed = here.run("element_takes_after_change", WHEEL, LEVER, "--take", "One pull", *WHY)
    assert kept_open[0] in said(changed.out)


def _opened() -> dict[str, Any]:
    return {"by": pd.PERSON, "at": "2026-12-11T10:09:00+01:00"}


def test_a_person_at_the_terminal_is_asked_and_a_no_writes_nothing(here: World) -> None:
    argv = ("element_takes_after_new", WHEEL, LEVER, *TAKE)
    assert here.run(*argv, terminal=True, answers=[False]).code == 1
    assert not (here.root / FILE).exists()
    done = here.run(*argv, terminal=True, answers=[True])
    assert done.code == 0
    assert PULL in done.asked[0]
    assert len(kept(here)) == 1


def test_an_element_takes_after_several_things_and_several_after_one(linked: World) -> None:
    links(linked, WHEEL, TURN)
    links(linked, NOTE, LEVER)
    assert [(each["element"], each["used-thing"]) for each in kept(linked)] == [
        (1, LEVER),
        (1, TURN),
        (2, LEVER),
    ]


# --- what is refused ------------------------------------------------------------------------------


def _the_till_aside(here: World) -> None:
    ok(here, "place_set_aside", "--unreviewed", TILL, *WHY, DECIDED)


def _a_link_already(here: World) -> None:
    links(here, WHEEL, LEVER)


def _retired(here: World) -> None:
    ok(here, "element_retire", WHEEL, *WHY, DECIDED)


def _nothing(here: World) -> None:
    """The café as it is."""


REFUSED: dict[str, tuple[Callable[[World], None], tuple[str, ...], str]] = {
    "an element the product lacks": (
        _nothing,
        (f"{PRODUCT}--el-009-lamp", LEVER),
        "holds no element",
    ),
    "a retired element": (_retired, (WHEEL, LEVER), "is retired"),
    "a used thing no place holds": (_nothing, (WHEEL, f"{PLACE}--ut-099"), "no field place"),
    "what is no used thing": (_nothing, (WHEEL, PLACE), "no field place"),
    "another product's used thing": (
        _nothing,
        (WHEEL, "teahouse--fp-001-the-bar--ut-001"),
        "of the product `teahouse`",
    ),
    "a used thing set aside": (_nothing, (WHEEL, HANDLE), f"set aside: `{LEVER}` takes its place"),
    "a used thing whose place is set aside": (
        _the_till_aside,
        (WHEEL, PUMP),
        f"whose place `{TILL}` is set aside",
    ),
    "a model the list lacks": (
        _nothing,
        (WHEEL, LEVER, "--models", f"{PRODUCT}--mo-099-lost"),
        "which the product's list lacks",
    ),
    "a model set aside": (_nothing, (WHEEL, LEVER, "--models", SHORT), f"name `{FAEMA}`"),
    "another product's model": (
        _nothing,
        (WHEEL, LEVER, "--models", "teahouse--mo-001-urn"),
        "of the product `teahouse`",
    ),
    "a second link to one thing": (_a_link_already, (WHEEL, LEVER), "already"),
}


@pytest.mark.parametrize("case", REFUSED)
def test_a_link_that_cannot_stand_is_refused_and_nothing_written(here: World, case: str) -> None:
    before, argv, why = REFUSED[case]
    before(here)
    stood = pd.snapshot(here.root)
    done = here.run("element_takes_after_new", *argv[:2], *TAKE, *argv[2:], DECIDED)
    assert done.code == 1
    assert why in done.err
    assert pd.snapshot(here.root) == stood


def test_words_of_nothing_are_refused(here: World) -> None:
    done = here.run("element_takes_after_new", WHEEL, LEVER, "--take", "  ", DECIDED)
    assert done.code == 1
    assert not (here.root / FILE).exists()


# --- a change, and a drop -------------------------------------------------------------------------


def changes(here: World, *argv: str, thing: str = LEVER) -> str:
    return ok(here, "element_takes_after_change", WHEEL, thing, *argv, *WHY, DECIDED)


def test_a_change_keeps_what_stood_before_why_who_and_when(linked: World) -> None:
    changes(linked, "--take", "One pull", "--models", GAGGIA)
    done = linked.run(
        *("element_takes_after_change", WHEEL, LEVER, "--in-general", *WHY, DECIDED), who=pd.OTHER
    )
    assert done.code == 0, done.err
    [link] = kept(linked)
    assert link["take"] == "One pull"
    assert "models" not in link
    first, second = link["history"]
    assert (first["changed"], first["before"]) == (["take", "models"], {"take": PULL})
    assert (second["changed"], second["before"]) == (["models"], {"models": [GAGGIA]})
    assert (second["why"], second["by"]) == (WHY[1], pd.OTHER)
    assert errors(linked) == []
    lines = said(ok(linked, "show", WHEEL))
    assert f"before: {PULL}" in lines
    assert "before: of Gaggia Classica" in lines


def test_a_change_needs_a_why_the_persons_word_and_something_to_change(linked: World) -> None:
    stood = kept(linked)
    argv = ("element_takes_after_change", WHEEL, LEVER)
    with pytest.raises(SystemExit) as stopped:
        linked.run(*argv, "--take", "One pull", DECIDED)
    assert stopped.value.code == 2
    assert linked.run(*argv, "--take", "One pull", *WHY).code == 3
    assert linked.run(*argv, *WHY, DECIDED).code == 1
    assert "says that already" in changes(linked, *TAKE)
    assert kept(linked) == stood


def test_a_changed_link_keeps_what_the_field_now_says_and_the_question_shows_both(
    linked: World,
) -> None:
    in_part(linked, "how-worked", said_of("It was pushed up by hand.", "lever-manual"))
    asked = linked.run("element_takes_after_change", WHEEL, LEVER, "--take", "One pull", *WHY)
    assert asked.code == 3
    lines = said(asked.out)
    at = lines.index(f"how it was worked or ran, of Brewing lever ({LEVER}):")
    assert lines[at + 1 : at + 5] == [
        "now:",
        "- It was pushed up by hand.  (model not said)  (not reviewed)",
        "before:",
        "- It was pulled down, and a spring drove it back up.  (holds for: Machines with a spring)"
        "  (which model: not asked yet)",
    ]
    assert "- It was pushed up by hand." in changes(linked, "--take", "One pull")
    [link] = kept(linked)
    assert link["said"][0]["how-worked"] == [
        {"words": "It was pushed up by hand.", "models": "not-said"}
    ]
    assert "since you last answered" not in changes(linked, *TAKE), "the change was an answer"


def _another_source(here: World) -> None:
    lever = said_of("A long lever was pulled down.", "lever-manual", GAGGIA)
    in_part(
        here, "how-worked", lever, said_of("A switch was turned.", "e61-manual", SHORT), number=6
    )


def _read_as_another(here: World) -> None:
    """What the switch was of, by the model that took its place."""
    place = side()
    place["used-things"][5]["how-worked"][1]["models"] = [FAEMA]
    lay(here, place)


def _of_another_model(here: World) -> None:
    in_part(here, "went-wrong", said_of("Let go, it flew up.", "repair-notes", LEVERS), number=6)


def _another_order(here: World) -> None:
    place = side()
    del place["used-things"][5]["how-worked"][2]
    place["used-things"][5]["how-worked"].reverse()
    lay(here, place)


@pytest.mark.parametrize(
    "case", [_another_source, _read_as_another, _of_another_model, _another_order]
)
def test_what_no_link_is_compared_by_is_told_as_no_change(
    here: World, case: Callable[[World], None]
) -> None:
    """A source, a model by the one that took its place, and a statement of a model not meant."""
    place = side()
    del place["used-things"][5]["how-worked"][2]
    lay(here, place)
    links(here, WHEEL, MOVED, "--models", GAGGIA, FAEMA)
    case(here)
    assert "since you last answered" not in changes(here, "--take", "One pull", thing=MOVED)
    assert kept(here)[0]["take"] == "One pull"


def test_a_link_whose_thing_was_set_aside_may_still_be_changed_and_keeps_nothing_more(
    linked: World,
) -> None:
    ok(linked, "place_set_aside", "--unreviewed", LEVER, *WHY, DECIDED)
    assert errors(linked) == []
    assert "the thing is set aside" in changes(linked, "--take", "One pull")
    [link] = kept(linked)
    assert link["said"] == []
    assert errors(linked) == []
    lines = said(ok(linked, "show", WHEEL))
    assert any(each.startswith(f"Brewing lever ({LEVER}), in general, set aside") for each in lines)


def test_a_dropped_link_stays_with_why_and_a_new_one_may_follow(linked: World) -> None:
    stood = kept(linked)[0]
    argv = ("element_takes_after_drop", WHEEL, LEVER)
    asked = linked.run(*argv, *WHY)
    assert (asked.code, kept(linked)) == (3, [stood])
    assert PULL in asked.out
    ok(linked, *argv, *WHY, DECIDED)
    [link] = kept(linked)
    assert link["states"][-1].items() >= {"state": "dropped", "why": WHY[1]}.items()
    assert {**link, "states": stood["states"]} == stood
    for command, more in (("drop", ()), ("change", ("--take", "One pull"))):
        done = linked.run(f"element_takes_after_{command}", WHEEL, LEVER, *more, *WHY, DECIDED)
        assert done.code == 1
        assert "does not take after" in done.err
    assert "takes after: nothing" in said(ok(linked, "show", WHEEL))
    assert WHEEL not in ok(linked, "show", LEVER)
    links(linked, WHEEL, LEVER)
    assert len(kept(linked)) == 2
    assert errors(linked) == []


# --- told from both ends --------------------------------------------------------------------------


def test_show_tells_a_link_from_the_element_the_thing_and_the_file(here: World) -> None:
    links(here, WHEEL, LEVER, "--models", GAGGIA)
    element = said(ok(here, "show", WHEEL))
    assert "takes after:" in element
    at = element.index("takes after:")
    assert element[at + 1 : at + 3] == [
        f"Brewing lever ({LEVER}), of Gaggia Classica",
        f"what to take: {PULL}",
    ]
    assert element[at + 3].startswith(f"written on the word of: {pd.PERSON}, 2026-12-11T")
    thing = said(ok(here, "show", LEVER))
    at = thing.index("what takes after it:")
    assert thing[at + 1] == f"{WHEEL}, of Gaggia Classica: {PULL}"
    whole = said(ok(here, "show", FILE_ID))
    assert f"{WHEEL} takes after Brewing lever ({LEVER}), of Gaggia Classica" in whole
    assert "- Let go too early, it flew up.  (which model: not asked yet)" in whole
    assert "what takes after it:" not in ok(here, "show", MOVED)


# --- the element changes, and the file stays true -------------------------------------------------


def test_a_rename_a_move_a_mark_and_a_retirement_leave_the_file_as_it_is(linked: World) -> None:
    stood = links_file(linked).read_bytes()
    renamed = f"{PRODUCT}--el-001-drink-wheel"
    ok(linked, "element_rename", WHEEL, "--name", "drink-wheel", *WHY, DECIDED)
    assert f"{renamed}, in general: {PULL}" in said(ok(linked, "show", LEVER))
    assert f"what to take: {PULL}" in said(ok(linked, "show", WHEEL)), "an earlier name leads there"
    ok(linked, "element_move", renamed, "--container", NOTE, *WHY, DECIDED)
    ok(linked, "element_mark", renamed, "scene", *WHY, DECIDED)
    ok(linked, "element_retire", renamed, *WHY, DECIDED)
    assert links_file(linked).read_bytes() == stood
    assert errors(linked) == []


def test_no_sketch_needs_a_look_for_a_link(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A saved sketch of a rider, who takes after a thing, then after it no longer."""
    monkeypatch.setattr(pd.LIB["browser"], "KNOWN", ())
    here = product(tmp_path, monkeypatch, CONTAINED)
    with_a_page_to_save(here)
    with_its_page_saved(here)
    place = {**hall(), "id": f"{SKETCHED}--fp-001-village-hall"}
    for thing in place["used-things"]:
        del thing["purpose"]
    lay(here, place)
    rider, turn = f"{SKETCHED}--el-001-{CONTAINED[0][0]}", f"{place['id']}--ut-002"
    fingerprint = pd.LIB["fingerprint"]
    data = pd.LIB["model"].read(here.root, pd.LOCATION).element(rider).data
    taken = [fingerprint.of_record(each, data) for each in ("element-words", "element-place")]
    links(here, rider, turn)
    ok(here, "element_takes_after_change", rider, turn, "--take", "One leads", *WHY, DECIDED)
    ok(here, "element_takes_after_drop", rider, turn, *WHY, DECIDED)
    file_id = f"{SKETCHED}--takes-after"
    [link] = pd.kept(here, f"{pd.LOCATION}/products/{SKETCHED}/{file_id}.yaml")["links"]
    assert [each["state"] for each in link["states"]] == ["active", "dropped"]
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    data = held.element(rider).data
    assert taken == [
        fingerprint.of_record(each, data) for each in ("element-words", "element-place")
    ]
    assert not [label for label, _ in pd.check_findings(here) if label == "look"]


def test_a_product_split_off_takes_no_link_and_keeps_the_things_name(linked: World) -> None:
    done = ok(
        linked,
        *("shaping_variation_new", PRODUCT, "--slug", "at-home"),
        *("--idea", "A machine for one kitchen", DECIDED),
    )
    ok(
        linked,
        *("shaping_variation_split_off", done.split("`")[1], "--product", "kitchen"),
        *(*WHY, DECIDED),
    )
    copies = linked.root / pd.LOCATION / "products/kitchen"
    assert list(copies.glob("kitchen--el-001-*.yaml"))
    [file] = copies.rglob("*takes-after*")
    told = file.read_text(encoding="utf-8")
    assert "links:" not in told
    assert "used-thing" not in told
    assert "name: Brewing lever" in told
    assert len(kept(linked)) == 1


# --- the check ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("key", "value", "label", "at"),
    [
        ("element", 9, "refers", "element"),
        ("used-thing", f"{PLACE}--ut-099", "refers", "used-thing"),
        ("used-thing", "teahouse--fp-001-the-bar--ut-001", "product", "used-thing"),
        ("models", [GAGGIA, f"{PRODUCT}--mo-099-lost"], "refers", "models/1"),
        ("models", ["teahouse--mo-001-urn"], "product", "models/0"),
    ],
    ids=["an-element", "a-thing", "another-products-thing", "a-model", "another-products-model"],
)
def test_the_check_finds_a_link_that_names_what_the_product_does_not_hold(
    linked: World, key: str, value: object, label: str, at: str
) -> None:
    data = pd.kept(linked, FILE)
    data["links"][0][key] = value
    write(linked.root, FILE, data)
    assert errors(linked) == [(label, f"{FILE}#/links/0/{at}")]


def test_the_check_finds_two_links_of_one_element_to_one_thing_and_a_drop_mends_it(
    linked: World,
) -> None:
    data = pd.kept(linked, FILE)
    data["links"].append(dict(data["links"][0]))
    write(linked.root, FILE, data)
    assert errors(linked) == [("takes-after", f"{FILE}#/links/1/used-thing")]
    ok(linked, "element_takes_after_drop", WHEEL, LEVER, *WHY, DECIDED)
    assert errors(linked) == []


def test_a_link_file_outside_its_products_folder_is_found(linked: World) -> None:
    data = pd.kept(linked, FILE)
    links_file(linked).unlink()
    strayed = f"{pd.LOCATION}/products/teahouse/{FILE_ID}.yaml"
    write(linked.root, strayed, data)
    assert ("product", strayed) in errors(linked)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("element", 0),
        ("element", f"[element:{WHEEL}]"),
        ("models", []),
        ("take", " "),
        ("states", []),
        ("states", [{"state": "dropped", "by": pd.PERSON, "at": "2026-12-13T10:00:00+01:00"}]),
        ("said", [{"used-thing": LEVER, "purpose": []}]),
        ("said", [{"used-thing": LEVER, "purpose": [{"words": "x", "sources": ["lever-manual"]}]}]),
        ("history", [{"changed": ["said"], "why": "x", "by": "x", "at": "2026-12-13T10:00:00Z"}]),
    ],
)
def test_the_schema_refuses_what_a_link_may_not_hold(linked: World, key: str, value: Any) -> None:
    data = pd.kept(linked, FILE)
    data["links"][0][key] = value
    write(linked.root, FILE, data)
    found = [(label, place.partition("#")[0]) for label, place in errors(linked)]
    assert ("data", FILE) in found


# --- a gap filled ---------------------------------------------------------------------------------


def _kept_of(here: World, thing: str, part: str) -> list[str]:
    [link] = kept(here)
    [held] = [each for each in link["said"] if each["used-thing"] == thing]
    return [each["words"] for each in held.get(part, [])]


def test_a_statement_that_fills_an_empty_part_is_taken_in_by_the_write_that_brings_it(
    linked: World,
) -> None:
    repo = GitRepo.init(linked.root)
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", "all of it")
    click = said_of("It came to rest with a click.", "lever-manual")
    out = in_part(linked, "showed-effect", click)
    assert _kept_of(linked, LEVER, "showed-effect") == [click["words"]]
    assert f"{WHEEL}, after Brewing lever" in out
    assert f"`{FILE}` changed with `{PLACE_FILE}`." in out
    assert f"To commit together, in one commit: `{PLACE_FILE}`, `{FILE}`." in said(out)
    assert "since you last answered" not in changes(linked, "--take", "One pull")
    assert errors(linked) == []


def test_a_statement_that_joins_or_replaces_one_is_not_taken_in(linked: World) -> None:
    stood = links_file(linked).read_bytes()
    first = {"words": "Let go too early, it flew up.", "sources": ["repair-notes"]}
    in_part(linked, "went-wrong", first, said_of("It stuck.", "repair-notes"))
    in_part(linked, "purpose", said_of("It let the water in.", "lever-manual"))
    assert links_file(linked).read_bytes() == stood


def test_a_gap_of_a_piece_at_another_place_is_filled_too(here: World) -> None:
    place = till()
    del place["used-things"][0]["went-wrong"]
    lay(here, place)
    links(here, WHEEL, PRESSING)
    lost = said_of("It lost its water.", "e61-manual", FAEMA)
    written(here, TILL, {"used-things": [{"number": 1, "went-wrong": [lost]}]})
    assert _kept_of(here, PUMP, "went-wrong") == [lost["words"]]


def test_a_part_that_says_nothing_of_the_models_meant_is_a_gap_for_the_link(here: World) -> None:
    """The part holds what another model did, which the link is not compared by."""
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    stood = said_of("The switch clicked.", "switch-leaflet", SWITCH)
    rose = said_of("The lever rose.", "gaggia-page", GAGGIA)
    lamp = said_of("A lamp went on.", "e61-manual", FAEMA)
    in_part(here, "showed-effect", stood, rose, lamp, number=6)
    assert _kept_of(here, MOVED, "showed-effect") == [stood["words"], rose["words"]]
    again = said_of("The cup filled.", "gaggia-page", GAGGIA)
    in_part(here, "showed-effect", stood, rose, again, number=6)
    assert _kept_of(here, MOVED, "showed-effect") == [stood["words"], rose["words"]], "it joined"


def test_a_dropped_link_takes_nothing_in(linked: World) -> None:
    ok(linked, "element_takes_after_drop", WHEEL, LEVER, *WHY, DECIDED)
    stood = links_file(linked).read_bytes()
    assert FILE not in in_part(linked, "showed-effect", said_of("It clicked.", "lever-manual"))
    assert links_file(linked).read_bytes() == stood


def test_the_place_its_review_and_the_links_are_written_together_or_not_at_all(
    linked: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    draft = {"number": 1, "showed-effect": [said_of("It clicked.", "lever-manual")]}
    ok(linked, "place_draft", PLACE, given=json.dumps({"used-things": [draft]}))
    links_file(linked)
    stood = {rel: (linked.root / rel).read_bytes() for rel in (FILE, PLACE_FILE)}
    writes = pd.LIB["writes"]
    review = PLACE_FILE.replace(".yaml", ".fact-review.yaml")
    whole, wrote = writes.write_whole, []

    def failing(path: Path, data: bytes) -> None:
        wrote.append(path.name)
        if len(wrote) == 3:
            raise OSError("the disk is full")
        whole(path, data)

    monkeypatch.setattr(writes, "write_whole", failing)
    assert linked.run("place_write", "--unreviewed", PLACE, DECIDED).code == 1
    assert sorted(wrote[:3]) == sorted(Path(rel).name for rel in (*stood, review))
    assert not (linked.root / review).exists()
    assert {rel: (linked.root / rel).read_bytes() for rel in stood} == stood


# --- before something is set aside ----------------------------------------------------------------


def test_what_is_set_aside_names_the_elements_that_still_take_after_it(here: World) -> None:
    links(here, WHEEL, PUMP, "--models", FAEMA)
    still = f"{WHEEL} still takes after The pump (`{PUMP}`), until you drop that link."
    assert still in here.run("place_set_aside", "--unreviewed", PUMP, *WHY).out
    assert still in here.run("place_set_aside", "--unreviewed", TILL, *WHY).out
    aside = {"models": [{"id": FAEMA, "set-aside": {"why": "It was one machine alone"}}]}
    out = ok(here, "models_draft", PRODUCT, given=json.dumps(aside))
    assert f"{WHEEL}, which takes after The pump ({PUMP}), of Faema E61" in said(out)


# --- committed no earlier than what it names ------------------------------------------------------


def test_the_file_of_links_says_in_one_list_what_it_is_committed_with(here: World) -> None:
    repo = GitRepo.init(here.root)
    repo.git("add", PLACE_FILE)
    repo.git("commit", "-q", "-m", "the barista's side")
    lines = said(links(here, WHEEL, PRESSING, "--models", FAEMA))
    [told] = [each for each in lines if "commit" in each]
    listed, _, names = told.partition(f", since `{FILE}` names what no commit holds yet: ")
    together = {FILE, TILL_FILE, LIST_FILE, f"{FOLDER}/{WHEEL}.yaml"}
    assert listed.startswith("To commit together, in one commit: `")
    assert set(listed.partition(": ")[2].replace("`", "").split(", ")) == together
    assert {"The pump", WHEEL, "Faema E61"} <= set(names.removesuffix(".").split("; "))
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", "all of it")
    done = changes(here, "--take", "One pull", thing=PRESSING)
    assert "no commit holds yet" not in done


def test_a_model_nothing_took_the_place_of_leaves_a_link_as_it_is(here: World) -> None:
    listed = models()
    gone = listed["models"][6].pop("states")
    listed["models"][6]["states"] = gone[:1]
    write(here.root, LIST_FILE, listed)
    links(here, WHEEL, MOVED, "--models", UNKNOWN)
    write(here.root, LIST_FILE, models())
    assert errors(here) == []
    assert "of The machine of the old bar" in ok(here, "show", WHEEL)
