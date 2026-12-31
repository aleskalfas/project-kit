"""product-development's sketch requests (DEC-007 point 5): a request for a new sketch or storyboard
written, withdrawn and given each start of a sketcher only on the person's word; its annotations and
behaviour notes numbered; each refusal made when it is written; a start keeping, by each element's
number, the words and the two fingerprints of every element the request brings, which no rename
makes stale, and the fingerprint of the shaping point or the variation it serves (DEC-008 point 7),
and refused where the page could no longer be saved; `show` and `status`; and the check's findings
(DEC-002 point 11)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_world import (
    DECIDED,
    PERSON,
    PRODUCT,
    World,
    kept,
    ok,
    set_up_once,
    snapshot,
    write,
)

WHY = ("--why", "Riders book by phone.")
RIDER = f"{PRODUCT}--el-001-stranded-rider"
PHONE = f"{PRODUCT}--el-002-rider-phone"
SCREEN = f"{PRODUCT}--el-003-booking-screen"
PICKER = f"{PRODUCT}--el-004-slot-picker"
NOTICE = f"{PRODUCT}--el-005-arrival-notice"
POINT = f"{PRODUCT}--sp-001-how-to-book"
VARIATION = f"{PRODUCT}--va-001-cargo-bike"
REQUEST = f"{PRODUCT}--rq-001-booking-screen"
QUESTION = "How does the rider choose a slot?"
SKETCHER = ("--sketcher", "product-sketcher")


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A product with a rider holding a phone, which holds a booking screen, which holds a slot
    picker, an arrival notice beside them, a shaping point and a variation."""
    world = pd.world(tmp_path, monkeypatch)
    with_what_a_request_names(world)
    return world


@set_up_once
def with_what_a_request_names(world: World) -> None:
    pd.started(world)
    element(world, "stranded-rider", "Needs a repair")
    element(world, "rider-phone", "Shows it", "--container", RIDER)
    element(world, "booking-screen", "Books a mechanic", "--container", PHONE)
    how = ("--how-it-works", "Lists the soonest first")
    element(world, "slot-picker", "Holds the slots", *how, "--container", SCREEN)
    element(world, "arrival-notice", "Says who has come")
    question = ("--slug", "how-to-book", "--question", "How does a rider book?")
    ok(world, "shaping_point_new", PRODUCT, *question, DECIDED)
    idea = ("--slug", "cargo-bike", "--idea", "A mechanic on a cargo bike")
    ok(world, "shaping_variation_new", PRODUCT, *idea, DECIDED)


def element(here: World, name: str, purpose: str, *more: str, product: str = PRODUCT) -> None:
    argv = ("--name", name, "--mark", "scene", "--purpose", purpose, *more, DECIDED)
    ok(here, "element_new", product, *argv)


def asking(
    *elements: str, slug: str = "booking-screen", kind: str = "sketch", serves: str = POINT
) -> tuple[str, ...]:
    """What `sketch request new` is given, drawing `elements`, or the booking screen."""
    words = ("--slug", slug, "--kind", kind, "--serves", serves, "--question", QUESTION)
    return (PRODUCT, *words, *pd.AN_IDEA, "--elements", *(elements or (SCREEN,)))


@set_up_once
def requested(here: World, *more: str, serves: str = POINT) -> Any:
    """Write the request for the booking screen on the person's word; its file."""
    ok(here, "sketch_request_new", *asking(serves=serves), *more, DECIDED)
    return data_of(here, REQUEST)


@set_up_once
def started(here: World) -> Any:
    """Record a start on the request for the booking screen on the person's word; the start."""
    ok(here, "sketch_request_record_start", REQUEST, *SKETCHER, DECIDED)
    return data_of(here, REQUEST)["starts"][-1]


def file_of(record_id: str) -> str:
    return f"{pd.LOCATION}/products/{record_id.split('--', 1)[0]}/{record_id}.yaml"


def data_of(here: World, record_id: str) -> Any:
    return kept(here, file_of(record_id))


