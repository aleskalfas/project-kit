"""What the setting hands on, for named files and for a change (ADR-126 points 3 and 4).

`pkit delegation levels` prints it. A merging component reads the document and computes
none of it.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from project_kit import answer_files
from project_kit import commit_contributions as contributions
from project_kit import default_branch as db
from project_kit.decisions_landing import NoAnswer, landing_tree
from project_kit.delegation.reading import Lowering, Reading, Role, said, tip_named
from project_kit.delegation.setting import Level, Stops
from project_kit.friction_check import printable
from project_kit.friction_discovery import pattern_matcher
from project_kit.friction_git import (
    SHORT,
    CommitTree,
    FrictionCheckError,
    parse_name_status,
    run_git,
)
from project_kit.working_tree import nul_separated

#: The version of the document. It rises only when one of its own keys, or a value of one
#: of its sets, goes (ADR-097 point 4).
SCHEMA_VERSION = 1

#: Why a merge is not handed on, each a value of the document's `reason`.
FAULT = "fault"
NO_REMOTE = "no-remote"
OTHER_BASE = "other-base"
HOST_TIP = "host-tip"
BELOW_LAND = "below-land"
MERGE_REVIEWER = "merge-reviewer"
MERGE_PUBLISHES = "merge-publishes"
STOPS_FULL = "stops-full"
TESTS = "tests"
PACKAGES = "packages"
SIGNS = "signs"
REASONS = (
    FAULT,
    NO_REMOTE,
    OTHER_BASE,
    HOST_TIP,
    BELOW_LAND,
    MERGE_REVIEWER,
    MERGE_PUBLISHES,
    STOPS_FULL,
    TESTS,
    PACKAGES,
    SIGNS,
)


@dataclass(frozen=True)
class Placed:
    """A named file with its level, and why its answers stay a person's, where they do."""

    path: str
    level: Level
    area: str | None
    at_tip: bool
    held: str | None


@dataclass(frozen=True)
class Altered:
    """A file a change alters."""

    path: str
    level: Level
    area: str | None
    test: bool | None  # `None` where the project does not say where its tests lie
    moved_to: str | None
    own_answer: bool  # an answer file the change adds, which takes no level of the merge


@dataclass(frozen=True)
class Reason:
    reason: str
    says: str


@dataclass(frozen=True)
class Sign:
    """A sign that holds or marks a merge; `sign` is `None` where the signs as a whole
    could not be read, and `read` says whether this one was."""

    sign: str | None
    read: bool
    says: str


@dataclass(frozen=True)
class Change:
    base: str
    head: str
    landing_tree: str
    files: tuple[Altered, ...]
    reasons: tuple[Reason, ...]
    holds: tuple[Sign, ...]
    marked: tuple[Sign, ...]

    @property
    def handed_on(self) -> bool:
        return not self.reasons


class NotAFile(ValueError):
    """A name given as a file's that can be none's."""


# --- named files -----------------------------------------------------------------------


def paths(root: Path, reading: Reading, named: Sequence[str]) -> tuple[Placed, ...]:
    """Each named file's level. A folder is refused: its files may take other levels.
    Raises `NotAFile` for a name that is no file's."""
    files: frozenset[str] = frozenset()
    if reading.tip is not None:
        with CommitTree(root, reading.tip) as tree:
            files = frozenset(tree.files())
    return tuple(_placed(root, reading, name, files) for name in named)


def _placed(root: Path, reading: Reading, name: str, files: frozenset[str]) -> Placed:
    pure = PurePosixPath(os.path.normpath(name))
    if not name or pure.is_absolute() or ".." in pure.parts:
        raise NotAFile(f"{name!r} is not a file's path from the project's root, inside it.")
    path = pure.as_posix()
    if (root / path).is_dir() or any(file.startswith(f"{path}/") for file in files):
        raise NotAFile(f"{name!r} is a folder, whose files may take other levels: name files.")
    level, area = reading.level_of(path)
    held = None
    if level < Level.ANSWER:
        held = f"its level is {level.word}"
    elif reading.deciding_delegate is None:
        held = reading.no_delegate
    return Placed(path, level, area, path in files, held)


# --- a change --------------------------------------------------------------------------


def change(root: Path, reading: Reading, base: str, head_rev: str, host_tip: str | None) -> Change:
    """What the setting hands on for the change `head_rev` onto `base`, whose merge is
    judged into the tip whatever the base. Raises `NoAnswer` where it cannot tell."""
    if reading.tip is None:
        raise NoAnswer(reading.branch.problem or "the default branch resolves to no commit.")
    try:
        return _change(root, reading, reading.tip, base, head_rev, host_tip)
    except FrictionCheckError as exc:
        raise NoAnswer(exc.message) from exc


