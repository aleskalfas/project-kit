"""What the person's delegation setting says of a change, as the backbone answers it
([pkit:ADR-126] point 4, [project-management:DEC-109-merges-on-the-setting] point 1).

`read` runs `pkit delegation levels` for the change and reads its document by its keys
([pkit:ADR-097] point 3). This capability never reads the setting itself.

`Levels.hands_merges_on` says whether the setting hands merges on where the change lies.
It is no word on this merge: a sign, a file kept below land or another base holds one
merge, and the setting hands on the others all the same.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import backbone
from _lib import document_keys as keys
from _lib.author_delta import local_commits

COMMAND = ("pkit", "delegation", "levels")
SCHEMA_VERSION = 1
TIMEOUT = 600

#: The levels, and the one that hands merges on.
LAND = "land"
LEVELS = ("ask", "answer", LAND)

#: Why the backbone does not hand a merge on: what the setting itself lacks for any merge,
#: and what holds only the change asked about.
_OF_THE_SETTING = frozenset(
    {
        "fault",
        "no-remote",
        "merge-reviewer",
        "merge-publishes",
        "stops-full",
        "tests",
        "packages",
    }
)
_OF_THE_CHANGE = frozenset({"other-base", "host-tip", "below-land", "signs"})


class NoAnswer(Exception):
    """What the setting says of the change cannot be told, and the message says why."""


@dataclass(frozen=True)
class AlteredFile:
    """A file the change alters. `test` is None where the setting does not say where the
    project's tests lie, and `moved_to` where git finds it moved to, if it does."""

    path: str
    level: str
    test: bool | None
    moved_to: str | None


@dataclass(frozen=True)
class Levels:
    """The setting for a change: the project's `level`, each reason `lacks` that keeps
    any merge with a person, the default branch's `tip`, the tree the merge into it
    gives, and each file the two hold otherwise."""

    level: str
    lacks: tuple[str, ...]
    tip: str
    landing_tree: str
    files: tuple[AlteredFile, ...]

    @property
    def hands_merges_on(self) -> bool:
        at_land = self.level == LAND or any(file.level == LAND for file in self.files)
        return at_land and not self.lacks


def hands_merges_on(base: str, head: str, *, cwd: Path) -> tuple[bool, str]:
    """Whether the setting hands merges on where the change lies, and why nobody can tell,
    or "". What cannot be told hands nothing on."""
    try:
        return read(base, head, cwd=cwd).hands_merges_on, ""
    except NoAnswer as exc:
        return False, str(exc)


def read(
    base: str,
    head: str,
    *,
    cwd: Path,
    run: Callable[..., subprocess.CompletedProcess[str]] | None = None,
) -> Levels:
    """The setting for the change `head`, a commit, onto the branch `base`, from the
    checkout `cwd`, which fetches the commit where it lacks it. Raises `NoAnswer`. `run`,
    when given, runs both `git` and `pkit`."""
    if not base or not head:
        raise NoAnswer("the change's base or its head is unknown")
    missing = local_commits(((head, "the head"),), cwd=cwd, run=run or subprocess.run)
    if missing:
        raise NoAnswer(missing)
    try:
        proc = (run or backbone.run)(
            [*COMMAND, "--base", base, "--head", head, "--json"],
            cwd=cwd,
            env={**os.environ, "PKIT_NO_ROUTE": "1"},
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise NoAnswer(f"`{' '.join(COMMAND)}` gave no answer: {exc}") from exc
    try:
        document = json.loads(proc.stdout or "")
    except ValueError as exc:
        said = [line.strip() for line in (proc.stderr or "").splitlines() if line.strip()]
        why = said[-1] if said else f"it exited {proc.returncode} and printed no document"
        raise NoAnswer(f"`{' '.join(COMMAND)}` gave no answer: {why}") from exc
    return levels_of(document)


def levels_of(document: Any) -> Levels:
    """The setting a document of the command states for a change. Raises `NoAnswer` for
    one that states none, or that this reading does not know."""
    if not isinstance(document, Mapping):
        raise NoAnswer(f"`{' '.join(COMMAND)}` answered no document")
    try:
        return _levels(document)
    except keys.Untold as exc:
        raise NoAnswer(f"`{' '.join(COMMAND)}` answered what cannot be read: {exc}") from exc


def _levels(document: Mapping[str, Any]) -> Levels:
    version = keys.number(document, "schema_version", "")
    if version != SCHEMA_VERSION:
        raise NoAnswer(
            f"`{' '.join(COMMAND)}` answered at version {version}; this reads {SCHEMA_VERSION}"
        )
    problem = keys.text_or_null(document, "problem", "")
    if problem is not None:
        raise NoAnswer(problem)
    change = keys.mapping(document, "change", "")
    reasons = [
        keys.one_of(reason, "reason", where, _OF_THE_SETTING | _OF_THE_CHANGE)
        for where, reason in keys.objects(change, "reasons", "change")
    ]
    return Levels(
        level=keys.one_of(keys.mapping(document, "setting", ""), "level", "setting", LEVELS),
        lacks=tuple(reason for reason in reasons if reason in _OF_THE_SETTING),
        tip=keys.text(document, "tip", ""),
        landing_tree=keys.text(change, "landing_tree", "change"),
        files=tuple(
            AlteredFile(
                path=keys.text(file, "path", where),
                level=keys.one_of(file, "level", where, LEVELS),
                test=keys.flag_or_null(file, "test", where),
                moved_to=keys.text_or_null(file, "moved_to", where),
            )
            for where, file in keys.objects(change, "files", "change")
        ),
    )
