"""The one reading of a project that `pkit status` prints, as text or as a document.

Every part is read here, before anything is printed, and each holds its answer or that
it could not be told, with the reason (`status_part`). What a part rests on is read
first: where the manifest or the configuration file does not read, each part that would
otherwise fall back to its defaults, or to nothing installed, says so instead.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterator
from dataclasses import dataclass, fields
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, TypeVar

import click

from project_kit import status_backbone, status_deployed, workspace
from project_kit.install import find_source_kit, find_target_root
from project_kit.status_backbone import Backbone, LatestRelease, Registry, ReleaseLook
from project_kit.status_deployed import Deployed, RulesIndex, Settings
from project_kit.status_part import Part, PartName, read_part, unread_mapping, why

if TYPE_CHECKING:
    from project_kit.agent_grant_report import Block, Finding, RestsOn
    from project_kit.agent_grants import Reach
    from project_kit.agents_overlay import AgentFindings, UnmatchedPath
    from project_kit.capability_plans import Suggestion
    from project_kit.connections import Wiring
    from project_kit.data_points import DataResolution
    from project_kit.docs_roots import RecordedLocation, Roots
    from project_kit.friction_discovery import FrictionSettings
    from project_kit.manifest import CapabilityPin
    from project_kit.rule_sets import PinCheck, RuleSetDiscovery
    from project_kit.upgrade import ComponentMove
    from project_kit.workspace import WorkspaceState

T = TypeVar("T")


@dataclass(frozen=True)
class InstalledCapability:
    """One capability the manifest registers. `version` and `purpose`, the description its
    package gives, are None where they could not be told."""

    name: str
    origin: str
    pin: CapabilityPin | None
    version: str | None
    purpose: str | None


@dataclass(frozen=True)
class AvailableCapability:
    """One capability the running pkit ships, its version and purpose None where its
    package does not read."""

    name: str
    version: str | None
    purpose: str | None


@dataclass(frozen=True)
class Documentation:
    """The two documentation roots, and the recorded locations inside the internal one
    and outside it (COR-049 points 6 and 7)."""

    roots: Roots
    inside: tuple[RecordedLocation, ...]
    outside: tuple[RecordedLocation, ...]


@dataclass(frozen=True)
class RuleSets:
    """The rule sets found, and each inheritance pin as `pkit validate` checks it."""

    discovery: RuleSetDiscovery
    checks: tuple[PinCheck, ...]


@dataclass(frozen=True)
class DataPoints:
    """Where the project's filler files live, and how each data point resolved."""

    prefix: PurePosixPath
    resolution: DataResolution


@dataclass(frozen=True)
class Decisions:
    """How many records each decision space holds; `adr` is None where the project
    configures no folder for them."""

    core: int
    project: int
    adr: int | None


@dataclass(frozen=True)
class Definitions:
    """How many definitions core and the project namespace hold of one kind."""

    core: int
    project: int


@dataclass(frozen=True)
class AgentDefinitions:
    """The agent definitions' counts, each optional category the overlay leaves undefined
    with the agents that deploy without it, and each overlay path that matches no file."""

    counts: Definitions
    undefined: dict[str, list[str]]
    unmatched: tuple[UnmatchedPath, ...]


@dataclass(frozen=True)
class AgentGrants:
    """The agents each grant reaches through the project's choice, what a reach rests on,
    what is wrong with one, and the text `pkit agents` shows of them all."""

    reaches: tuple[Reach, ...]
    rests_on: tuple[RestsOn, ...]
    findings: tuple[Finding, ...]
    blocks: tuple[Block, ...]


