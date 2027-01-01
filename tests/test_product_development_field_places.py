"""product-development's field places (DEC-012): a whole one held to its schema and the check with
nothing found; what the schema refuses, a statement with no source among it; each thing a place
names that is not there, an error; what `show` tells of a place, of one used thing and of a product,
each statement beside its passage and each gap in the open; the status's line and open questions;
the numbers of its used things, never given again; and a split that takes none."""

from __future__ import annotations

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
    PLACE,
    PLACE_FILE,
    data,
    lay,
    with_a_place,
)
from tests.product_development_viewer import FOLDER, PRODUCT, REPORT, Viewer, explored
from tests.product_development_world import DECIDED, World, ok, read, started, write

OTHER_PLACE = f"{PRODUCT}--fp-002-the-till"
FOREIGN = "teahouse"


@pytest.fixture
def bare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    return World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))


@pytest.fixture
def here(bare: World) -> World:
    with_a_place(bare)
    return bare


def errors(here: World) -> list[tuple[str, str]]:
    """What the check and the backbone's data validation find wrong, as each one's label and
    place."""
    found = [
        *pd.LIB["checks"].check(here.root).findings,
        *pd.LIB["holding"].data_validation(here.root, here.root, pd.LOCATION),
    ]
    return [(each.label, each.location) for each in found if each.severity == "error"]


def small(place_id: str = OTHER_PLACE, **more: Any) -> dict[str, Any]:
    """A place that holds its name alone, and what `more` gives."""
    kept = {key: data()[key] for key in ("pkit_schema", "schema_version", "states")}
    return {**kept, "id": place_id, "name": "The till", **more}


def _put(place: dict[str, Any], pointer: str, value: object) -> dict[str, Any]:
    """`place` with `value` at the JSON Pointer `pointer`."""
    *path, last = pointer.strip("/").split("/")
    at: Any = place
    for key in path:
        at = at[int(key)] if isinstance(at, list) else at[key]
    at[int(last) if isinstance(at, list) else last] = value
    return place


# --- held to its schema and the check ----------------------------------------------------------


def test_a_whole_place_with_gaps_marked_and_a_part_not_written_breaks_nothing(here: World) -> None:
    assert errors(here) == []


def test_a_place_that_holds_its_name_alone_breaks_nothing(here: World) -> None:
    lay(here, small())
    assert errors(here) == []


@pytest.mark.parametrize(
    ("pointer", "value"),
    [
        ("/account/purpose/0/sources", []),
        ("/account/purpose", []),
        ("/account/purpose", "unknown"),
        ("/account/steps/0/statements", []),
        ("/used-things/0/field-pictures/0/things", []),
        ("/used-things/0/number", 0),
        ("/used-things/3/states/1/why", ""),
        ("/questions/0/guess/why", ""),
        ("/states/0/by", ""),
        ("/history/0/changed/0", "id"),
    ],
)
def test_the_schema_refuses_what_a_place_may_not_hold(
    here: World, pointer: str, value: object
) -> None:
    lay(here, _put(data(), pointer, value))
    part = f"{PLACE_FILE}#/{pointer.split('/')[1]}"
    assert "data" in [label for label, place in errors(here) if place.startswith(part)]


# --- what it names is there --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("pointer", "value", "label"),
    [
        ("/account/purpose/0/sources/0", "lost-page", "study"),
        ("/account/steps/1/statements/0/sources/0", "lost-page", "study"),
        ("/used-things/0/how-worked/1/sources/0", "lost-page", "study"),
        ("/used-things/0/field-pictures/0/picture", f"{REPORT}--pic-009", "refers"),
        ("/used-things/0/field-pictures/0/picture", BAR.replace(PRODUCT, FOREIGN, 1), "product"),
        ("/used-things/0/field-pictures/0/things/0", "steam tap", "refers"),
        ("/account/steps/1/used-things/0", f"{PLACE}--ut-009", "refers"),
        ("/used-things/3/states/1/replaced-by", f"{PLACE}--ut-009", "refers"),
        ("/used-things/3/states/1/replaced-by", f"{OTHER_PLACE}--ut-001", "refers"),
        ("/used-things/3/states/1/replaced-by", LEVER.replace(PRODUCT, FOREIGN, 1), "product"),
        ("/used-things/2/number", 2, "number"),
        ("/questions/1/number", 1, "number"),
    ],
)
def test_the_check_names_each_thing_a_place_names_that_is_not_there(
    here: World, pointer: str, value: object, label: str
) -> None:
    place = _put(data(), pointer, value)
    if pointer == "/used-things/2/number":
        place["account"]["steps"][0]["used-things"] = [LEVER]
    lay(here, place)
    assert errors(here) == [(label, f"{PLACE_FILE}#{pointer}")]


