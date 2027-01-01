"""How project-management starts an agent through the backbone (ADR-066 point 1).

A capability never calls a harness, and never looks for an adapter. It asks the
backbone's run command, `pkit agents run`, which starts the runner the
project's adapter registers, and the runner starts the harness. This module is
the one place project-management asks. `review-pr` starts its reviewers
through it (`run_agent`, the unconfined form), and so does `fix-drift` each
fixer a person watches, in a working copy of its own (DEC-069 point 2). In a
seat's clone, `review-pr` starts each reviewer in a clone of its own, which the
backbone makes from the code host (`run_in_review_clone`, ADR-102 point 2).
`run_confined` is the confined form, which every fixer's run takes, watched
or not, once it is built and the harness holds it: a clone at a pinned
commit, under the rules `permissions/runs.yaml` declares. The drift command
starts no confined run yet, and a run nobody watches waits for that form or
the project's switch (DEC-069 points 2 and 4).

The command reads the brief on standard input and writes one JSON document, a
version this module reads (`VERSION`): how the run ended, the harness's exit,
the agent's output, the harness's diagnostics and a reason. pm decides on the
document's `ending`, never on the exit code.

**The run is bounded twice.** The backbone ends the harness at the run's limit,
and its runner at the limit plus the time the runner keeps to answer. pm waits
for the backbone's document that long, plus `MARGIN_SECONDS`. `pkit` runs in
the caller's process group, so an interrupt at the terminal reaches it, and it
stops its runner as it ends. Past pm's bound, or on an exception, `pkit` alone
is asked to stop, and killed `GRACE_SECONDS` later. Asked, it stops the runner,
which ends the harness and the processes still descended from it. In a project
pinned to another backbone version, `pkit` is the router, which passes no such
signal on; there the runner still ends the harness at the run's limit.

The agent's name goes last, after `--`, so no name is read as an option.

When the backbone cannot answer (no `pkit`, a backbone that predates the
command or the form asked for, a run past pm's bound, an answer pm cannot
read), the run is one with no answer, and the reason names the cause. A refused
run carries the cause the backbone names, `RUN_FOLDER` where it could not make
or write its folder for the run, as from inside a sandbox on Linux.
"""

from __future__ import annotations

import contextlib
import json
import shutil
import subprocess
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

#: The backbone's run command, and the version of its document pm reads.
ARGV = ("pkit", "agents", "run")
VERSION = 1

#: The longest limit the backbone's run command takes: a week. A longer one is
#: its usage error, so pm refuses it before any run starts.
MAX_LIMIT_SECONDS = 7 * 24 * 60 * 60

#: Past the run's limit, how long pm waits for the backbone's document: the
#: time the backbone gives its runner to end the harness and answer (30 s),
#: and the time to start `pkit`.
MARGIN_SECONDS = 60

#: Once asked to stop, how long `pkit` has to stop its runner before it is
#: killed: the backbone's grace on the runner (2 s), and room to spare.
GRACE_SECONDS = 10.0

# How a run ended, as the backbone's document names it.
FINISHED = "finished"
NOT_STARTED = "not-started"
TIMED_OUT = "timed-out"
REFUSED = "refused"
NO_ANSWER = "no-answer"
ENDINGS = (FINISHED, NOT_STARTED, TIMED_OUT, REFUSED, NO_ANSWER)


#: The check of a confined run's clone, as the backbone's document names it
#: (ADR-066 point 7): nothing changed outside the workspace, or a breach.
CLEAN = "clean"
BREACH = "breach"
NOT_RUN = "not-run"

#: The cause of a refusal the backbone names where it cannot make or write its
#: folder for the run (`AgentRun.refusal_cause`). Any other value reads as no
#: cause pm knows.
RUN_FOLDER = "run-folder"


@dataclass(frozen=True)
class ReviewerClone:
    """The clone a reviewer runs in, in a seat's clone (ADR-102 point 2): the
    `commit` it is checked out at, the default branch's head; the `remote` its one
    remote is named, and its `url`; the `default_branch`; the `branches` fetched
    besides it; and the code host's reference for the change's head, `head_ref`,
    which must resolve to `head`."""

    commit: str
    remote: str
    url: str
    default_branch: str
    branches: tuple[str, ...]
    head_ref: str
    head: str


@dataclass(frozen=True)
class AgentRun:
    """How one run ended: the ending, the harness's exit when it finished, the
    agent's output, the harness's diagnostics, and the reason for any other
    ending.

    A confined run (`run_confined`) also carries the check of its clone, its
    verdict and what changed; the folder its files were copied to; the calls
    the harness refused; and each command it ran outside the sandbox. An
    unconfined run leaves them empty.

    A refused run carries `refusal_cause` where the backbone names one it reads
    (`RUN_FOLDER`), and None otherwise."""

    ending: str
    exit_code: int | None = None
    output: str = ""
    diagnostics: str = ""
    reason: str = ""
    check: str = NOT_RUN
    changes: tuple[str, ...] = ()
    files: str | None = None
    refused_calls: tuple[str, ...] = ()
    excluded: tuple[str, ...] = ()
    refusal_cause: str | None = None

    @property
    def breached(self) -> bool:
        """The check found a change outside the workspace, or could not tell."""
        return self.check == BREACH


