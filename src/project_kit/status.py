"""`pkit status`: how project-kit is wired in a project, read once and printed as text
or, with `--json`, as one document.

The reading is `status_reading`'s, and the document `status_document`'s. This module
prints the text, which follows the #299 output convention and the ADR-011 styling layer.
Styling is never load-bearing: under `--color never` / pipes the structure reads plain.
A part that could not be read says "could not tell", with the reason, and never reads as
empty.

The "Source pkit" line names the resolved dispatcher. When this module is invoked through
the shim, the bash dispatcher passes its `$SCRIPT_PATH` as the `PKIT_SOURCE_BIN` env var.
When invoked directly (e.g., after `uv tool install`), we fall back to the Python module
path.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING

import click

from project_kit import cli_render, workspace
from project_kit.friction_check import printable
from project_kit.status_backbone import Backbone, LatestRelease, ReleaseLook, Standing
from project_kit.status_deployed import Deployed
from project_kit.status_document import render_document
from project_kit.status_part import Part
from project_kit.status_reading import ProjectParts, StatusReading, read_status

if TYPE_CHECKING:
    from project_kit.connections import Binding, PointBinding, RoleBinding, Wiring
    from project_kit.data_points import ResolvedPoint
    from project_kit.status_reading import InstalledCapability
    from project_kit.upgrade import ComponentMove

# The indent of an entry listed under a status line's label.
_LIST_INDENT = " " * 25

# What the backbone line names where an upgrade would move the project or its pin.
_UPGRADE_PREVIEW = "run `pkit upgrade --dry-run` to preview"

# What the adapter section names for settings, skills or agents `.claude/` lacks: `pkit sync`
# runs each installed adapter's scripts, the settings merge and the skill and agent deploys
# among them. Those scripts are no commands of the installed `pkit` (#2463).
_ADAPTER_REMEDY = "pkit sync"

_COULD_NOT_TELL = "could not tell"


def report_status(*, as_json: bool = False, check_release: bool = False) -> None:
    """Read the project once, and print it as text or, *as_json*, as the document.

    The latest release is looked up where *check_release* asks. The text also looks it up
    for a project that matches its pin, whose backbone line says how the pin stands.
    """
    if check_release:
        look = ReleaseLook.ASKED
    else:
        look = ReleaseLook.NEVER if as_json else ReleaseLook.AT_A_PIN
    reading = read_status(look)
    if as_json:
        click.echo(render_document(reading))
        return
    for line in _lines(reading, show_release=check_release):
        click.echo(line)


def _lines(reading: StatusReading, *, show_release: bool) -> list[str]:
    source_pkit = os.environ.get("PKIT_SOURCE_BIN") or str(Path(__file__).resolve())
    lines = [
        "",
        cli_render.style(
            "title", "project-kit status — how the methodology is wired in this project"
        ),
        "",
        f"  {'Project root:':<22} {reading.project_root}",
        f"  {'Source pkit:':<22} {source_pkit}",
        f"  {'Source kit:':<22} {reading.source_kit}",
    ]
    parts = reading.parts
    if parts is None:
        return [
            *lines,
            "",
            "  " + cli_render.style("strong", "project-kit is NOT installed in this project."),
            "  Run 'pkit init' from this project's root to install.",
            "",
        ]
    lines += [
        f"  {'Kit installed at:':<22} .pkit/",
        *_backbone_lines(parts.backbone, reading.latest),
        *_transition_lines(parts),
    ]
    if show_release:
        lines += _release_lines(parts.backbone, reading.latest)
    lines += _workspace_lines(parts)
    for heading, section in (
        ("Adapter: claude-code", _adapter_lines(parts)),
        ("Capabilities", _capability_lines(parts)),
        ("Documentation", _documentation_lines(parts)),
        ("Friction", _friction_lines(parts)),
        ("Rule sets", _rule_set_lines(parts)),
        ("Connections", _connection_lines(parts, reading.project_root)),
        ("Data points", _data_points_lines(parts)),
        ("Decisions", _decision_lines(parts)),
        ("Skills", _skill_definition_lines(parts)),
        ("Agents", _agent_definition_lines(parts)),
    ):
        if section:
            lines += ["", "  " + cli_render.style("heading", heading), *section]
    return [*lines, ""]


def _untold_lines(untold: Iterable[str], label: str = "") -> list[str]:
    """What a section could not tell, one line for each reason: under *label*, the line it
    stands in for, or beside what the section does say. A reason may quote a file, so each
    unprintable character is written as its escape."""
    if label:
        return [f"    {label:<18} {_COULD_NOT_TELL}: {printable(said)}" for said in untold]
    return [f"    {_COULD_NOT_TELL:<18} {printable(said)}" for said in untold]


# --- the lines above the sections -------------------------------------------------------


def _backbone_lines(part: Part[Backbone], latest: LatestRelease | None) -> list[str]:
    """The recorded version, and how it stands (`status_backbone`): the at-a-glance "am I
    current?" line, which points at `pkit upgrade --dry-run` for the full delta."""
    label = f"  {'Backbone version:':<22}"
    backbone = part.value
    if backbone is None:
        return [f"{label} {_COULD_NOT_TELL}: {printable(said)}" for said in part.untold]
    untold = [f"  {'':<22} {_COULD_NOT_TELL}: {printable(said)}" for said in part.untold]
    if backbone.standing is Standing.NO_MANIFEST:
        return [f"{label} unknown (no manifest — `pkit upgrade` writes it at its version)", *untold]
    if backbone.standing is Standing.NO_VERSION:
        return [
            f"{label} unknown (`backbone_version` is empty — `pkit upgrade` records its version)",
            *untold,
        ]
    if backbone.standing is Standing.UNTOLD:
        why = "; ".join(printable(said) for said in part.untold)
        return [
            f"{label} {backbone.recorded}   ({_COULD_NOT_TELL} whether it is up to date: {why})"
        ]
    return [f"{label} {backbone.recorded}   ({_standing_gloss(backbone, latest)})", *untold]