def test_a_thing_may_be_named_as_the_page_of_its_picture_tells_it(here: World) -> None:
    held = here.read(f"{FOLDER}/notes/{REPORT}.pictures.yaml")
    assert held["pictures"][0]["description"]["things"][0]["name"] == "brewing lever"
    assert "Brewing lever" in ok(here, "show", REPORT)
    lay(here, _put(data(), "/used-things/0/field-pictures/0/things/0", "Brewing lever"))
    assert errors(here) == []


def test_a_place_whose_products_evidence_file_is_gone_is_an_error_at_each_source(
    here: World,
) -> None:
    (here.root / EVIDENCE).unlink()
    found = [place for label, place in errors(here) if label == "study"]
    assert f"{PLACE_FILE}#/account/purpose/0/sources/0" in found


@pytest.mark.parametrize(
    ("instead", "label"),
    [(f"{PRODUCT}--fp-009-lost", "data"), (f"{FOREIGN}--fp-001-counter", "product")],
)
def test_a_place_set_aside_for_one_the_product_does_not_hold_is_an_error(
    here: World, instead: str, label: str
) -> None:
    started(here, FOREIGN)
    lay(here, small(f"{FOREIGN}--fp-001-counter"))
    aside = {**data()["used-things"][3]["states"][1], "replaced-by": f"[field-place:{instead}]"}
    rel = lay(here, small(states=[*data()["states"], aside]))
    assert [(found, place.partition("#")[0]) for found, place in errors(here)] == [(label, rel)]


def test_a_place_or_a_thing_set_aside_for_one_the_product_holds_is_no_error(here: World) -> None:
    aside = {**data()["used-things"][3]["states"][1], "replaced-by": f"[field-place:{PLACE}]"}
    thing = {**data()["used-things"][3], "number": 1}
    lay(here, {**small(states=[*data()["states"], aside]), "used-things": [thing]})
    assert errors(here) == []


def test_a_question_naming_a_report_of_another_product_is_an_error(here: World) -> None:
    started(here, FOREIGN)
    questions = [data()["questions"][1]]
    rel = lay(here, small(f"{FOREIGN}--fp-001-counter", questions=questions))
    assert errors(here) == [("product", f"{rel}#/questions/0/claimed/report")]


def test_a_question_naming_a_report_where_the_product_holds_none_is_an_error(bare: World) -> None:
    explored(bare)
    rel = lay(bare, small(questions=[data()["questions"][1]]))
    assert errors(bare) == [("refers", f"{rel}#/questions/0/claimed/report")]


def test_a_place_named_or_lying_other_than_its_id_says_is_an_error(here: World) -> None:
    started(here, FOREIGN)
    (here.root / PLACE_FILE).rename(here.root / f"{FOLDER.replace(PRODUCT, FOREIGN)}/bar.yaml")
    assert {label for label, _ in errors(here)} == {"name", "product"}


# --- told --------------------------------------------------------------------------------------


def _after(out: str, head: str, count: int) -> list[str]:
    """The `count` lines of `out` after the first that reads `head`, without their indents."""
    lines = [line.strip() for line in out.splitlines()]
    assert head in lines, out
    at = lines.index(head)
    return lines[at + 1 : at + 1 + count]


def test_show_gives_each_statement_beside_the_passage_it_rests_on(here: World) -> None:
    out = ok(here, "show", PLACE)
    assert "nobody checked it against its page" in out
    [said, passage] = _after(out, "what it was for:", 2)
    assert said == "- Coffee was made there, one cup at a time.  (not reviewed)"
    assert passage.startswith(
        'barista-memoir: "We held the lever down until the cup was full, then pushed it up by '
        'hand." (Barista memoir https://cafe.example/barista-memoir, read on 2026-12-10'
    )
    assert _after(out, f"step 2, with {LEVER} Brewing lever:", 1) == [
        "- The barista pulled the lever down.  (not reviewed)"
    ]


def test_show_lets_two_sources_that_disagree_stand_each_with_its_own(here: World) -> None:
    told = ok(here, "show", LEVER)
    [first, manual, second, memoir] = _after(told, "how it was worked or ran:", 4)
    assert first.endswith("(holds for: Machines with a spring)  (not reviewed)")
    assert manual.startswith("lever-manual: ")
    assert second == "- It was held down, then pushed up by hand.  (not reviewed)"
    assert memoir.startswith("barista-memoir: ")


def test_show_says_each_gap_in_the_open(here: World) -> None:
    assert "  what showed the effect: not found" in ok(here, "show", LEVER)
    assert "  what it acted on: does not apply" in ok(here, "show", GAUGE)
    assert "  what went wrong: not written yet" in ok(here, "show", ORDER)


