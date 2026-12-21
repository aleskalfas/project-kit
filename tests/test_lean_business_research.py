"""lean-business's research (lean-business DEC-006 point 2; DEC-002 points 2, 14 and 15): an
idea's research folder opened, a note saved in it with the evidence records it cites, all or
none, each refusal leaving every file as it was, and the status and the check reading the
notes.

Each runs in this process on a copy of the fixture idea (`tests/lean_business_world.py`), the
evidence capability recorded as installed. Its add, which `research add` calls as `pkit
evidence add`, runs in this process too, from this checkout's evidence capability
(`EvidencePkit`)."""

from __future__ import annotations

import fcntl
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests import lean_business_world as lb
from tests.in_process import CAPABILITIES, InProcessPkit, load, route_pkit, run_main

(evidence_add,) = load("evidence", "add.py")
(checks,) = load("lean-business", "checks")

DAY = date(2027, 3, 1)
IDEA = "meal-plan"
FOLDER = f"{lb.IDEA}/research"
EVIDENCE = f"{FOLDER}/evidence.yaml"
NOTE = f"{FOLDER}/meal-kit-prices.yaml"
WORKSPACE = ".agent-workspace/lean-business/research"
QUOTED = "quoted from the fetching tool's output, not checked against the page"

#: Only research: an idea whose folder holds a research folder and nothing else.
ALONE = "pantry"

#: The project's manifest, the evidence capability installed.
INSTALLED = """\
schema_version: 1
components:
  - kind: capability
    name: evidence
    manifest: .pkit/capabilities/evidence/project/manifest.yaml
"""

RECORD = {
    "id": "kit-box-price",
    "source_url": "https://example.com/prices",
    "fetched_at": "2027-02-28",
    "excerpt": "Two people, three meals: 59.90 EUR a week.\n",
}
DOCUMENT = {
    "note": "meal-kit-prices",
    "question": "What do meal kits charge households each month today?",
    "findings": "A meal kit for two costs about 60 EUR a week [ev:kit-box-price].\n",
    "records": [RECORD],
}


class EvidencePkit:
    """The in-process `pkit`, with `pkit evidence add` run from this checkout's evidence
    capability in this process, standard input as it was given. `locked` holds, for each
    add, whether the folder's lock was held while it ran."""

    def __init__(self) -> None:
        self.inner = InProcessPkit()
        self.locked: list[bool] = []

    def __call__(self, args: Sequence[str], **options: Any) -> subprocess.CompletedProcess[Any]:
        argv = [os.fspath(word) for word in args]
        if argv[1:3] != ["evidence", "add"]:
            return self.inner(argv, **options)
        self.locked.append(_held_by_another(Path(argv[3])))
        given = options["stdin"].read().encode("utf-8")
        saved = sys.stdin
        sys.stdin = io.TextIOWrapper(io.BytesIO(given), encoding="utf-8")
        try:
            return run_main(evidence_add, *argv[3:], cwd=options.get("cwd"))
        finally:
            sys.stdin = saved


