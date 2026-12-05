"""The floor's slot, `pkit::code-checks:bundles`, and its bundles run through the backbone's
means ([software-engineering:DEC-005-floor-of-checks] points 4 to 6; COR-052 point 8).

- **The point** is read through `pkit connections resolve <point> --json` (`read_point`),
  by its keys (ADR-097 point 3). It is `additive` with the inert policy `fail`, and has no
  default: with no bundle installed it is `unfilled`, and the floor holds nothing.
- **A bundle runs** only through `pkit connections run <point> <id>`, with the input
  document on standard input (`run_bundle`). The means answers one envelope; only an
  envelope that `answered` carries what the command printed.
- **A call** (`call`, `call_formatted`) is a run through the means, its input composed
  and its answer read as the companion schema's contract has it (`_lib.contract`).
  Anything else is no answer, which fails the check (DEC-005 point 6).
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Callable

from _lib import backbone, contract

POINT = "pkit::code-checks:bundles"

#: The versions of the backbone's documents this reading understands.
RESOLVE_DOCUMENT_VERSION = 1
ENVELOPE_VERSION = 1

#: The prefix of every project's bundle, and no capability's (DEC-005 point 4).
PROJECT_PREFIX = "project."

#: How a resolution ends where no filler is declared and the point has no default.
UNFILLED = "unfilled"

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


def call(
    bundle: Bundle,
    request: contract.Request,
    bound: float | None,
    *,
    exceptions_reported: bool = False,
) -> contract.Answer | str:
    """One call of the bundle's command through the means, and its answer read, or why there
    is none. `exceptions_reported` is the head's full run's alone (`contract.read_answer`)."""
    envelope = run_bundle(bundle.id, request.document(), bound=bound)
    return contract.read_answer(
        envelope,
        project=bundle.is_project,
        ask=request.ask,
        exceptions_reported=exceptions_reported,
    )


def call_formatted(
    bundle: Bundle, request: contract.Request, bound: float | None
) -> dict[str, list[str]] | str:
    """The files `request` names, as the bundle's formatter writes them, through one call
    of its command, or why there is none (`contract.read_formatted`)."""
    envelope = run_bundle(bundle.id, request.document(), bound=bound)
    return contract.read_formatted(envelope, request.files)
