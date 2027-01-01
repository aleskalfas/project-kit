"""The run command's call that starts no agent: what the backbone keeps of a Task's working
runs in one clone, and the words their caller gives (ADR-100 point 2, ADR-133 points 1, 2).

`look` ends what is left of every live run the backbone keeps of the Task, through the
runner each ran under, and answers with what the latest record names. It ends nothing while
the latest run's caller runs, or cannot be told ended, and says so.

`tell` takes one word of a caller:

- `built`: the latest run ended built, at the commit its own check saw;
- `cleared`: no hand-back will bring those commits back any more;
- `brought-back`: the clone's commits came back, so the clone goes, and with it every
  record that names it, once nothing of the run is left;
- `last-word`: the caller of one run writes and posts nothing more, and counts as ended.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from project_kit import agent_confinement, kept_clones, run_records, runner_questions, working_runs
from project_kit import recorded_processes as rp
from project_kit.agent_confinement import CLEAN, Refused
from project_kit.run_records import Record, Unreadable

BUILT = "built"
CLEARED = "cleared"
BROUGHT_BACK = "brought-back"
LAST_WORD = "last-word"
WORDS = (BUILT, CLEARED, BROUGHT_BACK, LAST_WORD)

#: What the call found or did.
DONE = "done"
NONE_FOUND = "none-found"
UNREADABLE = "unreadable"
CALLER_LIVES = "caller-lives"
NOT_TAKEN = "not-taken"


def look(project_root: Path, task: str) -> dict[str, Any]:
    """End what is left of the Task's runs in this clone, and say what the latest names."""
    try:
        root = agent_confinement.run_root(project_root)
        latest = run_records.latest(root, project_root, task)
    except (Refused, Unreadable) as cannot:
        return _answer(UNREADABLE, str(cannot))
    if latest is None:
        return _answer(NONE_FOUND, f"the backbone keeps no record of a run of the Task {task}")
    state, why = working_runs.caller_state(project_root, latest)
    if state != rp.ENDED:
        said = "runs" if state == rp.RUNNING else f"cannot be told ended: {why}"
        return _answer(CALLER_LIVES, f"the latest run's caller {said}", latest)
    records, unread = run_records.live(root, project_root, task)
    nothing_left = not unread and all(
        runner_questions.end_left(project_root, root, record).nothing_left for record in records
    )
    reason = "" if nothing_left else "; ".join(unread) or working_runs.NOT_CONFIRMED
    named = latest if latest in records else None
    return _answer(DONE, reason, named, nothing_left=nothing_left)


def tell(project_root: Path, task: str, word: str, run_id: str | None) -> dict[str, Any]:
    """Keep the caller's `word` of the run `run_id`, or of the latest one where it is None."""
    try:
        root = agent_confinement.run_root(project_root)
        latest = run_records.latest(root, project_root, task)
        records, _ = run_records.live(root, project_root, task)
    except (Refused, Unreadable) as cannot:
        return _answer(UNREADABLE, str(cannot))
    named = [record for record in records if run_id in (None, record.run_id)]
    if latest is None or not named:
        return _answer(NONE_FOUND, "the backbone keeps no such run of the Task")
    record = named[0]
    if word != LAST_WORD and record.run_id != latest.run_id:
        return _answer(NOT_TAKEN, f"the latest run of the Task is {latest.run_id}", latest)
    if word == BROUGHT_BACK:
        return _bring_down(project_root, root, record)
    if word == BUILT and (record.verdict != CLEAN or record.head is None):
        return _answer(NOT_TAKEN, "the run's own check did not find its clone clean", record)
    changes: Mapping[str, Any] = {
        BUILT: {"built": record.head},
        CLEARED: {"built": None},
        LAST_WORD: {"last_word": True},
    }[word]
    told = dataclasses.replace(record, **changes)
    try:
        run_records.keep(root, told)
    except OSError as exc:
        return _answer(NOT_TAKEN, f"the record cannot keep the word: {exc}", record)
    return _answer(DONE, "", told)


def _bring_down(project_root: Path, root: Path, record: Record) -> dict[str, Any]:
    """Remove the clone whose commits came back, and its records."""
    if record.built is None:
        return _answer(NOT_TAKEN, "the record keeps no commit the run ended built at", record)
    if not runner_questions.end_left(project_root, root, record).nothing_left:
        return _answer(NOT_TAKEN, working_runs.NOT_CONFIRMED, record, nothing_left=False)
    run_records.forget(root, record)
    kept_clones.remove(Path(record.clone))
    return _answer(DONE, "", nothing_left=True)


def _answer(
    ending: str, reason: str, record: Record | None = None, *, nothing_left: bool | None = None
) -> dict[str, Any]:
    """The call's document. `nothing_left` is None where it did not look."""
    run = None if record is None else record.as_json()
    if run is not None:
        del run["baseline"], run["schema_version"]
    return {
        "schema_version": working_runs.DOCUMENT_VERSION,
        "ending": ending,
        "reason": reason,
        "nothing_left": nothing_left,
        "run": run,
    }
