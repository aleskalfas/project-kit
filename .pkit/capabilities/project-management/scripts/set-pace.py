#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
# ]
# ///
"""Project-management capability — set-pace (DEC-082 point 6, DEC-083).

Sets or clears the pace of a seat, the most slots its agent's runs hold at once, on
the seat's state issue: `off`, a number or `max`. The seat runs at the lowest of the
ceiling, the person's setting and its directing seat's, at every read. Two setters
write one:

- **The seat that directs the worker,** from the clone that holds it, confirmed on its
  state issue first. It sets a value past neither the ceiling nor a person's setting
  that stands, and clears only its own.
- **A person,** for any seat, at a terminal, or with `--yes` on their word, which an
  agent never gives for itself. A person's setting ends what the directing seat set
  before it, and stands until a person clears it or sets another. `--clear` ends the
  person's, and `--clear-directing` the directing seat's.

Run from the clone that holds the directing seat, the setting is that seat's, unless
`--person` says it is a person's. Run from any other clone, it is a person's.

**Under a credential that names no user's account** the command writes no person's
setting or clear, since it would count for nothing, and names the ways that work.
`--force` writes it all the same, and says that it counts for nothing (DEC-083 point 2).

The worker's state issue is read first, in the same run, through the state-issue seam
(`_lib/state_issues`, ADR-071), and each setting or clear adds one comment to it. One
that would change nothing posts nothing. The membership gate (DEC-021), the bootstrap
gate and the foreign-repo guard run first.

Usage:
  pkit pm set-pace <seat> <off|N|max> [--person] [--yes] [--force] [--dry-run]
  pkit pm set-pace <seat> --clear [--person] [--yes] [--force] [--dry-run]
  pkit pm set-pace <seat> --clear-directing [--yes] [--force] [--dry-run]

Exit codes:
  0  set, cleared, nothing to change, declined at the prompt, or a dry run
  1  refused: membership, no topology, the default branch, a seat it does not hold, a
     value past the ceiling or a person's setting, a directing seat that cannot be
     confirmed, a person's act with no authorisation, or one under a credential that
     names no user's account
  2  usage error: the capability is not found or not bootstrapped, or the arguments /
     a directing seat's setting from code that cannot read the topology in full
  3  GitHub failed
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import (
    backbone,
    bootstrap_gate,
    clone_pace,
    consent,
    instance_claims,
    instance_identity,
    pace,
    session_guard,
    state_issues,
    topology,
)
from _lib.gh import load_adopter_config
from _lib.members_file import read_members
from _lib.membership import (
    CAPABILITY_NAME,
    Identity,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)

VERB = "set-pace"


@dataclass(frozen=True)
class Asked:
    """What a run was asked for: the ``value`` to set, or None for a clear of the
    setting of ``whose``, and whether as a ``person`` wherever it runs."""

    value: pace.Pace | None
    whose: str | None = None
    person: bool = False


@dataclass(frozen=True)
class Target:
    """The seat whose pace is asked for, as this run read it: the run's snapshot, the
    seat, the seat that directs it, the settings that stand and the pace it runs at."""

    snap: topology.Snapshot
    seat: topology.Seat
    directing: topology.Seat | None
    settings: pace.Settings
    now: clone_pace.Binding


class Stopped(Exception):
    """The run ends before it writes, with an exit code and what it says."""

    def __init__(self, code: int, said: str) -> None:
        super().__init__(said)
        self.code = code


def main() -> int:
    args = _arguments().parse_args()
    asked, problem = asked_for(
        args.value, clear=args.clear, clear_directing=args.clear_directing, person=args.person
    )
    if asked is None:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(f"error: {CAPABILITY_NAME} capability not found.", file=sys.stderr)
        return 2
    if not bootstrap_gate.enforce("set-pace", capability_root=capability_root):
        return 2
    config = load_adopter_config(capability_root)
    invoker = resolve_invoker_identity(config=config)
    membership = check_membership(read_members(capability_root), invoker)
    if not membership.allowed:
        print(membership.refusal_message, file=sys.stderr)
        return 1
    # The state issue is this repository's: refuse a cd into another.
    if not session_guard.enforce(override=args.allow_foreign_repo):
        return 1
    return set_pace(
        capability_root,
        name=args.seat,
        asked=asked,
        invoker=invoker,
        gh=state_issues.runner(config),
        yes=args.yes,
        force=args.force,
        dry_run=args.dry_run,
    )


def _arguments() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Set or clear a seat's pace on its state issue, as the seat that directs it or as "
            "a person (DEC-082 point 6). Example: pkit pm set-pace worker-1 2"
        ),
    )
    parser.add_argument("seat", help="The seat whose pace is set or cleared.")
    parser.add_argument(
        "value",
        nargs="?",
        default=None,
        help="The pace: off, a whole number of at least 1, or max.",
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Clear the setter's own setting, a person's or a seat's.",
    )
    parser.add_argument(
        "--clear-directing",
        action="store_true",
        help="As a person, clear what the directing seat set.",
    )
    parser.add_argument(
        "--person",
        action="store_true",
        help="Set or clear it as a person's, from the clone that holds the directing seat too.",
    )
    parser.add_argument("--yes", action="store_true", help="A person authorises a person's act.")
    parser.add_argument(
        "--force",
        action="store_true",
        help=(
            "Write a person's act under a credential that names no user's account, though it "
            "counts for nothing (DEC-083 point 2)."
        ),
    )
    parser.add_argument("--dry-run", action="store_true", help="Print the plan; write nothing.")
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=f"Default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/.",
    )
    session_guard.add_override_argument(parser)
    return parser


def asked_for(
    value: str | None, *, clear: bool, clear_directing: bool, person: bool
) -> tuple[Asked | None, str | None]:
    """What the arguments ask for, or None and what is wrong with them."""
    if [value is not None, clear, clear_directing].count(True) != 1:
        return None, "name one of a pace to set, --clear and --clear-directing."
    if clear_directing:
        return Asked(None, pace.DIRECTING_SEAT, person=True), None
    if value is None:
        return Asked(None, person=person), None
    found = pace.of_text(value)
    if found is None:
        return None, f"{topology.shown(repr(value))} is no pace: a pace is {pace.VALUES}."
    return Asked(found, person=person), None


def set_pace(
    capability_root: Path,
    *,
    name: str,
    asked: Asked,
    invoker: Identity,
    gh: state_issues.Gh,
    yes: bool = False,
    force: bool = False,
    dry_run: bool = False,
    run: Callable[..., Any] = backbone.run,
    git: topology.Git | None = None,
    versions: Any = None,
) -> int:
    """Set or clear the pace of the seat ``name``, as ``asked``. ``gh`` runs each call of
    the state-issue seam, ``run`` the backbone's reading of the default branch, and
    ``git`` the reads at its commit. Returns the exit code."""
    key = instance_identity.read_clone_key(capability_root)
    try:
        snap = read_snapshot(
            capability_root,
            gh=gh,
            account=invoker.github_login,
            key=key,
            run=run,
            git=git,
            versions=versions,
        )
        ceiling = clone_pace.read_ceiling(capability_root, run=run, git=git)
        target = read_target(snap, name, ceiling)
        act = decide_act(target, asked, key, invoker, capability_root, dry_run=dry_run)
        refusal = past_refusal(asked.value, target.now, person=act.setter == pace.PERSON)
        if refusal is not None:
            raise _refused(refusal)
        if act.setter == pace.PERSON:
            check_person(target, asked, invoker, force=force)
    except Stopped as stopped:
        print(stopped, file=sys.stderr)
        return stopped.code
    forced = act.setter == pace.PERSON and not invoker.names_user
    if not forced and target.settings.after(act) == target.settings:
        print(f"[ok] {nothing_to_do(name, act, target.now)}")
        return 0
    show_plan(target, act)
    if forced:
        print(
            f"warn: {invoker.acts_as()}, so this counts for nothing unless GitHub records its "
            "author as a user's account (DEC-083 point 1).",
            file=sys.stderr,
        )
    if dry_run:
        print("\n[dry-run] nothing set or cleared.")
        return 0
    if act.setter == pace.PERSON:
        stop = consent.authorise(
            f"Write this on the seat {name}'s state issue? [y/N] ",
            yes=yes,
            step=f"Setting or clearing the pace of the seat {name} as a person",
            verb=VERB,
        )
        if stop is not None:
            return stop
    assert target.seat.state_issue is not None  # a seat with none was refused
    done = state_issues.record_pace(
        target.seat.state_issue, topology.SEAT_KIND, name, act, target.snap.run, forced=forced
    )
    return report(target, act, done, forced=forced)


def read_snapshot(capability_root: Path, **inputs: Any) -> topology.Snapshot:
    """This run's snapshot. Raises :class:`Stopped` where the default branch cannot be
    read, or declares no topology."""
    try:
        snap = topology.snapshot(capability_root, **inputs)
    except topology.Unresolved as exc:
        raise _refused(f"the topology could not be read from the default branch ({exc}).") from exc
    if snap is None:
        raise _refused(
            "the default branch declares no topology, so there is no seat: a clone runs at the "
            f"ceiling, `{clone_pace.KEY}` in the project configuration."
        )
    print(f"{VERB}: the topology of {snap.topology.where()}")
    return snap


def read_target(snap: topology.Snapshot, name: str, ceiling: clone_pace.Ceiling) -> Target:
    """Read the seat ``name`` from its state issue. Raises :class:`Stopped` where the
    topology holds no such seat to set a pace for, or the read failed."""
    seat = snap.topology.seat(name)
    if seat is None:
        raise _refused(f"the topology holds no seat named {topology.shown(name)}.")
    if seat.retired:
        raise _refused(f"the seat {name} is retired, so nothing runs in it.")
    if seat.state_issue is None:
        raise _refused(f"the seat {name} names no state issue, so no pace is kept for it.")
    state = snap.state(name)
    now = clone_pace.of_seat(snap.topology, state, ceiling) if state is not None else None
    if state is None or state.read is None or state.read.fold is None or now is None:
        cause = state.cause if state is not None else "it was not read"
        raise Stopped(3, f"[error] {VERB}: the seat {name} could not be read: {cause}.")
    return Target(snap, seat, snap.topology.directing(seat), state.read.fold.pace_settings, now)


def decide_act(
    target: Target,
    asked: Asked,
    key: str | None,
    invoker: Identity,
    capability_root: Path,
    *,
    dry_run: bool,
) -> pace.Act:
    """The act ``asked`` for, with its setter: the directing seat where this clone holds
    it and the run asks for no person's act, else a person. Raises :class:`Stopped` where
    the clone took the directing seat and it cannot be confirmed, or where this code
    cannot read in full the topology that grants the seat its say (DEC-061 point 9)."""
    directing = target.directing
    if (
        asked.person
        or directing is None
        or instance_identity.read_seat_hint(capability_root) != directing.name
    ):
        return _act(asked, pace.PERSON, clone=key, by_user=invoker.names_user)
    try:
        instance_claims.confirm_seat(
            target.snap, capability_root, dry_run=dry_run, login_cause=invoker.unresolved_cause
        )
    except instance_claims.Unconfirmed as exc:
        raise _refused(f"{exc} To act as a person instead, pass --person.") from exc
    refusal = topology.not_understood_refusal(target.snap.topology)
    if refusal is not None:
        raise Stopped(2, f"[refused] {VERB}: {refusal} Nothing was set or cleared.")
    return _act(asked, pace.DIRECTING_SEAT, seat=directing.name, clone=key)


def check_person(target: Target, asked: Asked, invoker: Identity, *, force: bool) -> None:
    """Raise :class:`Stopped` where a person's act from this credential would count for
    nothing: it names no user's account, unless ``force`` says to write it all the same
    (DEC-083 point 2), or its account may not write on the state issue."""
    if not invoker.names_user:
        if force:
            return
        raise Stopped(1, no_user_refusal(target, asked, invoker))
    may, cause = target.snap.run.may_write(invoker.github_login)
    if may is None:
        raise Stopped(3, f"[error] {VERB}: {cause}.")
    if not may:
        raise _refused(
            f"@{invoker.label()} may not write on the seat's state issue, by the members the "
            "default branch holds, so what it writes would count for nothing."
        )


def show_plan(target: Target, act: pace.Act) -> None:
    now = target.now
    print(
        f"  seat {target.seat.name}, on #{target.seat.state_issue}: {now.said()} "
        f"(ceiling {now.ceiling.pace.written})"
    )
    print(f"  {_does(act)}")
    if act.seat is not None:
        print(f"  by: the seat {act.seat}, which directs it and which this clone holds")
    else:
        print("  by: a person")


def _act(asked: Asked, setter: str, **by: Any) -> pace.Act:
    """The act ``asked`` for, by ``setter``, who clears its own setting unless another's
    was named."""
    if asked.value is not None:
        return pace.Act(setter, value=asked.value.written, **by)
    return pace.Act(setter, whose=asked.whose or setter, **by)


def _holds(snap: topology.Snapshot, seat: topology.Seat) -> bool:
    state = snap.state(seat.name)
    return state is not None and state.held_by(snap.clone)


def past_refusal(value: pace.Pace | None, now: clone_pace.Binding, *, person: bool) -> str | None:
    """Why ``value`` is refused: it is past the ceiling, or, from a directing seat, past
    a person's setting that stands (DEC-082 point 6); or None."""
    if value is None:
        return None
    ceiling = now.ceiling
    if value.past(ceiling.pace):
        return (
            f"{value.written} is past the ceiling, {ceiling.pace.written} ({ceiling.said}), and "
            "no seat runs past it. A change to the project configuration, which a person "
            "authorises, raises it."
        )
    standing = now.counting.person
    if not person and standing is not None and value.past(standing.pace):
        return (
            f"{value.written} is past the person's setting that stands, "
            f"{standing.pace.written}, and only a person lifts or clears it."
        )
    return None


