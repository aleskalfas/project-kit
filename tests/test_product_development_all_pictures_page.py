"""product-development's page of all of a product's pictures, `pkit product research show-pictures
--product <product>`, and that of one exploration's (DEC-010 point 10): every kept picture on one
file, in smaller copies the imaging library makes; topics, reports, pictures and used things opened
by a tap, with the page's script and without it, on a phone and a wide screen, and in a frame that
allows scripts alone; the search and the filters; the one script the policy names; how large the
page is; and its removal with a picture it holds.

Its command is run whole on the café of `test_product_development_all_pictures`, whose pictures'
descriptions a test writes as a look would. The last tests need a browser."""

from __future__ import annotations

import base64
import io
import re
import webbrowser
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from PIL import Image

from tests import product_development_world as pd
from tests.product_development_field_place import BAR, PLACE_FILE
from tests.product_development_models import GAGGIA
from tests.product_development_pages import WINDOWS, amiss_in
from tests.product_development_site import imaging_library
from tests.product_development_viewer import EXPLORATION, FOLDER, PRODUCT, REPORT
from tests.product_development_world import DECIDED, World, ok, snapshot, write
from tests.test_product_development_all_pictures import (
    ASKED,
    LIGHTS,
    PAGE,
    PUMP,
    SECOND,
    SHARED,
    bare,
    folder_of,
    here,
    record_of,
)
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_pictures_page import (
    ASKS,
    UNSAFE,
    articles,
    folded,
    take_in,
    told,
)
from tests.test_product_development_sketch_page_sizes import Shown, Window

__all__ = ["bare", "here", "imaging_library"]

pytestmark = [
    pytest.mark.process("the page's copies are made by the library's one process, whole path held"),
    pytest.mark.usefixtures("imaging_library", "nothing_opened"),
]

#: The page of the second exploration's pictures alone, and that of the first report's.
OF_SECOND = PAGE.replace(PRODUCT, SECOND)
OF_REPORT = f"{folder_of(REPORT)}/{REPORT}.html"

EVERY = {f"pic-1-{report}-{picture}" for report in range(1, 6) for picture in (1, 2, 3)} | {
    f"pic-2-1-{picture}" for picture in (1, 2, 3)
}


