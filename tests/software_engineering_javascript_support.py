"""What the tests of software-engineering-javascript's bundle share: Biome as the lock in
`tests/javascript_tools` pins it, and a folder of scripts and styles checked by the bundle's
command, in this process."""

from __future__ import annotations

import json
import os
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

#: The packages the tests run Biome from.
MODULES = REPO_ROOT / "tests" / "javascript_tools" / "node_modules"

#: Biome's rules on what a snippet leaves unused, which no test here is about.
UNUSED = "correctness/noUnused"


def need_biome() -> None:
    """Skip the test where Biome is not installed, with how to install it; in CI, whose
    workflow installs it, fail."""
    if (MODULES / "@biomejs" / "biome").is_dir():
        return
    why = "Biome is not installed: run `npm ci --ignore-scripts` in tests/javascript_tools"
    if os.environ.get("CI"):
        pytest.fail(why)
    pytest.skip(why)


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

    def ask(self, *files: str, ask: str | None = None) -> tuple[int, dict[str, Any], str]:
        """The command's exit code, its document and its standard error, on `files`."""
        document: dict[str, Any] = {
            "side": "head",
            "tree": str(self.root),
            "checkouts": [str(self.root)],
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
        message, less what the snippets leave unused and unformatted."""
        self.write(files)
        return [
            (f["rule"], f["line"], f["message"])
            for f in self.answer(*files)["findings"]
            if f["rule"] != "format" and not f["rule"].startswith(UNUSED)
        ]

    def rules(self, name: str, text: str) -> list[str]:
        """The rules of what the command finds in one file."""
        return sorted(rule for rule, _, _ in self.found({name: text}))
