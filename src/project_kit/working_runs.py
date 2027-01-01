"""The working form of an agent run, and the calls about one that start no agent
(ADR-073 points 1 to 4, ADR-100 point 2, ADR-134).

A working run edits and commits in a clone the backbone makes and keeps for its caller,
the process that builds a Task (`kept_clones`). This module is the order of things:

- **`run`** makes the run's record folder, reads into it the default branch's head the
  caller names, and takes from there the runner, the settings, the hook, the permission
  model and the definition; nothing that shapes the run is read from the clone. It makes
  the clone, or for a resumed run takes the one the latest record names, keeps the
  record, starts the runner, then checks the clone (`kept_clone_check`).
- **`can_start`** says whether a run could start, or each cause it could not, by the same
  preparation (`_prepare`) and by asking the runner, which tests what its `run` tests. It
  leaves nothing behind.
- **`run_checks`** has the runner run a build's checks in the kept clone with no agent,
  then checks the clone again, or only does the second.

What the runner reads is one request with a `working` block (`_block`), whose `action` is
`run`, `ask`, `checks` or `end`. It answers as for any run, with a `working` block of its
own (`RunnerSaid`).
"""

from __future__ import annotations

import contextlib
import dataclasses
import json
import re
from collections.abc import Callable, Generator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from project_kit import (
    agent_confinement,
    agent_runs,
    build_denies,
    carried_rules,
    command_runner,
    kept_clone_check,
    kept_clones,
    process_exchange,
    run_records,
)
from project_kit import recorded_processes as rp
from project_kit.agent_confinement import NOT_RUN, Refused
from project_kit.agent_runs import NOT_STARTED, REFUSED, AgentRun, Runner
from project_kit.git_objects import ObjectReader, Unreadable
from project_kit.kept_clone_check import CloneCheck, Expected
from project_kit.process_exchange import CallerGone, Exchange
from project_kit.run_records import Record
from project_kit.runner_questions import (
    ANSWER_SECONDS,
    HEAD,
    RUNNER_FOLDER,
    RunnerSaid,
    ask,
    end_left,
    places,
    read_said,
)

#: The version of the documents these calls answer with.
DOCUMENT_VERSION = 1

#: What the run reads of the default branch's head, and the folder of the record it lies
#: in: what the methodology keeps, and the harness's own folder of the project.
HEAD_FOLDERS = (".pkit", ".claude")

#: The names in a record's folder that no progress file may take.
_TAKEN = frozenset({HEAD, RUNNER_FOLDER, agent_confinement.BIN, run_records.RECORD_FILE})

_FILE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
_HOST = re.compile(r"[A-Za-z0-9*:\[\].-]{1,255}")

NOT_CONFIRMED = (
    "what is left of the run, or of a check, could not be confirmed ended, so the clone was "
    "not checked"
)


@dataclass(frozen=True)
class Shape:
    """What shapes a working run's rules (ADR-134 point 1): the agent, the command whose
    rules hold the run, the default branch's head everything is read from, the network
    hosts, the work tracker's host, which no listed host may reach, the effort, and a
    permission given once, one native rule of the harness's. `resumes` is the Task whose
    latest run this one resumes, or None for a first one."""

    agent: str
    rules_of: str
    default_head: str
    tracker_host: str
    hosts: tuple[str, ...] = ()
    effort: str | None = None
    allow_once: str | None = None
    resumes: str | None = None

    def problems(self) -> list[str]:
        found: list[str] = []
        if not agent_runs.AGENT_NAME.fullmatch(self.agent):
            found.append(f"agent name {self.agent!r} is not a name")
        if not agent_runs.RULES_OF.fullmatch(self.rules_of):
            found.append(f"the rules of {self.rules_of!r} name no `<capability>:<command>`")
        if not agent_runs.COMMIT_ID.fullmatch(self.default_head):
            found.append(f"the default branch's head {self.default_head!r} is no full commit id")
        for host in (self.tracker_host, *self.hosts):
            if not _HOST.fullmatch(host):
                found.append(f"the host {host!r} is no host's name")
        if self.effort is not None and self.effort not in agent_runs.EFFORT_LEVELS:
            found.append(f"effort {self.effort!r} is no effort level")
        if self.allow_once is not None and not self.allow_once.strip():
            found.append("the permission given once is empty")
        return found


