"""product-development's shaping of a product (DEC-006): a shaping point written and its states set
only on the person's word, its question never edited and its states never erased; the skeleton and
a variation's whole skeleton, replacements set aside and replaced points set aside; a fold-in
refused while another variation is tried; a split taking what point 6 lists and nothing more, all
or none, a variation set aside splitting from its whole skeleton as it stood then, with nothing
needing a look after it; a settled shaping point needing a look when the experience or a quality it
answers changes, and a replacing point when the point it replaces changes; the status's open
shaping points; the Markdown copy kept by each write; and the check's findings."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_world import (
    DECIDED,
    EXPERIENCE,
    FACTOR,
    FOLDER,
    PERSON,
    PRINCIPLE,
    PRODUCT,
    QUALITY,
    World,
    check_findings,
    kept,
    ok,
    set_up_once,
    snapshot,
    write,
)

COPY = f"{FOLDER}/{PRODUCT}--shaping.md"


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    world = pd.world(tmp_path, monkeypatch)
    with_a_quality(world)
    return world


@set_up_once
def with_a_quality(world: World) -> None:
    pd.with_experience(world)
    ok(world, "new_quality", PRODUCT, *pd.QUALITY_WORDS)


def _written(out: str) -> str:
    """The id a command that writes a shaping point or a variation says it wrote."""
    found = re.search(r"Wrote the (?:shaping point|variation) `([^`]+)`", out)
    assert found is not None, out
    return found[1]


def point(here: World, slug: str, *more: str, product: str = PRODUCT) -> str:
    """Write a shaping point of `product` on the person's word; its id."""
    question = f"What of {slug.replace('-', ' ')}?"
    return _written(
        ok(
            here,
            "shaping_point_new",
            product,
            "--slug",
            slug,
            "--question",
            question,
            *more,
            DECIDED,
        )
    )


def variation(here: World, slug: str, product: str = PRODUCT) -> str:
    """Write a variation of `product` on the person's word; its id."""
    idea = f"The {slug.replace('-', ' ')} way"
    return _written(
        ok(here, "shaping_variation_new", product, "--slug", slug, "--idea", idea, DECIDED)
    )


def settle(here: World, point_id: str, answer: str, *more: str) -> None:
    ok(
        here,
        "shaping_point_settle",
        point_id,
        "--answer",
        answer,
        "--why",
        "It fits.",
        *more,
        DECIDED,
    )


def file_of(point_or_variation: str) -> str:
    named = point_or_variation.split("--", 1)[0]
    return f"{pd.LOCATION}/products/{named}/{point_or_variation}.yaml"


def states(here: World, record_id: str) -> list[str]:
    return [entry["state"] for entry in kept(here, file_of(record_id))["states"]]


def looking(here: World) -> set[str]:
    """The records the check warns need a look, by their ids."""
    return {
        Path(location.split("#", 1)[0]).stem
        for label, location in check_findings(here)
        if label == "look"
    }


def errors(here: World) -> list[tuple[str, str]]:
    return [
        (f.label, f.location)
        for f in pd.LIB["checks"].check(here.root).findings
        if f.severity == "error"
    ]


def _unchanged(here: World, command: str, *argv: str, code: int) -> str:
    before = snapshot(here.root)
    done = here.run(command, *argv)
    assert done.code == code, (done.out, done.err)
    assert snapshot(here.root) == before
    return done.out + done.err


# --- the person's word ------------------------------------------------------------------------


def test_a_shaping_point_is_written_open_only_on_the_persons_yes(here: World) -> None:
    argv = ("--slug", "how-fast", "--question", "How fast must the mechanic reach the rider?")
    asked = _unchanged(here, "shaping_point_new", PRODUCT, *argv, "--option", "An hour", code=3)
    assert "How fast must the mechanic reach the rider?" in asked
    refused = here.run("shaping_point_new", PRODUCT, *argv, terminal=True, answers=[False])
    assert refused.code == 1 and refused.asked
    assert not (here.root / COPY).exists()

    done = here.run(
        "shaping_point_new", PRODUCT, *argv, "--option", "An hour", terminal=True, answers=[True]
    )

    assert done.code == 0, done.err
    data = kept(here, file_of(f"{PRODUCT}--sp-001-how-fast"))
    assert data["question"] == "How fast must the mechanic reach the rider?"
    assert data["options"] == ["An hour"]
    assert "variations" not in data
    [opened] = data["states"]
    assert opened["state"] == "open" and opened["by"] == PERSON
    assert re.fullmatch(r"2026-12-11T09:00:\d\d\+01:00", opened["at"])
    assert (here.root / COPY).is_file()


