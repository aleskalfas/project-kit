"""What the backbone hands an agents deploy, and an agent run's runner, so that either can
ask which agents may be chosen (ADR-124 point 1).

A definition's grant may name an agent category, and only `pkit` knows which agents can
fill it. The deploy's resolver asks `pkit agents candidates`, and must reach the backbone
that started it. So before the backbone starts a deploy or a run it asks the tree's own
check (`agent_categories`) whether a definition names an agent category:

- **None does,** as under every version-1 declaration of tool access: nothing is made, and
  the process starts exactly as it would.
- **One does:** a `pkit` of the backbone's own goes first on the process's path, for as
  long as it runs (`backbone_pkit`), and an inherited `NO_CANDIDATES_ENV` is dropped.
- **It cannot be made, or the backbone cannot tell,** since the tree holds no such check
  or its adapter's declaration cannot be read: a warning, and `NO_CANDIDATES_ENV` is set.
  The resolver then asks no `pkit`, whichever one is on the path, and writes no entry for
  the category. Nothing stops.

A folder a killed deploy or run left behind goes once it is older than any run can last.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import stat
import time
from collections.abc import Callable, Generator, Mapping
from dataclasses import dataclass, field
from pathlib import Path

import click

from project_kit import agent_categories, backbone_pkit
from project_kit.agent_run_bounds import MAX_LIMIT_SECONDS, RUNNER_MARGIN_SECONDS

#: Set to `1`, it tells the resolver to ask no `pkit`, so the check of an agent category
#: cannot tell and no entry is written for it. It only ever withholds an entry.
NO_CANDIDATES_ENV = "PKIT_NO_CANDIDATES"

#: The folder of these `pkit`s in a project, ignored by git (`visibility`).
PARENT = ".pkit/.agents-pkit"

DEPLOY = backbone_pkit.Home(PARENT, "pkit-agents-deploy-", parent_stays=True)
RUN = backbone_pkit.Home(PARENT, "pkit-agents-run-", parent_stays=True)

#: The age past which no deploy or run can still be using its folder.
_DEAD_AFTER_SECONDS = MAX_LIMIT_SECONDS + RUNNER_MARGIN_SECONDS


@dataclass(frozen=True)
class HandedOver:
    """How the process's environment differs from the backbone's own: the variables set and
    those dropped, none where nothing is handed over, and the warning a person is told."""

    set: Mapping[str, str] = field(default_factory=dict[str, str])
    dropped: tuple[str, ...] = ()
    warning: str | None = None


@contextlib.contextmanager
def deploy_environment(target_root: Path, adapter: str) -> Generator[dict[str, str] | None]:
    """The environment to start *adapter*'s agents deploy with in the project at
    *target_root*, for the length of the block: None, the backbone's own, where no
    definition the deploy reads names an agent category. A warning is printed."""
    with _handed_over(target_root, target_root, adapter, None, DEPLOY) as handed:
        if handed.warning is not None:
            click.echo(f"  {'warning':<12} {handed.warning}")
        if not handed.set:
            yield None
            return
        kept = {key: value for key, value in os.environ.items() if key not in handed.dropped}
        yield {**kept, **handed.set}


@contextlib.contextmanager
def for_run(target_root: Path, tree: Path, adapter: str, agent: str) -> Generator[HandedOver]:
    """What to hand the runner of *adapter* for a run of *agent*, whose definition is read
    in *tree*, for the length of the block. The `pkit` lies in the project at
    *target_root*, where the run command runs, never in a clone the run is checked
    against."""
    with _handed_over(target_root, tree, adapter, agent, RUN) as handed:
        yield handed


@contextlib.contextmanager
def _handed_over(
    target_root: Path, tree: Path, adapter: str, agent: str | None, home: backbone_pkit.Home
) -> Generator[HandedOver]:
    what = "the agents deploy" if agent is None else f"the run of {agent}"
    names_one, untold = False, None
    try:
        names_one = _names_agent_category(tree, adapter, agent)
    except Exception as exc:  # whatever the tree's own code raises: nothing stops for it
        untold = " ".join(str(exc).split()) or type(exc).__name__
    if untold is not None:
        yield _withheld(
            f"cannot tell whether {what} meets an agent category: {untold}. It goes on without "
            "asking which agents may be chosen, so a grant gets no entry for one"
        )
        return
    if not names_one:
        yield HandedOver()
        return
    _remove_dead_folders(target_root)
    dropped = (NO_CANDIDATES_ENV,)
    with backbone_pkit.first_on_path(target_root, home, drop=dropped) as made:
        if isinstance(made, backbone_pkit.NotMade):
            yield _withheld(
                f"no `pkit` could be made for {what} to ask which agents may be chosen, so a "
                "grant that names an agent category gets no entry for it. In the project: "
                f"{made.in_project}. In the temporary folder: {made.in_temporary}. Set TMPDIR "
                "to a folder where files can run, then deploy or run again"
            )
            return
        yield HandedOver({"PATH": made["PATH"]}, dropped)


def _withheld(warning: str) -> HandedOver:
    return HandedOver({NO_CANDIDATES_ENV: "1"}, warning=warning)


def _names_agent_category(tree: Path, adapter: str, agent: str | None) -> bool:
    check = agent_categories.load(tree, ("names_agent_category",))
    ask: Callable[[Path, Path, str | None], bool] = check.names_agent_category
    return ask(tree, tree / ".pkit" / "adapters" / adapter, agent)


def _remove_dead_folders(target_root: Path) -> None:
    """Remove each folder a deploy or a run made in the project so long ago that it was
    killed, since none lives that long. A younger one may be a live run's, and stays."""
    parent = target_root / PARENT
    now = time.time()
    with contextlib.suppress(OSError):
        if not stat.S_ISDIR(os.lstat(parent).st_mode):
            return
        for folder in list(parent.iterdir()):
            if not folder.name.startswith((DEPLOY.prefix, RUN.prefix)):
                continue
            held = os.lstat(folder)
            if (
                stat.S_ISDIR(held.st_mode)
                and held.st_uid == os.getuid()
                and now - held.st_mtime > _DEAD_AFTER_SECONDS
            ):
                shutil.rmtree(folder, ignore_errors=True)
