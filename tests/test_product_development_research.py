"""product-development's research notes (DEC-003 points 1 to 3; DEC-002 points 3, 8, 10 and 11): a
researcher's note saved beside the principle or factor it serves with the evidence records it
cites, all or none, each refusal leaving every file as it was, saves at once each keeping their
note and number, a note waiting on the person until each study it cites has a present verdict or
they set it aside, and the status and the check reading the notes.

Each runs in this process. The evidence capability's add, which `research add` calls as `pkit
evidence add`, runs in this process too, from this checkout's evidence capability
(`tests/evidence_in_process.py`)."""

from __future__ import annotations

import fcntl
import json
import os
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.evidence_in_process import EvidencePkit
from tests.in_process import route_pkit
from tests.product_development_world import (
    DECIDED,
    EVIDENCE,
    EVIDENCE_OF_PRODUCT,
    FACTOR,
    FOLDER,
    NUMBERING,
    PERSON,
    PRINCIPLE,
    PRINCIPLES,
    WORDS,
    World,
    check_findings,
    kept,
    ok,
    snapshot,
    with_factor,
    write,
)

WORKSPACE = ".agent-workspace/product-development/research"
QUOTED = "quoted from the fetching tool's output, not checked against the page"

NOTE = "habits-lab--rn-001"
NOTE_FILE = f"{PRINCIPLES}/notes/{NOTE}.yaml"
RESEARCH = f"{PRINCIPLES}/{PRINCIPLE}.research.yaml"
FACTOR_NOTE = "habit-app--rn-001"
FACTOR_NOTE_FILE = f"{FOLDER}/notes/{FACTOR_NOTE}.yaml"

RECORD = {
    "id": "streak-lapse-study",
    "source_url": "https://example.org/streaks",
    "fetched_at": "2026-12-10",
    "excerpt": "Participants whose streak survived a lapse kept the habit.\n",
}
QUESTION = "What do studies say about streaks that survive a missed day?"
DOCUMENT = {
    "question": QUESTION,
    "researcher": "product-researcher",
    "findings": "A streak kept through a missed day keeps people going [ev:streak-lapse-study].\n",
    "records": [RECORD],
}

#: A note that cites no study: the search came back empty.
EMPTY = {
    "question": "Do studies compare streak apps across cultures?",
    "researcher": "product-researcher",
    "findings": "The search found no study that compares them.\n",
}


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    return World(root, route_pkit(monkeypatch, pd.LIB["backbone"], EvidencePkit()))


def document(here: World, name: str = "note.yaml", **change: Any) -> str:
    """The researcher's document, `DOCUMENT` with `change`, written in the workspace's folder as
    `name`; its path relative to the project root."""
    folder = here.root / WORKSPACE
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(json.dumps({**DOCUMENT, **change}), encoding="utf-8")
    return f"{WORKSPACE}/{name}"


def empty_document(here: World, name: str = "empty.yaml") -> str:
    folder = here.root / WORKSPACE
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(json.dumps(EMPTY), encoding="utf-8")
    return f"{WORKSPACE}/{name}"


def added(here: World, served: str, given: str) -> pd.Run:
    return here.run("research_add", served, "--from", given)


def saved(here: World, served: str = PRINCIPLE, given: str | None = None) -> str:
    """Save a note on `served`, and return what the save printed."""
    done = added(here, served, given or document(here))
    assert done.code == 0, done.err
    return done.out


def records(here: World, rel: str = EVIDENCE) -> list[dict[str, Any]]:
    """The records of the evidence file `rel`, each day as the text it is written as."""
    return [{**r, "fetched_at": str(r["fetched_at"])} for r in kept(here, rel)["records"]]


def status(here: World) -> str:
    return ok(here, "status")


@contextmanager
def capability_lock(here: World) -> Iterator[None]:
    """Hold the capability's lock, which every command that gives an id takes."""
    handle = os.open(here.root / ".pkit/capabilities/product-development", os.O_RDONLY)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield
    finally:
        os.close(handle)