@dataclass(frozen=True)
class ProjectParts:
    """Every part read of a project that has project-kit installed."""

    backbone: Part[Backbone]
    moves: Part[tuple[ComponentMove, ...]]
    workspace: Part[WorkspaceState]
    settings: Part[Settings]
    skills: Part[Deployed]
    hidden_skills: Part[tuple[Path, ...]]
    agents: Part[Deployed]
    rules_index: Part[RulesIndex]
    available: Part[tuple[AvailableCapability, ...]]
    installed: Part[tuple[InstalledCapability, ...]]
    suggestions: Part[tuple[Suggestion, ...]]
    documentation: Part[Documentation]
    friction: Part[FrictionSettings]
    rule_sets: Part[RuleSets]
    connections: Part[Wiring]
    data_points: Part[DataPoints]
    decisions: Part[Decisions]
    skill_definitions: Part[Definitions]
    agent_definitions: Part[AgentDefinitions | None]
    agent_grants: Part[AgentGrants]

    def untold(self) -> Iterator[tuple[PartName, str]]:
        """Each thing that could not be told, with the part it belongs to, in the order
        the text gives them."""
        for held in fields(self):
            part: Part[object] = getattr(self, held.name)
            for reason in part.untold:
                yield PART_NAMES[held.name], reason


#: The name of each field of `ProjectParts`, as the document gives it.
PART_NAMES = {
    "backbone": PartName.VERSION,
    "moves": PartName.UPGRADE,
    "workspace": PartName.WORKSPACE,
    "settings": PartName.SETTINGS,
    "skills": PartName.SKILLS,
    "hidden_skills": PartName.SKILLS,
    "agents": PartName.AGENTS,
    "rules_index": PartName.RULES_INDEX,
    "available": PartName.AVAILABLE,
    "installed": PartName.INSTALLED,
    "suggestions": PartName.SUGGESTIONS,
    "documentation": PartName.DOCUMENTATION,
    "friction": PartName.FRICTION,
    "rule_sets": PartName.RULE_SETS,
    "connections": PartName.CONNECTIONS,
    "data_points": PartName.DATA_POINTS,
    "decisions": PartName.DECISIONS,
    "skill_definitions": PartName.SKILL_DEFINITIONS,
    "agent_definitions": PartName.AGENT_DEFINITIONS,
    "agent_grants": PartName.AGENT_DEFINITIONS,
}


@dataclass(frozen=True)
class StatusReading:
    """The project as read: where it is, the tree of the pkit that read it, its parts,
    which are None where the project has no `.pkit/`, and the latest release, which is None
    where the reading made no look."""

    project_root: Path
    source_kit: Path
    parts: ProjectParts | None
    latest: LatestRelease | None = None

    @property
    def source_repository(self) -> bool:
        """Whether the project is the methodology's own source, whose files no release
        is ahead of."""
        from project_kit.install import is_self_host

        return is_self_host(self.project_root, self.source_kit)


def read_status(look: ReleaseLook) -> StatusReading:
    """The reading of the project at the working directory, as one run, so every part
    that reads the wiring reads the same resolution of it (ADR-057 point 2)."""
    from project_kit import validators

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not inside a project tree.")
    source_kit = find_source_kit()
    if not (target_root / ".pkit").is_dir():
        return StatusReading(target_root, source_kit, parts=None)
    parts = validators.as_one_run(lambda: _read_parts(target_root, source_kit))
    latest = status_backbone.read_latest(parts.backbone, look)
    return StatusReading(target_root, source_kit, parts, latest)


@dataclass(frozen=True)
class _Ground:
    """What other parts rest on, and why each does not read, where it does not."""

    registry: Registry
    configuration: tuple[str, ...]
    packages: tuple[str, ...]  # one for each installed capability whose package does not

    @property
    def installed(self) -> tuple[str, ...]:
        """Why what is installed cannot be told."""
        return (self.registry.gap,) if self.registry.gap is not None else ()

    def settings_part(self, read: Callable[[], T]) -> Part[T]:
        """A part whose answer is the project's settings, with what the installed
        capabilities add: without the configuration file its defaults would read as set."""
        if self.configuration:
            return Part(None, self.configuration)
        return read_part(read, gaps=(*self.installed, *self.packages))

    def wiring_part(self, read: Callable[[], T]) -> Part[T]:
        """A part that is the installed capabilities' own, as the configuration selects
        among them: without either it would read as nothing wired."""
        blocked = (*self.installed, *self.configuration)
        if blocked:
            return Part(None, blocked)
        return read_part(read, gaps=self.packages)