@dataclass(frozen=True)
class Entry:
    """The caller's entry in the register of its clone's runs, as one run reaches it: the
    descriptor of the entry's `lock`, which `pkit` inherits and holds until it ends (ADR-125
    point 1), and what is told the id of the `pkit` this module `started`, and once it
    `ended`, waited on."""

    lock: int
    started: Callable[[int], None]
    ended: Callable[[int], None]


def run_agent(
    name: str,
    brief: str,
    *,
    folder: Path,
    limit_seconds: int,
    effort: str | None = None,
    local_settings: bool = False,
    entry: Entry | None = None,
) -> AgentRun:
    """Run agent `name` once on `brief`, in `folder`, within `limit_seconds`, at
    `effort` where one is set. With `local_settings`, the runner first carries
    the person's local settings into `folder` from the checkout `pkit` runs in
    (ADR-066 point 10); which file holds them is the adapter's to know. Never
    raises for what the run did: every ending is in the answer. An interrupt
    stops the run, then propagates."""
    argv = [*ARGV, "--folder", str(folder), "--limit", str(limit_seconds)]
    if local_settings:
        argv.append("--local-settings")
    return _run(name, brief, argv, limit_seconds=limit_seconds, effort=effort, entry=entry)


def run_in_review_clone(
    name: str,
    brief: str,
    *,
    clone: ReviewerClone,
    limit_seconds: int,
    effort: str | None = None,
    entry: Entry | None = None,
) -> AgentRun:
    """Run agent `name` once on `brief`, unconfined, in a clone of its own the
    backbone makes as `clone` names it, and removes once the run ends (ADR-102
    points 2 and 3). The runner carries the person's local settings in, and
    gives the run the rules of the seat's clone `pkit` runs in. `entry` is as
    `run_agent` takes it. Never raises for what the run did."""
    argv = [
        *ARGV,
        "--clone-at",
        clone.commit,
        "--clone-remote",
        clone.remote,
        "--clone-url",
        clone.url,
        "--clone-default",
        clone.default_branch,
    ]
    for branch in clone.branches:
        argv += ["--clone-branch", branch]
    argv += [
        "--clone-head-ref",
        clone.head_ref,
        "--clone-head",
        clone.head,
        "--limit",
        str(limit_seconds),
    ]
    return _run(name, brief, argv, limit_seconds=limit_seconds, effort=effort, entry=entry)


def run_confined(
    name: str,
    brief: str,
    *,
    commit: str,
    rules_of: str,
    files_to: Path,
    limit_seconds: int,
    effort: str | None = None,
) -> AgentRun:
    """Run agent `name` once, confined (ADR-066 points 3 to 8): in a clone of
    the repository at `commit`, under the rules `rules_of` names
    (`<capability>:<command>`), its files copied to `files_to` once the clone
    is checked. The brief names the run's folders by the backbone's markers.
    Never raises for what the run did."""
    argv = [
        *ARGV,
        "--commit",
        commit,
        "--rules-of",
        rules_of,
        "--files-to",
        str(files_to),
        "--limit",
        str(limit_seconds),
    ]
    return _run(name, brief, argv, limit_seconds=limit_seconds, effort=effort)


def _run(
    name: str,
    brief: str,
    argv: list[str],
    *,
    limit_seconds: int,
    effort: str | None,
    entry: Entry | None = None,
) -> AgentRun:
    if effort is not None:
        argv += ["--effort", effort]
    if entry is not None:
        argv += ["--lock", str(entry.lock)]
    argv += ["--json", "--", name]
    command = f"`{' '.join(ARGV)}`"
    try:
        process = subprocess.Popen(
            argv,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            pass_fds=(entry.lock,) if entry is not None else (),
        )
    except FileNotFoundError as exc:
        return AgentRun(NOT_STARTED, reason=f"{command}: `pkit` is not on PATH ({exc})")
    except OSError as exc:
        return AgentRun(NOT_STARTED, reason=f"{command} could not be run ({exc})")
    bound = limit_seconds + MARGIN_SECONDS
    try:
        if entry is not None:
            entry.started(process.pid)
        raw_out, raw_err = process.communicate(brief.encode("utf-8"), timeout=bound)
    except subprocess.TimeoutExpired:
        _stop(process)
        return AgentRun(
            NO_ANSWER, reason=f"{command} gave no answer within {bound} s, and was stopped"
        )
    except BaseException:
        _stop(process)
        raise
    finally:
        # Each way here has waited on the process, so its end is known.
        if entry is not None:
            entry.ended(process.pid)
    return _read(
        command,
        process.returncode,
        raw_out.decode("utf-8", errors="replace"),
        raw_err.decode("utf-8", errors="replace"),
    )


