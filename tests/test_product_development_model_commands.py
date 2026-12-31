"""product-development's commands that write a product's models, and say which of them a picture
shows (DEC-014 points 1, 2 and 5): a draft handed over whole on standard input and shown before the
person says yes, each tie with its passage, and for a change what stood before; the yes that writes
exactly what was shown, with who and when; a model or a tie set aside, seen with all that still
names it; which models are compared; the pictures of a report answered in one go, each with where
that came from; what is refused, with nothing written; and what waits with a report's pictures."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.adopter_repo import GitRepo
from tests.in_process import route_pkit
from tests.product_development_field_place import BAR, EVIDENCE, PLACE, with_a_report
from tests.product_development_models import (
    FAEMA,
    GAGGIA,
    LEVERS,
    LIST,
    LIST_FILE,
    MUSEUM,
    PICTURES_FILE,
    PRESSING,
    PUMP_PICTURE,
    SHORT,
    SWITCH,
    TILL_FILE,
    UNKNOWN,
    models,
    with_models,
)
from tests.product_development_viewer import PRODUCT, REPORT, Viewer
from tests.product_development_world import DECIDED, NUMBERING, World, ok, started, write
from tests.test_product_development_pictures_page import STORY

DRAFT_FILE = f".agent-workspace/product-development/models/{LIST}.json"
WAITS = f"the pictures of {REPORT} wait for your yes: until then, commit nothing its save wrote"


@pytest.fixture
def bare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A product with a report, its two pictures and its evidence, and no model yet."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    made = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_a_report(made)
    return made


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The café with its seven models, two places and three pictures."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    made = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_models(made)
    return made


def new(name: str, slug: str, kind: str, *ties: dict[str, Any], **more: Any) -> dict[str, Any]:
    return {
        **{"name": name, "slug": slug, "kind": kind},
        **more,
        **({"ties": list(ties)} if ties else {}),
    }


def tie(tie: str, model: str, *sources: str) -> dict[str, Any]:
    return {"tie": tie, "model": model, "sources": list(sources)}


def aside(why: str, instead: str | int | None = None) -> dict[str, Any]:
    by = {} if instead is None else {"replaced-by": instead}
    return {"set-aside": {"why": why, **by}}


#: A first list: a type, and one single thing that is one of it, named by the type's name.
FIRST = [
    new("Faema E61", "faema-e61", "type", compared=True),
    new(
        "The E61 in the museum",
        "museum-e61",
        "single",
        tie("is-one-of", "Faema E61", "bar-history"),
    ),
]
FIRST_TYPE = f"{PRODUCT}--mo-001-faema-e61"
FIRST_SINGLE = f"{PRODUCT}--mo-002-museum-e61"


def drafted(here: World, *drafts: dict[str, Any], product: str = PRODUCT) -> pd.Run:
    return here.run("models_draft", product, given=json.dumps({"models": list(drafts)}))


def shown(here: World, *drafts: dict[str, Any]) -> str:
    """What is shown of a draft that must be."""
    done = drafted(here, *drafts)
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


def lines(out: str) -> list[str]:
    return [line.strip() for line in out.splitlines()]


def after(out: str, head: str, count: int = 1) -> list[str]:
    """The `count` lines of `out` after the first that opens with `head`."""
    told = lines(out)
    at = next((index for index, line in enumerate(told) if line.startswith(head)), None)
    assert at is not None, out
    return told[at + 1 : at + 1 + count]


def model_of(here: World, model_id: str) -> dict[str, Any]:
    return next(each for each in here.read(LIST_FILE)["models"] if each["id"] == model_id)


# --- a first list, shown and written -------------------------------------------------------------


def test_a_draft_shows_each_model_and_each_tie_with_its_passage_and_writes_nothing(
    bare: World,
) -> None:
    stood = location(bare)
    out = shown(bare, *FIRST)
    assert location(bare) == stood
    assert after(out, f"{FIRST_TYPE}  Faema E61", 2) == ["what it is: a type", "compared: yes"]
    assert after(out, f"{FIRST_SINGLE}  The E61 in the museum", 4) == [
        "what it is: one single thing",
        "compared: no",
        f"1. is one of Faema E61 ({FIRST_TYPE})",
        'bar-history: "The till called each order, and the barista called it back." '
        "(Bar history https://cafe.example/bar-history, read on 2026-12-10)",
    ]
    assert "compared then: Faema E61" in lines(out)
    assert "nobody checked it against its page" in out
    assert "each tie follows from its passage" in out


def test_the_yes_writes_what_was_shown_with_who_and_when_and_breaks_nothing(bare: World) -> None:
    shown(bare, *FIRST)
    assert f"Wrote the models of `{PRODUCT}`: `{LIST_FILE}`." in ok(
        bare, "models_write", PRODUCT, DECIDED
    )
    [faema, museum] = bare.read(LIST_FILE)["models"]
    assert (faema["id"], faema["compared"]) == (FIRST_TYPE, True)
    assert (museum["id"], museum["compared"]) == (FIRST_SINGLE, False)
    [kept] = museum["ties"]
    assert (kept["number"], kept["model"], kept["sources"]) == (1, FIRST_TYPE, ["bar-history"])
    for each in (faema, museum, kept):
        [state] = each["states"]
        assert (state["state"], state["by"]) == ("active", pd.PERSON)
        assert state["at"].startswith("2026-12-11T09:")
    assert bare.read(NUMBERING)["highest"][f"{PRODUCT}--mo"] == 2
    assert errors(bare) == []
    assert not (bare.root / DRAFT_FILE).exists()


def test_without_the_persons_word_the_draft_is_shown_again_and_nothing_written(
    bare: World,
) -> None:
    whole = shown(bare, *FIRST).split("\n\n")[0]
    stood = location(bare)
    done = bare.run("models_write", PRODUCT)
    assert done.code == 3
    assert done.out.startswith(whole)
    refused = bare.run("models_write", PRODUCT, terminal=True, answers=[False])
    assert refused.code == 1
    assert refused.asked[0].startswith(whole)
    assert location(bare) == stood


def test_a_list_with_a_tie_from_a_waiting_report_says_that_it_waits(bare: World) -> None:
    shown(bare, *FIRST)
    out = ok(bare, "models_write", PRODUCT, DECIDED)
    assert f"Not to commit yet: {WAITS}, nor `{LIST_FILE}`, which names what it found." in out
    out = ok(bare, "models_compare", FIRST_SINGLE, DECIDED)
    assert f"{WAITS}, nor `{LIST_FILE}`" in out


def test_a_list_waits_for_nothing_once_the_person_looked_or_where_it_names_no_source(
    bare: World,
) -> None:
    shown(bare, FIRST[0])
    assert WAITS not in ok(bare, "models_write", PRODUCT, DECIDED)
    ok(bare, "record_visibility", "private", DECIDED)
    ok(bare, "research_take_in_pictures", REPORT, DECIDED)
    shown(bare, FIRST[1])
    assert WAITS not in ok(bare, "models_write", PRODUCT, DECIDED)
    assert len(pd.kept(bare, LIST_FILE)["models"]) == 2


# --- a change ------------------------------------------------------------------------------------


def test_a_change_shows_what_stood_before_and_nothing_that_stays(here: World) -> None:
    out = shown(
        here,
        {"id": LEVERS, "name": "Machines with a lever", "compared": True},
        {"id": SWITCH, "kind": "single"} | {"ties": [{"number": 1} | aside("It was no device")]},
        new(
            "La Pavoni",
            "la-pavoni",
            "type",
            tie("is-one-of", "Machines with a lever", "gaggia-page"),
        ),
    )
    assert after(out, f"{LEVERS}  Machines with a lever, where it read Lever machines") == [
        "compared: yes, where it was no"
    ]
    assert after(out, f"{SWITCH}  Pump switch", 2)[0] == (
        "what it is: one single thing, where it was a device built into others"
    )
    assert after(out, f"{PRODUCT}--mo-008-la-pavoni  La Pavoni, new", 3)[2] == (
        f"1. is one of Machines with a lever ({LEVERS})"
    )
    assert (
        "compared then: Machines with a lever; Gaggia Classica; Faema E61; The E61 in the museum"
    ) in lines(out)
    assert UNKNOWN not in out


def test_a_change_keeps_what_the_yes_wrote_anew_and_leaves_the_rest(here: World) -> None:
    stood = here.read(LIST_FILE)["models"]
    shown(here, {"id": FAEMA, "name": "Faema E 61", "kind": "type", "compared": False})
    done = here.run("models_write", PRODUCT, DECIDED, who=pd.OTHER)
    assert done.code == 0, done.err
    now = here.read(LIST_FILE)["models"]
    history = model_of(here, FAEMA).get("history", [])
    assert [(each["changed"], each["by"]) for each in history] == [(["name", "compared"], pd.OTHER)]
    assert [each for each in now if each["id"] != FAEMA] == [
        each for each in stood if each["id"] != FAEMA
    ]
    assert errors(here) == []


def test_a_change_that_changes_nothing_keeps_no_draft(here: World) -> None:
    shown(here, {"id": FAEMA, "compared": False})
    assert "say that already" in shown(here, {"id": FAEMA, "compared": True})
    assert not (here.root / DRAFT_FILE).exists()


# --- set aside -----------------------------------------------------------------------------------


def test_a_model_set_aside_is_shown_with_why_what_replaces_it_and_all_that_names_it(
    here: World,
) -> None:
    out = shown(here, {"id": GAGGIA} | aside("They are one", "Faema E61"))
    head = f"{GAGGIA}  Gaggia Classica, set aside, replaced by Faema E61 ({FAEMA}), because They"
    assert after(out, head, 7) == [
        "what names it is then read as of Faema E61",
        "its own ties become that one's: is one of Lever machines",
        "still named by:",
        f"{PLACE}  The barista's side: 1 statement, 1 mark, 1 other name",
        f"{PRODUCT}--fp-002-the-till  The till: 5 marks",
        f"{REPORT}: 1 picture, pic-001",
        "compared then: Faema E61; The E61 in the museum",
    ]
    ok(here, "models_write", PRODUCT, DECIDED)
    state = model_of(here, GAGGIA)["states"][-1]
    assert (state["state"], state["why"], state["replaced-by"], state["by"]) == (
        *("set-aside", "They are one", FAEMA),
        pd.PERSON,
    )
    assert errors(here) == []
    assert "is set aside, so nothing more" in drafted(here, {"id": GAGGIA, "name": "x"}).err


def test_a_model_set_aside_for_nothing_names_the_ties_and_models_that_still_name_it(
    here: World,
) -> None:
    out = shown(here, {"id": FAEMA} | aside("No source holds"))
    assert after(out, f"{FAEMA}  Faema E61, set aside, with nothing in its place") == [
        "what names it then stands with what is of models not compared"
    ]
    told = lines(out)
    assert f"the tie 1 of {MUSEUM}  The E61 in the museum: is one of it" in told
    assert f"the tie 1 of {SWITCH}  Pump switch: was built into it" in told
    assert f"{SHORT}  E61, set aside for it" in told


def test_a_tie_is_set_aside_for_a_better_one_in_one_yes(here: World) -> None:
    out = shown(
        here,
        {
            "id": MUSEUM,
            "ties": [
                tie("is-one-of", FAEMA, "e61-manual"),
                {"number": 1} | aside("The manual says it", 2),
            ],
        },
    )
    [passage, crossing, added] = after(
        out, f"1. is one of Faema E61 ({FAEMA}), set aside, replaced by the tie 2, because The", 3
    )
    assert passage.startswith("museum-page: ")
    assert crossing == "nothing is shown across it any more"
    assert added == f"2. is one of Faema E61 ({FAEMA}), new"
    ok(here, "models_write", PRODUCT, DECIDED)
    [earlier, now] = model_of(here, MUSEUM)["ties"]
    assert earlier["states"][-1]["replaced-by"] == now["number"] == 2
    assert errors(here) == []
    assert f"1. is one of Faema E61 ({FAEMA}), set aside, replaced by the tie 2" in ok(
        here, "show", MUSEUM
    )


# --- the yes is held to what was shown -----------------------------------------------------------


def _another_passage(here: World) -> None:
    held = here.read(EVIDENCE)
    next(each for each in held["records"] if each["id"] == "e61-manual")["excerpt"] = "Else."
    write(here.root, EVIDENCE, held)


def _another_name_for_it(here: World) -> None:
    (here.root / TILL_FILE).unlink()


@pytest.mark.parametrize("change", [_another_passage, _another_name_for_it])
def test_what_would_no_longer_be_what_was_shown_is_not_written(here: World, change: Any) -> None:
    shown(
        here,
        {"id": SWITCH, "ties": [tie("was-built-into", MUSEUM, "e61-manual")]},
        {"id": GAGGIA} | aside("Wrong"),
    )
    change(here)
    stood = location(here)
    done = here.run("models_write", PRODUCT, DECIDED)
    assert done.code == 1
    assert "something else than was shown" in done.err
    assert location(here) == stood


@pytest.mark.parametrize(
    ("product", "why"), [(PRODUCT, "models draft"), ("../../etc/passwd", "holds no product")]
)
def test_models_no_draft_waits_for_are_not_written(bare: World, product: str, why: str) -> None:
    done = bare.run("models_write", product, DECIDED)
    assert done.code == 1
    assert why in done.err


# --- refused -------------------------------------------------------------------------------------

_LOST = f"{PRODUCT}--mo-009-lost"
_PAVONI = ("La Pavoni", "la-pavoni", "type")


@pytest.mark.parametrize(
    ("draft", "why"),
    [
        (new(*_PAVONI, {"tie": "is-one-of", "model": FAEMA}), "names no source"),
        (new(*_PAVONI, tie("is-one-of", LEVERS)), "names no source"),
        (new(*_PAVONI, tie("is-one-of", LEVERS, "lost-page")), "holds no such record"),
        (new(*_PAVONI, tie("is-one-of", _LOST, "gaggia-page")), "which the product's list lacks"),
        (new(*_PAVONI, tie("is-one-of", "Lost", "gaggia-page")), "which the product's list lacks"),
        (new(*_PAVONI, tie("is-one-of", "E61", "e61-manual")), "which is set aside: name"),
        (
            new(*_PAVONI, tie("is-one-of", FAEMA.replace(PRODUCT, "teahouse", 1), "e61-manual")),
            "a model of the product `teahouse`",
        ),
        (new(*_PAVONI, tie("looks-like", FAEMA, "e61-manual")), "`was-built-into`, was built into"),
        (new(*_PAVONI, tie("was-built-into", FAEMA, "e61-manual")), "only a `device` is"),
        (new(*_PAVONI, tie("is-one-of", MUSEUM, "museum-page")), "which is one single thing"),
        (new(*_PAVONI, tie("is-one-of", "La Pavoni", "e61-manual")), "would join it to itself"),
        (new("La Pavoni", "La Pavoni", "type"), "is no slug"),
        (new("La Pavoni", "la-pavoni", "machine"), "`group`, a group of types"),
        (new(*_PAVONI, compared="yes"), "`true` or `false`"),
        ({"name": "La Pavoni", "slug": "la-pavoni"}, "has no `kind`"),
        (new("faema e61", "faema", "type"), "would both be called"),
        (new(*_PAVONI, looks="chrome"), "holds `looks`"),
        ({"id": "Faema E61", "kind": "type"}, "is no model's id"),
        ({"id": _LOST, "kind": "type"}, "holds no model"),
        ({"id": FAEMA}, "says nothing"),
        ({"id": FAEMA, "slug": "e61"}, "a slug never changes"),
        ({"id": FAEMA, "kind": "type"} | aside("Wrong"), "nothing more is written"),
        ({"id": FAEMA, "set-aside": {}}, "gives no words as `why`"),
        ({"id": FAEMA} | aside("Double", FAEMA), "which is set aside"),
        ({"id": FAEMA} | aside("Double", 2), "is no model"),
        ({"id": GAGGIA, "ties": [{"number": 1, "sources": ["e61-manual"]}]}, "never changed"),
        ({"id": GAGGIA, "ties": [{"number": 4} | aside("Wrong")]}, "holds no tie 4"),
        ({"id": GAGGIA, "ties": [{"number": 1} | aside("Wrong", 3)]}, "none of that number"),
        ({"id": GAGGIA, "ties": [tie("is-one-of", LEVERS, "lever-manual")]}, "say the same"),
        ({"id": FAEMA, "kind": "single"}, "which is one single thing"),
        ({"id": LEVERS, "ties": [tie("is-one-of", FAEMA, "e61-manual")]}, "a group of types, is"),
    ],
)
def test_a_draft_is_refused_with_nothing_written_or_kept(
    here: World, draft: dict[str, Any], why: str
) -> None:
    stood = location(here)
    done = drafted(here, draft)
    assert done.code == 1, done.out
    assert why in done.err, done.err
    assert location(here) == stood
    assert not (here.root / DRAFT_FILE).exists()


@pytest.mark.parametrize(
    ("given", "why"),
    [
        ("", "nothing is on standard input"),
        ("words alone", "is no mapping"),
        ("ties: []", "holds `ties`"),
        ("{}", "holds no `models`"),
        ("models: []", "no list of one or more"),
    ],
)
def test_what_is_no_draft_of_models_is_refused(bare: World, given: str, why: str) -> None:
    done = bare.run("models_draft", PRODUCT, given=given)
    assert done.code == 1
    assert why in done.err, done.err


def test_models_that_would_each_be_one_of_the_other_are_refused(here: World) -> None:
    stood = location(here)
    pavoni = new(*_PAVONI, tie("is-one-of", FAEMA, "e61-manual"))
    back = {"id": FAEMA, "ties": [tie("is-one-of", "La Pavoni", "e61-manual")]}
    assert f"which is itself one of `{FAEMA}`" in drafted(here, pavoni, back).err
    later = new("Faema E61 Legend", "legend", "type", tie("is-one-of", "La Pavoni", "e61-manual"))
    round_three = {"id": FAEMA, "ties": [tie("is-one-of", "Faema E61 Legend", "e61-manual")]}
    done = drafted(here, pavoni, later, round_three)
    assert f"which is itself one of `{FAEMA}`" in done.err, "the third of three closes the ring"
    assert location(here) == stood
    assert drafted(here, pavoni, later).code == 0, "one of one of it is no ring"


def test_two_models_found_to_be_one_are_joined_where_a_part_marks_one_and_speaks_of_the_other(
    here: World,
) -> None:
    double = {"id": GAGGIA} | aside("They are one", FAEMA)
    assert "The till: 5 marks" in shown(here, double)
    ok(here, "models_write", PRODUCT, DECIDED)
    assert errors(here) == []


def test_a_merge_that_would_join_a_model_to_itself_is_refused_until_the_tie_goes_too(
    here: World,
) -> None:
    double = {"id": FAEMA} | aside("They are one", MUSEUM)
    assert "set the tie aside too" in drafted(here, double).err
    ended = {"id": MUSEUM, "ties": [{"number": 1} | aside("They are one")]}
    shown(here, double, ended)
    ok(here, "models_write", PRODUCT, DECIDED)
    assert errors(here) == []


# --- which are compared --------------------------------------------------------------------------


def test_the_person_chooses_which_models_are_compared(here: World) -> None:
    words = ("models_compare", LEVERS, GAGGIA, "--leave-out", MUSEUM)
    stood = location(here)
    asked = here.run(*words)
    assert asked.code == 3
    assert asked.out.startswith(
        f"Compare Lever machines (`{LEVERS}`) and no longer compare The E61 in the museum "
        f"(`{MUSEUM}`)? Compared then: Lever machines; Gaggia Classica; Faema E61."
    )
    assert location(here) == stood
    ok(here, *words, DECIDED)
    for model_id, compared in ((LEVERS, True), (MUSEUM, False)):
        kept = model_of(here, model_id)
        assert kept["compared"] is compared
        assert (kept["history"][-1]["changed"], kept["history"][-1]["by"]) == (
            ["compared"],
            pd.PERSON,
        )
    assert "history" not in model_of(here, GAGGIA)
    assert errors(here) == []
    known = lines(ok(here, "show", PRESSING))
    assert any(line.startswith("Lever machines: ") for line in known)
    assert "nothing changed" in ok(here, *words)


@pytest.mark.parametrize(
    ("words", "why"),
    [
        ((), "give the models to compare"),
        ((GAGGIA, "--leave-out", GAGGIA), "both to compare and to leave out"),
        ((SHORT,), "which is set aside"),
        ((_LOST,), "lacks"),
        (("Faema E61",), "is no model's id"),
        ((GAGGIA, GAGGIA.replace(PRODUCT, "teahouse", 1)), "several products"),
        ((GAGGIA.replace(PRODUCT, "teahouse", 1),), "holds no list of field models"),
    ],
)
def test_a_choice_that_cannot_be_is_refused(here: World, words: tuple[str, ...], why: str) -> None:
    started(here, "teahouse")
    stood = location(here)
    done = here.run("models_compare", *words, DECIDED)
    assert done.code == 1
    assert why in done.err, done.err
    assert location(here) == stood


# --- which models a picture shows ----------------------------------------------------------------


def pictures(here: World) -> dict[str, dict[str, Any]]:
    """Each picture of the report's record, by its code."""
    return {each["id"].rpartition("--")[2]: each for each in here.read(PICTURES_FILE)["pictures"]}


