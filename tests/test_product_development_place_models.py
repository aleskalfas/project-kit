"""product-development's drafts of a field place in a product with models (DEC-014 points 2, 3 and
5): which models each statement and mark is of, that a source names none, or that nobody was asked,
shown beside each passage and written as shown; a control with its pieces, here and at another
place, how they worked together and its other names; what a control and its piece say alike, pointed
out; what is refused; a yes held to the names of models and pieces and to nothing else said of them;
what still names a thing set aside; what waits with a file not committed yet; and, in a product with
no model, nothing of all this."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.adopter_repo import GitRepo
from tests.in_process import route_pkit
from tests.product_development_field_place import (
    EVIDENCE,
    LEVER,
    PLACE,
    PLACE_FILE,
    lay,
    with_a_place,
    with_a_report,
)
from tests.product_development_models import (
    FAEMA,
    GAGGIA,
    LIST_FILE,
    MOVED,
    MUSEUM,
    PASSAGES,
    PRESSING,
    PUMP,
    SHORT,
    SHOWED,
    TILL,
    TILL_FILE,
    UNKNOWN,
    marked,
    models,
    said_of,
    side,
    till,
    with_models,
)
from tests.product_development_viewer import PRODUCT, Viewer
from tests.product_development_world import DECIDED, World, ok, read, write
from tests.test_product_development_place_commands import (
    DRAFT_FILE,
    after,
    changed,
    drafted,
    errors,
    location,
    said,
    whole,
)

BAR = f"{PRODUCT}--fp-003-bar"
BAR_FILE = PLACE_FILE.replace(PLACE, BAR)
CONTROL, PIECE = f"{BAR}--ut-001", f"{BAR}--ut-002"


@pytest.fixture
def bare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    return World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))


@pytest.fixture
def here(bare: World) -> World:
    """The café with its models, the barista's side with its control, and the till with a pump."""
    with_models(bare)
    return bare


LEVER_PULLED = said_of("A long lever was pulled down.", "gaggia-page", GAGGIA)
SWITCH_TURNED = said_of("A switch was turned.", "e61-manual", FAEMA)


def control(**more: Any) -> dict[str, Any]:
    """A draft of a new place whose control is made of a piece written after it and of the pump."""
    pressing = {
        "name": "Pressing",
        "purpose": [said_of("It pressed the water through the coffee.", "lever-manual")],
        "pieces": ["What was moved", PUMP],
        "worked-together": ["Something was moved.", "The water was pressed."],
        "other-names": [
            {"name": "Group", "sources": ["lever-manual"]},
            {"name": "The lever group", "models": [GAGGIA], "sources": ["gaggia-page"]},
        ],
        **more,
    }
    moved = {
        "name": "What was moved",
        "how-worked": [LEVER_PULLED, SWITCH_TURNED],
        "went-wrong": [
            said_of("Its seal leaked.", "museum-page", MUSEUM),
            marked("not-found", GAGGIA, FAEMA),
        ],
        "showed-effect": "not-found",
        "acted-on": [{"words": "It acted on the pump.", "sources": ["switch-leaflet"]}],
    }
    steps = [
        {"statements": [SWITCH_TURNED], "used-things": [PUMP, "Pressing"]},
        marked("not-found", GAGGIA),
    ]
    return {
        "name": "The bar",
        "account": {"steps": steps},
        "used-things": [pressing, {"name": "Tray"}, moved],
    }


def draft_bar(here: World, draft: dict[str, Any]) -> pd.Run:
    return drafted(here, draft, PRODUCT, "--slug", "bar")


def shown(here: World, draft: dict[str, Any]) -> str:
    done = draft_bar(here, draft)
    assert done.code == 0, done.err
    return done.out


# --- shown, and written as shown -----------------------------------------------------------------


def test_a_draft_shows_each_statement_and_mark_with_its_models_beside_the_passage(
    here: World,
) -> None:
    out = shown(here, control())
    [pulled, passage, turned] = after(out, "how it was worked or ran:", 3)
    assert pulled == "- A long lever was pulled down.  (of: Gaggia Classica)"
    assert passage.startswith('gaggia-page: "The Classica is a lever machine')
    assert turned == "- A switch was turned.  (of: Faema E61)"
    lines = said(out)
    assert "- It pressed the water through the coffee.  (model not said)" in lines
    assert "- not found  (of: Gaggia Classica; Faema E61)" in lines
    assert "- It acted on the pump.  (which model: not asked yet)" in lines
    assert "what showed the effect: not found  (which model: not asked yet)" in lines
    [ran, _, none] = after(out, f"step 1, with {PUMP} The pump, {CONTROL} Pressing:", 3)
    assert (ran, none) == (
        "- A switch was turned.  (of: Faema E61)",
        "- not found  (of: Gaggia Classica)",
    )


