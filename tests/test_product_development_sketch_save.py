"""product-development's save of a checked page, `pkit product sketch add` (DEC-007 points 6 and 8;
DEC-009 point 7): what a save writes, from the page, the request and its latest start; each refusal,
with nothing written; a save that fails between its writes, or is cut short, leaving all or none;
and what the check, `show` and `status` say of a saved sketch, a later rename, move or retirement of
an element it shows, and a note set aside, making it no error (DEC-002 point 11). No test but those
marked needs a browser: a page is then saved unopened, or a small program stands in for one."""

from __future__ import annotations

import fcntl
import json
import os
import re
import shutil
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_browser import stand_in
from tests.product_development_world import DECIDED, World, kept, ok, set_up_once, snapshot
from tests.test_product_development_browser import SANDBOX_WORDS, real_browser_in
from tests.test_product_development_sketch_check import (
    FOLDER,
    HAND_BACK,
    NOTE,
    PRODUCT,
    REQUEST,
    WHY,
    asked,
    drawn,
    product,
    view,
    with_change,
)
from tests.test_product_development_sketch_requests import errors

browser = pd.LIB["browser"]

HOME = f"{pd.LOCATION}/products/{PRODUCT}"
RIDER = f"{PRODUCT}--el-001-stranded-rider"
SCREEN = f"{PRODUCT}--el-002-booking-screen"
PICKER = f"{PRODUCT}--el-003-slot-picker"
SKETCH = f"{PRODUCT}--sk-001-booking"
SAVED_PAGE = f"{HOME}/{SKETCH}/{SKETCH}.html"
DATA = f"{HOME}/{SKETCH}/{SKETCH}.yaml"
REQUEST_FILE = f"{HOME}/{REQUEST}.yaml"
CONTAINED = ("stranded-rider", 0), ("booking-screen", 0), ("slot-picker", 2), ("van", 0)


@pytest.fixture(autouse=True)
def no_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page is read from its text alone, as where no browser is found."""
    monkeypatch.setattr(browser, "KNOWN", ())


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A request for a rider and a booking screen, which contains a slot picker, serving a shaping
    point, two sketchers started on it, and the page drawn for it with nothing to mend."""
    world = product(tmp_path, monkeypatch, CONTAINED)
    with_a_page_to_save(world)
    return world


@set_up_once
def with_a_page_to_save(world: World) -> None:
    point = ("--slug", "how-to-book", "--question", "How does a rider book?")
    ok(world, "shaping_point_new", PRODUCT, *point, DECIDED)
    names = ("--elements", RIDER, SCREEN, "--annotation", "A tap here hand")
    words = ("--slug", "booking", "--kind", "sketch", "--question", "How does a rider book?")
    serves = ("--serves", f"{PRODUCT}--sp-001-how-to-book", "--note", NOTE, SCREEN, PICKER)
    ok(world, "sketch_request_new", PRODUCT, *words, *pd.AN_IDEA, *names, *serves, DECIDED)
    ok(world, "sketch_request_record_start", REQUEST, "--sketcher", "earlier-one", DECIDED)
    ok(world, "sketch_request_record_start", REQUEST, "--sketcher", "product-sketcher", DECIDED)
    drawn(world)


@pytest.fixture
def saved(here: World) -> World:
    """The same, its page saved."""
    with_its_page_saved(here)
    return here


@set_up_once
def with_its_page_saved(world: World) -> None:
    ok(world, "sketch_add", REQUEST, "--from", str(world.root / FOLDER))


def adds(here: World, request: str = REQUEST, folder: str | Path = FOLDER) -> pd.Run:
    return here.run("sketch_add", request, "--from", str(here.root / folder))


def refused(here: World, *given: Any) -> pd.Run:
    """The save refused, with every file as it was."""
    before = snapshot(here.root)
    done = adds(here, *given)
    assert done.code == 1, done.out
    assert snapshot(here.root) == before
    return done


def page_of(here: World) -> str:
    """The text of the sketch's page, which a save must have written."""
    assert (here.root / SAVED_PAGE).is_file(), f"`{SAVED_PAGE}` was not written"
    return (here.root / SAVED_PAGE).read_bytes().decode("utf-8")


def product_files(here: World) -> dict[str, bytes]:
    return {rel: data for rel, data in snapshot(here.root).items() if rel.startswith(pd.LOCATION)}


# --- what a save writes ---------------------------------------------------------------------------


