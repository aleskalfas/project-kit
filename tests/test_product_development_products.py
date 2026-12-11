"""product-development's commands for a product (DEC-002 points 3, 6 to 8 and 10): a person starts a
product with its folder and evidence file, states its intended experience and the factors and
principles it answers, adds and edits its qualities and factors, gives a verdict on a factor's
study, and sees them back through `show` and `status`; and each command's refusals, which write
nothing, a reference into another product among them."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load
from tests.product_development_world import (
    LOCATION,
    PERSON,
    World,
    read,
    study,
    world,
    write,
)

(checks,) = load("product-development", "checks")

PRODUCT = "habit-app"
FOLDER = f"{LOCATION}/products/{PRODUCT}"
EVIDENCE = f"{FOLDER}/evidence.yaml"
EXPERIENCE = f"{PRODUCT}--experience"
EXPERIENCE_FILE = f"{FOLDER}/{EXPERIENCE}.yaml"
FACTOR = f"{PRODUCT}--fa-001"
FACTOR_FILE = f"{FOLDER}/{FACTOR}.yaml"
FACTOR_RESEARCH = f"{FOLDER}/{FACTOR}.research.yaml"
QUALITY = f"{PRODUCT}--qu-001"
QUALITY_FILE = f"{FOLDER}/{QUALITY}.yaml"
PRINCIPLE = "habits-lab--pri-001"

#: A factor's words, as the tests give them.
FACTOR_WORDS = (
    "--title",
    "Phones nudge less",
    "--statement",
    "People silence more of their phones' notifications than they did.",
    "--kind",
    "shift",
)

#: An intended experience's words, as the tests give them.
EXPERIENCE_WORDS = (
    "--intended",
    "People feel a habit they chose is theirs.",
    "--interaction",
    "Opening the app shows what they built before anything they missed.",
)

#: A quality's words, as the tests give them.
QUALITY_WORDS = ("--title", "forgiving", "--statement", "A missed day costs nothing built.")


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


def ok(here: World, command: str, *argv: str) -> str:
    """Run a command that must succeed, and return what it printed."""
    done = here.run(command, *argv)
    assert done.code == 0, done.err
    return done.out


def kept(here: World, rel: str) -> Any:
    """The file `rel`'s YAML, which the commands must have written."""
    assert (here.root / rel).is_file(), f"`{rel}` was not written"
    return read(here.root, rel)


def started(here: World, product: str = PRODUCT) -> None:
    ok(here, "new_product", product)


def with_factor(here: World) -> None:
    started(here)
    ok(here, "new_factor", PRODUCT, *FACTOR_WORDS)


def with_experience(here: World) -> None:
    started(here)
    with_experience_on(here)


def with_experience_on(here: World) -> None:
    """Add a factor and a principle to the product already started, and state its experience."""
    ok(here, "new_factor", PRODUCT, *FACTOR_WORDS)
    here.first_principle()
    ok(here, "state_experience", PRODUCT, *EXPERIENCE_WORDS, "--answers", FACTOR, PRINCIPLE)


def factor_study(here: World, slug: str) -> None:
    """Add a study to the product's evidence file, as `pkit evidence add` would."""
    held = kept(here, EVIDENCE)
    held["records"].append(
        {
            "id": slug,
            "source_url": f"https://example.org/{slug}",
            "fetched_at": "2026-12-01",
            "excerpt": "Most people silenced the notifications of at least half their apps.",
        }
    )
    write(here.root, EVIDENCE, held)


def check_findings(here: World) -> list[tuple[str, str]]:
    """The check's findings on the project, as each one's label and place."""
    return [(f.label, f.location) for f in checks.check(here.root).findings]


# --- starting a product -------------------------------------------------------------------------


def test_new_product_starts_its_folder_with_its_evidence_file_and_records_the_location(
    here: World,
) -> None:
    out = ok(here, "new_product", PRODUCT)
    assert f"`{FOLDER}/`" in out
    assert "id is fixed" in out
    assert kept(here, EVIDENCE) == {"schema_version": 1, "records": []}
    assert kept(here, ".pkit/capabilities/product-development/project/config.yaml")["location"] == (
        LOCATION
    )
    assert check_findings(here) == []


@pytest.mark.parametrize("product", ["Habit-App", "habit--app", "1habit", "habit_app"])
def test_new_product_refuses_an_id_not_of_the_id_form(here: World, product: str) -> None:
    done = here.run("new_product", product)
    assert done.code == 1
    assert "lower-case words" in done.err
    assert not (here.root / LOCATION).exists()


