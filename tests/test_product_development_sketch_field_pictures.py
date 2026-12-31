"""product-development's field pictures in a sketch (DEC-010 point 9): a request that names pictures
by their ids, each with what to take from it, on the person's yes; a redraw that carries them; what
a start gives the sketcher to open, and each start refused, until the person's word where a picture
waits for it; what the check finds of a request, and of a page that holds a picture itself; and what
`show` and the explorer's page say of them, showing none. The report and its pictures are those the
page of a report's pictures is tested on."""

from __future__ import annotations

import base64
import json
import re
import shutil
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_drawings import found, page, part, saves
from tests.product_development_viewer import PICTURES, PRODUCT, REPORT, SEEN, Viewer
from tests.product_development_world import (
    DECIDED,
    LOCATION,
    PERSON,
    World,
    kept,
    ok,
    set_up_once,
    snapshot,
    write,
)
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_explore import left, until
from tests.test_product_development_pictures_page import (
    ASKS,
    IN_PROJECT,
    RECORD,
    drawn,
    remove,
    take_in,
    with_a_report,
)
from tests.test_product_development_sketch_requests import errors

HOME = f"{LOCATION}/products/{PRODUCT}"
MACHINE = f"{PRODUCT}--el-001-coffee-machine"
REQUEST = f"{PRODUCT}--rq-001-the-machine"
SKETCH = f"{PRODUCT}--sk-001-the-machine"
AGAIN = f"{PRODUCT}--rq-002-again"
VIEW = "vw-001-el-001-a"
GIVEN = f".agent-workspace/product-development/pictures/{REQUEST}.yaml"

#: The report's pictures: two an agent saw nothing amiss in, one whose words address an AI, and one
#: nobody looked at.
CLEAR, PLAIN, ADDRESSING, UNSEEN = (f"{REPORT}--pic-00{number}" for number in (2, 5, 3, 4))
LEVER = "The lever, and where the hand sits"


@pytest.fixture(autouse=True)
def no_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page is read from its text alone, as where no browser is found."""
    monkeypatch.setattr(pd.LIB["browser"], "KNOWN", ())


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A café whose report keeps five pictures, with a coffee machine in its element tree."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    world = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_a_report(world)
    with_a_machine(world)
    return world


@set_up_once
def with_a_machine(here: World) -> None:
    words = ("--name", "coffee-machine", "--mark", "product", "--purpose", "Makes the coffee")
    ok(here, "element_new", PRODUCT, *words, DECIDED)


def named(*pictures: str, words: str = LEVER) -> tuple[str, ...]:
    return tuple(word for each in pictures for word in ("--field-picture", each, words))


def asking(*more: str) -> tuple[str, ...]:
    words = ("--slug", "the-machine", "--kind", "sketch", "--serves", PRODUCT)
    return (
        PRODUCT,
        *words,
        *pd.AN_IDEA,
        "--question",
        "What is pulled?",
        "--elements",
        MACHINE,
        *more,
    )


@set_up_once
def asked(here: World, *pictures: str) -> None:
    ok(here, "sketch_request_new", *asking(*named(*pictures)), DECIDED)


def pictures_of(here: World, request: str = REQUEST) -> list[Any]:
    return kept(here, f"{HOME}/{request}.yaml").get("field-pictures", [])


def starts(here: World, *more: str, request: str = REQUEST) -> pd.Run:
    given = (request, "--sketcher", "product-sketcher", *more)
    return here.run("sketch_request_record_start", *given)


def refused(here: World, command: str, *argv: str) -> str:
    """Why a command is refused, with nothing written."""
    before = snapshot(here.root)
    done = here.run(command, *argv, DECIDED)
    assert done.code == 1, (done.out, done.err)
    assert snapshot(here.root) == before
    return done.err


def start_refused(here: World, *more: str) -> str:
    return refused(
        here, "sketch_request_record_start", REQUEST, "--sketcher", "product-sketcher", *more
    )


# --- named in a request ---------------------------------------------------------------------------


def test_a_request_names_pictures_with_what_to_take_from_each_on_the_persons_yes(
    here: World,
) -> None:
    given = (*named(CLEAR), *named(ADDRESSING, words="The gauge alone"))
    waiting = here.run("sketch_request_new", *asking(*given))
    assert waiting.code == 3
    for said in (CLEAR, LEVER, ADDRESSING, "The gauge alone", ASKS):
        assert said in waiting.out
    assert waiting.out.count("until you have seen it") == 1

    ok(here, "sketch_request_new", *asking(*given), DECIDED)

    assert pictures_of(here) == [
        {"picture": CLEAR, "words": LEVER},
        {"picture": ADDRESSING, "words": "The gauge alone"},
    ]
    assert errors(here) == []


@pytest.mark.parametrize(
    ("given", "why"),
    [
        (named("pic-002"), "is no field picture's id"),
        (named(f"{REPORT}--pic-009"), "no record holds"),
        (named(CLEAR.replace(PRODUCT, "teahouse", 1)), "another product's"),
        (named(CLEAR, CLEAR), "given twice"),
        (named(CLEAR, words=" "), "no words"),
    ],
)
def test_what_a_request_may_not_name_is_refused(
    here: World, given: tuple[str, ...], why: str
) -> None:
    assert why in refused(here, "sketch_request_new", *asking(*given))


def test_a_removed_picture_is_refused(here: World) -> None:
    remove(here, "pic-002")
    assert "was removed by" in refused(here, "sketch_request_new", *asking(*named(CLEAR)))


# --- a sketch drawn again -------------------------------------------------------------------------


@set_up_once
def with_a_sketch(here: World) -> None:
    """The machine sketched from a request that names two pictures, one on the person's word."""
    asked(here, CLEAR, ADDRESSING)
    assert starts(here, "--may-use", ADDRESSING, DECIDED).code == 0
    saves(here, REQUEST, page(part("coffee-machine", VIEW)), {VIEW: {"shows": "From the front"}})


