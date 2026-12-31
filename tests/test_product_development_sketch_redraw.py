"""product-development's drawing of a sketch again (DEC-007 points 2, 4, 5, 6 and 8; DEC-008 points
4 and 7): the request `pkit product sketch request redraw` writes, what it carries from the one
before it and the numbers it gives, and each refusal; what the check of a page held to it finds in
the views of the version redrawn; and the save of the next version, with every earlier one unchanged
and still held to its own request. No browser is needed: a page is read from its text alone."""

from __future__ import annotations

import re
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_world import DECIDED, World, kept, ok, set_up_once, snapshot
from tests.test_product_development_sketch_check import (
    FOLDER,
    NOTE,
    PAGE,
    PICKER,
    PRODUCT,
    SCREEN,
    WHY,
    drawn,
    product,
    view,
    with_change,
)
from tests.test_product_development_sketch_requests import errors
from tests.test_product_development_sketch_save import (
    CONTAINED,
    DATA,
    HOME,
    REQUEST_FILE,
    SAVED_PAGE,
    SKETCH,
    Killed,
    adds,
    with_a_page_to_save,
    with_its_page_saved,
)

RIDER_ID, SCREEN_ID, PICKER_ID, VAN_ID = (
    f"{PRODUCT}--el-{number:03d}-{name}" for number, (name, _) in enumerate(CONTAINED, 1)
)
POINT = f"{PRODUCT}--sp-001-how-to-book"
AGAIN = f"{PRODUCT}--rq-002-again"
AGAIN_FILE = f"{HOME}/{AGAIN}.yaml"
FIRST_PAGE = f"{HOME}/{SKETCH}/{SKETCH}--v1.html"
CHANGE = ("--change", PICKER_ID, "The soonest slot on top", "vw-001-el-003-a")


@pytest.fixture(autouse=True)
def no_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page is read from its text alone, as where no browser is found."""
    monkeypatch.setattr(pd.LIB["browser"], "KNOWN", ())


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A saved sketch, its first version, of a rider and a booking screen that contains a slot
    picker, with one annotation and one behaviour note."""
    world = product(tmp_path, monkeypatch, CONTAINED)
    with_a_page_to_save(world)
    with_its_page_saved(world)
    return world


def redraws(here: World, *more: str, version: str = "1", slug: str = "again") -> pd.Run:
    """Ask for the sketch to be drawn again on the person's word."""
    words = ("--version", version, "--slug", slug, "--asks", "Show the soonest slot first")
    return here.run("sketch_request_redraw", SKETCH, *words, *more, DECIDED)


@set_up_once
def redrawn(here: World, *more: str, slug: str = "again") -> Any:
    """The request that draws the sketch again, written; its file."""
    done = redraws(here, *more, slug=slug)
    assert done.code == 0, done.err
    [written] = re.findall(rf"{PRODUCT}--rq-\d+-{slug}(?=`)", done.out.splitlines()[0])
    return kept(here, f"{HOME}/{written}.yaml")


@set_up_once
def started(here: World, request: str = AGAIN) -> None:
    ok(here, "sketch_request_record_start", request, "--sketcher", "product-sketcher", DECIDED)


def refused(here: World, *more: str, **given: str) -> str:
    """Why asking for the redraw is refused, with nothing written."""
    before = snapshot(here.root)
    done = redraws(here, *more, **given)
    assert done.code == 1, done.out
    assert snapshot(here.root) == before
    return done.err


# --- a page for the next version ------------------------------------------------------------------

#: The slot picker drawn anew for the second request, and the screen drawn anew around it.
NEW_PICKER = PICKER.replace("vw-001", "vw-002").replace('width="40"', 'width="60"')
NEW_SCREEN = SCREEN.replace("vw-001-el-002", "vw-002-el-002").replace(PICKER, NEW_PICKER)
NEXT_PAGE = PAGE.replace(SCREEN, NEW_SCREEN)
NEXT_BACK = """\
pkit_schema: product-development:sketch-hand-back
schema_version: 1
request: bike-repair--rq-002-again
views:
  vw-002-el-002-a:
    shows: As before, with the new picker
    changed-from: [vw-001-el-002-a]
  vw-002-el-003-a:
    shows: The soonest slot on top
    changed-from: [vw-001-el-003-a]
    undescribed: [A clock]
"""


def found(here: World, page: str, hand_back: str = NEXT_BACK, request: str = AGAIN) -> list[Any]:
    """What the check finds in `page`, drawn for the second request, by its label and message."""
    drawn(here, page, hand_back)
    done = here.run("sketch_check", request, "--from", str(here.root / FOLDER))
    pairs = re.findall(r"^  error +\S+  \[([\w-]+)\]\n    (.*)$", done.out, re.MULTILINE)
    assert done.code == (1 if pairs else 0), done.out + done.err
    return pairs


def saved_again(here: World, page: str = NEXT_PAGE, hand_back: str = NEXT_BACK) -> pd.Run:
    drawn(here, page, hand_back)
    done = adds(here, AGAIN)
    assert done.code == 0, done.out + done.err
    return done