def _standing_gloss(backbone: Backbone, latest: LatestRelease | None) -> str:
    """How the recorded version stands, in words. The pin file is printed with each
    unprintable character as its escape, so nothing in it moves the cursor or adds a line
    on the terminal status is read on."""
    pin = printable(backbone.pin or "")
    match backbone.standing:
        case Standing.OTHER_RELEASE:
            return f"source {backbone.shipped} — {_UPGRADE_PREVIEW}"
        case Standing.INCOMPLETE:
            return "the target of an incomplete transition"
        case Standing.PIN_NAMES_NONE:
            return f"its pin, {pin}, names no version — {_UPGRADE_PREVIEW}"
        case Standing.PIN_DIFFERS:
            return f"differs from its pin, {pin} — {_UPGRADE_PREVIEW}"
        case Standing.MATCHES_PIN:
            return _pinned_gloss(backbone, latest)
        case Standing.CURRENT:
            return "up to date"
        case _:  # the caller has said the others
            return _COULD_NOT_TELL


def _pinned_gloss(backbone: Backbone, latest: LatestRelease | None) -> str:
    """How a pin the project matches stands against the latest release (#3556): behind it,
    with the release named, or up to date, which it says only once the look found no newer
    release. Where the look failed, it says that it did not check, and claims neither."""
    if latest is None or latest.version is None:
        unchecked = latest.unchecked if latest is not None else "no look was made"
        return f"matches its pin; did not check for a newer release: {unchecked}"
    if latest.newer_than(backbone.recorded):
        return (
            f"matches its pin; the pin is behind the latest release, v{latest.version} — "
            f"{_UPGRADE_PREVIEW}"
        )
    return f"matches its pin; up to date: the latest release is v{latest.version}"


def _release_lines(part: Part[Backbone], latest: LatestRelease | None) -> list[str]:
    """What the look for the latest release found, where the caller asked for it."""
    label = f"  {'Latest release:':<22}"
    if latest is None:
        return []
    if latest.version is None:
        return [f"{label} not checked: {latest.unchecked}"]
    newer = latest.newer_than(part.value.recorded) if part.value is not None else None
    if newer is None:
        return [f"{label} v{latest.version}"]
    if newer:
        return [f"{label} v{latest.version}   (newer than this project's — {_UPGRADE_PREVIEW})"]
    return [f"{label} v{latest.version}   (no newer than this project's)"]


