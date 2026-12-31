"""product-development's storyboards, from the request to what a person reads on a phone (DEC-007
points 5, 7 and 8; DEC-011 point 1): a request that says what happens in each frame and the state of
each element that matters, on the person's yes; `show` and the sketch explorer telling it; the check
holding the page to each frame it names; a redraw starting from it; six frames of four things with
three states each gone through in the time the check has; a picture of each frame by itself, read at
a phone's width; and two saves at once, the second waiting for the first. What only an open page
shows is looked for in a real browser, one for the module."""

from __future__ import annotations

import contextlib
import fcntl
import json
import re
import threading
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_storyboard as board
from tests import product_development_world as pd
from tests.product_development_storyboard import BELL, LAMP, PRODUCT, THUMB, WHEEL
from tests.product_development_world import DECIDED, World, kept, ok, set_up_once, snapshot, write
from tests.test_product_development_browser import shared_browser_in, size_of
from tests.test_product_development_sketch_requests import errors

browser = pd.LIB["browser"]
opening = pd.LIB["sketch_opening"]
states = pd.LIB["sketch_states"]

HOME = f"{pd.LOCATION}/products/{PRODUCT}"
REQUEST = f"{PRODUCT}--rq-001-order-wheel"
BOARD = f"{PRODUCT}--sb-001-order-wheel"
PICTURES = f".agent-workspace/product-development/pictures/{BOARD}"
WHY = ("--why", "The field says so.")

LIFTS = "The thumb lifts, and the lamp lights half a second later"
LIT = "lit, half a second after the thumb lifts"
RINGS = "The bell rings at the table"
#: What the person says of frames 3 and 5, given out of their order.
TOLD = (
    *("--frame", "5", RINGS),
    *("--frame", "3", LIFTS, THUMB, "lifted off the wheel", LAMP, LIT),
)


@pytest.fixture(autouse=True)
def no_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page is read from its text alone, as where no browser is found."""
    monkeypatch.setattr(browser, "KNOWN", ())


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), browser) as started:
        yield started


@pytest.fixture
def in_a_browser(shared: Any, monkeypatch: pytest.MonkeyPatch) -> Callable[[], None]:
    """From when it is called, every page is opened in the shared browser, and waited for less than
    the check does."""

    @contextlib.contextmanager
    def working(*_: Any) -> Iterator[Any]:
        yield shared

    def opens() -> None:
        monkeypatch.setattr(browser, "working", working)
        monkeypatch.setattr(states, "APART_SECONDS", 0.05)
        monkeypatch.setattr(pd.LIB["sketch_alone"], "WATCHED_SECONDS", 0.05)

    return opens


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A café with a wheel, a lamp and a bell at its tables, and a guest's thumb."""
    world = pd.world(tmp_path, monkeypatch)
    board.with_the_cafe(world)
    return world


@set_up_once
def saved(here: World, *more: str, page: str | None = None) -> None:
    """The storyboard asked for with `more` words, and its page, or `page`, saved."""
    request = board.asked(here, *more)
    board.drawn(here, request, page)
    ok(here, "sketch_add", request, "--from", str(here.root / board.FOLDER))


def asks(here: World, *more: str, kind: str = "storyboard", elements: Any = ()) -> pd.Run:
    """Ask for a sketch of the café, with `more` words, with no person's word given."""
    words = ("--slug", "order-wheel", "--kind", kind, "--serves", PRODUCT, "--question", "How?")
    drawing = elements or (WHEEL, LAMP, BELL, THUMB)
    return here.run(
        "sketch_request_new", PRODUCT, *words, *pd.AN_IDEA, "--elements", *drawing, *more
    )


def asks_again(here: World, *more: str) -> pd.Run:
    words = ("--version", "1", "--slug", "again", "--asks", "Show the lamp sooner")
    return here.run("sketch_request_redraw", BOARD, *words, *more, DECIDED)


def frames_of(here: World, request: str) -> Any:
    return kept(here, f"{HOME}/{request}.yaml").get("frames")


FRAME_3: dict[str, Any] = {
    "number": 3,
    "words": LIFTS,
    "states": [
        {"element": f"[element:{THUMB}]", "words": "lifted off the wheel"},
        {"element": f"[element:{LAMP}]", "words": LIT},
    ],
}
FRAME_5 = {"number": 5, "words": RINGS}