#: One answer for the three pictures: of one more model, and in place of an earlier word.
ANSWER = (
    *("research_state_models", REPORT, "--not-said", "pic-001"),
    *("--shows", "pic-002", FAEMA, "caption", "--shows", "pic-003", FAEMA, "plate"),
    *("--shows", "pic-003", SWITCH, "person"),
)


def test_several_pictures_are_shown_with_their_caption_and_page_beside_what_is_proposed(
    here: World,
) -> None:
    stood = location(here)
    done = here.run(*ANSWER)
    assert done.code == 3
    assert location(here) == stood
    [caption, address, read_on, proposed, before] = after(done.out, "pic-001", 5)
    assert caption == "its page says with it: The lever, from side 1"
    assert address == f"its page: Old machines {STORY}"
    assert read_on == "an agent read on it: SHUT THE STEAM FIRST"
    assert proposed == "proposed: model not said"
    assert before.startswith("before: Gaggia Classica, by its caption; Faema E61, by a maker's")
    assert after(done.out, "pic-003", 4)[3] == (
        "proposed: Faema E61, by a maker's plate the agent read on it; Pump switch, by the "
        "person's own knowledge"
    )
    assert "takes no picture into the project" in done.out


def test_the_persons_word_keeps_what_each_picture_shows_with_where_it_came_from(
    here: World,
) -> None:
    stood = pictures(here)
    done = here.run(*ANSWER, DECIDED, who=pd.OTHER)
    assert done.code == 0, done.err
    now = pictures(here)
    word = {"by": pd.OTHER, "on": "2026-12-11"}
    assert _plain(now["pic-001"]["models"]) == {"shows": "not-said", **word}
    assert _plain(now["pic-003"]["models"]) == {
        "shows": [{"model": FAEMA, "from": "plate"}, {"model": SWITCH, "from": "person"}],
        **word,
    }
    for code, picture in now.items():
        assert {**picture, "models": None} == {**stood[code], "models": None}
    assert errors(here) == []
    assert "nobody was asked which model, of the pictures" not in ok(here, "status")