def no_user_refusal(target: Target, asked: Asked, invoker: Identity) -> str:
    """The refusal of a person's act under a credential that names no user's account, with
    the ways that work for what was asked (DEC-083 point 2)."""
    name, now, directing = target.seat.name, target.now, target.directing
    again = (
        " A second run passes once GitHub answers with a user's account."
        if invoker.unresolved
        else ""
    )
    lines = [
        f"[refused] {VERB}: {invoker.acts_as()}. A pace set or cleared as a person's counts "
        f"only where a user's account posts it (DEC-083), so nothing was written.{again}",
        "  What works instead:",
    ]
    seat_may = asked.whose == pace.DIRECTING_SEAT or (
        asked.value is not None and past_refusal(asked.value, now, person=False) is None
    )
    if directing is not None and seat_may:
        command = f"pkit pm set-pace {name} {asked.value.written if asked.value else '--clear'}"
        lines.append(
            f"  - as the seat {directing.name}, which directs {name} and which this clone holds: "
            f"`{command}`"
            if _holds(target.snap, directing)
            else f"  - from the clone of the seat {directing.name}, which directs {name}: "
            f"`{command}`"
        )
    if asked.value is not None and now.ceiling.pace.past(asked.value):
        lines.append(
            f"  - a lower pace for every seat: `{clone_pace.KEY}`, the ceiling, in the project "
            "configuration, through a change a person authorises"
        )
    lines.append("  - this command, from a clone under the person's own account")
    lines.append("  --force writes it all the same, and it counts for nothing.")
    return "\n".join(lines)


