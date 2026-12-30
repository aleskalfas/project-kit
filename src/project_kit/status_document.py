"""The document `pkit status --json` prints, built from the reading the text prints.

It keeps the contract for machine-readable output (ADR-097). The CLI reference, on
`status`, names each key with its meaning.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from project_kit.agent_grant_report import unmet
from project_kit.status_backbone import LatestRelease
from project_kit.status_findings import status_findings
from project_kit.status_reading import InstalledCapability, ProjectParts, StatusReading

DOCUMENT_VERSION = 1


def render_document(reading: StatusReading) -> str:
    return json.dumps(document(reading), indent=2, sort_keys=True)


def document(reading: StatusReading) -> dict[str, Any]:
    """The reading as the document holds it. A project without project-kit has the short
    form, and the latest release is there only where the reading looked it up."""
    found: dict[str, Any] = {
        "schema_version": DOCUMENT_VERSION,
        "project_root": str(reading.project_root),
        "installed": reading.parts is not None,
    }
    parts = reading.parts
    if parts is None:
        return found
    backbone = parts.backbone.value
    recorded = backbone.recorded if backbone is not None else ""
    found |= {
        "source_repository": reading.source_repository,
        "version": recorded or None,
        "pin": backbone.pin if backbone is not None else None,
        "upgrade_unfinished": backbone.incomplete if backbone is not None else None,
        "installed_capabilities": _installed(parts),
        "available_capabilities": _available(parts),
        "agent_grants": _agent_grants(parts),
        "agent_start_support": _agent_start_support(parts),
        "findings": [
            {
                "part": finding.part.value,
                "sentence": finding.sentence,
                "commands": list(finding.commands),
            }
            for finding in status_findings(parts)
        ],
        "could_not_tell": [
            {"part": part.value, "reason": reason} for part, reason in parts.untold()
        ],
    }
    if reading.latest is not None:
        found["latest_release"] = _latest(reading.latest, recorded)
    return found


def _installed(parts: ProjectParts) -> list[dict[str, Any]] | None:
    installed = parts.installed.value
    if installed is None:
        return None
    return [
        {
            "name": capability.name,
            "version": capability.version,
            "purpose": capability.purpose,
            "origin": capability.origin,
            "source": _source(capability),
        }
        for capability in installed
    ]


def _source(capability: InstalledCapability) -> Mapping[str, str] | None:
    """The other repository a capability was pulled from, and the ref it is pinned at."""
    pin = capability.pin
    return {"repository": pin.source, "ref": pin.ref} if pin is not None else None


def _available(parts: ProjectParts) -> list[dict[str, Any]] | None:
    """The capabilities one could still install: None where what this pkit ships, or what
    is installed already, could not be told."""
    available, installed = parts.available.value, parts.installed.value
    if available is None or installed is None:
        return None
    held = {capability.name for capability in installed}
    return [
        {"name": c.name, "version": c.version, "purpose": c.purpose}
        for c in available
        if c.name not in held
    ]


def _agent_grants(parts: ProjectParts) -> list[dict[str, Any]] | None:
    """What each agent category in a grant comes to, for each adapter that deploys agents."""
    grants = parts.agent_grants.value
    if grants is None:
        return None
    return [
        {
            "agent": reach.agent,
            "category": reach.category,
            "adapter": reach.adapter,
            "chosen": list(reach.value) if reach.value is not None else None,
            "reaches": reach.writes,
            "reason": unmet(reach) if reach.writes is None else None,
        }
        for reach in grants.reaches
    ]


def _agent_start_support(parts: ProjectParts) -> list[dict[str, str]] | None:
    """What each of those adapters declares of the requirements such a reach rests on."""
    grants = parts.agent_grants.value
    if grants is None:
        return None
    return [
        {"adapter": rest.adapter, "requirement": rest.requirement, "answer": rest.answer}
        for rest in grants.rests_on
    ]


def _latest(latest: LatestRelease, recorded: str) -> dict[str, Any]:
    if latest.version is None:
        return {"checked": False, "version": None, "newer": None, "reason": latest.unchecked}
    return {
        "checked": True,
        "version": str(latest.version),
        "newer": latest.newer_than(recorded),
        "reason": None,
    }