@set_up_once
def with_a_second_version(here: World) -> None:
    """The slot picker changed, and the sketch saved again as its second version."""
    redrawn(here, *CHANGE)
    started(here)
    saved_again(here)


@pytest.fixture
def again(here: World) -> World:
    with_a_second_version(here)
    return here


# --- the request: what it carries, and the numbers it gives ---------------------------------------


def test_a_redraw_is_written_only_on_the_persons_yes_to_all_it_carries(here: World) -> None:
    before = snapshot(here.root)
    words = ("--version", "1", "--slug", "again", "--asks", "Show the soonest slot first")
    more = (*CHANGE, "--annotation", "A stamp", "--note", "The van waits", SCREEN_ID)

    done = here.run("sketch_request_redraw", SKETCH, *words, *more)

    assert done.code == 3 and snapshot(here.root) == before
    for said in (
        f"`{SKETCH}--v1`",
        "Show the soonest slot first",
        "The soonest slot on top",
        "vw-001-el-003-a",
        "annotation 1",
        "A tap here hand",
        'annotation 2, "A stamp"',
        f'behaviour note 1, "{NOTE}"',
        'behaviour note 2, "The van waits"',
        "every other view of that version unchanged",
    ):
        assert said in done.out


def test_a_redraw_carries_the_annotations_and_holds_only_the_notes_it_adds(here: World) -> None:
    more = ("--annotation", "A stamp", "--note", "The van waits", SCREEN_ID)
    data = redrawn(here, *CHANGE, *more)

    assert data["redraws"] == f"[sketch:{SKETCH}]" and data["version"] == 1
    assert data["asks"] == "Show the soonest slot first"
    assert data["elements"] == [f"[element:{RIDER_ID}]", f"[element:{SCREEN_ID}]"]
    assert data["annotations"] == [
        {"number": 1, "words": "A tap here hand"},
        {"number": 2, "words": "A stamp"},
    ]
    assert [(each["number"], each["words"]) for each in data["behaviour-notes"]] == [
        (2, "The van waits")
    ]
    assert data["changed"] == [
        {
            "element": f"[element:{PICKER_ID}]",
            "words": "The soonest slot on top",
            "from": ["vw-001-el-003-a"],
        }
    ]
    assert data["new-style"] is False
    assert not {"kind", "serves", "question", "sketch-slug", "looks"} & set(data)
    assert errors(here) == []


def test_one_dropped_and_one_added_take_no_number_an_earlier_request_used(here: World) -> None:
    given = ("--annotation", "A stamp", "--note", "The van waits", SCREEN_ID)
    redrawn(here, *given, slug="first")
    ok(here, "sketch_request_withdraw", f"{PRODUCT}--rq-002-first", *WHY, DECIDED)

    data = redrawn(here, "--drop-annotation", "1", *given, slug="second")

    assert data["annotations"] == [{"number": 3, "words": "A stamp"}]
    assert [each["number"] for each in data["behaviour-notes"]] == [3]
    assert "draws no annotation 7" in refused(here, "--drop-annotation", "7")


def test_show_and_status_give_all_a_redraw_asks_and_where_its_version_lies(here: World) -> None:
    redrawn(here, *CHANGE, "--note", "The van waits", SCREEN_ID)
    shown = ok(here, "show", AGAIN)
    for said in (
        f"redraws {SKETCH}--v1",
        SAVED_PAGE,
        "How does a rider book?",
        POINT,
        f"1. {NOTE}",
        "2. The van waits",
        "The soonest slot on top  (from vw-001-el-003-a)",
        "style: that version's",
    ):
        assert said in shown
    listed = ok(here, "status")
    assert f"{AGAIN}  a sketch: How does a rider book?" in listed
    assert f"redraws {SKETCH}--v1, asking Show the soonest slot first" in listed
    assert AGAIN in ok(here, "show", PICKER_ID)


# --- the request refused --------------------------------------------------------------------------


def test_a_sketch_set_aside_and_a_version_replaced_are_refused(again: World) -> None:
    assert f"`{SKETCH}--v2`" in refused(again, version="1")
    ok(again, "sketch_set_aside", SKETCH, *WHY, DECIDED)
    assert "is set aside" in refused(again, version="2")


