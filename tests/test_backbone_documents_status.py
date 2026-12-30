"""The document `pkit status` prints holds its contract (ADR-097 point 7).

The command runs in the test's own process, in a project without project-kit, in one with
it, and in one whose manifest does not read. The parts and the origins a short state does
not reach are held to every value the code gives. `tests/test_backbone_documents.py`
gathers the contract here into its ratchet.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from pathlib import Path

import pytest
from packaging.version import Version

from project_kit import capabilities as caps
from project_kit import status_backbone
from project_kit.manifest import CapabilityPin
from project_kit.status_backbone import LatestRelease
from project_kit.status_document import document
from project_kit.status_part import Part, PartName
from project_kit.status_reading import InstalledCapability, StatusReading, read_status
from tests import agent_point_world as world
from tests.adopter_repo import GitRepo, MakeAdopterRepo
from tests.backbone_documents import JSON_OPTION, document_of, invoke
from tests.document_contracts import Contract, Form, check

_ORIGINS = frozenset({caps.KIT_SHIPPED, caps.INCUBATED_IN_REPO, caps.EXTERNALLY_SOURCED})
_PARTS = frozenset(
    {
        "version",
        "upgrade",
        "workspace",
        "settings",
        "skills",
        "agents",
        "rules-index",
        "available-capabilities",
        "installed-capabilities",
        "suggestions",
        "documentation",
        "friction",
        "rule-sets",
        "connections",
        "data-points",
        "decisions",
        "skill-definitions",
        "agent-definitions",
    }
)

STATUS = Contract(
    name="pkit status --json",
    version=1,
    forms={
        "not installed": Form(
            keys={"schema_version": "int", "project_root": "str", "installed": "bool"}
        ),
        "installed": Form(
            keys={
                "schema_version": "int",
                "project_root": "str",
                "installed": "bool",
                "source_repository": "bool",
                "version": "str|null",
                "pin": "str|null",
                "upgrade_unfinished": "bool|null",
                "installed_capabilities": "list|null",
                "installed_capabilities[]": "object",
                "installed_capabilities[].name": "str",
                "installed_capabilities[].version": "str|null",
                "installed_capabilities[].purpose": "str|null",
                "installed_capabilities[].origin": "str",
                "installed_capabilities[].source": "object|null",
                "installed_capabilities[].source.repository": "str",
                "installed_capabilities[].source.ref": "str",
                "available_capabilities": "list|null",
                "available_capabilities[]": "object",
                "available_capabilities[].name": "str",
                "available_capabilities[].version": "str|null",
                "available_capabilities[].purpose": "str|null",
                "agent_grants": "list|null",
                "agent_grants[]": "object",
                "agent_grants[].agent": "str",
                "agent_grants[].category": "str",
                "agent_grants[].adapter": "str",
                "agent_grants[].chosen": "list|null",
                "agent_grants[].chosen[]": "str",
                "agent_grants[].reaches": "str|null",
                "agent_grants[].reason": "str|null",
                "agent_start_support": "list|null",
                "agent_start_support[]": "object",
                "agent_start_support[].adapter": "str",
                "agent_start_support[].requirement": "str",
                "agent_start_support[].answer": "str",
                "findings": "list",
                "findings[]": "object",
                "findings[].part": "str",
                "findings[].sentence": "str",
                "findings[].commands": "list",
                "findings[].commands[]": "str",
                "could_not_tell": "list",
                "could_not_tell[]": "object",
                "could_not_tell[].part": "str",
                "could_not_tell[].reason": "str",
                "latest_release": "object",
                "latest_release.checked": "bool",
                "latest_release.version": "str|null",
                "latest_release.newer": "bool|null",
                "latest_release.reason": "str|null",
            }
        ),
    },
    sets={
        "installed_capabilities[].origin": _ORIGINS,
        "findings[].part": _PARTS,
        "could_not_tell[].part": _PARTS,
    },
)


def _with_an_installed_one_of_each_origin(reading: StatusReading) -> StatusReading:
    """The reading with a capability of each origin installed, one of them pulled from
    another repository, and a look that found a newer release."""
    pin = CapabilityPin(source="https://example.com/caps.git", ref="v1.0.0", commit="a" * 40)
    installed = tuple(
        InstalledCapability(
            name=origin,
            origin=origin,
            pin=pin if origin == caps.EXTERNALLY_SOURCED else None,
            version=None,
            purpose=None,
        )
        for origin in sorted(_ORIGINS)
    )
    assert reading.parts is not None
    parts = dataclasses.replace(reading.parts, installed=Part(installed, ("why",)))
    return dataclasses.replace(reading, parts=parts, latest=LatestRelease(Version("999.0.0")))


def test_the_status_document_holds_its_contract(
    make_adopter_repo: MakeAdopterRepo, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(status_backbone, "latest_release", lambda: None)
    bare = GitRepo.init(tmp_path / "bare")
    monkeypatch.chdir(bare.root)
    not_installed = document_of(invoke("status", JSON_OPTION))

    repo = make_adopter_repo(root=tmp_path / "project", capabilities=("software-analysis",))
    monkeypatch.chdir(repo.root)
    installed = document_of(invoke("status", JSON_OPTION, "--check-release"))
    built = document(
        _with_an_installed_one_of_each_origin(read_status(status_backbone.ReleaseLook.NEVER))
    )
    package = repo.root / ".pkit" / "capabilities" / "software-analysis" / "package.yaml"
    package.write_text("broken: [\n", encoding="utf-8")
    (repo.root / ".claude" / "settings.json").unlink(missing_ok=True)
    part_unread = document_of(invoke("status", JSON_OPTION))
    (repo.root / ".pkit" / "manifest.yaml").write_text("broken: [\n", encoding="utf-8")
    unread = document_of(invoke("status", JSON_OPTION))

    staged = make_adopter_repo(root=tmp_path / "staged")
    world.definer(staged)
    world.write_guide(staged, f"[Read, Agent(<{world.CATEGORY}>)]")
    world.measured(staged)
    world.support_answers(staged)
    monkeypatch.chdir(staged.root)
    world.choose(staged, "product-sketcher")
    reached = document_of(invoke("status", JSON_OPTION))
    world.choose(staged, "nobody")
    unreached = document_of(invoke("status", JSON_OPTION))

    parts = [part.value for part in PartName]
    check(
        STATUS,
        {
            "not installed": [not_installed],
            "installed": [installed, built, part_unread, unread, reached, unreached],
        },
        enumerations={
            "installed_capabilities[].origin": _ORIGINS,
            "findings[].part": parts,
            "could_not_tell[].part": parts,
        },
    )


CONTRACTS: Mapping[str, tuple[Contract, ...]] = {"status": (STATUS,)}