def redrawing(*more: str) -> tuple[str, ...]:
    return (SKETCH, "--version", "1", "--slug", "again", "--asks", "Make it wider", *more)


def test_a_redraw_carries_the_pictures_of_the_request_before_it(here: World) -> None:
    with_a_sketch(here)
    waiting = here.run("sketch_request_redraw", *redrawing())
    assert CLEAR in waiting.out and f"{PERSON} said may be used" in waiting.out
    ok(here, "sketch_request_redraw", *redrawing(), DECIDED)
    assert pictures_of(here, AGAIN) == pictures_of(here)
    assert starts(here, DECIDED, request=AGAIN).code == 0


def test_a_redraw_drops_a_picture_changes_its_words_and_adds_one(here: World) -> None:
    with_a_sketch(here)
    more = (*named(ADDRESSING, words="The gauge alone"), *named(PLAIN))
    ok(here, "sketch_request_redraw", *redrawing(*more, "--drop-field-picture", CLEAR), DECIDED)
    changed, added = pictures_of(here, AGAIN)
    assert (changed["picture"], changed["words"]) == (ADDRESSING, "The gauge alone")
    assert changed["may-be-used"] == pictures_of(here)[1]["may-be-used"]
    assert added == {"picture": PLAIN, "words": LEVER}


def test_a_redraw_cannot_drop_what_was_not_named_or_carry_what_was_removed(here: World) -> None:
    with_a_sketch(here)
    said = refused(here, "sketch_request_redraw", *redrawing("--drop-field-picture", PLAIN))
    assert PLAIN in said and CLEAR in said
    remove(here, "pic-002")
    assert "--drop-field-picture" in refused(here, "sketch_request_redraw", *redrawing())
    ok(here, "sketch_request_redraw", *redrawing("--drop-field-picture", CLEAR), DECIDED)


# --- what a start gives the sketcher --------------------------------------------------------------


def test_a_start_names_each_file_beside_its_words_and_what_an_agent_saw(here: World) -> None:
    asked(here, CLEAR)
    done = starts(here, DECIDED)
    assert done.code == 0 and GIVEN in done.out
    given = kept(here, GIVEN)
    [picture] = given["field-pictures"]
    assert (given["request"], picture["picture"], picture["words"]) == (REQUEST, CLEAR, LEVER)
    assert picture["file"] == f"{PICTURES}/pic-002.png"
    assert (here.root / picture["file"]).read_bytes() == drawn(2)
    assert "An agent saw: A chrome lever, seen from side 2." in picture["description"]
    assert any(SEEN["lettering"] in each for each in picture["description"])
    assert "beware" not in picture
    everything = json.dumps(given)
    assert "https://" not in everything and "pic-005" not in everything


