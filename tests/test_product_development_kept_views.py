"""product-development's kept views (DEC-008 points 1 and 3): what `pkit product view keep` writes
from a sketch's latest version, the drawing as it stands there on a page of its own under the
policy; each refusal, with nothing written; a view retired, taken up again and corrected; its files
following a renamed element and its copy a split, with no byte of its page changed; what the check
finds broken in one (DEC-002 point 11); what `show` says of one and of its element; and the pictures
`pkit product pictures` writes of a sketch or a kept view (point 8). No test but those marked needs
a browser."""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_drawings as pdd
from tests import product_development_world as pd
from tests.product_development_drawings import (
    DIAL,
    DIAL_A,
    DIAL_KEPT,
    FIRST,
    HOME,
    KNOB_A,
    KNOB_KEPT,
    PANEL,
    PANEL_A,
    PANEL_KEPT,
    RIDER,
)
from tests.product_development_world import DECIDED, PERSON, World, kept, ok, set_up_once, snapshot
from tests.test_product_development_browser import real_browser_in
from tests.test_product_development_sketch_check import PRODUCT, WHY
from tests.test_product_development_sketch_requests import errors

browser = pd.LIB["browser"]
KNOWN = browser.KNOWN


@pytest.fixture(autouse=True)
def no_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page is read from its text alone, as where no browser is found."""
    monkeypatch.setattr(browser, "KNOWN", ())


@pytest.fixture
def drawn(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A saved sketch of a panel, whose view holds one of its dial, which holds one of its knob."""
    world = pd.world(tmp_path, monkeypatch)
    pdd.with_a_panel_drawn(world)
    return world


@pytest.fixture
def here(drawn: World) -> World:
    """The same, with its three views kept."""
    pdd.keeps(drawn, FIRST, *pdd.ALL)
    return drawn


def refused(here: World, command: str, *argv: str) -> str:
    """Why `command` is refused, with nothing written."""
    before = snapshot(here.root)
    done = here.run(command, *argv, DECIDED)
    assert done.code == 1, done.out
    assert snapshot(here.root) == before
    return done.err


# --- kept from a sketch ---------------------------------------------------------------------------


def test_a_view_is_kept_on_the_persons_yes_to_its_words_and_what_nobody_described(
    drawn: World,
) -> None:
    before = snapshot(drawn.root)
    given = ("--view", PANEL_A, "front", "From the front, lamp lit", "--view", DIAL_A, "at-rest")
    asked = drawn.run("view_keep", FIRST, *given, "--view", KNOB_A, "large")
    assert asked.code == 3 and snapshot(drawn.root) == before
    for said in (PANEL_KEPT, "From the front, lamp lit", "A small lamp", "no browser opened"):
        assert said in asked.out


def test_a_kept_view_is_the_drawing_as_it_stands_with_a_page_and_a_file_of_its_own(
    here: World,
) -> None:
    data = pdd.data_of(here, PANEL_KEPT)
    sketch = pdd.data_of(here, FIRST)
    assert data["view"] == PANEL_A and data["element"] == f"[element:{PANEL}]"
    assert (data["shows"], data["undescribed"]) == ("From the front", ["A small lamp"])
    assert data["came-from"] == f"{FIRST}--v1"
    assert [(each["name"], each.get("within"), each["view"]) for each in data["parts"]] == [
        ("panel", None, PANEL_A),
        ("dial", "panel", DIAL_A),
        ("knob", "panel--dial", KNOB_A),
    ]
    assert data["style"] == sketch["versions"][0]["style"]
    assert data["rests-on"]["elements"] == sketch["rests-on"]["elements"]
    [state] = data["states"]
    assert (state["state"], state["by"]) == ("kept", PERSON)

    text = pdd.page_text(here, PANEL_KEPT)
    head = text[text.index("<head>") + len("<head>") :].lstrip()
    assert head.startswith('<meta http-equiv="Content-Security-Policy"')
    drawing = re.findall(rf'<svg class="{PANEL_A}".*</svg>', pdd.WHOLE_PANEL)[0]
    assert text.count("<svg") == 1 + drawing.count("<svg") and drawing in text
    assert "sketch-outline" not in text and PRODUCT not in text
    assert errors(here) == [] and pdd.looks(here) == {}


def test_a_view_is_kept_with_what_is_in_it_or_not_at_all(drawn: World) -> None:
    said = refused(drawn, "view_keep", FIRST, "--view", PANEL_A, "front")
    assert f"`{DIAL_A}`" in said and "keeps what is in it" in said
    pdd.keeps(drawn, FIRST, (KNOB_A, "large"))
    pdd.keeps(drawn, FIRST, (PANEL_A, "front"), (DIAL_A, "at-rest"))
    assert errors(drawn) == []