def _transition_lines(parts: ProjectParts) -> list[str]:
    """Beside the backbone line: an incomplete transition, and each component a
    transition to the running pkit's release would move (ADR-065 point 8).

    Each line names `pkit upgrade`, which finishes an incomplete transition and moves
    every component listed. A completion that is no version, or beside a
    `backbone_version` that is no version, reads as none, as upgrade reads it.
    """
    lines: list[str] = []
    backbone = parts.backbone.value
    if backbone is not None and backbone.incomplete:
        if backbone.completed is None:
            state = (
                "incomplete — no readable completion is recorded, so `pkit upgrade` runs "
                "every backbone migration once"
            )
        else:
            state = (
                f"incomplete — completed_version is {backbone.completed}; "
                "`pkit upgrade` finishes it"
            )
        lines.append(f"  {'Transition:':<22} {state}")
    label = f"  {'A transition moves:':<22}"
    if parts.moves.untold != parts.backbone.untold:  # the backbone line says the same reason
        lines += [f"{label} {_COULD_NOT_TELL}: {printable(said)}" for said in parts.moves.untold]
    moves = parts.moves.value
    if not moves or backbone is None:
        return lines
    first, *rest = moves
    lines.append(f"{label} {_move_line(first)}")
    lines += [f"{_LIST_INDENT}{_move_line(move)}" for move in rest]
    # Name `pkit upgrade` only where it moves something: a record ahead of this
    # pkit's stays, since a transition never moves one down (ADR-065 point 7).
    remedy = (
        "a transition never moves a record down"
        if all(move.ahead for move in moves)
        else "`pkit upgrade` moves each one up"
    )
    lines.append(f"{_LIST_INDENT}(this pkit ships {backbone.shipped}; {remedy})")
    return lines


def _move_line(move: ComponentMove) -> str:
    """One component a transition would move: kind, name, recorded and bundled
    version. A record ahead of the bundle is said to be, since a transition never
    moves it down (ADR-065 point 7)."""
    if move.ahead:
        return (
            f"{move.kind} {move.name}: {move.recorded}, newer than {move.bundled} here; "
            "never moved down"
        )
    recorded = move.recorded if move.recorded is not None else "no record"
    return f"{move.kind} {move.name}: {recorded} -> {move.bundled}"


def _workspace_lines(parts: ProjectParts) -> list[str]:
    """The agent workspace (#1043): whether the folder exists and whether git
    ignores it, with `pkit sync` as the remedy when either is missing — or that
    a symlink sits where the folder belongs, which is never the workspace."""
    label = f"  {'Agent workspace:':<22}"
    untold = [printable(said) for said in parts.workspace.untold]
    state = parts.workspace.value
    if state is None:
        return [f"{label} {_COULD_NOT_TELL}: {said}" for said in untold]
    if state.symlinked:
        return [
            f"{label} {workspace.WORKSPACE_DIR}   (a symlink, never the workspace — remove the "
            "link, then run `pkit sync`)"
        ]
    glosses = ["present" if state.present else "missing"]
    if untold:
        glosses += [f"{_COULD_NOT_TELL} {said}" for said in untold]
    elif not state.in_git:
        glosses.append("not a git repository, nothing to exclude it from")
    else:
        glosses.append("excluded from git" if state.excluded else "NOT excluded from git")
    gloss = ", ".join(glosses)
    if not state.present or (state.in_git and not state.excluded):
        gloss += " — run `pkit sync`"
    return [f"{label} {workspace.WORKSPACE_DIR}/   ({gloss})"]


# --- the adapter's section --------------------------------------------------------------


def _adapter_lines(parts: ProjectParts) -> list[str]:
    """Settings, then the skills and agents under `.claude/`, each listed under
    where pkit deployed it from, or as the project's own (#2085). Settings not
    present, and no skill or agent deployed, name `pkit sync` (#2463). Beside the
    skills, a warning of each deployed skill a personal skill hides (#3033). Last, the
    capabilities' rules index (ADR-076 point 2)."""
    return [
        *_settings_lines(parts),
        *_kind_lines("skills", parts.skills),
        *_hidden_skill_lines(parts.hidden_skills),
        *_kind_lines("agents", parts.agents),
        *_rules_index_lines(parts),
    ]


def _settings_lines(parts: ProjectParts) -> list[str]:
    settings = parts.settings.value
    if settings is None:
        return _untold_lines(parts.settings.untold, "settings.json")
    if not settings.present:
        value = f"not present (run '{_ADAPTER_REMEDY}')"
    elif settings.backup:
        value = "merged (backup at .claude/settings.json.pre-pkit)"
    else:
        value = "merged"
    return [f"    {'settings.json':<18} {value}"]


def _kind_lines(label: str, part: Part[Deployed]) -> list[str]:
    """The skills or the agents, with what could not be told of them."""
    if part.value is None:
        return _untold_lines(part.untold, label)
    remedy = _ADAPTER_REMEDY if part.value.ships else None
    gaps = [f"    {'':<18} {_COULD_NOT_TELL}: {printable(said)}" for said in part.untold]
    return [*_deployed_lines(label, part.value, remedy=remedy), *gaps]


