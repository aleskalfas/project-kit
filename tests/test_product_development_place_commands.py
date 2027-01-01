"""product-development's commands that write a field place (DEC-012 points 1 to 3): a draft handed
over whole on standard input and shown in full before the person says yes, each statement with its
passage, each gap in the open, and for a change what stood before; the yes that writes exactly what
was shown, with who and when; what is refused, with nothing kept; questions kept, answered and
dropped; a place or a thing set aside; and a place that waits with its reports' pictures."""

from __future__ import annotations

import io
import json
import re
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import (
    BAR,
    EVIDENCE,
    GAUGE,
    HANDLE,
    LEVER,
    ORDER,
    PASSAGES,
    PLACE,
    PLACE_FILE,
    data,
    with_a_place,
    with_a_report,
)
from tests.product_development_viewer import PRODUCT, REPORT, Viewer
from tests.product_development_world import DECIDED, NUMBERING, World, ok, read, started, write

SLUG = "baristas-side"
DRAFTS = ".agent-workspace/product-development/places"
DRAFT_FILE = f"{DRAFTS}/{PLACE}.json"
WAITS = f"the pictures of {REPORT} wait for your yes: until then, commit nothing its save wrote"


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    return World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))


@pytest.fixture
def bare(project: World) -> World:
    """A product with a report and its evidence, and no field place yet."""
    with_a_report(project)
    return project


@pytest.fixture
def here(project: World) -> World:
    """The same product, with the barista's side written."""
    with_a_place(project)
    return project


def statement(words: str, *sources: str) -> dict[str, Any]:
    return {"words": words, "sources": list(sources)}


MADE = statement("Coffee was made there, one cup at a time.", "barista-memoir")
PRESSED = statement("It pressed the water through the coffee.", "lever-manual")


def whole() -> dict[str, Any]:
    """A draft of a whole place, a step naming its lever by its name."""
    return {
        "name": "The barista's side",
        "account": {
            "purpose": [MADE],
            "steps": [
                {
                    "statements": [statement("The barista pulled the lever down.", "lever-manual")],
                    "used-things": ["Brewing lever"],
                }
            ],
            "passed-on": "not-found",
        },
        "used-things": [
            {"name": "The called order", "field-pictures": "does-not-apply"},
            {
                "name": "Brewing lever",
                "purpose": [{**PRESSED, "holds-for": "Machines with a spring"}],
                "field-pictures": [{"picture": BAR, "things": ["brewing lever"]}],
            },
        ],
        "questions": [
            {
                "question": "What was the second lever for?",
                "guess": {"words": "It let the steam out", "why": "It sits by the boiler"},
            },
            {
                "question": "How long did one cup take?",
                "claimed": {"report": REPORT, "words": "A cup took thirty seconds"},
            },
        ],
    }


def drafted(here: World, draft: Any, *target: str) -> pd.Run:
    """Hand `draft` over, for a new place where no `target` is given."""
    words = target or (PRODUCT, "--slug", SLUG)
    return here.run("place_draft", *words, given=json.dumps(draft))


def changed(here: World, **draft: Any) -> str:
    """Draft a change to the place, which must be shown; what was shown."""
    done = drafted(here, {key.replace("_", "-"): each for key, each in draft.items()}, PLACE)
    assert done.code == 0, done.err
    return done.out


def location(here: World) -> dict[str, bytes]:
    """Every file of the product's records, with its bytes."""
    held = pd.snapshot(here.root)
    return {rel: each for rel, each in held.items() if rel.startswith(f"{pd.LOCATION}/")}


def errors(here: World) -> list[str]:
    found = [
        *pd.LIB["checks"].check(here.root).findings,
        *pd.LIB["holding"].data_validation(here.root, here.root, pd.LOCATION),
    ]
    return [each.text() for each in found if each.severity == "error"]


def said(out: str) -> list[str]:
    return [line.strip() for line in out.splitlines()]


def after(out: str, head: str, count: int = 1) -> list[str]:
    """The `count` lines of `out` after the first that reads `head`."""
    lines = said(out)
    assert head in lines, out
    at = lines.index(head)
    return lines[at + 1 : at + 1 + count]


