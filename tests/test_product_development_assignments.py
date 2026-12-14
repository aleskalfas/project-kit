"""product-development's research assignments and their reports (DEC-005 points 1 to 3; DEC-002
points 2, 6 and 11): an assignment written only on the person's word, its purpose never in what a
researcher is given; a report saved on a part of it, all or none, with its numbered leads and its
pictures; a report waiting until the person sets it aside; the Markdown copy written beside each
report and assignment with its record, and the check warning of one that differs; and the status,
`show` and the check reading them.

Each runs in this process, the evidence capability's add among them
(`tests/evidence_in_process.py`)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.evidence_in_process import EvidencePkit
from tests.in_process import route_pkit
from tests.product_development_world import (
    DECIDED,
    EVIDENCE_OF_PRODUCT,
    FOLDER,
    NUMBERING,
    PERSON,
    PRINCIPLE,
    PRODUCT,
    World,
    check_findings,
    kept,
    ok,
    snapshot,
    started,
    write,
)

WORKSPACE = ".agent-workspace/product-development/research"
QUOTED = "quoted from the fetching tool's output, not checked against the page"
PICTURED = "address and caption taken from the fetching tool's output, not checked against the page"

ASSIGNMENT = f"{PRODUCT}--ra-001-streak-apps"
ASSIGNMENT_FILE = f"{FOLDER}/{ASSIGNMENT}.yaml"
ASSIGNMENT_COPY = f"{FOLDER}/{ASSIGNMENT}.md"
ASSIGNMENT_RESEARCH = f"{FOLDER}/{ASSIGNMENT}.research.yaml"
REPORT = f"{ASSIGNMENT}--01-reminder-styles"
REPORT_FILE = f"{FOLDER}/notes/{REPORT}.yaml"
REPORT_COPY = f"{FOLDER}/notes/{REPORT}.md"

PURPOSE = "To decide whether the app sends a reminder at all"
TASK = {
    "field": "How habit apps remind the people who use them",
    "cover": "The kinds of reminder, how often they are sent, and how people answer them",
    "depth": "overview",
    "bounds": "Apps released in the last five years",
}
WORDS = (
    "--slug",
    "streak-apps",
    "--field",
    TASK["field"],
    "--cover",
    TASK["cover"],
    "--depth",
    TASK["depth"],
    "--bounds",
    TASK["bounds"],
    "--purpose",
    PURPOSE,
)

RECORD = {
    "id": "reminder-survey",
    "source_url": "https://example.org/reminders",
    "fetched_at": "2026-12-10",
    "title": "Reminders in habit apps",
    "excerpt": "Most apps sent one reminder a day, at a time the person chose.\n",
}
PAGE = {
    "id": "reminder-gallery",
    "source_url": "https://example.org/gallery",
    "fetched_at": "2026-12-10",
    "excerpt": "A gallery of reminder screens from popular habit apps.\n",
}
QUESTION = "What kinds of reminder do habit apps send?"
LEAD = {"question": "Do people silence a reminder they did not choose?", "why": "Two apps say so."}
PICTURE = {
    "page": "reminder-gallery",
    "address": "https://example.org/gallery/morning.png",
    "caption": "A morning reminder on a lock screen",
}
DOCUMENT = {
    "question": QUESTION,
    "researcher": "product-researcher",
    "part": "reminder-styles",
    "findings": "Most apps send one daily reminder at a chosen time [ev:reminder-survey].\n",
    "leads": [LEAD],
    "pictures": [PICTURE],
    "records": [RECORD, PAGE],
}


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    return World(root, route_pkit(monkeypatch, pd.LIB["backbone"], EvidencePkit()))


def assigned(here: World, *more: str) -> str:
    """Start the product and write its first research assignment, on the person's word; its id."""
    started(here)
    ok(here, "new_assignment", PRODUCT, *WORDS, *more, DECIDED)
    return ASSIGNMENT