def _read_parts(target_root: Path, source_kit: Path) -> ProjectParts:
    registry = status_backbone.read_registry(target_root)
    ground = _Ground(
        registry, _configuration_gap(target_root), _package_gaps(target_root, registry)
    )
    backbone = status_backbone.read_backbone(target_root, source_kit, registry)
    findings = _agent_findings(target_root)
    skills = status_deployed.read_skills(target_root)
    deployed_skills = skills.value.names if skills.value is not None else []
    return ProjectParts(
        backbone=backbone,
        moves=status_backbone.read_moves(target_root, source_kit, registry, backbone),
        workspace=_workspace(target_root),
        settings=status_deployed.read_settings(target_root),
        skills=skills,
        hidden_skills=status_deployed.read_hidden_skills(target_root, deployed_skills),
        agents=status_deployed.read_agents(target_root, registry, findings),
        rules_index=status_deployed.read_rules_index(target_root, registry),
        available=_available(source_kit),
        installed=_installed(target_root, registry),
        suggestions=ground.wiring_part(lambda: _suggestions(target_root, source_kit)),
        documentation=_documentation(target_root, ground),
        friction=_friction(target_root, ground),
        rule_sets=_rule_sets(target_root, ground),
        connections=ground.wiring_part(lambda: _wiring(target_root)),
        data_points=ground.wiring_part(lambda: _data_points(target_root)),
        decisions=_decisions(target_root),
        skill_definitions=read_part(lambda: _definitions(target_root / ".pkit" / "skills")),
        agent_definitions=_agent_definitions(target_root, findings),
        agent_grants=_agent_grants(target_root),
    )


# --- what the parts rest on -------------------------------------------------------------


def _configuration_gap(target_root: Path) -> tuple[str, ...]:
    from project_kit.project_config import project_config_path

    path = project_config_path(target_root)
    unread = unread_mapping(path, path.relative_to(target_root).as_posix())
    return (unread,) if unread is not None else ()


def _package_gaps(target_root: Path, registry: Registry) -> tuple[str, ...]:
    names = _installed_names(registry)
    gaps = (_package_gap(target_root / ".pkit", name) for name in names)
    return tuple(gap for gap in gaps if gap is not None)


def _installed_names(registry: Registry) -> list[str]:
    components = registry.manifest.components if registry.manifest is not None else []
    return sorted(c.name for c in components if c.kind == "capability")


def _package_gap(tree: Path, name: str) -> str | None:
    """Why the package of capability *name* in the `.pkit/` tree *tree* cannot be read."""
    from project_kit import capabilities as caps

    if caps.find_capability_in_source(tree, name) is not None:
        return None
    path = tree / "capabilities" / name / "package.yaml"
    shown = f"the package.yaml of {name}"
    if not path.exists():
        return f"{shown} is missing"
    return unread_mapping(path, shown) or f"{shown} does not read: it describes no such capability"


# --- the parts --------------------------------------------------------------------------


def _workspace(target_root: Path) -> Part[WorkspaceState]:
    part = read_part(lambda: workspace.inspect(target_root))
    state = part.value
    if state is None or state.symlinked or state.git_unread is None:
        return part
    return Part(state, (f"whether git ignores {workspace.WORKSPACE_DIR}/: {state.git_unread}",))


def _available(source_kit: Path) -> Part[tuple[AvailableCapability, ...]]:
    from project_kit import capabilities as caps

    gaps: list[str] = []

    def read() -> tuple[AvailableCapability, ...]:
        found: list[AvailableCapability] = []
        for name in caps.bundled_capability_names(source_kit):
            source = caps.find_capability_in_source(source_kit, name)
            if source is None:
                gaps.append(_package_gap(source_kit, name) or f"the package.yaml of {name}")
                found.append(AvailableCapability(name, None, None))
            else:
                package = source.package
                found.append(AvailableCapability(name, package.version, package.description))
        return tuple(found)

    part = read_part(read)
    return Part(part.value, (*part.untold, *gaps))


