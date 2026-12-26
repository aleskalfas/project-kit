"""What needs a look, what is at risk, and the person's confirmation that a judgement still holds
(DEC-001 point 5; DEC-002 points 7, 10 and 11): a change to a record flags, in `status` and as a
warning of the check, only the judgements that rest on it; `confirm` records, on the person's word,
that one still holds, with why, who and when, taking its fingerprints again, and an edit clears the
look too; a product choice resting on an assumed principle use is at risk; and a verdict given on
an earlier version of a principle counts for nothing until the person confirms it."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.product_development_world import (
    CHOICE,
    CHOICE_FILE,
    DAY,
    DECIDED,
    EXPERIENCE,
    EXPERIENCE_FILE,
    LIB,
    OTHER,
    PERSON,
    PRINCIPLE,
    PRODUCT,
    QUALITY,
    USE,
    USE_FILE,
    World,
    chosen,
    kept,
    ok,
    principle_study,
    set_up_once,
    snapshot,
    world,
)

#: A second principle, its principle use and a product choice resting on that alone.
OTHER_PRINCIPLE = "habits-lab--pri-002"
OTHER_USE = f"{PRODUCT}--pu-002"
OTHER_CHOICE = f"{PRODUCT}--ch-002"

#: Why the person says a judgement still holds, as the tests give it.
BECAUSE = "The new mechanism says the same thing in plainer words."


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return world(tmp_path, monkeypatch)


@set_up_once
def two_principles(here: World) -> None:
    """`chosen`, with a second principle, a principle use of it and a product choice resting on that
    principle use alone."""
    chosen(here)
    ok(
        here,
        "new_principle",
        "--title",
        "Small first steps",
        "--statement",
        "People start a habit sooner when its first step is small.",
        "--field",
        "psychology of habits",
        "--mechanism",
        "A small step costs little to begin.",
    )
    ok(
        here,
        "new_principle_use",
        PRODUCT,
        "--principle",
        OTHER_PRINCIPLE,
        "--mechanism",
        "The first habit asks one tap.",
        "--outcome",
        "People set up a habit on their first day.",
        DECIDED,
    )
    ok(
        here,
        "new_choice",
        PRODUCT,
        "--title",
        "One tap to start",
        "--statement",
        "A habit starts with one tap.",
        "--rests-on",
        OTHER_USE,
        DECIDED,
    )


def looks_of(here: World) -> list[tuple[str, str]]:
    """The check's warnings on the project, as each one's label and place."""
    return [
        (f.label, f.location)
        for f in LIB["checks"].check(here.root).findings
        if f.severity == "warning"
    ]


def needing_a_look(here: World) -> list[str]:
    """The ids `status` lists under its product's "needs a look"."""
    lines = ok(here, "status").splitlines()
    if "    needs a look:" not in lines:
        return []
    at = lines.index("    needs a look:") + 1
    listed: list[str] = []
    while at < len(lines) and lines[at].startswith("      "):
        listed.append(lines[at].split()[0])
        at += 1
    return listed


def line_of(here: World, record_id: str) -> str:
    """The line `status` gives the record `record_id`."""
    return next(line for line in ok(here, "status").splitlines() if line.split()[:1] == [record_id])


def edit_principle(here: World) -> str:
    """Change the first principle's mechanism, and return what the command printed."""
    return ok(here, "edit_principle", PRINCIPLE, "--mechanism", "A kept record keeps effort seen.")


# --- a change flags only what rests on it -------------------------------------------------------


def test_a_change_to_a_principle_flags_only_what_rests_on_it(here: World) -> None:
    two_principles(here)
    assert needing_a_look(here) == []
    assert looks_of(here) == []
    printed = edit_principle(here)
    assert needing_a_look(here) == [EXPERIENCE, USE]
    assert looks_of(here) == [
        ("look", f"{EXPERIENCE_FILE}#/rests-on/{PRINCIPLE}"),
        ("look", f"{USE_FILE}#/rests-on/{PRINCIPLE}"),
    ]
    assert f"the principle use `{USE}` needs a look: `{PRINCIPLE}` changed" in printed
    assert f"      {USE}  principle use: `{PRINCIPLE}` changed" in ok(here, "status")
    assert f"needs a look: `{PRINCIPLE}` changed" in ok(here, "show", USE)
    assert "needs a look" not in ok(here, "show", OTHER_USE)


def test_a_change_to_a_quality_flags_only_the_choices_that_rest_on_it(here: World) -> None:
    two_principles(here)
    ok(here, "edit_quality", QUALITY, "--statement", "A missed day takes nothing away.")
    assert needing_a_look(here) == [CHOICE]
    assert looks_of(here) == [("look", f"{CHOICE_FILE}#/rests-on/{QUALITY}")]


def test_the_check_warns_of_a_look_and_fails_on_no_error(here: World) -> None:
    two_principles(here)
    edit_principle(here)
    found = LIB["checks"].check(here.root).findings
    assert found
    assert {f.severity for f in found} == {"warning"}


# --- the person confirms that a judgement still holds -------------------------------------------