def _hidden_skill_lines(part: Part[tuple[Path, ...]]) -> list[str]:
    """A warning of each deployed skill that a personal skill of the same name hides."""
    hidden = part.value or ()
    lines = _untold_lines(part.untold, "hidden skills")
    if not hidden:
        return lines
    head = (
        f"⚠ {len(hidden)} hidden by a personal skill of the same name, "
        "which Claude Code runs instead:"
    )
    return [
        f"    {'hidden skills':<18} {cli_render.style('warn', head)}",
        *(f"{_LIST_INDENT}{entry.name}, by {entry}" for entry in hidden),
        *lines,
    ]


def _rules_index_lines(parts: ProjectParts) -> list[str]:
    from project_kit import loaded_rules

    label = f"    {'rules index':<18} {loaded_rules.INDEX_FILE}"
    index = parts.rules_index.value
    if index is None:
        return _untold_lines(parts.rules_index.untold, "rules index")
    if not index.present:
        return [f"{label} not present (run '{_ADAPTER_REMEDY}')"]
    if not index.capabilities:
        return [f"{label}, including no capability's rules"]
    return [
        f"{label}, including {len(index.capabilities)} capability file(s):",
        *(f"{_LIST_INDENT}{name}" for name in index.capabilities),
    ]


def _deployed_lines(label: str, deployed: Deployed, *, remedy: str | None) -> list[str]:
    """One group per owner — core, each capability by name, the project
    namespace — then the project's own, then what the next deploy removes.

    With nothing deployed, the first line names `remedy`, the command that
    deploys it, when it is given.
    """
    owners = sorted(deployed.by_owner, key=lambda o: (o == "project", o != "core", o))
    groups = [
        (f"{len(deployed.by_owner[o])} deployed from {_owner_phrase(o)}:", deployed.by_owner[o])
        for o in owners
    ]
    if deployed.own:
        groups.append(
            (f"{len(deployed.own)} the project's own, which pkit does not deploy:", deployed.own)
        )
    if deployed.stale:
        groups.append(
            (
                f"{len(deployed.stale)} no longer shipped, which the next `pkit sync` removes:",
                deployed.stale,
            )
        )
    if deployed.untold:
        groups.append(
            (
                f"{len(deployed.untold)} whose agent cannot be told, left as they are "
                "(see `pkit validate`):",
                deployed.untold,
            )
        )
    if deployed.out_of_date:
        from project_kit.agents_overlay import STALE_REMEDY

        groups.append(
            (
                f"{len(deployed.out_of_date)} out of date with the overlay, which "
                f"{STALE_REMEDY} (`pkit agents` names what differs):",
                deployed.out_of_date,
            )
        )
    lines: list[str] = []
    head = label
    if not deployed.by_owner and remedy is not None:
        lines.append(f"    {head:<18} 0 deployed (run '{remedy}')")
        head = ""
    for title, names in groups:
        lines.append(f"    {head:<18} {title}")
        head = ""
        lines.extend(f"{_LIST_INDENT}{name}" for name in names)
    return lines


def _owner_phrase(owner: str) -> str:
    if owner == "core":
        return "core"
    if owner == "project":
        return "the project namespace"
    return f"capability {owner}"


# --- the capabilities and the settings --------------------------------------------------


def _capability_lines(parts: ProjectParts) -> list[str]:
    """The capabilities this pkit ships and those installed (COR-017), then those of the
    local catalogue that would answer an unmet need of the wiring (COR-053 point 8): a
    suggestion is never an action, and is shown only when there is one."""
    from project_kit import capability_plans as plans

    lines: list[str] = []
    gaps: list[str] = []
    for label, part, names in (
        ("available", parts.available, [c.name for c in parts.available.value or ()]),
        ("installed", parts.installed, [_marked(c) for c in parts.installed.value or ()]),
    ):
        if part.value is None:
            lines += _untold_lines(part.untold, label)
        else:
            lines.append(f"    {label:<18} {', '.join(names) if names else '(none)'}")
            gaps += part.untold
    lines += _untold_lines(gaps)
    suggestions = parts.suggestions.value
    if suggestions is None:
        return [*lines, *_untold_lines(parts.suggestions.untold, "suggested")]
    if suggestions:
        count = f"{len(suggestions)} from local catalogues"
        lines.append(f"    {'suggested':<18} {count} (nothing is installed):")
        lines += [f"{_LIST_INDENT}{plans.suggestion_line(s)}" for s in suggestions]
    return lines


