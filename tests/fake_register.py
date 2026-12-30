"""A clone whose register of runs a test reads and writes, and the backbone that answers it
(`_lib/register` of project-management; ADR-100 points 5 to 8, ADR-106, ADR-125).

:class:`Backbone` stands for `pkit`: it names each process by its id, says of each name
what the test set, and gives a boot, a session and the default branch, at a commit the
test's own git reads. A name it was given no state for runs.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

BOOT = "test-boot:1"
TIP = "c0ffee"


@dataclass
class Backbone:
    """`pkit`'s answers on sessions and processes, each a field a test sets. ``states`` is
    by process id; an id in ``nameless`` gets no name; ``boot`` None cannot be read."""

    states: dict[int, str] = field(default_factory=dict[int, str])
    nameless: set[int] = field(default_factory=set[int])
    all_nameless: bool = False
    boot: str | None = BOOT
    adapter: str | None = "a-harness"
    found: bool = False
    process: str | None = "p:7"
    process_why: str | None = None
    calls: list[tuple[str, str]] = field(default_factory=list[tuple[str, str]])

    def __call__(self, argv: list[str], **options: Any) -> subprocess.CompletedProcess[str]:
        words = (argv[1], argv[2])
        self.calls.append(words)
        request = json.loads(options["input"]) if options.get("input") else {}
        answers = {
            ("harness", "session"): self._session,
            ("recorded-process", "boot"): self._boot,
            ("recorded-process", "name"): self._name,
            ("recorded-process", "read"): self._read,
            ("repository", "base"): self._base,
        }
        document = {"schema_version": 1, **answers[words](request)}
        return subprocess.CompletedProcess(argv, 0, json.dumps(document), "")

    def _session(self, _request: Any) -> dict[str, Any]:
        found = self.found and self.adapter is not None
        why = "no session runs this command"
        return {
            "adapter": self.adapter,
            "found": found,
            "why": None if found else why,
            "messaging": False,
            "process": self.process if found else None,
            "process_why": self.process_why if found else None,
            "address": None,
            "address_why": None,
            "replies": [],
        }

    def _base(self, _request: Any) -> dict[str, Any]:
        found = {"ref": "origin/main", "resolved": "remote", "problem": None}
        branch = {**found, "name": "main", "source": "default", "commit": TIP, "unborn": False}
        return {"default_branch": branch, "base": {**found, "tip": TIP, "fork": TIP}}

    def _boot(self, _request: Any) -> dict[str, Any]:
        return {"boot": self.boot, "why": None if self.boot else "it does not read"}

    def _name(self, request: Any) -> dict[str, Any]:
        names: list[dict[str, Any]] = []
        for pid in request["ids"]:
            none = self.all_nameless or pid in self.nameless
            names.append(
                {
                    "id": pid,
                    "name": None if none else f"p:{pid}",
                    "why": "no name here" if none else None,
                }
            )
        return {"names": names}

    def _read(self, request: Any) -> dict[str, Any]:
        answers: list[dict[str, Any]] = []
        for name in request["names"]:
            state = self.states.get(int(name.removeprefix("p:")), "running")
            answers.append({"name": name, "state": state, "by": None, "why": f"{name} {state}"})
        return {"answers": answers}


def capability(root: Path) -> Path:
    """The capability's folder in a working tree at ``root``, made where it is missing."""
    made = root / ".pkit" / "capabilities" / "project-management"
    made.mkdir(parents=True, exist_ok=True)
    return made


def files(folder: Path) -> list[str]:
    """What lies in the register's folder, but its own lock."""
    if not folder.is_dir():
        return []
    return sorted(p.name for p in folder.iterdir() if p.name != "register-lock.json")
