"""Which agent a writer would give an agent category that the project has given none, or
why it would give none (COR-079 point 8; ADR-124 point 7).

The install, the upgrade command and the fill command write an agent category only where it
is undefined, and then the definer's default, or else the point's one candidate where no
filler is out of step. The name must pass every part of the deploy's check that concerns
the candidate, and the deploy must refuse its definition for nothing. `plan` answers that
for each of them, and for the reports, which name the command that would fill the
category. It asks nobody and writes nothing: `agent_appointments` does.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from project_kit import (
    agent_candidates,
    agent_categories,
    agent_overlay_values,
    agent_points,
    agent_tool_access,
)

_CHECK_FUNCTIONS = ("candidate_fault", "candidate_refusal")


@dataclass(frozen=True)
class Plan:
    """The agent a writer would give `category`, or None and `why`. `document` is the
    answer of `pkit agents candidates` it was planned from."""

    category: str
    agent: str | None
    why: str
    document: Mapping[str, Any]


def plan(target_root: Path, category: str) -> Plan:
    """What a writer would give *category* in the project at *target_root*, taking it as
    undefined."""
    document = agent_candidates.candidates_document(target_root, category)
    agent, why = _first_choice(document)
    if agent is not None:
        fault = _fault(target_root, agent, document)
        if fault is not None:
            agent, why = None, fault
    return Plan(category, agent, why, document)


@dataclass(frozen=True)
class Foreseen:
    """What installing or upgrading a capability would do with one agent category it
    declares: `agent` is its point's default, None where it has none, and `held` what the
    overlay names for the category already, None where nothing."""

    point: str
    category: str
    agent: str | None
    held: tuple[str, ...] | None

    def in_words(self, operation: str) -> str:
        """What *operation*, such as "the install", would do with it."""
        if self.held is not None:
            kept = ", ".join(self.held) or "no agent"
            return f"the overlay names {kept} already, and {operation} leaves it"
        if self.agent is not None:
            return f"{operation} names {self.agent}, on your yes, where the deploy would take it"
        return f"it has no default; {operation} names its one candidate, on your yes, if it has one"


def foreseen(target_root: Path, package: Mapping[str, Any]) -> tuple[Foreseen, ...]:
    """What installing or upgrading the capability whose package file reads *package* would
    do with each agent category it declares, from that file and the overlay alone. An
    overlay that does not read is taken as naming nothing: the operation itself says that
    it does not."""
    points = agent_points.declared_points(package)
    if not points:
        return ()
    try:
        overlay = agent_overlay_values.read(target_root)
    except (agent_overlay_values.OverlayUnread, agent_overlay_values.Unreachable):
        overlay = None
    found: list[Foreseen] = []
    for address, _pointer, point in points:
        category = agent_points.declared_category(point) or ""
        held = overlay.top_level(category).values if overlay is not None else None
        found.append(Foreseen(address, category, agent_points.default_agent(point), held))
    return tuple(found)


def can_be_appointed(document: Mapping[str, Any]) -> tuple[str, ...]:
    """The candidates of *document* a person may appoint as the point stands: each one
    but those several fillers give and the project's file does not settle."""
    unsettled = {
        str(name["name"])
        for name in document["names"]
        if len(name["givers"]) > 1 and not name["by_project"]
    }
    candidates = cast("list[Mapping[str, Any]]", document["candidates"])
    return tuple(str(c["name"]) for c in candidates if c["name"] not in unsettled)


def _first_choice(document: Mapping[str, Any]) -> tuple[str | None, str]:
    """The definer's default, else the point's one candidate, else None and why."""
    if not document["follows_point"]:
        return None, str(document["why"])
    if not document["project_file"]["readable"]:
        return None, f"the project's file for the point cannot be read: {document['why']}"
    if document["why"]:
        return None, f"the point does not resolve: {document['why']}"
    if document["default"] is not None:
        return str(document["default"]), ""
    if document["inert"]:
        fillers = ", ".join(str(inert["filler"]) for inert in document["inert"])
        return None, f"what {fillers} would offer is unknown, since it is out of step"
    if document["only_candidate"] is not None:
        return str(document["only_candidate"]), ""
    names = can_be_appointed(document)
    if names:
        return None, f"the point has several candidates and no default: {', '.join(names)}"
    return None, "the point has no candidate"


def _fault(target_root: Path, agent: str, document: Mapping[str, Any]) -> str | None:
    """Why *agent* may not be written, by the tree's check of the candidate and of each
    deploy's refusal of its definition, or None."""
    try:
        check: Any = agent_categories.load(target_root, _CHECK_FUNCTIONS)
    except agent_tool_access.Unreachable as exc:
        return str(exc)
    try:
        fault = check.candidate_fault(target_root, agent, document)
        if fault is not None:
            return str(fault.why)
        for adapter in agent_tool_access.agent_adapters(target_root):
            folder = target_root / ".pkit" / "adapters" / adapter
            refusal = check.candidate_refusal(target_root, folder, agent)
            if refusal is not None:
                return f"the {adapter} adapter's deploy refuses {agent}: {refusal.sentence}"
    except check.CannotTell as exc:
        return f"whether {agent} may be written cannot be told: {exc}"
    return None
