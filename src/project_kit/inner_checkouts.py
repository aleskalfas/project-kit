"""Which checkouts inside a worktree keep it, and which go with it (ADR-127 point 2).

- **A repository** in its agent workspace goes with it, unsaved, unless it holds work kept
  nowhere else (`nested_repository`).
- **A linked worktree** in a finished worktree's workspace goes with it, parked, where it is
  on no branch and nothing keeps it, which says too that another reference reaches its
  commit.

Any other checkout inside it keeps the worktree.
"""

from __future__ import annotations

import os
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, TypeVar

from project_kit import nested_repository
from project_kit.workspace import WORKSPACE_DIR
from project_kit.workspace_walk import under

#: How many of the repositories that keep a worktree a listing names.
REPOSITORIES_NAMED = 20


@dataclass(frozen=True)
class Holding:
    """A checkout that keeps the worktree it lies in: its folder there, and why."""

    folder: str
    why: str


class _Reason(Protocol):
    @property
    def why(self) -> str: ...


class Linked(Protocol):
    """What is read here of a linked worktree, judged already."""

    @property
    def name(self) -> str: ...
    @property
    def path(self) -> Path: ...
    @property
    def branch(self) -> str | None: ...
    @property
    def head(self) -> str | None: ...
    @property
    def keeps(self) -> Sequence[_Reason]: ...


_Linked = TypeVar("_Linked", bound=Linked)


def stands_inside(path: Path, worktree: Path) -> bool:
    """Whether the checkout at `path` stands in a folder of `worktree`; one removed since
    stands nowhere."""
    inner = Path(os.path.realpath(path))
    outer = Path(os.path.realpath(worktree))
    return inner != outer and inner.is_relative_to(outer) and os.path.lexists(inner)


def judge_repositories(
    worktree: Path, clone: Path, folders: Iterable[str]
) -> tuple[list[str], list[Holding]]:
    """Of the repositories in `folders` of the worktree, those that go with it and those
    that keep it. `clone` is the project's common git directory. Reading each takes time,
    so it stops once as many keep the worktree as a listing names."""
    going: list[str] = []
    holding: list[Holding] = []
    for folder in folders:
        if len(holding) == REPOSITORIES_NAMED:
            break
        why = "it does not lie in the agent workspace"
        if folder.startswith(WORKSPACE_DIR + "/"):
            why = nested_repository.why_kept(worktree / folder, worktree, clone)
        if why is None:
            going.append(folder)
        else:
            holding.append(Holding(folder, f"holds another checkout: {why}"))
    return going, holding


def apart_from_checkouts(
    paths: Iterable[tuple[str, int]], rebuilt: Iterable[str], checkouts: Iterable[str]
) -> list[tuple[str, int]]:
    """Those of `paths`, each with its size, that may go by themselves: none in a checkout,
    and none in a folder of `rebuilt` that holds one, which stays whole, since what else it
    holds may be what has git ignore the checkout."""
    inner = [Path(checkout) for checkout in checkouts]
    if not inner:
        return list(paths)
    staying = {str(checkout) for checkout in inner}
    staying |= {folder for folder in rebuilt if any(c.is_relative_to(folder) for c in inner)}
    return [(path, size) for path, size in paths if not under(path, staying)]


def judge_worktrees(
    worktree: Path, inner: Iterable[_Linked], *, finished: bool
) -> tuple[list[_Linked], list[Holding]]:
    """Of the linked worktrees `inner` inside `worktree`, those that go with it and those
    that keep it. `finished` says whether the work of `worktree` merged."""
    workspace = os.path.realpath(worktree / WORKSPACE_DIR)
    going: list[_Linked] = []
    holding: list[Holding] = []
    for linked in inner:
        path = Path(os.path.realpath(linked.path))
        if not finished:
            why = "the worktree that holds it is not finished"
        elif not path.is_relative_to(workspace):
            why = "it does not lie in the agent workspace"
        elif linked.branch is not None:
            why = f"the branch {linked.branch!r} is checked out in it"
        elif linked.head is None:
            why = "it names no commit"
        elif linked.keeps:
            why = f"it is kept: {linked.keeps[0].why}"
        else:
            going.append(linked)
            continue
        folder = os.path.relpath(path, os.path.realpath(worktree))
        holding.append(Holding(folder, f"holds the worktree {linked.name}: {why}"))
    return going, holding
