"""product-development's page of a product's field places (`pkit product place show`, DEC-012 point
6): the places as a list that leads to each; each with its account, its steps in their order, its
things and its open questions; what holds nothing, and each of two statements that disagree, in the
open; each statement opening its passages, and those no source has in the open; each picture with
its owner, its licence and any warning, or why it is not shown; nothing on it loaded or run, in its
markup and in a real browser, on a phone and on a wide screen; the page taken away with a picture it
holds; and each refusal, writing nothing."""

from __future__ import annotations

import base64
import subprocess
import webbrowser
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import (
    BAR,
    BOILER,
    EVIDENCE,
    GAUGE,
    HANDLE,
    LEVER,
    ORDER,
    PASSAGES,
    PLACE,
    data,
    lay,
    with_a_place,
    with_a_report,
)
from tests.product_development_viewer import FOLDER, PICTURES, PRODUCT, REPORT, Viewer
from tests.product_development_world import DECIDED, World, ok, snapshot, started, write
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_pictures_page import drawn

PAGE = f".agent-workspace/product-development/places/{PRODUCT}.html"
RECORD = f"{FOLDER}/notes/{REPORT}.pictures.yaml"
TILL = f"{PRODUCT}--fp-002-the-till"
OLD_BAR = f"{PRODUCT}--fp-003-the-old-bar"
UNCHECKED = "nobody checked it against its page"
#: Words that would end the tag they stand in, and run a script of their own.
UNSAFE = "\"></p></details><script>document.title = 'reached'</script><img src=x onerror=alert(1)>"


def other(place_id: str, name: str, **more: Any) -> dict[str, Any]:
    """A place that holds its name alone, and what `more` gives."""
    kept = {key: data()[key] for key in ("pkit_schema", "schema_version", "states")}
    return {**kept, "id": place_id, "name": name, **more}


