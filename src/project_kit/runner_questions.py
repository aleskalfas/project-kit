"""What the backbone asks of the runner about a working run, and what the runner says.

One request on the runner's standard input, one document back, as for any run
(`agent_runs`), each with a `working` block. The request's names an `action`: `run`, `ask`
whether a run could start, `checks`, or `end`, which ends what is left of a run and of its
checks. `RunnerSaid` is the answer's block, each part read by its own kind: one that is
another is as if it were not there, so nothing unread is taken as confirmed.
"""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from project_kit import agent_runs, command_runner, run_records
from project_kit.agent_runs import Runner
from project_kit.run_records import Record

#: The folder of a run's record that holds the default branch's head it took its rules
#: from, and the one the runner writes the run's settings in.
HEAD = "head"
RUNNER_FOLDER = "runner"

#: How long the runner may take to answer a call that starts no agent, past the limits of
#: the checks it runs: it starts the sandbox once, and ends what is left.
ANSWER_SECONDS = 180


@dataclass(frozen=True)
class RunnerSaid:
    """The `working` block of the runner's answer: whether it confirmed that nothing of the
    run or of a check is left, the harness's session, the causes it found, how each check
    ended, how many refused calls its answer reports, and why it could read no whole report
    of them from the harness."""

    nothing_left: bool = False
    session_id: str | None = None
    causes: tuple[str, ...] = ()
    checks: tuple[Mapping[str, Any], ...] = ()
    reported_calls: int = 0
    refused_calls_unread: str | None = "the runner gave no report of the refused calls"


def end_left(project_root: Path, root: Path, record: Record) -> RunnerSaid:
    """Have the runner the record's run ran end what is left of it and of its checks, and
    say whether nothing is. Where that runner cannot be asked, nothing is confirmed."""
    folder = run_records.folder_of(root, record)
    try:
        runner = agent_runs.the_runner(folder / HEAD)
    except agent_runs.NoRunner:
        return RunnerSaid()
    block = {**places(project_root, root, record), "action": "end"}
    return ask(runner, folder, {"agent": record.agent, "working": block})[0]


def places(project_root: Path, root: Path, record: Record) -> dict[str, Any]:
    """What a run's record gives the runner: its places, its id, its session and hosts."""
    folder = run_records.folder_of(root, record)
    return {
        "project_root": str(project_root.resolve()),
        "head": str(folder / HEAD),
        "folder": str(folder / RUNNER_FOLDER),
        "records": str(root / run_records.RECORDS),
        "run_id": record.run_id,
        "clone": record.clone,
        "hosts": list(record.hosts),
        "tracker_host": record.tracker_host,
        "session_id": record.session_id,
    }


def ask(
    runner: Runner,
    folder: Path,
    request: Mapping[str, Any],
    *,
    bound: float = ANSWER_SECONDS,
    descriptors: Sequence[int] = (),
) -> tuple[RunnerSaid, str]:
    """Ask the runner a question that starts no agent: what it said, and how it ended where
    it gave no answer, which is then a cause."""
    ran = command_runner.run_command(
        runner.script,
        [],
        cwd=folder / HEAD,
        extra_env={"PYTHONDONTWRITEBYTECODE": "1"},
        bound_seconds=bound,
        stdin=json.dumps({"schema_version": agent_runs.REQUEST_VERSION, **request}).encode(),
        grace_seconds=command_runner.END_GRACE_SECONDS,
        pass_fds=descriptors,
    )
    answered = agent_runs.read_answer(str(request["agent"]), runner.adapter, ran)
    said = read_said(ran.document)
    if answered.ending == agent_runs.FINISHED:
        return said, ""
    if not said.causes:
        said = dataclasses.replace(said, causes=(answered.reason,))
    return said, answered.reason


def _mapping(value: object) -> Mapping[str, Any]:
    return cast("Mapping[str, Any]", value) if isinstance(value, Mapping) else {}


def read_said(document: object) -> RunnerSaid:
    """The `working` block of the runner's answer, each part read by its own kind: one that
    is another is as if it were not there."""
    answer = _mapping(document)
    fields = _mapping(answer.get("working"))
    if not fields:
        return RunnerSaid()
    session, unread = fields.get("session_id"), fields.get("refused_calls_unread", "no report")
    return RunnerSaid(
        nothing_left=fields.get("nothing_left") is True,
        session_id=session if isinstance(session, str) else None,
        causes=tuple(cause for cause in _list(fields.get("causes")) if isinstance(cause, str)),
        checks=tuple(_mapping(check) for check in _list(fields.get("checks"))),
        reported_calls=len(_list(answer.get("refused_calls"))),
        refused_calls_unread=None if unread is None else str(unread),
    )


def _list(value: object) -> list[Any]:
    return cast("list[Any]", value) if isinstance(value, list) else []