def _marked(capability: InstalledCapability) -> str:
    """An installed capability, marked where its origin is not the default, so that an
    incubated one (COR-031), the project's own source, and an externally-sourced one
    (COR-041), a copy of another repository's, are each told from a kit-shipped one. An
    externally-sourced one names its pin beside the mark (ADR-040 point 3)."""
    from project_kit import capabilities as caps

    mark = caps.origin_mark(capability.origin)
    if capability.pin is not None:
        mark = f"{mark} from {caps.pin_text(capability.pin)}"
    return f"{capability.name} ({mark})" if mark else capability.name


def _documentation_lines(parts: ProjectParts) -> list[str]:
    """The two documentation roots with their source, then every recorded
    location — those inside the internal root, then those outside it
    (COR-049 points 6 and 7), in a fixed order."""
    from project_kit import docs_roots

    documentation = parts.documentation.value
    lines: list[str] = []
    if documentation is not None:
        for label, audience in (
            ("user root", docs_roots.USER_KEY),
            ("internal root", docs_roots.INTERNAL_KEY),
        ):
            path, source = documentation.roots.for_audience(audience)
            lines.append(f"    {label:<18} {path.as_posix()}/   ({source.value})")
        for label, where, recorded in (
            ("inside root", "inside", documentation.inside),
            ("outside root", "outside", documentation.outside),
        ):
            if not recorded:
                continue
            lines.append(
                f"    {label:<18} {len(recorded)} recorded location(s) {where} the internal root:"
            )
            for rec in recorded:
                owner = "" if rec.component == docs_roots.BACKBONE else f" ({rec.component})"
                lines.append(f"{_LIST_INDENT}{rec.name}{owner} -> {rec.path.as_posix()}")
    return [*lines, *_untold_lines(parts.documentation.untold)]


def _friction_lines(parts: ProjectParts) -> list[str]:
    """The friction settings discovery reads (COR-050 point 14): the mode, then
    each declared place, surface and excluded path — the project's in written
    order, then each capability's, tagged with the capability.

    Places are always shown, so a project sees at a glance that it declares
    none; surface and exclude only when declared. Rule-set folders are places
    by the location rule, not by declaration, and are not listed.
    """
    settings = parts.friction.value
    lines: list[str] = []
    if settings is not None:
        # A value the reader does not recognise falls back to the default, and says so.
        mode_source = "explicit" if settings.mode == settings.mode_or_default else "default"
        lines.append(f"    {'mode':<18} {settings.mode_or_default}   ({mode_source})")
        if not settings.places:
            lines.append(f"    {'places':<18} none declared")
        for label, declared in (
            ("places", settings.places),
            ("surface", settings.surface),
            ("exclude", settings.exclude),
        ):
            if not declared:
                continue
            lines.append(f"    {label:<18} {len(declared)} declared:")
            for entry in declared:
                owner = "" if entry.source == "project" else f" ({entry.source.split(':', 1)[-1]})"
                lines.append(f"{_LIST_INDENT}{entry.resolved}{owner}")
    return [*lines, *_untold_lines(parts.friction.untold)]


def _rule_set_lines(parts: ProjectParts) -> list[str]:
    """The rule sets found, then each inheritance pin whose inherited set has moved
    to another major, with the edit that re-pins it (COR-051 point 7)."""
    found = parts.rule_sets.value
    untold = _untold_lines(parts.rule_sets.untold)
    if found is None:
        return untold
    discovery, checks = found.discovery, found.checks
    if not discovery.rule_sets and not discovery.unreadable:
        return [f"    {'found':<18} none", *untold]
    unreadable = f", {len(discovery.unreadable)} unreadable" if discovery.unreadable else ""
    lines = [
        f"    {'found':<18} {len(discovery.rule_sets)} rule set(s){unreadable}, "
        f"{len(discovery.rules)} rule(s)"
    ]
    behind = [check for check in checks if check.repinned is not None]
    if not checks:
        lines.append(f"    {'pins':<18} none")
    elif not behind:
        lines.append(f"    {'pins':<18} {len(checks)} checked, all current")
    else:
        lines.append(
            f"    {'pins':<18} {len(checks)} checked, {len(behind)} behind the inherited "
            f"set's major:"
        )
        for check in behind:
            lines.append(
                f"{_LIST_INDENT}{check.rule_set.citation} pins {check.pin}; "
                f"{check.inherited.citation} is at {check.inherited.version}"
            )
            lines.append(f"{_LIST_INDENT}  fix: {check.fix}")
    return [*lines, *untold]


