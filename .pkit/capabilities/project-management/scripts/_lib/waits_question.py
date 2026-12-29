"""The install's question of the key that turns the checks of waits on
([project-management:DEC-085-issue-waits] point 11, [pkit:ADR-109] point 10).

A new project starts with the checks of waits on, as COR-066 point 4 turns its
refusal on: the install of the capability, where the project holds no key, asks
whether to turn them on, with consent as COR-048 point 5 asks. `bootstrap`, the
capability's first-time setup (DEC-017), asks it:

- **What the question shows.** What the install's read of the tracker found: how
  many open issues it holds, or that they could not be read in full
  (:func:`read_tracker`).
- **Its default answer** is on only where that read was whole and found no open
  issue, since only there is nothing to convert. Elsewhere it is off, and the
  question points to the conversion first (`convert-waits`, DEC-085 point 10).
- **Asked once,** at a terminal, by the install's bootstrap: the run that finds no
  bootstrap stamp. An upgrade never asks, nor a later run of bootstrap.
- **With nobody to ask,** only an explicit flag turns them on, and without one
  nothing is written, so the checks stay off. The flag is the person's answer, and
  counts on any run where the project holds no key.
- **The answer is recorded in the key,** ``waits_checks: true`` or ``false`` in
  ``project/config.yaml`` (:func:`write`), which counts once that file merges into
  the default branch (ADR-109 point 10). A project that holds the key, whatever its
  value, is asked nothing, and nothing is written over it.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from _lib import issue_list, waits_key

#: The open issues the read lists at most. A listing that reaches it is not whole.
LIMIT = 1000

#: The flag that answers the question without asking, and its negation.
FLAG = "--waits-checks"
NO_FLAG = "--no-waits-checks"

#: The command that converts a project's `## Dependencies` sections into waits.
CONVERT = "pkit pm convert-waits --out <file>"

#: What a byte-order mark looks like once the file is decoded.
_BOM = "﻿"


class Refused(Exception):
    """The key could not be written, with why; nothing was written."""


@dataclass(frozen=True)
class TrackerRead:
    """What the install's read of the tracker found: how many open issues of work it
    holds, None where they could not be listed, whether the read was whole, and why
    not."""

    open_issues: int | None
    whole: bool
    why: str = ""

    @property
    def empty(self) -> bool:
        """Whether the tracker was read in full and holds no open issue."""
        return self.whole and self.open_issues == 0

    def found(self, repo: str) -> str:
        """What the read found, as a sentence."""
        if self.open_issues is None:
            return f"The open issues of `{repo}` could not be read ({self.why})."
        if not self.whole:
            return (
                f"`{repo}` has at least {self.open_issues} open issues; they were not read "
                f"in full ({self.why})."
            )
        if self.open_issues == 0:
            return f"`{repo}` has no open issue."
        plural = "issue" if self.open_issues == 1 else "issues"
        return f"`{repo}` has {self.open_issues} open {plural}."


def read_tracker(
    config: dict[str, Any],
    *,
    gh_call: issue_list.GhCall | None = None,
    limit: int = LIMIT,
) -> TrackerRead:
    """The open issues of work the tracker holds, read through the one read of
    issues, which leaves state issues out (DEC-058 point 3)."""
    try:
        listing = issue_list.list_issues(
            config, ["--state", "open", "--limit", str(limit)], fields="number", gh_call=gh_call
        )
    except FileNotFoundError:
        return TrackerRead(None, False, "`gh` is not on PATH")
    if listing.rows is None:
        return TrackerRead(None, False, listing.why or "gh gave no list of issues")
    if listing.returned >= limit:
        return TrackerRead(len(listing.rows), False, f"the listing reached its limit of {limit}")
    return TrackerRead(len(listing.rows), True)


def holds_key(config: Mapping[str, Any]) -> bool:
    """Whether the project's configuration holds the key, whatever its value."""
    return waits_key.KEY in config