@pytest.mark.parametrize(
    "command",
    [
        "settle",
        "set-aside",
        "reopen",
        "add",
        "variation new",
        "variation set-aside",
        "variation try-again",
        "fold-in",
        "split-off",
    ],
)
def test_each_shaping_judgement_waits_for_the_persons_word(here: World, command: str) -> None:
    skeleton = point(here, "how-fast")
    tried = variation(here, "cargo-bike")
    why = ("--why", "It fits.")
    if command == "reopen":
        settle(here, skeleton, "An hour")
    if command == "variation try-again":
        ok(here, "shaping_variation_set_aside", tried, *why, DECIDED)
    argv = {
        "settle": ("shaping_point_settle", skeleton, "--answer", "An hour", *why),
        "set-aside": ("shaping_point_set_aside", skeleton, *why),
        "reopen": ("shaping_point_reopen", skeleton, *why),
        "add": ("shaping_point_add", skeleton, "--option", "Within forty minutes"),
        "variation new": ("shaping_variation_new", PRODUCT, "--slug", "van", "--idea", "A van"),
        "variation set-aside": ("shaping_variation_set_aside", tried, *why),
        "variation try-again": ("shaping_variation_try_again", tried, *why),
        "fold-in": ("shaping_variation_fold_in", tried, *why),
        "split-off": ("shaping_variation_split_off", tried, "--product", "cargo", *why),
    }[command]

    said = _unchanged(here, *argv, code=3)

    assert "Nothing was done: the person's word is needed." in said


# --- a question written once, its path kept -------------------------------------------------


def test_a_question_is_never_edited_and_no_state_is_erased(here: World) -> None:
    point_id = point(here, "how-fast", "--option", "An hour")
    question = kept(here, file_of(point_id))["question"]

    settle(here, point_id, "An hour")
    ok(here, "shaping_point_set_aside", point_id, "--why", "Dropped.", DECIDED)
    ok(here, "shaping_point_reopen", point_id, "--why", "Back.", "--note", "Tried again", DECIDED)
    ok(here, "shaping_point_add", point_id, "--option", "Within two hours", DECIDED)

    data = kept(here, file_of(point_id))
    assert data["question"] == question
    assert data["options"] == ["An hour", "Within two hours"]
    assert [each["state"] for each in data["states"]] == ["open", "settled", "set-aside", "open"]
    assert data["states"][1]["answer"] == "An hour"
    assert data["states"][3]["note"] == "Tried again"
    with pytest.raises(SystemExit):
        here.run("shaping_point_add", point_id, "--question", "Another?", DECIDED)


@pytest.mark.parametrize(
    ("first", "then", "said"),
    [
        ("set-aside", "shaping_point_settle", "open it again first"),
        ("set-aside", "shaping_point_set_aside", "set aside already"),
        (None, "shaping_point_reopen", "open already"),
    ],
)
def test_a_state_that_does_not_follow_is_refused(
    here: World, first: str | None, then: str, said: str
) -> None:
    point_id = point(here, "how-fast")
    if first == "set-aside":
        ok(here, "shaping_point_set_aside", point_id, "--why", "Dropped.", DECIDED)
    argv = ["--why", "Because."] + (["--answer", "An hour"] if then.endswith("settle") else [])

    refused = _unchanged(here, then, point_id, *argv, DECIDED, code=1)

    assert said in refused


def test_an_option_weighed_already_is_refused(here: World) -> None:
    point_id = point(here, "how-fast", "--option", "An hour")

    refused = _unchanged(
        here, "shaping_point_add", point_id, "--option", "An hour", DECIDED, code=1
    )

    assert "already" in refused


