"""What a thing in a field picture was for, where a field place says so, on the page of its report's
pictures (`pkit product research show-pictures`, DEC-012 point 6): the place, and each statement
with how many sources it has, or its mark, under the thing's line, leading nowhere, and a guess
still a guess; and the numbers of DEC-013 on the page of field places (`pkit product place show`),
the same as on the page of pictures, each leading to its line and back."""

from __future__ import annotations

import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import (
    BAR,
    GAUGE,
    LEVER,
    PLACE,
    data,
    lay,
    with_a_place,
)
from tests.product_development_viewer import FOLDER, PICTURES, PRODUCT, REPORT, Viewer
from tests.product_development_world import World, ok, write
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_pictures_page import articles, lines_of, looks, on_the_picture

PICTURES_PAGE = f"{PICTURES}/{REPORT}.html"
PLACES_PAGE = f".agent-workspace/product-development/places/{PRODUCT}.html"
RECORD = f"{FOLDER}/notes/{REPORT}.pictures.yaml"
#: A second report, whose pictures have the codes of the first's.
OTHER_REPORT = REPORT.replace("--01-lever-machines", "--02-steam-machines")
AT = "at “The barista's side”"
SAID_ONCE = "Their own page opens the passages, which nobody checked against their pages."
#: Words that would end the tag they stand in, and run a script of their own.
UNSAFE = "\"></p></li><script>document.title = 'reached'</script><img src=x onerror=alert(1)>"

#: What the viewer named in the picture of the bar, each with its place, and one with none.
IN_THE_BAR = [
    {"name": "Steam tap", "known": "seen", "sure": "guess", "at": [[260, 420]]},
    {"name": "Brewing lever", "known": "seen", "sure": "sure", "at": [[345, 90]]},
    {"name": "Drip tray", "known": "seen", "sure": "sure", "at": [[300, 660], [700, 660]]},
    {"name": "Smell of coffee", "known": "seen", "sure": "sure", "at": []},
]
NUMBERS = {"Brewing lever": "1", "Drip tray": "2", "Steam tap": "3"}


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The barista's side. Its picture of the bar has a title and places, and shows the lever and,
    as the steam tap the viewer guessed, the pressure gauge, whose purpose nobody found."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    world = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_a_place(world)
    record = world.read(RECORD)
    record["pictures"][0]["description"] |= {"title": "Bar with a lever", "things": IN_THE_BAR}
    write(root, RECORD, record)
    place = data()
    place["used-things"][0]["field-pictures"] = [{"picture": BAR, "things": ["Brewing lever"]}]
    place["used-things"][1]["field-pictures"] = [{"picture": BAR, "things": ["Steam tap"]}]
    place["used-things"][1]["purpose"] = "not-found"
    lay(world, place)
    return world


def pictures_page(here: World) -> str:
    ok(here, "research_show_pictures", REPORT, "--no-open")
    return (here.root / PICTURES_PAGE).read_text(encoding="utf-8")


def places_page(here: World) -> str:
    ok(here, "place_show", PRODUCT, "--no-open")
    return (here.root / PLACES_PAGE).read_text(encoding="utf-8")


def read(text: str) -> Any:
    return pd.LIB["markup"].read(text).root


def bar_of(here: World) -> Any:
    """The card of the picture of the bar on the page of its report's pictures."""
    return articles(read(pictures_page(here)))["pic-001"]


def purposes(line: Any) -> list[list[str]]:
    """What the line of a thing says it was for, a list of words for each used thing it is."""
    return [
        [each.words for each in tag.all() if each.name == "p"]
        for tag in line.all()
        if "purpose" in looks(tag)
    ]


# --- on the page of a report's pictures ---------------------------------------------------------


