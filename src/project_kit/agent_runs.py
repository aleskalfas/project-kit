"""The backbone's run command: a command starts an agent only through it (ADR-066).

No command calls a harness. A capability asks `pkit agents run` to run an agent,
and the backbone starts the runner the project's adapter registers, which
starts the harness (ADR-066 point 1). This module is that command's work:

- **Finding the runner.** An adapter registers its runner in its package's
  `commands:` tree under one fixed reference, `RUNNER_REFERENCE`. The backbone
  finds it with its one lookup of that tree (`command_runner`). Where no
  registered adapter has one, the run is refused and names the adapters. Where
  more than one has one, it is refused too, until a record says how a project
  names its harness. An adapter's name must be a plain name, and its runner's
  script must lie inside its folder, or no runner of it is run.
- **Running it.** The runner runs under the agent-run policy of the one command
  runner (ADR-057 point 5): no arguments, the request as one JSON document on
  standard input, the caller's environment unchanged but for the run's
  deadline, from the project root, bounded by the run's limit plus
  `RUNNER_MARGIN_SECONDS`, the time the runner keeps to end the harness and
  answer. The environment gains one thing more where the definition the run starts
  names an agent category: a `pkit` of this backbone's own, first on the runner's
  path, or the variable that tells its resolver to ask none (`agents_pkit`,
  ADR-124 point 1). Every form takes it alike, a looking run too. A confined
  run's runner runs from the clone's root instead, and
  Python writes no bytecode there, so the check reads no file the runner's
  own imports wrote. An unconfined run whose folder is a project's root, such
  as a clone at a commit, takes the runner that project registers and runs it
  from there (`_unconfined_root`), so the runner picks a shipped agent's
  definition in that tree. Past that bound, or on an interrupt, the runner is
  asked to stop, so it ends the harness it started, and is killed after
  `END_GRACE_SECONDS`. A run inside a command the backbone runs is refused:
  that run's kill asks nothing first, so the harness would escape it.
- **Holding its caller's lock** (ADR-125 point 1). Where the caller passes the
  lock of its entry in the register of the clone's runs, the command holds it
  from before it looks for a runner until it ends, and passes it to nothing it
  starts (`run_lock`). A lock that cannot be held refuses the run.
- **Reading its answer.** The runner answers with one JSON document
  (`ANSWER_VERSION`): how the run ended, the harness's exit, the agent's
  output, the harness's diagnostics and a reason, and the calls the harness
  refused where it reports them. Anything else is a run with no answer, and
  the document says how the runner ended.
- **The marker of a run** (ADR-066 point 8). A run is a leaf. The runner sets
  `MARKER_ENV` in the harness's environment, so every process of the run
  inherits it. The run command refuses whenever it is set, empty included,
  before it reads or writes anything. Nothing in the backbone sets it.
- **A confined run is held offline** (ADR-122 point 1). The run command sets
  `HELD_OFFLINE`, the part of the offline marker a command reads, in a confined
  run's runner's environment, and the runner keeps it in the harness's. So no
  call of the means in the run starts a command that reads over the network.

What crosses the boundary is ADR-066 point 2's, in three forms:

- **Unconfined:** the agent, the brief, the folder the run runs in, a
  wall-clock limit, and an effort level where one is set. The review
  command's runs take this form (ADR-066 point 10). A caller may also ask for
  the person's local settings: the backbone then names the project root as
  the checkout they come from, and the runner, which alone knows the file its
  harness keeps them in, carries them into the folder (ADR-066 points 1 and 10).
  - **In a reviewer's clone** (ADR-102): in place of the folder, the commit,
    the remote and the references of a clone made for the run
    (`review_clones.ReviewerClone`). The review command asks for one for each
    reviewer it runs in a seat's clone, the project the command runs in. The
    backbone makes the clone from the code host, at the commit, and removes it
    once the run ends (`review_clones`). It runs the runner the clone
    registers, from the clone's root, and names it the project as the checkout
    the local settings come from, and as the seat's clone whose settings give
    the run's rules, with the folder beside the clone it writes them in.
- **Confined:** the same without the folder, and in its place the commit, the
  command whose run rules hold the run (`<capability>:<command>`), and the
  folder the run's files go to. The backbone makes a clone at the commit,
  reads the run's rules there, composes the operational rules the agent's
  instructions end with (`carried_rules`, ADR-123), starts the runner the
  clone's adapter registers, checks the clone after the run, and copies the
  run's files (`agent_confinement`, ADR-066 points 6 and 7).
- **Looking** (ADR-132): the same without the folder, and in its place the files the
  agent may open, each with its name in the run's folder. The backbone makes the
  folder, copies the files in and removes it after the run (`looking_runs`). It hands
  the agent's message on only where the runner says that it is not withheld.

The document the command writes for its caller (`AgentRun.as_json`) is the
contract. A caller decides on its `ending`, never on the exit code. For a
confined run, it reads the check's verdict before it trusts the run's files. For a
looking run, it reads `withheld` before it takes the output, a stranger's words.
A refused run names, as `refusal_cause`, `agent_confinement.RUN_FOLDER` where
the backbone could not make or write its folder for the run, as from inside a
sandbox on Linux, so the caller can name a run started outside one.
"""

