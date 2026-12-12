"""product-development's commands for a product's principle uses and product choices (DEC-001
points 3 and 6; DEC-002 points 4, 6, 7 and 9): a person argues that a principle works in a product,
its findings file starting empty beside the argument, and records each product choice with the
principle uses, qualities and factors it rests on, each on their word; the choices that act through
a principle use are worked out, never written; `show` and `status` give them back; and each
command's refusals, which write nothing, a reference into another product or to an id the location
does not hold among them, with the check's findings on what a hand edit breaks."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.product_development_world import (
    DAY,
    DECIDED,
    EXPERIENCE,
    FACTOR,
    FACTOR_WORDS,
    FOLDER,
    LATER,
    LOCATION,
    NUMBERING,
    OTHER,
    PERSON,
    PRINCIPLE,
    PRODUCT,
    QUALITY,
    QUALITY_WORDS,
    World,
    check_findings,
    judged_by,
    kept,
    ok,
    snapshot,
    started,
    study,
    with_experience,
    world,
    write,
)

USE = f"{PRODUCT}--pu-001"
USE_FILE = f"{FOLDER}/{USE}.yaml"
USE_FINDINGS = f"{FOLDER}/{USE}.findings.yaml"
CHOICE = f"{PRODUCT}--ch-001"
CHOICE_FILE = f"{FOLDER}/{CHOICE}.yaml"

#: The principle's title, as the tests give it.
PRINCIPLE_TITLE = "A missed day keeps progress"

#: A principle use's argument, as the tests give it.
MECHANISM = "Opening on progress kept through a missed day keeps the effort in view."
OUTCOME = "People who miss a day open the app the next day."
USE_WORDS = ("--principle", PRINCIPLE, "--mechanism", MECHANISM, "--outcome", OUTCOME)

#: A product choice's words, as the tests give them.
CHOICE_WORDS = (
    "--title",
    "Progress first",
    "--statement",
    "The home screen shows the days kept before the days missed.",
)


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return world(tmp_path, monkeypatch)


def argued(here: World) -> None:
    """A product with its factor, a principle, its intended experience and a principle use."""
    with_experience(here)
    ok(here, "new_principle_use", PRODUCT, *USE_WORDS, DECIDED)


def chosen(here: World) -> None:
    """`argued`, with a quality and a product choice resting on the principle use and quality."""
    argued(here)
    ok(here, "new_quality", PRODUCT, *QUALITY_WORDS)
    ok(here, "new_choice", PRODUCT, *CHOICE_WORDS, "--rests-on", USE, QUALITY, DECIDED)


def principle_study(here: World, verdict: str) -> None:
    """A study of the principle, with the person's `verdict` on it."""
    study(here.root, "streak-study")
    ok(here, "judge_study", PRINCIPLE, "streak-study", verdict, DECIDED)


# --- a principle use ----------------------------------------------------------------------------


def test_new_principle_use_writes_its_argument_and_starts_its_findings_file_empty(
    here: World,
) -> None:
    with_experience(here)
    out = ok(here, "new_principle_use", PRODUCT, *USE_WORDS, DECIDED)
    assert USE in out
    use = kept(here, USE_FILE)
    assert use["pkit_schema"] == "product-development:principle-use"
    assert use["id"] == USE
    assert use["principle"] == f"[principle:{PRINCIPLE}]"
    assert (use["mechanism"], use["outcome"]) == (MECHANISM, OUTCOME)
    assert sorted(use["rests-on"]) == [EXPERIENCE, PRINCIPLE]
    assert judged_by(use) == (PERSON, DAY.isoformat())
    assert kept(here, USE_FINDINGS) == {
        "pkit_schema": "product-development:findings",
        "schema_version": 1,
        "principle-use": f"[principle-use:{USE}]",
        "experiments": [],
    }
    assert kept(here, NUMBERING)["highest"][f"{PRODUCT}--pu"] == 1
    assert check_findings(here) == []


def test_new_principle_use_off_a_terminal_without_the_persons_word_asks_and_writes_nothing(
    here: World,
) -> None:
    with_experience(here)
    before = snapshot(here.root)
    done = here.run("new_principle_use", PRODUCT, *USE_WORDS)
    assert done.code == 3
    assert (
        f"Record that the principle `{PRINCIPLE}`, {PRINCIPLE_TITLE}, works in the product "
        f"`{PRODUCT}` as the principle use `{USE}` argues" in done.out
    )
    assert f'the outcome expected "{OUTCOME}"' in done.out
    assert snapshot(here.root) == before


