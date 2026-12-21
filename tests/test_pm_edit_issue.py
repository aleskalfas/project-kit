"""Tests for project-management's edit-issue script's pure logic.

Covers body computation (replace / append / file / stdin), validation
findings, structural-type inference, titles.yaml's title checks at retitling.
"""

from __future__ import annotations

import argparse
import ast
import importlib.util
import sys
from pathlib import Path

import pytest

from tests.pm_ownership_support import FakeGitHub, clone_with, use, use_for_comments

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = (
    REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts" / "edit-issue.py"
)


@pytest.fixture(scope="module")
def ei():
    module_name = "pm_edit_issue_under_test"
    spec = importlib.util.spec_from_file_location(module_name, SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def issue_types() -> dict:
    return {
        "types": {
            "epic": {
                "title_prefix": "EPIC",
                "title_case": "upper",
                "parent_issue_types": [],
                "parent_ref_optional": True,
                "parent_ref_form": "Milestone: #<N>",
            },
            "feature": {
                "title_prefix": "Feature",
                "title_case": "title",
                "parent_issue_types": ["epic"],
                "parent_ref_optional": False,
                "parent_ref_form": "EPIC: #<N>",
            },
            "task": {
                "title_prefix": "Task",
                "title_case": "title",
                "parent_issue_types": ["feature", "umbrella", "epic"],
                "parent_ref_optional": False,
                "parent_ref_form": "Feature: #<N>",
            },
        },
    }


@pytest.fixture
def titles() -> dict:
    return {
        "formats": {
            "issue-epic": {"pattern": r"^\[EPIC\] .+$"},
            "issue-feature": {"pattern": r"^\[Feature\] .+$"},
            "issue-task": {"pattern": r"^\[Task\] .+$"},
        },
    }


@pytest.fixture
def body_format() -> dict:
    return {
        "bodies": {
            "task": {
                "required_sections": [
                    {
                        "heading": "## What",
                        "severity": "[validation-severity:hard-reject]",
                    },
                    {
                        "heading": "## Acceptance criteria",
                        "severity": "[validation-severity:hard-reject]",
                    },
                    {
                        "heading": "## Doc impact",
                        "severity": "[validation-severity:hard-reject]",
                    },
                ],
            },
        },
    }


# --- body computation ------------------------------------------------


def test_compute_new_body_with_body_arg(ei) -> None:
    args = argparse.Namespace(body="replacement", body_file=None, append=None)
    assert ei._compute_new_body("old", args) == "replacement"


def test_compute_new_body_with_body_file(ei, tmp_path) -> None:
    f = tmp_path / "body.md"
    f.write_text("from file", encoding="utf-8")
    args = argparse.Namespace(body=None, body_file=f, append=None)
    assert ei._compute_new_body("old", args) == "from file"


def test_compute_new_body_append_adds_blank_line_separator(ei) -> None:
    args = argparse.Namespace(body=None, body_file=None, append="more")
    result = ei._compute_new_body("first paragraph.", args)
    assert result == "first paragraph.\n\nmore"


def test_compute_new_body_append_to_already_double_blank(ei) -> None:
    args = argparse.Namespace(body=None, body_file=None, append="more")
    result = ei._compute_new_body("first paragraph.\n\n", args)
    assert result == "first paragraph.\n\nmore"


def test_compute_new_body_append_to_empty(ei) -> None:
    args = argparse.Namespace(body=None, body_file=None, append="more")
    result = ei._compute_new_body("", args)
    assert result == "more"


def test_compute_new_body_no_args_returns_current(ei) -> None:
    args = argparse.Namespace(body=None, body_file=None, append=None)
    assert ei._compute_new_body("old", args) == "old"


def test_compute_new_body_missing_file_returns_none(ei, tmp_path) -> None:
    args = argparse.Namespace(
        body=None,
        body_file=tmp_path / "nonexistent.md",
        append=None,
    )
    assert ei._compute_new_body("old", args) is None


# --- validation ------------------------------------------------------


def test_validate_passes_for_well_formed_task(ei, issue_types, titles, body_format) -> None:
    findings = ei._validate(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    assert findings == []


def test_validate_flags_unknown_title_prefix(ei, issue_types, titles, body_format) -> None:
    findings = ei._validate(
        title="Random title",
        body="some body",
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    labels = [f.label for f in findings]
    assert "title.format" in labels


def test_validate_flags_missing_required_section(ei, issue_types, titles, body_format) -> None:
    findings = ei._validate(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body="Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x",
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    labels = [f.label for f in findings]
    assert "body.required-section" in labels


def test_validate_flags_missing_parent_ref(ei, issue_types, titles, body_format) -> None:
    findings = ei._validate(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body="## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone.",
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    labels = [f.label for f in findings]
    assert "body.parent-ref" in labels


def test_validate_accepts_a_marked_descendant(ei, issue_types, titles, body_format) -> None:
    """DEC-013 (#763) AC5: `edit-issue` must accept a marked descendant — the
    `Integration: integration/<slug>` marker sits above the parent-ref, and this
    is the originating symptom (edit-issue hard-rejected every marked Task)."""
    findings = ei._validate(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=(
            "Integration: integration/508-multi-instance-ownership\n"
            "Feature: #1\n\n"
            "## What\nx\n"
            "## Acceptance criteria\n- [ ] x\n"
            "## Doc impact\nnone."
        ),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    assert findings == []


def test_validate_flags_a_malformed_marker_precisely(ei, issue_types, titles, body_format) -> None:
    """A malformed marker hard-rejects as `body.integration-marker` — NOT the
    misleading `body.parent-ref` it would trigger by falling through (#763 AC3)."""
    findings = ei._validate(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=(
            "Integration: integration/Foo_Bar!!\n"
            "Feature: #1\n\n"
            "## What\nx\n"
            "## Acceptance criteria\n- [ ] x\n"
            "## Doc impact\nnone."
        ),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    labels = [f.label for f in findings]
    assert "body.integration-marker" in labels
    assert "body.parent-ref" not in labels


def test_validate_flags_h1_in_body(ei, issue_types, titles, body_format) -> None:
    findings = ei._validate(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=(
            "Feature: #1\n\n# forbidden h1\n"
            "## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."
        ),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    labels = [f.label for f in findings]
    assert "body.h1" in labels


def test_validate_warns_on_file_line_refs(ei, issue_types, titles, body_format) -> None:
    findings = ei._validate(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=(
            "Feature: #1\n\n"
            "## What\nsee foo/bar.py:42 for context.\n"
            "## Acceptance criteria\n- [ ] x\n"
            "## Doc impact\nnone."
        ),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    warns = [f for f in findings if f.severity == "warning"]
    assert any(f.label == "body.file-line-refs" for f in warns)


def test_validate_reads_no_h1_in_a_fenced_block(ei, issue_types, titles, body_format) -> None:
    """The body rules edit-issue shares with create-issue and validate-issue
    (#1932): a `# ` line in a fenced code block is no heading."""
    findings = ei._validate(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=(
            "Feature: #1\n\n"
            "## What\n```sh\n# a comment\n```\n"
            "## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."
        ),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    assert findings == []


def test_validate_warns_on_an_implementation_recipe(ei, issue_types, titles, body_format) -> None:
    findings = ei._validate(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=(
            "Feature: #1\n\n"
            "## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone.\n"
            "## Implementation\nstep one\n"
        ),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    assert [(f.severity, f.label) for f in findings] == [("warning", "body.implementation-recipe")]


def test_validate_epic_passes_without_parent_ref(ei, issue_types, titles, body_format) -> None:
    findings = ei._validate(
        title="[EPIC] Migrate the legacy work-tracker into Projects v2",
        body="some body",
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    parent_findings = [f for f in findings if f.label == "body.parent-ref"]
    assert parent_findings == []


def test_validate_accepts_markdown_milestone_link_form(
    ei, issue_types, titles, body_format
) -> None:
    """Per #210: `Milestone: [#N](../milestone/N)` is the new canonical form.

    edit-issue's regex previously rejected this form despite it being
    what create-issue produces (since #202). Brought into parity with
    validate-issue.py's three-regex pattern.
    """
    findings = ei._validate(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=(
            "Milestone: [#6](../milestone/6)\n\n"
            "## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."
        ),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    parent_findings = [f for f in findings if f.label.startswith("body.parent-ref")]
    assert parent_findings == [], (
        f"markdown milestone link rejected — got findings: {parent_findings}"
    )


def test_validate_warns_on_old_milestone_form(ei, issue_types, titles, body_format) -> None:
    """Old plain `Milestone: #N` form is accepted with a deprecation warning."""
    findings = ei._validate(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=("Milestone: #6\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    labels = [f.label for f in findings]
    severities = {f.label: f.severity for f in findings}
    # The old form is a warning, not a hard-reject.
    assert "body.parent-ref.milestone-old-form" in labels
    assert severities["body.parent-ref.milestone-old-form"] == "warning"
    # And no hard-reject parent-ref finding.
    assert not any(f.severity == "hard-reject" and f.label == "body.parent-ref" for f in findings)


def test_validate_still_rejects_unrelated_first_line(ei, issue_types, titles, body_format) -> None:
    """Junk first lines (not any of the three accepted forms) still hard-reject."""
    findings = ei._validate(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=(
            "Some random first line\n\n"
            "## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."
        ),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    hard_rejects = [
        f for f in findings if f.severity == "hard-reject" and f.label == "body.parent-ref"
    ]
    assert hard_rejects, "junk first line should have raised a hard-reject parent-ref finding"


def test_validate_issue_parent_form_still_accepted(ei, issue_types, titles, body_format) -> None:
    """Regression guard: the plain `<Label>: #N` issue-parent form still passes."""
    findings = ei._validate(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    parent_findings = [f for f in findings if f.label.startswith("body.parent-ref")]
    assert parent_findings == [], f"issue-parent form rejected — got findings: {parent_findings}"


# --- validation scope: check_title / check_body (#583) ---------------
#
# A title-only edit must not re-reject an untouched (possibly legacy-schema)
# body, and a body-only edit must not re-reject an untouched title. Findings are
# labelled `title.*` / `body.*`; the unedited axis is dropped.

_GOOD_TASK_TITLE = "[Task] Install the Claude Code CLI inside the sandbox"
# Non-conformant legacy body: no required sections, wrong parent-ref first line.
_LEGACY_BODY = "A stale legacy body with no required sections and no parent ref."


def test_validate_full_scope_flags_legacy_body(ei, issue_types, titles, body_format) -> None:
    """Control: at full scope, the legacy body DOES produce body findings — so
    the title-only test below is meaningfully dropping them."""
    findings = ei._validate(
        title=_GOOD_TASK_TITLE,
        body=_LEGACY_BODY,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    assert any(f.label.startswith("body.") for f in findings)


def test_validate_title_only_passes_over_legacy_body(ei, issue_types, titles, body_format) -> None:
    """A2 core (#583): a title-only edit (valid title) passes clean over an
    untouched non-conformant body."""
    findings = ei._validate(
        title=_GOOD_TASK_TITLE,
        body=_LEGACY_BODY,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        check_title=True,
        check_body=False,
    )
    assert findings == [], [f.label for f in findings]


def test_validate_title_only_still_flags_bad_title(ei, issue_types, titles, body_format) -> None:
    """A title-only edit still validates the new title; body findings are dropped."""
    findings = ei._validate(
        title="Random title",
        body=_LEGACY_BODY,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        check_title=True,
        check_body=False,
    )
    labels = [f.label for f in findings]
    assert "title.format" in labels
    assert all(not lbl.startswith("body.") for lbl in labels)


def test_validate_body_only_validates_body_drops_title(
    ei, issue_types, titles, body_format
) -> None:
    """A body-only edit validates the new body (missing sections) and drops any
    title findings."""
    findings = ei._validate(
        title=_GOOD_TASK_TITLE,
        body="Feature: #1\n\n## What\nx",  # missing Acceptance criteria + Doc impact
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        check_title=False,
        check_body=True,
    )
    labels = [f.label for f in findings]
    assert "body.required-section" in labels
    assert all(not lbl.startswith("title.") for lbl in labels)


def test_validate_body_only_drops_bad_title_finding(ei, issue_types, titles, body_format) -> None:
    """A body-only edit does not re-reject a pre-existing malformed title."""
    findings = ei._validate(
        title="Random title",
        body="whatever",
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        check_title=False,
        check_body=True,
    )
    assert all(not f.label.startswith("title.") for f in findings)


# --- structural type inference --------------------------------------


def test_infer_structural_type_recognises_task(ei, issue_types) -> None:
    assert ei.infer_structural_type("[Task] foo", issue_types) == "task"


def test_infer_structural_type_returns_none_for_unknown(ei, issue_types) -> None:
    assert ei.infer_structural_type("Plain", issue_types) is None


@pytest.fixture
def classification() -> dict:
    """Compact fixture mirroring classification.yaml's title_prefix_by_value."""
    return {
        "axes": {
            "type": {
                "title_prefix_by_value": {
                    "feature": "Task",
                    "bug": "Bug",
                    "docs": "Docs",
                    "test": "Test",
                    "refactor": "Refactor",
                    "maintenance": "Chore",
                },
            },
        },
    }


def test_infer_structural_type_honours_bug_prefix(ei, issue_types, classification) -> None:
    """[Bug] prefix maps to structural type 'task' via classification.yaml."""
    result = ei.infer_structural_type(
        "[Bug] Fix the auth flow", issue_types, classification=classification
    )
    assert result == "task"


def test_infer_structural_type_honours_docs_prefix(ei, issue_types, classification) -> None:
    result = ei.infer_structural_type(
        "[Docs] Update README", issue_types, classification=classification
    )
    assert result == "task"


def test_infer_structural_type_honours_chore_prefix(ei, issue_types, classification) -> None:
    result = ei.infer_structural_type(
        "[Chore] Bump dependency", issue_types, classification=classification
    )
    assert result == "task"


def test_infer_structural_type_honours_refactor_prefix(ei, issue_types, classification) -> None:
    result = ei.infer_structural_type(
        "[Refactor] Extract helper", issue_types, classification=classification
    )
    assert result == "task"


def test_infer_structural_type_honours_test_prefix(ei, issue_types, classification) -> None:
    result = ei.infer_structural_type(
        "[Test] Add coverage", issue_types, classification=classification
    )
    assert result == "task"


def test_infer_structural_type_returns_none_without_classification(ei, issue_types) -> None:
    """Without classification data, [Bug] should return None — not a false match."""
    result = ei.infer_structural_type("[Bug] Fix the auth flow", issue_types)
    assert result is None


def test_validate_accepts_bug_prefix_with_classification(
    ei, issue_types, titles, body_format, classification
) -> None:
    """[Bug] title is accepted when classification is provided."""
    # The titles.yaml pattern for issue-task must match [Bug] too.
    # We simulate a permissive titles fixture that accepts all kind prefixes.
    titles_extended = {
        "formats": {
            "issue-task": {"pattern": r"^\[(Task|Bug|Docs|Test|Refactor|Chore)\] .+$"},
        },
    }
    findings = ei._validate(
        title="[Bug] Fix the auth flow completely",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        issue_types=issue_types,
        titles=titles_extended,
        body_format=body_format,
        classification=classification,
    )
    format_findings = [f for f in findings if f.label == "title.format"]
    assert format_findings == [], (
        f"Expected no title.format finding for [Bug] prefix with classification; got: {findings}"
    )


def test_validate_rejects_bug_prefix_without_classification(
    ei, issue_types, titles, body_format
) -> None:
    """Without classification, [Bug] title should produce title.format finding."""
    findings = ei._validate(
        title="[Bug] Fix the auth flow completely",
        body="some body",
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    format_findings = [f for f in findings if f.label == "title.format"]
    assert format_findings, "Expected title.format finding for [Bug] without classification"


# --- titles.yaml checks at retitling (#803) --------------------------
# The shipped titles.yaml: a retitle runs every declared title check at its
# declared severity, and `main()` refuses a hard-reject before writing.

CAP_ROOT = REPO_ROOT / ".pkit" / "capabilities" / "project-management"


@pytest.fixture(scope="module")
def shipped_titles() -> dict:
    from ruamel.yaml import YAML

    return YAML(typ="safe").load((CAP_ROOT / "schemas" / "titles.yaml").read_text("utf-8"))


def _title_findings(ei, title, issue_types, shipped_titles, body_format) -> list[tuple[str, str]]:
    findings = ei._validate(
        title=title,
        body="",
        issue_types=issue_types,
        titles=shipped_titles,
        body_format=body_format,
        check_body=False,
    )
    return [(f.severity, f.label) for f in findings]


def test_retitle_refuses_a_conventional_commits_prefix(
    ei, issue_types, shipped_titles, body_format
) -> None:
    found = _title_findings(
        ei, "[Task] feat(igw): support a prompt file", issue_types, shipped_titles, body_format
    )
    assert ("hard-reject", "title.conventional-commits-prefix") in found


def test_retitle_warns_on_a_scope_prefix_and_a_short_title(
    ei, issue_types, shipped_titles, body_format
) -> None:
    found = _title_findings(ei, "[Task] cli: polish", issue_types, shipped_titles, body_format)
    assert ("warning", "title.scope-prefix") in found
    assert ("warning", "title.short") in found
    assert not [sev for sev, _label in found if sev == "hard-reject"]


def test_retitle_allows_a_colon_after_a_territory_named_in_words(
    ei, issue_types, shipped_titles, body_format
) -> None:
    title = "[EPIC] Permission model: model first-class harness tools in the catalog"
    assert _title_findings(ei, title, issue_types, shipped_titles, body_format) == []


def test_main_refuses_a_retitle_that_breaks_a_hard_reject_rule(ei, monkeypatch, capsys) -> None:
    """`edit-issue --title` stops before any write when the new title is refused."""
    from types import SimpleNamespace

    issue = {
        "title": "[Task] Evidence points are keyed so two providers can report one",
        "body": (
            "Feature: #1\n\n## What\nx\n\n## Acceptance criteria\n- [ ] y\n\n"
            "## Doc impact\n- [ ] z\n"
        ),
        "state": "OPEN",
        "labels": [{"name": "type:feature"}],
        "milestone": None,
    }
    writes: list = []
    monkeypatch.setattr(
        sys, "argv", ["edit-issue", "42", "--title", "[Task] fix: key the evidence points", "--yes"]
    )
    monkeypatch.setattr(ei, "resolve_capability_root", lambda _explicit: CAP_ROOT)
    monkeypatch.setattr(ei.bootstrap_gate, "enforce", lambda *a, **k: True)
    monkeypatch.setattr(ei.session_guard, "enforce", lambda **k: True)
    monkeypatch.setattr(ei, "load_adopter_config", lambda _root: {})
    monkeypatch.setattr(ei, "_read_members", lambda *a: [])
    monkeypatch.setattr(
        ei,
        "resolve_invoker_identity",
        lambda **k: SimpleNamespace(github_login="me", unresolved_cause=None),
    )
    monkeypatch.setattr(ei, "check_membership", lambda *a: SimpleNamespace(allowed=True))
    monkeypatch.setattr(ei, "_gh_get_issue", lambda _n, _config: issue)
    monkeypatch.setattr(ei, "_gh_apply_edit", lambda *a, **k: writes.append(k) or True)
    monkeypatch.setattr(ei, "_gh_comment", lambda *a, **k: writes.append(a) or True)

    rc = ei.main()

    assert rc == 1
    assert writes == []
    out = capsys.readouterr()
    assert "title.conventional-commits-prefix" in out.out
    assert "[refused]" in out.err


def _retitle_an_issue_instance_3_owns(ei, monkeypatch, *extra: str):
    """Run `edit-issue --title` as instance 2 on an issue instance 3 claimed;
    returns (rc, the edit's own writes, the in-memory GitHub)."""
    from types import SimpleNamespace

    github = FakeGitHub()
    github.add(42, assignees=("me",))
    claims = ei.instance_claims
    github.post(42, claims.ownership.format_event_comment(event="claim", instance=3))
    issue = {
        "title": "[Task] Evidence points are keyed so two providers can report one",
        "body": "## What\nx\n",
        "state": "OPEN",
        "labels": [{"name": "type:feature"}],
        "milestone": None,
    }
    writes: list = []
    title = "[Task] Evidence points are keyed so that two providers can report one"
    monkeypatch.setattr(sys, "argv", ["edit-issue", "42", "--title", title, "--yes", *extra])
    monkeypatch.setattr(ei, "resolve_capability_root", lambda _explicit: CAP_ROOT)
    monkeypatch.setattr(ei.bootstrap_gate, "enforce", lambda *a, **k: True)
    monkeypatch.setattr(ei.session_guard, "enforce", lambda **k: True)
    monkeypatch.setattr(ei, "load_adopter_config", lambda _root: {})
    monkeypatch.setattr(ei, "_read_members", lambda *a: [])
    monkeypatch.setattr(
        ei,
        "resolve_invoker_identity",
        lambda **k: SimpleNamespace(github_login="me", unresolved_cause=None),
    )
    monkeypatch.setattr(ei, "check_membership", lambda *a: SimpleNamespace(allowed=True))
    monkeypatch.setattr(ei, "_gh_get_issue", lambda _n, _config: issue)
    monkeypatch.setattr(ei, "_gh_apply_edit", lambda *a, **k: writes.append(k) or True)
    monkeypatch.setattr(ei, "_gh_comment", lambda *a, **k: writes.append(a) or True)
    use(claims, monkeypatch, github)
    clone_with(claims, monkeypatch, 2)
    return ei.main(), writes, github


def test_the_clash_guard_refuses_an_edit_of_another_instances_issue(
    ei, monkeypatch, capsys
) -> None:
    """DEC-035 point 6: refused before the edit is written."""
    rc, writes, github = _retitle_an_issue_instance_3_owns(ei, monkeypatch)
    assert rc == 1
    assert writes == []
    assert github.writes() == []
    err = capsys.readouterr().err
    assert (
        "[refused] edit-issue #42: #42 is owned by instance 3, and this clone is instance 2" in err
    )


def test_bypass_owner_posts_the_reason_before_the_edit(ei, monkeypatch, capsys) -> None:
    rc, writes, github = _retitle_an_issue_instance_3_owns(
        ei, monkeypatch, "--bypass-owner", "instance 3 asked for it"
    )
    assert rc == 0
    assert len(writes) == 1
    assert "instance 3 asked for it" in github.issues[42].comments[-1]["body"]


def test_gh_comment_call_sites_thread_config() -> None:
    """Regression (bug #567): every `_gh_comment` call site must provide `config`.

    The `--force` audit-comment call site once passed 2 positional args while the
    definition (and the sibling reopen/close/move scripts) takes
    `(issue_number, body, config)` — so `edit-issue --force` died with
    `TypeError: _gh_comment() missing 1 required positional argument: 'config'`
    before writing the audit comment, making the documented escape hatch unusable.
    This guards the whole call-site class, computing the required arity from the
    definition rather than hard-coding 3.
    """
    tree = ast.parse(SCRIPT_PATH.read_text(encoding="utf-8"))

    defs = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_gh_comment"]
    assert defs, "no `_gh_comment` definition found in edit-issue.py"
    fn = defs[0]
    required = len(fn.args.args) - len(fn.args.defaults)  # positional params without a default

    calls = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "_gh_comment"
    ]
    assert calls, "no `_gh_comment` call sites found — did the helper get renamed?"

    for c in calls:
        provides_config = len(c.args) >= required or any(kw.arg == "config" for kw in c.keywords)
        assert provides_config, (
            f"_gh_comment call at edit-issue.py:{c.lineno} passes {len(c.args)} "
            f"positional arg(s) and no `config` keyword; the definition requires "
            f"{required} — `config` was dropped (bug #567)."
        )


# --- the issue's waits (DEC-085, ADR-109 points 8 and 9) ----------------------------


def _edit_waits(
    ei,
    monkeypatch,
    argv: list[str],
    *,
    key: str = "off",
    issue=None,
    links_fail=(),
    extra=(),
    capability_root: Path = CAP_ROOT,
):
    """Run edit-issue on #10, a Task under Feature #5, with GitHub as the waits seam
    reads and writes it, the blocked-by links of each issue in ``links_fail``
    unreadable, and the issues in ``extra`` beside them, the capability's schemas
    read from ``capability_root``; returns (rc, the World)."""
    from types import SimpleNamespace

    from tests.pm_waits_world import Issue, World

    world = World().add(
        Issue(1, title="[EPIC] An epic", body="Milestone: [#3](../milestone/3)\n"),
        Issue(5, title="[Feature] A feature", body="EPIC: #1\n", parent=1),
        issue or Issue(10, body="Feature: #5\n\n## What\nx\n", parent=5),
        Issue(20),
        Issue(21),
        *extra,
    )
    world.links_fail.update(links_fail)
    # A listing of every issue, which the loop check reads, carries none of them.
    world.listed_only.update(dict.fromkeys(links_fail, 0))
    for module in (ei.waits, ei.waits.containment, ei.wait_writes, ei.wait_writes.wait_links):
        monkeypatch.setattr(module, "_gh_call", world)
    monkeypatch.setattr(ei.waits, "_default_branch", lambda config: "main")
    ei.waits.forget_service_answers()
    monkeypatch.setattr(
        ei.waits_key, "read", lambda *_a, **_k: ei.waits_key.Key(key, f"`waits_checks` is {key}")
    )
    monkeypatch.setattr(ei.axis_labels, "load_substrate_map", lambda *_a, **_k: None)
    monkeypatch.setattr(sys, "argv", ["edit-issue", "10", "--yes", *argv])
    monkeypatch.setattr(ei, "resolve_capability_root", lambda _explicit: capability_root)
    monkeypatch.setattr(ei.bootstrap_gate, "enforce", lambda *a, **k: True)
    monkeypatch.setattr(ei.session_guard, "enforce", lambda **k: True)
    monkeypatch.setattr(ei, "load_adopter_config", lambda _root: {})
    monkeypatch.setattr(ei, "_read_members", lambda *a: [])
    monkeypatch.setattr(
        ei,
        "resolve_invoker_identity",
        lambda **k: SimpleNamespace(github_login="me", unresolved_cause=None),
    )
    monkeypatch.setattr(ei, "check_membership", lambda *a: SimpleNamespace(allowed=True))
    monkeypatch.setattr(ei.instance_claims, "this_clone", lambda *a, **k: None)
    record = world.issues[10]
    monkeypatch.setattr(
        ei,
        "_gh_get_issue",
        lambda _n, _config: {
            "title": record.title,
            "body": record.body,
            "state": "OPEN",
            "labels": [],
            "milestone": None,
        },
    )
    return ei.main(), world


def test_a_wait_is_added_through_the_writer_body_first(ei, monkeypatch) -> None:
    rc, world = _edit_waits(ei, monkeypatch, ["--add-wait", "20"])
    assert rc == 0
    assert world.writes == [("body", 10), ("link", 10, 20)]


def test_a_wait_the_writer_refuses_writes_nothing(ei, monkeypatch, capsys) -> None:
    rc, world = _edit_waits(ei, monkeypatch, ["--add-wait", "20", "--add-wait", "5"])
    assert rc == 1
    assert world.writes == []
    assert "#5 is an ancestor of #10" in capsys.readouterr().err


def test_with_the_key_on_the_last_wait_goes_only_with_the_declaration(
    ei, monkeypatch, capsys
) -> None:
    from tests.pm_waits_world import Issue

    task = Issue(10, body="Feature: #5\n\n## What\nx\n", parent=5, blocked_by=[20])
    rc, world = _edit_waits(ei, monkeypatch, ["--remove-wait", "20"], key="on", issue=task)
    assert rc == 1 and world.writes == []
    assert "pass the declaration" in capsys.readouterr().err
    task = Issue(10, body="Feature: #5\n\n## What\nx\n", parent=5, blocked_by=[20])
    rc, world = _edit_waits(
        ei, monkeypatch, ["--remove-wait", "20", "--waits-on-nothing"], key="on", issue=task
    )
    assert rc == 0
    assert world.writes == [("body", 10), ("unlink", 10, 20)]
    assert "Blocked by: nothing" in world.issues[10].body.splitlines()


def test_a_removal_refused_after_another_writes_nothing_of_the_edit(
    ei, monkeypatch, capsys
) -> None:
    # #20 goes, then #21 would be the last own wait without the declaration: the
    # whole edit is checked first, so the #20 link stays.
    from tests.pm_waits_world import Issue

    task = Issue(10, body="Feature: #5\n\n## What\nx\n", parent=5, blocked_by=[20, 21])
    rc, world = _edit_waits(
        ei, monkeypatch, ["--remove-wait", "20", "--remove-wait", "21"], key="on", issue=task
    )
    err = capsys.readouterr().err
    assert rc == 1 and world.writes == []
    assert world.issues[10].blocked_by == [20, 21]
    assert "#20 and #21 are #10's last own waits" in err and "nothing was written" in err


def test_an_add_beside_a_refused_removal_writes_nothing(ei, monkeypatch, capsys) -> None:
    from tests.pm_waits_world import Issue

    task = Issue(10, body="Feature: #5\n\n## What\nx\n", parent=5, blocked_by=[20])
    rc, world = _edit_waits(
        ei,
        monkeypatch,
        ["--add-wait", "21", "--remove-wait", "20"],
        issue=task,
        links_fail={10},
    )
    assert rc == 1 and world.writes == []
    assert "#10's blocked-by links could not be read" in capsys.readouterr().err


def test_an_add_beside_the_declaration_writes_nothing(ei, monkeypatch, capsys) -> None:
    rc, world = _edit_waits(ei, monkeypatch, ["--add-wait", "20", "--waits-on-nothing"])
    assert rc == 1 and world.writes == []
    assert "do not stand together" in capsys.readouterr().err


def test_a_removal_whose_links_cannot_be_read_is_refused_not_reported_done(
    ei, monkeypatch, capsys
) -> None:
    from tests.pm_waits_world import Issue

    task = Issue(10, body="Feature: #5\n\n## What\nx\n", parent=5, blocked_by=[20])
    rc, world = _edit_waits(
        ei,
        monkeypatch,
        ["--remove-wait", "20", "--waits-on-nothing"],
        key="on",
        issue=task,
        links_fail={10},
    )
    out = capsys.readouterr()
    assert rc == 1 and world.writes == []
    assert world.issues[10].blocked_by == [20]
    assert "[refused]" in out.err and "#10's blocked-by links could not be read" in out.err
    assert "does not wait on" not in out.out + out.err


def test_waits_are_edited_apart_from_any_other_edit(ei, monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["edit-issue", "10", "--add-wait", "20", "--title", "x"])
    assert ei.main() == 2
    assert "edit the issue's waits alone" in capsys.readouterr().err


def _body_edit(ei, monkeypatch, tmp_path, new_body: str, *, key: str, before: str):
    from tests.pm_waits_world import Issue

    path = tmp_path / "body.md"
    path.write_text(new_body, encoding="utf-8")
    writes: list = []
    monkeypatch.setattr(ei, "_gh_apply_edit", lambda *a, **k: writes.append(k) or True)
    monkeypatch.setattr(ei, "_gh_comment", lambda *a, **k: True)
    monkeypatch.setattr(ei.decision_ids, "lookup", lambda ids: ei.decision_ids.Answered({}))
    task = Issue(10, title="[Task] Evidence points are keyed so two providers can report one")
    task.body, task.parent = before, 5
    rc, _world = _edit_waits(ei, monkeypatch, ["--body-file", str(path)], key=key, issue=task)
    return rc, writes


_TASK_BODY = (
    "Feature: #5\n\n## What\nx\n\n## Acceptance criteria\n- [ ] y\n\n## Doc impact\n- [ ] z\n"
)


def test_with_the_key_on_an_edit_leaving_a_task_undeclared_is_refused(
    ei, monkeypatch, tmp_path, capsys
) -> None:
    before = _TASK_BODY + "\n## Dependencies\n\n- Blocked by: nothing\n"
    rc, writes = _body_edit(ei, monkeypatch, tmp_path, _TASK_BODY, key="on", before=before)
    assert rc == 1 and writes == []
    assert "[hard-reject] body.waits.undeclared" in capsys.readouterr().out
    rc, writes = _body_edit(ei, monkeypatch, tmp_path, _TASK_BODY, key="off", before=before)
    assert rc == 0 and writes


def test_an_edit_that_rewords_a_typed_line_reports_nothing_anew(
    ei, monkeypatch, tmp_path, capsys
) -> None:
    before = _TASK_BODY + "\n## Dependencies\n\n- Blocked by: #5\n"
    after = _TASK_BODY + "\n## Dependencies\n\n- Blocked by: #5, reworded\n"
    rc, _ = _body_edit(ei, monkeypatch, tmp_path, after, key="on", before=before)
    assert rc == 0
    assert "body.waits.refused-line" not in capsys.readouterr().out
    after = _TASK_BODY + "\n## Dependencies\n\n- Blocked by: #5\n- Blocked by: #1\n"
    rc, _ = _body_edit(ei, monkeypatch, tmp_path, after, key="on", before=before)
    assert rc == 0
    out = capsys.readouterr().out
    assert "body.waits.refused-line" in out and "#1 is an ancestor of #10" in out


# --- an edit that takes an issue off an integration branch (DEC-085 point 8) ----------

_BIG = "Integration: integration/big\n"
_DECLARED = "\n## Dependencies\n\n- Blocked by: nothing\n"


def _branch_edit(ei, monkeypatch, tmp_path, new_body: str, *, key: str, merged=None, flags=()):
    """Edit Task #10, under Feature #40, which owns `integration/big`, to ``new_body``,
    with ``flags`` beside the body; Feature #5 lies outside the branch. Returns (rc,
    the writes, the World); each comment posted is among the writes, in the order
    they were made, an audit comment as the tuple `("audit", <its body>)`."""
    from tests.pm_waits_world import Issue

    path = tmp_path / "body.md"
    path.write_text(new_body, encoding="utf-8")
    writes: list = []
    monkeypatch.setattr(ei, "_gh_apply_edit", lambda *a, **k: writes.append(k) or True)
    monkeypatch.setattr(ei, "_gh_comment", lambda *a, **k: writes.append(a) or True)
    _audits_into(writes, monkeypatch, 10)
    monkeypatch.setattr(ei.decision_ids, "lookup", lambda ids: ei.decision_ids.Answered({}))
    task = Issue(10, title="[Task] Evidence points are keyed so two providers can report one")
    task.body = _BIG + _TASK_BODY.replace("Feature: #5", "Feature: #40") + _DECLARED
    task.parent = 40
    owner = Issue(40, title="[Feature] Big", body=f"{_BIG}EPIC: #1\n", parent=1)
    if merged is not None:
        monkeypatch.setattr(ei.waits.Reader, "branch_merged", lambda self, slug: merged)
    rc, world = _edit_waits(
        ei,
        monkeypatch,
        ["--body-file", str(path), *flags],
        key=key,
        issue=task,
        extra=(owner,),
    )
    return rc, writes, world


def _kinds(writes: list) -> list[str]:
    """Each write `_branch_edit` records, in order: `audit` for an audit comment,
    `edit` for the edit itself, and `comment` for any other comment."""
    return [
        "edit" if isinstance(write, dict) else "audit" if write[0] == "audit" else "comment"
        for write in writes
    ]


def _audits_into(writes: list, monkeypatch, number: int) -> None:
    """Route the audit comments the edit posts on issue ``number`` to an in-memory
    GitHub, each recorded among ``writes`` as `("audit", <its body>)` as it posts."""
    github = FakeGitHub()
    github.add(number)

    def record(argv: list[str]):
        if argv[1:3] == ["issue", "comment"]:
            writes.append(("audit", argv[argv.index("--body") + 1]))
        return github(argv)

    use_for_comments(monkeypatch, record)


_KEPT = _BIG + _TASK_BODY.replace("Feature: #5", "Feature: #40") + _DECLARED
#: The bypass a child's marker goes with, on the person's word (DEC-103 point 5).
_PERSONS_WORD = ("--bypass-marker", "the person agreed")


def test_with_the_key_on_removing_the_marker_is_refused(ei, monkeypatch, tmp_path, capsys) -> None:
    rc, writes, _ = _branch_edit(ei, monkeypatch, tmp_path, _KEPT.removeprefix(_BIG), key="on")
    out = capsys.readouterr().out
    assert rc == 1 and writes == []
    assert "[hard-reject] body.integration-branch.leave" in out
    assert "removes the marker `Integration: integration/big` from #10" in out
    assert "closed as not planned and filed anew outside it (DEC-085 point 8)" in out


@pytest.mark.parametrize("leaves", ["marker", "parent"])
@pytest.mark.parametrize(
    "flags", [("--force",), ("--bypass-marker", "the person agreed")], ids=["force", "bypass"]
)
def test_no_flag_writes_an_edit_that_takes_the_issue_off_its_branch(
    ei, monkeypatch, tmp_path, capsys, leaves, flags
) -> None:
    """DEC-085 point 8 rejects the audited way off a branch while the checks are on,
    so neither --force nor --bypass-marker writes the edit or posts an audit comment."""
    body = (
        _KEPT.removeprefix(_BIG)
        if leaves == "marker"
        else _KEPT.replace("Feature: #40", "Feature: #5")
    )
    rc, writes, _ = _branch_edit(ei, monkeypatch, tmp_path, body, key="on", flags=flags)
    captured = capsys.readouterr()
    assert rc == 1 and writes == []
    assert "[hard-reject] body.integration-branch.leave" in captured.out
    assert "a hard reject --force does not clear (DEC-085 point 8)" in captured.err


def test_with_the_key_on_a_first_line_moving_out_from_under_the_owner_is_refused(
    ei, monkeypatch, tmp_path, capsys
) -> None:
    moved = _KEPT.replace("Feature: #40", "Feature: #5")
    rc, writes, _ = _branch_edit(ei, monkeypatch, tmp_path, moved, key="on")
    out = capsys.readouterr().out
    assert rc == 1 and writes == []
    assert "moving #10 under #5 takes it out from under #40" in out


_UNDER_A_MILESTONE = _KEPT.replace("Feature: #40", "Milestone: [#3](../milestone/3)")
_PARENT_LINE_REMOVED = _KEPT.replace("Feature: #40\n\n", "")


@pytest.mark.parametrize(
    "moved", [_UNDER_A_MILESTONE, _PARENT_LINE_REMOVED], ids=["milestone", "removed"]
)
@pytest.mark.parametrize("flags", [(), ("--force",)], ids=["plain", "force"])
def test_with_the_key_on_a_first_line_moving_under_no_issue_is_refused(
    ei, monkeypatch, tmp_path, capsys, moved, flags
) -> None:
    """A first line that named the owner and comes to name a milestone, or goes,
    takes the issue out from under it, and --force writes no such edit."""
    rc, writes, _ = _branch_edit(ei, monkeypatch, tmp_path, moved, key="on", flags=flags)
    out = capsys.readouterr().out
    assert rc == 1 and writes == []
    assert "[hard-reject] body.integration-branch.leave" in out
    assert "the move puts #10 under no issue, a milestone or no parent line, which takes" in out


def test_an_edit_that_keeps_the_issue_on_its_branch_is_not_refused(
    ei, monkeypatch, tmp_path, capsys
) -> None:
    rc, writes, _ = _branch_edit(ei, monkeypatch, tmp_path, _KEPT + "\nMore.\n", key="on")
    assert rc == 0 and writes
    assert "body.integration-branch.leave" not in capsys.readouterr().out


def test_once_the_branch_has_merged_the_marker_may_go(ei, monkeypatch, tmp_path, capsys) -> None:
    """The hard reject lifts; the child's marker still goes only on the person's word."""
    unmarked = _KEPT.removeprefix(_BIG)
    rc, writes, _ = _branch_edit(
        ei, monkeypatch, tmp_path, unmarked, key="on", merged=True, flags=_PERSONS_WORD
    )
    assert rc == 0 and writes
    assert "body.integration-branch.leave" not in capsys.readouterr().out


def test_with_the_key_off_nothing_of_the_branch_is_read(ei, monkeypatch, tmp_path, capsys) -> None:
    unmarked = _KEPT.removeprefix(_BIG)
    rc, writes, world = _branch_edit(
        ei, monkeypatch, tmp_path, unmarked, key="off", flags=_PERSONS_WORD
    )
    assert rc == 0 and writes
    assert "body.integration-branch.leave" not in capsys.readouterr().out
    assert world.calls_to("pr") == 0


def test_with_the_key_unread_the_edit_goes_on_and_warns(ei, monkeypatch, tmp_path, capsys) -> None:
    unmarked = _KEPT.removeprefix(_BIG)
    rc, writes, _ = _branch_edit(
        ei, monkeypatch, tmp_path, unmarked, key="unread", flags=_PERSONS_WORD
    )
    out = capsys.readouterr().out
    assert rc == 0 and writes
    assert "[warning] body.integration-branch.leave" in out
    assert "the checks, once on, refuse it" in out


# --- a child's marker goes only on the person's word (DEC-103 point 5) ---------------


def test_removing_a_childs_marker_is_refused_without_its_bypass(
    ei, monkeypatch, tmp_path, capsys
) -> None:
    """With the checks of waits off, nothing holds the branch, and the removal of a
    child's marker is still refused, naming the flag that writes it."""
    unmarked = _KEPT.removeprefix(_BIG)
    rc, writes, _ = _branch_edit(ei, monkeypatch, tmp_path, unmarked, key="off")
    captured = capsys.readouterr()
    assert rc == 1 and writes == []
    assert "[bypassable-with-audit] body.integration-marker.removed" in captured.out
    assert "from #10, a child of #40, the branch's owner" in captured.out
    assert '--bypass-marker "<reason>"' in captured.err


def test_bypass_marker_posts_the_reason_on_the_issue_before_the_edit(
    ei, monkeypatch, tmp_path
) -> None:
    unmarked = _KEPT.removeprefix(_BIG)
    rc, writes, _ = _branch_edit(
        ei, monkeypatch, tmp_path, unmarked, key="off", flags=_PERSONS_WORD
    )
    assert rc == 0
    assert _kinds(writes) == ["audit", "edit"]
    (_kind, audit), edit = writes
    assert edit["body"].startswith("Feature: #40")
    assert audit.startswith("<!-- pkit-audit -->\nBypassed: the person agreed\n")
    assert "body.integration-marker.removed" in audit
    assert "(--bypass-marker)" in audit


def test_the_owner_removes_its_own_marker_with_no_bypass(ei, monkeypatch, tmp_path) -> None:
    """The owner's marker is no child's: removing it asks for no bypass."""
    from tests.pm_waits_world import Issue

    body = "EPIC: #1\n\n## What\nx\n\n## Acceptance criteria\n- [ ] y\n"
    owner = Issue(10, title="[Feature] Big", body=_BIG + body, parent=1)
    path = tmp_path / "body.md"
    path.write_text(body, encoding="utf-8")
    writes: list = []
    monkeypatch.setattr(ei, "_gh_apply_edit", lambda *a, **k: writes.append(k) or True)
    monkeypatch.setattr(ei.decision_ids, "lookup", lambda ids: ei.decision_ids.Answered({}))
    _audits_into(writes, monkeypatch, 10)
    rc, _world = _edit_waits(ei, monkeypatch, ["--body-file", str(path)], key="off", issue=owner)
    assert rc == 0
    assert [write for write in writes if isinstance(write, tuple)] == []


# --- the body checks' bypassable findings (DEC-103 point 5) ---------------------------


def _bypassable_h1_root(tmp_path: Path) -> Path:
    """A copy of the capability's schemas whose rule on a heading of the first level
    is declared bypassable-with-audit, the shipped schemas declaring no body rule so."""
    import shutil

    from ruamel.yaml import YAML

    root = tmp_path / ".pkit" / "capabilities" / "project-management"
    shutil.copytree(
        CAP_ROOT / "schemas", root / "schemas", ignore=shutil.ignore_patterns("__pycache__")
    )
    yaml = YAML()
    path = root / "schemas" / "body-format.yaml"
    data = yaml.load(path.read_text(encoding="utf-8"))
    for rule in data["universal_body_rules"]:
        if rule.get("id") == "body.h1":
            rule["severity"] = "[validation-severity:bypassable-with-audit]"
    with path.open("w", encoding="utf-8") as out:
        yaml.dump(data, out)
    return root


def _edit_with_an_h1(ei, monkeypatch, tmp_path, *flags: str):
    """Edit Task #10 to a body holding a heading of the first level, which the staged
    schemas declare bypassable; returns (rc, the writes in order)."""
    from tests.pm_waits_world import Issue

    path = tmp_path / "body.md"
    path.write_text(_TASK_BODY + _DECLARED + "\n# A heading\n", encoding="utf-8")
    writes: list = []
    monkeypatch.setattr(ei, "_gh_apply_edit", lambda *a, **k: writes.append(k) or True)
    monkeypatch.setattr(ei, "_gh_comment", lambda *a, **k: writes.append(a) or True)
    monkeypatch.setattr(ei.decision_ids, "lookup", lambda ids: ei.decision_ids.Answered({}))
    _audits_into(writes, monkeypatch, 10)
    task = Issue(10, title="[Task] Evidence points are keyed so two providers can report one")
    task.body, task.parent = _TASK_BODY + _DECLARED, 5
    rc, _world = _edit_waits(
        ei,
        monkeypatch,
        ["--body-file", str(path), *flags],
        issue=task,
        capability_root=_bypassable_h1_root(tmp_path),
    )
    return rc, writes


@pytest.mark.parametrize("flags", [(), ("--force",)], ids=["plain", "force"])
def test_a_bypassable_body_finding_refuses_the_edit_force_included(
    ei, monkeypatch, tmp_path, capsys, flags
) -> None:
    """--force overrides a hard reject, never a bypassable finding (DEC-046)."""
    rc, writes = _edit_with_an_h1(ei, monkeypatch, tmp_path, *flags)
    captured = capsys.readouterr()
    assert rc == 1 and writes == []
    assert "[bypassable-with-audit] body.h1" in captured.out
    assert '--bypass "<reason>"' in captured.err


def test_bypass_writes_the_edit_after_posting_the_audit_comment(ei, monkeypatch, tmp_path) -> None:
    rc, writes = _edit_with_an_h1(ei, monkeypatch, tmp_path, "--bypass", "kept on purpose")
    assert rc == 0
    assert _kinds(writes) == ["audit", "edit"]
    (_kind, audit), edit = writes
    assert "# A heading" in edit["body"]
    assert audit.startswith("<!-- pkit-audit -->\nBypassed: kept on purpose\n")
    assert "- [bypassable-with-audit] body.h1:" in audit
    assert audit.splitlines()[-1].startswith("<!-- pkit-audit-key: edit-issue-checks-bypass:")


# --- claims on deferred builds and watch issues (DEC-087 points 1 to 3) --------------

_WATCH_SECTION = "\n## Deferred builds\n\nWatches: once the reads repeat\n"


def test_validate_requires_no_parent_ref_of_a_watch_issue(
    ei, issue_types, titles, body_format
) -> None:
    findings = ei._validate(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body="## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone.\n" + _WATCH_SECTION,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
    )
    assert "body.parent-ref" not in [f.label for f in findings]


def test_an_edit_making_a_task_under_a_parent_a_watch_issue_is_refused(
    ei, monkeypatch, tmp_path, capsys
) -> None:
    before = _TASK_BODY + _DECLARED
    rc, writes = _body_edit(
        ei, monkeypatch, tmp_path, before + _WATCH_SECTION, key="off", before=before
    )
    assert rc == 1 and writes == []
    out = capsys.readouterr().out
    assert "[hard-reject] body.deferred-builds.watch-parent" in out
    assert "#5 (its first line)" in out and "#5 (its native parent)" in out


def test_an_edit_adding_a_claim_not_in_form_is_refused(ei, monkeypatch, tmp_path, capsys) -> None:
    before = _TASK_BODY + _DECLARED
    after = before + "\n## Deferred builds\n\nBuilds: DEC-004#2\n"
    rc, writes = _body_edit(ei, monkeypatch, tmp_path, after, key="off", before=before)
    assert rc == 1 and writes == []
    assert "[hard-reject] body.deferred-builds.no-claim" in capsys.readouterr().out


def test_an_edit_adding_a_claim_with_no_watch_is_written_and_warned(
    ei, monkeypatch, tmp_path, capsys
) -> None:
    builds = (ei.build_claims.Build("PRJ-012#4", "PRJ-012", "4", "once", "accepted", True),)
    monkeypatch.setattr(
        ei.build_claims, "owed_on_default_branch", lambda _root: ei.build_claims.Owed(builds)
    )
    before = _TASK_BODY + _DECLARED
    after = before + "\n## Deferred builds\n\nBuilds: PRJ-012#4\n"
    rc, writes = _body_edit(ei, monkeypatch, tmp_path, after, key="off", before=before)
    assert rc == 0 and writes
    out = capsys.readouterr().out
    assert "[warning] body.deferred-builds.no-watch" in out
    assert "body.deferred-builds.not-owed" not in out


def test_a_milestone_given_to_a_watch_issue_is_refused(ei, monkeypatch, capsys) -> None:
    from tests.pm_waits_world import Issue

    watch = Issue(10, body="## What\nx\n" + _WATCH_SECTION)
    target = ei.Milestone(number=6, title="Sprint 6")
    monkeypatch.setattr(
        ei, "_plan_milestone", lambda *_a, **_k: ei.MilestoneEdit(current=None, target=target)
    )
    rc, world = _edit_waits(ei, monkeypatch, ["--milestone", "6", "--reason", "plan"], issue=watch)
    assert rc == 1
    assert world.writes == []
    assert "#10 is a watch issue" in capsys.readouterr().err