def test_a_thing_says_what_it_was_for_at_which_place_with_its_sources_or_its_mark(
    here: World,
) -> None:
    place = data()
    place["used-things"][0]["purpose"].append(
        {
            "words": "it set how strong the cup was",
            "holds-for": "machines without a spring",
            "sources": ["barista-memoir", "lost-page"],
        }
    )
    place["used-things"][0]["field-pictures"][0]["things"] = ["Brewing lever"]
    place["used-things"][1] |= {
        "purpose": "not-found",
        "field-pictures": [{"picture": BAR, "things": ["Steam tap"]}],
    }
    lay(here, place)
    lines = lines_of(bar_of(here))
    assert purposes(lines["Brewing lever"]) == [
        [
            f"What it was for, {AT}",
            "It pressed the water through the coffee.",
            "1 source",
            "It set how strong the cup was",
            "Only for: Machines without a spring",
            "2 sources 1 with no passage",
        ]
    ]
    assert purposes(lines["Steam tap"]) == [
        [f"What it was for, as “Boiler pressure gauge” {AT}", "Not found"]
    ]
    assert purposes(lines["Drip tray"]) == purposes(lines["Smell of coffee"]) == []


def test_a_guess_keeps_saying_so_beside_what_the_thing_was_for(here: World) -> None:
    line = lines_of(bar_of(here))["Steam tap"]
    assert line.words.startswith("3 Steam tap a guess") and purposes(line)
    [number] = [tag for tag in line.all() if "number" in looks(tag)]
    assert "unsure" in looks(number)


def test_what_a_thing_was_for_leads_nowhere_and_the_page_says_once_where_the_passages_are(
    here: World,
) -> None:
    root = read(pictures_page(here))
    leads = {
        tag.get("href")
        for block in root.all()
        if "purpose" in looks(block)
        for tag in block.all()
        if tag.has("href")
    }
    assert leads == set()
    assert root.words.count(SAID_ONCE) == 1


def test_a_picture_without_numbers_says_it_too(here: World) -> None:
    record = here.read(RECORD)
    for thing in record["pictures"][0]["description"]["things"]:
        thing["at"] = []
    write(here.root, RECORD, record)
    lines = lines_of(bar_of(here))
    assert purposes(lines["Brewing lever"])[0][:1] == [f"What it was for, {AT}"]


@pytest.mark.parametrize("what", ["the place", "the used thing"])
def test_what_is_set_aside_says_nothing_of_a_picture(here: World, what: str) -> None:
    place = data()
    aside = place if what == "the place" else place["used-things"][0]
    entry = {"state": "set-aside", "why": "nobody stood there", "by": pd.PERSON}
    aside["states"].append({**entry, "at": "2026-12-12T10:00:00+01:00"})
    place["used-things"][1]["field-pictures"] = "not-found"
    lay(here, place)
    text = pictures_page(here)
    assert "What it was for" not in read(text).words and SAID_ONCE not in read(text).words


def test_a_places_words_stand_as_text_and_the_page_loads_and_runs_nothing(here: World) -> None:
    place = data()
    place["name"] = place["used-things"][0]["name"] = UNSAFE
    place["used-things"][0]["purpose"][0] |= {"words": UNSAFE, "holds-for": UNSAFE}
    lay(here, place)
    root = read(pictures_page(here))
    [said] = purposes(lines_of(articles(root)["pic-001"])["Brewing lever"])
    assert said[1] == UNSAFE
    assert not [tag for tag in root.all() if tag.name == "script" or tag.has("onerror")]


# --- on the page of field places ----------------------------------------------------------------


def card(root: Any, picture: str) -> Any:
    return articles(root)[picture]


def marks(place: Any) -> list[tuple[str, str]]:
    """Each number on a picture, with where it stands."""
    return [(tag.words, tag.get("style")) for tag in on_the_picture(place)]


def test_a_picture_shows_the_same_numbers_as_on_the_page_of_its_report(here: World) -> None:
    there, on_places = bar_of(here), card(read(places_page(here)), BAR)
    assert marks(on_places) == marks(there) != []
    lines = lines_of(on_places)
    assert {name: lines[name].words.split()[0] for name in NUMBERS} == NUMBERS
    assert list(lines) == list(lines_of(there))