def test_a_draft_shows_a_control_then_its_pieces_in_the_order_they_worked(here: World) -> None:
    out = shown(here, control())
    assert after(out, "what it was made of, in the order they worked:", 2) == [
        f"{PIECE.replace('002', '003')} What was moved",
        f"{PUMP} The pump",
    ]
    assert after(
        out, "how its pieces worked together, in the guide's words, with no source of its own:", 2
    ) == ["1. Something was moved.", "2. The water was pressed."]
    names = after(out, "other names for it:", 3)
    assert names[0] == "- Group  (the trade's word)"
    assert names[2] == "- The lever group  (of: Gaggia Classica)"
    heads = [line for line in said(out) if line.startswith(f"{BAR}--ut-")]
    assert heads == [
        f"{CONTROL}  Pressing",
        f"{PIECE.replace('002', '003')} What was moved",
        f"{PIECE.replace('002', '003')}  What was moved  (a piece of: Pressing)",
        f"{PIECE}  Tray",
    ]
    told = out[out.index(f"{CONTROL}  Pressing") : out.index("(a piece of: Pressing)")]
    assert "how it was worked or ran" not in told, "that is said at its pieces"
    assert "what went wrong: not written yet" in told


def test_the_yes_writes_models_marks_pieces_and_names_as_they_were_shown(here: World) -> None:
    shown(here, control())
    ok(here, "place_write", "--unreviewed", BAR, DECIDED)
    written = read(here.root, BAR_FILE)
    [step, mark] = written["account"]["steps"]
    assert step == {"statements": [SWITCH_TURNED], "used-things": [PUMP, CONTROL]}
    assert mark == marked("not-found", GAGGIA)
    [pressing, _, moved] = written["used-things"]
    drafted_control = control()["used-things"][0]
    assert pressing["pieces"] == [f"{BAR}--ut-003", PUMP]
    for key in ("purpose", "worked-together", "other-names"):
        assert pressing[key] == drafted_control[key]
    assert moved["how-worked"] == [LEVER_PULLED, SWITCH_TURNED]
    assert moved["went-wrong"][1] == marked("not-found", GAGGIA, FAEMA)
    assert "history" not in pressing
    assert errors(here) == []
    assert "Gaggia Classica: 1 of 2" in said(ok(here, "show", CONTROL))


def test_where_nobody_judged_it_the_person_is_told_to_look_at_the_models(here: World) -> None:
    shown(here, control())
    out = here.run("place_write", "--unreviewed", BAR).out
    assert "keeps the rest unchecked where it was not reviewed" in out
    assert "Look at each passage beside its models" in out
    assert "where the source names none, the statement is to read *model not said*" in out


def test_a_model_replaced_is_told_as_what_takes_its_place_and_one_gone_is_pointed_out(
    here: World,
) -> None:
    how = [
        said_of("A switch was turned.", "e61-manual", SHORT),
        said_of("It was worked with one hand.", "bar-history", UNKNOWN),
    ]
    out = shown(here, {"name": "The bar", "used-things": [{"name": "Switch", "how-worked": how}]})
    assert "- A switch was turned.  (of: Faema E61)" in said(out)
    assert (
        "set aside with nothing in its place, so compared with nothing: The machine of the old bar"
        in said(out)
    )


def test_the_draft_the_help_gives_is_one_the_command_takes(here: World) -> None:
    given = pd.SCRIPT["place_draft"].parser().epilog
    _, found, rest = given.partition("used-things:\n  - name: Pressing the water")
    assert found, "the help shows a control with its pieces"
    shown_there, _, _ = rest.partition("\n\n")
    handed = f"name: The bar\n{found}{shown_there}\n"
    done = here.run("place_draft", PRODUCT, "--slug", "bar", given=handed)
    assert done.code == 0, done.err
    assert "- not found  (of: Faema E61)" in said(done.out)