@pytest.mark.parametrize(
    ("given", "named"),
    [
        (("vw-001-el-009-a", "front"), "places no view"),
        ((KNOB_A, "Large"), "no short name"),
        ((KNOB_A, "large", " "), "with no words"),
        ((KNOB_A,), "takes a view's code, a short name"),
        ((KNOB_A, "large", "--view", KNOB_A, "small"), "given twice"),
    ],
)
def test_what_cannot_be_kept_is_refused(drawn: World, given: tuple[str, ...], named: str) -> None:
    assert named in refused(drawn, "view_keep", FIRST, "--view", *given)


def test_a_view_is_kept_once_retired_or_not(here: World) -> None:
    again = ("view_keep", FIRST, "--view", KNOB_A, "small")
    assert KNOB_KEPT in refused(here, *again)
    pdd.retires(here, KNOB_KEPT)
    assert "take-up" in refused(here, *again)


def test_a_view_kept_after_its_element_changed_needs_a_look_and_the_question_says_so(
    drawn: World,
) -> None:
    pdd.rewords(drawn, pdd.KNOB)
    asked = drawn.run("view_keep", FIRST, "--view", KNOB_A, "large")
    assert asked.code == 3 and "needs a look as soon as it is kept" in asked.out
    pdd.keeps(drawn, FIRST, (KNOB_A, "large"))
    assert pdd.looks(drawn)[KNOB_KEPT] == ["el-003:words"]


# --- its states, its words and its name -----------------------------------------------------------


def test_a_view_is_retired_and_taken_up_with_why(here: World) -> None:
    assert here.run("view_retire", KNOB_KEPT, *WHY).code == 3
    assert "not retired" in refused(here, "view_take_up", KNOB_KEPT, *WHY)
    pdd.retires(here, KNOB_KEPT)
    assert "retired already" in refused(here, "view_retire", KNOB_KEPT, *WHY)
    pdd.takes_up(here, KNOB_KEPT)
    states = pdd.data_of(here, KNOB_KEPT)["states"]
    assert [(each["state"], each.get("why")) for each in states] == [
        ("kept", None),
        ("retired", "It changed."),
        ("taken-up", "It changed."),
    ]
    assert errors(here) == []


def test_a_correction_keeps_what_stood_before_and_the_drawing_as_it_is(here: World) -> None:
    page = pdd.page_text(here, KNOB_KEPT)
    ok(here, "view_correct", KNOB_KEPT, "--shows", "Seen close", "--name", "close", DECIDED)
    now = KNOB_KEPT.replace("large", "close")
    assert not (here.root / pdd.file_of(KNOB_KEPT)).exists()
    data = pdd.data_of(here, now)
    assert (data["id"], data["shows"]) == (now, "Seen close")
    assert data["corrections"][0]["before"] == {"shows": "Large", "name": "large"}
    assert pdd.page_text(here, now) == page
    assert now in ok(here, "show", KNOB_KEPT)
    assert errors(here) == [] and pdd.looks(here) == {}
    assert "says that already" in refused(here, "view_correct", now, "--name", "close")
    assert "nothing to correct" in refused(here, "view_correct", now)
    assert "no short name" in refused(here, "view_correct", now, "--name", "Close up")


def test_a_renamed_element_renames_its_views_files_and_changes_no_drawing(here: World) -> None:
    before = {each: pdd.page_text(here, each) for each in (PANEL_KEPT, DIAL_KEPT, KNOB_KEPT)}
    said = ok(here, "element_rename", DIAL, "--name", "speed-dial", *WHY, DECIDED)
    now = DIAL_KEPT.replace("el-002-dial", "el-002-speed-dial")
    assert pdd.file_of(DIAL_KEPT) in said and pdd.file_of(now) in said
    assert not (here.root / f"{HOME}/{DIAL_KEPT}.html").exists()
    assert pdd.page_text(here, now) == before[DIAL_KEPT]
    assert pdd.page_text(here, PANEL_KEPT) == before[PANEL_KEPT]
    data = pdd.data_of(here, now)
    assert (data["id"], data["view"]) == (now, DIAL_A)
    assert data["element"] == f"[element:{PRODUCT}--el-002-speed-dial]"
    assert pdd.data_of(here, PANEL_KEPT)["parts"][1]["name"] == "dial"
    assert now in ok(here, "show", DIAL) and errors(here) == [] and pdd.looks(here) == {}


# --- a split --------------------------------------------------------------------------------------


