"""product-development's commands for a principle (DEC-002 points 1, 3, 5 to 7 and 10): a person
records the location, starts a principle with its origin, edits it, gives a verdict on a study, and
sees it back through `show` and `status`; and each command's refusals, which write nothing."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.product_development_world import (
    CONFIG,
    EVIDENCE,
    NUMBERING,
    PERSON,
    PRINCIPLES,
    WORDS,
    World,
    read,
    study,
    world,
    write,
)

FIRST = "habits-lab--pri-001"
FIRST_FILE = f"{PRINCIPLES}/{FIRST}.yaml"
FIRST_RESEARCH = f"{PRINCIPLES}/{FIRST}.research.yaml"


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return world(tmp_path, monkeypatch)


def snapshot(root: Path) -> dict[str, bytes]:
    """Every file of the project but the installed capabilities', with its bytes."""
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file() and "schemas" not in path.parts
    }


# --- the location -------------------------------------------------------------------------------


def test_set_location_records_the_folder_the_principles_go_in(here: World) -> None:
    done = here.run("set_location", "docs/product")
    assert done.code == 0, done.err
    assert here.read(CONFIG)["location"] == "docs/product"
    here.first_principle()
    assert (here.root / "docs/product/principles" / f"{FIRST}.yaml").is_file()
    assert not (here.root / "product-development").exists()


@pytest.mark.parametrize("path", [".pkit/product", "../elsewhere", ".hidden/product", "/abs"])
def test_set_location_refuses_a_folder_the_rules_refuse(here: World, path: str) -> None:
    done = here.run("set_location", path)
    assert done.code == 1
    assert "cannot hold the principles and products" in done.err
    assert not (here.root / CONFIG).exists()


def test_set_location_refuses_while_the_location_in_use_holds_principles(here: World) -> None:
    here.first_principle()
    before = snapshot(here.root)
    done = here.run("set_location", "docs/product")
    assert done.code == 1
    assert "move the folder" in done.err
    assert snapshot(here.root) == before


# --- starting a principle -----------------------------------------------------------------------


def test_the_first_principle_records_the_location_and_its_origin_and_starts_principles(
    here: World,
) -> None:
    done = here.run("new_principle", *WORDS, "--origin", "habits-lab")
    assert done.code == 0, done.err
    assert FIRST in done.out
    assert here.read(CONFIG) == {
        "pkit_schema": "product-development:config",
        "schema_version": 1,
        "location": "product-development",
        "origin": "habits-lab",
    }
    principle = here.read(FIRST_FILE)
    assert principle["pkit_schema"] == "product-development:principle"
    assert principle["id"] == FIRST
    assert principle["statement"].startswith("People keep a habit going")
    assert here.read(EVIDENCE) == {"schema_version": 1, "records": []}
    assert here.read(NUMBERING)["highest"] == {"habits-lab--pri": 1}


def test_the_next_principle_takes_the_next_number_and_the_recorded_origin(here: World) -> None:
    here.first_principle()
    done = here.run("new_principle", *WORDS)
    assert done.code == 0, done.err
    assert here.read(f"{PRINCIPLES}/habits-lab--pri-002.yaml")["id"] == "habits-lab--pri-002"
    assert here.read(NUMBERING)["highest"] == {"habits-lab--pri": 2}


def test_the_first_principle_without_an_origin_is_refused(here: World) -> None:
    done = here.run("new_principle", *WORDS)
    assert done.code == 1
    assert "--origin" in done.err
    assert not (here.root / "product-development").exists()
    assert not (here.root / CONFIG).exists()


@pytest.mark.parametrize("origin", ["Habits", "habits--lab", "1habits", "habits_lab"])
def test_an_origin_not_of_the_id_form_is_refused(here: World, origin: str) -> None:
    done = here.run("new_principle", *WORDS, "--origin", origin)
    assert done.code == 1
    assert "lower-case words" in done.err
    assert not (here.root / CONFIG).exists()


def test_another_origin_than_the_recorded_one_is_refused(here: World) -> None:
    here.first_principle()
    before = snapshot(here.root)
    done = here.run("new_principle", *WORDS, "--origin", "other-lab")
    assert done.code == 1
    assert "recorded as `habits-lab`" in done.err
    assert snapshot(here.root) == before


def test_a_principle_without_a_mechanism_is_refused_before_anything_is_written(
    here: World,
) -> None:
    with pytest.raises(SystemExit):
        here.run("new_principle", *WORDS[:6], "--origin", "habits-lab")
    assert not (here.root / "product-development").exists()