def _change(
    root: Path, reading: Reading, tip: str, base: str, head_rev: str, host_tip: str | None
) -> Change:
    head = contributions.commit_named(root, head_rev, "--head")
    if db.is_shallow(root):
        raise NoAnswer(
            "this clone is shallow, so git's merge may not be the one the host makes; fetch the "
            "history (`git fetch --unshallow`) and run again."
        )
    landing = landing_tree(root, tip, head)
    files = _altered(root, reading, tip, landing)
    holds = (_SIGNS_UNREAD,)
    reasons = (
        *_setting_reasons(reading),
        *_tip_reasons(root, reading, tip, base, host_tip),
        *_file_reasons(files),
        *(Reason(SIGNS, sign.says) for sign in holds),
    )
    return Change(base, head, landing, files, reasons, holds, marked=())


#: Until the backbone reads the signs of ADR-126 point 5, it can tell none of them, and a
#: sign that cannot be read keeps the merge with a person (project-kit#4196).
_SIGNS_UNREAD = Sign(
    None,
    False,
    "This backbone cannot read yet what in a change waits for a person or loosens a guard, "
    "so a person decides the merge.",
)


def _altered(root: Path, reading: Reading, tip: str, landing: str) -> tuple[Altered, ...]:
    """Each file the landing state holds otherwise than the tip, both paths of a move."""
    listed = run_git(root, "diff-tree", "-r", "-z", "-M", "--name-status", tip, landing).stdout
    moves = {
        entry.old_path: entry.path
        for entry in parse_name_status(nul_separated(listed))
        if entry.old_path is not None
    }
    tests = reading.setting.tests
    found: list[Altered] = []
    for path, (before, _after) in contributions.raw_diff(root, tip, landing):
        level, area = reading.level_of(path)
        added = before[0] == contributions.ABSENT
        found.append(
            Altered(
                path,
                level,
                area,
                None if tests is None else any(pattern_matcher(test)(path) for test in tests),
                moves.get(path),
                added and answer_files.is_answer_file(path),
            )
        )
    return tuple(found)


def _setting_reasons(reading: Reading) -> list[Reason]:
    """What the setting itself lacks for any merge to be handed on (point 3)."""
    if reading.faults:
        faults = " ".join(said(fault) for fault in reading.faults)
        return [Reason(FAULT, f"The setting cannot be read, so everything reads ask: {faults}")]
    found: list[Reason] = []
    if not reading.deciding_reviewers:
        unfilled = "; ".join(f"{r.name}: {r.unfilled}" for r in reading.merge_reviewers)
        found.append(
            Reason(
                MERGE_REVIEWER,
                "No merge reviewer is declared that counts"
                + (f" ({unfilled})." if unfilled else "."),
            )
        )
    publishes = reading.setting.declaration.merge_publishes
    if publishes is None:
        found.append(Reason(MERGE_PUBLISHES, "Nobody said whether a merge releases or publishes."))
    elif publishes is True:
        found.append(Reason(MERGE_PUBLISHES, "Any merge here may release or publish."))
    if reading.stops == Stops.FULL:
        found.append(Reason(STOPS_FULL, "The stops are at full, which hands no merge on yet."))
    if reading.setting.tests is None:
        found.append(Reason(TESTS, "The setting does not say where the project's tests lie."))
    if reading.setting.packages is None:
        found.append(Reason(PACKAGES, "The setting does not say which files name its packages."))
    return found


def _tip_reasons(
    root: Path, reading: Reading, tip: str, base: str, host_tip: str | None
) -> list[Reason]:
    found: list[Reason] = []
    if not reading.shared:
        found.append(
            Reason(NO_REMOTE, "The project has no remote, so no host holds a tip to confirm.")
        )
    if db.branch_named(root, base) != reading.branch.name:
        found.append(Reason(OTHER_BASE, f"The base {base!r} is not the default branch."))
    if host_tip is None:
        found.append(Reason(HOST_TIP, "Nobody named the tip the host holds (`--host-tip`)."))
    elif host_tip.lower() != tip:
        found.append(
            Reason(
                HOST_TIP,
                f"The host's tip is {host_tip}, and this answer reads {tip}: fetch, and ask again.",
            )
        )
    return found


def _file_reasons(files: Sequence[Altered]) -> list[Reason]:
    below = [file for file in files if file.level < Level.LAND and not file.own_answer]
    if not below:
        return []
    named = ", ".join(f"{file.path} ({file.level.word})" for file in below)
    return [Reason(BELOW_LAND, f"Not every file the change alters takes land: {named}.")]


# --- the document ----------------------------------------------------------------------


def _role(role: Role | None) -> dict[str, Any] | None:
    if role is None:
        return None
    return {"name": role.name, "fills": role.unfilled is None, "why": role.unfilled}


