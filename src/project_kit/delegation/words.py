"""The setting's words, shown once in each clone before a run decides in a person's
place, and the mark that they were (ADR-126 point 7)."""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from project_kit.clone_files import read_json, write_json
from project_kit.decisions_landing import NoAnswer
from project_kit.delegation import levels
from project_kit.delegation.reading import Reading, said
from project_kit.delegation.setting import Level, Stops
from project_kit.friction_check import printable
from project_kit.project_config import PROJECT_CONFIG_RELPATH
from project_kit.workspace_usage import common_dir

#: Raised by hand when the wording changes what it says, never for a mended phrase.
WORDS_VERSION = 2

#: The version of the document, as `levels.SCHEMA_VERSION` is.
SCHEMA_VERSION = 1

#: The mark's file in the clone's common git directory, beside the cleanup's own.
MARK = "pkit-delegation.json"

#: The version of a mark's file. A mark of another version counts as none.
MARK_VERSION = 1


@dataclass(frozen=True)
class Shown:
    """What showing the words came to: `decides` says whether this run may decide in the
    person's place what the words hand on, and `why` why not. `kept` says whether the mark
    of these words is in the clone now."""

    words: tuple[str, ...]
    version: str
    kept: bool
    decides: bool
    why: str | None
    mark: Path | None


# --- the words -------------------------------------------------------------------------


@dataclass(frozen=True)
class _Stated:
    """The values the words state, defaults written out. The setting is the tip's: what a
    checkout or the person's word lowers for one run changes no words."""

    level: Level
    stops: Stops
    areas: tuple[tuple[str, tuple[str, ...], Level], ...]
    delegate: str | None
    merge_reviewers: tuple[str, ...]
    merge_publishes: bool | tuple[str, ...] | None
    untold: tuple[str, ...]  # what a merge needs told and is not, at land (`_UNTOLD`)

    @classmethod
    def of(cls, reading: Reading) -> _Stated:
        setting = reading.setting
        lands = Level.LAND in (setting.level, *(area.level for area in setting.areas))
        told = {"tests": setting.tests, "packages": setting.packages}
        return cls(
            setting.level,
            setting.stops,
            tuple(sorted((area.name, area.paths, area.level) for area in setting.areas)),
            reading.deciding_delegate,
            reading.deciding_reviewers,
            setting.declaration.merge_publishes,
            tuple(key for key, value in told.items() if lands and value is None),
        )

    @property
    def version(self) -> str:
        values = {
            "level": self.level.word,
            "stops": self.stops.word,
            "areas": [[name, list(paths), level.word] for name, paths, level in self.areas],
            "delegate": self.delegate,
            "merge_reviewers": list(self.merge_reviewers),
            "merge_publishes": self.merge_publishes,
            "untold": list(self.untold),
        }
        digest = hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()
        return f"{WORDS_VERSION}:{digest}"

    @property
    def highest(self) -> Level:
        return max([self.level, *(level for _name, _paths, level in self.areas)])


def _hands_on(stated: _Stated, reading: Reading) -> bool:
    """Whether anything is decided in the person's place: an answer, or a merge that no
    change holds."""
    answers = stated.highest >= Level.ANSWER and stated.delegate is not None
    merges = stated.highest == Level.LAND and reading.shared
    return answers or (merges and not levels.setting_reasons(reading))


def _words(stated: _Stated, reading: Reading) -> tuple[str, ...]:
    lines = [f"The project's level is {stated.level.word}."]
    for name, paths, level in stated.areas:
        lines.append(f"The area {name} ({', '.join(paths)}) is at {level.word}.")
    lines += [f"The setting cannot be read, so it counts as ask: {said(f)}" for f in reading.faults]
    if stated.highest == Level.ASK:
        lines.append("Nothing is handed on: a person decides each question.")
    else:
        lines += _answers(stated, reading)
    if stated.highest == Level.LAND:
        lines += _merges(stated)
    else:
        lines.append("Every merge waits for you.")
    lines += [
        "At every level these stay yours: accepting a decision or a rule, a change of this "
        "setting, a consent, a release, and what only your account can settle.",
        "You are told afterwards what was decided in your place: in the pull request that "
        "carries it, and in the report of the agent that decided it.",
        "To lower the level at once for a run, tell it so, or lower the `delegation` block of "
        f"{PROJECT_CONFIG_RELPATH.as_posix()} in the checkout it starts in. A merged change of "
        "that block lowers it for everyone.",
    ]
    return tuple(lines)


def _answers(stated: _Stated, reading: Reading) -> list[str]:
    if stated.delegate is None:
        return [f"No answer is handed on, since {reading.no_delegate}."]
    return [
        f"From the level answer up, {stated.delegate} decides in your place the answers no "
        "change owes: whether a document that went stale still holds, and why one has nothing "
        "to rest on.",
        "Those answers rest on the reviewer the project chose for them, which this setting "
        "neither names nor checks.",
    ]


