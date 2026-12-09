"""The companion schema's contract for one call of a bundle's command, as data and parsing:
the input a call gives and the answers it reads ([software-engineering:DEC-005-floor-of-checks]
points 3, 4 and 6; [software-engineering:DEC-012-copy-findings-by-origin] points 1, 3 and 4).
The floor's check composes the input, so it answers for both halves here (ADR-111 point 3).
It runs nothing: the calls through the backbone's means are `_lib.bundles`'.

- **The input** (`Sides`, `Request`): the side a call checks, its tree, the repository's
  checkouts, the files to check and the environment the run had active. A request may ask,
  beside the full run, for the files as the bundle's formatter writes them (`FORMATTED`),
  or for its copy findings alone (`COPIES`).
- **The answer** (`read_answer`) is read against the schema's `answer` form, and anything
  else is no answer, which fails the check (DEC-005 point 6). A project's bundle answers
  with its findings alone (DEC-005 point 4). A finding that holds a `copy` object is a copy
  finding, parsed once here into a `Copy`, which takes no count (DEC-012 point 2).
- **The answer to `FORMATTED`** (`read_formatted`) holds every file asked for, as its
  formatter writes it or as it stands, and nothing else.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

#: The requests a call may make beside the full run (DEC-012 point 3).
FORMATTED = "formatted"
COPIES = "copies"

#: The keys a finding must carry, and those it may carry beside (DEC-005 point 3).
_FINDING_KEYS = ("tool", "rule", "file", "message")
_FINDING_OPTIONAL = ("line", "measure", "limit", "value", "item")

#: The key that makes a finding a copy finding, and the keys of its object (DEC-012 point 1).
COPY = "copy"
_COPY_KEYS = ("lines", "alike", "excepted")

#: The keys of a capability's full answer; a project's bundle prints `findings` alone.
_FULL_ANSWER = (
    "findings",
    "missing",
    "settings",
    "bundle_settings",
    "environment",
    "measures",
    "numbers",
    "exceptions",
)


@dataclass(frozen=True)
class Request:
    """The document one call of a bundle's command takes on standard input."""

    side: str
    tree: Path
    checkouts: list[str]
    files: list[str]
    environment: str | None
    ask: str | None = None

    def document(self) -> dict[str, Any]:
        document: dict[str, Any] = {
            "side": self.side,
            "tree": str(self.tree),
            "checkouts": self.checkouts,
            "files": self.files,
            "environment": self.environment,
        }
        if self.ask is not None:
            document["ask"] = self.ask
        return document


@dataclass(frozen=True)
class Sides:
    """Where each side is read, and what every call is given."""

    root: Path
    head_tree: Path
    base_tree: Path
    checkouts: list[str]
    environment: str | None

    def request(self, side: str, tree: Path, files: list[str], ask: str | None = None) -> Request:
        return Request(side, tree, self.checkouts, files, self.environment, ask)


@dataclass(frozen=True)
class Place:
    """A stretch of code by its file and its first and last lines."""

    file: str
    start: int
    end: int


@dataclass(frozen=True)
class Copy:
    """One copy finding: the finding as the bundle printed it, less its `copy` object, and
    what that object gives: the block's lines of code, each stretch alike a part of it, and
    whether an exception excepts it (DEC-012 point 1)."""

    finding: Mapping[str, Any]
    lines: tuple[int, ...]
    alike: tuple[Place, ...]
    excepted: bool = False

    @property
    def file(self) -> str:
        return str(self.finding["file"])

    @property
    def tool(self) -> str:
        return str(self.finding["tool"])


@dataclass(frozen=True)
class Answer:
    """What a bundle's command printed, read against the companion schema's `answer`. The
    copy findings are apart from the other findings, which are counted (DEC-005 point 7)."""

    findings: list[Mapping[str, Any]]
    missing: list[Mapping[str, Any]] = field(default_factory=list)
    settings: list[Mapping[str, Any]] = field(default_factory=list)
    bundle_settings: list[Mapping[str, Any]] = field(default_factory=list)
    environment: str | None = None
    measures: list[Mapping[str, Any]] = field(default_factory=list)
    numbers: list[Mapping[str, Any]] = field(default_factory=list)
    exceptions: list[Mapping[str, Any]] = field(default_factory=list)
    copies: list[Copy] = field(default_factory=list)