def test_the_drafts_the_skill_gives_for_models_are_taken_whole_one_after_the_other(
    bare: World,
) -> None:
    """The guide copies their form from there: first the models, and then a control at a place
    written before there were any, which names those the first draft gave."""
    with_a_place(bare)
    evidence = read(bare.root, EVIDENCE)
    evidence["records"] += [
        {
            "id": slug,
            "source_url": f"https://cafe.example/{slug}",
            "fetched_at": "2026-12-11",
            "excerpt": f"{passage}\n",
        }
        for slug, passage in PASSAGES.items()
    ]
    write(bare.root, EVIDENCE, evidence)
    steps = pd.CAPABILITY / "skills/product-development/field-models.md"
    of_models, of_control = re.findall(
        r"<<'DRAFT'\n(.*?\n)DRAFT", steps.read_text(encoding="utf-8"), re.S
    )
    first = bare.run("models_draft", PRODUCT, given=of_models)
    assert first.code == 0, first.err
    ok(bare, "models_write", PRODUCT, DECIDED)
    then = bare.run("place_draft", PLACE, given=of_control)
    assert then.code == 0, then.err
    assert "perhaps said twice" not in then.out
    ok(bare, "place_write", "--unreviewed", PLACE, DECIDED)
    assert errors(bare) == []


# --- a change ------------------------------------------------------------------------------------


def test_a_change_of_pieces_and_names_shows_what_stood_and_nothing_that_stays(here: World) -> None:
    out = changed(
        here,
        used_things=[
            {
                "number": 5,
                "pieces": ["What the barista moved", PUMP],
                "other-names": [],
                "worked-together": ["A lever was moved."],
            }
        ],
    )
    pieces = after(out, "what it was made of, in the order they worked:", 6)
    assert pieces == [
        f"{MOVED} What the barista moved",
        f"{PUMP} The pump",
        "before:",
        f"{MOVED} What the barista moved",
        f"{PUMP} The pump",
        f"{SHOWED} What showed the pressure",
    ]
    assert after(out, "other names for it: none", 2) == [
        "before:",
        "- Group  (the trade's word)",
    ]
    assert "what it was for:" not in said(out)
    ok(here, "place_write", "--unreviewed", PLACE, DECIDED)
    pressing = read(here.root, PLACE_FILE)["used-things"][4]
    assert pressing["pieces"] == [MOVED, PUMP]
    assert "other-names" not in pressing
    assert pressing["history"][-1]["changed"] == ["other-names", "pieces", "worked-together"]
    assert errors(here) == []


def test_pieces_are_taken_away_only_with_their_explanation(here: World) -> None:
    refused = drafted(here, {"used-things": [{"number": 5, "pieces": []}]}, PLACE)
    assert refused.code == 1
    assert "says how its pieces worked together, and names none" in refused.err
    changed(here, used_things=[{"number": 5, "pieces": [], "worked-together": []}])
    ok(here, "place_write", "--unreviewed", PLACE, DECIDED)
    assert not {"pieces", "worked-together"} & read(here.root, PLACE_FILE)["used-things"][4].keys()


# --- the yes is held to the names, and to nothing else said elsewhere ----------------------------


def _model_renamed(here: World) -> None:
    kept = models()
    kept["models"][2]["name"] = "Faema"
    write(here.root, LIST_FILE, kept)


def _piece_renamed(here: World) -> None:
    kept = till()
    kept["used-things"][0]["name"] = "The electric pump"
    lay(here, kept)


def _piece_said_otherwise(here: World) -> None:
    kept = till()
    kept["used-things"][0]["purpose"] = [said_of("It sucked water in.", "e61-manual", FAEMA)]
    lay(here, kept)


@pytest.mark.parametrize(
    ("change", "code"), [(_model_renamed, 1), (_piece_renamed, 1), (_piece_said_otherwise, 0)]
)
def test_a_name_changed_since_is_drafted_again_and_another_statement_is_not(
    here: World, change: Callable[[World], None], code: int
) -> None:
    shown(here, control())
    change(here)
    done = here.run("place_write", "--unreviewed", BAR, DECIDED)
    assert done.code == code, done.err
    assert ("something else than was shown" in done.err) == bool(code)


# --- said once -----------------------------------------------------------------------------------


def _twice(out: str) -> list[str]:
    return [line for line in said(out) if line.startswith("perhaps said twice")]