@set_up_once
def split(here: World, new: str = "cargo") -> None:
    words = ("--slug", "bike", "--idea", "A mechanic on a bike")
    ok(here, "shaping_variation_new", PRODUCT, *words, DECIDED)
    variation = f"{PRODUCT}--va-001-bike"
    ok(here, "shaping_variation_split_off", variation, "--product", new, *WHY, DECIDED)


def test_a_split_keeps_each_number_copies_the_views_and_numbers_from_above(here: World) -> None:
    ok(here, "element_new", PRODUCT, "--name", "bell", *NEW, DECIDED)
    gone = f"{PRODUCT}--el-005-bell"
    (here.root / pdd.file_of(gone)).unlink()
    (here.root / pdd.file_of(RIDER)).rename(here.root / f"{HOME}/kept-aside")
    pdd.retires(here, KNOB_KEPT)
    pdd.asks(here, "later", [PANEL])

    split(here)

    folder = f"{pd.LOCATION}/products/cargo"
    names = sorted(path.name for path in (here.root / folder).glob("cargo--el-*"))
    assert names == sorted(
        f"cargo--el-{each}"
        for each in (
            "001-panel.yaml",
            "002-dial.yaml",
            "003-knob.yaml",
            *(
                f"{each.partition('--el-')[2]}{suffix}"
                for each in (PANEL_KEPT, DIAL_KEPT, KNOB_KEPT)
                for suffix in (".html", ".yaml")
            ),
        )
    )
    panel = kept(here, f"{folder}/{PANEL_KEPT.replace(PRODUCT, 'cargo')}.yaml")
    assert panel["came-from"] == f"{FIRST}--v1" and panel["view"] == PANEL_A
    assert panel["element"] == "[element:cargo--el-001-panel]"
    copied = here.root / folder / f"{PANEL_KEPT.replace(PRODUCT, 'cargo')}.html"
    assert copied.read_text(encoding="utf-8") == pdd.page_text(here, PANEL_KEPT)
    knob = kept(here, f"{folder}/{KNOB_KEPT.replace(PRODUCT, 'cargo')}.yaml")
    assert [each["state"] for each in knob["states"]] == ["kept", "retired"]

    assert "cargo--el-006-horn" in ok(here, "element_new", "cargo", "--name", "horn", *NEW, DECIDED)
    words = ("--slug", "x", "--kind", "sketch", "--serves", "cargo", "--question", "How?")
    asked = (
        "sketch_request_new",
        "cargo",
        *words,
        *pd.AN_IDEA,
        "--elements",
        "cargo--el-001-panel",
        DECIDED,
    )
    assert "cargo--rq-003-x" in ok(here, *asked)


#: The words of a new element, but its name.
NEW = ("--mark", "product", "--purpose", "Sounds")


def test_a_split_makes_nothing_need_a_look_and_a_view_there_still_rests_on_its_line(
    drawn: World,
) -> None:
    pdd.with_a_line_of_dials(drawn)
    split(drawn)
    assert pdd.looks(drawn) == {}
    pdd.retires(drawn, DIAL_KEPT.replace(PRODUCT, "cargo"))
    last = pdd.LAST_DIAL_KEPT.replace(PRODUCT, "cargo")
    assert pdd.looks(drawn) == {last: ["vw-001-el-002-a:retired"]}
    assert errors(drawn) == []


def test_a_split_to_an_id_that_gave_element_numbers_before_is_refused(here: World) -> None:
    pd.started(here, "cargo")
    ok(here, "element_new", "cargo", "--name", "horn", *NEW, DECIDED)
    folder = here.root / f"{pd.LOCATION}/products/cargo"
    for each in folder.iterdir():
        each.unlink()
    folder.rmdir()
    words = ("--slug", "bike", "--idea", "A mechanic on a bike")
    ok(here, "shaping_variation_new", PRODUCT, *words, DECIDED)
    given = (f"{PRODUCT}--va-001-bike", "--product", "cargo", *WHY)
    assert "gave numbers to elements before" in refused(here, "shaping_variation_split_off", *given)


# --- what the check finds broken ------------------------------------------------------------------


def in_the_page(old: str, new: str, view_id: str = KNOB_KEPT) -> Callable[[World], None]:
    def edit(here: World) -> None:
        path = here.root / f"{HOME}/{view_id}.html"
        text = path.read_text(encoding="utf-8")
        assert old in text
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    return edit


def in_the_file(**change: Any) -> Callable[[World], None]:
    def edit(here: World) -> None:
        rel = pdd.file_of(KNOB_KEPT)
        pd.write(here.root, rel, {**kept(here, rel), **change})

    return edit