# --- the wiring -------------------------------------------------------------------------


def _connection_lines(parts: ProjectParts, target_root: Path) -> list[str]:
    """The resolved wiring (COR-053 point 7): who answers each role, then what
    reaches each point, then the counterparts that reach none.

    Per role: its provider; a conflict — several provide it and none is
    selected — or a selection naming no provider, each with the exact command
    that resolves it, once per provider; or orphaned — no installed capability
    provides it. Per point an active provider defines: the project filler and
    the counterparts bound to it, the inert ones with why, and each mandatory
    mark it leaves unmet. What a data point resolves to, and how its fillers
    combine, is the Data points section's — not repeated here.
    """
    wiring = parts.connections.value
    lines = (
        [
            *_role_lines(wiring),
            *_point_lines(wiring, target_root),
            *_unreached_lines(wiring),
        ]
        if wiring is not None
        else []
    )
    return [*lines, *_untold_lines(parts.connections.untold)]


def _role_lines(wiring: Wiring) -> list[str]:
    if not wiring.roles:
        return [f"    {'roles':<18} none named"]
    conflicts = sum(1 for r in wiring.roles if r.conflict)
    orphaned = sum(1 for r in wiring.roles if not r.providers)
    lines = [
        f"    {'roles':<18} {len(wiring.roles)} named: {len(wiring.active_roles())} active, "
        f"{conflicts} in conflict, {orphaned} orphaned"
    ]
    for role in wiring.roles:
        lines.extend(_role_entry(role))
    return lines


def _role_entry(role: RoleBinding) -> list[str]:
    """A role's provider; its conflict, or a selection naming no provider, with a
    fix per provider; or orphaned."""
    from project_kit.connections import provider_set_command

    if role.active is not None:
        notes = ["selected"] if role.selected is not None else []
        others = [p for p in role.providers if p != role.active]
        if others:
            notes.append(f"not selected: {', '.join(others)}")
        tail = f" ({'; '.join(notes)})" if notes else ""
        return [f"{_LIST_INDENT}{role.role} → {role.active}{tail}"]
    if not role.providers:
        named = f"; the selection names {role.selected!r}" if role.selected is not None else ""
        return [f"{_LIST_INDENT}{role.role} — orphaned: no installed capability provides it{named}"]
    if role.conflict:
        state = f"conflict: {', '.join(role.providers)} provide it and none is selected"
    else:
        state = f"the selection names {role.selected!r}, which does not provide it"
    return [
        f"{_LIST_INDENT}{role.role} — {state}",
        *(f"{_LIST_INDENT}  fix: {provider_set_command(role.role, p)}" for p in role.providers),
    ]


def _point_lines(wiring: Wiring, target_root: Path) -> list[str]:
    from project_kit.connections import PointKind

    if not wiring.points:
        return [f"    {'points':<18} none defined"]
    unfilled = sum(1 for p in wiring.points if p.point.kind is PointKind.DATA and not p.filled)
    unmet = sum(1 for p in wiring.points if p.mark_unmet) + sum(
        1 for p in wiring.points for b in p.bindings if wiring.mark_unmet(b)
    )
    lines = [
        f"    {'points':<18} {len(wiring.points)} defined: {unfilled} unfilled, "
        f"{unmet} unmet mandatory mark(s)"
    ]
    for point in wiring.points:
        lines.extend(_wired_point_lines(wiring, point, target_root))
    return lines


def _wired_point_lines(wiring: Wiring, point: PointBinding, target_root: Path) -> list[str]:
    """One point: its kind, version and provider, whether anything fills or
    reaches it, then the project filler and each counterpart — bound or inert —
    and an unmet mandatory mark of its own."""
    from project_kit.connections import PointKind

    p = point.point
    mark = " · mandatory" if p.mandatory is not None else ""
    if p.kind is PointKind.DATA:
        state = "filled" if point.filled else "unfilled"
    else:
        state = f"{len(point.bound)} bound" if point.bindings else "no counterpart"
    lines = [
        f"    {p.address}",
        f"{_LIST_INDENT}{p.kind.value} v{p.version} · {p.provider}{mark} — {state}",
    ]
    filler = point.filler
    if filler is not None:
        path = filler.file
        if path.is_absolute() and path.is_relative_to(target_root):
            path = path.relative_to(target_root)
        who = f"project filler {path.as_posix()}"
        if point.filler_compatible:
            lines.append(f"{_LIST_INDENT}{'bound':<8} {who}")
        else:
            lines.append(
                f"{_LIST_INDENT}{'inert':<8} {who} — targets v{filler.version}; the point is at "
                f"v{p.version}"
            )
    lines.extend(_counterpart_line(wiring, b) for b in point.bindings)
    if point.mark_unmet:
        lines.append(
            f"{_LIST_INDENT}{'unmet':<8} mandatory, filled only by its default "
            f"(reason: {p.mandatory})"
        )
    return lines


