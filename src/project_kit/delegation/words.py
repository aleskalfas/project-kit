"""The setting's words, shown once on each machine before a run decides in a person's
place, and the mark that they were (ADR-126 point 7)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from project_kit import session_guard, workspace
from project_kit.decisions_landing import NoAnswer
from project_kit.delegation.reading import Reading, said
from project_kit.delegation.setting import Level, Stops
from project_kit.friction_check import printable
from project_kit.project_config import PROJECT_CONFIG_RELPATH
from project_kit.workspace_usage import git

#: Raised by hand when the wording changes what it says, never for a mended phrase.
WORDS_VERSION = 1

#: The version of the document, as `levels.SCHEMA_VERSION` is.
SCHEMA_VERSION = 1

#: The version of a mark's file. A mark of another version counts as none.
MARK_VERSION = 1


@dataclass(frozen=True)
class Shown:
    """What showing the words came to: `decides` says whether this run may decide in the
    person's place what the words hand on, and `why` why not. `kept` says whether the mark
    of these words is on the machine now."""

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

    @classmethod
    def of(cls, reading: Reading) -> _Stated:
        setting = reading.setting
        return cls(
            setting.level,
            setting.stops,
            tuple(sorted((area.name, area.paths, area.level) for area in setting.areas)),
            reading.deciding_delegate,
            reading.deciding_reviewers,
            setting.declaration.merge_publishes,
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
        }
        digest = hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()
        return f"{WORDS_VERSION}:{digest}"

    @property
    def highest(self) -> Level:
        return max([self.level, *(level for _name, _paths, level in self.areas)])

    @property
    def hands_on(self) -> bool:
        """Whether anything is decided in the person's place. No merge is, until the signs
        that hold one are read (project-kit#4196)."""
        return self.highest >= Level.ANSWER and self.delegate is not None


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
        "No merge is handed on yet, since this backbone cannot read what in a change must wait "
        "for you.",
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
    return lines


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


def show(root: Path, reading: Reading) -> Shown:
    """The words, with the mark that they were shown left on this machine. Raises
    `NoAnswer` where the default branch cannot be read, so no words are known."""
    if reading.tip is None:
        raise NoAnswer(reading.branch.problem or "the default branch resolves to no commit.")
    stated = _Stated.of(reading)
    words, version = _words(stated, reading), stated.version
    if os.environ.get("CI"):
        why = "this runs in continuous integration (`CI` is set), which keeps no mark"
        return Shown(words, version, False, False, why, None)
    mark = _mark_of(root)
    if isinstance(mark, str):
        return Shown(words, version, False, False, mark, None)
    if _marked(mark) == version:
        why = None if stated.hands_on else "the setting hands nothing on"
        return Shown(words, version, True, stated.hands_on, why, mark)
    try:
        _leave(mark, version)
    except OSError as exc:
        why = (
            f"the mark cannot be written to {mark} ({exc.strerror or exc}): run `pkit delegation "
            "words` yourself, in a terminal, and a later run may decide"
        )
        return Shown(words, version, False, False, why, mark)
    why = "this machine had not shown these words: this run stops here, and a later one decides"
    return Shown(words, version, True, False, why, mark)


def _mark_of(root: Path) -> Path | str:
    """Where this project's mark lies on this machine, or why it can have none."""
    configured = os.environ.get("XDG_CONFIG_HOME", "")
    try:
        home = Path(configured) if os.path.isabs(configured) else Path.home() / ".config"
    except RuntimeError as exc:
        return f"no home folder can hold the mark ({exc})"
    known_by = _identity(root)
    if known_by is None:
        return "git names neither the project's origin nor its folder, so no mark is its own"
    name = re.sub(r"[^A-Za-z0-9._-]", "-", known_by.rstrip("/").rpartition("/")[2]).lstrip(".")
    digest = hashlib.sha256(known_by.encode()).hexdigest()[:16]
    return home / "pkit" / "delegation" / f"{name or 'project'}-{digest}.json"


#: An address that names a place from where it is read, so it tells no two projects apart.
_RELATIVE = re.compile(r"\.{1,2}(/|$)")
#: A URL's user part, which may hold a credential.
_USER = re.compile(r"^([A-Za-z][A-Za-z0-9+.-]*://)[^/]*@")


def _identity(root: Path) -> str | None:
    """The project's `origin` address in the one form every clone shares, its user part
    and any query left out, so no credential is in it, or else its git folder. The address
    is read as it is configured, before a rewrite of the person's own adds a token."""
    origin = git(root, "config", "--get", "remote.origin.url").stdout.strip()
    if origin and not _RELATIVE.match(origin):
        return session_guard.normalize_origin_url(_USER.sub(r"\1", origin.partition("?")[0]))
    common = workspace.common_git_dir(root)
    return None if common is None else common.as_posix()


def _marked(mark: Path) -> str | None:
    """The version of the words the mark names, or `None` where it names none that reads."""
    try:
        found: Any = json.loads(mark.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(found, dict):
        return None
    held = cast(dict[str, Any], found)
    version = held.get("words")
    known = held.get("schema_version") == MARK_VERSION and isinstance(version, str)
    return version if known else None


def _leave(mark: Path, version: str) -> None:
    mark.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps({"schema_version": MARK_VERSION, "words": version}, sort_keys=True) + "\n"
    descriptor, temporary = tempfile.mkstemp(dir=mark.parent, prefix=f".{mark.name}.")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.replace(temporary, mark)
    finally:
        Path(temporary).unlink(missing_ok=True)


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
        lines.append(f"These words are marked as shown on this machine, in {shown.mark}.")
    else:
        lines.append("These words are not marked as shown on this machine.")
    lines.append(
        "This run may decide what they hand on."
        if shown.decides
        else f"This run decides nothing in your place: {shown.why}."
    )
    return "\n".join(map(printable, _lines(lines))) + "\n"


def _lines(lines: Sequence[str]) -> list[str]:
    """Each line's text on one line, whatever a value of the project's holds."""
    return [line.replace("\n", " ") for line in lines]