from __future__ import annotations

import dataclasses
import json
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from project_kit import (
    agent_confinement,
    agent_policy,
    agents_pkit,
    carried_rules,
    command_runner,
    looking_runs,
    review_clones,
    run_lock,
    validators,
)
from project_kit.agent_confinement import CHECK_NOT_RUN, Check, Confinement
from project_kit.agent_run_bounds import MAX_LIMIT_SECONDS, RUNNER_MARGIN_SECONDS
from project_kit.command_runner import END_GRACE_SECONDS, Ending, registered_commands
from project_kit.looking_runs import Handed
from project_kit.manifest import read_backbone_manifest
from project_kit.review_clones import ReviewerClone

#: The reference under which an adapter registers its runner in its `commands:`
#: tree (ADR-066 point 1). One fixed reference, so the backbone finds a runner
#: by its one lookup and never by a file's name.
RUNNER_REFERENCE = "run-agent"

#: The version of the request the backbone writes to the runner, of the answer
#: it reads back, and of the document it writes for its caller. A reader refuses
#: a version it does not know.
REQUEST_VERSION = 1
ANSWER_VERSION = 1
DOCUMENT_VERSION = 1

#: The effort levels a run may set, the methodology's vocabulary (the agents
#: README, "Model and effort"), held once in `agent_policy`.
EFFORT_LEVELS = agent_policy.EFFORT_LEVELS

#: An agent's name: a letter or digit, then letters, digits, dots, underscores
#: and hyphens. So no name reads as a flag, a path or a second argument.
AGENT_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")

#: The marker of a run (ADR-066 point 8). The runner sets it in the harness's
#: environment; the run command refuses wherever it is set, empty included.
MARKER_ENV = "PKIT_AGENT_RUN"

#: What holds a confined run offline (ADR-122 point 1): the part of the offline
#: marker a command reads, set in the runner's environment, which the runner
#: keeps in the harness's. Every process of the run inherits it, so a call of
#: the means in the run starts no command that reads over the network.
HELD_OFFLINE: Mapping[str, str] = {
    validators.OFFLINE_VARIABLE: validators.OFFLINE_MARKER[validators.OFFLINE_VARIABLE]
}

#: A confined run's commit: a full commit id.
COMMIT_ID = re.compile(r"[0-9a-f]{40}")

#: The command whose run rules hold a confined run: a capability's name and one
#: of its commands, each a plain name.
RULES_OF = re.compile(r"[a-z][a-z0-9-]{0,63}:[a-z][a-z0-9-]{0,63}")

#: What the run command refuses with when the marker is set.
INSIDE_A_RUN = (
    f"`{MARKER_ENV}` is set, so this runs inside an agent run, and a run starts no other "
    "agent (ADR-066 point 8). Nothing was read or written"
)

# How a run ended (ADR-066 point 2). The runner answers with the first four;
# the fifth is the backbone's, for a runner that gave no answer it could read.
FINISHED = "finished"  # the harness ran and exited: `exit_code` is its exit
NOT_STARTED = "not-started"  # the harness, or the runner, could not be started
TIMED_OUT = "timed-out"  # stopped at its limit, with the processes the runner reaches
REFUSED = "refused"  # refused before it started, with the reason
NO_ANSWER = "no-answer"  # the runner ended without an answer; what ran is not known
RUNNER_ENDINGS = (FINISHED, NOT_STARTED, TIMED_OUT, REFUSED)
ENDINGS = (*RUNNER_ENDINGS, NO_ANSWER)