def test_each_number_leads_to_its_line_and_the_line_on_to_the_used_thing(here: World) -> None:
    root = read(places_page(here))
    held = {tag.get("id"): tag for tag in root.all() if tag.has("id")}
    bar = card(root, BAR)
    lines = lines_of(bar)
    for number in on_the_picture(bar):
        line = held[number.get("href").removeprefix("#")]
        assert line is lines[next(n for n, each in NUMBERS.items() if each == number.words)]
    for name, thing in (("Brewing lever", LEVER), ("Steam tap", GAUGE)):
        assert f"#{thing}" in {tag.get("href") for tag in lines[name].all() if tag.has("href")}


def test_a_used_thing_says_which_number_it_has_in_a_picture_and_that_it_was_guessed(
    here: World,
) -> None:
    root = read(places_page(here))
    things = articles(root)
    assert "Bar with a lever" in things[LEVER].words
    assert "An agent named there: Brewing lever (number 1)" in things[LEVER].words
    assert "An agent named there: Steam tap (number 3, a guess)" in things[GAUGE].words


def test_a_picture_nobody_looked_at_still_leads_back_to_what_it_shows(here: World) -> None:
    record = here.read(RECORD)
    del record["pictures"][0]["description"]
    record["pictures"][0]["not-looked-at"] = {"why": "no-run", "words": "no run could start"}
    write(here.root, RECORD, record)
    bar = card(read(places_page(here)), BAR)
    leads = {tag.get("href") for tag in bar.all() if tag.has("href")}
    assert {f"#{LEVER}", f"#{GAUGE}"} <= leads


def test_two_reports_pictures_of_one_code_keep_their_numbers_apart(here: World) -> None:
    for suffix in (".yaml", ".pictures.yaml"):
        text = (here.root / f"{FOLDER}/notes/{REPORT}{suffix}").read_text(encoding="utf-8")
        copied = here.root / f"{FOLDER}/notes/{OTHER_REPORT}{suffix}"
        copied.write_text(text.replace(REPORT, OTHER_REPORT), encoding="utf-8")
    folder = here.root / PICTURES
    shutil.copytree(folder, folder.with_name("steam-machines"))
    place = here.read(f"{FOLDER}/{PLACE}.yaml")
    other = BAR.replace(REPORT, OTHER_REPORT)
    place["used-things"][0]["field-pictures"].append({"picture": other, "things": ["Drip tray"]})
    lay(here, place)
    root = read(places_page(here))
    assert marks(card(root, other)) == marks(card(root, BAR)) != []
    named = [tag.get("id") for tag in root.all() if tag.has("id")]
    assert len(named) == len(set(named))


# --- in a real browser --------------------------------------------------------------------------


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module, since its start is slow."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as started:
        yield started


#: How far a number's middle lies from its place on the picture, in pixels, at the most.
OFF = """() => {
    const shown = document.querySelector('figure.numbered img').getBoundingClientRect();
    return Math.max(...[...document.querySelectorAll('figure.numbered .number')].map(each => {
        const at = each.getBoundingClientRect(), wants = getComputedStyle(each);
        const across = parseFloat(wants.getPropertyValue('--across')) / 100 * shown.width;
        const down = parseFloat(wants.getPropertyValue('--down')) / 100 * shown.height;
        return Math.hypot(at.x + at.width / 2 - shown.x - across,
            at.y + at.height / 2 - shown.y - down);
    }));
}"""


@pytest.mark.parametrize("page_of", [pictures_page, places_page])
@pytest.mark.parametrize("wide", [360, 1200])
def test_a_browser_shows_both_pages_whole_with_each_number_on_its_place(
    here: World, shared: Any, page_of: Any, wide: int
) -> None:
    place = here.read(f"{FOLDER}/{PLACE}.yaml")
    place["name"] = "side-" * 30
    place["used-things"][0]["purpose"][0]["words"] = "pressed-" * 30
    lay(here, place)
    page = shared.open(page_of(here), (wide, 740))
    assert page.ask("() => document.documentElement.scrollWidth") <= wide
    assert page.ask(OFF) < 2
    assert page.tried == [] and page.messages == []
