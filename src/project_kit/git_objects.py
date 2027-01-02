"""Git's objects read with nothing of the repository's own shaping the reading.

A command that judges a repository an agent wrote in cannot ask git there: the
repository's configuration, hooks, index, replacements and grafts are the agent's to
change, and each bends what git answers. So this module reads the objects through a
repository of its own, an empty one made for the reading, which only borrows the other's
object folder. The person's own git configuration is left out too.

- `ObjectReader` answers for commits and trees: whether a commit is held, what its tree
  holds, whether one descends from another, and the id a file would have.
- `write` puts files of a tree on disk as the raw bytes git keeps, with no filter and no
  attribute applied.

Whoever reads a repository an agent wrote checks first that it borrows no objects from
elsewhere (`objects/info/alternates`), and that its object folder holds plain files alone,
since git would follow a link there. What its trees name is checked here: git lists an entry
as it was written, so one may be called `..`, or hold a whole path.
"""

from __future__ import annotations

import contextlib
import os
import stat
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from project_kit.agent_confinement import names_git

#: How long one reading may take.
TIMEOUT_SECONDS = 300

#: The modes of a tree's entries.
LINK = "120000"
EXECUTABLE = "100755"
SUBMODULE = "160000"


class Unreadable(Exception):
    """Git could not answer. The message says what was asked and why it failed."""


@dataclass(frozen=True)
class TreeEntry:
    """One file of a commit's tree: its mode, and its content's id."""

    mode: str
    id: str


class ObjectReader:
    """Git's answers on the objects in the folder `objects`, read through a repository of
    its own made at `scratch`, a path that does not exist yet. Raises `Unreadable`."""

    def __init__(self, objects: Path, scratch: Path) -> None:
        self._scratch = scratch
        self._env = {
            name: value for name, value in os.environ.items() if not name.startswith("GIT_")
        }
        self._env.update(
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_ATTR_NOSYSTEM="1",
            GIT_NO_REPLACE_OBJECTS="1",
            GIT_NO_LAZY_FETCH="1",
            GIT_TERMINAL_PROMPT="0",
        )
        self._run("init", "--quiet", "--bare", "--template=", str(scratch))
        self._env.update(GIT_DIR=str(scratch), GIT_OBJECT_DIRECTORY=str(objects))

    def _run(
        self, *args: str, given: bytes = b"", accepted: Sequence[int] = (0,)
    ) -> subprocess.CompletedProcess[bytes]:
        try:
            done = subprocess.run(
                ["git", "-c", f"core.excludesFile={os.devnull}", *args],
                cwd=self._scratch if self._scratch.is_dir() else self._scratch.parent,
                env=self._env,
                input=given,
                capture_output=True,
                timeout=TIMEOUT_SECONDS,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise Unreadable(f"git {args[0]} gave no answer: {exc}") from exc
        if done.returncode not in accepted:
            said = done.stderr.decode("utf-8", errors="replace").strip().splitlines()
            raise Unreadable(
                f"git {args[0]} exited {done.returncode}" + (f": {said[-1]}" if said else "")
            )
        return done

    def holds(self, commit: str) -> bool:
        """Whether the objects hold the commit `commit`."""
        asked = ("cat-file", "-e", f"{commit}^{{commit}}")
        return self._run(*asked, accepted=(0, 1, 128)).returncode == 0

    def descends(self, commit: str, ancestor: str) -> bool:
        """Whether `commit` is `ancestor`, or descends from it."""
        asked = ("merge-base", "--is-ancestor", ancestor, commit)
        return self._run(*asked, accepted=(0, 1)).returncode == 0

    def tree(self, commit: str, *under: str) -> dict[str, TreeEntry]:
        """Every file of `commit`'s tree, by its path, or only those `under` the named
        paths. A path git keeps in no readable encoding keeps its bytes, as Python's file
        calls do. Raises for a tree with a path that leads out of the folder it would be
        written in, or into git's own."""
        listed = self._run("ls-tree", "-r", "-z", "--full-tree", commit, "--", *under).stdout
        entries: dict[str, TreeEntry] = {}
        for line in listed.split(b"\0"):
            if line:
                about, _, path = line.partition(b"\t")
                mode, _, object_id = about.decode("ascii").split(" ")
                entries[_checked(os.fsdecode(path))] = TreeEntry(mode, object_id)
        return entries

    def write(
        self,
        entries: Mapping[str, TreeEntry],
        folder: Path,
        wanted: Callable[[str], bool] = lambda _path: True,
    ) -> None:
        """Write each of `entries`, as `tree` gave them, whose path is `wanted` below
        `folder`, as the raw bytes git keeps. A link is made as a link, nothing is written
        through one, and a submodule leaves nothing."""
        chosen = [
            (path, entry)
            for path, entry in entries.items()
            if entry.mode != SUBMODULE and wanted(path)
        ]
        asked = "".join(f"{entry.id}\n" for _, entry in chosen).encode("ascii")
        answered = self._run("cat-file", "--batch", given=asked).stdout
        at = 0
        for path, entry in chosen:
            end = answered.index(b"\n", at)
            header = answered[at:end].split(b" ")
            if len(header) != 3 or header[1] != b"blob":
                raise Unreadable(f"git holds no content for {path!r}")
            size = int(header[2])
            content = answered[end + 1 : end + 1 + size]
            at = end + 1 + size + 1
            self._place(folder, path, entry, content)

    @staticmethod
    def _place(folder: Path, path: str, entry: TreeEntry, content: bytes) -> None:
        *parents, name = path.split("/")
        for part in parents:
            folder /= part
            with contextlib.suppress(FileExistsError):
                folder.mkdir()
            if not stat.S_ISDIR(os.lstat(folder).st_mode):
                raise Unreadable(f"the tree holds {path!r} under what is no folder")
        target = folder / name
        if entry.mode == LINK:
            target.symlink_to(os.fsdecode(content))
            return
        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW
        with os.fdopen(os.open(target, flags, 0o666), "wb") as stream:
            stream.write(content)
        if entry.mode == EXECUTABLE:
            target.chmod(0o755)

    def id_as_committed(self, rules: Path, path: str, content: bytes) -> str:
        """The id `content` would have, were it committed at `path` under the attributes
        the `.gitattributes` files in the folder `rules` give it."""
        asked = ("--work-tree", str(rules), "hash-object", "--stdin", "--path", path)
        return self._run(*asked, given=content).stdout.decode("ascii").strip()

    def ignored_by(self, rules: Path, paths: Sequence[str]) -> dict[str, str]:
        """Each of `paths` that the `.gitignore` files in the folder `rules` have git
        ignore, with the rule that covers it, as `<file>:<line>: <pattern>`."""
        if not paths:
            return {}
        given = b"".join(os.fsencode(path) + b"\0" for path in paths)
        asked = ("--work-tree", str(rules), "check-ignore", "-v", "-z", "--no-index", "--stdin")
        fields = self._run(*asked, given=given, accepted=(0, 1)).stdout.split(b"\0")
        found: dict[str, str] = {}
        for start in range(0, len(fields) - 3, 4):
            source, line, pattern, path = (
                part.decode("utf-8", errors="surrogateescape") for part in fields[start : start + 4]
            )
            if not pattern.startswith("!"):
                found[path] = f"{source}:{line}: {pattern}"
        return found


def _checked(path: str) -> str:
    """`path`, as a tree names it, where it stays inside the folder the tree is written in.
    Raises `Unreadable`."""
    if any(part in ("", ".", "..") or names_git(part) for part in path.split("/")):
        raise Unreadable(f"a tree holds the path {path!r}, which leads out of its folder")
    return path