@pytest.mark.parametrize(
    ("given", "named"),
    [
        (("--elements", RIDER_ID), "n1"),
        (("--elements", RIDER_ID, SCREEN_ID, f"{PRODUCT}--el-009-cargo-bike"), "holds no element"),
        (("--note", "The van waits", VAN_ID), "does not bring"),
        (("--change", PICKER_ID, "Larger"), "vw-001-el-003-a`, `vw-001-el-002-a"),
        (("--change", PICKER_ID, "Larger", "vw-001-el-001-a"), "is none of them"),
        (("--change", PICKER_ID, " ", "vw-001-el-003-a"), "no words"),
        (("--change", VAN_ID, "Larger", "vw-001-el-001-a"), "is not among the elements"),
        ((*CHANGE, *CHANGE), "given twice"),
        ((*CHANGE, "--afresh", PICKER_ID), "do one"),
        (("--elements", RIDER_ID, SCREEN_ID, VAN_ID, "--change", VAN_ID, "Red", "x"), "shows no"),
        (("--changes-for", "el-003:words"), "needs no look for `el-003:words`"),
        (("--new-style",), "leave `--new-style` out"),
    ],
)
def test_what_a_redraw_cannot_ask_is_refused(
    here: World, given: tuple[str, ...], named: str
) -> None:
    assert named in refused(here, *given)


def test_a_retired_element_is_refused_until_another_list_leaves_it_out(here: World) -> None:
    ok(here, "element_retire", RIDER_ID, *WHY, DECIDED)
    assert f"`{RIDER_ID}` is retired" in refused(here, "--changes-for", "el-001:place")
    data = redrawn(here, "--changes-for", "el-001:place", "--elements", SCREEN_ID)
    assert data["elements"] == [f"[element:{SCREEN_ID}]"]


def test_a_note_set_aside_no_longer_stands_in_the_way(here: World) -> None:
    drops_the_screen = ("--elements", RIDER_ID)
    said = refused(here, *drops_the_screen)
    assert f"sketch note set-aside {SKETCH}--n1" in said and NOTE in said
    ok(here, "sketch_note_set_aside", f"{SKETCH}--n1", *WHY, DECIDED)
    assert redrawn(here, *drops_the_screen)["elements"] == [f"[element:{RIDER_ID}]"]


# --- the answer to each reason the sketch needs a look --------------------------------------------


@set_up_once
def rewords_the_picker(here: World, how: str = "Lists the soonest first") -> None:
    ok(here, "element_change", PICKER_ID, "--how-it-works", how, *WHY, DECIDED)


def test_a_redraw_answers_each_reason_to_look_or_is_refused(here: World) -> None:
    rewords_the_picker(here)
    said = refused(here)
    assert "`el-003:words`" in said and "--changes-for" in said and "--still-holds" in said
    both = ("--changes-for", "el-003:words", "--still-holds", "el-003:words")
    assert "do one" in refused(here, *both)
    assert "asks for no change of" in refused(here, "--changes-for", "el-003:words")

    held = redrawn(here, "--still-holds", "el-003:words", slug="held")
    [holds] = held["looks"]
    changing = redrawn(here, *CHANGE, "--changes-for", "el-003:words", slug="changing")
    [changes] = changing["looks"]

    assert (holds["of"], holds["number"], holds["answer"]) == ("words", 3, "holds")
    assert {**holds, "answer": "changes"} == changes
    words = pd.LIB["fingerprint"].of_record("element-words", kept(here, f"{HOME}/{PICKER_ID}.yaml"))
    assert holds["stands"] == words.as_data()
    assert errors(here) == []


def test_what_the_sketch_serves_is_answered_by_its_own_name(here: World) -> None:
    ok(here, "shaping_point_set_aside", POINT, *WHY, DECIDED)
    assert f"`{POINT}`" in refused(here)
    [look] = redrawn(here, "--still-holds", "served")["looks"]
    assert look["of"] == "served" and "number" not in look


@pytest.mark.parametrize("how", ["retired", "moved out"])
def test_what_no_new_version_may_show_cannot_be_said_to_hold(here: World, how: str) -> None:
    if how == "retired":
        ok(here, "sketch_note_set_aside", f"{SKETCH}--n1", *WHY, DECIDED)
        ok(here, "element_retire", PICKER_ID, *WHY, DECIDED)
    else:
        ok(here, "element_move", PICKER_ID, "--no-container", *WHY, DECIDED)
    names = ("--elements", RIDER_ID, SCREEN_ID, *([] if how == "retired" else [PICKER_ID]))
    assert "no new version may show it" in refused(here, *names, "--still-holds", "el-003:place")
    [look] = redrawn(here, *names, "--changes-for", "el-003:place")["looks"]
    assert (look["of"], look["answer"]) == ("place", "changes")


def test_one_moved_within_what_shows_it_may_be_said_to_hold(here: World) -> None:
    ok(here, "element_move", RIDER_ID, "--container", VAN_ID, *WHY, DECIDED)
    [look] = redrawn(here, "--still-holds", "el-001:place")["looks"]
    assert look["answer"] == "holds"


def test_a_start_is_refused_where_a_reason_came_after_the_request(here: World) -> None:
    rewords_the_picker(here)
    redrawn(here, *CHANGE, "--changes-for", "el-003:words")
    before = snapshot(here.root)
    start = ("sketch_request_record_start", AGAIN, "--sketcher", "product-sketcher", DECIDED)

    ok(here, "element_change", PICKER_ID, "--how-it-works", "Lists two", *WHY, DECIDED)
    done = here.run(*start)
    assert done.code == 1 and "needs a look for more" in done.err and PICKER_ID in done.err
    assert f"sketch request redraw {SKETCH}" in done.err

    for rel, data in before.items():
        (here.root / rel).write_bytes(data)
    ok(here, "element_change", RIDER_ID, "--purpose", "Waits", *WHY, DECIDED)
    done = here.run(*start)
    assert done.code == 1 and RIDER_ID in done.err and PICKER_ID not in done.err