# --- what a request says frame by frame -----------------------------------------------------------


def test_a_storyboards_request_says_what_happens_in_each_frame(here: World) -> None:
    before = snapshot(here.root)
    waiting = asks(here, *TOLD)
    assert waiting.code == 3 and snapshot(here.root) == before
    for said in (LIFTS, THUMB, "lifted off the wheel", LIT, RINGS):
        assert said in waiting.out

    board.asked(here, *TOLD)

    assert frames_of(here, REQUEST) == [FRAME_3, FRAME_5]
    assert errors(here) == []
    shown = ok(here, "show", REQUEST)
    told = shown[shown.index("what happens, frame by frame:") :]
    assert re.findall(r"^    (\d)\. (.*)$", told, re.MULTILINE)[:2] == [("3", LIFTS), ("5", RINGS)]
    assert f"      {LAMP}: {LIT}\n" in told
    assert f"in frame 3: {LIT}" in ok(here, "show", LAMP)


@pytest.mark.parametrize(
    ("given", "why"),
    [
        (("--frame", "0", LIFTS), "`0`"),
        (("--frame", "third", LIFTS), "`third`"),
        (("--frame", "3"), "no words"),
        (("--frame", "3", LIFTS, "--frame", "3", RINGS), "twice"),
        (("--frame", "3", LIFTS, LAMP), "no state"),
        (("--frame", "3", LIFTS, LAMP, " "), "no state"),
        (("--frame", "3", LIFTS, LAMP, "lit", LAMP, "dark"), "twice"),
        (("--frame", "3", LIFTS, f"{PRODUCT}--el-099-lost", "lit"), "el-099-lost"),
        (("--frame", "3", LIFTS, BELL, "silent"), "not among the elements the request brings"),
    ],
)
def test_words_for_a_frame_that_cannot_hold_are_refused(
    here: World, given: tuple[str, ...], why: str
) -> None:
    before = snapshot(here.root)
    done = asks(here, *given, DECIDED, elements=(WHEEL, LAMP, THUMB))
    assert done.code == 1 and why in done.err, done.err
    assert snapshot(here.root) == before


def test_only_a_storyboard_has_frames(here: World) -> None:
    done = asks(here, *TOLD, DECIDED, kind="sketch")
    assert done.code == 1 and "only a storyboard" in done.err
    board.asked(here, *TOLD)
    data = kept(here, f"{HOME}/{REQUEST}.yaml")
    write(here.root, f"{HOME}/{REQUEST}.yaml", {**data, "kind": "sketch"})
    assert [label for label, _ in errors(here)] == ["data"]


def test_a_rename_reaches_a_frames_words_and_a_retired_element_stops_a_start(here: World) -> None:
    board.asked(here, *TOLD)
    ok(here, "element_rename", LAMP, "--name", "taken-lamp", *WHY, DECIDED)
    renamed = f"{PRODUCT}--el-002-taken-lamp"
    lit = {"element": f"[element:{renamed}]", "words": LIT}
    assert frames_of(here, REQUEST) == [{**FRAME_3, "states": [FRAME_3["states"][0], lit]}, FRAME_5]
    assert errors(here) == []
    ok(here, "element_retire", renamed, *WHY, DECIDED)
    start = (REQUEST, "--sketcher", "product-sketcher", DECIDED)
    done = here.run("sketch_request_record_start", *start)
    assert done.code == 1 and "frame 3 says the state of" in done.err


# --- what the check holds the page to -------------------------------------------------------------


def test_a_frame_the_request_tells_of_has_to_be_on_the_page(here: World) -> None:
    request = board.asked(here, *TOLD)
    board.drawn(here, request, board.page(4))
    done = here.run("sketch_check", request, "--from", str(here.root / board.FOLDER))
    assert done.code == 1 and re.findall(r"\[([\w-]+)\]", done.out) == ["missing"], done.out
    assert "frame 5" in done.out and "frame 3" not in done.out

    board.drawn(here, request)
    done = here.run("sketch_check", request, "--from", str(here.root / board.FOLDER))
    assert done.code == 0, done.out