def at_once(here: World, *runs: Callable[[], pd.Run]) -> list[pd.Run]:
    """Start each of `runs` in a thread of its own while the capability's lock is held, see each
    wait on it, then let them go and gather what each did."""
    found: list[pd.Run] = []
    threads = [threading.Thread(target=lambda r=r: found.append(r())) for r in runs]
    try:
        with capability_lock(here):
            for thread in threads:
                thread.start()
            time.sleep(0.3)
            waited = [thread.is_alive() for thread in threads]
    finally:
        for thread in threads:
            thread.join(timeout=60)
    assert all(waited), "a run did not wait on the capability's lock"
    assert [run.code for run in found] == [0] * len(runs), [run.err for run in found]
    return found


# --- the save -----------------------------------------------------------------------------------


def test_a_note_is_saved_beside_its_principle_with_the_records_it_cites(here: World) -> None:
    here.first_principle()
    given = document(here)
    out = saved(here, PRINCIPLE, given)
    assert f"Saved the research note `{NOTE}`" in out
    note = kept(here, NOTE_FILE)
    assert note == {
        "pkit_schema": "product-development:research-note",
        "schema_version": 1,
        "id": NOTE,
        "principle": f"[principle:{PRINCIPLE}]",
        "question": QUESTION,
        "researcher": "product-researcher",
        "on": "2026-12-11",
        "findings": DOCUMENT["findings"],
    }
    assert records(here) == [{**RECORD, "note": QUOTED}]
    assert kept(here, NUMBERING)["highest"]["habits-lab--rn"] == 1
    assert not (here.root / given).exists()
    assert check_findings(here) == []


def test_a_factors_note_is_saved_in_its_products_folder(here: World) -> None:
    with_factor(here)
    here.first_principle()
    saved(here, FACTOR)
    note = kept(here, FACTOR_NOTE_FILE)
    assert note["factor"] == f"[factor:{FACTOR}]"
    assert records(here, EVIDENCE_OF_PRODUCT) == [{**RECORD, "note": QUOTED}]
    assert records(here) == []
    assert kept(here, NUMBERING)["highest"]["habit-app--rn"] == 1


def test_a_note_asks_nothing_and_records_no_one(here: World) -> None:
    here.first_principle()
    done = here.run("research_add", PRINCIPLE, "--from", document(here), who=None)
    assert done.code == 0, done.err
    assert done.asked == []
    assert "by" not in kept(here, NOTE_FILE)


def test_a_save_starts_its_folders_evidence_file_under_one_above_the_location(
    here: World,
) -> None:
    here.first_principle()
    above = "schema_version: 1\nrecords: []\n"
    (here.root / "evidence.yaml").write_text(above, encoding="utf-8")
    (here.root / EVIDENCE).unlink()
    saved(here)
    assert records(here) == [{**RECORD, "note": QUOTED}]
    assert (here.root / "evidence.yaml").read_text(encoding="utf-8") == above


def test_a_document_sent_twice_writes_once(here: World) -> None:
    here.first_principle()
    saved(here)
    before = snapshot(here.root)
    out = saved(here, PRINCIPLE, document(here))
    assert f"The note `{NOTE}` is saved already" in out
    after = snapshot(here.root)
    assert {rel: data for rel, data in after.items() if not rel.startswith(".agent")} == {
        rel: data for rel, data in before.items() if not rel.startswith(".agent")
    }


def test_records_held_already_unchanged_count_as_written(here: World) -> None:
    here.first_principle()
    pd.study(here.root, "other-study")
    held = kept(here, EVIDENCE)
    held["records"] = [{**RECORD, "note": QUOTED}]
    write(here.root, EVIDENCE, held)
    saved(here)
    assert records(here) == [{**RECORD, "note": QUOTED}]
    assert (here.root / NOTE_FILE).is_file()