@dataclass(frozen=True)
class Request:
    """What a caller passes for one run (ADR-066 point 2).

    An unconfined run names its `folder`, and may name the checkout the
    person's local settings are carried from into it (`local_settings_from`).
    A run in a reviewer's clone names none of these, and names instead the
    clone (`review`, ADR-102). A confined run names neither, and names instead
    the `commit`, the command whose run rules hold it (`rules_of`, as
    `<capability>:<command>`) and the folder its files go to (`files_to`). A looking
    run names none of these, and names instead the files it `looks` at (ADR-132).

    In each form the caller may pass the `lock` of its entry in the register of
    the clone's runs, by the descriptor this process inherited (ADR-125 point 1).
    It is this process's to hold, so no runner's request names it."""

    agent: str
    brief: str
    folder: Path | None
    limit_seconds: int
    effort: str | None = None
    commit: str | None = None
    rules_of: str | None = None
    files_to: Path | None = None
    local_settings_from: Path | None = None
    review: ReviewerClone | None = None
    looks: tuple[Handed, ...] = ()
    lock: int | None = None

    @property
    def confined(self) -> bool:
        """Whether the run is confined: it names no folder to run in, nor a
        reviewer's clone, nor files to look at."""
        return self.folder is None and self.review is None and not self.looks

    def problem(self, target_root: Path | None = None) -> str | None:
        """Why the request cannot be run as it stands, or None. The CLI checks the
        same through its options; this holds for any other caller. With
        `target_root`, a confined run's commit must be one that repository holds."""
        if not AGENT_NAME.fullmatch(self.agent):
            return (
                f"agent name {self.agent!r} is not a name: a letter or digit, then letters, "
                "digits, '.', '_' or '-'"
            )
        if not self.brief.strip():
            return "the brief is empty"
        if "\0" in self.brief:
            return "the brief holds a NUL character"
        if isinstance(self.limit_seconds, bool) or not 1 <= self.limit_seconds <= MAX_LIMIT_SECONDS:
            return f"the limit must be from 1 to {MAX_LIMIT_SECONDS} seconds"
        if self.effort is not None and self.effort not in EFFORT_LEVELS:
            return f"effort {self.effort!r} is not one of {', '.join(EFFORT_LEVELS)}"
        if self.looks:
            named = (self.folder, self.commit, self.rules_of, self.files_to, self.review)
            if any(value is not None for value in (*named, self.local_settings_from)):
                return (
                    "a looking run names the files it may open, and no folder, commit, rules, "
                    "folder for its files, reviewer's clone or local settings"
                )
            return looking_runs.problem(self.looks)
        if self.review is not None:
            named = (self.folder, self.commit, self.rules_of, self.files_to)
            if named != (None, None, None, None) or self.local_settings_from is not None:
                return (
                    "a run in a reviewer's clone names no folder, commit, rules or folder for "
                    "its files, and asks for no local settings: the backbone carries them in"
                )
            return self.review.problem()
        if self.folder is not None:
            if (self.commit, self.rules_of, self.files_to) != (None, None, None):
                return (
                    "a run names a folder to run in, or a commit, the rules of a command and a "
                    "folder for its files, never both"
                )
            if not self.folder.is_absolute() or not self.folder.is_dir():
                return f"the folder {self.folder} is not a directory"
            source = self.local_settings_from
            if source is not None and (not source.is_absolute() or not source.is_dir()):
                return f"the checkout the local settings come from, {source}, is not a directory"
            return None
        if self.local_settings_from is not None:
            return (
                "a confined run loads none of the person's settings, so it takes no local settings"
            )
        return self._confined_problem(target_root)

    def _confined_problem(self, target_root: Path | None) -> str | None:
        """Why a confined request cannot be run, or None."""
        if self.commit is None or self.rules_of is None or self.files_to is None:
            return (
                "a run names a folder to run in, or a commit, the rules of a command and a "
                "folder for its files, all three"
            )
        if not COMMIT_ID.fullmatch(self.commit):
            return f"the commit {self.commit!r} is not a full commit id, 40 lowercase hex digits"
        if not RULES_OF.fullmatch(self.rules_of):
            return (
                f"the rules of {self.rules_of!r} name no command: a capability's name and one of "
                "its commands, as `<capability>:<command>`"
            )
        if not self.files_to.is_absolute() or not self.files_to.is_dir():
            return f"the folder for the run's files, {self.files_to}, is not a directory"
        if target_root is not None and not agent_confinement.holds_commit(target_root, self.commit):
            return f"the repository holds no commit {self.commit}"
        return None

    def as_json(
        self,
        confined: Mapping[str, Any] | None = None,
        carried: str | None = None,
        seat_permissions: Mapping[str, str] | None = None,
        looking: Path | None = None,
    ) -> dict[str, Any]:
        """The request as the runner reads it on standard input: with the folder,
        and the checkout the local settings come from where one is named, or,
        for a confined run, with the `confined` block in their place
        (`agent_confinement.request_block`) and `carried_rules`, the text the
        agent's instructions end with (ADR-123 point 2). A request that asks for no local
        settings carries no key for them, so a runner that predates the key
        still runs it. A run in a reviewer's clone adds `seat_permissions`: the
        seat's clone whose settings give the run's rules, and the folder the
        runner writes them in (ADR-102 point 3). A looking run has no folder key, and
        adds `looking`: the folder the backbone made for it, *looking*, and the names of
        the files in it."""
        document: dict[str, Any] = {
            "schema_version": REQUEST_VERSION,
            "agent": self.agent,
            "brief": self.brief,
        }
        if looking is not None:
            names = [file.name for file in self.looks]
            document["looking"] = {"folder": str(looking), "files": names}
        elif confined is None:
            document["folder"] = str(self.folder)
            if self.local_settings_from is not None:
                document["local_settings_from"] = str(self.local_settings_from)
            if seat_permissions is not None:
                document["seat_permissions"] = dict(seat_permissions)
        document["limit_seconds"] = self.limit_seconds
        document["effort"] = self.effort
        if confined is not None:
            document["confined"] = dict(confined)
        if carried is not None:
            document["carried_rules"] = carried
        return document