def test_a_checked_page_becomes_a_sketch_and_its_request_is_fulfilled(here: World) -> None:
    before = set(product_files(here))
    start = kept(here, REQUEST_FILE)["starts"][-1]

    done = adds(here)

    assert done.code == 0, done.err
    assert SKETCH in done.out and SAVED_PAGE in done.out
    assert set(product_files(here)) - before == {SAVED_PAGE, DATA}
    assert not (here.root / FOLDER).exists()
    data = kept(here, DATA)
    [version] = data["versions"]
    assert version["number"] == 1
    assert version["request"] == f"[sketch-request:{REQUEST}]"
    assert version["sketcher"] == start["sketcher"] == "product-sketcher"
    assert version["style"] == start["style"]
    assert version["annotations"] == [{"number": 1}]
    assert version["parts"] == [
        {
            "name": "stranded-rider",
            "element": f"[element:{RIDER}]",
            "view": "vw-001-el-001-a",
            "marks-beside": True,
        },
        {
            "name": "booking-screen",
            "element": f"[element:{SCREEN}]",
            "view": "vw-001-el-002-a",
        },
        {
            "name": "slot-picker",
            "element": f"[element:{PICKER}]",
            "within": "booking-screen",
            "view": "vw-001-el-003-a",
        },
    ]
    assert version["views"]["vw-001-el-003-a"] == {"shows": "Two slots"}
    brought = {each["number"]: each["fingerprints"] for each in start["brought"]}
    assert data["rests-on"] == {
        "served": start["served"],
        "elements": [{"number": each, "fingerprints": brought[each]} for each in (1, 2, 3)],
    }
    assert not {"states", "confirmations", "notes-set-aside"} & set(data)
    assert kept(here, REQUEST_FILE)["states"][-1] == {
        "state": "fulfilled",
        "sketch": f"[sketch:{SKETCH}]",
        "version": 1,
        "at": version["at"],
    }
    assert errors(here) == []


def test_a_saved_page_holds_the_policy_first_and_names_no_product(saved: World) -> None:
    text = page_of(saved)
    head = text[text.index("<head>") + len("<head>") :].lstrip()
    assert head.startswith(
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\''
    )
    assert text.count("Content-Security-Policy") == 1
    assert PRODUCT not in text
    [held] = re.findall(r"data-outline-words>(.*?)</script>", text)
    assert json.loads(held)["el-003"] == {"purpose": "Is the slot-picker."}


def test_a_page_that_declares_no_encoding_is_saved_as_utf_8(here: World) -> None:
    """The policy comes first and the encoding right after it, where a browser still looks for it:
    in the page's first 1024 bytes. The check then reads the page as any other, and one
    of an older save, which names no encoding, is no error either."""
    declares = '<meta charset="utf-8">'
    drawn(here, with_change(f"{declares}\n", ""))

    assert adds(here).code == 0

    text = page_of(here)
    assert text.count(declares) == 1
    assert text.index("Content-Security-Policy") < text.index(declares) < 1024
    assert errors(here) == []
    (here.root / SAVED_PAGE).write_text(text.replace(declares, ""), encoding="utf-8")
    assert errors(here) == []


def test_the_fingerprints_are_the_starts_though_an_element_changed_while_it_was_drawn(
    here: World,
) -> None:
    words = ("--how-it-works", "Lists the soonest first", *WHY)
    ok(here, "element_change", PICKER, *words, DECIDED)
    brought = kept(here, REQUEST_FILE)["starts"][-1]["brought"]
    assert adds(here).code == 0
    rests = kept(here, DATA)["rests-on"]["elements"]
    assert rests[2]["fingerprints"] == brought[2]["fingerprints"]
    assert "soonest" not in page_of(here)


def test_what_the_hand_back_holds_is_said_and_only_what_a_view_shows_is_kept(here: World) -> None:
    told = HAND_BACK.replace(
        "    shows: Two slots\n", "    shows: Two slots\n    undescribed:\n      - A clock\n"
    )
    told += "suggested-annotations:\n  - An arrow to the slot\n"
    told += "differs-from-pictures:\n  - pic-003 shows two dials, and one is drawn\n"
    told += "guessed-names:\n  - {element: el-003-slot-picker, name: time-picker}\n"
    drawn(here, hand_back=told)
    done = adds(here)
    assert done.code == 0, done.err
    for said in ("A clock", "An arrow to the slot", "time-picker", "pic-003 shows two dials"):
        assert said in done.out
    [version] = kept(here, DATA)["versions"]
    assert version["views"]["vw-001-el-003-a"] == {"shows": "Two slots", "undescribed": ["A clock"]}
    text = (here.root / DATA).read_text(encoding="utf-8")
    assert not [each for each in ("An arrow", "time-picker", "two dials") if each in text]
    shown = ok(here, "show", SKETCH)
    assert "vw-001-el-003-a  Two slots" in shown and "nobody described: A clock" in shown
    assert errors(here) == []