def test_confirm_records_that_a_record_still_holds_with_who_and_when(here: World) -> None:
    two_principles(here)
    edit_principle(here)
    before_choice = kept(here, CHOICE_FILE)
    done = here.run("confirm", USE, "--because", BECAUSE, DECIDED, who=OTHER)
    assert done.code == 0, done.err
    use = kept(here, USE_FILE)
    assert use.get("confirmed") == {"because": BECAUSE, "by": OTHER, "on": DAY.isoformat()}
    assert (use["by"], str(use["on"])) == (PERSON, DAY.isoformat())
    assert needing_a_look(here) == [EXPERIENCE]
    assert looks_of(here) == [("look", f"{EXPERIENCE_FILE}#/rests-on/{PRINCIPLE}")]
    assert kept(here, CHOICE_FILE) == before_choice
    assert f"still holds, confirmed by {OTHER}, {DAY.isoformat()}: {BECAUSE}" in ok(
        here, "show", USE
    )


def test_confirm_off_a_terminal_without_the_persons_word_asks_and_writes_nothing(
    here: World,
) -> None:
    two_principles(here)
    edit_principle(here)
    before = snapshot(here.root)
    done = here.run("confirm", USE, "--because", BECAUSE)
    assert done.code == 3
    assert f"Record that the principle use `{USE}` still holds, though `{PRINCIPLE}`" in done.out
    assert f'because "{BECAUSE}"' in done.out
    assert snapshot(here.root) == before
    assert needing_a_look(here) == [EXPERIENCE, USE]


def test_confirm_of_a_record_that_needs_no_look_records_nothing(here: World) -> None:
    two_principles(here)
    before = snapshot(here.root)
    done = here.run("confirm", USE, "--because", BECAUSE, DECIDED)
    assert done.code == 0, done.err
    assert "needs no look" in done.out
    assert snapshot(here.root) == before


def test_confirm_of_a_principle_without_a_study_is_refused(here: World) -> None:
    two_principles(here)
    edit_principle(here)
    before = snapshot(here.root)
    done = here.run("confirm", PRINCIPLE, "--because", BECAUSE, DECIDED)
    assert done.code == 1
    assert "rests on no other record, so it never needs a look" in done.err
    assert snapshot(here.root) == before


def test_an_edit_clears_the_look_and_drops_a_confirmation(here: World) -> None:
    two_principles(here)
    edit_principle(here)
    ok(here, "edit_principle_use", USE, "--outcome", "People open the app the next day.", DECIDED)
    assert needing_a_look(here) == [CHOICE, EXPERIENCE]
    ok(here, "edit_principle", PRINCIPLE, "--mechanism", "A record that lasts keeps effort seen.")
    ok(here, "confirm", USE, "--because", BECAUSE, DECIDED)
    assert "confirmed" in kept(here, USE_FILE)
    ok(here, "edit_principle_use", USE, "--outcome", "People come back the next day.", DECIDED)
    assert "confirmed" not in kept(here, USE_FILE)
    assert USE not in needing_a_look(here)


# --- at risk, and a finding taken against an earlier version ------------------------------------


def test_a_choice_resting_on_an_assumed_principle_use_is_at_risk(here: World) -> None:
    chosen(here)
    assert f"at risk: `{USE}` assumed" in line_of(here, CHOICE)
    assert f"at risk: `{USE}` assumed" in ok(here, "show", CHOICE)
    principle_study(here, "applies")
    assert "at risk" not in line_of(here, CHOICE)
    assert "at risk" not in ok(here, "show", CHOICE)


def test_a_verdict_on_an_earlier_version_counts_for_nothing_until_confirmed(here: World) -> None:
    chosen(here)
    principle_study(here, "applies")
    assert line_of(here, USE).split()[:2] == [USE, "researched"]
    edit_principle(here)
    assert line_of(here, PRINCIPLE).split()[:2] == [PRINCIPLE, "assumed"]
    assert "1 verdict given on an earlier version" in line_of(here, PRINCIPLE)
    assert line_of(here, USE).split()[:2] == [USE, "assumed"]
    assert f"at risk: `{USE}` assumed" in line_of(here, CHOICE)
    done = here.run(
        "confirm", PRINCIPLE, "--study", "streak-study", "--because", BECAUSE, DECIDED, who=OTHER
    )
    assert done.code == 0, done.err
    entry = kept(here, "product-development/principles/habits-lab--pri-001.research.yaml")[
        "studies"
    ][0]
    assert entry.get("confirmed") == {"because": BECAUSE, "by": OTHER, "on": DAY.isoformat()}
    assert (entry["verdict"], entry["by"]) == ("applies", PERSON)
    assert line_of(here, PRINCIPLE).split()[:2] == [PRINCIPLE, "researched"]
    assert "earlier version" not in line_of(here, PRINCIPLE)
    assert line_of(here, USE).split()[:2] == [USE, "researched"]
    assert "at risk" not in line_of(here, CHOICE)
    assert f"still holds, confirmed by {OTHER}, {DAY.isoformat()}: {BECAUSE}" in ok(
        here, "show", PRINCIPLE
    )


def test_confirm_of_a_verdict_that_counts_already_records_nothing(here: World) -> None:
    chosen(here)
    principle_study(here, "applies")
    before = snapshot(here.root)
    done = here.run("confirm", PRINCIPLE, "--study", "streak-study", "--because", BECAUSE, DECIDED)
    assert done.code == 0, done.err
    assert "counts already" in done.out
    assert snapshot(here.root) == before


def test_confirm_of_a_study_with_no_verdict_is_refused(here: World) -> None:
    chosen(here)
    edit_principle(here)
    done = here.run("confirm", PRINCIPLE, "--study", "streak-study", "--because", BECAUSE, DECIDED)
    assert done.code == 1
    assert "no verdict on `streak-study` is kept" in done.err