def _lowering(low: Lowering) -> dict[str, Any]:
    return {
        "source": low.source,
        "checkout": low.place,
        "faults": [said(fault) for fault in low.faults],
    }


def _setting(reading: Reading) -> dict[str, Any]:
    publishes = reading.setting.declaration.merge_publishes
    return {
        "level": reading.level.word,
        "stops": reading.stops.word,
        "faults": [said(fault) for fault in reading.faults],
        "lowerings": [_lowering(low) for low in reading.lowerings],
        "delegate": _role(reading.delegate),
        "merge_reviewers": [_role(role) for role in reading.merge_reviewers],
        "merge_publishes": publishes if isinstance(publishes, bool) else None,
        "publishing_files": list(publishes) if isinstance(publishes, tuple) else None,
    }


def _document(reading: Reading) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "problem": None,
        "default_branch": reading.branch.name,
        "tip": reading.tip,
        "setting": _setting(reading),
    }


def paths_document(reading: Reading, placed: Sequence[Placed]) -> dict[str, Any]:
    return {
        **_document(reading),
        "paths": [
            {
                "path": each.path,
                "level": each.level.word,
                "area": each.area,
                "at_tip": each.at_tip,
                "answers_handed_on": each.held is None,
                "why": each.held,
            }
            for each in placed
        ],
    }


def change_document(reading: Reading, found: Change) -> dict[str, Any]:
    def signs(listed: Sequence[Sign]) -> list[dict[str, Any]]:
        return [{"sign": each.sign, "read": each.read, "says": each.says} for each in listed]

    return {
        **_document(reading),
        "change": {
            "base": found.base,
            "head": found.head,
            "landing_tree": found.landing_tree,
            "handed_on": found.handed_on,
            "reasons": [{"reason": each.reason, "says": each.says} for each in found.reasons],
            "files": [
                {
                    "path": each.path,
                    "level": each.level.word,
                    "area": each.area,
                    "test": each.test,
                    "moved_to": each.moved_to,
                    "own_answer": each.own_answer,
                }
                for each in found.files
            ],
            "holds": signs(found.holds),
            "marked": signs(found.marked),
        },
    }


def no_answer_document(problem: str) -> dict[str, Any]:
    return {"schema_version": SCHEMA_VERSION, "problem": problem}


def render_json(document: Mapping[str, Any]) -> str:
    """The document, keys sorted. A path git holds in no encoding is written escaped."""
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


# --- the human view --------------------------------------------------------------------


def _header(reading: Reading) -> list[str]:
    if reading.tip is None:
        lines = ["Delegation setting: ask, since the default branch cannot be read"]
    else:
        level, stops = reading.level.word, reading.stops.word
        lines = [f"Delegation setting: {level}, stops {stops}   (as {tip_named(reading)} holds it)"]
    lines += [f"  reads ask: {said(fault)}" for fault in reading.faults]
    for low in reading.lowerings:
        where = "the person's word" if low.place is None else low.place
        why = "".join(f" ({said(fault)})" for fault in low.faults)
        lines.append(f"  counts where lower: {where}{why}")
    lines.append(
        f"  delegate: {reading.deciding_delegate or f'nobody, since {reading.no_delegate}'}"
    )
    return lines


def _area(area: str | None) -> str:
    return "" if area is None else f", by the area {area}"


def render_paths(reading: Reading, placed: Sequence[Placed]) -> str:
    lines = [*_header(reading), "", "FILES — who decides an answer no change owes"]
    for each in placed:
        who = "the delegate" if each.held is None else f"a person, since {each.held}"
        unknown = "" if each.at_tip or reading.tip is None else "   (no such file at the tip)"
        lines.append(f"  {each.path}: {each.level.word}{_area(each.area)} — {who}{unknown}")
    return "\n".join(map(printable, lines)) + "\n"


def render_change(reading: Reading, found: Change) -> str:
    verdict = "handed on" if found.handed_on else "a person's to decide"
    lines = [*_header(reading), "", f"MERGE of {found.head[:SHORT]} into {found.base} — {verdict}"]
    lines += [f"  {each.says}" for each in found.reasons]
    lines += ["", f"FILES — {len(found.files)} altered"]
    for each in found.files:
        moved = "" if each.moved_to is None else f"   (moved to {each.moved_to})"
        own = "   (the change's own answers)" if each.own_answer else ""
        lines.append(f"  {each.path}: {each.level.word}{_area(each.area)}{moved}{own}")
    if found.marked:
        lines += ["", "MARKED — for the report"]
        lines += [f"  {each.says}" for each in found.marked]
    return "\n".join(map(printable, lines)) + "\n"