def _counterpart_line(wiring: Wiring, binding: Binding) -> str:
    """A counterpart reaching a point: bound, or inert with why."""
    from project_kit.connections import BindingStatus

    c = binding.counterpart
    who = f"{c.capability} ({c.kind.value})"
    mark = _mark(wiring, binding)
    if binding.status is BindingStatus.BOUND:
        return f"{_LIST_INDENT}{'bound':<8} {who}{mark}"
    if binding.status is BindingStatus.INERT_VERSION and binding.point is not None:
        why = f"targets v{c.version}; the point is at v{binding.point.version}"
    elif binding.status is BindingStatus.INERT_PROVIDER:
        why = (
            f"not delivered: {c.capability} provides a role for which it is not the "
            f"selected provider"
        )
    else:
        why = binding.status.value
    return f"{_LIST_INDENT}{'inert':<8} {who} — {why}{mark}"


def _unreached_lines(wiring: Wiring) -> list[str]:
    """The counterparts that reach no point: a role nobody answers, a point its
    role does not define, an upstream not installed."""
    from project_kit.connections import BindingStatus

    unreached = [
        b for b in wiring.bindings if b.point is None and b.status is not BindingStatus.BOUND
    ]
    if not unreached:
        return []
    lines = [f"    {'unreached':<18} {len(unreached)} counterpart(s) reach no point:"]
    for b in unreached:
        c = b.counterpart
        lines.append(
            f"{_LIST_INDENT}{c.capability} ({c.kind.value}) {c.target} — "
            f"{b.status.value}{_mark(wiring, b)}"
        )
    return lines


def _mark(wiring: Wiring, binding: Binding) -> str:
    """A counterpart's mandatory mark, and whether the wiring leaves it unmet."""
    if wiring.mark_unmet(binding):
        return " · mandatory, unmet"
    return " · mandatory" if binding.counterpart.mandatory is not None else ""


def _data_points_lines(parts: ProjectParts) -> list[str]:
    """How each data point resolved, and why (COR-052 point 7): where project
    fillers live, then per point its policy, its value or why it has none, and
    every filler considered — taken, inert or passed over, with the reason."""
    untold = _untold_lines(parts.data_points.untold)
    if parts.data_points.value is None:
        return untold
    prefix, resolution = parts.data_points.value.prefix, parts.data_points.value.resolution
    lines = [f"    {'fillers':<18} {prefix.as_posix()}/   ({resolution.filler_files} file(s))"]
    if not resolution.points:
        return [*lines, f"    {'points':<18} none defined", *untold]
    resolved = sum(1 for p in resolution.points if p.resolved)
    lines.append(
        f"    {'points':<18} {len(resolution.points)} defined: {resolved} resolved, "
        f"{len(resolution.points) - resolved} unresolved"
    )
    for point in resolution.points:
        lines += _data_point_lines(point)
    return [*lines, *untold]