def question(read: TrackerRead, repo: str) -> str:
    """The question, with what the read found, and its default answer in the prompt."""
    lead = (
        "The checks of waits hold a Task back until the work it waits for has landed: "
        "it is not offered, started or merged before then (project-management DEC-085)."
    )
    if read.empty:
        return (
            f"{lead}\n{read.found(repo)} Nothing needs converting first.\n"
            "Turn the checks of waits on? [Y/n]: "
        )
    return (
        f"{lead}\n{read.found(repo)} An open Task whose waits are not recorded would be held "
        f"until it records them. Convert the `## Dependencies` sections first, with "
        f"`{CONVERT}`, then turn the checks on by setting `{waits_key.KEY}: true` in "
        "project/config.yaml.\nTurn the checks of waits on now? [y/N]: "
    )


@dataclass(frozen=True)
class Answer:
    """What to record: ``value``, the key's value, None for nothing; and ``said``,
    the lines to print."""

    value: bool | None
    said: str


def answer(
    read: TrackerRead | None,
    repo: str,
    *,
    flag: bool | None,
    asking: bool,
    at_terminal: bool,
    ask: Callable[[str], str] | None = None,
) -> Answer:
    """The person's answer: ``flag`` where they gave one; else, where ``asking`` and
    a person is ``at_terminal``, what they answer to :func:`question` about ``read``,
    asked through ``ask``, the terminal's own prompt where None; else nothing. A
    reply that is neither yes nor no asks again, an empty one takes the default, and
    the end of input records nothing."""
    if flag is not None:
        given = FLAG if flag else NO_FLAG
        return Answer(flag, f"The checks of waits: {_word(flag)}, as {given} answers.")
    if not asking:
        return Answer(None, "")
    if not at_terminal or read is None:
        return Answer(None, unanswered(read, repo))
    prompt = question(read, repo)
    asked = ask or input
    while True:
        try:
            reply = asked(prompt).strip().lower()
        except EOFError:
            return Answer(None, "No answer was given, so the checks of waits stay off.")
        if reply == "":
            return Answer(read.empty, f"The checks of waits: {_word(read.empty)}.")
        if reply in ("y", "yes"):
            return Answer(True, "The checks of waits: on.")
        if reply in ("n", "no"):
            return Answer(False, "The checks of waits: off.")
        prompt = "Please answer y or n: "


def unanswered(read: TrackerRead | None, repo: str) -> str:
    """What the install says where nobody was at a terminal to ask."""
    found = f" {read.found(repo)}" if read is not None else ""
    return (
        "The checks of waits stay off: nobody was at a terminal to ask whether to turn "
        f"them on.{found} To turn them on, run bootstrap again with {FLAG}, or set "
        f"`{waits_key.KEY}: true` in project/config.yaml, in a change you authorise."
    )


def _word(value: bool) -> str:
    return "on" if value else "off"


def write(path: Path, value: bool) -> None:
    """Record ``value`` as the key in the configuration at ``path``, which holds no
    key yet: the key is added at the end, every other byte kept, and the file must
    read back as it was with only the key added. Otherwise :class:`Refused` is
    raised and nothing is written."""
    try:
        raw = path.read_bytes().decode("utf-8")
        before = YAML(typ="safe").load(raw.removeprefix(_BOM)) or {}
    except (OSError, UnicodeDecodeError, YAMLError) as exc:
        raise Refused(f"{path} could not be read: {exc}") from exc
    if not isinstance(before, dict):
        raise Refused(f"{path} does not hold a mapping")
    if holds_key(before):
        raise Refused(f"{path} already holds `{waits_key.KEY}`, and nothing is written over it")
    newline = "\r\n" if "\r\n" in raw else "\n"
    lines = [
        "",
        f"# The checks of waits, {_word(value)} ([project-management:DEC-085-issue-waits] "
        "point 11), as the",
        "# person answered at the install. They count once this file merges into the default",
        "# branch.",
        f"{waits_key.KEY}: {'true' if value else 'false'}",
        "",
    ]
    head = raw if not raw or raw.endswith(("\n", "\r")) else raw + newline
    updated = head + newline.join(lines)
    try:
        after = YAML(typ="safe").load(updated.removeprefix(_BOM))
    except YAMLError:
        after = None
    if after != {**before, waits_key.KEY: value}:
        raise Refused(
            f"{path} would not read back with only `{waits_key.KEY}` added, so nothing was "
            f"written: add `{waits_key.KEY}: {'true' if value else 'false'}` by hand"
        )
    try:
        path.write_bytes(updated.encode("utf-8"))
    except OSError as exc:
        raise Refused(f"{path} could not be written: {exc}") from exc