# --- a new place, shown and written --------------------------------------------------------------


def test_a_draft_shows_the_whole_place_and_writes_nothing_of_the_product(bare: World) -> None:
    stood = location(bare)
    done = drafted(bare, whole())
    assert done.code == 0, done.err
    assert location(bare) == stood
    [words, passage] = after(done.out, "what it was for:", 2)
    assert words == "- Coffee was made there, one cup at a time."
    assert passage == (
        'barista-memoir: "We held the lever down until the cup was full, then pushed it up by '
        'hand." (Barista memoir https://cafe.example/barista-memoir, read on 2026-12-10)'
    )
    assert "nobody checked it against its page" in done.out
    lines = said(done.out)
    assert "what it passed on to other places: not found" in lines
    assert "what it received from other places: not written yet" in lines
    assert "pictures of the real thing: does not apply" in lines
    assert "- It pressed the water through the coffee.  (holds for: Machines with a spring)" in (
        lines
    )
    assert f"{BAR}: brewing lever" in lines
    assert after(done.out, "1. open: What was the second lever for?") == [
        "a guess, no statement: It let the steam out. Its reason: It sits by the boiler"
    ]
    assert f"claimed by a finding of {REPORT}, beyond its passage: A cup took thirty seconds" in (
        lines
    )


def test_the_yes_writes_the_place_shown_with_who_and_when_and_breaks_nothing(bare: World) -> None:
    drafted(bare, whole())
    out = ok(bare, "place_write", "--unreviewed", PLACE, DECIDED)
    assert f"Wrote the field place `{PLACE}`: `{PLACE_FILE}`." in out
    place = read(bare.root, PLACE_FILE)
    [order, lever] = place["used-things"]
    assert (order["number"], lever["number"]) == (1, 2)
    assert place["account"]["steps"][0]["used-things"] == [f"{PLACE}--ut-002"]
    assert place["account"]["purpose"] == [MADE]
    assert place["questions"][1]["claimed"]["report"] == f"[research-note:{REPORT}]"
    for each in (place, order, lever, *place["questions"]):
        [state] = each["states"]
        assert state["by"] == pd.PERSON
        assert state["at"].startswith("2026-12-11T09:")
        assert "history" not in each
    assert (
        read(bare.root, NUMBERING)["highest"].items()
        >= {
            f"{PRODUCT}--fp": 1,
            f"{PLACE}--ut": 2,
        }.items()
    )
    assert errors(bare) == []
    assert not (bare.root / DRAFT_FILE).exists()


def test_without_the_persons_word_the_draft_is_shown_again_and_nothing_written(
    bare: World,
) -> None:
    shown = drafted(bare, whole()).out.split("\n\n")[0]
    stood = location(bare)
    done = bare.run("place_write", "--unreviewed", PLACE)
    assert done.code == 3
    assert done.out.startswith(shown)
    assert location(bare) == stood


def test_a_person_at_the_terminal_is_asked_with_the_whole_draft(bare: World) -> None:
    shown = drafted(bare, whole()).out.split("\n\n")[0]
    refused = bare.run("place_write", "--unreviewed", PLACE, terminal=True, answers=[False])
    assert refused.code == 1
    assert not (bare.root / PLACE_FILE).exists()
    written = bare.run("place_write", "--unreviewed", PLACE, terminal=True, answers=[True])
    assert written.code == 0
    assert written.asked[0].startswith(shown)
    assert "never that a source is right" in written.asked[0]
    assert (bare.root / PLACE_FILE).exists()


def test_a_place_and_its_things_take_numbers_never_given_before(here: World) -> None:
    done = drafted(
        here, {"name": "The till", "used-things": [{"name": "Bell"}]}, PRODUCT, "--slug", "till"
    )
    assert f"{PRODUCT}--fp-002-till--ut-001  Bell" in said(done.out)
    ok(here, "place_write", "--unreviewed", f"{PRODUCT}--fp-002-till", DECIDED)
    place = data()
    del place["used-things"][3]
    write(here.root, PLACE_FILE, place)
    assert f"{PLACE}--ut-005  Steam tap, new" in said(
        changed(here, used_things=[{"name": "Steam tap"}])
    )