@dataclass(frozen=True)
class Request:
    """A working run as its caller asks for it: its shape, the brief, the Task, the branch
    and the commit its clone is made at, which a resumed run leaves out, the name of the
    progress file, and the limits."""

    shape: Shape
    brief: str
    task: str
    progress: str
    limit_seconds: int
    idle_seconds: int
    branch: str | None = None
    commit: str | None = None

    def problems(self) -> list[str]:
        found = self.shape.problems()
        if not self.brief.strip() or "\0" in self.brief:
            found.append("the brief is empty, or holds a NUL character")
        if not run_records.TASK.fullmatch(self.task):
            found.append(f"the Task {self.task!r} is no plain name")
        if not _FILE_NAME.fullmatch(self.progress) or self.progress in _TAKEN:
            found.append(f"the progress file's name {self.progress!r} is not one a run may take")
        for what, seconds in (("limit", self.limit_seconds), ("idle limit", self.idle_seconds)):
            if not 1 <= seconds <= agent_runs.MAX_LIMIT_SECONDS:
                found.append(f"the {what} must be from 1 to {agent_runs.MAX_LIMIT_SECONDS} seconds")
        placed = (self.branch, self.commit)
        if self.shape.resumes is not None:
            if placed != (None, None) or self.shape.resumes != self.task:
                found.append("a resumed run names no branch and no commit, and its own Task")
        elif self.branch is None or self.commit is None:
            found.append("a first run names the branch and the commit its clone is made at")
        elif not agent_runs.COMMIT_ID.fullmatch(self.commit):
            found.append(f"the commit {self.commit!r} is no full commit id")
        return found


@dataclass(frozen=True)
class WorkingRun:
    """How a working run ended, for its caller: the run's document (`AgentRun`), and the
    working form's own part. `refused_calls` carries each call's mark, and
    `refused_calls_unread` says why no whole report of them could be read, None where one
    could. `clone` is None where the run was refused or never started, and no clone is
    kept of it."""

    run: AgentRun
    task: str
    run_id: str | None = None
    clone: str | None = None
    session_id: str | None = None
    check: CloneCheck = field(default_factory=lambda: CloneCheck(NOT_RUN))
    refused_calls_unread: str | None = None
    causes: tuple[str, ...] = ()

    def as_json(self) -> dict[str, Any]:
        return {
            **self.run.as_json(),
            "form": "working",
            "task": self.task,
            "run_id": self.run_id,
            "clone": self.clone,
            "session_id": self.session_id,
            "check": self.check.as_json(),
            "refused_calls_unread": self.refused_calls_unread,
            "causes": list(self.causes),
        }


@dataclass
class _Prepared:
    """What a run is prepared from, and each cause that would refuse it, never only the
    first. A part that could not be had is None, and a cause says why."""

    causes: list[str] = field(default_factory=list[str])
    runner: Runner | None = None
    denies: build_denies.BuildDenies | None = None
    model_denies: tuple[dict[str, Any], ...] = ()
    carried: str = ""
    resumed: Record | None = None


# --- what each call asks -----------------------------------------------------------------


def can_start(project_root: Path, shape: Shape) -> list[str]:
    """Each cause that would refuse a working run of `shape` before its harness starts, or
    a build's check; none where it can start (ADR-134 point 1). Leaves nothing behind."""
    if (marked := inside_a_run(shape.agent)) is not None:
        return [marked]
    if problems := shape.problems():
        return problems
    try:
        root = agent_confinement.run_root(project_root)
        system = rp.this_system()
        asking = agent_confinement.reader(project_root, system)
        agent_confinement.remove_stale(root, asking, system)
        folder = agent_confinement.make_run_folder(root, asking, system)
    except Refused as refused:
        return [refused.reason]
    try:
        prepared = _prepare(project_root, root, folder, shape)
        if prepared.runner is None or prepared.denies is None:
            return prepared.causes
        said, _ = ask(
            prepared.runner,
            folder,
            {
                "agent": shape.agent,
                "effort": shape.effort,
                "working": _block("ask", project_root, root, folder, shape, prepared),
            },
        )
        return [*prepared.causes, *said.causes]
    finally:
        agent_confinement.remove_tree(folder)


def run(project_root: Path, request: Request, exchange: Exchange) -> WorkingRun:
    """Run one agent in a clone kept for the caller at the other end of `exchange`. Never
    raises for what the runner or the harness did."""
    if (marked := inside_a_run(request.shape.agent)) is not None:
        return _refused(request, [marked])
    if problems := request.problems():
        return _refused(request, problems)
    try:
        root = agent_confinement.run_root(project_root)
        folder = run_records.new_folder(root, project_root, request.task)
    except (Refused, run_records.Unreadable) as cannot:
        return _refused(request, [str(cannot)], getattr(cannot, "cause", None))
    try:
        prepared = _prepare(project_root, root, folder, request.shape, request.commit)
        if prepared.causes:
            agent_confinement.remove_tree(folder)
            return _refused(request, prepared.causes)
        record = _recorded(project_root, root, folder, request, prepared, exchange)
    except Refused as refused:
        agent_confinement.remove_tree(folder)
        return _refused(request, [refused.reason], refused.cause)
    except BaseException:
        agent_confinement.remove_tree(folder)
        raise
    # From here the record and the clone stand, however this command ends, for the caller's
    # next call to act on. Only a run that never started leaves neither.
    ran = _run_recorded(project_root, root, request, prepared, record, exchange)
    if ran.clone is None:
        agent_confinement.remove_tree(folder)
        if prepared.resumed is None:
            kept_clones.remove(Path(record.clone))
    return ran