@pytest.mark.parametrize(
    ("said_at_control", "alike"),
    [
        (said_of("The seal leaked there.", "museum-page", MUSEUM), "what went wrong"),
        (said_of("a switch was  turned", "museum-page", FAEMA), "how it was worked or ran"),
        (said_of("The seal leaked there.", "museum-page", GAGGIA), None),
        (said_of("It flew up.", "repair-notes", MUSEUM), None),
    ],
)
def test_what_a_control_and_its_piece_seem_to_say_alike_is_pointed_out(
    here: World, said_at_control: dict[str, Any], alike: str | None
) -> None:
    told = _twice(shown(here, control(**{"went-wrong": [said_at_control]})))
    line = (
        f"perhaps said twice: what went wrong, of Pressing, and {alike}, of its piece What was "
        f"moved. What is said at a piece is not said again at what it is a piece of."
    )
    assert told == ([line] if alike else [])


def test_a_piece_that_says_what_its_control_at_another_place_says_is_pointed_out(
    here: World,
) -> None:
    pressed = said_of("It pressed the water through the coffee.", "e61-manual", FAEMA)
    done = drafted(here, {"used-things": [{"number": 1, "purpose": [pressed]}]}, TILL)
    alike = (
        "perhaps said twice: what it was for, of Pressing the water, and what it was for, of its"
    )
    assert [line.startswith(f"{alike} piece The pump.") for line in _twice(done.out)] == [True]


# --- refused -------------------------------------------------------------------------------------


def _moved(**parts: Any) -> dict[str, Any]:
    return {"name": "The bar", "used-things": [{"name": "Lever", **parts}]}


def _ring(*names: str) -> dict[str, Any]:
    """Used things each made of the next, and the last of the first."""
    pieces = zip(names, (*names[1:], names[0]), strict=True)
    return {
        "name": "The bar",
        "used-things": [{"name": each, "pieces": [piece]} for each, piece in pieces],
    }


@pytest.mark.parametrize(
    ("draft", "why"),
    [
        (_moved(purpose=[{**LEVER_PULLED, "models": []}]), "no list of one or more models"),
        (_moved(purpose=[{**LEVER_PULLED, "models": ["Faema"]}]), "`Faema` is no model's id"),
        (
            _moved(purpose=[{**LEVER_PULLED, "models": [f"{PRODUCT}--mo-009-lost"]}]),
            "which the product's list of models lacks",
        ),
        (_moved(purpose=[LEVER_PULLED, {"mark": "not-found"}]), "names no `models` it is of"),
        (_moved(purpose=[LEVER_PULLED, marked("lost", FAEMA)]), "is no mark"),
        (_moved(purpose=[LEVER_PULLED, "not-found"]), "a mark stands alone, or names its models"),
        (_moved(purpose=[LEVER_PULLED, marked("not-found", GAGGIA)]), "holds a statement of it"),
        (
            _moved(purpose=[marked("not-found", FAEMA), marked("does-not-apply", FAEMA)]),
            f"marks the model `{FAEMA}` twice",
        ),
        (_moved(pieces=["Steam tap"]), "`Steam tap`, which the place lacks"),
        (_moved(pieces=[f"{TILL}--ut-009"]), "which the place lacks"),
        (_moved(pieces=["Lever"]), "itself"),
        (_ring("Lever", "Arm", "Grip"), "nothing is a piece of itself, at any depth"),
        (_moved(pieces="Lever"), "is no list"),
        (_moved(**{"worked-together": ["It moved."]}), "and names none"),
        (_moved(pieces=[PUMP], **{"worked-together": [" "]}), "is no step in words"),
        (_moved(**{"other-names": [{"name": "Group"}]}), "names no source"),
        (
            _moved(
                **{
                    "other-names": [
                        {"name": "Group", "models": "not-said", "sources": ["gaggia-page"]}
                    ]
                }
            ),
            "no list of one or more models",
        ),
    ],
)
def test_a_draft_of_models_and_pieces_that_cannot_stand_is_refused(
    here: World, draft: dict[str, Any], why: str
) -> None:
    stood = location(here)
    done = draft_bar(here, draft)
    assert done.code == 1
    assert why in done.err, done.err
    assert location(here) == stood
    assert not (here.root / DRAFT_FILE.replace(PLACE, BAR)).exists()