def test_new_product_refuses_a_product_already_started(here: World) -> None:
    started(here)
    before = snapshot(here.root)
    done = here.run("new_product", PRODUCT)
    assert done.code == 1
    assert "exists already" in done.err
    assert snapshot(here.root) == before


# --- factors ------------------------------------------------------------------------------------


def test_new_factor_gives_the_products_next_number_in_its_folder(here: World) -> None:
    started(here)
    out = ok(here, "new_factor", PRODUCT, *FACTOR_WORDS)
    assert FACTOR in out
    factor = kept(here, FACTOR_FILE)
    assert factor["pkit_schema"] == "product-development:factor"
    assert factor["id"] == FACTOR
    assert factor["kind"] == "shift"
    ok(here, "new_factor", PRODUCT, *FACTOR_WORDS)
    assert kept(here, f"{FOLDER}/{PRODUCT}--fa-002.yaml")["id"] == f"{PRODUCT}--fa-002"
    assert kept(here, f"{LOCATION}/numbering.yaml")["highest"] == {f"{PRODUCT}--fa": 2}


def test_new_factor_for_a_product_the_location_does_not_hold_is_refused(here: World) -> None:
    started(here)
    before = snapshot(here.root)
    done = here.run("new_factor", "cafe", *FACTOR_WORDS)
    assert done.code == 1
    assert "holds no product `cafe`" in done.err
    assert snapshot(here.root) == before


def test_new_factor_of_a_kind_it_does_not_know_is_refused(here: World) -> None:
    started(here)
    with pytest.raises(SystemExit):
        here.run("new_factor", PRODUCT, *FACTOR_WORDS[:4], "--kind", "trend")
    assert not (here.root / FACTOR_FILE).exists()


def test_edit_factor_changes_its_words_and_names_the_verdicts_that_stop_counting(
    here: World,
) -> None:
    with_factor(here)
    factor_study(here, "notification-survey")
    ok(here, "judge_study", FACTOR, "notification-survey", "applies", "--person-decided")
    out = ok(here, "edit_factor", FACTOR, "--kind", "condition")
    assert kept(here, FACTOR_FILE)["kind"] == "condition"
    assert kept(here, FACTOR_FILE)["id"] == FACTOR
    assert "`notification-survey`" in out
    assert "count for nothing" in out
    assert "support: assumed; 1 verdict given on an earlier version" in ok(here, "show", FACTOR)


def test_edit_factor_that_changes_nothing_writes_nothing(here: World) -> None:
    with_factor(here)
    before = snapshot(here.root)
    assert "nothing changed" in ok(here, "edit_factor", FACTOR, "--kind", "shift")
    assert snapshot(here.root) == before


def test_edit_factor_of_a_factor_the_location_does_not_hold_is_refused(here: World) -> None:
    with_factor(here)
    done = here.run("edit_factor", f"{PRODUCT}--fa-009", "--title", "Other")
    assert done.code == 1
    assert f"holds no factor `{PRODUCT}--fa-009`" in done.err


# --- a verdict on a factor's study --------------------------------------------------------------


def test_a_verdict_on_a_factors_study_is_kept_in_its_research_file_beside_it(here: World) -> None:
    with_factor(here)
    factor_study(here, "notification-survey")
    done = here.run("judge_study", FACTOR, "notification-survey", "applies")
    assert done.code == 3
    assert "applies to the factor" in done.out
    assert not (here.root / FACTOR_RESEARCH).exists()
    ok(here, "judge_study", FACTOR, "notification-survey", "applies", "--person-decided")
    research = kept(here, FACTOR_RESEARCH)
    assert research["pkit_schema"] == "product-development:research"
    assert research["factor"] == f"[factor:{FACTOR}]"
    assert "principle" not in research
    [entry] = research["studies"]
    assert (entry["study"], entry["verdict"], entry["by"]) == (
        "notification-survey",
        "applies",
        PERSON,
    )
    assert len(entry["judged"]["sha256"]) == 64
    assert check_findings(here) == []


def test_a_verdict_on_a_study_only_the_principles_evidence_holds_is_refused(here: World) -> None:
    with_factor(here)
    here.first_principle()
    study(here.root, "streak-study")
    before = snapshot(here.root)
    done = here.run("judge_study", FACTOR, "streak-study", "applies", "--person-decided")
    assert done.code == 1
    assert f"`{EVIDENCE}` holds no study `streak-study`" in done.err
    assert snapshot(here.root) == before