def _plain(kept: dict[str, Any]) -> dict[str, Any]:
    return {**kept, "on": str(kept["on"])}


def test_not_said_given_twice_records_each_picture(here: World) -> None:
    ok(
        here,
        "research_state_models",
        REPORT,
        "--not-said",
        "pic-001",
        "--not-said",
        "pic-003",
        DECIDED,
    )
    now = pictures(here)
    assert [now[code]["models"]["shows"] for code in ("pic-001", "pic-003")] == ["not-said"] * 2


def test_a_picture_answered_alike_keeps_whose_word_it_was(here: World) -> None:
    same = ("research_state_models", REPORT, "--not-said", "pic-002")
    stood = location(here)
    assert "Nothing changed. It is said already of `pic-002`." in ok(here, *same)
    assert location(here) == stood
    ok(here, *same, "pic-003", DECIDED)
    assert str(pictures(here)["pic-002"]["models"]["on"]) == "2026-12-12"


def test_a_second_look_leaves_what_a_picture_shows_as_the_person_said_it(here: World) -> None:
    ok(here, *ANSWER, DECIDED)
    said = {code: each.get("models") for code, each in pictures(here).items()}
    assert said["pic-003"] is not None
    for place in (TILL_FILE, TILL_FILE.replace("002-the-till", "001-baristas-side")):
        (here.root / place).unlink()
    ok(here, "research_look_again", BAR, PUMP_PICTURE, DECIDED)
    ok(here, "research_take_in_descriptions", REPORT, DECIDED)
    now = pictures(here)
    assert "second-look" in now["pic-001"]
    assert {code: each["models"] for code, each in now.items()} == said


