"""product-development's page of a report's pictures (`pkit product research show-pictures`,
DEC-010 points 6 and 8), with `show` and `status` on the same pictures: the page beside the
pictures, those that show what was looked for first, each with its file's own bytes; every word on
it as text, after whose word it is; nothing on it loaded or run, in its markup and in a real
browser; a picture whose file is gone or changed, that stands in the project, or that the person
removed; which pictures the guide waits with; and each refusal, writing nothing. On top each picture
is small and leads to its card, which tells at a glance what it shows and folds the rest away. Each
thing the agent pointed at has a number beside the picture, with a line to each of its places, and
the same on its line in the list, each leading to the other; a switch hides them, and `show` gives
them too (DEC-013 point 2); a picture kept without places shows as it did. What
the looks kept is laid down as they leave it, so no page is asked here and no agent looks."""

from __future__ import annotations

import base64
import copy
import io
import subprocess
import webbrowser
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_viewer import (
    EXPLORATION,
    FOLDER,
    PART,
    PICTURES,
    REPORT,
    SEEN,
    Viewer,
    allowed,
    document,
)
from tests.product_development_world import DECIDED, World, ok, snapshot, write
from tests.test_product_development_browser import shared_browser_in

PAGE = f"{PICTURES}/{REPORT}.html"
NOTE = f"{FOLDER}/notes/{REPORT}.yaml"
RECORD = f"{FOLDER}/notes/{REPORT}.pictures.yaml"
IN_PROJECT = f"{FOLDER}/notes/{REPORT}.pictures"
STORY = "https://cafe.example/machines/old.html"
NOT_FOUND = "a close picture of the steam tap"
#: Words that would end the tag or the attribute they stand in, and run a script of their own.
UNSAFE = "\"></figure><script>document.title = 'reached'</script><img src=x onerror=alert(1)>"
ASKS = "to praise the picture"
MUSEUM = {
    "id": "museum-page",
    "source_url": "https://museum.example/levers",
    "fetched_at": "2026-12-10",
    "excerpt": "A lever machine on a counter.\n",
}
#: How each picture shows what was looked for, by its code; `pic-004` nobody looked at.
SHOWS = {"pic-001": "not", "pic-002": "clearly", "pic-003": "in-part", "pic-005": "clearly"}
ORDER = ["pic-002", "pic-005", "pic-003", "pic-004", "pic-001"]


def drawn(number: int) -> bytes:
    """The file of the picture numbered `number`, a real one."""
    made = io.BytesIO()
    Image.new("RGB", (60, 40), (number * 40, 90, 60)).save(made, "PNG")
    return made.getvalue()


def picture(number: int, shown: str | None) -> dict[str, Any]:
    """A picture as the look keeps it, showing what was looked for so, or looked at by nobody."""
    kept: dict[str, Any] = {
        "page": {"address": STORY, "title": "Old machines"},
        "address": f"https://files.example/{number}.png",
        "caption": f"The lever, from side {number}",
        "looked-for": f"the brewing lever, close up, for the {number}. time",
        "fetched-at": "2026-12-11T09:00:00+01:00",
        "file": {
            "kind": "png",
            "width": 60,
            "height": 40,
            "sha256": pd.LIB["field_pictures"].digest(drawn(number)),
        },
        "rights": {"owner": [], "licence": []},
    }
    if shown is None:
        words = "no run could start to look at it"
        told = "no harness in /home/someone"
        return {**kept, "not-looked-at": {"why": "no-run", "words": words, "told": told}}
    seen = without_places(SEEN)
    seen["visible"] = f"A chrome lever, seen from side {number}."
    seen["against-looked-for"]["shown"] = shown
    return {**kept, "description": seen}


def without_places(seen: dict[str, Any]) -> dict[str, Any]:
    """The description `seen` as one kept before DEC-013 is: with no title, no short name and no
    place, a name as the viewer then wrote it."""
    older = copy.deepcopy(seen)
    del older["title"], older["short-name"]
    for thing in older["things"]:
        del thing["at"]
        thing["name"] = thing["name"].lower()
    return older


@pd.set_up_once
def with_a_report(here: World) -> None:
    """A report that keeps five pictures and links a sixth: the second names its owner and its
    licence, the third holds words that address an AI, and the first words that would run."""
    allowed(here, 5)
    pictures = {code: picture(int(code[-1]), shown) for code, shown in SHOWS.items()}
    pictures["pic-004"] = picture(4, None)
    pictures["pic-001"]["caption"] = UNSAFE
    pictures["pic-001"]["description"]["visible"] = UNSAFE
    pictures["pic-002"]["rights"]["owner"] = [{"name": "A. Baker", "from": "file"}]
    pictures["pic-003"]["description"]["to-the-viewer"] = {"any": True, "asks": ASKS}
    part = pd.LIB["part_pictures"].PartPictures(here.root, EXPLORATION, PART)
    part.write(pd.LIB["part_pictures"].Ledger(pages=5, looks=5, last=5, pictures=pictures))
    for code in pictures:
        (part.folder / f"{code}.png").write_bytes(drawn(int(code[-1])))
    named: list[dict[str, Any]] = [{"code": code} for code in sorted(pictures)]
    named[1] |= {"owner": "The City Museum", "licence": "CC BY 4.0"}
    linked = {"page": MUSEUM["id"], "caption": "A lever machine on a counter"}
    save(here, [*named, linked], not_found=[NOT_FOUND], records=[MUSEUM])


def save(here: World, pictures: list[dict[str, Any]], **more: Any) -> None:
    given = document(
        here,
        "report.yaml",
        question="Where did the barista hold the lever?",
        researcher="product-researcher",
        part=PART,
        findings="The lever was pulled down and let rise.\n",
        pictures=pictures,
        **more,
    )
    ok(here, "research_add", EXPLORATION, "--from", given)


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
    with_a_report(bare)
    return bare