def test_new_principle_use_at_a_terminal_takes_the_persons_answer(here: World) -> None:
    with_experience(here)
    before = snapshot(here.root)
    done = here.run("new_principle_use", PRODUCT, *USE_WORDS, terminal=True, answers=[False])
    assert done.code == 1
    assert "you answered no" in done.err
    assert snapshot(here.root) == before
    done = here.run(
        "new_principle_use", PRODUCT, *USE_WORDS, terminal=True, answers=[True], who=OTHER
    )
    assert done.code == 0, done.err
    assert len(done.asked) == 1
    assert judged_by(kept(here, USE_FILE)) == (OTHER, DAY.isoformat())


def test_new_principle_use_before_the_experience_is_stated_is_refused(here: World) -> None:
    started(here)
    here.first_principle()
    before = snapshot(here.root)
    done = here.run("new_principle_use", PRODUCT, *USE_WORDS, DECIDED)
    assert done.code == 1
    assert "states no intended experience yet, and a principle use's argument rests on it" in (
        done.err
    )
    assert snapshot(here.root) == before


@pytest.mark.parametrize(
    ("principle", "said"),
    [
        ("habits-lab--pri-009", "holds no principle `habits-lab--pri-009`"),
        (FACTOR, f"holds no principle `{FACTOR}`"),
    ],
)
def test_new_principle_use_of_a_principle_the_location_does_not_hold_is_refused(
    here: World, principle: str, said: str
) -> None:
    with_experience(here)
    before = snapshot(here.root)
    done = here.run(
        "new_principle_use",
        PRODUCT,
        "--principle",
        principle,
        "--mechanism",
        MECHANISM,
        "--outcome",
        OUTCOME,
        DECIDED,
    )
    assert done.code == 1
    assert said in done.err
    assert snapshot(here.root) == before


def test_new_principle_use_for_a_product_the_location_does_not_hold_is_refused(
    here: World,
) -> None:
    with_experience(here)
    before = snapshot(here.root)
    done = here.run("new_principle_use", "cafe", *USE_WORDS, DECIDED)
    assert done.code == 1
    assert "holds no product `cafe`" in done.err
    assert snapshot(here.root) == before


def test_edit_principle_use_off_a_terminal_without_the_persons_word_writes_nothing(
    here: World,
) -> None:
    argued(here)
    before = snapshot(here.root)
    done = here.run("edit_principle_use", USE, "--outcome", "People come back after a lapse.")
    assert done.code == 3
    assert (
        f'Record that the principle use `{USE}` now reads, the outcome expected "People come '
        f'back after a lapse."?' in done.out
    )
    assert snapshot(here.root) == before


def test_edit_principle_use_changes_its_argument_and_records_who_gave_it(here: World) -> None:
    argued(here)
    done = here.run(
        "edit_principle_use",
        USE,
        "--mechanism",
        "A kept record makes a lapse read as a pause.",
        DECIDED,
        who=OTHER,
        on=LATER,
    )
    assert done.code == 0, done.err
    use = kept(here, USE_FILE)
    assert use["mechanism"] == "A kept record makes a lapse read as a pause."
    assert use["outcome"] == OUTCOME
    assert use["principle"] == f"[principle:{PRINCIPLE}]"
    assert judged_by(use) == (OTHER, LATER.isoformat())
    assert check_findings(here) == []


def test_edit_principle_use_takes_again_what_it_rests_on(here: World) -> None:
    argued(here)
    taken = kept(here, USE_FILE)["rests-on"][PRINCIPLE]
    ok(here, "edit_principle", PRINCIPLE, "--title", "Progress outlasts a lapse")
    assert kept(here, USE_FILE)["rests-on"][PRINCIPLE] == taken
    ok(here, "edit_principle_use", USE, "--outcome", "People come back after a lapse.", DECIDED)
    assert kept(here, USE_FILE)["rests-on"][PRINCIPLE] != taken


def test_a_principle_uses_principle_never_changes(here: World) -> None:
    argued(here)
    with pytest.raises(SystemExit):
        here.run("edit_principle_use", USE, "--principle", "habits-lab--pri-002")


