"""One commit's files, read from a copy of them, and why a commit gives no answer.

A file the copy leaves out (`_lib.left_out`), such as a page of the project's conventions
under `.claude/commands/`, is read from the commit itself.

`Unresolved` is raised by whatever reads the commit for the pages of good practice, and
carries the reason and the fix the answer shows (ADR-116 point 6).
"""

from __future__ import annotations

import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

#: The registry of what is installed.
REGISTRY = ".pkit/manifest.yaml"


class Unresolved(Exception):
    """The commit gives no answer: why, and the fix."""

    def __init__(self, why: str, fix: str) -> None:
        super().__init__(why)
        self.why = why
        self.fix = fix


@dataclass
class CommitTree:
    """The files of `commit`, a commit of the repository at `root`: `folder` holds the copy
    of them, and `files` are the paths the commit holds."""

    root: Path
    commit: str
    folder: Path
    files: Sequence[str]
    _held: frozenset[str] = field(init=False)
    _packages: dict[str, Mapping[str, Any]] | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        self._held = frozenset(self.files)

    def holds(self, path: str) -> bool:
        """Whether the commit holds a file at `path`."""
        return path in self._held

    def text(self, path: str) -> str:
        """The text of the commit's file `path`; raises `OSError` where the commit holds no
        such file, and `UnicodeDecodeError` where it is not text."""
        if not self.holds(path):
            raise FileNotFoundError(f"the commit holds no file {path}")
        file = self.folder / path
        if not file.resolve().is_relative_to(self.folder.resolve()):
            raise FileNotFoundError(f"{path} links outside the repository")
        return file.read_text(encoding="utf-8") if file.exists() else self._left_out(path)

    def _left_out(self, path: str) -> str:
        """The text of `path`, which the copy does not hold, from the commit: a link is
        followed within the commit, as reading the copy follows it."""
        asked = subprocess.run(
            ["git", "cat-file", "--batch", "--follow-symlinks"],
            cwd=self.root,
            input=f"{self.commit}:{path}\n".encode(),
            capture_output=True,
            check=False,
        )
        found, _, content = asked.stdout.partition(b"\n")
        kind_and_size = found.split()[1:]
        if len(kind_and_size) != 2 or kind_and_size[0] != b"blob":
            raise FileNotFoundError(f"the commit gives no text for {path}")
        return content[: int(kind_and_size[1])].decode("utf-8")

    def packages(self) -> Mapping[str, Mapping[str, Any]]:
        """Each installed capability's package metadata, by the capability's name."""
        if self._packages is None:
            registry = self._yaml(REGISTRY) if self.holds(REGISTRY) else {}
            self._packages = {
                str(entry["name"]): self._yaml(
                    f".pkit/capabilities/{entry['name']}/package.yaml", absent_is_empty=True
                )
                for entry in mappings(registry.get("components"))
                if entry.get("kind") == "capability" and entry.get("name")
            }
        return self._packages

    def _yaml(self, path: str, *, absent_is_empty: bool = False) -> Mapping[str, Any]:
        if absent_is_empty and not self.holds(path):
            return {}
        try:
            data = YAML(typ="safe").load(self.text(path))
        except (OSError, UnicodeDecodeError, YAMLError) as exc:
            raise Unresolved(
                f"{path} cannot be read at the commit ({' '.join(str(exc).split())})",
                f"mend {path}, as `pkit validate` reports it",
            ) from exc
        return data if isinstance(data, Mapping) else {}


def mappings(value: Any) -> list[Mapping[str, Any]]:
    """The mappings the list `value` holds, none where it is no list."""
    return [item for item in value if isinstance(item, Mapping)] if isinstance(value, list) else []