def refused(here: World, command: str, *argv: str) -> str:
    """The refusal of a command that must write nothing."""
    before = snapshot(here.root)
    done = here.run(command, *argv)
    assert done.code == 1, (done.out, done.err)
    assert snapshot(here.root) == before
    return done.err


def errors(here: World) -> list[tuple[str, str]]:
    """The check's errors, and what the backbone's data validation finds wrong, as each one's label
    and place."""
    found = [
        *pd.LIB["checks"].check(here.root).findings,
        *pd.LIB["holding"].data_validation(here.root, here.root, pd.LOCATION),
    ]
    return [(f.label, f.location) for f in found if f.severity == "error"]


def standing(here: World, element_id: str) -> dict[str, Any]:
    """The element's two fingerprints, as it now stands."""
    taken, data = pd.LIB["fingerprint"].of_record, data_of(here, element_id)
    return {
        "words": taken("element-words", data).as_data(),
        "place": taken("element-place", data).as_data(),
    }


def served(here: World, record_id: str) -> dict[str, Any]:
    """The fingerprint of the shaping point or the variation as a sketch serving it rests on it,
    as it now stands."""
    kind = "shaping-point" if "--sp-" in record_id else "variation"
    of_record = pd.LIB["fingerprint"].of_record
    return of_record(f"served-{kind}", data_of(here, record_id)).as_data()


# --- written on the person's word ----------------------------------------------------------------


def test_a_request_is_written_only_on_the_persons_yes_to_its_words(here: World) -> None:
    more = (
        *("--annotation", "A tap here hand on the first slot"),
        *("--annotation", "A 20 minutes later stamp"),
        *("--note", "Choosing a slot books it", PICKER),
        *("--note", "The screen says who comes", SCREEN, PICKER),
    )
    before = snapshot(here.root)
    waiting = here.run("sketch_request_new", *asking(), *more)
    assert waiting.code == 3
    assert snapshot(here.root) == before
    for said in (QUESTION, POINT, SCREEN, more[1], more[3], more[5], more[8]):
        assert said in waiting.out

    done = here.run("sketch_request_new", *asking(), *more, terminal=True, answers=[True])

    assert done.code == 0, done.err
    data = data_of(here, REQUEST)
    assert (data["id"], data["kind"], data["sketch-slug"]) == (REQUEST, "sketch", "booking-screen")
    assert data["serves"] == {"shaping-point": f"[shaping-point:{POINT}]"}
    assert data["question"] == QUESTION
    assert data["elements"] == [f"[element:{SCREEN}]"]
    assert data["annotations"] == [
        {"number": 1, "words": more[1]},
        {"number": 2, "words": more[3]},
    ]
    assert data["behaviour-notes"] == [
        {"number": 1, "words": more[5], "elements": [f"[element:{PICKER}]"]},
        {
            "number": 2,
            "words": more[8],
            "elements": [f"[element:{SCREEN}]", f"[element:{PICKER}]"],
        },
    ]
    [opened] = data["states"]
    assert (opened["state"], opened["by"]) == ("open", PERSON)
    assert re.fullmatch(r"2026-12-11T09:00:\d\d\+01:00", opened["at"])
    assert errors(here) == []


def test_a_request_is_numbered_within_its_product_and_named_by_its_slug(here: World) -> None:
    requested(here)
    second = asking(slug="first-call-out", kind="storyboard", serves=VARIATION)
    ok(here, "sketch_request_new", *second, "--sketch-slug", "call-out", DECIDED)
    ok(here, "sketch_request_new", *asking(slug="whole-ride", serves=PRODUCT), DECIDED)

    story = data_of(here, f"{PRODUCT}--rq-002-first-call-out")
    assert (story["kind"], story["sketch-slug"]) == ("storyboard", "call-out")
    assert story["serves"] == {"variation": f"[variation:{VARIATION}]"}
    assert not {"annotations", "behaviour-notes", "starts"} & set(story)
    assert data_of(here, f"{PRODUCT}--rq-003-whole-ride")["serves"] == {"product": PRODUCT}
    assert kept(here, pd.NUMBERING)["highest"][f"{PRODUCT}--rq"] == 3
    assert errors(here) == []