def test_the_yes_to_the_pictures_may_come_after_and_keeps_what_they_show(here: World) -> None:
    waits = f"Not to commit yet: {WAITS}, what you said here among it."
    assert waits in ok(here, *ANSWER, DECIDED)
    said = {code: each["models"] for code, each in pictures(here).items()}
    ok(here, "record_visibility", "private", DECIDED)
    ok(here, "research_take_in_pictures", REPORT, DECIDED)
    now = pictures(here)
    assert {code: each["models"] for code, each in now.items()} == said
    assert all(each["in-project"] for each in now.values())
    again = ("research_state_models", REPORT, "--shows", "pic-001", GAGGIA, "page")
    assert "Not to commit yet" not in ok(here, *again, DECIDED)
    assert pictures(here)["pic-001"]["in-project"] is True


@pytest.mark.parametrize(
    ("words", "why"),
    [
        ((), "give the pictures"),
        (("--shows", "pic-001", FAEMA, "recognised"), "is a guess, and no ground"),
        (("--shows", "pic-001", FAEMA, "guess"), "none of where it may come from"),
        (("--shows", "pic-002", FAEMA, "caption"), "has no caption"),
        (("--shows", "pic-002", FAEMA, "plate"), "shows no plate the viewer read"),
        (("--shows", "pic-003", FAEMA, "page"), "was removed"),
        (("--shows", "pic-009", FAEMA, "page"), "keeps no picture `pic-009`"),
        (("--not-said", "pic-001", "--shows", "pic-001", FAEMA, "page"), "is given a model, and"),
        (("--shows", "pic-001", SHORT, "page"), f"set aside: name `{FAEMA}`"),
        (("--shows", "pic-001", _LOST, "page"), "lacks"),
        (("--shows", "pic-001", "Faema E61", "page"), "is no model's id"),
        (
            ("--shows", "pic-001", FAEMA, "page", "--shows", "pic-001", FAEMA, "plate"),
            "twice: once",
        ),
    ],
)
def test_a_picture_is_said_to_show_nothing_it_may_not(
    here: World, words: tuple[str, ...], why: str
) -> None:
    record = here.read(PICTURES_FILE)
    [_, boiler, pump] = record["pictures"]
    boiler["caption"] = pd.LIB["field_pictures"].NO_WORDS
    boiler["description"]["lettering"] = None
    boiler["description"]["things"][0]["known"] = "recognised"
    pump["removed"] = {"by": pd.PERSON, "on": "2026-12-13"}
    write(here.root, PICTURES_FILE, record)
    stood = location(here)
    done = here.run("research_state_models", REPORT, *words, DECIDED)
    assert done.code == 1
    assert why in done.err, done.err
    assert location(here) == stood