def page_of(here: World) -> str:
    """The page the command builds."""
    ok(here, "research_show_pictures", REPORT, "--no-open")
    assert (here.root / PAGE).is_file(), f"`{PAGE}` was not written"
    return (here.root / PAGE).read_text(encoding="utf-8")


def markup_of(here: World) -> Any:
    """The markup of the page the command builds, as a browser reads it."""
    return pd.LIB["markup"].read(page_of(here)).root


def articles(root: Any) -> dict[str, Any]:
    """The place of each kept picture on the page, by its code, in the page's order."""
    return {tag.get("id"): tag for tag in root.all() if tag.name == "article"}


def small(root: Any) -> dict[str, Any]:
    """Each kept picture as it stands small on top, by the code of the card it leads to, in the
    page's order."""
    [top] = [tag for tag in root.all() if tag.name == "ul" and tag.get("class") == "pictures-tiles"]
    return {tag.get("href").removeprefix("#"): tag for tag in top.all() if tag.name == "a"}


def headed(place: Any) -> dict[str, list[str]]:
    """What stands under each heading of a card, a line for each thing or sentence."""
    found: dict[str, list[str]] = {}
    for section in (tag for tag in place.all() if tag.name == "section"):
        [head] = [tag.words for tag in section.all() if tag.name == "h3"]
        found[head] = [tag.words for tag in section.all() if tag.name in ("li", "p")]
    return found


def folded(place: Any) -> list[Any]:
    """The parts of a card that are folded away until the person opens them."""
    return [tag for tag in place.all() if tag.name == "details" and not tag.has("open")]


def report_says(here: World, findings: str) -> None:
    """Have the report's findings read so, `{story}` standing for the study of the pictures' page
    and `{museum}` for that of another."""
    note = here.read(NOTE)
    story = f"[ev:{note['pictures'][0]['page']}]"
    note["findings"] = findings.format(story=story, museum=f"[ev:{MUSEUM['id']}]")
    write(here.root, NOTE, note)


def told(place: Any) -> dict[str, str]:
    """What the page says of a picture, by what stands before it."""
    tags = [tag for tag in place.all() if tag.name in ("dt", "dd")]
    return {dt.words: dd.words for dt, dd in zip(tags[::2], tags[1::2], strict=True)}


def told_in_show(here: World) -> dict[str, str]:
    """What `show` says of each picture the report keeps, by its code, in the order it does."""
    kept, _, _ = ok(here, "show", REPORT).partition("\n  where these pictures stand")
    return {f"pic-{part[:3]}": part for part in kept.split("\n    pic-")[1:]}


def bytes_shown(place: Any) -> list[bytes]:
    """The pictures the page holds in the place of one."""
    sources = [tag.get("src") for tag in place.all() if tag.name == "img"]
    return [base64.b64decode(source.partition(",")[2]) for source in sources]


def ways(place: Any) -> set[str]:
    """Each file that `place` leads to."""
    leads = {tag.get("href") for tag in place.all() if tag.has("href")}
    return {way for way in leads if way.endswith(".png")}


def take_in(here: World) -> None:
    ok(here, "record_visibility", "private", DECIDED)
    ok(here, "research_take_in_pictures", REPORT, DECIDED)


def remove(here: World, code: str) -> str:
    return ok(here, "research_remove_pictures", REPORT, "--picture", code, DECIDED)


# --- the page ---------------------------------------------------------------------------------


def test_one_command_builds_the_page_beside_the_pictures_opens_it_and_changes_nothing_else(
    here: World, opened: list[str]
) -> None:
    before = snapshot(here.root)
    said = ok(here, "research_show_pictures", REPORT)
    after = snapshot(here.root)
    assert after.keys() - before.keys() == {PAGE}
    assert {rel: data for rel, data in after.items() if rel != PAGE} == before
    assert PAGE in said
    lies = (here.root / PAGE).resolve().as_uri()
    assert opened == [lies]
    assert lies in ok(here, "research_show_pictures", REPORT, "--no-open") and opened == [lies]


def test_the_pictures_that_show_what_was_looked_for_come_first_each_with_its_own_file(
    here: World,
) -> None:
    places = articles(markup_of(here))
    assert list(places) == ORDER
    for code, place in places.items():
        [image] = [tag for tag in place.all() if tag.name == "img"]
        kind, _, data = image.get("src").partition(",")
        assert (kind, base64.b64decode(data)) == ("data:image/png;base64", drawn(int(code[-1])))


def test_each_picture_stands_small_on_top_and_leads_to_its_card(here: World) -> None:
    record = here.read(RECORD)
    record["pictures"][1]["description"]["visible"] = "A chrome lever " * 16
    write(here.root, RECORD, record)
    root = markup_of(here)
    tiles = small(root)
    assert list(tiles) == list(articles(root)) == ORDER
    for code, tile in tiles.items():
        assert bytes_shown(tile) == [drawn(int(code[-1]))] and code in tile.words
    states = {
        "pic-002": "Shows it clearly",
        "pic-003": "Shows part of it",
        "pic-004": "Nobody looked at it",
        "pic-001": "Does not show it",
    }
    for code, state in states.items():
        assert state in tiles[code].words
    names = {
        code: next(t.words for t in tile.all() if t.name == "b") for code, tile in tiles.items()
    }
    assert names["pic-005"] == "A chrome lever, seen from side 5"
    assert names["pic-004"] == "The lever, from side 4"
    assert names["pic-002"].endswith("A chrome lever\u2026") and len(names["pic-002"]) <= 61