@pytest.fixture
def nothing_opened(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(webbrowser, "open", lambda _: True)


def page_of(here: World, *asked: str, at: str = PAGE) -> str:
    """The page the command builds, of the whole product where nothing else is `asked`, which must
    show pictures."""
    ok(here, "research_show_pictures", *(asked or ("--product", PRODUCT)), "--no-open")
    page = (here.root / at).read_text(encoding="utf-8")
    assert articles(read(page)), "the page shows no picture"
    return page


def read(page: str) -> Any:
    return pd.LIB["markup"].read(page).root


def classed(root: Any, name: str) -> list[Any]:
    """Each piece of the page `root` that carries the class `name`."""
    return [tag for tag in root.all() if name in tag.classes]


def lines(place: Any) -> list[str]:
    """What stands in `place`, a line for each piece right in it."""
    return [tag.words for tag in place.tags]


def small(root: Any) -> dict[str, Any]:
    """Each picture as it stands small, by its label, in the page's order."""
    return {tag.get("for").removeprefix("open-"): tag for tag in classed(root, "picture-tile")}


def shown_in(place: Any) -> list[Image.Image]:
    """The pictures `place` holds, each a file of its own."""
    addresses = [tag.get("src") for tag in place.all() if tag.name == "img"]
    return [Image.open(io.BytesIO(base64.b64decode(each.partition(",")[2]))) for each in addresses]


def change(here: World, report_id: str, number: int, changes: Callable[[Any], None]) -> None:
    """Change the record of the picture `number` of the report."""
    record = here.read(record_of(report_id))
    changes(record["pictures"][number - 1])
    write(here.root, record_of(report_id), record)


def describe(here: World, report_id: str, number: int, **described: Any) -> None:
    """Have the look have said so of the picture `number` of the report."""

    def changes(picture: Any) -> None:
        picture["description"] |= {key.replace("_", "-"): value for key, value in described.items()}

    change(here, report_id, number, changes)


def seen_by_nobody(picture: Any) -> None:
    del picture["description"]
    picture["not-looked-at"] = {"why": "no-run", "words": "no run could start", "told": "none"}


def drawn_as(
    here: World, report_id: str, number: int, size: tuple[int, int], file: bytes = b""
) -> None:
    """Put a picture of that size, or the bytes of another `file`, in the place of the picture
    `number` of the report, as if the look had kept it."""
    made = io.BytesIO()
    Image.new("RGB", size, (90, 60, 40)).save(made, "PNG")
    kept = file or made.getvalue()
    (here.root / folder_of(report_id) / f"pic-{number:03}.png").write_bytes(kept)
    digest = pd.LIB["field_pictures"].digest(kept)
    told_so = {"sha256": digest, "width": size[0], "height": size[1]}
    change(here, report_id, number, lambda picture: picture["file"].update(told_so))


def thing(name: str) -> dict[str, Any]:
    return {"name": name, "known": "seen", "sure": "sure", "at": [[500, 500]]}


# --- the page and what it holds ---------------------------------------------------------------


def test_one_command_builds_a_page_of_every_kept_picture_and_changes_nothing_else(
    here: World,
) -> None:
    ok(here, "research_remove_pictures", PUMP, "--picture", "pic-002", DECIDED)
    before = snapshot(here.root)
    said = ok(here, "research_show_pictures", "--product", PRODUCT)
    after = snapshot(here.root)
    assert after.keys() - before.keys() == {PAGE}
    assert {rel: data for rel, data in after.items() if rel != PAGE} == before
    root = read(after[PAGE].decode("utf-8"))
    assert small(root).keys() == articles(root).keys() == EVERY - {"pic-1-2-2"}
    assert f"`{PAGE}`" in said and "17 pictures" in said
    assert f"{len(after[PAGE]) / 1_000_000:.2f} MB" in said


def test_a_page_of_one_exploration_holds_its_pictures_alone_and_is_open_from_the_start(
    here: World,
) -> None:
    root = read(page_of(here, "--exploration", SECOND, at=OF_SECOND))
    assert small(root).keys() == {"pic-2-1-1", "pic-2-1-2", "pic-2-1-3"}
    [title] = [tag.words for tag in root.all() if tag.name == "h1"]
    assert title == "All pictures: Milan cafés"
    assert classed(root, "all-pictures-entry") == []


def test_the_menu_names_each_exploration_shortly_with_its_sentence_and_its_pictures(
    here: World,
) -> None:
    first, second, *_ = map(lines, classed(read(page_of(here)), "all-pictures-entry"))
    assert first == [
        "Espresso machines",
        "How old espresso machines were worked",
        "15 pictures in 5 reports",
    ]
    assert second == [
        "Milan cafés",
        "How the cafés of Milan set up their bars",
        "3 pictures in 1 report",
    ]


def test_a_groups_heading_says_what_its_reports_asked_about_and_one_group_has_none(
    here: World,
) -> None:
    first, second = classed(read(page_of(here)), "all-pictures-topic")
    assert [lines(tag) for tag in classed(first, "all-pictures-group")] == [
        ["In general", "6 pictures in 2 reports that asked about no one model"],
        ["Gaggia Classica", "3 pictures in 1 report that asked about it"],
        ["Faema E61", "6 pictures in 2 reports that asked about it"],
    ]
    assert classed(second, "all-pictures-group") == []
    asked = [lines(tag) for tag in classed(first, "all-pictures-fold-says")]
    assert ["Faema E61 pump", ASKED[PUMP], "3 pictures"] in asked


def test_each_card_says_its_own_models_or_that_nobody_was_asked(here: World) -> None:
    shows = {"shows": [{"model": GAGGIA, "from": "page"}], "by": pd.PERSON, "on": "2026-12-12"}
    change(here, PUMP, 1, lambda picture: picture.update(models=shows))
    change(here, PUMP, 2, lambda picture: picture.pop("models", None))
    cards = articles(read(page_of(here)))
    assert "Which model it shows: Gaggia Classica" in cards["pic-1-2-1"].words
    assert "Which model it shows: not asked yet" in cards["pic-1-2-2"].words


def test_a_picture_goes_by_its_short_name_with_its_title_on_its_card(here: World) -> None:
    title = "Lever machine, seen from the left of the bar"
    describe(here, PUMP, 1, title=title, short_name="Lever machine")
    root = read(page_of(here))
    [name] = [tag.words for tag in small(root)["pic-1-2-1"].all() if tag.name == "b"]
    card = articles(root)["pic-1-2-1"]
    [head] = [tag.words for tag in card.all() if tag.name == "h3" and title not in tag.words][:1]
    assert (name, head) == ("Lever machine", "Lever machine")
    assert title in [tag.words for tag in card.all() if tag.name == "p"]


def test_a_card_says_all_that_the_page_of_its_report_does(here: World) -> None:
    describe(here, REPORT, 1, things=[thing("brewing lever"), thing("Drip tray")])
    of_report = articles(read(page_of(here, REPORT, at=OF_REPORT)))
    of_all = articles(read(page_of(here)))
    for number in (1, 2, 3):
        there, card = of_report[f"pic-00{number}"], of_all[f"pic-1-1-{number}"]
        assert told(there).keys() == told(card).keys()
        for what, words in told(there).items():
            things = what == "The agent names in it"  # Each of which stands on a line there.
            assert told(card)[what] == (words.replace("; ", "") if things else words)
        assert "What it was for" in card.words or number != 1


def test_what_an_agent_names_stands_one_to_a_line_in_the_details(here: World) -> None:
    describe(here, PUMP, 1, things=[thing("Pump"), thing("Switch")])
    [details] = folded(articles(read(page_of(here)))["pic-1-2-1"])
    named = [tag.words for tag in details.all() if tag.name == "li"]
    assert named == ["1 Pump (seen, sure)", "2 Switch (seen, sure)"]


def test_a_small_picture_keeps_its_warning_and_its_card_says_more(here: World) -> None:
    describe(here, PUMP, 1, to_the_viewer={"any": True, "asks": ASKS})
    change(here, PUMP, 2, seen_by_nobody)
    root = read(page_of(here))
    tiles, cards = small(root), articles(root)
    assert "Words in it address whoever looks" in tiles["pic-1-2-1"].words
    assert ASKS in cards["pic-1-2-1"].words
    assert "Nobody looked at it" in tiles["pic-1-2-2"].words
    assert "Nobody looked at it: no run could start" in cards["pic-1-2-2"].words
    warned = [label for label, tile in tiles.items() if classed(tile, "base-warning")]
    assert warned == ["pic-1-2-1", "pic-1-2-2"]


def test_a_card_says_where_the_picture_lies_and_leads_to_its_whole_file(here: World) -> None:
    take_in(here)
    (here.root / folder_of(REPORT) / "pic-001.png").unlink()
    (here.root / folder_of(PUMP) / "pic-001.png").unlink()
    said = ok(here, "research_show_pictures", "--product", PRODUCT, "--no-open")
    cards = articles(read((here.root / PAGE).read_text(encoding="utf-8")))
    assert cards, "the page shows no picture"
    assert "In the project" in cards["pic-1-1-1"].words
    assert "On the computer alone, not in the project" in cards["pic-1-2-2"].words
    assert "Not shown: its file is not in this checkout" in cards["pic-1-2-1"].words
    assert "pic-1-2-1 is not shown: its file is not in this checkout" in said
    for label, folder in (
        ("pic-1-1-1", f"{FOLDER}/notes/{REPORT}.pictures"),
        ("pic-1-2-2", folder_of(PUMP)),
    ):
        [way] = [tag for tag in cards[label].all() if (tag.get("href") or "").endswith(".png")]
        led = (here.root / PAGE).parent / way.get("href")
        name = f"pic-00{label[-1]}.png"
        assert led.resolve() == (here.root / folder / name).resolve()
        assert "This page holds a smaller copy" in cards[label].words


# --- its copies -------------------------------------------------------------------------------


def test_each_picture_stands_twice_in_smaller_copies_by_what_it_is_or_by_its_shape(
    here: World,
) -> None:
    drawn_as(here, PUMP, 1, (1800, 1500))
    drawn_as(here, PUMP, 2, (1800, 1500))
    describe(here, PUMP, 2, kind="drawing")
    drawn_as(here, PUMP, 3, (1500, 1800))
    change(here, PUMP, 3, seen_by_nobody)
    drawn_as(here, SHARED, 1, (1800, 700))
    change(here, SHARED, 1, seen_by_nobody)
    page = page_of(here)
    root = read(page)
    assert page.count('src="data:image/webp;base64,') == 2 * len(EVERY)
    sizes = {
        label: [
            max(each.size)
            for place in (small(root), articles(root))
            for each in shown_in(place[label])
        ]
        for label in ("pic-1-2-1", "pic-1-2-2", "pic-1-2-3", "pic-1-3-1")
    }
    assert sizes == {
        "pic-1-2-1": [240, 800],
        "pic-1-2-2": [240, 1200],
        "pic-1-2-3": [240, 800],
        "pic-1-3-1": [240, 1200],
    }


def test_a_picture_the_library_cannot_copy_stays_whole_and_is_named(here: World) -> None:
    file = b"\x89PNG\r\n\x1a\nno picture"
    drawn_as(here, PUMP, 1, (60, 40), file)
    said = ok(here, "research_show_pictures", "--product", PRODUCT, "--no-open")
    assert "pic-1-2-1 stands on the page whole, since no smaller copy could be made" in said
    page = (here.root / PAGE).read_text(encoding="utf-8")
    assert page.count(base64.b64encode(file).decode("ascii")) == 2
    assert "a smaller copy" not in articles(read(page))["pic-1-2-1"].words


# --- by thing ---------------------------------------------------------------------------------


def test_a_thing_leads_to_its_pictures_only_where_a_field_place_names_one(here: World) -> None:
    listed = classed(read(page_of(here)), "all-pictures-thing")
    named = [lines(tag) for each in listed for tag in classed(each, "all-pictures-entry")]
    assert ["Brewing lever", "The barista's side", "1 picture"] in named
    for file in (here.root / FOLDER).glob("*--fp-*.yaml"):
        file.unlink()
    page = page_of(here)
    assert classed(read(page), "all-pictures-by-thing") == []
    assert "By thing" not in read(page).words


# --- how large it is --------------------------------------------------------------------------


def test_a_page_past_the_limit_names_a_page_for_each_exploration(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert "--exploration" not in ok(here, "research_show_pictures", "--product", PRODUCT)
    monkeypatch.setattr(pd.LIB["picture_limits"], "read_page", lambda: 10_000)
    said = ok(here, "research_show_pictures", "--product", PRODUCT)
    for exploration in (EXPLORATION, SECOND):
        assert f"pkit product research show-pictures --exploration {exploration}\n" in said
    alone = ok(here, "research_show_pictures", "--exploration", SECOND)
    assert "over 0.01 MB" in alone and "--exploration" not in alone


# --- removed ----------------------------------------------------------------------------------


def test_removing_a_picture_takes_away_each_page_that_holds_a_copy_of_it(here: World) -> None:
    of_first = PAGE.replace(PRODUCT, EXPLORATION)
    for asked in (
        ["--product", PRODUCT],
        ["--exploration", EXPLORATION],
        ["--exploration", SECOND],
    ):
        ok(here, "research_show_pictures", *asked, "--no-open")
    said = ok(here, "research_remove_pictures", PUMP, "--picture", "pic-001", DECIDED)
    assert f"`{PAGE}`" in said and f"`{of_first}`" in said
    assert not (here.root / PAGE).exists() and not (here.root / of_first).exists()
    assert (here.root / OF_SECOND).exists()
    assert "pic-1-2-1" not in small(read(page_of(here)))


# --- refused ----------------------------------------------------------------------------------


def refused(here: World, *asked: str) -> str:
    """Why the command refused, having written nothing."""
    before = snapshot(here.root)
    done = here.run("research_show_pictures", *asked)
    assert done.code == 1, done.out
    assert snapshot(here.root) == before
    return done.err


def test_what_the_location_does_not_hold_is_refused(here: World) -> None:
    assert "holds no product `bar`" in refused(here, "--product", "bar")
    for named in (f"{PRODUCT}--ex-009-cups", "../../etc", PRODUCT):
        assert f"holds no exploration `{named}`" in refused(here, "--exploration", named)


def test_a_product_or_an_exploration_that_keeps_no_picture_is_refused(here: World) -> None:
    named = ("--picture", "pic-001", "--picture", "pic-002", "--picture", "pic-003")
    ok(here, "research_remove_pictures", LIGHTS, *named, DECIDED)
    assert f"no report on `{SECOND}` keeps a picture" in refused(here, "--exploration", SECOND)
    ok(here, "new_product", "tea-house")
    assert "no report on `tea-house` keeps a picture" in refused(here, "--product", "tea-house")


def test_a_computer_without_the_library_is_told_what_installs_it(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pd.LIB["redrawing"], "_START", ("false",))
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("uv", "sync", "the-library"))
    assert "`uv sync the-library` installs it" in refused(here, "--product", PRODUCT)


# --- in a browser -----------------------------------------------------------------------------


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module, since its start is slow."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as started:
        yield started


PHONE, WIDE = Window(390, 844, True, 0), Window(1280, 900, False, 0)

#: The one script of the page, which a viewer that runs none leaves out.
SCRIPT = re.compile(r"<script>.*?</script>", re.DOTALL)

#: Each key a person presses here, with the number and the letter a browser knows it by.
KEYS = {
    "Tab": (9, ""),
    "Enter": (13, "\r"),
    "Escape": (27, ""),
    " ": (32, " "),
    "ArrowDown": (40, ""),
}

#: What of `what` a person sees, each by its words.
SEEN = """(what) => [...document.querySelectorAll(what)]
  .filter(each => each.getClientRects().length).map(each => each.innerText.trim())"""


class Person:
    """A person at a page `text` in a `window`: what they see, and what they press."""

    def __init__(self, browser: Any, text: str, window: Window) -> None:
        self.page = browser.open(text, (window.width, window.height))
        self.shown = Shown(self.page, window)

    def sees(self, what: str) -> list[str]:
        return self.page.ask(SEEN, what)

    def presses(self, what: str) -> None:
        """Press the first that `what` selects and that they see, once it stands in the window."""
        pressed = self.page.ask(
            """(what) => { document.documentElement.style.scrollBehavior = 'auto';
              const all = [...document.querySelectorAll(what)];
              const each = all.find(e => e.getClientRects().length);
              each?.scrollIntoView({block: 'center'});
              const at = each?.getBoundingClientRect();
              return at && [at.x + at.width / 2, at.y + at.height / 2]; }""",
            what,
        )
        assert pressed, f"nobody sees `{what}`"
        self.shown.press_at(*pressed)

    def keys(self, *names: str) -> None:
        """Press the keys `names`, one after another, wherever the focus stands."""
        for name in names:
            number, letter = KEYS[name]
            pressed = {"key": name, "windowsVirtualKeyCode": number}
            self.shown._tell("Input.dispatchKeyEvent", type="keyDown", text=letter, **pressed)
            self.shown._tell("Input.dispatchKeyEvent", type="keyUp", **pressed)
        self.page.wait(0.2)

    def pictures(self) -> list[str]:
        """The labels of the small pictures they see, in the page's order."""
        return [each.splitlines()[-1] for each in self.sees(".picture-tile")]

    def searches(self, words: str) -> list[str]:
        assert self.sees("input[type=search]"), "nobody sees a search"
        self.page.ask(
            "words => { const field = document.querySelector('input[type=search]');"
            " field.value = words; field.dispatchEvent(new Event('input')); }",
            words,
        )
        return self.pictures()

    def chooses(self, of: str, words: str) -> list[str]:
        self.page.ask(
            """(of, words) => { const each = document.querySelector(`select[name=${of}]`);
              each.value = [...each.options].find(one => one.text === words).value;
              each.dispatchEvent(new Event('change')); }""",
            of,
            words,
        )
        return self.pictures()

    def answer(self) -> str:
        [said] = self.sees(".all-pictures-found")
        return said


@pytest.mark.parametrize("window", [PHONE, WIDE], ids=["phone", "wide"])
@pytest.mark.parametrize("scripted", [True, False], ids=["script", "no-script"])
def test_a_person_opens_a_topic_a_report_and_a_picture_and_goes_back(
    here: World, shared: Any, window: Window, scripted: bool
) -> None:
    text = page_of(here)
    person = Person(shared, text if scripted else SCRIPT.sub("", text), window)
    menu = person.sees(".all-pictures-entry b")
    assert menu == ["Espresso machines", "Milan cafés", "By thing"]
    assert person.pictures() == []
    assert bool(person.sees("input[type=search]")) is scripted
    assert bool(person.sees(".all-pictures-no-script")) is not scripted

    person.presses("[for=all-pictures-topic-1]")
    assert person.sees(".all-pictures-entry") == []
    assert person.sees(".all-pictures-topic h2") == ["Espresso machines"]
    assert len(person.sees(".all-pictures-report")) == 5 and person.pictures() == []

    person.presses("[data-report='1-2'] summary")
    assert person.pictures() == ["pic-1-2-1", "pic-1-2-2", "pic-1-2-3"]
    assert person.sees("article") == []

    person.presses("[for='open-pic-1-2-2']")
    assert len(person.sees("article")) == 1 and person.sees("#pic-1-2-2")
    under = person.page.ask(
        "() => { const [tile, card] = ['#open-pic-1-2-2', '#pic-1-2-2'].map(each =>"
        " document.querySelector(each).closest('li').getBoundingClientRect());"
        " return card.top - tile.bottom }"
    )
    assert 0 <= under <= 20

    person.presses("[for='open-pic-1-2-3']")
    assert len(person.sees("article")) == 1 and person.sees("#pic-1-2-3")
    person.presses("#pic-1-2-3 a[href*='-place-'], #pic-1-2-3 .picture-numbers-row")
    assert len(person.sees("article")) == 1

    person.presses(".all-pictures-bar label")
    assert person.sees("article") == [] and len(person.pictures()) == 3
    person.presses(".all-pictures-back")
    assert person.sees(".all-pictures-entry b") == menu
    assert person.page.messages == []


@pytest.mark.parametrize("scripted", [True, False], ids=["script", "no-script"])
def test_the_keyboard_alone_opens_a_topic_a_report_and_a_picture(
    here: World, shared: Any, scripted: bool
) -> None:
    text = page_of(here)
    person = Person(shared, text if scripted else SCRIPT.sub("", text), WIDE)
    person.page.ask("() => document.querySelector('#all-pictures-menu').focus()")
    person.keys("ArrowDown")
    assert person.sees(".all-pictures-topic h2") == ["Espresso machines"]
    person.keys("Tab", "Tab", "Enter", "Tab")
    opened = person.pictures()
    assert len(opened) == 3 and person.sees("article") == []
    person.keys(" ")
    assert person.sees(f"#{opened[0]}")
    person.keys("ArrowDown")
    assert person.sees(f"#{opened[1]}") and len(person.sees("article")) == 1
    if scripted:
        person.keys("Escape")
        assert person.sees("article") == [] and person.pictures() == opened
        person.keys(" ")
        assert person.sees(f"#{opened[1]}")


@pytest.mark.parametrize("scripted", [True, False], ids=["script", "no-script"])
def test_a_thing_shows_its_pictures_from_every_report_and_no_other(
    here: World, shared: Any, scripted: bool
) -> None:
    place = here.read(PLACE_FILE)
    pump = f"{PUMP}--pic-002"
    place["used-things"][0]["field-pictures"].append({"picture": pump, "things": ["Pump"]})
    write(here.root, PLACE_FILE, place)
    describe(here, PUMP, 2, things=[thing("Pump")])
    text = page_of(here)
    person = Person(shared, text if scripted else SCRIPT.sub("", text), PHONE)
    person.presses("[for=all-pictures-things]")
    assert "Brewing lever" in person.sees(".all-pictures-thing .all-pictures-entry b")
    assert "Espresso machines" not in person.sees(".all-pictures-entry b")
    person.presses("[for=all-pictures-thing-1]")
    assert person.pictures() == ["pic-1-1-1", "pic-1-2-2"]
    assert person.sees(".all-pictures-of-report b") == ["Lever machines", "Faema E61 pump"]
    assert "2 pictures from 2 reports" in " ".join(person.sees(".all-pictures-thing"))
    person.presses("[for='open-pic-1-2-2']")
    assert person.sees("#pic-1-2-2")
    person.presses(".all-pictures-thing .all-pictures-back")
    assert "Brewing lever" in person.sees(".all-pictures-thing .all-pictures-entry b")
    assert person.sees("article") == [] and person.pictures() == []


@pytest.fixture
def told_apart(here: World) -> World:
    """The café, whose pictures go by names that tell them apart."""
    names = {
        (PUMP, 1): ("Handwheels of the boiler", ["Thermometer"], "The bar in Milan, 1956"),
        (PUMP, 2): ("Front plate", ["Hand wheel", "Gläser"], "A café, seen by night"),
        (PUMP, 3): ("Row of batteries", ["Switches"], "Beside the till"),
        (LIGHTS, 1): ("Glass lamp", ["Shelf"], "Over the counter"),
        (LIGHTS, 2): ("Two lamps", ["Valve"], UNSAFE),
    }
    for (report_id, number), (title, things, caption) in names.items():
        named = {"title": title, "short_name": title, "things": [thing(each) for each in things]}
        describe(here, report_id, number, **named)
        change(here, report_id, number, lambda each, said=caption: each.update(caption=said))
    place = here.read(PLACE_FILE)
    place["used-things"][0]["other-names"] = [
        {"name": "Portafilter arm", "sources": ["lever-manual"]}
    ]
    write(here.root, PLACE_FILE, place)
    return here


@pytest.mark.parametrize(
    ("words", "labels"),
    [
        ("batteries", ["pic-1-2-3"]),
        ("thermometer", ["pic-1-2-1"]),
        ("1956", ["pic-1-2-1"]),
        ("handwheel", ["pic-1-2-1", "pic-1-2-2"]),
        ("hand wheel", ["pic-1-2-1", "pic-1-2-2"]),
        ("hand wheels", ["pic-1-2-1", "pic-1-2-2"]),
        ("hand-wheels", ["pic-1-2-1", "pic-1-2-2"]),
        ("HANDWHEELS", ["pic-1-2-1", "pic-1-2-2"]),
        ("battery", ["pic-1-2-3"]),
        ("switch", ["pic-1-2-3"]),
        ("valves", ["pic-2-1-2"]),
        ("lamps", ["pic-2-1-1", "pic-2-1-2"]),
        ("shelves", ["pic-2-1-1"]),
        ("cafe", ["pic-1-2-2"]),
        ("glaser", ["pic-1-2-2"]),
        ("wheel milan", ["pic-1-2-1"]),
        ("wheel lamp", []),
        ("portafilter arms", ["pic-1-1-1"]),
        ("pic-1-2-3", ["pic-1-2-3"]),
        ("1-2-3", ["pic-1-2-3"]),
        ("onerror", ["pic-2-1-2"]),
    ],
    ids=lambda given: given.replace(" ", "-") if isinstance(given, str) else "",
)
def test_a_search_finds_a_picture_by_what_is_said_of_it_however_it_is_written(
    told_apart: World, shared: Any, words: str, labels: list[str]
) -> None:
    assert Person(shared, page_of(told_apart), WIDE).searches(words) == labels


def test_while_a_person_searches_every_topic_with_a_find_stands_open_and_the_menu_goes(
    told_apart: World, shared: Any
) -> None:
    found = Person(shared, page_of(told_apart), WIDE)
    found.presses("[for=all-pictures-topic-2]")
    assert found.searches("e")  # As they type, what they had open gives way.
    assert found.searches("milan glass") == []
    assert found.answer() == "Nothing found. Try fewer words, or another word for the same thing."
    found.searches("wheel")
    assert found.sees(".all-pictures-topic h2") == ["Espresso machines"]
    assert found.sees(".all-pictures-of-report") == ["Faema E61 pump 2 of 3 pictures"]
    assert found.sees(".all-pictures-entry") == []
    assert found.answer() == "Found 2 of 18 pictures"
    found.presses("[for='open-pic-1-2-1']")
    assert found.sees("#pic-1-2-1")
    found.searches("lamp")
    assert found.sees("article") == []
    found.presses(".all-pictures-clear")
    assert found.sees(".all-pictures-topic h2") == ["Milan cafés"] and found.pictures() == []
    assert found.answer() == "Searches all 18 pictures"


def test_filters_narrow_what_is_found_and_only_those_with_a_choice_are_there(
    here: World, shared: Any
) -> None:
    describe(here, PUMP, 1, against_looked_for={"shown": "in-part", "why": "The end is cut off."})
    text = page_of(here)
    person = Person(shared, text, WIDE)
    person.presses(".all-pictures-finder summary")
    assert person.chooses("shown", "Shows part of it") == ["pic-1-2-1"]
    assert person.chooses("topic", "Milan cafés") == []
    assert person.answer() == "Nothing found. Or choose fewer filters."
    assert person.chooses("shown", "All of them") == ["pic-2-1-1", "pic-2-1-2", "pic-2-1-3"]
    assert person.chooses("topic", "All topics") == []
    assert len(person.chooses("report", "Lever length")) == 3
    assert "pic-1-1-1" in person.chooses("report", "All reports") + person.chooses(
        "models", "Gaggia Classica"
    )
    for report_id in (REPORT, *ASKED):
        for number in (1, 2, 3):
            change(here, report_id, number, lambda each: each.pop("models", None))
    without = read(page_of(here))
    named = [tag.get("name") for tag in without.all() if tag.name == "select"]
    assert named == ["topic", "report", "shown"]


def test_a_link_opens_the_picture_it_names_whatever_stood_open(here: World, shared: Any) -> None:
    person = Person(shared, page_of(here), PHONE)
    person.searches("nothing has this name")
    person.page.ask("() => { location.hash = '#pic-2-1-3' }")
    person.page.wait(0.3)
    assert person.sees("#pic-2-1-3") and len(person.sees("article")) == 1
    assert person.sees(".all-pictures-topic h2") == ["Milan cafés"]
    top = person.page.ask(
        "() => document.querySelector('#open-pic-2-1-3').closest('li').getBoundingClientRect().top"
    )
    assert 0 <= top < PHONE.height / 2


def test_every_word_stays_text_and_the_page_runs_its_own_script_and_loads_nothing(
    here: World, shared: Any
) -> None:
    named = {"title": UNSAFE, "short_name": UNSAFE, "things": [thing(UNSAFE)], "visible": UNSAFE}
    describe(here, PUMP, 1, **named)
    change(here, PUMP, 1, lambda picture: picture.update(caption=UNSAFE))
    note = f"{FOLDER}/notes/{PUMP}.yaml"
    write(here.root, note, here.read(note) | {"question": UNSAFE})
    text = page_of(here)
    person = Person(shared, text, WIDE)
    person.searches("script onerror")
    assert person.pictures() == ["pic-1-2-1"]
    person.presses("[for='open-pic-1-2-1']")
    assert UNSAFE in person.sees("#pic-1-2-1")[0]
    assert person.page.ask("() => document.title") == f"All pictures: {PRODUCT}"
    assert person.page.ask("() => document.querySelectorAll('script').length") == 1
    assert person.page.tried == [] and person.page.messages == []
    planted = text.replace("</main>", "<script>document.title = 'reached'</script></main>")
    assert Person(shared, planted, WIDE).page.ask("() => document.title") != "reached"


@pytest.mark.parametrize("window", WINDOWS.values(), ids=WINDOWS)
def test_all_that_opens_fits_a_phone_and_a_finger(here: World, shared: Any, window: Window) -> None:
    long = "lever" * 40
    named = {"title": long, "short_name": long, "things": [thing(long)], "visible": long}
    describe(here, REPORT, 1, **named)
    place = here.read(PLACE_FILE)
    place["used-things"][0] |= {
        "name": long,
        "other-names": [{"name": long, "sources": ["lever-manual"]}],
        "field-pictures": [{"picture": BAR, "things": [long]}],
    }
    write(here.root, PLACE_FILE, place)
    person = Person(shared, page_of(here), window)
    found = {"menu": amiss_in(person.shown, window)}
    person.presses("[for=all-pictures-things]")
    found["things"] = amiss_in(person.shown, window)
    person.presses("[for=all-pictures-thing-1]")
    person.presses("[for='open-pic-1-1-1']")
    found["thing"] = amiss_in(person.shown, window)
    person.page.ask("() => { document.querySelector('#all-pictures-topic-1').click() }")
    person.presses("[for='open-pic-1-1-1']")
    found["topic"] = amiss_in(person.shown, window)
    person.searches("lever")
    found["search"] = amiss_in(person.shown, window)
    assert {where: faults for where, faults in found.items() if faults} == {}


def test_the_page_works_in_a_frame_that_allows_scripts_alone(here: World, shared: Any) -> None:
    """Nothing reads into such a frame, so what stands there is held to be drawn as the page alone
    is, before and after a tap that opens a topic."""
    text = page_of(here)
    held = text.replace("&", "&amp;").replace('"', "&quot;")
    framed = (
        "<!doctype html><style>body{margin:0}iframe{display:block;width:100vw;height:100vh;"
        f'border:0}}</style><iframe sandbox="allow-scripts" srcdoc="{held}"></iframe>'
    )
    alone, inside = (_before_and_after_a_tap(Person(shared, each, WIDE)) for each in (text, framed))
    assert inside == alone and alone[0] != alone[1]


def _before_and_after_a_tap(person: Person) -> tuple[bytes, bytes]:
    """What the window shows as the page opens, and once the first entry of the menu, which stands
    at one place however the page is held, was pressed."""
    person.page.wait(0.5)
    before = _drawn(person)
    person.shown.press_at(400, 350)
    person.page.wait(0.5)
    return before, _drawn(person)


def _drawn(person: Person) -> bytes:
    """What the window shows, its scroll bar left out."""
    seen = Image.open(io.BytesIO(person.page.picture())).convert("RGB")
    return seen.crop((0, 0, seen.width - 20, WIDE.height)).tobytes()