def test_a_note_citing_a_study_the_folder_holds_already_needs_no_record(here: World) -> None:
    here.first_principle()
    pd.study(here.root, "streak-lapse-study")
    saved(here, PRINCIPLE, document(here, records=[]))
    assert kept(here, NOTE_FILE)["findings"] == DOCUMENT["findings"]
    assert [record["id"] for record in records(here)] == ["streak-lapse-study"]


# --- refusals, each writing nothing -------------------------------------------------------------


def _refused(here: World, served: str, given: str, said: str) -> None:
    before = snapshot(here.root)
    done = added(here, served, given)
    assert done.code == 1, done.out
    assert said in done.err
    assert snapshot(here.root) == before


def test_with_no_location_recorded_it_refuses(here: World) -> None:
    _refused(here, PRINCIPLE, document(here), "no command recorded where")


def test_an_id_naming_no_principle_or_factor_held_is_refused(here: World) -> None:
    here.first_principle()
    _refused(here, "habits-lab--pri-009", document(here), "holds no principle")
    _refused(here, "habit-app--qu-001", document(here), "holds no principle or factor")


def test_a_slug_neither_the_records_nor_the_folder_hold_is_refused(here: World) -> None:
    here.first_principle()
    given = document(here, findings="It holds [ev:streak-lapse-study] and [ev:gone-study].\n")
    _refused(here, PRINCIPLE, given, "`[ev:gone-study]`")


def test_a_record_the_evidence_add_refuses_leaves_no_evidence_file_started(here: World) -> None:
    here.first_principle()
    (here.root / EVIDENCE).unlink()
    broken = {key: value for key, value in RECORD.items() if key != "source_url"}
    _refused(here, PRINCIPLE, document(here, records=[broken]), "evidence capability's add refused")
    assert not (here.root / EVIDENCE).exists()