@dataclass(frozen=True)
class AgentRun:
    """How one run ended (ADR-066 point 2): the ending, the harness's exit when
    it finished, the agent's output, the harness's diagnostics, and the reason
    for any ending but a finish. `runner` names the adapter whose runner ran it,
    or None when no runner was reached. `refused_calls` are the calls the
    harness refused, where the runner reports them.

    A confined run also carries its `commit`, the `check` of its clone, the
    folder its `files` were copied to (None when they were not), and the
    commands it `excluded` from the sandbox.

    A refused run carries its `refusal_cause` where the backbone names one:
    `agent_confinement.RUN_FOLDER` where its folder for the run cannot be made
    or written.

    A finished looking run carries why its answer is `withheld`, its output then
    empty, or None where the run did nothing but open its files (ADR-132 point 3)."""

    agent: str
    ending: str
    runner: str | None = None
    exit_code: int | None = None
    output: str = ""
    diagnostics: str = ""
    reason: str = ""
    refused_calls: tuple[Mapping[str, str], ...] = ()
    confined: bool = False
    commit: str | None = None
    check: Check | None = None
    files: Path | None = None
    excluded: tuple[tuple[str, ...], ...] = ()
    refusal_cause: str | None = None
    withheld: str | None = None

    @property
    def succeeded(self) -> bool:
        """The harness ran and exited 0, and the run's answer is not withheld."""
        return self.ending == FINISHED and self.exit_code == 0 and self.withheld is None

    def as_json(self) -> dict[str, Any]:
        return {
            "schema_version": DOCUMENT_VERSION,
            "agent": self.agent,
            "runner": self.runner,
            "ending": self.ending,
            "exit_code": self.exit_code,
            "output": self.output,
            "diagnostics": self.diagnostics,
            "reason": self.reason,
            "refused_calls": [dict(call) for call in self.refused_calls],
            "confined": self.confined,
            "commit": self.commit,
            "check": None if self.check is None else self.check.as_json(),
            "files": None if self.files is None else str(self.files),
            "excluded": [list(command) for command in self.excluded],
            "refusal_cause": self.refusal_cause,
            "withheld": self.withheld,
        }

    @property
    def described(self) -> str:
        """How the run ended, as a line names it after the agent's name."""
        if self.ending == FINISHED:
            withheld = f", its answer withheld: {self.withheld}" if self.withheld else ""
            return f"finished, exit {self.exit_code}{withheld}"
        return f"{self.ending}: {self.reason}"