def test_a_storyboard_takes_a_number_of_its_own_and_its_parts_their_frames(saved: World) -> None:
    names = ("--elements", RIDER, SCREEN)
    words = (
        "--slug",
        "first-call",
        "--kind",
        "storyboard",
        "--serves",
        PRODUCT,
        "--question",
        "How?",
    )
    ok(saved, "sketch_request_new", PRODUCT, *words, *pd.AN_IDEA, *names, DECIDED)
    request = f"{PRODUCT}--rq-002-first-call"
    ok(saved, "sketch_request_record_start", request, "--sketcher", "product-sketcher", DECIDED)

    def box(element: int) -> str:
        code = f"vw-002-el-{element:03d}-a"
        return view(code, f'<path class="{code}-line" d="M0 9H40"/>')

    rider = '<g data-part="stranded-rider" data-element="el-001-stranded-rider">'
    screen = (
        '<g data-part="booking-screen" data-element="el-002-booking-screen">'
        f"{box(2).replace('</svg>', f'<g {PICKED}>{box(3)}</g></svg>')}</g>"
    )
    inside = "".join(
        f'<g data-frame="{number}"><text data-caption>Then</text>{each}</g>'
        for number, each in enumerate((f"{rider}{box(1)}</g>", f"{rider}{box(1)}</g>{screen}"), 1)
    )
    codes = [f"vw-002-el-{each:03d}-a" for each in (1, 2, 3)]
    drawn(
        saved,
        "<!DOCTYPE html>\n<html>\n<head><title>A call</title></head>\n<body>\n"
        f'<svg data-drawing viewBox="0 0 1600 900">{inside}</svg>\n</body>\n</html>\n',
        "pkit_schema: product-development:sketch-hand-back\nschema_version: 1\n"
        f"request: {request}\nviews:\n" + "".join(f"  {each}: {{shows: It}}\n" for each in codes),
    )

    done = adds(saved, request)

    assert done.code == 0, done.out + done.err
    board = f"{PRODUCT}--sb-001-first-call"
    data = kept(saved, f"{HOME}/{board}/{board}.yaml")
    assert "served" not in data["rests-on"]
    assert "annotations" not in data["versions"][0]
    shown = ok(saved, "show", board)
    cited = re.findall(rf"{board}--(f\d\S*)", shown)
    assert cited == [
        "f1--stranded-rider",
        "f2--stranded-rider",
        "f2--booking-screen",
        "f2--booking-screen--slot-picker",
    ]
    assert f"{SKETCH}--booking-screen--slot-picker" in ok(saved, "show", PICKER)
    assert f"{board}--f2--booking-screen--slot-picker" in ok(saved, "show", PICKER)
    assert errors(saved) == []


PICKED = 'data-part="slot-picker" data-element="el-003-slot-picker"'


# --- opened, or not and why -----------------------------------------------------------------------