def _read(command: str, returncode: int, stdout: str, stderr: str) -> AgentRun:
    """The run as the backbone's document states it, or why there is none."""
    try:
        document = json.loads(stdout)
    except ValueError:
        document = None
    if isinstance(document, Mapping):
        run, problem = _from_document(document)
        if run is not None:
            return run
        return AgentRun(NO_ANSWER, reason=f"{command} answered {problem}")
    said = [line.strip() for line in stderr.splitlines() if line.strip()]
    for missing in ("command", "option"):
        if any(f"No such {missing}" in line for line in said):
            return AgentRun(
                NO_ANSWER,
                reason=(
                    f"{command}: the `pkit` that ran — {_which()} — has no such {missing}, so "
                    "this project's backbone is older than project-management needs. Upgrade "
                    f"the backbone (`pkit upgrade`), or put a `pkit` that has the {missing} "
                    "first on PATH"
                ),
            )
    return AgentRun(
        NO_ANSWER,
        reason=f"{command} exited {returncode}" + (f": {said[-1]}" if said else " with no answer"),
    )


def _from_document(document: Mapping[str, Any]) -> tuple[AgentRun | None, str]:
    """The run the document states, or None and what is wrong with it."""
    version = document.get("schema_version")
    if type(version) is not int or version != VERSION:
        return None, f"schema_version {version!r}; pm reads {VERSION}"
    ending = document.get("ending")
    if ending not in ENDINGS:
        return None, f"an ending pm does not know, {ending!r}"
    exit_code = document.get("exit_code")
    if exit_code is not None and (not isinstance(exit_code, int) or isinstance(exit_code, bool)):
        return None, f"an exit_code that is not an integer, {exit_code!r}"
    if ending == FINISHED and exit_code is None:
        return None, "a finished run with no exit_code"
    if "exit_code" not in document:
        return None, "no exit_code"
    texts: dict[str, str] = {}
    for key in ("output", "diagnostics", "reason"):
        if key not in document:
            return None, f"no {key}"
        value = document[key]
        if not isinstance(value, str):
            return None, f"a {key} that is not a string"
        texts[key] = value
    confined = _confined_keys(document)
    if isinstance(confined, str):
        return None, confined
    cause = RUN_FOLDER if document.get("refusal_cause") == RUN_FOLDER else None
    return AgentRun(str(ending), exit_code, **texts, **confined, refusal_cause=cause), ""


def _confined_keys(document: Mapping[str, Any]) -> dict[str, Any] | str:
    """A confined run's keys, which a backbone adds to its document (ADR-066
    point 2), and none for an unconfined run's. A null check is a run refused
    before its clone was made, so nothing was checked. A check that cannot be
    read, missing included, is read as a breach, so the run's files are set aside
    (ADR-097 point 3): never as a clean clone."""
    confined = document.get("confined")
    if not isinstance(confined, bool):
        return "no confined that is true or false"
    if not confined:
        return {}
    check = document.get("check", _UNREAD)
    verdict, changes = BREACH, ("the backbone's check of the clone cannot be read",)
    if check is None:
        verdict, changes = NOT_RUN, ()
    elif isinstance(check, Mapping) and check.get("verdict") in (CLEAN, BREACH, NOT_RUN):
        raw = check.get("changes")
        if isinstance(raw, list) and all(isinstance(c, str) for c in raw):
            verdict, changes = str(check["verdict"]), tuple(raw)
    if "files" not in document:
        return "a confined run with no files"
    files = document["files"]
    if files is not None and not isinstance(files, str):
        return "a files that is not a path"
    refused = document.get("refused_calls")
    excluded = document.get("excluded")
    if not isinstance(refused, list) or not isinstance(excluded, list):
        return "no refused_calls or excluded that is a list"
    calls = tuple(_call(c) for c in refused)
    if None in calls:
        return "a refused call that does not give its tool and input"
    return {
        "check": verdict,
        "changes": changes,
        "files": files,
        "refused_calls": calls,
        "excluded": tuple(" ".join(e) if isinstance(e, list) else str(e) for e in excluded),
    }


#: A key the document does not give, told from one it gives as null.
_UNREAD = object()


def _call(value: Any) -> str | None:
    """A refused call as one line, its tool and what it was called with, or None
    where it does not give both as text (ADR-097 point 3)."""
    if not isinstance(value, Mapping):
        return None
    tool, given = value.get("tool"), value.get("input")
    if not isinstance(tool, str) or not isinstance(given, str):
        return None
    return f"{tool}: {given}".strip()


def _stop(process: subprocess.Popen[bytes]) -> None:
    """Ask `pkit` alone to stop, so it stops its runner; kill it once the grace
    has passed. Its group is the caller's, so the group is never signalled."""
    with contextlib.suppress(ProcessLookupError):  # it ended meanwhile
        process.terminate()
    try:
        process.wait(timeout=GRACE_SECONDS)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
    for stream in (process.stdin, process.stdout, process.stderr):
        if stream is not None:
            stream.close()


def _which() -> str:
    """The `pkit` a run finds on PATH, as a path."""
    return shutil.which(ARGV[0]) or "not found on PATH"
