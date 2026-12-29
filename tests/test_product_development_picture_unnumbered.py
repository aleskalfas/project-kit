"""Why a field picture that stands large has no numbers, on both pages that show one so: the page of
a report's pictures (`pkit product research show-pictures`) and that of field places (`pkit product
place show`), each built by its command (DEC-013 points 2 and 3). One looked at before places were
kept says so, and whether a second look can add them; one looked at since, in which the agent could
point at nothing, says that; one with numbers, one nobody looked at and one not shown say neither.
Where no second look may be taken, the line names what stands against it as the person knows it, and
the command that refuses the look names it by its id.
The last test needs a browser."""

from __future__ import annotations

import re
import webbrowser
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import BAR, BOILER, PLACE, with_a_place
from tests.product_development_viewer import PICTURES, REPORT, Viewer
from tests.product_development_world import DECIDED, World, ok, write
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_picture_purposes import places_page
from tests.test_product_development_pictures_page import RECORD, page_of, with_places
from tests.test_product_development_second_look import names_a_picture
from tests.test_product_development_sketch_field_pictures import (
    AGAIN,
    REQUEST,
    named,
    redrawing,
    with_a_machine,
    with_a_sketch,
)

BEFORE = "No numbers yet: this picture was looked at before they existed."
SINCE = "No numbers: the agent that looked could not point at any one thing in this picture."
CAN = "A second look can add them"
CANNOT = "A second look cannot add them: "
AT_THE_PLACE = (
    'what is written at the place "The barista\'s side" builds on what the first look said.'
)
SAID = re.compile(r"No numbers\b")
#: The pictures of the report's page: one with numbers, one looked at since, one before, one nobody
#: looked at, and one whose words address whoever looks.
NUMBERED, POINTLESS, OLDER = "pic-002", "pic-005", "pic-001"
UNSEEN, ADDRESSING = "pic-004", "pic-003"


@pytest.fixture
def bare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A project with no file of the capability's yet, where no page opens."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    monkeypatch.setattr(webbrowser, "open", lambda _: True)
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    return World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))


def looked_at_since(here: World, picture_id: str) -> None:
    """Have the agent that looked at the picture have pointed at nothing."""
    record = here.read(RECORD)
    [seen] = [each["description"] for each in record["pictures"] if each["id"] == picture_id]
    seen["title"] = "Bar at night"
    for thing in seen["things"]:
        thing["at"] = []
    write(here.root, RECORD, record)


@pytest.fixture
def report(bare: World) -> World:
    """A report with a picture of each case."""
    with_places(bare)
    looked_at_since(bare, f"{REPORT}--{POINTLESS}")
    return bare


@pytest.fixture
def places(bare: World) -> World:
    """A field place that names two pictures without numbers: the bar, looked at before, and the
    boiler, looked at since."""
    with_a_place(bare)
    record = bare.read(RECORD)
    del record["pictures"][0]["description"]["title"]
    write(bare.root, RECORD, record)
    looked_at_since(bare, BOILER)
    return bare


def why(text: str, picture: str) -> str:
    """What the card of `picture` says of having no numbers, near the picture, once at the most."""
    [card] = [tag for tag in pd.LIB["markup"].read(text).root.all() if tag.get("id") == picture]
    [figure] = [tag for tag in card.all() if tag.name == "figure"]
    assert len(SAID.findall(card.words)) == len(SAID.findall(figure.words)) <= 1
    return next((t.words for t in figure.all() if t.name == "p" and SAID.match(t.words)), "")


def refused(here: World, picture_id: str) -> str:
    """Why the command that looks once more refuses the picture."""
    done = here.run("research_look_again", picture_id, DECIDED)
    assert done.code == 1, (done.out, done.err)
    return done.err


def test_a_picture_looked_at_before_places_says_so_and_that_a_second_look_can_add_them(
    report: World,
) -> None:
    said = why(page_of(report), OLDER)
    assert said.startswith(f"{BEFORE} {CAN}")


def test_one_no_second_look_may_be_taken_at_says_why_not(report: World) -> None:
    said = why(page_of(report), ADDRESSING)
    assert said.startswith(f"{BEFORE} {CANNOT}words in this picture address whoever looks")


def test_one_a_sketch_request_names_says_which_by_its_question_and_the_command_by_its_id(
    report: World,
) -> None:
    names_a_picture(report, OLDER)
    said = why(page_of(report), OLDER)
    asked = 'the request for a sketch that answers "What is pulled?"'
    assert said == f"{BEFORE} {CANNOT}{asked} builds on what the first look said."
    assert f"`{REQUEST}`" in refused(report, f"{REPORT}--{OLDER}")


def test_one_only_a_request_to_draw_again_names_says_the_question_of_its_sketch(
    report: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pd.LIB["browser"], "KNOWN", ())
    with_a_machine(report)
    with_a_sketch(report)
    ok(report, "sketch_request_redraw", *redrawing(*named(f"{REPORT}--{OLDER}")), DECIDED)
    said = why(page_of(report), OLDER)
    asked = 'the request for a sketch that answers "What is pulled?"'
    assert said == f"{BEFORE} {CANNOT}{asked} builds on what the first look said."
    assert f"`{AGAIN}`" in refused(report, f"{REPORT}--{OLDER}")


def test_one_looked_at_since_says_that_the_agent_could_point_at_nothing(report: World) -> None:
    assert why(page_of(report), POINTLESS) == SINCE


@pytest.mark.parametrize("picture", [NUMBERED, UNSEEN])
def test_one_with_numbers_or_that_nobody_looked_at_says_neither(
    report: World, picture: str
) -> None:
    assert why(page_of(report), picture) == ""


def test_one_that_is_not_shown_says_neither(report: World) -> None:
    (report.root / PICTURES / f"{OLDER}.png").unlink()
    assert why(page_of(report), OLDER) == ""


def test_the_page_of_field_places_says_each_too_and_offers_no_look_that_would_be_refused(
    places: World,
) -> None:
    page = places_page(places)
    assert why(page, BAR) == f"{BEFORE} {CANNOT}{AT_THE_PLACE}"
    assert f"`{PLACE}`" in refused(places, BAR)
    assert why(page, BOILER) == SINCE
    assert CAN not in page
    of_report = page_of(places)
    assert why(of_report, "pic-001") == why(page, BAR)


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module, since its start is slow."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as started:
        yield started


#: Of the line that says why `picture` has no numbers: whether it stands under the picture itself,
#: whole within the window's width, and in the open.
STANDS = """(picture) => {
    const figure = document.getElementById(picture).querySelector('figure');
    const line = [...figure.querySelectorAll('p')].find(p => /^No numbers/.test(p.textContent));
    const box = line.getBoundingClientRect(), image = figure.querySelector('img');
    return {under: box.top >= image.getBoundingClientRect().bottom,
        within: box.left >= 0 && box.right <= innerWidth && line.scrollWidth <= line.clientWidth,
        open: line.checkVisibility() && box.height > 0};
}"""


@pytest.mark.parametrize("wide", [360, 1200])
def test_the_line_stands_whole_under_its_picture_on_a_phone_as_on_a_wide_screen(
    places: World, shared: Any, wide: int
) -> None:
    for page, pictures in (
        (page_of(places), ("pic-001", "pic-002")),
        (places_page(places), (BAR, BOILER)),
    ):
        shown = shared.open(page, (wide, 740))
        for picture in pictures:
            assert shown.ask(STANDS, picture) == {"under": True, "within": True, "open": True}
