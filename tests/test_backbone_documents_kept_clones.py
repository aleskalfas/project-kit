"""The documents of the calls about a working run's kept clone hold their contracts
(ADR-097 point 7, ADR-134): whether a run can start, a build's checks run in the clone,
and what the backbone keeps of a Task's runs.

Each call is made once where it finds nothing, inside a run or in a project with no kept
clone. What that does not reach is built by the function the command prints through.
`tests/test_backbone_documents.py` gathers the contracts here into its ratchet, and the
run's own document is pinned in `tests/test_backbone_documents_components.py`.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

import pytest

from project_kit import agent_runs, build_checks, kept_runs, run_records
from project_kit.agent_confinement import BREACH, CLEAN, NOT_RUN
from project_kit.kept_clone_check import Baseline, CloneCheck, IgnoredFolder
from tests.adopter_repo import MakeAdopterRepo
from tests.backbone_documents import JSON_OPTION, document_of, invoke
from tests.document_contracts import Contract, Form, check

_HEAD = "a" * 40
_ASKED = (
    "critic",
    "--rules-of",
    "project-management:build-task",
    "--default-head",
    _HEAD,
    "--tracker-host",
    "github.com",
)

#: What the check of a kept clone prints beside its verdict and its changes.
CLONE_CHECK_KEYS = {
    "head": "str|null",
    "ignored": "list",
    "ignored[]": "object",
    "ignored[].folder": "str",
    "ignored[].files": "int",
    "ignored[].by_build": "bool",
    "ignored_more": "int",
}
_VERDICTS = frozenset({"clean", "breach", "not-run"})


def every_clone_check() -> CloneCheck:
    """A check of a kept clone with all its parts."""
    return CloneCheck(BREACH, ("a file changed",), _HEAD, (IgnoredFolder("src", 2, True),), 1)


# --- `pkit agents can-start --json` -----------------------------------------------------------

CAN_START = Contract(
    name="pkit agents can-start --json",
    version=1,
    forms={
        "answer": Form(
            keys={
                "schema_version": "int",
                "can_start": "bool",
                "causes": "list",
                "causes[]": "str",
            }
        )
    },
)


def test_the_can_start_document_holds_its_contract(
    make_adopter_repo: MakeAdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_adopter_repo()
    monkeypatch.setenv(agent_runs.MARKER_ENV, "1")
    refused = document_of(invoke("agents", "can-start", *_ASKED, JSON_OPTION))
    assert refused["can_start"] is False and refused["causes"]
    check(CAN_START, {"answer": [refused]})


# --- `pkit agents check-build --json` ---------------------------------------------------------

CHECK_BUILD = Contract(
    name="pkit agents check-build --json",
    version=1,
    forms={
        "answer": Form(
            keys={
                "schema_version": "int",
                "ending": "str",
                "reason": "str",
                "causes": "list",
                "causes[]": "str",
                "checks": "list",
                "checks[]": "object",
                "checks[].name": "str",
                "checks[].ending": "str",
                "checks[].exit_code": "int|null",
                "checks[].output": "str",
                "checks[].reason": "str",
                "check": "object",
                "check.verdict": "str",
                "check.changes": "list",
                "check.changes[]": "str",
                **{f"check.{key}": kinds for key, kinds in CLONE_CHECK_KEYS.items()},
            }
        )
    },
    sets={
        "ending": frozenset({"finished", "refused", "cannot-run"}),
        "checks[].ending": frozenset({"passed", "failed", "timed-out", "did-not-run"}),
        "check.verdict": _VERDICTS,
    },
)


def test_the_build_checks_document_holds_its_contract(
    make_adopter_repo: MakeAdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_adopter_repo()
    monkeypatch.setenv(agent_runs.MARKER_ENV, "1")
    refused = document_of(invoke("agents", "check-build", "412", JSON_OPTION))
    whole = build_checks.ChecksRun(
        agent_runs.FINISHED,
        causes=("a prerequisite is missing",),
        checks=tuple(
            {"name": "unit", "ending": ending, "exit_code": code, "output": "", "reason": ""}
            for ending, code in (("passed", 0), ("did-not-run", None))
        ),
        check=every_clone_check(),
    )
    check(
        CHECK_BUILD,
        {"answer": [refused, whole.as_json()]},
        enumerations={
            "ending": (agent_runs.FINISHED, agent_runs.REFUSED, build_checks.CANNOT_RUN),
            "checks[].ending": build_checks.CHECK_ENDINGS,
            "check.verdict": (CLEAN, BREACH, NOT_RUN),
        },
    )


# --- `pkit agents kept-run` -------------------------------------------------------------------

KEPT_RUN = Contract(
    name="pkit agents kept-run",
    version=1,
    forms={
        "answer": Form(
            keys={
                "schema_version": "int",
                "ending": "str",
                "reason": "str",
                "nothing_left": "bool|null",
                "run": "object|null",
                "run.run_id": "str",
                "run.caller_clone": "str",
                "run.task": "str",
                "run.clone": "str",
                "run.branch": "str",
                "run.commit": "str",
                "run.default_head": "str",
                "run.agent": "str",
                "run.rules_of": "str",
                "run.hosts": "list",
                "run.hosts[]": "str",
                "run.tracker_host": "str",
                "run.caller": "str|null",
                "run.session_id": "str|null",
                "run.verdict": "str|null",
                "run.head": "str|null",
                "run.built": "str|null",
                "run.last_word": "bool",
            }
        )
    },
    sets={
        "ending": frozenset({"done", "none-found", "unreadable", "caller-lives", "not-taken"}),
        "run.verdict": _VERDICTS,
    },
)


def test_the_kept_run_document_holds_its_contract(
    make_adopter_repo: MakeAdopterRepo, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = make_adopter_repo()
    root = tmp_path / "runs"
    root.mkdir(mode=0o700)
    clone = tmp_path / "clone"
    clone.mkdir()  # a record lives while the clone it names exists
    monkeypatch.setattr(kept_runs.agent_confinement, "run_root", lambda _project: root)
    nothing = document_of(invoke("agents", "kept-run", "412"))
    folder = run_records.new_folder(root, repo.root, "412")
    record = run_records.Record(
        run_id=folder.name,
        caller_clone=str(repo.root.resolve()),
        task="412",
        clone=str(clone),
        branch="feat/412-a-task",
        commit=_HEAD,
        default_head=_HEAD,
        agent="critic",
        rules_of="project-management:build-task",
        hosts=("pypi.org",),
        tracker_host="github.com",
        baseline=Baseline({}, {}),
        verdict=CLEAN,
        head=_HEAD,
    )
    run_records.keep(root, record)
    told = document_of(invoke("agents", "kept-run", "412", "--word", "built"))
    assert (nothing["ending"], told["ending"]) == ("none-found", "done")
    check(
        KEPT_RUN,
        {"answer": [nothing, told, {**told, "nothing_left": True}]},
        enumerations={
            "ending": (
                kept_runs.DONE,
                kept_runs.NONE_FOUND,
                kept_runs.UNREADABLE,
                kept_runs.CALLER_LIVES,
                kept_runs.NOT_TAKEN,
            ),
            "run.verdict": (CLEAN, BREACH, NOT_RUN),
        },
    )


#: The contracts of each call about a kept clone, by the command's words.
CONTRACTS: Mapping[str, tuple[Contract, ...]] = {
    "agents can-start": (CAN_START,),
    "agents check-build": (CHECK_BUILD,),
    "agents kept-run": (KEPT_RUN,),
}
