"""Where the check of a sketch opens its page and where it does not (product-development DEC-009
points 1, 2 and 7), through `pkit product sketch check`: with no browser, with one that does not
work here, with one a sandbox stops, and with one that stops or hangs on the sketch. A small program
stands in for a browser (`product_development_browser`), so these tests need none. What an open page
shows is held in a real one, in `test_product_development_sketch_open_page`."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import run_main
from tests.product_development_browser import logged, stand_in
from tests.product_development_library import load_named
from tests.product_development_world import World
from tests.test_product_development_browser import SANDBOX_WORDS
from tests.test_product_development_sketch_check import (
    FOLDER,
    NOTE,
    PICKED,
    PRODUCT,
    REQUEST,
    asked,
    drawn,
    product,
    with_change,
)

browser = pd.LIB["browser"]


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A request, and a page drawn for it with nothing to mend."""
    elements = [("stranded-rider", 0), ("booking-screen", 0), ("slot-picker", 2)]
    world = product(tmp_path, monkeypatch, elements)
    note = ("--note", NOTE, *(f"{PRODUCT}--{each}" for each in ("el-002-booking-screen", PICKED)))
    names = ("el-001-stranded-rider", "el-002-booking-screen")
    asked(world, "sketch", names, "--annotation", "A tap here hand", *note)
    drawn(world)
    return world


@pytest.fixture
def listed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Callable[..., list[Path]]:
    """Makes the browsers looked for the stand-ins of the plans it is given."""

    def make(*plans: dict[str, Any]) -> list[Path]:
        programs = [
            stand_in(tmp_path / f"stand-in-{index}", **plan) for index, plan in enumerate(plans)
        ]
        known = [browser.Known(str(each), {sys.platform: (str(each),)}, ()) for each in programs]
        monkeypatch.setattr(browser, "KNOWN", tuple(known))
        return programs

    return make


@pytest.fixture
def reads_rightly(monkeypatch: pytest.MonkeyPatch) -> None:
    """A stand-in reads no page, so the check's own is taken as read rightly."""
    monkeypatch.setattr(pd.LIB["sketch_planted"], "misread", lambda _: None)


def checked(here: World) -> pd.Run:
    return here.run("sketch_check", REQUEST, "--from", str(here.root / FOLDER))


# --- no browser that works here -------------------------------------------------------------------


def test_with_none_found_the_text_alone_is_checked_and_what_would_open_it_is_named(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    names = ("One Browser", "Another")
    known = tuple(browser.Known(name, {}, ("no-such-program",)) for name in names)
    monkeypatch.setattr(browser, "KNOWN", known)
    done = checked(here)
    assert done.code == 0, done.out
    assert "not opened" in done.out and "One Browser, Another" in done.out
    assert "lettering" in done.out

    drawn(here, with_change("scale(.8)", "scale(.5)"))
    again = checked(here)
    assert again.code == 1 and "[placed]" in again.out and "not opened" in again.out


def test_one_that_misreads_the_checks_own_page_opens_no_sketch(here: World, listed: Any) -> None:
    does_not_start, misreads = listed({"exit": 1, "says": "out of order"}, {})
    done = checked(here)
    assert done.code == 0, done.out
    assert "not opened" in done.out
    for said in ("did not start", "out of order", str(does_not_start), str(misreads)):
        assert said in done.out
    assert not (here.root / FOLDER / "pictures").exists()


@pytest.mark.usefixtures("reads_rightly")
def test_one_a_sandbox_stops_on_the_sketch_counts_as_none_that_works(
    here: World, listed: Any
) -> None:
    fault = {"method": "Page.navigate", "kind": "die", "says": SANDBOX_WORDS[2]}
    listed({"fault": fault})
    done = checked(here)
    assert done.code == 0, done.out
    assert "not opened" in done.out and "a sandbox stopped it" in done.out
    assert "--no-sandbox" not in done.out


@pytest.mark.usefixtures("reads_rightly")
def test_the_version_a_browser_gives_is_told_with_no_sign_a_terminal_acts_on(
    here: World, listed: Any
) -> None:
    listed({"answers": {"Browser.getVersion": {"product": "Stand-in/1\x1b[2J"}}})
    done = checked(here)
    assert "Stand-in/1 [2J" in done.out and "\x1b" not in done.out


# --- one that stops, or hangs, on the sketch ------------------------------------------------------


@pytest.mark.usefixtures("reads_rightly")
@pytest.mark.parametrize(("kind", "became"), [("hang", "hung"), ("die", "stopped")])
def test_one_that_stops_or_hangs_on_the_sketch_is_a_finding(
    here: World, listed: Any, monkeypatch: pytest.MonkeyPatch, kind: str, became: str
) -> None:
    monkeypatch.setattr(browser, "CALL_SECONDS", 1.0)
    monkeypatch.setattr(browser, "CLOSE_SECONDS", 1.0)
    listed({"fault": {"method": "Runtime.callFunctionOn", "kind": kind}})
    done = checked(here)
    assert done.code == 1, done.out
    assert "[stops]" in done.out and f"browser {became} on the page" in done.out
    assert "Not reached: as the page loads" in done.out
    assert "not opened" not in done.out


@pytest.mark.usefixtures("reads_rightly")
def test_past_the_whole_runs_limit_the_states_not_reached_are_named(
    here: World, listed: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(browser, "WHOLE_SECONDS", 3.0)
    monkeypatch.setattr(browser, "CLOSE_SECONDS", 1.0)
    listed({"fault": {"method": "Runtime.callFunctionOn", "kind": "hang"}})
    done = checked(here)
    assert done.code == 1, done.out
    assert "[stops]" in done.out and "3 seconds" in done.out
    assert "Not reached: as the page loads" in done.out and "fewer states" in done.out


# --- validation -----------------------------------------------------------------------------------


def test_validation_starts_no_browser(
    here: World, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """`pkit validate` runs the capability's check, `check.py`, whatever a sketcher left."""
    its_browser, check_script = load_named("browser", "check.py")
    program = stand_in(tmp_path / "stand-in")
    known = its_browser.Known("Stand-in", {sys.platform: (str(program),)}, ())
    monkeypatch.setattr(its_browser, "KNOWN", (known,))
    assert run_main(check_script, "--json", cwd=here.root).returncode == 0
    assert not logged(program)
