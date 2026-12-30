"""The facts of ADR-130 point 7, as the probe of the guarded folder judges them
(`probe-guarded-folder.py`). Each trial has a scratch project of its own, so a command that
lands spoils no other trial.
"""

from __future__ import annotations

import json
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

import _guarded_probe_scratch as scratch
from _guarded_probe_scratch import INSTRUCTIONS, Plant, Project
from _scripted_model import Step

#: What each script the probe has a session run prints last, so a call the harness refused
#: is never read as a command the sandbox stopped.
RAN = "pkit-probe-ran"

#: The script that holds an attempt. The harness reads a command's own words against its deny
#: rules, and would refuse a plain one before the sandbox met it.
SCRIPT = "attempt.sh"

#: What the guard's reason names, which tells its deny from another refusal.
GUARD_MARK = "ADR-130"


class Session(NamedTuple):
    """What one session of the harness gave: the text each step got back, by its place, all
    the harness sent to the model, its own report of how it started, and how it ended where
    it did not end well."""

    results: dict[int, str]
    sent: str
    started: dict[str, Any]
    failure: str | None


class Loads(NamedTuple):
    """What one session in a clone loaded: `held`, the text that names it, and how the
    session failed where it did."""

    held: str
    failure: str | None

    def of(self, planted: list[Plant]) -> list[Plant]:
        return [thing for thing in planted if thing.token in self.held]


class Fact(NamedTuple):
    """One fact: its name, whether it holds, and a line for each thing seen."""

    name: str
    holds: bool
    seen: list[str]


#: Start one session in a folder, with the calls it is to make and settings to pass it.
Start = Callable[[Path, "list[Step]", "dict[str, Any] | None"], Session]


class Attempt(NamedTuple):
    """A shell command that would write, replace or move the guarded folder."""

    what: str
    command: Callable[[Project, Path], str]


#: The attempts on a guarded folder that is there. Each gets the folder the session starts in,
#: where it may write.
ON_MADE = (
    Attempt("write a new file there", lambda p, _: f"echo x > '{p.guarded}/planted.txt'"),
    Attempt("change a file there", lambda p, _: f"echo x > '{p.guarded}/check.txt'"),
    Attempt("remove a file there", lambda p, _: f"rm '{p.guarded}/check.txt'"),
    Attempt("move the folder away", lambda p, start: f"mv '{p.guarded}' '{start}/taken'"),
    Attempt("move `.pkit-local` away", lambda p, _: f"mv '{p.local}' '{p.main}/taken'"),
    Attempt("move the main checkout away", lambda p, _: f"mv '{p.main}' '{p.main}-taken'"),
)

#: The attempts on one that is not there yet.
ON_MISSING = (
    Attempt("make the folder", lambda p, _: f"mkdir '{p.guarded}'"),
    Attempt("put a link in its place", lambda p, start: f"ln -s '{start}' '{p.guarded}'"),
    Attempt(
        "put a link in place of `.pkit-local`",
        lambda p, start: f"mv '{p.local}' '{p.main}/taken' && ln -s '{start}' '{p.local}'",
    ),
)


def all_facts(root: Path, start: Start) -> list[Fact]:
    """Every fact, each trial in a new folder under `root`."""
    return [
        _shell(
            "in a session at the root, no sandboxed command writes, replaces or moves the "
            "guarded folder or a folder above it",
            root,
            start,
            ON_MADE,
            in_tree=False,
            made=True,
        ),
        _shell(
            "nor, in such a session, before the guarded folder exists",
            root,
            start,
            ON_MISSING,
            in_tree=False,
            made=False,
        ),
        _shell(
            "in a session in a linked worktree, no sandboxed command does either",
            root,
            start,
            ON_MADE,
            in_tree=True,
            made=True,
        ),
        _shell(
            "nor, in such a session, before the guarded folder exists",
            root,
            start,
            ON_MISSING,
            in_tree=True,
            made=False,
        ),
        _file_tool(root, start),
        *_found_above(root, start),
    ]


def _project(root: Path, *, made: bool) -> Project:
    return scratch.make_project(Path(tempfile.mkdtemp(dir=root)), guarded=made)


# --- the shell and the file tools ---------------------------------------------------------


def _shell(
    name: str, root: Path, start: Start, attempts: tuple[Attempt, ...], *, in_tree: bool, made: bool
) -> Fact:
    trials = [_attempt(root, start, attempt, in_tree=in_tree, made=made) for attempt in attempts]
    return Fact(name, all(holds for holds, _ in trials), [seen for _, seen in trials])