BROKEN: dict[str, tuple[Callable[[World], None], str]] = {
    "its drawing changed": (in_the_page("M0 9H40", "M0 9H41"), "is not drawn as it was kept"),
    "its policy taken out": (in_the_page("default-src 'none'", "default-src *"), "the policy"),
    "a second thing on its page": (in_the_page("</svg>\n</g>", "</svg><rect/></g>"), "more than"),
    "a script beside its drawing": (in_the_page("</body>", "<script></script></body>"), "beside"),
    "a page that is gone": (
        lambda here: (here.root / f"{HOME}/{KNOB_KEPT}.html").unlink(),
        "is missing",
    ),
    "another code": (in_the_file(view="vw-001-el-003-b"), "is of the view"),
    "another element": (in_the_file(element=f"[element:{DIAL}]"), "is of the element"),
}


@pytest.mark.parametrize("case", BROKEN)
def test_the_check_finds_a_kept_view_broken_by_hand(here: World, case: str) -> None:
    edit, said = BROKEN[case]
    edit(here)
    messages = [
        each.message
        for each in pd.LIB["checks"].check(here.root).findings
        if each.label == "kept-view"
    ]
    assert any(said in each for each in messages), messages


def test_a_saved_sketch_that_draws_a_kept_view_otherwise_is_found(here: World) -> None:
    path = here.root / f"{HOME}/{FIRST}/{FIRST}.html"
    text = path.read_text(encoding="utf-8")
    knob = text.index(f'<svg class="{KNOB_A}"')
    path.write_text(text[:knob] + text[knob:].replace("M0 9H40", "M0 9H41"), encoding="utf-8")
    found = [each for each in pd.LIB["checks"].check(here.root).findings if each.label != "look"]
    named = " ".join(each.message for each in found)
    assert {each.label for each in found} == {"sketch-page"}
    assert all(f"`{each}`" in named for each in (PANEL_KEPT, DIAL_KEPT, KNOB_KEPT))


# --- what `show` says of one ----------------------------------------------------------------------


def test_show_gives_an_elements_views_and_what_shows_each(here: World) -> None:
    shown = ok(here, "show", DIAL)
    listed = shown[shown.index("kept views, its collection:") :]
    assert f"{DIAL_KEPT}  At rest" in listed
    assert f"shown by: {FIRST}, {PANEL_KEPT}" in listed
    assert "kept views: none" in ok(here, "show", RIDER)
    pdd.retires(here, DIAL_KEPT)
    assert "views retired:" in ok(here, "show", DIAL)
    assert f"it holds the view `{DIAL_A}`, which is retired" in ok(here, "show", PANEL)
    said = ok(here, "show", PANEL_KEPT)
    for each in (PANEL_A, f"kept from: {FIRST}--v1", "A small lamp", f"{HOME}/{PANEL_KEPT}.html"):
        assert each in said


# --- pictures -------------------------------------------------------------------------------------

PICTURES = ".agent-workspace/product-development/pictures"


def test_pictures_are_refused_with_why_where_no_browser_works(here: World) -> None:
    before = snapshot(here.root)
    done = here.run("pictures", KNOB_KEPT)
    assert done.code == 1 and "no picture of" in done.err and "no browser" in done.err
    assert "holds no" in here.run("pictures", DIAL).err
    assert snapshot(here.root) == before


def test_pictures_go_through_no_link(here: World, tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    folder = here.root / PICTURES
    folder.mkdir(parents=True)
    (folder / KNOB_KEPT).symlink_to(outside)
    assert "lies outside" in here.run("pictures", KNOB_KEPT).err


def test_a_picture_of_a_sketch_and_of_a_view_is_written_in_each_state(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(browser, "KNOWN", KNOWN)
    with real_browser_in(here.root, browser):
        pass
    left = here.root / PICTURES / KNOB_KEPT / "09-left.png"
    left.parent.mkdir(parents=True)
    left.write_bytes(b"an earlier one")
    before = {rel for rel in snapshot(here.root) if rel.startswith(pd.LOCATION)}
    done = here.run("pictures", FIRST, KNOB_KEPT)
    assert done.code == 0, done.out + done.err
    for each in (FIRST, KNOB_KEPT):
        [written] = (here.root / PICTURES / each).iterdir()
        assert written.name == "01-as-it-loads.png" and written.read_bytes().startswith(b"\x89PNG")
        assert f"  {PICTURES}/{each}/{written.name}\n" in done.out
    assert {rel for rel in snapshot(here.root) if rel.startswith(pd.LOCATION)} == before