def test_words_are_written_as_they_are_shown(bare: World) -> None:
    draft = {"name": "The\n  bar\x1b[2J", "used-things": [{"name": "Lever"}]}
    out = drafted(bare, draft).out
    assert "name: The bar [2J" in said(out)
    ok(bare, "place_write", "--unreviewed", PLACE, DECIDED)
    assert read(bare.root, PLACE_FILE)["name"] == "The bar [2J"


def test_the_draft_is_read_from_standard_input(monkeypatch: pytest.MonkeyPatch) -> None:
    handed = "name: The barista's side at the café\n"
    stream = io.TextIOWrapper(io.BytesIO(handed.encode("utf-8")), encoding="ascii")
    monkeypatch.setattr("sys.stdin", stream)
    ctx = pd.LIB["acting"].real_context(pd.DAY, None, pd.LIB["running"].whole_check)
    assert ctx.given() == handed


def test_the_draft_the_skill_gives_as_its_example_is_taken_whole(bare: World) -> None:
    """The guide copies its form from there, so the command takes it, each source it cites and the
    report it names being ones the café holds."""
    steps = pd.CAPABILITY / "skills/product-development/field-places.md"
    example = re.findall(r"<<'DRAFT'\n(.*?)\nDRAFT", steps.read_text(encoding="utf-8"), re.S)[-1]
    cited = sorted(set(re.findall(r"sources: \[([a-z0-9-]+)\]", example)))
    for slug, held in zip(cited, PASSAGES, strict=True):
        example = example.replace(f"[{slug}]", f"[{held}]")
    given = re.sub(r"report: \S+", f"report: {REPORT}", example)
    done = bare.run("place_draft", PRODUCT, "--slug", SLUG, given=given)
    assert done.code == 0, done.err
    ok(bare, "place_write", "--unreviewed", PLACE, DECIDED)
    assert errors(bare) == []


# --- a change ------------------------------------------------------------------------------------


def test_a_change_shows_what_stood_before_and_nothing_that_stays(here: World) -> None:
    out = changed(
        here,
        name="Behind the counter",
        account={"passed-on": [statement("Each cup, to the guest.", "bar-history")]},
        used_things=[
            {"number": 1, "purpose": [statement("It pressed the water.", "lever-manual")]}
        ],
    )
    assert "name: Behind the counter, where it read The barista's side" in said(out)
    [now, _, before] = after(out, "what it passed on to other places:", 3)
    assert (now, before) == ("- Each cup, to the guest.", "before: not found")
    assert after(out, "before:") == ["- It pressed the water through the coffee."]
    assert "how it was worked or ran:" not in said(out)
    assert GAUGE not in out
    assert f"still not written yet: what went wrong, of {ORDER} The called order" in said(out)


def test_a_change_keeps_which_parts_it_wrote_who_said_yes_and_when(here: World) -> None:
    stood = read(here.root, PLACE_FILE)
    changed(
        here,
        account={"passed-on": "does-not-apply", "purpose": stood["account"]["purpose"]},
        used_things=[{"number": 1, "went-wrong": "not-found"}],
    )
    done = here.run("place_write", "--unreviewed", PLACE, DECIDED, who=pd.OTHER)
    assert done.code == 0, done.err
    place = read(here.root, PLACE_FILE)
    assert place["account"] == {**stood["account"], "passed-on": "does-not-apply"}
    assert place["history"][:-1] == stood["history"]
    assert place["history"][-1]["changed"] == ["passed-on"]
    lever = place["used-things"][0]
    assert lever["history"][-1]["changed"] == ["went-wrong"]
    assert {lever["history"][-1]["by"], place["history"][-1]["by"]} == {pd.OTHER}
    assert place["used-things"][1:] == stood["used-things"][1:]
    assert errors(here) == []


def test_a_change_that_changes_nothing_keeps_no_draft(here: World) -> None:
    changed(here, name="Behind the counter")
    out = changed(here, name="The barista's side")
    assert "says that already" in out
    assert not (here.root / DRAFT_FILE).exists()