def test_a_start_is_refused_where_a_note_it_brings_names_what_it_no_longer_does(
    here: World,
) -> None:
    redrawn(here)
    ok(here, "element_move", PICKER_ID, "--no-container", *WHY, DECIDED)
    done = here.run("sketch_request_record_start", AGAIN, "--sketcher", "product-sketcher", DECIDED)
    assert done.code == 1
    assert f"`{PICKER_ID}`, which behaviour note 1 names, is no longer among" in done.err


def test_a_start_is_made_where_each_reason_is_answered(here: World) -> None:
    rewords_the_picker(here)
    redrawn(here, "--still-holds", "el-003:words")
    started(here)
    [start] = kept(here, AGAIN_FILE)["starts"]
    assert start["served"] == kept(here, REQUEST_FILE)["starts"][-1]["served"]


# --- the style ------------------------------------------------------------------------------------


@set_up_once
def with_another_style(here: World) -> None:
    more = ("--section", "Lines", "--words", "Main shapes are 3 units thick.")
    ok(here, "sketch_style_change", PRODUCT, *more, DECIDED)


@pytest.mark.parametrize("new", [False, True])
def test_a_redraw_keeps_the_style_of_its_version_unless_it_asks_for_the_new_one(
    here: World, new: bool
) -> None:
    was = kept(here, DATA)["versions"][0]["style"]
    with_another_style(here)
    data = redrawn(here, *CHANGE, *(["--new-style"] if new else []))
    started(here)
    saved_again(here)
    assert data["new-style"] is new
    [_, version] = kept(here, DATA)["versions"]
    assert (version["style"] == was) is not new


# --- the check of the page ------------------------------------------------------------------------


def asked_again(here: World, *more: str) -> None:
    redrawn(here, *more)
    started(here)


def test_a_page_that_changes_what_was_asked_and_nothing_else_has_nothing_to_mend(
    here: World,
) -> None:
    asked_again(here, *CHANGE)
    assert found(here, NEXT_PAGE) == []


#: The same page, its views those of the version redrawn, with one changed though nobody asked.
MARKS_CHANGED = PAGE.replace('<path d="M0 0H40"/>', '<path d="M0 0H41"/>')


def of_the_first_version(page: str = PAGE) -> tuple[str, str]:
    """`page`, which draws no new view, and a hand-back that so tells of none."""
    return page, NEXT_BACK[: NEXT_BACK.index("views:")]


def test_a_view_nobody_asked_to_change_stands_unchanged_wherever_it_is_placed(here: World) -> None:
    asked_again(here)
    moved = with_change("translate(100 200) scale(.9)", "translate(400 100)")
    assert found(here, *of_the_first_version(moved)) == []
    [(label, said)] = found(here, *of_the_first_version(MARKS_CHANGED))
    assert label == "redrawn" and "`vw-001-el-001-a`" in said and "version 1" in said
    changed_style = PAGE.replace("rotate(2deg)", "rotate(3deg)")
    assert [label for label, _ in found(here, *of_the_first_version(changed_style))] == ["redrawn"]


def test_a_view_drawn_anew_or_left_out_though_nobody_asked_is_found(here: World) -> None:
    asked_again(here)
    anew = found(here, NEXT_PAGE)
    assert [label for label, _ in anew] == ["redrawn", "redrawn"]
    assert "draws `el-002-booking-screen` anew" in anew[0][1]
    rider = PAGE[PAGE.index('<g data-part="stranded-rider"') : PAGE.index('<g data-part="booking')]
    named = [said for _, said in found(here, *of_the_first_version(PAGE.replace(rider, "")))]
    assert any("leaves out" in said and "vw-001-el-001-a" in said for said in named)


def test_a_view_that_shows_what_is_asked_changed_is_not_carried(here: World) -> None:
    asked_again(here, *CHANGE)
    carried = [said for _, said in found(here, *of_the_first_version())]
    assert len(carried) == 2 and all("asks to be drawn anew" in said for said in carried)
    around = PAGE.replace(PICKER, NEW_PICKER)
    told = NEXT_BACK.replace("  vw-002-el-002-a:\n", "").replace(
        "    shows: As before, with the new picker\n    changed-from: [vw-001-el-002-a]\n", ""
    )
    [(_, said)] = found(here, around, told)
    assert "`vw-001-el-002-a`" in said and "asks to be drawn anew" in said