@dataclass(frozen=True)
class Runner:
    """The runner one registered adapter registers: the adapter, and its script."""

    adapter: str
    script: Path


def find_runners(target_root: Path) -> tuple[list[Runner], list[str]]:
    """Every runner the registered adapters register under `RUNNER_REFERENCE`,
    in manifest order, and the names of every registered adapter. Only an
    adapter's runner counts: the tie to a harness is an adapter's (ADR-066
    point 1)."""
    backbone = read_backbone_manifest(target_root)
    if backbone is None:
        return [], []
    runners: list[Runner] = []
    adapters: list[str] = []
    for entry in backbone.components:
        if entry.kind != "adapter":
            continue
        adapters.append(entry.name)
        if not AGENT_NAME.fullmatch(entry.name):  # a plain name, never a path
            continue
        commands = registered_commands(target_root / ".pkit" / "adapters" / entry.name)
        leaf = command_runner.resolve_command(commands, RUNNER_REFERENCE)
        if leaf is not None:
            runners.append(Runner(entry.name, leaf.script))
    return runners, adapters


def inside_a_run(agent: str, *, confined: bool, commit: str | None = None) -> AgentRun | None:
    """The refusal of a run started inside a run, where the marker is set at all,
    empty included (ADR-066 point 8); None outside one. A caller asks this before
    it reads or writes anything."""
    if MARKER_ENV not in os.environ:
        return None
    return AgentRun(
        agent,
        REFUSED,
        reason=INSIDE_A_RUN,
        confined=confined,
        commit=commit,
        check=CHECK_NOT_RUN if confined else None,
    )


def run_agent(target_root: Path, request: Request) -> AgentRun:
    """Run one agent through the runner the project's adapter registers.

    Never raises for what the runner or the harness did: every ending is in
    the run's document. A request with a problem is refused before any runner
    is looked for, and so is one whose caller's lock cannot be held.

    A run inside an agent run is refused before anything else (`inside_a_run`).
    So is a run inside a command the backbone runs. That command's run bounds
    what it starts by its own deadline, and on overrun or an interrupt kills its
    whole group without asking first. So the runner would be killed before it
    could end the harness, which leads a session of its own and would run on.

    A confined request runs in a clone at its commit (`_run_confined`), and one
    in a reviewer's clone in a clone made for it (`_run_in_review_clone`). A looking
    one runs in a folder made for it (`_run_looking`). An
    unconfined one takes the runner of the project whose root its folder is,
    else the project's (`_unconfined_root`)."""
    marked = inside_a_run(request.agent, confined=request.confined, commit=request.commit)
    if marked is not None:
        return marked
    if command_runner.inherited_deadline() is not None:
        return _refused(
            request,
            "this run is inside a command the backbone runs, whose bound and kill the "
            "harness would escape: an agent run starts only outside one",
        )
    problem = request.problem(target_root)
    if problem is not None:
        return _refused(request, problem)
    if request.lock is not None:
        try:
            run_lock.hold(request.lock)
        except run_lock.CannotHold as cannot:
            return _refused(request, f"the caller's lock cannot be held: {cannot}")
    if request.review is not None:
        return _run_in_review_clone(target_root, request, request.review)
    if request.looks:
        return _run_looking(target_root, request)
    if request.confined:
        return _run_confined(target_root, request)
    root = _unconfined_root(target_root, cast("Path", request.folder))
    found = _runner_of(root, request)
    if isinstance(found, AgentRun):
        return found
    _run, answered = _start(target_root, root, found, request, request.as_json())
    return answered