# --- the yes is held to what was shown -----------------------------------------------------------


def _another_passage(here: World) -> None:
    held = read(here.root, EVIDENCE)
    held["records"][0]["excerpt"] = "Something else."
    write(here.root, EVIDENCE, held)


def _another_change(here: World) -> None:
    place = data()
    place["used-things"][0]["purpose"] = "not-found"
    write(here.root, PLACE_FILE, place)


@pytest.mark.parametrize("change", [_another_passage, _another_change])
def test_what_would_no_longer_be_what_was_shown_is_not_written(here: World, change: Any) -> None:
    changed(here, used_things=[{"number": 1, "purpose": [MADE, PRESSED]}])
    change(here)
    stood = location(here)
    done = here.run("place_write", "--unreviewed", PLACE, DECIDED)
    assert done.code == 1
    assert "something else than was shown" in done.err
    assert location(here) == stood


def test_a_new_place_whose_number_was_taken_meanwhile_is_not_written(bare: World) -> None:
    drafted(bare, whole())
    drafted(bare, {"name": "The till"}, PRODUCT, "--slug", "till")
    ok(bare, "place_write", "--unreviewed", f"{PRODUCT}--fp-001-till", DECIDED)
    done = bare.run("place_write", "--unreviewed", PLACE, DECIDED)
    assert done.code == 1
    assert not (bare.root / PLACE_FILE).exists()


@pytest.mark.parametrize("place", [PLACE, "../../../etc/passwd", PRODUCT])
def test_a_place_no_draft_waits_for_is_not_written(bare: World, place: str) -> None:
    done = bare.run("place_write", "--unreviewed", place, DECIDED)
    assert done.code == 1
    assert "place draft" in done.err


# --- refused -------------------------------------------------------------------------------------


def _thing(**parts: Any) -> dict[str, Any]:
    kept = {key.replace("_", "-"): each for key, each in parts.items()}
    return {"name": "The bar", "used-things": [{"name": "Lever", **kept}]}


@pytest.mark.parametrize(
    ("draft", "why"),
    [
        (_thing(purpose=[{"words": "It pressed the water."}]), "names no source"),
        (_thing(purpose=[statement("It pressed the water.")]), "names no source"),
        (_thing(purpose=[statement("It pressed.", "lost-page")]), "holds no such record"),
        (_thing(purpose=["not-found", PRESSED]), "a mark stands alone"),
        (_thing(purpose="unknown"), "neither a mark"),
        (_thing(purpose=[]), "neither a mark"),
        (_thing(purpose=[{**PRESSED, "guess": "Steam"}]), "holds `guess`"),
        (
            _thing(field_pictures=[{"picture": BAR, "things": ["steam tap"]}]),
            "which its description does not name",
        ),
        (
            _thing(field_pictures=[{"picture": f"{REPORT}--pic-009", "things": ["steam tap"]}]),
            "which no record of pictures holds",
        ),
        (
            {
                "name": "The bar",
                "account": {"steps": [{"statements": [PRESSED], "used-things": ["Steam tap"]}]},
            },
            "`Steam tap`, which the place lacks",
        ),
        (
            {
                "name": "The bar",
                "used-things": [{"name": "Lever"}, {"name": "Lever"}],
                "account": {"steps": [{"statements": [PRESSED], "used-things": ["Lever"]}]},
            },
            "1, 2 have that name",
        ),
        (
            {"name": "The bar", "questions": [{"question": "Why?", "guess": {"words": "So"}}]},
            "`why`",
        ),
        ({"account": {"purpose": [MADE]}}, "takes a `name`"),
        ({"name": "The bar", "notes": "x"}, "holds `notes`"),
        ("words alone", "is no mapping"),
    ],
)
def test_a_draft_is_refused_with_nothing_written_or_kept(bare: World, draft: Any, why: str) -> None:
    stood = location(bare)
    done = drafted(bare, draft)
    assert done.code == 1
    assert why in done.err, done.err
    assert location(bare) == stood
    assert not (bare.root / DRAFTS).exists()