def test_a_thing_read_on_a_picture_is_a_plate_the_viewer_read(here: World) -> None:
    record = here.read(PICTURES_FILE)
    seen = record["pictures"][1]["description"]
    seen["lettering"] = None
    seen["things"][0] |= {"name": "FAEMA plate", "known": "read"}
    write(here.root, PICTURES_FILE, record)
    done = here.run("research_state_models", REPORT, "--shows", "pic-002", FAEMA, "plate")
    assert done.code == 3
    assert "an agent read on it: FAEMA plate" in lines(done.out)


def test_where_the_product_has_no_model_no_picture_shows_one(bare: World) -> None:
    done = bare.run("research_state_models", REPORT, "--not-said", "pic-001", DECIDED)
    assert done.code == 1
    assert "has no model in use" in done.err


def test_a_picture_that_names_a_model_of_a_list_that_waits_waits_with_it(here: World) -> None:
    kept = models()
    kept["models"][1]["ties"][0]["sources"] = ["lever-manual"]
    write(here.root, LIST_FILE, kept)
    other = REPORT.replace("--01-lever-machines", "--02-pump-machines")
    for end in (".yaml", ".md", ".pictures.yaml"):
        beside = PICTURES_FILE.replace(".pictures.yaml", end)
        text = (here.root / beside).read_text(encoding="utf-8").replace(REPORT, other)
        (here.root / beside.replace(REPORT, other)).write_text(text, encoding="utf-8")
    record = PICTURES_FILE.replace(REPORT, other)
    looked_through = {"by": pd.PERSON, "on": "2026-12-12", "pictures": []}
    write(here.root, record, {**here.read(record), "given": [looked_through]})
    waits = f"Not to commit yet: {WAITS}, nor `{LIST_FILE}`, which names what it found, nor "
    say = ("research_state_models", other)
    assert f"{waits}`{record}`" in ok(here, *say, "--shows", "pic-003", FAEMA, "page", DECIDED)
    assert f"{waits}`{record}`" in ok(here, *say, "--not-said", "pic-003", DECIDED)
    every = ("--not-said", *pictures(here))
    assert "Not to commit yet" not in ok(here, *say, *every, DECIDED)