@pytest.mark.parametrize("flag", ["--slug", "--sketch-slug"])
def test_a_slug_of_another_form_is_refused(here: World, flag: str) -> None:
    said = refused(here, "sketch_request_new", *asking(), flag, "Booking screen", DECIDED)
    assert "Booking screen" in said


@pytest.mark.parametrize(
    "serves",
    [f"{PRODUCT}--sp-009-lost", RIDER, "cargo--sp-001-how-heavy", "cargo", "nobody"],
)
def test_a_request_serves_its_own_product_or_what_it_holds(here: World, serves: str) -> None:
    pd.started(here, "cargo")
    question = ("--slug", "how-heavy", "--question", "How heavy?")
    ok(here, "shaping_point_new", "cargo", *question, DECIDED)

    assert serves in refused(here, "sketch_request_new", *asking(serves=serves), DECIDED)


# --- what it may name ----------------------------------------------------------------------------


def test_a_retired_element_and_one_not_held_are_refused(here: World) -> None:
    ok(here, "element_retire", PICKER, *WHY, DECIDED)

    assert "is retired" in refused(here, "sketch_request_new", *asking(PICKER), DECIDED)
    note = ("--note", "Choosing a slot books it", PICKER)
    assert "is retired" in refused(here, "sketch_request_new", *asking(), *note, DECIDED)
    lost = f"{PRODUCT}--el-009-lost-van"
    assert lost in refused(here, "sketch_request_new", *asking(lost), DECIDED)
    assert f"`{PICKER}` (retired)" in here.run("sketch_request_new", *asking()).out
    requested(here)


def test_a_note_names_an_element_the_request_brings(here: World) -> None:
    for outside in (NOTICE, PHONE):
        note = ("--note", "The rider hears of it", PICKER, outside)
        said = refused(here, "sketch_request_new", *asking(), *note, DECIDED)
        assert outside in said and "does not bring" in said
    none = refused(here, "sketch_request_new", *asking(), "--note", "It rings", DECIDED)
    assert "names no element" in none

    note = ("--note", "The rider hears of it", PICKER, NOTICE)
    ok(here, "sketch_request_new", *asking(RIDER, NOTICE), *note, DECIDED)


@pytest.mark.parametrize("given", [("--annotation", " "), ("--note", " ", SCREEN)])
def test_an_annotation_or_a_note_without_words_is_refused(
    here: World, given: tuple[str, ...]
) -> None:
    assert "no words" in refused(here, "sketch_request_new", *asking(), *given, DECIDED)


# --- withdrawn -----------------------------------------------------------------------------------


def test_a_request_is_withdrawn_with_why_and_keeps_its_words(here: World) -> None:
    written = requested(here, "--note", "Choosing a slot books it", PICKER)
    before = snapshot(here.root)
    assert here.run("sketch_request_withdraw", REQUEST, *WHY).code == 3
    assert snapshot(here.root) == before

    ok(here, "sketch_request_withdraw", REQUEST, *WHY, DECIDED)

    data = data_of(here, REQUEST)
    opened, withdrawn = data["states"]
    assert [opened] == written["states"]
    assert {**data, "states": [opened]} == written
    assert (withdrawn["state"], withdrawn["why"], withdrawn["by"]) == ("withdrawn", WHY[1], PERSON)
    assert withdrawn["at"] > opened["at"]
    assert "is withdrawn" in refused(here, "sketch_request_withdraw", REQUEST, *WHY, DECIDED)
    said = refused(here, "sketch_request_record_start", REQUEST, *SKETCHER, DECIDED)
    assert "is withdrawn" in said


# --- a sketcher started on it --------------------------------------------------------------------


