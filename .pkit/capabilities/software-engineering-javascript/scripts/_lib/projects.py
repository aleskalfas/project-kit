"""Which folder's settings each file is checked under, and Biome run from that folder
([software-engineering-javascript:DEC-001-javascript-typescript-floor] point 5).

A file belongs to the nearest folder above it whose configuration stands as a root, so a
frontend in a subfolder is checked by its own settings, with the tool its own lock pins. A
configuration that says `"root": false` stands under the one above it, which Biome merges by
itself. A file that no configuration reaches is checked under the bundle's settings, from the
tree's root, and the floor's check fails it for the line it lacks.
"""

from __future__ import annotations

import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from _lib import jsonc, tools

#: The bundle's settings, which a project's configuration extends, and the settings its own
#: patterns run under.
SETTINGS = Path(__file__).resolve().parents[2] / "settings"
FLOOR = SETTINGS / "biome-floor.json"
PATTERNS = SETTINGS / "biome-patterns.json"

#: The names Biome reads a configuration from.
CONFIGURATIONS = ("biome.json", "biome.jsonc", ".biome.json", ".biome.jsonc")


@dataclass(frozen=True)
class Project:
    """A folder of the tree whose settings reach `files`: `folder` is relative to the tree,
    empty for its root, and `configured` says whether a configuration lies there."""

    folder: str
    configured: bool
    files: tuple[str, ...]


@dataclass(frozen=True)
class Biome:
    """Biome's program, run from one project's folder in the tree under check."""

    program: Path
    tree: Path
    project: Project

    @property
    def cwd(self) -> Path:
        return self.tree / self.project.folder

    def run(
        self,
        *words: str,
        files: Sequence[str] = (),
        settings: Path | None = None,
        stdin: str | None = None,
    ) -> subprocess.CompletedProcess[str]:
        """Biome's command `words` on `files`, named from the tree's root, under `settings`
        where given, else the project's or, where it has none, the bundle's."""
        chosen = settings or (None if self.project.configured else in_tree(FLOOR, self.tree))
        argv = [str(self.program), *words, "--colors=off"]
        if chosen is not None:
            argv.append(f"--config-path={chosen}")
        if files:
            argv.extend(["--", *(self.inside(f) for f in files)])
        return tools.run(argv, self.cwd, stdin)

    def inside(self, file: str) -> str:
        """`file`, named from the tree's root, as named from the project's folder."""
        return PurePosixPath(file).relative_to(self.project.folder or ".").as_posix()

    def outside(self, path: str) -> str:
        """A path Biome printed, as named from the tree's root."""
        return (PurePosixPath(self.project.folder) / path).as_posix()

    def failed(self, what: str, proc: subprocess.CompletedProcess[str]) -> tools.NoAnswer:
        """No answer, with the first thing Biome said was wrong."""
        said = [line.strip() for line in proc.stderr.splitlines()]
        wrong = next((line[1:].strip() for line in said if line.startswith("\u00d7")), None)
        first = next((line for line in said if line), "")
        where = self.project.folder or "the repository's root"
        why = wrong or first
        return tools.NoAnswer(
            f"`biome {what}` gave no answer in {where}, with exit code {proc.returncode}"
            + (f": {why}" if why else "")
        )


def in_tree(path: Path, tree: Path) -> Path:
    """`path`, a file of the bundle's, at the same path in the tree under check, as the copy
    of a commit holds it; as it is where the capability lies outside the repository."""
    try:
        return tree.resolve() / path.relative_to(Path.cwd().resolve())
    except ValueError:
        return path


def grouped(tree: Path, files: Sequence[str]) -> list[Project]:
    """The projects of `files`, in the order of their folders."""
    by_folder: dict[tuple[str, bool], list[str]] = {}
    for file in files:
        chain = above(tree, file)
        root = next((c for c in chain if _stands(tree / c)), chain[-1] if chain else None)
        key = ("", False) if root is None else (_folder(root), True)
        by_folder.setdefault(key, []).append(file)
    return [Project(folder, c, tuple(held)) for (folder, c), held in sorted(by_folder.items())]


def above(tree: Path, file: str) -> list[str]:
    """The configurations in the folders above `file`, the nearest first."""
    return [
        (folder / name).as_posix()
        for folder in PurePosixPath(file).parents
        for name in CONFIGURATIONS
        if (tree / folder / name).is_file()
    ]


def read(configuration: Path) -> Mapping[str, Any]:
    """What the configuration's own text holds, or nothing where it cannot be read, which
    Biome itself then reports."""
    try:
        return jsonc.read(configuration)
    except (OSError, ValueError):
        return {}


def _stands(configuration: Path) -> bool:
    return read(configuration).get("root") is not False


def _folder(configuration: str) -> str:
    folder = PurePosixPath(configuration).parent.as_posix()
    return "" if folder == "." else folder
