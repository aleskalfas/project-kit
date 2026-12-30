"""What an upgrade does, once it is done, with each agent category the project has given
no agent (COR-079 point 8; ADR-124 point 7).

`pkit upgrade` asks the question a capability's install asks, through the same writer
(`agent_appointments.fill`), after its transition has recorded its completion and its pin.
So neither a no, nor a run with nobody to answer, nor a deploy that fails leaves anything
of the upgrade undone or changes how it ends.

It asks where it found nothing to upgrade too. The run that brought the category may have
had nobody to answer, or have been started by an earlier pkit, which knows no
`--agent-categories` to pass on. A run that hands over to another release asks nothing:
that release's own upgrade does.

`pkit capabilities upgrade` names no agent. It says which categories have none, and which
command asks.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

import click

from project_kit import agent_appointments, capabilities, loaded_rules

_CLOSING = (
    "  The upgrade is complete without this choice. An agent allowed to run `pkit agents "
    "appoint` can make it with you, in your conversation with it. With `--none`, that "
    "command settles on no agent, and no later upgrade asks."
)


def ask(
    target_root: Path,
    *,
    consented: bool,
    dry_run: bool,
    moving: Mapping[str, Path] | None = None,
) -> None:
    """The end of `pkit upgrade`: ask for each agent category with no agent, or take
    *consented* as the yes, write on it and deploy. A dry run names each instead, reading a
    capability the upgrade would move from its folder in *moving*, by its name."""
    if dry_run:
        _echo(_foreseen(target_root, moving or {}))
        return
    done = agent_appointments.fill(target_root, consented=consented, ask=_until_interrupted())
    _echo([*done.lines, *([_CLOSING] if done.left else [])])
    if done.written:
        _deploy(target_root, sorted({a for each in done.written for a in each.reached_by}))


def name_the_unfilled(target_root: Path, capability: str) -> None:
    """The end of `pkit capabilities upgrade`: name each agent category of *capability*
    with no agent. Nothing is asked or written."""
    _echo(agent_appointments.unfilled(target_root, capability).lines)


def _until_interrupted() -> agent_appointments.Ask:
    """The question at a terminal, where an interrupt, or an input that ends, answers no to
    it and to each one after it: the upgrade is complete, and what follows still runs."""
    stopped = False

    def asked(question: str) -> bool:
        nonlocal stopped
        if stopped:
            return False
        try:
            return agent_appointments.ask_at_a_terminal(question)
        except click.Abort:
            stopped = True
            click.echo()
            return False

    return asked


def _deploy(target_root: Path, agents: Sequence[str]) -> None:
    try:
        said = agent_appointments.deploy(target_root, agents)
    except click.ClickException as exc:
        click.secho(
            f"warning: {exc.message}\nThe upgrade is complete; `pkit sync` deploys the agents.",
            err=True,
            fg="yellow",
        )
        return
    for line in said:
        click.echo(line)


def _foreseen(target_root: Path, moving: Mapping[str, Path]) -> list[str]:
    return [
        f"  {each.category}: {each.in_words('the upgrade')}"
        for name in sorted(capabilities.installed_capability_origins(target_root))
        for each in agent_appointments.foreseen_at(
            target_root, moving.get(name, loaded_rules.component_folder(target_root, name))
        )
        if each.held is None
    ]


def _echo(lines: Sequence[str]) -> None:
    if lines:
        click.echo("\n".join(["", "Agents you can choose:", *lines]))