def test_a_start_keeps_the_elements_brought_as_they_stood(here: World) -> None:
    requested(here)
    before = snapshot(here.root)
    assert here.run("sketch_request_record_start", REQUEST, *SKETCHER).code == 3
    assert snapshot(here.root) == before

    ok(here, "sketch_request_record_start", REQUEST, *SKETCHER, DECIDED)
    then = [standing(here, SCREEN), standing(here, PICKER)]
    ok(here, "element_change", PICKER, "--purpose", "Holds the times", *WHY, DECIDED)
    ok(here, "element_move", SCREEN, "--container", RIDER, *WHY, DECIDED)
    ok(here, "sketch_request_record_start", REQUEST, "--sketcher", "ink-sketcher", DECIDED)

    first, second = data_of(here, REQUEST)["starts"]
    assert (first["sketcher"], first["by"]) == ("product-sketcher", PERSON)
    assert second["sketcher"] == "ink-sketcher" and second["at"] > first["at"]
    how = "Lists the soonest first"
    assert first["brought"] == [
        {"number": 3, "purpose": "Books a mechanic", "fingerprints": then[0]},
        {
            "number": 4,
            "purpose": "Holds the slots",
            "how-it-works": how,
            "fingerprints": then[1],
        },
    ]
    screen, picker = second["brought"]
    assert picker["purpose"] == "Holds the times"
    assert screen["fingerprints"] == standing(here, SCREEN)
    assert screen["fingerprints"]["words"] == then[0]["words"]
    assert screen["fingerprints"]["place"] != then[0]["place"]
    assert picker["fingerprints"]["words"] != then[1]["words"]
    assert picker["fingerprints"]["place"] == then[1]["place"]
    assert errors(here) == []


def test_a_retirement_changes_an_elements_place_and_not_its_words(here: World) -> None:
    before = standing(here, NOTICE)
    ok(here, "element_retire", NOTICE, *WHY, DECIDED)
    after = standing(here, NOTICE)
    assert after["words"] == before["words"] and after["place"] != before["place"]


def test_a_rename_makes_nothing_a_started_request_keeps_stale(here: World) -> None:
    requested(here, "--note", "Choosing a slot books it", PICKER)
    ok(here, "sketch_request_record_start", REQUEST, *SKETCHER, DECIDED)
    started = data_of(here, REQUEST)["starts"]

    ok(here, "element_rename", SCREEN, "--name", "slot-screen", *WHY, DECIDED)
    ok(here, "element_rename", PHONE, "--name", "booking-phone", *WHY, DECIDED)
    ok(here, "element_rename", PICKER, "--name", "time-picker", *WHY, DECIDED)

    screen, picker = f"{PRODUCT}--el-003-slot-screen", f"{PRODUCT}--el-004-time-picker"
    data = data_of(here, REQUEST)
    assert data["elements"] == [f"[element:{screen}]"]
    assert data["behaviour-notes"][0]["elements"] == [f"[element:{picker}]"]
    assert data["starts"] == started
    assert [each["number"] for each in started[0]["brought"]] == [3, 4]
    assert [each["fingerprints"] for each in started[0]["brought"]] == [
        standing(here, screen),
        standing(here, picker),
    ]
    assert errors(here) == []
    assert not [each for each in pd.check_findings(here) if each[0] == "look"]


@pytest.mark.parametrize(
    ("serves", "aside", "again"),
    [
        (POINT, "shaping_point_set_aside", "shaping_point_reopen"),
        (VARIATION, "shaping_variation_set_aside", "shaping_variation_try_again"),
    ],
)
def test_a_start_keeps_what_the_request_serves_and_whether_it_is_set_aside(
    here: World, serves: str, aside: str, again: str
) -> None:
    requested(here, serves=serves)
    first = started(here)["served"]
    assert first == served(here, serves)

    ok(here, aside, serves, *WHY, DECIDED)
    assert started(here)["served"] == served(here, serves) != first
    ok(here, again, serves, *WHY, DECIDED)
    assert started(here)["served"] == served(here, serves) == first
    assert errors(here) == []


def test_what_a_start_keeps_of_a_shaping_point_stands_when_it_is_settled(here: World) -> None:
    requested(here)
    kept_then = started(here)["served"]
    ok(here, "shaping_point_add", POINT, "--option", "By phone", DECIDED)
    ok(here, "shaping_point_settle", POINT, "--answer", "By phone", *WHY, DECIDED)
    assert served(here, POINT) == kept_then

    other = ("--slug", "how-to-pay", "--question", "How does a rider pay?")
    ok(here, "shaping_point_new", PRODUCT, *other, DECIDED)
    assert served(here, f"{PRODUCT}--sp-002-how-to-pay") != kept_then


