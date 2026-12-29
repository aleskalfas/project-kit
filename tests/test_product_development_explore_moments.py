"""How the sketch explorer tells a day and a time (#4236): in the form of the reader's own language
and region, on their own clock with its zone named, and, where a file changed by hand gives no zone,
by the hour written there, said to have none.

Read in a real browser set to a region, and skipped where `test_product_development_browser` has
none."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests import test_product_development_explore as cart
from tests.product_development_world import World
from tests.test_product_development_browser import shared_browser_in

browser = pd.LIB["browser"]

#: Every moment of the cart is written on this day, from this hour on, an hour ahead of UTC.
WRITTEN = pd.MORNING.isoformat(timespec="minutes")[:16]
SKETCH_FILE = f"{cart.HOME}/{cart.SKETCH}/{cart.SKETCH}.yaml"


@dataclass(frozen=True)
class Region:
    """A reader's language with their region, and where their clock stands."""

    locale: str
    zone: str


PRAGUE = Region("cs-CZ", "Europe/Prague")
LONDON = Region("en-GB", "Europe/London")
HONOLULU = Region("en-US", "Pacific/Honolulu")

Reads = Callable[[Region, str], str]


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module, since its start is slow."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), browser) as started:
        yield started


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    world = pd.world(tmp_path, monkeypatch)
    monkeypatch.setattr("webbrowser.open", lambda _: True)
    cart.with_a_street_sketched(world)
    cart.with_views_kept(world)
    return world


@pytest.fixture
def reads(shared: Any, here: World, monkeypatch: pytest.MonkeyPatch) -> Reads:
    """What the explorer of the coffee cart says at an address, to a reader of a region."""

    def read(region: Region, at: str) -> str:
        with monkeypatch.context() as patch:
            held = (
                ("Emulation.setLocaleOverride", {"locale": region.locale}),
                ("Emulation.setTimezoneOverride", {"timezoneId": region.zone}),
            )
            patch.setattr(browser, "HOLDS", (*browser.HOLDS, *held))
            page = shared.open(cart.page_of(here, "--no-open"), (1400, 3000))
        cart.goes(page, at)
        said = page.ask(cart.WORDS)
        assert page.messages == []
        # Some languages part a time from what follows it by a space of another width.
        return re.sub(r"[^\S\n]+", " ", said)

    return read


@pytest.mark.parametrize(
    ("region", "day", "time"),
    [
        (PRAGUE, "11. 12. 2026", "9:00 SEČ"),
        (LONDON, "11 Dec 2026", "08:00 GMT"),
        (HONOLULU, "Dec 10, 2026", "10:00 PM HST"),
    ],
    ids=["prague", "london", "honolulu"],
)
def test_each_day_and_time_is_in_the_readers_form_and_on_their_clock(
    reads: Reads, region: Region, day: str, time: str
) -> None:
    told = {at: reads(region, at) for at in ("history", cart.SKETCH, cart.HOUSES_VIEW)}
    assert [each for each in told["history"].splitlines() if each][:2] == ["History", day]
    assert re.search(rf"^{re.escape(time)}\S* · by {pd.PERSON}$", told["history"], re.MULTILINE)
    drawn = drawn_at(told[cart.SKETCH])
    assert day in drawn and time in drawn
    versions = told[cart.SKETCH].partition("Versions")[2].partition("History")[0]
    assert versions.count(day) == versions.count(time) == 2
    retired = told[cart.HOUSES_VIEW].partition("Retired")[2].partition("Why")[0]
    assert day in retired and time in retired
    for at, said in told.items():
        assert not re.search(r"\d{4}-\d\d-\d\d", said), at


def test_a_time_with_no_zone_is_told_by_the_hour_written_and_said_to_have_none(
    reads: Reads, here: World
) -> None:
    write_drawn_at(here, f"{WRITTEN}:00")
    for region, told in (
        (PRAGUE, "11. 12. 2026 9:00 (no time zone given)"),
        (HONOLULU, "Dec 11, 2026, 9:00 AM (no time zone given)"),
    ):
        assert drawn_at(reads(region, cart.SKETCH)) == told
    history = reads(HONOLULU, "history")
    assert "Dec 11, 2026\n" in history and "9:00 AM (no time zone given) · by product" in history


@pytest.mark.parametrize(
    ("written", "told"),
    [
        ("2026-12-11", "Dec 11, 2026"),  # A day alone is the same day everywhere.
        ("2026-02-31T09:00:00+01:00", "2026-02-31T09:00:00+01:00"),
        ("one morning", "one morning"),
    ],
)
def test_what_is_no_moment_is_told_as_far_as_it_can_be_read(
    reads: Reads, here: World, written: str, told: str
) -> None:
    write_drawn_at(here, written)
    assert drawn_at(reads(HONOLULU, cart.SKETCH)) == told


def drawn_at(said: str) -> str:
    """When a sketch's page has `said` it was drawn."""
    found = re.search(r"^Drawn at\n+(.*)$", said, re.MULTILINE)
    assert found, said
    return found[1]


def write_drawn_at(here: World, written: str) -> None:
    """Have each version of the sketch say it was drawn at `written`, as a file changed by hand
    might."""
    data = pd.kept(here, SKETCH_FILE)
    for version in data["versions"]:
        version["at"] = written
    pd.write(here.root, SKETCH_FILE, data)
