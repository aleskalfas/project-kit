"""What `pkit status` found wrong, one sentence each, with the commands that mend it.

Each is read off the reading the text prints, so the two never disagree. What could not
be read is no finding: the reading holds it apart, with its reason.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING

from project_kit import workspace
from project_kit.status_backbone import Backbone, Standing
from project_kit.status_part import PartName
from project_kit.status_reading import AgentDefinitions, AgentGrants, ProjectParts

if TYPE_CHECKING:
    from project_kit.connections import RoleBinding, Wiring
    from project_kit.data_points import DataResolution
    from project_kit.status_deployed import Deployed
    from project_kit.upgrade import ComponentMove
    from project_kit.workspace import WorkspaceState

SYNC = "pkit sync"
UPGRADE = "pkit upgrade"


@dataclass(frozen=True)
class StatusFinding:
    """One thing found wrong. Each of `commands` mends it by itself, so several are a
    choice; none where no one command does, and the sentence then says what would."""

    part: PartName
    sentence: str
    commands: tuple[str, ...] = ()


def status_findings(parts: ProjectParts) -> list[StatusFinding]:
    """Every finding, in the order the text shows the parts."""
    return [
        *_backbone(parts.backbone.value),
        *(_move(move) for move in parts.moves.value or ()),
        *_workspace(parts.workspace.value),
        *_settings(parts),
        *_skills(parts),
        *_agents(parts.agents.value),
        *_rules_index(parts),
        *_rule_sets(parts),
        *_connections(parts.connections.value),
        *_data_points(parts),
        *_overlay_paths(parts.agent_definitions.value),
        *_grants(parts.agent_grants.value),
    ]


def _backbone(backbone: Backbone | None) -> Iterator[StatusFinding]:
    if backbone is None:
        return
    recorded, pin = backbone.recorded, backbone.pin
    sentence = {
        Standing.NO_MANIFEST: "The project has no manifest, so no version is recorded.",
        Standing.NO_VERSION: "The project's manifest records no version.",
        Standing.OTHER_RELEASE: (
            f"The project records version {recorded}, and the pkit that runs ships "
            f"{backbone.shipped}."
        ),
        Standing.PIN_NAMES_NONE: f"The project's pin, {pin}, names no version.",
        Standing.PIN_DIFFERS: (
            f"The project records version {recorded}, which differs from its pin, {pin}."
        ),
    }.get(backbone.standing)
    if sentence is not None:
        yield StatusFinding(PartName.VERSION, sentence, (UPGRADE,))
    if backbone.incomplete:
        yield StatusFinding(PartName.UPGRADE, "An upgrade was left unfinished.", (UPGRADE,))


def _move(move: ComponentMove) -> StatusFinding:
    name = f"The {move.kind} {move.name}"
    if move.ahead:
        return StatusFinding(
            PartName.UPGRADE,
            f"{name} is recorded at {move.recorded}, newer than the {move.bundled} this pkit "
            "ships, and an upgrade never moves it down.",
        )
    recorded = f"is recorded at {move.recorded}" if move.recorded else "has no recorded version"
    return StatusFinding(
        PartName.UPGRADE, f"{name} {recorded}, and this pkit ships {move.bundled}.", (UPGRADE,)
    )


def _workspace(state: WorkspaceState | None) -> Iterator[StatusFinding]:
    if state is None:
        return
    folder = f"The agent workspace, {workspace.WORKSPACE_DIR}/,"
    if state.symlinked:
        yield StatusFinding(
            PartName.WORKSPACE, f"{folder} is a symlink: remove the link, then run `{SYNC}`."
        )
        return
    if not state.present:
        yield StatusFinding(PartName.WORKSPACE, f"{folder} is missing.", (SYNC,))
    if state.in_git and not state.excluded:
        yield StatusFinding(PartName.WORKSPACE, f"{folder} is not excluded from git.", (SYNC,))


def _settings(parts: ProjectParts) -> Iterator[StatusFinding]:
    settings = parts.settings.value
    if settings is not None and not settings.present:
        yield StatusFinding(PartName.SETTINGS, "The merged settings are not present.", (SYNC,))


def _skills(parts: ProjectParts) -> Iterator[StatusFinding]:
    skills = parts.skills.value
    if skills is not None and skills.lacking:
        yield StatusFinding(PartName.SKILLS, "No skill is deployed.", (SYNC,))
    for hidden in parts.hidden_skills.value or ():
        yield StatusFinding(
            PartName.SKILLS,
            f"The deployed skill {hidden.name} is hidden by the personal skill at {hidden}, "
            "which Claude Code runs instead.",
        )


def _agents(agents: Deployed | None) -> Iterator[StatusFinding]:
    if agents is None:
        return
    if agents.lacking:
        yield StatusFinding(PartName.AGENTS, "No agent is deployed.", (SYNC,))
    if agents.stale:
        are = _count(len(agents.stale), "deployed agent is", "deployed agents are")
        yield StatusFinding(
            PartName.AGENTS, f"{are} no longer shipped: {', '.join(agents.stale)}.", (SYNC,)
        )
    if agents.out_of_date:
        are = _count(len(agents.out_of_date), "agent is", "agents are")
        yield StatusFinding(
            PartName.AGENTS,
            f"{are} out of date with the overlay: {', '.join(agents.out_of_date)}.",
            (SYNC,),
        )


def _count(number: int, one: str, several: str) -> str:
    return f"{number} {one if number == 1 else several}"


def _rules_index(parts: ProjectParts) -> Iterator[StatusFinding]:
    index = parts.rules_index.value
    if index is not None and not index.present:
        yield StatusFinding(
            PartName.RULES_INDEX, "The capabilities' rules index is not present.", (SYNC,)
        )


def _rule_sets(parts: ProjectParts) -> Iterator[StatusFinding]:
    found = parts.rule_sets.value
    for check in found.checks if found is not None else ():
        if check.repinned is not None:
            yield StatusFinding(
                PartName.RULE_SETS,
                f"The rule set {check.rule_set.citation} pins {check.pin}, and "
                f"{check.inherited.citation} is at {check.inherited.version}: {check.fix}.",
            )


def _connections(wiring: Wiring | None) -> Iterator[StatusFinding]:
    if wiring is None:
        return
    for role in wiring.roles:
        yield from _role(role)
    for point in wiring.points:
        if point.mark_unmet:
            yield StatusFinding(
                PartName.CONNECTIONS,
                f"The point {point.point.address} must be filled, and only its default does: "
                f"{point.point.mandatory}.",
            )
    for binding in wiring.bindings:
        if wiring.mark_unmet(binding):
            counterpart = binding.counterpart
            yield StatusFinding(
                PartName.CONNECTIONS,
                f"The capability {counterpart.capability} needs {counterpart.target}, which it "
                f"does not reach: {binding.status.value}.",
            )


def _role(role: RoleBinding) -> Iterator[StatusFinding]:
    from project_kit.connections import provider_set_command

    if role.active is not None:
        return
    if role.conflict:
        sentence = (
            f"Several capabilities provide the role {role.role}, and none is selected: "
            f"{', '.join(role.providers)}."
        )
    elif role.selected is not None:
        sentence = (
            f"The project selects {role.selected} for the role {role.role}, which it does not "
            "provide."
        )
    else:
        return  # nothing provides the role, which is no fault of itself
    commands = tuple(provider_set_command(role.role, provider) for provider in role.providers)
    yield StatusFinding(PartName.CONNECTIONS, sentence, commands)


def _data_points(parts: ProjectParts) -> Iterator[StatusFinding]:
    """Each point that has no value though something was meant to give one, and each filler
    that was meant to answer and could not. A point nothing fills is no fault."""
    from project_kit.data_points import FillerState, Outcome

    read = parts.data_points.value
    resolution: DataResolution | None = read.resolution if read is not None else None
    for point in resolution.points if resolution is not None else ():
        inert = [filler for filler in point.fillers if filler.state is FillerState.INERT]
        for filler in inert:
            yield StatusFinding(
                PartName.DATA_POINTS,
                f"The data point {point.address} got no answer from {filler.label}: "
                f"{filler.reason}.",
            )
        if not inert and not point.resolved and point.outcome is not Outcome.UNFILLED:
            yield StatusFinding(
                PartName.DATA_POINTS, f"The data point {point.address} has no value: {point.why}."
            )


def _overlay_paths(definitions: AgentDefinitions | None) -> Iterator[StatusFinding]:
    from project_kit.agents_overlay import UNMATCHED_REMEDY

    for unmatched in definitions.unmatched if definitions is not None else ():
        yield StatusFinding(
            PartName.AGENT_DEFINITIONS,
            f"An overlay path an agent reads matches no file, {unmatched.phrase}: "
            f"{UNMATCHED_REMEDY}.",
        )


def _grants(grants: AgentGrants | None) -> Iterator[StatusFinding]:
    """What `pkit validate` finds of the agents a grant reaches, in its own words."""
    for finding in grants.findings if grants is not None else ():
        yield StatusFinding(
            PartName.AGENT_DEFINITIONS,
            f"In {finding.location}, {finding.message}",
            finding.commands,
        )
