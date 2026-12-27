"""product-development's page of a report's pictures (`pkit product research show-pictures`,
DEC-010 points 6 and 8), with `show` and `status` on the same pictures: the page beside the
pictures, those that show what was looked for first, each with its file's own bytes; every word on
it as text, after whose word it is; nothing on it loaded or run, in its markup and in a real
browser; a picture whose file is gone or changed; which pictures the guide waits with; and each
refusal, writing nothing. What the looks kept is laid down as they leave it, so no page is asked
here and no agent looks."""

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
from tests.product_development_world import World, ok, snapshot, write
from tests.test_product_development_browser import shared_browser_in

PAGE = f"{PICTURES}/{REPORT}.html"
RECORD = f"{FOLDER}/notes/{REPORT}.pictures.yaml"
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
    seen = copy.deepcopy(SEEN)
    seen["visible"] = f"A chrome lever, seen from side {number}."
    seen["against-looked-for"]["shown"] = shown
    return {**kept, "description": seen}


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


def told(place: Any) -> dict[str, str]:
    """What the page says of a picture, by what stands before it."""
    tags = [tag for tag in place.all() if tag.name in ("dt", "dd")]
    return {dt.words: dd.words for dt, dd in zip(tags[::2], tags[1::2], strict=True)}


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


def test_each_word_stands_after_whose_it_is(here: World) -> None:
    places = articles(markup_of(here))
    said = told(places["pic-002"])
    assert said["An agent saw"] == "A chrome lever, seen from side 2."
    assert said["The agent names in it"] == "brewing lever (seen, sure)"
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
    assert widths == [60] * len(ORDER)
    assert page.ask("() => document.title") == "Pictures: Where did the barista hold the lever?"
    shown = page.ask("() => document.getElementById('pic-001').querySelector('dd').textContent")
    assert shown == UNSAFE
    assert page.tried == [] and page.messages == []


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


# --- the guide --------------------------------------------------------------------------------


def test_show_tells_of_each_picture_what_the_page_does_and_where_its_file_lies(
    here: World,
) -> None:
    shown = ok(here, "show", REPORT)
    places = articles(markup_of(here))
    parts = shown.split("\n    pic-")
    assert [f"pic-{part[:3]}" for part in parts[1:]] == ORDER
    for code, part in zip(ORDER, parts[1:], strict=True):
        assert f"file: {PICTURES}/{code}.png\n" in part
        for what, words in told(places[code]).items():
            assert f"      {what}: {words.removesuffix(' on cafe.example')}" in part
    assert NOT_FOUND in shown


def test_a_picture_nobody_looked_at_or_that_addresses_an_ai_waits_for_the_persons_word(
    here: World,
) -> None:
    shown = ok(here, "show", REPORT)
    waiting = {
        part[:3]: part.split("\n")[1]
        for part in shown.split("\n    pic-")[1:]
        if "open it only on the person's word" in part
    }
    assert waiting.keys() == {"003", "004"}
    assert "address whoever looks" in waiting["003"] and ASKS in waiting["003"]
    assert "nobody looked at it: no run could start" in waiting["004"]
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


def test_it_refuses_where_git_would_take_the_page_in(here: World) -> None:
    subprocess.run(["git", "init", "-q"], cwd=here.root, check=True)
    assert "git does not leave" in refused(here, REPORT)
    (here.root / ".gitignore").write_text(".agent-workspace/\n")
    assert here.run("research_show_pictures", REPORT).code == 0
