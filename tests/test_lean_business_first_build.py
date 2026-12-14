"""What a product's first build needs for each open assumption, and the purpose a hand-off
names (lean-business DEC-008): `pkit lean set-first-build` writes the person's answer on an
assumption, `pkit lean hand-off --for product` refuses while an open assumption holds none,
any other hand-off goes through and lists them, and the status counts them.

Each runs in this process on a copy of the fixture idea (`tests/lean_business_world.py`),
whose two assumptions of `meal-plan--direct` are both supported; a test that needs an open
one adds it."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from project_kit import data_validate as dv
from tests import lean_business_world as lb

DAY = date(2027, 3, 1)
VARIANT = "meal-plan--direct"
FOLDER = f"handoff/{VARIANT}"
RECORDS = f"{lb.IDEA}/variants/direct/hand-offs"
ASSUMPTIONS = f"{lb.IDEA}/variants/direct/assumptions.yaml"
SETTLED = "meal-plan--direct--planning-takes-long"
#: The fixture's interviews, decided on 2026-11-17 after a time box from 2026-11-03 through
#: 2026-11-16, declared on 2026-11-02.
INTERVIEWS = "meal-plan--first-interviews"
INTERVIEWS_FILE = f"{lb.IDEA}/experiments/first-interviews.yaml"
#: A draft that tests an assumption of the variant, which `drafted` adds.
DRAFT = "meal-plan--weekly-calls"
REPO_ROOT = Path(__file__).resolve().parent.parent

hand_off_script = lb.SCRIPT["hand_off"]


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> lb.World:
    """The fixture idea on `DAY`, its location recorded."""
    made = lb.world(tmp_path, monkeypatch, DAY)
    config = made.root / lb.CONFIG
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(
        "pkit_schema: lean-business:config\nschema_version: 1\nlocation: lean-business\n",
        encoding="utf-8",
    )
    return made


def ran(world: lb.World, command: str, *argv: str) -> lb.Run:
    done = world.run(command, *argv)
    assert done.code == 0, done.err
    return done


def open_assumption(world: lb.World, words: str = "Parents hear of it in their groups") -> str:
    """An untested assumption added to the variant, by its id."""
    done = ran(
        world,
        "add_assumption",
        VARIANT,
        words,
        "--kind",
        "desirability",
        "--entry",
        "parent-groups",
    )
    return next(
        a["id"]
        for a in world.read(ASSUMPTIONS)["assumptions"]
        if a["statement"] == words and a["id"] in done.out
    )


def drafted(world: lb.World) -> str:
    """A drafted experiment that tests an assumption of the variant, by its id."""
    ran(world, "new_experiment", DRAFT, "--kind", "generative", "--assumption", SETTLED)
    return DRAFT


def hand_off(world: lb.World, *argv: str) -> lb.Run:
    return world.run("hand_off", VARIANT, *argv, "--person-decided")


def spec(world: lb.World, version: int = 1) -> dict[str, Any]:
    name = f"{VARIANT}--v{version:03d}.json"
    return json.loads((world.root / FOLDER / name).read_text(encoding="utf-8"))


def text(world: lb.World, suffix: str, version: int = 1) -> str:
    return (world.root / FOLDER / f"{VARIANT}--v{version:03d}{suffix}").read_text(encoding="utf-8")


def record(world: lb.World, version: int = 1) -> dict[str, Any]:
    return world.read(f"{RECORDS}/{VARIANT}--v{version:03d}.yaml")


def variant_line(world: lb.World) -> str:
    out = ran(world, "status", "meal-plan").out
    return next(line for line in out.splitlines() if line.startswith(f"    {VARIANT}:"))


def answer_of(world: lb.World, assumption: str) -> Any:
    held = next(a for a in world.read(ASSUMPTIONS)["assumptions"] if a["id"] == assumption)
    return held.get("first-build")


# --- the answer on the assumption -------------------------------------------------------------


@pytest.mark.parametrize(
    ("flag", "kind"),
    [
        ("--to-build", "to-build"),
        ("--tested-without-building", "tested-without-building"),
        ("--accepted-risk", "accepted-risk"),
    ],
)
def test_set_first_build_writes_the_persons_answer_of_its_kind(
    world: lb.World, flag: str, kind: str
) -> None:
    added = open_assumption(world)
    done = ran(world, "set_first_build", added, flag, "  A sign-up page shared in two groups  ")
    assert answer_of(world, added) == {"kind": kind, "text": "A sign-up page shared in two groups"}
    assert "Set what the first build needs" in done.out
    assert world.run("set_first_build", added, "--clear").code == 0
    assert answer_of(world, added) is None


def test_set_first_build_refuses_empty_words_and_a_clear_of_nothing(world: lb.World) -> None:
    added = open_assumption(world)
    before = lb.snapshot(world.root)
    assert world.run("set_first_build", added, "--to-build", "   ").code == 1
    cleared = world.run("set_first_build", added, "--clear")
    assert cleared.code == 1
    assert "nothing to clear" in cleared.err
    assert lb.snapshot(world.root) == before


def test_editing_an_answered_assumptions_words_says_its_answer_may_no_longer_fit(
    world: lb.World,
) -> None:
    added = open_assumption(world)
    ran(world, "set_first_build", added, "--to-build", "A sign-up page")
    done = ran(world, "edit_assumption", added, "--statement", "Parents hear of it at school")
    assert "may no longer fit" in done.out
    assert answer_of(world, added) == {"kind": "to-build", "text": "A sign-up page"}
    kept = ran(world, "edit_assumption", added, "--kind", "feasibility")
    assert "may no longer fit" not in kept.out


# --- the open set in the specification --------------------------------------------------------


def test_each_open_assumption_shows_its_answer_or_not_yet_said(world: lb.World) -> None:
    answered = open_assumption(world)
    unsaid = open_assumption(world, "Parents pay before trying a week")
    ran(world, "set_first_build", answered, "--accepted-risk", "Groups are where we already are")
    assert hand_off(world).code == 0
    held = {a["id"]: a for a in spec(world)["specification"]["assumptions"]}
    assert held[answered].get("first_build") == {
        "kind": "accepted-risk",
        "text": "Groups are where we already are",
    }
    assert "first_build" in held[unsaid]
    assert held[unsaid]["first_build"] is None
    page = text(world, ".md")
    assert "what the first build needs: accepted risk: Groups are where we already are" in page
    assert "what the first build needs: not yet said" in page


def test_a_settled_assumption_needs_no_answer_and_shows_none(world: lb.World) -> None:
    ran(world, "set_first_build", SETTLED, "--to-build", "One planned week")
    assert answer_of(world, SETTLED) == {"kind": "to-build", "text": "One planned week"}
    done = hand_off(world, "--for", "product")
    assert done.code == 0, done.err
    for assumption in spec(world)["specification"]["assumptions"]:
        assert "first_build" not in assumption
    assert "first build needs" not in text(world, ".md")


# --- a product hand-off and its refusal -------------------------------------------------------


def test_a_product_hand_off_refuses_while_an_open_assumption_says_nothing(
    world: lb.World,
) -> None:
    first = open_assumption(world)
    second = open_assumption(world, "Parents pay before trying a week")
    ran(world, "rank", VARIANT, second, "--person-decided")
    before = lb.snapshot(world.root)
    done = hand_off(world, "--for", "product")
    assert done.code == 1
    assert f"`{second}`, `{first}` say nothing yet, the riskiest first" in done.err
    assert lb.snapshot(world.root) == before


def test_a_product_hand_off_goes_through_once_each_open_assumption_says(
    world: lb.World,
) -> None:
    added = open_assumption(world)
    ran(world, "set_first_build", added, "--tested-without-building", "Ask five group leads")
    done = hand_off(world, "--for", "product")
    assert done.code == 0, done.err
    assert spec(world)["specification"].get("purpose") == {"kind": "product"}
    assert record(world)["purpose"] == {"kind": "product"}
    assert "Handed over to build the product." in text(world, ".md")
    assert "Handed over to build the product." in text(world, ".html")


def test_the_refusal_comes_before_the_latest_version_is_found_current(world: lb.World) -> None:
    open_assumption(world)
    # A record of a product hand-off whose fingerprint matches what would be handed over now,
    # its folder in place, as a release could leave one: the command must refuse, never say
    # it is current.
    assert hand_off(world).code == 0
    contents = hand_off_script.layout.read(world.root, "lean-business", "meal-plan")
    model = hand_off_script.IdeaModel(
        contents.ideas["meal-plan"], hand_off_script.Pools.of(contents)
    )
    status = hand_off_script.briefing.of_idea(world.engine, model, DAY)
    product = lb.LIB["handoff_purpose"].Purpose("product")
    content = hand_off_script.specification.of_variant(
        model, status, "direct", hand_off_script.checks.IdeaCheck(model).run(), product
    )
    taken = hand_off_script.specification.fingerprint_of(content)

    def as_product(data: Any) -> None:
        data["purpose"] = {"kind": "product"}
        data["fingerprint"] = taken.as_data()

    world.edit(f"{RECORDS}/{VARIANT}--v001.yaml", as_product)
    before = lb.snapshot(world.root)
    done = hand_off(world, "--for", "product")
    assert done.code == 1
    assert "is current" not in done.out
    assert lb.snapshot(world.root) == before


def test_a_hand_off_before_the_release_is_not_refused_nor_current_by_the_release_alone(
    world: lb.World, monkeypatch: pytest.MonkeyPatch
) -> None:
    with monkeypatch.context() as earlier:
        earlier.setattr(hand_off_script.specification, "FORM", 1)
        assert hand_off(world, "--for", "product").code == 0
    assert record(world)["fingerprint"]["form"] == 1
    done = hand_off(world, "--for", "product")
    assert done.code == 0, done.err
    assert "is current" not in done.out
    assert spec(world, 2)["version"] == 2


# --- any other hand-off -----------------------------------------------------------------------


def test_an_experiments_hand_off_goes_through_and_lists_what_is_missing(
    world: lb.World,
) -> None:
    added = open_assumption(world)
    served = drafted(world)
    done = hand_off(world, "--for", "experiment", served)
    assert done.code == 0, done.err
    assert f"`{added}` says nothing yet of what the first build needs" in done.out
    assert spec(world)["specification"].get("purpose") == {
        "kind": "experiment",
        "experiment": served,
    }
    assert record(world)["purpose"] == serving(served)
    assert f"what the experiment `{served}` needs" in text(world, ".md")


def test_a_hand_off_with_no_purpose_goes_through_and_names_none(world: lb.World) -> None:
    added = open_assumption(world)
    done = hand_off(world)
    assert done.code == 0, done.err
    assert f"`{added}` says nothing yet" in done.out
    assert "purpose" not in spec(world)["specification"]
    assert "purpose" not in record(world)
    assert "Handed over with no purpose named." in text(world, ".md")


def test_a_product_hand_off_after_an_experiments_of_unchanged_content_is_a_new_version(
    world: lb.World,
) -> None:
    assert hand_off(world, "--for", "experiment", drafted(world)).code == 0
    done = hand_off(world, "--for", "product")
    assert done.code == 0, done.err
    assert "is current" not in done.out
    assert record(world, 2)["purpose"] == {"kind": "product"}
    assert spec(world, 2)["changes"]["items"] == []


@pytest.mark.parametrize(
    ("argv", "why"),
    [
        (("--for", "experiment", "meal-plan--nothing"), "there is no experiment"),
        (("--for", "experiment", "board-game--first"), "another idea"),
        (("--for", "experiment", "nothing"), "no experiment's id"),
        (("--for", "product", "now"), "--for names the product"),
        (("--for", "mock-up"), "--for names the product"),
    ],
)
def test_a_purpose_that_names_no_experiment_of_the_idea_is_refused(
    world: lb.World, argv: tuple[str, ...], why: str
) -> None:
    before = lb.snapshot(world.root)
    done = hand_off(world, *argv)
    assert done.code == 1
    assert why in done.err
    assert lb.snapshot(world.root) == before


def test_an_experiment_that_tests_no_assumption_of_the_variant_is_refused(
    world: lb.World,
) -> None:
    done = world.run(
        "hand_off", "meal-plan--two-sided", "--for", "experiment", INTERVIEWS, "--person-decided"
    )
    assert done.code == 1
    assert "tests no assumption of `meal-plan--two-sided`" in done.err


def without_its_decision(data: dict[str, Any]) -> None:
    """The interviews as they stood before their result and decision were recorded."""
    del data["result"], data["decision"]


@pytest.mark.parametrize(
    ("on", "undecided", "state"),
    [
        (DAY, False, "decided"),
        (DAY, True, "due"),
        (date(2026, 11, 10), True, "running"),
    ],
)
def test_an_experiment_neither_drafted_nor_declared_is_refused_by_its_state(
    world: lb.World, on: date, undecided: bool, state: str
) -> None:
    if undecided:
        world.edit(INTERVIEWS_FILE, without_its_decision)
    world.engine.on = on
    before = lb.snapshot(world.root)
    done = hand_off(world, "--for", "experiment", INTERVIEWS)
    assert done.code == 1
    assert f"`{INTERVIEWS}` is {state}, and a hand-off serves an experiment drafted or" in (
        done.err
    )
    assert lb.snapshot(world.root) == before


def test_a_declared_experiment_is_served(world: lb.World) -> None:
    world.edit(INTERVIEWS_FILE, without_its_decision)
    world.engine.on = date(2026, 11, 2)
    done = hand_off(world, "--for", "experiment", INTERVIEWS)
    assert done.code == 0, done.err
    assert record(world)["purpose"] == serving(INTERVIEWS)


def serving(experiment: str) -> dict[str, str]:
    """A record's purpose that serves `experiment`."""
    return {"kind": "experiment", "experiment": f"[experiment:{experiment}]"}