def test_six_frames_of_four_things_with_three_states_fit_the_checks_time(
    here: World, in_a_browser: Callable[[], None], monkeypatch: pytest.MonkeyPatch
) -> None:
    in_a_browser()
    came: list[Any] = []
    real = opening.opened
    monkeypatch.setattr(opening, "opened", lambda *a, **k: came.append(real(*a, **k)) or came[-1])
    request = board.asked(here, *TOLD)
    board.drawn(here, request)
    done = here.run("sketch_check", request, "--from", str(here.root / board.FOLDER))
    assert done.code == 0, done.out
    [opened] = came
    # The load, and in each frame the two states of each thing that it does not begin in. At the
    # second and a half each takes, that leaves a quarter of the run for the new views.
    assert opened.states == 1 + 6 * 4 * 2
    assert opened.states * 1.5 < browser.WHOLE_SECONDS * 0.75


# --- told by a saved sketch, and drawn again ------------------------------------------------------


def test_a_redraw_starts_from_what_was_said_of_each_frame(here: World) -> None:
    saved(here, *TOLD)
    assert LIFTS in ok(here, "show", BOARD)
    sooner = "The lamp lights as the thumb lifts"
    before = snapshot(here.root)
    for refused, why in (
        (("--drop-frame", "4"), "frame 4"),
        (("--drop-frame", "3", "--frame", "3", sooner), "both dropped and told anew"),
        (("--elements", WHEEL, THUMB, BELL), LAMP),
    ):
        done = asks_again(here, *refused)
        assert done.code == 1 and why in done.err, done.err
    assert snapshot(here.root) == before

    assert asks_again(here).code == 0
    assert frames_of(here, f"{PRODUCT}--rq-002-again") == [FRAME_3, FRAME_5]

    more = ("--frame", "3", sooner, LAMP, "lit at once", "--frame", "1", "The wheel waits")
    done = asks_again(here, *more, "--drop-frame", "5")
    assert done.code == 0, done.err
    assert frames_of(here, f"{PRODUCT}--rq-003-again") == [
        {"number": 1, "words": "The wheel waits"},
        {
            "number": 3,
            "words": sooner,
            "states": [{"element": f"[element:{LAMP}]", "words": "lit at once"}],
        },
    ]
    assert errors(here) == []


def test_the_explorer_tells_a_request_and_its_sketch_frame_by_frame(
    here: World, in_a_browser: Callable[[], None], shared: Any
) -> None:
    saved(here, *TOLD)
    in_a_browser()
    ok(here, "explore", PRODUCT, "--no-open")
    built = here.root / f".agent-workspace/product-development/explorer/{PRODUCT}.html"
    page = shared.open(built.read_text(encoding="utf-8"))
    for thing in (REQUEST, BOARD):
        page.ask(f"() => {{ location.hash = {json.dumps(thing)}; }}")
        page.wait(0.2)
        said = page.ask("() => document.querySelector('main').innerText")
        for each in (LIFTS, LIT, RINGS, "Frame 3"):
            assert each in said, said


# --- read on a phone ------------------------------------------------------------------------------