def nothing_to_do(name: str, act: pace.Act, now: clone_pace.Binding) -> str:
    """Why ``act`` would change nothing, as a sentence, with the seat's pace."""
    if act.value is not None:
        why = f"the seat {name}'s pace is set to {act.value} already"
    elif act.whose == pace.PERSON:
        why = f"no person's setting stands on the seat {name}"
        if now.counting.directing is not None:
            why += ", and --clear-directing clears the directing seat's"
    else:
        why = f"no directing seat's setting stands on the seat {name}"
    return f"{why}, so nothing was written: {now.said()}."


def _does(act: pace.Act) -> str:
    """What ``act`` does, as a line of the plan."""
    if act.value is not None:
        return f"sets: {act.value}"
    return "clears: " + (
        "the person's setting" if act.whose == pace.PERSON else "the directing seat's setting"
    )


def report(target: Target, act: pace.Act, done: state_issues.Outcome, *, forced: bool) -> int:
    """Say what the write did, from the read after it, and return the exit code."""
    seat, ceiling = target.seat, target.now.ceiling
    now = clone_pace.of_seat(target.snap.topology, target.snap.learn(seat, done.read), ceiling)
    if done.outcome == state_issues.RECORDED and now is not None:
        what = "set" if act.value is not None else "cleared"
        print(
            f"[ok] {what} the pace of the seat {seat.name}, on #{seat.state_issue}. It runs at "
            f"{now.said()} (ceiling {ceiling.pace.written})."
        )
        if done.view == state_issues.FAILED:
            print(
                f"warn: the description of #{seat.state_issue} could not be rewritten, so it "
                "shows the pace as it was until the next write.",
                file=sys.stderr,
            )
        return 0
    if done.outcome == state_issues.UNCOUNTED and now is not None:
        print(
            f"{'warn:' if forced else '[error]'} it was written on #{seat.state_issue}, and "
            f"counts for nothing: the seat {seat.name} still runs at {now.said()}.",
            file=sys.stderr,
        )
        return 0 if forced else 3
    print(
        f"[error] the pace of the seat {seat.name} could not be written on "
        f"#{seat.state_issue}: {done.cause or done.outcome}",
        file=sys.stderr,
    )
    return 3


def _refused(why: str) -> Stopped:
    return Stopped(1, f"[refused] {VERB}: {why}")


if __name__ == "__main__":
    sys.exit(main())