def test_edit_principle_use_that_changes_nothing_writes_nothing(here: World) -> None:
    argued(here)
    before = snapshot(here.root)
    assert "nothing changed" in ok(here, "edit_principle_use", USE, "--outcome", OUTCOME)
    assert snapshot(here.root) == before


def test_edit_principle_use_of_one_the_location_does_not_hold_is_refused(here: World) -> None:
    argued(here)
    done = here.run("edit_principle_use", f"{PRODUCT}--pu-009", "--outcome", OUTCOME, DECIDED)
    assert done.code == 1
    assert f"holds no principle use `{PRODUCT}--pu-009`" in done.err


# --- a product choice ---------------------------------------------------------------------------


def test_new_choice_writes_what_it_rests_on_with_their_fingerprints(here: World) -> None:
    chosen(here)
    choice = kept(here, CHOICE_FILE)
    assert choice["pkit_schema"] == "product-development:choice"
    assert choice["id"] == CHOICE
    assert choice["title"] == "Progress first"
    assert choice["principle-uses"] == [f"[principle-use:{USE}]"]
    assert choice["qualities"] == [f"[quality:{QUALITY}]"]
    assert "factors" not in choice
    assert sorted(choice["rests-on"]) == [USE, QUALITY]
    assert judged_by(choice) == (PERSON, DAY.isoformat())
    assert check_findings(here) == []


def test_new_choice_names_each_record_once_under_its_kind(here: World) -> None:
    argued(here)
    ok(here, "new_quality", PRODUCT, *QUALITY_WORDS)
    ok(
        here,
        "new_choice",
        PRODUCT,
        *CHOICE_WORDS,
        "--rests-on",
        QUALITY,
        USE,
        FACTOR,
        USE,
        DECIDED,
    )
    choice = kept(here, CHOICE_FILE)
    assert choice["principle-uses"] == [f"[principle-use:{USE}]"]
    assert choice["qualities"] == [f"[quality:{QUALITY}]"]
    assert choice["factors"] == [f"[factor:{FACTOR}]"]
    assert sorted(choice["rests-on"]) == [FACTOR, USE, QUALITY]


def test_new_choice_off_a_terminal_without_the_persons_word_asks_and_writes_nothing(
    here: World,
) -> None:
    argued(here)
    ok(here, "new_quality", PRODUCT, *QUALITY_WORDS)
    before = snapshot(here.root)
    done = here.run("new_choice", PRODUCT, *CHOICE_WORDS, "--rests-on", QUALITY, USE)
    assert done.code == 3
    assert (
        f"Record the product choice `{CHOICE}`, Progress first, of `{PRODUCT}`, resting on "
        f"`{USE}`, `{QUALITY}`?" in done.out
    )
    assert snapshot(here.root) == before


def test_adding_a_choice_leaves_the_argument_of_its_principle_use_as_it_was(here: World) -> None:
    argued(here)
    kept(here, USE_FILE)
    argument = (here.root / USE_FILE).read_bytes()
    ok(here, "new_choice", PRODUCT, *CHOICE_WORDS, "--rests-on", USE, DECIDED)
    assert (here.root / USE_FILE).read_bytes() == argument


@pytest.mark.parametrize(
    ("named", "said"),
    [
        (f"{PRODUCT}--qu-009", f"holds no quality `{PRODUCT}--qu-009`"),
        (PRINCIPLE, f"holds no principle use or quality or factor `{PRINCIPLE}`"),
        (EXPERIENCE, f"holds no principle use or quality or factor `{EXPERIENCE}`"),
    ],
)
def test_new_choice_resting_on_an_id_the_location_does_not_hold_is_refused(
    here: World, named: str, said: str
) -> None:
    argued(here)
    before = snapshot(here.root)
    done = here.run("new_choice", PRODUCT, *CHOICE_WORDS, "--rests-on", USE, named, DECIDED)
    assert done.code == 1
    assert said in done.err
    assert snapshot(here.root) == before


def test_new_choice_resting_on_a_record_of_another_product_is_refused(here: World) -> None:
    argued(here)
    started(here, "cafe")
    ok(here, "new_factor", "cafe", *FACTOR_WORDS, DECIDED)
    before = snapshot(here.root)
    done = here.run("new_choice", PRODUCT, *CHOICE_WORDS, "--rests-on", "cafe--fa-001", DECIDED)
    assert done.code == 1
    assert "a record of the product `cafe`" in done.err
    assert snapshot(here.root) == before


