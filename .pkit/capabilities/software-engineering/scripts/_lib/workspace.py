"""A run's own folder in the agent workspace, and the copies of commits it holds.

- **The folder** lies under the capability's name (COR-046), in a folder of the command's
  own, and is named for the run's process. It is removed when the run ends, and each run
  first removes the folders that runs no longer running left there (`Workspace`).
- **The folders above it** go with it once empty, up to the capability's: `pkit workspace
  clean` takes a folder of a capability's name for its lasting state, and keeps the
  worktree that holds one.
- **A copy of a commit** holds every file of its tree (`copy_of`), but those a confined
  session may not write and the command does not read (`_lib.left_out`). It is written
  through an index of its own, so the repository's index, its working tree and its refs
  stay as they are. `git archive` is not used, since a project's `export-ignore` attribute
  leaves files out of it, such as a `docs/` folder that holds the project's files for its
  data points.
- **A link is copied as the commit holds it,** so it may lead out of the copy. A file is
  written into a copy through `_lib.links`, which follows none.
- **Nothing is fetched and nothing of the repository's is run:** no hook starts, and a file
  Git LFS keeps is copied as its pointer.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path

from _lib.change import BaseUnreadable
from _lib.left_out import led_to, left_out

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

#: How often a run makes its folder again where another run, ending, removed those above it.
_ATTEMPTS = 10


class Workspace:
    """The run's own folder under `kind`, the folder of its command's runs. `read` is the
    paths the command reads from its copies: no copy leaves one out, nor a file of the
    commit that a link among them leads to."""

    def __init__(self, root: Path, kind: str, read: Collection[str] = frozenset()) -> None:
        self.read = read
        self.runs = root / CAPABILITY_WORKSPACE / kind
        self.folder = self.runs / str(os.getpid())

    def __enter__(self) -> Workspace:
        self._clear_stale()
        if self.folder.exists():
            shutil.rmtree(self.folder)
        self._make_folder()
        return self

    def __exit__(self, *_exc: object) -> None:
        shutil.rmtree(self.folder, ignore_errors=True)
        # Removing a folder that another run or a person still uses fails, and leaves it.
        with contextlib.suppress(OSError):
            self.runs.rmdir()
            self.runs.parent.rmdir()

    def _make_folder(self) -> None:
        for _ in range(_ATTEMPTS - 1):
            # The clash comes as more than a missing folder: as one that exists, where the
            # parent went once found, and on macOS as an invalid argument.
            with contextlib.suppress(OSError):
                self.folder.mkdir(parents=True)
                return
        self.folder.mkdir(parents=True)

    def _clear_stale(self) -> None:
        try:
            folders = list(self.runs.iterdir())
        except FileNotFoundError:
            return
        for folder in folders:
            if folder.is_dir() and not _running(folder.name):
                shutil.rmtree(folder, ignore_errors=True)

    def copy_of(self, root: Path, commit: str, name: str) -> Path:
        """A copy of `commit`'s files under the run's folder, as `name`."""
        target = self.folder / name
        target.mkdir()
        index = self.folder / f"{name}.index"
        environment = {**os.environ, "GIT_INDEX_FILE": str(index), "GIT_LFS_SKIP_SMUDGE": "1"}

        def git(*step: str, given: str = "") -> str:
            return _git(root, environment, commit, step, given)

        def write(paths: Sequence[str]) -> None:
            prefix = f"--prefix={target}/"
            git("checkout-index", "--quiet", prefix, "-z", "--stdin", given="\0".join(paths))

        git("read-tree", commit)
        paths = [path for path in git("ls-files", "-z").split("\0") if path]
        unwritten = set(left_out(paths, self.read))
        write([path for path in paths if path not in unwritten])
        while linked := led_to(target, self.read, unwritten):
            write(linked)
            unwritten.difference_update(linked)
        index.unlink(missing_ok=True)
        return target


def _git(
    root: Path, environment: Mapping[str, str], commit: str, step: Sequence[str], given: str
) -> str:
    """git's output for `step`, one of copying `commit`, under the copy's configuration, with
    `given` on its input. A path that is not UTF-8 passes through it unchanged."""
    configured = [word for setting in _COPY_CONFIGURATION for word in ("-c", setting)]
    done = subprocess.run(
        ["git", *configured, *step],
        cwd=root,
        env=environment,
        input=os.fsencode(given),
        capture_output=True,
        check=False,
    )
    if done.returncode != 0:
        detail = done.stderr.decode("utf-8", errors="replace").strip().splitlines()
        raise BaseUnreadable(
            f"the files of {commit} cannot be copied" + (f": {detail[-1]}" if detail else "")
        )
    return os.fsdecode(done.stdout)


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