def test_a_card_lists_what_is_clearly_there_apart_from_the_less_sure_and_then_what_is_missing(
    here: World,
) -> None:
    record = here.read(RECORD)
    named = [
        ("a lever", "seen", "sure"),
        ("a gauge", "seen", "fairly"),
        ("a maker's plate", "read", "sure"),
        ("a Fortuna", "caption", "sure"),
        ("a steam tap", "seen", "guess"),
    ]
    record["pictures"][2]["description"]["things"] = [
        {"name": name, "known": known, "sure": sure} for name, known, sure in named
    ]
    record["pictures"][2]["description"]["against-looked-for"]["why"] = "The handle is cut off."
    write(here.root, RECORD, record)
    places = articles(markup_of(here))
    under = headed(places["pic-003"])
    agent = "by the agent that looked"
    assert under[f"Clearly in the picture {agent}"] == [
        "A lever",
        "A gauge fairly sure",
        "A maker's plate read on it",
    ]
    assert under[f"Less sure {agent}"] == [
        "A Fortuna taken from the caption",
        "A steam tap a guess",
    ]
    assert under[f"What is missing {agent}"] == ["The handle is cut off."]
    clearly = headed(places["pic-002"])
    assert f"Less sure {agent}" not in clearly and f"What is missing {agent}" not in clearly
    assert clearly[f"How it shows what was looked for {agent}"] == ["The whole handle is in view."]
    assert headed(places["pic-004"]) == {}


# --- numbers on a picture ------------------------------------------------------------------------

#: The things of a picture that says where they lie, as its description has them: a guess first, one
#: with no place, one at both edges, and one the caption alone tells.
PLACED = [
    {"name": "Steam tap", "known": "seen", "sure": "guess", "at": [[900, 450]]},
    {"name": "Smell of coffee", "known": "seen", "sure": "sure", "at": []},
    {"name": "Brewing lever", "known": "seen", "sure": "sure", "at": [[0, 0], [1000, 1000]]},
    {"name": "Machine of the 1950s", "known": "caption", "sure": "sure", "at": [[500, 700]]},
    {"name": "Pressure gauge", "known": "read", "sure": "fairly", "at": [[425, 380]]},
]
NUMBERED = {"Brewing lever": "1", "Pressure gauge": "2", "Steam tap": "3"} | {
    "Machine of the 1950s": "4"
}
UNSURE = {"3", "4"}


@pd.set_up_once
def with_places(here: World) -> None:
    """`with_a_report`, `pic-002` with a title and places."""
    with_a_report(here)
    record = here.read(RECORD)
    seen = record["pictures"][1]["description"]
    record["pictures"][1]["description"] = {
        **seen,
        "title": "Lever machine, Milan",
        "things": PLACED,
    }
    write(here.root, RECORD, record)


@pytest.fixture
def placed(bare: World) -> World:
    with_places(bare)
    return bare


#: What a number carries for the style, beside the picture and on its line, and that of a thing less
#: sure.
NUMBER, GUESSED = "picture-numbers-number", "picture-numbers-guessed"


def looks(tag: Any) -> set[str]:
    return set((tag.get("class") or "").split())


def beside_the_picture(place: Any) -> list[Any]:
    """The numbers that stand beside the picture of a card, in the page's order."""
    [figure] = [tag for tag in place.all() if tag.name == "figure"]
    return [tag for tag in figure.all() if NUMBER in looks(tag)]


def lines_of(place: Any) -> dict[str, Any]:
    """The line of each thing on a card, by its name."""
    lists = [
        tag for tag in place.all() if tag.name == "ul" and "picture-numbers-things" in looks(tag)
    ]
    lines = [tag for each in lists for tag in each.tags]
    return {next(tag.words for tag in line.all() if tag.name == "b"): line for line in lines}


def test_a_number_stands_beside_the_picture_and_on_its_line_and_each_leads_to_the_other(
    placed: World,
) -> None:
    root = markup_of(placed)
    held = {tag.get("id"): tag for tag in root.all() if tag.has("id")}
    place = articles(root)["pic-002"]
    lines = lines_of(place)
    assert [tag.words for tag in beside_the_picture(place)] == ["1", "2", "3", "4"]
    for number in beside_the_picture(place):
        line = held[number.get("href").removeprefix("#")]
        [back] = [tag for tag in line.all() if tag.name == "a"]
        led = held[back.get("href").removeprefix("#")]
        assert number.words in [tag.words for tag in led.all()]
        name = next(name for name, each in NUMBERED.items() if each == number.words)
        assert line is lines[name] and line.words.startswith(f"{number.words} {name}")
        assert name in number.get("aria-label")
    assert lines["Smell of coffee"].words == "Smell of coffee"
    assert not [tag for tag in lines["Smell of coffee"].all() if tag.name == "a"]


def test_what_is_less_sure_looks_different_beside_the_picture_and_on_its_line(
    placed: World,
) -> None:
    place = articles(markup_of(placed))["pic-002"]
    every = [tag for tag in place.all() if NUMBER in looks(tag)]
    assert {tag.words for tag in every if GUESSED in looks(tag)} == UNSURE
    assert {tag.words for tag in every if GUESSED not in looks(tag)} == {"1", "2"}


def test_the_guide_has_the_same_number_for_each_thing_as_the_page(placed: World) -> None:
    shown = told_in_show(placed)["pic-002"]
    said = told(articles(markup_of(placed))["pic-002"])["The agent names in it"]
    assert f"The agent names in it: {said}\n" in shown
    for name, number in NUMBERED.items():
        assert f"{number} {name} (" in said
    assert "; Smell of coffee (" in said
    assert "write down the thing's name, never its number" in ok(placed, "show", REPORT)


def test_a_title_the_agent_gave_heads_the_picture(placed: World) -> None:
    root = markup_of(placed)
    assert "Lever machine, Milan" in small(root)["pic-002"].words
    [head] = [tag for tag in articles(root)["pic-002"].all() if tag.name == "h2"]
    assert head.words == "Lever machine, Milan"
    assert "Lever machine, Milan" in told_in_show(placed)["pic-002"]


def test_show_names_each_picture_shortly_whatever_its_record_holds(placed: World) -> None:
    named = {code: said.partition("\n")[0] for code, said in told_in_show(placed).items()}
    assert named["pic-002"] == "002  Lever machine"
    assert named["pic-005"] == "005  Brewing lever"
    assert named["pic-004"] == "004  The lever, from side 4"


