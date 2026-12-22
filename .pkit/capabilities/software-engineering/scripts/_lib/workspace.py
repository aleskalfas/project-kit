"""A run's own folder in the agent workspace, and the copies of commits it holds.

- **The folder** lies under the capability's name (COR-046), in a folder of the command's
  own, and is named for the run's process. It is removed when the run ends, and each run
  first removes the folders that runs no longer running left there (`Workspace`).
- **A copy of a commit** holds every file of its tree (`copy_of`). It is written through an
  index of its own, so the repository's index, its working tree and its refs stay as they
  are. `git archive` is not used, since a project's `export-ignore` attribute leaves files
  out of it, such as a `docs/` folder that holds the project's files for its data points.
- **A link is copied as the commit holds it,** so it may lead out of the copy. A file is
  written into a copy through `_lib.links`, which follows none.
- **Nothing is fetched and nothing of the repository's is run:** no hook starts, and a file
  Git LFS keeps is copied as its pointer.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from _lib.change import BaseUnreadable

#: Where the capability keeps what its runs write, under the agent workspace (COR-046).
CAPABILITY_WORKSPACE = Path(".agent-workspace") / "software-engineering"

#: The git configuration a copy is written under: every file of the commit whatever the
#: clone checks out, no index shared with the repository's, and no hook or watcher started.
_COPY_CONFIGURATION = (
    "core.sparseCheckout=false",
    "core.splitIndex=false",
    "core.fsmonitor=false",
    f"core.hooksPath={os.devnull}",
)


class Workspace:
    """The run's own folder under `kind`, the folder of its command's runs."""

    def __init__(self, root: Path, kind: str) -> None:
        self.runs = root / CAPABILITY_WORKSPACE / kind
        self.folder = self.runs / str(os.getpid())

    def __enter__(self) -> Workspace:
        self._clear_stale()
        if self.folder.exists():
            shutil.rmtree(self.folder)
        self.folder.mkdir(parents=True)
        return self

    def __exit__(self, *_exc: object) -> None:
        shutil.rmtree(self.folder, ignore_errors=True)

    def _clear_stale(self) -> None:
        if not self.runs.is_dir():
            return
        for folder in self.runs.iterdir():
            if folder.is_dir() and not _running(folder.name):
                shutil.rmtree(folder, ignore_errors=True)

    def copy_of(self, root: Path, commit: str, name: str) -> Path:
        """A copy of `commit`'s files under the run's folder, as `name`."""
        target = self.folder / name
        target.mkdir()
        index = self.folder / f"{name}.index"
        environment = {**os.environ, "GIT_INDEX_FILE": str(index), "GIT_LFS_SKIP_SMUDGE": "1"}
        configured = [word for setting in _COPY_CONFIGURATION for word in ("-c", setting)]
        for step in (
            ["read-tree", commit],
            ["checkout-index", "--all", "--quiet", f"--prefix={target}/"],
        ):
            done = subprocess.run(
                ["git", *configured, *step],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
                errors="replace",
                check=False,
            )
            if done.returncode != 0:
                detail = done.stderr.strip().splitlines()
                raise BaseUnreadable(
                    f"the files of {commit} cannot be copied"
                    + (f": {detail[-1]}" if detail else "")
                )
        index.unlink(missing_ok=True)
        return target


def _running(name: str) -> bool:
    """Whether the process a run's folder is named for still runs."""
    if not name.isdigit():
        return False
    pid = int(name)
    if pid == os.getpid():
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True