def test_a_start_on_a_request_serving_the_product_keeps_no_fingerprint_of_it(here: World) -> None:
    requested(here, serves=PRODUCT)
    assert "served" not in started(here)
    assert errors(here) == []


@pytest.mark.parametrize("set_aside", [False, True])
def test_a_split_makes_nothing_a_start_keeps_of_what_it_serves_stale(
    here: World, set_aside: bool
) -> None:
    second = asking(slug="on-a-bike", serves=VARIATION)
    ok(here, "sketch_request_new", *asking(), DECIDED)
    ok(here, "sketch_request_new", *second, DECIDED)
    if set_aside:
        ok(here, "shaping_variation_set_aside", VARIATION, *WHY, DECIDED)
    on_point = started(here)["served"]
    on_a_bike = f"{PRODUCT}--rq-002-on-a-bike"
    ok(here, "sketch_request_record_start", on_a_bike, *SKETCHER, DECIDED)
    on_variation = data_of(here, on_a_bike)["starts"][-1]["served"]

    ok(here, "shaping_variation_split_off", VARIATION, "--product", "cargo", *WHY, DECIDED)

    assert served(here, VARIATION) == on_variation
    assert served(here, POINT) == on_point
    assert served(here, "cargo--sp-001-how-to-book") == on_point
    assert errors(here) == []


def test_a_start_is_refused_where_an_element_to_draw_was_retired(here: World) -> None:
    ok(here, "sketch_request_new", *asking(SCREEN, NOTICE, RIDER), DECIDED)
    ok(here, "element_retire", SCREEN, *WHY, DECIDED)
    ok(here, "element_retire", NOTICE, *WHY, DECIDED)

    said = refused(here, "sketch_request_record_start", REQUEST, *SKETCHER, DECIDED)

    assert f"`{SCREEN}` is retired" in said and f"`{NOTICE}` is retired" in said
    assert RIDER not in said
    assert f"sketch request withdraw {REQUEST}" in said and "sketch request new" in said


def test_a_start_is_refused_where_a_note_names_an_element_no_longer_brought(here: World) -> None:
    ok(
        here,
        "element_new",
        PRODUCT,
        *("--name", "price-tag", "--mark", "product"),
        *("--purpose", "Says the price", "--container", SCREEN),
        DECIDED,
    )
    tag = f"{PRODUCT}--el-006-price-tag"
    notes = (
        *("--note", "Choosing a slot books it", SCREEN, PICKER),
        *("--note", "The price follows the slot", PICKER, tag),
    )
    requested(here, *notes)
    ok(here, "element_move", PICKER, "--container", PHONE, *WHY, DECIDED)
    ok(here, "element_retire", tag, *WHY, DECIDED)

    said = refused(here, "sketch_request_record_start", REQUEST, *SKETCHER, DECIDED)

    assert f"`{PICKER}`, which behaviour note 1 names, is no longer among" in said
    assert f"`{PICKER}`, which behaviour note 2 names, is no longer among" in said
    assert f"`{tag}`, which behaviour note 2 names, is retired" in said
    assert SCREEN not in said
    assert f"sketch request withdraw {REQUEST}" in said


@pytest.mark.parametrize("lost", [NOTICE, VARIATION])
def test_a_start_is_refused_where_a_file_the_request_names_is_gone(here: World, lost: str) -> None:
    ok(here, "sketch_request_new", *asking(SCREEN, NOTICE, serves=VARIATION), DECIDED)
    (here.root / file_of(lost)).unlink()

    said = refused(here, "sketch_request_record_start", REQUEST, *SKETCHER, DECIDED)
    assert f"`{lost}`" in said


