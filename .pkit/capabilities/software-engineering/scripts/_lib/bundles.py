"""The floor's slot, `pkit::code-checks:bundles`, and its bundles run through the backbone's
means ([software-engineering:DEC-005-floor-of-checks] points 4 to 6; COR-052 point 8).

- **The point** is read through `pkit connections resolve <point> --json` (`read_point`),
  by its keys (ADR-097 point 3). It is `additive` with the inert policy `fail`, and has no
  default: with no bundle installed it is `unfilled`, and the floor holds nothing.
- **A bundle runs** only through `pkit connections run <point> <id>`, with the input
  document on standard input (`run_bundle`). The means answers one envelope; only an
  envelope that `answered` carries what the command printed.
- **Its answer** is read against the companion schema's `answer` form (`read_answer`).
  Anything else is no answer, which fails the check (DEC-005 point 6). A project's bundle
  answers with its findings alone (DEC-005 point 4).
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Callable

from _lib import backbone

POINT = "pkit::code-checks:bundles"

#: The versions of the backbone's documents this reading understands.
RESOLVE_DOCUMENT_VERSION = 1
ENVELOPE_VERSION = 1

#: The prefix of every project's bundle, and no capability's (DEC-005 point 4).
PROJECT_PREFIX = "project."

#: How a resolution ends where no filler is declared and the point has no default.
UNFILLED = "unfilled"

#: The keys a finding may carry, beyond the four it must (the companion schema).
_FINDING_KEYS = ("tool", "rule", "file", "message")
_FINDING_OPTIONAL = ("line", "measure", "limit", "value", "item")

Runner = Callable[..., "subprocess.CompletedProcess[Any]"]


class PointUnreadable(Exception):
    """The point cannot be read, or does not resolve: the check cannot tell its bundles."""


@dataclass(frozen=True)
class Bundle:
    """One entry of the point: its id, where it came from, and its value."""

    id: str
    origin: str
    value: Mapping[str, Any]

    @property
    def is_project(self) -> bool:
        return self.id.startswith(PROJECT_PREFIX)

    @property
    def covers(self) -> list[str]:
        return [str(p) for p in self.value.get("covers", [])]

    @property
    def environment(self) -> list[str]:
        return [str(p) for p in self.value.get("environment", [])]

    @property
    def tools(self) -> list[Mapping[str, Any]]:
        return [t for t in self.value.get("tools", []) if isinstance(t, Mapping)]

    def tool(self, name: str) -> Mapping[str, Any] | None:
        return next((t for t in self.tools if t.get("name") == name), None)

    @property
    def whole_file_rules(self) -> set[tuple[str, str]]:
        """The (tool, rule) of each of its tools' formatter findings, judged whole."""
        return {
            (str(t.get("name")), str(t["format-rule"]))
            for t in self.tools
            if isinstance(t.get("format-rule"), str)
        }


@dataclass(frozen=True)
class Point:
    """The point as it resolved: its bundles, the project's removals, and the project's
    entries resolution set aside."""

    bundles: list[Bundle] = field(default_factory=list)
    removals: list[Mapping[str, Any]] = field(default_factory=list)
    set_aside: list[Mapping[str, Any]] = field(default_factory=list)