# --- what a shaping point rests on -----------------------------------------------------------


def test_a_settled_point_needs_a_look_when_a_quality_it_answers_changes(here: World) -> None:
    point_id = point(here, "how-fast")
    settle(here, point_id, "An hour", "--qualities", QUALITY)
    assert point_id not in looking(here)

    ok(here, "edit_quality", QUALITY, "--statement", "Nothing built is ever lost.")

    assert point_id in looking(here)
    assert f"{point_id}  shaping point: `{QUALITY}` changed" in ok(here, "status")
    ok(here, "confirm", point_id, "--because", "An hour is still forgiving.", DECIDED)
    assert point_id not in looking(here)


def test_a_settled_point_needs_a_look_when_the_experience_changes(here: World) -> None:
    point_id = point(here, "how-fast")
    settle(here, point_id, "An hour")

    ok(here, "state_experience", PRODUCT, "--intended", "People feel calm.", DECIDED)

    assert point_id in looking(here)
    assert f"needs a look: `{EXPERIENCE}` changed" in ok(here, "show", point_id)


def test_an_open_or_set_aside_point_rests_on_nothing(here: World) -> None:
    opened = point(here, "how-fast")
    aside = point(here, "who-pays")
    settle(here, aside, "The rider")
    ok(here, "shaping_point_set_aside", aside, "--why", "Business ground.", DECIDED)

    ok(here, "state_experience", PRODUCT, "--intended", "People feel calm.", DECIDED)

    assert opened not in looking(here) and aside not in looking(here)


@pytest.mark.parametrize("change", ["settled differently", "opened again", "set aside"])
def test_a_replacing_point_needs_a_look_when_the_point_it_replaces_changes(
    here: World, change: str
) -> None:
    skeleton = point(here, "how-fast")
    settle(here, skeleton, "An hour")
    tried = variation(here, "cargo-bike")
    replacing = point(here, "faster-in-town", "--variation", tried, "--replaces", skeleton)
    assert looking(here) == set()

    if change == "settled differently":
        settle(here, skeleton, "Two hours")
    elif change == "opened again":
        ok(here, "shaping_point_reopen", skeleton, "--why", "Unsure.", DECIDED)
    else:
        ok(here, "shaping_point_set_aside", skeleton, "--why", "Dropped.", DECIDED)

    assert looking(here) == {replacing}


def test_settling_a_point_again_with_the_same_answer_asks_no_look(here: World) -> None:
    skeleton = point(here, "how-fast")
    settle(here, skeleton, "An hour")
    tried = variation(here, "cargo-bike")
    point(here, "faster-in-town", "--variation", tried, "--replaces", skeleton)

    ok(here, "shaping_point_settle", skeleton, "--answer", "An hour", "--why", "Re-read.", DECIDED)

    assert looking(here) == set()


# --- the skeleton and a variation's whole skeleton -------------------------------------------


def test_a_variations_whole_skeleton_counts_only_what_is_not_set_aside(here: World) -> None:
    replaced = point(here, "how-fast")
    given_back = point(here, "where-we-meet")
    dropped = point(here, "who-pays")
    ok(here, "shaping_point_set_aside", dropped, "--why", "Business ground.", DECIDED)
    tried = variation(here, "cargo-bike")
    replacing = point(here, "faster-in-town", "--variation", tried, "--replaces", replaced)
    withdrawn = point(here, "meet-at-home", "--variation", tried, "--replaces", given_back)
    ok(here, "shaping_point_set_aside", withdrawn, "--why", "Riders are not home.", DECIDED)
    own = point(here, "parts", "--variation", tried)

    shown = ok(here, "show", tried)

    lines = {line.split()[1]: line.split()[0] for line in _whole_skeleton(shown)}
    assert lines == {
        replaced: "replaced",
        given_back: "shared",
        replacing: "own",
        own: "own",
    }
    assert f"(replaced by {replacing})" in shown
    assert f"(replaces {replaced})" in shown


def _whole_skeleton(shown: str) -> list[str]:
    after = shown.split("whole skeleton:", 1)[1].splitlines()[1:]
    return [line.strip() for line in after if line.startswith("    ")]