def document(here: World, name: str = "report.yaml", **change: Any) -> str:
    """The researcher's document, `DOCUMENT` with `change`, written in the workspace's folder as
    `name`; its path relative to the project root."""
    folder = here.root / WORKSPACE
    folder.mkdir(parents=True, exist_ok=True)
    given = {key: value for key, value in {**DOCUMENT, **change}.items() if value is not None}
    (folder / name).write_text(json.dumps(given), encoding="utf-8")
    return f"{WORKSPACE}/{name}"


def reported(here: World, served: str = ASSIGNMENT, given: str | None = None) -> str:
    """Save a report on `served`, and return what the save printed."""
    done = here.run("research_add", served, "--from", given or document(here))
    assert done.code == 0, done.err
    return done.out


def _refused(here: World, command: str, *argv: str, said: str) -> None:
    before = snapshot(here.root)
    done = here.run(command, *argv)
    assert done.code == 1, done.out
    assert said in done.err
    assert snapshot(here.root) == before


# --- the assignment ---------------------------------------------------------------------------


def test_an_assignment_is_written_on_the_persons_word(here: World) -> None:
    assigned(here)
    data = kept(here, ASSIGNMENT_FILE)
    assert data == {
        "pkit_schema": "product-development:research-assignment",
        "schema_version": 1,
        "id": ASSIGNMENT,
        "task": TASK,
        "purpose": PURPOSE,
        "by": PERSON,
        "on": "2026-12-11",
    }
    assert kept(here, NUMBERING)["highest"][f"{PRODUCT}--ra"] == 1
    assert check_findings(here) == []


def test_without_the_persons_word_nothing_is_written(here: World) -> None:
    started(here)
    before = snapshot(here.root)
    done = here.run("new_assignment", PRODUCT, *WORDS)
    assert done.code == 3
    assert PURPOSE in done.out
    assert snapshot(here.root) == before
    no = here.run("new_assignment", PRODUCT, *WORDS, terminal=True, answers=[False])
    assert no.code == 1
    assert snapshot(here.root) == before
    yes = here.run("new_assignment", PRODUCT, *WORDS, terminal=True, answers=[True])
    assert yes.code == 0, yes.err
    assert (here.root / ASSIGNMENT_FILE).is_file()


def test_a_second_assignment_takes_the_next_number(here: World) -> None:
    assigned(here)
    words = [w if w != "streak-apps" else "reminder-timing" for w in WORDS]
    ok(here, "new_assignment", PRODUCT, *words, DECIDED)
    assert (here.root / FOLDER / f"{PRODUCT}--ra-002-reminder-timing.yaml").is_file()
    assert kept(here, NUMBERING)["highest"][f"{PRODUCT}--ra"] == 2


def test_its_purpose_is_never_in_what_a_researcher_is_given(here: World) -> None:
    assigned(here)
    given = ok(here, "show", ASSIGNMENT, "--task")
    assert PURPOSE not in given
    assert ASSIGNMENT in given
    assert all(value in given for value in TASK.values())
    assert PURPOSE in ok(here, "show", ASSIGNMENT)


@pytest.mark.parametrize(
    ("argv", "said"),
    [
        (("no-such-product", *WORDS, DECIDED), "holds no product"),
        ((PRODUCT, *WORDS[:1], "Streak_Apps", *WORDS[2:], DECIDED), "is no slug"),
        ((PRODUCT, *WORDS, "--lead", "1", DECIDED), "given together"),
        ((PRODUCT, *WORDS, "--follows", f"{ASSIGNMENT}--01-x", "--lead", "1", DECIDED), "holds no"),
    ],
)
def test_an_assignment_the_files_show_wrong_is_refused(
    here: World, argv: tuple[str, ...], said: str
) -> None:
    started(here)
    _refused(here, "new_assignment", *argv, said=said)


# --- reports ----------------------------------------------------------------------------------