def _start(
    target_root: Path,
    tree: Path,
    runner: Runner,
    request: Request,
    payload: Mapping[str, Any],
    variables: Mapping[str, str] | None = None,
) -> tuple[command_runner.CommandRun, AgentRun]:
    """Start `runner` from the root of `tree`, the project the run reads, with `payload` as
    its request, and read its answer.

    The caller's environment is unchanged, but for `variables`, the run's deadline and,
    where the definition the run starts names an agent category, what `agents_pkit` hands
    the runner so that its resolver reaches this backbone (ADR-066 point 6). It is the
    runner's alone: a confined and a looking run's harness gets an environment its runner
    builds apart, and an unconfined one's runner keeps it out (the adapters README, "The
    agent runner"). A warning goes with the run's diagnostics, and refuses nothing."""
    with agents_pkit.for_run(target_root, tree, runner.adapter, request.agent) as handed:
        run = command_runner.run_command(
            runner.script,
            [],
            cwd=tree,
            extra_env={**(variables or {}), **handed.set},
            drop_env=handed.dropped,
            bound_seconds=request.limit_seconds + RUNNER_MARGIN_SECONDS,
            stdin=json.dumps(payload).encode("utf-8"),
            grace_seconds=END_GRACE_SECONDS,
        )
    answered = _read(request.agent, runner.adapter, run)
    if handed.warning is None:
        return run, answered
    diagnostics = "\n".join(part for part in (handed.warning, answered.diagnostics) if part)
    return run, dataclasses.replace(answered, diagnostics=diagnostics)


def _refused(
    request: Request,
    reason: str,
    *,
    runner: str | None = None,
    diagnostics: str = "",
    cause: str | None = None,
) -> AgentRun:
    """A run refused before its runner started, as its document states it."""
    return AgentRun(
        request.agent,
        REFUSED,
        runner=runner,
        diagnostics=diagnostics,
        reason=reason,
        confined=request.confined,
        commit=request.commit,
        check=CHECK_NOT_RUN if request.confined else None,
        refusal_cause=cause,
    )


def _unconfined_root(target_root: Path, folder: Path) -> Path:
    """The root an unconfined run's runner is found in and runs from: the run's
    folder where it is a project's root, holding the backbone's manifest, else
    the project root. So a run in a clone at a commit, such as a drift
    command's watched run, takes the runner that commit registers, and the
    definition of a shipped agent it picks there, as a confined run takes its
    clone's (ADR-066 point 3). A review's run, in the person's checkout, takes
    the checkout's."""
    if read_backbone_manifest(folder) is not None:
        return folder
    return target_root


def _runner_of(root: Path, request: Request) -> Runner | AgentRun:
    """The one runner the adapters registered in the project at `root` register, or
    the refusal that says why there is none to run."""
    runners, adapters = find_runners(root)
    if not runners:
        named = ", ".join(adapters) if adapters else "none is registered"
        return _refused(
            request,
            f"no registered adapter registers an agent runner (the `{RUNNER_REFERENCE}` "
            f"command); registered adapters: {named}",
        )
    if len(runners) > 1:
        named = ", ".join(runner.adapter for runner in runners)
        return _refused(
            request,
            f"more than one registered adapter registers an agent runner: {named}. A "
            "project runs its agents through one adapter's runner",
        )
    [runner] = runners
    if not runner.script.is_file():
        return _refused(
            request,
            f"the runner `{runner.adapter}` registers, {runner.script}, does not exist",
            runner=runner.adapter,
        )
    folder = (root / ".pkit" / "adapters" / runner.adapter).resolve()
    if not runner.script.resolve().is_relative_to(folder):
        return _refused(
            request,
            f"the runner `{runner.adapter}` registers, {runner.script}, lies outside "
            "the adapter's folder",
            runner=runner.adapter,
        )
    return runner


def _run_confined(target_root: Path, request: Request) -> AgentRun:
    """Run a confined request (ADR-066 points 6 and 7) in a clone at its commit.

    The clone, its workspace and the run's `pkit` are made first, and removed on
    every exit (`agent_confinement.confinement`). A run that cannot be confined is
    refused, and its check is not run."""
    try:
        with agent_confinement.confinement(target_root, cast("str", request.commit)) as made:
            return _run_in(target_root, made, request)
    except agent_confinement.Refused as refused:
        return _refused(request, refused.reason, cause=refused.cause)