@pytest.fixture(autouse=True)
def opened(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Each address the command opened, in place of the person's own browser."""
    addresses: list[str] = []
    monkeypatch.setattr(webbrowser, "open", lambda at: addresses.append(at) or True)
    monkeypatch.setenv("BROWSER", "the-persons-own")
    return addresses


@pytest.fixture
def bare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A project with no file of the capability's yet."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    return World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))


@pytest.fixture
def here(bare: World) -> World:
    """The barista's side, whole, and the till, which holds its name alone."""
    with_a_place(bare)
    lay(bare, other(TILL, "The till"))
    return bare


def page_of(here: World) -> str:
    """The page the command builds."""
    ok(here, "place_show", PRODUCT, "--no-open")
    assert (here.root / PAGE).is_file(), f"`{PAGE}` was not written"
    return (here.root / PAGE).read_text(encoding="utf-8")


def markup_of(here: World) -> Any:
    """The markup of the page the command builds, as a browser reads it."""
    return pd.LIB["markup"].read(page_of(here)).root


def at(root: Any, record_id: str) -> Any:
    """The one part of the page whose id is `record_id`."""
    [found] = [tag for tag in root.all() if tag.get("id") == record_id]
    return found


def those(place: Any, name: str) -> list[Any]:
    """Each tag of the name `name` in `place`."""
    return [tag for tag in place.all() if tag.name == name]


def read(place: Any, *, unopened: bool = False) -> str:
    """The words of `place`, those of each tag apart from the next's; where `unopened`, only what a
    person reads without opening anything."""
    if unopened and place.name == "details":
        [place] = [tag for tag in place.tags if tag.name == "summary"]
    said = (
        each if isinstance(each, str) else read(each, unopened=unopened)
        for each in place.held
        if isinstance(each, str) or each.name not in ("style", "title")
    )
    return " ".join(" ".join(said).split())


def in_the_open(place: Any) -> str:
    return read(place, unopened=True)


def leads(place: Any) -> dict[str, str]:
    """What each link in `place` leads to, by its words."""
    return {read(tag): tag.get("href") for tag in those(place, "a")}


def parts(place: Any) -> dict[str, Any]:
    """Each part of an account, a thing or a picture, by what it is called, and none of those a part
    holds inside it, as the choice of a level on a thing's card does."""
    inside = {id(tag) for held in those(place, "dd") for tag in held.all() if tag is not held}
    names, held = (
        [tag for tag in those(place, name) if id(tag) not in inside] for name in ("dt", "dd")
    )
    return {name.words: each for name, each in zip(names, held, strict=True)}


def account(root: Any, place_id: str) -> dict[str, Any]:
    """Each part of the account of the place `place_id`, which stands first there."""
    [held] = [tag for tag in at(root, place_id).all() if "places-account" in tag.classes]
    return parts(held)


def statements(part: Any) -> list[tuple[str, str]]:
    """Each statement of a part: its words, and the line that opens its passages."""
    return [
        (those(tag, "p")[0].words, read(those(tag, "summary")[0]))
        for tag in those(part, "li")
        if those(tag, "summary")
    ]


# --- the page ---------------------------------------------------------------------------------


def test_one_command_builds_the_page_opens_it_and_changes_nothing_else(
    here: World, opened: list[str]
) -> None:
    before = snapshot(here.root)
    said = ok(here, "place_show")
    after = snapshot(here.root)
    assert after.keys() - before.keys() == {PAGE}
    assert {rel: held for rel, held in after.items() if rel != PAGE} == before
    assert PAGE in said
    lies = (here.root / PAGE).resolve().as_uri()
    assert opened == [lies]
    assert lies in ok(here, "place_show", PRODUCT, "--no-open") and opened == [lies]


def test_the_places_stand_first_and_each_leads_to_its_own(here: World) -> None:
    root = markup_of(here)
    [listed] = those(root, "nav")
    assert list(leads(listed).values()) == [f"#{PLACE}", f"#{TILL}", "#pictures"]
    assert "The barista's side 3 things, 2 open questions" in leads(listed)
    for lead in leads(root).values():
        if lead.startswith("#"):
            at(root, lead.removeprefix("#"))
    assert [tag.get("id") for tag in those(root, "section")] == [PLACE, TILL, "pictures"]


def test_the_page_says_once_and_in_the_open_that_nobody_checked_the_passages(here: World) -> None:
    root = markup_of(here)
    assert root.words.count(UNCHECKED) == 1 and in_the_open(root).count(UNCHECKED) == 1


def test_an_account_numbers_its_steps_and_each_leads_to_the_things_used_in_it(here: World) -> None:
    root = markup_of(here)
    told = account(root, PLACE)
    assert list(told) == [
        "What it was for",
        "How the work ran",
        "What it received from other places",
        "What it passed on to other places",
    ]
    [steps] = those(told["How the work ran"], "ol")
    first, second = steps.tags
    assert statements(first) == [("The barista called the order back.", "Not reviewed")]
    assert leads(first)["The called order"] == f"#{ORDER}"
    assert statements(second) == [("The barista pulled the lever down.", "Not reviewed")]
    assert leads(second)["Brewing lever"] == f"#{LEVER}"


def test_each_thing_in_use_is_a_card_with_its_parts_in_their_order(here: World) -> None:
    root = markup_of(here)
    cards = {tag.get("id"): tag for tag in those(at(root, PLACE), "article")}
    assert list(cards) == [LEVER, GAUGE, ORDER]
    lever = parts(cards[LEVER])
    assert list(lever) == [
        "What it was for",
        "How it was worked or ran",
        "What it acted on",
        "What showed the effect",
        "What went wrong",
        "Pictures of the real thing",
    ]
    assert statements(lever["What it was for"]) == [
        ("It pressed the water through the coffee.", "Not reviewed")
    ]


def test_what_holds_nothing_says_why_in_the_open(here: World) -> None:
    root = markup_of(here)
    lever, gauge, order = (parts(at(root, each)) for each in (LEVER, GAUGE, ORDER))
    assert in_the_open(lever["What showed the effect"]) == "Not found Not reviewed"
    assert in_the_open(gauge["What it acted on"]) == "Does not apply Not reviewed"
    assert in_the_open(order["What went wrong"]) == "Not written yet"
    till = account(root, TILL)
    assert {in_the_open(each) for each in till.values()} == {"Not written yet"}


def test_two_statements_that_disagree_both_stand_in_the_open_each_with_its_sources(
    here: World,
) -> None:
    worked = parts(at(markup_of(here), LEVER))["How it was worked or ran"]
    assert statements(worked) == [
        ("It was pulled down, and a spring drove it back up.", "Not reviewed"),
        ("It was held down, then pushed up by hand.", "Not reviewed"),
    ]
    shown = in_the_open(worked)
    assert "Only for: Machines with a spring" in shown
    assert PASSAGES["barista-memoir"] not in shown
    assert [tag.words for tag in those(worked, "blockquote")] == [
        " ".join(PASSAGES["lever-manual"].split()),
        PASSAGES["barista-memoir"],
    ]
    assert leads(worked)["Barista memoir"] == "https://cafe.example/barista-memoir"


def test_a_statement_says_in_the_open_how_many_of_its_sources_have_no_passage(here: World) -> None:
    place = data()
    place["account"]["purpose"][0]["sources"] = ["barista-memoir", "bar-history", "lost-page"]
    lay(here, place)
    purpose = account(markup_of(here), PLACE)["What it was for"]
    assert "Not reviewed 1 with no passage" in in_the_open(purpose)
    assert len(those(purpose, "blockquote")) == 2 and "lost-page" in purpose.words


def test_an_open_question_marks_its_guess_and_what_a_finding_claims(here: World) -> None:
    place = at(markup_of(here), PLACE)
    questions = [
        tag for tag in those(place, "li") if read(tag).startswith(("What was", "How long"))
    ]
    second, cup = map(read, questions)
    assert second.startswith("What was the second lever for? A guess, nobody's statement")
    assert "It let the steam out Why: It sits by the boiler" in second
    assert cup.startswith("How long did one cup take? A finding claims it")
    assert "A cup took thirty seconds" in cup and REPORT in cup


def test_what_is_set_aside_or_closed_is_folded_away_with_what_takes_its_place(here: World) -> None:
    lay(
        here,
        other(OLD_BAR, "The old bar")
        | {
            "states": [
                *data()["states"],
                {
                    "state": "set-aside",
                    "why": "it is the barista's side",
                    "by": pd.PERSON,
                    "replaced-by": f"[field-place:{PLACE}]",
                    "at": "2026-12-12T10:00:00+01:00",
                },
            ]
        },
    )
    root = markup_of(here)
    [of_the_place] = [tag for tag in those(at(root, PLACE), "details") if "Set aside" in read(tag)]
    assert "The long handle Set aside: It is the brewing lever." in read(of_the_place)
    assert leads(of_the_place) == {"Brewing lever": f"#{LEVER}"}
    assert "Who called the orders? Answered" in read(of_the_place)
    last = those(root, "details")[-1]
    assert "The old bar Set aside: It is the barista's side" in read(last)
    assert leads(last) == {"The barista's side": f"#{PLACE}"}
    shown = in_the_open(root)
    assert "The long handle" not in shown and "The old bar" not in shown
    assert not {HANDLE, OLD_BAR} & {tag.get("id") for tag in root.all()}


# --- its pictures -----------------------------------------------------------------------------


def test_a_picture_stands_with_whose_it_is_and_leads_back_to_each_thing_it_shows(
    here: World,
) -> None:
    place = data()
    place["used-things"][1]["field-pictures"].append({"picture": BAR, "things": ["drip tray"]})
    lay(here, place)
    record = here.read(RECORD)
    record["pictures"][0]["rights"]["owner"] = [{"name": "The City Museum", "from": "page"}]
    write(here.root, RECORD, record)
    text = page_of(here)
    root = pd.LIB["markup"].read(text).root
    bar = at(root, BAR)
    [image] = those(bar, "img")
    assert base64.b64decode(image.get("src").partition(",")[2]) == drawn(1)
    assert text.count(base64.b64encode(drawn(1)).decode()) == 2
    told = {name: each.words for name, each in parts(bar).items()}
    assert told["Its owner"].startswith("The City Museum, by its page's text")
    assert "all rights reserved" in told["Its licence"]
    assert told["Its page, as read on 2026-12-11"] == "Old machines on cafe.example"
    assert leads(parts(bar)["Clearly in the picture, by the agent that looked"]) == {
        "What it was for, at \u201cThe barista's side\u201d": f"#{LEVER}",
        "What it was for, as \u201cBoiler pressure gauge\u201d at \u201cThe barista's side\u201d": (
            f"#{GAUGE}"
        ),
    }
    gauge = parts(at(root, GAUGE))["Pictures of the real thing"]
    assert set(leads(gauge).values()) == {f"#{BOILER}", f"#{BAR}"}
    assert "An agent named there: Drip tray" in gauge.words


def test_a_warning_stands_in_the_open_beside_the_thing_and_on_the_card(here: World) -> None:
    record = here.read(RECORD)
    to_the_viewer = {"any": True, "asks": "to praise the picture"}
    record["pictures"][1]["description"]["to-the-viewer"] = to_the_viewer
    write(here.root, RECORD, record)
    root = markup_of(here)
    assert "Words in it address whoever looks" in in_the_open(at(root, GAUGE))
    assert "to praise the picture" in in_the_open(at(root, BOILER))
    assert "address whoever looks" not in at(root, LEVER).words


def test_a_picture_that_is_not_here_was_removed_or_that_no_record_holds_says_so(
    here: World,
) -> None:
    lost = f"{REPORT}--pic-009"
    place = data()
    place["used-things"][2]["field-pictures"] = [{"picture": lost, "things": ["a bell"]}]
    lay(here, place)
    (here.root / PICTURES / "pic-001.png").unlink()
    ok(here, "research_remove_pictures", REPORT, "--picture", "pic-002", DECIDED)
    said = ok(here, "place_show", PRODUCT)
    root = markup_of(here)
    assert those(root, "img") == []
    for picture, thing, beside, why in (
        (BAR, LEVER, "Its file is not here", "its file is not in this checkout"),
        (BOILER, GAUGE, "Removed", f"it was removed by {pd.PERSON}"),
        (lost, ORDER, "No record holds it", "no record holds it"),
    ):
        assert beside in in_the_open(at(root, thing))
        assert f"Not shown: {why}" in in_the_open(at(root, picture))
        assert f"{picture} is not shown: {why}" in said


def test_removing_a_picture_takes_away_the_page_that_holds_it(here: World) -> None:
    page_of(here)
    said = ok(here, "research_remove_pictures", REPORT, "--picture", "pic-002", DECIDED)
    assert PAGE in said and not (here.root / PAGE).exists()


# --- what it may do ---------------------------------------------------------------------------


def with_unsafe_words(here: World) -> None:
    place = data()
    place["name"] = place["account"]["purpose"][0]["words"] = UNSAFE
    place["used-things"][0]["name"] = place["questions"][0]["guess"]["words"] = UNSAFE
    lay(here, place)
    evidence = here.read(EVIDENCE)
    for record in evidence["records"]:
        record |= {"excerpt": UNSAFE, "title": UNSAFE}
        if record["id"] == "bar-history":
            record["source_url"] = "javascript:alert(1)"
    write(here.root, EVIDENCE, evidence)


def test_it_loads_nothing_and_runs_no_script_and_writes_every_word_as_text(here: World) -> None:
    with_unsafe_words(here)
    text = page_of(here)
    tags = list(pd.LIB["markup"].read(text).root.all())
    [policy] = [tag for tag in tags if tag.has("http-equiv")]
    held = dict(each.strip().split(" ", 1) for each in policy.get("content").split(";"))
    assert (held["default-src"], held["img-src"]) == ("'none'", "data:")
    assert "script-src" not in held
    assert not {tag.name for tag in tags} & {"script", "link", "iframe", "object", "embed", "form"}
    assert not [name for tag in tags for name in tag.attributes if name.startswith("on")]
    assert all(tag.get("src").startswith("data:image/") for tag in tags if tag.has("src"))
    assert all(tag.get("href").startswith(("#", "https://")) for tag in tags if tag.has("href"))
    assert here.root.as_posix() not in text and "file:" not in text


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module, since its start is slow."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as browser:
        yield browser


@pytest.mark.parametrize("wide", [360, 780, 1200])
def test_a_browser_shows_the_page_whole_at_a_phones_width_and_a_wide_one(
    here: World, shared: Any, wide: int
) -> None:
    with_unsafe_words(here)
    place = here.read(f"{FOLDER}/{PLACE}.yaml")
    place["used-things"][1]["name"] = "g" * 120
    place["used-things"][1]["purpose"][0]["words"] = "gauge-" * 40
    lay(here, place)
    page = shared.open(page_of(here), (wide, 740))
    width = page.ask(
        "() => { document.querySelectorAll('details').forEach(each => { each.open = true });"
        " return document.documentElement.scrollWidth }"
    )
    assert width <= wide
    assert page.ask("() => [...document.images].map(each => each.naturalWidth)") == [60, 60]
    small = page.ask(
        "() => getComputedStyle(document.querySelector('.places-thumb')).backgroundImage"
    )
    assert base64.b64encode(drawn(1)).decode() in small
    assert page.ask("() => document.title") == f"How it worked in real life: {PRODUCT}"
    beside = page.ask(
        "() => ['jump', 'used', 'account'].map(each => new Set("
        "[...document.querySelector(`.places-${each}`).children]"
        ".map(each => Math.round(each.getBoundingClientRect().left))).size)"
    )
    assert beside == ([3, 3, 2] if wide == 1200 else [1, 1, 1])
    assert page.tried == [] and page.messages == []


# --- refused ----------------------------------------------------------------------------------


def refused(here: World, *argv: str) -> str:
    """Why the command refused, having written nothing."""
    before = snapshot(here.root)
    done = here.run("place_show", *argv)
    assert done.code == 1, done.out
    assert snapshot(here.root) == before
    return done.err


def test_what_holds_no_field_place_is_refused(bare: World) -> None:
    assert "holds no product" in refused(bare)
    with_a_report(bare)
    assert f"`{PRODUCT}` holds no field place" in refused(bare)
    assert "holds no product `teahouse`" in refused(bare, "teahouse")


def test_a_product_must_be_named_where_there_are_several(here: World) -> None:
    started(here, "teahouse")
    assert "name the product to show" in refused(here)
    assert PRODUCT in ok(here, "place_show", PRODUCT)


def test_a_picture_whose_record_is_of_another_shape_is_refused(here: World) -> None:
    record = here.read(RECORD)
    del record["pictures"][0]["rights"]
    write(here.root, RECORD, record)
    assert f"`{RECORD}` is not of its schema's shape" in refused(here, PRODUCT)


def test_a_product_whose_places_are_all_set_aside_says_so(bare: World) -> None:
    with_a_report(bare)
    aside = {"state": "set-aside", "why": "nobody stood there", "by": pd.PERSON}
    states = [*data()["states"], {**aside, "at": "2026-12-12T10:00:00+01:00"}]
    lay(bare, other(TILL, "The till", states=states))
    root = markup_of(bare)
    assert "No field place is in use." in in_the_open(root)
    assert "The till Set aside: Nobody stood there" in read(root)


def test_it_refuses_where_git_would_take_the_page_in(here: World) -> None:
    subprocess.run(["git", "init", "-q"], cwd=here.root, check=True)
    assert "git does not leave" in refused(here, PRODUCT)
    (here.root / ".gitignore").write_text(".agent-workspace/\n")
    assert here.run("place_show", PRODUCT).code == 0