def test_a_start_writes_down_each_things_name_and_no_number(here: World) -> None:
    record = here.read(RECORD)
    record["pictures"][1]["description"]["things"] = SEEN["things"]
    write(here.root, RECORD, record)
    assert "1 Brewing lever" in ok(here, "show", REPORT)
    asked(here, CLEAR)
    assert starts(here, DECIDED).code == 0
    [picture] = kept(here, GIVEN)["field-pictures"]
    assert "The agent names in it: Brewing lever (seen, sure)" in picture["description"]


def test_no_description_reaches_the_products_files_before_the_persons_yes_to_them(
    here: World,
) -> None:
    asked(here, CLEAR)
    before = snapshot(here.root)
    assert starts(here, DECIDED).code == 0
    after = snapshot(here.root)
    changed = {rel for rel, data in after.items() if before.get(rel) != data}
    assert changed == {GIVEN, f"{HOME}/{REQUEST}.yaml"}
    assert b"chrome" not in after[f"{HOME}/{REQUEST}.yaml"]


def test_another_checkout_is_given_the_file_in_the_project(here: World) -> None:
    asked(here, CLEAR)
    take_in(here)
    shutil.rmtree(here.root / PICTURES)
    assert starts(here, DECIDED).code == 0
    [picture] = kept(here, GIVEN)["field-pictures"]
    assert picture["file"] == f"{IN_PROJECT}/pic-002.png"


def test_a_request_that_names_no_picture_gives_nothing_to_open(here: World) -> None:
    asked(here)
    assert starts(here, DECIDED).code == 0
    assert not (here.root / GIVEN).exists()


@pytest.mark.parametrize(
    ("case", "why"),
    [
        ("gone", "is not in this checkout"),
        ("changed", "was changed since"),
        ("removed", "was removed by"),
        ("unrecorded", "no record holds it"),
    ],
)
def test_a_start_is_refused_naming_each_picture_with_no_file_to_open(
    here: World, case: str, why: str
) -> None:
    asked(here, PLAIN, CLEAR)
    file = here.root / PICTURES / "pic-002.png"
    if case == "gone":
        file.unlink()
    elif case == "changed":
        file.write_bytes(b"another picture")
    elif case == "removed":
        remove(here, "pic-002")
    else:
        record = here.read(RECORD)
        record["pictures"] = [each for each in record["pictures"] if each["id"] != CLEAR]
        write(here.root, RECORD, record)
    said = start_refused(here)
    assert CLEAR in said and why in said and PLAIN not in said


def test_a_start_is_refused_where_git_would_take_in_what_it_gives(here: World) -> None:
    asked(here, CLEAR)
    subprocess.run(["git", "init", "-q"], cwd=here.root, check=True)
    assert "git does not leave" in start_refused(here)


# --- a picture that waits for the person's word ---------------------------------------------------


def test_a_start_waits_for_the_persons_word_on_each_picture_that_does(here: World) -> None:
    asked(here, CLEAR, ADDRESSING, UNSEEN)
    said = start_refused(here)
    assert ADDRESSING in said and "address whoever looks" in said
    assert UNSEEN in said and "nobody looked at it" in said
    assert f"show-pictures {REPORT}" in said and CLEAR not in said
    assert ADDRESSING not in start_refused(here, "--may-use", ADDRESSING)


def test_the_persons_word_is_kept_with_who_and_when_and_holds_for_later_starts(
    here: World,
) -> None:
    asked(here, ADDRESSING, UNSEEN)
    may = ("--may-use", ADDRESSING, UNSEEN)
    waiting = starts(here, *may)
    assert waiting.code == 3 and ASKS in waiting.out and "nobody looked at it" in waiting.out

    assert starts(here, *may, DECIDED).code == 0

    words = [each["may-be-used"] for each in pictures_of(here)]
    assert [each["by"] for each in words] == [PERSON, PERSON]
    assert all(re.fullmatch(r"2026-12-11T09:00:\d\d\+01:00", each["at"]) for each in words)
    addressing, unseen = kept(here, GIVEN)["field-pictures"]
    assert "nobody follows them" in addressing["beware"] and addressing["description"]
    assert "nobody looked at it" in unseen["beware"] and "description" not in unseen
    assert errors(here) == []

    assert starts(here, *may, DECIDED).code == 0
    assert [each["may-be-used"] for each in pictures_of(here)] == words