def test_a_refused_note_puts_the_evidence_file_back(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    here.first_principle()

    def refuse(*_args: Any, **_kwargs: Any) -> None:
        raise pd.LIB["writes"].Refused("the note's write is refused")

    monkeypatch.setattr(pd.SCRIPT["research_add"].acting, "content", refuse)
    _refused(here, PRINCIPLE, document(here), "the note's write is refused")


def test_a_document_outside_the_workspace_is_refused(here: World) -> None:
    here.first_principle()
    (here.root / "note.yaml").write_text(json.dumps(DOCUMENT), encoding="utf-8")
    _refused(here, PRINCIPLE, "note.yaml", "lies outside")


def test_without_the_evidence_capability_it_refuses(here: World) -> None:
    here.first_principle()
    manifest = here.read(".pkit/manifest.yaml")
    manifest["components"] = [c for c in manifest["components"] if c["name"] != "evidence"]
    write(here.root, ".pkit/manifest.yaml", manifest)
    _refused(here, PRINCIPLE, document(here), "evidence capability")


def test_a_record_giving_its_own_note_is_refused(here: World) -> None:
    here.first_principle()
    given = document(here, records=[{**RECORD, "note": "mine"}])
    _refused(here, PRINCIPLE, given, "gives a `note`")


# --- saves at once ------------------------------------------------------------------------------


def test_two_saves_into_one_folder_at_once_each_keep_their_note(here: World) -> None:
    here.first_principle()
    first = document(here, "first.yaml")
    second = document(
        here,
        "second.yaml",
        question="Do streak freezes help?",
        findings="Freezes helped [ev:freeze-study].\n",
        records=[{**RECORD, "id": "freeze-study"}],
    )
    at_once(here, lambda: added(here, PRINCIPLE, first), lambda: added(here, PRINCIPLE, second))
    assert sorted(path.name for path in (here.root / PRINCIPLES / "notes").iterdir()) == [
        "habits-lab--rn-001.yaml",
        "habits-lab--rn-002.yaml",
    ]
    assert sorted(record["id"] for record in records(here)) == [
        "freeze-study",
        "streak-lapse-study",
    ]
    assert kept(here, NUMBERING)["highest"]["habits-lab--rn"] == 2
    assert check_findings(here) == []


def test_saves_into_two_folders_at_once_each_keep_their_note(here: World) -> None:
    with_factor(here)
    here.first_principle()
    on_principle = document(here, "principle.yaml")
    on_factor = document(here, "factor.yaml")
    at_once(
        here,
        lambda: added(here, PRINCIPLE, on_principle),
        lambda: added(here, FACTOR, on_factor),
    )
    assert (here.root / NOTE_FILE).is_file()
    assert (here.root / FACTOR_NOTE_FILE).is_file()
    highest = kept(here, NUMBERING)["highest"]
    assert highest["habits-lab--rn"] == 1
    assert highest["habit-app--rn"] == 1


def test_a_save_beside_a_new_principle_each_keep_their_number(here: World) -> None:
    here.first_principle()
    given = document(here)
    at_once(here, lambda: added(here, PRINCIPLE, given), lambda: here.run("new_principle", *WORDS))
    assert (here.root / NOTE_FILE).is_file()
    assert (here.root / PRINCIPLES / "habits-lab--pri-002.yaml").is_file()
    highest = kept(here, NUMBERING)["highest"]
    assert highest == {"habits-lab--pri": 2, "habits-lab--rn": 1}


# --- a note waits on the person -----------------------------------------------------------------

WAITING = f"research note {NOTE} waits on you, saved on 2026-12-11: {QUESTION}"


def test_a_note_waits_until_each_study_it_cites_has_a_verdict(here: World) -> None:
    here.first_principle()
    saved(here)
    assert WAITING in status(here)
    ok(here, "judge_study", PRINCIPLE, "streak-lapse-study", "does-not-apply", DECIDED)
    assert "waits on you" not in status(here)


def test_a_note_waits_again_once_its_verdict_judged_an_earlier_version(here: World) -> None:
    here.first_principle()
    saved(here)
    assert WAITING in status(here)
    ok(here, "judge_study", PRINCIPLE, "streak-lapse-study", "applies", DECIDED)
    assert "waits on you" not in status(here)
    ok(here, "edit_principle", PRINCIPLE, "--statement", "One missed day keeps progress.")
    assert WAITING in status(here)


def test_a_note_citing_two_studies_waits_until_both_have_a_verdict(here: World) -> None:
    here.first_principle()
    given = document(
        here,
        findings="Kept [ev:streak-lapse-study], and frozen [ev:freeze-study].\n",
        records=[RECORD, {**RECORD, "id": "freeze-study"}],
    )
    saved(here, PRINCIPLE, given)
    assert WAITING in status(here)
    ok(here, "judge_study", PRINCIPLE, "streak-lapse-study", "applies", DECIDED)
    assert WAITING in status(here)
    ok(here, "judge_study", PRINCIPLE, "freeze-study", "goes-against", DECIDED)
    assert "waits on you" not in status(here)


def test_a_note_citing_no_study_waits_until_set_aside(here: World) -> None:
    here.first_principle()
    saved(here, PRINCIPLE, empty_document(here))
    assert f"research note {NOTE} waits on you" in status(here)
    ok(here, "research_set_aside", NOTE, DECIDED)
    assert "waits on you" not in status(here)
    entry = kept(here, RESEARCH).get("set-aside")
    assert entry == [{"note": f"[research-note:{NOTE}]", "by": PERSON, "on": "2026-12-11"}]
    assert kept(here, RESEARCH)["studies"] == []
    assert check_findings(here) == []


def test_a_factors_waiting_note_is_listed_beside_it(here: World) -> None:
    with_factor(here)
    here.first_principle()
    saved(here, FACTOR)
    assert f"research note {FACTOR_NOTE} waits on you, saved on 2026-12-11" in status(here)


def test_setting_a_note_aside_is_the_persons_act(here: World) -> None:
    here.first_principle()
    saved(here)
    before = snapshot(here.root)
    done = here.run("research_set_aside", NOTE)
    assert done.code == 3
    assert snapshot(here.root) == before
    asked = here.run("research_set_aside", NOTE, terminal=True, answers=[True])
    assert asked.code == 0, asked.err
    assert QUESTION in asked.asked[0]
    assert "waits on you" not in status(here)


def test_a_note_the_location_does_not_hold_cannot_be_set_aside(here: World) -> None:
    here.first_principle()
    done = here.run("research_set_aside", "habits-lab--rn-009", DECIDED)
    assert done.code == 1
    assert "holds no research note" in done.err


def test_a_verdict_keeps_the_notes_set_aside(here: World) -> None:
    here.first_principle()
    saved(here, PRINCIPLE, empty_document(here))
    ok(here, "research_set_aside", NOTE, DECIDED)
    pd.study(here.root, "other-study")
    assert len(kept(here, RESEARCH).get("set-aside", [])) == 1
    ok(here, "judge_study", PRINCIPLE, "other-study", "applies", DECIDED)
    assert len(kept(here, RESEARCH).get("set-aside", [])) == 1


def test_a_note_moves_no_support(here: World) -> None:
    here.first_principle()
    saved(here)
    assert f"{PRINCIPLE}  assumed" in status(here)


# --- the check ----------------------------------------------------------------------------------


def by_hand(here: World, rel: str = NOTE_FILE, **change: Any) -> None:
    """A research note on the first principle, citing `streak-lapse-study`, written by hand as a
    person editing the files might, the principle and its study held."""
    here.first_principle()
    pd.study(here.root, "streak-lapse-study")
    note = {
        "pkit_schema": "product-development:research-note",
        "schema_version": 1,
        "id": NOTE,
        "principle": f"[principle:{PRINCIPLE}]",
        "question": QUESTION,
        "researcher": "product-researcher",
        "on": "2026-12-11",
        "findings": DOCUMENT["findings"],
    }
    write(here.root, rel, {**note, **change})


def test_a_note_written_by_hand_as_the_save_writes_it_breaks_nothing(here: World) -> None:
    by_hand(here)
    assert check_findings(here) == []
    assert WAITING in status(here)


def test_a_slug_the_folders_evidence_file_lacks_is_an_error(here: World) -> None:
    by_hand(here, findings="Kept [ev:streak-lapse-study], and frozen [ev:freeze-study].\n")
    assert check_findings(here) == [("study", f"{NOTE_FILE}#/findings")]


def test_a_note_serving_a_kind_the_location_holds_none_of_is_an_error(here: World) -> None:
    by_hand(here)
    (here.root / PRINCIPLES / f"{PRINCIPLE}.yaml").unlink()
    assert check_findings(here) == [("serves", f"{NOTE_FILE}#/principle")]


def test_a_note_serving_an_id_the_location_does_not_hold_is_an_error(here: World) -> None:
    by_hand(here, principle="[principle:habits-lab--pri-009]")
    done = here.run("new_principle", *WORDS)
    assert done.code == 0, done.err
    assert "Already in the files, and left as they were: 1 error" in done.out
    assert f"{NOTE_FILE}#/principle  [data]" in done.out


def test_a_note_named_other_than_its_id_is_an_error(here: World) -> None:
    by_hand(here, f"{PRINCIPLES}/notes/streaks.yaml")
    assert check_findings(here) == [("name", f"{PRINCIPLES}/notes/streaks.yaml")]


def test_a_note_set_aside_where_the_location_holds_no_note_is_an_error(here: World) -> None:
    here.first_principle()
    research = {
        "pkit_schema": "product-development:research",
        "schema_version": 1,
        "principle": f"[principle:{PRINCIPLE}]",
        "studies": [],
        "set-aside": [{"note": f"[research-note:{NOTE}]", "by": PERSON, "on": "2026-12-11"}],
    }
    write(here.root, RESEARCH, research)
    assert check_findings(here) == [("refers", f"{RESEARCH}#/set-aside/0/note")]