# --- the intended experience --------------------------------------------------------------------


def test_state_experience_writes_it_with_what_it_answers_and_their_fingerprints(
    here: World,
) -> None:
    with_experience(here)
    experience = kept(here, EXPERIENCE_FILE)
    assert experience["pkit_schema"] == "product-development:experience"
    assert experience["id"] == EXPERIENCE
    assert experience["intended"] == "People feel a habit they chose is theirs."
    assert experience["factors"] == [f"[factor:{FACTOR}]"]
    assert experience["principles"] == [f"[principle:{PRINCIPLE}]"]
    assert sorted(experience["rests-on"]) == [FACTOR, PRINCIPLE]
    assert check_findings(here) == []


def test_state_experience_again_replaces_the_fields_given_and_keeps_the_rest(here: World) -> None:
    with_experience(here)
    ok(here, "state_experience", PRODUCT, "--interaction", "A missed day asks only one step.")
    experience = kept(here, EXPERIENCE_FILE)
    assert experience["interaction"] == "A missed day asks only one step."
    assert experience["intended"] == "People feel a habit they chose is theirs."
    assert experience["factors"] == [f"[factor:{FACTOR}]"]
    ok(here, "state_experience", PRODUCT, "--answers")
    experience = kept(here, EXPERIENCE_FILE)
    assert "factors" not in experience
    assert "rests-on" not in experience


def test_state_experience_that_changes_nothing_writes_nothing(here: World) -> None:
    with_experience(here)
    before = snapshot(here.root)
    done = here.run("state_experience", PRODUCT, "--answers", PRINCIPLE, FACTOR)
    assert done.code == 0, done.err
    assert "nothing changed" in done.out
    assert snapshot(here.root) == before


def test_the_first_statement_without_both_texts_is_refused(here: World) -> None:
    started(here)
    done = here.run("state_experience", PRODUCT, *EXPERIENCE_WORDS[:2])
    assert done.code == 1
    assert "states no intended experience yet: give `--interaction`" in done.err
    assert not (here.root / EXPERIENCE_FILE).exists()


def test_state_experience_answering_an_id_the_location_does_not_hold_is_refused(
    here: World,
) -> None:
    started(here)
    done = here.run("state_experience", PRODUCT, *EXPERIENCE_WORDS, "--answers", FACTOR)
    assert done.code == 1
    assert f"holds no factor `{FACTOR}`" in done.err
    assert not (here.root / EXPERIENCE_FILE).exists()


def test_state_experience_answering_a_factor_of_another_product_is_refused(here: World) -> None:
    with_factor(here)
    started(here, "cafe")
    ok(here, "new_factor", "cafe", *FACTOR_WORDS)
    before = snapshot(here.root)
    done = here.run("state_experience", PRODUCT, *EXPERIENCE_WORDS, "--answers", "cafe--fa-001")
    assert done.code == 1
    assert "a record of the product `cafe`" in done.err
    assert snapshot(here.root) == before


def test_a_reference_into_another_product_written_by_hand_is_an_error_of_the_check(
    here: World,
) -> None:
    with_experience(here)
    started(here, "cafe")
    ok(here, "new_factor", "cafe", *FACTOR_WORDS)
    experience = kept(here, EXPERIENCE_FILE)
    experience["factors"] = ["[factor:cafe--fa-001]"]
    write(here.root, EXPERIENCE_FILE, experience)
    assert check_findings(here) == [("product", f"{EXPERIENCE_FILE}#/factors/0")]


def test_a_products_record_moved_into_another_products_folder_is_an_error_of_the_check(
    here: World,
) -> None:
    with_factor(here)
    started(here, "cafe")
    moved = f"{LOCATION}/products/cafe/{FACTOR}.yaml"
    kept(here, FACTOR_FILE)
    (here.root / FACTOR_FILE).rename(here.root / moved)
    assert check_findings(here) == [("product", moved)]


# --- qualities ----------------------------------------------------------------------------------


def test_new_quality_rests_on_the_intended_experience_as_it_stands(here: World) -> None:
    with_experience(here)
    out = ok(here, "new_quality", PRODUCT, *QUALITY_WORDS)
    assert QUALITY in out
    quality = kept(here, QUALITY_FILE)
    assert quality["pkit_schema"] == "product-development:quality"
    assert quality["title"] == "forgiving"
    assert list(quality["rests-on"]) == [EXPERIENCE]
    assert check_findings(here) == []