def test_a_skeleton_point_stays_the_skeletons(here: World) -> None:
    skeleton = point(here, "how-fast")
    tried = variation(here, "cargo-bike")

    refused = _unchanged(here, "shaping_point_add", skeleton, "--variation", tried, DECIDED, code=1)

    assert "stays the skeleton's" in refused


def test_a_replacing_point_names_a_skeleton_point_of_its_variation(here: World) -> None:
    skeleton = point(here, "how-fast")
    tried = variation(here, "cargo-bike")
    own = point(here, "parts", "--variation", tried)
    point(here, "faster-in-town", "--variation", tried, "--replaces", skeleton)

    for argv, said in (
        (("--replaces", skeleton), "replaces nothing"),
        (("--variation", tried, "--replaces", own), "not of the skeleton"),
        (("--variation", tried, "--replaces", skeleton), "already"),
    ):
        question = ("--slug", "again", "--question", "Again?")
        refused = _unchanged(here, "shaping_point_new", PRODUCT, *question, *argv, DECIDED, code=1)
        assert said in refused


# --- folding in --------------------------------------------------------------------------------


def test_a_fold_in_is_refused_while_another_variation_is_tried(here: World) -> None:
    chosen = variation(here, "cargo-bike")
    other = variation(here, "repair-van")

    refused = _unchanged(
        here, "shaping_variation_fold_in", chosen, "--why", "We go with it.", DECIDED, code=1
    )

    assert other in refused


def test_a_fold_in_makes_the_variation_the_skeleton(here: World) -> None:
    replaced = point(here, "how-fast")
    settle(here, replaced, "An hour")
    chosen = variation(here, "cargo-bike")
    replacing = point(here, "faster-in-town", "--variation", chosen, "--replaces", replaced)
    own = point(here, "parts", "--variation", chosen)
    other = variation(here, "repair-van")
    ok(here, "shaping_variation_set_aside", other, "--why", "Cannot park.", DECIDED)

    ok(here, "shaping_variation_fold_in", chosen, "--why", "We go with the cargo bike.", DECIDED)

    assert states(here, chosen) == ["tried", "folded-in"]
    assert states(here, replaced) == ["open", "settled", "set-aside"]
    assert replacing in kept(here, file_of(replaced))["states"][-1]["why"]
    skeleton = ok(here, "show", PRODUCT).split("skeleton:", 1)[1].split("variations:", 1)[0]
    assert replacing in skeleton and own in skeleton
    assert looking(here) == set()
    assert errors(here) == []
    refused = _unchanged(
        here,
        "shaping_point_new",
        PRODUCT,
        "--slug",
        "late",
        "--question",
        "Late?",
        "--variation",
        chosen,
        DECIDED,
        code=1,
    )
    assert "folded in" in refused


# --- splitting off ---------------------------------------------------------------------------


@set_up_once
def _shaped_for_a_split(here: World) -> dict[str, str]:
    """A product with a principle use, a product choice, a verdict on a factor's study and an
    exploration, a skeleton point settled answering its quality, one set aside, and a variation
    with a replacing point and one of its own."""
    ok(here, "new_principle_use", PRODUCT, *pd.USE_WORDS, DECIDED)
    ok(here, "new_choice", PRODUCT, *pd.CHOICE_WORDS, "--rests-on", pd.USE, QUALITY, DECIDED)
    pd.factor_study(here, "notification-survey")
    ok(here, "judge_study", FACTOR, "notification-survey", "applies", DECIDED)
    exploration = (
        "--slug",
        "streak-apps",
        "--field",
        "Habit apps",
        "--cover",
        "Reminders",
        "--depth",
        "overview",
        "--purpose",
        "To decide on reminders",
    )
    ok(here, "new_exploration", PRODUCT, *exploration, DECIDED)
    replaced = point(here, "how-fast", "--option", "An hour")
    settle(here, replaced, "An hour", "--qualities", QUALITY)
    dropped = point(here, "who-pays")
    ok(here, "shaping_point_set_aside", dropped, "--why", "Business ground.", DECIDED)
    tried = variation(here, "cargo-bike")
    replacing = point(
        here,
        "faster-in-town",
        "--variation",
        tried,
        "--replaces",
        replaced,
        "--informed-by",
        f"{PRODUCT}--ex-001-streak-apps",
    )
    settle(here, replacing, "Forty minutes", "--qualities", QUALITY)
    own = point(here, "parts", "--variation", tried)
    return {"variation": tried, "replacing": replacing, "own": own, "replaced": replaced}