def _installed(target_root: Path, registry: Registry) -> Part[tuple[InstalledCapability, ...]]:
    from project_kit import capabilities as caps

    if registry.gap is not None:
        return Part(None, (registry.gap,))
    gaps: list[str] = []

    def read() -> tuple[InstalledCapability, ...]:
        origins = caps.installed_capability_origins(target_root)
        found: list[InstalledCapability] = []
        for name in _installed_names(registry):
            origin = origins.get(name, caps.KIT_SHIPPED)
            source = caps.find_capability_in_repo(target_root, name)
            record = _record_gap(target_root, name)
            package = _package_gap(target_root / ".pkit", name)
            gaps.extend(gap for gap in (record, package) if gap is not None)
            found.append(
                InstalledCapability(
                    name=name,
                    origin=origin,
                    pin=caps.read_capability_pin(target_root, name)
                    if origin == caps.EXTERNALLY_SOURCED and record is None
                    else None,
                    version=caps.read_capability_version(target_root, name)
                    if record is None
                    else None,
                    purpose=source.package.description if source is not None else None,
                )
            )
        return tuple(found)

    part = read_part(read)
    return Part(part.value, (*part.untold, *gaps))


def _record_gap(target_root: Path, name: str) -> str | None:
    """Why the manifest that records capability *name* cannot be read. A capability with
    none is recorded by its package."""
    from project_kit.manifest import recorded_capability_manifest

    manifest = recorded_capability_manifest(target_root, name)
    if manifest is None:
        return None
    return unread_mapping(manifest, manifest.relative_to(target_root).as_posix())


def _suggestions(target_root: Path, source_kit: Path) -> tuple[Suggestion, ...]:
    """Capabilities of the local catalogue that would answer an unmet need of the wiring
    (COR-053 point 8), read from package metadata on disk only."""
    from project_kit import capability_plans

    return capability_plans.suggest(target_root, source_kit)


def _documentation(target_root: Path, ground: _Ground) -> Part[Documentation]:
    from project_kit import docs_roots

    gaps: list[str] = []

    def read() -> Documentation:
        roots = docs_roots.resolve_roots(target_root)
        if ground.registry.unread is not None:  # the capabilities' locations rest on it
            return Documentation(roots, (), ())
        try:
            inside = docs_roots.inside_root(target_root, roots)
            outside = docs_roots.outside_root(target_root, roots)
        except Exception as exc:  # the roots still hold: only the locations are untold
            gaps.append(f"the recorded locations: {why(exc)}")
            inside, outside = [], []
        return Documentation(roots, tuple(inside), tuple(outside))

    part = ground.settings_part(read)
    return Part(part.value, (*part.untold, *gaps))


def _friction(target_root: Path, ground: _Ground) -> Part[FrictionSettings]:
    """The friction settings discovery reads (COR-050 point 14), with each declaration it
    could not read."""
    from project_kit.friction_discovery import read_friction_settings

    part = ground.settings_part(lambda: read_friction_settings(target_root))
    settings = part.value
    if settings is None:
        return part
    malformed = (*settings.malformed_places, *settings.malformed_surface, *settings.malformed_held)
    exclude = settings.exclude_unreadable
    return Part(
        settings,
        (
            *part.untold,
            *((f"what is excluded: {exclude}",) if exclude is not None else ()),
            *(f"{entry.file}:{entry.pointer}: {entry.reason}" for entry in malformed),
        ),
    )


def _rule_sets(target_root: Path, ground: _Ground) -> Part[RuleSets]:
    """The rule sets found, and their inheritance pins, by the computation `pkit validate`
    fails under `versions` (COR-051 point 7), so the two never disagree."""
    from project_kit import rule_sets

    def read() -> RuleSets:
        discovery = rule_sets.discover_rule_sets(target_root)
        return RuleSets(discovery, tuple(rule_sets.pin_checks(discovery)))

    part = ground.settings_part(read)
    if part.value is None:
        return part
    unreadable = part.value.discovery.unreadable
    return Part(
        part.value,
        (*part.untold, *(f"the rule-set file {u.path} {u.problem}" for u in unreadable)),
    )


def _wiring(target_root: Path) -> Wiring:
    """`pkit validate`'s own wiring, so the two never disagree."""
    from project_kit import connections

    return connections.shared_wiring(target_root)


def _data_points(target_root: Path) -> DataPoints:
    """`pkit validate`'s own resolution of the data points. Command fillers run here as
    they do there, under the query policy."""
    from project_kit import connections, data_points

    prefix = connections.fillers_prefix(target_root)
    return DataPoints(prefix, data_points.shared_resolution(target_root))