def test_each_frame_is_pictured_by_itself_at_a_phones_width(
    here: World, in_a_browser: Callable[[], None], shared: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    saved(here)
    in_a_browser()
    before = {rel: data for rel, data in snapshot(here.root).items() if rel.startswith(HOME)}
    loads: list[Any] = []
    real = shared.open
    monkeypatch.setattr(shared, "open", lambda *a: loads.append(real(*a)) or loads[-1])

    done = here.run("pictures", BOARD, "--frames")

    assert done.code == 0, done.out + done.err
    names = [f"frame-{number:02d}.png" for number in range(1, 7)]
    folder = here.root / PICTURES
    assert sorted(each.name for each in folder.iterdir()) == names
    assert all(f"  {PICTURES}/{each}\n" in done.out for each in names)
    # Twice a phone's width across, and a frame alone is about as high as wide, not a wide page.
    sizes = [size_of((folder / each).read_bytes()) for each in names]
    assert all(wide == 2 * 390 and 0.8 < high / wide < 1.2 for wide, high in sizes), sizes
    assert len({(folder / each).read_bytes() for each in names}) == len(names)
    assert "too small to read" not in done.out
    after = {rel: data for rel, data in snapshot(here.root).items() if rel.startswith(HOME)}
    assert after == before and len(loads) == len(names)


def test_a_frame_too_wide_to_read_on_a_phone_is_named(
    here: World, in_a_browser: Callable[[], None]
) -> None:
    wide = board.page(1).replace('width="480" height="420"', 'width="1500" height="420"')
    saved(here, page=wide)
    in_a_browser()
    done = here.run("pictures", BOARD, "--frames")
    assert done.code == 0, done.out + done.err
    assert "`frame-01.png` stands about 6 pixels high" in done.out


def test_a_sketch_without_frames_gives_one_picture_whole_and_says_to_zoom(
    here: World, in_a_browser: Callable[[], None]
) -> None:
    ok(here, "sketch_request_new", *_plain_request(), DECIDED)
    ok(here, "sketch_request_record_start", REQUEST, "--sketcher", "product-sketcher", DECIDED)
    whole = re.sub(r'<g data-frame="1">\n<rect.*\n<text.*\n(.*)\n</g>', r"\1", board.page(1))
    board.drawn(here, REQUEST, whole)
    ok(here, "sketch_add", REQUEST, "--from", str(here.root / board.FOLDER))
    in_a_browser()
    sketch = f"{PRODUCT}--sk-001-order-wheel"

    done = here.run("pictures", sketch, "--frames")

    assert done.code == 0, done.out + done.err
    written = list((here.root / PICTURES).with_name(sketch).iterdir())
    assert [each.name for each in written] == ["01-as-it-loads.png"]
    assert size_of(written[0].read_bytes())[0] == browser.WINDOW[0]
    assert "`01-as-it-loads.png` stands about" in done.out and "zooming in" in done.out


def _plain_request() -> tuple[str, ...]:
    words = ("--slug", "order-wheel", "--kind", "sketch", "--serves", PRODUCT)
    return (
        PRODUCT,
        *words,
        *pd.AN_IDEA,
        "--question",
        "How?",
        "--elements",
        WHEEL,
        LAMP,
        BELL,
        THUMB,
    )


# --- two at once ----------------------------------------------------------------------------------


def test_two_saves_at_once_both_succeed_the_second_waiting_for_the_first(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = board.asked(here)
    second = board.asked(here, slug="with-buttons")
    board.drawn(here, first)
    other = f"{board.FOLDER}-with-buttons"
    page = board.page().replace("vw-001-", "vw-002-")
    board.drawn(here, second, page, other)
    told = here.root / other / "hand-back.yaml"
    told.write_text(told.read_text(encoding="utf-8").replace("vw-001-", "vw-002-"), "utf-8")

    checking, waits, may_end = threading.Event(), threading.Event(), threading.Event()
    module = pd.LIB["sketch_whole_check"]
    check: Callable[..., Any] = module.check

    def slow(root: Path, handed: Any) -> Any:
        if handed.request.id == first:
            checking.set()
            assert may_end.wait(60)
        return check(root, handed)

    monkeypatch.setattr(module, "check", slow)
    lock = fcntl.flock

    def flock(handle: int, how: int) -> None:
        if checking.is_set() and how == fcntl.LOCK_EX:
            waits.set()
        lock(handle, how)

    monkeypatch.setattr(fcntl, "flock", flock)
    ran: dict[str, pd.Run] = {}

    def save(request: str, folder: str) -> None:
        ran[request] = here.run("sketch_add", request, "--from", str(here.root / folder))

    one = threading.Thread(target=save, args=(first, board.FOLDER))
    two = threading.Thread(target=save, args=(second, other))
    one.start()
    assert checking.wait(60)
    two.start()
    assert waits.wait(60)
    assert second not in ran
    may_end.set()
    one.join(60)
    two.join(60)

    assert {request: done.code for request, done in ran.items()} == {first: 0, second: 0}, ran
    assert "waits" in ran[second].err and ran[first].err == ""
    for sketch in (BOARD, f"{PRODUCT}--sb-002-with-buttons"):
        assert (here.root / f"{HOME}/{sketch}/{sketch}.html").is_file()
    assert errors(here) == []