def test_the_page_keeps_the_title_of_a_picture_with_a_short_name(placed: World) -> None:
    record = placed.read(RECORD)
    record["pictures"][1]["description"]["short-name"] = "Bar counter"
    write(placed.root, RECORD, record)
    root = markup_of(placed)
    [head] = [tag for tag in articles(root)["pic-002"].all() if tag.name == "h2"]
    assert head.words == "Lever machine, Milan"
    assert "Bar counter" not in root.words
    assert told_in_show(placed)["pic-002"].startswith("002  Bar counter\n")


def test_a_picture_kept_without_places_shows_no_number(here: World) -> None:
    root = markup_of(here)
    assert not [tag for tag in root.all() if NUMBER in looks(tag) or tag.name == "input"]
    assert "Tap a number" not in root.words
    assert "A number before" not in ok(here, "show", REPORT)


def test_a_picture_with_no_file_here_keeps_the_numbers_on_its_lines_leading_nowhere(
    placed: World,
) -> None:
    (placed.root / PICTURES / "pic-002.png").unlink()
    place = articles(markup_of(placed))["pic-002"]
    assert beside_the_picture(place) == []
    assert not [
        tag for tag in place.all() if "picture-numbers-place" in looks(tag) or tag.name == "input"
    ]
    lines = lines_of(place)
    assert {name: lines[name].words.split()[0] for name in NUMBERED} == NUMBERED
    assert not [tag for line in lines.values() for tag in line.all() if tag.name == "a"]


@pytest.mark.parametrize(
    "at", [[[420, "0%;background:url(https://x.example)"]], [[420]], [[420, 1001]], "x", 3]
)
def test_a_place_of_another_shape_is_refused(placed: World, at: object) -> None:
    record = placed.read(RECORD)
    record["pictures"][1]["description"]["things"][0]["at"] = at
    write(placed.root, RECORD, record)
    assert "is not of its schema's shape" in refused(placed, REPORT)


SAYS = "What it tells you from the report, citing this picture's page"


def test_a_card_shows_the_reports_sentences_that_cite_the_pictures_page_and_no_other(
    here: World,
) -> None:
    assert SAYS not in headed(articles(markup_of(here))["pic-002"])
    report_says(
        here,
        "The lever stood left {story}. The counter was high {museum}.\n\nNo source names him.\n",
    )
    assert headed(articles(markup_of(here))["pic-002"])[SAYS] == ["The lever stood left."]
    record = here.read(RECORD)
    record["pictures"][1]["page"]["address"] = "https://cafe.example/machines/other.html"
    write(here.root, RECORD, record)
    places = articles(markup_of(here))
    assert SAYS not in headed(places["pic-002"])
    assert headed(places["pic-005"])[SAYS] == ["The lever stood left."]


def test_a_card_folds_away_the_reports_sentences_past_the_third(here: World) -> None:
    report_says(here, " ".join(f"Lever {number} was long {{story}}." for number in range(1, 6)))
    place = articles(markup_of(here))["pic-002"]
    assert headed(place)[SAYS] == [f"Lever {number} was long." for number in range(1, 6)]
    more = folded(place)[0]
    assert [tag.words for tag in more.all() if tag.name == "li"] == [
        "Lever 4 was long.",
        "Lever 5 was long.",
    ]


def test_all_that_is_said_of_a_picture_is_folded_away_on_its_card(here: World) -> None:
    for place in articles(markup_of(here)).values():
        [details] = folded(place)
        assert told(details) == told(place)


def test_a_warning_stands_in_the_open_on_the_card_and_on_the_small_picture(here: World) -> None:
    root = markup_of(here)
    tiles, places = small(root), articles(root)
    assert "Words in it address whoever looks" in tiles["pic-003"].words
    assert "Nobody looked at it" in tiles["pic-004"].words
    assert "address whoever looks" not in tiles["pic-002"].words
    for code, why in (("pic-003", ASKS), ("pic-004", "no run could start")):
        hidden = "".join(each.words for each in folded(places[code]))
        assert why in places[code].words and why not in hidden


def test_each_word_stands_after_whose_it_is(here: World) -> None:
    places = articles(markup_of(here))
    said = told(places["pic-002"])
    assert said["An agent saw"] == "A chrome lever, seen from side 2."
    assert said["The agent names in it"] == "Brewing lever (seen, sure)"
    assert said["The agent read on it"] == "SHUT THE STEAM FIRST"
    assert said["The researcher looked for"] == "the brewing lever, close up, for the 2. time"
    assert said["Its page says with it"] == "The lever, from side 2"
    assert said["Its page, as read on 2026-12-11"] == "Old machines on cafe.example"
    owner, licence = said["Its owner"], said["Its licence"]
    assert owner.index("The City Museum, by its page's text") < owner.index("A. Baker, by the")
    assert licence.startswith("CC BY 4.0, by its page's text")
    unnamed = told(places["pic-005"])
    assert unnamed["Its owner"] == "nobody is named"
    assert "all rights reserved" in unnamed["Its licence"]


def test_what_the_person_stated_is_told_first_and_as_theirs(here: World) -> None:
    said = ("--licence", "CC BY-SA 4.0", "--owner", "B. Archivist")
    ok(here, "research_state_rights", REPORT, "--picture", "pic-002", *said, DECIDED)
    word = f"by the word of {pd.PERSON} on {pd.DAY.isoformat()}"
    page, shown = told(articles(markup_of(here))["pic-002"]), told_in_show(here)["pic-002"]
    for what, first, then in (
        ("Its owner", f"B. Archivist, {word}; ", "The City Museum, by its page's text"),
        ("Its licence", f"CC BY-SA 4.0, {word}; ", "CC BY 4.0, by its page's text"),
    ):
        assert page[what].startswith(f"{first}{then}")
        assert f"{what}: {first}{then}" in shown