def test_a_split_takes_what_point_6_lists_and_nothing_more(here: World) -> None:
    shaped = _shaped_for_a_split(here)
    before = {
        rel: data for rel, data in snapshot(here.root).items() if rel.startswith(f"{FOLDER}/")
    }

    ok(
        here,
        "shaping_variation_split_off",
        shaped["variation"],
        "--product",
        "cargo",
        "--why",
        "Worth a product of its own.",
        DECIDED,
    )

    folder = f"{pd.LOCATION}/products/cargo"
    assert sorted(path.name for path in (here.root / folder).iterdir()) == [
        "cargo--experience.yaml",
        "cargo--fa-001.yaml",
        "cargo--qu-001.yaml",
        "cargo--shaping.md",
        "cargo--sp-001-faster-in-town.yaml",
        "cargo--sp-002-parts.yaml",
        "cargo--split-from.yaml",
        "evidence.yaml",
    ]
    assert kept(here, f"{folder}/evidence.yaml")["records"] == []
    experience = kept(here, f"{folder}/cargo--experience.yaml")
    assert experience["factors"] == ["[factor:cargo--fa-001]"]
    assert experience["principles"] == [f"[principle:{PRINCIPLE}]"]
    assert pd.judged_by(experience) == (PERSON, "2026-12-11")
    origin = kept(here, f"{folder}/cargo--split-from.yaml")
    assert (origin["product"], origin["variation"]) == (PRODUCT, shaped["variation"])
    taken = kept(here, f"{folder}/cargo--sp-001-faster-in-town.yaml")
    assert taken["came-from"] == shaped["replacing"]
    assert "replaces" not in taken and "variations" not in taken and "explorations" not in taken
    [settled] = taken["states"]
    assert settled["answer"] == "Forty minutes"
    assert settled["qualities"] == ["[quality:cargo--qu-001]"]
    assert set(settled["rests-on"]) == {"cargo--experience", "cargo--qu-001"}
    assert states(here, shaped["variation"])[-1] == "split-off"
    assert kept(here, file_of(shaped["variation"]))["states"][-1]["product"] == "cargo"
    after = snapshot(here.root)
    changed = {rel for rel, data in before.items() if after.get(rel) != data}
    assert changed == {file_of(shaped["variation"]), COPY}
    assert "support: researched" in ok(here, "show", FACTOR)
    assert "support: assumed" in ok(here, "show", "cargo--fa-001")
    assert not (here.root / folder / "cargo--fa-001.research.yaml").exists()
    assert errors(here) == []
    assert not any(each.startswith("cargo--") for each in looking(here))


def test_a_split_refused_writes_nothing(here: World) -> None:
    tried = variation(here, "cargo-bike")
    point(here, "parts", "--variation", tried)
    pd.started(here, "cargo")

    refused = _unchanged(
        here,
        "shaping_variation_split_off",
        tried,
        "--product",
        "cargo",
        "--why",
        "Worth it.",
        DECIDED,
        code=1,
    )

    assert "exists already" in refused