def _printed(envelope: Mapping[str, Any]) -> Mapping[str, Any] | str:
    """The one JSON document the command printed, or why there is none: the run ended any
    other way than `answered`, or it printed something else."""
    if envelope.get("ending") != "answered":
        why = envelope.get("why") or f"the run ended {envelope.get('ending')!r}"
        tail = str(envelope.get("stderr_tail") or "").strip()
        return f"{why}" + (f" (it said: {tail.splitlines()[-1]})" if tail else "")
    output = envelope.get("output")
    try:
        document = json.loads(output) if isinstance(output, str) else None
    except ValueError:
        document = None
    if not isinstance(document, Mapping):
        return "it printed something other than one JSON document"
    return document


def read_answer(
    envelope: Mapping[str, Any],
    *,
    project: bool,
    ask: str | None = None,
    exceptions_reported: bool = False,
) -> Answer | str:
    """The answer the envelope carries, or why there is none (module docstring).

    Asked for its copy findings alone (`ask` `COPIES`), the command prints `findings`
    alone, each a copy finding. A project's bundle gives no copy finding an exception.
    `exceptions_reported` is set by one caller alone: the head's full run, whose forms of
    suppression the check reports. There, an excepted copy whose form `exceptions` does not
    list is no answer; every other answer takes `excepted` as given (DEC-012 point 2)."""
    document = _printed(envelope)
    if isinstance(document, str):
        return document
    allowed = {"findings"} if project or ask == COPIES else set(_FULL_ANSWER)
    extra = sorted(set(document) - allowed)
    if extra:
        return f"it printed {', '.join(map(repr, extra))}, which its answer does not hold"
    found = document.get("findings")
    if not isinstance(found, list):
        return "it printed no list of findings"
    findings: list[Mapping[str, Any]] = []
    copies: list[Copy] = []
    for finding in found:
        problem = _finding_problem(finding)
        if problem is not None:
            return f"it printed a finding {problem}"
        if COPY not in finding:
            if ask == COPIES:
                return "asked for its copy findings alone, it printed another finding"
            findings.append(finding)
            continue
        copy = _copy(finding)
        if isinstance(copy, str):
            return f"it printed a copy finding {copy}"
        if project and copy.excepted:
            return "it excepted a copy, which a project's bundle gives no field for"
        copies.append(copy)
    rest = _rest(document)
    if isinstance(rest, str):
        return rest
    answer = Answer(findings, *rest, copies=copies)
    if exceptions_reported:
        unlisted = _unlisted(answer)
        if unlisted is not None:
            return (
                f"it excepted the copy at {unlisted.file}:{unlisted.finding.get('line')} and "
                f"listed no exception for it"
            )
    return answer


def _rest(document: Mapping[str, Any]) -> tuple[Any, ...] | str:
    """The answer's keys beside its findings, in `Answer`'s order, or what is wrong."""
    missing = document.get("missing", [])
    if not _list_of(missing, ("tool", "install")):
        return "its `missing` is not a list of {tool, install}"
    settings = document.get("settings", [])
    if not _list_of(settings, ("tool",)) or not all(_settings_entry(s) for s in settings):
        return "its `settings` is not a list of {tool, files, configuration, rules}"
    bundle_settings = document.get("bundle_settings", [])
    if not _list_of(bundle_settings, ("tool",)) or not all(
        _texts(s.get("rules")) for s in bundle_settings
    ):
        return "its `bundle_settings` is not a list of {tool, rules}"
    environment = document.get("environment")
    if environment is not None and not isinstance(environment, str):
        return "its `environment` is neither a path nor null"
    measures = document.get("measures", [])
    if not _list_of(measures, ("tool", "measure", "file")) or not all(
        _measured(m) for m in measures
    ):
        return (
            "its `measures` is not a list of {tool, measure, file, item, value, limit, start, end}"
        )
    numbers = document.get("numbers", [])
    if not _list_of(numbers, ("tool", "measure")) or not all(
        _number(n.get("value")) and _number(n.get("bundle")) for n in numbers
    ):
        return "its `numbers` is not a list of {tool, measure, value, bundle}"
    exceptions = document.get("exceptions", [])
    if not _list_of(exceptions, ("tool", "file", "kind", "form")) or not all(
        _texts(e.get("names")) for e in exceptions
    ):
        return "its `exceptions` is not a list of {tool, file, line, kind, form, names, reason}"
    return (
        list(missing),
        list(settings),
        list(bundle_settings),
        environment,
        list(measures),
        list(numbers),
        list(exceptions),
    )