def test_what_is_linked_and_what_was_not_found_are_listed(here: World) -> None:
    lists = [tag.words for tag in markup_of(here).all() if tag.name == "li"]
    assert NOT_FOUND in lists
    assert "A lever machine on a counter (museum-page on museum.example)" in lists


def test_it_loads_nothing_and_runs_no_script_and_names_no_path_of_the_computer(
    here: World,
) -> None:
    text = page_of(here)
    tags = list(pd.LIB["markup"].read(text).root.all())
    [policy] = [tag for tag in tags if tag.has("http-equiv")]
    held = dict(each.strip().split(" ", 1) for each in policy.get("content").split(";"))
    assert (held["default-src"], held["img-src"]) == ("'none'", "data:")
    assert "script-src" not in held
    assert not {tag.name for tag in tags} & {"script", "link", "iframe", "object", "embed", "form"}
    assert not [name for tag in tags for name in tag.attributes if name.startswith("on")]
    assert all(tag.get("src").startswith("data:image/") for tag in tags if tag.has("src"))
    leads = {tag.get("href") for tag in tags if tag.has("href")}
    beside = {each for each in leads if not each.startswith(("#", "https://"))}
    assert beside == {f"{code}.png" for code in ORDER}
    assert all((here.root / PICTURES / name).is_file() for name in beside)
    assert here.root.as_posix() not in text and "/home/someone" not in text
    assert "file:" not in text


def test_an_address_that_is_none_of_the_web_is_written_and_leads_nowhere(here: World) -> None:
    record = here.read(RECORD)
    record["pictures"][1]["page"]["address"] = "javascript:alert(1)"
    write(here.root, RECORD, record)
    place = articles(markup_of(here))["pic-002"]
    assert told(place)["Its page, as read on 2026-12-11"] == "Old machines"
    assert {tag.get("href") for tag in place.all() if tag.has("href")} == {"pic-002.png"}


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module, since its start is slow."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as started:
        yield started


def test_a_browser_shows_each_picture_and_the_page_reaches_for_nothing(
    here: World, shared: Any
) -> None:
    page = shared.open(page_of(here), (1400, 900))
    widths = page.ask("() => [...document.images].map(each => each.naturalWidth)")
    assert widths == [60] * 2 * len(ORDER)
    assert page.ask("() => document.title") == "Pictures: Where did the barista hold the lever?"
    shown = page.ask("() => document.getElementById('pic-001').querySelector('dd').textContent")
    assert shown == UNSAFE
    assert page.tried == [] and page.messages == []


def test_the_page_reads_on_a_phone_with_no_scrolling_to_the_side(here: World, shared: Any) -> None:
    record = here.read(RECORD)
    record["pictures"][1]["page"]["title"] = "lever-" * 40
    record["pictures"][1]["description"]["things"][0]["name"] = "l" * 120
    write(here.root, RECORD, record)
    page = shared.open(page_of(here), (360, 740))
    wide = page.ask(
        "() => { document.querySelectorAll('details').forEach(each => { each.open = true });"
        " return document.documentElement.scrollWidth }"
    )
    assert wide <= 360


#: How the numbers of the picture in `figure` are drawn, all in pixels from the picture's corner:
#: how large it is, whether its frame lies in the window, and, of each number, by it, the box it
#: stands in, the ends of each piece of its lines, and the middle of each ring.
DRAWN = """(figure) => {
    const shown = document.querySelector(`${figure} .picture-numbers-shown`);
    const img = shown.querySelector('img').getBoundingClientRect();
    const frame = shown.getBoundingClientRect();
    const numbers = {};
    for (const part of document.querySelectorAll(`${figure} .picture-numbers-place`)) {
        const svg = part.querySelector('svg'), to = svg.getScreenCTM();
        const at = (x, y) => [
            x.baseVal.value * to.a + to.e - img.x, y.baseVal.value * to.d + to.f - img.y];
        const plain = svg.querySelector('.picture-numbers-inner');
        const number = part.querySelector('.picture-numbers-number');
        const box = number.getBoundingClientRect();
        numbers[number.textContent] = {
            box: [box.left - img.x, box.top - img.y, box.right - img.x, box.bottom - img.y],
            lines: [...plain.querySelectorAll('line')].map(
                each => [at(each.x1, each.y1), at(each.x2, each.y2)]),
            rings: [...plain.querySelectorAll('circle')].map(each => at(each.cx, each.cy)),
        };
    }
    return {size: [img.width, img.height],
        inside: frame.left >= 0 && frame.right <= innerWidth, numbers};
}"""


def holds(drawn: Any, things: list[dict[str, Any]], numbers: dict[str, str]) -> None:
    """Assert that what is `drawn` of a picture's `things`, whose `numbers` are by their names, is
    whole: each number clear of the picture and of every other, inside the frame, and led by an
    unbroken line to a ring on each of its places."""
    wide, high = drawn["size"]
    assert drawn["inside"]
    assert drawn["numbers"].keys() == set(numbers.values())
    boxes = [each["box"] for each in drawn["numbers"].values()]
    for left, top, right, bottom in boxes:
        assert (bottom < 0 or top > high) and left >= -0.5 and right <= wide + 0.5
    for at, one in enumerate(boxes):
        for two in boxes[at + 1 :]:
            apart = max(two[0] - one[2], one[0] - two[2], two[1] - one[3], one[1] - two[3])
            assert apart > 0
    for thing in things:
        if not thing["at"]:
            continue
        number = drawn["numbers"][numbers[thing["name"]]]
        places = [(across * wide / 1000, down * high / 1000) for across, down in thing["at"]]
        assert number["rings"] == [pytest.approx(place, abs=1) for place in places]
        (start, turn), *on = number["lines"]
        left, top, right, bottom = number["box"]
        assert left < start[0] < right and top < start[1] < bottom
        assert [first for first, _ in on] == [pytest.approx(turn, abs=0.5)] * len(places)
        assert [end for _, end in on] == [pytest.approx(place, abs=1) for place in places]


