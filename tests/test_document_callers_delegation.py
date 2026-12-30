"""project-management reads what `pkit delegation levels` answers for a change as ADR-097
point 3 says (ADR-097 point 7). The contract is the one
`tests/test_backbone_documents_delegation.py` pins, and `tests/caller_contracts.py`
varies each document against it."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.backbone_documents import JSON_OPTION, document_of, invoke
from tests.caller_contracts import Caller, check, raises
from tests.delegation_project import LAND, project
from tests.in_process import load
from tests.test_backbone_documents_delegation import LEVELS

(delegation_levels,) = load("project-management", "delegation_levels")


def _no_document(argv: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
    """`git` that holds every commit whole, and a `pkit` that prints no document."""
    if argv[0] == "git":
        return subprocess.CompletedProcess(argv, 0, "false\n", "")
    return subprocess.CompletedProcess(argv, 2, "", "Error: No such command 'delegation'.\n")


CALLER = Caller(
    name="project-management's reading of `pkit delegation levels --json` for a change",
    contract=LEVELS,
    read=delegation_levels.levels_of,
    untold=raises(delegation_levels.NoAnswer),
    nothing=lambda: delegation_levels.read("main", "a" * 40, cwd=Path("."), run=_no_document),
)


def test_project_management_reads_the_setting_for_a_change_as_its_contract_says(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = project(tmp_path, LAND)
    monkeypatch.chdir(repo.root)
    repo.checkout("work", create=True)
    moved = {"src/payments/pay.py": None, "src/pay.py": "pay = 1\n", "notes/one.md": "# Two\n"}
    repo.commit("a move", moved)

    def levels(*args: str) -> dict[str, Any]:
        return document_of(invoke("delegation", "levels", *args, JSON_OPTION))

    check(CALLER, levels("--base", "main", "--head", "work"))
    check(CALLER, levels("--base", "main", "--head", "work", "--lower", "ask"))
    with pytest.raises(delegation_levels.NoAnswer, match="nowhere"):
        delegation_levels.levels_of(levels("--base", "main", "--head", "nowhere"))


def test_project_management_knows_each_reason_the_contract_names() -> None:
    known = delegation_levels._OF_THE_SETTING | delegation_levels._OF_THE_CHANGE
    assert known == LEVELS.sets["change.reasons[].reason"]
    assert set(delegation_levels.LEVELS) == LEVELS.sets["setting.level"]