def test_new_quality_before_the_experience_is_stated_is_refused(here: World) -> None:
    started(here)
    before = snapshot(here.root)
    done = here.run("new_quality", PRODUCT, *QUALITY_WORDS)
    assert done.code == 1
    assert "states no intended experience yet" in done.err
    assert snapshot(here.root) == before


def test_edit_quality_changes_its_words_and_takes_the_experience_again(here: World) -> None:
    with_experience(here)
    ok(here, "new_quality", PRODUCT, *QUALITY_WORDS)
    taken = kept(here, QUALITY_FILE)["rests-on"][EXPERIENCE]
    ok(here, "state_experience", PRODUCT, "--intended", "People keep a habit they chose.")
    assert kept(here, QUALITY_FILE)["rests-on"][EXPERIENCE] == taken
    ok(here, "edit_quality", QUALITY, "--title", "gentle")
    quality = kept(here, QUALITY_FILE)
    assert quality["title"] == "gentle"
    assert quality["rests-on"][EXPERIENCE] != taken


def test_edit_quality_with_nothing_to_change_is_refused(here: World) -> None:
    with_experience(here)
    ok(here, "new_quality", PRODUCT, *QUALITY_WORDS)
    done = here.run("edit_quality", QUALITY)
    assert done.code == 1
    assert "give a field to change" in done.err


# --- seeing them back ---------------------------------------------------------------------------


def test_show_gives_a_product_with_its_experience_qualities_and_factors(here: World) -> None:
    started(here)
    shown = ok(here, "show", PRODUCT)
    assert f"no intended experience yet: `pkit product state-experience {PRODUCT}`" in shown
    assert "qualities: none yet" in shown
    assert "factors: none yet" in shown
    with_experience_on(here)
    ok(here, "new_quality", PRODUCT, *QUALITY_WORDS)
    shown = ok(here, "show", PRODUCT)
    assert "intended: People feel a habit they chose is theirs." in shown
    assert f"{FACTOR}  Phones nudge less" in shown
    assert f"{QUALITY}  forgiving" in shown
    lines = shown.splitlines()
    factor_line = next(line for line in lines if line.split()[:2] == [FACTOR, "assumed"])
    assert "Phones nudge less" in factor_line
    assert f"folder: {FOLDER}" in shown


def test_show_gives_a_factor_with_its_support_and_studies(here: World) -> None:
    with_factor(here)
    shown = ok(here, "show", FACTOR)
    assert "support: assumed" in shown
    assert "kind: shift" in shown
    assert "studies: none yet" in shown
    factor_study(here, "notification-survey")
    ok(here, "judge_study", FACTOR, "notification-survey", "applies", "--person-decided")
    shown = ok(here, "show", FACTOR)
    assert "support: researched" in shown
    assert f"notification-survey  applies  ({PERSON}, 2026-12-11)" in shown
    assert f"file: {FACTOR_FILE}" in shown


def test_show_gives_the_experience_and_a_quality(here: World) -> None:
    with_experience(here)
    ok(here, "new_quality", PRODUCT, *QUALITY_WORDS)
    shown = ok(here, "show", EXPERIENCE)
    assert "the interaction: Opening the app shows what they built" in shown
    assert f"{FACTOR}  Phones nudge less" in shown
    assert f"{PRINCIPLE}  A missed day keeps progress" in shown
    shown = ok(here, "show", QUALITY)
    assert "forgiving" in shown
    assert "in one sentence: A missed day costs nothing built." in shown


def test_show_of_a_product_the_location_does_not_hold_is_refused(here: World) -> None:
    started(here)
    done = here.run("show", "cafe")
    assert done.code == 1
    assert "holds no record or product `cafe`" in done.err


def test_status_lists_each_product_and_each_factor_with_its_support(here: World) -> None:
    assert "No products yet" in ok(here, "status")
    with_experience(here)
    ok(here, "new_quality", PRODUCT, *QUALITY_WORDS)
    factor_study(here, "notification-survey")
    ok(here, "judge_study", FACTOR, "notification-survey", "goes-against", "--person-decided")
    lines = ok(here, "status").splitlines()
    at = lines.index(f"Products in `{LOCATION}/`:")
    assert lines[at + 1].split()[0] == PRODUCT
    assert "intended experience stated; 1 quality; 1 factor" in lines[at + 1]
    assert lines[at + 2].split()[:2] == [FACTOR, "assumed"]
    assert "1 study found to go against it" in lines[at + 2]