def _data_point_lines(point: ResolvedPoint) -> list[str]:
    """One point: its address, its policy and outcome, its value, its fillers.

    A command filler says whether its command declares the query contract —
    needing no network among its limits — which is declared and trusted, never
    enforced (COR-050 point 2): nothing holds a command to no network (ADR-057
    point 4). One that reads beyond the working tree, once asked, says what it
    read and at which commit, since its answer depends on them (COR-052 point
    7). A point that accepts commands that read over the network says so, and
    whether its answer backs a person's decision; each entry that names a
    command says whether the command reads over the network (ADR-122 point 6).
    """
    from project_kit.data_points import reads_described

    default = f" · default {point.participation}" if point.participation else ""
    outcome = "resolved" if point.resolved else f"unresolved: {point.why}"
    lines = [
        f"    {point.address}",
        f"{_LIST_INDENT}{point.policy} · inert {point.inert_policy}{default} — {outcome}",
    ]
    if point.networked is not None:
        backs = "backs a" if point.networked.person_decision else "backs no"
        lines.append(
            f"{_LIST_INDENT}{'networked':<8} accepts commands that read over the network; "
            f"its answer {backs} person's decision"
        )
    if point.entries:
        for entry in point.entries:
            replaces = f", replaces {', '.join(entry.replaces)}" if entry.replaces else ""
            reads = (
                ""
                if entry.networked is None
                else "; reads over the network"
                if entry.networked
                else "; needs no network"
            )
            lines.append(f"{_LIST_INDENT}{'entry':<8} {entry.id} — {entry.origin}{replaces}{reads}")
    elif point.resolved and point.origin:
        lines.append(f"{_LIST_INDENT}{'value':<8} {_compact(point.value)} — {point.origin}")
    elif point.resolved:
        lines.append(f"{_LIST_INDENT}{'value':<8} no entries")
    for removal in point.removals:
        source = (
            f"from {', '.join(removal.removed_from)}" if removal.removed_from else "matched nothing"
        )
        lines.append(f"{_LIST_INDENT}{'removed':<8} {removal.id} — {removal.reason} ({source})")
    for aside in point.set_aside:
        entry = aside.id if aside.id is not None else "(no id)"
        lines.append(f"{_LIST_INDENT}{'set aside':<8} {entry} — {aside.reason}")
    for filler in point.fillers:
        how = filler.label
        if filler.query_contract is not None:
            declared = (
                "query contract declared: no network, trusted, not enforced"
                if filler.query_contract
                else "no query-contract declaration"
            )
            reads = f"; reads {reads_described(filler.reads)}" if filler.reads else ""
            how = f"{filler.name} ({filler.supplies}; {declared}{reads})"
        reason = f" — {filler.reason}" if filler.reason else ""
        lines.append(f"{_LIST_INDENT}{'filler':<8} {how}: {filler.state.value}{reason}")
    return lines


def _compact(value: object, limit: int = 72) -> str:
    """A value on one line, cut at `limit` characters."""
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)
    return text if len(text) <= limit else text[: limit - 1] + "…"


# --- the counts -------------------------------------------------------------------------


def _decision_lines(parts: ProjectParts) -> list[str]:
    """The records each space holds. The ADR space (COR-025) is the overlay's to name, and
    is reported only where the project configures it."""
    decisions = parts.decisions.value
    lines: list[str] = []
    if decisions is not None:
        lines += [
            f"    {'core':<18} {decisions.core} records",
            f"    {'project':<18} {decisions.project} records",
        ]
        if decisions.adr is not None:
            lines.append(f"    {'adr':<18} {decisions.adr} records")
    return [*lines, *_untold_lines(parts.decisions.untold)]


def _skill_definition_lines(parts: ProjectParts) -> list[str]:
    counts = parts.skill_definitions.value
    if counts is None:
        return _untold_lines(parts.skill_definitions.untold)
    return [f"    {'core':<18} {counts.core}", f"    {'project':<18} {counts.project}"]


def _agent_definition_lines(parts: ProjectParts) -> list[str]:
    """The counts, then each optional category the overlay leaves undefined (ADR-052
    point 5) and each overlay path an agent reads that matches no file, in `pkit agents`'
    own words, and last the agents each grant reaches. No section where the project's
    tree holds no agents area."""
    from project_kit import agents_overlay

    definitions = parts.agent_definitions.value
    untold = _untold_lines(parts.agent_definitions.untold)
    if definitions is None:
        return untold
    lines = [
        f"    {'core':<18} {definitions.counts.core}",
        f"    {'project':<18} {definitions.counts.project}",
    ]
    if definitions.undefined:
        told = agents_overlay.optional_reads_line(definitions.undefined)
        lines.append(f"    {'overlay':<18} {told}")
    if definitions.unmatched:
        told = agents_overlay.unmatched_paths_line(definitions.unmatched)
        lines.append(f"    {'paths':<18} {told}")
    return [*lines, *untold, *_grant_lines(parts)]


def _grant_lines(parts: ProjectParts) -> list[str]:
    """Which agents each grant reaches through the project's choice, who can be chosen and
    what that rests on, in `pkit agents`' words. Nothing where no grant starts an agent so."""
    lines = _untold_lines(parts.agent_grants.untold, "grants")
    grants = parts.agent_grants.value
    for block in grants.blocks if grants is not None else ():
        lines.append(f"    {block.heading} ({block.gloss}):")
        lines += [f"      {line}" for line in block.lines]
    return lines