def test_a_records_experiment_that_names_nothing_is_found(world: lb.World) -> None:
    assert hand_off(world, "--for", "experiment", drafted(world)).code == 0
    rel = f"{RECORDS}/{VARIANT}--v001.yaml"
    world.edit(rel, lambda data: data.update(purpose=serving("meal-plan--gone")))
    report = dv.validate_path(world.root / "lean-business", REPO_ROOT)
    assert [(i.severity, i.location.removeprefix(f"{world.root}/")) for i in report.issues] == [
        ("error", f"{rel}/purpose/experiment")
    ]
    world.edit(rel, lambda data: data.update(purpose=serving("garden--first")))
    found = lb.LIB["writes"].checks.check(world.root).findings
    assert [(f.severity, f.label, f.location) for f in found] == [
        ("error", "reference", f"{rel}#/purpose/experiment")
    ]


# --- the status -------------------------------------------------------------------------------


def test_the_status_counts_the_open_assumptions_that_say_nothing(world: lb.World) -> None:
    assert "first build" not in variant_line(world)
    added = open_assumption(world)
    open_assumption(world, "Parents pay before trying a week")
    assert variant_line(world).endswith(
        "; 2 open assumptions say nothing yet of what the first build needs"
    )
    ran(world, "set_first_build", added, "--to-build", "A sign-up page")
    assert "1 open assumption says nothing yet" in variant_line(world)
    document = json.loads(ran(world, "status", "meal-plan", "--json").out)
    direct = next(v for v in document["ideas"][0]["variants"] if v["id"] == VARIANT)
    assert direct["unanswered"] == 1


def test_the_status_works_out_a_difference_under_the_recorded_purpose(world: lb.World) -> None:
    served = drafted(world)
    assert hand_off(world, "--for", "product").code == 0
    assert variant_line(world).endswith(
        f"hand-off version 1 of {DAY} matches what would be handed over now"
    )
    assert hand_off(world, "--for", "experiment", served).code == 0
    assert variant_line(world).endswith(
        f"hand-off version 2 of {DAY} matches what would be handed over now"
    )
