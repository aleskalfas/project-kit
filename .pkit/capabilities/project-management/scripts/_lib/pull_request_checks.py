"""Whether a project's pull requests run no checks, as the project declares it and
as a pull request confirms it ([project-management:DEC-093-landing-anywhere-without-ci]
points 2 and 3).

A project declares it with :data:`KEY` ``false`` in this capability's project
configuration. The key counts as the default branch holds it, read from git objects
as the capability's other switches are (``_lib/waits_key.read_held``). Absent, or
``true``, the landing command waits for the checks as it always has.

A declaration alone cannot be checked, and one read of a pull request's checks
cannot tell a project with none from checks not started yet. So the landing command
confirms the declaration three ways, none of which waits:

- **The head's own files** hold no workflow the host would run on a pull request
  (:func:`workflows_at`). So a pull request that adds the project's first workflow,
  or a key left in place after one was added, does not pass. A workflow that does
  not parse counts as one that would run, since what it runs on cannot be told, and
  so does one whose filters might skip the pull request's paths.
- **The base requires no check** for a merge, as the merge command's gate reads it
  (``_lib/ci_checks.read_required_checks``).
- **The head shows no check** in one read. That read is the landing command's own,
  of the pull request's checks, and covers checks no file in the repository defines,
  such as those a service connected to the host reports.

:func:`confirm` makes the first two, and says which failed, a clause each. The third
is the caller's.
"""

from __future__ import annotations

import subprocess
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from _lib import ci_checks, waits_key

#: The key in this capability's project configuration.
KEY = "pull_request_checks"
#: Where the host reads the workflows it runs, as a path from the repository's root.
WORKFLOWS = ".github/workflows"
#: The events on which the host runs a workflow for a pull request.
PULL_REQUEST_EVENTS = frozenset({"pull_request", "pull_request_target"})

#: A git call: its arguments after `git`. It returns git's completed process, its
#: output text.
Git = Callable[..., "subprocess.CompletedProcess[str]"]


def read_key(capability_root: Path) -> waits_key.Key:
    """:data:`KEY` as the default branch holds it: on, the checks run, where absent;
    off where the project declares that its pull requests run none."""
    return waits_key.read_held(capability_root, KEY, absent=waits_key.ON)


@dataclass(frozen=True)
class Confirmation:
    """What the head's files and the base said of the declaration: each way it does
    not hold, as a clause names it, or none."""

    failed: tuple[str, ...] = ()

    @property
    def holds(self) -> bool:
        return not self.failed


def confirm(
    head: str,
    base: str,
    config: dict[str, Any],
    *,
    gh: ci_checks.GhRunner,
    git: Git | None = None,
    missing: str | None = None,
) -> Confirmation:
    """Confirm the declaration at commit ``head`` of a pull request into ``base``: the
    head holds no workflow the host would run on a pull request, and ``base`` requires
    no check. ``missing`` is why this clone lacks ``head``, where it does, so its
    files cannot be read. ``gh`` is the caller's pm `gh` helper."""
    failed: list[str] = []
    if missing:
        failed.append(f"the head's workflows could not be read: {missing}")
    else:
        found = workflows_at(head, git=git)
        if isinstance(found, str):
            failed.append(f"the head's workflows could not be read: {found}")
        elif found:
            noun = "a workflow" if len(found) == 1 else "workflows"
            failed.append(
                f"the head holds {noun} the host runs on a pull request: {', '.join(found)}"
            )
    required = ci_checks.read_required_checks(base, config, gh)
    named = base or "the base branch"
    if required.problem:
        failed.append(f"the checks {named} requires could not be read: {required.problem}")
    elif required.names:
        failed.append(f"{named} requires checks: {', '.join(required.names)}")
    return Confirmation(tuple(failed))


def workflows_at(commit: str, *, git: Git | None = None) -> tuple[str, ...] | str:
    """Each workflow at ``commit`` the host would run on a pull request, by its path,
    one that does not parse marked so; or why the workflows could not be read. The
    host reads only the files directly in :data:`WORKFLOWS` that end `.yml` or `.yaml`."""
    run = git or _git
    listed = _call(run, "ls-tree", "-z", "--full-tree", "--name-only", commit, f"{WORKFLOWS}/")
    if listed is None or listed.returncode != 0:
        return f"git could not list {WORKFLOWS} at {commit[:7]}"
    paths = sorted(
        path
        for path in (listed.stdout or "").split("\0")
        if path.endswith((".yml", ".yaml")) and path.rsplit("/", 1)[0] == WORKFLOWS
    )
    found: list[str] = []
    for path in paths:
        shown = _call(run, "cat-file", "blob", f"{commit}:{path}")
        if shown is None or shown.returncode != 0:
            return f"git could not read {path} at {commit[:7]}"
        try:
            document = YAML(typ="safe").load(shown.stdout or "")
        except YAMLError:
            found.append(f"{path} (it does not parse, so what it runs on cannot be told)")
            continue
        if runs_on_pull_request(document):
            found.append(path)
    return tuple(found)


def runs_on_pull_request(document: object) -> bool:
    """Whether a workflow, as its file parses, names an event the host runs it on for
    a pull request among its triggers: as one event, a list of them or the keys of a
    mapping. No I/O."""
    if not isinstance(document, Mapping):
        return False
    # A parser that reads YAML 1.1 reads the key `on` as the boolean true.
    triggers = document.get("on", document.get(True))
    if isinstance(triggers, str):
        return triggers in PULL_REQUEST_EVENTS
    if isinstance(triggers, list):
        return any(isinstance(event, str) and event in PULL_REQUEST_EVENTS for event in triggers)
    if isinstance(triggers, Mapping):
        return any(isinstance(event, str) and event in PULL_REQUEST_EVENTS for event in triggers)
    return False


def _call(run: Git, *argv: str) -> subprocess.CompletedProcess[str] | None:
    """One git call, or None where it could not be run."""
    try:
        return run(*argv)
    except (OSError, subprocess.TimeoutExpired):
        return None


def _git(*argv: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *argv], capture_output=True, text=True, check=False, timeout=60)