def test_what_stood_only_inside_a_view_drawn_anew_is_carried_in_it_or_goes_with_it(
    here: World,
) -> None:
    ok(here, "sketch_note_set_aside", f"{SKETCH}--n1", *WHY, DECIDED)
    asked_again(here, "--change", SCREEN_ID, "A wider screen", "vw-001-el-002-a")
    told = NEXT_BACK[: NEXT_BACK.index("  vw-002-el-003-a:")]
    page = re.sub(r'<g data-note="1".*?</g>', "", PAGE, flags=re.DOTALL)
    screen = SCREEN.replace("vw-001-el-002", "vw-002-el-002")
    assert found(here, page.replace(SCREEN, screen), told) == []
    part = re.search(r'<g data-part="slot-picker".*?</svg></g>', screen, re.DOTALL)
    assert part is not None
    label = re.compile(r"<g data-label.*?</g>")
    without = label.sub("", page.replace(SCREEN, screen.replace(part[0], "")))
    assert found(here, without, told) == []
    [(_, said)] = found(here, page.replace(SCREEN, NEW_SCREEN))
    assert "draws `el-003-slot-picker` anew" in said


def test_a_view_of_neither_this_request_nor_the_version_redrawn_is_found(again: World) -> None:
    more = ("--change", PICKER_ID, "Bigger", "vw-002-el-003-a")
    words = ("--version", "2", "--slug", "third", "--asks", "Bigger")
    ok(again, "sketch_request_redraw", SKETCH, *words, *more, DECIDED)
    third = f"{PRODUCT}--rq-003-third"
    started(again, third)
    told = NEXT_BACK.replace("rq-002-again", "rq-003-third")
    labels = [label for label, _ in found(again, PAGE, told[: told.index("views:")], third)]
    assert "view" in labels


def test_an_element_moved_out_of_a_view_bars_it_and_a_new_one_without_it_passes(
    here: World,
) -> None:
    ok(here, "element_move", PICKER_ID, "--no-container", *WHY, DECIDED)
    names = ("--elements", RIDER_ID, SCREEN_ID, PICKER_ID)
    asked_again(here, *names, "--changes-for", "el-003:place")
    [(_, said)] = found(here, *of_the_first_version())
    assert "`vw-001-el-002-a`" in said and "contains no longer" in said
    inside = re.search(r'<g data-part="slot-picker".*?</svg></g>', SCREEN, re.DOTALL)
    assert inside is not None
    alone = SCREEN.replace(inside[0], "").replace("vw-001-el-002", "vw-002-el-002")
    page = PAGE.replace(SCREEN, alone).replace("<g data-label", f"{inside[0]}<g data-label")
    assert found(here, page, NEXT_BACK[: NEXT_BACK.index("  vw-002-el-003-a:")]) == []


def test_a_view_that_holds_a_retired_element_is_drawn_anew_without_it(here: World) -> None:
    ok(here, "sketch_note_set_aside", f"{SKETCH}--n1", *WHY, DECIDED)
    ok(here, "element_retire", PICKER_ID, *WHY, DECIDED)
    asked_again(here, "--changes-for", "el-003:place")
    assert any("which is retired" in said for _, said in found(here, *of_the_first_version()))


def test_an_element_asked_changed_is_drawn(here: World) -> None:
    ok(here, "sketch_note_set_aside", f"{SKETCH}--n1", *WHY, DECIDED)
    asked_again(here, *CHANGE)
    page = re.sub(r'<g data-note="1".*?</g>|<g data-label.*?</g>', "", NEXT_PAGE, flags=re.DOTALL)
    inside = re.search(r'<g data-part="slot-picker".*?</svg></g>', NEW_SCREEN, re.DOTALL)
    assert inside is not None
    told = NEXT_BACK[: NEXT_BACK.index("  vw-002-el-003-a:")]
    [(label, said)] = found(here, page.replace(inside[0], ""), told)
    assert label == "redrawn" and "no part shows it" in said


def test_a_note_missing_and_one_set_aside_are_found(here: World) -> None:
    asked_again(here, *CHANGE)
    without = re.sub(r'<g data-note="1".*?</g>', "", NEXT_PAGE, flags=re.DOTALL)
    [(_, said)] = found(here, without)
    assert "note 1" in said and "does not draw it" in said
    ok(here, "sketch_note_set_aside", f"{SKETCH}--n1", *WHY, DECIDED)
    [(_, said)] = found(here, NEXT_PAGE)
    assert "you set it aside" in said


def test_the_hand_back_tells_of_new_views_alone(here: World) -> None:
    asked_again(here, *CHANGE)
    told = NEXT_BACK + "  vw-001-el-001-a: {shows: The rider}\n"
    [(label, said)] = found(here, NEXT_PAGE, told)
    assert label == "hand-back" and "keeps the words it was saved with" in said


