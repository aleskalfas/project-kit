"""The documents `pkit delegation levels`, `words` and `move-plan` print hold their
contracts (ADR-097 point 7; ADR-126). `tests/test_backbone_documents.py` gathers the
contracts here into its ratchet."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from project_kit.delegation import levels, move, signs
from project_kit.delegation.setting import Level, Stops
from tests.adopter_repo import GitRepo
from tests.backbone_documents import JSON_OPTION, document_of, invoke
from tests.delegation_project import CONFIG, LAND, project
from tests.document_contracts import Contract, Form, check

_ROLE = Form(keys={"name": "str", "fills": "bool", "why": "str|null"})
_SIGN = Form(keys={"sign": "str", "read": "bool", "says": "str", "what": "list", "what[]": "str"})
_NO_ANSWER = Form(keys={"schema_version": "int", "problem": "str"})

_SETTING = {
    "schema_version": "int",
    "problem": "null",
    "default_branch": "str",
    "tip": "str|null",
    "setting": "object",
    "setting.level": "str",
    "setting.stops": "str",
    "setting.faults": "list",
    "setting.faults[]": "str",
    "setting.lowerings": "list",
    "setting.lowerings[]": "object",
    "setting.lowerings[].source": "str",
    "setting.lowerings[].checkout": "str|null",
    "setting.lowerings[].faults": "list",
    "setting.lowerings[].faults[]": "str",
    "setting.delegate": "object|null",
    "setting.merge_reviewers": "list",
    "setting.merge_reviewers[]": "object",
    "setting.merge_publishes": "bool|null",
    "setting.publishing_files": "list|null",
    "setting.publishing_files[]": "str",
}
_LEVELS = frozenset(level.word for level in Level)

LEVELS = Contract(
    name="pkit delegation levels --json",
    version=1,
    forms={
        "files": Form(
            keys={
                **_SETTING,
                "paths": "list",
                "paths[]": "object",
                "paths[].path": "str",
                "paths[].level": "str",
                "paths[].area": "str|null",
                "paths[].at_tip": "bool",
                "paths[].answers_handed_on": "bool",
                "paths[].why": "str|null",
            }
        ),
        "change": Form(
            keys={
                **_SETTING,
                "change": "object",
                "change.base": "str",
                "change.head": "str",
                "change.landing_tree": "str",
                "change.handed_on": "bool",
                "change.reasons": "list",
                "change.reasons[]": "object",
                "change.reasons[].reason": "str",
                "change.reasons[].says": "str",
                "change.files": "list",
                "change.files[]": "object",
                "change.files[].path": "str",
                "change.files[].level": "str",
                "change.files[].area": "str|null",
                "change.files[].test": "bool|null",
                "change.files[].moved_to": "str|null",
                "change.files[].own_answer": "bool",
                "change.holds": "list",
                "change.holds[]": "object",
                "change.marked": "list",
                "change.marked[]": "object",
            }
        ),
        "no answer": _NO_ANSWER,
    },
    shapes={"role": _ROLE, "sign": _SIGN},
    refs={
        "setting.delegate": "role",
        "setting.merge_reviewers[]": "role",
        "change.holds[]": "sign",
        "change.marked[]": "sign",
    },
    sets={
        "sign:sign": frozenset(
            {
                "setting-raised",
                "default-branch",
                "release",
                "consent",
                "place-lost",
                "version-target",
                "decision",
                "package",
                "agent-tool",
                "agent-writes",
                "permission",
                "harness",
            }
        ),
        "setting.level": _LEVELS,
        "paths[].level": _LEVELS,
        "change.files[].level": _LEVELS,
        "setting.stops": frozenset(stops.word for stops in Stops),
        "setting.lowerings[].source": frozenset({"checkout", "word"}),
        "change.reasons[].reason": frozenset(
            {
                "fault",
                "no-remote",
                "other-base",
                "host-tip",
                "below-land",
                "merge-reviewer",
                "merge-publishes",
                "stops-full",
                "tests",
                "packages",
                "signs",
            }
        ),
    },
)

WORDS = Contract(
    name="pkit delegation words --json",
    version=1,
    forms={
        "answer": Form(
            keys={
                "schema_version": "int",
                "problem": "null",
                "words": "list",
                "words[]": "str",
                "version": "str",
                "mark": "str|null",
                "mark_kept": "bool",
                "decides": "bool",
                "why": "str|null",
            }
        ),
        "no answer": _NO_ANSWER,
    },
)

MOVE_PLAN = Contract(
    name="pkit delegation move-plan --json",
    version=1,
    forms={
        "answer": Form(
            keys={
                "schema_version": "int",
                "report": "str",
                "path": "str",
                "action": "str",
                "says": "list",
                "says[]": "str",
                "sha256": "str|null",
                "text": "str|null",
            }
        )
    },
    sets={
        "report": frozenset({"delegation-move-plan"}),
        "action": frozenset({"move", "remove", "nothing", "by-hand", "two-names"}),
    },
)

#: The contracts of the commands this module pins, by the command's words.
CONTRACTS: Mapping[str, tuple[Contract, ...]] = {
    "delegation levels": (LEVELS,),
    "delegation words": (WORDS,),
    "delegation move-plan": (MOVE_PLAN,),
}


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> GitRepo:
    monkeypatch.delenv("CI", raising=False)
    made = project(tmp_path, LAND.replace("  tests:", "  stops: off\n  tests:"))
    monkeypatch.chdir(made.root)
    return made


def _levels(*args: str) -> dict[str, Any]:
    return document_of(invoke("delegation", "levels", *args, JSON_OPTION))


def test_the_levels_document_holds_its_contract(
    repo: GitRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = ("src/app.py", "notes/one.md", "src/payments/pay.py")
    repo.checkout("work", create=True)
    moved = {"src/payments/pay.py": None, "src/pay.py": "pay = 1\n", "notes/one.md": "# Two\n"}
    grown = {".pkit/agents/project/new.md": "---\nname: new\ntools: [Read]\n---\n"}
    repo.commit("a move, a release and a new agent", {**moved, **grown, "VERSION": "2.0.0\n"})
    of_change = ("--base", "main", "--head", "work")
    whole, change = _levels(*files), _levels(*of_change)
    repo.write({CONFIG: "delegation: {level: ask, stop: few}\n"})
    lowered = ("--lower", "ask")
    (tmp_path / "other").mkdir()
    other = project(
        tmp_path / "other",
        "delegation: {level: answer, declaration: {delegate: gone, merge-publishes: false}}\n",
    )
    documents = {
        "files": [whole, _levels(*files, *lowered), _levels(*files, "--lower", "full")],
        "change": [change, _levels(*of_change, *lowered)],
        "no answer": [_levels("--base", "main", "--head", "nowhere")],
    }
    monkeypatch.chdir(other.root)
    documents["files"].append(_levels(*files))
    other.checkout("work", create=True)
    other.commit("a change", {"src/app.py": "app = 2\n"})
    documents["change"].append(_levels(*of_change))
    other.checkout("main")
    faulty = "delegation: {level: high}\n"
    other.commit("a fault", {CONFIG: faulty})
    other.git("push", "-q", "origin", "main")
    documents["files"].append(_levels(*files))
    documents["change"].append(_levels(*of_change))
    check(
        LEVELS,
        documents,
        enumerations={
            "change.reasons[].reason": levels.REASONS,
            "sign:sign": signs.SIGNS,
            "setting.stops": [stops.word for stops in Stops],
        },
    )


def test_the_words_document_holds_its_contract(
    repo: GitRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    def shown() -> dict[str, Any]:
        return document_of(invoke("delegation", "words", JSON_OPTION))

    first, second = shown(), shown()
    monkeypatch.setenv("CI", "1")
    in_pipeline = shown()
    repo.git("update-ref", "-d", "refs/remotes/origin/main")
    check(WORDS, {"answer": [first, second, in_pipeline], "no answer": [shown()]})


def test_the_move_plan_document_holds_its_contract(repo: GitRepo) -> None:
    def planned(config: str) -> dict[str, Any]:
        repo.write({CONFIG: config})
        return document_of(invoke("delegation", "move-plan", JSON_OPTION))

    check(
        MOVE_PLAN,
        {"answer": [planned("friction: {delegate: keeper, mode: warning}\n"), planned(LAND)]},
        enumerations={
            "action": [move.MOVE, move.REMOVE, move.NOTHING, move.BY_HAND, move.TWO_NAMES]
        },
    )