def _decisions(target_root: Path) -> Part[Decisions]:
    from project_kit.decisions import AdrFolderUntold, adr_records_dir_or_none

    gaps: list[str] = []

    def read() -> Decisions:
        records = target_root / ".pkit" / "decisions"
        core = _count_files(records / "core", "COR-*.md")
        project = _count_files(records / "project", "PRJ-*.md")
        try:
            folder = adr_records_dir_or_none(target_root)
        except AdrFolderUntold as exc:
            gaps.append(f"which folder holds the ADR records: {exc.why}")
            folder = None
        return Decisions(
            core, project, _count_files(folder, "ADR-*.md") if folder is not None else None
        )

    part = read_part(read)
    return Part(part.value, (*part.untold, *gaps))


def _definitions(area: Path) -> Definitions:
    return Definitions(_count_artifacts(area / "core"), _count_artifacts(area / "project"))


def _agent_findings(target_root: Path) -> Part[AgentFindings]:
    """`pkit agents`' own findings of the copies and the paths (COR-075 point 7), read
    once for the report."""
    from project_kit import agents_overlay

    part = read_part(lambda: agents_overlay.agent_findings(target_root))
    if part.value is not None and part.value.unread is not None:
        return Part(None, (part.value.unread,))
    return part


def _agent_definitions(
    target_root: Path, findings: Part[AgentFindings]
) -> Part[AgentDefinitions | None]:
    """The agent definitions, by `pkit agents`' own scan of what the overlay leaves
    undefined (ADR-052 point 5); None where the project's tree holds no agents area."""
    from project_kit import agents_overlay

    area = target_root / ".pkit" / "agents"
    if not area.is_dir():
        return Part(None)
    counts = read_part(lambda: _definitions(area))
    if counts.value is None:
        return Part(None, counts.untold)
    undefined = read_part(lambda: agents_overlay.undefined_optional_reads(target_root))
    unread = dict.fromkeys((*undefined.untold, *findings.untold))
    return Part(
        AgentDefinitions(
            counts=counts.value,
            undefined=undefined.value or {},
            unmatched=findings.value.unmatched if findings.value is not None else (),
        ),
        tuple(f"what the agents read of the overlay: {said}" for said in unread),
    )


def _agent_grants(target_root: Path) -> Part[AgentGrants]:
    """The agents each grant reaches through the project's choice, by `pkit agents`' own
    report (COR-079 point 8). An overlay that does not read is the agent definitions' to
    say, so nothing is said of it here."""
    from project_kit import agent_grant_report, agent_grants

    try:
        grants = agent_grants.read(target_root)
        return Part(
            AgentGrants(
                reaches=grants.reaches,
                rests_on=agent_grant_report.rests_on(target_root, grants),
                findings=tuple(agent_grant_report.findings(target_root)),
                blocks=tuple(agent_grant_report.blocks(target_root)),
            )
        )
    except agent_grants.OverlayUntold:
        return Part(None)
    except Exception as exc:  # whatever the report meets, status says so and goes on
        return Part(None, (f"which agents each grant reaches: {why(exc)}",))


# --- counting ---------------------------------------------------------------------------


def _count_files(parent: Path, pattern: str) -> int:
    """How many files under *parent* match *pattern*. A folder that cannot be read raises,
    where a glob would pass it over."""
    if not parent.is_dir():
        return 0

    def refuse(error: OSError) -> None:
        raise error

    return sum(
        1
        for folder, _, names in os.walk(parent, onerror=refuse)
        for name in names
        if Path(name).match(pattern) and (Path(folder) / name).is_file()
    )


def _count_artifacts(parent: Path) -> int:
    """Count file-bearing artifacts (skills, agents) under a namespace dir.

    Per COR-015 each artifact lives either as a flat `<name>.md` or as a
    folder `<name>/<name>.md`. Both shapes count as one artifact each.
    Ignores `.gitkeep` and similar non-artifact entries.
    """
    if not parent.is_dir():
        return 0
    return sum(
        1
        for entry in parent.iterdir()
        if (entry.is_file() and entry.suffix == ".md")
        or (entry.is_dir() and (entry / f"{entry.name}.md").is_file())
    )