def test_new_choice_resting_on_nothing_is_a_usage_error(here: World) -> None:
    argued(here)
    with pytest.raises(SystemExit):
        here.run("new_choice", PRODUCT, *CHOICE_WORDS, DECIDED)
    with pytest.raises(SystemExit):
        here.run("new_choice", PRODUCT, *CHOICE_WORDS, "--rests-on", DECIDED)
    assert not (here.root / CHOICE_FILE).exists()


def test_edit_choice_of_its_words_alone_asks_nothing_and_keeps_who_judged_it(here: World) -> None:
    chosen(here)
    done = here.run("edit_choice", CHOICE, "--title", "Kept days first", who=OTHER, on=LATER)
    assert done.code == 0, done.err
    choice = kept(here, CHOICE_FILE)
    assert choice["title"] == "Kept days first"
    assert judged_by(choice) == (PERSON, DAY.isoformat())


def test_edit_choice_of_what_it_rests_on_off_a_terminal_writes_nothing(here: World) -> None:
    chosen(here)
    before = snapshot(here.root)
    done = here.run("edit_choice", CHOICE, "--rests-on", USE, FACTOR)
    assert done.code == 3
    assert (
        f"Record that the product choice `{CHOICE}` now reads, resting on `{USE}`, `{FACTOR}`?"
        in done.out
    )
    assert snapshot(here.root) == before


def test_edit_choice_replaces_what_it_rests_on_and_records_who_gave_it(here: World) -> None:
    chosen(here)
    done = here.run("edit_choice", CHOICE, "--rests-on", FACTOR, USE, DECIDED, who=OTHER, on=LATER)
    assert done.code == 0, done.err
    choice = kept(here, CHOICE_FILE)
    assert choice["principle-uses"] == [f"[principle-use:{USE}]"]
    assert choice["factors"] == [f"[factor:{FACTOR}]"]
    assert "qualities" not in choice
    assert sorted(choice["rests-on"]) == [FACTOR, USE]
    assert judged_by(choice) == (OTHER, LATER.isoformat())
    assert check_findings(here) == []


def test_edit_choice_resting_on_a_record_of_another_product_is_refused(here: World) -> None:
    chosen(here)
    started(here, "cafe")
    ok(here, "new_factor", "cafe", *FACTOR_WORDS, DECIDED)
    before = snapshot(here.root)
    done = here.run("edit_choice", CHOICE, "--rests-on", USE, "cafe--fa-001", DECIDED)
    assert done.code == 1
    assert "a record of the product `cafe`" in done.err
    assert snapshot(here.root) == before


def test_edit_choice_resting_on_what_it_rests_on_already_writes_nothing(here: World) -> None:
    chosen(here)
    before = snapshot(here.root)
    assert "nothing changed" in ok(here, "edit_choice", CHOICE, "--rests-on", QUALITY, USE)
    assert snapshot(here.root) == before


# --- what a hand edit breaks --------------------------------------------------------------------


def test_a_choice_naming_another_products_record_by_hand_is_an_error_of_the_check(
    here: World,
) -> None:
    chosen(here)
    started(here, "cafe")
    ok(here, "new_factor", "cafe", *FACTOR_WORDS, DECIDED)
    choice = kept(here, CHOICE_FILE)
    choice["factors"] = ["[factor:cafe--fa-001]"]
    write(here.root, CHOICE_FILE, choice)
    assert check_findings(here) == [("product", f"{CHOICE_FILE}#/factors/0")]


def test_a_choice_naming_a_kind_the_location_holds_none_of_is_an_error_of_the_check(
    here: World,
) -> None:
    chosen(here)
    kept(here, USE_FINDINGS)
    (here.root / USE_FILE).unlink()
    (here.root / USE_FINDINGS).unlink()
    assert check_findings(here) == [("refers", f"{CHOICE_FILE}#/principle-uses/0")]


def test_a_findings_file_named_other_than_its_principle_use_is_an_error_of_the_check(
    here: World,
) -> None:
    argued(here)
    renamed = f"{FOLDER}/streaks.findings.yaml"
    kept(here, USE_FINDINGS)
    (here.root / USE_FINDINGS).rename(here.root / renamed)
    assert check_findings(here) == [("name", renamed)]