# --- preparing a run ---------------------------------------------------------------------


def inside_a_run(agent: str) -> str | None:
    """Why no working run, and no call about one, is made from here, or None."""
    if agent_runs.inside_a_run(agent, confined=False) is not None:
        return agent_runs.INSIDE_A_RUN
    if command_runner.inherited_deadline() is not None:
        return (
            "this runs inside a command the backbone runs, whose bound and kill the harness "
            "would escape: an agent run starts only outside one"
        )
    return None


def _prepare(
    project_root: Path, root: Path, folder: Path, shape: Shape, commit: str | None = None
) -> _Prepared:
    """Read into `folder` the default branch's head `shape` names, and everything the run
    takes from it. `commit` is the one a first run's clone is made at, where it is known."""
    prepared = _Prepared()
    if shape.resumes is not None:
        _find_resumed(project_root, root, shape, prepared)
    head = folder / HEAD
    try:
        _write_head(project_root, folder, shape.default_head)
    except (OSError, Unreadable, Refused) as exc:
        prepared.causes.append(f"the default branch's head cannot be read: {exc}")
        return prepared
    try:
        prepared.runner = agent_runs.the_runner(head)
    except agent_runs.NoRunner as none:
        prepared.causes.append(none.reason)
    denies = build_denies.read(head, shape.rules_of)
    if isinstance(denies, str):
        prepared.causes.append(denies)
    else:
        prepared.denies = denies
    try:
        prepared.model_denies = build_denies.model_denies(head, shape.agent)
    except Exception as exc:  # the head's permission core, whatever it raises
        prepared.causes.append(f"the permission model of the default branch's head: {exc}")
    if prepared.runner is not None:
        try:
            prepared.carried = carried_rules.compose(
                project_root,
                shape.default_head,
                prepared.runner.adapter,
                _clone_holds(project_root, prepared.resumed, commit),
            )
        except carried_rules.CannotCarry as cannot:
            prepared.causes.append(
                f"the run cannot carry the project's operational rules whole: {cannot} "
                "(ADR-123 point 5)"
            )
    return prepared


def _clone_holds(
    project_root: Path, resumed: Record | None, commit: str | None
) -> Callable[[str], bool]:
    """Whether the run's clone holds a file: the resumed run's clone, or the one made at
    `commit`. Where neither is known yet, it is taken to, as the longer text."""

    def holds(path: str) -> bool:
        if resumed is not None:
            return (Path(resumed.clone) / path).is_file()
        if commit is None:
            return True
        listed = agent_confinement.run_git(
            project_root, "ls-tree", "--name-only", commit, "--", path
        )
        return not isinstance(listed, str) and path in listed

    return holds


def _write_head(project_root: Path, folder: Path, commit: str) -> None:
    """Write the folders a run reads of the commit's tree into `folder`, with a `pkit` that
    runs over them, for the runner's own questions."""
    objects = agent_confinement.run_git(project_root, "rev-parse", "--git-path", "objects")
    if isinstance(objects, str):
        raise Unreadable(objects)
    reader = ObjectReader((project_root / objects[0]).resolve(), folder / "objects")
    try:
        if not reader.holds(commit):
            raise Unreadable(f"the repository holds no commit {commit}")
        head = folder / HEAD
        head.mkdir(mode=0o700)
        reader.write(reader.tree(commit, *HEAD_FOLDERS), head)
    finally:
        agent_confinement.remove_tree(folder / "objects")
    agent_confinement.write_pkit(folder, head)


