"""The files of one tree git holds, read from its objects, for a sign that compares two
([project-management:DEC-109-merges-on-the-setting] point 5).

What cannot be read raises `Unread`, never reads as absent: a sign nobody could read
keeps the merge with a person.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Mapping
from functools import cached_property
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

TIMEOUT = 60
_LINK = "120000"

#: Who and when a commit made for a reading names: nobody, and one moment, so that one
#: tree always gives the same commit.
_NOBODY = {
    f"GIT_{role}_{what}": value
    for role in ("AUTHOR", "COMMITTER")
    for what, value in (("NAME", "pkit"), ("EMAIL", "pkit@localhost"), ("DATE", "@0 +0000"))
}


class Unread(Exception):
    """A file or a tree cannot be read, and the message says why."""


class TreeState:
    """The tree `tree`, a commit's or a tree's id, in the repository at `root`. `name`
    is what a sentence calls it."""

    def __init__(self, root: Path, tree: str, name: str) -> None:
        self.root = root
        self._tree = tree
        self.name = name

    @cached_property
    def files(self) -> Mapping[str, tuple[str, str]]:
        """Each path of the tree, with its mode and its object's id."""
        listed = self._git("ls-tree", "-r", "-z", "--full-tree", self._tree)
        found: dict[str, tuple[str, str]] = {}
        for record in listed.decode("utf-8", "surrogateescape").split("\0"):
            if record:
                entry, path = record.split("\t", 1)
                mode, _kind, oid = entry.split(" ")
                found[path] = (mode, oid)
        return found

    def commit(self) -> str:
        """A commit that holds this tree, on no branch, for a command that reads only
        commits."""
        tree = f"{self._tree}^{{tree}}"
        made = self._git("commit-tree", "--no-gpg-sign", "-m", self.name, tree)
        return made.decode("ascii").strip()

    def text(self, path: str) -> str | None:
        """The file's text, None where the tree holds no such file."""
        if path not in self.files:
            return None
        mode, oid = self.files[path]
        if mode == _LINK:
            raise Unread(f"{path} is a link, at {self.name}")
        try:
            return self._git("cat-file", "blob", oid).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise Unread(f"{path} is not UTF-8 text, at {self.name}") from exc

    def yaml(self, path: str) -> Any:
        """What the YAML file holds, None where the tree holds no such file."""
        text = self.text(path)
        if text is None:
            return None
        try:
            return YAML(typ="safe").load(text)
        except (YAMLError, ValueError, TypeError, KeyError, RecursionError) as exc:
            # The library lets the others through for a value it cannot build.
            raise Unread(f"{path} does not parse as YAML, at {self.name}") from exc

    def mapping(self, path: str) -> Mapping[Any, Any]:
        """The mapping the YAML file holds, empty where there is no file or it is empty."""
        found = self.yaml(path)
        if found is None:
            return {}
        if not isinstance(found, Mapping):
            raise Unread(f"{path} holds no mapping, at {self.name}")
        return found

    def _git(self, *args: str) -> bytes:
        try:
            done = subprocess.run(
                ["git", *args],
                cwd=self.root,
                env={**os.environ, **_NOBODY},
                capture_output=True,
                check=False,
                timeout=TIMEOUT,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise Unread(f"git could not read {self.name}: {exc}") from exc
        if done.returncode != 0:
            said = done.stderr.decode("utf-8", "replace").strip().splitlines()
            raise Unread(f"git could not read {self.name}" + (f": {said[-1]}" if said else ""))
        return done.stdout


def written(value: Any) -> str:
    """One text for each value a YAML file can hold, whatever the order of its keys, so
    that `1` and `true`, which Python takes for equal, are two."""
    try:
        return json.dumps(_plain(value), sort_keys=True, default=str)
    except (ValueError, RecursionError) as exc:
        raise Unread("a value that holds itself cannot be compared") from exc


def _plain(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {f"{type(key).__name__}:{key}": _plain(inner) for key, inner in value.items()}
    if isinstance(value, list):
        return [_plain(inner) for inner in value]
    return value