def test_a_report_is_saved_on_a_part_of_its_assignment(here: World) -> None:
    assigned(here)
    out = reported(here)
    assert f"Saved the report `{REPORT}`" in out
    note = kept(here, REPORT_FILE)
    assert note == {
        "pkit_schema": "product-development:research-note",
        "schema_version": 1,
        "id": REPORT,
        "research-assignment": f"[research-assignment:{ASSIGNMENT}]",
        "question": QUESTION,
        "researcher": "product-researcher",
        "on": "2026-12-11",
        "findings": DOCUMENT["findings"],
        "leads": [{"number": 1, **LEAD}],
        "pictures": [{**PICTURE, "note": PICTURED}],
    }
    slugs = [record["id"] for record in kept(here, EVIDENCE_OF_PRODUCT)["records"]]
    assert slugs == ["reminder-survey", "reminder-gallery"]
    assert kept(here, NUMBERING)["highest"][ASSIGNMENT] == 1
    assert check_findings(here) == []


def test_a_second_part_takes_the_next_number_within_its_assignment(here: World) -> None:
    assigned(here)
    reported(here)
    second = document(here, "second.yaml", part="reminder-times", question="When do they remind?")
    reported(here, ASSIGNMENT, second)
    assert (here.root / FOLDER / "notes" / f"{ASSIGNMENT}--02-reminder-times.yaml").is_file()
    assert kept(here, NUMBERING)["highest"][ASSIGNMENT] == 2


def test_a_report_sent_twice_writes_once(here: World) -> None:
    assigned(here)
    reported(here)
    before = snapshot(here.root)
    out = reported(here, ASSIGNMENT, document(here))
    assert f"The note `{REPORT}` is saved already" in out
    after = snapshot(here.root)
    assert {k: v for k, v in after.items() if not k.startswith(".agent")} == {
        k: v for k, v in before.items() if not k.startswith(".agent")
    }


@pytest.mark.parametrize(
    ("served", "change", "said"),
    [
        (ASSIGNMENT, {"part": None}, "names the `part`"),
        (ASSIGNMENT, {"pictures": [{**PICTURE, "page": "gone-page"}]}, "`[ev:gone-page]`"),
        (ASSIGNMENT, {"pictures": [{**PICTURE, "address": "file:///x.png"}]}, "no web address"),
        (ASSIGNMENT, {"leads": [{"question": "Why?"}]}, "gives no words as `why`"),
        (PRINCIPLE, {"part": None, "pictures": None}, "only a report"),
    ],
)
def test_a_report_the_document_shows_wrong_is_refused(
    here: World, served: str, change: dict[str, Any], said: str
) -> None:
    assigned(here)
    here.first_principle()
    _refused(here, "research_add", served, "--from", document(here, **change), said=said)


# --- a report waits on the person -------------------------------------------------------------


def test_a_report_waits_until_the_person_sets_it_aside(here: World) -> None:
    assigned(here)
    reported(here)
    waiting = f"report {REPORT} waits on you, saved on 2026-12-11: {QUESTION}"
    assert waiting in ok(here, "status")
    before = snapshot(here.root)
    assert here.run("research_set_aside", REPORT).code == 3
    assert snapshot(here.root) == before
    ok(here, "research_set_aside", REPORT, DECIDED)
    assert "waits on you" not in ok(here, "status")
    assert kept(here, ASSIGNMENT_RESEARCH) == {
        "pkit_schema": "product-development:research",
        "schema_version": 1,
        "research-assignment": f"[research-assignment:{ASSIGNMENT}]",
        "set-aside": [{"note": f"[research-note:{REPORT}]", "by": PERSON, "on": "2026-12-11"}],
    }
    assert check_findings(here) == []


def test_a_verdict_on_a_reports_source_is_refused(here: World) -> None:
    assigned(here)
    reported(here)
    done = here.run("judge_study", ASSIGNMENT, "reminder-survey", "applies", DECIDED)
    assert done.code == 1


