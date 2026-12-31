"""pkit CLI entry point.

Phase 1 (foundation) shipped the dispatcher skeleton with `version`.
Phase 2 ports the bash dispatcher's commands one at a time:
PR-D adds `init`; PR-E adds `status`; PR-F adds `new decision`. Phase 3
adds the new COR-004 surface (sync, merge, upgrade, validate,
the rest of new).
"""

from __future__ import annotations

import contextlib
import importlib
import math
import os
import shlex
import sys
from collections.abc import Callable, Generator, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any, NoReturn

import click

# What every start runs in: the root group, how output renders, and where the
# project is. The modules that run the commands load when a command uses them.
from project_kit import __version__, cli_render, router
from project_kit.delegation.commands import delegation
from project_kit.dispatcher import CapabilityDispatchGroup
from project_kit.install import (
    InitTargetReason,
    find_source_kit,
    find_target_root,
    install_kit,
    refuse_if_pkit_present,
    refuse_propagation_into_source,
    resolve_init_target,
    scan_pkit_installs,
    source_checkout_root,
    sync_remedy,
)


class _OnFirstUse:
    """Stands in for a module that runs commands, or for one function of it, and
    imports that module the first time it is used.

    Importing this module declares every command, and every start imports it, so
    a module imported here would load on every start, whatever command runs
    (#2310). A stand-in loads its module only for a command that uses it. Type
    checkers read the imports the stand-ins take the place of.
    """

    __slots__ = ("_module", "_name")

    def __init__(self, module: str, name: str = "") -> None:
        self._module = module
        self._name = name

    def _target(self) -> Any:
        module = importlib.import_module(self._module)
        return getattr(module, self._name) if self._name else module

    def __getattr__(self, attribute: str) -> Any:
        return getattr(self._target(), attribute)

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        return self._target()(*args, **kwargs)


if TYPE_CHECKING:
    from ruamel.yaml.comments import CommentedMap

    from project_kit import (
        acting_account,
        agent_runs,
        default_branch,
        friction_check,
        friction_move,
        friction_prune,
        friction_report,
        friction_repository,
        friction_since,
        friction_write,
        pull_request_landing,
        release_candidate,
        scratchpads,
        session_guard,
        workspace_add,
        workspace_cleanup,
        workspace_remove,
        workspace_statistics,
        workspace_usage,
        worktree_parking,
    )
    from project_kit import recorded_processes as recorded_processes_mod
    from project_kit import refs as refs_mod
    from project_kit import write_categories as write_categories_mod
    from project_kit.agents import stamp_new_agent
    from project_kit.capabilities import CapabilitySource, CollisionFinding, MandatoryUpstream
    from project_kit.changesets import Changeset
    from project_kit.decisions import stamp_decision
    from project_kit.loaded_rules import SetReading
    from project_kit.manifest import CapabilityPin
    from project_kit.merge import run_merge
    from project_kit.migrations import refuse_inside_migration
    from project_kit.process import ProcessEngine
    from project_kit.process_graph import Graph
    from project_kit.release import (
        ReleasePlan,
        apply_release,
        check_changesets,
        check_queue,
        check_raised_ranges,
        check_shareable,
        compute_release,
        lint_release_format,
        merge_release_pr,
        migration_dir_mismatches,
        plan_commit,
        plan_commit_line,
        publish_release_notes,
        refuse_final_release_tag,
        release_summary,
    )
    from project_kit.report import RedactionFinding
    from project_kit.scaffolds import (
        AreaVariant,
        MigrationScope,
        MigrationTier,
        register_kit_shipped_component,
        stamp_adapter,
        stamp_area,
        stamp_capability,
        stamp_migration,
    )
    from project_kit.scratchpads import (
        stamp_new_scratchpad,
        stamp_reported,
        transition_to_done,
        transition_to_dropped,
    )
    from project_kit.status import report_status
    from project_kit.storyboards import ArtifactKind, stamp_new_storyboard
    from project_kit.stranded_migrations import refuse_stranded_scripts
    from project_kit.sync import refuse_version_mismatch, run_sync
    from project_kit.upgrade import (
        capability_move,
        freeze_at_content,
        reconcile_pin,
        refuse_components_bundled_older,
        run_tool_update,
        run_upgrade,
    )
    from project_kit.versioning import (
        PreKind,
        Segment,
        bump_pre,
        bump_version,
        promote_version,
        tag_version,
        unbump_version,
        untag_version,
    )
else:
    acting_account = _OnFirstUse("project_kit.acting_account")
    agent_runs = _OnFirstUse("project_kit.agent_runs")
    default_branch = _OnFirstUse("project_kit.default_branch")
    friction_check = _OnFirstUse("project_kit.friction_check")
    friction_move = _OnFirstUse("project_kit.friction_move")
    friction_prune = _OnFirstUse("project_kit.friction_prune")
    friction_report = _OnFirstUse("project_kit.friction_report")
    friction_repository = _OnFirstUse("project_kit.friction_repository")
    friction_since = _OnFirstUse("project_kit.friction_since")
    friction_write = _OnFirstUse("project_kit.friction_write")
    pull_request_landing = _OnFirstUse("project_kit.pull_request_landing")
    release_candidate = _OnFirstUse("project_kit.release_candidate")
    scratchpads = _OnFirstUse("project_kit.scratchpads")
    session_guard = _OnFirstUse("project_kit.session_guard")
    workspace_add = _OnFirstUse("project_kit.workspace_add")
    workspace_cleanup = _OnFirstUse("project_kit.workspace_cleanup")
    workspace_remove = _OnFirstUse("project_kit.workspace_remove")
    workspace_statistics = _OnFirstUse("project_kit.workspace_statistics")
    workspace_usage = _OnFirstUse("project_kit.workspace_usage")
    worktree_parking = _OnFirstUse("project_kit.worktree_parking")
    refs_mod = _OnFirstUse("project_kit.refs")
    stamp_new_agent = _OnFirstUse("project_kit.agents", "stamp_new_agent")
    stamp_decision = _OnFirstUse("project_kit.decisions", "stamp_decision")
    run_merge = _OnFirstUse("project_kit.merge", "run_merge")
    refuse_inside_migration = _OnFirstUse("project_kit.migrations", "refuse_inside_migration")
    apply_release = _OnFirstUse("project_kit.release", "apply_release")
    check_changesets = _OnFirstUse("project_kit.release", "check_changesets")
    check_queue = _OnFirstUse("project_kit.release", "check_queue")
    check_raised_ranges = _OnFirstUse("project_kit.release", "check_raised_ranges")
    check_shareable = _OnFirstUse("project_kit.release", "check_shareable")
    compute_release = _OnFirstUse("project_kit.release", "compute_release")
    lint_release_format = _OnFirstUse("project_kit.release", "lint_release_format")
    merge_release_pr = _OnFirstUse("project_kit.release", "merge_release_pr")
    migration_dir_mismatches = _OnFirstUse("project_kit.release", "migration_dir_mismatches")
    plan_commit = _OnFirstUse("project_kit.release", "plan_commit")
    plan_commit_line = _OnFirstUse("project_kit.release", "plan_commit_line")
    publish_release_notes = _OnFirstUse("project_kit.release", "publish_release_notes")
    refuse_final_release_tag = _OnFirstUse("project_kit.release", "refuse_final_release_tag")
    release_summary = _OnFirstUse("project_kit.release", "release_summary")
    register_kit_shipped_component = _OnFirstUse(
        "project_kit.scaffolds", "register_kit_shipped_component"
    )
    stamp_adapter = _OnFirstUse("project_kit.scaffolds", "stamp_adapter")
    stamp_area = _OnFirstUse("project_kit.scaffolds", "stamp_area")
    stamp_capability = _OnFirstUse("project_kit.scaffolds", "stamp_capability")
    stamp_migration = _OnFirstUse("project_kit.scaffolds", "stamp_migration")
    stamp_new_scratchpad = _OnFirstUse("project_kit.scratchpads", "stamp_new_scratchpad")
    stamp_reported = _OnFirstUse("project_kit.scratchpads", "stamp_reported")
    transition_to_done = _OnFirstUse("project_kit.scratchpads", "transition_to_done")
    transition_to_dropped = _OnFirstUse("project_kit.scratchpads", "transition_to_dropped")
    report_status = _OnFirstUse("project_kit.status", "report_status")
    stamp_new_storyboard = _OnFirstUse("project_kit.storyboards", "stamp_new_storyboard")
    refuse_stranded_scripts = _OnFirstUse(
        "project_kit.stranded_migrations", "refuse_stranded_scripts"
    )
    refuse_version_mismatch = _OnFirstUse("project_kit.sync", "refuse_version_mismatch")
    run_sync = _OnFirstUse("project_kit.sync", "run_sync")
    capability_move = _OnFirstUse("project_kit.upgrade", "capability_move")
    freeze_at_content = _OnFirstUse("project_kit.upgrade", "freeze_at_content")
    reconcile_pin = _OnFirstUse("project_kit.upgrade", "reconcile_pin")
    refuse_components_bundled_older = _OnFirstUse(
        "project_kit.upgrade", "refuse_components_bundled_older"
    )
    run_tool_update = _OnFirstUse("project_kit.upgrade", "run_tool_update")
    run_upgrade = _OnFirstUse("project_kit.upgrade", "run_upgrade")
    bump_pre = _OnFirstUse("project_kit.versioning", "bump_pre")
    bump_version = _OnFirstUse("project_kit.versioning", "bump_version")
    promote_version = _OnFirstUse("project_kit.versioning", "promote_version")
    tag_version = _OnFirstUse("project_kit.versioning", "tag_version")
    unbump_version = _OnFirstUse("project_kit.versioning", "unbump_version")
    untag_version = _OnFirstUse("project_kit.versioning", "untag_version")


# The values the declarations below show, or a command maps its end to. Declaring
# a command evaluates its options, so a value read from the module that runs the
# command would load that module on every start. Each is written here instead,
# and `tests/test_cli.py` holds it equal to the value its module runs on.

#: The base and head a diff-scoped command reads from the environment
#: (`default_branch.CHECK_BASE_ENV` and `CHECK_HEAD_ENV`).
_CHECK_BASE_ENV = "PKIT_CHECK_BASE"
_CHECK_HEAD_ENV = "PKIT_CHECK_HEAD"

#: An agent run's longest limit and the effort levels it takes
#: (`agent_runs.MAX_LIMIT_SECONDS` and `EFFORT_LEVELS`).
_AGENT_RUN_MAX_LIMIT_SECONDS = 7 * 24 * 60 * 60
_AGENT_RUN_EFFORT_LEVELS: tuple[str, ...] = ("low", "medium", "high", "xhigh", "max")

#: The outcomes a revalidation and a revisit take
#: (`friction_write.OUTCOMES` and `REVISIT_OUTCOMES`).
_REVALIDATION_OUTCOMES: tuple[str, ...] = ("updated", "unchanged")
_REVISIT_OUTCOMES: tuple[str, ...] = ("unchanged", "deferred")

#: How long a wait for the merge queue lasts when no time is given, and what a
#: landing does with a PR queued where the queue would not make its commit
#: (`pull_request_landing.ETA_MARGIN_SECONDS`, `MAX_WAIT_SECONDS`,
#: `wait_limit(None)`, `SHAPE_REFUSE` and `SHAPE_WARN`).
_QUEUE_ETA_MARGIN_SECONDS = 120.0
_QUEUE_MAX_WAIT_SECONDS = 30 * 60.0
_QUEUE_WAIT_DEFAULT = (
    f"as long as the queue estimates plus {_QUEUE_ETA_MARGIN_SECONDS / 60:g} min, "
    f"at most {_QUEUE_MAX_WAIT_SECONDS / 60:g} min"
)
_SHAPE_REFUSE = "refuse"
_SHAPE_WARN = "warn"

#: The flag that confirms a change in another repository than the session's
#: anchor's (`session_guard.CONFIRM_OPTION`).
_CONFIRM_OPTION = "--allow-foreign-repo"


@click.group(cls=CapabilityDispatchGroup, invoke_without_command=True)
@click.version_option(version=__version__, prog_name="pkit")
@click.option(
    "--color",
    type=click.Choice(["auto", "always", "never"]),
    default="auto",
    show_default=True,
    help="Colourize human output: auto (TTY only) | always | never. Honours "
    "NO_COLOR; never load-bearing — plain text carries all structure (ADR-011).",
)
@click.pass_context
def main(ctx: click.Context, color: str) -> None:
    """project-kit CLI.

    Installed capabilities surface their subcommands lazily via the
    `CapabilityDispatchGroup` — namespaces resolve from the backbone
    manifest on every invocation, per [COR-021].
    """
    # The command boundary: resolve the colour decision once per process
    # (ADR-011 §2), so style() never has to sniff a stream it can't see.
    # Mirror the decision onto ctx.color so Click's echo honours it rather than
    # re-deciding (and stripping our SGR) by its own tty sniff.
    ctx.color = cli_render.resolve_color(color)
    # The second environment dimension, resolved the same way (ADR-024 §3): wrap
    # width once at the boundary, so wrap() never sniffs isatty() itself. Piped
    # is always no-wrap regardless of COLUMNS (the deliberate divergence from
    # colour's override precedence).
    cli_render.resolve_width()
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@main.group()
def capabilities() -> None:
    """Manage installed capabilities (per COR-017): list, show, install, uninstall, upgrade.

    Noun-first, consistent with the other resource-domain groups
    (`schemas`, `permissions`, `refs`, `hooks`, `migrations`).
    """


@main.group("agents", invoke_without_command=True)
@click.pass_context
def agents(ctx: click.Context) -> None:
    """Inspect kit-shipped agents + their overlay-category resolution (per COR-013).

    No subcommand: report which agents will deploy vs. be skipped. An agent is
    skipped only when it references a category the project overlay doesn't define
    through a *hard* channel (`owns`/`needs`/`answers`/`reads.paths`/`reads.records`);
    a category referenced *only* via `reads.patterns` is an optional read (ADR-052)
    whose absence never skips — the agent deploys without it, and such undefined
    categories are surfaced in an `Optional` footer state. Each row also shows the
    agent's effective model and effort: the overlay's `overrides.<agent>` value,
    else the front matter's, else `inherit`. An `UNKNOWN OVERRIDES` section warns
    of each `overrides:` entry the deploy ignores, naming its key: a block for an
    agent no source ships, or a category the agent's definition does not reference.
    It names each deployed copy out of date with the overlay, and each overlay path
    an agent reads that matches no file. Deployment itself happens via `pkit sync`;
    configuration is `.pkit/agents/project/overlay.yaml`. No subcommand = `status`.
    """
    if ctx.invoked_subcommand is not None:
        return
    _agents_report()


@agents.command("status")
def agents_status() -> None:
    """The same report as `pkit agents` with no subcommand."""
    _agents_report()


def _agents_report() -> None:
    """Print the `pkit agents` read-view for the project."""
    from project_kit import agents_overlay as ao

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    click.echo(ao.render_status(target_root), nl=False)


@agents.command("reconcile")
@click.option(
    "--write",
    is_flag=True,
    default=False,
    help="Write what the dry run shows, with no prompt: this flag is the confirmation "
    "(COR-049 point 5), save for an agent category. Default: dry-run, show only.",
)
@click.option(
    "--agent-categories",
    "agents_agreed",
    is_flag=True,
    default=False,
    help="With --write: consent to naming the agent the dry run shows for each agent "
    "category, asked at a terminal otherwise. An agent passes it only on the person's word "
    "given for this write.",
)
def agents_reconcile(write: bool, agents_agreed: bool) -> None:
    """Surface referenced-but-undefined overlay categories into overlay.yaml as
    commented stubs (per COR-013). Explicit + idempotent; dry-run by default.

    A category whose conventional directory exists is shown as `category = path`
    with the agents that reach it once recorded. Recording it over a directory
    that already holds documents puts them within those agents' reach, so it takes
    consent (COR-049 point 5): `--write`, given after the dry run, is that
    consent, and nothing is asked. Each recording says which root its path was
    derived from and where to change it.

    A missing overlay is created from the seed first install writes, under
    `--write`, and nothing else is written in that run: the next dry run shows
    each category the seed does not define (ADR-065 point 11).

    An agent category says which agent another agent may start, so `--write` alone
    never names one. With `--write`, a terminal is asked for each that has no value,
    or `--agent-categories` gives the person's word (COR-079 point 8). No agent
    already chosen is moved.
    """
    if agents_agreed and not write:
        raise click.UsageError(
            "--agent-categories goes with --write; without it nothing is written."
        )
    if write:
        refuse_inside_migration("agents reconcile --write")
    from project_kit import agent_appointments
    from project_kit import agents_overlay as ao

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        opening = agent_appointments.fill_missing(target_root, write=write, consented=agents_agreed)
        _added, report = ao.reconcile_overlay(target_root, write=write, opening=opening)
    except FileNotFoundError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(report, nl=False)


@agents.command("adopt")
@click.argument("agent_name", metavar="AGENT")
@click.option(
    "--yes",
    is_flag=True,
    default=False,
    help="Consent without a prompt to recording a category over a directory that already "
    "holds documents. Without it a terminal is asked once; a non-interactive run refuses.",
)
def agents_adopt(agent_name: str, yes: bool) -> None:
    """Create the conventional doc dirs, wire the overlay, and deploy AGENT.

    For each overlay category the agent references that is not yet defined in
    `.pkit/agents/project/overlay.yaml`:

    \b
    1. Creates the conventional default directory if absent (with a seed README
       explaining the directory's purpose); one that exists but holds nothing
       gets the seed README too.
    2. Writes the category into the overlay uncommented with the conventional path.
       An adopter-set value is never overwritten.

    Recording a category over a directory that already holds documents puts them
    within reach of every agent that references it, so it takes consent (COR-049
    point 5): a terminal is asked once for the run, listing each `category = path`
    and the agents that reach it; `--yes` consents without a prompt; a
    non-interactive run without `--yes` refuses, exit 1. Declined or refused, the
    run writes nothing — no directory, no overlay line, no deploy. `pkit agents
    reconcile` shows the change first. A directory the command creates, or one that
    holds nothing, is recorded without asking. Each recording says which root its
    path was derived from and where to change it.

    An optional category (read only through `reads.patterns`) with no conventional
    default is left undefined and reported; the agent deploys without it.

    Then runs the adapter's deploy step so the agent ends up in `.claude/agents/`.

    Idempotent: re-running on an already-adopted agent reports no changes, asks
    nothing, and re-deploys (the deploy step is itself idempotent).
    """
    refuse_inside_migration("agents adopt")
    from project_kit import agents_overlay as ao

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        result = ao.adopt_agent(target_root, agent_name, yes=yes)
    except click.ClickException:
        raise
    except FileNotFoundError as exc:
        raise click.ClickException(str(exc)) from exc

    lines: list[str] = []
    if result.dirs_created:
        lines.append(
            cli_render.style("strong", f"created {len(result.dirs_created)} director(ies):")
        )
        for d in result.dirs_created:
            lines.append(f"  {d}/")
            lines.append("    (seed README.md written explaining the directory's purpose)")
    if result.dirs_seeded:
        lines.append(
            cli_render.style("strong", f"seeded {len(result.dirs_seeded)} empty director(ies):")
        )
        for d in result.dirs_seeded:
            lines.append(f"  {d}/")
            lines.append("    (seed README.md written explaining the directory's purpose)")
    lines.extend(result.notices)
    if result.categories_already_set:
        lines.append(
            cli_render.style(
                "strong",
                f"{len(result.categories_already_set)} categor(ies) already defined (unchanged):",
            )
        )
        for cat in result.categories_already_set:
            lines.append(f"  {cat}")
    if result.categories_optional_unset:
        lines.append(
            cli_render.style(
                "strong",
                f"{len(result.categories_optional_unset)} optional categor(ies) left undefined "
                f"(the agent deploys without them):",
            )
        )
        for cat in result.categories_optional_unset:
            lines.append(f"  {cat}")
        lines.append(
            "  to give the agent your corpus: `pkit agents reconcile --write`, "
            "set real paths in overlay.yaml, then `pkit sync`."
        )
    if not result.dirs_created and not result.categories_wired:
        lines.append(
            cli_render.style(
                "strong",
                f"agent {agent_name!r}: no overlay changes needed."
                if result.categories_optional_unset
                else f"agent {agent_name!r}: overlay already complete — no changes.",
            )
        )
    if result.deployed:
        lines.append("")
        lines.append(cli_render.style("strong", f"agent {agent_name!r} deployed."))
    click.echo("\n".join(lines))


@agents.command("choose")
@click.argument("agent_name", metavar="AGENT")
@click.argument("capability", metavar="CAPABILITY")
def agents_choose(agent_name: str, capability: str) -> None:
    """Record the project's choice of CAPABILITY's definition as AGENT (COR-017).

    Where two or more installed capabilities ship an agent's name, the one the
    project chose is the agent, else the first by name. The choice is kept in
    `.pkit/manifest.yaml` under `agent_choices`, one for each agent's name, and
    replaces one recorded before; uninstalling the capability drops it.

    Refused, with nothing written, where the choice would decide nothing: a
    capability that is not installed, one that ships no agent of that name, and
    one whose definition of it the project skipped. The project's place and
    core's are not chosen, since COR-013 point 8 orders them already: the
    project's wins over every capability's, and core's yields to them. The next
    deploy, at `pkit sync`, deploys the agent the choice names.
    """
    refuse_inside_migration("agents choose")
    from project_kit import agent_definitions
    from project_kit.manifest import AGENT_CHOICES_KEY, record_agent_choice

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if capability in ("project", "core"):
        raise click.ClickException(
            f"{capability} is no capability, and its place is not chosen: the project's "
            "definition wins over every capability's, and core's yields to them "
            "(COR-013 point 8). Name an installed capability that ships the agent."
        )
    records = agent_definitions.records(target_root)
    if records.registry_unreadable is not None:
        raise click.ClickException(
            f"cannot record the choice: {records.registry_unreadable}. Nothing was written."
        )
    if capability not in records.installed:
        raise click.ClickException(
            f"capability {capability!r} is not installed, so a choice of it would decide "
            "nothing. Nothing was written."
        )
    pick = agent_definitions.answer(target_root).picks.get(agent_name)
    place = f"{agent_definitions.CAPABILITY_PLACE}{capability}"
    definition = next(
        (d for d in (pick.definitions if pick is not None else ()) if d.place == place), None
    )
    if definition is None:
        raise click.ClickException(
            f"capability {capability!r} ships no agent named {agent_name!r}, so a choice of "
            "it would decide nothing. Nothing was written."
        )
    if not definition.counts:
        raise click.ClickException(
            f"a choice of capability {capability!r} for agent {agent_name!r} would decide "
            f"nothing: {definition.why_not}. Nothing was written."
        )
    written = record_agent_choice(target_root, agent_name, capability)
    where = f".pkit/manifest.yaml, `{AGENT_CHOICES_KEY}`"
    if written:
        click.echo(f"  recorded     capability {capability}'s {agent_name} is the agent ({where})")
    else:
        click.echo(f"  unchanged    capability {capability}'s {agent_name} is already chosen")
    if pick is not None and any(d.place == "project" for d in pick.definitions):
        click.echo(
            f"  note         the project ships its own {agent_name}, which wins while it does "
            "(COR-013 point 8)"
        )
    if written:
        click.echo("  The next deploy, at `pkit sync`, deploys it.")


@agents.command("appoint")
@click.argument("category", metavar="CATEGORY")
@click.argument("agent_name", metavar="[AGENT]", required=False)
@click.option(
    "--none",
    "nobody",
    is_flag=True,
    default=False,
    help="Choose no agent: write the empty list, so that no agent is started through CATEGORY.",
)
@click.option(
    "--yes",
    is_flag=True,
    default=False,
    help="The person agreed to this choice. An agent passes it only on the person's word given "
    "for this choice in its own conversation with them, never on a broader instruction. "
    "Without it a terminal is asked once; a non-interactive run refuses.",
)
def agents_appoint(category: str, agent_name: str | None, nobody: bool, yes: bool) -> None:
    """Choose AGENT for the agent category CATEGORY, and deploy the agents it changes.

    CATEGORY (`<capability>.<word>`) holds the one agent the project chose among the
    candidates of a capability's agent point. An agent whose grant names it may start
    that agent. `pkit agents candidates CATEGORY` shows who can be chosen.

    Shows the choice now and after, which agent may then start whom, who offers the
    agent and what they declare of it. Then it asks once at a terminal, or takes
    `--yes`; a non-interactive run without it refuses, exit 1. Agreed, it writes the
    choice into `.pkit/agents/project/overlay.yaml` as the project's own and deploys.

    Refused, with nothing written: a category no installed capability declares, and an
    agent that is no candidate, naming why. Where only the harness, or a fault of the
    agent's definition, keeps the deploy from writing the agent into the grant, the
    choice is written and the command says why it has no effect yet.

    \b
    Example: pkit agents appoint product-development.sketcher graphic-sketcher
    Reference: `.pkit/agents/README.md`, "Appointing an agent".
    """
    if (agent_name is None) != nobody:
        raise click.UsageError("give the AGENT to choose, or --none to choose no agent.")
    refuse_inside_migration("agents appoint")
    from project_kit import agent_appointments
    from project_kit import agents_overlay as ao

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    chosen = agent_appointments.appointment(target_root, category, agent_name)
    click.echo("\n".join(agent_appointments.preview(chosen)))
    if chosen.changes:
        agent_appointments.consent(chosen, yes=yes)
        agent_appointments.write(target_root, chosen)
        click.echo(f"  wrote   {category} in {ao.OVERLAY_PATH.as_posix()}")
    else:
        click.echo("  The overlay holds this choice already; nothing to write.")
    for line in agent_appointments.deploy(target_root, chosen.grants.naming(category)):
        click.echo(line)


@agents.command("candidates")
@click.argument("category", metavar="CATEGORY")
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def agents_candidates(category: str, as_json: bool) -> None:
    """Show which agents can fill the agent category CATEGORY (`<capability>.<word>`).

    An agent category is the overlay category that holds the one agent a project
    chose among the candidates of a capability's agent point (COR-079). Shown:
    the point, each candidate with who gives it, the definition vouched for and
    its filler's declaration of the point's promise, the one that stands by
    default, and each name that is no candidate, with why.

    Read-only, and no filler's command runs. It reads the point alone, not which
    agent the overlay names. Exit 0 with the answer, that no capability declares
    CATEGORY among them; 1 outside a project; 2 when CATEGORY is not in the form
    of one. Reference: `.pkit/cli/README.md`, "agents candidates".
    """
    import json

    from project_kit import agent_candidates, agent_points

    if agent_points.category_capability(category) is None:
        raise click.BadParameter(
            f"{category!r} is no agent category: it is a capability's name, a dot, then a "
            "lowercase word, such as `docs.reviewer`.",
            param_hint="CATEGORY",
        )
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    document = agent_candidates.candidates_document(target_root, category)
    if as_json:
        click.echo(json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False))
    else:
        click.echo("\n".join(agent_candidates.lines(document)))


class _AskedToStop(BaseException):
    """`SIGTERM` or `SIGHUP` reached `agents run`. Raised so the run stops its
    runner as an interrupt would, rather than leaving it behind."""

    def __init__(self, signum: int) -> None:
        super().__init__(signum)
        self.signum = signum


@contextlib.contextmanager
def _stops_on_signal() -> Generator[None]:
    """While the block runs, `SIGTERM` and `SIGHUP` raise `_AskedToStop`.

    A caller that ends `agents run` at its own bound, as project-management
    does, asks it to stop with `SIGTERM`. Python would otherwise exit at once,
    and the runner, in a session of its own, would run on. Raised here, the
    signal stops the runner as an interrupt does. The first signal sets both
    to be ignored, so a second one cannot cut short the stop it began. Off
    the main thread no handler can be set, and the block runs without one.

    A project pinned to another backbone version runs this command through the
    router's `uvx`, which a `SIGTERM` to the router does not reach. There the
    runner still ends the harness at the run's limit."""
    import signal

    def asked_to_stop(signum: int, _frame: object) -> None:
        for each in (signal.SIGTERM, signal.SIGHUP):
            signal.signal(each, signal.SIG_IGN)
        raise _AskedToStop(signum)

    previous: dict[int, Any] = {}
    try:
        for signum in (signal.SIGTERM, signal.SIGHUP):
            previous[signum] = signal.signal(signum, asked_to_stop)
    except ValueError:  # not the main thread
        pass
    try:
        yield
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)


@agents.command("run")
@click.argument("agent_name", metavar="AGENT")
@click.option(
    "--folder",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=Path),
    default=None,
    help="The folder an unconfined run runs in. The run takes the person's and the project's "
    "settings there, as a session started in it would. The folder also chooses the runner: "
    "where it is a project's root, the runner that project registers, run from it; else the "
    "runner of the project the command runs in.",
)
@click.option(
    "--local-settings",
    "local_settings",
    is_flag=True,
    default=False,
    help="Unconfined: carry the person's local settings, which their harness keeps for one "
    "checkout out of git, from the project you run the command in into FOLDER. The runner "
    "knows which file holds them. It copies the file only where FOLDER holds nothing at that "
    "path, and refuses the run where a link lies on the way.",
)
@click.option(
    "--commit",
    default=None,
    metavar="SHA",
    help="Confined: the full id of the commit the run's clone is made at.",
)
@click.option(
    "--rules-of",
    "rules_of",
    default=None,
    metavar="CAPABILITY:COMMAND",
    help="Confined: the command whose run rules hold the run.",
)
@click.option(
    "--files-to",
    "files_to",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=Path),
    default=None,
    help="Confined: the folder the run's files are copied to after the run.",
)
@click.option(
    "--clone-at",
    "clone_at",
    default=None,
    metavar="SHA",
    help="In a reviewer's clone: the full id of the commit, the default branch's head, the "
    "clone is made at from the code host. With the other --clone options, for a reviewer "
    "the review command runs in a seat's clone, the project you run the command in.",
)
@click.option(
    "--clone-remote",
    "clone_remote",
    default=None,
    metavar="NAME",
    help="In a reviewer's clone: the name of its one remote, the one the default branch "
    "resolves through.",
)
@click.option(
    "--clone-url",
    "clone_url",
    default=None,
    metavar="URL",
    help="In a reviewer's clone: the address the code host gives for the pull request's base "
    "repository, which the clone fetches from and never pushes to.",
)
@click.option(
    "--clone-default",
    "clone_default",
    default=None,
    metavar="BRANCH",
    help="In a reviewer's clone: the default branch, which the clone fetches.",
)
@click.option(
    "--clone-branch",
    "clone_branches",
    multiple=True,
    metavar="BRANCH",
    help="In a reviewer's clone: a branch the clone fetches besides, such as the change's "
    "base. Repeatable.",
)
@click.option(
    "--clone-head-ref",
    "clone_head_ref",
    default=None,
    metavar="REF",
    help="In a reviewer's clone: the code host's reference for the change's head, such as "
    "refs/pull/<N>/head.",
)
@click.option(
    "--clone-head",
    "clone_head",
    default=None,
    metavar="SHA",
    help="In a reviewer's clone: the full id of the commit --clone-head-ref must resolve to, "
    "the head the review names.",
)
@click.option(
    "--look",
    "looks",
    multiple=True,
    metavar="NAME=FILE",
    help="Looking: a file the agent may open, under the plain name it takes in the run's "
    "folder. Repeatable. The run holds one tool, which opens a file, and that folder.",
)
@click.option(
    "--limit",
    "limit_seconds",
    type=click.IntRange(1, _AGENT_RUN_MAX_LIMIT_SECONDS),
    required=True,
    metavar="SECONDS",
    help="The run's wall-clock limit. At it the runner ends the harness and the processes "
    "still descended from it.",
)
@click.option(
    "--effort",
    type=click.Choice(_AGENT_RUN_EFFORT_LEVELS),
    default=None,
    help="The effort level the agent reasons at. Unset: the agent's own, else the harness default.",
)
@click.option(
    "--lock",
    "lock",
    type=click.IntRange(min=3),
    default=None,
    metavar="DESCRIPTOR",
    help="The lock of the caller's entry in the register of the clone's runs: the number of an "
    "open file descriptor this command inherits, on a regular file. The command holds the lock "
    "until it ends, and passes it to nothing it starts.",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def agents_run(
    agent_name: str,
    folder: Path | None,
    local_settings: bool,
    commit: str | None,
    rules_of: str | None,
    files_to: Path | None,
    clone_at: str | None,
    clone_remote: str | None,
    clone_url: str | None,
    clone_default: str | None,
    clone_branches: tuple[str, ...],
    clone_head_ref: str | None,
    clone_head: str | None,
    looks: tuple[str, ...],
    limit_seconds: int,
    effort: str | None,
    lock: int | None,
    as_json: bool,
) -> None:
    """Run AGENT once, which nobody can answer during its run, on the brief read
    from standard input.

    The one way a command starts an agent (ADR-066 point 1). The backbone
    starts the runner the project's adapter registers in its `commands:` tree
    as `run-agent`. With no adapter's runner, or more than one, the run is
    refused and the refusal names the adapters. Inside an agent run, where
    `PKIT_AGENT_RUN` is set at all, it is refused before anything is read
    (ADR-066 point 8). Inside a command the backbone runs, it is refused too.
    No runner passes a flag that bypasses permissions (ADR-066 point 4).

    \b
    Three forms:
    - Unconfined, with --folder: the runner starts the harness in FOLDER, in
      the mode the settings there, or the harness, choose. With
      --local-settings, it first carries the person's local settings into
      FOLDER from the project the command runs in (ADR-066 point 10).
      In a reviewer's clone, with --clone-at, --clone-remote, --clone-url,
      --clone-default, --clone-head-ref and --clone-head together, and
      --clone-branch where a branch is fetched besides: the run works in a
      clone of its own, made from the code host at the commit and removed
      after the run. The runner gives it the allow, ask and deny rules of the
      settings of the project the command runs in, a seat's clone, and
      carries the person's local settings in from it (ADR-102).
    - Confined, with --commit, --rules-of and --files-to, together: the run
      runs in a fresh clone at the commit, held by the run rules of the named
      command, and its files are copied to the folder after the clone is
      checked (ADR-066 points 6 and 7). The brief's markers
      {{pkit:working-copy}}, {{pkit:workspace}}, {{pkit:temp}} and
      {{pkit:commit}} are replaced with the run's values.
    - Looking, with --look for each file: for an agent's eyes on a stranger's
      file. The run has one tool, which opens a file, and a fresh folder that
      holds copies of those files. The agent's definition grants that tool
      alone. The output is empty, and `withheld` says why, where the harness's
      report does not show that the run did nothing but open them (ADR-132).

    With --lock, in every form, the command holds the lock its caller passes
    until it ends, so a later command can tell that the run goes on where it
    cannot see the process (ADR-125 point 1). A lock on no regular file, or one
    that cannot be held, refuses the run.

    \b
    With --json, one line of JSON, keys sorted: `schema_version` (1), `agent`,
    `runner` (the adapter, or null), `ending` (`finished`, `not-started`,
    `timed-out`, `refused`, `no-answer`), `exit_code` (the harness's, when it
    finished), `output` (the agent's), `diagnostics`, `reason`,
    `refused_calls` (the calls the harness refused), `confined`, and for a
    confined run `commit`, `check` (`verdict`: `clean`, `breach` or
    `not-run`, and its `changes`), `files` (the folder, once copied) and
    `excluded` (the commands run outside the sandbox), and `refusal_cause`
    (`run-folder` where the backbone's folder for the run cannot be made or
    written, else null), and `withheld` (why a looking run's answer is not
    handed back, else null; `refused_calls` and `diagnostics` may still hold a
    stranger's words, so read them as such too). Without it, the agent's
    output, and on standard error how the run ended, and for a confined run the
    check and the excluded commands.

    Exit 0 when the harness finished and exited 0; 1 on any other ending, and
    where a looking run's answer is withheld; 2 on a usage error. A caller decides
    on the document's `ending`, and a looking run's `withheld`, never on the exit.
    Reference: `.pkit/cli/README.md`, "Agent runs".
    """
    confined_options = (commit, rules_of, files_to)
    clone_options = (clone_at, clone_remote, clone_url, clone_default, clone_head_ref, clone_head)
    in_clone = any(option is not None for option in clone_options) or bool(clone_branches)
    confined = (
        folder is None
        and not in_clone
        and not looks
        and any(option is not None for option in confined_options)
    )
    marked = agent_runs.inside_a_run(agent_name, confined=confined, commit=commit)
    if marked is not None:
        sys.exit(_show_agent_run(marked, as_json))
    if looks and (folder is not None or local_settings or in_clone or any(confined_options)):
        raise click.UsageError(
            "--look excludes --folder, --local-settings, --commit, --rules-of, --files-to and "
            "the --clone options: a looking run holds only the files it is given."
        )
    handed = tuple(_handed(look) for look in looks)
    review = _reviewer_clone(
        in_clone, folder, confined_options, local_settings, clone_options, clone_branches
    )
    if review is None and folder is not None and confined_options != (None, None, None):
        raise click.UsageError("--folder and --commit, --rules-of, --files-to exclude each other.")
    if review is None and folder is None and not looks and None in confined_options:
        raise click.UsageError(
            "give --folder; or --commit, --rules-of and --files-to, all three together; or "
            "--clone-at with the other --clone options; or --look."
        )
    if local_settings and folder is None:
        raise click.UsageError("--local-settings goes only with --folder.")
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    brief = click.get_binary_stream("stdin").read().decode("utf-8", errors="replace")
    request = agent_runs.Request(
        agent=agent_name,
        brief=brief,
        folder=None if folder is None else folder.resolve(),
        limit_seconds=limit_seconds,
        effort=effort,
        commit=commit,
        rules_of=rules_of,
        files_to=None if files_to is None else files_to.resolve(),
        local_settings_from=target_root if local_settings else None,
        review=review,
        looks=handed,
        lock=lock,
    )
    problem = request.problem(target_root)
    if problem is not None:
        raise click.UsageError(problem)

    try:
        with _stops_on_signal():
            run = agent_runs.run_agent(target_root, request)
    except _AskedToStop as stopped:
        sys.exit(128 + stopped.signum)
    sys.exit(_show_agent_run(run, as_json))


def _handed(look: str) -> agent_runs.Handed:
    """The file a --look option of `agents run` hands over. Its path is made absolute and
    not resolved, so a file that is itself a link is refused as one. A link among the
    folders above it is followed."""
    name, separator, file = look.partition("=")
    if not (name and separator and file):
        raise click.UsageError(f"--look {look!r} is not NAME=FILE.")
    return agent_runs.Handed(name, Path.cwd() / file)


def _reviewer_clone(
    in_clone: bool,
    folder: Path | None,
    confined_options: tuple[str | Path | None, ...],
    local_settings: bool,
    clone_options: tuple[str | None, ...],
    clone_branches: tuple[str, ...],
) -> agent_runs.ReviewerClone | None:
    """The reviewer's clone `agents run`'s --clone options name, or None where they
    name none. Raises a usage error where they come with another form's options, or
    without one another."""
    if not in_clone:
        return None
    if folder is not None or confined_options != (None, None, None) or local_settings:
        raise click.UsageError(
            "the --clone options exclude --folder, --local-settings, and --commit, "
            "--rules-of, --files-to: a reviewer's clone takes the local settings itself."
        )
    clone_at, remote, url, default, head_ref, head = clone_options
    if (
        clone_at is None
        or remote is None
        or url is None
        or default is None
        or head_ref is None
        or head is None
    ):
        raise click.UsageError(
            "give --clone-at, --clone-remote, --clone-url, --clone-default, --clone-head-ref "
            "and --clone-head together."
        )
    return agent_runs.ReviewerClone(
        commit=clone_at,
        remote=remote,
        url=url,
        default_branch=default,
        branches=clone_branches,
        head_ref=head_ref,
        head=head,
    )


def _show_agent_run(run: agent_runs.AgentRun, as_json: bool) -> int:
    """Show how `run` ended (`agents run`), and return the command's exit status."""
    if as_json:
        click.echo(agent_runs.render_json(run), nl=False)
    else:
        if run.output:
            click.echo(run.output, nl=not run.output.endswith("\n"))
        click.echo(f"agent {run.agent}: {run.described}", err=True)
        if run.check is not None:
            click.echo(f"check: {run.check.verdict}", err=True)
            for change in run.check.changes:
                click.echo(f"  {change}", err=True)
        for command in run.excluded:
            click.echo(f"excluded from the sandbox: {shlex.join(command)}", err=True)
    return 0 if run.succeeded else 1


@agents.command("rules")
@click.argument("rules_of", metavar="CAPABILITY:COMMAND")
@click.option(
    "--agent",
    "agent_name",
    default="",
    metavar="AGENT",
    help="Bring along the session model's denies for AGENT too, as a run of it does.",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def agents_rules(rules_of: str, agent_name: str, as_json: bool) -> None:
    """Show what a confined run of CAPABILITY:COMMAND is allowed and denied (ADR-066 point 5).

    Reads the rules CAPABILITY declares for the runs COMMAND starts, in its
    `permissions/runs.yaml`, fills in the backbone's reading commands and the
    queries other components declare, and projects them through the shared
    decision core, as the run command does for a run, with the session model's
    denies for every agent (and for AGENT, with --agent) brought along. Each
    folder of the run is named by the marker a brief names it with,
    `{{pkit:working-copy}}` or `{{pkit:workspace}}`. Read-only.

    \b
    With --json: `schema_version` (1), `rules_of`, `refused` (why no run
    starts under these rules, or null), `allow` and `deny` (each rule as
    `{"tool"}`, `{"tool", "folder"}` or `{"command": [...]}`), `held` (each
    deny with how it is held: the allow list, a native deny, or both),
    `forms` (the forms a brief names) and `excluded_candidates` (the allowed
    commands whose work starts `uv`, which macOS runs outside the sandbox).

    Exit 0 when the rules project; 1 when a run under them would be refused.
    Reference: `.pkit/cli/README.md`, "Agent runs".
    """
    import json

    from project_kit import run_rules

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    projected = run_rules.view(target_root, rules_of, agent_name)
    if isinstance(projected, str):
        if as_json:
            refusal: dict[str, Any] = {
                "schema_version": 1,
                "rules_of": rules_of,
                "refused": projected,
                "allow": [],
                "deny": [],
                "held": [],
                "forms": [],
                "excluded_candidates": [],
            }
            click.echo(json.dumps(refusal, indent=2, sort_keys=True))
        else:
            click.echo(f"no run starts under the rules of {rules_of}: {projected}", err=True)
        sys.exit(1)
    if as_json:
        document: dict[str, Any] = {
            "schema_version": 1,
            "rules_of": rules_of,
            "refused": None,
            "allow": list(projected.allow),
            "deny": list(projected.deny),
            "held": list(projected.held),
            "forms": list(projected.forms),
            "excluded_candidates": [list(c) for c in projected.excluded_candidates],
        }
        click.echo(json.dumps(document, indent=2, sort_keys=True))
    else:
        click.echo(cli_render.style("title", f"The rules of a run of {rules_of}"))
        click.echo("\nAllowed, and nothing else:")
        for form in projected.forms:
            click.echo(f"  {form}")
        click.echo("\nDenied as native rules:")
        for rule in projected.deny:
            shown = (
                " ".join(rule["command"])
                if "command" in rule
                else f"{rule['tool']}" + (f" in {rule['folder']}" if "folder" in rule else "")
            )
            click.echo(f"  {shown}")
        click.echo("\nHow each deny is held:")
        for held in projected.held:
            click.echo(f"  {held['privilege']}: {held['how']}")
        if projected.excluded_candidates:
            click.echo("\nRun outside the sandbox on macOS, where uv still needs it:")
            for words in projected.excluded_candidates:
                click.echo(f"  {' '.join(words)}")


def _target_kit() -> Path:
    """The `.pkit/` of the project the `version` / `release` commands operate on.

    Resolved from the working directory (`find_target_root`, the same root every
    other command uses), **not** from `find_source_kit()`: that one follows the
    interpreter's own location, so with an editable install it names the checkout
    that owns the virtualenv whatever the cwd — and `release check` run from a git
    worktree would silently diff the main checkout instead (#877). The two roots
    coincide in the common self-host case (running from the checkout itself);
    when they differ, say so once on stderr so the operator knows which tree the
    command is reading and writing. Not an error — a worktree of the same repo is
    a legitimate place to run from.
    """
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    target_kit = target_root / ".pkit"
    if not target_kit.is_dir():
        raise click.ClickException(f"no .pkit/ at {target_root} — not a project-kit project.")
    checkout = source_checkout_root()
    if checkout is not None and checkout != target_root:
        click.echo(
            f"note: operating on {target_root} (working directory), "
            f"not on the checkout that owns this pkit ({checkout}).",
            err=True,
        )
    return target_kit


@main.group("config")
def config() -> None:
    """The backbone configuration file, `.pkit/project/config.yaml` (COR-048).

    Every key is owned by a core record and checked by `pkit validate`; the
    keys are documented in `.pkit/cli/README.md`, "Configuration file".
    """


@config.command("set")
@click.argument("key", metavar="KEY")
@click.argument("value", metavar="VALUE")
@click.option(
    "--yes", is_flag=True, default=False, help="Consent to the write without a prompt (CI)."
)
def config_set(key: str, value: str, yes: bool) -> None:
    """Set one backbone-owned KEY (dotted, e.g. `docs.internal`) to VALUE.

    The key must exist in the configuration schema and hold a single value;
    the reserved `project` block is never written. The result is validated
    before anything is written — an invalid value is refused. Writing needs
    consent (COR-048 point 5): an interactive confirmation, or `--yes`; a
    non-interactive run without `--yes` refuses and names the command to run.
    Setting `docs.internal` also adds the old root's `rule-sets/` to
    `friction.places` where a rule-set file there would go unfound under the
    new root, in the same write and under the same consent (COR-051 point 6).
    It then names each recorded documentation location the old root held and
    the new one does not; each stays where it is (COR-049 point 6).
    """
    from project_kit import backbone_schemas, docs_roots, project_config

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    refusal = project_config.delegation_refusal(key)
    if refusal is not None:
        raise project_config.ConsentRefused(refusal)
    try:
        schema = project_config.load_config_schema(target_root)
    except backbone_schemas.BackboneSchemaMissing as exc:
        raise click.ClickException(
            "this tree ships no backbone configuration schema, so keys cannot be checked; "
            "run `pkit sync` first."
        ) from exc
    resolved = project_config.resolve_key(schema, key)
    typed = project_config.coerce_value(resolved, value)
    refusal = project_config.standing_consent_refusal(resolved, yes=yes)
    if refusal is not None:
        raise project_config.ConsentRefused(refusal)

    def mutate(data: CommentedMap) -> None:
        project_config.set_value(data, resolved, typed)

    rerun = f"pkit config set {shlex.quote(key)} {shlex.quote(value)} --yes"
    try:
        unchanged = not project_config.preview_config(target_root, mutate).changes
    except project_config.RuleSetPlaceUnwritable as exc:
        raise exc.naming(rerun) from None
    if unchanged:
        click.echo(f"{resolved.dotted} is already {typed}; nothing to write.")
        return
    old_internal = docs_roots.resolve_roots(target_root).internal
    # A change of the internal root also declares the old rule-set folder as a
    # place, in the same write and under the same consent (COR-051 point 6).
    change = project_config.apply_config(
        target_root,
        mutate,
        consent=project_config.Consent(yes=yes, rerun=rerun),
        description=f"Set {resolved.dotted} = {typed!r}",
    )
    click.echo(
        f"set {resolved.dotted} = {typed}  ({project_config.PROJECT_CONFIG_RELPATH.as_posix()})"
    )
    if change.kept_rule_sets is not None:
        click.echo(change.kept_rule_sets.notice())
    # What the old internal root held stays there, named so no location is left
    # behind in silence (COR-049 point 6).
    for left in docs_roots.left_behind(target_root, old_internal):
        click.echo(left.notice())
    # The `.pkit/.gitignore` render reads the configuration (the process
    # journal's ignore line, COR-033 point 7): follow the new value now rather
    # than at the next sync, naming each component entry the render now leaves out.
    from project_kit import visibility as vis

    refreshed = vis.refresh_runtime_ignore(target_root)
    if refreshed is not None:
        click.echo(refreshed.report())


@main.group("docs")
def docs() -> None:
    """Documentation roots and the locations derived from them (COR-049).

    The roots are the configuration's `docs` key (`pkit config set
    docs.internal <path>`); `pkit status` shows them and every recorded
    location. Reference: `.pkit/cli/README.md`, "Configuration file".
    """


@docs.command("record-location")
@click.argument("capability", metavar="CAPABILITY")
@click.argument("name", metavar="NAME")
@click.option(
    "--yes",
    is_flag=True,
    default=False,
    help="Accepted, with no effect: the command asks nothing, since running it is the "
    "consent (COR-049 point 5).",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Say what would be recorded, and write nothing.",
)
def docs_record_location(capability: str, name: str, yes: bool, dry_run: bool) -> None:
    """Record where CAPABILITY's documentation location NAME now lies (COR-049 point 5).

    NAME is a location the capability declares in its package metadata
    (`docs.locations`), never a path. Until it is recorded it derives from a
    documentation root; the command writes where it lies now to the
    capability's `project/docs-locations.yaml`, so a later change of root
    moves nothing already written. A location already recorded is never
    overwritten: the command says where it lies and writes nothing. The value
    recorded is the one already in use, so the recording changes nothing that
    reads it: running the command is the consent, and it asks nothing, at a
    terminal or off one. It says what it recorded, which root the value was
    derived from, and where to change it. `--yes` is accepted and has no
    effect; `--dry-run` says what would be recorded and writes nothing. A
    capability's stamping command runs it when it places the first document
    there. Exit 1 when CAPABILITY is not installed or declares no location NAME.
    """
    from project_kit import docs_roots
    from project_kit.friction_discovery import installed_capability_names

    del yes  # accepted for callers that pass it; running the command is the consent
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if capability not in installed_capability_names(target_root):
        raise click.ClickException(f"no capability named {capability!r} is installed.")
    found = docs_roots.capability_location(target_root, capability, name)
    if found is None:
        declared = sorted(docs_roots.capability_subpaths(target_root, capability))
        raise click.ClickException(
            f"{capability} declares no documentation location {name!r} in its "
            f"`docs.locations` (declared: {', '.join(declared) or 'none'})."
        )
    where = found.path.as_posix()
    if found.source is docs_roots.Source.EXPLICIT:
        click.echo(f"{capability} {name} = {where}  (recorded already)")
        return
    recorded_in = docs_roots.capability_locations_relpath(capability).as_posix()
    recording = f"{capability} {name} = {where}  ({recorded_in})"
    if dry_run:
        click.echo(f"would record {recording}")
        click.echo(cli_render.style("strong", "Dry run: nothing written."))
        return
    if docs_roots.record_location(
        target_root, capability, name, found.path, by="pkit docs record-location"
    ):
        click.echo(docs_roots.recording_notice(target_root, capability, name, found.path))


@main.group("repository")
def repository() -> None:
    """Facts about the repository every reader takes from one place (COR-054).

    The default branch is the configuration's `repository` key (`pkit config
    set repository.default-branch <name>`). Reference: `.pkit/cli/README.md`,
    "Configuration file".
    """


@repository.command("base")
@click.option(
    "--base",
    "base_ref",
    metavar="REF",
    default=None,
    help=f"The base to read: REF, instead of ${_CHECK_BASE_ENV}, else the "
    "default branch. A branch name resolves as the default branch does.",
)
@click.option(
    "--head",
    "head_rev",
    metavar="REV",
    default="HEAD",
    show_default=True,
    help="Read where commit REV left the base, instead of HEAD. A REV this clone does not "
    "hold is the base's problem, and nothing is compared.",
)
@click.option(
    "--strict",
    is_flag=True,
    default=False,
    help="Read the default branch in the strict mode: never the local branch, and only "
    "where the configuration at its tip, and the clone's record of the remote's default "
    "branch, name the same branch (COR-054 point 5).",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def repository_base_command(
    base_ref: str | None, head_rev: str, strict: bool, as_json: bool
) -> None:
    """The default branch and the base a comparison reads (COR-054 point 5).

    The default branch: declared (`repository.default-branch`, else `main`)
    and resolved — the remote-tracking reference of its upstream, else
    origin/<name>, and the local branch only when there is no remote; `unborn`
    when it has no commit yet. The base: REF, else $PKIT_CHECK_BASE, else the
    default branch — its commit, where HEAD, or the commit --head names, left
    it and whether it moved on since. With --json, HEAD too: its commit, none
    yet (`unborn`), or why git cannot read it; --head never changes it. A
    data point's filler reads the default branch and HEAD, never the base
    (COR-052 point 6); no base override reaches it, and the default branch's
    problem names no base as a fix. A reader that used a local branch, and a
    declaration read as the default, say so on standard error. Read-only; it
    runs no discovery. It is how a capability's own script reads which commit
    is settled, and where a change left its base, without resolving a branch
    or computing a merge-base itself. With --strict, the default branch is
    read as a reader that must not rest on a branch nobody reviewed reads it,
    as the cleanup reads its standing consents: never the local branch, and
    only where the configuration at the resolved tip declares the same branch
    and the clone's `refs/remotes/<remote>/HEAD`, where it holds one, names
    it too; otherwise its problem names which source named which branch.
    Exit 0 when answered — a branch, base or head that resolves nowhere is an
    answer, with its problem; 2 on a usage error.
    """
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    settled = default_branch.settled(target_root, base_ref, head_rev=head_rev, strict=strict)
    _warn_settled(settled)
    document = settled.as_json()
    if as_json:
        click.echo(default_branch.render_json(document), nl=False)
    else:
        click.echo(default_branch.render_human(document, head_rev=head_rev), nl=False)


def _warn_settled(settled: default_branch.Settled) -> None:
    """What a reader of settled state says about it: a declaration read as the default
    (COR-048 point 4), and a branch read from the local branch (COR-054 point 2)."""
    for warning in settled.warnings:
        click.echo(f"warning: {warning}", err=True)


def _settled_base(
    target_root: Path, base_ref: str | None, *, head_rev: str = "HEAD"
) -> default_branch.Base:
    """The base a diff-scoped command compares with — `base_ref`, else
    `$PKIT_CHECK_BASE`, else the default branch (COR-054 point 3) — with where HEAD,
    or the commit `head_rev` a reader names, left it; the problem, with its fix,
    refuses the run (point 4)."""
    settled = default_branch.settled(target_root, base_ref, head_rev=head_rev)
    found = settled.base
    if found.problem is not None or found.fork is None:
        raise click.ClickException(found.problem or f"the base {found.ref!r} cannot be compared.")
    _warn_settled(settled)
    return found


main.add_command(delegation)


@main.group("workspace")
def workspace() -> None:
    """The agent workspace, `.agent-workspace/` at each checkout's root, where
    agents keep their intermediate files (core rule 16).

    `pkit init` and `pkit sync` create it; `remove` takes files out of it.
    `add` makes a Task's working tree in `.pkit-local/trees/` (ADR-127).
    `usage`, `clean`, `restore`, `pause` and `resume` read and clean up the
    clone's worktrees and workspace entries (ADR-121).
    Reference: `.pkit/cli/README.md`, "Workspace commands".
    """


def _clone_root() -> Path:
    """The checkout the command runs in, which a cleanup command reads the clone from."""
    cwd = Path(os.getcwd())
    root = workspace_usage.checkout_of(cwd)
    if root is None:
        raise click.ClickException("not in a git checkout; nothing was read.")
    return root


def _read_clone(root: Path, names: tuple[str, ...] | None = None) -> workspace_usage.Reading:
    branch = default_branch.resolve(root, standing=True)
    return workspace_usage.read(
        root,
        protected=workspace_cleanup.protected(root),
        default_branch=branch.name if branch.commit else None,
        default_commit=branch.commit,
        default_problem=branch.problem,
        names=names,
    )


@workspace.command("add")
@click.argument("name")
@click.option(
    "--path",
    "path",
    default=None,
    type=click.Path(path_type=Path),
    help="Where to make the tree, in place of `.pkit-local/trees/NAME`.",
)
@click.option("--json", "as_json", is_flag=True, default=False, help="Write a JSON document.")
def workspace_add_command(name: str, path: Path | None, as_json: bool) -> None:
    """Make a Task's working tree, such as `pkit workspace add 412`.

    Clear what the clone's cleanup lets go, fetch the default branch, and make the
    tree at its tip with no branch checked out, in `.pkit-local/trees/NAME` of the
    main checkout, or at `--path`. A cleanup that fails is a warning. Around a bare
    repository it asks for `--path`, and inside a Linux sandbox it refuses. What the
    cleanup says goes to standard error. Exit 0; 1 when refused, with no tree made; 2
    on a usage error.
    """
    import json

    root = _clone_root()
    try:
        where = workspace_add.place(root, name, path.resolve() if path else None, os.environ)
        passage = session_guard.clear(root, confirmed=False)
        if isinstance(passage, session_guard.Refusal):
            raise workspace_add.AddRefused(workspace_add.guard_refusal(passage))
        added = workspace_add.add(root, where, lambda line: click.echo(line, err=True))
    except workspace_add.AddRefused as exc:
        if as_json:
            click.echo(json.dumps({"schema_version": 1, "added": None, "refused": str(exc)}))
            raise SystemExit(1) from None
        raise click.ClickException(f"{str(exc).rstrip('.')}. No tree was made.") from None
    if as_json:
        click.echo(json.dumps(added.as_json(), indent=2, sort_keys=True))
        return
    click.echo(f"made {added.path}, detached at {added.commit[:12]}, the tip of {added.tip_of}")
    if added.registered != name:
        click.echo(f"the cleanup lists it as {added.registered}, the name git gave it")


@workspace.command("usage")
@click.option("--json", "as_json", is_flag=True, default=False, help="Write a JSON document.")
def workspace_usage_command(as_json: bool) -> None:
    """Show what the clone's worktrees and agent workspaces take, largest first,
    and change nothing but the listing and the measurement it records.

    Each worktree with its branch, the branch's state, its size, its age, whether
    its work merged and what keeps it; each workspace entry; each parked copy; the
    total against `cleanup.space-limit`; which kinds are on for the project and
    whether this clone armed or stopped them; when the last unattended run was.
    Exit 0.
    """
    import json

    root = _clone_root()
    reading = _read_clone(root)
    workspace_cleanup.record_listing(reading)
    workspace_cleanup.measure(reading)
    if as_json:
        document = workspace_statistics.usage_document(reading, root)
        document["consents"] = workspace_statistics.consent_lines(root, reading.common)
        click.echo(json.dumps(document, indent=2, sort_keys=True))
        return
    for line in workspace_statistics.usage_lines(reading, root):
        click.echo(line)
    for line in workspace_statistics.consent_lines(root, reading.common):
        click.echo(line)


def _clean_items(tokens: tuple[str, ...]) -> tuple[list[str], dict[str, list[str]]]:
    """The items a `workspace clean` call names and the keeps set aside for each:
    `<item> --set-aside <keep>`, each option binding to the item before it (ADR-121
    point 5)."""
    items: list[str] = []
    aside: dict[str, list[str]] = {}
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == "--set-aside":
            if not items or index + 1 >= len(tokens):
                raise click.UsageError("--set-aside takes a keep and follows the item it is for")
            aside.setdefault(items[-1], []).append(tokens[index + 1])
            index += 2
            continue
        if token.startswith("--set-aside="):
            if not items:
                raise click.UsageError("--set-aside follows the item it is for")
            aside.setdefault(items[-1], []).append(token.split("=", 1)[1])
        elif token.startswith("-"):
            raise click.UsageError(f"no such option: {token}")
        else:
            items.append(token)
        index += 1
    return items, aside


@workspace.command(
    "clean",
    context_settings={"ignore_unknown_options": True, "allow_interspersed_args": True},
)
@click.argument(
    "tokens", nargs=-1, type=click.UNPROCESSED, metavar="[ITEM [--set-aside KEEP]...]..."
)
@click.option(
    "--unattended",
    is_flag=True,
    default=False,
    help="Remove what the kinds that are on for the project cover, with no question.",
)
@click.option(
    "--delete-branch",
    "delete_branches",
    multiple=True,
    metavar="BRANCH",
    help="Delete BRANCH, the branch of a worktree this call removes.",
)
@click.option("--json", "as_json", is_flag=True, default=False, help="Write a JSON document.")
def workspace_clean_command(
    tokens: tuple[str, ...], unattended: bool, delete_branches: tuple[str, ...], as_json: bool
) -> None:
    """Remove the clone's finished and idle worktrees and old workspace entries.

    With no ITEM, print the listing and remove nothing. With ITEMs, remove each,
    named as the latest listing (within 24 hours) named it, every keep holding
    save those named after it with `--set-aside`; a worktree is parked in git
    first, and its branch is kept unless `--delete-branch` names it. With
    `--unattended`, take no item and remove what the kinds that are on cover, by
    `cleanup.standing-consents` as the default branch on the shared remote holds
    it: finished and untouched worktrees unless it turns them off. Past the size
    limit, `cleanup.space-limit` as that branch holds it, worktrees go sooner, the
    folders a tool rebuilds first. It never fails.
    Exit 0; 1 when a named call is refused or an item is kept; 2 on a usage error.
    """
    import json

    root = _clone_root()
    if unattended:
        if tokens or delete_branches:
            raise click.UsageError("--unattended takes no item and no --delete-branch.")
        run = workspace_cleanup.run_unattended(root)
        if as_json:
            click.echo(json.dumps(run.as_json(), indent=2, sort_keys=True))
            return
        for line in [*run.words, run.line(), *run.said, *run.warning]:
            click.echo(line)
        return
    items, aside = _clean_items(tokens)
    if not items:
        if delete_branches:
            raise click.UsageError("--delete-branch takes the worktree it belongs to as an ITEM.")
        reading = _read_clone(root)
        workspace_cleanup.record_listing(reading)
        workspace_cleanup.measure(reading)
        if as_json:
            click.echo(
                json.dumps(
                    workspace_statistics.usage_document(reading, root), indent=2, sort_keys=True
                )
            )
            return
        for line in workspace_statistics.usage_lines(reading, root):
            click.echo(line)
        click.echo("Nothing was removed; name the items to remove.")
        return
    problem = workspace_remove.unsafe_platform()
    if problem is not None:
        raise click.ClickException(problem)
    passage = session_guard.clear(root, confirmed=False)
    if isinstance(passage, session_guard.Refusal):
        raise click.ClickException(workspace_remove.guard_refusal(passage))
    named = workspace_cleanup.run_named(
        root, items, set_aside=aside, delete_branches=delete_branches, clearance=passage
    )
    if as_json:
        click.echo(json.dumps(workspace_cleanup.named_document(named), indent=2, sort_keys=True))
    else:
        for line in named.refused:
            click.echo(f"refused: {line}", err=True)
        for removed in named.removed:
            parked = f", parked at {removed.parked}" if removed.parked else ""
            click.echo(f"removed {removed.item} ({workspace_usage.human(removed.size)}{parked})")
        for branch in named.branches:
            click.echo(f"deleted the branch {branch}")
        for kept in named.kept:
            click.echo(f"kept {kept.item}: {kept.why}", err=True)
    if named.refused or named.kept:
        raise SystemExit(1)


@workspace.command("restore")
@click.argument("name")
@click.option("--at", "at", default=None, metavar="TIME", help="The parked copy's time, as listed.")
@click.option(
    "--path",
    "path",
    default=None,
    type=click.Path(path_type=Path),
    help="Where to recreate the worktree, where its recorded path is taken.",
)
@click.option("--json", "as_json", is_flag=True, default=False, help="Write a JSON document.")
def workspace_restore_command(name: str, at: str | None, path: Path | None, as_json: bool) -> None:
    """Bring back the worktree NAME from its newest parked copy, or the one `--at`
    names, with its staged and unstaged work and its parked runtime files. It
    removes nothing and leaves the parked copy. Exit 0; 1 when refused.
    """
    import json

    root = _clone_root()
    common = workspace_usage.common_dir(root)
    if common is None:
        raise click.ClickException("not in a git repository.")
    target = path.resolve() if path is not None else None
    try:
        restored = worktree_parking.restore(workspace_usage.main_checkout(common), name, at, target)
    except worktree_parking.RestoreRefused as exc:
        if as_json:
            click.echo(json.dumps({"schema_version": 1, "restored": None, "refused": str(exc)}))
            raise SystemExit(1) from None
        raise click.ClickException(str(exc)) from None
    if as_json:
        click.echo(
            json.dumps(
                {"schema_version": 1, "restored": str(restored.path), "said": restored.said},
                indent=2,
                sort_keys=True,
            )
        )
        return
    for line in restored.said:
        click.echo(line)
    click.echo(f"restored {name} at {restored.path}")


def _kinds_argument(kind: str | None) -> list[str]:
    if kind is None:
        return []
    if kind not in workspace_cleanup.KINDS:
        raise click.UsageError(
            f"{kind!r} names no kind; the kinds are {', '.join(workspace_cleanup.KINDS)}."
        )
    return [kind]


@workspace.command("pause")
@click.argument("kind", required=False)
@click.option("--json", "as_json", is_flag=True, default=False, help="Write a JSON document.")
def workspace_pause_command(kind: str | None, as_json: bool) -> None:
    """Stop the unattended cleanup of KIND, or of every kind, in this clone at once.
    Exit 0; 1 where the stop cannot be written.
    """
    import json

    try:
        said = workspace_cleanup.pause(_clone_root(), _kinds_argument(kind))
    except workspace_cleanup.CleanupRefused as exc:
        raise click.ClickException(str(exc)) from None
    if as_json:
        click.echo(json.dumps({"schema_version": 1, "said": said}, sort_keys=True))
        return
    for line in said:
        click.echo(line)


@workspace.command("resume")
@click.argument("kind", required=False)
@click.option("--json", "as_json", is_flag=True, default=False, help="Write a JSON document.")
def workspace_resume_command(kind: str | None, as_json: bool) -> None:
    """Take back a stop of KIND, or of every kind, in this clone, on the person's
    word. Exit 0; 1 where the mark cannot be written.
    """
    import json

    try:
        said = workspace_cleanup.resume(_clone_root(), _kinds_argument(kind))
    except workspace_cleanup.CleanupRefused as exc:
        raise click.ClickException(str(exc)) from None
    if as_json:
        click.echo(json.dumps({"schema_version": 1, "said": said}, sort_keys=True))
        return
    for line in said:
        click.echo(line)


@workspace.command("remove")
@click.argument("paths", nargs=-1, required=True, metavar="PATH...")
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Test every path and say what would be removed; remove nothing.",
)
def workspace_remove_command(paths: tuple[str, ...], dry_run: bool) -> None:
    """Remove each PATH from the agent workspace, a folder with everything in it.

    Each PATH is read as the shell expanded it, against the directory the
    command runs in. Every path is tested before any is removed, and one
    refused path refuses the call: nothing is removed, and each refused path
    is named with why. Refused: a path outside the checkout's own
    `.agent-workspace/`, the folder itself, a last part of `.` or `..`, a path
    at or under a child of the folder named after a registered capability,
    and a path in or holding a nested repository or worktree. A symlink given
    is removed as a link, and a link inside a removed folder is never
    followed. A path inside the folder that names nothing is reported and
    refuses nothing. The root is the checkout the command runs in, and the
    cross-repository guard runs first; it takes no confirmation with the call.
    Exit 0 when every path is gone; 1 when the call is refused or a removal
    stopped partway; 2 on a usage error.
    """
    problem = workspace_remove.unsafe_platform()
    if problem is not None:
        raise click.ClickException(problem)
    cwd = Path(os.getcwd())
    target_root = find_target_root(cwd)
    if target_root is None:
        raise click.ClickException("not in a project tree; nothing was removed.")
    if not cwd.resolve().is_relative_to(target_root):
        raise click.ClickException(
            f"the project root git names, {target_root}, does not hold the directory the "
            "command runs in; nothing was removed."
        )
    passage = session_guard.clear(target_root, confirmed=False, dry_run=dry_run)
    if isinstance(passage, session_guard.Refusal):
        raise click.ClickException(workspace_remove.guard_refusal(passage))
    plan = workspace_remove.plan(paths, cwd=cwd, root=target_root)
    if plan.refused:
        for line in workspace_remove.refusal_lines(plan):
            click.echo(line, err=True)
        raise SystemExit(1)
    if dry_run:
        for line in workspace_remove.plan_lines(plan):
            click.echo(line)
        return
    outcome = workspace_remove.remove(plan, passage)
    said, stopped = workspace_remove.outcome_lines(plan, outcome)
    for line in said:
        click.echo(line)
    for line in stopped:
        click.echo(line, err=True)
    if outcome.stopped:
        raise SystemExit(1)


@main.group("harness")
def harness() -> None:
    """The harness that hosts the methodology (COR-047): what the methodology requires
    of it, and how far the project's adapter says its harness meets that.

    Reference: `.pkit/adapters/README.md`, "Harness requirements".
    """


#: `pkit harness report`'s exit when the requirements or a declaration cannot be
#: read: apart from 1, a report with something unmet, and 2, click's usage error.
HARNESS_UNREADABLE_EXIT = 3


@harness.command("report")
@click.option(
    "--adapter",
    "adapters",
    metavar="NAME",
    multiple=True,
    help="Report for this adapter, instead of each one the manifest registers. Repeatable.",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
@click.pass_context
def harness_report_command(ctx: click.Context, adapters: tuple[str, ...], as_json: bool) -> None:
    """Report the harness requirements the project's harness leaves unmet (COR-047).

    For each adapter the backbone manifest registers, every requirement the core
    declares (`.pkit/schemas/harness-requirements.yaml`) resolves to one of
    `satisfied`, `unsatisfied` or `indeterminate`, with the grade the adapter's
    support declaration (`.pkit/adapters/<name>/harness-support.yaml`) gives and
    whether the pass derived it (`computed`). It reads files only: it never starts
    the harness, needs no network and writes nothing. So it confirms no answer:
    no answer, an answer for no version or for versions it cannot check, and a
    `supported` or `at-cost` answer are `indeterminate`, never `satisfied`; a
    `not-achievable` answer is `unsatisfied`. Exit 0 when nothing is unmet, 1
    when anything is, 3 when the requirements or a declaration cannot be read or
    fail their schema.
    """
    from project_kit import harness_support

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    for name in adapters:
        if not harness_support.is_adapter(target_root, name):
            raise click.BadParameter(
                f"no adapter {name!r} in .pkit/adapters/.", param_hint="--adapter"
            )
    try:
        known = harness_support.requirements(target_root)
        reports = harness_support.report(target_root, list(adapters) if adapters else None)
    except harness_support.SupportError as exc:
        click.echo(f"Error: {exc}", err=True)
        ctx.exit(HARNESS_UNREADABLE_EXIT)
    if as_json:
        click.echo(harness_support.render_json(reports, known), nl=False)
    else:
        click.echo(harness_support.render_human(reports, known), nl=False)
    ctx.exit(1 if harness_support.unmet_count(reports, known) else 0)


@harness.command("session")
@click.option(
    "--reply",
    "replies",
    metavar="ADDRESS",
    multiple=True,
    help="A message's reply address to give in the form of a session's address. Repeatable.",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Write the document as one line of JSON."
)
def harness_session_command(replies: tuple[str, ...], as_json: bool) -> None:
    """The harness session whose shell runs this command, as the adapter declares it.

    Reads the one registered adapter's `session.yaml` as data (ADR-100 point 9),
    and gives the session's process by the name the backbone gives it, only where
    this command descends from it, it runs the program the harness names and it
    is not the first of this command's process space (ADR-125 point 3). Its
    messaging address is given only where it names that process, once a null
    signal finds it here (ADR-103 point 5). Each `--reply` is brought into the
    address's form. Read-only; exit 0 whenever it read, the document saying what
    it found.
    """
    import json
    import os

    from project_kit import harness_session, recorded_processes

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    session = harness_session.read(
        target_root, os.environ, recorded_processes.this_system(), replies=replies
    )
    if as_json:
        click.echo(json.dumps(session.document(), sort_keys=True))
        return
    if not session.found:
        click.echo(f"No harness session found: {session.why}.")
    else:
        click.echo(f"A session of the adapter {session.adapter} runs this command.")
        click.echo(f"  process: {session.process or f'not named ({session.process_why})'}")
        click.echo(f"  messaging address: {session.address or f'none ({session.address_why})'}")
    for reply in session.replies:
        click.echo(f"  reply {reply.given!r}: {reply.address or f'no address ({reply.why})'}")


@main.group("recorded-process")
def recorded_process() -> None:
    """Whether a process a part of the methodology recorded still runs, read in one
    place (ADR-103).

    `read` and `compare` each read a JSON request on standard input. `read`
    answers whether each named process is running, ended, or whether pkit cannot
    tell, and `compare` whether two names name one process. `name` gives the name
    of a process by its id, as `pkit harness session` does of its session's; a name
    is stored and passed whole. `boot` gives the boot this command runs in, for a
    record that stays in the clone. Reference:
    `.pkit/cli/README.md`, "Recorded-process commands".
    """


def _process_reader() -> tuple[recorded_processes_mod.Reader, recorded_processes_mod.System]:
    """This command as one that names and reads processes, and the system it runs on."""
    from project_kit import harness_session, recorded_processes

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    system = recorded_processes.this_system()
    found = harness_session.declaration(target_root)
    return harness_session.reader(target_root, found, os.environ, system), system


def _process_request(run: Callable[[object], dict[str, Any]]) -> dict[str, Any]:
    """Read a JSON request on standard input and answer it with `run`. A request
    it refuses prints no document and exits 1, saying why."""
    import json

    from project_kit import recorded_processes

    text = click.get_text_stream("stdin").read()
    try:
        request: object = json.loads(text)
    except (json.JSONDecodeError, ValueError) as exc:
        raise click.ClickException(f"the request on standard input is no JSON: {exc}") from exc
    try:
        return run(request)
    except recorded_processes.FormError as exc:
        raise click.ClickException(f"refused: {exc}") from exc


@recorded_process.command("name")
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Write the document as one line of JSON."
)
def recorded_process_name(as_json: bool) -> None:
    """Name each process a JSON request gives by its id.

    Reads `{"ids": [<id>, ...]}` on standard input, and gives each its name, as this
    command reads it: its process space, its id and its start time (ADR-103 point 2).
    A process it cannot name, such as one that has exited, gets none, with why. For a
    process the caller started or was told of, so its name can be recorded and read
    later. Exit 1, with no document, on a request it refuses.
    """
    import json

    from project_kit import recorded_processes

    reader, system = _process_reader()
    document = _process_request(lambda r: recorded_processes.name_document(r, reader, system))
    if as_json:
        click.echo(json.dumps(document, sort_keys=True))
        return
    for named in document["names"]:
        click.echo(f"{named['id']}: {named['name'] or 'no name (' + str(named['why']) + ')'}")


@recorded_process.command("read")
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Write the document as one line of JSON."
)
def recorded_process_read(as_json: bool) -> None:
    """Answer whether each process a JSON request names runs.

    Reads `{"names": [<name>, ...]}` on standard input, and answers each
    `running`, `ended` or `cannot-tell`, with the reading that told and why.
    `ended` only where this command could have seen the process, or the
    machine has restarted since (ADR-103 point 3). Exit 1, with no document, on
    a request it refuses.
    """
    import json

    from project_kit import recorded_processes

    reader, system = _process_reader()
    document = _process_request(lambda r: recorded_processes.read_document(r, reader, system))
    if as_json:
        click.echo(json.dumps(document, sort_keys=True))
        return
    for answer in document["answers"]:
        click.echo(f"{answer['state']}: {answer['name']} ({answer['why']})")


@recorded_process.command("compare")
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Write the document as one line of JSON."
)
def recorded_process_compare(as_json: bool) -> None:
    """Answer whether two names name one process.

    Reads `{"pairs": [[<name>, <name>], ...]}` on standard input, and answers each
    pair `one`, `two` or `cannot-tell`. Reads no process. Exit 1, with no
    document, on a request it refuses.
    """
    import json

    from project_kit import recorded_processes

    document = _process_request(recorded_processes.compare_document)
    if as_json:
        click.echo(json.dumps(document, sort_keys=True))
        return
    for pair in document["pairs"]:
        left, right = pair["names"]
        click.echo(f"{pair['answer']}: {left} and {right} ({pair['why']})")


@recorded_process.command("boot")
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Write the document as one line of JSON."
)
def recorded_process_boot(as_json: bool) -> None:
    """Give the boot of the system this command runs in.

    Reads the same inside the harness's sandbox and outside it. A record that
    stays in the clone keeps it whole, and a later command compares it with its
    own (ADR-125 point 2). It is no part of a process's name, and goes on no
    tracker. Exit 0 whenever it answered, the document saying why where the boot
    could not be read.
    """
    import json

    from project_kit import recorded_processes, system_boot

    boot = system_boot.read(recorded_processes.this_system())
    if as_json:
        click.echo(json.dumps(boot.document(), sort_keys=True))
    elif boot.value is None:
        click.echo(f"The boot could not be read: {boot.why}.")
    else:
        click.echo(boot.value)


@main.group("pull-request")
def pull_request() -> None:
    """Landing a pull request on the hosting service — the one merge mechanic.

    Where a pull request's base merges through a merge queue, and where the PR
    stands in it; the repository's squash-commit defaults; the direct squash
    merge, the enqueue, the wait for the queue's merge, taking a PR out of
    the queue, and deleting a merged PR's head branch; and the landing
    sequence, `land`, which composes them but the deletion. Each runs `gh`
    from the working directory; the five that change the service run the
    cross-repository guard first. `--json` writes each document as one line of
    JSON, which is how a capability's script calls it. Reference:
    `.pkit/cli/README.md`, "Pull-request commands".
    """


def _pull_request_json_option(command: Callable[..., None]) -> Callable[..., None]:
    return click.option(
        "--json",
        "as_json",
        is_flag=True,
        default=False,
        help="Write the document as one line of JSON.",
    )(command)


def _allow_foreign_repo_option(command: Callable[..., None]) -> Callable[..., None]:
    return click.option(
        _CONFIRM_OPTION,
        "allow_foreign_repo",
        is_flag=True,
        default=False,
        help="Confirm a change in another repository than the session's anchor's. Without it "
        "the cross-repository guard asks at a terminal, and refuses where there is none "
        "(COR-039).",
    )(command)


def _pull_request_cleared(
    number: int,
    allow_foreign_repo: bool,
    as_json: bool,
    refused: Callable[[session_guard.Refusal], dict[str, Any]] | None = None,
) -> session_guard.Clearance:
    """The cross-repository guard's clearance for a change from the working
    directory; a refusal is written — no request made — and exits 1.
    `refused` is the subcommand's document of a refusal; a request's
    (`pull_request_landing.refusal_document`) by default."""
    passage = session_guard.clear(Path.cwd(), confirmed=allow_foreign_repo)
    if isinstance(passage, session_guard.Refusal):
        if as_json:
            document = (
                refused(passage)
                if refused is not None
                else pull_request_landing.refusal_document(number, passage)
            )
            click.echo(pull_request_landing.render_json(document))
        else:
            click.echo(f"error: {passage.reason} Nothing was asked of GitHub.", err=True)
        raise SystemExit(1)
    return passage


def _cleared_at_entry(
    directory: Path, allow_foreign_repo: bool, *, unchanged: str, dry_run: bool = False
) -> session_guard.Clearance:
    """The cross-repository guard's clearance for a command that changes the
    hosting service from `directory`, run once at its entry, before anything
    is read from the service or sent to it (ADR-061 point 6). A refusal exits
    1 with the guard's reason and `unchanged`, which says what was not done."""
    passage = session_guard.clear(directory, confirmed=allow_foreign_repo, dry_run=dry_run)
    if isinstance(passage, session_guard.Refusal):
        raise click.ClickException(f"{passage.reason} {unchanged}")
    return passage


def _say_outcome(
    number: int,
    outcome: pull_request_landing.Outcome,
    clearance: session_guard.Clearance,
    as_json: bool,
    done: str,
) -> None:
    """Write a request's outcome — `done` when accepted — and exit 1 when it
    was not, or whether it was is not known (unconfirmed): that one names the
    reading that tells."""
    if as_json:
        document = pull_request_landing.outcome_document(number, outcome, clearance)
        click.echo(pull_request_landing.render_json(document))
    elif outcome.accepted:
        click.echo(done)
    elif outcome.accepted is None:
        click.echo(
            f"error: {outcome.reason}. Read where PR #{number} stands: "
            f"`pkit pull-request read {number}`.",
            err=True,
        )
    else:
        click.echo(f"error: {outcome.reason or 'gh refused it'}", err=True)
    if not outcome.accepted:
        raise SystemExit(1)


@pull_request.command("read")
@click.argument("number", type=int)
@_pull_request_json_option
def pull_request_read(number: int, as_json: bool) -> None:
    """Whether PR NUMBER's base merges through a queue, and where the PR stands.

    Read-only. Exit 0 when read; 1 when GitHub could not be read, with why.
    """
    document = pull_request_landing.reading_document(number)
    reading = document["reading"]
    if as_json:
        click.echo(pull_request_landing.render_json(document))
    elif reading is not None:
        if reading["has_queue"]:
            method = str(reading["merge_method"] or "an unreported method").lower()
            base = f"merges through a queue, by {method}"
        else:
            base = "merges directly"
        click.echo(f"PR #{number}: {reading['description']}\nBase: {base}")
    else:
        click.echo(f"error: PR #{number} could not be read: {document['unreadable']}", err=True)
    if reading is None:
        raise SystemExit(1)


@pull_request.command("squash-defaults")
@_pull_request_json_option
def pull_request_squash_defaults(as_json: bool) -> None:
    """The repository's default squash-commit title and message.

    A merge queue composes its squash commit from these. Read-only. Exit 0
    when read; 1 when they could not be read, with why.
    """
    document = pull_request_landing.squash_defaults_document()
    if as_json:
        click.echo(pull_request_landing.render_json(document))
    elif document["unreadable"] is None:
        click.echo(f"Squash commit: title {document['title']}, message {document['message']}")
    else:
        click.echo(f"error: {document['unreadable']}", err=True)
    if document["unreadable"] is not None:
        raise SystemExit(1)


@pull_request.command("merge")
@click.argument("number", type=int)
@click.option("--subject", required=True, help="The squash commit's subject: the PR title.")
@click.option("--head", "head_oid", default="", metavar="SHA", help="Merge only at this head.")
@click.option("--admin", is_flag=True, default=False, help="Merge around branch protection.")
@_allow_foreign_repo_option
@_pull_request_json_option
def pull_request_merge(
    number: int, subject: str, head_oid: str, admin: bool, allow_foreign_repo: bool, as_json: bool
) -> None:
    """Squash-merge PR NUMBER directly, with SUBJECT as the commit's subject.

    Accepted is not proof of a merge: on a base that requires a queue, gh
    enqueues instead — `pull-request read` says which. Never deletes the head
    branch. The cross-repository guard runs first. A merge that gets no
    usable answer is settled by reading: made once the PR reads merged or
    queued; not seen made once two readings, the second 40 s or more after
    it was sent, find neither; unconfirmed when the PR cannot be read. Exit
    0 when made; 1 otherwise — refused, with gh's reason or the guard's, not
    seen made, or unconfirmed.
    """
    clearance = _pull_request_cleared(number, allow_foreign_repo, as_json)
    outcome = pull_request_landing.squash_merge(
        number,
        subject=subject,
        cwd=clearance.directory,
        clearance=clearance,
        head_oid=head_oid,
        admin=admin,
    )
    _say_outcome(
        number, outcome, clearance, as_json, _made(outcome, f"the squash merge of PR #{number}")
    )


def _made(outcome: pull_request_landing.Outcome, request: str) -> str:
    """What a person is told of an accepted merge or enqueue: gh accepted it,
    or it got no answer and a reading since shows it made."""
    if outcome.exit_code is None:
        return f"{request} got no answer, and a reading since shows it made"
    return f"gh accepted {request}"


@pull_request.command("enqueue")
@click.argument("number", type=int)
@click.option("--head", "head_oid", default="", metavar="SHA", help="Enqueue only this head.")
@_allow_foreign_repo_option
@_pull_request_json_option
def pull_request_enqueue(
    number: int, head_oid: str, allow_foreign_repo: bool, as_json: bool
) -> None:
    """Hand PR NUMBER to its base's merge queue; the queue makes the merge.

    The queue squashes by its own method, with a commit composed from the
    repository's squash-commit defaults. The cross-repository guard runs
    first. An enqueue that gets no usable answer is settled by reading, as a
    merge is. Exit 0 once GitHub took it in; 1 otherwise — refused, with gh's
    reason or the guard's, not seen made, or unconfirmed.
    """
    clearance = _pull_request_cleared(number, allow_foreign_repo, as_json)
    outcome = pull_request_landing.enqueue(
        number, cwd=clearance.directory, clearance=clearance, head_oid=head_oid
    )
    done = (
        f"enqueued PR #{number}"
        if outcome.exit_code is not None
        else _made(outcome, f"the enqueue of PR #{number}")
    )
    _say_outcome(number, outcome, clearance, as_json, done)


@pull_request.command("dequeue")
@click.argument("number", type=int)
@_allow_foreign_repo_option
@_pull_request_json_option
def pull_request_dequeue(number: int, allow_foreign_repo: bool, as_json: bool) -> None:
    """Take PR NUMBER out of its base's merge queue, and confirm it is out.

    The cross-repository guard runs first. Out of the queue rests on two
    readings running, answered or not. A dequeue that gets no usable answer
    and is not seen made is sent once more. Exit 0 once two readings running
    show it neither queued nor merged; 1 otherwise — refused, merged, still
    queued after the service accepted it, not seen made, or unconfirmed.
    """
    clearance = _pull_request_cleared(number, allow_foreign_repo, as_json)
    outcome = pull_request_landing.dequeue(number, cwd=clearance.directory, clearance=clearance)
    _say_outcome(number, outcome, clearance, as_json, f"PR #{number} is out of the merge queue")


@pull_request.command("delete-branch")
@click.argument("number", type=int)
@click.option(
    "--expect",
    required=True,
    metavar="SHA",
    help="The head the PR merged at, in full (40 or 64 hexadecimal characters): the branch is "
    "deleted only while its tip is it.",
)
@_allow_foreign_repo_option
@_pull_request_json_option
def pull_request_delete_branch(
    number: int, expect: str, allow_foreign_repo: bool, as_json: bool
) -> None:
    """Delete merged PR NUMBER's head branch on the service, only at SHA.

    Refused unless the PR has merged, its head is in this repository, not a
    fork, and SHA is the head it merged at. The branch is deleted only while
    its tip is SHA and no other open PR uses it as its head or its base, in
    one compare-and-delete request; otherwise it is kept, and said why, or
    found gone. The cross-repository guard runs first. Exit 0 when deleted,
    kept or gone; 1 when refused, or when whether it was deleted is not
    known (unconfirmed); 2 when SHA is not a full commit id. Where the PR
    reads merged at SHA, the clone records SHA as `refs/pkit/merged/<branch>`,
    whatever becomes of the branch, so its cleanup can tell the branch's
    worktree finished; a record git refuses is a warning (ADR-121 point 2).
    """
    expected = pull_request_landing.full_object_id(expect)
    if not expected:
        raise click.BadParameter(
            f"{expect!r} is not a full commit id (40 or 64 hexadecimal characters)",
            param_hint="--expect",
        )
    clearance = _pull_request_cleared(
        number,
        allow_foreign_repo,
        as_json,
        refused=lambda refusal: pull_request_landing.deletion_refusal_document(
            number, expected, refusal
        ),
    )
    deletion = pull_request_landing.delete_branch(
        number, expect=expected, cwd=clearance.directory, clearance=clearance
    )
    if as_json:
        document = pull_request_landing.deletion_document(number, expected, deletion, clearance)
        click.echo(pull_request_landing.render_json(document))
    elif deletion.outcome == pull_request_landing.REFUSED:
        click.echo(f"error: {deletion.describe()}. Nothing was deleted.", err=True)
    elif deletion.outcome == pull_request_landing.UNCONFIRMED:
        click.echo(
            f"error: {deletion.describe()}. Run the command again: it reads the branch first.",
            err=True,
        )
    else:
        click.echo(f"PR #{number}: {deletion.describe()}")
    if deletion.record_warning and not as_json:
        click.echo(
            f"warning: the merged head was not recorded in this clone ({deletion.record_warning}); "
            "its worktree waits as one with no record (ADR-121 point 2).",
            err=True,
        )
    if deletion.outcome in (pull_request_landing.REFUSED, pull_request_landing.UNCONFIRMED):
        raise SystemExit(1)


@pull_request.command("wait")
@click.argument("number", type=int)
@click.option(
    "--head",
    "head_oid",
    default="",
    metavar="SHA",
    help="The head that was checked: a reading at another ends the wait.",
)
@click.option(
    "--seconds",
    type=click.FloatRange(min=0),
    default=None,
    help="How long to wait; 0 reads once. Default: as long as the queue estimates, "
    f"plus {_QUEUE_ETA_MARGIN_SECONDS / 60:g} min, at most "
    f"{_QUEUE_MAX_WAIT_SECONDS / 60:g} min.",
)
@_pull_request_json_option
def pull_request_wait(number: int, head_oid: str, seconds: float | None, as_json: bool) -> None:
    """Wait for the merge queue to merge PR NUMBER.

    Writes each reading that changes, then how the wait ended. The PR is
    declared out of the queue only on two readings running. Exit 0 when it
    merged; 4 when the time ran out with it still queued; 3 when it left the
    queue unmerged or its head moved; 1 when GitHub could not be read.
    """
    if seconds is not None and not math.isfinite(seconds):
        raise click.BadParameter("not a number of seconds", param_hint="--seconds")

    def report(reading: pull_request_landing.Reading) -> None:
        if as_json:
            document = pull_request_landing.wait_reading_document(number, reading)
            click.echo(pull_request_landing.render_json(document))
        else:
            click.echo(f"PR #{number} {reading.describe()}")

    try:
        wait = pull_request_landing.wait_for_merge(
            number, timeout_seconds=seconds, on_change=report, head_oid=head_oid
        )
    except pull_request_landing.Unreadable as exc:
        if as_json:
            document = pull_request_landing.wait_end_document(number, None, str(exc))
            click.echo(pull_request_landing.render_json(document))
        else:
            click.echo(f"error: PR #{number} could not be read: {exc}", err=True)
        raise SystemExit(1) from None
    if as_json:
        click.echo(
            pull_request_landing.render_json(pull_request_landing.wait_end_document(number, wait))
        )
    else:
        click.echo(f"ended: {wait.ended}")
    if wait.ended != pull_request_landing.MERGED:
        raise SystemExit(4 if wait.ended == pull_request_landing.STILL_QUEUED else 3)


#: `pull-request land`'s exit by how the landing ended: for a person at a
#: terminal only — no caller decides on it; callers read the end document. Its
#: keys are the landing's ends (`pull_request_landing.END_*`), written out as the
#: values at the top of this module are.
_LAND_EXITS: Mapping[str, int] = {
    "merged": 0,
    "merged-at-another-head": 0,
    "planned": 0,
    "queued": 4,
    "unconfirmed": 4,
    "head-moved": 3,
    "dropped": 3,
    "not-merged": 3,
}


@pull_request.command("land")
@click.argument("number", type=int)
@click.option(
    "--head",
    "head_oid",
    required=True,
    metavar="SHA",
    help="The head the caller's gates checked, in full (40 or 64 hexadecimal characters): every "
    "request is pinned to it, and a reading at another head ends the landing.",
)
@click.option("--subject", required=True, help="The squash commit's subject: the PR title.")
@click.option(
    "--seconds",
    type=click.FloatRange(min=0),
    default=None,
    help=f"How long to wait for the queue's merge; 0 reads once. Default: {_QUEUE_WAIT_DEFAULT}.",
)
@click.option(
    "--allow-dropped-head",
    is_flag=True,
    default=False,
    help="Enqueue a head the merge queue already dropped. Without it, such a head is refused.",
)
@click.option(
    "--admin",
    is_flag=True,
    default=False,
    help="Merge around branch protection, on a base without a merge queue; refused on a base "
    "with one.",
)
@click.option(
    "--direct-only",
    is_flag=True,
    default=False,
    help="Refuse a base that merges through a merge queue.",
)
@click.option(
    "--queued-bad-shape",
    type=click.Choice([_SHAPE_REFUSE, _SHAPE_WARN]),
    default=_SHAPE_REFUSE,
    show_default=True,
    help="A PR already in a queue that would not make its squash commit: refuse, leaving it "
    "queued, or wait for it with a warning.",
)
@click.option(
    "--no-request",
    is_flag=True,
    default=False,
    help="Send no merge and no enqueue: a PR queued at SHA is waited for, one queued at another "
    "head is still taken out, and one a merge or an enqueue would land is refused.",
)
@click.option(
    "--first-in-queue",
    is_flag=True,
    default=False,
    help="Enqueue only first in the queue: an enqueue behind another pull request is refused, "
    "so none queued before the request lands ahead of this one.",
)
@_allow_foreign_repo_option
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Read and judge, request nothing and never ask: end planned, saying what it would do.",
)
@_pull_request_json_option
def pull_request_land(
    number: int,
    head_oid: str,
    subject: str,
    seconds: float | None,
    allow_dropped_head: bool,
    admin: bool,
    direct_only: bool,
    queued_bad_shape: str,
    no_request: bool,
    first_in_queue: bool,
    allow_foreign_repo: bool,
    dry_run: bool,
    as_json: bool,
) -> None:
    """Land PR NUMBER at SHA: the landing sequence, in one command.

    The cross-repository guard runs once, at the entry. Then one reading;
    the options applied to it; the direct squash merge, with SUBJECT, or the
    enqueue, each pinned to SHA, the direct merge carrying the PR's body as
    the reading just before it read it; the wait for the merge; and, where a reading
    finds another head, the PR taken out of the queue. Never deletes a
    branch. Writes each event while the output takes them — a reading,
    `requesting` before each request is sent, `requested` once it is
    settled — and one end document saying how the landing ended. A write
    that fails before any request stops the landing, nothing sent; after a
    `requesting` is out, it stops the writing and not the landing, which may
    then send a dequeue no line names: a reader left with no end reads the
    PR. Exit 0 when merged or planned; 4 when queued or unconfirmed; 3 when
    the head moved, or the PR left the queue or was not merged; 1 otherwise;
    2 when SHA is not a full commit id. A caller reads the end document,
    never the exit.
    """
    expected = pull_request_landing.full_object_id(head_oid)
    if not expected:
        raise click.BadParameter(
            f"{head_oid!r} is not a full commit id (40 or 64 hexadecimal characters)",
            param_hint="--head",
        )
    if seconds is not None and not math.isfinite(seconds):
        raise click.BadParameter("not a number of seconds", param_hint="--seconds")
    options = pull_request_landing.LandOptions(
        seconds=seconds,
        allow_dropped_head=allow_dropped_head,
        admin=admin,
        direct_only=direct_only,
        queued_bad_shape=queued_bad_shape,
        no_request=no_request,
        first_in_queue=first_in_queue,
    )

    closed = False

    def written(document: dict[str, Any]) -> None:
        """Write one document. A write that fails closes the output — nothing
        more is written — and is raised for the landing to judge: before any
        request it ends the landing, nothing sent; after one, the landing
        goes on unwritten (`pull_request_landing.land`)."""
        nonlocal closed
        if closed:
            return
        try:
            if as_json:
                click.echo(pull_request_landing.render_json(document))
            else:
                _say_landing_event(document)
        except (OSError, ValueError):
            closed = True
            _quiet_standard_output()
            raise

    passage = session_guard.clear(Path.cwd(), confirmed=allow_foreign_repo, dry_run=dry_run)
    if isinstance(passage, session_guard.Refusal):
        landing = pull_request_landing.refused_by_the_guard(
            number, head=expected, refusal=passage, options=options, dry_run=dry_run
        )
    else:
        landing = pull_request_landing.land(
            number,
            head=expected,
            subject=subject,
            cwd=passage.directory,
            clearance=passage,
            options=options,
            dry_run=dry_run,
            on_event=written,
        )
    # Its output closed, the end goes unwritten; the exit still says how it ended.
    with contextlib.suppress(OSError, ValueError):
        written(landing.as_json())
    code = _LAND_EXITS.get(landing.ended, 1)
    if code:
        raise SystemExit(code)


def _quiet_standard_output() -> None:
    """Point the process's standard output at the null device once a write
    to it failed, so the interpreter's last flush does not fail again and
    turn the exit into its own. A stream put in its place — a test runner's
    — is left as it is."""
    if sys.stdout is not sys.__stdout__:
        return
    with contextlib.suppress(OSError, ValueError):
        null = os.open(os.devnull, os.O_WRONLY)
        os.dup2(null, sys.stdout.fileno())
        os.close(null)


def _say_landing_event(document: Mapping[str, Any]) -> None:
    """One event of a landing, as a person reads it: a reading, a request sent
    and what it came to, and how the landing ended — its warnings on standard
    error."""
    number = document["pull_request"]
    event = document["event"]
    if event == "reading":
        click.echo(f"PR #{number} {document['reading']['description']}")
    elif event == "requesting":
        pinned = f" at {document['head'][:7]}" if document["head"] else ""
        again = " once more" if document["attempt"] > 1 else ""
        click.echo(f"sending the {document['request']} of PR #{number}{pinned}{again}")
    elif event == "requested":
        click.echo(f"the {document['request']} of PR #{number}: {_came_to(document)}")
    else:
        _say_landing_end(document)


def _came_to(outcome: Mapping[str, Any]) -> str:
    """What a request came to, as a phrase."""
    if outcome["accepted"]:
        return "made"
    if outcome["accepted"] is None:
        return f"whether it was made is not known: {outcome['reason']}"
    return f"not accepted: {outcome['reason'] or 'refused'}"


def _say_landing_end(document: Mapping[str, Any]) -> None:
    """How a landing ended, as a person reads it."""
    line = f"PR #{document['pull_request']}: {document['ended']}"
    if document["reason_kind"]:
        line += f" ({document['reason_kind']})"
    if document["would"]:
        line += f" — would {document['would']}"
    if document["reason"]:
        line += f": {document['reason']}"
    click.echo(line)
    if document["dequeue"] is not None:
        click.echo(f"  taking it out of the merge queue: {_came_to(document['dequeue'])}")
    for warning in document["warnings"]:
        click.echo(f"[warn] {warning['reason']}", err=True)


def _graph_format_options(command: Callable[..., None]) -> Callable[..., None]:
    """The output options both graph commands share (`process graph`, `connections
    graph`): the adjacency view by default, or one of three other formats."""
    options = [
        click.option(
            "--flow",
            "fmt_flow",
            is_flag=True,
            default=False,
            help="ASCII downstream pipeline (work-flows-this-way) instead of the adjacency view.",
        ),
        click.option(
            "--mermaid",
            "fmt_mermaid",
            is_flag=True,
            default=False,
            help="Emit a mermaid flowchart (derived = thick ==>, declared-pull = -->, "
            "push = -.->, resolved = --o).",
        ),
        click.option(
            "--json",
            "fmt_json",
            is_flag=True,
            default=False,
            help="Emit the byte-stable machine form {nodes, edges, skipped} (no styling; "
            "deterministic order).",
        ),
        click.option(
            "--verbose",
            is_flag=True,
            default=False,
            help="Show each edge's `why` (default omits it).",
        ),
    ]
    for option in reversed(options):
        command = option(command)
    return command


def _refuse_several_formats(fmt_flow: bool, fmt_mermaid: bool, fmt_json: bool) -> None:
    if sum([fmt_flow, fmt_mermaid, fmt_json]) > 1:
        raise click.ClickException(
            "choose at most one of --flow / --mermaid / --json (the default is the adjacency view)."
        )


def _echo_graph(
    graph: Graph,
    *,
    fmt_flow: bool,
    fmt_mermaid: bool,
    fmt_json: bool,
    verbose: bool,
    title: str | None = None,
    flow_title: str | None = None,
    empty: str | None = None,
) -> None:
    """Render a graph in the chosen format, through the one set of renderers
    (`process_graph`); the titles default to the process graph's."""
    from project_kit import process_graph as pg

    if fmt_json:
        click.echo(pg.render_json(graph), nl=False)
    elif fmt_mermaid:
        click.echo(pg.render_mermaid(graph), nl=False)
    elif fmt_flow:
        click.echo(
            pg.render_flow(graph, verbose=verbose, title=flow_title or pg.PROCESS_FLOW_TITLE),
            nl=False,
        )
    else:
        click.echo(
            pg.render_adjacency(
                graph,
                verbose=verbose,
                title=title or pg.PROCESS_TITLE,
                empty=empty or pg.PROCESS_EMPTY,
            ),
            nl=False,
        )


# --- the acting account (per ADR-094) ----------------------------------


@main.group("account")
def account() -> None:
    """The account on the hosting service the credential acts as, and the one
    spelling accounts are compared in (ADR-094).

    `read` asks GitHub, through `gh`, which account the credential acts as.
    `spell` and `compare` read a JSON request on standard input and ask GitHub
    nothing. `--json` writes each document as one line of JSON, which is how a
    capability's script calls them; without it, each prints lines for people.
    Reference: `.pkit/cli/README.md`, "Account commands".
    """


def _account_json_option(command: Callable[..., None]) -> Callable[..., None]:
    return click.option(
        "--json",
        "as_json",
        is_flag=True,
        default=False,
        help="Write the document as one line of JSON.",
    )(command)


@account.command("read")
@_account_json_option
def account_read(as_json: bool) -> None:
    """Which account the credential acts as, as GitHub answers it.

    Names an account only from GitHub's answer, a user's by its login and a
    bot's with its `[bot]` suffix; otherwise says why it names none. Read-only.
    Exit 0 whenever it read; the document says what it found.
    """
    import json

    reading = acting_account.read()
    if as_json:
        click.echo(json.dumps(reading.document(), sort_keys=True))
    elif reading.named:
        click.echo(f"The credential acts as {acting_account.kind_phrase(reading)}.")
    elif reading.unnamed:
        click.echo(
            "The credential names no user's account, and pkit cannot name the account it "
            f"acts as: {reading.because()}."
        )
    else:
        click.echo(f"pkit cannot tell which account is acting: {reading.because()}.")


def _account_request(run: Callable[[object], dict[str, Any]]) -> dict[str, Any]:
    """Read a JSON request on standard input and answer it with `run`. A request
    it refuses prints no document and exits 1, saying why."""
    import json

    text = click.get_text_stream("stdin").read()
    try:
        request: object = json.loads(text)
    except (json.JSONDecodeError, ValueError) as exc:
        raise click.ClickException(f"the request on standard input is no JSON: {exc}") from exc
    try:
        return run(request)
    except acting_account.FormError as exc:
        raise click.ClickException(f"refused: {exc}") from exc


def _spelled_line(account: Mapping[str, Any]) -> str:
    """One account of a spell or compare document, for people."""
    if account["account"] is None:
        return f"{account['login']!r}: no spelling ({account['reason']})"
    return f"{account['login']!r}: {account['account']} ({account['kind']})"


@account.command("spell")
@_account_json_option
def account_spell(as_json: bool) -> None:
    """Put each account a JSON request names into the one spelling.

    Reads `{"accounts": [<account>, ...]}` on standard input, each account an
    object with its `form` and `login`. Asks GitHub nothing. Exit 1, with no
    document, on a request it refuses, a form it does not know among it.
    """
    import json

    document = _account_request(acting_account.spell_document)
    if as_json:
        click.echo(json.dumps(document, sort_keys=True))
        return
    for spelled in document["accounts"]:
        click.echo(_spelled_line(spelled))


@account.command("compare")
@_account_json_option
def account_compare(as_json: bool) -> None:
    """Answer whether accounts are one, two, or cannot be told apart.

    Reads `{"pairs": [[<account>, <account>], ...], "folds": [{"account":
    <account>, "among": [<account>, ...]}, ...]}` on standard input. Asks
    GitHub nothing. Exit 1, with no document, on a request it refuses.
    """
    import json

    document = _account_request(acting_account.compare_document)
    if as_json:
        click.echo(json.dumps(document, sort_keys=True))
        return
    for pair in document["pairs"]:
        left, right = pair["accounts"]
        click.echo(f"{pair['answer']}: {left['login']!r} and {right['login']!r}")
    for question in document["folds"]:
        among = ", ".join(repr(entry["account"]["login"]) for entry in question["among"])
        click.echo(f"{question['answer']}: {question['account']['login']!r} among {among}")


@main.group("connections")
def connections_group() -> None:
    """Connection points (COR-053): the one wiring graph, the provider selection, and
    one data point as it resolves.

    The wiring the installed packages and the configuration resolve to is
    reported by `pkit validate` (its `connections` member) and shown by `pkit
    status` (its Connections section). Reference: `.pkit/cli/README.md`,
    "Connections commands".
    """


@connections_group.command("graph")
@_graph_format_options
@click.option(
    "--kind",
    "kinds",
    type=click.Choice(["data", "process", "event"]),
    multiple=True,
    help="Keep only edges of this kind (repeatable). `process` is exactly what "
    "`pkit process graph` renders.",
)
def connections_graph(
    fmt_flow: bool, fmt_mermaid: bool, fmt_json: bool, verbose: bool, kinds: tuple[str, ...]
) -> None:
    """Render the one wiring graph (COR-053 point 7), read-only.

    \b
    Every edge, in the process graph's format:
      derived    subprocess / cascade blocks of the process definitions
      annotated  their depends_on entries (either address form)
      resolved   the wiring resolver: provider → point ← counterparts —
                 accepts / emits / offers from the definer; contributes,
                 subscribes, fills from a counterpart; the mode is how the
                 edge stands (active, conflict, bound, inert (version), …)

    `pkit process graph` is this graph filtered to its process edges, so the
    two never disagree. It reads declarations only: no filler command runs, no
    position resolves. The generated depends-on list of package metadata is not
    drawn — the depends_on edges it copies are.
    """
    from project_kit import process as process_mod
    from project_kit import process_graph as pg
    from project_kit import wiring_graph as wg

    _refuse_several_formats(fmt_flow, fmt_mermaid, fmt_json)
    try:
        graph = wg.build_wiring_graph(process_mod.resolve_repo_root())
    except process_mod.ProcessError as exc:
        raise click.ClickException(str(exc)) from exc
    if kinds:
        graph = wg.with_kinds(graph, kinds)
    # Through the process graph's filter pass, unconstrained: a view shows the
    # nodes its edges touch, exactly as `process graph` renders its own.
    _echo_graph(
        pg.apply_filters(graph, pg.FilterSpec()),
        fmt_flow=fmt_flow,
        fmt_mermaid=fmt_mermaid,
        fmt_json=fmt_json,
        verbose=verbose,
        title=wg.TITLE,
        flow_title=wg.FLOW_TITLE,
        empty=wg.EMPTY,
    )


@connections_group.group("providers")
def connections_providers() -> None:
    """The provider selection (COR-053 point 7): which installed capability answers a
    role several provide — the configuration's `connections.providers` key."""


@connections_providers.command("set")
@click.argument("role", metavar="ROLE")
@click.argument("capability", metavar="CAPABILITY")
@click.option(
    "--yes",
    is_flag=True,
    default=False,
    help="Consent to the write without a prompt (CI). Without it a terminal is asked, "
    "after the diff; a non-interactive run refuses.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would be written, as a diff, and write nothing.",
)
def connections_providers_set(role: str, capability: str, yes: bool, dry_run: bool) -> None:
    """Select CAPABILITY as the provider of ROLE (`<publisher>::<role>`).

    Writes the `connections.providers` entry of `.pkit/project/config.yaml`
    through the consent-gated writer (COR-048 point 5), after checking that
    CAPABILITY is installed and declares ROLE. The diff is shown first;
    `--dry-run` stops there. A role conflict names this command as its fix.
    """
    from project_kit import connections_config

    if yes and dry_run:
        raise click.UsageError(
            "--yes and --dry-run exclude each other: one writes, the other never does."
        )
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    change = connections_config.plan(target_root, role, capability)
    key = connections_config.key(role)
    if not change.changes:
        click.echo(f"{key} is already {capability}; nothing to write.")
        return
    click.echo(change.diff(), nl=False)
    if dry_run:
        click.echo(cli_render.style("strong", "Dry run: nothing written."))
        return
    path = connections_config.write(target_root, role, capability, yes=yes)
    click.echo(f"set {key} = {capability}  ({path.relative_to(target_root).as_posix()})")


@connections_group.command("resolve")
@click.argument("address", metavar="ADDRESS")
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def connections_resolve(address: str, as_json: bool) -> None:
    """Resolve the data point ADDRESS (`<publisher>::<role>:<point>`) and print it.

    The resolution `pkit validate` reports and `pkit status` shows (COR-052):
    the point's value — a `single` point's answer, or the entries of a `union`
    or `additive` point, each with its origin — how it resolved, or why it did
    not, and every filler considered — for a command filler that reads beyond
    the working tree, what it read and at which commit (`reads`). Read-only;
    only this point resolves, so only its command fillers run, as they do
    there, offline-marked, bounded and with no base override. Inside a run of
    `pkit validate` — a validator reading the point — it reads the point from
    the run cache when the run has already resolved it (`from: run-cache` in
    the document); otherwise it resolves the point and caches it, so its
    fillers run once per validate. It is how a capability's
    own script reads a point it defines without importing the backbone. Exit 0
    when the point resolves; 1 when it does not, or when no active provider
    defines it, and the output says why.
    """
    import json

    from project_kit import backbone_schemas, data_points
    from project_kit.status import _data_point_lines

    if backbone_schemas.filler_subpath(address) is None:
        raise click.BadParameter(
            f"{address!r} is not a point address: `<publisher>::<role>:<point>`, each part "
            "a lowercase word.",
            param_hint="ADDRESS",
        )
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    point = data_points.shared_point(target_root, address)
    source, why = data_points.FROM_RUN_CACHE, ""
    if point is None:
        source = data_points.FROM_RESOLUTION
        point, why = data_points.resolve_point(target_root, address)
    if as_json:
        document = (
            data_points.point_document(point, source=source)
            if point is not None
            else data_points.undefined_document(address, why)
        )
        click.echo(json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False))
    elif point is not None:
        click.echo("\n".join(_data_point_lines(point)))
    else:
        click.echo(f"{address}: not defined — {why}")
    if point is None or not point.resolved:
        raise SystemExit(1)


@connections_group.command("run")
@click.argument("address", metavar="ADDRESS")
@click.argument("entry_id", metavar="ENTRY")
@click.option(
    "--bound",
    "passed_bound",
    type=float,
    default=None,
    metavar="SECONDS",
    help="The bound the project sets through the consumer, in seconds. The longer of it and "
    "the entry's own applies.",
)
def connections_run(address: str, entry_id: str, passed_bound: float | None) -> None:
    """Run the command entry ENTRY of the data point ADDRESS names, and print how it
    ended (COR-052 point 8).

    The backbone's means by which a slot's consumer runs the command an entry
    names: one a capability registers, or a file of the project's own. Asked
    by the point and the entry, never by a command, it resolves the point,
    refuses an entry validation reports, and runs the command offline-marked,
    with `--json` alone, no base override, the consumer's input — one JSON
    document, read from standard input — on its standard input, and the longer
    of the entry's bound and `--bound`, its whole process group stopped on
    overrun. A command that declares it reads over the network, on a point
    that accepts that, runs without the marker a command reads (PKIT_OFFLINE),
    save where PKIT_OFFLINE is set here, which holds the call offline: it then
    starts nothing and ends not started. While it runs, a line naming the run,
    then what the command writes on standard error, appear on standard error.
    Prints one JSON envelope: how the run ended, and what the command printed,
    as text, only where it answered; the consumer validates it. Exit 0 when the run
    answered; 1 otherwise; 2 on a usage error, with no envelope.
    """
    import json

    from project_kit import backbone_schemas, slot_commands

    if backbone_schemas.filler_subpath(address) is None:
        raise click.BadParameter(
            f"{address!r} is not a point address: `<publisher>::<role>:<point>`, each part "
            "a lowercase word.",
            param_hint="ADDRESS",
        )
    if passed_bound is not None:
        problem = slot_commands.bound_problem(passed_bound)
        if problem is not None:
            raise click.BadParameter(problem, param_hint="--bound")
    if sys.stdin.isatty():
        raise click.UsageError(
            "the input is read from standard input: pipe one JSON document in, such as "
            "`echo '{}' | pkit connections run ...`."
        )
    data = sys.stdin.buffer.read()
    problem = slot_commands.input_problem(data)
    if problem is not None:
        raise click.UsageError(problem)
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")

    def say(line: str) -> None:
        click.echo(line, err=True)

    try:
        with _stops_on_signal():
            # In a process of its own, the environment alone holds the call
            # offline (ADR-122 point 5).
            run = slot_commands.run_entry(
                target_root,
                address,
                entry_id,
                data,
                held_offline=False,
                passed_bound=passed_bound,
                say=say,
            )
    except _AskedToStop as stopped:
        sys.exit(128 + stopped.signum)
    click.echo(
        json.dumps(slot_commands.envelope(run), indent=2, sort_keys=True, ensure_ascii=False)
    )
    sys.exit(run.exit_code_of_means)


@main.group("friction")
def friction() -> None:
    """Anchors and friction (COR-050): the reading commands — the checks, the
    debt listing, one artefact's explanation, the places and artefacts
    discovery finds, whether what changed since a commit lies inside answer
    files the change adds, the plan of the move of the
    answers into answer files — which never write, the writers — revalidate,
    defer, revisit, record-status — which write one answer or status, only with
    consent, and prune, which removes, only with consent, the answer files in
    which no answer is live and writes no answer.

    Reference: `.pkit/cli/README.md`, "Friction checks"; the block itself is
    in `.pkit/schemas/README.md`, "The friction block".
    """


def _friction_consent_options(command: Callable[..., None]) -> Callable[..., None]:
    """`--yes` / `--dry-run`: the consent every friction writer asks for (COR-050 point 13)."""
    command = click.option(
        "--dry-run",
        is_flag=True,
        default=False,
        help="Show what would be written, as a diff, and write nothing.",
    )(command)
    return click.option(
        "--yes",
        is_flag=True,
        default=False,
        help="Consent to the write without a prompt (CI). Without it a terminal is asked, "
        "after the diff; a non-interactive run refuses.",
    )(command)


def _friction_write(
    plan_of: Callable[[Path], friction_write.Plan],
    yes: bool,
    dry_run: bool,
    rerun: list[str],
    *,
    writes_answer: bool,
) -> None:
    """Build a writer's plan and apply it with the consent given (COR-050 point 13). A
    writer of an answer (`writes_answer`) is refused without a ready-made `--yes`
    command (point 3; `friction_write.apply`)."""
    if yes and dry_run:
        raise click.UsageError(
            "--yes and --dry-run exclude each other: one writes, the other never does."
        )
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    can_ask = not yes and not dry_run and friction_write.interactive()
    plan = plan_of(target_root)
    friction_write.apply(
        plan, yes=yes, dry_run=dry_run, can_ask=can_ask, rerun=rerun, writes_answer=writes_answer
    )


@friction.command("revalidate")
@click.argument("artefact", metavar="ARTEFACT")
@click.option(
    "--outcome",
    type=click.Choice(_REVALIDATION_OUTCOMES),
    required=True,
    help="`updated`: the content changed with this revalidation; `unchanged`: it did not "
    "need to (then --because is required).",
)
@click.option(
    "--because",
    metavar="TEXT",
    default=None,
    help="With `unchanged`: why the content still holds against this change. Must differ "
    "from the justification already written.",
)
@click.option(
    "--keep",
    "keep",
    metavar="ANCHOR",
    multiple=True,
    help="Keep the deferral of ANCHOR (`kind:value`, or a value only one deferral has), as "
    "every live deferral is kept without it. Repeatable.",
)
@click.option(
    "--settled",
    "settled",
    metavar="ANCHOR",
    multiple=True,
    help="Leave out the deferral of ANCHOR (named as for --keep): what it said is out of date "
    "no longer is, or another deferral still says it. Repeatable.",
)
@_friction_consent_options
def friction_revalidate_command(
    artefact: str,
    outcome: str,
    because: str | None,
    keep: tuple[str, ...],
    settled: tuple[str, ...],
    yes: bool,
    dry_run: bool,
) -> None:
    """Write ARTEFACT's revalidation (COR-050 point 3): a fresh `at`, the outcome, and
    for `unchanged` a new `unchanged-because`.

    It writes into an answer file of this change's own, which names every other
    answer file on ARTEFACT in `read` (COR-062 points 1 and 4). An ARTEFACT whose
    block still holds answers is refused, naming the move. Keeps every live
    deferral in the same words, but each named with --settled (COR-085). ARTEFACT
    is a location (`path`, or `path#id` for a collection entry) or an id.
    """
    rerun = ["pkit", "friction", "revalidate", artefact, "--outcome", outcome]
    if because is not None:
        rerun += ["--because", because]
    for anchor in keep:
        rerun += ["--keep", anchor]
    for anchor in settled:
        rerun += ["--settled", anchor]

    def plan_of(target_root: Path) -> friction_write.Plan:
        return friction_write.plan_revalidate(
            target_root,
            artefact,
            outcome=outcome,
            because=because,
            keep=keep,
            settled=settled,
        )

    _friction_write(plan_of, yes, dry_run, rerun, writes_answer=True)


@friction.command("defer")
@click.argument("artefact", metavar="ARTEFACT")
@click.option(
    "--anchor",
    metavar="ANCHOR",
    required=True,
    help="The anchor whose friction is postponed: `kind:value`, or a value only one anchor "
    "of the artefact has. It must be one the artefact carries.",
)
@click.option("--reason", metavar="TEXT", required=True, help="Why it is postponed.")
@_friction_consent_options
def friction_defer_command(
    artefact: str, anchor: str, reason: str, yes: bool, dry_run: bool
) -> None:
    """Defer one anchor of ARTEFACT (COR-050 point 4): add its entry to `deferred`,
    or reword the reason of the entry already there.

    Writes the `deferred` list and nothing else — never `at`: a deferral is
    not a revalidation. The list is in an answer file of this change's own, and an
    ARTEFACT whose block still holds answers is refused (COR-062 point 1). The entry covers the
    anchor's changes up to the commit that introduces it; rewording its reason
    does not move that.
    """
    rerun = ["pkit", "friction", "defer", artefact, "--anchor", anchor, "--reason", reason]

    def plan_of(target_root: Path) -> friction_write.Plan:
        return friction_write.plan_defer(target_root, artefact, anchor=anchor, reason=reason)

    _friction_write(plan_of, yes, dry_run, rerun, writes_answer=True)


@friction.command("revisit")
@click.argument("artefact", metavar="ARTEFACT")
@click.option(
    "--target",
    metavar="ANCHOR",
    required=True,
    help="The target answered for: `kind:value`, or a value only one target has. It must be "
    "an anchor a link of the artefact takes.",
)
@click.option(
    "--outcome",
    type=click.Choice(_REVISIT_OUTCOMES),
    required=True,
    help="`unchanged`: the target still stands against this change; `deferred`: it is left "
    "out of date until the follow-up --reason names.",
)
@click.option(
    "--reason",
    metavar="TEXT",
    required=True,
    help="Why the target still stands, or the follow-up that will revisit it.",
)
@_friction_consent_options
def friction_revisit_command(
    artefact: str, target: str, outcome: str, reason: str, yes: bool, dry_run: bool
) -> None:
    """Answer for one target of ARTEFACT's links (COR-050 point 16): add its entry to
    `revisited`, or rewrite the entry already there.

    A link a place declares takes some of ARTEFACT's anchors as its targets: those
    one own field lists, or every anchor but those its own fields list. When a
    change alters its trigger fields, each target changes in the same change or
    ARTEFACT says why it still stands (`unchanged`) or which follow-up revisits
    it (`deferred`). Writes the `revisited` list and nothing else — never `at`:
    an entry is no revalidation of ARTEFACT. The list is in an answer file of this
    change's own, and an ARTEFACT whose block still holds answers is refused
    (COR-062 point 1).
    """
    rerun = [
        "pkit",
        "friction",
        "revisit",
        artefact,
        "--target",
        target,
        "--outcome",
        outcome,
        "--reason",
        reason,
    ]

    def plan_of(target_root: Path) -> friction_write.Plan:
        return friction_write.plan_revisit(
            target_root, artefact, target=target, outcome=outcome, reason=reason
        )

    _friction_write(plan_of, yes, dry_run, rerun, writes_answer=True)


@friction.command("record-status")
@click.argument("artefact", metavar="ARTEFACT")
@_friction_consent_options
def friction_record_status_command(artefact: str, yes: bool, dry_run: bool) -> None:
    """Record ARTEFACT's status in its tool-written `last-check` (COR-050 point 10).

    Runs the whole-repository check at HEAD and writes `state` (current,
    stale or deferred), `as-of` (HEAD) and, when stale, `since` — only when
    the state or `since` changes; otherwise it writes nothing and exits 0.
    The command an after-merge job would run; that job is not shipped.
    """
    rerun = ["pkit", "friction", "record-status", artefact]

    def plan_of(target_root: Path) -> friction_write.Plan:
        return friction_write.plan_record_status(target_root, artefact)

    _friction_write(plan_of, yes, dry_run, rerun, writes_answer=False)


@friction.command("move-plan")
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def friction_move_plan_command(as_json: bool) -> None:
    """Plan the move of the project's answers out of the artefacts' blocks (COR-062 point
    11): each answer file the move would add, with its content, and each artefact file's
    new text, its blocks' answers taken out. A reading command: it writes nothing.

    The backbone migration that makes the move writes the plan's bytes. An artefact the
    project receives by sync keeps its answers, and so does one whose answers would not
    read back in the answer files' shape; each is listed with why. Over a project whose
    blocks hold no answer it plans nothing.
    """
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    plan = friction_move.plan_move(target_root)
    if as_json:
        click.echo(friction_move.render_json(plan), nl=False)
    else:
        click.echo(friction_move.render_human(plan), nl=False)


@friction.command("prune")
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="List what would be removed, and remove nothing.",
)
@click.option(
    "--yes",
    is_flag=True,
    default=False,
    help="Consent to the removal without a prompt. Without it a terminal is asked, after "
    "the list; a non-interactive run refuses.",
)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    default=False,
    help="Emit the stable JSON document. It asks nothing, so it needs --yes or --dry-run.",
)
def friction_prune_command(dry_run: bool, yes: bool, as_json: bool) -> None:
    """Remove each answer file in which no answer is live at HEAD (COR-062 point 8).

    Liveness is judged from HEAD and its full history, as the whole-repository
    check judges it. A file holding one live answer stays whole. A file with no
    live answer is kept where removing it would change one that is live: where
    it cannot be read, where its removal brings back an answer it replaced, or
    where a live deferral keeps its point from it. Each is named with why. It
    removes files from the working tree and adds none, and stages and commits
    nothing: the removal lands as a change of its own (COR-062 point 3).
    Refused while the answer folder holds an uncommitted change, and in a
    shallow clone.
    """
    if yes and dry_run:
        raise click.UsageError(
            "--yes and --dry-run exclude each other: one removes, the other never does."
        )
    if as_json and not (yes or dry_run):
        raise click.UsageError(
            "--json asks nothing: give --yes to remove the files, or --dry-run to list them."
        )
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    plan = friction_prune.plan_prune(target_root)
    if as_json:
        removed = () if dry_run else friction_prune.remove(target_root, plan)
        click.echo(friction_prune.render_json(plan, dry_run=dry_run, removed=removed), nl=False)
        return
    click.echo(friction_prune.render_plan(plan), nl=False)
    if not plan.remove:
        return
    if dry_run:
        click.echo("")
        click.echo(cli_render.style("strong", "Dry run: nothing removed."))
        return
    if not yes:
        if not friction_write.interactive():
            raise friction_write.ConsentRefused(
                "refusing to remove answer files without consent: stdin is not a terminal and "
                "--yes was not given (COR-050 point 13). Nothing was removed.\n"
                "To see the list only, run:\n  pkit friction prune --dry-run\n"
                "To consent non-interactively, run:\n  pkit friction prune --yes"
            )
        click.echo("")
        click.confirm(f"Remove these {len(plan.remove)} answer files?", default=True, abort=True)
    removed = friction_prune.remove(target_root, plan)
    click.echo("")
    click.echo(friction_prune.render_done(removed), nl=False)


@friction.command("check")
@click.option(
    "--base",
    "base_ref",
    metavar="REF",
    default=None,
    help=f"Compare against the merge-base of REF and HEAD. Default: ${_CHECK_BASE_ENV}, "
    "else the default branch (`pkit repository base` shows it). A branch name resolves as "
    "the default branch does.",
)
@click.option(
    "--all",
    "whole_repository",
    is_flag=True,
    default=False,
    help=(
        "The whole-repository check: every artefact at HEAD against the current history "
        "(REF is not read). Reports stale and deferred debt, dead anchors and the two "
        "measures; never fails."
    ),
)
@click.option(
    "--head",
    "head_rev",
    metavar="REV",
    default=None,
    help="Check commit REV instead of the working tree: its files read from git objects, "
    "nothing checked out, the merge-base taken against REV. Uncommitted work is not read. "
    f"REV is the change's own head too, unless --own-head names another, and "
    f"${_CHECK_HEAD_ENV} is not read. Not with --all.",
)
@click.option(
    "--own-head",
    "own_rev",
    metavar="REV",
    default=None,
    help=f"With --head: the change's own head, as ${_CHECK_HEAD_ENV} names it for a working "
    "tree: the commit --head names, or a parent of it, such as the change's head where "
    "--head names its merge with the base. With --json, a refusal to run a resolver away "
    "from that commit is then a document too.",
)
@click.option(
    "--artefact",
    "judged_locations",
    metavar="LOCATION",
    multiple=True,
    help="With --all, judge only the artefact at LOCATION (`path`, or `path#id` for a "
    "collection entry), as the whole check judges it; repeatable. The measures stay the "
    "whole repository's, and which answer files a prune would remove is not read.",
)
@click.option(
    "--artefacts-from",
    "judged_from",
    metavar="FILE",
    type=click.Path(exists=True, dir_okay=False, allow_dash=True),
    default=None,
    help="With --all, judge only the artefacts at the locations FILE lists, one a line, "
    "beside any --artefact names; `-` reads standard input, never a terminal. The check "
    "may read the list as late as just before it judges, so a caller may start it and "
    "write the list when it knows it. An empty list judges none.",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def friction_check_command(
    base_ref: str | None,
    whole_repository: bool,
    head_rev: str | None,
    own_rev: str | None,
    judged_locations: tuple[str, ...],
    judged_from: str | None,
    as_json: bool,
) -> None:
    """The change check (COR-050 point 6): every artefact whose anchor changed in the diff
    carries an answer — updated, unchanged with why, or deferred.

    Reads git only and writes nothing: the working tree (uncommitted changes
    included) — or, with --head, commit REV — against the merge-base of REF —
    by default $PKIT_CHECK_BASE, else the default branch (COR-054). An `at`
    the change writes back — a value the artefact carried before, read from
    its answers' history behind the base — answers nothing: the artefact is
    judged against that value's revalidation point. Reports
    friction, dead anchors of the change, bumps with nothing behind them and
    an outdated base, and lists last every answer the change wrote, word for
    word: each revalidation, deferral and reason for having no anchors. Exit 1
    in enforcing mode on friction, a dead anchor, an unresolved kind, a
    resolver's missing answer (no-answer) or a bump; an outdated base never
    fails, nor a dead anchor it cannot lay at the change (dead-unattributed),
    nor an anchor on an id two artefacts share (shared-id).

    Answers are read in answer files (.pkit/project/friction/answers/) alone,
    a block's only in the base's history; a project whose answers have not
    moved is refused, naming the move. What each answer file read is judged
    against the change's own head: the
    working tree's HEAD, or $PKIT_CHECK_HEAD, a parent of HEAD such as the
    change's head where a host checks out its merge with the base. Exit 1 in
    enforcing mode on an answer file the change rewrites, a prune mixed with
    answers, an answer leaving out a file it had to read, or an answer on
    what its artefact does not hold; a revalidation on the base's tip the
    change's answer did not read is reported (answered-apart), never failed.

    With --all, the whole-repository check instead: every artefact at HEAD
    against its revalidation point — the commit where it first carried the
    `at` it carries (derived from git, renames followed) — an anchor stale
    where what it stands on differs between the two. Reports stale
    and deferred debt with their origins, dead anchors, over-broad anchors,
    anchors on an id two artefacts share, unanchored artefacts — those
    accepted with a reason listed apart, never counted — and uncovered
    surface. Reads each artefact's history back to
    where it was last added; in a shallow clone it marks what the cut hides,
    and exits 0 in either mode. With --artefact or --artefacts-from, it judges
    only the artefacts named, each as the whole check judges it, and the
    measures stay the whole repository's.
    """
    if whole_repository and head_rev is not None:
        raise click.UsageError(
            "--head and --all exclude each other: the whole-repository check reads HEAD and "
            "its history."
        )
    if (judged_locations or judged_from is not None) and not whole_repository:
        raise click.UsageError(
            "--artefact and --artefacts-from name what the whole-repository check judges, so "
            "they need --all; the change check judges what the change touches."
        )
    if own_rev is not None and head_rev is None:
        raise click.UsageError(
            f"--own-head names the change's own head beside --head; for a working tree, "
            f"${_CHECK_HEAD_ENV} names it."
        )
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if whole_repository:
        report = friction_repository.run_repository_check(
            target_root, judging=_judging(judged_locations, judged_from)
        )
        if as_json:
            click.echo(friction_repository.render_json(report), nl=False)
        else:
            click.echo(friction_repository.render_human(report), nl=False)
        return
    named = None if head_rev is None else friction_check.named_head(target_root, head_rev, own_rev)
    # The fork is taken against the commit the name gave, which the diff reads too.
    settled = default_branch.settled(
        target_root, base_ref, head_rev="HEAD" if named is None else named.commit
    )
    _warn_settled(settled)
    try:
        result = friction_check.run_change_check(
            target_root, base_ref, resolved=settled.base, named=named
        )
    except friction_check.ResolverElsewhere as refused:
        # The sentence still reaches standard error, and the exit code stays the run's.
        # Only a caller that names the own head gets the document: a reader older than
        # the flag knows this refusal by an empty standard output and that sentence.
        if as_json and own_rev is not None:
            click.echo(friction_check.render_refusal_json(refused), nl=False)
        raise
    if as_json:
        click.echo(friction_check.render_json(result), nl=False)
    else:
        click.echo(friction_check.render_human(result), nl=False)
    if result.exit_code:
        raise SystemExit(result.exit_code)


def _judging(named: tuple[str, ...], listed_in: str | None) -> friction_repository.Judging | None:
    """What `friction check --all` judges: every artefact (`None`), the locations named, or
    those and the ones `listed_in` lists — a file, or `-` for standard input — read when
    the check asks for them, so a caller may write the list while the check reads."""
    if listed_in is None:
        return frozenset(named) if named else None
    if listed_in == "-" and click.get_text_stream("stdin").isatty():
        raise click.UsageError(
            "--artefacts-from - reads the list from standard input, which is a terminal here: "
            "pipe the list in, name a file, or name each artefact with --artefact."
        )

    def read() -> frozenset[str]:
        if listed_in == "-":
            text = click.get_text_stream("stdin").read()
        else:
            text = Path(listed_in).read_text(encoding="utf-8")
        return frozenset(named) | {line.strip() for line in text.splitlines() if line.strip()}

    return read


@friction.command("debt")
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def friction_debt_command(as_json: bool) -> None:
    """The debt (COR-050 point 9): stale and deferred debt, oldest first, each with its
    origin — commit, author, date and change — derived from git.

    Exactly the stale and deferred findings of `pkit friction check --all`, from
    the same run of the whole-repository check: HEAD and its history, never the
    working tree. Artefacts not judged are named apart: a point beyond a
    shallow clone (unreachable), or an anchor that cannot be resolved
    (unresolved). Then
    its unanchored measure: the artefacts with no anchors and no reason,
    counted, and apart from them those accepted with the reason their
    `unanchored-because` gives. Writes nothing; exits 0.
    """
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    listing = friction_report.run_debt(target_root)
    if as_json:
        click.echo(friction_report.render_debt_json(listing), nl=False)
    else:
        click.echo(friction_report.render_debt_human(listing), nl=False)


@friction.command("explain")
@click.argument("artefact", metavar="ARTEFACT")
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def friction_explain_command(artefact: str, as_json: bool) -> None:
    """Explain ARTEFACT's friction (COR-050 point 13): its anchors, its revalidation and
    deferral points, what changed since each, and what clears each finding.

    Every changed anchor is shown with the commits behind it, and each finding
    with the writer command that answers it (`revalidate … --outcome …`,
    `defer … --anchor … --reason …`) or the edit it needs. The findings are
    those `pkit friction check --all` reports for ARTEFACT; an unanchored one
    shows the reason its `unanchored-because` gives, if any. With --json, each
    commit also carries its paths (what the check read as the change), each
    path anchor its files at the revalidation point and at HEAD and those
    `friction.exclude` leaves out, and the document the artefact's body.
    ARTEFACT is a location (`path`, or `path#id` for a collection entry) or an
    id, looked up at HEAD. Writes nothing.
    """
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    explanation = friction_report.run_explain(target_root, artefact)
    if as_json:
        click.echo(friction_report.render_explain_json(explanation), nl=False)
    else:
        click.echo(friction_report.render_explain_human(explanation), nl=False)


@friction.command("artefacts")
@click.option(
    "--at",
    "at",
    metavar="REV",
    default=None,
    help="Read the state of commit REV — its configuration, its places and its files — "
    "from git objects instead of the working tree. Nothing is checked out.",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def friction_artefacts_command(at: str | None, as_json: bool) -> None:
    """The declared places, the files they hold and the artefacts in them, as
    discovery finds them (COR-050 point 1).

    One run of the discovery `pkit validate` reads, over the working tree —
    or, with --at, over one commit: each place — the project's and each
    capability's, with its location and root — the files it matches and the
    skips validation applies (a synced copy, a place outside the repository, a
    malformed declaration), every file read with its front matter's own
    fields, every artefact with its anchors or the reason it has none,
    each folder of held documents
    a component declares, with the files it holds, and the files within each
    capability's documentation location that no place or held folder of that
    capability holds. Read-only. It is how a
    capability's own script reads where artefacts are, now or at another
    state, without importing the backbone or walking the places itself. Exit 0
    when answered; 1 when the configuration cannot be read or REV names no
    commit; 2 on a usage error.
    """
    from project_kit import friction_discovery, validators

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    with contextlib.ExitStack() as reading:
        tree = None
        if at is not None:
            commit = (
                None if not at or at.startswith("-") else friction_check.commit_of(target_root, at)
            )
            if commit is None:
                raise click.ClickException(f"--at {at!r} names no commit of this repository.")
            tree = reading.enter_context(friction_check.CommitTree(target_root, commit))
        problem = friction_discovery.unreadable_configuration(target_root, tree)
        if problem is not None:
            raise click.ClickException(f"{problem}; `pkit validate` reports it.")
        document = validators.as_one_run(
            lambda: friction_discovery.artefacts_document(target_root, tree)
        )
        settings = friction_discovery.read_friction_settings(target_root, tree)
    for warning in friction_discovery.refused_type_warnings(settings):
        click.echo(warning, err=True)
    if as_json:
        click.echo(friction_discovery.render_artefacts_json(document), nl=False)
    else:
        click.echo(friction_discovery.render_artefacts_human(document), nl=False)


@friction.command("marks")
@click.argument("points", metavar="POINT...", nargs=-1, required=True)
@click.option(
    "--at",
    "at",
    metavar="REV",
    default=None,
    help="Read the state of commit REV — its configuration, its places and its files — "
    "from git objects instead of the working tree. Nothing is checked out.",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def friction_marks_command(points: tuple[str, ...], at: str | None, as_json: bool) -> None:
    """Which artefacts mark each POINT, or that it cannot tell (COR-076 point 5, ADR-112
    point 5).

    POINT is a point of a record, such as `PRJ-002#3` or `<capability>:DEC-001#2`
    without the record's slug, or a record's id alone for a record tracked whole. For
    each, in the order given, the verdict: `marked` where a mark counts — keyed by
    the point, on an artefact a place walks under no excluded path, whose file is no
    decision record, which the one judgement of a mark does not fail; else
    `cannot-tell` where some file a place matches could not be read; else
    `not-marked`. A mark of the point's record whole is listed apart and never makes
    the point marked, and a mark keyed by the point that does not count is listed
    apart with why. Reads no friction state, answer file or history, so a stale mark
    still marks. Read-only. Exit 0 when answered, a point that cannot be told among
    them; 1 when the configuration cannot be read or REV names no commit, with
    nothing on standard output; 2 on a usage error, such as a POINT in no such form.
    """
    from project_kit import friction_discovery, friction_marks_lookup, validators
    from project_kit.record_points import is_point_key

    for point in points:
        if not is_point_key(point):
            raise click.BadParameter(
                f"{point!r} names no point: write a record's id, `#` and the point's id, "
                f"such as `PRJ-002#3`, a capability's record without its slug, such as "
                f"`living-docs:DEC-001#2`, or a record's id alone.",
                param_hint="POINT",
            )
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    with contextlib.ExitStack() as reading:
        tree = None
        if at is not None:
            commit = (
                None if not at or at.startswith("-") else friction_check.commit_of(target_root, at)
            )
            if commit is None:
                raise click.ClickException(f"--at {at!r} names no commit of this repository.")
            tree = reading.enter_context(friction_check.CommitTree(target_root, commit))
        problem = friction_discovery.unreadable_configuration(target_root, tree)
        if problem is not None:
            raise click.ClickException(f"{problem}; `pkit validate` reports it.")
        found = validators.as_one_run(lambda: friction_marks_lookup.read(target_root, points, tree))
    if as_json:
        document = friction_marks_lookup.as_json(found)
        click.echo(friction_marks_lookup.render_json(document), nl=False)
    else:
        click.echo(friction_marks_lookup.render_human(found), nl=False)


@friction.command("since")
@click.argument("since_rev", metavar="REV")
@click.option(
    "--head",
    "head_rev",
    metavar="REV",
    default=None,
    help="The later commit. Default: HEAD. Read from git objects; the working tree is not read.",
)
@click.option(
    "--base",
    "base_ref",
    metavar="REF",
    default=None,
    help=f"The base whose merges are set apart. Default: ${_CHECK_BASE_ENV}, else the "
    "default branch (`pkit repository base` shows it).",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def friction_since_command(
    since_rev: str, head_rev: str | None, base_ref: str | None, as_json: bool
) -> None:
    """Whether every change from commit REV to the head, apart from merges of the base, lies
    inside answer files the change adds (COR-062 point 3, ADR-068 point 5).

    The head must descend from REV along its own line of commits. A merge of
    the base counts only for what differs from git's clean merge of its two
    parents, and any other commit for its own diff. A file lies inside only
    when it is an answer file that the base, where the head left it, does not
    hold. An answer file removed, or one the base holds, lies outside. Each
    change outside is named with its commit and why. Reads git only and writes
    nothing. Exit 0 when answered, either way; 1 when it cannot answer: a
    shallow clone, a name that is no commit, a base that does not resolve, a git
    too old for `merge-tree`.
    """
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    # Read once, and said where it is read from the local branch (COR-054 point 2).
    settled = default_branch.settled(target_root, base_ref, head_rev=head_rev or "HEAD")
    _warn_settled(settled)
    found = friction_since.run_since(
        target_root, since_rev, head_rev=head_rev, base_ref=base_ref, resolved=settled.base
    )
    if as_json:
        click.echo(friction_since.render_json(found), nl=False)
    else:
        click.echo(friction_since.render_human(found), nl=False)


@main.group("rule-sets")
def rule_sets_group() -> None:
    """Rule sets (COR-051): which accepted rules bind on each artefact, and on what a
    change altered; and the loaded file of a loaded set (COR-068) and its budget
    (COR-069).

    The reach walk's answer (COR-051 point 7), for a capability's script or a
    migration to read rather than walk routes or judge pins itself (ADR-057
    points 1 and 2): `reach` and `altered` read only and run no query.
    `generate` writes the file a session loads from a loaded set authored here
    (ADR-075 point 4), and `loaded` says which loaded files bind, every layer's
    (ADR-076 point 1). Validation of rule-set files, and of how each loaded file
    reaches a session, is `pkit validate`'s `rule-sets` member.
    """


def _readable_configuration(target_root: Path, commit: str | None) -> None:
    """Refuse a configuration that does not read, in the working tree or at `commit`: a
    script could not tell nothing declared from nothing readable
    (`friction_discovery.unreadable_configuration`)."""
    from project_kit import friction_discovery

    if commit is None:
        problem = friction_discovery.unreadable_configuration(target_root, None)
    else:
        with friction_check.CommitTree(target_root, commit) as tree:
            problem = friction_discovery.unreadable_configuration(target_root, tree)
    if problem is not None:
        raise click.ClickException(f"{problem}; `pkit validate` reports it.")


@rule_sets_group.command("reach")
@click.argument("paths", metavar="[PATH]...", nargs=-1)
@click.option(
    "--at",
    "at",
    metavar="REV",
    default=None,
    help="Read the state of commit REV — its configuration, its rule sets and its artefacts — "
    "from git objects instead of the working tree. Nothing is checked out.",
)
@click.option(
    "--preview",
    is_flag=True,
    default=False,
    help="Answer as if every proposed rule were accepted, marking what holds only under the "
    "preview. A superseded or withdrawn rule still binds nothing, and pins are read as "
    "written. Validation and every gate read the answer without it.",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def rule_sets_reach_command(
    paths: tuple[str, ...], at: str | None, preview: bool, as_json: bool
) -> None:
    """Which accepted rules bind on each artefact, at one state (COR-051 point 7).

    The working tree by default, or commit REV with --at. Each artefact on
    which an accepted rule binds, whose routes conflict, or from which a pin
    behind its set holds a rule back: each rule with its status, the sets
    whose scope it binds through, the extension points it fills, the parts
    of it checks enforce with whether each check is there, and its text;
    each conflict between routes — one set pinned at different majors, or
    the most specific sets bringing different fills for one extension point;
    each rule held back, binding nothing, with the pins that hold it. With
    --preview, where rules would bind if every proposed rule were accepted,
    each binding, rule held back and conflict that holds only under the
    preview marked.

    Given PATHs, read from the working directory, only the artefacts at
    those paths, so a writer reads the rules of its files before it writes
    them: each path with what the state holds there, and the text of each
    rule that binds. A path where no rule binds is answered so, never as an
    error: an artefact no rule binds on, a file that is no artefact, no
    file, a folder, or a path outside the repository. Exit 0 when answered;
    1 when the configuration cannot be read or REV names no commit; 2 on a
    usage error.
    """
    from project_kit import rule_set_reading, validators

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    commit = None
    if at is not None:
        commit = None if not at or at.startswith("-") else friction_check.commit_of(target_root, at)
        if commit is None:
            raise click.ClickException(f"--at {at!r} names no commit of this repository.")
    _readable_configuration(target_root, commit)
    document = validators.as_one_run(
        lambda: rule_set_reading.reach_document(
            target_root, commit, preview=preview, paths=paths or None, cwd=Path.cwd()
        )
    )
    if as_json:
        click.echo(rule_set_reading.render_json(document), nl=False)
    else:
        click.echo(rule_set_reading.render_reach_human(document), nl=False)


@rule_sets_group.command("altered")
@click.option(
    "--base",
    "base_ref",
    metavar="REF",
    default=None,
    help=f"Compare against the merge-base of REF and the head. Default: "
    f"${_CHECK_BASE_ENV}, else the default branch (`pkit repository base` shows it).",
)
@click.option(
    "--head",
    "head_rev",
    metavar="REV",
    default=None,
    help="Read commit REV as the head instead of the working tree: its files read from git "
    "objects, nothing checked out, the merge-base taken against REV.",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def rule_sets_altered_command(base_ref: str | None, head_rev: str | None, as_json: bool) -> None:
    """Which artefacts a change altered or brought under a rule, with the accepted rules
    that bind on each at the base and at the head (COR-051 point 7).

    The head is the working tree (uncommitted changes included) or, with
    --head, commit REV; the base is the merge-base of REF with it, as the
    change check takes it (COR-054). An artefact is altered when it is added
    or removed, or its content differs: the change check's pairing decides
    which base artefact a head artefact is, so a move it follows that keeps
    the content alters nothing, and so does a change that only writes a
    revalidation. Each altered artefact is listed with the walk's answer at
    each state that holds it, as `pkit rule-sets reach` gives it, and with
    the rules the change brings it under: those that bind on it at the head
    and did not at the base. An artefact the change brings under a rule
    without altering it, by a wider scope, an accepted rule, an updated pin
    or a typed place, is listed apart (COR-057 point 2). Each budget of a
    rules file the change raises, lowers, adds or removes is listed too, the
    raises first under a heading of their own: a raise is a person's to
    authorise (COR-069 point 4). Exit 0
    when answered; 1 when a configuration cannot be read, the base cannot be
    compared or REV names no commit; 2 on a usage error.
    """
    from project_kit import rule_set_reading, validators

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    named = None if head_rev is None else friction_check.named_head(target_root, head_rev)
    settled = default_branch.settled(
        target_root, base_ref, head_rev="HEAD" if named is None else named.commit
    )
    _warn_settled(settled)
    base = friction_check.resolve_base(target_root, base_ref, resolved=settled.base, head=named)
    _readable_configuration(target_root, None if named is None else named.commit)
    _readable_configuration(target_root, base.commit)
    document = validators.as_one_run(
        lambda: rule_set_reading.altered_document(
            target_root, base_ref, resolved=settled.base, named=named
        )
    )
    if as_json:
        click.echo(rule_set_reading.render_json(document), nl=False)
    else:
        click.echo(rule_set_reading.render_altered_human(document), nl=False)


@rule_sets_group.command("generate")
def rule_sets_generate_command() -> None:
    """Write the loaded file of each loaded rule set authored here (COR-068 point 3).

    A loaded rule set (`loaded: true`) keeps operational rules; the file a
    session loads is generated from it: the backbone's set at
    `.pkit/rules/core.md`, a project's own at `.pkit/rules/project.md`
    (ADR-075 points 2 and 4). The file holds each accepted rule under the
    heading `N. Title (RS-<SET>-NNN)` with its statement, under the set's
    sections, and none of the set's data. Says for each file whether it
    changed, and its count of words against the set's `budget` (COR-069),
    with the room left or the words over; a file past its budget is written
    all the same. Writes no other file, and validates, syncs or merges nothing.
    Refuses, writing nothing, where every loaded set here arrives by sync —
    the next sync brings its file — where a rule-set file cannot be read or a
    set's rules and sections do not join (`pkit validate` names the fix), and
    where a loaded file is a link. Exit 0 when written or already in step; 1
    on a refusal, so 1 where every loaded set arrives by sync, as in a
    project that receives only the backbone's.
    """
    from project_kit import loaded_rule_sets

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    generation = loaded_rule_sets.generate(target_root)
    click.echo(loaded_rule_sets.render(generation), nl=False)


@rule_sets_group.command("loaded")
@click.option(
    "--index",
    "adapter",
    metavar="ADAPTER",
    default=None,
    help="Print the capabilities' rules index the backbone renders for registered adapter "
    "ADAPTER's `loaded_rules:` form, as the lifecycle writes it, instead of the list.",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def rule_sets_loaded_command(adapter: str | None, as_json: bool) -> None:
    """Which loaded files bind here, every layer's with its owner (ADR-076 point 1).

    In the order a session reads them: the backbone's `.pkit/rules/core.md`;
    the `rules.md` of each loaded set of a capability the backbone manifest
    registers, by name, so a capability unregistered with its files kept is
    left out; and the project's own loaded set's file or its plain
    `.pkit/rules/project.md`. Each with the set it is generated from, or as a
    plain file, and whether the checkout holds it. The capabilities' rules
    index, `.pkit/rules/capabilities.md`, takes its entries from this answer,
    and validation's `rule-sets` member checks the same answer, so a
    capability's file is delivered exactly where it is checked. With --index,
    the index's text for that adapter's form. Reads only. Exit 0 when
    answered; 1 where ADAPTER is not registered; 2 on a usage error.
    """
    import json

    from project_kit import loaded_rules

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if adapter is not None:
        click.echo(loaded_rules.render_index_for(target_root, adapter), nl=False)
        return
    if as_json:
        document = loaded_rules.loaded_document(target_root)
        click.echo(json.dumps(document, indent=2, sort_keys=True))
        return
    click.echo(loaded_rules.render_loaded_human(target_root), nl=False)


@main.group(invoke_without_command=True)
@click.pass_context
def version(ctx: click.Context) -> None:
    """Show this pkit's version, or bump the backbone version of the project at the working
    directory."""
    if ctx.invoked_subcommand is None:
        click.echo(f"pkit {__version__}")


@version.command("bump")
@click.argument("segment", type=click.Choice(["patch", "minor", "major", "pre"]))
@click.option(
    "--pre",
    "pre",
    type=click.Choice(["a", "b", "rc"]),
    default=None,
    help="Append a PEP 440 pre-release suffix (a=alpha, b=beta, rc=release-candidate). "
    "Pre-release bumps do not broaden requires_backbone.",
)
def version_bump(segment: str, pre: str | None) -> None:
    """Bump .pkit/VERSION (segment: patch | minor | major | pre).

    With `--pre <kind>`, appends a PEP 440 pre-release suffix
    (`X.Y.Z<kind>1`). Without it, `pre` as the segment increments the
    existing pre-release counter (`1.2.0rc1` -> `1.2.0rc2`). See PRJ-002.
    """
    source_kit = _target_kit()
    if segment == "pre":
        if pre is not None:
            raise click.ClickException(
                "`bump pre` and `--pre <kind>` are mutually exclusive. "
                "Use `bump pre` to increment an existing pre-release counter, "
                "or `bump <segment> --pre <kind>` to start a new pre-release line."
            )
        bump_pre(source_kit)
        return
    bump_version(source_kit, _cast_segment(segment), pre=_cast_pre(pre))


@version.command("promote")
def version_promote() -> None:
    """Drop the pre-release suffix from VERSION (e.g., `1.2.0rc3` -> `1.2.0`).

    Refuses if VERSION has no pre-release suffix. See PRJ-002.
    """
    source_kit = _target_kit()
    promote_version(source_kit)


@version.command("tag")
@click.option(
    "--push",
    is_flag=True,
    default=False,
    help="After tagging, push the new tag to the `origin` remote.",
)
@_allow_foreign_repo_option
def version_tag(push: bool, allow_foreign_repo: bool) -> None:
    """Tag the commit the last final release landed as `v<version>` (PRJ-004).

    The commit is the newest at or before HEAD on the default branch's
    first-parent history that changed .pkit/VERSION, and the version is the one
    it records, so every way of tagging a final release tags one commit (ADR-092
    point 6). It refuses, tagging nothing, where HEAD is off that history, where
    that commit records no final release version, and where the tag exists
    locally or, with `--push`, on `origin`.

    With `--push` the cross-repository guard runs first, before the tag is
    made: in another repository than the session's anchor's it asks at a
    terminal and refuses without one, unless `--allow-foreign-repo` confirms
    it. A tag made only locally needs no guard.
    """
    source_kit = _target_kit()
    clearance = (
        _cleared_at_entry(
            source_kit.parent, allow_foreign_repo, unchanged="Nothing was tagged or pushed."
        )
        if push
        else None
    )
    tag_version(source_kit, push=push, clearance=clearance)


@version.command("untag")
@click.option(
    "--push",
    is_flag=True,
    default=False,
    help="Also delete the tag on the `origin` remote.",
)
@_allow_foreign_repo_option
def version_untag(push: bool, allow_foreign_repo: bool) -> None:
    """Remove the `v<version>` tag matching .pkit/VERSION (local; --push for remote).

    Refuses a release candidate's tag, `v<X.Y.Z>rc<N>`, which is never moved or
    deleted: a candidate is withdrawn by the tag `withdrawn/v<X.Y.Z>rc<N>` on its
    commit instead (ADR-092 point 4).

    With `--push` the cross-repository guard runs first, before either tag is
    deleted, as for `version tag --push`.
    """
    source_kit = _target_kit()
    clearance = (
        _cleared_at_entry(source_kit.parent, allow_foreign_repo, unchanged="No tag was deleted.")
        if push
        else None
    )
    untag_version(source_kit, push=push, clearance=clearance)


@version.command("unbump")
def version_unbump() -> None:
    """Revert the most recent `bump`: narrow requires_backbone + rewrite VERSION.

    Order: run `pkit version untag` first; unbump refuses while the tag
    for the current VERSION still exists locally. Refuses when the prior
    version cannot be determined unambiguously (e.g., pre-release, pre-1.0
    boundary) — set VERSION by hand in that case.
    """
    source_kit = _target_kit()
    unbump_version(source_kit)


def _cast_segment(value: str) -> Segment:
    """Click's `Choice` already validates; this widens str → Segment for the type checker."""
    if value == "patch":
        return "patch"
    if value == "minor":
        return "minor"
    return "major"


def _cast_pre(value: str | None) -> PreKind | None:
    """Click's `Choice` already validates; widen str → PreKind for the type checker."""
    if value is None:
        return None
    if value == "a":
        return "a"
    if value == "b":
        return "b"
    return "rc"


@main.group()
def release() -> None:
    """Declared, release-driven version writes (PRJ-002).

    Feature branches *declare* version intent with changeset files under
    `.changes/unreleased/`; this group is the sole writer of version state,
    designed to run on `main` via a release PR. See `.pkit/release/README.md`.
    """


#: The `--pre` option `release plan` and `release apply` take, and what it asks for.
_PRE_HELP = (
    "A release candidate, planned from the commit this runs at, the versions it records "
    "and the changesets pending in its tree, each moved version with the suffix rcN "
    "(ADR-092 point 2). Refused where the default branch's head on origin is not in that "
    "commit's history."
)


@release.command("plan")
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    default=False,
    help="Emit the computed release as JSON (for the release-PR automation).",
)
@click.option("--pre", is_flag=True, default=False, help=_PRE_HELP)
def release_plan(as_json: bool, pre: bool) -> None:
    """Preview the release computed from pending changesets (read-only).

    Refuses, as `apply` does, a release it would refuse: a declaration it cannot
    write, a range on a capability that would exclude the version the release
    writes or carries for it (PRJ-002 D4), or a migration script stranded in a
    folder at or below its tier's fixed version (ADR-092 point 8).

    With `--pre`, the release candidate a cut at HEAD would write, refused as
    `apply --pre` refuses it: its number, one past the highest any candidate tag
    on origin carries (ADR-092 point 3), and the base it would record (point 9)."""
    import json

    source_kit = _target_kit()
    if pre:
        candidate = release_candidate.plan_candidate(source_kit)
        if as_json:
            summary = release_summary(
                source_kit,
                candidate.written(),
                warnings=migration_dir_mismatches(source_kit, candidate.plan),
            )
            summary["candidate"] = {
                "version": candidate.version,
                "number": candidate.number,
                "tag": candidate.tag,
            }
            summary["base"] = json.loads(candidate.base.text())
            click.echo(json.dumps(summary, indent=2))
            return
        _print_candidate(source_kit, candidate)
        return
    refuse_stranded_scripts(source_kit.parent)
    plan = compute_release(source_kit)
    if as_json:
        click.echo(json.dumps(release_summary(source_kit, plan), indent=2))
        return
    _print_release_plan(plan)
    _warn_migration_mismatches(source_kit, plan)


@release.command("apply")
@click.option(
    "--tag",
    is_flag=True,
    default=False,
    help="With --pre, tag the candidate's commit v<candidate>. Without it, refused before "
    "anything is written: a final release is tagged once its release PR merges, by `pkit "
    "version tag --push` on main (ADR-092 point 6).",
)
@click.option(
    "--push",
    is_flag=True,
    default=False,
    help="Refused with --pre: a candidate's tag is pushed only once the wheel built from "
    "its commit is checked (ADR-089 point 9). Without --pre it changes nothing, since apply "
    "then cuts no tag: a final release's tag is pushed by `pkit version tag --push` once its "
    "release PR merges (ADR-092 point 6).",
)
@click.option("--pre", is_flag=True, default=False, help=_PRE_HELP)
@click.option(
    "--no-broaden",
    is_flag=True,
    default=False,
    help="Skip widening released components' requires_backbone to cover the "
    "current backbone. Default is to broaden (releasing under backbone X "
    "asserts compatibility with X); pass this to keep an upper bound as "
    "authored. A floor a changeset declares is still raised, and an upper bound "
    "on a capability a changeset declares is still widened.",
)
@click.option("--yes", is_flag=True, default=False, help="Skip the confirmation prompt (CI).")
@_allow_foreign_repo_option
def release_apply(
    tag: bool, push: bool, pre: bool, no_broaden: bool, yes: bool, allow_foreign_repo: bool
) -> None:
    """Consume changesets and write versions + changelog (the release write).

    The sole main-only writer of version state (PRJ-002 D3). Run from a
    release PR against `main` — not on every merge. Tagging is a separate,
    anchored step, `pkit version tag`, run once the release PR merges: `--tag`
    is refused before anything is written (ADR-092 point 6).

    On a component release, widens that component's `requires_backbone` to
    cover the repo's current backbone (the version being released under) unless
    `--no-broaden` is given; a backbone release widens every component as
    before. Both are widen-only. A changeset declaring `requires_backbone`
    raises its component's floor — to the backbone the release ships for
    `release`, or to the already-shipped `X.Y.Z` it names — raise-only, not
    skipped by `--no-broaden`, and stated in the component's changelog entry; a
    raise that would leave a range admitting no backbone refuses the release
    before anything is written, and one whose range would exclude the backbone
    the release ships (an upper bound `--no-broaden` keeps) is warned of before
    the confirmation. A changeset declaring `requires_capabilities` raises its
    component's floor on each capability it names the same way — to the version
    this release writes for that capability for `release`, or to the
    already-shipped `X.Y.Z` it names — and a raise that would leave the entry's
    range admitting no version refuses the release. A changeset declaring
    `runs_on_capabilities`, or a `release` floor, widens the entry's upper bound
    to admit the version this release writes for that capability, up to the next
    major; `--no-broaden` skips neither. A release that would leave a range on a
    capability excluding the version it writes or carries for it is refused
    before anything is written, naming both (PRJ-002 D4). So is a release that
    would ship a migration script stranded in a folder at or below its tier's
    fixed version, naming a folder to move it to (ADR-092 point 8). See
    `.pkit/release/README.md`.

    A release that moves a version ends by printing the trailer line naming
    the commit its plan read, `Release-plan-commit: <commit>`: commit the
    release with it, and open its PR with it in the body, so `pkit release
    merge` lands it only onto that commit (ADR-092 point 6).

    With `--pre`, it cuts a release candidate from the commit it runs at
    (ADR-092 point 2), as `plan --pre` shows it: each version the release moves
    with the suffix rcN, the broaden and each declared upper bound as the final
    release writes them, and the changelog section headed by the candidate's
    version. It raises no floor and consumes no changeset (PRJ-002 D4). It
    records the cut's base in `src/project_kit/candidate_base.json` (ADR-092
    point 9), and commits the writes on no branch, leaving HEAD detached there.
    `--tag` tags that commit `v<candidate>`; the tag is pushed only once the
    wheel built from it is checked (ADR-089 point 9).
    """
    if pre:
        if push:
            raise click.ClickException(
                "refusing `--push` with `--pre`: a candidate's tag is pushed only once the "
                "wheel built from its commit is checked (ADR-089 point 9). Run without it, "
                "and push the tag alone after the check. Nothing was written."
            )
    else:
        refuse_final_release_tag(tag)
    source_kit = _target_kit()
    if pre:
        _cut_candidate(source_kit, tag=tag, broaden=not no_broaden, yes=yes)
        return
    refuse_stranded_scripts(source_kit.parent)
    plan = compute_release(source_kit)
    _print_release_plan(plan)
    _warn_migration_mismatches(source_kit, plan)
    broaden = not no_broaden
    # Before the confirmation: an empty raised range refuses here, and a range that
    # excludes the backbone the release ships is shown with the plan it belongs to.
    for warning in check_raised_ranges(plan, broaden=broaden):
        click.echo(f"warning: {warning}", err=True)
    if plan.is_empty:
        apply_release(source_kit, plan, broaden=broaden)
        return
    if not yes:
        from project_kit.project_config import confirm_at_terminal

        flags = [flag for flag, given in (("--push", push), ("--no-broaden", no_broaden)) if given]
        rerun = shlex.join(["pkit", "release", "apply", *flags, "--yes"])
        confirm_at_terminal(
            "Write these versions and consume the changesets?",
            abort=True,
            refusal="refusing to release: stdin is not a terminal and --yes was not given, so "
            "nobody confirmed it (#2003). Nothing was written. To release non-interactively, "
            f"run:\n  {rerun}",
        )
    apply_release(source_kit, plan, broaden=broaden)
    click.echo(plan_commit_line(plan_commit(source_kit.parent)))


@release.command("check")
@click.option(
    "--base",
    metavar="REF",
    default=None,
    help="Diff base for surface detection (the PR base ref). Default: $PKIT_CHECK_BASE, else "
    "the default branch (`pkit repository base` shows it).",
)
@click.option(
    "--skip",
    is_flag=True,
    default=None,
    help="Escape hatch: pass unconditionally. Also honoured via the "
    "PKIT_CHANGESET_SKIP env var (wired from the `skip-changeset` PR label).",
)
def release_check(base: str | None, skip: bool | None) -> None:
    """CI guard: fail if the diff touches a component's surface and adds or edits
    no changeset naming it, or the PR declares a `requires_backbone` or
    `requires_capabilities` floor, or a `runs_on_capabilities` upper bound, for a
    component it neither touches nor moves, or edits the range of an existing
    `requires_capabilities` entry other than to correct one that excludes the
    version the tree carries (PRJ-002 D1). In the methodology's source
    repository, fail too where HEAD's tree records a pre-release version, in
    `.pkit/VERSION` or a component's `package.yaml`, unless HEAD is a release
    candidate's own commit, the one its tag names (ADR-089 point 3).

    The diff is taken from where HEAD left the base — REF, else
    $PKIT_CHECK_BASE, else the default branch (COR-054); a base that resolves
    nowhere refuses the run with its fix. Escape hatch for the surface check: a
    `none` changeset for the component, or the `skip-changeset` label
    (PKIT_CHANGESET_SKIP env). Surface is a human judgment (PRJ-002 D2) — this
    path heuristic can mis-fire; the override exists. No escape hatch waives
    the floor tie, the range tie or a pre-release version. A pending changeset
    the diff leaves alone — another pull request's — does not count for this
    one, whatever component it names.
    """
    source_kit = _target_kit()
    fork = _settled_base(source_kit.parent, base).fork
    assert fork is not None  # `_settled_base` refuses a base without one
    skip_active = bool(skip) or _env_flag("PKIT_CHANGESET_SKIP")
    result = check_changesets(source_kit, fork, skip=skip_active)

    if result.skipped:
        click.echo(
            "changeset guard: surface check skipped (escape hatch active); "
            "declared floors and range edits still checked."
        )
    elif result.release_exempt:
        click.echo(
            "changeset guard: release PR — diff is only what `pkit release apply` "
            "writes (versions, CHANGELOG, consumed changesets); surface check exempt."
        )
    elif result.touched:
        click.echo(f"changeset guard: touched {', '.join(result.touched)}")
    for edit in result.range_edits:
        if edit.corrects:
            click.echo(
                f"changeset guard: {edit.dependent}'s range on {edit.capability}, "
                f"{edit.before} -> {edit.after}, corrects a range that excludes the version "
                "the tree carries (PRJ-002 D1) — ok."
            )
    if result.ok:
        if result.skipped or result.release_exempt:
            click.echo(
                "changeset guard: every floor this diff declares rides on its component — ok."
            )
        else:
            click.echo(
                "changeset guard: every touched component has a changeset in this diff — ok."
                if result.touched
                else "changeset guard: no surface-touched components — ok."
            )
        return
    problems: list[str] = []
    if not result.surface_ok:
        problems.append(
            "surface change without a changeset for: "
            + ", ".join(result.missing)
            + ".\n  Only a changeset this diff adds or edits counts, once committed: a pending "
            "changeset the diff leaves alone declares another pull request's change, not "
            "this one's, even when it names the same component."
            "\n  Add one with `changie new` (per .pkit/release/README.md), hand-write a "
            "changeset under .changes/unreleased/, drop a `none` changeset if it moves no "
            "user-facing surface, or apply the `skip-changeset` label."
            "\n  Decision-only PR (COR/PRJ/ADR/DEC)? Declare `none` for a design-ahead "
            "decision (the feature ships in a later PR) or a real changeset for a "
            "self-executing rule change — see PRJ-002."
        )
    if result.stray_floors:
        problems.append(
            "a floor or upper bound declared for a component this diff neither touches nor "
            "moves:\n"
            + "\n".join(
                f"  {cs.path.name}: {cs.component!r} (kind: {cs.segment}, "
                + ", ".join(_declared_floors(cs))
                + ")"
                for cs in result.stray_floors
            )
            + "\n  A floor or bound changes what the component requires, so it rides on a "
            "change to the component or on a release of it: declare it in the changeset of "
            "the pull request that changes the component, or — for a need found after the "
            "component shipped — on a changeset that moves its version (patch or above). "
            "The `skip-changeset` label does not waive this — see PRJ-002 D4."
        )
    if result.refused_ranges:
        problems.append(
            "a range of an existing requires_capabilities entry edited on a branch:\n"
            + "\n".join(f"  {edit.problem}" for edit in result.refused_ranges)
            + "\n  To move a floor or an upper bound, declare it on a changeset of the dependent "
            "that moves its version, and the release writes it. A branch edits a range only to "
            "correct one that excludes the version the tree carries — see .pkit/release/"
            'README.md, "Correcting a range that excludes a carried version". The '
            "`skip-changeset` label does not waive this."
        )
    if result.pre_releases:
        problems.append(
            "a pre-release version in a tree bound for the default branch, which holds release "
            "versions alone (ADR-089 point 3):\n"
            + "\n".join(f"  {each.named}" for each in result.pre_releases)
            + "\n  A release candidate's versions live only in its tag, on a commit no branch "
            "holds (ADR-089 point 1): give each file back its release version. The "
            "`skip-changeset` label does not waive this."
        )
    raise click.ClickException("\n".join(problems))


@release.command("check-queue")
@click.option(
    "--base",
    metavar="REF",
    default=None,
    help="The merge group's base. Default: $PKIT_CHECK_BASE, else the default branch "
    "(`pkit repository base` shows it).",
)
@click.option(
    "--head",
    "head_rev",
    metavar="REV",
    default="HEAD",
    show_default=True,
    help="The merge group's head: the merge the queue is about to make.",
)
def release_check_queue(base: str | None, head_rev: str) -> None:
    """The queue's check: fail if a release a squashing merge queue's merge
    holds would not land what its release step wrote onto the commit its
    plan read (ADR-092 point 6).

    Judges each commit from where REV left the base — REF, else
    $PKIT_CHECK_BASE, else the default branch (COR-054) — to REV, on REV's
    first-parent line, whose subject is a `chore(release):` one: the squash
    commit the queue made of a release PR. Each lands sound where its parent
    is the commit the trailer line in its own message names
    (`Release-plan-commit: <commit>`), and its change from that commit holds
    only what `pkit release apply` writes and the answer files it adds. A
    commit without the trailer line fails too. Reads git alone: no fetch and
    no pull request. Binds where a project's required check runs it on the
    queue's merge.
    """
    source_kit = _target_kit()
    fork = _settled_base(source_kit.parent, base, head_rev=head_rev).fork
    assert fork is not None  # `_settled_base` refuses a base without one
    judged = check_queue(source_kit, fork, head_rev)
    if not judged:
        click.echo("queue check: no release commit in this merge — ok.")
        return
    refused = [each for each in judged if each.problem is not None]
    for each in judged:
        verdict = "lands sound" if each.problem is None else f"does not land sound: {each.problem}"
        click.echo(f"queue check: {each.commit[:12]} {each.subject} — {verdict}")
    if refused:
        from project_kit.release import RUN_THE_RELEASE_AGAIN

        raise click.ClickException(
            f"{len(refused)} release commit(s) in this merge would not land what their release "
            f"step wrote onto the commit their plan read. {RUN_THE_RELEASE_AGAIN}"
        )
    click.echo("queue check: every release commit in this merge lands sound — ok.")


@release.command("lint")
@click.option(
    "--skip",
    is_flag=True,
    default=None,
    help="Escape hatch: pass the format checks unconditionally (a requires_backbone, "
    "requires_capabilities or runs_on_capabilities field is still checked). Also "
    "honoured via the PKIT_CHANGELOG_LINT_SKIP env var.",
)
def release_lint(skip: bool | None) -> None:
    """Format lint: the OBJECTIVE changeset + CHANGELOG.md format subset.

    Checks the mechanically-verifiable subset only — a changeset's category is
    a Keep-a-Changelog group, its body is a non-empty sentence (not a bare
    reference, capitalized, period-ended), a `requires_backbone` floor field
    says `release` — in a release that ships a release version of the backbone
    — or names a backbone release the tree records (a `CHANGELOG.md` release
    heading, or the backbone it carries), at or below the backbone it carries,
    on a version-moving changeset of a capability or adapter whose range is
    `">=X.Y.Z,<A.B.C"` or `">=X.Y.Z"`, a `requires_capabilities` field names,
    for each capability the component lists once with such a range, `release` —
    when a pending changeset moves that capability — or a release of it the
    tree records at or below the version the tree carries, a
    `runs_on_capabilities` field names `release` for each such capability, on a
    version-moving changeset, when a pending changeset moves it, and
    `CHANGELOG.md` headings are well-formed. It does
    *not* judge plain language / jargon — that is the guide plus review. A
    reminder, not a proof; see `.pkit/release/README.md`.

    Reads committed files only (no PR context), so it runs in the shared check
    aggregator. Escape hatch: `--skip` or the PKIT_CHANGELOG_LINT_SKIP env var —
    except for the floor fields, which the release itself refuses: an invalid
    one fails the lint either way, since it would block every later release on
    main.
    """
    source_kit = _target_kit()
    skip_active = bool(skip) or _env_flag("PKIT_CHANGELOG_LINT_SKIP")
    result = lint_release_format(source_kit, skip=skip_active)

    if result.ok:
        click.echo(
            "changelog lint: skipped (escape hatch active)."
            if result.skipped
            else "changelog lint: changesets + CHANGELOG.md are well-formed — ok."
        )
        return
    shown = result.floor_violations + ([] if result.skipped else result.violations)
    detail = "\n".join(f"  {v.source}: {v.message}" for v in shown)
    advice = (
        "\n  The escape hatch is active, but it does not cover a requires_backbone, "
        "requires_capabilities or runs_on_capabilities field: the release refuses one it "
        "cannot write, which blocks every later release on main. Fix the field."
        if result.skipped
        else "\n  Fix the entries above, or apply the escape hatch (--skip / "
        "PKIT_CHANGELOG_LINT_SKIP) if an objective rule mis-fired — it does not "
        "cover a requires_backbone, requires_capabilities or runs_on_capabilities "
        "field. See the format guide in .pkit/release/README.md."
    )
    raise click.ClickException(
        "changeset / changelog format problems (the objective subset):\n" + detail + advice
    )


@release.command("merge")
@click.argument("pr", type=int)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Report what would be merged without merging.",
)
@click.option(
    "--no-wait",
    is_flag=True,
    default=False,
    help="Where the base merges through a queue: return once the PR is queued (exit 4). "
    "Run the same command again once it has merged to delete its head branch.",
)
@click.option(
    "--wait-minutes",
    type=click.FloatRange(min=0),
    default=None,
    metavar="MINUTES",
    help="Where the base merges through a queue: how long to wait for the queue to merge "
    f"the PR. Default: {_QUEUE_WAIT_DEFAULT}.",
)
@click.option(
    "--force",
    is_flag=True,
    default=False,
    help="Where the base merges through a queue: enqueue a head the queue already dropped. "
    "Without it, such a head is refused until new commits are pushed.",
)
@_allow_foreign_repo_option
def release_merge(
    pr: int,
    dry_run: bool,
    no_wait: bool,
    wait_minutes: float | None,
    force: bool,
    allow_foreign_repo: bool,
) -> None:
    """Merge a release PR — the sanctioned path for a `chore(release):` PR.

    A release PR closes no issue, so a merge gate that requires one refuses
    it. This verb is the release flow's own merge: it is guarded to
    `release/*` heads (a PR on another head is refused, pointing at
    `pkit pull-request land`), merges only when the PR is
    open, mergeable, and its required checks are green, and lands it as one
    squash commit whose subject is the PR title — through the base's merge queue
    where it has one — deleting the head branch once GitHub reports the PR
    merged (best-effort; never a fork's head). Exit 4 when the queue still holds
    the PR, or a direct merge could not be confirmed, or a merge or an enqueue
    got no answer and GitHub could not be read since — whether it was made is
    not known: running it again once GitHub answers lands the PR if it has not,
    and deletes the head branch once it has merged. A merge or an enqueue
    with no answer that two readings do not see made exits 1, saying this run
    saw nothing merged, with the reading and the re-run that tell. Every `gh`
    call is bounded, so no stuck call holds the run. Exit 3 when the queue dropped the PR
    or its head moved; nothing is deleted then. A head the queue already
    dropped is not enqueued again without `--force`. In the methodology's
    source repository it refuses, nothing merged, a release PR whose head
    records a pre-release version (ADR-089 point 3). It does **not** tag —
    `release-tag.yml` cuts the backbone tag on the resulting push to `main`
    (PRJ-004). Human-gated: a human decides to run it; nothing auto-merges.

    The cross-repository guard runs first, once, for the merge and the branch
    clean-up alike: in another repository than the session's anchor's it asks
    at a terminal and refuses without one, unless `--allow-foreign-repo`
    confirms it; with no session's anchor, as in a pipeline, it does not fire.
    A dry run never asks: it ends as a run with nobody to ask would, and
    reports how the guard passed.
    """
    if no_wait and wait_minutes is not None:
        raise click.UsageError("--no-wait and --wait-minutes are mutually exclusive.")
    if wait_minutes is not None and not math.isfinite(wait_minutes):
        raise click.BadParameter("not a number of minutes", param_hint="--wait-minutes")
    wait_seconds = 0.0 if no_wait else (wait_minutes * 60 if wait_minutes is not None else None)
    repo_root = _target_kit().parent
    passage = _cleared_at_entry(
        repo_root, allow_foreign_repo, unchanged="Nothing was merged.", dry_run=dry_run
    )
    report = merge_release_pr(
        repo_root,
        pr,
        clearance=passage,
        dry_run=dry_run,
        wait_seconds=wait_seconds,
        force=force,
    )
    click.echo(report.text)
    if dry_run:
        click.echo(f"  cross-repository guard: {passage.describe()}")
    if report.exit_code:
        raise SystemExit(report.exit_code)


@release.command("publish-notes")
@click.argument("version")
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Print the notes that would be published without calling `gh`.",
)
@_allow_foreign_repo_option
def release_publish_notes(version: str, dry_run: bool, allow_foreign_repo: bool) -> None:
    """Publish a notes-only GitHub Release for `v<version>` from CHANGELOG.md.

    Extracts that version's `CHANGELOG.md` section and creates the GitHub
    Release for tag `v<version>` with the section as its body — or updates the
    notes if the Release already exists (idempotent). The Release carries **no
    artifact**: it is a notes overlay on the git-tag install path (PRJ-004),
    never a file / tarball / wheel channel. Repo is derived from the ambient
    `gh` context (no hardcoded owner/repo). A missing tag is a clear error;
    `--dry-run` prints the notes without calling `gh`.

    A release candidate's notes, for a version `X.Y.ZrcN`, are read at its tag,
    its Release is marked a pre-release (ADR-089 point 9), and they end with how
    to try it: `pkit pin <candidate>`, beside the first hop (ADR-092 point 4).

    The cross-repository guard runs first, as for `release merge`: in another
    repository than the session's anchor's it asks at a terminal and refuses
    without one, unless `--allow-foreign-repo` confirms it; with no session's
    anchor, as in a pipeline, it does not fire. A dry run never asks.
    """
    repo_root = _target_kit().parent
    passage = _cleared_at_entry(
        repo_root, allow_foreign_repo, unchanged="Nothing was published.", dry_run=dry_run
    )
    click.echo(publish_release_notes(repo_root, version, clearance=passage, dry_run=dry_run))


@release.command("check-shareable")
@click.argument("component")
def release_check_shareable(component: str) -> None:
    """Check a capability is ready to be consumed externally-sourced (COR-041).

    A pre-sharing lint: before a capability is pulled whole at a pin by another
    repo, it must declare a `version`, a well-formed `package.yaml` manifest,
    and a bounded `requires_backbone` range the consumer's compatibility gate
    can evaluate. This reports pass or the specific gaps, and warns on cheaply
    detectable local-only assumptions (absolute paths / `file://` URLs). It
    checks any component by name — project-neutral, no project-kit specifics.
    """
    source_kit = _target_kit()
    report = check_shareable(source_kit, component)

    for warning in report.warnings:
        click.echo(f"  warning: {warning}")

    if report.ok:
        click.echo(f"shareability check: {component} is ready to be shared — ok.")
        return

    detail = "\n".join(f"  - {gap}" for gap in report.gaps)
    raise click.ClickException(
        f"{component} is not ready to be consumed externally-sourced:\n"
        + detail
        + "\n  Fix the gaps above, then re-run. See COR-041 / .pkit/release/README.md."
    )


def _env_flag(name: str) -> bool:
    """True when an env var is set to a truthy value (`1`/`true`/`yes`)."""
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes"}


def _warn_migration_mismatches(source_kit: Path, plan: ReleasePlan) -> None:
    """Echo any migration-dir prediction warnings (non-fatal; see #465)."""
    for warning in migration_dir_mismatches(source_kit, plan):
        click.echo(f"  warning: {warning}")


def _declared_floors(cs: Changeset) -> list[str]:
    """The floor and bound fields a changeset declares, as the guard names them."""
    floors = [f"requires_backbone: {cs.requires_backbone}"] if cs.requires_backbone else []
    floors.extend(
        f"requires_capabilities: {name}: {value}" for name, value in cs.requires_capabilities
    )
    floors.extend(
        f"runs_on_capabilities: {name}: {value}" for name, value in cs.runs_on_capabilities
    )
    return floors


def _print_candidate(source_kit: Path, candidate: release_candidate.Candidate) -> None:
    """Print the plan of a cut, as the candidate writes it, with its number and base,
    and the migration-dir warnings its release versions give."""
    _print_release_plan(candidate.written())
    base = candidate.base
    click.echo(
        f"Candidate: {candidate.tag}, number {candidate.number}, one past the highest any "
        "candidate tag on origin carries (ADR-092 point 3)."
    )
    click.echo(
        f"Base: {base.commit[:12]}, backbone {base.backbone}, and the version of each of "
        f"{len(base.components)} components there (ADR-092 point 9)."
    )
    _warn_migration_mismatches(source_kit, candidate.plan)


def _cut_candidate(source_kit: Path, *, tag: bool, broaden: bool, yes: bool) -> None:
    """Plan, confirm and cut a release candidate from HEAD (`release apply --pre`)."""
    candidate = release_candidate.plan_candidate(source_kit)
    _print_candidate(source_kit, candidate)
    for warning in check_raised_ranges(candidate.plan, broaden=broaden):
        click.echo(f"warning: {warning}", err=True)
    if not yes:
        from project_kit.project_config import confirm_at_terminal

        flags = ["--pre", *(["--tag"] if tag else []), *([] if broaden else ["--no-broaden"])]
        rerun = shlex.join(["pkit", "release", "apply", *flags, "--yes"])
        confirm_at_terminal(
            f"Cut {candidate.tag} from HEAD, committing it on no branch?",
            abort=True,
            refusal="refusing to cut a candidate: stdin is not a terminal and --yes was not "
            "given, so nobody confirmed it (#2003). Nothing was written. To cut it "
            f"non-interactively, run:\n  {rerun}",
        )
    branch = release_candidate.current_branch(source_kit.parent)
    commit = release_candidate.cut_candidate(source_kit, candidate, tag=tag, broaden=broaden)
    back = f"`git switch {branch}`" if branch else "a switch to the branch you were on"
    if tag:
        click.echo(
            f"Next: build the wheel from {commit[:12]} and check that `pkit --version` names "
            f"{candidate.version}, then push the tag alone: `git push origin "
            f"refs/tags/{candidate.tag}` (ADR-089 point 9). HEAD is detached at the "
            f"candidate; {back} returns."
        )
    else:
        click.echo(
            f"Next: only a tag would hold {commit[:12]}, which no branch holds: tag it "
            f"{candidate.tag}, or let it go. HEAD is detached at the candidate; {back} "
            "returns."
        )


def _print_release_plan(plan: ReleasePlan) -> None:
    if plan.is_empty:
        click.echo("Release plan: no version moves.")
    else:
        click.echo("Release plan:")
        for rel in plan.releases:
            click.echo(
                f"  {rel.component.name}: {rel.old_version} -> {rel.new_version} ({rel.segment})"
            )
            if rel.floor_raise is not None:
                for line in rel.floor_raise.lines:
                    click.echo(f"    {line}")
            for floor in rel.capability_floors:
                for line in floor.lines:
                    click.echo(f"    {line}")
            for bound in rel.capability_bounds:
                for line in bound.lines:
                    click.echo(f"    {line}")
            for note in rel.notes:
                click.echo(f"    - {note}")
    click.echo(f"  changesets to consume: {len(plan.consumed)}")


# Human phrase for each install-target classification, shown in the announcement.
# No phrase calls a non-repository a "git repository" (#787): DUBIOUS_OWNERSHIP is
# a real repo git refused, and PKIT_INSTALL is an adopted project — neither is
# mislabelled, and neither proceeds to an install.
_INIT_REASON_PHRASE: dict[InitTargetReason, str] = {
    InitTargetReason.GIT_ROOT: "git repository root — your current directory",
    InitTargetReason.GIT_SUBFOLDER: "git repository root — you are in a subfolder",
    InitTargetReason.DUBIOUS_OWNERSHIP: "a git repository git could not verify (dubious ownership)",
    InitTargetReason.BROKEN_GIT: "a git repository git cannot open (broken .git)",
    InitTargetReason.PKIT_INSTALL: "an existing project-kit install above your current directory",
    InitTargetReason.NONE: "your current directory — no git repository found above it",
}


def _stdin_is_tty() -> bool:
    """Whether stdin is an interactive terminal.

    Isolated so `pkit init`'s confirm gate is unit-testable: a piped
    `yes | pkit init` has a non-tty stdin and must be refused, not
    auto-confirmed (issue #780). An absent stdin (`sys.stdin` is None, as when
    the process is started with fd 0 closed) or a closed stream is not a
    terminal either — treated as non-interactive, not a crash (#913).
    """
    stdin = sys.stdin
    if stdin is None:
        return False
    try:
        return stdin.isatty()
    except (ValueError, OSError):  # ValueError: I/O operation on a closed file
        return False


def _confirm_install(target: Path, non_interactive_refusal: str) -> None:
    """Ask before installing into `target`; refuse when no one can answer.

    On a non-interactive stdin the prompt is never shown — the caller's refusal
    message is raised instead, so a piped `yes |` cannot auto-confirm (#780). A
    declined prompt aborts non-zero (`click.Abort`), so a chained next step does
    not run as if the install had happened (#913).
    """
    if not _stdin_is_tty():
        raise click.ClickException(non_interactive_refusal)
    click.confirm(f"Install project-kit into {target}?", default=False, abort=True)


def _announce_init_target(
    target: Path,
    reason: InitTargetReason,
    installs: list[Path],
    *,
    here: bool,
) -> None:
    """Print the resolved install target, why it was chosen, and any existing
    project-kit installs on the path between CWD and the target (issue #780).

    The announcement is `init`'s primary safety mechanism: it makes the target
    visible in *every* case — including the happy path — so a silent install at
    a resolved parent can no longer surprise the operator.
    """
    if here:
        click.echo(f"pkit init -> {target}  (current directory, --here)")
    else:
        click.echo(f"pkit init -> {target}  ({_INIT_REASON_PHRASE[reason]})")
    for install_dir in installs:
        at_target = install_dir.resolve() == target.resolve()
        where = "the target" if at_target else "between here and the target"
        click.echo(f"  found existing install at {install_dir}/.pkit  ({where})")


@main.command()
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help=(
        "Show what would be installed without writing any files or prompting (per "
        "COR-004). Every refusal still applies."
    ),
)
@click.option(
    "--here",
    is_flag=True,
    default=False,
    help=(
        "Install into the current directory instead of a resolved parent. Refused "
        "when the current directory is a subfolder of a git worktree — a .pkit/ "
        "there is unreachable, as every command resolves to the git root — or is "
        "inside an existing project-kit project."
    ),
)
@click.option(
    "--yes",
    is_flag=True,
    default=False,
    help=(
        "Accept the confirm for a target that IS your current directory (a fresh "
        "non-git folder). It will NOT install at a resolved parent — use --root for "
        "that, so a non-interactive run never installs somewhere you are not standing."
    ),
)
@click.option(
    "--root",
    "root",
    type=click.Path(exists=True, dir_okay=True, file_okay=False, path_type=Path),
    default=None,
    help=(
        "Install at this explicit path, non-interactively. The sanctioned way to "
        "install at a resolved parent (e.g. a git repository root) in CI, where a "
        "bare --yes is refused as a footgun. Refused when the path is a subfolder "
        "of a git worktree or inside an existing project-kit project. Mutually "
        "exclusive with --here."
    ),
)
@click.option(
    "--refuse-proposals",
    is_flag=True,
    default=False,
    help=(
        "Write `decisions.refuse-proposals: true` into the new project's configuration, "
        "turning on the landing check's refusal (COR-066 point 4). The flag is the consent."
    ),
)
def init(dry_run: bool, here: bool, yes: bool, root: Path | None, refuse_proposals: bool) -> None:
    """First install: propagation + seed + merge per COR-001 / COR-002 / COR-004.

    Announces the resolved install target and why it was chosen, then confirms
    before installing anywhere other than the current directory (issue #780).
    Validates the resolved target so a broken/vestigial `.git` no longer offers a
    workspace folder as a root, and guides rather than silently installing into a
    repository git cannot verify (issue #787).
    """
    refuse_inside_migration("init")
    cwd = Path.cwd()

    if here and root is not None:
        raise click.ClickException(
            "Pass either --here or --root <path>, not both — they name different install targets."
        )

    # An explicit --root is the operator naming the target unambiguously — the
    # sanctioned non-interactive install-at-a-parent path (#787). It bypasses the
    # resolution-driven confirm and the cwd-to-target split-brain scan (which exist
    # to stop a *silent* install at a resolved parent), but not the checks on the
    # target itself: the shadowed-target refusal, the existing-.pkit refusal (an
    # already-adopted redirect or a stray .pkit, #913), and install_kit's own.
    if root is not None:
        target = root.resolve()
        # Resolve from the target as a steady-state command run there would. If
        # that lands anywhere but the target, a .pkit/ there is shadowed: below a
        # git worktree root (dubious or broken included) it is unreachable, and
        # below an install-marked ancestor it is a second, nested install. ADR-001
        # refuses both; explicit consent does not make the install usable (#914).
        enclosing_root, root_reason = resolve_init_target(target)
        if enclosing_root != target:
            if root_reason == InitTargetReason.PKIT_INSTALL:
                raise click.ClickException(
                    f"--root refused: {target} is inside the project-kit project at "
                    f"{enclosing_root}.\n"
                    f"       A second, nested install is not supported. Run "
                    f"{sync_remedy(enclosing_root, cwd)} to refresh that project."
                )
            if router.looks_like_pkit_install(enclosing_root / ".pkit"):
                raise click.ClickException(
                    f"--root refused: {target} is a subfolder of the git repository "
                    f"rooted at {enclosing_root},\n"
                    f"       which is already a project-kit project. A .pkit/ here would "
                    f"be unreachable — every\n"
                    f"       pkit command resolves to the git root. Run "
                    f"{sync_remedy(enclosing_root, cwd)} to refresh that project."
                )
            raise click.ClickException(
                f"--root refused: {target} is a subfolder of the git repository rooted "
                f"at {enclosing_root}.\n"
                f"       A .pkit/ created there would be unreachable — every pkit command "
                f"resolves to the\n"
                f"       git root, not this subfolder. Run `pkit init --root "
                f"{shlex.quote(str(enclosing_root))}` to install\n"
                f"       there, or make this folder its own git repository first."
            )
        # A .pkit entry at the target itself: a real install redirects to sync, a
        # stray one is named and must be moved aside (#913). Checked after the
        # shadow refusal, whose remedy is the right one for a shadowed target (a
        # shadowed install's `pkit sync` would resolve to the enclosing root). The
        # sync redirect names the target's location when cwd is outside it.
        refuse_if_pkit_present(target, cwd)
        # The target is itself a repository git will not vouch for. --root is the
        # escape the guided flow's refusal names, so install — but say what git
        # said, so a CI run does not install into an unverified tree unannounced.
        if root_reason == InitTargetReason.DUBIOUS_OWNERSHIP:
            click.echo(
                f"⚠ WARNING: {target} is a git repository git refused to verify "
                f"(dubious ownership / safe.directory).\n"
                f"       Proceeding because --root is explicit. If you trust its owner, "
                f"let git use it with:\n"
                f"       git config --global --add safe.directory {shlex.quote(str(target))}"
            )
        elif root_reason == InitTargetReason.BROKEN_GIT:
            click.echo(
                f"⚠ WARNING: {target} has a .git that git cannot open (a broken or "
                f"partial repository).\n"
                "       Proceeding because --root is explicit. Run `git -C "
                f"{shlex.quote(str(target))} "
                f"status` to see why."
            )
        click.echo(f"pkit init -> {target}  (explicit target, --root)")
        install_kit(target, dry_run=dry_run, refuse_proposals=refuse_proposals)
        return

    target, reason = resolve_init_target(cwd)

    # A structurally-real repository git refused to verify (dubious ownership /
    # safe.directory — routine in Docker / CI / sudo trees). Never silently drop a
    # shadowed .pkit/ inside it; guide the operator to the fix (#787). Fires ahead
    # of --here: installing at cwd here is exactly the shadowing footgun.
    if reason == InitTargetReason.DUBIOUS_OWNERSHIP:
        _announce_init_target(target, reason, [], here=here)
        # Already adopted (a Docker / CI checkout owned by another user): `--root`
        # would only refuse as already installed, so the remedy is the ownership
        # fix, then `pkit sync`. A stray non-install .pkit keeps the `--root`
        # remedy — that run names the stray entry and how to clear it (#913).
        if router.looks_like_pkit_install(target / ".pkit"):
            raise click.ClickException(
                f"{target} is already a project-kit project, but git refused to verify "
                f"its repository\n"
                f"       (dubious ownership / safe.directory). If you trust its owner, let "
                f"git use it with\n"
                f"       `git config --global --add safe.directory "
                f"{shlex.quote(str(target))}`, then run {sync_remedy(target, cwd)}\n"
                f"       to refresh the project."
            )
        raise click.ClickException(
            f"{target} looks like a git repository, but git refused to verify it "
            f"(dubious ownership / safe.directory).\n"
            f"       project-kit will not install a shadowed .pkit/ inside a repository "
            f"it cannot confirm.\n"
            f"       Fix the ownership (e.g. `git config --global --add safe.directory "
            f"{shlex.quote(str(target))}`) and\n"
            f"       re-run, or install there anyway with `pkit init --root "
            f"{shlex.quote(str(target))}`."
        )

    # A structurally-real repository git cannot open for a reason other than
    # ownership (a corrupt HEAD, a dangling worktree pointer). The safe.directory
    # remedy would fix nothing, so name the actual problem (#914). Refused like the
    # dubious case: installing inside a repository nobody can confirm is the same
    # shadowing footgun, and --here does not override it.
    if reason == InitTargetReason.BROKEN_GIT:
        _announce_init_target(target, reason, [], here=here)
        # Already adopted: as for dubious ownership, `--root` would refuse as
        # already installed, so the remedy is repairing the .git, then `pkit sync`
        # (#913). Removing the .git is not offered — it holds the project's history.
        if router.looks_like_pkit_install(target / ".pkit"):
            raise click.ClickException(
                f"{target} is already a project-kit project, but git cannot open its "
                f".git — a broken or\n"
                f"       partial repository. Run `git -C {shlex.quote(str(target))} status` "
                f"to see why and repair\n"
                f"       that .git, then run {sync_remedy(target, cwd)} to refresh the "
                f"project."
            )
        raise click.ClickException(
            f"{target} has a .git that git cannot open — a broken or partial "
            f"repository.\n"
            f"       project-kit will not install inside a repository it cannot "
            f"confirm.\n"
            f"       Run `git -C {shlex.quote(str(target))} status` to see why, then repair or "
            "remove "
            f"that .git and\n"
            f"       re-run, or install there anyway with `pkit init --root "
            f"{shlex.quote(str(target))}`."
        )

    # --here is refused when CWD is a strict subfolder of a git worktree — the
    # topology where a .pkit/ at CWD is unreachable, because every command resolves
    # to the git root, not the subfolder — and when CWD is inside an existing
    # install (a nested second install, ADR-001). At a git root or in a fresh
    # non-git folder it is honored (an explicit install at cwd).
    if here:
        if reason == InitTargetReason.GIT_SUBFOLDER and router.looks_like_pkit_install(
            target / ".pkit"
        ):
            raise click.ClickException(
                f"--here refused: the current directory is a subfolder of the git "
                f"worktree rooted at {target},\n"
                f"       which is already a project-kit project. A .pkit/ here would be "
                f"unreachable — every\n"
                f"       pkit command resolves to the git root. Run "
                f"{sync_remedy(target, cwd)} to refresh that project."
            )
        if reason == InitTargetReason.GIT_SUBFOLDER:
            raise click.ClickException(
                f"--here refused: the current directory is a subfolder of the git "
                f"worktree rooted at {target}.\n"
                f"       A .pkit/ created here would be unreachable — every pkit command "
                f"resolves to the\n"
                f"       git root, not this subfolder. Run `pkit init` from {target}, or "
                f"split this\n"
                f"       folder into its own git repository first."
            )
        # The same ancestor-install check the default path runs: an install between
        # cwd and the resolved target (a PKIT_INSTALL ancestor) means a .pkit/ here
        # would be a second, nested install — refused per ADR-001 (#914).
        enclosing = [d for d in scan_pkit_installs(cwd, target) if d.resolve() != cwd.resolve()]
        if enclosing:
            raise click.ClickException(
                f"--here refused: the current directory is inside the project-kit "
                f"project at {enclosing[0]}.\n"
                f"       A second, nested install is not supported. Run "
                f"{sync_remedy(enclosing[0], cwd)} to refresh that project."
            )
        target = cwd

    installs = scan_pkit_installs(cwd, target)
    off_target = [d for d in installs if d.resolve() != target.resolve()]

    _announce_init_target(target, reason, installs, here=here)

    # Already a project-kit project → refuse re-run. `init` is one-shot, not
    # idempotent (COR-004): re-running would resurface seeded content or silently
    # skip already-seeded paths. Recovery flows through `pkit sync`. This is also
    # the PKIT_INSTALL-ancestor redirect (#787): the ancestor is the target and it
    # carries a real install. A stray `.pkit` that is not an install is refused
    # here too, with what is wrong and how to clear it (#913). Fires before the
    # confirm so the operator is never prompted-then-refused for an install that
    # could not proceed anyway (#780).
    refuse_if_pkit_present(target, cwd)

    # An install sits between CWD and the target, but the target has none:
    # installing there would leave two installs straddling CWD (split-brain).
    # This is the observed #780 incident — refuse and point at the explicit
    # --root override (a bare --yes must never install off-cwd, #787).
    if off_target:
        found = off_target[0]
        raise click.ClickException(
            f"refusing to create a second project-kit install.\n"
            f"       Found an existing install at {found}/.pkit,\n"
            f"       but the resolved target {target} has none — installing there would\n"
            f"       leave two installs straddling your current directory (a split-brain).\n"
            f"       That install is shadowed: every pkit command here resolves to the "
            f"git root, so\n"
            f"       neither `pkit sync` nor `pkit init` reaches it. Run "
            f"`pkit init --root {shlex.quote(str(target))}`\n"
            f"       to install at {target} anyway."
        )

    # A target above cwd (a git repository root you are inside): install into it
    # interactively (explicit confirm on a tty), but never via a bare --yes on a
    # non-interactive stdin — that is the CI footgun #787 closes. --dry-run only
    # previews, so it skips the prompt.
    if target.resolve() != cwd.resolve():
        if yes:
            raise click.ClickException(
                f"--yes will not install at {target}, which is not your current "
                f"directory.\n"
                f"       This guards against a non-interactive run installing somewhere "
                f"you are not standing.\n"
                f"       Re-run with `pkit init --root {shlex.quote(str(target))}` to install "
                "there "
                f"explicitly, or cd into it first."
            )
        # Only a git subfolder reaches here (every other off-cwd reason is refused
        # above), and `--here` is refused in a subfolder — so the remedies name
        # the root, never `--here` (#913).
        if not dry_run:
            _confirm_install(
                target,
                f"the install target {target} is not your current directory, and "
                f"stdin is not a terminal.\n"
                f"       Re-run with `pkit init --root {shlex.quote(str(target))}` to "
                f"install there, or run `pkit init`\n"
                f"       from {target}.",
            )
        install_kit(target, dry_run=dry_run, refuse_proposals=refuse_proposals)
        return

    # Target IS the current directory (GIT_ROOT, --here, or a fresh non-git
    # folder). NONE still confirms — a fresh non-git folder offers to init here;
    # --yes / --here accept it, --dry-run previews. GIT_ROOT / --here install
    # straight (installing where you stand is never a footgun).
    if reason == InitTargetReason.NONE and not yes and not here and not dry_run:
        _confirm_install(
            target,
            f"no git repository found and stdin is not a terminal.\n"
            f"       Re-run with --yes to install project-kit into {target}.",
        )

    install_kit(target, dry_run=dry_run, refuse_proposals=refuse_proposals)


@main.command()
@click.option("--json", "as_json", is_flag=True, default=False, help="Write a JSON document.")
@click.option(
    "--check-release", is_flag=True, default=False, help="Also look up the latest release."
)
def status(as_json: bool, check_release: bool) -> None:
    """Show how project-kit is wired in this project (read-only).

    A part that cannot be read says "could not tell", with the reason.
    """
    report_status(as_json=as_json, check_release=check_release)


@main.group("report", invoke_without_command=True)
@click.option("--tree", is_flag=True, help="Show each report with its tracked-by fixes nested.")
@click.pass_context
def report(ctx: click.Context, tree: bool) -> None:
    """Report a bug, change-request, or feedback about pkit (per PRJ-008 / ADR-047).

    With no subcommand, lists your reports and their states (flat; `--tree` nests
    each report's tracked-by fixes).

    Agent-assisted composing is the paired flow (per COR-005): the
    `report-author` skill draws out an actionable description and drives these
    verbs — reach for it rather than hand-composing (#665).
    """
    if ctx.invoked_subcommand is None:
        _run_report_list(tree=tree)


def _run_report_list(*, tree: bool = False) -> None:
    from project_kit.report import (
        REPORT_TARGET,
        gh_authenticated,
        list_my_reports,
        list_my_reports_tree,
        local_reported_notes,
        posting_account,
    )

    if not gh_authenticated():
        click.echo(
            "Listing your reports needs `gh` auth. Meanwhile, view them at\n"
            f"    https://github.com/{REPORT_TARGET}/issues?q=is%3Aissue+author%3A%40me"
        )
        return
    # Whose reports: the acting account, or none named (ADR-094 point 6).
    reading = posting_account()
    if reading.account is None:
        raise click.ClickException(
            f"pkit cannot tell whose reports to list: {reading.because()}. Nothing was listed."
        )

    # The one-tracking-truth cross-tag (#664): a row whose issue a local
    # reported/ note references is tagged [note: <slug>] — derived live,
    # never stored. The same notes also feed membership (#681): the list
    # functions union in locally-reported issues that carry no upstream
    # provenance marker (raw-gh-filed reports like #660).
    target_root = find_target_root()
    notes = local_reported_notes(target_root, REPORT_TARGET) if target_root else {}

    if tree:
        rows = list_my_reports_tree(REPORT_TARGET, target_root, account=reading.account)
        if rows is None:
            raise click.ClickException("could not read your reports (gh error).")
        if not rows:
            click.echo("No reports yet — file one with `pkit report bug|feedback|change-request`.")
            return
        click.echo(f"Your reports to {REPORT_TARGET}:\n")
        for r, tracked in rows:
            click.echo(f"  {_report_row(r, _report_title(r, note=notes.get(r.number)))}")
            for n, fix in tracked.items():
                click.echo(f"      └ {_tracked_fix_row(n, fix)}")
        return

    reports = list_my_reports(REPORT_TARGET, target_root, account=reading.account)
    if reports is None:
        raise click.ClickException("could not read your reports (gh error).")
    if not reports:
        click.echo("No reports yet — file one with `pkit report bug|feedback|change-request`.")
        return
    click.echo(f"Your reports to {REPORT_TARGET}:\n")
    for r in reports:
        click.echo(f"  {_report_row(r, _report_title(r, note=notes.get(r.number)))}")


def _report_row(r, title: str) -> str:
    """One report-list row (#678): number + kind + state + the rendered
    `title`, plus the report's OWN issue URL when the list query resolved it —
    so a row links straight to its issue, matching the tracked-fix rollup.
    A summary without a URL renders without the parenthetical."""
    row = f"#{r.number:<5} {r.kind:<15} {r.state:<12} {title}"
    return f"{row}  ({r.url})" if r.url else row


def _report_title(r, note: str | None = None) -> str:
    """Render a report's title, tagged with its project marker (`[project]`,
    ADR-050), a `(filed for you)` marker when attributed, and the local
    reported-note cross-tag (`[note: <slug>]`, #664) when a reported/
    scratchpad note references the issue."""
    title = f"{r.title}  [{r.project}]" if r.project else r.title
    if r.attributed:
        title = f"{title}  (filed for you)"
    return f"{title}  [note: {note}]" if note else title


def _tracked_fix_row(n: int, fix) -> str:
    """One Tracked-by rollup row (#664): number + state, plus the fix's title
    and URL when the read resolved them — so the reader learns WHAT is fixing
    them without a browser round-trip. Offline/unresolved degrades to
    number + state."""
    if fix.title or fix.url:
        return f"#{n:<6} {fix.state:<12} {fix.title}  ({fix.url})"
    return f"#{n:<6} {fix.state}"


@report.command("show")
@click.argument("number", type=int)
def report_show(number: int) -> None:
    """Show one report's state, maintainer comments, and its tracked-by fixes."""
    from project_kit.report import REPORT_TARGET, gh_authenticated, show_report

    if not gh_authenticated():
        click.echo(
            f"View it at https://github.com/{REPORT_TARGET}/issues/{number} "
            "(`gh` auth needed for CLI detail)."
        )
        return
    detail = show_report(REPORT_TARGET, number)
    if detail is None:
        raise click.ClickException(f"could not read report #{number} on {REPORT_TARGET}.")
    # An honest fallback for an issue the classifier can't place (no report
    # label, marker, or title prefix) — "report" here used to masquerade as a
    # kind (#663; pre-classifier-update #660 rendered that way).
    kind = detail["kind"] or "unclassified"
    click.echo(f"#{detail['number']}  {kind}  {detail['state']}  {detail['title']}")
    tracked = detail["tracked_by"]
    if tracked:
        click.echo("\n  Tracked by (the issues that will fix it):")
        for n, fix in tracked.items():
            click.echo(f"    {_tracked_fix_row(n, fix)}")
    comments = detail["comments"]
    if comments:
        last = comments[-1]
        first_line = (str(last.get("body") or "").strip().splitlines() or [""])[0]
        click.echo(f"\n  {len(comments)} maintainer comment(s); latest: {first_line}")


def _require_report_target() -> str:
    """Gate the maintainer side to running inside the report-target repo."""
    from project_kit.report import REPORT_TARGET, in_report_target

    if not in_report_target():
        raise click.ClickException(
            "the maintainer side (inbox/link/unlink) runs only inside the report "
            f"target repo ({REPORT_TARGET}). Cd into it and retry."
        )
    return REPORT_TARGET


@report.command("inbox")
@click.option(
    "--kind",
    type=click.Choice(["bug", "feedback", "change-request"]),
    default=None,
    help="Show only reports of this kind.",
)
@click.option(
    "--group-by",
    "group_by",
    type=click.Choice(["project"]),
    default=None,
    help="Group reports by the body marker's project= key (ADR-050; reports "
    "without one group under '(no project)').",
)
@click.option(
    "--resolved",
    is_flag=True,
    default=False,
    help="List open feedbacks/change-requests whose Tracked-by issues are all "
    "closed, and prompt (interactively) to comment + close each. Never closes "
    "without a per-report confirm.",
)
@click.option(
    "--yes",
    "assume_yes",
    is_flag=True,
    default=False,
    help="Non-interactive. With --resolved, lists only — never closes (the "
    "report family's --yes asymmetry).",
)
def report_inbox(kind: str | None, group_by: str | None, resolved: bool, assume_yes: bool) -> None:
    """(Maintainer) Triage queue: all reports on the target repo."""
    target = _require_report_target()
    if resolved:
        if kind or group_by:
            raise click.UsageError(
                "--resolved is its own view (feedbacks/change-requests only); "
                "it does not combine with --kind/--group-by."
            )
        _run_inbox_resolved(target, assume_yes=assume_yes)
        return
    _run_inbox_list(target, kind=kind, group_by=group_by)


def _run_inbox_list(target: str, *, kind: str | None, group_by: str | None) -> None:
    from project_kit.report import ReportSummary, list_inbox

    reports = list_inbox(target, kind=kind)
    if reports is None:
        raise click.ClickException("could not read the inbox (gh error).")
    if not reports:
        what = f"{kind} reports" if kind else "reports"
        click.echo(f"Inbox empty — no {what} filed yet.")
        return
    click.echo(f"Reports on {target}:\n")
    if group_by == "project":
        by_project: dict[str, list[ReportSummary]] = {}
        for r in reports:
            by_project.setdefault(r.project or "(no project)", []).append(r)
        for project in sorted(by_project):
            click.echo(f"  {project}")
            for r in by_project[project]:
                click.echo(f"    {_report_row(r, _inbox_title(r))}")
        return
    for r in reports:
        click.echo(f"  {_report_row(r, _inbox_title(r))}")


def _inbox_title(r) -> str:
    """An inbox row's title with its workstream marker (`[workstream]`,
    ADR-050) when the report carries one."""
    return f"{r.title}  [{r.workstream}]" if r.workstream else r.title


def _run_inbox_resolved(target: str, *, assume_yes: bool) -> None:
    """The `--resolved` close-prompt: list fully-tracked reports, then confirm a
    comment + close **per report, interactively only**. `--yes`/non-interactive
    never closes — listing is the whole autonomous surface (the same
    produce-don't-act asymmetry as the reporter side's --yes, ADR-047). Off a
    terminal without --yes the close is refused after the listing, so an answer
    piped in closes nothing (#2003)."""
    from project_kit.project_config import ConsentRefused, stdin_is_tty
    from project_kit.report import close_report_as_resolved, list_resolved

    rows = list_resolved(target)
    if rows is None:
        raise click.ClickException("could not read the inbox (gh error).")
    if not rows:
        click.echo("Nothing resolved — no open report has all its tracked fixes closed.")
        return
    click.echo(f"Resolved reports on {target} (all tracked fixes closed):\n")
    for r, tracked in rows:
        refs = ", ".join(f"#{n}" for n in tracked)
        click.echo(f"  #{r.number:<5} {r.kind:<15} {r.title}  (tracked: {refs})")
    if assume_yes:
        click.echo(
            "\n--yes: listing only — closing needs an interactive per-report "
            "confirm (never autonomous)."
        )
        return
    if not stdin_is_tty():
        raise ConsentRefused(
            "refusing to close the resolved reports: stdin is not a terminal, so nobody can "
            "confirm each close (#2003). Nothing was closed. `--yes` lists them without asking."
        )
    click.echo("")
    for r, tracked in rows:
        if not click.confirm(f"Post a closing comment on #{r.number} and close it?", default=False):
            click.echo(f"Skipped #{r.number}.")
            continue
        if close_report_as_resolved(target, r.number, tracked):
            click.echo(f"Closed #{r.number} with a closing comment.")
        else:
            click.echo(f"Could not close #{r.number} (gh error); left open.")


@report.command("link")
@click.argument("feedback_n", type=int)
@click.argument("fix_n", type=int)
def report_link(feedback_n: int, fix_n: int) -> None:
    """(Maintainer) Add fix #FIX_N to feedback #FEEDBACK_N's Tracked-by section."""
    from project_kit.report import link_fix

    target = _require_report_target()
    if not link_fix(target, feedback_n, fix_n):
        raise click.ClickException(f"could not link #{fix_n} into #{feedback_n} (gh error).")
    click.echo(f"Linked #{fix_n} into #{feedback_n}'s Tracked by.")


@report.command("unlink")
@click.argument("feedback_n", type=int)
@click.argument("fix_n", type=int)
def report_unlink(feedback_n: int, fix_n: int) -> None:
    """(Maintainer) Remove fix #FIX_N from feedback #FEEDBACK_N's Tracked-by."""
    from project_kit.report import unlink_fix

    target = _require_report_target()
    if not unlink_fix(target, feedback_n, fix_n):
        raise click.ClickException(f"could not unlink #{fix_n} from #{feedback_n} (gh error).")
    click.echo(f"Unlinked #{fix_n} from #{feedback_n}'s Tracked by.")


def _echo_url_first(kind: str, url: str, target: str, note: str = "") -> None:
    if note:
        click.echo(note)
    click.echo(f"\nOpen this prefilled {kind} on {target} to file it:\n")
    click.echo(f"    {url}\n")
    click.echo(
        "Review the body in the browser before submitting — it carries a redacted "
        "environment block (versions/OS only; home paths stripped, private "
        "capability names withheld)."
    )


def _resolve_report_context(
    target_root: Path, *, workstream_override: str | None, interactive: bool
) -> tuple[str | None, str | None]:
    """Resolve the (project, workstream) context pair for a compose (ADR-050).

    Project: the declared config `name`; when absent on an **interactive**
    compose, prompt once (default: the git remote's repo name, never a path
    segment) and offer to persist the answer — the write-back is what makes
    the prompt once-per-project. Non-interactive/draft paths resolve config →
    remote fallback silently, no prompt. Workstream: `--workstream` override,
    else the pm capability's `context-workstream` read verb via the
    dispatcher; every miss degrades to omission.
    """
    from project_kit import report_context

    project = report_context.read_project_name(target_root)
    if project is None:
        fallback = report_context.git_remote_repo_name(target_root)
        if not interactive:
            project = fallback
        else:
            entered = click.prompt(
                "Project name for the report's context line (a declared name, "
                "never a path; blank to omit)",
                default=fallback or "",
                show_default=bool(fallback),
            ).strip()
            project = entered or None
            if project and click.confirm(
                f"Save name {project!r} to "
                f"{report_context.PROJECT_CONFIG_RELPATH} so future reports "
                "skip this prompt?",
                default=True,
            ):
                try:
                    report_context.write_project_name(target_root, project)
                except click.ClickException as exc:
                    # Context enriches a report, never gates one: an unwritable
                    # config (invalid or unparsable) loses the write-back only.
                    click.echo(f"warning: name not saved — {exc.format_message()}", err=True)

    if workstream_override is not None:
        workstream = workstream_override.strip() or None
    else:
        workstream = report_context.pm_workstream(target_root)
    return project, workstream


def _run_report(
    kind: str,
    title: str,
    prose: str,
    on_behalf_of: str | None,
    include_private: bool,
    do_file: bool,
    assume_yes: bool,
    scratchpad_note: str | None = None,
    workstream_override: str | None = None,
    use_url: bool = False,
    open_browser: bool = False,
) -> None:
    """Reporter path (#662 realization of ADR-047). The **API post is
    primary**: with `gh` authenticated, the full payload (body + any overflow
    comment) is shown once, the confirm names the target AND the posting
    identity ("posts as @<account> to <owner/repo>", the account the acting-account
    reading names, ADR-094 point 6), and only then does the `gh` post run — the
    note travels as the issue body, never URL-embedded. Where the reading names
    no account, nothing posts: the payload is kept as a draft, saying why.

    The prefilled-URL form survives only where it is honest: no `gh` auth, or
    an explicit `--url`/`--open` — and only within `URL_BUDGET` (over it the
    form hard-fails at GitHub's edge, so the flow refuses with the API/stage
    alternatives instead). The URL form always warns that the BROWSER's
    logged-in account authors the submit. `--open` opens a within-budget form
    directly (degrades to the printed URL).

    `--yes`/autonomy **stages** the composed payload for the interactive-only
    `pkit report submit` and prints the submit command plus where the draft
    landed (resolved root + per-project store, #693) — it never posts
    (ADR-047: the deliberate `--yes` asymmetry, now stage-shaped). `--file` is
    kept as an explicit gesture; the API post is the default whenever `gh` is
    authenticated.

    Composing **outside a project** (no root resolves) warns loudly and marks
    the environment block NOT COLLECTED rather than emitting a fake-empty one
    (#693) — but still composes: a report from a scratch directory beats no
    report.

    `--scratchpad` inlines a note into the payload (COR-043): redaction-linted
    at compose time on every path (findings ride a stage file's header as
    warnings), oversize split into body-excerpt + ONE overflow comment
    confirmed as a single gesture, and stamped `reported` only on a
    fully-successful post — staged paths stamp at `report submit`, and any
    flow that ends at a URL instead of a post ENDS with the required
    `scratchpad reported` follow-up as its last line (#664). Every
    path carries the project/workstream context (ADR-050): line + marker +
    title parenthetical, stamped into the reported note's frontmatter."""
    from project_kit.report import (
        KIND_LABELS,
        REPORT_TARGET,
        URL_BUDGET,
        SendPayload,
        attach_note,
        build_new_issue_url,
        compose_report,
        gh_authenticated,
        lint_redaction,
        posting_account,
        render_finding,
        stage_report,
    )

    del do_file  # accepted for compatibility — the API post is now the default
    # Two roots, deliberately distinct (#693): `project_root` is the RESOLVED
    # project (None outside one) and decides whether an environment can be
    # collected at all; `target_root` is where this invocation reads notes and
    # anchors its draft store, falling back to the cwd so a report composed
    # outside a project is still possible — loudly, never silently.
    project_root = find_target_root()
    target_root = project_root or Path.cwd()
    if project_root is None:
        _warn_no_project_context(target_root)
    _warn_reported_drift(target_root)
    want_url = use_url or open_browser
    gh_ok = gh_authenticated()
    # Interactive = the path that can actually post (the prompt-once name flow
    # runs only there; --yes / URL / no-auth paths resolve silently). Off a
    # terminal nobody can be asked, so the name is resolved silently too, and
    # the post itself is refused at its confirmation (#2003).
    from project_kit.project_config import stdin_is_tty

    interactive = not assume_yes and not want_url and gh_ok and stdin_is_tty()
    project, ws = _resolve_report_context(
        target_root,
        workstream_override=workstream_override,
        interactive=interactive,
    )
    try:
        title, body, url = compose_report(
            kind,
            title=title,
            prose=prose,
            target_root=project_root,
            on_behalf_of=on_behalf_of,
            include_private=include_private,
            project=project,
            workstream=ws,
        )
    except ValueError as exc:
        raise click.ClickException(str(exc)) from exc

    payload = SendPayload(body)
    findings: list[RedactionFinding] = []
    note_path: Path | None = None
    if scratchpad_note:
        note_path = scratchpads.resolve_note(target_root, scratchpad_note)
        note_text = note_path.read_text(encoding="utf-8")
        # Refused before anything is sent where the note could not record the
        # send (#2923). A browser filing is recorded by `scratchpad reported`,
        # which writes no report context.
        stamps_context = assume_yes or (gh_ok and not want_url)
        scratchpads.refuse_unrecordable_send(
            target_root,
            note_path,
            note_text,
            project=project if stamps_context else None,
            workstream=ws if stamps_context else None,
        )
        findings = lint_redaction(note_text)
        payload = attach_note(body, note_path.name, note_text)
        url = build_new_issue_url(
            REPORT_TARGET,
            title=title,
            body=payload.body,
            label=KIND_LABELS[kind],
        )

    if assume_yes:
        # ADR-047 asymmetry: autonomy stages, it NEVER posts. Three short
        # lines — the submit command (the hand-off an agent surfaces, #662)
        # plus WHERE it landed, because the store is per-project (#693).
        draft = stage_report(
            target_root,
            kind=kind,
            title=title,
            payload=payload,
            findings=findings,
            note_path=note_path,
            project=project,
            workstream=ws,
        )
        click.echo(f"staged: pkit report submit {draft.draft_id}")
        _echo_stage_location(project_root, target_root)
        return

    if want_url or not gh_ok:
        _run_report_url_path(
            kind,
            url,
            payload,
            findings,
            gh_ok=gh_ok,
            explicit=want_url,
            open_browser=open_browser,
            note_path=note_path,
        )
        return

    # API-primary gated path: gh authenticated; asked at a terminal, refused off one.
    # It posts only as an account it can name, and otherwise keeps the draft
    # (ADR-094 point 6).
    reading = posting_account()
    if reading.account is None:
        draft = stage_report(
            target_root,
            kind=kind,
            title=title,
            payload=payload,
            findings=findings,
            note_path=note_path,
            project=project,
            workstream=ws,
        )
        click.echo(_unnamed_post_message(reading, draft.draft_id))
        _echo_stage_location(project_root, target_root)
        return
    if findings and not _confirm_past_redaction_findings(
        [render_finding(f) for f in findings], refusal=_POST_REFUSAL
    ):
        click.echo("Not posted — edit the note and re-run.")
        return
    if _confirm_send_payload(kind, payload, reading, refusal=_POST_REFUSAL):
        outcome = _post_confirmed_payload(
            target_root,
            kind=kind,
            title=title,
            payload=payload,
            note_path=note_path,
            project=project,
            workstream=ws,
        )
        if outcome == "failed":
            if len(url) <= URL_BUDGET:
                _echo_url_first(
                    kind,
                    url,
                    REPORT_TARGET,
                    note="\ngh could not file it — use the prefilled URL instead:",
                )
                _echo_browser_identity_warning()
                _echo_reported_followup(note_path)
            else:
                draft = stage_report(
                    target_root,
                    kind=kind,
                    title=title,
                    payload=payload,
                    findings=findings,
                    note_path=note_path,
                    project=project,
                    workstream=ws,
                )
                click.echo(
                    "\ngh could not file it — staged for retry: "
                    f"pkit report submit {draft.draft_id}"
                )
                _echo_stage_location(project_root, target_root)
        return
    if len(url) <= URL_BUDGET:
        _echo_url_first(kind, url, REPORT_TARGET, note="\nNot posted.")
        _echo_browser_identity_warning()
        _echo_reported_followup(note_path)
    else:
        click.echo("\nNot posted — edit and re-run when ready.")


def _run_report_url_path(
    kind: str,
    url: str,
    payload,
    findings: list,
    *,
    gh_ok: bool,
    explicit: bool,
    open_browser: bool,
    note_path: Path | None = None,
) -> None:
    """The URL survivor path (#662): honest only without `gh` auth or on an
    explicit `--url`/`--open`, and only within `URL_BUDGET` — over it the
    prefilled form hard-fails at GitHub's edge, so refuse with the working
    alternatives instead of printing a URL that cannot be opened. Always warns
    that the browser's logged-in account authors the submit. A
    scratchpad-backed flow ENDS with the required `scratchpad reported`
    follow-up as its last line (#664 — a browser filing stamps nothing, so
    the flow must hand over the exact tracking gesture, loudly)."""
    from project_kit.report import (
        REPORT_TARGET,
        URL_BUDGET,
        open_in_browser,
        render_finding,
    )

    if len(url) > URL_BUDGET:
        alternative = (
            "Re-run without --url/--open to review + post via gh (the confirmed API path)."
            if gh_ok
            else "Authenticate gh (`gh auth login`) for the confirmed API "
            "path, or run with --yes to stage and have someone submit with "
            "`pkit report submit <id>`."
        )
        raise click.ClickException(
            f"the prefilled URL is {len(url)} chars — over the {URL_BUDGET}-char "
            "budget GitHub's edge accepts (longer request lines fail with "
            f"HTTP 414), so the browser form cannot carry this report. "
            f"{alternative}"
        )
    _echo_redaction_warnings([render_finding(f) for f in findings])
    note = "" if explicit else ("gh is not authenticated — falling back to the prefilled URL.")
    _echo_url_first(kind, url, REPORT_TARGET, note=note)
    _echo_browser_identity_warning()
    _echo_overflow_draft_note(payload)
    if open_browser:
        if open_in_browser(url):
            click.echo("\nOpened in your browser — check the signed-in account before submitting.")
        else:
            click.echo("\nCould not open a browser — copy the URL above.")
    _echo_reported_followup(note_path)


#: The refusal of a post nobody can confirm, off a terminal (#2003).
_POST_REFUSAL = (
    "refusing to post: stdin is not a terminal, so nobody can confirm the post (#2003). "
    "Nothing was posted. Run it again at a terminal, or with --yes to stage it for "
    "`pkit report submit <id>`, which a person runs at a terminal."
)


def _unnamed_post_message(reading: acting_account.Reading, draft_id: str) -> str:
    """What a send says where the acting account is not named (ADR-094 point
    6): nothing was posted, why, and the two ways the kept draft still goes."""
    return (
        f"Not posted: pkit cannot tell which account it would post as: {reading.because()}.\n"
        f"Kept as a draft: pkit report submit {draft_id}\n"
        "Submit it once `pkit account read` names the account, or file it through the "
        "prefilled form (`--url`), which the browser's signed-in account authors."
    )


def _confirm_send_payload(
    kind: str, payload, reading: acting_account.Reading, *, refusal: str
) -> bool:
    """Show the FULL send payload (body + any overflow comment) once and
    confirm it as a single gesture, naming both the target and the account it
    posts as, the acting account `reading` names, said to be a bot's where it
    is one (#662 — the account is surfaced so a CLI-vs-browser split can never
    misattribute an API post; ADR-094 point 6). The caller asks only where
    `reading` names an account. Off a terminal `refusal` is raised and no
    answer is read (#2003)."""
    from project_kit.acting_account import kind_phrase
    from project_kit.project_config import confirm_at_terminal
    from project_kit.report import REPORT_TARGET

    who = kind_phrase(reading)
    click.echo(
        "tip: the paired `report-author` skill guides composing (COR-005) — "
        "hand-running the verbs skips that help.\n"
    )
    click.echo(
        f"This posts a PUBLIC {kind} issue to {REPORT_TARGET} as {who} — the account "
        "gh's credential acts as — with this body:\n"
    )
    click.echo(payload.body)
    if payload.overflow_comment is not None:
        click.echo(
            "\n…plus ONE overflow comment on the same issue, carrying the "
            "full note text (the body above holds an excerpt — one logical "
            "send, per ADR-047):\n"
        )
        click.echo(payload.overflow_comment)
    return confirm_at_terminal(f"\nPost as @{reading.account} to {REPORT_TARGET}?", refusal=refusal)


def _post_confirmed_payload(
    target_root: Path,
    *,
    kind: str,
    title: str,
    payload,
    note_path: Path | None,
    project: str | None,
    workstream: str | None,
) -> str:
    """Execute an already-confirmed send: ensure the kind label on the target
    (create-if-missing, #663 — part of the one confirmed send), post the
    issue, post the overflow comment (one logical send, ADR-047), stamp the
    attached note `reported`. A label ensure failure degrades to posting
    without the label — a warning, never a blocked send. Returns `"failed"`
    (issue not created — the caller names its fallback), `"incomplete"`
    (issue created, overflow comment failed — fail-closed: nothing stamped,
    remediation printed), or `"complete"`."""
    from project_kit.report import (
        KIND_LABELS,
        REPORT_TARGET,
        ensure_kind_label,
        file_report_via_gh,
        post_issue_comment,
    )

    label: str | None = KIND_LABELS[kind]
    if not ensure_kind_label(REPORT_TARGET, kind):
        click.echo(
            f"[warn] could not create/apply the {label!r} label on "
            f"{REPORT_TARGET} — posting without it (the title prefix + body "
            "marker still carry the kind)."
        )
        label = None
    posted = file_report_via_gh(REPORT_TARGET, title=title, body=payload.body, label=label)
    if not posted:
        return "failed"
    if payload.overflow_comment is not None:
        ok, error = post_issue_comment(REPORT_TARGET, posted, payload.overflow_comment)
        if not ok:
            click.echo(
                f"\n[warn] issue created at {posted}, but the overflow "
                "comment FAILED — the send did not complete as confirmed "
                "(ADR-047), so the note was NOT stamped reported."
            )
            click.echo(f"gh error: {error}")
            click.echo(
                "Remediation: post the full note text as a comment on "
                f"{posted} (retry `gh issue comment`, or edit the issue), "
                "then stamp manually with `pkit scratchpad reported`."
            )
            return "incomplete"
    click.echo(f"\n[ok] filed: {posted}")
    _stamp_reported_after_post(
        target_root, note_path, posted, project=project, workstream=workstream
    )
    return "complete"


def _echo_reported_followup(note_path: Path | None) -> None:
    """The required tracking follow-up when a scratchpad-backed compose ends
    in a URL/draft instead of a post (#664 / #660 C.7): the browser cannot
    stamp the note reported, so the flow's LAST line is the exact one-command
    gesture — loud, never a hidden step. No attached note ⇒ nothing to track
    ⇒ silent."""
    if note_path is None:
        return
    slug = scratchpads.note_slug(note_path.name)
    click.echo(
        "\nREQUIRED follow-up — the browser submit cannot stamp the note reported (COR-043):"
    )
    click.echo(f"after filing in the browser, run: pkit scratchpad reported {slug} <issue-ref>")


def _echo_browser_identity_warning() -> None:
    """The browser-identity trap, surfaced on every URL-form print (#662 —
    the CLI composes under the gh identity, but the browser submits as
    whoever is logged in THERE; #659 landed misattributed exactly this way)."""
    click.echo(
        "\nNote: the browser form submits as WHOEVER YOUR BROWSER IS LOGGED "
        "IN AS — check the signed-in account before submitting (it can "
        "silently differ from your gh CLI identity)."
    )


def _root_label(project_root: Path | None, cwd: Path) -> str:
    """How a report message names the root it resolved (#693). Terminal-only —
    paths are fine here; the composed ISSUE body stays path-free."""
    return str(project_root) if project_root is not None else f"no project — {cwd}"


def _warn_no_project_context(cwd: Path) -> None:
    """Loud compose-time warning when no project root resolved (#693). Nothing
    else in the output distinguished a report composed inside a fully-installed
    project from one composed in an empty scratch dir — the trap that caught
    one operator three times in a session. The compose still proceeds (a report
    from outside beats no report); the environment block says it was not
    collected, and this says why and how to fix it."""
    click.echo(
        f"Warning: no pkit project found at {cwd} — the environment block will "
        "be marked NOT COLLECTED (versions, adapter and capabilities are "
        "unknown, not empty), and any staged draft is anchored here rather "
        "than in your project. Run pkit report from your project root for a "
        "useful report.\n"
    )


def _echo_stage_location(project_root: Path | None, target_root: Path) -> None:
    """Name where a staged draft landed: the resolved project root and the
    per-project draft store (#693). Drafts are only visible to a `report
    submit` run under the same root, so the stage message that omitted both was
    the whole reason a draft staged elsewhere read as lost."""
    from project_kit.report import drafts_dir

    click.echo(f"  project root: {_root_label(project_root, target_root)}")
    click.echo(f"  draft store:  {drafts_dir(target_root)}")


def _warn_reported_drift(target_root: Path) -> None:
    """One-line pre-send drift lint (COR-043): a reported note modified since
    its stamp is surfaced before any report verb runs. Warning, never a gate."""
    drifted = scratchpads.drifted_reported_notes(target_root)
    if drifted:
        click.echo(
            "Warning: reported scratchpad note(s) modified since reported: "
            + ", ".join(drifted)
            + " (COR-043 freeze — follow-up thinking belongs in a new note).\n"
        )


def _echo_redaction_warnings(warnings: list[str]) -> None:
    """Draft-path form of the redaction lint: findings ride as warnings.
    Takes rendered lines (`report.render_finding`) so the stage-file header's
    stored warnings flow through the same surface."""
    if not warnings:
        return
    click.echo("Warning: possible un-redacted content in the attached note — review before filing:")
    for line in warnings:
        click.echo(f"  {line}")
    click.echo("")


def _confirm_past_redaction_findings(warnings: list[str], *, refusal: str) -> bool:
    """Interactive form of the redaction lint: edit-or-send-anyway. Takes
    rendered lines, same as `_echo_redaction_warnings`. Off a terminal
    `refusal` is raised and no answer is read (#2003)."""
    from project_kit.project_config import confirm_at_terminal

    click.echo("Possible un-redacted content in the attached note:")
    for line in warnings:
        click.echo(f"  {line}")
    return confirm_at_terminal("\nSend anyway? (decline to edit the note first)", refusal=refusal)


def _echo_overflow_draft_note(payload) -> None:
    """On draft/URL paths an oversize attachment can't carry its overflow
    comment — say so instead of silently dropping the full text."""
    if payload.truncated:
        click.echo(
            "\nNote: the attached note exceeds the issue-body budget — the draft "
            "body carries an excerpt. After filing, add the full note text as "
            "the first comment (the note file itself is the source)."
        )


def _stamp_reported_after_post(
    target_root: Path,
    note_path: Path | None,
    posted: str,
    *,
    project: str | None = None,
    workstream: str | None = None,
) -> None:
    """Stamp the attached note `reported` after a fully-successful post
    (COR-043: entering the state is produced by an actual send), carrying the
    resolved project/workstream pair into the frontmatter (ADR-050 / #643's
    optional stamp kwargs). Best-effort past the post: the foreign write
    already happened, so a stamp failure warns + names the manual gesture
    rather than erroring the command."""
    if note_path is None:
        return
    area = target_root / ".pkit" / "scratchpad"
    if note_path.parent not in (area / "active", area / "reported"):
        click.echo(f"note {note_path} is outside .pkit/scratchpad/active/ — not stamped reported.")
        return
    try:
        ref = scratchpads.normalize_issue_ref(posted.strip())
        stamp = stamp_reported(
            target_root,
            note_path.name,
            (ref,),
            project=project,
            workstream=workstream,
        )
    except click.ClickException as exc:
        click.echo(
            f"[warn] could not stamp the note reported ({exc.message}) — stamp "
            f"manually: pkit scratchpad reported {scratchpads.note_slug(note_path.name)} <ref>"
        )
        return
    if stamp.src != stamp.dst:
        click.echo(
            f"Stamped reported: {stamp.src.relative_to(target_root)} -> "
            f"{stamp.dst.relative_to(target_root)}"
        )
    elif stamp.added:
        click.echo(f"Recorded {', '.join(stamp.added)} on {stamp.dst.relative_to(target_root)}")


_REPORT_OPTS = [
    click.option("--title", required=True, help="One-line summary."),
    click.option("--body", "prose", required=True, help="The report text (prose)."),
    click.option(
        "--file",
        "do_file",
        is_flag=True,
        default=False,
        help="Post via `gh` after the confirm. Now the default whenever `gh` is "
        "authenticated; kept as an explicit gesture.",
    ),
    click.option(
        "--url",
        "use_url",
        is_flag=True,
        default=False,
        help="Use the prefilled browser-URL form instead of the gh post (within "
        "the URL budget only — an oversized report is refused with the API/stage "
        "alternatives; the BROWSER's logged-in account authors the submit).",
    ),
    click.option(
        "--open",
        "open_browser",
        is_flag=True,
        default=False,
        help="Open the prefilled form in your browser (implies --url; degrades "
        "to printing the URL).",
    ),
    click.option(
        "--yes",
        "assume_yes",
        is_flag=True,
        default=False,
        help="Non-interactive: STAGE the composed payload for `pkit report "
        "submit` — the foreign write is never auto-posted (ADR-047: --yes "
        "stages, never posts).",
    ),
    click.option(
        "--on-behalf-of",
        default=None,
        help="Attribute the report to @login (files under your identity).",
    ),
    click.option(
        "--include-private",
        is_flag=True,
        default=False,
        help="Include incubated (in-repo) capability names in the environment block.",
    ),
    click.option(
        "--scratchpad",
        "scratchpad_note",
        default=None,
        metavar="SLUG",
        help="Attach a scratchpad note (slug, filename, or path) as a collapsed "
        "as-sent section; redaction-linted at compose time, and stamped "
        "reported on a successful post only (COR-043).",
    ),
    click.option(
        "--workstream",
        "workstream_override",
        default=None,
        metavar="NAME",
        help="Workstream for the report's context line/marker, overriding the "
        "pm-derived value (branch → issue → workstream, when the "
        "project-management capability is installed; ADR-050).",
    ),
]


def _with_report_opts(fn):
    for opt in reversed(_REPORT_OPTS):
        fn = opt(fn)
    return fn


@report.command("bug")
@_with_report_opts
def report_bug(
    title: str,
    prose: str,
    do_file: bool,
    use_url: bool,
    open_browser: bool,
    assume_yes: bool,
    on_behalf_of: str | None,
    include_private: bool,
    scratchpad_note: str | None,
    workstream_override: str | None,
) -> None:
    """File a structured bug report to project-kit."""
    _run_report(
        "bug",
        title,
        prose,
        on_behalf_of,
        include_private,
        do_file,
        assume_yes,
        scratchpad_note,
        workstream_override,
        use_url,
        open_browser,
    )


@report.command("feedback")
@_with_report_opts
def report_feedback(
    title: str,
    prose: str,
    do_file: bool,
    use_url: bool,
    open_browser: bool,
    assume_yes: bool,
    on_behalf_of: str | None,
    include_private: bool,
    scratchpad_note: str | None,
    workstream_override: str | None,
) -> None:
    """File freeform feedback to project-kit."""
    _run_report(
        "feedback",
        title,
        prose,
        on_behalf_of,
        include_private,
        do_file,
        assume_yes,
        scratchpad_note,
        workstream_override,
        use_url,
        open_browser,
    )


@report.command("change-request")
@_with_report_opts
def report_change_request(
    title: str,
    prose: str,
    do_file: bool,
    use_url: bool,
    open_browser: bool,
    assume_yes: bool,
    on_behalf_of: str | None,
    include_private: bool,
    scratchpad_note: str | None,
    workstream_override: str | None,
) -> None:
    """File a change/feature request to project-kit.

    Structured-ish: the body is scaffolded into a motivation / desired behaviour /
    current workaround template (unless your prose already carries those
    headings). The title gets the `[CR]` prefix — every kind carries one
    (`[Bug]`/`[Feedback]`/`[CR]`, #663) so the maintainer inbox can classify
    it even when the GitHub label is dropped.
    """
    _run_report(
        "change-request",
        title,
        prose,
        on_behalf_of,
        include_private,
        do_file,
        assume_yes,
        scratchpad_note,
        workstream_override,
        use_url,
        open_browser,
    )


@report.command("submit")
@click.argument("draft_id", required=False)
@click.option(
    "--yes",
    "assume_yes",
    is_flag=True,
    default=False,
    help="Refused. submit is the human half of the stage+submit split and "
    "never runs non-interactively (ADR-047: autonomy stages, only a human "
    "posts).",
)
def report_submit(draft_id: str | None, assume_yes: bool) -> None:
    """(Human) Review + post a staged report draft; bare lists the drafts.

    The consuming half of the agent-stage + human-submit split (#662): a
    `--yes` compose stages its full payload under the gitignored
    `.pkit/scratchpad/.report-drafts/`; this verb loads it, re-surfaces the
    compose-time redaction warnings, shows the whole payload (body + any
    overflow comment), names the posting identity and target, and posts via
    `gh` only on an explicit confirm — then stamps/tracks exactly as a direct
    post (COR-043) and removes the stage file. Interactive-only: `--yes` is
    refused, so ADR-047's never-auto-post gate survives the new realization.

    The store is **per-project**, so every message here names the store path it
    read (and the root that resolved it) — a draft staged under another root is
    not lost, it is simply invisible from this one (#693).
    """
    from project_kit.report import (
        drafts_dir,
        gh_authenticated,
        list_staged,
        load_staged,
        posting_account,
    )

    project_root = find_target_root()
    target_root = project_root or Path.cwd()
    store = drafts_dir(target_root)  # the store THIS invocation can see (#693)
    if draft_id is None:
        drafts = list_staged(target_root)
        if not drafts:
            click.echo(
                f"No staged report drafts in {store} — `pkit report <kind> … "
                "--yes` stages one (drafts are per-project)."
            )
            return
        click.echo(f"Staged report drafts ({store}):\n")
        for d in drafts:
            warn = f"  [{len(d.warnings)} redaction warning(s)]" if d.warnings else ""
            click.echo(f"  {d.draft_id:<28} {d.kind:<15} {d.title}{warn}")
        click.echo("\nReview + post one with `pkit report submit <id>`.")
        return
    if assume_yes:
        raise click.ClickException(
            "submit never runs non-interactively — `--yes` stages "
            "(`pkit report … --yes`), a human submits (ADR-047)."
        )
    draft = load_staged(target_root, draft_id)
    if draft is None:
        raise click.ClickException(
            f"no staged draft {draft_id!r} in {store} "
            f"(project root: {_root_label(project_root, target_root)}). "
            "Drafts are per-project — staged in a different project? Run "
            "submit from that project's root. `pkit report submit` lists the "
            "drafts visible here."
        )
    if not gh_authenticated():
        raise click.ClickException("submit posts via gh — authenticate first (`gh auth login`).")
    reading = posting_account()
    if reading.account is None:
        raise click.ClickException(
            f"not posted — draft kept ({draft.draft_id}): pkit cannot tell which account it "
            f"would post as: {reading.because()}. Submit it once `pkit account read` names "
            "the account."
        )
    note_path = (target_root / draft.note) if draft.note else None
    if note_path is not None and note_path.is_file():
        # The note may have changed since it was staged (#2923); the draft is kept.
        scratchpads.refuse_unrecordable_send(
            target_root,
            note_path,
            note_path.read_text(encoding="utf-8"),
            project=draft.project,
            workstream=draft.workstream,
        )
    refusal = (
        "refusing to post: stdin is not a terminal, so nobody can confirm the post (#2003). "
        f"Nothing was posted, and the draft is kept. Run `pkit report submit "
        f"{draft.draft_id}` at a terminal."
    )
    if draft.warnings and not _confirm_past_redaction_findings(
        list(draft.warnings), refusal=refusal
    ):
        click.echo("Not posted — draft kept; edit the source note and restage.")
        return
    if not _confirm_send_payload(draft.kind, draft.payload, reading, refusal=refusal):
        click.echo(f"\nNot posted — draft kept ({draft.draft_id}).")
        return
    outcome = _post_confirmed_payload(
        target_root,
        kind=draft.kind,
        title=draft.title,
        payload=draft.payload,
        note_path=note_path,
        project=draft.project,
        workstream=draft.workstream,
    )
    if outcome == "failed":
        click.echo(
            f"\ngh could not file it — draft kept; retry `pkit report submit {draft.draft_id}`."
        )
        return
    if outcome == "incomplete":
        # The issue exists; the draft is kept ONLY as the source of the full
        # overflow text for the manual remediation — resubmitting would file
        # a duplicate issue.
        click.echo(
            f"Draft kept ({draft.draft_id}) as the source of the full text — "
            "do NOT resubmit; retry the comment instead."
        )
        return
    draft.path.unlink(missing_ok=True)
    click.echo(f"Draft removed: {draft.draft_id}")


@main.command()
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would be refreshed without writing any files (per COR-004).",
)
@click.option(
    "--force",
    is_flag=True,
    default=False,
    help="Ignored, and removed in a later release. Sync never copies a capability "
    "over a newer one: it copies each at the version the project records.",
)
def sync(dry_run: bool, force: bool) -> None:
    """Reconcile the project at the version it records: copy that release's
    content, regenerate the derivable state, and move no version (COR-059)."""
    refuse_inside_migration("sync")
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if force:
        # Accepted and ignored for one release (ADR-065 point 10). Its one effect,
        # copying an older capability over a newer one, moved a version down.
        from project_kit.sync import SYNC_FORCE_IGNORED

        click.echo(SYNC_FORCE_IGNORED, err=True)
    run_sync(target_root, dry_run=dry_run)


@main.command()
@click.argument("targets", nargs=-1)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show which merge primitives would run without invoking them (per COR-004).",
)
def merge(targets: tuple[str, ...], dry_run: bool) -> None:
    """Re-run merge delivery on adapter-owned config files (per COR-002).

    Optional TARGETS filter to specific adapter names; all installed adapters
    that ship a merge primitive run by default.
    """
    refuse_inside_migration("merge")
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    run_merge(target_root, targets=targets, dry_run=dry_run)


@main.command()
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would be upgraded without writing any files (per COR-004).",
)
@click.option(
    "--no-pin",
    "no_pin",
    is_flag=True,
    default=False,
    help="Keep this project un-pinned (opt out of pin-by-default): it keeps "
    "following the installed global tool. Per ADR-064.",
)
@click.option(
    "--no-self-update",
    "no_self_update",
    is_flag=True,
    default=False,
    help="Don't update the pkit tool itself when it's stale — just print the command. Per ADR-063.",
)
@click.option(
    "--force",
    is_flag=True,
    default=False,
    help="Proceed when a capability this upgrade moves would fall outside the range a "
    "capability that does not move declares for it (COR-030), or leave that "
    "capability's mandatory connection unmet (COR-053 point 6). It overrides "
    "those two warnings and nothing else. A pinned project's upgrade passes it to the "
    "newer release it hands over to. Per ADR-065 points 6 and 9.",
)
@click.option(
    "--pre",
    is_flag=True,
    default=False,
    help="Move the project to the newest release, release candidates included, a "
    "withdrawn candidate passed by. Where that is a candidate newer than this pkit, its "
    "own upgrade runs through the router's bypass, and the project is pinned there. "
    "Where it is a final release, --pre hands over to none. It never installs a "
    "candidate as the tool. Per ADR-089 point 8 and ADR-092 point 4.",
)
@click.option(
    "--agent-categories",
    "agents_agreed",
    is_flag=True,
    default=False,
    help="Consent to naming, for each agent category with no agent, the one an install would "
    "name, which a terminal is asked otherwise once the upgrade is done. An agent passes it "
    "only on the person's word given for this write, never on their yes to the upgrade "
    "(COR-079 point 8). An upgrade that hands over to another release passes it on.",
)
def upgrade(
    dry_run: bool, no_pin: bool, no_self_update: bool, force: bool, pre: bool, agents_agreed: bool
) -> None:
    """Transition the project to a newer backbone (per COR-010).

    Moves the project to the source kit's current backbone version, running
    every migration inside the transition, in COR-010's order (ADR-065 point
    4). A new naming collision a capability's version brings is asked about
    at a terminal, and refused without one, before anything is written. To
    upgrade a single capability, use `pkit capabilities upgrade <name>`.

    **Updates the pkit tool itself** when it is behind (ADR-063): run by the
    `uv`-installed tool, it runs `uv tool install --force …@<latest>` and re-runs
    the upgrade under the new version — degrading to just printing the command
    when non-interactive, under a pkit that is not the installed tool, or if the
    install is declined. When it detects a failed hand-over to the new version,
    it stops before it syncs or pins and names the command to re-run.
    `--no-self-update` only prints the command. Run outside any project,
    `pkit upgrade` updates the tool only.

    **Pins the project by default** at the version it upgrades to (ADR-064), so it
    stays version-locked with no separate `pkit pin` step. Pass `--no-pin` to keep
    it un-pinned. In a project that is already pinned, `--no-pin` changes nothing:
    the upgrade keeps the pin, and raises it when it reaches a newer version.
    Self-host is never pinned.

    **In a pinned project** the upgrade runs under the pin's code (ADR-065 point
    9): it hands over to a newer latest release, passing `--dry-run` and
    `--force`, or else finishes the transition to its pin. It never updates the
    tool. Where the router could not fetch the pin and runs the installed pkit
    instead, it refuses, before it writes anything.

    **A release candidate only on request** (ADR-089 points 7 and 8). `--pre`
    moves the project to the newest release, candidates included, a withdrawn
    candidate passed by (ADR-092 point 4), handing over to a candidate's own
    upgrade where that is newer than this pkit. An upgrade
    whose target is a candidate nobody asked for, by `--pre`, by a run with
    routing bypassed, or by a pin that names it, refuses before it writes. A move
    to a candidate always pins, and `--no-pin` is refused on it.

    **Asks who fills each agent category with no agent** (COR-079 point 8), once
    it is done, and where it found nothing to upgrade too. It asks at a terminal,
    or takes `--agent-categories`, and on the yes writes the choice and deploys.
    Without a yes it writes nothing for the category, and the upgrade succeeds.
    """
    refuse_inside_migration("upgrade")
    target_root = find_target_root()
    if target_root is None:
        # Outside any project: update the tool only ("just update my tool").
        run_tool_update(dry_run=dry_run, self_update=not no_self_update)
        return
    run_upgrade(
        target_root,
        dry_run=dry_run,
        pin=not no_pin,
        self_update=not no_self_update,
        force=force,
        pre=pre,
        agents_agreed=agents_agreed,
    )


@main.command()
@click.argument("version", required=False)
@click.option(
    "--force",
    is_flag=True,
    default=False,
    help="Pass `--force` to the `pkit upgrade` a newer VERSION runs: it overrides that "
    "upgrade's two dependency-gate warnings and nothing else. A VERSION whose upgrade "
    "has no `--force` stops with an error, and the pin does not move. The refusal of an "
    "older VERSION takes no override. Per ADR-065 point 9.",
)
def pin(version: str | None, force: bool) -> None:
    """Pin this project to a pkit version (per ADR-049): write `.pkit/version-pin`.

    VERSION, when given, is a version number only — `1.145.0`, or `v1.145.0`
    (a single leading `v` is stripped) — or a release candidate in PEP 440's
    normal form, `2.0.0rc1`, which asks for that candidate (ADR-089 point 6).
    Branch, commit-sha, other pre-release and build-metadata pins are refused,
    and so is a candidate spelt another way, such as `2.0.0-rc.1`, naming its
    normal form: the router routes a pin to the tag `v<pin>` as written. Both
    forms require `.pkit/manifest.yaml` (the project's recorded content version);
    if it is absent, `pkit upgrade` writes it.

    With no argument, freezes the project at its current CONTENT version
    (`.pkit/manifest.yaml`'s `backbone_version`) — the common case: lock this
    project where its content is, don't move it. With a VERSION token, the
    behaviour depends on how it orders against that content version, by PEP 440,
    where a candidate sorts below its final release:

    \b
    - equal   → freeze in place (write the pin, no content sync);
    - newer   → reconcile content forward to the target under that version's own
                code, then flip the pin last (atomically); `--force` passes
                to the target's upgrade;
    - older   → REFUSED — pkit migrations are forward-only (COR-010), so there is
                no safe downgrade; revert the commit of each upgrade since that
                version to roll back.

    A VERSION that names a withdrawn release candidate, one the tag
    `withdrawn/v<candidate>` marks, is warned of, and the pin goes on (ADR-092
    point 4).

    Once the directive exists, the pkit router re-execs `uvx --from …@v<pin> pkit` so
    the pinned version serves every command; a global-tool upgrade no longer moves
    this project. Raise the pin later with `pkit upgrade`; remove it with
    `pkit unpin`.

    Refused in the methodology's source repository, where the router runs the
    checkout's own code before any pin is read (ADR-059).
    """
    refuse_inside_migration("pin")
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if version is None:
        freeze_at_content(target_root)
        return
    reconcile_pin(target_root, version, force=force)


@main.command()
def unpin() -> None:
    """Remove this project's version pin (per ADR-049): delete `.pkit/version-pin`.

    The project reverts to floating on the installed pkit binary — the router
    runs the installed tool as-is (today's un-pinned behaviour). Idempotent: it
    is fine to run when no pin file is present.

    Refused, before anything is written, in a project whose manifest records a
    release candidate: a project on a candidate stays pinned (ADR-089 point 7).
    The message names the ways off the candidate (PRJ-016 point 4).
    """
    from project_kit.candidates import refuse_unpin
    from project_kit.manifest import read_backbone_manifest

    refuse_inside_migration("unpin")
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    refuse_unpin(read_backbone_manifest(target_root))
    pin_path = router.pin_file_path(target_root)
    if pin_path.exists():
        router.write_version_pin(target_root, None)
        rel = pin_path.relative_to(target_root)
        click.echo(f"Removed pin ({rel}); project now floats on the installed tool.")
    else:
        click.echo("No pin to remove; project already floats on the installed tool.")


@main.group("visibility", invoke_without_command=True)
@click.pass_context
def visibility(ctx: click.Context) -> None:
    """Control pkit's git footprint (per ADR-009). No subcommand = status.

    `shared` (default): pkit committed; `.git/info/exclude` kept clear.
    `private`: hide the whole footprint via the per-clone `.git/info/exclude`
    (no committed `.gitignore` is ever written) + a confirm-gated untrack.
    `untrack`: the standalone index cleanup (its own verb — the destructive
    git-index gesture is never silently folded into a mode flip).
    """
    if ctx.invoked_subcommand is not None:
        return
    from project_kit import visibility as vis

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    click.echo(vis.status(target_root), nl=False)


def _visibility_target() -> Path:
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    return target_root


def _confirm_untrack(question: str, *, wrote_region: bool = False) -> bool:
    """Ask before untracking the footprint; refuse off a terminal (#2003).

    `wrote_region`: `visibility private` wrote its `.git/info/exclude` region
    before asking, so the refusal says so."""
    from project_kit.project_config import confirm_at_terminal

    written = " `.git/info/exclude` now lists them, but" if wrote_region else ""
    return confirm_at_terminal(
        question,
        refusal="refusing to remove the tracked footprint files from the index: stdin is not "
        f"a terminal, so nobody can confirm it (#2003).{written} They stay tracked. Run "
        "`pkit visibility untrack` at a terminal.",
    )


@visibility.command("shared")
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Preview clearing the .git/info/exclude region without changing anything.",
)
def visibility_shared(dry_run: bool) -> None:
    """Return pkit to committed (default): clear pkit's `.git/info/exclude` region."""
    from project_kit import visibility as vis

    click.echo(
        vis.set_visibility(
            _visibility_target(), "shared", dry_run=dry_run, confirm=_confirm_untrack
        ),
        nl=False,
    )


@visibility.command("private")
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Preview the .git/info/exclude write + untrack set without changing anything.",
)
def visibility_private(dry_run: bool) -> None:
    """Hide the whole footprint via the per-clone `.git/info/exclude` (no committed
    `.gitignore` is ever written) + a confirm-gated untrack of tracked footprint files."""
    from project_kit import visibility as vis

    click.echo(
        vis.set_visibility(
            _visibility_target(),
            "private",
            dry_run=dry_run,
            confirm=lambda question: _confirm_untrack(question, wrote_region=True),
        ),
        nl=False,
    )


@visibility.command("untrack")
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Preview the footprint files that would be removed from the index.",
)
def visibility_untrack(dry_run: bool) -> None:
    """Remove already-tracked pkit footprint files from the git index (per ADR-009).

    Footprint-only, confirm-gated, working-copy-preserving (`git rm --cached`).
    Refuses mid-merge/rebase or when footprint paths have staged changes. Its own
    subcommand so the one git-index-mutating gesture stays explicit, never folded
    silently into a `shared`/`private` mode flip.
    """
    from project_kit import visibility as vis

    click.echo(
        vis.untrack(_visibility_target(), dry_run=dry_run, confirm=_confirm_untrack), nl=False
    )


@capabilities.command("upgrade")
@click.argument("name")
@click.option(
    "--interactive",
    is_flag=True,
    default=False,
    help="Prompt per collision (override / skip / inspect) when the upgraded "
    "source introduces new naming collisions (per COR-017).",
)
@click.option(
    "--force",
    is_flag=True,
    default=False,
    help="Proceed even when upgrading this capability would desync an installed "
    "dependent's declared version range (COR-030) or leave another capability's "
    "mandatory connection unmet (COR-053 point 6). Mirrors the uninstall "
    "--force shape; use when cascade-upgrading dependents manually.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would happen without writing any files.",
)
def upgrade_capability_cmd(name: str, interactive: bool, force: bool, dry_run: bool) -> None:
    """Move a single installed capability to the version the source ships (COR-017).

    A transition of one capability (ADR-065 point 4, COR-010): first sync's
    guard, which stops it under a pkit at another version than the project
    records or over an unfinished upgrade (point 7), then its checks, which may
    refuse and write nothing, then its manifest's move under `project/` and the
    skips chosen, its copy, its migrations after the copy, its restamp, and its
    derivable state. It writes neither of the backbone's two recorded versions.
    Its checks begin with the refusal of a capability this pkit ships older
    than the project records, which nothing overrides.

    It detects the *new* naming collisions the source version brings (a name
    its installed copy holds, or its record skips, is not new), and either:
    - Moves it if no new collisions are found, keeping the skips its
      record holds.
    - Refuses (without --interactive) and suggests `--interactive` if
      new collisions exist.
    - Prompts per collision and then moves it with the merged skip
      state (with --interactive).

    Also enforces capability dependency constraints (COR-030) with a
    direction-split disposition:
    - If the new source version of this capability (the *dependent*) has
      requirements its dependencies don't satisfy → refuse with hint.
    - If this capability is a *dependency* for other installed capabilities
      and the new version would fall outside their declared range → loud
      warning and require --force to proceed (not a hard block; a hard
      block would deadlock since cascade-upgrade is out of scope).
    """
    refuse_inside_migration("capabilities upgrade")
    from project_kit import capabilities as caps
    from project_kit import upgrade_agent_choices

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if not (target_root / ".pkit").is_dir():
        raise click.ClickException(f"{target_root}/.pkit/ does not exist. Run 'pkit init' first.")

    source_kit = find_source_kit()
    # Sync's guard first (ADR-065 points 4 and 7): it stops wherever `pkit sync`
    # stops, before anything is read or written, under `--dry-run` too, and lets
    # the methodology's source pass. So the version this command moves the
    # capability to is the one the project's recorded release ships.
    refuse_version_mismatch(target_root, source_kit, command=f"capabilities upgrade {name}")
    # The methodology's source repository run by code that is not its own (the
    # gap, ADR-059): refuse before anything is read or written (#1090).
    refuse_propagation_into_source(
        target_root,
        source_kit,
        command=f"capabilities upgrade {name}",
        would=(
            "refresh the capability with that code — a kit-shipped one from that "
            "tree, over the one it is built from"
        ),
        own_code_does=None,
    )

    if not caps.is_installed(target_root, name):
        raise click.ClickException(
            f"capability {name!r} is not installed. Use `pkit capabilities install {name}` first."
        )

    # Origin-aware branch (COR-031 D1/D4): an incubated (in-repo) capability has
    # no kit source to reconcile against — the working tree *is* the source. It
    # must never hit the kit-source orphan path below (which would mislabel it
    # "no longer ships" and steer the adopter toward the destructive uninstall).
    # "Upgrade" for it means re-applying deploy from the in-repo tree, mirroring
    # the sync skip-branch.
    origin = caps.read_capability_origin(target_root, name)
    if origin == caps.INCUBATED_IN_REPO:
        _upgrade_incubated_capability(target_root, source_kit, name, dry_run=dry_run)
        return
    # An externally-sourced capability moves by its pin, never as shipped
    # (COR-041), and moving a pin waits on #3229. Refused before the bundle is
    # read, so a capability the bundle ships by the same name is never taken for it.
    if origin == caps.EXTERNALLY_SOURCED:
        _refuse_upgrading_externally_sourced(target_root, name)
    # The methodology's source run by its own code (ADR-059 point 2): the tree a
    # kit-shipped capability is refreshed from is its own subtree, so there is
    # nothing to copy and no migration to run — re-deploy it in place (#1107).
    if caps.authored_in_source(target_root, source_kit, name):
        _upgrade_capability_in_source(target_root, source_kit, name, dry_run=dry_run)
        return

    capability_source = caps.find_capability_in_source(source_kit, name)
    if capability_source is None:
        raise click.ClickException(
            f"capability {name!r} no longer ships from source at {source_kit}/capabilities/. "
            "Use `pkit capabilities uninstall` to remove the orphan, or sync "
            "the source kit if you expect it to ship."
        )

    # Step 1 (ADR-065 point 4). First the refusal of a capability this pkit's
    # bundle ships older than the project records (point 7), with no override:
    # a transition never moves a recorded version down. The record is read once,
    # before anything is written, and serves the collision flow below.
    record = caps.read_capability_record(target_root, name, release=source_kit)
    move = capability_move(name, record.version, capability_source.package.version)
    refuse_components_bundled_older(
        [move] if move is not None else [], command=f"capabilities upgrade {name}"
    )

    # Compatibility (ADR-065 point 4, step 1; COR-010): the new version's
    # `requires_backbone` must admit the backbone the project records.
    _check_backbone_satisfied(target_root, capability_source)

    # --- Capability dependency check: direction-split (COR-030) ---

    # Direction 1 — this capability is the *dependent*: its new source version
    # may declare requires_capabilities that the installed dependencies don't
    # satisfy. Refuse with hint (operator controls which version to upgrade to).
    dep_conflicts = caps.check_capability_dependencies(
        target_root, capability_source.package.requires_capabilities
    )
    if dep_conflicts:
        lines = []
        for conflict in dep_conflicts:
            if conflict.reason == "absent":
                lines.append(
                    f"    - '{conflict.dep_name}' ({conflict.dep_version_range}) is not installed"
                )
            else:
                lines.append(
                    f"    - '{conflict.dep_name}' {conflict.dep_version_range} "
                    f"required but v{conflict.installed_version} is installed"
                )
        raise click.ClickException(
            f"capability {name!r} v{capability_source.package.version} has "
            f"unsatisfied dependencies:\n" + "\n".join(lines) + "\n"
            "Install or upgrade the required capabilities first, then retry."
        )
    # The same direction for its mandatory connections (COR-053 point 6):
    # the new version's generated `depends-on` against the wiring it would leave.
    _refuse_unmet_mandatory_upstreams(target_root, capability_source)

    # Direction 2 — this capability is a *dependency*: upgrading it to the new
    # source version may push it outside the declared range of installed
    # dependents. Warn loudly + require --force (not a hard block — a hard block
    # would deadlock since cascade-upgrade is out of scope per COR-030).
    new_version = capability_source.package.version
    _gate_desynced_dependents(
        target_root,
        name,
        new_version,
        action=f"upgrading {name!r} to v{new_version}",
        verb="upgrade",
        moving="the new version",
        force=force,
    )
    # The same direction for mandatory connections aimed at this
    # capability (COR-053 point 6): warn, naming each, and proceed under --force.
    _warn_mandatory_counterparts(
        target_root,
        name,
        action=f"upgrading {name!r} to v{new_version}",
        verb="upgrade",
        force=force,
        replacement=capability_source,
    )

    # --- Collision detection ---

    # The new collisions the source version brings (ADR-065 point 6): a name its
    # installed copy holds, or its record skips, is not new, and an artefact of
    # the release, core's or another shipped capability's, is the release's.
    prior_skipped = list(record.skipped)
    new_collisions = caps.detect_new_collisions(
        target_root,
        capability_source,
        skipped=prior_skipped,
        released=caps.shipped_capability_names(target_root, source_kit),
        release=source_kit,
    )

    if new_collisions and not interactive:
        click.echo(
            "\n  "
            + cli_render.style(
                "strong",
                f"{len(new_collisions)} new naming collision(s) introduced by "
                f"v{capability_source.package.version}:",
            )
        )
        for finding in new_collisions:
            click.echo(
                f"    - {finding.artifact_kind} '{finding.artifact_name}' "
                f"collides with {finding.target_path.relative_to(target_root)}"
            )
        raise click.ClickException(
            "refusing to upgrade with unresolved collisions. "
            "Re-run with --interactive to resolve them."
        )

    new_skipped: list[tuple[str, str]] = []
    # An override replaces the project's artefact (COR-017), and takes the name
    # out of the skip state, so the capability's artefact is copied in.
    overrides: list[tuple[str, str]] = []
    overridden: list[Path] = []
    if new_collisions and interactive:
        click.echo(
            "\n  "
            + cli_render.style(
                "strong", f"{len(new_collisions)} new collision(s) — resolve per artifact:"
            )
            + "\n"
        )
        _refuse_collisions_off_terminal(
            target_root,
            new_collisions,
            f"pkit capabilities upgrade {shlex.quote(name)} --interactive",
        )
        for finding in new_collisions:
            choice = caps.resolve_collision_interactive(target_root, finding, capability=name)
            if choice == "skip":
                new_skipped.append((finding.artifact_kind, finding.artifact_name))
            else:
                overrides.append((finding.artifact_kind, finding.artifact_name))
                overridden.extend(
                    caps.project_artefact_paths(
                        target_root, finding.artifact_kind, finding.artifact_name
                    )
                )

    # Merge prior + new skip state. De-dup by (kind, name).
    merged_skipped = tuple(sorted(set(prior_skipped).union(new_skipped).difference(overrides)))
    # An override of an agent another capability ships records the project's
    # choice of this one for the name (COR-017).
    chosen = caps.overridden_agent_choices(
        new_collisions, {artefact for kind, artefact in overrides if kind == "agent"}, name
    )

    # The transition of one capability (ADR-065 point 4): its manifest moves
    # under project/, the skips chosen above are recorded and each override
    # removes the project's artefact, then its copy, its migrations and its
    # restamp.
    from project_kit import loaded_rules

    # Its loaded set is read before the copy, and what the copy newly binds is said
    # after it (ADR-076 point 6).
    rules_before = loaded_rules.read_component(
        name, loaded_rules.component_folder(target_root, name)
    )
    refreshed_path = caps.refresh_capability(
        target_root,
        capability_source,
        skipped_artifacts=merged_skipped,
        dry_run=dry_run,
        record=record,
        overridden=overridden,
        chosen=chosen,
    )
    _echo_capability_bound(target_root, name, rules_before, capability_source.path)

    verb = "Would refresh" if dry_run else "Refreshed"
    skip_note = f" ({len(merged_skipped)} artifact(s) skipped)" if merged_skipped else ""
    click.echo(
        "\n  "
        + cli_render.style(
            "strong",
            f"{verb} capability {name!r} -> v{capability_source.package.version} "
            f"at {refreshed_path.relative_to(target_root)}/{skip_note}",
        )
    )

    if not dry_run:
        # Its derivable state (ADR-065 point 4, step 8, for this capability):
        # re-run installed adapter primitives so the harness side picks up any
        # newly-added skills/agents from the upgraded capability, render
        # `.pkit/.gitignore` again, which reads the capability's runtime-ignore
        # declarations, then provision its query commands, as sync would (#1090).
        _deploy_capability(target_root, source_kit, name)
        upgrade_agent_choices.name_the_unfilled(target_root, name)
    # Last, the questions its points declare (COR-061).
    _ask_point_questions(target_root, name, dry_run=dry_run, source=capability_source)


@main.command()
@click.option(
    "--include-refs/--no-refs",
    default=True,
    show_default=True,
    help="Run the `refs` member; `--no-refs` is `--skip refs`, kept for scripts that pass it.",
)
@click.option(
    "--only",
    "only",
    multiple=True,
    metavar="NAME",
    help="Run only the named validator(s); repeatable. A capability's validator is "
    "addressed `<capability>:<name>`.",
)
@click.option(
    "--skip",
    "skip",
    multiple=True,
    metavar="NAME",
    help="Skip the named validator(s); repeatable.",
)
def validate(include_refs: bool, only: tuple[str, ...], skip: tuple[str, ...]) -> None:
    """Check project state against invariants (per COR-004): every registered validator,
    grouped by functionality. Exit 1 on errors only.

    The backbone's members run first — manifests, schemas, configuration,
    packages, connections, versions, decisions, friction, rule-sets, refs,
    process, data, scratchpad — then each installed capability's, registered
    in its package metadata (`validators:`, each naming a `commands:` leaf that
    declares the query contract). One renderer prints every section;
    warnings, information and reports print, only errors fail. The
    diff-scoped checks (`friction check`, `migrations check-diff`, `release
    lint`) are not members: they answer about a change, not the tree.
    Reference: `.pkit/cli/README.md`, "validate"; the registry's shape is ADR-058.
    """
    from project_kit import validators

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if not (target_root / ".pkit").is_dir():
        raise click.ClickException(f"{target_root}/.pkit/ does not exist. Run 'pkit init' first.")
    skipped = [*skip, *([] if include_refs else ["refs"])]
    try:
        selected = validators.select(
            validators.registered_validators(target_root), only=only, skip=skipped
        )
    except ValueError as exc:
        raise click.ClickException(str(exc)) from exc
    results = validators.run_all(target_root, selected)
    click.echo(validators.render(target_root, results), nl=False)
    if validators.has_errors(results):
        raise SystemExit(1)


# --- refs family (per COR-013 / #74) ----------------------------------


@main.group()
def refs() -> None:
    """Reference-graph operations across agents, skills, decisions, hooks (per COR-013),
    and the lookups between a citation and its file, both ways."""


@refs.command("validate")
def refs_validate() -> None:
    """Bidirectional consistency + hook closure + exactly-one-owner check across the artifact
    corpus."""
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    found = refs_mod.validate_corpus(target_root)
    issues = [issue for issue in found if issue.kind not in refs_mod.WARNING_KINDS]
    overrides = [issue for issue in found if issue.kind == refs_mod.UNKNOWN_OVERRIDE]
    undeclared = [issue for issue in found if issue.kind == refs_mod.UNDECLARED_CATEGORY]
    unknown_fields = [issue for issue in found if issue.kind == refs_mod.UNKNOWN_FIELD]
    choices = [issue for issue in found if issue.kind == refs_mod.AGENT_CHOICE]
    reaches = [issue for issue in found if issue.kind == refs_mod.AGENT_REACH]
    warnings = [
        issue
        for issue in found
        if issue.kind in refs_mod.WARNING_KINDS
        and issue.kind
        not in (
            refs_mod.UNKNOWN_OVERRIDE,
            refs_mod.UNDECLARED_CATEGORY,
            refs_mod.UNKNOWN_FIELD,
            refs_mod.AGENT_CHOICE,
            refs_mod.AGENT_REACH,
        )
    ]
    lines = [
        cli_render.style(
            "title",
            "Reference validation — bidirectional consistency + hook closure + exactly-one-owner",
        ),
        "",
    ]
    if not issues:
        lines.append("  " + cli_render.style("strong", "All checks passed."))
    else:
        lines.append("  " + cli_render.style("strong", f"{len(issues)} issue(s) found:"))
        for issue in issues:
            lines += [f"    {issue.location}", f"      → {issue.diagnosis}"]
    if warnings:
        lines.append(
            "  "
            + cli_render.style(
                "strong",
                f"{len(warnings)} warning(s) of a citation naming a point its record does not "
                "hold, which do not fail the check:",
            )
        )
        for issue in warnings:
            lines += [f"    {issue.location}", f"      → {issue.diagnosis}"]
    if overrides:
        lines.append(
            "  "
            + cli_render.style(
                "strong",
                f"{len(overrides)} warning(s) of an override the deploy ignores, which do not "
                "fail the check:",
            )
        )
        for issue in overrides:
            lines += [f"    {issue.location}", f"      → {issue.diagnosis}"]
    if undeclared:
        lines.append(
            "  "
            + cli_render.style(
                "strong",
                f"{len(undeclared)} warning(s) of a capability's category no installed "
                "capability declares, which do not fail the check:",
            )
        )
        for issue in undeclared:
            lines += [f"    {issue.location}", f"      → {issue.diagnosis}"]
    if unknown_fields:
        lines.append(
            "  "
            + cli_render.style(
                "strong",
                f"{len(unknown_fields)} warning(s) of a key outside an agent definition's "
                "fields, which do not fail the check:",
            )
        )
        for issue in unknown_fields:
            lines += [f"    {issue.location}", f"      → {issue.diagnosis}"]
    if choices:
        lines.append(
            "  "
            + cli_render.style(
                "strong",
                f"{len(choices)} warning(s) of an agent's name no choice settles, or a choice "
                "that decides nothing, which do not fail the check:",
            )
        )
        for issue in choices:
            lines += [f"    {issue.location}", f"      → {issue.diagnosis}"]
    if reaches:
        lines.append(
            "  "
            + cli_render.style(
                "strong",
                f"{len(reaches)} warning(s) of the agents a grant may start, which do not fail "
                "the check:",
            )
        )
        for issue in reaches:
            lines += [f"    {issue.location}", f"      → {issue.diagnosis}"]
    click.echo("\n".join(lines) + "\n", nl=False)
    if issues:
        raise SystemExit(1)


@refs.command("show")
@click.argument("artifact_name")
def refs_show(artifact_name: str) -> None:
    """Show outgoing references for one agent or skill (by name)."""
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    artifacts = refs_mod.load_artifacts(target_root)
    matches = [a for a in artifacts if a.name == artifact_name]
    if not matches:
        raise click.ClickException(f"no agent or skill named {artifact_name!r}.")
    for art in matches:
        click.echo(cli_render.style("title", f"{art.kind} {art.namespace}/{art.name}"))
        click.echo(f"    path: {art.path.relative_to(target_root)}")
        for bucket, items in refs_mod.outgoing_refs(art).items():
            if items:
                click.echo("    " + cli_render.style("heading", f"{bucket}:"))
                for item in items:
                    click.echo(f"      {item}")


@refs.command("who-references")
@click.argument("target")
def refs_who_references(target: str) -> None:
    """Reverse lookup: list agents/skills that reference the target (path, record ID, hook)."""
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    artifacts = refs_mod.load_artifacts(target_root)
    matches = refs_mod.who_references(artifacts, target)
    if not matches:
        click.echo(f"  no artifact references {target!r}.")
        return
    click.echo(cli_render.style("strong", f"{len(matches)} artifact(s) reference {target!r}:"))
    for art in matches:
        click.echo(f"    {art.kind} {art.namespace}/{art.name}")


@refs.command("lookup")
@click.argument("record_ids", metavar="RECORD_ID...", nargs=-1, required=True)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Print one document answering each id given, in order: where it lies, the file and "
    "the host's anchor of a cited point's or rule's heading, whether that file arrives as a "
    "synced copy, a point's record's partial-supersession line, or why it does not resolve. "
    "Exit 0 either way.",
)
def refs_lookup(record_ids: tuple[str, ...], as_json: bool) -> None:
    """Resolve a record ID (`COR-005`, `PRJ-002`) to its file, a point of a record
    (`COR-050#14`, `PRJ-002#D1`) to its file and the anchor a repository host gives its
    heading, a rule (`RS-CMN-001`, `RS-CMN-001#point`, `[living-docs:RS-LDOC-001]`) to
    its place in its rule set, or a role or point address (`[pkit::documentation]`,
    `[pkit::documentation:readers]`) to where an installed capability declares it. A
    point of a record another overturns in part is followed by the record's top line,
    which reads "Partially superseded by …". With `--json`, several ids at once,
    answered in one document."""
    import json

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if as_json:
        document = refs_mod.lookup_document(target_root, record_ids)
        click.echo(json.dumps(document, indent=2, ensure_ascii=False))
        return
    if len(record_ids) != 1:
        raise click.UsageError("several ids are looked up with --json, in one document.")
    found = refs_mod.lookup(target_root, record_ids[0])
    if found.problem is not None:
        raise click.ClickException(f"{found.problem}.")
    for path in found.paths:
        click.echo(path)
    if found.partial_supersession is not None:
        click.echo(found.partial_supersession)


@refs.command("records-for")
@click.argument("paths", metavar="PATH...", nargs=-1, required=True)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Print one document answering each path given, in order: the `friction.exclude` "
    "entry it lies under, each record tied to it directly with its ties, and each artefact "
    "that anchors it with the records it rests on.",
)
def refs_records_for(paths: tuple[str, ...], as_json: bool) -> None:
    """The accepted records the anchors lead to from each PATH, the project's own first.

    Tied directly: a record whose own path anchor matches the path, and each record the
    artefact at the path anchors, whole or by point. Apart, each artefact whose path
    anchor matches the path, the narrowest first, with the records it rests on. A path
    under `friction.exclude` is one no path anchor stands on. A path no anchor reaches
    lists nothing, which is no sign that no record governs it. Read-only. Exit 0 when
    answered, whatever it found; 1 outside a project, when the configuration cannot be
    read, or when which folder holds the ADR records cannot be told; 2 on a usage error,
    such as a folder or a path outside the repository."""
    import json

    from project_kit import friction_discovery, path_records, validators
    from project_kit.decisions import AdrFolderUntold

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        rels = [path_records.repository_path(target_root, p, Path.cwd()) for p in paths]
    except ValueError as exc:
        raise click.UsageError(f"{exc}.") from exc
    problem = friction_discovery.unreadable_configuration(target_root)
    if problem is not None:
        raise click.ClickException(f"{problem}; `pkit validate` reports it.")
    try:
        answer = validators.as_one_run(lambda: path_records.records_for(target_root, rels))
    except AdrFolderUntold as untold:
        raise click.ClickException(
            f"{untold.message}; so which ADRs each path leads to cannot be told, and no "
            "answer is given."
        ) from untold
    if as_json:
        click.echo(json.dumps(answer.as_json(), indent=2, ensure_ascii=False))
        return
    click.echo(path_records.render_human(answer), nl=False)


@refs.command("rename")
@click.argument("old")
@click.argument("new")
@click.option(
    "--dry-run", is_flag=True, default=False, help="Report what would change without writing."
)
def refs_rename(old: str, new: str, dry_run: bool) -> None:
    """Bulk rewrite a reference value across every agent/skill (frontmatter + body)."""
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    modified = refs_mod.rename_reference(target_root, old, new, dry_run=dry_run)
    if not modified:
        click.echo(f"  no references to {old!r} found.")
        return
    verb = "would modify" if dry_run else "modified"
    click.echo(cli_render.style("strong", f"  {verb} {len(modified)} file(s):"))
    for path in modified:
        click.echo(f"    {path.relative_to(target_root)}")


@refs.command("rot")
def refs_rot() -> None:
    """List references to superseded records, dropped scratchpads, or missing files.
    Where which folder holds the ADR records cannot be told, it says so first, naming
    why, since no citation of an ADR is then checked."""
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    artifacts = refs_mod.load_artifacts(target_root)
    found = refs_mod.find_rot(target_root, artifacts)
    issues = [issue for issue in found if issue.kind != refs_mod.ADR_FOLDER]
    lines = [
        cli_render.style(
            "title", "Reference rot — superseded records, dropped scratchpads, missing files"
        ),
        "",
    ]
    for untold in (issue for issue in found if issue.kind == refs_mod.ADR_FOLDER):
        lines += [f"  {untold.location}", f"    → {untold.diagnosis}", ""]
    if not issues:
        lines.append("  no rotten references found.")
        click.echo("\n".join(lines) + "\n", nl=False)
        return
    lines.append("  " + cli_render.style("strong", f"{len(issues)} rotten reference(s):"))
    for issue in issues:
        lines += [f"    {issue.location}", f"      → {issue.diagnosis}"]
    click.echo("\n".join(lines) + "\n", nl=False)


@refs.command("graph")
@click.option(
    "--format",
    "fmt",
    type=click.Choice(["ascii", "text", "dot"]),
    default="ascii",
    show_default=True,
    help="Output format. `ascii` (default) is a tree-style diagram with "
    "box-drawing characters; `text` is a plain outline; `dot` is Graphviz "
    "(pipe to `dot -Tpng > graph.png` to render).",
)
def refs_graph(fmt: str) -> None:
    """Emit the reference graph for visualisation or downstream tooling."""
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    artifacts = refs_mod.load_artifacts(target_root)
    if fmt == "dot":
        click.echo(refs_mod.emit_graph_dot(artifacts))
    elif fmt == "text":
        click.echo(refs_mod.emit_graph_text(artifacts))
    else:
        click.echo(refs_mod.emit_graph_ascii(artifacts))


# --- hooks family (per COR-013 / #74) ---------------------------------


@main.group()
def hooks() -> None:
    """Hook-registry queries (per COR-013): list, resolve, who-needs, who-provides."""


@hooks.command("list")
def hooks_list() -> None:
    """List every declared hook with its providers (in precedence order)."""
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    providers = refs_mod.load_hook_providers(target_root)
    artifacts = refs_mod.load_artifacts(target_root)
    needed = {hk for art in artifacts for hk in art.declared.needs}
    declared_hooks = sorted({p.hook for p in providers} | needed)
    if not declared_hooks:
        click.echo("  no hooks declared.")
        return
    lines = [
        cli_render.style("title", f"Hooks — {len(declared_hooks)} declared")
        + "   (bound provider by precedence)"
    ]
    for hook in declared_hooks:
        winners = refs_mod.winning_providers(providers, hook)
        if not winners:
            marker = " (no provider)"
        elif len(winners) > 1:
            sources = ", ".join(p.source for p in winners)
            marker = cli_render.style(
                "danger", f" (same-tier collision at {winners[0].tier}: {sources})"
            )
        else:
            marker = f" -> {winners[0].tier}:{winners[0].source}"
        lines.append(f"  {hook}{marker}")
    click.echo("\n".join(lines) + "\n", nl=False)


@hooks.command("resolve")
@click.argument("hook")
def hooks_resolve(hook: str) -> None:
    """Show the provider a hook binds to (by precedence); refuse a same-tier collision."""
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    providers = refs_mod.load_hook_providers(target_root)
    winners = refs_mod.winning_providers(providers, hook)
    if not winners:
        raise click.ClickException(f"no provider declared for hook {hook!r}.")
    if len(winners) > 1:
        raise click.ClickException(f"{hook}: {refs_mod.collision_diagnosis(winners)}")
    winner = winners[0]
    click.echo(f"  {hook} -> {winner.tier}:{winner.source} ({winner.implementation})")


@hooks.command("who-needs")
@click.argument("hook")
def hooks_who_needs(hook: str) -> None:
    """List agents/skills that declare `needs: <hook>`."""
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    artifacts = refs_mod.load_artifacts(target_root)
    matches = [a for a in artifacts if hook in a.declared.needs]
    if not matches:
        click.echo(f"  no artifact declares need for {hook!r}.")
        return
    click.echo(cli_render.style("strong", f"{len(matches)} artifact(s) need {hook!r}:"))
    for art in matches:
        click.echo(f"  {art.kind} {art.namespace}/{art.name}")


@hooks.command("who-provides")
@click.argument("hook")
def hooks_who_provides(hook: str) -> None:
    """List all providers for a hook (skills + adapter/capability package.yaml)."""
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    providers = refs_mod.load_hook_providers(target_root)
    matches = refs_mod.by_precedence([p for p in providers if p.hook == hook])
    if not matches:
        click.echo(f"  no provider declared for hook {hook!r}.")
        return
    click.echo(cli_render.style("strong", f"{len(matches)} provider(s) for {hook!r}:"))
    for p in matches:
        click.echo(f"  {p.tier:8} {p.source:30} {p.implementation}")


@main.group()
def migrations() -> None:
    """Migration framework operations (per COR-010)."""


@migrations.command("check-diff")
@click.option(
    "--base",
    "base_ref",
    metavar="REF",
    default=None,
    help="Base ref to diff against. Default: $PKIT_CHECK_BASE, else the default branch "
    "(`pkit repository base` shows it).",
)
@click.option(
    "--include-working-tree",
    is_flag=True,
    default=False,
    help="Include staged + unstaged changes in the diff (pre-commit use). "
    "Without this flag, only committed changes are checked (CI's view).",
)
def migrations_check_diff(base_ref: str | None, include_working_tree: bool) -> None:
    """Verify migration coverage in the diff between the base and the project state.

    Walks the diff for migration-triggering changes (renames + deletions
    in kit-owned trees per COR-010 / `.pkit/rules/core.md` rule 7), then
    checks whether the same diff includes a matching migration script.

    The base is REF, else $PKIT_CHECK_BASE, else the default branch
    (COR-054); the diff starts where HEAD left it, and a base that resolves
    nowhere refuses the run with its fix. Default scope: committed branch
    changes only — what CI sees on a PR. With `--include-working-tree`, the
    scope extends to staged + unstaged changes — what's about to be
    committed. The pre-commit form for local use.

    It also fails a migration script the change adds, or moves in, whose
    `X.Y.0` folder is at or below the version its tier records at the
    base's tip (`.pkit/VERSION`, or the component's `package.yaml`): a
    project already at that version never runs it. A script the project
    receives by sync is not judged, nor one the tip already holds, at its
    path or renamed in its folder with the same content.

    It also fails a migration script the change adds, or moves in, whose
    number another script in its folder holds, as merging the base would
    leave the folder: the runner orders a folder's scripts by name, so two of
    one number run in an order nobody chose. A number another change took on
    the base since the branch left it counts. A script the project receives
    by sync is not judged.

    Exits 0 when covered or no triggers exist, no script targets a released
    version and none takes a number its folder holds; exits 1 when triggers
    exist without matching migrations, listing the affected tiers so the
    author can land the missing scripts, when a script targets a released
    version, naming the version to move it to, or when a script takes a
    number its folder holds, naming the number to take.
    """
    from project_kit import migrations as migrations_mod

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    found = _settled_base(target_root, base_ref)
    assert found.fork is not None and found.tip is not None  # `_settled_base` refuses without
    try:
        report = migrations_mod.check_diff_coverage(
            target_root, found.fork, include_working_tree=include_working_tree
        )
    except RuntimeError as exc:
        raise click.ClickException(str(exc)) from exc
    released = migrations_mod.released_targets(
        target_root,
        report.landed,
        base=found.ref,
        tip=found.tip,
        head=None if include_working_tree else "HEAD",
    )
    clashes = migrations_mod.number_clashes(
        target_root,
        report.landed,
        base=found.ref,
        fork=found.fork,
        tip=found.tip,
        head=None if include_working_tree else "HEAD",
    )
    migrations_mod.render_coverage_report(report)
    migrations_mod.render_released_targets(released)
    migrations_mod.render_number_clashes(clashes)
    if not report.is_covered or released or clashes:
        raise SystemExit(1)


@main.group()
def permissions() -> None:
    """Inspect the permission model and reconcile it against live harness state (per COR-028).
    Read-only."""


@permissions.command("explain")
@click.argument("agent", required=False)
def permissions_explain(agent: str | None) -> None:
    """Render the per-agent permission mental model (grants, scopes, effects)."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    click.echo(perm.explain(target_root, agent), nl=False)


@permissions.command("diff")
@click.argument("agent", required=False)
def permissions_diff(agent: str | None) -> None:
    """Reconcile the model against live `.claude/settings.json` — flags live rules no granted
    privilege justifies, and dimensions the harness can't enforce."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    report, _clean = perm.diff(target_root, agent)
    click.echo(report, nl=False)


@permissions.command("catalog")
def permissions_catalog() -> None:
    """List the privilege catalog (baseline + extensions)."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    click.echo(perm.catalog(target_root), nl=False)


@permissions.command("overview")
def permissions_overview() -> None:
    """Role-grouped catalog overview: guardrails (deny by default) vs enablers (grant to enable),
    with provenance and who each is granted to."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    click.echo(perm.overview(target_root), nl=False)


@permissions.command("grant")
@click.argument("subject")
@click.argument("privilege")
@click.option(
    "--scope",
    multiple=True,
    help="Directory glob constraining the grant (repeatable; only for scope-typed privileges).",
)
@click.option("--deny", is_flag=True, default=False, help="Record a deny grant (default: allow).")
def permissions_grant(subject: str, privilege: str, scope: tuple[str, ...], deny: bool) -> None:
    """Grant SUBJECT a PRIVILEGE (optionally scoped) — writes the model."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        click.echo(perm.grant(target_root, subject, privilege, scope, deny))
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc


@permissions.command("revoke")
@click.argument("subject")
@click.argument("privilege")
def permissions_revoke(subject: str, privilege: str) -> None:
    """Remove SUBJECT's grant of PRIVILEGE."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    click.echo(perm.revoke(target_root, subject, privilege))


@permissions.command("scaffold")
@click.argument("capability")
def permissions_scaffold(capability: str) -> None:
    """Stamp CAPABILITY's permissions/ fragment skeleton (privilege-catalog.yaml + grants.yaml).

    Standalone (not a `new capability` flag) so it serves existing
    capabilities too. Stamps the two kit-owned fragment files with the
    correct shapes and inline guidance on both authoring footguns: fragment
    keys are authored BARE (the loader applies the `<cap>:` scope), a grant
    references a fragment privilege with the SCOPED token
    `[privilege-catalog:<cap>:<name>]`, and `guardrail: true` is forbidden in
    a fragment (per ADR-016 + ADR-021). Refuses an unknown capability; refuses
    to clobber an existing fragment file.
    """
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        stamped = perm.scaffold_fragment(target_root, capability)
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc
    if not stamped:
        click.echo(
            f"Nothing stamped: both fragment files already exist under "
            f".pkit/capabilities/{capability}/permissions/ (left untouched)."
        )
        return
    for path in stamped:
        click.echo(f"Stamped: {path.relative_to(target_root)}")
    click.echo(
        "Next: replace the illustrative entries with this capability's own "
        "privilege(s) and deny(ies) — keep fragment keys BARE and reference "
        f"them with the scoped token `[privilege-catalog:{capability}:<name>]`. "
        "`pkit schemas validate` lints the grant tokens."
    )


@permissions.command("mode")
@click.argument("mode", required=False, type=click.Choice(["additive", "managed"]))
def permissions_mode(mode: str | None) -> None:
    """Show (no arg) or set the ownership mode: additive | managed."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    click.echo(perm.show_mode(target_root) if mode is None else perm.set_mode(target_root, mode))


@permissions.command("enable")
def permissions_enable() -> None:
    """Turn on live enforcement: register the PreToolUse hook + ensure the native guardrail denies
    (the double-lock). Opt-in per issue #247."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        click.echo(perm.enable(target_root))
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc


@permissions.command("disable")
def permissions_disable() -> None:
    """Turn off live enforcement: strip the PreToolUse hook registration (native guardrail denies
    stay)."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        click.echo(perm.disable(target_root))
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc


@permissions.command("apply")
def permissions_apply() -> None:
    """Additively realize the model into `.claude/settings.json` (union the projected allow rules +
    ensure guardrail denies) and report the out-of-harness gap. Additive + idempotent; managed-mode
    wholesale regeneration is separate."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        click.echo(perm.apply(target_root), nl=False)
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc


@permissions.group("setup", invoke_without_command=True)
@click.pass_context
def permissions_setup(ctx: click.Context) -> None:
    """Goal-oriented setup commands (per ADR-007): stand up a composite goal stepwise + resumably.
    No goal = list goals."""
    if ctx.invoked_subcommand is not None:
        return
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    click.echo(perm.setup_list(target_root), nl=False)


@permissions_setup.group("autonomy", invoke_without_command=True)
@click.option(
    "--profile",
    default="autonomous",
    show_default=True,
    help="The autonomy profile to activate as the goal's intent layer.",
)
@click.option(
    "--remove-overrides",
    is_flag=True,
    default=False,
    help="Auto-confirm removal of per-machine overlay attributes that override "
    "the posture (settings.local.json only; never the committed baseline). "
    "A deliberate trust gesture — NOT covered by any blanket --yes.",
)
@click.pass_context
def permissions_setup_autonomy(ctx: click.Context, profile: str, remove_overrides: bool) -> None:
    """Stand up autonomous agents: profile + enforcement + OS sandbox, then prove it.

    Resumable: re-run after the session restart to verify; finished steps are
    skipped. The goal is declared reached only when the probe proof passes.

    Detects per-machine overlay attributes (settings.local.json) that silently
    override the intended posture, warns loudly, and offers to remove them —
    consent-gated. Removal happens only on an interactive confirmation or with
    `--remove-overrides`; without consent the conflict is warned-about only."""
    if ctx.invoked_subcommand is not None:
        return
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")

    # The override-removal consent gate (#399): a dedicated trust gesture, never
    # covered by a blanket --yes. `--remove-overrides` auto-confirms; otherwise
    # prompt interactively. A declined OR non-interactive prompt means warn-only
    # (deny), not an aborted setup — an EOF/abort on the confirm is caught and
    # treated as "no" so a non-tty run still completes the posture, warning only.
    def _confirm_remove(msg: str) -> bool:
        from project_kit.project_config import stdin_is_tty

        if remove_overrides:
            return True
        if not stdin_is_tty():
            # Nobody to ask: an answer piped in is never read (#2003).
            return False
        try:
            return bool(click.confirm(msg))
        except click.Abort:
            return False

    confirm = _confirm_remove
    try:
        report, ok = perm.setup_autonomy(target_root, profile=profile, confirm=confirm)
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(report, nl=False)
    if not ok:
        raise SystemExit(1)


@permissions_setup_autonomy.command("down")
def permissions_setup_autonomy_down() -> None:
    """Tear the autonomy goal's live switches down (hook + sandbox), reporting residual state
    loudly."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        click.echo(perm.setup_autonomy_down(target_root), nl=False)
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc


@permissions.command("probe")
@click.option(
    "--subject",
    default="operator",
    show_default=True,
    help="Decide as this subject: `operator` or `agent:<name>`.",
)
@click.option(
    "--live",
    is_flag=True,
    default=False,
    help="Also execute reachability probes against the sandbox credential "
    "denyRead floor (open-attempt only; never reads content).",
)
def permissions_probe(subject: str, live: bool) -> None:
    """Probe-by-probe proof that the current model rejects/allows what it declares.

    Drives the live hook's entry point (hook_decide) over curated concrete requests
    and checks each verdict against the declared model; also checks the native
    double-lock denies. Read-only; non-zero exit if any probe is broken."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        report, ok = perm.probe(target_root, subject=subject, live=live)
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(report, nl=False)
    if not ok:
        raise SystemExit(1)


@permissions.group("diagnose", invoke_without_command=True)
@click.pass_context
def permissions_diagnose(ctx: click.Context) -> None:
    """Opt-in permission-prompt diagnostic loop (per PRJ-006): capture deferred (prompted)
    decisions, classify + rank them, and report remediations it RECOMMENDS. No subcommand =
    status."""
    if ctx.invoked_subcommand is not None:
        return
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    click.echo(perm.diagnose_status(target_root), nl=False)


@permissions_diagnose.command("on")
# Default mirrors permissions._DIAGNOSE_DEFAULT_TTL_SECONDS (8h); kept literal
# here so the option default is available at decorator-eval time without importing
# the module at CLI load. `diagnose_on` is the single source of truth at runtime.
@click.option(
    "--ttl",
    "ttl_seconds",
    default=8 * 60 * 60,
    show_default=True,
    type=int,
    help="Seconds before the diagnostic session auto-expires (it can't stay silently armed).",
)
@click.option(
    "--no-redact",
    "no_redact",
    is_flag=True,
    default=False,
    help="Log full commands instead of redacting the command tail "
    "(redaction is on by default — the tail carries paths/secrets).",
)
def permissions_diagnose_on(ttl_seconds: int, no_redact: bool) -> None:
    """Arm a bounded diagnostic session (TTL-expiring). While armed, the hook appends each deferred
    decision to a local, git-ignored, size-capped log."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        click.echo(
            perm.diagnose_on(target_root, ttl_seconds=ttl_seconds, redact=not no_redact), nl=False
        )
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc


@permissions_diagnose.command("off")
def permissions_diagnose_off() -> None:
    """Disarm the diagnostic session (remove the armed marker); the captured log is left in
    place."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    click.echo(perm.diagnose_off(target_root), nl=False)


@permissions_diagnose.command("status")
def permissions_diagnose_status() -> None:
    """Show armed/expired state + captured log size. Read-only."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    click.echo(perm.diagnose_status(target_root), nl=False)


@permissions_diagnose.command("report")
def permissions_diagnose_report() -> None:
    """Print the classified, frequency-ranked, recommend-only report over the captured log. Applies
    nothing; reports COVERAGE, not a predicted prompt decrement."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    click.echo(perm.diagnose_report(target_root), nl=False)


@permissions.group("sandbox", invoke_without_command=True)
@click.pass_context
def permissions_sandbox(ctx: click.Context) -> None:
    """OS-sandbox confinement (per ADR-004): prompt-free scripting inside the box. No subcommand =
    status."""
    if ctx.invoked_subcommand is not None:
        return
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    click.echo(perm.sandbox_status(target_root), nl=False)


@permissions_sandbox.command("enable")
@click.option(
    "--strict",
    is_flag=True,
    default=False,
    help="Also lock the unsandboxed fail-over escape hatch "
    "(allowUnsandboxedCommands: false). Optional hardening; breaks "
    "legit fail-over like `git push` / `gh` — pair with excludedCommands.",
)
@click.option(
    "--dangerously-allow-unconfined",
    is_flag=True,
    default=False,
    help="Operator-only, per-invocation: write failIfUnavailable: false "
    "(fail-open) to the gitignored settings.local.json, for this machine "
    "only. Never written to the committed settings.json — re-running "
    "enable without it restores fail-closed.",
)
def permissions_sandbox_enable(strict: bool, dangerously_allow_unconfined: bool) -> None:
    """Turn on the OS sandbox with prompt-free scripting (fail-closed, additive, idempotent)."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        click.echo(
            perm.sandbox_enable(
                target_root,
                strict=strict,
                dangerously_allow_unconfined=dangerously_allow_unconfined,
            ),
            nl=False,
        )
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc


@permissions_sandbox.command("disable")
def permissions_sandbox_disable() -> None:
    """Turn the OS sandbox off (enabled: false); operator sandbox keys survive."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        click.echo(perm.sandbox_disable(target_root), nl=False)
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc


@permissions_sandbox.group("toolkit")
def permissions_sandbox_toolkit() -> None:
    """Confinement toolkits (per ADR-008): per-tool sandbox allowances, classified
    narrowing/widening."""


@permissions_sandbox_toolkit.command("list")
def permissions_sandbox_toolkit_list() -> None:
    """List available confinement toolkits, marked by boundary effect + which are accommodated."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    click.echo(perm.confinement_list(target_root), nl=False)


@permissions_sandbox_toolkit.command("show")
@click.argument("name")
def permissions_sandbox_toolkit_show(name: str) -> None:
    """Show a toolkit's exact allowances, each marked narrowing or widening."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        click.echo(perm.confinement_show(target_root, name), nl=False)
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc


@permissions_sandbox.command("accommodate")
@click.argument("tools", nargs=-1)
@click.option(
    "--detect",
    is_flag=True,
    default=False,
    help="Also scan the project for known tools (lockfiles/manifests) and accommodate them.",
)
@click.option(
    "--socket",
    "socket_path",
    default=None,
    help='Allow a one-off unix socket by path (e.g. --socket "$SSH_AUTH_SOCK") — '
    "narrowing, per-machine, never committed (per ADR-010). Use --name to label it.",
)
@click.option(
    "--name",
    default="manual",
    show_default=True,
    help="Logical name for a --socket allowance (its recompute-replace key).",
)
@click.option(
    "--remove",
    is_flag=True,
    default=False,
    help="Remove the named toolkits' (or the --socket --name) pkit-authored entries (operator "
    "entries untouched).",
)
def permissions_sandbox_accommodate(
    tools: tuple[str, ...], detect: bool, socket_path: str | None, name: str, remove: bool
) -> None:
    """Apply NARROWING allowances so legit tooling works inside the box.

    Toolkits (build caches, sockets) are recorded in permission-config and auto-applied
    by `setup autonomy`. `--socket <path>` is a one-off per-machine socket allowance
    (never committed) — for the SSH agent / signing sockets. For carving a command OUT
    of the box, use `sandbox exclude` (explicit, loud)."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        if socket_path is not None or (remove and not tools and name != "manual"):
            click.echo(
                perm.accommodate_socket(target_root, socket_path or "", name=name, remove=remove),
                nl=False,
            )
        else:
            click.echo(perm.accommodate(target_root, tools, detect=detect, remove=remove), nl=False)
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc


@permissions_sandbox.command("exclude")
@click.argument("command", required=False)
@click.option(
    "--weaker-tls",
    is_flag=True,
    default=False,
    help="Instead of excluding a command, weaken network TLS isolation (widening).",
)
@click.option(
    "--remove",
    is_flag=True,
    default=False,
    help="Put the command back inside the box (remove the exclusion).",
)
def permissions_sandbox_exclude(command: str | None, weaker_tls: bool, remove: bool) -> None:
    """WIDENING gesture: carve a command OUT of the box so it runs UNCONFINED.

    Loud, per-invocation, NEVER written to committed config, never proposed by detect,
    never applied by setup (per ADR-008). Reported by `sandbox status` and `probe`."""
    from project_kit import permissions as perm

    if not command and not weaker_tls:
        raise click.ClickException("give a COMMAND to exclude, or --weaker-tls.")
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        click.echo(
            perm.sandbox_exclude(target_root, command or "", remove=remove, weaker_tls=weaker_tls),
            nl=False,
        )
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc


@permissions.group("profile")
def permissions_profile() -> None:
    """Named autonomy profiles (per ADR-005): a posture + a layered grant-set you select per
    project."""


@permissions_profile.command("list")
def permissions_profile_list() -> None:
    """List available profiles (shipped + project), marking the active one."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    click.echo(perm.list_profiles(target_root), nl=False)


@permissions_profile.command("show")
@click.argument("name")
def permissions_profile_show(name: str) -> None:
    """Show a profile's posture + layered grants."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        click.echo(perm.show_profile(target_root, name), nl=False)
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc


@permissions_profile.command("activate")
@click.argument("name")
@click.option(
    "--no-apply",
    is_flag=True,
    default=False,
    help="Set the model only; don't realize to settings (run `apply` yourself later).",
)
def permissions_profile_activate(name: str, no_apply: bool) -> None:
    """Activate a profile: set posture + layer its grants, then `apply` (unless --no-apply). Does
    not enable the hook."""
    from project_kit import permissions as perm

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        click.echo(perm.activate_profile(target_root, name, apply_after=not no_apply), nl=False)
    except perm.PermissionsError as exc:
        raise click.ClickException(str(exc)) from exc


@main.group()
def decisions() -> None:
    """Decision-record integrity checks across every id-space (core, project, ADR, per-capability
    DEC, rules)."""


@decisions.command("validate")
def decisions_validate() -> None:
    """Detect duplicate decision ids within an id-space (per Feature #162).

    Scans every decision record — `COR-NNN` under `.pkit/decisions/core/`,
    `PRJ-NNN` under `.pkit/decisions/project/`, `ADR-NNN` at the
    overlay-resolved `<adr-records>` path, and per-capability `DEC-NNN`
    under `.pkit/capabilities/<cap>/decisions/` — and fails if two records
    claim the same id within the same id-space. Numbering is independent
    per id-space, so the same `DEC-001` in two different capabilities is
    not a collision.

    Also sanity-checks that each record's frontmatter id matches its
    filename number, and that no rule id (`RS-<SET>-NNN`, COR-051) is
    claimed twice across the rule sets. Exits non-zero on any duplicate or
    mismatch.

    A record that arrives as a synced copy (a core record or a kit-shipped
    capability's, in a project that is not the methodology's source, or an
    externally-sourced capability's, in any project) is not checked, since
    the project cannot mend it (COR-055 point 1). It is read for its id
    alone, so a project's record that takes a synced copy's id is reported,
    on the project's record.

    Then warns, without failing, of every line where a record narrates its
    own revision — an amendment heading or marker, a revision stamped with an
    issue number or a date, change-log phrasing — since a record is refined in
    place and git history is its change log. Superseded records and records
    that arrive as synced copies are not read.

    Then checks each record's points, retired points and stubs (COR-058 point
    7), over the same records. Exits non-zero on a malformed `retired-points`,
    a stub that disagrees with its entry, a live point on a retired id, a
    successor the record neither holds nor retires, or a retired id named as its
    own successor. Warns, without failing, of
    a duplicate id, a gap in the ids and a misspelt point heading.

    Then checks each record's names in its front matter (COR-067 point 2, COR-076
    point 6): `nothing-to-carry-out`, `deferred-builds`, `overturns` and
    `takes-up`. Exits non-zero on a name out of shape or one that cannot be read,
    and on a record naming its own point among other records' points. Warns,
    without failing, of a name for a point that is not live, a point named both a
    deferred build and needing nothing, the whole record named as needing nothing
    where its points have headings, a point taken up that its record does not
    name as a deferred build, and a record that is unsettled (ADR-112 point 4).

    Then warns, without failing, of each citation in those records that names a
    point its record neither holds nor retires, written as `#N`, `point N` or a
    label, such as `DEC-035 D6` where DEC-035 numbers its points.
    """
    from project_kit import decisions_validate as decisions_mod

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    report = decisions_mod.validate_decision_ids(target_root)
    decisions_mod.print_report(report)
    decisions_mod.print_narration(decisions_mod.revision_narration(target_root))
    points = decisions_mod.point_findings(target_root)
    decisions_mod.print_points(points)
    decisions_mod.print_point_citations(decisions_mod.point_citation_findings(target_root))
    point_errors = sum(1 for finding in points if finding.severity.fails)
    if not report.is_clean or point_errors:
        failed = [
            *([f"{len(report.issues)} decision-id issue(s)"] if not report.is_clean else []),
            *([f"{point_errors} error(s) on records' points and names"] if point_errors else []),
        ]
        raise click.ClickException(" and ".join(failed) + " found.")


@decisions.command("check-diff")
@click.option(
    "--base",
    "base_ref",
    metavar="REF",
    default=None,
    help="Base ref to compare with. Default: $PKIT_CHECK_BASE, else the default branch "
    "(`pkit repository base` shows it).",
)
@click.option(
    "--head",
    "head_rev",
    metavar="REV",
    default=None,
    help="Read commit REV as the head instead of the working tree: its records read from git "
    "objects, nothing checked out, the branch point taken against REV.",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def decisions_check_diff(base_ref: str | None, head_rev: str | None, as_json: bool) -> None:
    """Check a change's numbering of points and records against its base (COR-058 point 8).

    Compares each decision record the change touches, in the working tree or,
    with --head, commit REV, with its state where this branch left the base,
    and the ids it takes with what the base took since. The base is REF, else
    $PKIT_CHECK_BASE, else the default branch (COR-054); a base that resolves
    nowhere refuses the run with its fix. A record the project receives by
    sync is skipped.

    Exits non-zero on a point dropped without being retired, a new id not past
    every id the branch point holds or retires, a point's text found only under
    another id, a duplicate id or a refused heading form the change added, a
    retired id without its stub or a stub without its entry, a new entry whose
    successor is no live point, a converted point whose id differs from its
    numbered item's, and a point id or a record id the base took since this
    branch left it. Warns, without failing, of a point's title found under
    another id with its text changed, a converted point whose id differs from
    its bold number or label, and a point added to a record in list form or a
    new record in list form. Warns too of a deferred build the change names for
    a point that a record standing at the head overturns whole or takes up
    (COR-076 point 6), and of a point the change names in `overturns` or
    `takes-up` of a record of the naming record's own id-space numbered after it
    (ADR-112 point 4).

    Lists, and fails nothing on, each record accepted at the branch point that
    the change alters or removes: each point the head adds, alters or retires,
    each of its title, status and supersession fields that changed, whether
    the text its points stand on, or its other text, changed, and apart from
    those each of its names the change adds, alters or removes. Whether an edit
    changes what the record decides is for whoever accepts it to judge (the
    decisions README, "Refining an accepted record"). --json prints the
    findings and that list as one document, and exits as the human view does.
    """
    import json

    from project_kit import decisions_check_diff as check_mod

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    commit: str | None = None
    if head_rev is not None:
        no_name = not head_rev or head_rev.startswith("-")
        commit = None if no_name else default_branch.commit_of(target_root, head_rev)
        if commit is None:
            raise click.ClickException(f"--head {head_rev!r} names no commit of this repository.")
    head = check_mod.head_records(target_root, commit)
    if not head:
        if as_json:
            click.echo(json.dumps(check_mod.as_json(None, commit), indent=2, ensure_ascii=False))
        else:
            click.echo("  No decision record here to check; no base read.")
        return
    found = _settled_base(target_root, base_ref, head_rev=commit or "HEAD")
    assert found.fork is not None and found.tip is not None  # `_settled_base` refuses without
    report = check_mod.check(
        target_root,
        head,
        base=found.ref,
        fork=found.fork,
        tip=found.tip,
        held=check_mod.held_records(target_root, commit),
    )
    if as_json:
        click.echo(json.dumps(check_mod.as_json(report, commit), indent=2, ensure_ascii=False))
    else:
        check_mod.print_report(report)
    if report.errors:
        raise click.ClickException(f"{report.errors} error(s) in the change's numbering found.")


@decisions.command("deferred-builds")
@click.option(
    "--at",
    "at",
    metavar="REV",
    default=None,
    help="Read the records of commit REV from git objects instead of the working tree. "
    "Nothing is checked out.",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def decisions_deferred_builds(at: str | None, as_json: bool) -> None:
    """List the deferred builds of the project's own records, and whether each is owed
    (COR-076 point 4, ADR-112 point 4).

    Each name in `deferred-builds` of a record the project authors, at the working
    tree or, with --at, commit REV: its record, point and start, the record's status,
    and whether the build is owed there. A build is owed where its record is not
    proposed and no record that stands ends it, by replacing its record, overturning
    it or its record, or taking it up; where it is not, the records that end it are
    given. Every record counts for what ends a build, those received by sync too, and
    a name ends one only while its record stands. The tracking key, marks and any
    issue tracker are not read. A record file that does not read, gives no id, or
    has a field standing reads out of shape is named, and the answer is then not
    whole. Read-only. Exit 0 when answered, whole or not; 1 when which folder holds
    the ADR records cannot be told or REV names no commit, with nothing on standard
    output; 2 on a usage error.
    """
    from project_kit import deferred_builds

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    commit: str | None = None
    if at is not None:
        commit = default_branch.commit_of(target_root, at)
        if commit is None:
            raise click.ClickException(f"--at {at!r} names no commit of this repository.")
    found = deferred_builds.read(target_root, commit)
    if as_json:
        click.echo(deferred_builds.render_json(deferred_builds.as_json(found)), nl=False)
    else:
        click.echo(deferred_builds.render_human(found), nl=False)


@decisions.command("check-landing")
@click.option(
    "--base",
    "base_ref",
    metavar="REF",
    default=None,
    help="The base the change would land on, else $PKIT_CHECK_BASE. There is no default: "
    "a run that names none gives no answer.",
)
@click.option(
    "--head",
    "head_rev",
    metavar="REV",
    default=None,
    help="The commit that would land. Default: HEAD. The working tree is never read.",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the check's own JSON document."
)
def decisions_check_landing(base_ref: str | None, head_rev: str | None, as_json: bool) -> None:
    """Judge what a change's merge would land on its base (COR-066 points 2 to 4, ADR-081).

    Compares each decision record and rule at the landing state, git's merge of the
    head into the base's tip, with its state at that tip. Reports each proposed there
    and not at the tip, and lists each the change makes accepted, with the commits
    that accepted it, the work before them and the edits since. A record the project
    receives by sync is skipped.

    The key `decisions.refuse-proposals`, read at the base's tip, decides whether a
    reported proposal fails the run, and only a landing on the default branch can fail.
    The default branch's name is read at that tip too. Which files the project receives
    and where the check looks are read at that tip and at the landing state.

    Exits 0 on a pass and 1 on a refusal. Where the check cannot compute what lands, it
    gives no answer and exits 3, which is never a pass. Among the causes: the base is
    unnamed or names no commit, the head names none, the head and the base share no
    history, the clone is shallow, the merge conflicts, a git command fails, or the
    synced-copy test cannot run. The CLI reference lists every cause. The check gate and
    the hooks never run it. --json prints one document either way.
    """
    from project_kit import decisions_landing as landing_mod
    from project_kit.friction_check import printable

    def no_answer(problem: str) -> NoReturn:
        if as_json:
            click.echo(landing_mod.render_json(landing_mod.no_answer_document(problem)), nl=False)
        else:
            click.echo(f"No answer: {printable(problem)}", err=True)
        raise SystemExit(landing_mod.NO_ANSWER_EXIT)

    target_root = find_target_root()
    if target_root is None:
        no_answer("not in a project tree.")
    try:
        found = landing_mod.check(target_root, base_ref, head_rev)
    except landing_mod.NoAnswer as exc:
        no_answer(exc.problem)
    for warning in found.warnings:
        click.echo(f"  warning: {printable(warning)}", err=True)
    if as_json:
        click.echo(landing_mod.render_json(landing_mod.document(found)), nl=False)
    else:
        click.echo(landing_mod.render_human(found), nl=False)
    if found.refuses:
        raise click.ClickException(
            f"{len(found.proposals)} proposal(s) would land on the default branch."
        )


@main.group()
def schemas() -> None:
    """Validate capability YAML schemas against their JSON Schema companions (per COR-018 + the
    .pkit/schemas/ area)."""


@schemas.command("validate")
@click.argument("path", type=click.Path(exists=True, path_type=Path), required=False)
@click.option(
    "--shape-only",
    is_flag=True,
    default=False,
    help="Skip the cross-file reference-resolution pass; check shape only. "
    "Useful mid-refactor when a referenced target schema doesn't exist yet.",
)
def schemas_validate(path: Path | None, shape_only: bool) -> None:
    """Validate YAML schemas against their JSON Schema companions + resolve references.

    Default (no PATH): walks the core schemas area (`.pkit/schemas/`) and
    every installed capability's `schemas/` directory under the current
    project, validates each YAML against its sibling `<name>.schema.json`,
    and reports findings.

    With PATH: validates the YAML schemas at the given file or
    directory. Useful for adopters running the validator against
    non-capability data files that follow the same conventions.

    Two passes run by default:
    - **Shape** — does the YAML satisfy the JSON Schema (per COR-018)?
    - **References** — does every `[<namespace>:<id>]` token in the YAML
      resolve to a real id in the named namespace (per COR-019)?

    With `--shape-only`, only the shape pass runs. Targets must declare
    where their ids live in the JSON Schema companion: an
    `x-pkit-id-collection` annotation (a JSON Pointer to the collection in
    the data YAML), or, for a document schema whose file is itself one
    entry, `x-pkit-entry-id` (a JSON Pointer to the document's own id). A
    companion that declares both is an error (COR-029 point 6).
    """
    from project_kit import schemas_validate as schemas_mod

    resolve = not shape_only
    if path is not None:
        report = schemas_mod.validate_path(path, target_root=find_target_root(), resolve=resolve)
    else:
        target_root = find_target_root()
        if target_root is None:
            raise click.ClickException("not in a project tree.")
        report = schemas_mod.validate_all(target_root, resolve=resolve)

    schemas_mod.print_report(report)
    if not report.is_clean:
        raise click.ClickException(f"{len(report.issues)} schema validation issue(s) found.")


@schemas.command("list")
def schemas_list() -> None:
    """List every schema in the core area and installed capabilities, grouped by owner.

    For each schema, shows whether it owns a namespace (companion declares
    `x-pkit-id-collection`, or `x-pkit-entry-id` for a document schema) and,
    if so, how many entries the namespace holds plus a preview of the ids.
    Consumer schemas (no own namespace) are marked.
    """
    from project_kit import schemas_validate as schemas_mod

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    summaries = schemas_mod.summarize_schemas(target_root)
    schemas_mod.print_schema_list(summaries)


@schemas.command("show")
@click.argument("namespace")
def schemas_show(namespace: str) -> None:
    """Show one namespace's entries with one-line summaries.

    NAMESPACE matches the schema's filename stem (e.g., `issue-types`,
    `validation-severity`). Errors cleanly when the namespace is unknown
    or ambiguous (declared by multiple owners).
    """
    from project_kit import schemas_validate as schemas_mod

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    detail = schemas_mod.detail_namespace(target_root, namespace)
    if isinstance(detail, str):
        raise click.ClickException(detail)
    schemas_mod.print_namespace_detail(detail, target_root=target_root)


@schemas.command("add")
@click.argument("namespace")
@click.argument("entry_id")
@click.option(
    "--from",
    "from_path",
    type=click.Path(dir_okay=False, path_type=Path),
    default=None,
    help="Path to a YAML or JSON file with the new entry's data. Pass `-` "
    "or omit to read from stdin.",
)
def schemas_add(namespace: str, entry_id: str, from_path: Path | None) -> None:
    """Add a new entry to an existing namespace's id collection.

    NAMESPACE is the schema's filename stem; ENTRY_ID is the new entry's
    kebab-case id. Entry fields come from `--from <path>` (YAML or JSON)
    or stdin. The companion JSON Schema's per-entry shape governs which
    fields are required; the command re-validates after the write and
    restores the prior file if validation fails.

    Refuses if the entry id is already in use (use a different id, or
    edit the existing entry directly). Refuses a document namespace
    (`x-pkit-entry-id`), which holds no collection: each document is an
    entry (COR-029 point 6).
    """
    from project_kit import schemas_authoring as authoring

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    source: Path | None = None
    if from_path is not None and str(from_path) != "-":
        if not from_path.is_file():
            raise click.ClickException(f"file not found: {from_path}")
        source = from_path
    try:
        entry_data = authoring.load_entry_data(source)
        yaml_path = authoring.add_entry_to_namespace(target_root, namespace, entry_id, entry_data)
    except authoring.SchemaAuthoringError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(
        f"Added entry {entry_id!r} to namespace {namespace!r} at "
        f"{yaml_path.relative_to(target_root)}."
    )


@schemas.command("rename")
@click.argument("namespace")
@click.argument("old_id")
@click.argument("new_id")
def schemas_rename(namespace: str, old_id: str, new_id: str) -> None:
    """Rename an entry id across the schemas mechanism.

    Updates three reference classes in one atomic operation:

    \b
    1. The namespace owner's collection (mapping key or list item id),
       or a document namespace's example document's own id.
    2. Every value-position typed token `[<namespace>:<old_id>]` in
       any YAML under the core schemas area or installed capabilities.
    3. Every mapping-key reference in fields whose companion declares
       `x-pkit-keys-from-namespace: <namespace>`.

    All affected files are validated after the rewrite; on any failure,
    every file is restored to its prior state and the issues are
    surfaced.
    """
    from project_kit import schemas_authoring as authoring

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        result = authoring.rename_entry(target_root, namespace, old_id, new_id)
    except authoring.SchemaAuthoringError as exc:
        raise click.ClickException(str(exc)) from exc

    click.echo(
        f"Renamed {old_id!r} → {new_id!r} in namespace {namespace!r} "
        f"({len(result.changes)} change(s)):"
    )
    for change in result.changes:
        click.echo(f"  [{change.kind}] {change.yaml_path.relative_to(target_root)}")
        click.echo(f"    {change.detail}")


@schemas.command("resolve")
@click.argument("token")
def schemas_resolve(token: str) -> None:
    """Resolve a typed token (`[<namespace>:<id>]`) to its target entry.

    Useful when you encounter a token in someone else's schema or output
    and want to see what it points at. Errors cleanly when the token's
    shape is malformed, the namespace isn't installed, or the id isn't
    in the namespace's collection.
    """
    from project_kit import schemas_validate as schemas_mod

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    resolution = schemas_mod.resolve_token_to_target(target_root, token)
    if isinstance(resolution, str):
        raise click.ClickException(resolution)
    schemas_mod.print_token_resolution(resolution, target_root=target_root)


@main.group()
def data() -> None:
    """Validate adopter data files against capability schemas (per COR-022)."""


@data.command("validate")
@click.argument("path", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--shape-only",
    is_flag=True,
    default=False,
    help="Skip cross-file reference resolution; validate shape only (per COR-029).",
)
def data_validate(path: Path, shape_only: bool) -> None:
    """Validate adopter data files against their bound capability schemas.

    The binding from a data file to a schema resolves in two steps
    (per COR-023):

    \b
    1. **Field-first.** A top-level `pkit_schema: <capability>:<schema>`
       field in the data file is authoritative.
    2. **Capability fallback.** Otherwise, the resolver walks every
       installed capability's schema `binds_to:` globs and uses the first
       matching one.

    If neither yields a binding, the file is reported as unresolved.
    A schema-version mismatch between the data file's `schema_version`
    and the capability schema's `schema_version` is refused with a
    migration hint; auto-migration is out of scope in v1.

    By default a second pass resolves cross-file typed references (per
    COR-029): a `[<namespace>:<id>]` token at a field the schema marks
    `x-pkit-reference-namespace` must name an id defined by some in-scope
    file bound to that namespace. The validation scope is exactly PATH —
    the id pool is the union of in-scope bound files. A dangling or
    duplicate id is an error; a reference whose namespace has no bound file
    in scope is a warning (a normal in-progress state). `--shape-only`
    skips this pass.

    PATH is a file or directory. Directories are walked recursively for
    `*.yaml` files (`.pkit/` subtrees are excluded — those are kit-managed,
    not adopter data).
    """
    from project_kit import data_validate as data_mod

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    report = data_mod.validate_path(path, target_root, resolve_references=not shape_only)
    data_mod.print_report(report)
    if report.has_errors:
        raise click.ClickException(f"{len(report.errors)} data-validation error(s) found.")


@main.group()
def settings() -> None:
    """Manage `.claude/settings.json` (per COR-002)."""


@settings.command("consolidate")
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would be removed without writing.",
)
@click.option(
    "--yes",
    is_flag=True,
    default=False,
    help="Skip the confirmation prompt and write directly.",
)
def settings_consolidate(dry_run: bool, yes: bool) -> None:
    """Remove redundant entries from `.claude/settings.json` + `.claude/settings.local.json`.

    An entry is redundant when a broader rule in the union of both
    files already covers it — e.g., `Bash(pkit new *)` is redundant
    when `Bash(pkit:*)` is present (in either file). The merge
    primitive doesn't auto-clean these on sync (it only adds, per
    COR-001's preserve-adopter-content stance); this command is the
    explicit cleanup pass.

    Walks both `.claude/settings.json` (committed) and
    `.claude/settings.local.json` (gitignored, per-machine). A redundant
    entry is removed from whichever file(s) contain it.

    Default: print the plan grouped by file, prompt for confirmation,
    then write.
    --dry-run: print only.
    --yes:     skip confirmation.
    """
    from project_kit import settings_consolidate as consolidator

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    plan = consolidator.detect_consolidation_opportunities(target_root)
    if plan is None:
        click.echo("  no .claude/settings.json or .claude/settings.local.json at this project.")
        return
    if not plan.has_redundancies:
        click.echo("  no redundant entries across .claude/settings.json + settings.local.json.")
        return

    files = plan.files_to_modify
    click.echo(
        "  "
        + cli_render.style(
            "strong", f"Found {len(plan.pairs)} redundant entry(ies) across {len(files)} file(s):"
        )
        + "\n"
    )
    for source_file in files:
        rel = source_file.relative_to(target_root)
        file_pairs = plan.pairs_in(source_file)
        click.echo("  " + cli_render.style("heading", f"{rel} ({len(file_pairs)}):"))
        for pair in file_pairs:
            click.echo(f"    {pair.redundant!r}")
            click.echo(f"      subsumed by  {pair.subsumed_by!r}")
        click.echo()

    if dry_run:
        click.echo("  (dry-run — no changes written)")
        return

    if not yes:
        from project_kit.project_config import confirm_at_terminal

        file_list = ", ".join(str(f.relative_to(target_root)) for f in files)
        confirmed = confirm_at_terminal(
            f"  Remove these entries from {file_list}?",
            refusal=f"refusing to write {file_list} without consent: stdin is not a terminal "
            "and --yes was not given (#2003). Nothing was written. To see the change first, "
            "run:\n  pkit settings consolidate --dry-run\nTo consent non-interactively, run:\n"
            "  pkit settings consolidate --yes",
        )
        if not confirmed:
            click.echo("  cancelled.")
            return

    modified = consolidator.apply_consolidation(target_root, plan)
    rels = ", ".join(str(f.relative_to(target_root)) for f in modified)
    click.echo(
        "  " + cli_render.style("strong", f"Removed {len(plan.pairs)} entry(ies) from {rels}.")
    )


# --- Capability commands (per COR-017) ------------------------------------


@capabilities.command("show")
@click.argument("name")
@click.option("--json", "as_json", is_flag=True, default=False, help="Print the machine form.")
def show_capability_cmd(name: str, as_json: bool) -> None:
    """Show a capability's connections and its rules, installed or not (COR-053 point 8).

    Its connections are read from its package metadata alone: the roles it
    provides, the points it accepts and offers, its extensions (contributes,
    subscribes, depends-on), and what would connect here — the live wiring for an
    installed capability, the wiring this project would have with it installed
    otherwise. Then the loaded rule set it ships, if any, with each accepted
    rule's id and title: installing it is the consent to them (COR-070 point 3).
    Found in the local catalogue only: the installed tree, capabilities authored
    in this repository, the capabilities that ship with this pkit. Writes nothing.
    """
    from project_kit import capability_plans as plans

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if not (target_root / ".pkit").is_dir():
        raise click.ClickException(f"{target_root}/.pkit/ does not exist. Run 'pkit init' first.")
    candidate = plans.find_candidate(target_root, find_source_kit(), name)
    if candidate is None:
        raise click.ClickException(
            f"no capability named {name!r} is installed, authored in this repository, or "
            f"ships with this pkit. Try `pkit capabilities list`."
        )
    view = plans.show(target_root, candidate)
    click.echo(plans.to_json(view) if as_json else plans.render_show(view), nl=False)


@capabilities.command("project-rule-set")
@click.argument("name")
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def project_rule_set_cmd(name: str, as_json: bool) -> None:
    """Show the project rule set an installed capability declares (COR-017).

    Read from the project's installed copy of the capability: the set it declares,
    the project's own sets that inherit its method set, directly or not, and,
    where none does, whether its install creates the set, the file and the text,
    or why it creates none. The answer a migration of the capability reads, for a
    project that installed it before it declared the set (ADR-057 point 1). Writes
    nothing, and runs under any pkit: no sync guard, as `capabilities show`.
    Exit 0 when answered, a capability that declares no set included; 1 when the
    capability is not installed or not in this project tree.
    """
    from project_kit import capabilities as caps
    from project_kit import declared_rule_sets

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if not caps.is_installed(target_root, name):
        raise click.ClickException(f"capability {name!r} is not installed.")
    component_dir = target_root / ".pkit" / "capabilities" / name
    planned = declared_rule_sets.plan(target_root, name, component_dir)
    if as_json:
        click.echo(declared_rule_sets.to_json(name, planned), nl=False)
    else:
        click.echo(declared_rule_sets.render_human(name, planned), nl=False)


def _plan_flags(plan: bool, as_json: bool) -> None:
    """`--json` is the machine form of a plan; alone it asks for nothing."""
    if as_json and not plan:
        raise click.UsageError("--json prints the plan: pass it with --plan.")


def _refuse_collisions_off_terminal(
    target_root: Path, collisions: list[CollisionFinding], command: str
) -> None:
    """Refuse, before anything is written, a collision prompt nobody can answer.

    Override, skip or inspect is the person's choice on each collision (COR-017).
    Off a terminal the question is never asked, so an answer piped in is never
    read: each collision is named and the command refused (#2003).
    """
    from project_kit.project_config import ConsentRefused, stdin_is_tty

    if stdin_is_tty():
        return
    for finding in collisions:
        click.echo(
            f"  - {finding.artifact_kind} '{finding.artifact_name}' collides with existing "
            f"{finding.target_path.relative_to(target_root)}"
        )
    raise ConsentRefused(
        "refusing to resolve the naming collisions: stdin is not a terminal, so nobody can "
        "answer override, skip or inspect (COR-017, #2003). Nothing was written. Run "
        f"`{command}` again at a terminal, or rename the project's artefact so the names no "
        "longer collide."
    )


@capabilities.command("install")
@click.argument("name")
@click.option(
    "--from",
    "source_url",
    metavar="GIT_URL",
    default=None,
    help="Install the capability another git repository incubates at "
    ".pkit/capabilities/<name>/, fetched whole with your own git credentials "
    "(COR-041, ADR-040). Pass it with --ref. Not available in this release: refused, "
    "writing nothing, until #3349.",
)
@click.option(
    "--ref",
    metavar="TAG_OR_COMMIT",
    default=None,
    help="With --from: the tag, or the commit's full id, to install the capability at. "
    "`pkit sync` keeps it there. A branch is refused: a branch pin waits on #3229. Not "
    "available in this release: refused, writing nothing, until #3349.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would be installed without writing files.",
)
@click.option(
    "--plan",
    is_flag=True,
    default=False,
    help="Show the connections the install would make, the role conflicts to resolve and "
    "what the capability needs, computed by the wiring resolver; writes nothing (COR-053 "
    "point 8).",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="With --plan: the machine form."
)
@click.option(
    "--agent-categories",
    "agents_agreed",
    is_flag=True,
    default=False,
    help="Consent to naming, for each agent category the capability declares, the agent the "
    "install would name, asked at a terminal otherwise. An agent passes it only on the "
    "person's word given for this write (COR-079 point 8).",
)
@click.option(
    "--force",
    is_flag=True,
    default=False,
    help="Install even when the capability's version falls outside a range an installed "
    "capability declares for it in requires_capabilities; the warning naming each such "
    "dependent is still printed (COR-030).",
)
def install_capability_cmd(
    name: str,
    source_url: str | None,
    ref: str | None,
    dry_run: bool,
    plan: bool,
    as_json: bool,
    agents_agreed: bool,
    force: bool,
) -> None:
    """Install a capability: copy subtree into adopter, register in manifest, re-deploy.

    Sync's guard comes first (ADR-065 point 7): the install copies the running
    pkit's capability, so it stops under a pkit at another version than the
    project records, or over an unfinished upgrade, naming sync's remedies.

    Installing a capability whose version falls outside a range an installed
    capability declares for it — required or optional — warns, naming each such
    dependent and its range, and refuses unless --force (COR-030).

    A capability whose rule set takes a name a project rule set declares is
    refused, naming the set and both files, and nothing is installed (COR-051
    point 3).

    With --from and --ref, the capability is the one another git repository
    incubates at `.pkit/capabilities/<name>/`, fetched whole at that tag or
    commit with your own git credentials, and registered externally-sourced
    with its pin (COR-041, ADR-040). It is fetched, then gated, then installed
    or refused: a refusal writes nothing, and a source that cannot be reached
    warns and installs nothing. A branch as a ref, and moving the pin of a
    capability already installed, wait on #3229.

    Not available in this release: until #3349, --from and --ref are refused
    before anything is read or written, --dry-run and --plan included.
    """
    refuse_inside_migration("capabilities install")
    from project_kit import capabilities as caps

    if source_url is not None or ref is not None:
        _refuse_install_from_another_repository()
    _plan_flags(plan, as_json)
    pin = _install_pin(source_url, ref)

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if not (target_root / ".pkit").is_dir():
        raise click.ClickException(f"{target_root}/.pkit/ does not exist. Run 'pkit init' first.")

    source_kit = find_source_kit()
    command = f"capabilities install {name}{_pin_arguments(pin)}"
    # Sync's guard first (ADR-065 point 7): it stops wherever `pkit sync` stops,
    # before anything is read or written, and lets the methodology's source
    # pass. It stops `--dry-run` and `--plan` too: under another pkit, both would
    # preview the install of another release's capability, which would refuse.
    refuse_version_mismatch(target_root, source_kit, command=command)
    # The methodology's source repository run by code that is not its own (the
    # gap, ADR-059): the install would copy the running code's capability
    # subtree into the tree it is built from. Refuse before any other pre-flight
    # (sync's guard lets the source pass), the plan included, since the install
    # it previews would refuse (#1090).
    refuse_propagation_into_source(
        target_root,
        source_kit,
        command=command,
        would=(
            "copy the capability's subtree from that tree into the one it is built from"
            if pin is None
            else "land a fetched capability in the tree it is built from, registered by "
            "code that is not its own"
        ),
        own_code_does=None,
    )

    # A reserved name is refused before lookup, so the refusal names the
    # reservation rather than reporting the capability as missing; so is a name
    # an adapter holds, which no capability may share.
    caps.refuse_reserved_capability_name(name)
    caps.refuse_name_held_by_other_kind(target_root, "capability", name)

    if pin is not None:
        _install_externally_sourced(
            target_root,
            source_kit,
            name,
            pin,
            dry_run=dry_run,
            plan=plan,
            as_json=as_json,
            agents_agreed=agents_agreed,
            force=force,
        )
        return

    capability_source = caps.find_capability_in_source(source_kit, name)
    if capability_source is None:
        raise click.ClickException(
            f"no capability named {name!r} ships in this kit version. "
            f"Try `pkit capabilities list` to see what's available."
        )

    # Pre-flight: already installed?
    if caps.is_installed(target_root, name):
        raise click.ClickException(
            f"capability {name!r} is already installed. "
            f"Use `pkit capabilities upgrade {name}` to refresh."
        )

    _install_from(
        target_root,
        source_kit,
        capability_source,
        None,
        dry_run=dry_run,
        plan=plan,
        as_json=as_json,
        agents_agreed=agents_agreed,
        force=force,
    )


def _refuse_install_from_another_repository() -> NoReturn:
    """Refuse `--from` and `--ref` until #3349 lands (#3359).

    The fetch takes the commit a pin records only while the pin's ref still
    names it, and #3349 replaces that handling of a moved ref. So no release
    ships an install from another repository before then. The refusal names
    no source, which may carry a credential (ADR-040 point 2). Sync of a
    capability already installed from another repository is not held. #3349
    removes this refusal.
    """
    raise click.ClickException(
        "installing a capability from another repository (--from, --ref) is not available "
        "in this release. It waits on a later release, which changes how a fetch takes the "
        "commit a pin records once the pin's ref has moved (#3349). Nothing was fetched or "
        "written. A capability already installed from another repository is not held: "
        "`pkit sync` keeps it at its pin as before."
    )


def _install_pin(source_url: str | None, ref: str | None) -> CapabilityPin | None:
    """The pin `--from` and `--ref` name, or None for a capability the running pkit ships.

    The two go together. A pin pkit does not take is refused here, before any
    other check reads the project (`capability_fetch.refuse_pin`): a source that
    carries a credential is never passed on, recorded or printed (ADR-040 point 2).
    """
    from project_kit import capability_fetch
    from project_kit import manifest as manifest_mod

    if source_url is None and ref is None:
        return None
    if source_url is None or ref is None:
        raise click.UsageError(
            "--from and --ref go together: the git source, and the tag or commit to install at."
        )
    pin = manifest_mod.CapabilityPin(source=source_url, ref=ref)
    try:
        capability_fetch.refuse_pin(pin)
    except capability_fetch.FetchRefused as exc:
        raise click.ClickException(f"{_sentence(exc)} Nothing was installed.") from exc
    return pin


def _pin_arguments(pin: CapabilityPin | None) -> str:
    """`--from` and `--ref` as a command that re-runs the install names them."""
    if pin is None:
        return ""
    return f" --from {shlex.quote(pin.source)} --ref {shlex.quote(pin.ref)}"


def _install_externally_sourced(
    target_root: Path,
    source_kit: Path,
    name: str,
    pin: CapabilityPin,
    *,
    dry_run: bool,
    plan: bool,
    as_json: bool,
    agents_agreed: bool,
    force: bool,
) -> None:
    """Install capability *name* from another git repository, at *pin* (COR-041, ADR-040).

    The name is checked first, before anything is fetched: a capability of the
    name already registered, whatever its origin, or files at its landing path
    outside its ``project/`` tier, are reported and refused, never overwritten
    (point 6). One already installed from this pin is refused naming `pkit
    sync`, and one installed from another source or ref is refused naming
    uninstall, since moving a pin waits on #3229.

    Then point 4's order: the subtree is fetched whole at the pin
    (`capability_fetch.fetched`), its ``package.yaml`` read, and the gates every
    install runs judge it (`_install_from`), before anything is written. A
    source that cannot be reached, a ref it does not hold or a credential it
    refuses warns loudly and installs nothing, and the command ends without
    failing: a fetch that fails degrades, never refuses (point 7). The staged
    copy is removed whatever the outcome. Under `--plan --json` the lines about
    the fetch go to standard error, so the plan alone reaches standard output.
    The pin is recorded with the commit the fetch took (`CapabilityPin.commit`).
    """
    from dataclasses import replace

    from project_kit import capabilities as caps
    from project_kit import capability_fetch

    _refuse_landing_held(target_root, name, pin)
    # The methodology's source run by its own code (ADR-059 point 2): every
    # subtree at `.pkit/capabilities/` is authored there and bundled from there,
    # and install there copies nothing, so a fetched copy has nowhere to land.
    if caps.authored_in_source(target_root, source_kit, name):
        raise click.ClickException(
            f"refusing to install {name!r} from {caps.pin_text(pin)}: this is the "
            "methodology's source repository, where every capability at "
            ".pkit/capabilities/ is authored and bundled from, and install copies nothing "
            "there (ADR-059). A fetched copy would ship in its releases. Nothing was fetched "
            "or written. Install it in a project instead."
        )
    shipped = caps.find_capability_in_source(source_kit, name)
    if shipped is not None:
        click.echo(
            f"note: the running pkit ships a capability named {name!r} too "
            f"(v{shipped.package.version}). This install makes {name!r} the one fetched from "
            f"{caps.pin_text(pin)}, and neither sync nor upgrade reads the shipped one as it.",
            err=as_json,
        )
    click.echo(f"Fetching capability {name!r} from {caps.pin_text(pin)}", err=as_json)
    try:
        with capability_fetch.fetched(pin, name) as got:
            capability_source = caps.fetched_capability(got.path, name)
            if capability_source is None:
                raise click.ClickException(
                    f"{caps.pin_text(pin)} holds .pkit/capabilities/{name}/, but no package.yaml "
                    f"there names the capability {name!r}. Nothing was installed."
                )
            click.echo(
                f"  fetched v{capability_source.package.version}, commit {got.commit}",
                err=as_json,
            )
            _install_from(
                target_root,
                source_kit,
                capability_source,
                # The pin records the commit fetched, so sync follows no tag moved since.
                replace(pin, commit=got.commit),
                dry_run=dry_run,
                plan=plan,
                as_json=as_json,
                agents_agreed=agents_agreed,
                force=force,
            )
    except capability_fetch.FetchRefused as exc:
        raise click.ClickException(f"{_sentence(exc)} Nothing was installed.") from exc
    except capability_fetch.FetchFailed as exc:
        click.echo(
            f"⚠ WARNING: capability {name!r} could not be fetched from {caps.pin_text(pin)}: "
            f"{_sentence(exc)} Nothing was installed or activated (ADR-040 point 7).",
            err=True,
        )


def _sentence(exc: Exception) -> str:
    """An exception's message as one sentence, ending in a full stop."""
    return str(exc).rstrip(".") + "."


def _refuse_landing_held(target_root: Path, name: str, pin: CapabilityPin) -> None:
    """Refuse an externally-sourced install whose name is held, before anything is
    fetched (ADR-040 point 6), naming what holds it and the way on."""
    from project_kit import capabilities as caps
    from project_kit import capability_fetch

    wanted = caps.pin_text(pin)
    if caps.installed_capability_origins(target_root).get(name) == caps.EXTERNALLY_SOURCED:
        recorded = caps.read_capability_pin(target_root, name)
        # The same source and ref: the commit recorded beside them is what they named.
        if recorded is not None and (recorded.source, recorded.ref) == (pin.source, pin.ref):
            raise click.ClickException(
                f"capability {name!r} is already installed from {wanted}. `pkit sync` brings "
                "its copy to that pin."
            )
        installed_from = (
            caps.pin_text(recorded)
            if recorded is not None
            else "a pin its manifest does not record"
        )
        raise click.ClickException(
            f"capability {name!r} is already installed from {installed_from}. Moving it to "
            f"another source or ref waits on {capability_fetch.PIN_TRANSITION_ISSUE}: uninstall "
            f"it first (`pkit capabilities uninstall {name}`), then install it from {wanted}. "
            "Nothing was fetched or written."
        )
    held = caps.landing_held(target_root, name)
    if held is not None:
        raise click.ClickException(
            f"capability {name!r} cannot be installed from {wanted}: the name is held by "
            f"{held}. A fetched capability never lands over another (ADR-040 point 6). "
            "Nothing was fetched or written."
        )


def _install_from(
    target_root: Path,
    source_kit: Path,
    capability_source: CapabilitySource,
    pin: CapabilityPin | None,
    *,
    dry_run: bool,
    plan: bool,
    as_json: bool,
    agents_agreed: bool,
    force: bool,
) -> None:
    """Gate, then install, *capability_source*: the tail every install runs.

    The source is the running pkit's capability where *pin* is None, and one a
    fetch staged from another repository otherwise, which is registered
    externally-sourced with its pin. The plan, or the gates — the backbone, the
    capability's dependencies, the ranges installed capabilities declare on it,
    its mandatory upstreams and its rule-set names — then the collisions, the
    copy and registration, the rule set, the write categories' defaults, the
    deploy, the points' questions and what would answer the capability. Nothing
    is written before every gate has passed.
    """
    from project_kit import capabilities as caps

    name = capability_source.name
    origin = caps.KIT_SHIPPED if pin is None else caps.EXTERNALLY_SOURCED

    if plan:
        # The plan runs before the gates: what the gates refuse on — the backbone
        # and dependency ranges — is among what the plan reports it needs, and a
        # range an installed capability declares on it among the findings it adds.
        from project_kit import capability_plans as plans

        candidate = plans.candidate_of(capability_source, origin, installed=False)
        if candidate is None:
            raise click.ClickException(f"capability {name!r}'s package.yaml does not read.")
        install_plan = plans.plan_install(target_root, candidate)
        click.echo(
            plans.to_json(install_plan) if as_json else plans.render_install_plan(install_plan),
            nl=False,
        )
        return

    # Pre-flight: backbone-version satisfaction. Shared with `register` via
    # `_check_backbone_satisfied` (COR-007 pattern-extraction): both capability-
    # entry paths refuse when the project's backbone is outside the capability's
    # requires_backbone range, so neither path can activate a capability the
    # backbone cannot support.
    _check_backbone_satisfied(target_root, capability_source)

    # Pre-flight: capability dependency check (COR-030).
    # Refuse if a required dependency is absent, or any installed dependency's
    # version is outside the declared range. Never auto-installs.
    dep_conflicts = caps.check_capability_dependencies(
        target_root, capability_source.package.requires_capabilities
    )
    if dep_conflicts:
        lines = []
        for conflict in dep_conflicts:
            if conflict.reason == "absent":
                lines.append(
                    f"    - '{conflict.dep_name}' ({conflict.dep_version_range}) is not installed"
                )
            else:
                lines.append(
                    f"    - '{conflict.dep_name}' {conflict.dep_version_range} "
                    f"required but v{conflict.installed_version} is installed"
                )
        raise click.ClickException(
            f"capability {name!r} v{capability_source.package.version} has "
            f"unsatisfied dependencies:\n" + "\n".join(lines) + "\n"
            "Install or upgrade the required capabilities first."
        )

    # The other direction: the ranges installed capabilities declare for this one
    # (COR-030's dependency side). Warn, naming each dependent its version would
    # desync, and refuse unless --force — as upgrading a dependency does.
    _gate_desynced_dependents(
        target_root,
        name,
        capability_source.package.version,
        action=f"installing {name!r} v{capability_source.package.version}",
        verb="install",
        moving=f"v{capability_source.package.version}",
        force=force,
    )

    # Pre-flight: mandatory connections (COR-053 point 6). Refuse when an
    # upstream the capability marks mandatory is missing or incompatible.
    _refuse_unmet_mandatory_upstreams(target_root, capability_source)

    # Pre-flight: rule-set names (COR-051 point 3). Refuse a capability whose rule
    # set takes a name a project set declares, before the collision prompt asks.
    _refuse_rule_set_names_taken(target_root, capability_source)

    # The methodology's source run by its own code (ADR-059 point 2): the tree the
    # capability would be copied from is its destination. Register it in place —
    # a copy would put the tree onto itself (#1107). A fetched capability never
    # gets here in the source: `_install_externally_sourced` refuses it there.
    if pin is None and caps.authored_in_source(target_root, source_kit, name):
        _install_capability_in_source(
            target_root,
            source_kit,
            capability_source,
            dry_run=dry_run,
            agents_agreed=agents_agreed,
        )
        return

    # Pre-flight: collision detection.
    collisions = caps.detect_collisions(target_root, capability_source, release=source_kit)
    skipped: list[tuple[str, str]] = []
    # The project's artefacts an override replaces (COR-017), removed once the
    # capability's are in place.
    overridden: list[Path] = []

    if collisions:
        click.echo(
            "\n  "
            + cli_render.style("strong", f"{len(collisions)} naming collision(s) detected:")
            + "\n"
        )
        _refuse_collisions_off_terminal(
            target_root,
            collisions,
            f"pkit capabilities install {shlex.quote(name)}{_pin_arguments(pin)}",
        )
        for finding in collisions:
            choice = caps.resolve_collision_interactive(target_root, finding, capability=name)
            if choice == "skip":
                skipped.append((finding.artifact_kind, finding.artifact_name))
            else:
                overridden.extend(
                    caps.project_artefact_paths(
                        target_root, finding.artifact_kind, finding.artifact_name
                    )
                )

    # Install.
    installed_path = caps.install_capability(
        target_root,
        capability_source,
        skipped_artifacts=tuple(skipped),
        dry_run=dry_run,
        pin=pin,
    )
    caps.apply_overrides(target_root, overridden, dry_run=dry_run)
    # An override of an agent another capability ships records the project's
    # choice of this one for the name, once it is registered (COR-017). Only an
    # agent's own answer counts: a skill of the same name may have been overridden
    # while the agent was skipped.
    overridden_agents = {
        finding.artifact_name
        for finding in collisions
        if finding.artifact_kind == "agent" and ("agent", finding.artifact_name) not in skipped
    }
    caps.record_agent_choices(
        target_root,
        caps.overridden_agent_choices(collisions, overridden_agents, name),
        dry_run=dry_run,
    )

    verb = "Would install" if dry_run else "Installed"
    skip_note = f" ({len(skipped)} artifact(s) skipped)" if skipped else ""
    pinned = f", externally sourced from {caps.pin_text(pin)}" if pin is not None else ""
    click.echo(
        "\n  "
        + cli_render.style(
            "strong",
            f"{verb} capability {name!r} v{capability_source.package.version} "
            f"at {installed_path.relative_to(target_root)}/{pinned}{skip_note}",
        )
    )
    _create_declared_rule_set(target_root, capability_source, dry_run=dry_run)
    _echo_capability_bound(target_root, name, None, capability_source.path)
    # The defaults its write categories declare, before the deploy (ADR-088 point 5).
    _write_declared_defaults(target_root, capability_source, dry_run=dry_run, release=source_kit)
    _name_chosen_agents(target_root, capability_source, dry_run=dry_run, agreed=agents_agreed)

    if not dry_run:
        # Re-run installed adapter primitives so the harness picks up
        # the capability's newly-copied skills and agents (e.g.,
        # deploy-skills.sh symlinks them into .claude/skills/).
        # Mirrors what `pkit capabilities upgrade` does after refresh and
        # what `pkit init` does after its first-time copy. Then provision the
        # capability's query commands, so an offline `pkit validate` answers
        # without a `pkit sync` first (#1090).
        _deploy_capability(target_root, source_kit, name)
    # The questions its points declare (COR-061).
    _ask_point_questions(target_root, name, dry_run=dry_run, source=capability_source)
    if not dry_run:
        from project_kit import capability_plans as plans

        click.echo(plans.suggestions_after_install(target_root, source_kit, name), nl=False)


def _install_capability_in_source(
    target_root: Path,
    source_kit: Path,
    capability_source: CapabilitySource,
    *,
    dry_run: bool,
    agents_agreed: bool,
) -> None:
    """Install a capability whose subtree is its source: register it, copy nothing (#1107).

    In the methodology's source repository run by its own code
    (`caps.authored_in_source`), the capability `install` finds in the tree the
    running code resolves is the one at its destination. It is registered in
    place with origin `kit-shipped` (`caps.register_capability_in_source`) and
    deployed like any install. Its own skills and agents are no collision
    against themselves, so only a collision with *other* content is looked for,
    as `register` does; and since nothing is copied there is nothing to skip, so
    one is refused rather than resolved.
    """
    from project_kit import capabilities as caps

    name = capability_source.name
    _refuse_collisions_in_place(target_root, capability_source)
    registered_path = caps.register_capability_in_source(
        target_root, capability_source, dry_run=dry_run
    )

    verb, copied = ("Would register", "would be") if dry_run else ("Registered", "was")
    click.echo(
        "\n  "
        + cli_render.style(
            "strong",
            f"{verb} capability {name!r} v{capability_source.package.version} in place at "
            f"{registered_path.relative_to(target_root)}/: it is authored in this "
            f"repository, the methodology's source, so nothing {copied} copied (ADR-059).",
        )
    )
    _create_declared_rule_set(target_root, capability_source, dry_run=dry_run)
    _echo_capability_bound(target_root, name, None, capability_source.path)
    _write_declared_defaults(target_root, capability_source, dry_run=dry_run, release=source_kit)
    _name_chosen_agents(target_root, capability_source, dry_run=dry_run, agreed=agents_agreed)

    if not dry_run:
        _deploy_capability(target_root, source_kit, name)
    _ask_point_questions(target_root, name, dry_run=dry_run, source=capability_source)
    if not dry_run:
        from project_kit import capability_plans as plans

        click.echo(plans.suggestions_after_install(target_root, source_kit, name), nl=False)


def _write_declared_defaults(
    target_root: Path, capability_source: CapabilitySource, *, dry_run: bool, release: Path
) -> None:
    """Provision the capability's default queries, then write each default its write
    categories declare into the agents overlay, before the deploy (ADR-088 point 5).

    Read from the capability in place, once the copy or the registration has run.
    Each category is written, in the block's order, only where neither the top
    level nor the owner's override gives it a value. Over a path that is absent or
    holds nothing, running install is the consent. Over content, a terminal is
    asked once for the run; on a "no", or off a terminal, those categories are
    left undefined and the fill commands named. A query with no answer, or an
    answer refused, leaves its category undefined, saying why. Install never fails
    on a default. A dry run asks no query and provisions nothing: it lists each
    category's state. A missing overlay gets no default. The other agents whose
    grants a default may not overlap are the picker's, loaded from *release*, the
    `.pkit/` tree the command brings (ADR-087 point 2); a picker it cannot reach
    leaves every category undefined, saying why."""
    from project_kit import agent_definitions, provisioning, upgrade
    from project_kit import agents_overlay as ao
    from project_kit import write_categories as wcat
    from project_kit.command_runner import registered_commands, resolve_command

    name = capability_source.name
    in_place = target_root / ".pkit" / "capabilities" / name
    categories = wcat.declared_in(name, capability_source.path if dry_run else in_place)
    if not categories:
        return
    overlay = target_root / ao.OVERLAY_PATH
    fill = "`pkit agents reconcile --write` or `pkit agents adopt <agent>`"
    if not overlay.is_file():
        click.echo(
            f"  {'skipped':<12} the capability's defaults: the agents overlay "
            f"({ao.OVERLAY_PATH.as_posix()}) is missing. Run `pkit agents reconcile --write` "
            f"to create it, then {fill}."
        )
        return
    from project_kit import agent_overlay_values

    try:
        reader = agent_overlay_values.load(target_root, release=release)
    except agent_overlay_values.Unreachable as exc:
        click.echo(f"  {'skipped':<12} the capability's defaults: {exc.message}. Then {fill}.")
        return
    document = wcat.OverlayDocument(overlay.read_text(encoding="utf-8"), reader)
    if dry_run:
        for line in _default_states(document, categories):
            click.echo(f"  {'would write' if 'to be written' in line else 'unchanged':<12} {line}")
        return
    # Step 4: the scripts the default queries name, and no other.
    commands = registered_commands(in_place)
    for category in categories:
        command = (
            resolve_command(commands, category.default_query) if category.default_query else None
        )
        if command is not None:
            query = provisioning.QueryScript(name, command.reference, command.script)
            verb, detail = provisioning.provision(query).line
            click.echo(f"  {verb:<12} {detail}")
    # Step 5: the defaults.
    try:
        outcomes = ao.plan_defaults(target_root, categories, document, moves=False, release=release)
    except wcat.OverlayDoesNotRead as exc:
        click.echo(f"  {'skipped':<12} the capability's defaults: the overlay does not read: {exc}")
        return
    except agent_definitions.Unreachable as exc:
        click.echo(
            f"  {'skipped':<12} the capability's defaults, left undefined: {exc.message}. "
            f"Then run {fill}."
        )
        return
    held = [o for o in outcomes if o.kind == ao.WRITE and o.over_content]
    taken = [o for o in outcomes if o.kind == ao.WRITE and not o.over_content]
    if held:
        listing = "".join(
            f"  {o.category.name} = {', '.join(o.paths)}  (owned by {o.category.owner})\n"
            for o in held
        )
        if upgrade.at_a_terminal() and click.confirm(
            "These paths already hold content; writing each category grants its agent "
            f"them (COR-073 point 6):\n{listing}Write them in {ao.OVERLAY_PATH.as_posix()}",
            default=True,
        ):
            taken = [o for o in outcomes if o.kind == ao.WRITE]
        else:
            for outcome in held:
                click.echo(
                    f"  {'skipped':<12} {outcome.category.name}: its paths hold content, and "
                    f"nobody at a terminal agreed to grant them. Run {fill}."
                )
    ao.apply_defaults(document, taken)
    overlay.write_text(document.text, encoding="utf-8")
    for outcome in outcomes:
        if outcome in taken:
            note = f" ({outcome.note})" if outcome.note else ""
            click.echo(
                f"  {'wrote':<12} {outcome.category.name} = {ao.listed(outcome.paths)} in "
                f"{ao.OVERLAY_PATH.as_posix()}{note}; edit it and the value is the project's."
            )
        elif outcome.kind in (ao.REFUSED, ao.NO_ANSWER):
            click.echo(
                f"  {'skipped':<12} {outcome.category.name}, left undefined: {outcome.reason}. "
                f"The deploy skips {outcome.category.owner} until {fill} writes it."
            )


def _name_chosen_agents(
    target_root: Path, capability_source: CapabilitySource, *, dry_run: bool, agreed: bool
) -> None:
    """Name an agent for each agent category the capability declares that has none, each
    on the person's yes, before the deploy (ADR-124 point 7)."""
    from project_kit import agent_appointments

    lines = (
        [
            f"  {each.category}: {each.in_words('the install')}"
            for each in agent_appointments.foreseen_at(target_root, capability_source.path)
        ]
        if dry_run
        else agent_appointments.fill(target_root, capability_source.name, consented=agreed).lines
    )
    if lines:
        click.echo("\n".join(["  Agents you can choose:", *(f"  {line}" for line in lines)]))


def _default_states(
    document: write_categories_mod.OverlayDocument,
    categories: list[write_categories_mod.WriteCategory],
) -> list[str]:
    """What install would do with each write category, for its dry run (ADR-088 point 5)."""
    from project_kit import write_categories as wcat

    lines: list[str] = []
    for category in categories:
        try:
            written = document.still_as_written(category.name)
            valued = document.gives_value(category.name, category.owner)
        except wcat.OverlayDoesNotRead as exc:
            return [f"the capability's defaults: the overlay does not read: {exc}"]
        if written is not None:
            lines.append(f"{category.name}: written earlier, left as it is")
        elif valued:
            lines.append(f"{category.name}: set by the project, left as it is")
        elif category.default_query is None:
            lines.append(f"{category.name}: to be written as [], having no default")
        else:
            lines.append(
                f"{category.name}: to be written from its query once the capability is in place"
            )
    return lines


def _create_declared_rule_set(
    target_root: Path, capability_source: CapabilitySource, *, dry_run: bool
) -> None:
    """Create the one project rule set the capability declares, once for this install
    (COR-017): only where no set of the project's own inherits its method set,
    directly or not, and never over a file or a name another set declares. Running
    install is the consent. Says what it did, and why it created none. Read from the
    copy being installed, which is the installed copy once the copy has run."""
    from project_kit import declared_rule_sets

    planned = declared_rule_sets.plan(target_root, capability_source.name, capability_source.path)
    if planned is None:
        return
    failed = None
    if planned.creates and not dry_run:
        # The capability is installed and registered already, so a write that fails
        # is said and the install goes on to deploy it.
        try:
            declared_rule_sets.create(target_root, planned)
        except FileExistsError:
            failed = f"{planned.path} appeared while install ran, and install never writes over it"
        except OSError as exc:
            failed = f"{planned.path} could not be written ({exc.strerror or exc})"
    click.echo(declared_rule_sets.outcome_line(planned, dry_run=dry_run, failed=failed))


def _refuse_collisions_in_place(target_root: Path, capability_source: CapabilitySource) -> None:
    """Refuse a capability registered in place whose artefacts collide with other content.

    `register` (an incubated capability) and `install` of a capability authored in
    the methodology's source both register a subtree that is already in place:
    its own artefacts are not collisions against themselves
    (`caps.detect_incubated_collisions` filters them), and with nothing copied
    there is no skip to offer — the author renames the artefact instead.
    """
    from project_kit import capabilities as caps

    collisions = caps.detect_incubated_collisions(
        target_root, capability_source, release=find_source_kit()
    )
    if not collisions:
        return
    click.echo(
        "\n  "
        + cli_render.style(
            "strong", f"{len(collisions)} naming collision(s) with already-installed content:"
        )
        + "\n"
    )
    for finding in collisions:
        click.echo(
            f"    - {finding.artifact_kind} '{finding.artifact_name}' "
            f"collides with {finding.target_path.relative_to(target_root)}"
        )
    raise click.ClickException(
        "rename the colliding artifact(s) in your capability tree, then retry."
    )


@capabilities.command("register")
@click.argument("name")
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would be registered without writing files.",
)
@click.option(
    "--agent-categories",
    "agents_agreed",
    is_flag=True,
    default=False,
    help="Consent to naming, for each agent category the capability declares, the agent the "
    "install would name, asked at a terminal otherwise. An agent passes it only on the "
    "person's word given for this write (COR-079 point 8).",
)
@click.option(
    "--force",
    is_flag=True,
    default=False,
    help="Register even when the capability's version falls outside a range an installed "
    "capability declares for it in requires_capabilities; the warning naming each such "
    "dependent is still printed (COR-030).",
)
def register_capability_cmd(name: str, dry_run: bool, agents_agreed: bool, force: bool) -> None:
    """Register + activate a capability authored in this repo (per COR-031).

    The capstone of capability incubation: a capability the adopter wrote
    in its own `.pkit/capabilities/<name>/` is registered *in place* (no
    copy — source and destination are the same directory) and activated
    exactly like a kit-shipped install: its skills/agents deploy and it
    participates in dependency gating. Origin `incubated-in-repo` is
    recorded in install-state so `pkit sync` leaves it untouched.

    Distinct from `install`, which copies a capability *from kit source*
    into the adopter. `register` skips the "exists in kit source" pre-flight
    (the in-repo tree is the source) but keeps the pre-flights that still
    apply: backbone-version satisfaction, naming-collision detection, and
    the capability-dependency check (COR-030).

    Idempotent on an already-registered capability, branching on origin
    (COR-031 D2): if it is already `incubated-in-repo`, this is a clean no-op;
    if it is `kit-shipped` (including the origin-unset default a manual
    registration leaves behind), it is *adopted in place* — the applicable
    pre-flights re-run and the origin is set to `incubated-in-repo` on the
    existing registry entry (no re-copy, no re-deploy), so `pkit sync` stops
    reconciling it against kit source.
    """
    refuse_inside_migration("capabilities register")
    from project_kit import capabilities as caps

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if not (target_root / ".pkit").is_dir():
        raise click.ClickException(f"{target_root}/.pkit/ does not exist. Run 'pkit init' first.")

    source_kit = find_source_kit()
    # The methodology's source repository run by code that is not its own (the
    # gap, ADR-059): registering writes install-state with that code. Refuse
    # before anything else, as `install` does (#1090).
    refuse_propagation_into_source(
        target_root,
        source_kit,
        command=f"capabilities register {name}",
        would="register the capability with that code, writing install-state into the tree "
        "it is built from",
        own_code_does=None,
    )

    # A reserved name is refused before resolution, as in `install`, and so is a
    # name an adapter holds.
    caps.refuse_reserved_capability_name(name)
    caps.refuse_name_held_by_other_kind(target_root, "capability", name)

    # Resolve the capability, preferring the in-repo (incubated) source.
    # Consulting both trees lets us surface the COR-031 boundary case where
    # a same-named capability now also ships from kit source — graduation
    # arriving unbidden — rather than silently shadowing it.
    resolved = caps.resolve_capability_source(
        name,
        source_kit=source_kit,
        target_root=target_root,
        prefer=caps.INCUBATED_IN_REPO,
    )
    if resolved is None or not resolved.in_repo:
        raise click.ClickException(
            f"no capability named {name!r} is authored in this repo at "
            f".pkit/capabilities/{name}/. To install a kit-shipped capability, "
            f"use `pkit capabilities install {name}`."
        )
    capability_source = resolved.source

    # Pre-flight: already registered? Branch on origin (COR-031 D2). A capability
    # added via the old manual workaround is registered with origin unset, which
    # reads back as kit-shipped — and `upgrade` refreshes from source without ever
    # setting `incubated-in-repo`, so there is no other path to protect it from
    # sync. Adopt it in place here; a genuinely incubated one is a clean no-op.
    already_registered = caps.is_installed(target_root, name)
    adopt_in_place = False
    if already_registered:
        current_origin = caps.read_capability_origin(target_root, name)
        if current_origin == caps.INCUBATED_IN_REPO:
            click.echo(
                "\n  "
                + cli_render.style(
                    "strong",
                    f"capability {name!r} is already registered as "
                    f"incubated-in-repo; nothing to do.",
                )
            )
            return
        # An externally-sourced copy was pulled from its pinned source, not
        # authored here (COR-041): adopting it as incubated would cut it off
        # from its pin. Refused, naming the way to author it here.
        if current_origin == caps.EXTERNALLY_SOURCED:
            raise click.ClickException(
                f"capability {name!r} is externally sourced: its copy is pulled from its "
                "pinned source, not authored here, so it is never registered as incubated. "
                f"To author it here, uninstall it (`pkit capabilities uninstall {name}`) "
                "and create it in this repository."
            )
        # kit-shipped / unset → adopt in place: run the applicable pre-flights
        # below, then set origin on the existing entry (no re-copy, no re-deploy —
        # the subtree is already installed; this is an origin-state upgrade).
        adopt_in_place = True

    # COR-031 boundary: a same-named capability now also ships from kit
    # source (graduation, before graduation is specified). Surface it so the
    # adopter can decide, rather than silently registering the in-repo copy.
    # In the methodology's source repository the in-repo subtree *is* the kit
    # source (#1107), so there is no second copy to name.
    if resolved.in_kit_source and not caps.authored_in_source(target_root, source_kit, name):
        click.echo(
            "\n  "
            + cli_render.style(
                "strong",
                f"Note: a capability named {name!r} also ships from kit source. "
                f"Registering the in-repo (incubated) copy; the kit-shipped one "
                f"is not installed.",
            )
        )

    # Pre-flight: self-consistency validation (COR-031 D1). The adopter
    # hand-authored this capability; nothing upstream validated it. Check its
    # own manifest/schemas/layout against the working tree before activating —
    # origin suppresses source-reconciliation, never self-validation.
    self_problems = caps.validate_capability_self_consistency(capability_source)
    if self_problems:
        click.echo(
            "\n  "
            + cli_render.style(
                "strong",
                f"capability {name!r} is structurally invalid ({len(self_problems)} problem(s)):",
            )
            + "\n"
        )
        for problem in self_problems:
            click.echo(f"    - {problem}")
        raise click.ClickException(
            "fix the structural problems in your capability tree, then retry."
        )

    # Pre-flight: backbone-version satisfaction. The incubated capability
    # declares a requires_backbone range; refuse if this project's backbone
    # falls outside it (the shared gate also run by `install`, per
    # `_check_backbone_satisfied`).
    _check_backbone_satisfied(target_root, capability_source)

    # Pre-flight: capability dependency check (COR-030). Identical to the
    # kit-source install path — origin does not gate dependency edges.
    dep_conflicts = caps.check_capability_dependencies(
        target_root, capability_source.package.requires_capabilities
    )
    if dep_conflicts:
        lines = []
        for conflict in dep_conflicts:
            if conflict.reason == "absent":
                lines.append(
                    f"    - '{conflict.dep_name}' ({conflict.dep_version_range}) is not installed"
                )
            else:
                lines.append(
                    f"    - '{conflict.dep_name}' {conflict.dep_version_range} "
                    f"required but v{conflict.installed_version} is installed"
                )
        raise click.ClickException(
            f"capability {name!r} v{capability_source.package.version} has "
            f"unsatisfied dependencies:\n" + "\n".join(lines) + "\n"
            "Install or upgrade the required capabilities first."
        )

    # The other direction: the ranges installed capabilities declare for this one
    # (COR-030), as install. Adopting in place moves no version, so only a new
    # registration is gated.
    if not adopt_in_place:
        _gate_desynced_dependents(
            target_root,
            name,
            capability_source.package.version,
            action=f"registering {name!r} v{capability_source.package.version}",
            verb="register",
            moving=f"v{capability_source.package.version}",
            force=force,
        )

    # Pre-flight: mandatory connections (COR-053 point 6), as install.
    _refuse_unmet_mandatory_upstreams(target_root, capability_source)

    if adopt_in_place:
        # Adopt in place: the capability is already registered and its subtree
        # already installed, so we do not re-copy or re-deploy — the only change
        # is the origin field on the existing registry entry (COR-031 D2). Skip
        # collision detection (the subtree's artifacts are already the installed
        # content and would self-collide); the applicable pre-flights above have
        # run. `--dry-run` shows the change and writes nothing.
        verb = "Would adopt" if dry_run else "Adopted"
        if not dry_run:
            caps.set_capability_origin(target_root, name, caps.INCUBATED_IN_REPO)
        click.echo(
            "\n  "
            + cli_render.style(
                "strong",
                f"{verb} {name!r} v{capability_source.package.version} as "
                f"incubated-in-repo (was {current_origin}); pkit sync will now "
                f"leave it untouched.",
            )
        )
        return

    # Pre-flight: collision detection. The capability's own skills/agents
    # already live in its in-repo tree, so detect_collisions surfaces them
    # as self-collisions; filter those out (same shape as the upgrade path,
    # which excludes the capability's own installed tree). What remains is a
    # genuine collision against *other* installed content — refuse on it,
    # since register has no interactive skip path (the adopter authored the
    # tree and would rename the artifact rather than skip-copy it).
    _refuse_collisions_in_place(target_root, capability_source)

    # Register in place (no copy) + record origin incubated-in-repo.
    registered_path = caps.register_incubated_capability(
        target_root, capability_source, dry_run=dry_run
    )

    verb = "Would register" if dry_run else "Registered"
    click.echo(
        "\n  "
        + cli_render.style(
            "strong",
            f"{verb} incubated capability {name!r} v{capability_source.package.version} "
            f"(in-repo) at {registered_path.relative_to(target_root)}/",
        )
    )
    _echo_capability_bound(target_root, name, None, capability_source.path)
    _write_declared_defaults(target_root, capability_source, dry_run=dry_run, release=source_kit)
    _name_chosen_agents(target_root, capability_source, dry_run=dry_run, agreed=agents_agreed)

    if not dry_run:
        # Run the SAME deploy primitives a kit-source install runs, so the
        # capability's skills/agents land in the harness (COR-031 D1: deploy
        # is identical regardless of origin) — its query-command provisioning
        # included (#1090).
        _deploy_capability(target_root, source_kit, name)
    # Last, the questions its points declare (COR-061).
    _ask_point_questions(target_root, name, dry_run=dry_run, source=capability_source)


def _upgrade_incubated_capability(
    target_root: Path, source_kit: Path, name: str, *, dry_run: bool
) -> None:
    """Re-apply deploy for an incubated (in-repo) capability — never reconcile against kit source.

    For an incubated capability the working tree *is* the source (COR-031
    D1/D4): there is nothing to refresh from kit source, so "upgrade" simply
    re-runs the harness deploy primitives so any newly-authored skills/agents
    in the in-repo tree land in the harness. This mirrors the sync skip-branch
    (`sync.report_incubated_capability`): source-reconciliation stays
    suppressed; only self-owned deploy re-runs.

    The capability subtree must still be readable. If it has gone missing the
    install-state is stale, but we do not route to the kit-source orphan path
    (which would suggest the destructive uninstall) — we report it plainly.
    """
    from project_kit import capabilities as caps
    from project_kit import upgrade_agent_choices

    source = caps.find_capability_in_repo(target_root, name)
    if source is None:
        raise click.ClickException(
            f"incubated capability {name!r} is registered but its in-repo "
            f"subtree at .pkit/capabilities/{name}/ is missing or unreadable. "
            "Restore the authored subtree, then retry — this is an in-repo "
            "capability, so there is no kit source to upgrade from."
        )

    verb = "Would re-deploy" if dry_run else "Re-deployed"
    click.echo(
        "\n  "
        + cli_render.style(
            "strong",
            f"{verb} incubated capability {name!r} v{source.package.version} "
            f"from its in-repo tree (no kit-source reconciliation — COR-031).",
        )
    )

    if not dry_run:
        _deploy_capability(target_root, source_kit, name)
        upgrade_agent_choices.name_the_unfilled(target_root, name)
    _ask_point_questions(target_root, name, dry_run=dry_run)


def _refuse_upgrading_externally_sourced(target_root: Path, name: str) -> NoReturn:
    """Refuse `capabilities upgrade` of an externally-sourced capability (COR-041).

    It moves by its pin, never as shipped, and moving the pin waits on #3229;
    `pkit sync` keeps its copy at the pin it has. Nothing is read or written.
    """
    from project_kit import capabilities as caps
    from project_kit import capability_fetch

    pin = caps.read_capability_pin(target_root, name)
    pinned = f" from {caps.pin_text(pin)}" if pin is not None else ""
    raise click.ClickException(
        f"capability {name!r} is externally sourced{pinned}: it moves by its pin, never as "
        f"shipped, and moving the pin waits on {capability_fetch.PIN_TRANSITION_ISSUE}. "
        "`pkit sync` keeps its copy at its pin. To take another tag or commit, uninstall it "
        f"(`pkit capabilities uninstall {name}`) and install it again with --from and --ref."
    )


def _upgrade_capability_in_source(
    target_root: Path, source_kit: Path, name: str, *, dry_run: bool
) -> None:
    """Re-deploy a capability whose subtree is its source — never copy it onto itself (#1107).

    In the methodology's source repository run by its own code
    (`caps.authored_in_source`), the tree `upgrade` would refresh a kit-shipped
    capability from is the capability's own subtree. The source is already the
    state, as sync's self-host path has it: nothing is copied, no receipt is
    restamped and no migration runs — migrations carry an adopter's copy
    forward, and this is no copy. What upgrade still refreshes is what follows
    the tree: the deploy primitives re-run and the capability's query commands
    are provisioned. The dependency and collision pre-flights are skipped with
    the copy, as for an incubated capability: nothing new arrives.
    """
    from project_kit import capabilities as caps
    from project_kit import upgrade_agent_choices

    source = caps.find_capability_in_source(source_kit, name)
    if source is None:
        raise click.ClickException(
            f"capability {name!r} is registered, but its source at "
            f".pkit/capabilities/{name}/ is missing or unreadable. Restore it — it is "
            "the capability's source in this repository, not a copy — then retry."
        )

    verb, copied = ("Would re-deploy", "would be") if dry_run else ("Re-deployed", "was")
    ran = "would run" if dry_run else "ran"
    click.echo(
        "\n  "
        + cli_render.style(
            "strong",
            f"{verb} capability {name!r} v{source.package.version} from its source at "
            f".pkit/capabilities/{name}/: it is authored in this repository, the "
            f"methodology's source, so nothing {copied} copied and no migration {ran} "
            "(ADR-059).",
        )
    )

    if not dry_run:
        _deploy_capability(target_root, source_kit, name)
        upgrade_agent_choices.name_the_unfilled(target_root, name)
    _ask_point_questions(target_root, name, dry_run=dry_run)


def _deploy_capability(target_root: Path, source_kit: Path, name: str) -> None:
    """Deploy a capability just brought in or refreshed, and provision its query commands.

    The tail `install`, `register` and `upgrade` share, after the manifest is
    written: render the capabilities' rules index, so a session loads the
    capability's rules from here on (ADR-076 point 2); re-run the installed
    adapter primitives so the harness picks up the capability's skills and
    agents; render `.pkit/.gitignore`, as sync does, so the capability's
    runtime-ignore lines are there before the next sync (ADR-009 rule 7,
    #2367); then provision its query commands, so an offline `pkit validate`
    answers without a `pkit sync` first (#1090). Deploy is identical whatever
    the capability's origin (COR-031 D1).
    """
    from project_kit import install as install_mod
    from project_kit import visibility

    ctx = install_mod.InstallContext(
        target_root=target_root,
        source_kit=source_kit,
        dry_run=False,
    )
    install_mod.render_rules_index(ctx)
    install_mod.run_installed_adapter_primitives(ctx)
    click.echo(visibility.render_runtime_ignore(target_root))
    install_mod.provision_query_commands(ctx, component=name)


def _echo_capability_bound(
    target_root: Path, name: str, before: SetReading | None, source: Path
) -> None:
    """What a capability's install, register or upgrade newly binds of its loaded set,
    read where it is copied from, against its reading `before`, none for an install
    (ADR-076 point 6). A dry run says it too, as sync's does: running the step is the
    consent to those rules, so they are read before it runs (COR-070 point 3)."""
    from project_kit import loaded_rules

    loaded_rules.echo_bound(target_root, loaded_rules.bound_by({name: before}, [(name, source)]))


def _ask_point_questions(
    target_root: Path,
    name: str,
    *,
    dry_run: bool,
    source: CapabilitySource | None = None,
) -> None:
    """The last step of a capability's install, register or upgrade (COR-061):
    the questions of the points it defines and of the points its contributions
    reach, asked where a person can answer and named otherwise. Once the
    operation has run, they are read from the live wiring. A dry run names them
    from the wiring with `source`, the version it would bring, in place."""
    from project_kit import point_questions

    sources = [source] if dry_run and source is not None else []
    wiring = point_questions.wiring_after(target_root, sources)
    point_questions.ask(
        target_root, point_questions.questions_for(wiring, capability=name), dry_run=dry_run
    )


def _check_backbone_satisfied(target_root: Path, capability_source: CapabilitySource) -> None:
    """Refuse if the project's backbone version is outside the capability's required range.

    The shared backbone-satisfaction pre-flight for both capability-entry
    paths (COR-007 pattern-extraction): `install` (kit-source copy) and
    `register` (in-repo incubated) both call this, so a capability cannot be
    activated when this project's backbone falls outside its requires_backbone
    range. `capabilities upgrade`, a transition of one capability, calls it
    for the version it moves to (ADR-065 point 4, step 1).
    An empty/unparseable range is treated as "no constraint" (the
    capability declared nothing enforceable), matching how the dependency
    check tolerates malformed ranges rather than blocking. The range is
    compared through the wiring resolver's one relation
    (`connections.range_admits`), as `pkit validate` compares it.
    """
    from project_kit.connections import range_admits
    from project_kit.manifest import read_backbone_manifest

    required = capability_source.package.requires_backbone
    backbone = read_backbone_manifest(target_root)
    if backbone is None:
        return
    if range_admits(required, backbone.backbone_version) is False:
        raise click.ClickException(
            f"capability {capability_source.name!r} requires backbone "
            f"{required}, but this project is on backbone v{backbone.backbone_version}. "
            "Upgrade the backbone (`pkit upgrade`) or relax the capability's "
            "requires_backbone, then retry."
        )


def _refuse_unmet_mandatory_upstreams(
    target_root: Path, capability_source: CapabilitySource
) -> None:
    """Refuse the capability carrying a mandatory connection its upstream
    would not meet — missing, or at another interface version (COR-053 point 6).

    The carrier's side of COR-030's direction split, shared by `install`,
    `register` and `upgrade`: the operator chooses which version of the carrier to
    install, so there is no deadlock, and no `--force`. The mark is read from the
    capability's generated `depends-on` list, the reason shown as the mark gives it.
    """
    from project_kit import capabilities as caps

    unmet = caps.unmet_mandatory_upstreams(target_root, capability_source)
    if not unmet:
        return
    raise click.ClickException(
        f"capability {capability_source.name!r} v{capability_source.package.version} has "
        f"{len(unmet)} unmet mandatory connection(s):\n"
        + "\n".join(_mandatory_line(u, carrier=False) for u in unmet)
        + "\nInstall or upgrade the upstream first, then retry (COR-053 point 6)."
    )


def _refuse_rule_set_names_taken(target_root: Path, capability_source: CapabilitySource) -> None:
    """Refuse the capability whose rule set would take a name a project rule set
    declares, naming the set and both files (COR-051 point 3).

    Run by `install` before anything is written, `--dry-run` included. Only
    validation would find the clash once installed, and a set's name is in each of
    its rule ids, so it could not be undone.
    """
    from project_kit import rule_sets as rule_sets_mod

    taken = rule_sets_mod.project_set_names_taken(
        target_root, capability_source.name, capability_source.path
    )
    if not taken:
        return
    lines = [
        f"    - {t.name}: the capability's {t.component_file}, and the project's {t.project_file}"
        for t in taken
    ]
    shipped = len({t.component_file for t in taken})
    raise click.ClickException(
        f"capability {capability_source.name!r} v{capability_source.package.version} ships "
        f"{shipped} rule set(s) whose name a project rule set already declares:\n"
        + "\n".join(lines)
        + "\nRule-set names are unique among a project's rule sets, and a set's name is in "
        "each of its rule ids, so the clash could not be undone once the capability is "
        "installed (COR-051 point 3). Nothing was installed."
    )


def _warn_mandatory_counterparts(
    target_root: Path,
    name: str,
    *,
    action: str,
    verb: str,
    force: bool,
    replacement: CapabilitySource | None = None,
) -> None:
    """Warn, naming each counterpart, when uninstalling `name` — or upgrading it to
    `replacement` — would leave another capability's mandatory connection
    unmet; proceed only under `--force` (COR-053 point 6).

    The targeted side of COR-030's direction split: never a hard block, since a
    hard block could deadlock. `action` names the operation in the warning
    (`uninstalling 'x'`), `verb` in the refusal (`uninstall`).
    """
    from project_kit import capabilities as caps

    broken = caps.mandatory_counterparts_left_unmet(target_root, name, replacement=replacement)
    if not broken:
        return
    header = f"Warning (--force): {action} leaves" if force else f"Warning: {action} would leave"
    click.echo(
        "\n  "
        + cli_render.style("strong", f"{header} {len(broken)} mandatory connection(s) unmet:")
    )
    for counterpart in broken:
        click.echo(_mandatory_line(counterpart, carrier=True))
    if not force:
        raise click.ClickException(
            f"refusing to {verb}: another capability's mandatory connection "
            "would be left unmet.\nUninstall or upgrade the dependent capabilities first, "
            "or pass --force to proceed anyway (the deadlock-free override, COR-053 point 6)."
        )
    click.echo("  Proceeding under --force; the dependents' marks stay unmet until resolved.")


def _mandatory_line(unmet: MandatoryUpstream, *, carrier: bool) -> str:
    """One unmet mark: its target, why it is not met, and the mark's reason —
    prefixed by the capability carrying it when that is not the one operated on."""
    link = "contributes to" if unmet.contributes else "depends on"
    who = f"{unmet.capability!r} {link} " if carrier else ""
    return f"    - {who}{unmet.target!r}: {unmet.problem} (mandatory: {unmet.reason})"


def _find_desynced_dependents(
    target_root: Path, dep_name: str, new_dep_version: str
) -> list[tuple[str, str]]:
    """Find installed capabilities whose declared range for *dep_name* excludes *new_dep_version*.

    Used by the dependency side of COR-030's direction split, for install,
    register and the single-capability upgrade: installing or upgrading a
    dependency capability, detect installed dependents that its version would
    desync. Every declared range counts, required or optional.

    Returns a list of (dependent_name, declared_range_string) pairs.
    Uses installed versions of the dependent side — only the dependency's
    version is moving; per the architect note in COR-030 + issue #90. Each
    range is compared through the wiring resolver's one relation
    (`connections.range_admits`); a range or version it cannot read is no
    constraint.
    """
    from project_kit import capabilities as caps
    from project_kit.connections import range_admits

    desynced: list[tuple[str, str]] = []
    for dep_cap in caps.find_declared_dependents(target_root, dep_name):
        excluding = next(
            (
                req
                for req in caps.declared_dependencies(target_root, dep_cap, dep_name)
                if range_admits(req.version, new_dep_version) is False
            ),
            None,
        )
        if excluding is not None:
            desynced.append((dep_cap, excluding.version))
    return desynced


def _declares_optional(target_root: Path, dependent: str, dep_name: str) -> bool:
    """Whether the installed capability `dependent` declares `dep_name` only as an
    optional dependency (COR-030) — one that never blocks uninstalling `dep_name`.
    An entry without the mark beside one with it reads as required, the stricter
    reading."""
    from project_kit import capabilities as caps

    entries = caps.declared_dependencies(target_root, dependent, dep_name)
    return bool(entries) and all(entry.optional for entry in entries)


def _gate_desynced_dependents(
    target_root: Path,
    name: str,
    version: str,
    *,
    action: str,
    verb: str,
    moving: str,
    force: bool,
) -> None:
    """The dependency side of COR-030's direction split, shared by install, register
    and the single-capability upgrade: installed capabilities whose declared range
    for `name` — required or optional — excludes `version`.

    Warns, naming each such dependent and its range, and refuses unless `force`.
    Under `force` the warning is still printed and the operation proceeds — never a
    hard block, which would deadlock since cascade-upgrade is out of scope.
    `action` names the operation in the warning ("upgrading 'x' to v1.2.0"), `verb`
    in the refusal, and `moving` what would desync the dependents ("the new
    version").
    """
    desynced = _find_desynced_dependents(target_root, dep_name=name, new_dep_version=version)
    if not desynced:
        return
    heading = (
        f"Warning (--force): {action} desyncs {len(desynced)} dependent(s):"
        if force
        else f"Warning: {action} would desync {len(desynced)} installed dependent(s):"
    )
    click.echo("\n  " + cli_render.style("strong", heading))
    for dependent, declared_range in desynced:
        click.echo(
            f"    - '{dependent}' declares {name!r} {declared_range} "
            f"(v{version} is outside this range)"
        )
    if force:
        click.echo(
            "  Proceeding under --force; upgrade dependent capabilities to restore consistency."
        )
        return
    raise click.ClickException(
        f"refusing to {verb}: {moving} would desync installed dependents.\n"
        f"Upgrade those capabilities to versions whose range admits v{version}, "
        "then retry — or pass --force to proceed anyway and fix dependents "
        "manually (the deadlock-free override per COR-030)."
    )


@capabilities.command("uninstall")
@click.argument("name")
@click.option(
    "--force",
    is_flag=True,
    default=False,
    help="Override the safety checks; remove even if references exist, other "
    "installed capabilities declare a required dependency on this one (COR-030), or a "
    "mandatory connection would be left unmet (COR-053 point 6).",
)
@click.option(
    "--purge",
    is_flag=True,
    default=False,
    help="For an incubated (in-repo) capability, also delete its authored "
    "subtree from disk — not just unregister it. Requires confirmation. "
    "Default for an incubated capability is to keep your authored files "
    "(COR-031). No effect on a kit-shipped capability, which always deletes "
    "its disposable copy.",
)
@click.option(
    "--yes",
    is_flag=True,
    default=False,
    help="Skip the confirmation prompts (for non-interactive use): --purge's, and in "
    "the methodology's source repository the one before unregistering a capability "
    "whose subtree is its source.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would be removed without deleting files.",
)
@click.option(
    "--plan",
    is_flag=True,
    default=False,
    help="Show the fillers lost, the processes and other counterparts left without a "
    "provider and the artefacts whose role blocks would be orphaned, computed by the "
    "wiring resolver; writes nothing (COR-053 point 8).",
)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="With --plan: the machine form."
)
def uninstall_capability_cmd(
    name: str, force: bool, purge: bool, yes: bool, dry_run: bool, plan: bool, as_json: bool
) -> None:
    """Uninstall a capability: unregister, drop stale symlinks, and delete the subtree per origin.

    Removal is origin-aware (COR-031 D4). A kit-shipped capability's subtree
    is a disposable copy of kit source, so it is deleted. An incubated
    (in-repo) capability's subtree is the adopter's only copy of authored
    work, so it is *unregistered in place* — the files stay on disk unless
    you pass --purge (which confirms first).

    In the methodology's source repository the subtree is the capability's
    source, never a copy, so nothing is deleted whatever the origin: uninstall
    says what it would have deleted, asks, and unregisters only; --purge is
    refused (ADR-059; #1107).
    """
    refuse_inside_migration("capabilities uninstall")
    from project_kit import capabilities as caps

    _plan_flags(plan, as_json)
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")

    source_kit = find_source_kit()
    # The methodology's source repository run by code that is not its own (the
    # gap, ADR-059): the subtree is the capability's source, which that code
    # cannot tell from a copy. Refuse before anything else, the plan included,
    # as the verbs that write do (#1090, #1107).
    refuse_propagation_into_source(
        target_root,
        source_kit,
        command=f"capabilities uninstall {name}",
        would=(
            "unregister the capability with that code and, where it is registered "
            "kit-shipped, delete its subtree — here the capability's source, not a copy"
        ),
        own_code_does=None,
    )

    if not caps.is_installed(target_root, name):
        raise click.ClickException(f"capability {name!r} is not installed.")

    origin = caps.read_capability_origin(target_root, name)
    incubated = origin == caps.INCUBATED_IN_REPO
    # The methodology's source run by its own code (ADR-059 point 2): the subtree
    # is the capability's source, which uninstall never deletes (#1107).
    in_source = caps.authored_in_source(target_root, source_kit, name)
    subtree = f".pkit/capabilities/{name}/"

    if plan:
        # Before the refusal checks: a plan shows what removal would change in the
        # wiring whether or not the removal would be refused.
        from project_kit import capability_plans as plans

        uninstall_plan = plans.plan_uninstall(target_root, name, origin)
        click.echo(
            plans.to_json(uninstall_plan)
            if as_json
            else plans.render_uninstall_plan(uninstall_plan),
            nl=False,
        )
        return

    if purge and in_source:
        raise click.ClickException(
            f"refusing `--purge`: {subtree} is where {name!r} is authored, the "
            "methodology's source, and uninstall never deletes a capability's source "
            "(ADR-059). Nothing was written. To remove the capability from the source, "
            f"delete it with git: `git rm -r .pkit/capabilities/{name}`."
        )

    # Declared-dependent safety check (COR-030): refuse when another installed
    # capability declares this one a required dependency in its
    # requires_capabilities. This catches behavioural dependencies that leave no
    # textual citation (complementing the find_references check below). Both
    # checks are gated by --force. An optional dependency never blocks uninstalling
    # its target, so it is filtered out here, not in `find_declared_dependents`,
    # whose whole list the install and upgrade gates read.
    if not force:
        declared_dependents = [
            dependent
            for dependent in caps.find_declared_dependents(target_root, name)
            if not _declares_optional(target_root, dependent, name)
        ]
        if declared_dependents:
            click.echo(
                "\n  "
                + cli_render.style(
                    "strong",
                    f"Refusing to uninstall {name!r}: "
                    f"{len(declared_dependents)} installed capability(ies) "
                    f"declare a required dependency on it:",
                )
                + "\n"
            )
            for dep_cap in declared_dependents:
                click.echo(f"    - {dep_cap}")
            raise click.ClickException(
                "Uninstall or upgrade the dependent capabilities first, "
                "or pass --force to override."
            )

    # Mandatory process connections aimed at it (COR-053 point 6): warn, naming
    # each counterpart the removal leaves unmet; refused unless --force, and still
    # reported under --force.
    _warn_mandatory_counterparts(
        target_root, name, action=f"uninstalling {name!r}", verb="uninstall", force=force
    )

    # Reference safety check.
    if not force:
        references = caps.find_references(target_root, name, release=source_kit)
        if references:
            click.echo(
                "\n  "
                + cli_render.style(
                    "strong",
                    f"Refusing to uninstall {name!r}: {len(references)} reference(s) found:",
                )
                + "\n"
            )
            # Show a compact summary (capped to first 10).
            for path, snippet in references[:10]:
                rel = path.relative_to(target_root) if target_root in path.parents else path
                click.echo(f"    {rel}: {snippet}")
            if len(references) > 10:
                click.echo(f"    ... and {len(references) - 10} more.")
            raise click.ClickException("Clean references first, or pass --force to override.")

    # --purge on an incubated capability deletes the adopter's only copy of
    # authored work — a destructive op. Confirm before proceeding (the
    # pause-before-destructive-ops discipline), unless --yes or --dry-run.
    from project_kit.project_config import confirm_at_terminal

    if purge and incubated and not dry_run and not yes:
        cap_dir = target_root / ".pkit" / "capabilities" / name
        confirm_at_terminal(
            f"--purge will permanently delete the authored subtree at "
            f"{cap_dir.relative_to(target_root)}/ — the only copy of this "
            f"incubated capability's work. Continue?",
            abort=True,
            refusal=f"refusing to purge {cap_dir.relative_to(target_root)}/: stdin is not a "
            "terminal and --yes was not given, so nobody confirmed deleting the only copy of "
            f"this capability's work (#2003). Nothing was removed. Deleting it is a "
            "person's decision: run the command at a terminal, or add --yes once they "
            "have agreed.",
        )

    # A kit-shipped registration is one whose uninstall deletes the subtree. In the
    # source that subtree is the capability's source, so uninstall does less than
    # the registration promises: say what it would have deleted and what it does
    # instead, and ask, unless --yes or --dry-run (#1107). An incubated one is
    # unregistered in place anyway (COR-031 D4), so there is nothing to ask.
    if in_source and not incubated:
        click.echo(
            f"\n  {name!r} is authored in this repository, the methodology's source: "
            f"{subtree} is the tree this code installs capabilities from, not a copy of it."
        )
        click.echo(
            "  Uninstalling a kit-shipped capability deletes its subtree; here that would "
            f"delete {subtree}, the capability's source. Uninstall unregisters it instead "
            "and deletes nothing (ADR-059)."
        )
        if not dry_run and not yes:
            rerun = shlex.join(
                [
                    "pkit",
                    "capabilities",
                    "uninstall",
                    name,
                    *(["--force"] if force else []),
                    "--yes",
                ]
            )
            confirm_at_terminal(
                f"Unregister {name!r} and keep {subtree}?",
                abort=True,
                refusal=f"refusing to unregister {name!r}: stdin is not a terminal and --yes "
                "was not given (#2003). Nothing was unregistered. To unregister it "
                f"non-interactively, run:\n  {rerun}",
            )

    outcome = caps.uninstall_capability(
        target_root, name, source_kit=source_kit, purge=purge, dry_run=dry_run
    )

    if outcome.files_deleted:
        verb = "Would remove" if dry_run else "Removed"
        click.echo(
            "\n  "
            + cli_render.style(
                "strong",
                f"{verb} capability {name!r} from {outcome.cap_dir.relative_to(target_root)}",
            )
        )
        # An externally-sourced copy goes, and its `project/` tier, the project's
        # own, stays (ADR-040 point 3).
        if origin == caps.EXTERNALLY_SOURCED and dry_run:
            click.echo(
                f"  (its copy from its pinned source would go; the project's own files under "
                f"{subtree}project/ would stay.)"
            )
        elif outcome.project_tier_kept is not None:
            click.echo(
                f"  (its copy from its pinned source is gone; the project's own files stay at "
                f"{outcome.project_tier_kept.relative_to(target_root)}/.)"
            )
    elif outcome.in_source and not incubated:
        verb, deleted = ("Would unregister", "would be") if dry_run else ("Unregistered", "was")
        click.echo(
            "\n  "
            + cli_render.style(
                "strong",
                f"{verb} capability {name!r}; nothing {deleted} deleted: its source "
                f"stays at {subtree}.",
            )
        )
        if not dry_run:
            click.echo(f"  (`pkit capabilities install {name}` registers it again.)")
    else:
        # Incubated, kept in place (COR-031 D4): unregistered, files retained.
        verb = "Would unregister" if dry_run else "Unregistered"
        click.echo(
            "\n  "
            + cli_render.style(
                "strong",
                f"{verb} incubated capability {name!r} in place; your authored "
                f"files are kept at {outcome.cap_dir.relative_to(target_root)}/",
            )
        )
        # The source refuses --purge, so it is offered only where it applies.
        if not dry_run and not outcome.in_source:
            click.echo("  (pass --purge to delete the authored subtree as well.)")

    if not dry_run:
        # Re-run installed adapter primitives so the harness drops stale
        # entries of a deleted subtree (e.g., deploy-skills.sh's "stale
        # removal" pass), and the agents deploy removes each copy written from
        # the capability's definitions, which no longer count once it is
        # unregistered, kept on disk or not (ADR-087 point 4). The skills of a
        # subtree kept on disk were already undeployed inside
        # `uninstall_capability`, through each adapter's undeploy primitive,
        # since a skills deploy re-run cannot see it as gone.
        from project_kit import install as install_mod

        ctx = install_mod.InstallContext(
            target_root=target_root,
            source_kit=source_kit,
            dry_run=False,
        )
        # The capability is unregistered, so the index leaves its rules out from here
        # on, its files kept or not (ADR-076 point 2).
        install_mod.render_rules_index(ctx)
        install_mod.run_installed_adapter_primitives(ctx)
        # And `.pkit/.gitignore` leaves its runtime-ignore lines out, as the next
        # sync's render would (ADR-009 rule 7, #2367).
        from project_kit import visibility

        click.echo(visibility.render_runtime_ignore(target_root))


@capabilities.command("list")
def list_capabilities_cmd() -> None:
    """List capabilities available in the kit source and which are installed."""
    from project_kit import capabilities as caps
    from project_kit.capability_fetch import shown as shown_source

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    source_kit = find_source_kit()
    available, installed = caps.list_capabilities(target_root, source_kit)
    origins = caps.installed_capability_origins(target_root)

    # Union of names the adopter can see: kit-source-available plus anything
    # installed. An incubated (in-repo) capability is installed but never in
    # `available` (it doesn't ship from kit source), so without the union it
    # would vanish from this list — exactly the visibility COR-031 requires.
    names = sorted(set(available) | set(installed))

    if not names:
        click.echo(
            cli_render.view(
                title=cli_render.title("Capabilities", "0 available"),
                sections=[cli_render.section(empty="(none ship in this kit version)")],
            ),
            nl=False,
        )
        return

    rows: list[dict[str, str]] = []
    for n in names:
        # Only mark origin for installed capabilities; an available-but-not-
        # installed one has no install-state origin to report. The mark is the one
        # `pkit status` gives, and a kit-shipped one, which status leaves unmarked,
        # is named here.
        origin_label = (
            (caps.origin_mark(origins.get(n, caps.KIT_SHIPPED)) or caps.KIT_SHIPPED)
            if n in installed
            else ""
        )
        # An externally-sourced one's pin, beside its origin (ADR-040 point 3).
        pin = (
            caps.read_capability_pin(target_root, n)
            if origins.get(n) == caps.EXTERNALLY_SOURCED
            else None
        )
        rows.append(
            {
                "name": n,
                "status": "installed" if n in installed else "",
                "origin": origin_label,
                "source": shown_source(pin.source) if pin is not None else "",
                "ref": pin.ref if pin is not None else "",
            }
        )
    click.echo(
        cli_render.view(
            title=cli_render.title(
                "Capabilities",
                f"{len(names)} known",
                gloss="install with `pkit capabilities install <name>`",
            ),
            sections=[
                cli_render.section(rows=rows, columns=["name", "status", "origin", "source", "ref"])
            ],
            commands=[
                ("pkit capabilities install <name>", "install a kit-shipped one into this project"),
                (
                    "pkit capabilities install <name> --from <git URL> --ref <tag or commit>",
                    "install one another repository keeps",
                ),
                ("pkit capabilities register <name>", "register an in-repo (incubated) one"),
            ],
        ),
        nl=False,
    )


@capabilities.command("refresh")
@click.argument("name")
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what the generated list would hold without writing the package file.",
)
def refresh_capability_cmd(name: str, dry_run: bool) -> None:
    """Regenerate a capability's generated package metadata (COR-053 point 4).

    Rewrites `connections.extensions.depends-on` in
    `.pkit/capabilities/<name>/package.yaml` from the `depends_on` its process
    definitions declare, marked `generated: true`; the rest of the file is kept
    as written. Run it where the capability is authored — after coupling a
    process, or when `pkit validate` reports the list stale. A kit-shipped
    capability installed in an adopting project is refused: its package file is
    core-owned and sync would overwrite the edit.
    """
    from project_kit import capabilities as caps
    from project_kit import install as install_mod
    from project_kit import process_dependencies as deps

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    caps.refuse_reserved_capability_name(name)
    cap_dir = target_root / ".pkit" / "capabilities" / name
    if not (cap_dir / "package.yaml").is_file():
        raise click.ClickException(
            f"no capability named {name!r} is authored in this repository at "
            f".pkit/capabilities/{name}/package.yaml."
        )
    kit_shipped = (
        caps.is_installed(target_root, name)
        and caps.read_capability_origin(target_root, name) == caps.KIT_SHIPPED
    )
    if kit_shipped and not install_mod.is_self_host(target_root, find_source_kit()):
        raise click.ClickException(
            f"capability {name!r} is kit-shipped: its package.yaml is core-owned and "
            "`pkit sync` overwrites it (the no-shared-files invariant). A stale "
            "`depends-on` list there is the capability author's to regenerate — report "
            "it upstream."
        )

    try:
        result = deps.refresh(cap_dir, dry_run=dry_run)
    except deps.RefreshError as exc:
        raise click.ClickException(str(exc)) from exc

    where = result.package_file.relative_to(target_root)
    count = f"{len(result.entries)} entry(ies)"
    if not result.changed:
        fresh = f"`{deps.DEPENDS_ON_KEY}` in {where} is fresh ({count}); nothing to write."
        click.echo("\n  " + cli_render.style("strong", fresh))
        return
    verb = "Would refresh" if dry_run else "Refreshed"
    click.echo(
        "\n  "
        + cli_render.style(
            "strong",
            f"{verb} `{'.'.join(deps.BLOCK_PATH)}` in {where}: {count} generated from the "
            "process definitions' `depends_on`.",
        )
    )
    for entry in result.entries:
        click.echo(f"    - {entry.text()}")


# --- New artifacts (decisions, agents, etc.) ------------------------------


@main.group()
def new() -> None:
    """Scaffold new methodology artifacts: decisions, adapters, migrations, areas, capabilities,
    schemas, scratchpads, agents, storyboards."""


@new.command("decision")
@click.argument("namespace")
@click.argument("slug")
@click.option(
    "--yes",
    is_flag=True,
    default=False,
    help="adr only: consent without a prompt to recording the derived adr-records location "
    "over a folder that already holds documents. Without it a terminal is asked once; a "
    "non-interactive run refuses.",
)
def new_decision(namespace: str, slug: str, yes: bool) -> None:
    """Stamp a new decision-record stub.

    Namespaces:
      core           → COR-NNN at .pkit/decisions/core/
      project        → PRJ-NNN at .pkit/decisions/project/
      adr            → ADR-NNN at the overlay's <adr-records> path (per COR-024/COR-025)
      <capability>   → DEC-NNN at .pkit/capabilities/<capability>/decisions/ (Feature #162)

    Any NAMESPACE that is not core/project/adr is interpreted as a
    capability name; the command refuses if no such capability exists.

    The number is one past the highest the namespace's folder holds in the
    working tree or on the default branch (COR-054 point 3), so a branch cut
    before another branch's record merged numbers past that record, once the
    default branch is fetched. $PKIT_CHECK_BASE never changes it. Where the
    default branch cannot be read, the command says so on standard error and
    numbers past the working tree alone (point 4).

    For adr with <adr-records> unset, the location is derived from the internal
    documentation root and recorded in the overlay before the record is stamped
    (COR-049 point 5); the command says what it recorded. Over a folder that
    already holds documents the recording takes consent: a terminal is asked
    once, `--yes` consents without a prompt, and a non-interactive run without
    `--yes` refuses, exit 1, recording and stamping nothing.
    """
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if not (target_root / ".pkit").is_dir():
        raise click.ClickException(
            f"{target_root}/.pkit/ does not exist. Run 'pkit init' from this project's root first."
        )
    target = stamp_decision(target_root, namespace=namespace, slug=slug, yes=yes)
    try:
        rel = target.relative_to(target_root)
    except ValueError:
        rel = target
    click.echo(f"Stamped: {rel}")


@new.command("area")
@click.argument("name")
@click.option(
    "--variant",
    type=click.Choice(["universal", "adapter-umbrella", "specialized"]),
    default="specialized",
    show_default=True,
    help="Variant determining the area's internal layout (per COR-011).",
)
def new_area(name: str, variant: str) -> None:
    """Scaffold a new area at .pkit/<name>/ (per COR-011)."""
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    result = stamp_area(target_root, name=name, variant=_cast_area_variant(variant))
    rel = result.area_dir.relative_to(target_root)
    click.echo(f"Stamped: {rel}/ (variant: {variant})")


@new.command("adapter")
@click.argument("name")
def new_adapter(name: str) -> None:
    """Scaffold a new adapter at .pkit/adapters/<name>/ (per COR-005)."""
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    result = stamp_adapter(target_root, name=name)
    rel = result.adapter_dir.relative_to(target_root)
    click.echo(f"Stamped: {rel}/")
    # Register in the backbone manifest so the adapter is immediately
    # discoverable (per COR-005's "Scaffold output is wired" implication).
    project_manifest_rel = f".pkit/adapters/{name}/project/manifest.yaml"
    register_kit_shipped_component(
        target_root, kind="adapter", name=name, manifest_path=project_manifest_rel
    )


@new.command("schema")
@click.argument("capability")
@click.argument("name")
@click.option(
    "--collection-form",
    type=click.Choice(["mapping", "list"]),
    default="mapping",
    show_default=True,
    help="Collection layout: `mapping` (keys are ids; the dominant form) or "
    "`list` (each item has `id:`; pick when entries need stable ordering or "
    "per-entry metadata that doesn't fit a mapping value). Ignored with "
    "`--no-namespace`.",
)
@click.option(
    "--collection-name",
    default="entries",
    show_default=True,
    help="Top-level YAML key holding the id collection (e.g., `types`, "
    "`states`, `severities`). Defaults to `entries`; pick a domain-specific "
    "name when one exists. Ignored with `--no-namespace`.",
)
@click.option(
    "--no-namespace",
    is_flag=True,
    default=False,
    help="Stamp a document-shaped schema (one resource per file) rather "
    "than a namespace owner. No top-level id collection, no "
    "`x-pkit-id-collection` annotation, flat `properties: {}` placeholder. "
    "Use for single-document specs (e.g., a `trip.yaml` describing one "
    "trip) where the file IS the resource, not a collection of entries.",
)
def new_schema(
    capability: str,
    name: str,
    collection_form: str,
    collection_name: str,
    no_namespace: bool,
) -> None:
    """Scaffold a new YAML + JSON Schema companion pair.

    CAPABILITY is the target: the reserved value `core` stamps into the
    core schemas area (`.pkit/schemas/`); any other value names a
    capability (`.pkit/capabilities/<capability>/schemas/`).

    Default: stamps a **namespace owner** — top-level id collection +
    `x-pkit-id-collection` annotation pointing at it. Pass
    `--no-namespace` to stamp a **document-shaped schema** instead: one
    resource per file, flat `properties: {}` placeholder, no collection
    annotation.

    Validates the stamp via `pkit schemas validate`; rolls back both
    files if anything fails. Refuses if the schema already exists, or if
    the capability doesn't exist (run `pkit new capability` first).
    """
    from project_kit import schemas_authoring as authoring

    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    try:
        result = authoring.stamp_new_schema(
            target_root,
            capability=capability,
            name=name,
            collection_form=collection_form,
            collection_name=collection_name,
            no_namespace=no_namespace,
        )
    except authoring.SchemaAuthoringError as exc:
        raise click.ClickException(str(exc)) from exc

    yaml_rel = result.yaml_path.relative_to(target_root)
    companion_rel = result.companion_path.relative_to(target_root)
    click.echo(f"Stamped: {yaml_rel}")
    click.echo(f"Stamped: {companion_rel}")
    if no_namespace:
        click.echo(
            "Next: declare the document's top-level fields in the "
            "companion's `properties`, then fill the YAML body accordingly."
        )
    else:
        click.echo(
            f"Next: fill the companion's $defs.entry.properties with per-entry "
            f"field declarations, then add entries via "
            f"`pkit schemas add {name} <id> --from <path>`."
        )


@new.command("capability")
@click.argument("name")
def new_capability(name: str) -> None:
    """Scaffold a new capability at .pkit/capabilities/<name>/ (per COR-017).

    Stamps `package.yaml`, an adopter-facing `README.md`, and six empty
    subdirectories (decisions, skills, agents, scripts, schemas,
    migrations) so the author has a complete skeleton to populate.

    Unlike `pkit new adapter`, it registers nothing. Once the capability is
    built, `pkit capabilities register <name>` records it in the backbone
    manifest with origin `incubated-in-repo` and deploys it (COR-031).
    """
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    result = stamp_capability(target_root, name=name)
    rel = result.capability_dir.relative_to(target_root)
    click.echo(f"Stamped: {rel}/")


@new.command("migration")
@click.option(
    "--tier",
    type=click.Choice(["backbone", "adapter", "capability"]),
    required=True,
    help="Which migration tree the script lands in (per COR-010 / COR-017).",
)
@click.option(
    "--component",
    type=str,
    default=None,
    help="Component name; required for --tier adapter / capability.",
)
@click.option(
    "--version",
    type=str,
    default=None,
    help="The version (X.Y.0) the migration carries a project to. Defaults to the next "
    "version past the one the default branch records for the tier; a version already "
    "released is refused.",
)
@click.option(
    "--name",
    type=str,
    default=None,
    help="Kebab-case slug for the migration file (e.g., 'add-status-labels').",
)
@click.option(
    "--scope",
    type=click.Choice(["manifest-schema", "structural", "resource"]),
    default="resource",
    show_default=True,
    help="Migration scope (per COR-010); affects the script's boilerplate header.",
)
def new_migration(
    tier: str,
    component: str | None,
    version: str | None,
    name: str | None,
    scope: str,
) -> None:
    """Scaffold a numbered migration script in the right <X.Y.0>/ directory.

    The version is the one the migration carries a project to, never one already
    released (COR-010): without --version, the next past the version the default
    branch records for the tier (COR-054 point 3), said with its reason.
    """
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    result = stamp_migration(
        target_root,
        tier=_cast_migration_tier(tier),
        component=component,
        version=version,
        slug=name,
        scope=_cast_migration_scope(scope),
    )
    rel = result.script.relative_to(target_root)
    if result.target is not None:
        click.echo(f"Version: {result.target.version}, {result.target.reason}.")
    click.echo(f"Stamped: {rel}")


@new.command("agent")
@click.argument("namespace")
@click.argument("name")
@click.option(
    "--with-storyboard",
    is_flag=True,
    default=False,
    help="Stamp folder-form per COR-015 with a sibling storyboard.md per COR-016. "
    "Pass this when the agent drives a scripted interaction scenario; the "
    "storyboard is the design source authored before the agent body.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would be stamped without writing the file (per COR-004).",
)
def new_agent(namespace: str, name: str, with_storyboard: bool, dry_run: bool) -> None:
    """Stamp a new agent stub (per COR-013 + COR-015).

    Namespaces:
      core           → .pkit/agents/core/<name>.md
      project        → .pkit/agents/project/<name>.md
      <capability>   → .pkit/capabilities/<capability>/agents/<name>.md (COR-017, COR-026)

    Any NAMESPACE that is not core/project is interpreted as a capability
    name; the command refuses if no such capability exists, and creates its
    agents/ folder on first use.

    With --with-storyboard, stamps folder layout with a sibling storyboard
    scaffold (per COR-016) — for agents driving scripted interaction scenarios.
    The agent declares the storyboard in its storyboards: front matter and
    cites it in its body; the storyboard names the agent in consumers:.
    """
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if not (target_root / ".pkit").is_dir():
        raise click.ClickException(
            f"{target_root}/.pkit/ does not exist. Run 'pkit init' from this project's root first."
        )
    target = stamp_new_agent(
        target_root,
        name=name,
        namespace=namespace,
        with_storyboard=with_storyboard,
        dry_run=dry_run,
    )
    rel = target.relative_to(target_root)
    verb = "Would stamp" if dry_run else "Stamped"
    if with_storyboard:
        from project_kit.agents import STORYBOARD_FILE

        sibling = target.parent / STORYBOARD_FILE
        rel_sb = sibling.relative_to(target_root)
        click.echo(f"{verb}: {rel}")
        click.echo(f"{verb}: {rel_sb}")
    else:
        click.echo(f"{verb}: {rel}")


@new.command("storyboard")
@click.argument("artifact_kind", type=click.Choice(["agent"]))
@click.argument("name")
@click.option(
    "--namespace",
    type=str,
    default=None,
    help="Where the agent lives: core, project or a capability name. "
    "Default: the definition the picker names as the agent, the one the deploy writes.",
)
@click.option(
    "--scenario",
    type=str,
    default=None,
    help="Slug for a per-scenario storyboard file (stamps `<scenario>.storyboard.md`). "
    "Default: one `storyboard.md` covering one or more scenarios.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would be stamped without writing the file (per COR-004).",
)
def new_storyboard(
    artifact_kind: str,
    name: str,
    namespace: str | None,
    scenario: str | None,
    dry_run: bool,
) -> None:
    """Stamp a storyboard sibling to an implementing artifact (per COR-016).

    Today's only supported artifact-kind is `agent`. The command resolves
    the named agent — in core, project or a capability's agents/ folder,
    flat or folder form; --namespace pins where to look. If the agent is
    currently flat, it migrates to folder form first per COR-015. Future
    application classes (cli, migration, tutorial) slot in as additional
    artifact-kind values without renaming this command.
    """
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if not (target_root / ".pkit").is_dir():
        raise click.ClickException(
            f"{target_root}/.pkit/ does not exist. Run 'pkit init' from this project's root first."
        )
    target = stamp_new_storyboard(
        target_root,
        kind=_cast_artifact_kind(artifact_kind),
        name=name,
        namespace=namespace,
        scenario=scenario,
        dry_run=dry_run,
    )
    rel = target.relative_to(target_root)
    verb = "Would stamp" if dry_run else "Stamped"
    click.echo(f"{verb}: {rel}")


def _cast_artifact_kind(value: str) -> ArtifactKind:
    if value == "agent":
        return "agent"
    raise click.ClickException(f"unsupported artifact-kind: {value!r}")


@new.command("scratchpad")
@click.argument("slug")
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would be stamped without writing the file (per COR-004).",
)
def new_scratchpad(slug: str, dry_run: bool) -> None:
    """Stamp a new active-state scratchpad note (per COR-012)."""
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    if not (target_root / ".pkit").is_dir():
        raise click.ClickException(
            f"{target_root}/.pkit/ does not exist. Run 'pkit init' from this project's root first."
        )
    target = stamp_new_scratchpad(target_root, slug=slug, dry_run=dry_run)
    rel = target.relative_to(target_root)
    verb = "Would stamp" if dry_run else "Stamped"
    click.echo(f"{verb}: {rel}")


@main.group()
def scratchpad() -> None:
    """Manage scratchpad notes (per COR-012 + COR-043): retire notes to done or
    dropped, stamp them reported, and list them with live upstream read-back."""


@scratchpad.command("done")
@click.argument("slug")
@click.option(
    "--produced",
    multiple=True,
    metavar="REF",
    help="Artifact reference the note produced (record ID, file path, or URL). Repeatable.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would change without moving the file or writing frontmatter.",
)
def scratchpad_done(slug: str, produced: tuple[str, ...], dry_run: bool) -> None:
    """Move an active scratchpad note to done/, appending retired/produced frontmatter."""
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    src, dst = transition_to_done(target_root, slug=slug, produced=produced, dry_run=dry_run)
    src_rel = src.relative_to(target_root)
    dst_rel = dst.relative_to(target_root)
    verb = "Would move" if dry_run else "Moved"
    click.echo(f"{verb}: {src_rel} -> {dst_rel}")


@scratchpad.command("drop")
@click.argument("slug")
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would change without moving the file or writing frontmatter.",
)
def scratchpad_drop(slug: str, dry_run: bool) -> None:
    """Move an active scratchpad note to dropped/, appending retired frontmatter."""
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    src, dst = transition_to_dropped(target_root, slug=slug, dry_run=dry_run)
    src_rel = src.relative_to(target_root)
    dst_rel = dst.relative_to(target_root)
    verb = "Would move" if dry_run else "Moved"
    click.echo(f"{verb}: {src_rel} -> {dst_rel}")


@scratchpad.command("reported")
@click.argument("slug")
@click.argument("refs", nargs=-1, required=True)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would change without moving the file or writing frontmatter.",
)
def scratchpad_reported(slug: str, refs: tuple[str, ...], dry_run: bool) -> None:
    """Manually stamp a note as sent through the report channel (per COR-043).

    Moves an active note to the lazily-created reported/ and records the issue
    REFS (owner/repo#N, or a GitHub issue URL — normalised), the date, and a
    content hash of the file as sent. On an already-reported note, appends the
    refs not yet recorded (idempotent for duplicates) and re-anchors the hash.
    Covers URL-path posts (the compose flow ends by naming this exact
    command as the required follow-up, #664) and retroactive marking — the
    automatic stamp happens on a successful `pkit report` API post (direct
    or via `report submit`).
    """
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    stamp = stamp_reported(target_root, slug, refs, dry_run=dry_run)
    if not stamp.added:
        click.echo(
            f"Already recorded: {', '.join(stamp.duplicate)} on "
            f"{stamp.dst.relative_to(target_root)} — nothing to do."
        )
        return
    if stamp.src != stamp.dst:
        verb = "Would move" if dry_run else "Moved"
        click.echo(
            f"{verb}: {stamp.src.relative_to(target_root)} -> {stamp.dst.relative_to(target_root)}"
        )
    verb = "Would record" if dry_run else "Recorded"
    click.echo(f"{verb}: {', '.join(stamp.added)}")
    if stamp.duplicate:
        click.echo(f"Already recorded: {', '.join(stamp.duplicate)}")


@scratchpad.command("list")
def scratchpad_list() -> None:
    """List scratchpad notes by state (per COR-012 + COR-043).

    Reported notes resolve their upstream refs live via gh — pull-only,
    nothing stored; offline degrades to "state unknown" — flag divergence
    from the stamped hash, and prompt retirement when every ref is closed
    (never auto-retired: retirement stays a human gesture).
    """
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    entries = scratchpads.list_notes(target_root)
    if not entries:
        click.echo("No scratchpad notes.")
        return
    for folder in ("active", "reported", "done", "dropped"):
        group = [e for e in entries if e.folder == folder]
        if not group:
            continue
        click.echo(f"{folder}/")
        for entry in group:
            if folder != "reported":
                click.echo(f"  {entry.name}")
                continue
            refs_text = ", ".join(_reported_ref_text(r) for r in entry.refs) or "(no refs recorded)"
            drift = "  [modified since reported]" if entry.drifted else ""
            click.echo(f"  {entry.name}  -> {refs_text}{drift}")
            if entry.refs and all(r.state == "closed" for r in entry.refs):
                produced = " ".join(f"--produced {r.ref}" for r in entry.refs)
                click.echo(
                    "      all refs closed — retire with: pkit scratchpad done "
                    f"{scratchpads.note_slug(entry.name)} {produced}"
                )


def _reported_ref_text(r: scratchpads.ReportedRefState) -> str:
    """One resolved ref in a `scratchpad list` row (#678): ref + state, plus
    the issue's title and URL when the live read resolved them — so the
    listing says WHAT was reported, matching the report side's rollup rows.
    Offline/unresolved degrades to ref + state exactly as before."""
    state = "state unknown" if r.state == "unknown" else r.state
    if r.title or r.url:
        return f"{r.ref} ({state}) {r.title}  ({r.url})"
    return f"{r.ref} ({state})"


def _cast_area_variant(value: str) -> AreaVariant:
    """Click's `Choice` already validates; this widens str → AreaVariant for pyright."""
    if value == "universal":
        return "universal"
    if value == "adapter-umbrella":
        return "adapter-umbrella"
    return "specialized"


def _cast_migration_tier(value: str) -> MigrationTier:
    """Click's `Choice` already validates; this widens str → MigrationTier for pyright."""
    if value == "backbone":
        return "backbone"
    if value == "capability":
        return "capability"
    return "adapter"


def _cast_migration_scope(value: str) -> MigrationScope:
    """Click's `Choice` already validates; this widens str → MigrationScope for pyright."""
    if value == "manifest-schema":
        return "manifest-schema"
    if value == "structural":
        return "structural"
    return "resource"


# --- process substrate (per COR-033 / ADR-020) ------------------------


@main.group()
def process() -> None:
    """Process-substrate engine (per COR-033): resolve position, validate +
    execute guarded moves, render the self-explaining status view.

    Content-free — addresses a capability's process definition as
    `<capability>:<process-id>` and reads the subject's reality live, by the
    definition's one detection mode: `inferred` asks each state's predicate
    "is the subject here?", `classified` asks a predicate "which state is it
    in?" (ADR-062). Homed in the binary (ADR-020); capability wrappers call it
    by subprocess.
    """


def _load_engine(address: str, subject: str | None) -> ProcessEngine:
    """Resolve the repo root + definition + engine for a process address."""
    from project_kit import process as process_mod

    try:
        repo_root = process_mod.resolve_repo_root()
        definition = process_mod.load_definition(repo_root, address)
        # COR-032: resolve the subject per cardinality — keyed requires --subject,
        # singleton ignores it and uses the fixed key.
        return process_mod.ProcessEngine.for_subject(definition, repo_root, subject)
    except process_mod.ProcessError as exc:
        raise click.ClickException(str(exc)) from exc


@process.command("status")
@click.argument("address")
@click.option(
    "--subject",
    default=None,
    help="Subject key. Required for a keyed process (COR-032); ignored for a singleton (the fixed "
    "key is used).",
)
@click.option(
    "--actor",
    default=None,
    help="Evaluate gate prechecks as this actor (cross-authority), in its binding's terms. "
    "None is taken by default: without it, a cross-authority gate whose authorisation names "
    "its producer is shown `?`, not judged (ADR-098).",
)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    default=False,
    help="Emit structured JSON instead of the narrative view.",
)
def process_status(address: str, subject: str | None, actor: str | None, as_json: bool) -> None:
    """Where the subject is · why · how it got here · legal moves · next hint."""
    from project_kit import process as process_mod

    engine = _load_engine(address, subject)
    try:
        if as_json:
            click.echo(process_mod.render_status_json(engine, actor), nl=False)
        else:
            click.echo(process_mod.render_status_narrative(engine, actor), nl=False)
    except process_mod.ProcessError as exc:
        raise click.ClickException(str(exc)) from exc


@process.command("can-move")
@click.argument("address")
@click.option("--to", "to_state", required=True, help="Target state id.")
@click.option(
    "--subject",
    default=None,
    help="Subject key. Required for a keyed process (COR-032); ignored for a singleton (the fixed "
    "key is used).",
)
@click.option(
    "--actor",
    default=None,
    help="The actor being gated, in its binding's terms (cross-authority is computed against "
    "this). None is taken by default: without it, a cross-authority gate whose authorisation "
    "names its producer refuses, not judged (ADR-098).",
)
def process_can_move(address: str, to_state: str, subject: str | None, actor: str | None) -> None:
    """Validate a candidate move; refuse (fail-closed) with a self-explaining reason."""
    from project_kit import process as process_mod

    engine = _load_engine(address, subject)
    try:
        allowed, reason, _position = engine.can_move(to_state, actor)
    except process_mod.ProcessError as exc:
        raise click.ClickException(str(exc)) from exc
    marker = "✓" if allowed else "✗"
    click.echo(f"  {marker} {reason}")
    if not allowed:
        raise SystemExit(1)


@process.command("move")
@click.argument("address")
@click.option("--to", "to_state", required=True, help="Target state id.")
@click.option(
    "--from",
    "from_state",
    default=None,
    help="The state the subject held before you applied this move's domain side-effect "
    "(the seam-ordering contract). The move is validated and journaled from there, and "
    "refused when live detection places the subject at neither this state nor the target. "
    "Omit it to move from the live position.",
)
@click.option(
    "--subject",
    default=None,
    help="Subject key. Required for a keyed process (COR-032); ignored for a singleton (the fixed "
    "key is used).",
)
@click.option(
    "--actor",
    default=None,
    help="The actor performing the move, in its binding's terms (recorded in the journal; "
    "gated cross-authority). None is taken by default: without it, a cross-authority gate "
    "whose authorisation names its producer refuses the move, and a move through no such "
    "gate is journaled with no actor (ADR-098).",
)
@click.option(
    "--reason",
    default=None,
    metavar="TEXT",
    help="Why the move was taken, recorded on its journal entry as given. The engine does not "
    "read it, so it never changes whether the move is allowed.",
)
def process_move(
    address: str,
    to_state: str,
    from_state: str | None,
    subject: str | None,
    actor: str | None,
    reason: str | None,
) -> None:
    """Execute a legal move; append the journal entry. Refuses an illegal move."""
    from project_kit import process as process_mod

    engine = _load_engine(address, subject)
    try:
        result = engine.move(to_state, actor, from_state=from_state, reason=reason)
    except process_mod.ProcessError as exc:
        raise click.ClickException(str(exc)) from exc
    if not result.ok:
        click.echo("  " + cli_render.style("strong", f"refused: {result.reason}"))
        raise SystemExit(1)
    click.echo("  " + cli_render.style("strong", f"moved to {to_state!r}: {result.reason}"))


@process.command("cascade")
@click.argument("address")
@click.option(
    "--subject",
    default=None,
    help="Subject key. Required for a keyed process (COR-032); ignored for a singleton (the fixed "
    "key is used).",
)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    default=False,
    help="Emit structured JSON instead of the narrative view.",
)
def process_cascade(address: str, subject: str | None, as_json: bool) -> None:
    """Resolve the subject's declared cascade fold (COR-037) and report it.

    Reads the parent's `process.cascade` declaration, folds the named child
    process's member outcomes, and reports the single yes/no (`opened`) the
    fold resolves to — plus its determinacy and audit colour (reached/total).

    This exposes the engine's fold INDEPENDENTLY of a cascade-gated transition
    (which `status`/`can-move` require), so a wrapper can read the children-half
    of a composite eligibility decision and combine it with other gates itself
    (DEC-034: pm's close-eligibility is the conjunction of the checkbox gate AND
    this fold). Read-only; exits non-zero when the fold is NOT open (unresolved/
    fail-closed or a determinate "not yet").
    """
    import json

    from project_kit import process as process_mod

    engine = _load_engine(address, subject)
    try:
        resolution = engine.resolve_cascade_outcome()
    except process_mod.ProcessError as exc:
        raise click.ClickException(str(exc)) from exc
    if resolution is None:
        if as_json:
            click.echo(json.dumps({"cascade": None}, indent=2, sort_keys=True))
        else:
            click.echo("  (process declares no cascade)")
        raise SystemExit(1)
    if as_json:
        click.echo(
            json.dumps(
                {
                    "cascade": {
                        "runs": resolution.address,
                        "op": resolution.op,
                        "outcome": resolution.outcome,
                        "threshold": resolution.threshold,
                        "reached": resolution.reached,
                        "total": resolution.total,
                        "opened": resolution.opened,
                        "indeterminate": resolution.indeterminate,
                        "reason": resolution.reason,
                        # What a predicate the fold could not evaluate said
                        # (null when none failed, or it said nothing).
                        "stderr_tail": process_mod.json_tail(resolution.stderr_tail),
                    }
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        click.echo(process_mod.render_cascade_narrative(resolution))
    if not resolution.opened:
        raise SystemExit(1)


@process.command("validate")
@click.argument("address")
@click.option(
    "--subject",
    default=None,
    help="Subject key. Required for a keyed process (COR-032); ignored for a singleton (the fixed "
    "key is used).",
)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    default=False,
    help="Emit structured JSON instead of the narrative view.",
)
def process_validate(address: str, subject: str | None, as_json: bool) -> None:
    """Run the subject's invariants (COR-035); report which hold and which are
    violated. Read-only; exits non-zero if any invariant is violated."""
    from project_kit import process as process_mod

    engine = _load_engine(address, subject)
    try:
        if as_json:
            click.echo(process_mod.render_validate_json(engine), nl=False)
        else:
            click.echo(process_mod.render_validate_narrative(engine), nl=False)
        # The renderer already evaluated the invariants; this second call is a
        # no-op subprocess-wise (the PredicateRunner per-invocation cache returns
        # the same verdicts) so the exit code cannot disagree with the printed
        # report. If predicate caching is ever removed/per-call, evaluate once
        # here and pass the outcomes into the renderer instead.
        ok = all(inv.holds for inv in engine.evaluate_invariants())
    except process_mod.ProcessError as exc:
        raise click.ClickException(str(exc)) from exc
    if not ok:
        raise SystemExit(1)


@process.command("health")
@click.option(
    "--process",
    "focus_process",
    default=None,
    help="Only contracts touching this <capability>:<process-id> (as upstream or downstream).",
)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    default=False,
    help="Emit the byte-stable machine form (per-contract objects + totals; no styling).",
)
@click.option(
    "--interpretation-only",
    "interpretation_only",
    is_flag=True,
    default=False,
    help="Report INDETERMINATES only (the authoring completion signal, COR-044): "
    "does every contract resolve and its seams execute? Misses are not "
    "counted and do not affect the exit code.",
)
def process_health(focus_process: str | None, as_json: bool, interpretation_only: bool) -> None:
    """Walk every declared hand-off contract (COR-042) and report missed
    hand-offs — upstream subjects at their trigger state with no downstream
    counterpart.

    \b
    Takes NO subject: it walks the opt-in `handoff` contracts on `depends_on`
    entries across the configured wiring. Out-of-runtime and REPORT-ONLY — it
    reads live upstream positions through the engine's per-subject resolution
    plus the binding's candidates/resolve seam predicates (ADR-048), but blocks
    no move, writes no journal entry, remediates nothing. Entries without a
    contract are never evaluated.

    \b
    Fail-closed (COR-042): an uninterpretable contract (unresolvable upstream
    address, phantom trigger), a broken candidate source, an unreadable upstream
    position, or an erroring `resolve` is INDETERMINATE — reported distinctly,
    never counted as "nothing missed". A determinate-empty candidate set is
    clean. Deterministic: contracts order topologically over the wiring
    (upstream-most first, name tie-breaks), subjects name-sorted; no time/age
    ordering.

    Exits non-zero on any miss OR any indeterminate; 0 only when both are zero.

    \b
    --interpretation-only is the AUTHORING variant (COR-044): it consumes the
    SAME walk (never a parallel contract-walker, COR-042 point 5) but reports
    only the interpretability half — indeterminates — and counts NO misses (a
    fresh, correct contract routinely reports real misses; miss-count is never
    the authoring done-signal). It also checks BOTH seams statically — declared
    command registered, script present, no longer the scaffolded stub — so the
    answer does not depend on which subjects happen to sit at the trigger. With
    the flag, the exit code is non-zero on any indeterminate only. The default
    run's exit contract is unchanged.

    \b
    Scope it with --process <addr> when the question is "is MY contract done?":
    the bare form walks every contract in the project, so someone else's
    unimplemented seam would hold your done-signal red.
    """
    from project_kit import process as process_mod
    from project_kit import process_health as ph

    try:
        repo_root = process_mod.resolve_repo_root()
        report = ph.build_report(repo_root, focus=focus_process)
    except process_mod.ProcessError as exc:
        raise click.ClickException(str(exc)) from exc

    if interpretation_only:
        interpretation = ph.build_interpretation(report)
        if as_json:
            click.echo(ph.render_interpretation_json(interpretation), nl=False)
        else:
            click.echo(ph.render_interpretation_narrative(interpretation), nl=False)
        if not interpretation.ok:
            raise SystemExit(1)
        return

    if as_json:
        click.echo(ph.render_json(report), nl=False)
    else:
        click.echo(ph.render_narrative(report), nl=False)
    if not report.ok:
        raise SystemExit(1)


# --- process authoring stamps (per COR-044) ---------------------------


def _authoring_repo_root():
    from project_kit import process as process_mod

    try:
        return process_mod.resolve_repo_root()
    except process_mod.ProcessError as exc:
        raise click.ClickException(str(exc)) from exc


def _echo_authoring_warnings(warnings: tuple[str, ...]) -> None:
    for warning in warnings:
        click.echo("  " + cli_render.style("warn", f"⚠ {warning}"))


def _split_pair(raw: str, sep: str, flag: str, shape: str) -> tuple[str, str]:
    head, _, tail = raw.partition(sep)
    if not head.strip() or not tail.strip():
        raise click.ClickException(f"{flag} {raw!r} is malformed; expected {shape}.")
    return head.strip(), tail.strip()


@process.command("new")
@click.argument("address")
@click.option(
    "--cardinality",
    default="singleton",
    show_default=True,
    help="Subject cardinality (validated against the shape contract's set).",
)
@click.option(
    "--key",
    "subject_key",
    default=None,
    help="Descriptive name of what identifies a KEYED unit (COR-032); keyed only.",
)
@click.option(
    "--domain-ref",
    "domain_ref",
    default=None,
    metavar="<pointer>",
    help="Pointer to where the subject's DOMAIN data lives — distinct from its "
    "process position (optional, either cardinality). Free-form: the "
    "engine never interprets it.",
)
@click.option(
    "--state",
    "state_flags",
    multiple=True,
    required=True,
    metavar="<id>=<meaning>",
    help="Declare a state (repeatable; declaration order is kept — the first state "
    "whose detection is true is the position, so order can be load-bearing). Every "
    "state gets an `inferred` detection predicate stub; a definition has one "
    "detection mode, so adopting `classified` is a hand edit to every state.",
)
@click.option(
    "--entry",
    "entry_flags",
    multiple=True,
    metavar="<state-id>",
    help="Mark a state as an unconditional entry (repeatable).",
)
@click.option(
    "--guarded-entry",
    "guarded_entry_flags",
    multiple=True,
    metavar="<state-id>",
    help="Mark a state as a GUARDED entry (repeatable); scaffolds an entry-guard predicate stub.",
)
@click.option(
    "--terminal",
    "terminal_flags",
    multiple=True,
    metavar="<state-id>",
    help="Mark a state terminal — an outcome a parent may wire (repeatable).",
)
@click.option(
    "--transition",
    "transition_flags",
    multiple=True,
    metavar="<from>:<to>:<trigger>[:<authorisation>]",
    help="Declare a transition (repeatable). `from` may be `*` (any source). "
    "Authorisation defaults to `user` (the safe floor: nothing moves "
    "autonomously until the author decides otherwise).",
)
@click.option(
    "--gate",
    "gate_flags",
    multiple=True,
    metavar="<from>:<to>:<trigger>[:<kind>]",
    help="Gate a declared transition (repeatable); scaffolds a gate predicate "
    "stub. Addresses the transition by its FULL key including the trigger "
    "— two edges between the same state pair are legal when their triggers "
    "differ, and each is gated separately. Kind defaults to "
    "`deterministic`; `authorisation-artifact` is the other stubbed kind "
    "(engine-computed kinds ride the deferred subprocess/cascade block "
    "surface).",
)
@click.option(
    "--invariant",
    "invariant_flags",
    multiple=True,
    metavar="<id>=<why>",
    help="Declare a position-independent always-check (COR-035, repeatable); "
    "scaffolds a check predicate stub.",
)
@click.option(
    "--blocked",
    "blocked_on",
    default=None,
    help="Declare the subject's wait reason (COR-034; validated against the "
    "shape contract's set). `awaiting-condition` scaffolds a resume_when "
    "predicate stub.",
)
@click.option(
    "--dry-run",
    "dry_run",
    is_flag=True,
    default=False,
    help="Report what would be stamped without writing anything.",
)
def process_new(
    address: str,
    cardinality: str,
    subject_key: str | None,
    domain_ref: str | None,
    state_flags: tuple[str, ...],
    entry_flags: tuple[str, ...],
    guarded_entry_flags: tuple[str, ...],
    terminal_flags: tuple[str, ...],
    transition_flags: tuple[str, ...],
    gate_flags: tuple[str, ...],
    invariant_flags: tuple[str, ...],
    blocked_on: str | None,
    dry_run: bool,
) -> None:
    """Scaffold a lint-clean process definition into its owning capability.

    ADDRESS is `<capability>:<process-id>` — the owning capability is REQUIRED
    (COR-044: a definition is a capability-instance artifact; the command
    errors cleanly without one and never routes through capability authoring —
    that walkthrough is the process-authoring skill's judgment).

    \b
    Stamps `.pkit/capabilities/<capability>/schemas/<process-id>.yaml` (subject
    incl. cardinality and an optional domain-data pointer, states with
    meanings, transitions, entry/terminal marks), validated against the shape
    contract BEFORE writing, plus a predicate STUB for every evaluable the
    declared shape demands — detection always; gates / entry guards /
    resume_when / invariant checks when declared. Stubs follow the
    predicate-runner contract (read-only, subject argv + `--json`) and FAIL
    CLOSED (exit non-zero) until implemented, so an unwritten predicate can
    never read as green; each registers in the owning capability's
    package.yaml. Implementing them is the process-author agent's territory.
    One-shot: refuses when the process id already resolves.
    """
    from project_kit import process_authoring as authoring

    repo_root = _authoring_repo_root()

    pairs = [_split_pair(raw, "=", "--state", "<id>=<meaning>") for raw in state_flags]
    declared_ids = {state_id for state_id, _ in pairs}
    for flag_name, mark in (
        ("--entry", entry_flags),
        ("--guarded-entry", guarded_entry_flags),
        ("--terminal", terminal_flags),
    ):
        for state_id in mark:
            if state_id not in declared_ids:
                raise click.ClickException(
                    f"{flag_name} {state_id!r} does not match a --state declaration."
                )
    states = [
        authoring.StateSpec(
            state_id=state_id,
            meaning=meaning,
            entry=state_id in entry_flags,
            guarded_entry=state_id in guarded_entry_flags,
            terminal=state_id in terminal_flags,
        )
        for state_id, meaning in pairs
    ]

    transitions: list[authoring.TransitionSpec] = []
    for raw in transition_flags:
        parts = [p.strip() for p in raw.split(":")]
        if len(parts) not in (3, 4) or not all(parts):
            raise click.ClickException(
                f"--transition {raw!r} is malformed; expected "
                "<from>:<to>:<trigger>[:<authorisation>]."
            )
        transitions.append(
            authoring.TransitionSpec(
                from_state=parts[0],
                to_state=parts[1],
                trigger=parts[2],
                authorisation=parts[3] if len(parts) == 4 else "user",
            )
        )
    for raw in gate_flags:
        parts = [p.strip() for p in raw.split(":")]
        if len(parts) not in (3, 4) or not all(parts):
            raise click.ClickException(
                f"--gate {raw!r} is malformed; expected <from>:<to>:<trigger>[:<kind>]."
            )
        kind = parts[3] if len(parts) == 4 else "deterministic"
        # A transition is keyed by (from, to, trigger): addressing a gate by the
        # state pair alone would leave a second edge between the same pair (an
        # `approve` beside a `force-approve`) permanently ungateable, and two
        # --gate flags on that pair silently last-wins.
        key = (parts[0], parts[1], parts[2])
        for index, t in enumerate(transitions):
            if (t.from_state, t.to_state, t.trigger) != key:
                continue
            if t.gate_kind is not None:
                raise click.ClickException(
                    f"--gate {raw!r} addresses a transition that is already "
                    "gated; declare one gate per transition."
                )
            transitions[index] = authoring.TransitionSpec(
                from_state=t.from_state,
                to_state=t.to_state,
                trigger=t.trigger,
                authorisation=t.authorisation,
                gate_kind=kind,
            )
            break
        else:
            raise click.ClickException(
                f"--gate {raw!r} does not match a --transition declaration "
                "(the address is <from>:<to>:<trigger>, the transition's full key)."
            )

    invariants = [
        authoring.InvariantSpec(*_split_pair(raw, "=", "--invariant", "<id>=<why>"))
        for raw in invariant_flags
    ]

    try:
        result = authoring.stamp_new_process(
            repo_root,
            address,
            cardinality=cardinality,
            subject_key=subject_key,
            domain_ref=domain_ref,
            states=states,
            transitions=transitions,
            invariants=invariants,
            blocked_on=blocked_on,
            dry_run=dry_run,
        )
    except authoring.ProcessAuthoringError as exc:
        raise click.ClickException(str(exc)) from exc

    verb = "Would stamp" if dry_run else "Stamped"
    click.echo(f"{verb}: {result.definition_path.relative_to(repo_root)}")
    for stub in result.stubs:
        click.echo(f"  stub: {stub.command} -> {stub.script_relpath}  ({stub.purpose})")
    _echo_authoring_warnings(result.warnings)
    if dry_run:
        click.echo("Dry run — nothing was written.")
        return
    click.echo(
        "Next: implement each predicate stub (the process-author agent's "
        "territory), then `pkit process status " + address + "`."
    )


@process.command("couple")
@click.argument("address")
@click.option(
    "--state",
    "state_id",
    required=True,
    help="The hosting state of the coupling (a state of ADDRESS; the hosting "
    "state has no semantic effect on any check — audit colour, COR-042).",
)
@click.option(
    "--upstream",
    required=True,
    metavar="<capability>:<process-id>|<publisher>::<role>:<point>",
    help="The upstream process this definition depends on: by implementation, "
    "or by role — the process offered at that address by whichever "
    "capability is the role's active provider (COR-053 point 2).",
)
@click.option(
    "--relation",
    required=True,
    help="The connection kind, from COR-038's closed set as the shape contract "
    "declares it (read as data — a new relation kind is an enum value, "
    "never a code change).",
)
@click.option(
    "--mode",
    required=True,
    help="pull (read on the reader's turn) | push (mediated OUTSIDE the "
    "engine — no eventing); from the shape contract's set.",
)
@click.option(
    "--why",
    required=True,
    help="The human-readable reason the render surfaces (required, COR-038).",
)
@click.option(
    "--version",
    "interface_version",
    type=click.IntRange(min=1),
    default=None,
    metavar="<n>",
    help="The upstream interface version this connection targets: it connects "
    "only to an offered process at an equal version (COR-053 point 5).",
)
@click.option(
    "--mandatory",
    "mandatory",
    default=None,
    metavar="<reason>",
    help="Mark the connection mandatory, with the reason every refusal and "
    "warning it causes quotes: the capability lifecycle then refuses to "
    "install or upgrade this capability while the upstream is missing "
    "(COR-053 point 6).",
)
@click.option(
    "--dry-run",
    "dry_run",
    is_flag=True,
    default=False,
    help="Report what would change without writing anything.",
)
def process_couple(
    address: str,
    state_id: str,
    upstream: str,
    relation: str,
    mode: str,
    why: str,
    interface_version: int | None,
    mandatory: str | None,
    dry_run: bool,
) -> None:
    """Author a `depends_on` coupling into the invoker-named definition.

    Appends the entry to ADDRESS's hosting state (COR-038: coupling lives in
    the SUBSCRIBER's definition — the upstream is never touched), with
    `version` and the `mandatory` mark when given. The entry is inert metadata
    the runtime engine never evaluates; the definition `version` is NOT bumped
    (additive inert edit, COR-044). An upstream that does not resolve here — a
    role address through the wiring — is declarable (warned, not refused).

    An entry is identified by (upstream, relation, mode) — one state may
    legally depend on the same upstream in two different ways. Idempotent on
    the identical entry; refuses when that key is already declared with a
    DIFFERENT why, version or mark.

    The stamp writes the definition only. When the capability's generated
    `depends-on` list in package.yaml is left stale, it ends by naming
    `pkit capabilities refresh <capability>` — run it; `pkit validate` fails
    until the list follows the definitions (COR-053 point 4).
    """
    from project_kit import process_authoring as authoring

    repo_root = _authoring_repo_root()
    try:
        result = authoring.couple_process(
            repo_root,
            address,
            state_id=state_id,
            upstream=upstream,
            relation=relation,
            mode=mode,
            why=why,
            version=interface_version,
            mandatory=mandatory,
            dry_run=dry_run,
        )
    except authoring.ProcessAuthoringError as exc:
        raise click.ClickException(str(exc)) from exc

    rel = result.definition_path.relative_to(repo_root)
    edge = ", ".join(
        [relation, mode]
        + ([f"v{interface_version}"] if interface_version is not None else [])
        + (["mandatory"] if mandatory is not None else [])
    )
    if not result.changed:
        click.echo(
            f"Already declared: {address} state {result.state_id!r} -> "
            f"{upstream} ({edge}); nothing to do."
        )
    else:
        click.echo(
            f"{'Would couple' if dry_run else 'Coupled'}: {address} state "
            f"{result.state_id!r} -> {upstream} ({edge}) in {rel} "
            "(definition version unchanged)."
        )
    _echo_authoring_warnings(result.warnings)
    if dry_run:
        click.echo("Dry run — nothing was written.")
    if result.refresh_command is not None:
        state = "after a real run would be" if dry_run else "is"
        click.echo(
            f"Next: `{result.refresh_command}` — the generated `depends-on` list in the "
            f"capability's package.yaml {state} stale against its process definitions, "
            "and `pkit validate` fails until it is regenerated (COR-053 point 4)."
        )


@process.command("hand-off")
@click.argument("address")
@click.option(
    "--upstream",
    required=True,
    metavar="<capability>:<process-id>",
    help="The coupled upstream process the contract checks against.",
)
@click.option(
    "--state",
    "state_id",
    default=None,
    help="Hosting state of the coupling; needed only when ADDRESS couples to "
    "the same upstream on several states. It names a state, so it cannot "
    "tell apart two entries on one state — the refusal names the hand edit.",
)
@click.option(
    "--trigger",
    required=True,
    help="The upstream state meaning 'ready to hand off'. Declare a STABLE "
    "state — a subject that transits an ephemeral trigger leaves the "
    "report, picked up or not (COR-042 authoring smell).",
)
@click.option(
    "--candidates",
    required=True,
    metavar="<command>",
    help="The candidate-source command of THIS capability (registered name; "
    "scaffolded as a fail-closed stub + registered when new). Subject "
    "slot = the upstream process address; payload {candidates: [...]}. "
    "A source that can silently return nothing against a wrong root is "
    "the sibling authoring smell — error instead (COR-042).",
)
@click.option(
    "--resolve",
    required=True,
    metavar="<command>",
    help="The resolve-seam command of THIS capability (registered name; "
    "scaffolded as a fail-closed stub + registered when new). Subject "
    "slot = one upstream subject id; payload {downstream: [...]} — "
    "empty = determinate absence (a miss), error = indeterminate.",
)
@click.option(
    "--dry-run",
    "dry_run",
    is_flag=True,
    default=False,
    help="Report what would change without writing anything.",
)
def process_handoff(
    address: str,
    upstream: str,
    state_id: str | None,
    trigger: str,
    candidates: str,
    resolve: str,
    dry_run: bool,
) -> None:
    """Add a COR-042 hand-off contract to an existing coupling.

    Mutates ONLY the invoker-named (downstream) definition: the opt-in
    `handoff` sub-block — trigger + the two seam predicate refs — on the
    `depends_on` entry for --upstream. Refuses when no such coupling exists
    (`pkit process couple` first). Validates the trigger is a state of the
    upstream definition where it resolves at authoring time; an unresolvable
    upstream warns (health reports the contract indeterminate until it
    resolves — never silently green). The definition `version` is NOT bumped
    (additive report-only edit, COR-044).

    Finish by running `pkit process health --interpretation-only --process
    <addr>` — the authoring done-signal is NO indeterminates, never a zero
    miss-count. Scope it to your own address: the bare form walks every
    contract in the project.
    """
    from project_kit import process_authoring as authoring

    repo_root = _authoring_repo_root()
    try:
        result = authoring.handoff_process(
            repo_root,
            address,
            upstream=upstream,
            state_id=state_id,
            trigger=trigger,
            candidates=candidates,
            resolve=resolve,
            dry_run=dry_run,
        )
    except authoring.ProcessAuthoringError as exc:
        raise click.ClickException(str(exc)) from exc

    rel = result.definition_path.relative_to(repo_root)
    if not result.changed:
        click.echo(
            f"Already declared: the coupling {upstream} -> {address} carries "
            f"this exact contract (@{trigger}); nothing to do."
        )
    else:
        verb = "Would declare contract" if dry_run else "Contract declared"
        click.echo(f"{verb}: {upstream} -> {address} @{trigger} in {rel} (version unchanged).")
        for stub in result.stubs:
            click.echo(
                f"  stub: {stub.command} -> {stub.script_relpath}  (implement "
                "before relying on the check — it fails closed until then)"
            )
    _echo_authoring_warnings(result.warnings)
    if dry_run:
        click.echo("Dry run — nothing was written.")
    elif result.changed:
        click.echo("Next: pkit process health --interpretation-only --process " + address)


@process.command("graph")
@_graph_format_options
@click.option(
    "--capability", default=None, help="Atomic filter: keep edges touching this capability."
)
@click.option(
    "--process",
    "focus_process",
    default=None,
    help="Atomic filter: focus on this <capability>:<process-id> (hops counted from it).",
)
@click.option(
    "--relation",
    "relations_csv",
    default=None,
    help="Atomic filter: keep only these relation kinds (csv).",
)
@click.option(
    "--mode",
    "mode",
    type=click.Choice(["pull", "push"]),
    default=None,
    help="Atomic filter: keep only edges of this mode.",
)
@click.option(
    "--source",
    "source",
    type=click.Choice(["derived", "annotated", "resolved"]),
    default=None,
    help="Atomic filter: keep only edges of this source (`resolved`: the offered-process edges the "
    "wiring resolver adds).",
)
@click.option(
    "--depth",
    type=int,
    default=None,
    help="Atomic filter: hops from the focused --process (requires --process). Without --direction "
    "it is UNDIRECTED (the depth-bounded neighbourhood), distinct from the directed "
    "--upstream-of/--downstream-of closures.",
)
@click.option(
    "--direction",
    type=click.Choice(["in", "out"]),
    default=None,
    help="Atomic filter: with --process, keep only its out- or in-edges (requires --process).",
)
@click.option(
    "--enforced",
    is_flag=True,
    default=False,
    help="Preset = source:derived ∪ relation:gates-on-readiness (the edges that actually block).",
)
@click.option(
    "--advisory",
    is_flag=True,
    default=False,
    help="Preset = relation:informational,triggered-by (no runtime block), added to any "
    "--relation.",
)
@click.option("--seams", is_flag=True, default=False, help="Preset = cross-capability edges only.")
@click.option(
    "--connectors", is_flag=True, default=False, help="Preset = mode:push, added to any --mode."
)
@click.option(
    "--declared",
    is_flag=True,
    default=False,
    help="Preset = source:annotated (the inert depends_on layer), added to any --source.",
)
@click.option(
    "--derived",
    is_flag=True,
    default=False,
    help="Preset = source:derived (the composition/aggregation layer), added to any --source.",
)
@click.option(
    "--cycles", is_flag=True, default=False, help="Preset = edges lying on a dependency cycle."
)
@click.option(
    "--upstream-of",
    "upstream_of",
    default=None,
    help="Preset = transitive closure of what this <addr> depends on.",
)
@click.option(
    "--downstream-of",
    "downstream_of",
    default=None,
    help="Preset = transitive closure of what depends on this <addr>.",
)
def process_graph(
    fmt_flow: bool,
    fmt_mermaid: bool,
    fmt_json: bool,
    capability: str | None,
    focus_process: str | None,
    relations_csv: str | None,
    mode: str | None,
    source: str | None,
    depth: int | None,
    direction: str | None,
    enforced: bool,
    advisory: bool,
    seams: bool,
    connectors: bool,
    declared: bool,
    derived: bool,
    cycles: bool,
    upstream_of: str | None,
    downstream_of: str | None,
    verbose: bool,
) -> None:
    """Render the configured cross-process topology (COR-038): a READ-ONLY view
    of process DEFINITIONS.

    \b
    The render is DERIVED edges (from each definition's subprocess/cascade
    blocks) ∪ ANNOTATED edges (from each state's depends_on list) — no edge
    expressible both ways (COR-038's derive-don't-annotate) — plus the
    RESOLVED `offers` edges by which a role-addressed depends_on reaches the
    process offering it. It is the one wiring graph (`pkit connections graph`,
    COR-053 point 7) filtered to its process edges, so the two never disagree.
    It reads DECLARATIONS only: it never resolves a live subject position, never
    runs a predicate, never moves anything (that is the safety point).

    \b
    Presets are documented EXPANSIONS of the atomic filters (a preset is a named
    combo, not magic):
      --enforced      = source:derived ∪ relation:gates-on-readiness
      --advisory      = relation:informational,triggered-by
      --seams         = cross-capability edges only
      --connectors    = mode:push
      --declared      = source:annotated
      --derived       = source:derived
      --cycles        = edges on a dependency cycle
      --upstream-of   = transitive closure following dependency direction
      --downstream-of = transitive closure against dependency direction

    \b
    A preset combines with the atomic filters you also pass, and an edge is
    kept only where all of them keep it. The exception is --advisory,
    --connectors, --declared and --derived. Each ADDS the relations, mode or
    source it names to those --relation, --mode, --source or another of them
    names, so `--connectors --mode pull` keeps both modes.

    \b
    Composition order (defensible, pinned): when --enforced is combined with a
    closure or cycle preset (--upstream-of / --downstream-of / --cycles), the
    closure/cycle detection runs OVER THE ENFORCED-NARROWED edge set -- the
    enforced union is applied first, then the closure walks only what survived.
    So `--enforced --upstream-of X` answers "what blocking edges is X
    (transitively) gated by", not "narrow X's full closure to the blocking
    edges".

    \b
    --depth is the depth-bounded NEIGHBOURHOOD of --process. Without --direction
    it is UNDIRECTED (out- and in-edges both, within N hops) -- distinct from the
    directed --upstream-of / --downstream-of closures. --depth / --direction
    require --process (they count hops FROM it); passing either alone is a usage
    error rather than a silent no-op.
    """
    from project_kit import process as process_mod
    from project_kit import process_graph as pg
    from project_kit import wiring_graph as wg

    _refuse_several_formats(fmt_flow, fmt_mermaid, fmt_json)
    # --depth / --direction count hops FROM the focused --process, so they are
    # only meaningful with it. They are consumed inside the --process focus pass;
    # without --process they would be silently ignored (G3), so fail loudly.
    if focus_process is None and (depth is not None or direction is not None):
        raise click.ClickException(
            "--depth / --direction require --process (they count hops from the focused process)."
        )
    relations = (
        frozenset(r.strip() for r in relations_csv.split(",") if r.strip())
        if relations_csv
        else frozenset()
    )
    base = pg.FilterSpec(
        capability=capability,
        process=focus_process,
        relations=relations,
        modes=frozenset([mode]) if mode else frozenset(),
        sources=frozenset([source]) if source else frozenset(),
        depth=depth,
        direction=direction,
    )
    spec = pg.expand_presets(
        base,
        enforced=enforced,
        advisory=advisory,
        seams=seams,
        connectors=connectors,
        declared=declared,
        derived=derived,
        cycles=cycles,
        upstream_of=upstream_of,
        downstream_of=downstream_of,
    )
    try:
        repo_root = process_mod.resolve_repo_root()
        view = wg.process_view(wg.build_wiring_graph(repo_root))
    except process_mod.ProcessError as exc:
        raise click.ClickException(str(exc)) from exc
    _echo_graph(
        pg.apply_filters(view, spec),
        fmt_flow=fmt_flow,
        fmt_mermaid=fmt_mermaid,
        fmt_json=fmt_json,
        verbose=verbose,
    )


if __name__ == "__main__":
    main()