def read_point(run: Runner = backbone.run) -> Point:
    """The point, through `pkit connections resolve --json`. A point that does not resolve,
    for any reason but that nothing fills it, raises `PointUnreadable` with why."""
    argv = ["pkit", "connections", "resolve", POINT, "--json"]
    try:
        proc = run(argv, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise PointUnreadable("`pkit` is not on PATH") from exc
    try:
        document = json.loads(proc.stdout or "")
    except ValueError:
        document = None
    command = f"`{' '.join(argv)}`"
    if not isinstance(document, Mapping) or "resolved" not in document:
        detail = (proc.stderr or "").strip().splitlines()
        raise PointUnreadable(
            f"{command} exited {proc.returncode} without its document"
            + (f": {detail[-1]}" if detail else "")
        )
    version = document.get("schema_version")
    if type(version) is not int or version != RESOLVE_DOCUMENT_VERSION:
        raise PointUnreadable(
            f"{command} answered schema_version {version!r}; this check reads "
            f"{RESOLVE_DOCUMENT_VERSION}"
        )
    if document.get("resolved") is not True:
        if document.get("defined") is True and document.get("outcome") == UNFILLED:
            return Point()
        raise PointUnreadable(
            f"{POINT} does not resolve: {document.get('why') or 'no reason given'}"
        )
    bundles: list[Bundle] = []
    for entry in _objects(document, "entries", command):
        entry_id, value = entry.get("id"), entry.get("value")
        if not isinstance(entry_id, str) or not isinstance(value, Mapping):
            raise PointUnreadable(f"{command} answered an entry without its id or its value")
        bundles.append(Bundle(entry_id, str(entry.get("origin", "")), value))
    return Point(
        bundles=bundles,
        removals=_objects(document, "removals", command),
        set_aside=_objects(document, "set_aside", command, required=False),
    )


def _objects(
    document: Mapping[str, Any], key: str, command: str, *, required: bool = True
) -> list[Mapping[str, Any]]:
    value = document.get(key)
    if value is None and not required:
        return []
    if not isinstance(value, list) or not all(isinstance(v, Mapping) for v in value):
        raise PointUnreadable(f"{command} answered `{key}` that is not a list of objects")
    return list(value)


def run_bundle(
    bundle_id: str,
    data: Mapping[str, Any],
    *,
    bound: float | None = None,
    run: Runner = backbone.run,
) -> Mapping[str, Any]:
    """The envelope the means answers for one call of the bundle's command, with `data`
    on its standard input. No envelope it can read is returned as one that gave no
    answer, with why, so the caller reads every call alike."""
    argv = ["pkit", "connections", "run", POINT, bundle_id]
    if bound is not None:
        argv.extend(["--bound", f"{bound:g}"])
    try:
        proc = run(argv, input=json.dumps(data), capture_output=True, text=True, check=False)
    except FileNotFoundError:
        return {"ending": "not-started", "why": "`pkit` is not on PATH"}
    try:
        envelope = json.loads(proc.stdout or "")
    except ValueError:
        envelope = None
    if not isinstance(envelope, Mapping):
        detail = (proc.stderr or "").strip().splitlines()
        return {
            "ending": "no-envelope",
            "why": f"`{' '.join(argv)}` exited {proc.returncode} without its envelope"
            + (f": {detail[-1]}" if detail else ""),
        }
    if envelope.get("schema_version") != ENVELOPE_VERSION:
        return {
            "ending": "no-envelope",
            "why": f"the means answered envelope version {envelope.get('schema_version')!r}; "
            f"this check reads {ENVELOPE_VERSION}",
        }
    return envelope


@dataclass(frozen=True)
class Answer:
    """What a bundle's command printed, read against the companion schema's `answer`."""

    findings: list[Mapping[str, Any]]
    missing: list[Mapping[str, Any]] = field(default_factory=list)
    settings: list[Mapping[str, Any]] = field(default_factory=list)
    bundle_settings: list[Mapping[str, Any]] = field(default_factory=list)
    environment: str | None = None
    measures: list[Mapping[str, Any]] = field(default_factory=list)
    numbers: list[Mapping[str, Any]] = field(default_factory=list)
    exceptions: list[Mapping[str, Any]] = field(default_factory=list)


def read_answer(envelope: Mapping[str, Any], *, project: bool) -> Answer | str:
    """The answer the envelope carries, or why there is none: the run ended any other way
    than `answered`, or it printed something the schema does not admit."""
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
    allowed = (
        {"findings"}
        if project
        else {
            "findings",
            "missing",
            "settings",
            "bundle_settings",
            "environment",
            "measures",
            "numbers",
            "exceptions",
        }
    )
    extra = sorted(set(document) - allowed)
    if extra:
        return f"it printed {', '.join(map(repr, extra))}, which its answer does not hold"
    findings = document.get("findings")
    if not isinstance(findings, list):
        return "it printed no list of findings"
    for finding in findings:
        problem = _finding_problem(finding)
        if problem is not None:
            return f"it printed a finding {problem}"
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
    return Answer(
        list(findings),
        list(missing),
        list(settings),
        list(bundle_settings),
        environment,
        list(measures),
        list(numbers),
        list(exceptions),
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


def _finding_problem(finding: Any) -> str | None:
    if not isinstance(finding, Mapping):
        return "that is not an object"
    for key in _FINDING_KEYS:
        if not isinstance(finding.get(key), str) or not finding[key]:
            return f"without its {key}"
    unknown = sorted(set(finding) - set(_FINDING_KEYS) - set(_FINDING_OPTIONAL))
    if unknown:
        return f"with {', '.join(map(repr, unknown))}, which a finding does not hold"
    line = finding.get("line")
    if line is not None and (type(line) is not int or line < 1):
        return "whose line is not a number from 1"
    return None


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