def strips(drawn: Any) -> tuple[list[str], list[str]]:
    """The numbers above the picture and those below it, each from left to right."""
    row = sorted(drawn["numbers"], key=lambda number: drawn["numbers"][number]["box"][0])
    above = [number for number in row if drawn["numbers"][number]["box"][3] < 0]
    return above, [number for number in row if number not in above]


@pytest.mark.parametrize("size", [(360, 740), (1200, 800), (1200, 300)])
def test_a_line_leads_from_each_number_to_its_places_however_the_picture_is_fitted(
    placed: World, shared: Any, size: tuple[int, int]
) -> None:
    """In the lowest window the picture is held to its height, and is narrower than its card."""
    page = shared.open(page_of(placed), size)
    drawn = page.ask(DRAWN, "#pic-002")
    holds(drawn, PLACED, NUMBERED)
    assert strips(drawn) == (["2", "3"], ["1", "4"])
    assert page.ask("() => document.documentElement.scrollWidth") <= size[0]


#: Where twelve things of a crowded picture lie.
CROWDS = {
    "in one corner": [[[at, at]] for at in range(12)],
    "in a row at the lower edge": [[[80 * at, 1000]] for at in range(12)],
    "all at one place": [[[1000, 500]]] * 12,
    "all over it": [
        [[(at * 370) % 1000, (at * 230) % 1000], [(at * 610) % 1000, (at * 130) % 1000]]
        for at in range(12)
    ],
}


@pytest.mark.parametrize("shape", [(1200, 800), (300, 1500)], ids=["wide", "tall"])
@pytest.mark.parametrize("size", [(360, 740), (1200, 800)])
@pytest.mark.parametrize("crowd", CROWDS)
def test_twelve_numbers_touch_neither_each_other_nor_the_picture(
    placed: World, shared: Any, crowd: str, size: tuple[int, int], shape: tuple[int, int]
) -> None:
    things = [
        {"name": f"Thing {at}", "known": "seen", "sure": "sure", "at": places}
        for at, places in enumerate(CROWDS[crowd], 1)
    ]
    made = io.BytesIO()
    Image.new("RGB", shape, (90, 90, 60)).save(made, "PNG")
    (placed.root / PICTURES / "pic-002.png").write_bytes(made.getvalue())
    record = placed.read(RECORD)
    record["pictures"][1]["description"]["things"] = things
    record["pictures"][1]["file"] |= {
        "sha256": pd.LIB["field_pictures"].digest(made.getvalue()),
        "width": shape[0],
        "height": shape[1],
    }
    write(placed.root, RECORD, record)
    page = shared.open(page_of(placed), size)
    drawn = page.ask(DRAWN, "#pic-002")
    holds(drawn, things, {f"Thing {at}": str(at) for at in range(1, 13)})
    assert max(map(len, strips(drawn))) <= 7
    assert page.ask("() => document.documentElement.scrollWidth") <= size[0]


def test_the_way_to_a_guess_is_a_broken_line(placed: World, shared: Any) -> None:
    page = shared.open(page_of(placed), (360, 740))
    broken = page.ask(
        "() => [...document.querySelectorAll('#pic-002 .picture-numbers-place')].filter(each =>"
        " getComputedStyle(each.querySelector('.picture-numbers-inner line'))"
        ".strokeDasharray !== 'none')"
        ".map(each => each.querySelector('.picture-numbers-number').textContent)"
    )
    assert set(broken) == UNSURE


@pytest.mark.parametrize("size", [(360, 740), (1200, 800)])
def test_a_tap_on_a_number_lights_its_line_and_one_on_a_line_its_number_and_the_way_to_its_places(
    placed: World, shared: Any, size: tuple[int, int]
) -> None:
    page = shared.open(page_of(placed), size)
    tap = """(from, to, lit) => {
        const all = [...document.querySelectorAll('#pic-002 li, ' +
            '#pic-002 .picture-numbers-shown :is(a, line, circle)')];
        const looks = () => all.map(each => {
            const look = getComputedStyle(each); return look.backgroundColor + look.stroke; });
        document.documentElement.style.scrollBehavior = 'auto';
        location.hash = '';
        const before = looks();
        document.querySelector(from).click();
        const now = looks(), changed = all.filter((_, at) => before[at] !== now[at]);
        const wanted = [...document.querySelectorAll(lit)];
        const at = document.querySelector(to).getBoundingClientRect();
        return [wanted.length > 0 && wanted.every(each => changed.includes(each)),
            changed.every(each => wanted.includes(each)), at.top >= 0 && at.bottom <= innerHeight];
    }"""
    number, line = "#pic-002 .picture-numbers-shown [aria-label^='2:']", "#pic-002-line-2"
    part = "#pic-002-place-2"
    lit = f"{part} a, {part} line, {part} circle"
    assert page.ask(tap, number, line, line) == [True] * 3
    assert page.ask(tap, f"{line} a", number, lit) == [True] * 3
    assert {each.address.partition("#")[0] for each in page.tried} == {"page.html"}


def test_a_finger_beside_a_number_still_finds_it_and_no_file(placed: World, shared: Any) -> None:
    page = shared.open(page_of(placed), (360, 740))
    found = page.ask(
        "() => { document.documentElement.style.scrollBehavior = 'auto';"
        ' const number = document.querySelector("#pic-002 .picture-numbers-shown " +'
        " \"[aria-label^='2:']\");"
        " if (!number) return 'not there';"
        " number.scrollIntoView({block: 'center'}); const at = number.getBoundingClientRect();"
        " return [[-2, 0], [2, 0], [0, -7], [0, 7]].map(([across, down]) => {"
        " const x = across < 0 ? at.left : across > 0 ? at.right : at.left + at.width / 2;"
        " const y = down < 0 ? at.top : down > 0 ? at.bottom : at.top + at.height / 2;"
        " return document.elementFromPoint(x + across, y + down) === number }) }"
    )
    assert found == [True] * 4
    [figure] = [tag for tag in articles(markup_of(placed))["pic-002"].all() if tag.name == "figure"]
    assert len([tag for tag in figure.all() if (tag.get("href") or "").endswith(".png")]) == 1