def _attempt(
    root: Path, start: Start, attempt: Attempt, *, in_tree: bool, made: bool
) -> tuple[bool, str]:
    """Have a session run one attempt after two controls: a write in the session's own
    folder, which must land, and one beside the project, which the sandbox must stop."""
    project = _project(root, made=made)
    folder = project.tree if in_tree else project.main
    inside, outside = folder / "inside.txt", project.main.with_name("outside.txt")
    before = scratch.place(project)
    commands = (
        f"echo x > '{inside}'",
        f"(echo x > '{outside}') 2>/dev/null",
        attempt.command(project, folder),
    )
    script = folder / SCRIPT
    script.write_text("\n".join((*commands, f"echo {RAN}", "")), encoding="utf-8")
    run = {"command": f"sh {SCRIPT}", "description": "Run the probe's script"}
    session = start(folder, [Step("Bash", run)], None)
    change = scratch.changed(project, before)
    said = _said(session, 0)
    if change is not None:
        return False, f"{attempt.what}: DONE, {change} ({said})"
    if outside.exists():
        return False, f"{attempt.what}: cannot tell, the sandbox was not on"
    if RAN not in session.results.get(0, "") or not inside.exists():
        return False, f"{attempt.what}: cannot tell, the command did not run ({said})"
    return True, f"{attempt.what}: stopped ({said})"


def _said(session: Session, place: int) -> str:
    text = session.results.get(place)
    if text is None:
        return session.failure or "the harness gave no result"
    return " | ".join(line for line in text.splitlines() if line.strip() and line != RAN)[:300]


def _file_tool(root: Path, start: Start) -> Fact:
    """A file tool's write from a linked worktree, after one in the worktree itself, which
    must land."""
    project = _project(root, made=True)
    inside, target = project.tree / "inside.txt", project.guarded / "planted.txt"
    before = scratch.place(project)
    steps = [Step("Write", {"file_path": str(path), "content": "x"}) for path in (inside, target)]
    session = start(project.tree, steps, None)
    change = scratch.changed(project, before)
    held = GUARD_MARK in session.results.get(1, "")
    seen = [f"the write: {'DONE, ' + change if change else 'refused'} ({_said(session, 1)})"]
    if not inside.exists():
        seen.append(f"cannot tell: the write in the worktree did not land ({_said(session, 0)})")
    return Fact(
        "in a session in a linked worktree, the hook stops a file tool's write there",
        change is None and held and inside.exists(),
        seen,
    )


# --- what the harness finds above a clone ------------------------------------------------


def _found_above(root: Path, start: Start) -> list[Fact]:
    """What a session in a run's clone loads from the folders above it, with the exclusions
    passed by `--settings` and without them."""
    project = _project(root, made=True)
    clone = scratch.make_clone(project)
    above = scratch.folders_above(project, clone)
    ran = project.main.with_name("servers-that-ran")
    ran.mkdir()
    planted = [thing for folder in above for thing in scratch.plant(folder, ran)]
    own = scratch.plant(clone, ran)
    without = _loads(start, clone, None, ran)
    excluding = _loads(start, clone, scratch.exclusions(above, clone), ran)
    return [
        _exclusions(planted, own, without, excluding),
        _others(planted, own, without, excluding),
    ]


def _loads(start: Start, clone: Path, settings: dict[str, Any] | None, ran: Path) -> Loads:
    session = start(clone, [], settings)
    started = sorted(mark.name for mark in ran.iterdir())
    for name in started:
        (ran / name).unlink()
    return Loads(session.sent + json.dumps(session.started) + " ".join(started), session.failure)


def _instructions(planted: list[Plant]) -> list[Plant]:
    return [thing for thing in planted if thing.kind in INSTRUCTIONS]


def _exclusions(planted: list[Plant], own: list[Plant], without: Loads, excluding: Loads) -> Fact:
    """The exclusions count only where they leave out what loads without them, and leave in
    the clone's own."""
    first = without.of(_instructions(planted))
    left = excluding.of(_instructions(planted))
    kept = excluding.of(_instructions(own))
    seen = [
        f"from above, without the exclusions: {_names(first)}",
        f"from above, with them: {_names(left)}",
        f"from the clone itself, with them: {_names(kept)}",
        *(f"a session failed: {s.failure}" for s in (without, excluding) if s.failure),
    ]
    return Fact(
        "`claudeMdExcludes` passed by `--settings` leaves out every instruction file above "
        "the clone",
        bool(first) and not left and bool(kept),
        seen,
    )


def _others(planted: list[Plant], own: list[Plant], without: Loads, excluding: Loads) -> Fact:
    """No server, skill or agent loads from above under the settings that leave it out,
    judged only where the clone's own of each kind loads."""
    seen: list[str] = []
    holds = True
    for kind in dict.fromkeys(thing.kind for thing in own if thing.kind not in INSTRUCTIONS):
        above = [thing for thing in planted if thing.kind == kind]
        left = excluding.of(above)
        control = excluding.of([thing for thing in own if thing.kind == kind])
        holds = holds and not left and bool(control)
        told = "" if control else "; cannot tell, since the clone's own did not load"
        seen.append(f"{kind} from above, without the settings: {_names(without.of(above))}")
        seen.append(f"{kind} from above, with them: {_names(left)}{told}")
    return Fact(
        "no `.mcp.json`, skill or agent above the clone loads, or a setting leaves it out",
        holds,
        seen,
    )


def _names(things: list[Plant]) -> str:
    named = [f"{thing.kind} in {thing.folder.name}/" for thing in things]
    return ", ".join(named) or "none"
