"""The floor's slot, `pkit::code-checks:bundles`, and its bundles run through the backbone's
means ([software-engineering:DEC-005-floor-of-checks] points 4 to 6; COR-052 point 8).

- **The point** is read through `pkit connections resolve <point> --json` (`read_point`,
  `_lib.connections`), by its keys (ADR-097 point 3). It is `additive` with the inert
  policy `fail`, and has no default: with no bundle installed it is `unfilled`, and the
  floor holds nothing.
- **A bundle runs** only through `pkit connections run <point> <id>`, with the input
  document on standard input (`run_bundle`). The means answers one envelope; only an
  envelope that `answered` carries what the command printed.
- **A call** (`call`, `call_formatted`) is a run through the means, its input composed
  and its answer read as the companion schema's contract has it (`_lib.contract`).
  Anything else is no answer, which fails the check (DEC-005 point 6).
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from _lib import backbone, connections, contract, entry_runs
from _lib.connections import Runner

POINT = "pkit::code-checks:bundles"

#: The prefix of every project's bundle, and no capability's (DEC-005 point 4).
PROJECT_PREFIX = "project."

#: The variable that names the environment a run has active.
ACTIVE_ENVIRONMENT = "VIRTUAL_ENV"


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
    def packages_folder(self) -> str | None:
        """The name of the folder its language's packages are installed in, where a copy
        needs links to them."""
        name = self.value.get("packages-folder")
        return name if isinstance(name, str) else None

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
    held = connections.entries(POINT, run)
    return Point(
        bundles=[Bundle(entry.id, entry.origin, entry.value) for entry in held.entries],
        removals=held.removals,
        set_aside=held.set_aside,
    )


def active_environment() -> str | None:
    """The environment the run has active, which each bundle's call is given."""
    return os.environ.get(ACTIVE_ENVIRONMENT) or None


def run_bundle(
    bundle_id: str,
    data: Mapping[str, Any],
    *,
    bound: float | None = None,
    run: Runner = backbone.run,
) -> Mapping[str, Any]:
    """The envelope the means answers for one call of the bundle's command, with `data`
    on its standard input (`_lib.entry_runs`)."""
    return entry_runs.run_entry(POINT, bundle_id, data, bound=bound, run=run)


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
