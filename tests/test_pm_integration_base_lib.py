"""Tests for `_lib.integration_base`: the base of a pull request for an issue that
names an integration branch (DEC-013's `pr_target_rule`, DEC-103 point 5).

`test_pm_open_pr.py` drives the check through `open-pr`; these pin the finding,
the refusal lines and the audit sentence a command builds from it.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts"


@pytest.fixture(scope="module", autouse=True)
def _scripts_on_path():
    sys.path.insert(0, str(SCRIPTS))
    yield
    sys.path.remove(str(SCRIPTS))


@pytest.fixture(scope="module")
def ib(_scripts_on_path):
    from _lib import integration_base

    return integration_base


def _records(**bodies: str) -> dict[int, dict[str, str]]:
    return {int(key.removeprefix("n")): {"body": body} for key, body in bodies.items()}


_BIG = "Integration: integration/big\nFeature: #40\n"
_SMALL = "Integration: integration/small\nFeature: #40\n"
_PLAIN = "Feature: #40\n\n## What\nx\n"
_BAD = "Integration: integration/Big_Branch\nFeature: #40\n"


def test_an_issue_naming_its_base_is_not_off_branch(ib) -> None:
    assert ib.off_branch(_records(n42=_BIG), "integration/big") == []


def test_each_issue_naming_another_branch_than_the_base_is_off_branch(ib) -> None:
    records = _records(n42=_BIG, n43=_SMALL, n44=_PLAIN)
    assert ib.off_branch(records, "integration/big") == [(43, "small")]
    assert ib.off_branch(records, "main") == [(42, "big"), (43, "small")]


def test_an_issue_without_a_marker_or_a_body_is_never_off_branch(ib) -> None:
    assert ib.off_branch({42: {"body": None}, 43: {}, 44: {"body": _PLAIN}}, "main") == []


def test_a_marker_naming_no_branch_is_unreadable_with_its_line(ib) -> None:
    records = _records(n42=_BIG, n43=_BAD, n44=_PLAIN)
    assert ib.unreadable(records) == [(43, "Integration: integration/Big_Branch")]


def test_a_malformed_marker_is_not_taken_for_a_branch(ib) -> None:
    assert ib.off_branch(_records(n42=_BAD), "main") == []


def test_the_unreadable_refusal_names_the_command_each_issue_and_no_bypass(ib) -> None:
    lines = ib.unreadable_refusal("open-pr", [(43, "Integration: integration/Big_Branch")])
    assert lines[0].startswith("[refused] open-pr: a closing issue's `Integration:` marker")
    assert "  - #43 starts with `Integration: integration/Big_Branch`" in lines
    assert "run open-pr again; --bypass does not open it." in lines[-1]


def test_the_off_branch_refusal_names_the_base_each_issue_and_the_bypass(ib) -> None:
    lines = ib.off_branch_refusal("open-pr", [(42, "big"), (43, "small")], "main")
    assert lines[0].startswith("[refused] open-pr: a pull request to `main` for an issue")
    assert lines[1:3] == [
        "  - #42 carries `Integration: integration/big`, so its pull request opens against "
        "`integration/big`",
        "  - #43 carries `Integration: integration/small`, so its pull request opens against "
        "`integration/small`",
    ]
    assert '--bypass "<reason>"' in lines[-1]


def test_the_audit_act_names_the_branch_the_base_and_the_marker(ib) -> None:
    act = ib.audit_act(42, "big", branch="feat/42-x", base="main")
    assert "from `feat/42-x` for #42" in act
    assert "opens against `main`, not `integration/big`" in act
    assert "#42 carries `Integration: integration/big`" in act