def test_a_field_given_with_no_words_is_refused(here: World) -> None:
    done = here.run("new_principle", *WORDS, "--in-full", "  ", "--origin", "habits-lab")
    assert done.code == 1
    assert "no words" in done.err


def test_a_default_folder_holding_files_of_another_kind_is_refused(here: World) -> None:
    write(here.root, "product-development/notes.yaml", {"a": 1})
    done = here.run("new_principle", *WORDS, "--origin", "habits-lab")
    assert done.code == 1
    assert "a file of another kind" in done.err
    assert "set-location" in done.err


# --- editing it ---------------------------------------------------------------------------------


def test_edit_changes_the_words_given_and_keeps_the_id(here: World) -> None:
    here.first_principle()
    done = here.run("edit_principle", FIRST, "--where-it-holds", "Daily habits chosen freely.")
    assert done.code == 0, done.err
    principle = here.read(FIRST_FILE)
    assert principle["id"] == FIRST
    assert principle["where-it-holds"] == "Daily habits chosen freely."
    assert principle["title"] == "A missed day keeps progress"


def test_edit_clears_a_field_a_principle_may_leave_out(here: World) -> None:
    here.first_principle()
    here.run("edit_principle", FIRST, "--in-full", "Stated in full.")
    done = here.run("edit_principle", FIRST, "--clear", "in-full")
    assert done.code == 0, done.err
    assert "in-full" not in here.read(FIRST_FILE)


def test_edit_that_changes_nothing_writes_nothing(here: World) -> None:
    here.first_principle()
    before = snapshot(here.root)
    done = here.run("edit_principle", FIRST, "--field", "psychology of habits")
    assert done.code == 0, done.err
    assert "nothing changed" in done.out
    assert snapshot(here.root) == before


def test_edit_of_a_principle_the_location_does_not_hold_is_refused(here: World) -> None:
    here.first_principle()
    done = here.run("edit_principle", "habits-lab--pri-009", "--title", "Other")
    assert done.code == 1
    assert "holds no principle `habits-lab--pri-009`" in done.err


def test_edit_with_nothing_to_change_is_refused(here: World) -> None:
    here.first_principle()
    done = here.run("edit_principle", FIRST)
    assert done.code == 1
    assert "give a field to change" in done.err


# --- a verdict on a study -----------------------------------------------------------------------


def test_a_verdict_is_recorded_with_who_when_and_the_fingerprint_of_what_it_judged(
    here: World,
) -> None:
    here.first_principle()
    study(here.root, "streak-study")
    done = here.run("judge_study", FIRST, "streak-study", "applies", "--person-decided")
    assert done.code == 0, done.err
    research = here.read(FIRST_RESEARCH)
    assert research["principle"] == f"[principle:{FIRST}]"
    [entry] = research["studies"]
    assert entry["study"] == "streak-study"
    assert entry["verdict"] == "applies"
    assert entry["by"] == PERSON
    assert str(entry["on"]) == "2026-12-11"
    assert entry["judged"]["form"] == 1
    assert len(entry["judged"]["sha256"]) == 64


def test_a_verdict_off_a_terminal_without_the_persons_word_asks_and_writes_nothing(
    here: World,
) -> None:
    here.first_principle()
    study(here.root, "streak-study")
    before = snapshot(here.root)
    done = here.run("judge_study", FIRST, "streak-study", "applies")
    assert done.code == 3
    assert "Record that the study `streak-study` applies to the principle" in done.out
    assert snapshot(here.root) == before


def test_a_verdict_at_a_terminal_is_asked_and_a_no_writes_nothing(here: World) -> None:
    here.first_principle()
    study(here.root, "streak-study")
    before = snapshot(here.root)
    done = here.run(
        "judge_study", FIRST, "streak-study", "goes-against", terminal=True, answers=[False]
    )
    assert done.code == 1
    assert done.asked
    assert snapshot(here.root) == before
    done = here.run(
        "judge_study", FIRST, "streak-study", "goes-against", terminal=True, answers=[True]
    )
    assert done.code == 0, done.err
    assert here.read(FIRST_RESEARCH)["studies"][0]["verdict"] == "goes-against"