def test_a_part_keeps_the_name_it_was_first_drawn_under_across_a_rename(here: World) -> None:
    ok(here, "element_rename", PICKER_ID, "--name", "time-picker", *WHY, DECIDED)
    ok(here, "element_rename", RIDER_ID, "--name", "waiting-rider", *WHY, DECIDED)
    asked_again(here, "--change", f"{PRODUCT}--el-003-time-picker", "Larger", "vw-001-el-003-a")
    page = NEXT_PAGE.replace("el-003-slot-picker", "el-003-time-picker")
    page = page.replace("el-001-stranded-rider", "el-001-waiting-rider")
    page = page.replace("<tspan>Slot </tspan>", "<tspan>Time </tspan>")
    assert found(here, page) == []
    renamed = page.replace('data-part="stranded-rider"', 'data-part="waiting-rider"')
    [(label, said)] = found(here, renamed)
    assert label == "name" and "first drawn under, `stranded-rider`" in said

    saved_again(here, page)
    [first, second] = kept(here, DATA)["versions"]
    assert [each["name"] for each in first["parts"]] == [each["name"] for each in second["parts"]]
    assert errors(here) == []


def test_a_carried_view_keeps_the_names_it_was_drawn_with(here: World) -> None:
    ok(here, "element_rename", PICKER_ID, "--name", "time-picker", *WHY, DECIDED)
    asked_again(here)
    page = PAGE.replace("<tspan>Slot </tspan>", "<tspan>Time </tspan>")
    label = 'data-label data-element="el-003-slot-picker"'
    page = page.replace(label, label.replace("slot", "time"))
    page = page.replace("booking-screen el-003-slot", "booking-screen el-003-time")
    assert found(here, *of_the_first_version(page)) == []
    saved_again(here, *of_the_first_version(page))
    assert errors(here) == []


# --- the save of the next version -----------------------------------------------------------------


def test_a_save_adds_a_version_and_leaves_the_earlier_one_as_it_was(here: World) -> None:
    first_page = (here.root / SAVED_PAGE).read_bytes()
    [first] = kept(here, DATA)["versions"]
    redrawn(here, *CHANGE)
    started(here)

    done = saved_again(here)

    assert f"version 2 of the sketch `{SKETCH}`" in done.out
    assert (here.root / FIRST_PAGE).read_bytes() == first_page
    assert (here.root / SAVED_PAGE).read_bytes() != first_page
    data = kept(here, DATA)
    assert data["versions"][0] == first
    second = data["versions"][1]
    assert (second["number"], second["request"]) == (2, f"[sketch-request:{AGAIN}]")
    assert second["views"] == {
        "vw-001-el-001-a": first["views"]["vw-001-el-001-a"],
        "vw-002-el-002-a": {
            "shows": "As before, with the new picker",
            "changed-from": ["vw-001-el-002-a"],
        },
        "vw-002-el-003-a": {
            "shows": "The soonest slot on top",
            "changed-from": ["vw-001-el-003-a"],
            "undescribed": ["A clock"],
        },
    }
    state = kept(here, AGAIN_FILE)["states"][-1]
    assert (state["state"], state["sketch"], state["version"]) == (
        *("fulfilled", f"[sketch:{SKETCH}]"),
        2,
    )
    assert not (here.root / FOLDER).exists()
    assert errors(here) == []
    shown = ok(here, "show", SKETCH)
    for said in (f"{SKETCH}--v1", f"{SKETCH}--v2", FIRST_PAGE, SAVED_PAGE, "changed from vw-001"):
        assert said in shown


def test_a_new_version_rests_on_what_its_sketcher_was_started_on(here: World) -> None:
    rewords_the_picker(here)
    asked_again(here, *CHANGE, "--changes-for", "el-003:words")
    brought = {
        each["number"]: each["fingerprints"]
        for each in kept(here, AGAIN_FILE)["starts"][-1]["brought"]
    }
    rewords_the_picker(here, "Lists every slot")
    saved_again(here)
    rests = kept(here, DATA)["rests-on"]["elements"]
    assert rests == [{"number": each, "fingerprints": brought[each]} for each in (1, 2, 3)]
    assert "needs a look: `el-003:words`" in ok(here, "show", SKETCH)


def test_a_save_is_refused_once_the_sketch_has_a_version_since_or_is_set_aside(
    here: World,
) -> None:
    redrawn(here, *CHANGE)
    started(here)
    redrawn(here, *CHANGE, slug="too")
    too = f"{PRODUCT}--rq-003-too"
    started(here, too)
    ok(here, "sketch_set_aside", SKETCH, *WHY, DECIDED)
    drawn(here, NEXT_PAGE, NEXT_BACK)
    before = snapshot(here.root)
    done = adds(here, AGAIN)
    assert done.code == 1 and "is set aside" in done.err and snapshot(here.root) == before
    ok(here, "sketch_take_up", SKETCH, *WHY, DECIDED)
    saved_again(here)

    third = NEXT_PAGE.replace("vw-002", "vw-003")
    told = NEXT_BACK.replace("vw-002", "vw-003").replace("rq-002-again", "rq-003-too")
    drawn(here, third, told)
    before = snapshot(here.root)
    done = adds(here, too)
    assert done.code == 1 and "has version 2, and this redraws version 1" in done.err
    assert snapshot(here.root) == before
    done = here.run("sketch_request_record_start", too, "--sketcher", "another", DECIDED)
    assert done.code == 1 and "has version 2" in done.err