def _find_resumed(project_root: Path, root: Path, shape: Shape, prepared: _Prepared) -> None:
    """The latest record of the Task the run resumes, or why it cannot be resumed."""
    task = cast("str", shape.resumes)
    try:
        record = run_records.latest(root, project_root, task)
    except (Refused, run_records.Unreadable) as cannot:
        prepared.causes.append(str(cannot))
        return
    if record is None:
        prepared.causes.append(f"the backbone keeps no record of a run of the Task {task}")
        return
    if record.default_head != shape.default_head:
        prepared.causes.append(
            f"the run of the Task {task} took its rules from {record.default_head}, and a "
            "resumed run keeps them (ADR-073 point 7)"
        )
    if record.agent != shape.agent or record.rules_of != shape.rules_of:
        prepared.causes.append(f"the run of the Task {task} was of another agent or command")
    if record.session_id is None:
        prepared.causes.append(f"the record of the Task {task} keeps no session to resume")
    if not Path(record.clone).is_dir():
        prepared.causes.append(f"the clone kept for the Task {task} is gone")
    if caller_state(project_root, record)[0] != rp.ENDED:
        prepared.causes.append(
            f"the caller of the latest run of the Task {task} runs, or cannot be told ended"
        )
    prepared.resumed = record


def caller_state(project_root: Path, record: Record) -> tuple[str, str | None]:
    """Whether the run's caller runs, by the backbone's reading of its name, and why where
    it cannot tell. Its last word stands for its end (ADR-133 point 2)."""
    if record.last_word:
        return rp.ENDED, None
    if record.caller is None:
        return rp.CANNOT_TELL, "the record names no process as the run's caller"
    system = rp.this_system()
    asking = agent_confinement.reader(project_root, system)
    [answer] = rp.read([record.caller], asking, system)
    return answer.state, answer.why


# --- running it --------------------------------------------------------------------------


def _recorded(
    project_root: Path,
    root: Path,
    folder: Path,
    request: Request,
    prepared: _Prepared,
    exchange: Exchange,
) -> Record:
    """Make the clone, or take the resumed run's, and keep the run's record. Raises
    `Refused`, leaving no clone it made."""
    shape, resumed = request.shape, prepared.resumed
    if resumed is not None:
        clone, branch, commit = Path(resumed.clone), resumed.branch, resumed.commit
    else:
        branch, commit = cast("str", request.branch), cast("str", request.commit)
        clone = kept_clones.make(
            root, project_root, branch=branch, commit=commit, default_head=shape.default_head
        )
    try:
        baseline = kept_clone_check.baseline(clone) if resumed is None else resumed.baseline
        record = Record(
            run_id=folder.name,
            caller_clone=str(project_root.resolve()),
            task=request.task,
            clone=str(clone),
            branch=branch,
            commit=commit,
            default_head=shape.default_head,
            agent=shape.agent,
            rules_of=shape.rules_of,
            hosts=shape.hosts,
            tracker_host=shape.tracker_host,
            baseline=baseline,
            caller=_name_of_caller(project_root, exchange),
            session_id=None if resumed is None else resumed.session_id,
        )
        run_records.keep(root, record)
    except (OSError, Unreadable) as exc:
        if resumed is None:
            kept_clones.remove(clone)
        raise Refused(f"the run's record cannot be kept: {exc}") from exc
    return record


def _name_of_caller(project_root: Path, exchange: Exchange) -> str | None:
    pid = exchange.caller()
    return None if pid is None else _namer(project_root)(pid).name


def _namer(project_root: Path) -> Callable[[int], rp.Named]:
    """What names a process by its id, for this repository (ADR-103 point 2)."""
    system = rp.this_system()
    asking = agent_confinement.reader(project_root, system)

    def name(pid: int) -> rp.Named:
        return rp.name(pid, asking, system)

    return name


@contextlib.contextmanager
def held(project_root: Path, exchange: Exchange | None) -> Generator[int | None]:
    """The runner's end of the exchange that holds each process it starts, or None."""
    if exchange is None:
        yield None
        return
    with process_exchange.relayed(exchange, _namer(project_root)) as descriptor:
        yield descriptor


