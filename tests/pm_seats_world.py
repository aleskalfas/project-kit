"""A project whose topology declares seats, and clones that hold them, for the tests of
project-management's seats and their pace.

A test puts together what a command reads:

- :func:`branch_git`, a git whose default branch holds the topology, the members and the
  project configuration, which gives the ceiling
- :func:`seat_issues`, an in-memory GitHub that holds the state issue of every seat
- :func:`backbone`, the backbone's answer on where the default branch stands
- :func:`clone_root`, the capability's folder in a clone of its own

:func:`set_pace` sets or clears a worker's pace through `set-pace` itself, and
:func:`script` loads any command of the capability. No test reaches git or GitHub.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from tests.pm_state_issue_fakes import FakeRepo

SCRIPTS = (
    Path(__file__).resolve().parents[1]
    / ".pkit"
    / "capabilities"
    / "project-management"
    / "scripts"
)
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from _lib import audit_log, provenance  # noqa: E402
from _lib import state_issues as si  # noqa: E402

VERSIONS = provenance.Versions(tree="1.2.3", capability="0.9.0", cli="1.2.3")
TIP = "c0ffee"
_PROJECT = ".pkit/capabilities/project-management/project"
TOPOLOGY_REL = f"{_PROJECT}/topology.yaml"
MEMBERS_REL = f"{_PROJECT}/members.yaml"
CONFIG_REL = f"{_PROJECT}/config.yaml"

SEATS = [
    {"name": "planner", "role": "planner", "organizer": True, "state_issue": 11},
    {"name": "worker-1", "role": "worker", "state_issue": 12},
    {"name": "worker-2", "role": "worker", "state_issue": 13},
    {
        "name": "tester",
        "role": "worker",
        "agent": "test-writer",
        "scope": {"types": ["test"]},
        "state_issue": 14,
    },
    {"name": "old", "role": "worker", "retired": True, "state_issue": 15},
]
#: The seats, with worker-1 directed by the planner's seat.
DIRECTED = [dict(seat) for seat in SEATS]
DIRECTED[1]["directed_by"] = "planner"


def script(file: str) -> Any:
    """The capability's command in ``file``, loaded as a module of its own."""
    name = "pm_" + file.removesuffix(".py").replace("-", "_") + "_under_test"
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / file)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


#: The command :func:`set_pace` runs.
SET = script("set-pace.py")

#: The person whose account a clone works under, unless a test names another.
ME = SET.Identity(github_login="me", email=None, kind="user")


def clone_root(tmp_path: Path, name: str) -> Path:
    """The capability's folder in a new clone called ``name``."""
    path = tmp_path / name / ".pkit" / "capabilities" / "project-management"
    (path / "project").mkdir(parents=True)
    return path


def backbone(tip: str | None = TIP, problem: str | None = None) -> Any:
    """A backbone that finds the default branch at ``tip``, or not, for ``problem``."""

    def run(argv: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        document = {
            "schema_version": 1,
            "default_branch": {
                "name": "main",
                "source": "default",
                "ref": "origin/main",
                "commit": tip,
                "resolved": "remote" if tip else None,
                "problem": problem,
                "unborn": False,
            },
            "base": {
                "ref": "origin/main",
                "tip": tip,
                "fork": tip,
                "resolved": "remote" if tip else None,
                "problem": problem,
            },
        }
        return subprocess.CompletedProcess(argv, 0, json.dumps(document), "")

    return run


def branch_git(
    seats: list[dict] | None = SEATS,
    members: tuple[str, ...] = ("me", "you"),
    extra: dict[str, Any] | None = None,
    *,
    config: str | None = None,
) -> Any:
    """A git whose default branch holds a topology of ``seats`` (None: no topology), with
    the top-level keys ``extra`` adds, ``members``, and the project configuration
    ``config`` (None: none)."""
    files = {MEMBERS_REL: json.dumps({"members": [{"github_login": m} for m in members]})}
    if seats is not None:
        files[TOPOLOGY_REL] = json.dumps({"schema_version": 1, "seats": seats, **(extra or {})})
    if config is not None:
        files[CONFIG_REL] = config

    def run(args: list[str]) -> subprocess.CompletedProcess[str]:
        if args[0] == "ls-tree":
            rel = args[-1]
            return subprocess.CompletedProcess(args, 0, f"{rel}\0" if rel in files else "", "")
        assert args[:2] == ["cat-file", "blob"]
        return subprocess.CompletedProcess(args, 0, files[args[2].partition(":")[2]], "")

    return run


def seat_issues(**held: tuple[str, str]) -> FakeRepo:
    """The state issues of every seat, each held by the clone ``held`` gives
    for its name (an account and a key), with dashes as underscores."""
    repo = FakeRepo()
    for seat in SEATS:
        number, name = seat["state_issue"], seat["name"]
        repo.add(
            number, si.description("seat", name, si.Fold(None), VERSIONS), title=f"Seat {name}"
        )
        repo.post(number, si.marker_comment("seat", name, VERSIONS))
        holder = held.get(name.replace("-", "_"))
        if holder is not None:
            claim_seat(repo, number, name, holder)
    return repo


def claim_seat(repo: FakeRepo, number: int, name: str, holder: tuple[str, str]) -> None:
    """Post on state issue ``number`` that ``holder`` (an account and a key) takes ``name``."""
    claim = audit_log.event(si.CLAIM, key=name, clone=holder[1], place="host:/clone")
    repo.post(number, audit_log.build(claim, versions=VERSIONS), author=holder[0])


def set_pace(root: Path, repo: FakeRepo, value: str | None = None, *, git: Any, **kw: Any) -> int:
    """Set worker-1's pace to ``value``, or clear it, from the clone ``root``."""
    asked, problem = SET.asked_for(
        value,
        clear=kw.pop("clear", False),
        clear_directing=kw.pop("clear_directing", False),
        person=kw.pop("person", False),
    )
    assert asked is not None, problem
    kw.setdefault("invoker", ME)
    kw.setdefault("yes", True)
    return SET.set_pace(
        root,
        name=kw.pop("name", "worker-1"),
        asked=asked,
        gh=repo,
        run=backbone(),
        git=git,
        versions=VERSIONS,
        **kw,
    )