def test_a_findings_file_serving_no_principle_use_is_an_error_of_the_check(here: World) -> None:
    argued(here)
    kept(here, USE_FINDINGS)
    (here.root / USE_FILE).unlink()
    assert check_findings(here) == [("serves", f"{USE_FINDINGS}#/principle-use")]


def test_a_principle_use_moved_into_another_products_folder_is_an_error_of_the_check(
    here: World,
) -> None:
    argued(here)
    started(here, "cafe")
    moved = f"{LOCATION}/products/cafe/{USE}.yaml"
    kept(here, USE_FILE)
    (here.root / USE_FILE).rename(here.root / moved)
    assert check_findings(here) == [("product", moved)]


# --- seeing them back ---------------------------------------------------------------------------


def test_show_gives_a_principle_use_with_its_support_and_the_choices_acting_through_it(
    here: World,
) -> None:
    argued(here)
    principle_study(here, "goes-against")
    shown = ok(here, "show", USE)
    assert f"{USE}  a principle use of {PRINCIPLE}, {PRINCIPLE_TITLE}" in shown
    assert (
        "support: assumed, its principle's, as nothing is tested here yet; 1 study found to go "
        "against its principle" in shown
    )
    assert f"why it works here: {MECHANISM}" in shown
    assert f"the outcome expected: {OUTCOME}" in shown
    assert f"judged by: {PERSON}, {DAY.isoformat()}" in shown
    assert "product choices acting through it: none yet" in shown
    assert f"file: {USE_FILE}" in shown
    ok(here, "new_choice", PRODUCT, *CHOICE_WORDS, "--rests-on", USE, DECIDED)
    shown = ok(here, "show", USE)
    assert "  product choices acting through it:" in shown.splitlines()
    assert f"{CHOICE}  Progress first" in shown


def test_show_gives_a_choice_with_each_record_it_rests_on(here: World) -> None:
    chosen(here)
    shown = ok(here, "show", CHOICE)
    lines = shown.splitlines()
    assert lines[0] == f"{CHOICE}  Progress first"
    assert "  in one sentence: The home screen shows the days kept before the days missed." in lines
    assert "  rests on:" in lines
    use_line = next(line for line in lines if line.split()[:1] == [USE])
    assert f"uses {PRINCIPLE}, {PRINCIPLE_TITLE}" in use_line
    assert f"    {QUALITY}  forgiving" in lines
    assert f"file: {CHOICE_FILE}" in shown


def test_show_gives_a_product_with_its_principle_uses_and_choices(here: World) -> None:
    with_experience(here)
    shown = ok(here, "show", PRODUCT)
    assert "principle uses: none yet" in shown
    assert "product choices: none yet" in shown
    ok(here, "new_principle_use", PRODUCT, *USE_WORDS, DECIDED)
    ok(here, "new_choice", PRODUCT, *CHOICE_WORDS, "--rests-on", USE, DECIDED)
    lines = ok(here, "show", PRODUCT).splitlines()
    assert any(line.split()[:2] == [USE, "assumed"] for line in lines)
    choice_line = next(line for line in lines if line.split()[:1] == [CHOICE])
    assert "Progress first" in choice_line
    assert "rests on 1 principle use" in choice_line


def test_status_lists_each_principle_use_with_its_support_and_each_choice(here: World) -> None:
    chosen(here)
    principle_study(here, "applies")
    lines = ok(here, "status").splitlines()
    product_line = next(line for line in lines if line.split()[:1] == [PRODUCT])
    assert "1 principle use; 1 product choice" in product_line
    use_line = next(line for line in lines if line.split()[:1] == [USE])
    assert use_line.split()[:2] == [USE, "researched"]
    assert f"uses {PRINCIPLE}, {PRINCIPLE_TITLE}" in use_line
    assert "acted through by 1 product choice" in use_line
    choice_line = next(line for line in lines if line.split()[:1] == [CHOICE])
    assert "rests on 1 principle use, 1 quality" in choice_line


def test_status_shows_a_study_found_against_a_principle_beside_its_principle_use(
    here: World,
) -> None:
    argued(here)
    principle_study(here, "goes-against")
    lines = ok(here, "status").splitlines()
    use_line = next(line for line in lines if line.split()[:1] == [USE])
    assert use_line.split()[:2] == [USE, "assumed"]
    assert "acted through by 0 product choices" in use_line
    assert "1 study found to go against its principle" in use_line