def test_a_page_no_browser_opened_says_so_and_why_with_nothing_of_the_machine(
    here: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    program = stand_in(tmp_path / "Some Browser", exit=1, says=SANDBOX_WORDS[2])
    known = browser.Known("Stand-in", {sys.platform: (str(program),)}, ())
    monkeypatch.setattr(browser, "KNOWN", (known,))

    done = adds(here)

    assert done.code == 0, done.err
    assert "not opened" in done.out and str(program) in done.out
    [version] = kept(here, DATA)["versions"]
    why = version["not-opened-because"]
    assert version["opened"] is False
    assert "did not start" in why and "sandbox" in why
    assert str(tmp_path) not in why and SANDBOX_WORDS[2].strip() not in why
    listed = ok(here, "status")
    assert "saved unopened" in listed and f"{SKETCH}  {why}" in listed
    assert why in ok(here, "show", SKETCH)


def test_what_the_open_page_shows_refuses_the_save_too(
    here: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pd.LIB["sketch_planted"], "misread", lambda _: None)
    fault = {"method": "Runtime.callFunctionOn", "kind": "die"}
    program = stand_in(tmp_path / "stand-in", fault=fault)
    known = browser.Known("Stand-in", {sys.platform: (str(program),)}, ())
    monkeypatch.setattr(browser, "KNOWN", (known,))
    done = refused(here)
    assert "[stops]" in done.out and "1 thing to mend" in done.err


def test_a_page_a_real_browser_opened_is_saved_as_opened(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.undo()
    with real_browser_in(tmp_path, browser):
        pass  # Skips where none works here.
    monkeypatch.setattr(pd.LIB["sketch_states"], "APART_SECONDS", 0.15)
    monkeypatch.setattr(pd.LIB["sketch_alone"], "WATCHED_SECONDS", 0.15)
    here = product(tmp_path, monkeypatch, [("dial", 0)])
    request = asked(here, "sketch", ["el-001-dial"])
    code = "vw-001-el-001-a"
    box = f'<rect class="{code}-box" width="90" height="60"/>'
    dial = view(code, box, f".{code}-box{{fill:#fff;stroke:#000}}")
    drawn(
        here,
        "<!DOCTYPE html>\n<html>\n<head><title>A dial</title></head>\n<body>\n"
        '<svg data-drawing viewBox="0 0 1600 400"><g data-part="dial" data-element="el-001-dial">'
        f"{dial}</g></svg>\n</body>\n</html>\n",
        "pkit_schema: product-development:sketch-hand-back\nschema_version: 1\n"
        f"request: {request}\nviews:\n  {code}: {{shows: Its face}}\n",
    )

    done = adds(here, request)

    assert done.code == 0, done.out + done.err
    assert "opened in" in done.out
    [version] = kept(here, DATA)["versions"]
    assert version["opened"] is True and "not-opened-because" not in version
    assert "saved unopened" not in ok(here, "status")
    assert "opened by the check" in ok(here, "show", SKETCH)


# --- refused, with nothing written ----------------------------------------------------------------


def withdrawn(here: World) -> None:
    ok(here, "sketch_request_withdraw", REQUEST, *WHY, DECIDED)


def never_started(here: World) -> None:
    data = kept(here, REQUEST_FILE)
    del data["starts"]
    pd.write(here.root, REQUEST_FILE, data)


def with_no_page(here: World) -> None:
    drawn(here, page=None)


def with_no_location(here: World) -> None:
    (here.root / pd.CONFIG).unlink()


def with_a_label_of_another_name(here: World) -> None:
    drawn(here, with_change("<tspan>Slot </tspan>", "<tspan>Time </tspan>"))


def retired(here: World) -> None:
    ok(here, "element_retire", RIDER, *WHY, DECIDED)


def brought_since_the_start(here: World) -> None:
    """The van moves into the booking screen once the sketcher is started, and is drawn there."""
    ok(here, "element_move", f"{PRODUCT}--el-004-van", "--container", SCREEN, *WHY, DECIDED)
    van = '<g data-part="van" data-element="el-004-van"><path d="M0 0H9"/></g>'
    drawn(here, with_change(f"<g {PICKED}", f"{van}<g {PICKED}"))


#: What stands in the way of a save, and what the refusal, or what it lists, names.
REFUSES: dict[str, tuple[Callable[[World], None], str]] = {
    "withdrawn": (withdrawn, "withdrawn"),
    "never started": (never_started, "no start of a sketcher"),
    "no page": (with_no_page, "holds no page"),
    "no location": (with_no_location, "set-location"),
    "a finding": (with_a_label_of_another_name, "[label]"),
    "an element retired": (retired, "is retired"),
    "an element brought since": (brought_since_the_start, "record a start again"),
}


@pytest.mark.parametrize("case", REFUSES)
def test_a_save_is_refused_with_nothing_written(here: World, case: str) -> None:
    prepare, named = REFUSES[case]
    prepare(here)
    done = refused(here)
    assert named in done.err + done.out


def test_a_sketch_rests_on_no_element_that_no_part_of_it_shows(here: World) -> None:
    ok(here, "element_move", f"{PRODUCT}--el-004-van", "--container", SCREEN, *WHY, DECIDED)
    ok(here, "sketch_request_record_start", REQUEST, "--sketcher", "product-sketcher", DECIDED)
    assert len(kept(here, REQUEST_FILE)["starts"][-1]["brought"]) == 4
    assert adds(here).code == 0
    assert [each["number"] for each in kept(here, DATA)["rests-on"]["elements"]] == [1, 2, 3]


def test_a_start_recorded_again_lets_what_it_brings_be_saved(here: World) -> None:
    brought_since_the_start(here)
    ok(here, "sketch_request_record_start", REQUEST, "--sketcher", "product-sketcher", DECIDED)
    done = adds(here)
    assert done.code == 0, done.out + done.err
    assert [each["number"] for each in kept(here, DATA)["rests-on"]["elements"]] == [1, 2, 3, 4]


def test_a_folder_outside_the_sketchers_place_or_through_a_link_is_refused(
    here: World, tmp_path: Path
) -> None:
    elsewhere = tmp_path / "elsewhere"
    shutil.copytree(here.root / FOLDER, elsewhere, ignore=shutil.ignore_patterns("__pycache__"))
    link = (here.root / FOLDER).with_name("link")
    link.symlink_to(elsewhere)
    for given in (elsewhere, link, Path(FOLDER).parent, Path(FOLDER) / ".." / ".." / ".."):
        refused(here, REQUEST, given)
    assert (elsewhere / "page.html").is_file()


def test_a_request_is_fulfilled_once(saved: World) -> None:
    drawn(saved)
    assert "fulfilled" in refused(saved).err
    for command in ("sketch_request_withdraw", "sketch_request_record_start"):
        more = WHY if command.endswith("withdraw") else ("--sketcher", "product-sketcher")
        done = saved.run(command, REQUEST, *more, DECIDED)
        assert done.code == 1 and "fulfilled" in done.err


# --- all or none ----------------------------------------------------------------------------------


@pytest.fixture
def stops_at(monkeypatch: pytest.MonkeyPatch) -> Callable[[str, BaseException], None]:
    """Has the write of the file whose path ends so raise an error."""
    writes = pd.LIB["writes"]
    real = writes.write_whole

    def make(ending: str, error: BaseException) -> None:
        def write(path: Path, data: bytes) -> None:
            if str(path).endswith(ending):
                raise error
            real(path, data)

        monkeypatch.setattr(writes, "write_whole", write)

    return make


@pytest.mark.parametrize("ending", ["numbering.yaml", f"{REQUEST}.yaml"])
def test_a_write_that_fails_leaves_none_of_the_save(
    here: World, stops_at: Callable[..., None], ending: str
) -> None:
    stops_at(ending, OSError("the disk is full"))
    assert "disk is full" in refused(here).err


def test_a_folder_that_cannot_be_moved_in_leaves_none_of_it(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fails(*_: Any) -> None:
        raise OSError("the disk is full")

    monkeypatch.setattr(Path, "rename", fails)
    assert "disk is full" in refused(here).err


class Killed(BaseException):
    """The command's end by a signal, which nothing in it catches."""


@pytest.mark.parametrize("folder", ["left", "gone"])
def test_a_save_cut_short_once_the_sketch_stands_is_finished_by_the_same_command(
    here: World, stops_at: Callable[..., None], monkeypatch: pytest.MonkeyPatch, folder: str
) -> None:
    stops_at(f"{REQUEST}.yaml", Killed())
    with pytest.raises(Killed):
        adds(here)
    monkeypatch.undo()
    monkeypatch.setattr(browser, "KNOWN", ())
    here.pkit = route_pkit(monkeypatch, pd.LIB["backbone"])
    assert (here.root / DATA).is_file() and (here.root / FOLDER / "page.html").is_file()
    assert kept(here, REQUEST_FILE)["states"][-1]["state"] == "open"
    assert errors(here) == []
    listed = ok(here, "show", PRODUCT)
    assert f"{REQUEST}  a sketch" in listed and f"{SKETCH}  a sketch" in listed
    assert f"for {REQUEST}, saved" in ok(here, "show", SKETCH)
    page = page_of(here)
    if folder == "gone":
        shutil.rmtree(here.root / FOLDER)

    done = adds(here)

    assert done.code == 0, done.err
    assert "nothing twice" in done.out
    assert [each.name for each in (here.root / HOME).glob("*--sk-*")] == [SKETCH]
    assert page_of(here) == page
    state = kept(here, REQUEST_FILE)["states"][-1]
    assert state["state"] == "fulfilled"
    assert state["at"] == kept(here, DATA)["versions"][0]["at"]
    assert not (here.root / FOLDER).exists()


def test_a_folder_of_another_page_is_left_when_a_save_cut_short_is_finished(saved: World) -> None:
    data = kept(saved, REQUEST_FILE)
    assert data["states"].pop()["state"] == "fulfilled"
    pd.write(saved.root, REQUEST_FILE, data)
    drawn(saved, with_change("How a rider books", "How riders book"))
    done = adds(saved)
    assert done.code == 0, done.err
    assert kept(saved, REQUEST_FILE)["states"][-1]["state"] == "fulfilled"
    assert "another page" in done.out and (saved.root / FOLDER / "page.html").is_file()


def test_what_a_kill_leaves_of_a_folder_half_put_together_is_read_by_nothing(here: World) -> None:
    left = here.root / HOME / f".{SKETCH}.0a1b2c3d"
    left.mkdir()
    (left / f"{SKETCH}.yaml").write_text(
        f"pkit_schema: product-development:sketch\nschema_version: 1\nid: {SKETCH}\n",
        encoding="utf-8",
    )
    assert pd.check_findings(here) == []
    assert adds(here).code == 0
    assert SKETCH in ok(here, "show", PRODUCT)


def test_the_lock_is_held_from_the_check_to_the_last_write(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    held: list[str] = []

    def noted(module: Any, name: str) -> None:
        real = getattr(module, name)

        def runs(*given: Any, **more: Any) -> Any:
            lock = os.open(here.root / ".pkit/capabilities/product-development", os.O_RDONLY)
            with pytest.raises(BlockingIOError):
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            os.close(lock)
            held.append(name)
            return real(*given, **more)

        monkeypatch.setattr(module, name, runs)

    noted(pd.LIB["sketch_whole_check"], "check")
    noted(pd.LIB["writes"], "write_whole")
    assert adds(here).code == 0
    assert held[:1] == ["check"] and held.count("write_whole") == 2


# --- what is said of a saved sketch ---------------------------------------------------------------


def test_show_gathers_what_a_sketch_was_asked_and_what_it_draws(saved: World) -> None:
    shown = ok(saved, "show", SKETCH)
    for said in (
        "How does a rider book?",
        f"{PRODUCT}--sp-001-how-to-book",
        f"{SKETCH}--n1  {NOTE}",
        f"{SKETCH}--booking-screen--slot-picker",
        "A tap here hand",
        f"{SKETCH}--v1",
        REQUEST,
        SAVED_PAGE,
    ):
        assert said in shown
    assert f"fulfilled by {SKETCH}--v1" in ok(saved, "show", REQUEST)
    listed = ok(saved, "show", PRODUCT)
    assert SKETCH in listed and "open sketch requests" not in listed
    assert "shown by: no sketch" in ok(saved, "show", f"{PRODUCT}--el-004-van")


def test_a_product_with_no_sketch_says_nothing_of_what_shows_an_element(here: World) -> None:
    assert "shown by" not in ok(here, "show", RIDER)
    assert "shown by" not in ok(here, "element_mark", RIDER, "scene", *WHY, DECIDED)


def test_a_version_whose_file_names_no_sketcher_is_shown_as_that(saved: World) -> None:
    data = kept(saved, DATA)
    data["versions"][0]["sketcher"] = None
    pd.write(saved.root, DATA, data)
    shown = ok(saved, "show", SKETCH)
    assert "None" not in shown and "does not name" in shown


def test_a_move_of_the_mark_lists_the_sketches_that_show_the_element(saved: World) -> None:
    assert SKETCH in ok(saved, "element_mark", PICKER, "scene", *WHY, DECIDED)
    assert errors(saved) == []


# --- what comes later is no error, and what breaks a sketch is ------------------------------------


def renamed(here: World) -> None:
    ok(here, "element_rename", PICKER, "--name", "time-picker", *WHY, DECIDED)


def moved(here: World) -> None:
    ok(here, "element_move", PICKER, "--no-container", *WHY, DECIDED)


def retires_the_picker(here: World) -> None:
    ok(here, "element_retire", PICKER, *WHY, DECIDED)


def with_its_note_set_aside(here: World) -> None:
    """As a command will write it, once one sets a note aside."""
    aside = {"note": 1, "why": "Too soon.", "by": "A. Person", "at": "2026-12-11T10:00:00+01:00"}
    pd.write(here.root, DATA, {**kept(here, DATA), "notes-set-aside": [aside]})


@pytest.mark.parametrize("later", [renamed, moved, retires_the_picker, with_its_note_set_aside])
def test_what_comes_later_makes_a_saved_sketch_no_error(
    saved: World, later: Callable[[World], None]
) -> None:
    page = page_of(saved)
    later(saved)
    assert errors(saved) == []
    assert page_of(saved) == page


def test_a_rename_reaches_the_data_file_and_leaves_the_part_its_name(saved: World) -> None:
    renamed(saved)
    part = kept(saved, DATA)["versions"][0]["parts"][2]
    assert part["name"] == "slot-picker"
    assert part["element"] == f"[element:{PRODUCT}--el-003-time-picker]"
    assert f"{SKETCH}--booking-screen--slot-picker" in ok(saved, "show", PICKER)


#: A change by hand to a saved page, and what the finding names.
BREAKS = {
    "a policy taken out": (r"<meta http-equiv=\"Content-Security-Policy\"[^>]*>", "", "policy"),
    "another script put in": (r"<script>\n", "<script>\nfetch('/');\n", "script"),
    "an address outside": (
        "<g data-ground>",
        '<g data-ground><a href="https://example.org/"/>',
        "outside",
    ),
    "a thing in no part": ("<g data-ground>", '<circle r="9"/><g data-ground>', "circle"),
    "a note's words": ("choosing a slot </tspan>", "picking a slot </tspan>", "note 1"),
    "a name its element never had": ("el-001-stranded-rider", "el-001-lost-rider", "lost-rider"),
    "an element the start did not bring": (
        'data-part="stranded-rider" data-element="el-001-stranded-rider"',
        'data-part="van" data-element="el-004-van"',
        "does not bring",
    ),
    "an annotation gone": ('<g data-annotation="1">', "<g data-title>", "annotation 1"),
}


@pytest.mark.parametrize("case", BREAKS)
def test_a_saved_page_changed_by_hand_is_found(saved: World, case: str) -> None:
    old, new, named = BREAKS[case]
    text = page_of(saved)
    changed = re.sub(old, lambda _: new, text, count=1)
    assert changed != text
    (saved.root / SAVED_PAGE).write_text(changed, encoding="utf-8")
    found = pd.LIB["checks"].check(saved.root).findings
    assert any(each.label == "sketch-page" and named in each.message for each in found), found


def test_a_data_file_that_differs_from_its_page_is_found(saved: World) -> None:
    whole = kept(saved, DATA)
    for key in ("parts", "annotations"):
        data = json.loads(json.dumps(whole))
        data["versions"][0][key].pop()
        if not data["versions"][0][key]:
            del data["versions"][0][key]
        pd.write(saved.root, DATA, data)
        assert pd.check_findings(saved) == [("sketch-parts", f"{DATA}#/versions/0/{key}")]


def test_a_page_that_is_gone_is_found(saved: World) -> None:
    assert page_of(saved)
    (saved.root / SAVED_PAGE).unlink()
    assert pd.check_findings(saved) == [("sketch-page", SAVED_PAGE)]


def test_a_page_is_read_once_however_often_a_command_holds_it(
    saved: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    fresh = page_of(saved).replace("How a rider books", "How each rider books")
    (saved.root / SAVED_PAGE).write_text(fresh, encoding="utf-8")
    page, reads = pd.LIB["sketch_page"], []
    apart = page.apart
    monkeypatch.setattr(page, "apart", lambda text: reads.append(text) or apart(text))
    renamed(saved)
    assert reads == [fresh]


def test_the_sketch_ids_patterns_are_the_schemas_own() -> None:
    ids = pd.LIB["ids"]
    text = (pd.CAPABILITY / "schemas/product-shapes.schema.json").read_text(encoding="utf-8")
    defs = json.loads(text)["$defs"]
    kinds = "|".join(getattr(ids, each, each) for each in ("SKETCH_KIND", "STORYBOARD_KIND"))
    form = f"{ids.SEGMENT}--(?:{kinds})-[0-9]{{{ids.DIGITS},}}-{ids.SEGMENT}"
    assert defs.get("sketch-id", {}).get("pattern") == f"^{form}$(?!\\n)"
    assert defs.get("sketch-ref", {}).get("pattern") == f"^\\[sketch:{form}\\]$(?!\\n)"