@pytest.mark.parametrize("ending", [f"{SKETCH}--v1.html", f"{SKETCH}.html", f"{SKETCH}.yaml"])
@pytest.mark.parametrize("ends", ["by an error", "by a kill"])
def test_a_save_of_the_next_version_cut_short_anywhere_loses_no_page(
    here: World, monkeypatch: pytest.MonkeyPatch, ending: str, ends: str
) -> None:
    redrawn(here, *CHANGE)
    started(here)
    drawn(here, NEXT_PAGE, NEXT_BACK)
    first_page = (here.root / SAVED_PAGE).read_bytes()
    before = snapshot(here.root)
    writes = pd.LIB["writes"]
    real = writes.write_whole

    def write(path: Path, data: bytes) -> None:
        if path.name == ending and ends == "by a kill":
            raise Killed
        if path.name == ending:
            raise OSError("the disk is full")
        real(path, data)

    monkeypatch.setattr(writes, "write_whole", write)
    if ends == "by an error":
        assert "disk is full" in adds(here, AGAIN).err
        assert snapshot(here.root) == before
        return
    with pytest.raises(Killed):
        adds(here, AGAIN)
    monkeypatch.undo()
    monkeypatch.setattr(pd.LIB["browser"], "KNOWN", ())
    here.pkit = route_pkit(monkeypatch, pd.LIB["backbone"])
    left = [place for label, place in errors(here) if label == "sketch-page"]
    assert left == ([SAVED_PAGE] if ending.endswith(".yaml") else [])

    done = adds(here, AGAIN)

    assert done.code == 0, done.out + done.err
    assert (here.root / FIRST_PAGE).read_bytes() == first_page
    assert len(kept(here, DATA)["versions"]) == 2
    assert errors(here) == []


def test_a_save_cut_short_before_the_request_is_marked_is_finished(here: World) -> None:
    with_a_second_version(here)
    data = kept(here, AGAIN_FILE)
    assert data["states"].pop()["state"] == "fulfilled"
    pd.write(here.root, AGAIN_FILE, data)
    drawn(here, NEXT_PAGE, NEXT_BACK)
    done = adds(here, AGAIN)
    assert done.code == 0 and "nothing twice" in done.out, done.err
    assert kept(here, AGAIN_FILE)["states"][-1]["version"] == 2
    assert not (here.root / FOLDER).exists()


def test_a_withdrawn_requests_note_is_drawn_by_no_later_version(here: World) -> None:
    redrawn(here, *CHANGE, "--note", "The van waits", SCREEN_ID, slug="first")
    ok(here, "sketch_request_withdraw", f"{PRODUCT}--rq-002-first", *WHY, DECIDED)
    redrawn(here, *CHANGE, slug="second")
    request = f"{PRODUCT}--rq-003-second"
    started(here, request)
    page = NEXT_PAGE.replace("vw-002", "vw-003")
    told = NEXT_BACK.replace("vw-002", "vw-003").replace("rq-002-again", "rq-003-second")
    assert found(here, page, told, request) == []


# --- a storyboard ---------------------------------------------------------------------------------


def board_page(request: str, riders: tuple[str, str], van: str) -> tuple[str, str]:
    """A storyboard of a rider in two frames and a van in the second, each by the view whose code is
    given, and the hand-back for `request`, which tells of the views drawn for it."""

    def shown(element: str, name: str, code: str) -> str:
        drawing = view(code, f'<path class="{code}-line" d="M0 9H40"/>')
        return f'<g data-part="{name}" data-element="{element}">{drawing}</g>'

    first, second = (shown("el-001-stranded-rider", "stranded-rider", each) for each in riders)
    inside = "".join(
        f'<g data-frame="{number}"><text data-caption>Then</text>{held}</g>'
        for number, held in enumerate((first, second + shown("el-004-van", "van", van)), 1)
    )
    number = request.split("--rq-")[1][:3]
    new = dict.fromkeys(each for each in (*riders, van) if each.startswith(f"vw-{number}"))
    return (
        "<!DOCTYPE html>\n<html>\n<head><title>A call</title></head>\n<body>\n"
        f'<svg data-drawing viewBox="0 0 1600 900">{inside}</svg>\n</body>\n</html>\n',
        "pkit_schema: product-development:sketch-hand-back\nschema_version: 1\n"
        f"request: {request}\nviews:\n" + "".join(f"  {each}: {{shows: It}}\n" for each in new),
    )