def _run_in_review_clone(target_root: Path, request: Request, review: ReviewerClone) -> AgentRun:
    """Run a request in a reviewer's clone of its own (ADR-102 points 2 and 3).

    The clone is made from the code host, at the commit the request names, and
    removed on every exit (`review_clones.reviewer_clone`). The runner is the one
    the clone registers, run from the clone's root, as for any unconfined run
    whose folder is a project's root. It is named the project, the seat's clone,
    as the checkout the person's local settings come from, and as the clone whose
    settings give the run's rules, which it writes in the folder beside the
    clone. A clone that cannot be made refuses the run, with its cause."""
    try:
        with review_clones.reviewer_clone(target_root, review) as made:
            found = _runner_of(made.clone, request)
            if isinstance(found, AgentRun):
                return found
            seat = target_root.resolve()
            payload = dataclasses.replace(
                request, folder=made.clone, local_settings_from=seat, review=None
            ).as_json(
                seat_permissions={"seat_clone": str(seat), "settings_folder": str(made.rules)}
            )
            _run, answered = _start(target_root, made.clone, found, request, payload)
            return answered
    except agent_confinement.Refused as refused:
        return _refused(request, refused.reason, cause=refused.cause)


def _run_looking(target_root: Path, request: Request) -> AgentRun:
    """Run a looking request (ADR-132) in a folder made for it, which holds copies of its
    files and is removed on every exit (`looking_runs.folder`). The runner, and through
    it the agent's definition, is the project's the command runs in, as a review's is.

    A finished run whose runner gives no word on the answer is a run with no answer, so
    nothing of it is handed on (ADR-132 point 3)."""
    found = _runner_of(target_root, request)
    if isinstance(found, AgentRun):
        return found
    try:
        with looking_runs.folder(target_root, request.looks) as folder:
            payload = request.as_json(looking=folder)
            run, answered = _start(target_root, target_root, found, request, payload)
    except agent_confinement.Refused as refused:
        return _refused(request, refused.reason, runner=found.adapter, cause=refused.cause)
    if answered.ending != FINISHED:
        return dataclasses.replace(answered, output="")
    word = looking_runs.word(run.document)
    if word is None:
        return AgentRun(
            request.agent,
            NO_ANSWER,
            runner=found.adapter,
            diagnostics=answered.diagnostics,
            reason=f"the runner `{found.adapter}` did not say whether the answer is withheld",
        )
    if word.withheld is None:
        return answered
    return dataclasses.replace(answered, output="", withheld=word.withheld)


def _run_in(target_root: Path, made: Confinement, request: Request) -> AgentRun:
    """Run a confined request in the clone `made` holds, then check the clone and
    copy the run's files.

    The run's rules are read from the clone, and so is the runner, which the
    clone's registered adapters register. The operational rules the agent carries
    are read at the clone's commit, and a run that cannot carry them whole is
    refused (ADR-123 point 5). The runner runs from the clone's root
    under the agent-run policy, with Python writing no bytecode, so the runner's
    own imports change nothing the check reads. After the run, or a failed start,
    the clone is checked, and the run's files are copied to the caller's folder.
    What the copy refuses is part of the check."""
    rules_of, files_to = cast("str", request.rules_of), cast("Path", request.files_to)
    warnings = "\n".join(made.warnings)
    projection = agent_confinement.project(made, rules_of, request.agent)
    if isinstance(projection, str):
        return _refused(request, projection, diagnostics=warnings)
    excluded = agent_confinement.exclusions(made.clone, projection)
    found = _runner_of(made.clone, request)
    if isinstance(found, AgentRun):
        return dataclasses.replace(found, diagnostics=warnings)
    try:
        carried = carried_rules.compose(made.clone, made.commit, found.adapter)
    except carried_rules.CannotCarry as cannot:
        return _refused(
            request,
            f"the run cannot carry the project's operational rules whole: {cannot} "
            "(ADR-123 point 5)",
            runner=found.adapter,
            diagnostics=warnings,
        )
    before = agent_confinement.record(made.clone)
    if before.unread:
        return _refused(
            request,
            "the clone's state cannot be read before the run: " + "; ".join(before.unread),
            runner=found.adapter,
            diagnostics=warnings,
        )
    brief = agent_confinement.replace_markers(request.brief, made)
    payload = dataclasses.replace(request, brief=brief).as_json(
        confined=agent_confinement.request_block(made, projection, excluded), carried=carried
    )
    variables = {"PYTHONDONTWRITEBYTECODE": "1", **HELD_OFFLINE}
    _run, answered = _start(target_root, made.clone, found, request, payload, variables)
    check = agent_confinement.check(made.clone, before)
    check = check.with_refusals(agent_confinement.copy_files(made.workspace, files_to))
    return dataclasses.replace(
        answered,
        diagnostics="\n".join(part for part in (warnings, answered.diagnostics) if part),
        confined=True,
        commit=request.commit,
        check=check,
        files=files_to,
        excluded=excluded,
    )