def _unlisted(answer: Answer) -> Copy | None:
    """The first excepted copy for which `exceptions` lists no form of kind `exception`, of
    its tool, on its file."""
    listed = {
        (str(e["tool"]), str(e["file"])) for e in answer.exceptions if e.get("kind") == "exception"
    }
    return next((c for c in answer.copies if c.excepted and (c.tool, c.file) not in listed), None)


def read_formatted(envelope: Mapping[str, Any], asked: Sequence[str]) -> dict[str, list[str]] | str:
    """The files the command printed, asked for as its formatter writes them, each split into
    lines as `_lib.change.read_lines` splits a file; or why there is none: anything other than
    exactly the files asked for is no answer."""
    document = _printed(envelope)
    if isinstance(document, str):
        return document
    extra = sorted(set(document) - {"formatted"})
    if extra:
        return f"it printed {', '.join(map(repr, extra))}, which its answer does not hold"
    entries = document.get("formatted")
    if not _list_of(entries, ("file", "text")):
        return "its `formatted` is not a list of {file, text}"
    formatted = {str(e["file"]): str(e["text"]).splitlines() for e in entries}
    if len(formatted) != len(entries) or set(formatted) != set(asked):
        return "it printed other files than those it was asked for"
    return formatted


def _finding_problem(finding: Any) -> str | None:
    if not isinstance(finding, Mapping):
        return "that is not an object"
    for key in _FINDING_KEYS:
        if not isinstance(finding.get(key), str) or not finding[key]:
            return f"without its {key}"
    unknown = sorted(set(finding) - set(_FINDING_KEYS) - set(_FINDING_OPTIONAL) - {COPY})
    if unknown:
        return f"with {', '.join(map(repr, unknown))}, which a finding does not hold"
    line = finding.get("line")
    if line is not None and (type(line) is not int or line < 1):
        return "whose line is not a number from 1"
    return None


def _copy(finding: Mapping[str, Any]) -> Copy | str:
    """The copy finding `finding` is, or what is wrong with its `copy` object."""
    value = finding[COPY]
    if not isinstance(value, Mapping):
        return "whose `copy` is not an object"
    unknown = sorted(set(value) - set(_COPY_KEYS))
    if unknown:
        return f"whose `copy` holds {', '.join(map(repr, unknown))}"
    lines = value.get("lines")
    if not isinstance(lines, list) or not lines or not all(_line(n) for n in lines):
        return "whose `lines` is not a list of numbers from 1"
    alike = value.get("alike")
    if not isinstance(alike, list) or not all(_place(p) for p in alike):
        return "whose `alike` is not a list of {file, start, end}"
    excepted = value.get("excepted", False)
    if type(excepted) is not bool:
        return "whose `excepted` is not true or false"
    return Copy(
        {key: item for key, item in finding.items() if key != COPY},
        tuple(lines),
        tuple(Place(str(p["file"]), p["start"], p["end"]) for p in alike),
        excepted,
    )


def _line(value: Any) -> bool:
    return type(value) is int and value >= 1


def _place(value: Any) -> bool:
    return (
        isinstance(value, Mapping)
        and isinstance(value.get("file"), str)
        and bool(value["file"])
        and _line(value.get("start"))
        and _line(value.get("end"))
        and value["start"] <= value["end"]
    )


def _number(value: Any) -> bool:
    return type(value) in (int, float)


def _measured(entry: Mapping[str, Any]) -> bool:
    item = entry.get("item")
    return (
        (item is None or isinstance(item, str))
        and _number(entry.get("value"))
        and _number(entry.get("limit"))
        and type(entry.get("start")) is int
        and type(entry.get("end")) is int
    )


def _list_of(value: Any, keys: Sequence[str]) -> bool:
    return isinstance(value, list) and all(
        isinstance(item, Mapping) and all(isinstance(item.get(k), str) for k in keys)
        for item in value
    )


def _texts(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _settings_entry(entry: Mapping[str, Any]) -> bool:
    configuration = entry.get("configuration")
    return (
        _texts(entry.get("files"))
        and bool(entry.get("files"))
        and (configuration is None or isinstance(configuration, str))
        and _texts(entry.get("rules"))
    )
