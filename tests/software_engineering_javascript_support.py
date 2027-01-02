"""What the tests of software-engineering-javascript's bundle share: Biome and TypeScript as
the lock in `tests/javascript_tools` pins them, installed as a folder of packages of the
tree's own, and a folder of scripts and styles checked by the bundle's command, in this
process."""

from __future__ import annotations

import json
import os
import shutil
import sys
from collections.abc import Mapping, Sequence
from io import StringIO
from pathlib import Path
from typing import Any, TypeVar

import pytest

from tests.in_process import load, run_main

Held = TypeVar("Held")

REPO_ROOT = Path(__file__).resolve().parent.parent
CAPABILITY = "software-engineering-javascript"
JS = REPO_ROOT / ".pkit" / "capabilities" / CAPABILITY

#: The bundle's settings, relative to an adopter's root.
FLOOR = f".pkit/capabilities/{CAPABILITY}/settings/biome-floor.json"
CHECKER_FLOOR = f".pkit/capabilities/{CAPABILITY}/settings/tsconfig-floor.json"

#: The packages the tests run Biome from.
MODULES = REPO_ROOT / "tests" / "javascript_tools" / "node_modules"

#: Biome's rules on what a snippet leaves unused, which no test here is about.
UNUSED = "correctness/noUnused"

#: TypeScript's checker, as findings name it.
TSC = "tsc"


def need_biome() -> None:
    """Skip the test where Biome is not installed, with how to install it; in CI, whose
    workflow installs it, fail."""
    _need("Biome", MODULES / "@biomejs" / "biome")


def need_typescript() -> None:
    """Skip the test where TypeScript is not installed, as `need_biome` does."""
    _need("TypeScript", MODULES / "typescript")


def _need(tool: str, package: Path) -> None:
    if package.is_dir():
        return
    why = f"{tool} is not installed: run `npm ci --ignore-scripts` in tests/javascript_tools"
    if os.environ.get("CI"):
        pytest.fail(why)
    pytest.skip(why)


def install(root: Path, folder: str = "") -> None:
    """The tests' packages installed in `folder` of the tree at `root`, as a folder of the
    tree's own, as the floor's check links them into its copies of a commit: each file a
    hard link to the tests' own, or a copy where the two lie on different file systems."""

    def link(source: str, target: str) -> None:
        try:
            os.link(source, target)
        except OSError:
            shutil.copy2(source, target)

    shutil.copytree(
        MODULES,
        root / folder / "node_modules",
        symlinks=True,
        copy_function=link,
        ignore=shutil.ignore_patterns("__pycache__"),
    )


def checker_configuration(depth: str = "", **more: Any) -> str:
    """A `tsconfig.json` that extends the bundle's settings, `depth` the `../` before their
    path, with `more` of its own."""
    return json.dumps({"extends": (depth or "./") + CHECKER_FLOOR, **more}, indent=2) + "\n"


def only(held: Sequence[Held]) -> Held:
    """The one item `held` has, asserted to be alone."""
    assert len(held) == 1, held
    return held[0]


def configuration(floor: str = str(JS / "settings" / "biome-floor.json"), **more: Any) -> str:
    """A `biome.json` that extends the bundle's settings, with `more` of its own."""
    return json.dumps({"extends": [floor], **more}, indent=2) + "\n"


class Tree:
    """A folder of the test's own, laid out as a repository that extends the bundle's
    settings at its root, with Biome among its installed packages."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.write({"biome.json": configuration()})
        self.install()

    def install(self, folder: str = "") -> None:
        """Biome installed in `folder`, as a manager that links its packages lays it out."""
        (self.root / folder).mkdir(parents=True, exist_ok=True)
        (self.root / folder / "node_modules").symlink_to(MODULES)

    def write(self, files: Mapping[str, str]) -> None:
        for name, text in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def ask(
        self, *files: str, ask: str | None = None, side: str = "head"
    ) -> tuple[int, dict[str, Any], str]:
        """The command's exit code, its document and its standard error, on `files` at
        `side`."""
        document: dict[str, Any] = {
            "side": side,
            "tree": str(self.root),
            "checkouts": [],
            "files": list(files),
            "environment": None,
        }
        if ask is not None:
            document["ask"] = ask
        (script,) = load(CAPABILITY, "check.py")
        with pytest.MonkeyPatch.context() as patched:
            patched.setattr(sys, "stdin", StringIO(json.dumps(document)))
            ran = run_main(script, cwd=self.root)
        printed = json.loads(ran.stdout) if ran.stdout.strip() else {}
        return ran.returncode, printed, ran.stderr

    def answer(self, *files: str) -> dict[str, Any]:
        """The command's full answer on `files`."""
        code, document, stderr = self.ask(*files)
        assert code == 0, stderr
        return document

    def found(self, files: Mapping[str, str]) -> list[tuple[str, int | None, str]]:
        """What the command finds in `files`, written first: each finding's rule, line and
        message, less what the snippets leave unused and unformatted, and what TypeScript's
        checker finds, which the tests of types read apart."""
        self.write(files)
        return [
            (f["rule"], f["line"], f["message"])
            for f in self.answer(*files)["findings"]
            if f["rule"] != "format" and not f["rule"].startswith(UNUSED) and f["tool"] != TSC
        ]

    def rules(self, name: str, text: str) -> list[str]:
        """The rules of what the command finds in one file."""
        return sorted(rule for rule, _, _ in self.found({name: text}))
