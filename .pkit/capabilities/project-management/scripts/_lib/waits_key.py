"""The key that turns on the checks of an issue's waits, read as the default branch
holds it ([pkit:ADR-109] point 10).

[project-management:DEC-085-issue-waits] point 11 has a project turn on the checks
that hold or refuse a Task by its waits with a key in this capability's project
configuration: :data:`KEY`, ``true`` to turn them on. With the key absent, or
``false``, they are off, and readiness is read from each Task's ``## Dependencies``
section as before.

:func:`read` is the one reader of the key. It reads the configuration at the commit
the backbone resolves the default branch to (COR-054, ``_lib/default_branch``), from
git objects, never from the working tree, so a change turns the checks on or off
only once it merges, and no change turns off a check that judges it. Its three
answers, from how the backbone resolves the branch (COR-054 points 2 and 4):

- **resolved:** the key as the configuration at that commit holds it, off where
  the key is absent
- **no remote, and the branch before its first commit:** the branch holds nothing
  yet, so the key is absent, and off
- **unresolved,** or a configuration at that commit that cannot be parsed, or a
  value of the key that is neither ``true`` nor ``false``: the key cannot be read,
  and :attr:`Key.said` says why, with the fixes COR-054 point 4 names

The waits seam never reads the key (ADR-109 point 6): its callers read it here and
pass what it says into their own holding and refusing. A gate fetches the default
branch before it reads the key, and refuses where it cannot read it; everything
else reads the copy it has (ADR-109 point 10). The fetch is the gate's.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from _lib import backbone, default_branch, sync_switch

#: The key in this capability's project configuration.
KEY = "waits_checks"

#: What a reading of the key says: the checks are on, off, or the key could not
#: be read, which is neither.
State = Literal["on", "off", "unread"]
ON: State = "on"
OFF: State = "off"
UNREAD: State = "unread"

#: The fixes COR-054 point 4 names for a default branch that resolves to no
#: commit, as a reader of what the branch holds gives them.
FIXES = (
    "fetch the default branch from the project's remote, or declare its right name "
    f"(`pkit config set {default_branch.BACKBONE_KEY} <name> --yes`)"
)


@dataclass(frozen=True)
class Key:
    """What one reading of the key says, and where it was read or why it could not
    be, on one line."""

    state: State
    said: str

    @property
    def on(self) -> bool:
        """Whether the checks are on. False for a key that could not be read too:
        a caller that tells that case apart asks :attr:`unread`."""
        return self.state == ON

    @property
    def unread(self) -> bool:
        """Whether the key could not be read, so is neither on nor off."""
        return self.state == UNREAD


def state_in(config: Mapping[str, Any], key: str = KEY, *, absent: State = OFF) -> State:
    """What the configuration ``config`` says of ``key``: on for ``true``, off for
    ``false``, ``absent`` for no key, and unread for any other value. No I/O."""
    value = config.get(key)
    if value is None:
        return absent
    if isinstance(value, bool):
        return ON if value else OFF
    return UNREAD


def read(
    capability_root: Path,
    *,
    run: Callable[..., Any] = backbone.run,
    git: sync_switch.Git | None = None,
) -> Key:
    """The key as the default branch holds it, read from git objects at the commit
    the backbone resolves that branch to. Nothing is raised: a key that cannot be
    read is :data:`UNREAD`, with why."""
    return read_held(capability_root, KEY, absent=OFF, run=run, git=git)


def read_held(
    capability_root: Path,
    key: str,
    *,
    absent: State,
    run: Callable[..., Any] = backbone.run,
    git: sync_switch.Git | None = None,
) -> Key:
    """A boolean ``key`` of this capability's project configuration as the default
    branch holds it, read as :func:`read` reads :data:`KEY`, with ``absent`` where
    the configuration holds no such key. Another switch read as the default branch
    holds it, such as the one that turns off the checks of clashes between changes
    ([project-management:DEC-090-clashes-caught-before-review] point 11), reads
    here."""
    found = held_config(capability_root, key, run=run, git=git)
    if found.config is None:
        return Key(UNREAD, found.said)
    if found.unborn:
        return Key(
            absent,
            f"the default branch `{found.unborn}` has no commit yet, so it holds no "
            f"`{key}`, and the checks are {absent}",
        )
    held, at = found.config, found.said
    state = state_in(held, key, absent=absent)
    if state == UNREAD:
        return Key(
            UNREAD,
            f"`{key}` could not be read at {at}: it is {held.get(key)!r}, neither `true` "
            "nor `false`",
        )
    return Key(state, f"`{key}` is {state}, as {at} holds it")


@dataclass(frozen=True)
class Held:
    """This capability's project configuration as the default branch holds it.

    ``config`` is None where it could not be read, and ``said`` then says why, naming
    ``key``. Read, ``said`` names where: the branch and its commit. ``unborn`` names
    the default branch where it has no commit yet, which holds nothing, so
    ``config`` is empty."""

    config: Mapping[str, Any] | None
    said: str
    unborn: str = ""


def held_config(
    capability_root: Path,
    key: str,
    *,
    run: Callable[..., Any] = backbone.run,
    git: sync_switch.Git | None = None,
) -> Held:
    """The configuration as the default branch holds it, read from git objects at the
    commit the backbone resolves that branch to, for a reader of ``key``, which a
    problem names. A key that is no switch, such as a number of days
    ([project-management:DEC-092-idle-changes-leave-line] point 1), reads here."""
    try:
        branch = default_branch.read(
            cwd=sync_switch.repo_root(capability_root), run=run
        ).default_branch
    except default_branch.Unanswered as exc:
        return Held(None, f"`{key}` could not be read: {exc}")
    if branch.commit is None:
        if branch.unborn:
            return Held({}, "", unborn=branch.name)
        problem = f": {branch.problem}" if branch.problem else ""
        return Held(
            None,
            f"`{key}` could not be read: the default branch `{branch.name}` resolves to no "
            f"commit{problem}; {FIXES} (COR-054 point 4)",
        )
    at = f"{branch.ref or branch.name} at {branch.commit[:7]}"
    try:
        held = sync_switch.config_of(sync_switch.text_at(capability_root, branch.commit, git=git))
    except sync_switch.Unread as exc:
        return Held(None, f"`{key}` could not be read at {at}: {exc}")
    return Held(held, at)
