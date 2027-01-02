"""A build's checks, run in the clone kept of its run, and the clone checked again after
them (ADR-134 point 2).

The caller names the Task, the run and the checks. The clone, the network hosts, the head
the runner is read from and what the clone held come from the run's record alone. The
runner runs each check in the run's sandbox with no agent. With no checks named, the call
only checks the clone, as a hand-back asks right before it fetches.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from project_kit import agent_confinement, agent_runs, run_records, runner_questions, working_runs
from project_kit.agent_confinement import CLEAN, NOT_RUN, Refused
from project_kit.agent_runs import REFUSED
from project_kit.kept_clone_check import CloneCheck
from project_kit.process_exchange import Exchange
from project_kit.run_records import Record
from project_kit.runner_questions import ANSWER_SECONDS, HEAD

#: The most checks one call runs, and the form of one's name.
CHECKS = 100
_CHECK_NAME = re.compile(r"[^\x00-\x1f\x7f]{1,200}")

CANNOT_RUN = "cannot-run"

#: How one check may have ended, as the runner says it.
CHECK_ENDINGS = frozenset({"passed", "failed", "timed-out", "did-not-run"})


@dataclass(frozen=True)
class CheckAsked:
    """One check of a build: its name, the words of its command, and its limit."""

    name: str
    command: tuple[str, ...]
    limit_seconds: int

    def problem(self) -> str | None:
        if not _CHECK_NAME.fullmatch(self.name):
            return "a check's name is empty, too long, or holds a control character"
        if not self.command or not all(word and "\0" not in word for word in self.command):
            return f"the check {self.name!r} names no command, or an empty word of one"
        if not 1 <= self.limit_seconds <= agent_runs.MAX_LIMIT_SECONDS:
            return f"the check {self.name!r} has no limit a run may have"
        return None


@dataclass(frozen=True)
class ChecksRun:
    """How a build's checks ended, and the check of the clone after them. `ending` is
    `finished`, `refused` with its reason, or `cannot-run`, with each cause, where a
    prerequisite went missing since the run."""

    ending: str
    reason: str = ""
    causes: tuple[str, ...] = ()
    checks: tuple[Mapping[str, Any], ...] = ()
    check: CloneCheck = field(default_factory=lambda: CloneCheck(NOT_RUN))

    def as_json(self) -> dict[str, Any]:
        return {
            "schema_version": working_runs.DOCUMENT_VERSION,
            "ending": self.ending,
            "reason": self.reason,
            "causes": list(self.causes),
            "checks": [dict(check) for check in self.checks],
            "check": self.check.as_json(),
        }


def run_checks(
    project_root: Path,
    task: str,
    run_id: str | None,
    checks: Sequence[CheckAsked],
    exchange: Exchange | None,
) -> ChecksRun:
    """Run a build's `checks` in the clone its latest record names, one after another, and
    check the clone after them; with none, only check it (ADR-134 point 2)."""
    if (marked := working_runs.inside_a_run("")) is not None:
        return ChecksRun(REFUSED, marked)
    try:
        root = agent_confinement.run_root(project_root)
        record = run_records.latest(root, project_root, task)
    except (Refused, run_records.Unreadable) as cannot:
        return ChecksRun(REFUSED, str(cannot))
    if record is None:
        return ChecksRun(REFUSED, f"the backbone keeps no record of a run of the Task {task}")
    if checks and (reason := _why_no_checks(record, run_id, checks, exchange)) is not None:
        return ChecksRun(REFUSED, reason)
    folder = run_records.folder_of(root, record)
    try:
        runner = agent_runs.the_runner(folder / HEAD)
    except agent_runs.NoRunner as none:
        return ChecksRun(CANNOT_RUN, causes=(none.reason,))
    block = {**runner_questions.places(project_root, root, record), "action": "end"}
    asked = [
        {"name": one.name, "command": list(one.command), "limit_seconds": one.limit_seconds}
        for one in checks
    ]
    bound = sum(one.limit_seconds + agent_runs.RUNNER_MARGIN_SECONDS for one in checks)
    with working_runs.held(project_root, exchange) as descriptor:
        if asked:
            block |= {"action": "checks", "checks": asked, "exchange": descriptor}
        said, answered = runner_questions.ask(
            runner,
            folder,
            {"agent": record.agent, "working": block},
            bound=bound + ANSWER_SECONDS,
            descriptors=() if descriptor is None else (descriptor,),
        )
    if said.causes:
        return ChecksRun(CANNOT_RUN, causes=said.causes)
    nothing_left = (
        said.nothing_left or runner_questions.end_left(project_root, root, record).nothing_left
    )
    return ChecksRun(
        agent_runs.FINISHED,
        answered,
        checks=_every_check(checks, said.checks, answered),
        check=working_runs.checked(record, nothing_left, later=True),
    )


def _why_no_checks(
    record: Record, run_id: str | None, checks: Sequence[CheckAsked], exchange: Exchange | None
) -> str | None:
    """Why the build's checks are not run in the clone `record` names, or None."""
    if len(checks) > CHECKS:
        return f"at most {CHECKS} checks run in one call"
    for one in checks:
        if (problem := one.problem()) is not None:
            return problem
    if exchange is None:
        return "the checks' processes are held until the caller names them: pass the exchange"
    if not Path(record.clone).is_dir():
        return f"the clone kept for the Task {record.task} is gone"
    if run_id != record.run_id:
        return f"the run {run_id} is not the latest of its Task, which is {record.run_id}"
    if record.verdict != CLEAN:
        return "the run's own check of its clone did not find it clean"
    if record.built is not None:
        return f"the run ended built at {record.built}, and its checks have run"
    return None


def _every_check(
    asked: Sequence[CheckAsked], said: Sequence[Mapping[str, Any]], answered: str
) -> tuple[Mapping[str, Any], ...]:
    """Each check asked for, with how the runner said it ended. One it says nothing of, or
    nothing known, did not run."""
    endings: list[Mapping[str, Any]] = []
    for number, one in enumerate(asked):
        told: Mapping[str, Any] = said[number] if number < len(said) else {}
        ending, exit_code = told.get("ending"), told.get("exit_code")
        known = told.get("name") == one.name and ending in CHECK_ENDINGS
        endings.append(
            {
                "name": one.name,
                "ending": ending if known else "did-not-run",
                "exit_code": exit_code if known and isinstance(exit_code, int) else None,
                "output": str(told.get("output") or "") if known else "",
                "reason": str(told.get("reason") or "")
                if known
                else answered or "the runner says nothing of it",
            }
        )
    return tuple(endings)
