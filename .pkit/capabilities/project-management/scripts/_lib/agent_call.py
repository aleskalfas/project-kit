"""How the review and the drift command hold a run on the agent's call to the clone's
slots ([project-management:DEC-082] point 7; [pkit:ADR-100] points 7 to 9).

A run is the agent's where a session of the project's harness runs the command, as the
backbone finds it, and a person's otherwise. A person's run is entered nowhere and refused
nothing, so each function here gives None for it.

- :func:`enter_review` reads the pace that binds in the clone, then counts and enters the
  review's reviewers in the register within it, or within the share of the helper whose
  entry it was passed. It raises :class:`NotStarted` where nothing may start.
- :func:`enter_drift` enters the fixers within the cap passed, and counts nothing.

Both print what they entered, and list each hold they found apart (`_lib/register_lines`).
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from _lib import (
    backbone,
    clone_pace,
    instance_claims,
    processes,
    register,
    register_files,
    register_lines,
    state_issues,
    topology,
)
from _lib import register_entries as entries
from _lib.entered_run import EnteredRun

#: The option each command takes a helper's entry by.
FLAG = "--helper"


class NotStarted(Exception):
    """Nothing may start on the agent's call. ``full`` says that no slot is free, so the
    command may run again once one is; otherwise something first has to be put right."""

    def __init__(self, why: str, *, full: bool = False) -> None:
        super().__init__(why)
        self.full = full


def add_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        FLAG,
        type=_helper_entry,
        default=None,
        metavar="ENTRY",
        help=(
            "The entry of the helper that calls this, as `enter-helper` printed it to the "
            "helper's lead: what this starts then runs within the helper's share (DEC-082 "
            "point 2). Only the agent's call reads it."
        ),
    )


def _helper_entry(value: str) -> str:
    if not entries.is_helper(value):
        raise argparse.ArgumentTypeError(f"{value!r} is no name `enter-helper` prints")
    return value


def enter_review(
    capability_root: Path,
    what: str,
    *,
    reviewers: int,
    cap: int | None,
    helper: str | None,
    login: str | None,
    gh: state_issues.Gh,
    login_cause: str | None = None,
    run: Callable[..., Any] = backbone.run,
    git: topology.Git | None = None,
    versions: Any = None,
) -> EnteredRun | None:
    """The entry of a review of ``reviewers`` runs, ``what`` it is, or None for a person's
    run. Raises :class:`NotStarted` where no slot is free, the clone's seat cannot be
    confirmed, or the register cannot be read."""
    if not processes.session(run=run).found:
        return None
    try:
        binding = clone_pace.read(
            capability_root,
            gh=gh,
            login=login,
            login_cause=login_cause,
            run=run,
            git=git,
            versions=versions,
        )
    except instance_claims.Unconfirmed as exc:
        raise NotStarted(f"the pace cannot be read: {exc}") from exc
    for warning in pace_warnings(binding):
        print(f"  [warn] {warning}", file=sys.stderr)
    folder, pace = register.folder_of(capability_root), binding.pace.slots
    try:
        entered = register.enter_run(
            folder, what, wanted=reviewers, cap=cap, pace=pace, helper=helper, run=run
        )
    except register.Full as full:
        _list_apart(full.count, folder)
        raise NotStarted(_no_slot(full, binding, helper), full=True) from full
    except register_files.Unsafe as exc:
        raise NotStarted(f"the register of this clone's runs cannot be read: {exc}") from exc
    _list_apart(entered.count, folder)
    at_once = f"{entered.run.slots} at once"
    if entered.helper is not None:
        print(f"  slots: {at_once}, within the share of {entered.helper.name}", flush=True)
    else:
        print(
            f"  slots: {at_once}, counted against {binding.said()} (before it, "
            f"{register_lines.taken(entered.count, pace)}){_not_within(helper)}",
            flush=True,
        )
    return entered.run


def enter_drift(
    capability_root: Path,
    *,
    fixers: int,
    cap: int | None,
    helper: str | None,
    run: Callable[..., Any] = backbone.run,
) -> EnteredRun | None:
    """The entry of a drift run of ``fixers`` fixers, or None for a person's run. Raises
    :class:`NotStarted` where the register cannot be written."""
    if not processes.session(run=run).found:
        return None
    folder = register.folder_of(capability_root)
    try:
        entered = register.enter_uncounted(
            folder, "a drift run", wanted=fixers, cap=cap, helper=helper, run=run
        )
    except register_files.Unsafe as exc:
        raise NotStarted(f"the register of this clone's runs cannot be read: {exc}") from exc
    within = f", within the entry {entered.helper.name}" if entered.helper else _not_within(helper)
    print(f"slots: {entered.run.slots} at once, by the cap passed{within}", flush=True)
    return entered.run


def pace_warnings(binding: clone_pace.Binding) -> tuple[str, ...]:
    """What the pace was read from and does not read: a ceiling, so the pace is one, and
    each setting of the seat, which counts for nothing (DEC-082 points 1 and 7)."""
    ceiling = (f"{binding.ceiling.said}.",) if binding.ceiling.unread else ()
    return (*ceiling, *binding.warnings())


def _not_within(helper: str | None) -> str:
    return "" if helper is None else f". No live entry stands as {helper}, so none holds this run"


def _no_slot(full: register.Full, binding: clone_pace.Binding, helper: str | None) -> str:
    if full.helper is not None and not full.count.unreadable:
        shared = register_lines.slots(full.helper.share)
        return f"no slot is free in the share of {full.helper.name}, {shared}, all held"
    said = register_lines.taken(full.count, binding.pace.slots)
    return f"no slot is free at {binding.said()}: {said}{_not_within(helper)}"


def _list_apart(count: register.Count, folder: Path) -> None:
    for line in register_lines.apart(count, folder):
        print(f"  {line}", file=sys.stderr)