def test_show_tells_a_guess_and_a_claim_apart_from_the_question(here: World) -> None:
    out = ok(here, "show", PLACE)
    [guess] = _after(
        out, f"1. open: What was the second lever for? ({pd.PERSON}, 2026-12-11T10:04:00+01:00)", 1
    )
    assert guess == (
        "a guess, no statement: It let the steam out. Its reason: It sits by the boiler"
    )
    assert f"claimed by a finding of {REPORT}, beyond its passage: A cup took thirty" in out


def test_show_says_who_said_yes_to_what_and_when_and_what_took_a_things_place(here: World) -> None:
    lever, handle = ok(here, "show", LEVER), ok(here, "show", HANDLE)
    assert f"written, on the word of: {pd.PERSON}, 2026-12-11T10:00:00+01:00" in lever
    assert f"written anew: what went wrong, on the word of: {pd.OTHER}, 2026-12-14" in lever
    assert f"set aside, replaced by {LEVER}, because It is the brewing lever." in handle


def test_show_names_the_things_in_a_picture_that_are_the_used_thing(here: World) -> None:
    assert _after(ok(here, "show", LEVER), "pictures of the real thing:", 1) == [
        f"{BAR}: brewing lever"
    ]


def test_show_prints_no_sign_a_terminal_acts_on_from_a_passage(here: World) -> None:
    held = read(here.root, EVIDENCE)
    for record in held["records"]:
        record["excerpt"] = "Pull\x1b[2Jdown"
    # The backbone's YAML writer escapes the sign, as a fetching tool's output would hold it.
    write(here.root, EVIDENCE, held)
    out = ok(here, "show", PLACE)
    assert "\x1b" not in out and "Pull [2Jdown" in out


@pytest.mark.parametrize("thing", [f"{PLACE}--ut-009", f"{OTHER_PLACE}--ut-001"])
def test_show_refuses_a_used_thing_nobody_holds(here: World, thing: str) -> None:
    done = here.run("show", thing)
    assert done.code != 0
    assert f"holds no used thing `{thing}`" in done.err


def test_show_lists_the_places_of_a_product(here: World) -> None:
    [line] = _after(ok(here, "show", PRODUCT), "field places:", 1)
    assert line == f"{PLACE}  The barista's side  (3 used things; 1 part not written yet)"


def test_status_names_each_place_with_its_review_and_its_open_questions(here: World) -> None:
    aside = {key: value for key, value in data()["used-things"][3]["states"][1].items()}
    aside["replaced-by"] = f"[field-place:{PLACE}]"
    questions = data()["questions"][:1]
    lay(here, small(states=[*data()["states"], aside], questions=questions))
    lines = [line.strip() for line in ok(here, "status").splitlines()]
    named = [index for index, line in enumerate(lines) if line.startswith(PLACE)]
    assert len(named) == 1, lines
    at = named[0]
    assert lines[at + 1 : at + 4] == [
        "not reviewed",
        "open question 1: What was the second lever for?",
        "open question 2: How long did one cup take?",
    ]
    assert lines[at + 4].startswith(f"{OTHER_PLACE}  The till  (set aside, replaced by {PLACE}")
    assert sum(line.startswith("open question") for line in lines) == 2


# --- its numbers, and a split --------------------------------------------------------------------


def test_a_used_things_number_is_never_given_again(here: World) -> None:
    ids, model, numbering = (pd.LIB[name] for name in ("ids", "model", "numbering"))
    own = ids.numbering_of(PLACE, ids.USED_THING_KIND)

    def following() -> int:
        held = model.read(here.root, pd.LOCATION)
        return numbering.next_number(numbering.kept(held), held.numbered(), own)

    assert following() == 5
    kept = read(here.root, pd.NUMBERING)
    del kept["highest"][own]
    write(here.root, pd.NUMBERING, kept)
    assert following() == 5, "the highest number the file holds stands where none is kept"
    place = data()
    del place["used-things"][3]
    lay(here, place)
    write(here.root, pd.NUMBERING, {**kept, "highest": {**kept["highest"], own: 4}})
    assert following() == 5, "the number kept stands where its used thing is gone"
    assert errors(here) == []


def test_a_product_split_off_takes_no_field_place(here: World) -> None:
    done = ok(
        here,
        *("shaping_variation_new", PRODUCT, "--slug", "at-home"),
        *("--idea", "A machine for one kitchen", DECIDED),
    )
    variation = done.split("`")[1]
    ok(
        here,
        *("shaping_variation_split_off", variation, "--product", "kitchen"),
        *("--why", "It stands alone", DECIDED),
    )
    taken = [path.name for path in (here.root / pd.LOCATION / "products/kitchen").rglob("*--fp-*")]
    assert taken == []
    assert (here.root / PLACE_FILE).exists()