def test_a_start_is_made_where_a_retired_element_lies_deeper_and_no_note_names_it(
    here: World,
) -> None:
    requested(here, "--note", "The rider books here", SCREEN)
    ok(here, "element_retire", PICKER, *WHY, DECIDED)

    assert [each["number"] for each in started(here)["brought"]] == [3, 4]


def test_a_sketchers_name_of_another_form_is_refused(here: World) -> None:
    requested(here)
    argv = (REQUEST, "--sketcher", "The Sketcher", DECIDED)
    assert "The Sketcher" in refused(here, "sketch_request_record_start", *argv)


# --- shown, listed and checked -------------------------------------------------------------------


def test_show_gives_all_a_request_asks_for(here: World) -> None:
    stamp = "A 20 minutes later stamp"
    note = "Choosing a slot books it"
    requested(here, "--annotation", stamp, "--note", note, PICKER)
    ok(here, "sketch_request_record_start", REQUEST, *SKETCHER, DECIDED)

    shown = ok(here, "show", REQUEST)

    for said in (
        f"{REQUEST}  a request for a sketch, open",
        f"serves: {POINT}, How does a rider book?",
        QUESTION,
        f"    {SCREEN}  scene: Books a mechanic",
        f"    {PICKER}  scene: Holds the slots",
        f"1. {stamp}",
        f"1. {note}",
        "product-sketcher",
        f"file: {file_of(REQUEST)}",
    ):
        assert said in shown
    assert RIDER not in shown


def test_show_on_an_element_lists_the_requests_that_name_it(here: World) -> None:
    note = "Choosing a slot books it"
    requested(here, "--note", note, PICKER)
    ok(here, "sketch_request_withdraw", REQUEST, *WHY, DECIDED)
    ok(here, "sketch_request_new", *asking(PICKER, slug="slots-alone"), DECIDED)

    shown = ok(here, "show", PICKER)

    assert f"{REQUEST}  withdrawn: {QUESTION}" in shown
    assert f"behaviour note 1: {note}" in shown
    assert f"{PRODUCT}--rq-002-slots-alone  open: {QUESTION}" in shown
    assert "rq-" not in ok(here, "show", NOTICE)
    assert "slots-alone" not in ok(here, "show", SCREEN)


def test_status_lists_the_open_requests_alone(here: World) -> None:
    assert "sketch request" not in ok(here, "status")
    requested(here)
    ok(here, "sketch_request_new", *asking(slug="second-try"), DECIDED)
    ok(here, "sketch_request_record_start", REQUEST, *SKETCHER, DECIDED)

    status = ok(here, "status")
    listed = {line.split()[0]: line for line in status.splitlines() if "--rq-" in line}
    second = f"{PRODUCT}--rq-002-second-try"
    assert set(listed) == {REQUEST, second}
    assert QUESTION in listed[REQUEST] and POINT in listed[REQUEST]
    assert "product-sketcher started" in listed[REQUEST]
    assert "no sketcher started yet" in listed[second]
    assert second in ok(here, "show", PRODUCT)

    ok(here, "sketch_request_withdraw", REQUEST, *WHY, DECIDED)
    assert REQUEST not in ok(here, "status") and second in ok(here, "status")


@pytest.mark.parametrize(
    ("command", "argv"),
    [
        ("element_retire", (SCREEN,)),
        ("element_retire", (PICKER,)),
        ("element_move", (PICKER, "--no-container")),
    ],
)
def test_an_element_retired_or_moved_makes_an_open_request_no_error(
    here: World, command: str, argv: tuple[str, ...]
) -> None:
    requested(here, "--note", "Choosing a slot books it", PICKER)

    ok(here, command, *argv, *WHY, DECIDED)

    assert errors(here) == []
    assert REQUEST in ok(here, "status")