def test_a_verdict_given_again_replaces_the_studys_earlier_one(here: World) -> None:
    here.first_principle()
    study(here.root, "streak-study")
    study(here.root, "lapse-survey")
    here.run("judge_study", FIRST, "streak-study", "applies", "--person-decided")
    here.run("judge_study", FIRST, "lapse-survey", "applies", "--person-decided")
    done = here.run("judge_study", FIRST, "streak-study", "does-not-apply", "--person-decided")
    assert done.code == 0, done.err
    studies = here.read(FIRST_RESEARCH)["studies"]
    assert [(s["study"], s["verdict"]) for s in studies] == [
        ("streak-study", "does-not-apply"),
        ("lapse-survey", "applies"),
    ]


def test_a_verdict_on_a_study_the_evidence_file_does_not_hold_is_refused(here: World) -> None:
    here.first_principle()
    before = snapshot(here.root)
    done = here.run("judge_study", FIRST, "no-such-study", "applies", "--person-decided")
    assert done.code == 1
    assert "holds no study `no-such-study`" in done.err
    assert "pkit evidence add" in done.err
    assert snapshot(here.root) == before


def test_a_verdict_on_a_principle_the_location_does_not_hold_is_refused(here: World) -> None:
    here.first_principle()
    study(here.root, "streak-study")
    done = here.run(
        "judge_study", "habits-lab--pri-004", "streak-study", "applies", "--person-decided"
    )
    assert done.code == 1
    assert "holds no principle `habits-lab--pri-004`" in done.err


def test_a_verdict_with_nobody_git_names_is_refused(here: World) -> None:
    here.first_principle()
    study(here.root, "streak-study")
    done = here.run("judge_study", FIRST, "streak-study", "applies", "--person-decided", who=None)
    assert done.code == 1
    assert "git names nobody" in done.err
    assert not (here.root / FIRST_RESEARCH).exists()


# --- seeing it back -----------------------------------------------------------------------------


def test_show_gives_the_principle_its_support_and_each_study_with_its_verdict(here: World) -> None:
    here.first_principle()
    shown = here.run("show", FIRST)
    assert shown.code == 0, shown.err
    assert "support: assumed" in shown.out
    assert "studies: none yet" in shown.out
    study(here.root, "streak-study")
    study(here.root, "lapse-survey")
    here.run("judge_study", FIRST, "streak-study", "applies", "--person-decided")
    here.run("judge_study", FIRST, "lapse-survey", "goes-against", "--person-decided")
    shown = here.run("show", FIRST)
    assert shown.code == 0, shown.err
    assert "A missed day keeps progress" in shown.out
    assert "support: researched; 1 study found to go against it" in shown.out
    assert f"streak-study  applies  ({PERSON}, 2026-12-11)" in shown.out
    assert "lapse-survey  goes-against" in shown.out


def test_a_verdict_given_on_an_earlier_version_counts_for_nothing_until_given_again(
    here: World,
) -> None:
    here.first_principle()
    study(here.root, "streak-study")
    here.run("judge_study", FIRST, "streak-study", "applies", "--person-decided")
    edited = here.run("edit_principle", FIRST, "--statement", "People keep habits that forgive.")
    assert "count for nothing until" in edited.out
    shown = here.run("show", FIRST)
    assert "support: assumed; 1 verdict given on an earlier version" in shown.out
    assert "given on an earlier version of the principle" in shown.out
    here.run("judge_study", FIRST, "streak-study", "applies", "--person-decided")
    assert "support: researched" in here.run("show", FIRST).out


def test_a_change_of_layout_alone_leaves_a_verdict_counting(here: World) -> None:
    here.first_principle()
    study(here.root, "streak-study")
    here.run("judge_study", FIRST, "streak-study", "applies", "--person-decided")
    principle = read(here.root, FIRST_FILE)
    reordered = dict(reversed(list(principle.items())))
    write(here.root, FIRST_FILE, reordered)
    assert "support: researched" in here.run("show", FIRST).out


def test_show_of_a_principle_the_location_does_not_hold_is_refused(here: World) -> None:
    done = here.run("show", FIRST)
    assert done.code == 1
    assert f"holds no principle `{FIRST}`" in done.err


def test_status_lists_each_principle_with_its_support(here: World) -> None:
    assert "No principles yet" in here.run("status").out
    here.first_principle()
    here.run("new_principle", *WORDS[:1], "Streaks", *WORDS[2:])
    study(here.root, "streak-study")
    here.run("judge_study", FIRST, "streak-study", "applies", "--person-decided")
    done = here.run("status")
    assert done.code == 0, done.err
    lines = done.out.splitlines()
    assert lines[0] == "Principles in `product-development/` (recorded):"
    assert lines[1].split()[:2] == [FIRST, "researched"]
    assert lines[2].split()[:2] == ["habits-lab--pri-002", "assumed"]
