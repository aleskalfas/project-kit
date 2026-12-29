"""Read-only inventory of how project-kit is wired in a project.

Python port of the bash dispatcher's `cmd_status`. The Python CLI is now
authoritative (the bash dispatcher is being retired); status output follows
the #299 output convention + the ADR-011 styling layer, so it intentionally
diverges from the legacy bash version (no status parity test enforces a match
— only `version` and `init` remain in `tests/test_parity.py`). Styling is
never load-bearing: under `--color never` / pipes the structure reads plain.

The bash version reports `$SCRIPT_PATH` (the resolved bash dispatcher
path) on the "Source pkit" line. When this module is invoked through
the shim, the bash dispatcher passes its `$SCRIPT_PATH` as the
`PKIT_SOURCE_BIN` env var. When invoked directly (e.g., after
`uv tool install`), we fall back to the Python module path.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any

import click

from project_kit import cli_render, workspace
from project_kit.install import find_source_kit, find_target_root
from project_kit.manifest import BackboneManifest, read_backbone_manifest, read_kit_version

if TYPE_CHECKING:
    from packaging.version import Version

    from project_kit.agents_overlay import AgentFindings, StaleCopy
    from project_kit.connections import Binding, PointBinding, RoleBinding, Wiring
    from project_kit.data_points import ResolvedPoint
    from project_kit.upgrade import ComponentMove

# The indent of an entry listed under a status line's label.
_LIST_INDENT = " " * 25

# What the backbone line names where an upgrade would move the project or its pin.
_UPGRADE_PREVIEW = "run `pkit upgrade --dry-run` to preview"

# What the adapter section names for settings, skills or agents `.claude/` lacks: `pkit sync`
# runs each installed adapter's scripts, the settings merge and the skill and agent deploys
# among them. Those scripts are no commands of the installed `pkit` (#2463).
_ADAPTER_REMEDY = "pkit sync"


def report_status() -> None:
    """Walk the project tree and print the status report — as one run, so every
    section that reads the wiring reads the same resolution of it (ADR-057 point 2)."""
    from project_kit import validators

    validators.as_one_run(_report_status)


def _report_status() -> None:
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not inside a project tree.")

    source_kit = find_source_kit()
    source_pkit = os.environ.get("PKIT_SOURCE_BIN") or str(Path(__file__).resolve())

    click.echo()
    click.echo(
        cli_render.style(
            "title", "project-kit status — how the methodology is wired in this project"
        )
    )
    click.echo()
    click.echo(f"  {'Project root:':<22} {target_root}")
    click.echo(f"  {'Source pkit:':<22} {source_pkit}")
    click.echo(f"  {'Source kit:':<22} {source_kit}")

    pkit_dir = target_root / ".pkit"
    if not pkit_dir.is_dir():
        click.echo()
        click.echo(
            "  " + cli_render.style("strong", "project-kit is NOT installed in this project.")
        )
        click.echo("  Run 'pkit init' from this project's root to install.")
        click.echo()
        return

    click.echo(f"  {'Kit installed at:':<22} .pkit/")
    _report_backbone_version(target_root, source_kit)
    _report_workspace(target_root)

    _report_claude_adapter(target_root)
    _report_capabilities(target_root, source_kit)
    _report_documentation(target_root)
    _report_friction(target_root)
    _report_rule_sets(target_root)
    _report_connections(target_root)
    _report_data_points(target_root)
    _report_decisions(target_root)
    _report_skills_inventory(target_root)
    _report_agents_inventory(target_root)
    click.echo()


def _report_backbone_version(target_root: Path, source_kit: Path) -> None:
    """Installed backbone version (from the manifest) vs. what the source ships.

    The at-a-glance "am I current?" line — pairs with `pkit version` (source)
    and points at `pkit upgrade --dry-run` for the full delta when behind. Under
    a pin the source is the pin's own release, so a record equal to it says only
    that the project matches its pin: the line then reads as `_pinned_gloss`
    gives it (#3556).
    """
    from project_kit.install import is_self_host
    from project_kit.migrations import public_version
    from project_kit.router import read_version_pin

    manifest = read_backbone_manifest(target_root)
    installed = manifest.backbone_version if manifest else ""
    try:
        source_version = read_kit_version(source_kit)
    except OSError:
        source_version = ""

    if manifest is None:
        click.echo(
            f"  {'Backbone version:':<22} unknown (no manifest — `pkit upgrade` writes it "
            "at its version)"
        )
        return
    if not installed:
        click.echo(
            f"  {'Backbone version:':<22} unknown (`backbone_version` is empty — "
            "`pkit upgrade` records its version)"
        )
        return
    # No transition runs in the methodology's source repository (ADR-065 point 3).
    transitions = not is_self_host(target_root, source_kit)
    # Nor is a pin read there: the router runs the checkout's own code before any pin
    # (ADR-039).
    pin = read_version_pin(target_root) if transitions else None
    # Compared as public versions, as a transition compares them (ADR-089 point 5).
    if source_version and public_version(installed) != public_version(source_version):
        gloss = f"source {source_version} — {_UPGRADE_PREVIEW}"
    elif transitions and manifest.transition_incomplete:
        gloss = "the target of an incomplete transition"
    elif pin is not None:
        gloss = _pinned_gloss(installed, pin)
    else:
        gloss = "up to date"
    click.echo(f"  {'Backbone version:':<22} {installed}   ({gloss})")
    if transitions and source_version:
        _report_transition_state(target_root, source_kit, manifest, source_version)


def _pinned_gloss(installed: str, pin: str) -> str:
    """The backbone line's gloss in a pinned project whose record, *installed*,
    is the running pkit's release, its transition complete (#3556).

    The router runs a pinned project under its pin's release, so the record
    equals that release whatever has been released since. The gloss therefore
    says that the project matches its pin, and then how the pin stands against
    the latest release, looked up as `pkit upgrade` looks it up (ADR-063 point
    1): behind it, with the release named, or up to date, which it says only
    once the lookup found no newer release. Where the lookup fails, it says
    that it did not check, and claims neither. Under the offline marker
    (ADR-057 point 3) it looks nothing up, and says that it did not check
    because the marker is set.

    Where the record is not the pin, neither is the running pkit, as under the
    router's fallback or its bypass. The gloss then names the pin, and looks
    nothing up: a pin that names no version is said to name none, whatever the
    record holds, and any other to differ from the record. The pin file is
    printed with each unprintable character as its escape, so nothing in it
    moves the cursor or adds a line on the terminal status is read on.
    """
    from project_kit.acting_account import OFFLINE_VARIABLE
    from project_kit.friction_check import printable
    from project_kit.migrations import public_version

    pinned = public_version(pin)
    if pinned is None:
        return f"its pin, {printable(pin)}, names no version — {_UPGRADE_PREVIEW}"
    if pinned != public_version(installed):
        return f"differs from its pin, {printable(pin)} — {_UPGRADE_PREVIEW}"
    unchecked = "matches its pin; did not check for a newer release"
    if os.environ.get(OFFLINE_VARIABLE):
        return f"{unchecked}: the offline marker ({OFFLINE_VARIABLE}) is set"
    latest = _latest_release()
    if latest is None:
        return f"{unchecked}: the release source could not be read"
    if latest > pinned:
        return (
            f"matches its pin; the pin is behind the latest release, v{latest} — {_UPGRADE_PREVIEW}"
        )
    return f"matches its pin; up to date: the latest release is v{latest}"


def _latest_release() -> Version | None:
    """The latest release, looked up as `pkit upgrade` looks it up (ADR-063
    point 1), or None where the lookup fails. Status reaches the release source
    through this function alone, so its tests answer the lookup here."""
    from project_kit.upgrade import latest_released_version

    return latest_released_version()


def _report_transition_state(
    target_root: Path, source_kit: Path, manifest: BackboneManifest, source_version: str
) -> None:
    """Beside the backbone line: an incomplete transition, and each component a
    transition to the running pkit's release would move (ADR-065 point 8).

    Its caller leaves both out in the methodology's source repository, where no
    transition ever runs (ADR-065 point 3). Each line names `pkit upgrade`, which
    finishes an incomplete transition and moves every component listed. A
    completion that is no version, or beside a `backbone_version` that is no
    version, reads as none, as upgrade reads it (`replay_lower_bound`).
    """
    from project_kit.upgrade import component_moves, replay_lower_bound

    if manifest.transition_incomplete:
        if replay_lower_bound(manifest) is None:
            state = (
                "incomplete — no readable completion is recorded, so `pkit upgrade` runs "
                "every backbone migration once"
            )
        else:
            state = (
                f"incomplete — completed_version is {manifest.completed_version}; "
                "`pkit upgrade` finishes it"
            )
        click.echo(f"  {'Transition:':<22} {state}")
    try:
        moves = component_moves(target_root, source_kit, manifest)
    except Exception:
        # Defensive, as the capabilities section is: a malformed record never crashes status.
        moves = []
    if not moves:
        return
    first, *rest = moves
    click.echo(f"  {'A transition moves:':<22} {_move_line(first)}")
    for move in rest:
        click.echo(f"{_LIST_INDENT}{_move_line(move)}")
    # Name `pkit upgrade` only where it moves something: a record ahead of this
    # pkit's stays, since a transition never moves one down (ADR-065 point 7).
    remedy = (
        "a transition never moves a record down"
        if all(move.ahead for move in moves)
        else "`pkit upgrade` moves each one up"
    )
    click.echo(f"{_LIST_INDENT}(this pkit ships {source_version}; {remedy})")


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


def _report_workspace(target_root: Path) -> None:
    """The agent workspace (#1043): whether the folder exists and whether git
    ignores it, with `pkit sync` as the remedy when either is missing — or that
    a symlink sits where the folder belongs, which is never the workspace."""
    state = workspace.inspect(target_root)
    if state.symlinked:
        click.echo(
            f"  {'Agent workspace:':<22} {workspace.WORKSPACE_DIR}   (a symlink, never the "
            "workspace — remove the link, then run `pkit sync`)"
        )
        return
    parts = ["present" if state.present else "missing"]
    if not state.in_git:
        parts.append("not a git repository, nothing to exclude it from")
    else:
        parts.append("excluded from git" if state.excluded else "NOT excluded from git")
    gloss = ", ".join(parts)
    if not state.present or (state.in_git and not state.excluded):
        gloss += " — run `pkit sync`"
    click.echo(f"  {'Agent workspace:':<22} {workspace.WORKSPACE_DIR}/   ({gloss})")


def _report_claude_adapter(target_root: Path) -> None:
    """Settings, then the skills and agents under `.claude/`, each listed under
    where pkit deployed it from, or as the project's own (#2085). Settings not
    present, and no skill or agent deployed, name `pkit sync` (#2463). Beside the
    skills, a warning of each deployed skill a personal skill hides (#3033)."""
    from project_kit import agent_definitions

    click.echo()
    click.echo("  " + cli_render.style("heading", "Adapter: claude-code"))

    settings = target_root / ".claude" / "settings.json"
    pre_pkit = target_root / ".claude" / "settings.json.pre-pkit"
    if settings.is_file():
        if pre_pkit.is_file():
            value = "merged (backup at .claude/settings.json.pre-pkit)"
        else:
            value = "merged"
    else:
        value = f"not present (run '{_ADAPTER_REMEDY}')"
    click.echo(f"    {'settings.json':<18} {value}")

    skills = _deployed_skills(target_root)
    for line in (
        *_deployed_lines("skills", skills, remedy=_ADAPTER_REMEDY),
        *_hidden_skill_lines(target_root, skills.names, _personal_skills_folder()),
    ):
        click.echo(line)
    try:
        picked = agent_definitions.answer(target_root)
    except agent_definitions.Unreachable as exc:
        click.echo(f"    {'agents':<18} cannot tell which definition is each agent: {exc.message}")
    else:
        # The remedy is named only where something ships an agent to deploy.
        ships_agents = any(pick.agent is not None for pick in picked.picks.values())
        deployed = _deployed_agents(target_root, picked)
        findings = _agent_findings(target_root)
        if findings is not None:
            deployed.out_of_date = [_stale_entry(s) for s in findings.stale]
        for line in _deployed_lines(
            "agents",
            deployed,
            remedy=_ADAPTER_REMEDY if ships_agents else None,
        ):
            click.echo(line)
        if findings is not None and findings.unread is not None and deployed.by_owner:
            click.echo(
                f"    {'':<18} whether each is out of date with the overlay cannot be told: "
                f"{findings.unread}"
            )
    for line in _rules_index_lines(target_root):
        click.echo(line)


def _rules_index_lines(target_root: Path) -> list[str]:
    """The capabilities' rules index, beside the deployed skills and agents: where it is,
    and the capabilities whose loaded files it includes (ADR-076 point 2). Whether it is in
    step is `pkit validate`'s; this reads the file as it is."""
    from project_kit import loaded_rules

    path = target_root / loaded_rules.INDEX_FILE
    shown = str(loaded_rules.INDEX_FILE)
    if not path.is_file():
        return [f"    {'rules index':<18} {shown} not present (run 'pkit sync')"]
    try:
        text = path.read_text(encoding="utf-8")
        deliveries = loaded_rules.delivery_forms(target_root)
    except (OSError, UnicodeDecodeError):
        return [f"    {'rules index':<18} {shown} cannot be read"]
    form = deliveries.forms[0] if deliveries.forms and not deliveries.differing else None
    included: list[str] = []
    for entry in text.splitlines()[1:]:
        named = form.file_of(entry.strip()) if form is not None else None
        if named is not None:
            included.append(named.split("/")[-2])
    if not included:
        return [f"    {'rules index':<18} {shown}, including no capability's rules"]
    return [
        f"    {'rules index':<18} {shown}, including {len(included)} capability file(s):",
        *(f"{_LIST_INDENT}{name}" for name in included),
    ]


@dataclass
class _Deployed:
    """What `.claude/` holds of one kind, skills or agents, by who it belongs to.

    `by_owner` holds what pkit deployed, by where it was deployed from: `core`,
    `project` (the project namespace) or a capability's name — `core` and
    `project` are reserved capability names, so the three never meet. `names`
    holds the name of each of those, in the order they were found. `own` is
    what the project added itself, which pkit does not deploy. `stale` is a
    deployed copy nothing ships any longer, which the next deploy removes.
    `untold` is a deployed agent whose name the picker cannot tell, which the
    deploy leaves as it is until the record is mended (ADR-087 point 4).
    `out_of_date` is a deployed agent whose copy states what the overlay no
    longer gives, which the next deploy writes again (COR-075 point 7).
    """

    by_owner: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    names: list[str] = field(default_factory=list[str])
    own: list[str] = field(default_factory=list[str])
    stale: list[str] = field(default_factory=list[str])
    untold: list[str] = field(default_factory=list[str])
    out_of_date: list[str] = field(default_factory=list[str])

    def add(self, owner: str, name: str, shown: str | None = None) -> None:
        """`name` deployed from `owner`, listed as `shown`, or as its name."""
        self.by_owner.setdefault(owner, []).append(name if shown is None else shown)
        self.names.append(name)


def _deployed_skills(target_root: Path) -> _Deployed:
    """The skills `.claude/skills/` holds, each under where its link leads."""
    found = _Deployed()
    skills_dir = target_root / ".claude" / "skills"
    if not skills_dir.is_dir():
        return found
    for entry in sorted(skills_dir.iterdir()):
        link = _skill_link(entry)
        owner = _skill_owner(link) if link is not None else None
        if owner is None:
            found.own.append(entry.name)
        else:
            found.add(owner, entry.name, f"{entry.name} -> {link}")
    return found


def _deployed_agents(target_root: Path, picked: Any) -> _Deployed:
    """The agents `.claude/agents/` holds, each under the place of the definition
    that is the agent of its name.

    Agents deploy as resolved copies, not symlinks, so the deploy-time marker
    the adapter writes into the front matter (`# managed-by: project-kit`)
    tells pkit's copy from the project's own — the guard the deploy primitive
    itself uses. A marked copy belongs to the place of its name's agent, as the
    picker answers it in *picked* (ADR-087), and a name with no agent is one the
    next deploy removes. A name the picker cannot tell is listed apart, since
    the deploy changes nothing for it.
    """
    from project_kit import agent_definitions
    from project_kit.agents import carries_deploy_mark

    found = _Deployed()
    agents_dir = target_root / ".claude" / "agents"
    if not agents_dir.is_dir():
        return found
    for entry in sorted(agents_dir.iterdir()):
        if not (entry.is_file() and entry.suffix == ".md"):
            continue
        name = entry.stem
        if not carries_deploy_mark(entry):
            found.own.append(name)
            continue
        pick = picked.picks.get(name)
        if pick is not None and pick.untold is not None:
            found.untold.append(name)
        elif pick is None or pick.agent is None:
            found.stale.append(name)
        else:
            found.add(agent_definitions.place_owner(pick.agent.place), name)
    return found


def _deployed_lines(label: str, deployed: _Deployed, *, remedy: str | None) -> list[str]:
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


def _skill_owner(link: str) -> str | None:
    """Where a deployed skill's link leads: `core` or `project` for
    `.pkit/skills/<namespace>/`, the capability's name for
    `.pkit/capabilities/<name>/skills/`; None for anywhere else."""
    parts = PurePosixPath(link).parts
    for i, part in enumerate(parts[:-2]):
        if part != ".pkit":
            continue
        area, owner = parts[i + 1], parts[i + 2]
        if area == "skills" and owner in ("core", "project"):
            return owner
        if area == "capabilities" and parts[i + 3 : i + 4] == ("skills",):
            return owner
        return None
    return None


def _personal_skills_folder() -> Path | None:
    """Claude Code's personal skills folder, `~/.claude/skills/`, whose skill runs
    in place of the project's of the same name; None where no home folder is found."""
    try:
        return Path.home() / ".claude" / "skills"
    except RuntimeError:
        return None


def _hidden_skill_lines(target_root: Path, deployed: list[str], personal: Path | None) -> list[str]:
    """A warning of each deployed skill that a personal skill of the same name hides:
    a folder of that name in `personal`, which Claude Code runs instead.

    Reads names only, asking whether each deployed name is a folder there, and follows
    a link in place of that folder or of `personal` itself. A folder that is the
    deployed skill's own, as where the project's root is the home folder, hides
    nothing. Says nothing where `personal` is missing or hides no deployed skill.
    """
    if personal is None:
        return []
    project = target_root / ".claude" / "skills"
    hidden: list[Path] = []
    for name in deployed:
        entry = personal / name
        try:
            if entry.is_dir() and entry.resolve() != (project / name).resolve():
                hidden.append(entry)
        except (OSError, RuntimeError):  # unreadable, or a link loop before Python 3.13
            continue
    if not hidden:
        return []
    head = (
        f"⚠ {len(hidden)} hidden by a personal skill of the same name, "
        "which Claude Code runs instead:"
    )
    return [
        f"    {'hidden skills':<18} {cli_render.style('warn', head)}",
        *(f"{_LIST_INDENT}{entry.name}, by {entry}" for entry in hidden),
    ]


def _report_capabilities(target_root: Path, source_kit: Path) -> None:
    """Surface installed + available capabilities (per COR-017).

    Imports `capabilities` lazily so a project pre-dating capabilities
    (no `.pkit/capabilities/` and no capability entries in the manifest)
    still gets a clean section, and so the heavier capabilities module
    isn't loaded for every status invocation.
    """
    from project_kit import capabilities as caps

    click.echo()
    click.echo("  " + cli_render.style("heading", "Capabilities"))

    try:
        available, installed = caps.list_capabilities(target_root, source_kit)
        origins = caps.installed_capability_origins(target_root)
    except Exception:
        # Defensive: missing/malformed manifest shouldn't crash status.
        available, installed, origins = [], [], {}

    available_value = ", ".join(available) if available else "(none)"
    click.echo(f"    {'available':<18} {available_value}")

    # Mark each installed capability whose origin is not the default, so that an
    # incubated one (COR-031), the project's own source, and an externally-sourced
    # one (COR-041), a copy of another repository's, are each told from a
    # kit-shipped one. An externally-sourced one names its pin beside the mark
    # (ADR-040 point 3).
    if installed:
        labelled: list[str] = []
        for name in installed:
            origin = origins.get(name, caps.KIT_SHIPPED)
            mark = caps.origin_mark(origin)
            pin = (
                caps.read_capability_pin(target_root, name)
                if origin == caps.EXTERNALLY_SOURCED
                else None
            )
            if pin is not None:
                mark = f"{mark} from {caps.pin_text(pin)}"
            labelled.append(f"{name} ({mark})" if mark else name)
        installed_value = ", ".join(labelled)
    else:
        installed_value = "(none)"
    click.echo(f"    {'installed':<18} {installed_value}")
    _report_suggestions(target_root, source_kit)


def _report_suggestions(target_root: Path, source_kit: Path) -> None:
    """Capabilities of the local catalogue that would answer an unmet need of the
    wiring — an unfilled data point, a targeted role nobody provides, an upstream
    not installed (COR-053 point 8). Read from package metadata on disk only;
    nothing is fetched and nothing is installed: a suggestion is never an action.
    Shown only when there is one. Reads forgivingly: a broken declaration is
    validate's finding."""
    from project_kit import capability_plans as plans

    try:
        found = plans.suggest(target_root, source_kit)
    except Exception:  # soft probe
        return
    if not found:
        return
    click.echo(f"    {'suggested':<18} {len(found)} from local catalogues (nothing is installed):")
    for suggestion in found:
        click.echo(f"{_LIST_INDENT}{plans.suggestion_line(suggestion)}")


def _report_documentation(target_root: Path) -> None:
    """The two documentation roots with their source, then every recorded
    location — those inside the internal root, then those outside it
    (COR-049 points 6 and 7).

    One line per root, one per recorded location, in a fixed order, so the
    same repository state always renders the same lines. Reads forgivingly:
    an unreadable configuration shows the defaults.
    """
    from project_kit import agent_overlay_values, docs_roots

    click.echo()
    click.echo("  " + cli_render.style("heading", "Documentation"))
    roots = docs_roots.resolve_roots(target_root)
    for label, audience in (
        ("user root", docs_roots.USER_KEY),
        ("internal root", docs_roots.INTERNAL_KEY),
    ):
        path, source = roots.for_audience(audience)
        click.echo(f"    {label:<18} {path.as_posix()}/   ({source.value})")
    try:
        inside = docs_roots.inside_root(target_root, roots)
        outside = docs_roots.outside_root(target_root, roots)
    except agent_overlay_values.OverlayUnread as exc:
        # What the overlay records cannot be told (ADR-110 point 1): said, never empty.
        click.echo(f"    {'recorded':<18} cannot tell: {exc.message}")
        inside, outside = [], []
    except Exception:  # soft probe; a reader or rule it cannot reach is validate's finding
        inside, outside = [], []
    for label, where, recorded in (
        ("inside root", "inside", inside),
        ("outside root", "outside", outside),
    ):
        if not recorded:
            continue
        click.echo(
            f"    {label:<18} {len(recorded)} recorded location(s) {where} the internal root:"
        )
        for rec in recorded:
            owner = "" if rec.component == docs_roots.BACKBONE else f" ({rec.component})"
            click.echo(f"{_LIST_INDENT}{rec.name}{owner} -> {rec.path.as_posix()}")


def _report_friction(target_root: Path) -> None:
    """The friction settings discovery reads (COR-050 point 14): the mode, then
    each declared place, surface and excluded path — the project's in written
    order, then each capability's, tagged with the capability.

    Places are always shown, so a project sees at a glance that it declares
    none; surface and exclude only when declared. Rule-set folders are places
    by the location rule, not by declaration, and are not listed. Reads
    forgivingly, as discovery does; `pkit validate` reports a malformed
    setting.
    """
    from project_kit.friction_discovery import read_friction_settings

    click.echo()
    click.echo("  " + cli_render.style("heading", "Friction"))
    try:
        settings = read_friction_settings(target_root)
    except Exception:  # soft probe; a broken configuration is validate's finding
        return
    # A value the reader does not recognise falls back to the default, and says so.
    mode_source = "explicit" if settings.mode == settings.mode_or_default else "default"
    click.echo(f"    {'mode':<18} {settings.mode_or_default}   ({mode_source})")
    if not settings.places:
        click.echo(f"    {'places':<18} none declared")
    for label, declared in (
        ("places", settings.places),
        ("surface", settings.surface),
        ("exclude", settings.exclude),
    ):
        if not declared:
            continue
        click.echo(f"    {label:<18} {len(declared)} declared:")
        for entry in declared:
            owner = "" if entry.source == "project" else f" ({entry.source.split(':', 1)[-1]})"
            click.echo(f"{_LIST_INDENT}{entry.resolved}{owner}")


def _report_rule_sets(target_root: Path) -> None:
    """The rule sets found, then each inheritance pin whose inherited set has moved
    to another major, with the edit that re-pins it (COR-051 point 7).

    The pins are the ones `pkit validate` fails under `versions`, from the same
    computation (`rule_sets.pin_checks`), so the two never disagree; status
    shows each beside that failure with its fix. Reads forgivingly: a rule set
    that cannot be read is validate's finding.
    """
    from project_kit import rule_sets

    click.echo()
    click.echo("  " + cli_render.style("heading", "Rule sets"))
    try:
        discovery = rule_sets.discover_rule_sets(target_root)
        checks = rule_sets.pin_checks(discovery)
    except Exception:  # soft probe; a broken rule set is validate's finding
        return
    if not discovery.rule_sets and not discovery.unreadable:
        click.echo(f"    {'found':<18} none")
        return
    unreadable = f", {len(discovery.unreadable)} unreadable" if discovery.unreadable else ""
    click.echo(
        f"    {'found':<18} {len(discovery.rule_sets)} rule set(s){unreadable}, "
        f"{len(discovery.rules)} rule(s)"
    )
    behind = [check for check in checks if check.repinned is not None]
    if not checks:
        click.echo(f"    {'pins':<18} none")
    elif not behind:
        click.echo(f"    {'pins':<18} {len(checks)} checked, all current")
    else:
        click.echo(
            f"    {'pins':<18} {len(checks)} checked, {len(behind)} behind the inherited "
            f"set's major:"
        )
        for check in behind:
            click.echo(
                f"{_LIST_INDENT}{check.rule_set.citation} pins {check.pin}; "
                f"{check.inherited.citation} is at {check.inherited.version}"
            )
            click.echo(f"{_LIST_INDENT}  fix: {check.fix}")


def _report_connections(target_root: Path) -> None:
    """The resolved wiring (COR-053 point 7): who answers each role, then what
    reaches each point, then the counterparts that reach none.

    Per role: its provider; a conflict — several provide it and none is
    selected — or a selection naming no provider, each with the exact command
    that resolves it, once per provider; or orphaned — no installed capability
    provides it. Per point an active provider defines: the project filler and
    the counterparts bound to it, the inert ones with why, and each mandatory
    mark it leaves unmet. What a data point resolves to, and how its fillers
    combine, is the Data points section's, below — not repeated here.

    The wiring is `pkit validate`'s own (`connections.shared_wiring`), so the
    two never disagree; its findings are validate's to report. Reads
    forgivingly: a failure to resolve leaves the section with its heading only.
    """
    from project_kit import connections

    click.echo()
    click.echo("  " + cli_render.style("heading", "Connections"))
    try:
        wiring = connections.shared_wiring(target_root)
    except Exception:  # soft probe; a broken declaration is validate's finding
        return
    for line in (
        *_role_lines(wiring),
        *_point_lines(wiring, target_root),
        *_unreached_lines(wiring),
    ):
        click.echo(line)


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


def _report_data_points(target_root: Path) -> None:
    """How each data point resolved, and why (COR-052 point 7): where project
    fillers live, then per point its policy, its value or why it has none, and
    every filler considered — taken, inert or passed over, with the reason.

    The resolution is `pkit validate`'s own (`data_points`), so the two never
    disagree; its findings are validate's to report. Command fillers run here as
    they do there, under the query policy. Reads forgivingly: a failure to
    resolve leaves the section with its heading only.
    """
    from project_kit import connections, data_points

    click.echo()
    click.echo("  " + cli_render.style("heading", "Data points"))
    try:
        prefix = connections.fillers_prefix(target_root)
        resolution = data_points.shared_resolution(target_root)
    except Exception:  # soft probe; a broken declaration is validate's finding
        return
    click.echo(f"    {'fillers':<18} {prefix.as_posix()}/   ({resolution.filler_files} file(s))")
    if not resolution.points:
        click.echo(f"    {'points':<18} none defined")
        return
    resolved = sum(1 for p in resolution.points if p.resolved)
    click.echo(
        f"    {'points':<18} {len(resolution.points)} defined: {resolved} resolved, "
        f"{len(resolution.points) - resolved} unresolved"
    )
    for point in resolution.points:
        for line in _data_point_lines(point):
            click.echo(line)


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


def _report_decisions(target_root: Path) -> None:
    click.echo()
    click.echo("  " + cli_render.style("heading", "Decisions"))
    cor_count = _count_files(target_root / ".pkit" / "decisions" / "core", "COR-*.md")
    prj_count = _count_files(target_root / ".pkit" / "decisions" / "project", "PRJ-*.md")
    click.echo(f"    {'core':<18} {cor_count} records")
    click.echo(f"    {'project':<18} {prj_count} records")

    # ADR namespace (per COR-025). Overlay-resolved; reported only if
    # configured and the directory exists, and said to be untold where the
    # folder cannot be told (ADR-110 point 1).
    from project_kit import agent_overlay_values, lifecycle_ownership
    from project_kit.decisions import resolve_adr_records_dir

    try:
        adr_dir = resolve_adr_records_dir(target_root)
    except (
        agent_overlay_values.Unreachable,
        agent_overlay_values.OverlayUnread,
        lifecycle_ownership.Unreachable,
    ) as exc:
        click.echo(f"    {'adr':<18} cannot tell: {exc.message}")
        return
    except Exception:  # soft probe; absence is fine
        return
    adr_count = _count_files(adr_dir, "ADR-*.md")
    click.echo(f"    {'adr':<18} {adr_count} records")


def _report_skills_inventory(target_root: Path) -> None:
    click.echo()
    click.echo("  " + cli_render.style("heading", "Skills"))
    core_count = _count_artifacts(target_root / ".pkit" / "skills" / "core")
    project_count = _count_artifacts(target_root / ".pkit" / "skills" / "project")
    click.echo(f"    {'core':<18} {core_count}")
    click.echo(f"    {'project':<18} {project_count}")


def _report_agents_inventory(target_root: Path) -> None:
    agents_root = target_root / ".pkit" / "agents"
    if not agents_root.is_dir():
        return
    click.echo()
    click.echo("  " + cli_render.style("heading", "Agents"))
    core_count = _count_artifacts(agents_root / "core")
    project_count = _count_artifacts(agents_root / "project")
    click.echo(f"    {'core':<18} {core_count}")
    click.echo(f"    {'project':<18} {project_count}")
    for line in _optional_reads_lines(target_root):
        click.echo(line)
    for line in _unmatched_paths_lines(target_root):
        click.echo(line)
    for line in _grant_lines(target_root):
        click.echo(line)


def _grant_lines(target_root: Path) -> list[str]:
    """Which agents each grant reaches through the project's choice, who can be chosen
    and what that rests on, in `pkit agents`' words (`agent_grant_report.blocks`).
    Nothing where no grant starts an agent so, or where the overlay does not read,
    which the optional categories' line already says."""
    from project_kit import agent_grant_report, agent_grants

    try:
        blocks = agent_grant_report.blocks(target_root)
    except agent_grants.OverlayUntold:
        return []
    except Exception as exc:  # a soft probe: status fails on none, and says what it lacks
        return [f"    {'grants':<18} which agents each reaches cannot be told: {exc}"]
    lines: list[str] = []
    for block in blocks:
        lines.append(f"    {block.heading} ({block.gloss}):")
        lines += [f"      {line}" for line in block.lines]
    return lines


def _agent_findings(target_root: Path) -> AgentFindings | None:
    """`pkit agents`' own findings of the copies and the paths (COR-075 point 7),
    computed once for the report, or None where they cannot be computed, such as
    where the picker, the reader of overlay values or the rule for comparing paths
    cannot be reached: status reads forgivingly, and leaves those lines out."""
    from project_kit import agents_overlay, validators

    def compute() -> AgentFindings | None:
        try:
            return agents_overlay.agent_findings(target_root)
        except Exception:  # a soft probe, as the optional reads line's: status fails on none
            return None

    return validators.once_per_run(("agent-findings", str(target_root)), compute)


def _stale_entry(stale: StaleCopy) -> str:
    """An out-of-date copy as the adapter section lists it: its name, and why where
    the copy records no mapping to hold against the overlay."""
    return f"{stale.agent} ({stale.why})" if stale.why else stale.agent


def _unmatched_paths_lines(target_root: Path) -> list[str]:
    """Beside the optional categories' line: each overlay path an agent reads that
    matches no file, in `pkit agents`' words (`agents_overlay.unmatched_paths_line`).
    Nothing where every such path matches, or where the overlay does not read,
    which the optional categories' line already says."""
    from project_kit import agents_overlay

    findings = _agent_findings(target_root)
    if findings is None or not findings.unmatched:
        return []
    return [f"    {'paths':<18} {agents_overlay.unmatched_paths_line(findings.unmatched)}"]


def _optional_reads_lines(target_root: Path) -> list[str]:
    """Beside the counts: each optional category the overlay leaves undefined, with
    the agents that deploy without it (ADR-052 point 5). Nothing where every such
    category is defined.

    The scan and the words are `pkit agents`' own (`agents_overlay`), so the two
    never disagree. An overlay that does not read is said to be so on the line, since
    what it leaves undefined cannot be told (ADR-110 point 1). Otherwise it reads
    forgivingly: a picker or a reader that cannot be reached leaves the line out.
    """
    from project_kit import agent_overlay_values, agents_overlay

    try:
        undefined = agents_overlay.undefined_optional_reads(target_root)
    except agent_overlay_values.OverlayUnread as exc:
        return [f"    {'overlay':<18} cannot tell: {exc.message}"]
    except Exception:  # soft probe; status fails on no picker or reader it cannot read
        return []
    if not undefined:
        return []
    return [f"    {'overlay':<18} {agents_overlay.optional_reads_line(undefined)}"]


def _list_subdir_names(parent: Path) -> list[str]:
    if not parent.is_dir():
        return []
    return sorted(p.name for p in parent.iterdir() if p.is_dir())


def _count_files(parent: Path, pattern: str) -> int:
    if not parent.is_dir():
        return 0
    return sum(1 for _ in parent.rglob(pattern) if _.is_file())


def _count_artifacts(parent: Path) -> int:
    """Count file-bearing artifacts (skills, agents) under a namespace dir.

    Per COR-015 each artifact lives either as a flat `<name>.md` or as a
    folder `<name>/<name>.md`. Both shapes count as one artifact each.
    Ignores `.gitkeep` and similar non-artifact entries.
    """
    if not parent.is_dir():
        return 0
    count = 0
    for entry in parent.iterdir():
        if (entry.is_file() and entry.suffix == ".md") or (
            entry.is_dir() and (entry / f"{entry.name}.md").is_file()
        ):
            count += 1
    return count


def _skill_link(entry: Path) -> str | None:
    """The link a deployed skill `entry` under `.claude/skills/` carries, or None.

    Pre-COR-015: `.claude/skills/<name>` is a directory-symlink to
    `.pkit/skills/<ns>/<name>/`. Post-COR-015: `.claude/skills/<name>/`
    is a real directory containing a `SKILL.md` symlink to the skill's file in
    `.pkit/skills/<ns>/` or in a capability's `skills/` folder, flat
    (`<name>.md`) or folder (`<name>/<name>.md`). Both shapes return the link
    as written; an entry with neither returns None. Where the link leads is
    `_skill_owner`'s question.
    """
    if entry.is_symlink():
        return os.readlink(entry)
    inner = entry / "SKILL.md"
    if entry.is_dir() and inner.is_symlink():
        return os.readlink(inner)
    return None
