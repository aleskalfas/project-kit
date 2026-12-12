"""The world product-development's command tests run in: a project where the capability and the
evidence capability's schemas are installed, the commands run through their parsers on a day the
test names, with a person at a terminal or not, and every `pkit` call of the capability's answered
by the in-process `pkit`, so each write is held to the backbone's data validation as a real run
holds it."""

from __future__ import annotations

import io
import shutil
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.in_process import CAPABILITIES, load, route_pkit

CAPABILITY = CAPABILITIES / "product-development"

#: The folder the files go in until another is recorded, and the capability's configuration.
LOCATION = "product-development"
CONFIG = ".pkit/capabilities/product-development/project/config.yaml"
PRINCIPLES = f"{LOCATION}/principles"
EVIDENCE = f"{PRINCIPLES}/evidence.yaml"
NUMBERING = f"{LOCATION}/numbering.yaml"

#: The person git names, and the day the commands act on.
PERSON = "A. Person"
DAY = date(2026, 12, 11)

#: The `_lib` modules the tests read, loaded with the commands so they share them.
LIB_NAMES = ("acting", "backbone", "ids", "writes")

#: The commands, by their scripts' names.
COMMANDS = (
    "edit_factor",
    "edit_principle",
    "edit_quality",
    "judge_study",
    "new_factor",
    "new_principle",
    "new_product",
    "new_quality",
    "set_location",
    "show",
    "state_experience",
    "status",
)

_LOADED = load("product-development", *LIB_NAMES, *(f"{name}.py" for name in COMMANDS))
LIB: dict[str, ModuleType] = dict(zip(LIB_NAMES, _LOADED[: len(LIB_NAMES)], strict=True))
SCRIPT: dict[str, ModuleType] = dict(zip(COMMANDS, _LOADED[len(LIB_NAMES) :], strict=True))

#: A principle's words, as the tests give them.
WORDS = (
    "--title",
    "A missed day keeps progress",
    "--statement",
    "People keep a habit going when one missed day does not wipe out what they built.",
    "--field",
    "psychology of habits",
    "--mechanism",
    "A record that survives a lapse keeps the effort made in view.",
)


def project(root: Path) -> Path:
    """A project at `root` where the capability and the evidence capability are installed, as far as
    their schemas and the manifest's entries, which the data validation binds an evidence file
    through."""
    entries = []
    for name in ("evidence", "product-development"):
        installed = root / ".pkit/capabilities" / name
        installed.mkdir(parents=True)
        shutil.copytree(CAPABILITIES / name / "schemas", installed / "schemas")
        entries.append(
            {
                "kind": "capability",
                "name": name,
                "manifest": f".pkit/capabilities/{name}/project/manifest.yaml",
            }
        )
    write(root, ".pkit/manifest.yaml", {"schema_version": 1, "components": entries})
    (root / ".pkit/decisions").mkdir()
    return root


def read(root: Path, rel: str) -> Any:
    """The file `rel`'s YAML, read safely."""
    return YAML(typ="safe").load((root / rel).read_text(encoding="utf-8"))


def write(root: Path, rel: str, data: Any) -> None:
    """Write `data` as the YAML file `rel`, as a person editing by hand might."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as out:
        YAML().dump(data, out)


def study(root: Path, slug: str) -> None:
    """Add a study to the principles' evidence file, as `pkit evidence add` would."""
    held = read(root, EVIDENCE)
    held["records"].append(
        {
            "id": slug,
            "source_url": f"https://example.org/{slug}",
            "fetched_at": "2026-12-01",
            "excerpt": "People who missed a day kept going when their streak was kept.",
        }
    )
    write(root, EVIDENCE, held)


@dataclass
class Run:
    """A command's run: its exit code, what it printed, and each question it asked."""

    code: int
    out: str
    err: str
    asked: list[str] = field(default_factory=list)


@dataclass
class World:
    """A project, and the in-process `pkit` every call of the capability's goes to."""

    root: Path
    pkit: Any

    def run(
        self,
        command: str,
        *argv: str,
        terminal: bool = False,
        answers: Sequence[bool] = (),
        who: str | None = PERSON,
        on: date = DAY,
    ) -> Run:
        """Run the command `command` with `argv`, a person at the terminal answering `answers` in
        turn where `terminal`."""
        left = list(answers)
        asked: list[str] = []

        def ask(question: str) -> bool:
            asked.append(question)
            return left.pop(0)

        ctx = LIB["acting"].Context(
            root=self.root,
            on=on,
            terminal=terminal,
            ask=ask,
            out=io.StringIO(),
            err=io.StringIO(),
            whom=lambda: who,
        )
        script = SCRIPT[command]
        code = LIB["acting"].invoke(script.parser(), script.run, argv, ctx)
        return Run(code, ctx.out.getvalue(), ctx.err.getvalue(), asked)

    def read(self, rel: str) -> Any:
        return read(self.root, rel)

    def first_principle(self, origin: str = "habits-lab") -> str:
        """Start the first principle, and return its id."""
        done = self.run("new_principle", *WORDS, "--origin", origin)
        assert done.code == 0, done.err
        return f"{origin}--pri-001"


def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A fresh project, with no location recorded and no file of the capability's yet."""
    root = project(tmp_path / "repo")
    return World(root, route_pkit(monkeypatch, LIB["backbone"]))