def test_a_variation_set_aside_splits_from_its_whole_skeleton_as_it_stood_then(
    here: World,
) -> None:
    shared = point(here, "how-fast")
    settle(here, shared, "An hour", "--qualities", QUALITY)
    parked = variation(here, "repair-van")
    own = point(here, "parts", "--variation", parked)
    ok(here, "shaping_variation_set_aside", parked, "--why", "Cannot park.", DECIDED)
    settle(here, own, "Three motors")
    settle(here, shared, "Two hours")
    point(here, "later")

    ok(
        here,
        "shaping_variation_split_off",
        parked,
        "--product",
        "van",
        "--why",
        "Out of town.",
        DECIDED,
    )

    folder = f"{pd.LOCATION}/products/van"
    took = {
        path.name: kept(here, f"{folder}/{path.name}")
        for path in (here.root / folder).iterdir()
        if "--sp-" in path.name
    }
    assert sorted(took) == ["van--sp-001-how-fast.yaml", "van--sp-002-parts.yaml"]
    assert [each["state"] for each in took["van--sp-002-parts.yaml"]["states"]] == ["open"]
    [then] = took["van--sp-001-how-fast.yaml"]["states"]
    assert then["answer"] == "An hour"
    assert not any(each.startswith("van--") for each in looking(here))
    assert errors(here) == []


# --- status, the copy, and the check ---------------------------------------------------------


def test_the_status_lists_the_open_points_of_the_skeleton_and_each_variation_tried(
    here: World,
) -> None:
    skeleton = point(here, "how-fast")
    settled = point(here, "who-comes")
    settle(here, settled, "A mechanic")
    tried = variation(here, "cargo-bike")
    own = point(here, "parts", "--variation", tried)
    parked = variation(here, "repair-van")
    hidden = point(here, "van-size", "--variation", parked)
    ok(here, "shaping_variation_set_aside", parked, "--why", "Cannot park.", DECIDED)

    status = ok(here, "status")

    assert f"open in the skeleton: {skeleton}" in status
    assert f"open in {tried}: {own}" in status
    assert settled not in status.split("shaping:", 1)[1]
    assert hidden not in status


def test_each_write_keeps_the_copy_and_the_check_warns_of_one_edited(here: World) -> None:
    skeleton = point(here, "how-fast")
    tried = variation(here, "cargo-bike")
    settle(here, skeleton, "Within an hour")
    copy = (here.root / COPY).read_text(encoding="utf-8")
    assert "Within an hour" in copy and tried in copy
    assert ("copy", COPY) not in check_findings(here)

    (here.root / COPY).write_text(copy + "\nEdited by hand.\n", encoding="utf-8")

    assert ("copy", COPY) in check_findings(here)
    settle(here, skeleton, "Within two hours")
    assert ("copy", COPY) not in check_findings(here)


def _hand_edit(here: World, record_id: str, **change: Any) -> None:
    rel = file_of(record_id)
    write(here.root, rel, {**kept(here, rel), **change})


@pytest.mark.parametrize(
    "broken",
    [
        "skeleton point replacing",
        "replacing itself",
        "replacing a variation's point",
        "two replacing one point",
        "written after the fold-in",
        "naming another product's variation",
        "naming a kind the location holds none of",
    ],
)
def test_the_check_finds_a_shaping_broken_by_hand(here: World, broken: str) -> None:
    skeleton = point(here, "how-fast")
    tried = variation(here, "cargo-bike")
    own = point(here, "parts", "--variation", tried)
    replacing = point(here, "faster", "--variation", tried, "--replaces", skeleton)
    reference = f"[shaping-point:{skeleton}]"
    label = "replaces"
    if broken == "skeleton point replacing":
        _hand_edit(here, point(here, "lone"), replaces=reference)
    elif broken == "replacing itself":
        _hand_edit(here, replacing, replaces=f"[shaping-point:{replacing}]")
    elif broken == "replacing a variation's point":
        _hand_edit(here, replacing, replaces=f"[shaping-point:{own}]")
    elif broken == "two replacing one point":
        _hand_edit(here, own, replaces=reference)
    elif broken == "written after the fold-in":
        label = "ended"
        ok(here, "shaping_variation_fold_in", tried, "--why", "Chosen.", DECIDED)
        late = point(here, "late")
        _hand_edit(here, late, variations=[f"[variation:{tried}]"])
    elif broken == "naming another product's variation":
        label = "product"
        pd.started(here, "cargo")
        other = variation(here, "trailer", product="cargo")
        _hand_edit(here, own, variations=[f"[variation:{other}]"])
    else:
        label = "refers"
        _hand_edit(here, own, explorations=[f"[exploration:{PRODUCT}--ex-001-streak-apps]"])

    assert label in {found for found, _ in errors(here)}