def _held_by_another(folder: Path) -> bool:
    """Whether another holds the exclusive lock on `folder`."""
    handle = os.open(folder, os.O_RDONLY)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    else:
        fcntl.flock(handle, fcntl.LOCK_UN)
        return False
    finally:
        os.close(handle)


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> lb.World:
    root = lb.project(tmp_path)
    (root / ".pkit/manifest.yaml").write_text(INSTALLED, encoding="utf-8")
    shutil.copytree(
        CAPABILITIES / "evidence/schemas",
        root / ".pkit/capabilities/evidence/schemas",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    pkit = route_pkit(monkeypatch, lb.backbone, EvidencePkit())
    monkeypatch.chdir(root)
    return lb.World(root, lb.InProcessEngine(root, DAY), pkit)


def opened(world: lb.World, idea: str = IDEA) -> None:
    run = world.run("research_open", idea)
    assert run.code == 0, run.err


def document(world: lb.World, name: str = "note.yaml", **change: Any) -> str:
    """The researcher's document, `DOCUMENT` with `change`, written in the workspace's
    folder as `name`; its path relative to the project root."""
    folder = world.root / WORKSPACE
    folder.mkdir(parents=True, exist_ok=True)
    data = {**DOCUMENT, **change}
    (folder / name).write_text(json.dumps(data), encoding="utf-8")
    return f"{WORKSPACE}/{name}"


def added(world: lb.World, given: str, idea: str = IDEA) -> lb.Run:
    return world.run("research_add", idea, "--from", given)


def records(world: lb.World) -> list[dict[str, Any]]:
    return world.read(EVIDENCE)["records"]


def files(world: lb.World) -> dict[str, bytes]:
    """Every file of the project, the workspace's documents among them."""
    return {
        path.relative_to(world.root).as_posix(): path.read_bytes()
        for path in sorted(world.root.rglob("*"))
        if path.is_file()
    }


# --- research open ----------------------------------------------------------------------------


def test_open_makes_the_folder_with_an_empty_evidence_file_and_records_the_location(
    world: lb.World,
) -> None:
    run = world.run("research_open", IDEA)
    assert run.code == 0, run.err
    assert run.asked == []
    assert world.read(EVIDENCE) == {"schema_version": 1, "records": []}
    assert "location: lean-business" in (world.root / lb.CONFIG).read_text(encoding="utf-8")
    assert "Opened the research folder" in run.out


def test_open_makes_the_idea_s_folder_where_there_is_none(world: lb.World) -> None:
    opened(world, ALONE)
    assert (world.root / f"lean-business/{ALONE}/research/evidence.yaml").is_file()


def test_open_leaves_a_folder_it_finds_as_it_is(world: lb.World) -> None:
    opened(world)
    (world.root / EVIDENCE).write_text(
        "schema_version: 1\nrecords: []  # kept as it lies\n", encoding="utf-8"
    )
    before = files(world)
    run = world.run("research_open", IDEA)
    assert run.code == 0, run.err
    assert files(world) == before
    assert "open already: nothing changed" in run.out


def test_open_refuses_an_idea_named_by_no_id(world: lb.World) -> None:
    before = files(world)
    run = world.run("research_open", "Meal Plan")
    assert run.code == 1
    assert files(world) == before


# --- research add -----------------------------------------------------------------------------


def test_add_saves_the_records_then_the_note_and_removes_the_document(world: lb.World) -> None:
    opened(world)
    given = document(world)
    run = added(world, given)
    assert run.code == 0, run.err
    assert run.asked == []
    assert records(world) == [{**RECORD, "note": QUOTED, "fetched_at": date(2027, 2, 28)}]
    note = world.read(NOTE)
    assert note == {
        "pkit_schema": "lean-business:research-note",
        "schema_version": 1,
        "id": "meal-plan--meal-kit-prices",
        "question": DOCUMENT["question"],
        "findings": DOCUMENT["findings"],
        "when": DAY,
    }
    assert not (world.root / given).exists()
    assert world.pkit.locked == [True]


def test_a_document_sent_twice_writes_once(world: lb.World) -> None:
    opened(world)
    assert added(world, document(world)).code == 0
    before = files(world)
    again = document(world, "again.yaml")
    run = added(world, again)
    assert run.code == 0, run.err
    assert "saved already" in run.out
    assert files(world) == before


def test_a_note_may_cite_a_record_the_folder_holds(world: lb.World) -> None:
    opened(world)
    assert added(world, document(world)).code == 0
    run = added(world, document(world, note="kit-prices-again", records=[]))
    assert run.code == 0, run.err
    assert len(records(world)) == 1


def test_a_note_whose_records_were_written_but_not_it_is_completed(world: lb.World) -> None:
    opened(world)
    assert added(world, document(world)).code == 0
    (world.root / NOTE).unlink()
    run = added(world, document(world))
    assert run.code == 0, run.err
    assert world.read(NOTE)["id"] == "meal-plan--meal-kit-prices"


def _refused(world: lb.World, given: str, said: str, idea: str = IDEA) -> None:
    before = files(world)
    run = added(world, given, idea)
    assert run.code == 1
    assert said in run.err
    assert files(world) == before


@pytest.mark.parametrize(
    ("change", "said"),
    [
        ({"findings": "Kits cost 60 EUR [ev:no-such-record].\n"}, "`[ev:no-such-record]`"),
        ({"records": [{**RECORD, "note": "mine"}]}, "gives a `note`"),
        ({"note": "Kit Prices"}, "is no id"),
        ({"note": "evidence"}, "the evidence file's own name"),
        ({"findings": " "}, "its `findings` is no words"),
        ({"when": "2027-01-01"}, "holds `when`"),
        ({"records": [{"id": "kit-box-price"}]}, "the evidence capability's add refused"),
    ],
)
def test_each_refusal_of_a_document_writes_nothing_and_keeps_it(
    world: lb.World, change: dict[str, Any], said: str
) -> None:
    opened(world)
    _refused(world, document(world, **change), said)


def test_a_held_record_that_differs_refuses_the_save_whole(world: lb.World) -> None:
    opened(world)
    assert added(world, document(world)).code == 0
    clash = [{**RECORD, "excerpt": "Other words.\n"}, {**RECORD, "id": "app-price"}]
    findings = "Kits cost 60 EUR [ev:kit-box-price], apps 4 [ev:app-price].\n"
    _refused(
        world,
        document(world, note="prices", findings=findings, records=clash),
        "kit-box-price",
    )


def test_a_note_of_that_name_with_other_words_is_refused(world: lb.World) -> None:
    opened(world)
    assert added(world, document(world)).code == 0
    _refused(world, document(world, question="What do apps charge?"), "holds other words")


def test_an_idea_with_no_research_folder_is_refused(world: lb.World) -> None:
    opened(world)
    _refused(world, document(world), "`pkit lean research open pantry`", ALONE)


def test_a_location_no_command_recorded_is_refused(world: lb.World) -> None:
    (world.root / FOLDER).mkdir()
    (world.root / EVIDENCE).write_text("schema_version: 1\nrecords: []\n", encoding="utf-8")
    _refused(world, document(world), "no command recorded where the ideas live")


def test_add_is_refused_where_the_evidence_capability_is_not_installed(world: lb.World) -> None:
    opened(world)
    (world.root / ".pkit/manifest.yaml").write_text(
        "schema_version: 1\ncomponents: []\n", encoding="utf-8"
    )
    _refused(world, document(world), "`pkit capabilities install evidence`")


def test_a_document_outside_the_workspace_s_folder_is_refused(world: lb.World) -> None:
    opened(world)
    given = document(world)
    elsewhere = world.root / "note.yaml"
    elsewhere.write_bytes((world.root / given).read_bytes())
    _refused(world, "note.yaml", "lies outside")
    _refused(world, f"{WORKSPACE}/../note.yaml", "lies outside")


def test_a_document_reached_through_a_link_is_refused(world: lb.World) -> None:
    opened(world)
    given = document(world)
    (world.root / WORKSPACE / "linked.yaml").symlink_to(world.root / given)
    _refused(world, f"{WORKSPACE}/linked.yaml", "lies outside")


def test_a_failed_note_puts_the_evidence_file_back(
    world: lb.World, monkeypatch: pytest.MonkeyPatch
) -> None:
    opened(world)
    script = lb.SCRIPT["research_add"]

    def refuse(*_args: Any, **_kwargs: Any) -> None:
        raise lb.LIB["writes"].Refused("the note's write is refused")

    monkeypatch.setattr(script.acting, "content", refuse)
    _refused(world, document(world), "the note's write is refused")


def test_a_batch_s_researchers_saving_at_once_each_keep_their_records(world: lb.World) -> None:
    """Every `pkit` call a save makes runs under the folder's lock, so saves in threads at
    once take their turns, and the in-process `pkit` meets one at a time."""
    opened(world)
    given = []
    for number in range(4):
        slug = f"source-{number}"
        given.append(
            document(
                world,
                f"note-{number}.yaml",
                note=f"question-{number}",
                findings=f"Found {number} [ev:{slug}].\n",
                records=[{**RECORD, "id": slug}],
            )
        )
    found: list[lb.Run] = []
    saves = [threading.Thread(target=lambda g=g: found.append(added(world, g))) for g in given]
    for save in saves:
        save.start()
    for save in saves:
        save.join(timeout=60)
    assert [run.code for run in found] == [0, 0, 0, 0], [run.err for run in found]
    assert sorted(record["id"] for record in records(world)) == [f"source-{n}" for n in range(4)]
    assert sorted(p.name for p in (world.root / FOLDER).iterdir()) == [
        "evidence.yaml",
        *(f"question-{n}.yaml" for n in range(4)),
    ]


def test_a_save_waits_for_the_folder_s_lock_and_reads_what_another_saved(
    world: lb.World,
) -> None:
    """Two saves to one folder: the second waits on the first's lock, then checks against
    what the first wrote, so a clash between them is refused whole."""
    opened(world)
    given = document(world)
    handle = os.open(world.root / FOLDER, os.O_RDONLY)
    fcntl.flock(handle, fcntl.LOCK_EX)
    found: list[lb.Run] = []
    second = threading.Thread(target=lambda: found.append(added(world, given)))
    try:
        second.start()
        time.sleep(0.3)
        assert second.is_alive()
        other = {**RECORD, "excerpt": "What the first save wrote.\n"}
        YAML().dump({"schema_version": 1, "records": [other]}, world.root / EVIDENCE)
    finally:
        os.close(handle)
    second.join(timeout=30)
    assert found[0].code == 1
    assert "kit-box-price" in found[0].err
    assert not (world.root / NOTE).exists()
    assert (world.root / given).is_file()


# --- the status and the check -----------------------------------------------------------------


def test_the_status_lists_each_note_with_its_question_and_day(world: lb.World) -> None:
    opened(world)
    assert added(world, document(world)).code == 0
    brief = world.run("status", IDEA)
    assert "research notes, which inform and never validate:" in brief.out
    assert f"meal-plan--meal-kit-prices, saved on 2027-03-01: {DOCUMENT['question']}" in brief.out
    assert "60 EUR" not in brief.out
    line = world.run("status")
    assert "1 research note" in line.out
    data = json.loads(world.run("status", IDEA, "--json").out)
    assert data["ideas"][0]["research"] == [
        {"id": "meal-plan--meal-kit-prices", "question": DOCUMENT["question"], "when": "2027-03-01"}
    ]


def test_an_idea_holding_only_research_waits_on_nothing(world: lb.World) -> None:
    opened(world, ALONE)
    assert added(world, document(world), ALONE).code == 0
    data = json.loads(world.run("status", ALONE, "--json").out)
    assert data["ideas"][0]["waiting"] == []
    assert data["ideas"][0]["research"][0]["id"] == "pantry--meal-kit-prices"


def test_the_check_passes_a_saved_note(world: lb.World) -> None:
    opened(world)
    assert added(world, document(world)).code == 0
    assert checks.check(world.root).findings == []


def test_the_check_fails_a_note_whose_citation_has_no_record(world: lb.World) -> None:
    opened(world)
    assert added(world, document(world)).code == 0
    (world.root / EVIDENCE).write_text("schema_version: 1\nrecords: []\n", encoding="utf-8")
    found = [(f.severity, f.label, f.location) for f in checks.check(world.root).findings]
    assert found == [("error", "research", f"{NOTE}#/findings")]


def test_the_check_fails_a_note_whose_id_is_not_its_place_s(world: lb.World) -> None:
    opened(world)
    assert added(world, document(world)).code == 0
    world.edit(NOTE, lambda data: data.__setitem__("id", "meal-plan--other"))
    found = [(f.label, f.location) for f in checks.check(world.root).findings]
    assert found == [("id", f"{NOTE}#/id")]


def test_the_check_fails_an_evidence_file_that_does_not_read(world: lb.World) -> None:
    opened(world)
    assert added(world, document(world)).code == 0
    (world.root / EVIDENCE).write_text("records: [unclosed\n", encoding="utf-8")
    found = [(f.label, f.location) for f in checks.check(world.root).findings]
    assert ("research", EVIDENCE) in found