def _run_recorded(
    project_root: Path,
    root: Path,
    request: Request,
    prepared: _Prepared,
    record: Record,
    exchange: Exchange,
) -> WorkingRun:
    """Start the runner for the run `record` names, then end what is left, check the clone
    and keep what was found."""
    folder = run_records.folder_of(root, record)
    runner, shape = cast("Runner", prepared.runner), request.shape
    progress = folder / request.progress
    try:
        exchange.tell(
            {
                "event": "run",
                "run_id": record.run_id,
                "clone": record.clone,
                "progress": str(progress),
            }
        )
    except CallerGone as gone:
        return _refused(request, [f"the run's caller is gone: {gone}"])
    block = {
        **_block("run", project_root, root, folder, shape, prepared),
        **places(project_root, root, record),
        "progress": str(progress),
        "idle_seconds": request.idle_seconds,
        "resume": prepared.resumed is not None,
    }
    with held(project_root, exchange) as descriptor:
        ran = command_runner.run_command(
            runner.script,
            [],
            cwd=folder / HEAD,
            extra_env={"PYTHONDONTWRITEBYTECODE": "1"},
            bound_seconds=request.limit_seconds + agent_runs.RUNNER_MARGIN_SECONDS + ANSWER_SECONDS,
            stdin=json.dumps(
                {
                    "schema_version": agent_runs.REQUEST_VERSION,
                    "agent": shape.agent,
                    "brief": request.brief,
                    "limit_seconds": request.limit_seconds,
                    "effort": shape.effort,
                    "carried_rules": prepared.carried,
                    "working": {**block, "exchange": descriptor},
                }
            ).encode("utf-8"),
            grace_seconds=command_runner.END_GRACE_SECONDS,
            pass_fds=() if descriptor is None else (descriptor,),
        )
    answered = agent_runs.read_answer(shape.agent, runner.adapter, ran)
    said = read_said(ran.document)
    # A run the runner ended at its start report did run, and names its session.
    if answered.ending in (REFUSED, NOT_STARTED) and said.session_id is None:
        return WorkingRun(answered, request.task, causes=said.causes or (answered.reason,))
    nothing_left = said.nothing_left or end_left(project_root, root, record).nothing_left
    check = checked(record, nothing_left, later=False)
    marked, unread = _marked(folder / HEAD, prepared, answered, said)
    ran_record = dataclasses.replace(
        record,
        session_id=said.session_id or record.session_id,
        verdict=check.verdict,
        head=check.head,
    )
    try:
        run_records.keep(root, ran_record)
    except OSError as exc:
        check = dataclasses.replace(
            check,
            verdict=agent_confinement.BREACH,
            changes=(*check.changes, f"the run's record cannot keep the check: {exc}"),
        )
    return WorkingRun(
        dataclasses.replace(answered, refused_calls=marked),
        request.task,
        run_id=record.run_id,
        clone=record.clone,
        session_id=ran_record.session_id,
        check=check,
        refused_calls_unread=unread,
    )


def _marked(
    head: Path, prepared: _Prepared, answered: AgentRun, said: RunnerSaid
) -> tuple[tuple[Mapping[str, str], ...], str | None]:
    """Each refused call with its mark (ADR-134 point 3), and why no whole report could be
    read, or None where one could."""
    denies = cast("build_denies.BuildDenies", prepared.denies)
    marked = tuple(
        {**call, "build_denies": build_denies.mark(head, denies, call["tool"], call["input"])}
        for call in answered.refused_calls
    )
    unread = said.refused_calls_unread
    if unread is None and said.reported_calls != len(marked):
        unread = "the report of the refused calls holds one that cannot be read"
    return marked, unread


# --- what the run's document and request hold -----------------------------------------------------


def _block(
    action: str,
    project_root: Path,
    root: Path,
    folder: Path,
    shape: Shape,
    prepared: _Prepared,
) -> dict[str, Any]:
    """What the runner builds a run's settings from, the same for a run and for the
    question whether one can start."""
    denies = prepared.denies
    return {
        "action": action,
        "project_root": str(project_root.resolve()),
        "head": str(folder / HEAD),
        "folder": str(folder / RUNNER_FOLDER),
        "records": str(root / run_records.RECORDS),
        "pkit_folder": str(folder / agent_confinement.BIN),
        "denies": [] if denies is None else [*denies.native(), *prepared.model_denies],
        "hosts": list(shape.hosts),
        "tracker_host": shape.tracker_host,
        "allow_once": shape.allow_once,
        "session_id": None if prepared.resumed is None else prepared.resumed.session_id,
        "clone": None if prepared.resumed is None else prepared.resumed.clone,
    }


def checked(record: Record, nothing_left: bool, *, later: bool) -> CloneCheck:
    """The check of the record's clone, made only where nothing of the run is left. A
    `later` check than the run's own holds the branch's head to the one that check saw."""
    if not nothing_left:
        return CloneCheck(NOT_RUN, (NOT_CONFIRMED,))
    expected = Expected(
        record.baseline,
        record.branch,
        record.commit,
        record.default_head,
        record.head if later else None,
    )
    return kept_clone_check.check(Path(record.clone), expected)


def _refused(request: Request, causes: Sequence[str], cause: str | None = None) -> WorkingRun:
    """A run refused before its runner started, with every cause."""
    return WorkingRun(
        AgentRun(request.shape.agent, REFUSED, reason="; ".join(causes), refusal_cause=cause),
        request.task,
        causes=tuple(causes),
    )