def test_a_picture_that_names_a_model_not_committed_says_that_its_record_waits(
    here: World,
) -> None:
    repo = GitRepo.init(here.root)
    waits = (
        f"To commit together, in one commit: `{PICTURES_FILE}`, `{LIST_FILE}`, since "
        f"`{PICTURES_FILE}` names what no commit holds yet: Faema E61; Pump switch."
    )
    assert waits in lines(ok(here, *ANSWER, DECIDED))
    not_said = ("research_state_models", REPORT, "--not-said", "pic-003")
    still = waits.replace("; Pump switch", "")
    assert still in lines(ok(here, *not_said, DECIDED))
    assert still in lines(ok(here, *not_said))
    repo.git("add", LIST_FILE)
    repo.git("commit", "-q", "-m", "the models")
    assert "no commit holds yet" not in ok(here, *ANSWER, DECIDED)


def test_a_list_written_by_the_commands_is_laid_out_in_the_order_it_reads(bare: World) -> None:
    shown(bare, *FIRST)
    ok(bare, "models_write", PRODUCT, DECIDED)
    museum = pd.kept(bare, LIST_FILE)["models"][1]
    assert list(museum) == ["id", "name", "kind", "compared", "ties", "states"]
    assert list(museum["ties"][0]) == ["number", "tie", "model", "sources", "states"]