@pytest.mark.parametrize(
    ("label", "pointer", "change"),
    [
        ("product", "serves/product", {"serves": {"product": "cargo"}}),
        (
            "product",
            "serves/shaping-point",
            {"serves": {"shaping-point": "[shaping-point:cargo--sp-001-how-heavy]"}},
        ),
        ("product", "elements/0", {"elements": ["[element:cargo--el-001-cargo-bike]"]}),
        (
            "product",
            "behaviour-notes/0/elements/0",
            {
                "behaviour-notes": [
                    {
                        "number": 1,
                        "words": "It rolls",
                        "elements": ["[element:cargo--el-001-cargo-bike]"],
                    }
                ]
            },
        ),
        (
            "data",
            "serves/shaping-point",
            {"serves": {"shaping-point": f"[shaping-point:{PRODUCT}--sp-009-lost]"}},
        ),
        ("data", "elements/0", {"elements": [f"[element:{PRODUCT}--el-009-lost-van]"]}),
        ("data", "elements/0", {"elements": [f"[element:{PRODUCT}--el-003-former-name]"]}),
        (
            "data",
            "behaviour-notes/0/elements/0",
            {
                "behaviour-notes": [
                    {
                        "number": 1,
                        "words": "It rolls",
                        "elements": [f"[element:{PRODUCT}--el-009-lost-van]"],
                    }
                ]
            },
        ),
    ],
)
def test_validation_finds_what_a_request_names_wrongly(
    here: World, label: str, pointer: str, change: dict[str, Any]
) -> None:
    pd.started(here, "cargo")
    element(here, "cargo-bike", "Carries parts", product="cargo")
    question = ("--slug", "how-heavy", "--question", "How heavy?")
    ok(here, "shaping_point_new", "cargo", *question, DECIDED)
    data = requested(here)
    assert errors(here) == []

    write(here.root, file_of(REQUEST), {**data, **change})

    assert (label, f"{file_of(REQUEST)}#/{pointer}") in errors(here)


@pytest.mark.parametrize("serves", [POINT, PRODUCT])
def test_validation_holds_a_start_to_what_its_request_serves(here: World, serves: str) -> None:
    requested(here, serves=serves)
    start = started(here)
    data = data_of(here, REQUEST)
    fingerprint = served(here, POINT)
    wrong = {key: value for key, value in start.items() if key != "served"}
    if serves == PRODUCT:
        wrong = {**start, "served": fingerprint}

    write(here.root, file_of(REQUEST), {**data, "starts": [wrong]})

    assert [label for label, _ in errors(here)] == ["data"]


def test_a_request_serving_a_kind_the_location_holds_none_of_is_found(here: World) -> None:
    data = requested(here)
    (here.root / file_of(VARIATION)).unlink()
    serves = {"serves": {"variation": f"[variation:{VARIATION}]"}}
    write(here.root, file_of(REQUEST), {**data, **serves})

    assert ("refers", f"{file_of(REQUEST)}#/serves/variation") in errors(here)


def test_a_requests_file_misnamed_or_misplaced_is_found(here: World) -> None:
    pd.started(here, "cargo")
    data = requested(here)
    (here.root / file_of(REQUEST)).unlink()
    misplaced = f"{pd.LOCATION}/products/cargo/booking.yaml"
    write(here.root, misplaced, data)

    assert {("name", misplaced), ("product", misplaced)} <= set(errors(here))


def test_a_split_leaves_the_requests_with_the_original(here: World) -> None:
    requested(here)
    before = data_of(here, REQUEST)

    ok(here, "shaping_variation_split_off", VARIATION, "--product", "cargo", *WHY, DECIDED)

    assert not [rel for rel in snapshot(here.root) if "cargo--rq" in rel]
    assert data_of(here, REQUEST) == before
    assert errors(here) == []


def test_the_requests_id_pattern_is_the_schemas_own() -> None:
    ids = pd.LIB["ids"]
    text = (pd.CAPABILITY / "schemas/product-shapes.schema.json").read_text(encoding="utf-8")
    kind = getattr(ids, "SKETCH_REQUEST_KIND", "SKETCH_REQUEST_KIND")
    number = f"{kind}-[0-9]{{{ids.DIGITS},}}"
    assert (
        json.loads(text)["$defs"].get("sketch-request-id", {}).get("pattern")
        == f"^{ids.SEGMENT}--{number}-{ids.SEGMENT}$(?!\\n)"
    )