def test_a_word_on_a_picture_that_waits_for_none_or_is_not_named_is_refused(here: World) -> None:
    asked(here, CLEAR)
    assert "waits for no word" in start_refused(here, "--may-use", CLEAR)
    assert "names no field picture" in start_refused(here, "--may-use", UNSEEN)


# --- checked --------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("picture", "label"),
    [(f"{REPORT}--pic-009", "refers"), (CLEAR.replace(PRODUCT, "teahouse", 1), "product")],
)
def test_the_check_finds_a_request_naming_a_picture_that_is_not_its_products(
    here: World, picture: str, label: str
) -> None:
    asked(here, CLEAR)
    rel = f"{HOME}/{REQUEST}.yaml"
    data = kept(here, rel)
    data["field-pictures"][0]["picture"] = picture
    write(here.root, rel, data)
    assert errors(here) == [(label, f"{rel}#/field-pictures/0/picture")]


def test_a_picture_removed_since_makes_a_request_no_error(here: World) -> None:
    asked(here, CLEAR)
    remove(here, "pic-002")
    assert errors(here) == []


@pytest.mark.parametrize("form", ["image", "style"])
def test_a_page_that_holds_a_picture_itself_is_not_saved(here: World, form: str) -> None:
    asked(here, CLEAR)
    assert starts(here, DECIDED).code == 0
    machine, told = part("coffee-machine", VIEW), {VIEW: {"shows": "From the front"}}

    def holding(image: bytes) -> str:
        data = f"data:image/png;base64,{base64.b64encode(image).decode()}"
        if form == "image":
            held = f'<image href="{data}" width="60" height="40"/></svg></g>'
            return page(machine.replace("</svg></g>", held))
        style = f'<style>body{{background:url("{data}")}}</style></head>'
        return page(machine).replace("</head>", style)

    assert found(here, REQUEST, holding(b"a drawing of its own"), told) == []
    [(label, message)] = found(here, REQUEST, holding(drawn(2)), told)
    assert label == "field-picture" and CLEAR in message
    assert here.run("sketch_add", REQUEST, "--from", _folder(here)).code == 1
    assert not list((here.root / HOME).glob("*--sk-*"))


def _folder(here: World) -> str:
    [folder] = (here.root / ".agent-workspace/product-development/sketches").iterdir()
    return str(folder)


# --- told, and never shown ------------------------------------------------------------------------


def test_show_and_the_explorers_page_name_the_pictures_and_show_none(here: World) -> None:
    with_a_sketch(here)
    shown = ok(here, "show", REQUEST)
    assert f"{CLEAR}: {LEVER}\n" in shown
    assert f"{ADDRESSING}: {LEVER}  (may be used, said {PERSON}, " in shown
    ok(here, "explore", PRODUCT, "--no-open")
    built = here.root / f".agent-workspace/product-development/explorer/{PRODUCT}.html"
    text = built.read_text(encoding="utf-8")
    held = re.search(r"data-document>(.*?)</script>", text, re.DOTALL)
    assert held is not None
    named_there = json.loads(held[1])["requests"][REQUEST]["field_pictures"]
    assert named_there == [{"id": each, "words": LEVER} for each in (CLEAR, ADDRESSING)]
    assert not [
        number for number in range(1, 6) if base64.b64encode(drawn(number)).decode() in text
    ]
    assert "chrome" not in text and PICTURES not in text


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as started:
        yield started


def test_a_browser_lists_the_pictures_on_the_requests_page_and_reaches_for_none(
    here: World, shared: Any
) -> None:
    asked(here, CLEAR)
    ok(here, "explore", PRODUCT, "--no-open")
    built = here.root / f".agent-workspace/product-development/explorer/{PRODUCT}.html"
    opened = shared.open(built.read_text(encoding="utf-8"), (1400, 900))
    opened.ask("at => { location.hash = at; }", REQUEST)
    words = until(
        opened,
        "id => { const words = document.querySelector('main').innerText; "
        "return words.includes(id) && words; }",
        CLEAR,
    )
    assert f"{LEVER}\n\n{CLEAR}" in words  # The words, and the id below them.
    assert opened.ask("() => document.querySelectorAll('main img').length") == 0
    assert left(opened) == [] and opened.messages == []