def test_a_storyboard_is_drawn_again_in_every_frame_and_stays_one(here: World) -> None:
    words = ("--slug", "call", "--kind", "storyboard", "--serves", PRODUCT, "--question", "How?")
    ok(
        here,
        "sketch_request_new",
        PRODUCT,
        *words,
        *pd.AN_IDEA,
        "--elements",
        RIDER_ID,
        VAN_ID,
        DECIDED,
    )
    first, second = f"{PRODUCT}--rq-002-call", f"{PRODUCT}--rq-003-again"
    started(here, first)
    drawn(here, *board_page(first, ("vw-002-el-001-a", "vw-002-el-001-a"), "vw-002-el-004-a"))
    done = adds(here, first)
    assert done.code == 0, done.out + done.err
    board = f"{PRODUCT}--sb-001-call"
    change = ("--change", RIDER_ID, "A helmet on", "vw-002-el-001-a")
    asks = ("--version", "1", "--slug", "again", "--asks", "Give the rider a helmet")
    ok(here, "sketch_request_redraw", board, *asks, *change, DECIDED)
    started(here, second)

    half = board_page(second, ("vw-003-el-001-a", "vw-002-el-001-a"), "vw-002-el-004-a")
    [(label, said)] = found(here, *half, second)
    assert label == "redrawn" and "`f2--stranded-rider`" in said
    whole = board_page(second, ("vw-003-el-001-a", "vw-003-el-001-a"), "vw-002-el-004-a")
    drawn(here, *whole)
    done = adds(here, second)

    assert done.code == 0, done.out + done.err
    data = kept(here, f"{HOME}/{board}/{board}.yaml")
    assert [each["frame"] for each in data["versions"][1]["parts"]] == [1, 2, 2]
    assert f"{board}  a storyboard" in ok(here, "show", board)
    assert errors(here) == []


# --- an earlier version, held to its own request --------------------------------------------------


def test_an_earlier_version_is_held_to_what_it_was_asked_whatever_came_since(again: World) -> None:
    ok(again, "sketch_note_set_aside", f"{SKETCH}--n1", *WHY, DECIDED)
    ok(again, "element_rename", PICKER_ID, "--name", "time-picker", *WHY, DECIDED)
    ok(again, "element_retire", RIDER_ID, *WHY, DECIDED)
    assert errors(again) == []
    page = again.root / FIRST_PAGE
    text = page.read_text(encoding="utf-8")
    page.write_text(text.replace("choosing a slot </tspan>", "picking </tspan>"), encoding="utf-8")
    assert errors(again) == [("sketch-page", _line_of(FIRST_PAGE, again))]


def _line_of(rel: str, here: World) -> str:
    lines = (here.root / rel).read_text(encoding="utf-8").splitlines()
    return f"{rel}:{next(n for n, line in enumerate(lines, 1) if 'data-note=' in line)}"


def test_a_version_is_held_to_the_start_it_was_drawn_from_not_a_later_one(here: World) -> None:
    data = kept(here, REQUEST_FILE)
    later = {**data["starts"][-1], "at": "2027-01-01T09:00:00+01:00"}
    later["brought"] = later["brought"][:1]
    pd.write(here.root, REQUEST_FILE, {**data, "starts": [*data["starts"], later]})
    assert errors(here) == []


def test_a_part_name_that_shows_two_elements_across_versions_is_found(again: World) -> None:
    data = kept(again, DATA)
    data["versions"][1]["parts"][0]["name"] = "slot-picker"
    pd.write(again.root, DATA, data)
    found_there = [place for label, place in errors(again) if label == "sketch-parts"]
    assert f"{DATA}#/versions/1/parts/0" in found_there


def test_an_earlier_page_that_is_gone_is_found(again: World) -> None:
    (again.root / FIRST_PAGE).unlink()
    assert errors(again) == [("sketch-page", FIRST_PAGE)]
    shutil.copy(again.root / SAVED_PAGE, again.root / FIRST_PAGE)
    assert ("sketch-parts", f"{DATA}#/versions/0/parts") in errors(again)


BREAKS: dict[str, Callable[[Any], Any]] = {
    "a new sketch's question beside a redraw": lambda data: {**data, "question": "How?"},
    "no version": lambda data: {key: data[key] for key in data if key != "version"},
    "an answer to no reason": lambda data: {**data, "looks": [{"of": "words", "answer": "holds"}]},
}


@pytest.mark.parametrize("case", BREAKS)
def test_validation_holds_a_redraws_file_to_its_shape(here: World, case: str) -> None:
    data = redrawn(here, *CHANGE)
    pd.write(here.root, AGAIN_FILE, BREAKS[case](data))
    assert any(label == "data" and AGAIN_FILE in place for label, place in errors(here))


def test_a_rename_reaches_every_element_a_redraw_names(here: World) -> None:
    redrawn(here, *CHANGE, "--afresh", SCREEN_ID)
    ok(here, "element_rename", PICKER_ID, "--name", "time-picker", *WHY, DECIDED)
    ok(here, "element_rename", SCREEN_ID, "--name", "slot-screen", *WHY, DECIDED)
    data = kept(here, AGAIN_FILE)
    assert data["changed"][0]["element"] == f"[element:{PRODUCT}--el-003-time-picker]"
    assert data["afresh"] == [f"[element:{PRODUCT}--el-002-slot-screen]"]
    assert errors(here) == []