def test_show_covers_an_assignment_and_its_reports(here: World) -> None:
    assigned(here)
    reported(here)
    shown = ok(here, "show", ASSIGNMENT)
    assert f"{REPORT}  waits on you: {QUESTION}" in shown
    report = ok(here, "show", REPORT)
    assert f"1. {LEAD['question']}" in report
    assert PICTURE["caption"] in report
    assert ASSIGNMENT in ok(here, "show", PRODUCT)


# --- following a lead -------------------------------------------------------------------------


def test_an_assignment_follows_a_reports_lead(here: World) -> None:
    assigned(here)
    reported(here)
    words = [w if w != "streak-apps" else "silenced-reminders" for w in WORDS]
    ok(here, "new_assignment", PRODUCT, *words, "--follows", REPORT, "--lead", "1", DECIDED)
    deeper = f"{FOLDER}/{PRODUCT}--ra-002-silenced-reminders"
    assert kept(here, f"{deeper}.yaml")["follows"] == {
        "report": f"[research-note:{REPORT}]",
        "lead": 1,
    }
    assert LEAD["question"] in (here.root / f"{deeper}.md").read_text(encoding="utf-8")
    assert check_findings(here) == []


def test_a_lead_the_report_does_not_hold_is_refused(here: World) -> None:
    assigned(here)
    reported(here)
    words = [w if w != "streak-apps" else "deeper" for w in WORDS]
    argv = (PRODUCT, *words, "--follows", REPORT, "--lead", "2", DECIDED)
    _refused(here, "new_assignment", *argv, said="holds no lead 2")


def test_a_lead_edited_away_by_hand_is_an_error(here: World) -> None:
    assigned(here)
    reported(here)
    words = [w if w != "streak-apps" else "deeper" for w in WORDS]
    ok(here, "new_assignment", PRODUCT, *words, "--follows", REPORT, "--lead", "1", DECIDED)
    deeper = f"{FOLDER}/{PRODUCT}--ra-002-deeper.yaml"
    data = kept(here, deeper)
    write(here.root, deeper, {**data, "follows": {**data["follows"], "lead": 3}})
    assert ("follows", f"{deeper}#/follows/lead") in check_findings(here)


# --- the Markdown copies ----------------------------------------------------------------------


def test_each_copy_is_written_with_its_record(here: World) -> None:
    assigned(here)
    copy = (here.root / ASSIGNMENT_COPY).read_text(encoding="utf-8")
    assert all(value in copy for value in (*TASK.values(), PURPOSE))
    assert "None yet." in copy
    reported(here)
    copy = (here.root / ASSIGNMENT_COPY).read_text(encoding="utf-8")
    assert f"[`{REPORT}`](notes/{REPORT}.md)" in copy
    assert "waits on you" in copy
    report = (here.root / REPORT_COPY).read_text(encoding="utf-8")
    assert DOCUMENT["findings"].strip() in report
    assert "[Reminders in habit apps](<https://example.org/reminders>)" in report
    assert f"1. {LEAD['question']}" in report
    assert f"![{PICTURE['caption']}](<{PICTURE['address']}>)" in report
    ok(here, "research_set_aside", REPORT, DECIDED)
    copy = (here.root / ASSIGNMENT_COPY).read_text(encoding="utf-8")
    assert f"set aside by {PERSON} on 2026-12-11" in copy
    assert check_findings(here) == []


def test_a_copy_edited_by_hand_is_warned_of(here: World) -> None:
    assigned(here)
    reported(here)
    path = here.root / REPORT_COPY
    path.write_text(path.read_text(encoding="utf-8") + "\nMy own note.\n", encoding="utf-8")
    (here.root / ASSIGNMENT_COPY).unlink()
    found = {(f.label, f.location, f.severity) for f in pd.LIB["checks"].check(here.root).findings}
    assert found == {("copy", REPORT_COPY, "warning"), ("copy", ASSIGNMENT_COPY, "warning")}


def test_an_assignment_and_its_report_are_listed_under_the_product(here: World) -> None:
    assigned(here)
    reported(here)
    status = ok(here, "status")
    assert f"{ASSIGNMENT}  an overview: {TASK['field']}  (1 report)" in status