def _read(agent: str, adapter: str, run: command_runner.CommandRun) -> AgentRun:
    """The run's document from the runner's run: its answer, or what ended it."""
    named = f"the runner `{adapter}`"
    if run.ending is Ending.ANSWERED:
        answer, problem = _answer(run.document)
        if answer is not None:
            return AgentRun(agent, runner=adapter, **answer)
        return AgentRun(agent, NO_ANSWER, runner=adapter, reason=f"{named} answered {problem}")
    if run.ending is Ending.TIMED_OUT:
        within = (
            run.bound_described
            if run.clipped
            else f"{run.bound_seconds:g} s, its limit and {RUNNER_MARGIN_SECONDS} s to end the "
            "harness"
        )
        return AgentRun(
            agent,
            TIMED_OUT,
            runner=adapter,
            reason=f"{named} did not answer within {within}, and was stopped",
        )
    if run.ending is Ending.NOT_STARTED:
        return AgentRun(
            agent, NOT_STARTED, runner=adapter, reason=f"{named} {run.ending_described}"
        )
    tail = run.stderr_tail
    return AgentRun(
        agent,
        NO_ANSWER,
        runner=adapter,
        diagnostics=tail,
        reason=f"{named} {run.ending_described}" + (f": {tail.splitlines()[-1]}" if tail else ""),
    )


def _answer(document: object) -> tuple[dict[str, Any] | None, str]:
    """The runner's answer as `AgentRun` fields, or None and what is wrong with it.

    The answer is a JSON object of `ANSWER_VERSION`: `ending`, one of the
    runner's endings; `exit_code`, an integer when the run finished and null
    otherwise; and `output`, `diagnostics` and `reason`, strings, each absent
    read as empty. `refused_calls` is read leniently (`_refused_calls`)."""
    if not isinstance(document, Mapping):
        return None, "something other than a JSON object"
    fields = cast("Mapping[str, object]", document)
    version = fields.get("schema_version")
    if isinstance(version, bool) or version != ANSWER_VERSION:
        return None, f"schema_version {version!r}; the backbone reads {ANSWER_VERSION}"
    ending = fields.get("ending")
    if ending not in RUNNER_ENDINGS:
        return None, f"an ending the backbone does not know, {ending!r}"
    exit_code = fields.get("exit_code")
    if ending == FINISHED:
        if isinstance(exit_code, bool) or not isinstance(exit_code, int):
            return None, "a finished run with no integer exit_code"
    elif exit_code is not None:
        return None, f"exit_code {exit_code!r} for a run that did not finish"
    texts: dict[str, str] = {}
    for key in ("output", "diagnostics", "reason"):
        value = fields.get(key, "")
        if not isinstance(value, str):
            return None, f"a {key} that is not a string"
        texts[key] = value
    return {
        "ending": ending,
        "exit_code": exit_code,
        "refused_calls": _refused_calls(fields.get("refused_calls")),
        **texts,
    }, ""


def _refused_calls(value: object) -> tuple[Mapping[str, str], ...]:
    """The calls the harness refused, as the runner reports them: a list of objects,
    each with a `tool` and an `input` string. Read leniently, so a runner that
    reports none, or reports them in another shape, answers with none. The start
    report a confined run's answer may carry is not read: the runner ends a run
    whose start report does not match its settings (ADR-066 point 9)."""
    if not isinstance(value, list):
        return ()
    calls: list[Mapping[str, str]] = []
    for item in cast("list[object]", value):
        if not isinstance(item, Mapping):
            continue
        call = cast("Mapping[str, object]", item)
        tool, given = call.get("tool"), call.get("input")
        if isinstance(tool, str) and isinstance(given, str):
            calls.append({"tool": tool, "input": given})
    return tuple(calls)


def render_json(run: AgentRun) -> str:
    """The run's document as one line of JSON, keys sorted."""
    return json.dumps(run.as_json(), sort_keys=True, ensure_ascii=False) + "\n"
