"""Which agents can fill an agent category: the point's side of COR-079 point 4's
check, as one document (ADR-124 point 1).

An agent category is the overlay category that holds the one candidate a project
chose for an agent point. This module answers, for a category, whether a
capability declares it, which point it holds the choice for, who the point's
candidates are, and why each other name is none. `candidates_document` is the
one builder: `pkit agents candidates --json` prints it, and the binary's own
parts call it in process, so every part that checks a category reads one
document of one shape.

The answer rests on content alone: the installed capabilities' package metadata
and the agents they ship, the wiring they declare, and the project's file for
the point. It never reads a recorded version, so the agents deploy may ask in
the middle of a version transition (ADR-065 point 14). It runs no command filler,
reads no default branch and takes no lock.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from project_kit import agent_points, data_points, validators
from project_kit import connections as cx

#: The version of the document, under the rule every reading document follows (the
#: CLI README, "Machine-readable output"; ADR-097 points 3 to 5).
DOCUMENT_SCHEMA_VERSION = 1


def declared_categories(target_root: Path, capability: str | None = None) -> tuple[str, ...]:
    """The agent categories the installed capabilities declare, or *capability* alone,
    each once, sorted."""
    points = cx.shared_wiring(target_root).declarations.points
    return tuple(
        sorted(
            {
                point.agent_category
                for point in points
                if point.agent_category is not None
                and agent_points.category_capability(point.agent_category) == point.provider
                and capability in (None, point.provider)
            }
        )
    )


def candidates_document(target_root: Path, category: str) -> dict[str, Any]:
    """The answer for *category* in the project at *target_root*, as the CLI README's
    "`agents candidates`" states each key."""
    return validators.as_one_run(lambda: _document(target_root, category))


def _document(target_root: Path, category: str) -> dict[str, Any]:
    wiring = cx.shared_wiring(target_root)
    capability = agent_points.category_capability(category)
    declared = [
        point
        for point in wiring.declarations.points
        if point.agent_category == category and point.provider == capability
    ]
    if not declared:
        return _follows_none(
            category, f"no installed capability declares agent category {category}"
        )
    if len(declared) > 1:
        named = " and ".join(point.address for point in declared)
        return _follows_none(
            category,
            f"capability {capability} names it on {named}, and a category holds the choice for "
            f"one point",
            capability=capability,
        )
    [point] = declared
    resolved, why = data_points.resolve_point(target_root, point.address)
    if resolved is not None and resolved.provider != capability:
        why = f"{resolved.provider!r} is the active provider of role {point.role!r}"
    if why or resolved is None or resolved.agents is None:
        return _follows_none(category, why, capability=capability, address=point.address)
    return {
        "schema_version": DOCUMENT_SCHEMA_VERSION,
        **agent_points.as_document(resolved.agents),
        "declared": True,
        "capability": capability,
        "point": point.address,
        "follows_point": True,
        "version": point.version,
        "outcome": resolved.outcome.value,
        "why": resolved.why,
    }


def _follows_none(
    category: str, why: str, *, capability: str | None = None, address: str | None = None
) -> dict[str, Any]:
    """The answer for a category that follows no point: none declares it, or the
    point it was declared for is another provider's or nobody's (COR-079 point 2).
    It has every key, and no candidate."""
    return {
        "schema_version": DOCUMENT_SCHEMA_VERSION,
        "category": category,
        "declared": capability is not None,
        "capability": capability,
        "point": address,
        "follows_point": False,
        "version": None,
        "outcome": None,
        "why": why,
        "project_file": None,
        "candidates": [],
        "refused": [],
        "suppressed": [],
        "names": [],
        "inert": [],
        "default": None,
        "only_candidate": None,
    }


def lines(document: Mapping[str, Any]) -> list[str]:
    """The document for a person: the point, each candidate with who gives it and
    what its filler declares, the one that stands by default, and each name that
    is no candidate, with why."""
    category = document["category"]
    if not document["follows_point"]:
        return [f"{category}: no candidate — {document['why']}."]
    out = [
        f"{category} holds the project's choice for {document['point']}, at version "
        f"{document['version']}"
    ]
    if document["why"]:
        out.append(f"  unresolved: {document['why']}")
    several = {
        name["name"]: name["givers"]
        for name in document["names"]
        if len(name["givers"]) > 1 and not name["by_project"]
    }
    for candidate in document["candidates"]:
        name = candidate["name"]
        default = " (the default)" if name == document["default"] else ""
        out.append(f"  candidate  {name}{default}, given by {candidate['filler']}")
        out.append(f"             its definition: {candidate['place']}")
        out.append(f"             its promise: {_compact(candidate['promise'])}")
        if name in several:
            out.append(
                f"             given by {' and '.join(several[name])}: it can be chosen only once "
                f"the project's file gives it"
            )
    if not document["candidates"]:
        out.append("  no candidate")
    for refused in document["refused"]:
        name = refused["name"] if refused["name"] is not None else "(no name)"
        out.append(f"  not one    {name}, given by {refused['filler']}: {refused['why']}")
    for inert in document["inert"]:
        unread = "" if inert["names_read"] else "; the names it gives cannot be read"
        out.append(f"  inert      {inert['filler']}: {inert['why']}{unread}")
    return out


def _compact(value: Any) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