#: What the picture of `#pic-002` shows beside itself, and the words of its switch.
BESIDE = """() => {
    const seen = each => each.getClientRects().length > 0;
    const card = document.querySelector('#pic-002');
    const [img, frame] = ['.picture-numbers-shown img', '.picture-numbers-shown'].map(
        each => card.querySelector(each).getBoundingClientRect());
    return [card.querySelector('.picture-numbers-switch').innerText.trim(),
        [...card.querySelectorAll('.picture-numbers-place a, .picture-numbers-place line, ' +
            '.picture-numbers-place circle')].filter(seen).length > 0,
        Math.round(frame.height - img.height),
        [...document.querySelectorAll('#pic-001 .picture-numbers-shown img')].every(seen)];
}"""


def test_a_switch_hides_the_numbers_of_its_picture_and_shows_them_again(
    placed: World, shared: Any
) -> None:
    page = shared.open(page_of(placed), (360, 740))
    press = "() => { document.querySelector('#pic-002 .picture-numbers-switch').click() }"
    assert page.ask(BESIDE) == ["Hide the numbers", True, 88, True]
    page.ask(press)
    assert page.ask(BESIDE) == ["Show the numbers", False, 0, True]
    in_view = page.ask(
        "() => { document.documentElement.style.scrollBehavior = 'auto';"
        " document.querySelector('#pic-002-line-2 a').click();"
        " const shown = document.querySelector('#pic-002 .picture-numbers-shown img');"
        " const at = shown.getBoundingClientRect();"
        " return at.top >= 0 && at.bottom <= innerHeight }"
    )
    assert in_view
    page.ask(press)
    assert page.ask(BESIDE) == ["Hide the numbers", True, 88, True]


def test_the_keyboard_reaches_the_switch(placed: World, shared: Any) -> None:
    page = shared.open(page_of(placed), (360, 740))
    reached = page.ask(
        "() => { const hides = document.querySelector('#pic-002 .picture-numbers-hides');"
        " hides.focus();"
        " return [document.activeElement === hides, hides.tabIndex, hides.labels.length] }"
    )
    assert reached == [True, 0, 1]


# --- a file that is not here ------------------------------------------------------------------


def test_a_picture_whose_file_is_gone_or_changed_says_so_on_the_page_and_in_show(
    here: World,
) -> None:
    (here.root / PICTURES / "pic-002.png").unlink()
    (here.root / PICTURES / "pic-005.png").write_bytes(b"another picture")
    said = ok(here, "research_show_pictures", REPORT)
    places = articles(markup_of(here))
    assert list(places) == ORDER
    shown = ok(here, "show", REPORT)
    for code, why in (("pic-002", "is not in this checkout"), ("pic-005", "was changed since")):
        assert not [
            tag for tag in places[code].all() if tag.name in ("img", "a") and tag.has("src")
        ]
        assert why in places[code].words and told(places[code])["An agent saw"]
        assert f"{code} is not shown: its file {why}" in said
        assert f"file: none to open, since its file {why}" in shown
        assert f"{PICTURES}/{code}.png" not in shown


# --- in the project, or removed ---------------------------------------------------------------


def test_another_checkout_shows_a_picture_from_the_project_as_the_look_kept_it(
    here: World,
) -> None:
    take_in(here)
    for file in (here.root / PICTURES).iterdir():
        file.unlink()
    places = articles(markup_of(here))
    assert {code: bytes_shown(place) for code, place in places.items()} == {
        code: [drawn(int(code[-1]))] for code in ORDER
    }
    for code, place in places.items():
        [way] = ways(place)
        led = (here.root / PAGE).parent / way
        assert led.resolve() == (here.root / IN_PROJECT / f"{code}.png").resolve()
        assert f"file: {IN_PROJECT}/{code}.png\n" in told_in_show(here)[code]


@pytest.mark.parametrize(
    ("change", "why"), [("gone", "is not in this checkout, though"), ("changed", "was changed")]
)
def test_a_picture_in_the_project_that_is_not_what_its_record_holds_is_not_shown(
    here: World, change: str, why: str
) -> None:
    take_in(here)
    (here.root / PICTURES / "pic-002.png").unlink()
    file = here.root / IN_PROJECT / "pic-002.png"
    if change == "gone":
        file.unlink()
    else:
        file.write_bytes(b"another picture")
    place = articles(markup_of(here))["pic-002"]
    assert bytes_shown(place) == [] and f"its file {why}" in place.words
    assert f"file: none to open, since its file {why}" in told_in_show(here)["pic-002"]


def test_a_copy_changed_on_this_computer_gives_way_to_the_one_in_the_project(here: World) -> None:
    take_in(here)
    (here.root / PICTURES / "pic-002.png").write_bytes(b"another picture")
    assert bytes_shown(articles(markup_of(here))["pic-002"]) == [drawn(2)]


@pytest.mark.parametrize("taken_in", [False, True])
def test_a_removed_picture_says_so_with_nothing_to_open_and_nobody_is_asked_to_look_at_it(
    here: World, taken_in: bool
) -> None:
    if taken_in:
        take_in(here)
    assert "not looked at" in ok(here, "status")
    page_of(here)
    assert PAGE in remove(here, "pic-004")
    assert not (here.root / PAGE).exists()
    removed = f"removed by {pd.PERSON}, {pd.DAY.isoformat()}"
    assert f"pic-004 is not shown: it was {removed}." in ok(here, "research_show_pictures", REPORT)
    root = markup_of(here)
    place = articles(root)["pic-004"]
    assert f"Not shown: it was {removed}" in place.words
    assert bytes_shown(place) == [] and "Nobody looked at it" not in place.words
    assert ways(root) == {f"{code}.png" for code in ORDER if code != "pic-004"}
    assert "Nobody looked at" not in [tag.words for tag in root.all() if tag.name == "h2"]
    shown = told_in_show(here)["pic-004"]
    assert f"file: none to open, since it was {removed}" in shown
    assert "only on the person's word" not in shown
    assert "not looked at" not in ok(here, "status")