@pytest.mark.parametrize(
    ("target", "why"),
    [
        ((PRODUCT,), "takes a slug"),
        ((PRODUCT, "--slug", "The Bar"), "is no slug"),
        ((PLACE, "--slug", SLUG), "never changes"),
        (("teahouse", "--slug", SLUG), "holds no product"),
        ((PLACE,), "holds no field place"),
    ],
)
def test_a_draft_for_what_is_not_there_is_refused(
    bare: World, target: tuple[str, ...], why: str
) -> None:
    done = drafted(bare, {"name": "The bar"}, *target)
    assert done.code == 1
    assert why in done.err


def test_a_draft_that_does_not_parse_is_refused_naming_the_line(bare: World) -> None:
    handed = "name: The bar\naccount: the bar: its side\n"
    done = bare.run("place_draft", PRODUCT, "--slug", SLUG, given=handed)
    assert done.code == 1
    assert "in line 2" in done.err


def test_a_draft_with_nothing_on_standard_input_is_refused_and_never_waits(bare: World) -> None:
    for terminal in (False, True):
        done = bare.run("place_draft", PRODUCT, "--slug", SLUG, terminal=terminal)
        assert done.code == 1
        assert "nothing is on standard input" in done.err


# --- questions -----------------------------------------------------------------------------------


def test_a_question_is_answered_where_statements_say_it_and_shown_with_them(here: World) -> None:
    out = changed(
        here,
        used_things=[{"name": "Second lever", "purpose": [PRESSED]}],
        questions=[
            {
                "number": 1,
                "answered-in": [{"part": "purpose", "used-thing": "Second lever"}],
            }
        ],
    )
    head = f"its answer stands in what it was for, of {PLACE}--ut-005 Second lever:"
    [words, passage] = after(out, head, 2)
    assert words == "- It pressed the water through the coffee."
    assert passage.startswith("lever-manual: ")
    ok(here, "place_write", "--unreviewed", PLACE, DECIDED)
    states = read(here.root, PLACE_FILE)["questions"][0]["states"]
    assert [each["state"] for each in states] == ["open", "answered"]
    assert states[-1]["by"] == pd.PERSON


def test_a_question_is_dropped_with_why_and_a_new_one_kept_after_it(here: World) -> None:
    out = changed(
        here,
        questions=[
            {"number": 2, "dropped": "The time does not matter"},
            {"question": "Who cleaned the machine?"},
        ],
    )
    assert "2. dropped, because The time does not matter: How long did one cup take?" in said(out)
    assert "4. open: Who cleaned the machine?" in said(out)
    ok(here, "place_write", "--unreviewed", PLACE, DECIDED)
    questions = read(here.root, PLACE_FILE)["questions"]
    assert questions[1]["states"][-1]["why"] == "The time does not matter"
    assert questions[3]["number"] == 4
    assert errors(here) == []


@pytest.mark.parametrize(
    ("question", "why"),
    [
        ({"number": 1, "answered-in": [{"part": "passed-on"}]}, "holds no statement"),
        (
            {"number": 1, "answered-in": [{"part": "purpose", "used-thing": HANDLE}]},
            f"`{HANDLE}`, which is set aside",
        ),
        ({"number": 1, "answered-in": [{"part": "history"}]}, "names no `part`"),
        ({"number": 1, "answered-in": []}, "no list of one or more"),
        ({"number": 1}, "why it is dropped"),
        ({"number": 3, "dropped": "Known"}, "is answered already"),
        ({"number": 9, "dropped": "Known"}, "holds no question 9"),
    ],
)
def test_a_question_that_cannot_be_ended_so_is_refused(
    here: World, question: dict[str, Any], why: str
) -> None:
    done = drafted(here, {"questions": [question]}, PLACE)
    assert done.code == 1
    assert why in done.err, done.err


# --- set aside -----------------------------------------------------------------------------------