# --- set aside -----------------------------------------------------------------------------------


def _naming_the_pump(here: World) -> None:
    kept = side()
    kept["account"]["steps"][0]["used-things"] = [PUMP]
    kept["account"]["steps"][1]["used-things"] = [LEVER, PUMP]
    lay(here, kept)


def test_setting_a_piece_aside_names_each_control_and_step_at_any_place(here: World) -> None:
    _naming_the_pump(here)
    asked = here.run("place_set_aside", "--unreviewed", PUMP, "--why", "It is the switch")
    assert asked.code == 3
    named = (
        f"Steps 1, 2 of how the work ran at The barista's side (`{PLACE}`) still name it, until "
        f"you write the steps anew. Pressing the water (`{PRESSING}`) is still made of it, until "
        f"you write its pieces anew."
    )
    assert named in asked.out
    assert named in ok(
        here, "place_set_aside", "--unreviewed", PUMP, "--why", "It is the switch", DECIDED
    )
    assert errors(here) == []


def test_setting_a_place_aside_names_what_still_names_its_things(here: World) -> None:
    _naming_the_pump(here)
    out = here.run("place_set_aside", "--unreviewed", TILL, "--why", "It was one place").out
    assert "Steps 1, 2 of how the work ran at The barista's side" in out
    assert f"Pressing the water (`{PRESSING}`) is still made of The pump" in out
    own = here.run("place_set_aside", "--unreviewed", PLACE, "--why", "It was one place").out
    assert "still" not in own, "what is set aside with it is written no more"


# --- committed no earlier than what it names -----------------------------------------------------


def _written(here: World) -> list[str]:
    shown(here, control())
    return said(ok(here, "place_write", "--unreviewed", BAR, DECIDED))


def test_a_place_that_names_a_model_or_a_thing_not_committed_says_that_it_waits(
    here: World,
) -> None:
    repo = GitRepo.init(here.root)
    kept = models()
    write(here.root, LIST_FILE, {**kept, "models": kept["models"][:2]})
    repo.git("add", LIST_FILE)
    repo.git("commit", "-q", "-m", "the first models")
    write(here.root, LIST_FILE, kept)
    assert (
        f"To commit together, in one commit: `{BAR_FILE}`, `{LIST_FILE}`, `{TILL_FILE}`, since "
        f"`{BAR_FILE}` names what no commit holds yet: Faema E61; The E61 in the museum; The pump."
    ) in _written(here)


def test_a_place_waits_for_no_file_that_is_committed_and_for_none_without_a_repository(
    here: World,
) -> None:
    assert not [line for line in _written(here) if "no commit holds yet" in line]
    repo = GitRepo.init(here.root)
    repo.git("add", LIST_FILE, TILL_FILE)
    repo.git("commit", "-q", "-m", "the models and the till")
    changed_bar = {"name": "The long bar"}
    done = drafted(here, changed_bar, BAR)
    assert done.code == 0, done.err
    assert "no commit holds yet" not in ok(here, "place_write", "--unreviewed", BAR, DECIDED)


def test_a_thing_set_aside_for_one_not_committed_says_that_its_place_waits(here: World) -> None:
    GitRepo.init(here.root)
    words = ("--why", "It is the pump", "--replaced-by", PUMP)
    out = ok(here, "place_set_aside", "--unreviewed", LEVER, *words, DECIDED)
    [told] = [line for line in said(out) if "in one commit" in line]
    listed, _, names = told.partition(f", since `{PLACE_FILE}` names what no commit holds yet: ")
    assert f"`{PLACE_FILE}`" in listed and f"`{TILL_FILE}`" in listed
    assert "The pump" in names.removesuffix(".").split("; ")


# --- a product without models --------------------------------------------------------------------


def test_in_a_product_without_models_a_draft_asks_and_says_nothing_of_them(bare: World) -> None:
    with_a_report(bare)
    out = drafted(bare, whole()).out
    asked = bare.run("place_write", "--unreviewed", PLACE).out
    written = ok(bare, "place_write", "--unreviewed", PLACE, DECIDED)
    for told in (out, asked, written):
        assert "model" not in told.casefold()
        assert "piece" not in told.casefold()
    assert '"models"' not in json.dumps(read(bare.root, PLACE_FILE))
    assert errors(bare) == []