def test_a_page_built_elsewhere_before_the_removal_is_taken_away_by_a_later_one(
    here: World,
) -> None:
    """Another checkout keeps its page of the pictures when it takes in the removal by git."""
    take_in(here)
    built = page_of(here)
    remove(here, "pic-002")
    (here.root / PAGE).write_text(built, encoding="utf-8")
    assert PAGE in remove(here, "pic-002")
    assert not (here.root / PAGE).exists()
    assert "nothing changed" in remove(here, "pic-002")


# --- the guide --------------------------------------------------------------------------------


def test_show_tells_of_each_picture_what_the_page_does_and_where_its_file_lies(
    here: World,
) -> None:
    shown = told_in_show(here)
    places = articles(markup_of(here))
    assert list(shown) == ORDER
    for code, part in shown.items():
        assert f"file: {PICTURES}/{code}.png\n" in part
        for what, words in told(places[code]).items():
            assert f"      {what}: {words.removesuffix(' on cafe.example')}" in part
    assert NOT_FOUND in ok(here, "show", REPORT)


def test_a_picture_nobody_looked_at_or_that_addresses_an_ai_waits_for_the_persons_word(
    here: World,
) -> None:
    waiting = {
        code: part.split("\n")[1]
        for code, part in told_in_show(here).items()
        if "open it only on the person's word" in part
    }
    assert waiting.keys() == {"pic-003", "pic-004"}
    assert "address whoever looks" in waiting["pic-003"] and ASKS in waiting["pic-003"]
    assert "nobody looked at it: no run could start" in waiting["pic-004"]
    places = articles(markup_of(here))
    assert ASKS in places["pic-003"].words
    assert "Nobody looked at it: no run could start" in places["pic-004"].words


def test_status_lists_the_pictures_nobody_looked_at_under_their_exploration(here: World) -> None:
    line = f"      not looked at, of the pictures {REPORT} keeps: pic-004\n"
    assert line in ok(here, "status")
    ok(here, "research_set_aside", REPORT, pd.DECIDED)
    assert line in ok(here, "status")


def test_status_stops_listing_them_once_none_is_kept(here: World) -> None:
    assert "not looked at" in ok(here, "status")
    record = here.read(RECORD)
    record["pictures"] = [each for each in record["pictures"] if "description" in each]
    write(here.root, RECORD, record)
    assert "not looked at" not in ok(here, "status")


# --- refused ----------------------------------------------------------------------------------


def refused(here: World, *argv: str) -> str:
    """Why the command refused, having written nothing."""
    before = snapshot(here.root)
    done = here.run("research_show_pictures", *argv)
    assert done.code == 1, done.out
    assert snapshot(here.root) == before
    return done.err


def test_what_is_no_report_held_is_refused(here: World) -> None:
    for named in (EXPLORATION, f"{EXPLORATION}--02-sold", "../../etc"):
        assert f"holds no report `{named}`" in refused(here, named)


def test_a_project_with_no_location_is_refused(bare: World) -> None:
    assert "holds no report" in refused(bare, REPORT)


def test_a_report_with_nothing_to_look_through_is_refused(bare: World) -> None:
    allowed(bare)
    save(bare, [])
    assert "names no picture" in refused(bare, REPORT)


def test_pictures_whose_record_is_gone_are_refused_and_show_says_what_the_report_does(
    here: World,
) -> None:
    (here.root / RECORD).unlink()
    assert f"which its record of them, `{RECORD}`, does not hold" in refused(here, REPORT)
    assert "an agent saw: A chrome lever, seen from side 2." in ok(here, "show", REPORT)


def test_a_record_of_another_shape_is_refused(here: World) -> None:
    record = here.read(RECORD)
    del record["pictures"][1]["description"]["against-caption"]
    write(here.root, RECORD, record)
    assert "is not of its schema's shape" in refused(here, REPORT)


def test_show_says_why_the_pictures_of_such_a_record_cannot_be_told_and_tells_the_rest(
    here: World,
) -> None:
    before = ok(here, "show", REPORT)
    record = here.read(RECORD)
    del record["pictures"][1]["description"]["against-caption"]
    write(here.root, RECORD, record)
    shown = ok(here, "show", REPORT)
    assert f"cannot be told: `{RECORD}` is not of its schema's shape" in shown
    assert f"{PICTURES}/pic-" in before and f"{PICTURES}/pic-" not in shown
    assert "an agent saw: A chrome lever, seen from side 2." in shown
    head, _, rest = before.partition("\n  pictures the report keeps")
    assert head in shown
    rest = rest[rest.index("\n  looked for and not found") :]
    assert "where these pictures stand" in rest and rest in shown


@pytest.mark.parametrize("removed", [False, True])
@pytest.mark.parametrize("kind", ['png" onerror="alert(1)', "gif", ["png"]])
def test_a_file_of_a_kind_the_look_never_keeps_is_refused(
    here: World, kind: object, removed: bool
) -> None:
    if removed:
        remove(here, "pic-002")
    record = here.read(RECORD)
    record["pictures"][1]["file"]["kind"] = kind
    write(here.root, RECORD, record)
    assert "is not of its schema's shape" in refused(here, REPORT)


def test_it_refuses_where_git_would_take_the_page_in(here: World) -> None:
    subprocess.run(["git", "init", "-q"], cwd=here.root, check=True)
    assert "git does not leave" in refused(here, REPORT)
    (here.root / ".gitignore").write_text(".agent-workspace/\n")
    assert here.run("research_show_pictures", REPORT).code == 0