def _merges(stated: _Stated) -> list[str]:
    reviewers = ", ".join(stated.merge_reviewers)
    lines = [
        "At the level land a change is meant to merge without asking you, once its checks pass "
        + (f"and {reviewers} approve it." if reviewers else "and the merge reviewers approve it."),
        "It merges so only through a component of the project that merges on this setting, and "
        "only where nothing found in the change must wait for you. What cannot be read waits.",
        _STOPS[stated.stops],
        "At every step these wait for you: this setting, which branch is the default one, a "
        "release, a consent, a decision or a rule, and code from outside the project.",
    ]
    if not reviewers:
        lines.append("No merge reviewer that counts is declared, so no merge is handed on.")
    publishes = stated.merge_publishes
    if isinstance(publishes, tuple):
        lines.append(f"A change to one of these releases or publishes: {', '.join(publishes)}.")
    elif publishes is False:
        lines.append("The setting says that no merge releases or publishes.")
    else:
        lines.append(
            "The setting does not say that merges neither release nor publish, so no merge is "
            "handed on."
        )
    if stated.untold:
        untold = " or ".join(_UNTOLD[key] for key in stated.untold)
        lines.append(f"The setting does not say {untold}, so no merge is handed on.")
    return lines


#: What a merge needs the setting to tell, by the setting's key.
_UNTOLD: Mapping[str, str] = {
    "tests": "where the project's tests lie",
    "packages": "which files name its packages",
}

_STOPS: Mapping[Stops, str] = {
    Stops.FULL: (
        "The stops are at full: a merge also waits for you wherever it alters a file that "
        "governs reviews, merges, agents or packages. Until the list of those files can be "
        "read, no merge is handed on."
    ),
    Stops.FEW: (
        "The stops are at few: a merge waits for you where the change weakens a check or lets "
        "agents do more. A mere rewording of an agent's or a rule's file no longer stops."
    ),
    Stops.OFF: (
        "The stops are at off: a change that weakens a check or lets agents do more no longer "
        "stops. It merges once its reviewers approve it, and heads your report. Undoing a "
        "change does not undo what ran meanwhile."
    ),
}


# --- showing them ----------------------------------------------------------------------


def of(reading: Reading) -> tuple[str, ...]:
    """The words of a setting, shown to nobody and marked nowhere."""
    return _words(_Stated.of(reading), reading)


def show(started_in: Path, reading: Reading) -> Shown:
    """The words, with the mark that they were shown left in the clone of `started_in`, the
    checkout the run was started in. Raises `NoAnswer` where the default branch cannot be
    read, so no words are known, or where `started_in` lies in no clone."""
    if reading.tip is None:
        raise NoAnswer(reading.branch.problem or "the default branch resolves to no commit.")
    stated = _Stated.of(reading)
    words, version = _words(stated, reading), stated.version
    if os.environ.get("CI"):
        why = "this runs in continuous integration (`CI` is set), which keeps no mark"
        return Shown(words, version, False, False, why, None)
    common = common_dir(started_in)
    if common is None:
        raise NoAnswer(f"{started_in} is in no git repository, so no clone can hold the mark.")
    mark = common / MARK
    if _marked(mark) == version:
        decides = _hands_on(stated, reading)
        why = None if decides else "the setting hands nothing on"
        return Shown(words, version, True, decides, why, mark)
    try:
        write_json(mark, {"schema_version": MARK_VERSION, "words": version})
    except OSError as exc:
        why = (
            f"the mark cannot be written to {mark} ({exc.strerror or exc}): run `pkit delegation "
            "words` yourself, in a terminal in this clone, and a later run may decide"
        )
        return Shown(words, version, False, False, why, mark)
    why = "this clone had not shown these words: this run stops here, and a later one decides"
    return Shown(words, version, True, False, why, mark)


def _marked(mark: Path) -> str | None:
    """The version of the words the mark names, or `None` where it names none that reads."""
    try:
        found: Any = read_json(mark)
    except (OSError, ValueError):
        return None
    if not isinstance(found, dict):
        return None
    held = cast(dict[str, Any], found)
    version = held.get("words")
    known = held.get("schema_version") == MARK_VERSION and isinstance(version, str)
    return version if known else None


# --- the document and the human view ---------------------------------------------------


def document(shown: Shown) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "problem": None,
        "words": list(shown.words),
        "version": shown.version,
        "mark": None if shown.mark is None else shown.mark.as_posix(),
        "mark_kept": shown.kept,
        "decides": shown.decides,
        "why": shown.why,
    }


def render_human(shown: Shown) -> str:
    lines: list[str] = ["What agents decide in your place here", ""]
    lines += [f"- {line}" for line in shown.words]
    lines.append("")
    if shown.kept:
        lines.append(f"These words are marked as shown in this clone, in {shown.mark}.")
    else:
        lines.append("These words are not marked as shown in this clone.")
    lines.append(
        "This run may decide what they hand on."
        if shown.decides
        else f"This run decides nothing in your place: {shown.why}."
    )
    return "\n".join(map(printable, _lines(lines))) + "\n"


def _lines(lines: Sequence[str]) -> list[str]:
    """Each line's text on one line, whatever a value of the project's holds."""
    return [line.replace("\n", " ") for line in lines]
