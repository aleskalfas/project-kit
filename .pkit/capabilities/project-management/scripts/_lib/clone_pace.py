"""The pace that binds in a clone: the ceiling the configuration gives, and a seat's
settings under it (DEC-082 points 1, 6 and 8).

- :func:`read_ceiling` reads the ceiling, :data:`KEY` of this capability's project
  configuration, as the default branch holds it, so no branch the agent works on raises
  its own pace. Absent, it is :data:`DEFAULT`. Where it does not read, the pace is one,
  and :attr:`Ceiling.said` says why.
- :func:`of_seat` gives a seat's pace from a reading of its state issue: the lowest of
  the ceiling and the settings that count (``_lib/pace``).
- :func:`read` is the one function a command asks for the pace that binds in its clone:
  its seat's, confirmed first as every command that acts as an instance confirms it, or
  the ceiling where the clone holds no seat.

Nothing here holds a run to the pace.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from _lib import (
    backbone,
    instance_claims,
    instance_identity,
    state_issues,
    topology,
    waits_key,
)
from _lib.pace import VALUES, Counting, Pace, Setting, lowest, of_key

#: The key of the ceiling in this capability's project configuration.
KEY = "subagents"
#: The ceiling where the key is absent.
DEFAULT = Pace("4", 4)
#: The pace where the key does not read.
UNREAD = Pace("1", 1)


@dataclass(frozen=True)
class Ceiling:
    """The ceiling, and where it was read, on one line. ``unread`` says that the key
    does not read, so the pace is one, and ``said`` then says why."""

    pace: Pace
    said: str
    unread: bool = False


def read_ceiling(
    capability_root: Path,
    *,
    run: Callable[..., Any] = backbone.run,
    git: topology.Git | None = None,
) -> Ceiling:
    """The ceiling as the default branch holds it. Nothing is raised."""
    held = waits_key.held_config(capability_root, KEY, run=run, git=git)
    if held.config is None:
        return Ceiling(UNREAD, f"{held.said}, so the ceiling is 1", unread=True)
    where = f"{held.unborn}, which has no commit yet" if held.unborn else held.said
    if KEY not in held.config:
        return Ceiling(DEFAULT, f"`{KEY}` is absent at {where}")
    value = held.config[KEY]
    found = of_key(value)
    if found is None:
        return Ceiling(
            UNREAD,
            f"`{KEY}` does not read at {where}: it is {value!r}, not {VALUES}, so the ceiling is 1",
            unread=True,
        )
    return Ceiling(found, f"`{KEY}` at {where}")


@dataclass(frozen=True)
class Binding:
    """The pace that binds, and where it comes from: ``setting``, or the ceiling where
    None. ``seat`` is the seat whose pace it is, None for a clone that holds none.
    ``counting`` are the settings the pace was reckoned from."""

    pace: Pace
    ceiling: Ceiling
    setting: Setting | None = None
    seat: str | None = None
    counting: Counting = field(default_factory=Counting)

    def said(self) -> str:
        """The pace and where it comes from, in words a line can carry."""
        if self.setting is None:
            return f"pace {self.pace.written}, the ceiling"
        return f"pace {self.pace.written}, set by {setter_said(self.setting.seat)}"

    def warnings(self) -> tuple[str, ...]:
        """Each setting of the seat that does not read, one sentence to each."""
        return tuple(
            f"a pace set by {setter_said(u.seat)} on the state issue of the seat {self.seat} "
            f"does not read, so it counts for nothing: {topology.shown(repr(u.value))}."
            for u in self.counting.unread
        )


def setter_said(seat: str | None) -> str:
    """Who set a pace: the seat named, or a person."""
    return "a person" if seat is None else f"the seat {topology.shown(seat)}"


def of_seat(tree: topology.Topology, state: topology.SeatState, ceiling: Ceiling) -> Binding | None:
    """The pace of the seat ``state`` read, whose directing seat ``tree`` names, or None
    where its state issue could not be read."""
    if state.read is None or state.read.fold is None:
        return None
    directing = tree.directing(state.seat)
    counting = state.read.fold.pace_settings.counting(directing.name if directing else None)
    binding, setting = lowest(ceiling.pace, counting)
    return Binding(binding, ceiling, setting, state.seat.name, counting)


def read(
    capability_root: Path,
    *,
    gh: state_issues.Gh,
    login: str | None,
    login_cause: str | None = None,
    dry_run: bool = False,
    run: Callable[..., Any] = backbone.run,
    git: topology.Git | None = None,
    versions: Any = None,
) -> Binding:
    """The pace that binds in this clone, for any command of the capability.

    ``login`` is the account acting, and ``login_cause`` why it could not be told.
    Raises :class:`instance_claims.Unconfirmed` where the clone took a seat that cannot
    be confirmed, so the caller refuses and starts nothing (DEC-082 point 7). A seat
    retired while the clone holds it is released first, save in a ``dry_run``, as
    :func:`instance_claims.confirm_seat` has it."""
    ceiling = read_ceiling(capability_root, run=run, git=git)
    try:
        snap = topology.snapshot(
            capability_root,
            gh=gh,
            account=login,
            key=instance_identity.read_clone_key(capability_root),
            run=run,
            git=git,
            versions=versions,
        )
    except topology.Unresolved as exc:
        if instance_identity.read_seat_hint(capability_root) is None:
            return Binding(ceiling.pace, ceiling)
        raise instance_claims.Unconfirmed(
            f"this clone took a seat, and the topology could not be read to confirm it ({exc})."
        ) from exc
    if snap is None:
        return Binding(ceiling.pace, ceiling)
    seat = instance_claims.confirm_seat(
        snap, capability_root, dry_run=dry_run, login_cause=login_cause
    )
    if seat is None:
        return Binding(ceiling.pace, ceiling)
    state = snap.state(seat.name)
    found = of_seat(snap.topology, state, ceiling) if state is not None else None
    assert found is not None  # a seat is confirmed only once its state issue was read
    return found