def test_a_used_thing_is_set_aside_with_why_what_replaces_it_and_where_it_is_named(
    here: World,
) -> None:
    words = (
        "place_set_aside",
        "--unreviewed",
        LEVER,
        "--why",
        "It is the gauge",
        "--replaced-by",
        GAUGE,
    )
    asked = here.run(*words)
    assert asked.code == 3
    assert "Step 2 of how the work ran there still names it" in asked.out
    ok(here, *words, DECIDED)
    state = read(here.root, PLACE_FILE)["used-things"][0]["states"][-1]
    assert (state["state"], state["why"], state["replaced-by"], state["by"]) == (
        *("set-aside", "It is the gauge", GAUGE),
        pd.PERSON,
    )
    assert errors(here) == []
    done = drafted(here, {"used-things": [{"number": 1, "purpose": "not-found"}]}, PLACE)
    assert "is set aside" in done.err


def test_a_place_is_set_aside_for_another_and_takes_nothing_more(here: World) -> None:
    other = f"{PRODUCT}--fp-002-counter"
    drafted(here, {"name": "The counter"}, PRODUCT, "--slug", "counter")
    ok(here, "place_write", "--unreviewed", other, DECIDED)
    why = ("--why", "They are one", "--replaced-by", other)
    ok(here, "place_set_aside", "--unreviewed", PLACE, *why, DECIDED)
    state = read(here.root, PLACE_FILE)["states"][-1]
    assert (state["state"], state["replaced-by"]) == ("set-aside", f"[field-place:{other}]")
    assert errors(here) == []
    assert "set aside" in drafted(here, {"name": "The bar"}, PLACE).err
    assert (
        "set aside already"
        in here.run("place_set_aside", "--unreviewed", LEVER, "--why", "x", DECIDED).err
    )
    back = ("--why", "x", "--replaced-by", PLACE)
    assert (
        "is set aside too" in here.run("place_set_aside", "--unreviewed", other, *back, DECIDED).err
    )


@pytest.mark.parametrize(
    ("target", "instead", "why"),
    [
        (HANDLE, None, "is set aside already"),
        (f"{PLACE}--ut-009", None, "holds no used thing 9"),
        (f"{PRODUCT}--fp-009-lost", None, "holds no field place"),
        (LEVER, LEVER, "cannot take its own place"),
        (PLACE, PLACE, "cannot take its own place"),
        (LEVER, HANDLE, "is set aside too"),
        (LEVER, f"{PLACE}--ut-009", "holds no used thing 9"),
        (LEVER, PLACE, "is not a used thing's id"),
        (PLACE, GAUGE, "is not a field place's id"),
        (LEVER, GAUGE.replace(PRODUCT, "teahouse", 1), "belongs to the product `teahouse`"),
    ],
)
def test_what_cannot_be_set_aside_so_is_refused(
    here: World, target: str, instead: str | None, why: str
) -> None:
    started(here, "teahouse")
    stood = location(here)
    by = ("--replaced-by", instead) if instead else ()
    done = here.run("place_set_aside", "--unreviewed", target, "--why", "Wrong", *by, DECIDED)
    assert done.code == 1
    assert why in done.err, done.err
    assert location(here) == stood


# --- committed no earlier than its reports -------------------------------------------------------


@pytest.mark.parametrize(
    "draft",
    [
        {"name": "The bar", "account": {"purpose": [MADE]}},
        _thing(field_pictures=[{"picture": BAR, "things": ["brewing lever"]}]),
    ],
)
def test_a_place_that_names_what_a_waiting_report_found_says_that_it_waits(
    bare: World, draft: dict[str, Any]
) -> None:
    drafted(bare, draft)
    assert f"{WAITS}, nor `{PLACE_FILE}`" in ok(bare, "place_write", "--unreviewed", PLACE, DECIDED)


def test_a_place_waits_for_nothing_once_the_person_looked_or_where_it_names_nothing(
    bare: World,
) -> None:
    drafted(bare, {"name": "The till"}, PRODUCT, "--slug", "till")
    assert WAITS not in ok(bare, "place_write", "--unreviewed", f"{PRODUCT}--fp-001-till", DECIDED)
    ok(bare, "record_visibility", "private", DECIDED)
    ok(bare, "research_take_in_pictures", REPORT, DECIDED)
    drafted(bare, whole(), PRODUCT, "--slug", SLUG)
    second = f"{PRODUCT}--fp-002-{SLUG}"
    assert WAITS not in ok(bare, "place_write", "--unreviewed", second, DECIDED)
