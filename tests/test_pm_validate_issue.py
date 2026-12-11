"""Tests for project-management's validate-issue script's pure logic.

The script's `_validate_issue` function takes already-parsed schemas
and issue data, so it's testable without subprocess mocking. Tests
exercise the validation paths against representative schema fixtures
+ synthetic issue bodies.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.pm_board_graphql import GraphBoard, flag_value, is_seam_read, query_of

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = (
    REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts" / "validate-issue.py"
)


@pytest.fixture(scope="module")
def vi():
    """Load validate-issue.py as a module via importlib."""
    module_name = "pm_validate_issue_under_test"
    spec = importlib.util.spec_from_file_location(module_name, SCRIPT_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def issue_types() -> dict:
    """Minimal issue-types.yaml fixture covering the four structural types."""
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
            "umbrella": {
                "title_prefix": "Umbrella",
                "title_case": "title",
                "parent_issue_types": ["epic", "umbrella"],
                "parent_ref_optional": False,
                "parent_ref_form": "EPIC: #<N> or Umbrella: #<N>",
            },
            "task": {
                "title_prefix": "Task",
                "title_case": "title",
                "parent_issue_types": ["feature", "umbrella", "epic"],
                "parent_ref_optional": False,
                "parent_ref_form": "Feature: #<N> or Umbrella: #<N> or EPIC: #<N>",
            },
        },
    }


@pytest.fixture
def titles() -> dict:
    """Minimal titles.yaml fixture with per-type regex patterns."""
    return {
        "formats": {
            "issue-epic": {"pattern": r"^\[EPIC\] .+$"},
            "issue-feature": {"pattern": r"^\[Feature\] .+$"},
            "issue-umbrella": {"pattern": r"^\[Umbrella\] .+$"},
            "issue-task": {"pattern": r"^\[Task\] .+$"},
        },
    }


@pytest.fixture
def body_format() -> dict:
    """Minimal body-format.yaml fixture covering Task's required sections."""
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
            "epic": {
                "required_sections": [
                    {
                        "heading": "## Outcome",
                        "severity": "[validation-severity:hard-reject]",
                    },
                    {
                        "heading": "## Success criteria",
                        "severity": "[validation-severity:hard-reject]",
                    },
                ],
            },
        },
    }


@pytest.fixture
def classification() -> dict:
    """Minimal classification.yaml fixture carrying the DEC-011 restriction."""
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
                "structural_restriction": {
                    "allowed_structural_types_per_kind": {
                        "feature": ["task", "feature", "umbrella", "epic"],
                        "bug": ["task"],
                        "docs": ["task"],
                        "test": ["task"],
                        "refactor": ["task"],
                        "maintenance": ["task"],
                    },
                    "mismatch_severity": "[validation-severity:hard-reject]",
                },
            }
        }
    }


@pytest.fixture
def label_fallback_config() -> dict:
    """Adopter config: label-fallback mode (no board)."""
    return {"has_projects_v2_board": False, "workstreams": ["cli", "schemas"]}


@pytest.fixture
def board_config() -> dict:
    """Adopter config: Projects v2 board mode."""
    return {"has_projects_v2_board": True, "projects_v2_board_id": 42}


# --- helpers ----------------------------------------------------------


def _make_issue(
    *,
    title: str,
    body: str,
    labels: list[str],
    assignees: list[dict] | None = None,
) -> dict:
    return {
        "title": title,
        "body": body,
        "labels": [{"name": lbl} for lbl in labels],
        "assignees": assignees if assignees is not None else [{"login": "alice"}],
    }


def _severities(findings) -> list[str]:
    return [f.severity for f in findings]


def _labels(findings) -> list[str]:
    return [f.label for f in findings]


# --- title format ----------------------------------------------------


def test_unknown_title_prefix_is_hard_reject(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    issue = _make_issue(
        title="Random title with no prefix",
        body="Feature: #1\n\n## What\nthing.\n## Acceptance criteria\n- [ ] x\n## Doc impact\n"
        "none.",
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    assert "title.format" in _labels(findings)


def test_valid_task_passes_title_check(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=(
            "Feature: #1\n\n## What\nThing.\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."
        ),
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    title_findings = [f for f in findings if f.label.startswith("title.")]
    assert title_findings == []


# --- the shipped titles.yaml's declared checks (#803) ------------------
# Every declared title rule runs, not only the pattern. Wording rules hold at
# their declared severity at `--phase create`; at `--phase transition` a
# blocking one reports as a warning, so it does not wall an existing title.


@pytest.fixture(scope="module")
def shipped_titles() -> dict:
    from ruamel.yaml import YAML

    path = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "schemas" / "titles.yaml"
    return YAML(typ="safe").load(path.read_text(encoding="utf-8"))


def _title_findings(
    vi, title, kind, phase, *, issue_types, titles, body_format, classification, config
):
    issue = _make_issue(
        title=title,
        body=_TASK_BODY,
        labels=[f"type:{kind}", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        classification=classification,
        config=config,
        phase=phase,
    )
    return [(f.severity, f.label) for f in findings if f.label.startswith("title.")]


@pytest.mark.parametrize(
    ("phase", "severity"), [("create", "hard-reject"), ("transition", "warning")]
)
def test_a_conventional_commits_prefix_is_refused_at_create_and_reported_at_transition(
    vi,
    issue_types,
    shipped_titles,
    body_format,
    classification,
    label_fallback_config,
    phase,
    severity,
) -> None:
    found = _title_findings(
        vi,
        "[Task] feat(igw): support a prompt file for the gateway",
        "feature",
        phase,
        issue_types=issue_types,
        titles=shipped_titles,
        body_format=body_format,
        classification=classification,
        config=label_fallback_config,
    )
    assert found == [(severity, "title.conventional-commits-prefix")]


def test_a_scope_prefix_and_a_short_title_warn(
    vi, issue_types, shipped_titles, body_format, classification, label_fallback_config
) -> None:
    found = _title_findings(
        vi,
        "[Bug] cli: crash on start",
        "bug",
        "create",
        issue_types=issue_types,
        titles=shipped_titles,
        body_format=body_format,
        classification=classification,
        config=label_fallback_config,
    )
    assert found == [("warning", "title.scope-prefix"), ("warning", "title.short")]


@pytest.mark.parametrize(
    "title",
    [
        "[EPIC] Code review discipline",
        "[Feature] Named per-user instances",
        "[Umbrella] Walkthrough fixes",
    ],
)
def test_a_short_territory_title_draws_no_title_finding(
    vi, issue_types, shipped_titles, body_format, classification, label_fallback_config, title
) -> None:
    """The 30-character floor is the Task family's; a territory is short by nature."""
    found = _title_findings(
        vi,
        title,
        "feature",
        "create",
        issue_types=issue_types,
        titles=shipped_titles,
        body_format=body_format,
        classification=classification,
        config=label_fallback_config,
    )
    assert found == []


def test_the_kind_prefix_bad_example_is_refused_at_create(
    vi, issue_types, shipped_titles, body_format, classification, label_fallback_config
) -> None:
    """titles.yaml's kind-prefix examples_bad entry, with the `type:bug` label it implies."""
    found = _title_findings(
        vi,
        "[Task] Fix the auth bug in the login flow",
        "bug",
        "create",
        issue_types=issue_types,
        titles=shipped_titles,
        body_format=body_format,
        classification=classification,
        config=label_fallback_config,
    )
    assert found == [("hard-reject", "title.kind-prefix-mismatch")]


def test_a_house_style_title_draws_no_title_finding(
    vi, issue_types, shipped_titles, body_format, classification, label_fallback_config
) -> None:
    found = _title_findings(
        vi,
        "[Task] Evidence points are keyed so two providers can report one artefact at one commit",
        "feature",
        "create",
        issue_types=issue_types,
        titles=shipped_titles,
        body_format=body_format,
        classification=classification,
        config=label_fallback_config,
    )
    assert found == []


# --- kind-driven Task prefixes (#895) --------------------------------
#
# create-issue writes `[Bug]` / `[Docs]` / `[Test]` / `[Refactor]` / `[Chore]`
# Task titles and titles.yaml's `issue-task` pattern admits them, but
# validate-issue once called the shared resolver without `classification`, so
# every kind-prefixed Task resolved to no structural type and hard-rejected
# `title.format`.


@pytest.fixture
def titles_kind_prefixed() -> dict:
    """titles.yaml fixture carrying the shipped kind-prefixed `issue-task` pattern."""
    return {
        "formats": {
            "issue-epic": {"pattern": r"^\[EPIC\] .+$"},
            "issue-feature": {"pattern": r"^\[Feature\] .+$"},
            "issue-umbrella": {"pattern": r"^\[Umbrella\] .+$"},
            "issue-task": {"pattern": r"^\[(Task|Bug|Docs|Test|Refactor|Chore)\] .+$"},
        },
    }


_TASK_BODY = "Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."

_KIND_PREFIXES = [
    ("Task", "feature"),
    ("Bug", "bug"),
    ("Docs", "docs"),
    ("Test", "test"),
    ("Refactor", "refactor"),
    ("Chore", "maintenance"),
]


@pytest.mark.parametrize("phase", ["create", "transition"])
@pytest.mark.parametrize("prefix,kind", _KIND_PREFIXES)
def test_kind_prefixed_task_passes_title_check(
    vi,
    issue_types,
    titles_kind_prefixed,
    body_format,
    classification,
    label_fallback_config,
    prefix,
    kind,
    phase,
) -> None:
    issue = _make_issue(
        title=f"[{prefix}] Resolve the kind-driven prefix vocabulary",
        body=_TASK_BODY,
        labels=[f"type:{kind}", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles_kind_prefixed,
        body_format=body_format,
        classification=classification,
        config=label_fallback_config,
        phase=phase,
    )
    assert [f for f in findings if f.label.startswith("title.")] == []
    assert "classification.type.structural-mismatch" not in _labels(findings)


@pytest.mark.parametrize("phase", ["create", "transition"])
@pytest.mark.parametrize(
    "title,kind,expected_prefix",
    [
        # titles.yaml's own examples_bad entry.
        ("[Task] Fix the auth bug in the login flow", "bug", "[Bug]"),
        ("[Docs] Fix the auth bug in the login flow", "bug", "[Bug]"),
        ("[Bug] Expand the CLI authoring manual", "docs", "[Docs]"),
        ("[Chore] Add the resolver feature", "feature", "[Task]"),
    ],
)
def test_kind_prefix_disagreeing_with_kind_label_is_reported(
    vi,
    issue_types,
    titles_kind_prefixed,
    body_format,
    classification,
    label_fallback_config,
    title,
    kind,
    expected_prefix,
    phase,
) -> None:
    issue = _make_issue(
        title=title,
        body=_TASK_BODY,
        labels=[f"type:{kind}", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles_kind_prefixed,
        body_format=body_format,
        classification=classification,
        config=label_fallback_config,
        phase=phase,
    )
    mismatch = [f for f in findings if f.label == "title.kind-prefix-mismatch"]
    assert len(mismatch) == 1
    # Phase-split like the structural mismatch (#410): titles.yaml's hard-reject
    # at the point of manufacture, a non-blocking warning at transition so
    # already-filed drifted Tasks are not newly walled.
    expected_severity = (
        vi.SEVERITY_WARNING if phase == vi.PHASE_TRANSITION else vi.SEVERITY_HARD_REJECT
    )
    assert mismatch[0].severity == expected_severity
    assert expected_prefix in mismatch[0].detail
    # The prefix IS recognised — this is a mismatch, not an unknown prefix.
    assert "title.format" not in _labels(findings)


@pytest.mark.parametrize("prefix,_kind", _KIND_PREFIXES[1:])
def test_kind_prefix_resolves_only_to_task_never_a_container(
    vi, issue_types, classification, prefix, _kind
) -> None:
    assert (
        vi.infer_structural_type(f"[{prefix}] x", issue_types, classification=classification)
        == "task"
    )


@pytest.mark.parametrize(
    "title", ["[EPIC] A big thesis", "[Feature] Deliver the widget", "[Umbrella] Group"]
)
def test_container_with_feature_kind_gets_no_kind_prefix_finding(
    vi,
    issue_types,
    titles_kind_prefixed,
    body_format,
    classification,
    label_fallback_config,
    title,
) -> None:
    """Containers are not kind-driven: their structural prefix is correct as-is."""
    issue = _make_issue(
        title=title,
        body="EPIC: #1\n\n## What\nx.",
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles_kind_prefixed,
        body_format=body_format,
        classification=classification,
        config=label_fallback_config,
    )
    assert "title.kind-prefix-mismatch" not in _labels(findings)
    assert "title.format" not in _labels(findings)


def test_title_format_message_names_kind_prefixes_in_greenfield(
    vi,
    issue_types,
    titles_kind_prefixed,
    body_format,
    classification,
    label_fallback_config,
) -> None:
    issue = _make_issue(
        title="Random title with no prefix",
        body=_TASK_BODY,
        labels=["type:bug", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles_kind_prefixed,
        body_format=body_format,
        classification=classification,
        config=label_fallback_config,
    )
    title_format = [f for f in findings if f.label == "title.format"]
    assert len(title_format) == 1
    detail = title_format[0].detail
    for prefix in (
        "[EPIC]",
        "[Feature]",
        "[Umbrella]",
        "[Task]",
        "[Bug]",
        "[Docs]",
        "[Test]",
        "[Refactor]",
        "[Chore]",
    ):
        assert prefix in detail
    # `[Task]` is both a structural and a kind prefix — named once.
    assert detail.count("[Task]") == 1


def test_expected_type_prefixes_without_classification_is_structural_only(vi, issue_types) -> None:
    assert vi._expected_type_prefixes(issue_types) == [
        "[EPIC]",
        "[Feature]",
        "[Umbrella]",
        "[Task]",
    ]


def test_brownfield_title_prefix_map_ignores_kind_prefixes(
    vi,
    issue_types,
    titles_kind_prefixed,
    body_format,
    classification,
    board_config,
    brownfield_type_prefix_map,
) -> None:
    """Passing `classification` must not widen the adopter's vocabulary: a kit
    kind prefix the adopter never declared still resolves to no type and
    hard-rejects with the adopter's prefixes named — unchanged by #895."""
    issue = _make_issue(
        title="[Bug] fix the crash in the adopter repo",
        body=_TASK_BODY,
        labels=[],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles_kind_prefixed,
        body_format=body_format,
        classification=classification,
        config=board_config,
        substrate_map=brownfield_type_prefix_map,
    )
    title_format = [f for f in findings if f.label == "title.format"]
    assert len(title_format) == 1
    assert title_format[0].severity == vi.SEVERITY_HARD_REJECT
    assert "adopter's declared" in title_format[0].detail
    assert "[Bug]" not in title_format[0].detail.split("expected one of")[1]
    assert "title.kind-prefix-mismatch" not in _labels(findings)


# --- classification --------------------------------------------------


def test_missing_type_label_is_hard_reject(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        labels=["priority:Medium", "workstream:cli"],  # no type:*
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    assert "classification.type.missing" in _labels(findings)


def test_multiple_type_labels_is_hard_reject(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        labels=["type:feature", "type:bug", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    assert "classification.type.multiple" in _labels(findings)


def test_kind_structural_mismatch_at_create_is_hard_reject(
    vi, issue_types, titles, body_format, classification, label_fallback_config
) -> None:
    # A Feature labelled type:bug is the DEC-011 mismatch. At --phase create it
    # is a hard-reject (refused at the point of manufacture) carrying the
    # schema's mismatch_severity token.
    issue = _make_issue(
        title="[Feature] deliver the widget",
        body="EPIC: #1\n\n## What\nx.",
        labels=["type:bug", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        classification=classification,
        config=label_fallback_config,
        phase=vi.PHASE_CREATE,
    )
    mismatch = [f for f in findings if f.label == "classification.type.structural-mismatch"]
    assert len(mismatch) == 1
    assert mismatch[0].severity == "hard-reject"


def test_kind_structural_mismatch_at_transition_is_warning(
    vi, issue_types, titles, body_format, classification, label_fallback_config
) -> None:
    # Phase-split (#410): the SAME mismatch at --phase transition is a warning,
    # not a hard-reject — a pre-existing container-kind mismatch corrupts the
    # closing-PR conv-type derivation (a create-PR concern), not the transition
    # in flight, so it must not wall traversal of a mismatched live ancestor.
    issue = _make_issue(
        title="[Feature] deliver the widget",
        body="EPIC: #1\n\n## What\nx.",
        labels=["type:bug", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        classification=classification,
        config=label_fallback_config,
        phase=vi.PHASE_TRANSITION,
    )
    mismatch = [f for f in findings if f.label == "classification.type.structural-mismatch"]
    assert len(mismatch) == 1
    assert mismatch[0].severity == "warning"
    # It must be non-blocking: no hard-reject / bypassable severity on it.
    assert mismatch[0].severity not in (
        vi.SEVERITY_HARD_REJECT,
        vi.SEVERITY_BYPASSABLE,
    )


def test_kind_structural_mismatch_default_phase_is_warning(
    vi, issue_types, titles, body_format, classification, label_fallback_config
) -> None:
    # validate-issue's default phase is transition (DEC-031); an unqualified
    # call therefore reports the mismatch as a warning rather than blocking.
    issue = _make_issue(
        title="[Feature] deliver the widget",
        body="EPIC: #1\n\n## What\nx.",
        labels=["type:bug", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        classification=classification,
        config=label_fallback_config,
    )
    mismatch = [f for f in findings if f.label == "classification.type.structural-mismatch"]
    assert len(mismatch) == 1
    assert mismatch[0].severity == "warning"


@pytest.mark.parametrize("phase", ["create", "transition"])
def test_feature_kind_on_feature_passes(
    vi, issue_types, titles, body_format, classification, label_fallback_config, phase
) -> None:
    # The legitimate case: a [Feature] carrying its implicit kind `feature`.
    # Clean in BOTH phases — the phase-split only governs mismatch severity.
    issue = _make_issue(
        title="[Feature] deliver the widget",
        body="EPIC: #1\n\n## What\nx.",
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        classification=classification,
        config=label_fallback_config,
        phase=phase,
    )
    assert "classification.type.structural-mismatch" not in _labels(findings)


@pytest.mark.parametrize("phase", ["create", "transition"])
def test_bug_kind_on_task_passes(
    vi, issue_types, titles, body_format, classification, label_fallback_config, phase
) -> None:
    # A [Bug] Task carrying type:bug is the correct shape — no mismatch finding
    # in either phase.
    issue = _make_issue(
        title="[Bug] fix the crash",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        labels=["type:bug", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        classification=classification,
        config=label_fallback_config,
        phase=phase,
    )
    assert "classification.type.structural-mismatch" not in _labels(findings)


def test_no_mismatch_finding_without_classification(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    # Backward-compat: with no classification passed (or an empty one), the
    # predicate degrades permissive — no mismatch finding is manufactured.
    issue = _make_issue(
        title="[Feature] deliver the widget",
        body="EPIC: #1\n\n## What\nx.",
        labels=["type:bug", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    assert "classification.type.structural-mismatch" not in _labels(findings)


def test_a_board_alone_carries_no_axis_so_the_kit_labels_are_required(
    vi, issue_types, titles, body_format, board_config
) -> None:
    """The board flag says only that a board exists (DEC-062 point 1): with no
    map, priority and workstream stay on the kit's own labels, board or no board."""
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        labels=["type:feature"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=board_config,
    )
    assert "classification.priority.missing" in _labels(findings)
    assert "classification.workstream.missing" in _labels(findings)


def test_axes_the_map_binds_to_the_board_require_no_labels(
    vi, issue_types, titles, body_format, board_config
) -> None:
    """Where the map binds priority and workstream `board: true`, they live on
    board fields, not labels."""
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        labels=["type:feature"],
    )
    smap = vi.axis_labels.SubstrateMap(
        axes={
            "type": {"kit-label": True},
            "priority": {"board": True},
            "workstream": {"board": True},
        }
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=board_config,
        substrate_map=smap,
    )
    assert "classification.priority.missing" not in _labels(findings)
    assert "classification.workstream.missing" not in _labels(findings)


# --- assignment ------------------------------------------------------


def test_missing_assignee_is_warning(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        labels=["type:feature", "priority:Medium", "workstream:cli"],
        assignees=[],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    assignment_findings = [f for f in findings if f.label == "assignment.missing"]
    assert len(assignment_findings) == 1
    assert assignment_findings[0].severity == "warning"


# --- body required sections ------------------------------------------


def test_missing_required_section_is_hard_reject(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=(
            "Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n"
            # Missing ## Doc impact
        ),
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    body_findings = [f for f in findings if f.label == "body.required-section"]
    assert len(body_findings) == 1
    assert "Doc impact" in body_findings[0].detail
    assert body_findings[0].severity == "hard-reject"


def test_all_required_sections_present_clears_body_check(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    body_findings = [f for f in findings if f.label == "body.required-section"]
    assert body_findings == []


# --- parent-ref ------------------------------------------------------


def test_missing_parent_ref_first_line_is_hard_reject(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=(
            # Body opens directly with content; no parent-ref line.
            "## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."
        ),
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    assert "body.parent-ref" in _labels(findings)


def test_a_watch_issue_needs_no_parent_ref_first_line(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    """A watch issue, whose `## Deferred builds` section states a build's start,
    sits under no parent (DEC-087 point 2), so none is required of it."""
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=(
            "## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone.\n\n"
            "## Deferred builds\n\nWatches: once the reads repeat\n"
        ),
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    assert "body.parent-ref" not in _labels(findings)


def test_parent_ref_found_beneath_dec013_integration_marker(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    """DEC-013 (#763): a marked descendant carries `Integration: integration/<slug>`
    as its first body line, above the parent-ref. Validation must skip the marker
    and recognise the parent-ref on the next content line — NOT hard-reject the
    marker as a malformed first line (the bug #763 fixes)."""
    issue = _make_issue(
        title="[Task] Wire the claim seam into start-work",
        body=(
            "Integration: integration/508-multi-instance-ownership\n"
            "Feature: #510\n\n"
            "## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."
        ),
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    assert "body.parent-ref" not in _labels(findings)


def test_malformed_integration_marker_is_a_precise_hard_reject(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    """DEC-013 (#763) AC3: a first line that attempts the marker but is malformed
    hard-rejects as `body.integration-marker` naming the expected form — NOT the
    misleading `body.parent-ref` a fall-through would produce."""
    issue = _make_issue(
        title="[Task] Wire the claim seam into start-work",
        body=(
            "Integration: integration/Foo_Bar!!\n"
            "Feature: #510\n\n"
            "## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."
        ),
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    labels = _labels(findings)
    assert "body.integration-marker" in labels
    assert "body.parent-ref" not in labels


def test_epic_without_parent_ref_is_ok_because_parent_is_optional(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    issue = _make_issue(
        title="[EPIC] Migrate the legacy work-tracker into Projects v2",
        body="## Outcome\nThe thing happens.\n## Success criteria\n- [ ] x",
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    assert "body.parent-ref" not in _labels(findings)


def test_missing_parent_ref_degrades_to_warning_under_advisory_hierarchy(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    """DEC-036 D4: the body-format.yaml parent-ref rule is one of the two
    parent-requiredness rules `hierarchy: advisory` relaxes. A flat-tracker issue
    with NO machine-checkable parent-ref first line must NOT hard-reject at
    validate-issue — otherwise a flat adopter who files parentless through
    create-issue (advisory) hits a wall at the first transition. Under advisory
    the finding degrades to a warning (still surfaced, never gated)."""
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        # Body opens directly with content; no parent-ref line.
        body="## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone.",
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
        hierarchy=vi.axis_labels.HIERARCHY_ADVISORY,
    )
    parent_findings = [f for f in findings if f.label == "body.parent-ref"]
    # Still surfaced — but as a warning, NOT a hard-reject.
    assert len(parent_findings) == 1
    assert parent_findings[0].severity == vi.SEVERITY_WARNING
    # No hard-reject anywhere on the parent-ref axis under advisory.
    assert vi.SEVERITY_HARD_REJECT not in _severities(parent_findings)


def test_missing_parent_ref_still_hard_rejects_under_greenfield(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    """Greenfield parity (the other direction): with no substrate-map the
    hierarchy defaults to gated, so the SAME parentless body that degrades under
    advisory still hard-rejects. The default `hierarchy` arg is gated, so a caller
    that passes nothing gets the byte-unchanged greenfield gate."""
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body="## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone.",
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
        # hierarchy omitted ⇒ gated default (greenfield).
    )
    parent_findings = [f for f in findings if f.label == "body.parent-ref"]
    assert len(parent_findings) == 1
    assert parent_findings[0].severity == vi.SEVERITY_HARD_REJECT


# --- universal body rules --------------------------------------------


def test_h1_heading_in_body_is_hard_reject(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=(
            "Feature: #1\n\n"
            "# Forbidden h1\n"
            "## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."
        ),
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    assert "body.h1" in _labels(findings)


def test_h1_check_reads_no_line_in_a_fenced_block(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    """A shell comment in a fenced code block is no heading (#1932): the check
    create-issue now refuses on reads the body as validate-issue does."""
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=(
            "Feature: #1\n\n"
            "## What\nx\n```sh\n# a comment\n```\n"
            "## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."
        ),
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    assert "body.h1" not in _labels(findings)


def test_implementation_recipe_section_warns(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    """DEC-010: no `## Implementation` or `## How` recipe — a warning (#1932)."""
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=(
            "Feature: #1\n\n"
            "## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone.\n"
            "## How\nstep one\n"
        ),
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    recipe = [f for f in findings if f.label == "body.implementation-recipe"]
    assert [f.severity for f in recipe] == ["warning"]


# --- severity token parsing ------------------------------------------


def test_severity_from_token_extracts_hard_reject(vi) -> None:
    assert vi._severity_from_token("[validation-severity:hard-reject]") == "hard-reject"


def test_severity_from_token_extracts_warning(vi) -> None:
    assert vi._severity_from_token("[validation-severity:warning]") == "warning"


def test_severity_from_token_falls_back_to_warning_on_bad_input(vi) -> None:
    assert vi._severity_from_token(None) == "warning"
    assert vi._severity_from_token("garbage") == "warning"


# --- structural-type inference ---------------------------------------


def test_infer_structural_type_recognises_each_prefix(vi, issue_types) -> None:
    assert vi.infer_structural_type("[EPIC] x", issue_types) == "epic"
    assert vi.infer_structural_type("[Feature] x", issue_types) == "feature"
    assert vi.infer_structural_type("[Umbrella] x", issue_types) == "umbrella"
    assert vi.infer_structural_type("[Task] x", issue_types) == "task"


def test_infer_structural_type_returns_none_for_unknown_prefix(vi, issue_types) -> None:
    assert vi.infer_structural_type("Plain title", issue_types) is None
    assert vi.infer_structural_type("[Bug] something", issue_types) is None


# --- milestone parent-ref forms (new canonical vs. old deprecated) ---


@pytest.fixture
def issue_types_with_milestone_parent() -> dict:
    """Issue-types fixture where task permits milestone as a parent."""
    return {
        "types": {
            "task": {
                "title_prefix": "Task",
                "title_case": "title",
                "parent_issue_types": ["feature", "umbrella", "epic", "milestone"],
                "parent_ref_optional": False,
                "parent_ref_form": (
                    "Feature: #<N> or Umbrella: #<N> or EPIC: #<N>"
                    " or Milestone: [#<N>](../milestone/<N>)"
                ),
            },
        },
    }


@pytest.fixture
def titles_task_only() -> dict:
    return {"formats": {"issue-task": {"pattern": r"^\[Task\] .+$"}}}


@pytest.fixture
def body_format_task_only() -> dict:
    return {
        "bodies": {
            "task": {
                "required_sections": [
                    {"heading": "## What", "severity": "[validation-severity:hard-reject]"},
                    {
                        "heading": "## Acceptance criteria",
                        "severity": "[validation-severity:hard-reject]",
                    },
                    {"heading": "## Doc impact", "severity": "[validation-severity:hard-reject]"},
                ],
            },
        },
    }


def _task_issue_with_first_line(first_line: str) -> dict:
    return {
        "title": "[Task] Some task",
        "body": (
            f"{first_line}\n\n"
            "## What\nThing.\n"
            "## Acceptance criteria\n- [ ] x\n"
            "## Doc impact\nnone."
        ),
        "labels": [{"name": "type:feature"}],
        "assignees": [{"login": "alice"}],
    }


def test_new_milestone_parent_ref_is_accepted_clean(
    vi,
    issue_types_with_milestone_parent,
    titles_task_only,
    body_format_task_only,
    board_config,
) -> None:
    """New form `Milestone: [#6](../milestone/6)` must produce no parent-ref finding."""
    issue = _task_issue_with_first_line("Milestone: [#6](../milestone/6)")
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types_with_milestone_parent,
        titles=titles_task_only,
        body_format=body_format_task_only,
        config=board_config,
    )
    parent_findings = [f for f in findings if "parent-ref" in f.label]
    assert parent_findings == [], f"unexpected findings: {parent_findings}"


def test_old_milestone_parent_ref_yields_warning(
    vi,
    issue_types_with_milestone_parent,
    titles_task_only,
    body_format_task_only,
    board_config,
) -> None:
    """Old form `Milestone: #6` must be accepted but produce a deprecation warning."""
    issue = _task_issue_with_first_line("Milestone: #6")
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types_with_milestone_parent,
        titles=titles_task_only,
        body_format=body_format_task_only,
        config=board_config,
    )
    parent_findings = [f for f in findings if "parent-ref" in f.label]
    assert len(parent_findings) == 1, f"expected 1 finding, got: {parent_findings}"
    assert parent_findings[0].severity == "warning"
    assert parent_findings[0].label == "body.parent-ref.milestone-old-form"


def test_malformed_milestone_parent_ref_is_hard_reject(
    vi,
    issue_types_with_milestone_parent,
    titles_task_only,
    body_format_task_only,
    board_config,
) -> None:
    """A truly malformed milestone ref (neither old nor new form) must hard-reject."""
    issue = _task_issue_with_first_line("Milestone: milestone/6")
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types_with_milestone_parent,
        titles=titles_task_only,
        body_format=body_format_task_only,
        config=board_config,
    )
    parent_findings = [f for f in findings if f.label == "body.parent-ref"]
    assert len(parent_findings) == 1
    assert parent_findings[0].severity == "hard-reject"


def test_new_milestone_form_number_must_match_in_text_and_link(
    vi,
    issue_types_with_milestone_parent,
    titles_task_only,
    body_format_task_only,
    board_config,
) -> None:
    """The regex requires the same N in `[#N]` and `../milestone/N`.

    Mismatched numbers (`[#6](../milestone/7)`) must hard-reject.
    """
    issue = _task_issue_with_first_line("Milestone: [#6](../milestone/7)")
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types_with_milestone_parent,
        titles=titles_task_only,
        body_format=body_format_task_only,
        config=board_config,
    )
    # Mismatched: back-reference fails, old form doesn't match either → hard-reject.
    parent_findings = [f for f in findings if "parent-ref" in f.label]
    assert len(parent_findings) == 1
    assert parent_findings[0].severity == "hard-reject"


# ---- placeholder detection (DEC-031) --------------------------------

CAPABILITY_ROOT = REPO_ROOT / ".pkit" / "capabilities" / "project-management"


@pytest.fixture
def body_format_with_checkboxes() -> dict:
    """body-format fixture that declares has_checkboxes: true for task sections."""
    return {
        "bodies": {
            "task": {
                "required_sections": [
                    {
                        "heading": "## What",
                        "severity": "[validation-severity:hard-reject]",
                        "has_checkboxes": False,
                        "purpose": "What",
                    },
                    {
                        "heading": "## Acceptance criteria",
                        "severity": "[validation-severity:hard-reject]",
                        "has_checkboxes": True,
                        "purpose": "Criteria",
                    },
                    {
                        "heading": "## Doc impact",
                        "severity": "[validation-severity:hard-reject]",
                        "has_checkboxes": False,
                        "purpose": "Docs",
                    },
                ],
            },
            "epic": {
                "required_sections": [
                    {
                        "heading": "## Outcome",
                        "severity": "[validation-severity:hard-reject]",
                        "has_checkboxes": False,
                        "purpose": "Outcome",
                    },
                    {
                        "heading": "## Success criteria",
                        "severity": "[validation-severity:hard-reject]",
                        "has_checkboxes": True,
                        "purpose": "Criteria",
                    },
                ],
            },
        },
    }


def _make_full_task_issue(body: str, labels: list[str] | None = None) -> dict:
    """Helper: task issue with the given body."""
    return {
        "title": "[Task] Some authored task",
        "body": body,
        "labels": [{"name": lbl} for lbl in (labels or ["type:feature"])],
        "assignees": [{"login": "alice"}],
    }


# -- authored body passes without placeholder findings ----------------


def test_authored_task_body_no_placeholder_findings(
    vi,
    issue_types,
    titles,
    body_format_with_checkboxes,
    board_config,
) -> None:
    """A fully authored body with filled checkbox items produces no placeholder findings."""
    body = (
        "Feature: #1\n\n"
        "## What\n"
        "Implement the frobnication layer.\n\n"
        "## Acceptance criteria\n"
        "- [x] The frobnication layer is installed.\n"
        "- [x] Tests pass.\n\n"
        "## Doc impact\n"
        "No doc impact: internal refactor only.\n"
    )
    issue = _make_full_task_issue(body)
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format_with_checkboxes,
        config=board_config,
        capability_root=CAPABILITY_ROOT,
        phase="transition",
    )
    placeholder_findings = [f for f in findings if f.label.startswith("body.placeholder")]
    assert placeholder_findings == [], f"unexpected: {placeholder_findings}"


# -- raw skeleton: empty checkbox section → hard-reject at transition --


def test_empty_checkbox_section_is_hard_reject_at_transition(
    vi,
    issue_types,
    titles,
    body_format_with_checkboxes,
    board_config,
) -> None:
    """A required checkbox section with zero filled items is a hard-reject at transition."""
    body = (
        "Feature: #1\n\n"
        "## What\n"
        "The concrete change being made. Outcome-focused, not implementation-focused.\n\n"
        "## Acceptance criteria\n"
        "- [ ]\n"
        "- [ ]\n\n"
        "## Doc impact\n"
        "- [ ]\n"
    )
    issue = _make_full_task_issue(body)
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format_with_checkboxes,
        config=board_config,
        capability_root=CAPABILITY_ROOT,
        phase="transition",
    )
    cb_findings = [f for f in findings if f.label == "body.placeholder.empty-checkbox-section"]
    assert len(cb_findings) >= 1, f"expected at least one finding, got: {findings}"
    assert all(f.severity == "hard-reject" for f in cb_findings)


# -- raw skeleton: empty checkbox section → warning at create ----------


def test_empty_checkbox_section_is_warning_at_create(
    vi,
    issue_types,
    titles,
    body_format_with_checkboxes,
    board_config,
) -> None:
    """A required checkbox section with zero filled items is only a warning at create."""
    body = (
        "Feature: #1\n\n"
        "## What\n"
        "The concrete change being made. Outcome-focused, not implementation-focused.\n\n"
        "## Acceptance criteria\n"
        "- [ ]\n"
        "- [ ]\n\n"
        "## Doc impact\n"
        "- [ ]\n"
    )
    issue = _make_full_task_issue(body)
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format_with_checkboxes,
        config=board_config,
        capability_root=CAPABILITY_ROOT,
        phase="create",
    )
    cb_findings = [f for f in findings if f.label == "body.placeholder.empty-checkbox-section"]
    assert len(cb_findings) >= 1, f"expected at least one finding, got: {findings}"
    assert all(f.severity == "warning" for f in cb_findings), (
        f"expected all warnings at create phase, got: {[f.severity for f in cb_findings]}"
    )


# -- lenient: trailing empty box alongside filled items is OK ----------


def test_trailing_empty_checkbox_alongside_filled_items_is_ok(
    vi,
    issue_types,
    titles,
    body_format_with_checkboxes,
    board_config,
) -> None:
    """A section with some filled and some empty checkboxes must NOT trigger the signal."""
    body = (
        "Feature: #1\n\n"
        "## What\n"
        "Implement the frobnication layer.\n\n"
        "## Acceptance criteria\n"
        "- [x] The frobnication layer is installed.\n"
        "- [ ] Leftover empty box.\n\n"  # trailing empty — lenient rule: should pass
        "## Doc impact\n"
        "No doc impact: internal refactor only.\n"
    )
    issue = _make_full_task_issue(body)
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format_with_checkboxes,
        config=board_config,
        capability_root=CAPABILITY_ROOT,
        phase="transition",
    )
    cb_findings = [f for f in findings if f.label == "body.placeholder.empty-checkbox-section"]
    assert cb_findings == [], f"unexpected findings: {cb_findings}"


# -- placeholder prose: surviving template text → warning -------------


def test_surviving_template_prose_is_warning(
    vi,
    issue_types,
    titles,
    body_format_with_checkboxes,
    board_config,
) -> None:
    """A body still containing the template's placeholder prose emits a warning."""
    # Use the literal placeholder prose from Task.md:
    # "The concrete change being made. Outcome-focused, not implementation-focused."
    body = (
        "Feature: #1\n\n"
        "## What\n"
        "The concrete change being made. Outcome-focused, not implementation-focused.\n\n"
        "## Acceptance criteria\n"
        "- [x] Something real.\n\n"
        "## Doc impact\n"
        "No doc impact: internal refactor only.\n"
    )
    issue = _make_full_task_issue(body)
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format_with_checkboxes,
        config=board_config,
        capability_root=CAPABILITY_ROOT,
        phase="transition",
    )
    prose_findings = [f for f in findings if f.label == "body.placeholder.template-prose"]
    assert len(prose_findings) == 1, f"expected 1 prose finding, got: {findings}"
    assert prose_findings[0].severity == "warning"


# -- no false positive when capability_root is None -------------------


def test_no_placeholder_check_when_no_capability_root(
    vi,
    issue_types,
    titles,
    body_format_with_checkboxes,
    board_config,
) -> None:
    """When capability_root is None the placeholder check is skipped (no crash)."""
    body = (
        "Feature: #1\n\n"
        "## What\n"
        "The concrete change being made. Outcome-focused, not implementation-focused.\n\n"
        "## Acceptance criteria\n"
        "- [ ]\n\n"
        "## Doc impact\n"
        "- [ ]\n"
    )
    issue = _make_full_task_issue(body)
    # Should not raise, and should produce no placeholder findings.
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format_with_checkboxes,
        config=board_config,
        capability_root=None,  # explicitly no root
        phase="transition",
    )
    placeholder_findings = [f for f in findings if f.label.startswith("body.placeholder")]
    assert placeholder_findings == []


# --- brownfield type-presence (substrate-map bound to title-prefix) ----
# #553: validate-issue's type-presence gate must route through the SAME
# substrate-map seam pre-check uses. When `type` is bound to the adopter's own
# substrate (title-prefix), no kit `type:*` label is written, so demanding one
# false-fails every issue while pre-check on the same repo reports the axis
# served. These pin the fix and the greenfield parity (the other direction).


@pytest.fixture(scope="module")
def precheck():
    """Load pre-check.py as a module — for the gate-agreement disposition test."""
    script_path = (
        REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts" / "pre-check.py"
    )
    module_name = "pm_pre_check_under_test"
    spec = importlib.util.spec_from_file_location(module_name, script_path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def brownfield_type_prefix_map(vi):
    """A substrate-map binding `type` to the adopter's title-prefix substrate.

    The brownfield shape #553 is about: `type` served via `title-prefix`, so the
    kit writes no `type:*` label (never-write-an-unmanaged-label). A present map
    means the seam is in effect — `axis_expects_kit_labels("type", map)` is False.
    """
    return vi.axis_labels.SubstrateMap(
        axes={
            "type": {
                "title-prefix": {
                    "remap": {
                        # The adopter's OWN bracket prefixes (as the shipped AUJ
                        # reference declares them) — note `epic` is `[Epic]`, NOT
                        # the kit's rendered `[EPIC]`. That divergence is the R1
                        # false-reject: the kit vocabulary would fail `[Epic]`.
                        "task": "[Task]",
                        "epic": "[Epic]",
                        "umbrella": "[Umbrella]",
                        "feature": "[Feature]",
                    }
                }
            }
        }
    )


@pytest.fixture
def brownfield_type_label_map(vi):
    """A substrate-map binding `type` to an adopter LABEL remap.

    The G1 shape: `type` served via a value→label remap onto the adopter's own
    labels (not the kit `type:*`). Presence must be checked against those remapped
    labels — a missing one is a genuine missing-value (hard-reject), a present one
    is clean.
    """
    return vi.axis_labels.SubstrateMap(
        axes={
            "type": {
                "label": {
                    "remap": {
                        "feature": "kind/feature",
                        "epic": "kind/epic",
                        "task": "kind/task",
                        "umbrella": "kind/umbrella",
                    }
                }
            }
        }
    )


def test_brownfield_no_type_label_does_not_hard_reject(
    vi, issue_types, titles, body_format, board_config, brownfield_type_prefix_map
) -> None:
    """(a) Brownfield: a correctly-prefixed issue with ZERO `type:*` labels does
    NOT emit `classification.type.missing`; it relies on the parsed structural
    type. Board config so unrelated priority/workstream label demands stay out of
    the way — the assertion is scoped to the type axis (the #553 fix)."""
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        labels=[],  # no kit labels at all — a real brownfield tracker
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=board_config,
        substrate_map=brownfield_type_prefix_map,
    )
    assert "classification.type.missing" not in _labels(findings)
    # And it validates clean overall (no blocking findings) — the type axis is
    # satisfied by the [Task] prefix, everything else is in order.
    blocking = [
        f for f in findings if f.severity in (vi.SEVERITY_HARD_REJECT, vi.SEVERITY_BYPASSABLE)
    ]
    assert blocking == [], f"unexpected blocking findings: {_labels(findings)}"


def test_greenfield_missing_type_label_still_hard_rejects(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    """(b) Greenfield parity: with no substrate-map (or `type` served by kit
    labels), a missing `type:*` label is still a hard-reject — unchanged."""
    issue = _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        labels=["priority:Medium", "workstream:cli"],  # no type:*
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
        substrate_map=None,  # greenfield, explicit
    )
    assert "classification.type.missing" in _labels(findings)


def test_dec011_cross_check_still_fires_greenfield(
    vi, issue_types, titles, body_format, classification, label_fallback_config
) -> None:
    """(c) DEC-011 kind/structural cross-check still fires in greenfield: a
    [Feature] carrying `type:bug` is the mismatch, reported at --phase create."""
    issue = _make_issue(
        title="[Feature] deliver the widget",
        body="EPIC: #1\n\n## What\nx.",
        labels=["type:bug", "priority:Medium", "workstream:cli"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        classification=classification,
        config=label_fallback_config,
        phase=vi.PHASE_CREATE,
        substrate_map=None,
    )
    assert "classification.type.structural-mismatch" in _labels(findings)


def test_dec011_cross_check_demands_no_label_in_brownfield(
    vi,
    issue_types,
    titles,
    body_format,
    classification,
    board_config,
    brownfield_type_prefix_map,
) -> None:
    """(c, other direction) In brownfield the cross-check has no `type:*` label to
    evaluate — it must neither fire the mismatch nor newly-demand a label. A
    [Feature] with zero labels is clean on the type axis."""
    issue = _make_issue(
        title="[Feature] deliver the widget",
        body="EPIC: #1\n\n## What\nx.",
        labels=[],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        classification=classification,
        config=board_config,
        phase=vi.PHASE_CREATE,
        substrate_map=brownfield_type_prefix_map,
    )
    assert "classification.type.missing" not in _labels(findings)
    assert "classification.type.structural-mismatch" not in _labels(findings)


def test_brownfield_bad_prefix_surfaces_title_format_not_label_error(
    vi, issue_types, titles, body_format, board_config, brownfield_type_prefix_map
) -> None:
    """(d) Brownfield with a bad/absent title prefix: the REAL error surfaces —
    title.format (the type can't be inferred) — NOT a spurious type-label error.
    The prefix, not a label, is the type substrate here, so a broken prefix is
    the thing to report."""
    issue = _make_issue(
        title="Random title with no prefix",
        body="Feature: #1\n\n## What\nx.",
        labels=[],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=board_config,
        substrate_map=brownfield_type_prefix_map,
    )
    assert "title.format" in _labels(findings)
    assert "classification.type.missing" not in _labels(findings)


def test_validate_issue_and_pre_check_agree_on_type_disposition(
    vi, precheck, brownfield_type_prefix_map
) -> None:
    """Gate-agreement (the #553 acceptance): validate-issue and pre-check must
    reach the SAME "are kit type labels required?" disposition on the same repo.

    Both now route through the one carriage accessor
    ([project-management:DEC-051-axis-carriage-activation] decision point 4), so
    they cannot disagree — and the agreement is pinned across the board flag too,
    which is the axis of disagreement the accessor exists to close. `type` is
    never board-carried, so the flag must not move either gate's answer."""
    no_board: dict = {}
    board = {"has_projects_v2_board": True}
    # Brownfield: a present map binding type→title-prefix ⇒ kit labels NOT required.
    assert (
        vi.axis_carriage.expects_kit_labels("type", no_board, brownfield_type_prefix_map) is False
    )
    # Greenfield: no map ⇒ kit labels ARE required, both agree.
    assert vi.axis_carriage.expects_kit_labels("type", no_board, None) is True
    # And they agree value-for-value across both substrates AND both flag
    # settings (one source of truth, asked by one accessor).
    for config in (no_board, board):
        for smap in (None, brownfield_type_prefix_map):
            assert vi.axis_carriage.expects_kit_labels(
                "type", config, smap
            ) == precheck.axis_carriage.expects_kit_labels("type", config, smap)
    # `type` is always a label: the flag never claims it.
    assert vi.axis_carriage.expects_kit_labels("type", board, None) is True


# --- R1: title-prefix inference is substrate-aware ---------------------
# The blocker #553 exists to remove, one check earlier than the label gate: an
# adopter's `[Epic]` prefix (bound in substrate-map.yaml) diverges from the kit's
# rendered `[EPIC]`, so the old kit-vocabulary `title.format` hard-rejected it.


def test_brownfield_adopter_epic_prefix_validates_clean(
    vi, issue_types, titles, body_format, board_config, brownfield_type_prefix_map
) -> None:
    """(R1) An AUJ-style `[Epic]` title (adopter prefix ≠ the kit's `[EPIC]`),
    zero labels, validates clean — the structural type resolves via the adopter's
    declared prefixes, not the kit vocabulary. This is the R1 false-reject closed."""
    issue = _make_issue(
        title="[Epic] Stand up the sandbox backbone",
        body=(
            "Parent: #1\n\n"
            "## Outcome\nDe-risk the backbone.\n"
            "## Success criteria\n- [ ] the sandbox boots.\n"
        ),
        labels=[],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=board_config,
        substrate_map=brownfield_type_prefix_map,
    )
    assert "title.format" not in _labels(findings)
    assert "title.pattern" not in _labels(findings)  # kit regex does not apply
    blocking = [
        f for f in findings if f.severity in (vi.SEVERITY_HARD_REJECT, vi.SEVERITY_BYPASSABLE)
    ]
    assert blocking == [], f"unexpected blocking findings: {_labels(findings)}"


def test_brownfield_adopter_epic_infers_structural_type_via_seam(
    vi, issue_types, brownfield_type_prefix_map
) -> None:
    """The `[Epic]` prefix resolves to the `epic` structural type through the seam
    (not the kit `[EPIC]`), and the kit vocabulary would NOT have matched it."""
    assert (
        vi.infer_structural_type("[Epic] x", issue_types, substrate_map=brownfield_type_prefix_map)
        == "epic"
    )
    # The kit greenfield vocabulary renders `[EPIC]`, so it does NOT match `[Epic]`.
    assert vi.infer_structural_type("[Epic] x", issue_types, substrate_map=None) is None


def test_brownfield_unknown_prefix_hard_rejects_undeterminable_type(
    vi, issue_types, titles, body_format, board_config, brownfield_type_prefix_map
) -> None:
    """(b, architect ruling) A title matching NONE of the adopter's declared
    prefixes resolves to no structural type — an undeterminable close-gate
    failure. It surfaces the REAL error (`title.format`, not a spurious label
    error) and HARD-REJECTS, exactly as greenfield hard-rejects an unknown prefix
    and as the label-remap arm hard-rejects a missing remapped label; only the
    message vocabulary differs, naming the adopter's declared prefixes."""
    issue = _make_issue(
        title="[Spike] not an adopter prefix",
        body="Parent: #1\n\n## What\nx.",
        labels=[],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=board_config,
        substrate_map=brownfield_type_prefix_map,
    )
    title_format = [f for f in findings if f.label == "title.format"]
    assert title_format, "expected the real title.format error to surface"
    assert title_format[0].severity == vi.SEVERITY_HARD_REJECT
    # Adopter vocabulary, not the kit's — names the declared prefixes.
    assert "adopter's declared" in title_format[0].detail
    assert "classification.type.missing" not in _labels(findings)


# --- G1: label-bound type axis gets a presence check ------------------


def test_brownfield_label_bound_type_missing_label_hard_rejects(
    vi, issue_types, titles, body_format, board_config, brownfield_type_label_map
) -> None:
    """(c, G1) `type` bound to a label remap: a missing remapped label is a
    genuine missing-value — hard-reject, exactly as greenfield gates a missing
    `type:*`. This closes the false-ACCEPT the incomplete cut left open."""
    issue = _make_issue(
        title="Add the widget",  # no prefix — type is label-carried here
        body="Parent: #1\n\n## What\nx.",
        labels=[],  # none of the adopter's remapped type labels present
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=board_config,
        substrate_map=brownfield_type_label_map,
    )
    type_missing = [f for f in findings if f.label == "classification.type.missing"]
    assert type_missing, "a label-bound type with no remapped label must be demanded"
    assert type_missing[0].severity == vi.SEVERITY_HARD_REJECT


def test_brownfield_label_bound_type_present_label_clean(
    vi, issue_types, titles, body_format, board_config, brownfield_type_label_map
) -> None:
    """(c) `type` bound to a label remap with a remapped label PRESENT — clean on
    the type axis (resolve_read reverse-maps `kind/feature` → `feature`)."""
    issue = _make_issue(
        title="Add the widget",
        body="Parent: #1\n\n## What\nx.",
        labels=["kind/feature"],  # an adopter-remapped type label
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=board_config,
        substrate_map=brownfield_type_label_map,
    )
    assert "classification.type.missing" not in _labels(findings)
    # And no spurious title finding — type is label-carried, not title-carried.
    assert "title.format" not in _labels(findings)


# --- gate-agreement across ALL type bindings (the #553 acceptance) -----


def test_gate_agreement_across_all_type_bindings(
    vi, precheck, brownfield_type_prefix_map, brownfield_type_label_map
) -> None:
    """validate-issue and pre-check reach the SAME type-substrate disposition on
    the same repo across every binding — kit-label, title-prefix (incl. the
    `[Epic]` vs kit `[EPIC]` mismatch), label-remap, derive, unsupported. Both
    route through the one carriage accessor, so they cannot drift.

    Proven at the two things the consumers share: the kit-label disposition
    (`axis_carriage.expects_kit_labels`, now the single answerer for both) and
    the title-prefix vocabulary (`axis_title_prefix_remap`, which validate-issue's
    inference and pre-check's alignment both read). The flag is held OFF here;
    the board-flag axis of agreement is pinned in
    `test_validate_issue_and_pre_check_agree_on_type_disposition`."""
    derive_map = vi.axis_labels.SubstrateMap(axes={"type": {"derive": {"from": "open-closed"}}})
    unsupported_map = vi.axis_labels.SubstrateMap(axes={"type": {"unsupported": True}})
    all_maps = {
        "greenfield": None,
        "title-prefix": brownfield_type_prefix_map,
        "label-remap": brownfield_type_label_map,
        "derive": derive_map,
        "unsupported": unsupported_map,
    }
    for name, smap in all_maps.items():
        # (1) kit-label disposition agrees between the two consumers.
        assert vi.axis_carriage.expects_kit_labels(
            "type", {}, smap
        ) == precheck.axis_carriage.expects_kit_labels("type", {}, smap), name
        # (2) both read the adopter's title-prefix vocabulary through the SAME
        # seam accessor — identical remap (or None) for every binding.
        assert vi.axis_labels.axis_title_prefix_remap(
            "type", smap
        ) == precheck.axis_labels.axis_title_prefix_remap("type", smap), name

    # Only greenfield expects the kit's own type labels.
    assert vi.axis_labels.axis_expects_kit_labels("type", None) is True
    for smap in (brownfield_type_prefix_map, brownfield_type_label_map, derive_map):
        assert vi.axis_labels.axis_expects_kit_labels("type", smap) is False

    # The `[Epic]` mismatch specifically: the adopter's `[Epic]` is in the vocab
    # both consumers validate against (so neither false-rejects it against the kit
    # `[EPIC]`), and validate-issue's reverse read resolves it to `epic`.
    remap = vi.axis_labels.axis_title_prefix_remap("type", brownfield_type_prefix_map)
    assert "[Epic]" in remap.values()
    assert (
        vi.axis_labels.resolve_title_prefix_read("type", "[Epic] x", brownfield_type_prefix_map)
        == "epic"
    )

    # The label-remap binding: both agree it is NOT kit-label-served, and
    # validate-issue reads the axis as label-bound (so it demands the remapped
    # label rather than skipping the axis — the G1 fix).
    assert precheck.axis_carriage.expects_kit_labels("type", {}, brownfield_type_label_map) is False
    assert vi.axis_labels.axis_is_label_bound("type", brownfield_type_label_map) is True


# --- board membership: read through the seam, three outcomes (#740, ADR-096) ---


_MANDATORY_STATE_BOARD = {
    "required_fields": {
        "board_membership": {"drift_severity": "[validation-severity:warning]"},
    }
}

_UNANSWERED = (
    "board #42 of acme did not answer: missing required scopes [read:project] "
    "(a credential the board answers, or a later try)"
)


def _membership_issue(state: str | None = "OPEN") -> dict:
    """Issue 7 as its read gives it, in ``state``; None leaves the state out."""
    issue = _make_issue(
        title="[Task] Wire the sandbox allowlist",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        labels=["type:feature"],
    )
    issue.update(id="I_7", number=7, url="https://github.com/acme/repo/issues/7")
    if state is not None:
        issue["state"] = state
    return issue


def _membership_findings(vi, issue_types, titles, body_format, config, lookup, *, issue=None):
    """Validator output for an adopter whose membership reader answers ``lookup``,
    on ``issue``, else on open issue 7."""
    return vi._validate_issue(
        issue=issue if issue is not None else _membership_issue(),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=config,
        mandatory_state=_MANDATORY_STATE_BOARD,
        membership=lambda config, issue: lookup,
    )


def test_board_membership_unanswered_is_unverified_not_missing(
    vi, issue_types, titles, body_format, board_config
) -> None:
    """A board that did not answer is reported as that, in the seam's words, and
    never as an issue off the board ([pkit:ADR-096] point 5). A check that passed
    on a value it could not read would be indistinguishable from no check."""
    lookup = vi.board_fields.ItemLookup(ok=False, error=_UNANSWERED)
    findings = _membership_findings(vi, issue_types, titles, body_format, board_config, lookup)
    unverified = [f for f in findings if f.label == "board_membership.unverified"]
    assert len(unverified) == 1
    assert _UNANSWERED in unverified[0].detail
    assert "NOT a report that the issue is off the board" in unverified[0].detail
    assert "board_membership.missing" not in _labels(findings)


def test_board_membership_unanswered_is_dec019_drift_severity(
    vi, issue_types, titles, body_format, board_config
) -> None:
    """Reported at DEC-019's OWN drift_severity (warning), which lets the issue
    through, so the check exits as it does: a fault of the check's credential is
    none of the issue's ([pkit:ADR-096] point 5)."""
    lookup = vi.board_fields.ItemLookup(ok=False, error=_UNANSWERED)
    findings = _membership_findings(vi, issue_types, titles, body_format, board_config, lookup)
    unverified = [f for f in findings if f.label == "board_membership.unverified"]
    assert [f.severity for f in unverified] == [vi.SEVERITY_WARNING]


def test_board_membership_answered_with_no_card_is_missing(
    vi, issue_types, titles, body_format, board_config
) -> None:
    """The board answered, a witness showing it, and the issue has no card: the
    drift DEC-019 names, with the sync run for the issue as what adds its card
    (DEC-072 point 4)."""
    lookup = vi.board_fields.ItemLookup(ok=True, item_id=None)
    findings = _membership_findings(vi, issue_types, titles, body_format, board_config, lookup)
    labels = _labels(findings)
    assert "board_membership.missing" in labels
    assert "board_membership.unverified" not in labels
    missing = next(f for f in findings if f.label == "board_membership.missing")
    assert missing.detail.endswith(" `pkit pm sync-board 7` adds its card.")


@pytest.mark.parametrize(
    "state", [pytest.param("CLOSED", id="closed"), pytest.param(None, id="state-not-read")]
)
def test_board_membership_missing_names_no_sync_unless_the_issue_is_open(
    vi, issue_types, titles, body_format, board_config, state
) -> None:
    """The sync gives a closed issue no card, so a closed issue's missing card
    names no sync; nor does a read that does not show the issue open (DEC-072
    point 4)."""
    lookup = vi.board_fields.ItemLookup(ok=True, item_id=None)
    findings = _membership_findings(
        vi, issue_types, titles, body_format, board_config, lookup, issue=_membership_issue(state)
    )
    missing = next(f for f in findings if f.label == "board_membership.missing")
    assert missing.detail == (
        "issue is not on the configured Projects v2 board. Mandatory per DEC-019."
    )


def test_the_issues_read_asks_its_number_and_state(vi, monkeypatch) -> None:
    """The issue's read asks its number and state, by which a missing card's
    finding names the sync, run for the issue, and only for an open one (DEC-072
    point 4)."""
    asked: list[str] = []
    monkeypatch.setattr(vi, "gh_get_issue", lambda n, config, *, fields: asked.append(fields))
    vi._gh_get_issue(7, {})
    assert asked and {"number", "state"} <= set(asked[0].split(","))


def test_board_membership_with_a_card_is_clean(
    vi, issue_types, titles, body_format, board_config
) -> None:
    lookup = vi.board_fields.ItemLookup(ok=True, item_id="PVTI_7")
    labels = _labels(
        _membership_findings(vi, issue_types, titles, body_format, board_config, lookup)
    )
    assert "board_membership.missing" not in labels
    assert "board_membership.unverified" not in labels


def test_label_only_adopter_makes_no_membership_call(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    """No board configured ⇒ the branch never runs: label-only adopters see no
    new finding and no call ([pkit:ADR-096] point 5; ADR-053 point 3)."""

    def no_call(config, issue):
        raise AssertionError("a project with no board makes no membership call")

    issue = _make_issue(
        title="[Task] Wire the sandbox allowlist",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    labels = _labels(
        vi._validate_issue(
            issue=issue,
            issue_types=issue_types,
            titles=titles,
            body_format=body_format,
            config=label_fallback_config,
            mandatory_state=_MANDATORY_STATE_BOARD,
            membership=no_call,
        )
    )
    assert "board_membership.unverified" not in labels
    assert "board_membership.missing" not in labels


def test_a_state_issue_with_no_card_is_left_out_of_the_membership_check(
    vi, issue_types, titles, body_format, board_config
) -> None:
    """A state issue holds no work and takes no card, so the check reports no
    card missing on one, and reads none ([project-management:DEC-058-state-issues]
    point 3)."""

    def no_call(config, issue):
        raise AssertionError("a state issue's card is not read")

    issue = _membership_issue()
    issue["body"] = "<!-- pkit:state-issue v=1 kind=seat key=builder-1 -->\n\nThe seat's holder."
    labels = _labels(
        vi._validate_issue(
            issue=issue,
            issue_types=issue_types,
            titles=titles,
            body_format=body_format,
            config=board_config,
            mandatory_state=_MANDATORY_STATE_BOARD,
            membership=no_call,
        )
    )
    assert "board_membership.missing" not in labels
    assert "board_membership.unverified" not in labels


def test_the_issues_read_asks_no_list_of_its_cards(vi, monkeypatch) -> None:
    """The issue's own list of cards names no board, so the membership check
    never reads it ([pkit:ADR-096] point 5): the issue's read asks its node id
    and url instead, by which the seam reads its card."""
    asked: list[str] = []
    monkeypatch.setattr(vi, "gh_get_issue", lambda n, config, *, fields: asked.append(fields))
    vi._gh_get_issue(7, {})
    assert asked and "projectItems" not in asked[0]
    assert {"id", "url"} <= set(asked[0].split(","))


class _MembershipBoard(GraphBoard):
    """Board #42 of acme, holding the cards a test gives it; issue `I_<n>` lies
    in repository `R_repo`, and the page lists every issue given, newest first."""

    def __init__(self, cards: dict[str, bool], *, archived: tuple[str, ...] = ()) -> None:
        super().__init__(node="PVT_42", number=42, owner="acme")
        self.cards = cards
        self.archived = set(archived)

    def own_cards(self, issue_id, value_field):
        if issue_id not in self.cards:
            return None
        return (
            [{"id": f"PVTI_{issue_id}", "project": {"id": self.node}}]
            if self.cards[issue_id]
            else []
        )

    def repository_of(self, issue_id):
        return "R_repo" if issue_id in self.cards else None

    def recent_issues(self, repository_id, order):
        return sorted(self.cards, reverse=True) if repository_id == "R_repo" else []


def _read_membership(vi, monkeypatch, board: GraphBoard, config: dict, issue_id: str = "I_7"):
    calls: list[list[str]] = []

    def gh(argv, config, **kwargs):
        calls.append(list(argv))
        assert is_seam_read(argv), argv
        return board.reply(argv)

    monkeypatch.setattr(vi.board_fields, "gh_run", gh)
    issue = {"id": issue_id, "url": "https://github.com/acme/repo/issues/7"}
    return vi._read_membership(config, issue), calls


def test_membership_reads_an_archived_card_as_on_the_board(vi, monkeypatch, board_config) -> None:
    board = _MembershipBoard({"I_7": True}, archived=("I_7",))
    lookup, calls = _read_membership(vi, monkeypatch, board, board_config)
    assert lookup.ok and lookup.item_id == "PVTI_I_7"
    assert len(calls) == 1 and "includeArchived: true" in query_of(calls[0])


def test_membership_tells_no_card_only_with_a_witness(vi, monkeypatch, board_config) -> None:
    """The issue has no card, and another issue of its repository on the page
    shows one: the board answered, and the issue is off it."""
    board = _MembershipBoard({"I_7": False, "I_9": True})
    lookup, _calls = _read_membership(vi, monkeypatch, board, board_config)
    assert lookup.ok and lookup.item_id is None


def test_membership_with_no_witness_is_a_board_that_did_not_answer(
    vi, monkeypatch, board_config
) -> None:
    """No issue the read saw shows a card: an issue with no card cannot be told
    from one this credential cannot see, so the board did not answer, and the
    message names both causes ([pkit:ADR-096] point 1)."""
    board = _MembershipBoard({"I_7": False, "I_8": False})
    lookup, _calls = _read_membership(vi, monkeypatch, board, board_config)
    assert not lookup.ok
    assert "add it to the board" in (lookup.error or "")
    assert "a credential whose reads see the board's cards" in (lookup.error or "")


@pytest.mark.parametrize(
    ("setup", "says"),
    [
        ("fails", "missing required scopes [read:project]"),
        ("another-board", "Could not resolve to a node with the global id of 'PVT_stale'"),
        ("another-number", "the answer names board #42, not #43"),
        ("cards-error", "Resource not accessible by integration"),
    ],
)
def test_membership_where_the_board_did_not_answer_reports_why(
    vi, monkeypatch, board_config, setup, says
) -> None:
    """The board's own read failed, a stored node names no board the credential
    reads, or an error lies on the issue's cards: each is a board that did not
    answer, never an issue off the board."""
    board = _MembershipBoard({"I_7": True})
    config: dict[str, Any] = dict(board_config, gh={"default_owner": "acme"})
    if setup == "fails":
        board.failing["cards"] = "missing required scopes [read:project]"
    elif setup == "another-board":
        config["projects_v2_node_id"] = "PVT_stale"
    elif setup == "another-number":
        # A stored node of a board other than the configured number: the
        # answer names that board, so it is not the configured board's.
        config.update(projects_v2_board_id=43, projects_v2_node_id="PVT_42")
    else:
        board.placed["cards"] = "Resource not accessible by integration"
    lookup, _calls = _read_membership(vi, monkeypatch, board, config)
    assert not lookup.ok
    assert says in (lookup.error or "")


def test_membership_reads_the_board_under_the_repositorys_owner(
    vi, monkeypatch, board_config
) -> None:
    """With no `gh.default_owner`, the board is the repository's owner's, which
    the issue's url names, never the board of whoever runs `gh`."""
    board = _MembershipBoard({"I_7": True})
    lookup, calls = _read_membership(vi, monkeypatch, board, board_config)
    assert lookup.ok
    assert flag_value(calls[0], "owner") == "acme"


# --- no-board adopter with label-bound priority/workstream (#742) -----------


@pytest.fixture
def brownfield_priority_ws_label_map(vi):
    """A NO-BOARD brownfield map binding priority + workstream to the adopter's
    own labels (their native `P0/P1/P2` and `area/*`), with `type` left on the
    kit label.

    This is the shape that had no coverage and no alarm: `create-issue` wrote
    the REMAPPED label through the write seam while the presence gate demanded
    the kit `priority:*`, and pre-check's substrate-conflict check (#709) skips
    because there is no board.
    """
    return vi.axis_labels.SubstrateMap(
        axes={
            "priority": {"label": {"remap": {"High": "P0", "Medium": "P1", "Low": "P2"}}},
            "workstream": {"label": {"remap": {"cli": "area/cli", "docs": "area/docs"}}},
        }
    )


@pytest.fixture
def brownfield_type_only_map(vi):
    """A present map binding ONLY `type` — priority and workstream are OMITTED.

    Per DEC-036 D2 an omitted axis DEGRADES; it must not fall back to demanding
    kit labels the adopter may be unable to create.
    """
    return vi.axis_labels.SubstrateMap(
        axes={"type": {"label": {"remap": {"feature": "kind/feature", "task": "kind/task"}}}}
    )


def _no_board_labels(
    vi, issue_types, titles, body_format, label_fallback_config, *, labels, substrate_map
):
    issue = _make_issue(
        title="[Task] Wire the sandbox allowlist",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        labels=labels,
    )
    return _labels(
        vi._validate_issue(
            issue=issue,
            issue_types=issue_types,
            titles=titles,
            body_format=body_format,
            config=label_fallback_config,
            substrate_map=substrate_map,
        )
    )


def test_no_board_label_bound_axes_accept_the_remapped_labels(
    vi, issue_types, titles, body_format, label_fallback_config, brownfield_priority_ws_label_map
) -> None:
    """THE BUG (#742): the adopter's own `P1` / `area/cli` — what `create-issue`
    actually writes through the seam — must satisfy the gate. Before the fix the
    gate demanded the kit `priority:*` / `workstream:*`, so the writer and the
    reader disagreed and nothing detected it."""
    found = _no_board_labels(
        vi,
        issue_types,
        titles,
        body_format,
        label_fallback_config,
        labels=["type:feature", "P1", "area/cli"],
        substrate_map=brownfield_priority_ws_label_map,
    )
    assert "classification.priority.missing" not in found
    assert "classification.workstream.missing" not in found


def test_no_board_label_bound_axes_still_refuse_when_absent(
    vi, issue_types, titles, body_format, label_fallback_config, brownfield_priority_ws_label_map
) -> None:
    """The fix must not become a hole: a bound axis with NONE of the adopter's
    remapped labels is a genuine missing value — hard-reject, exactly as
    greenfield gates a missing kit label."""
    found = _no_board_labels(
        vi,
        issue_types,
        titles,
        body_format,
        label_fallback_config,
        labels=["type:feature"],
        substrate_map=brownfield_priority_ws_label_map,
    )
    assert "classification.priority.missing" in found
    assert "classification.workstream.missing" in found


def test_no_board_label_bound_does_not_demand_the_kit_label(
    vi, issue_types, titles, body_format, label_fallback_config, brownfield_priority_ws_label_map
) -> None:
    """The kit prefix is no longer demanded for a bound axis — the message must
    name the adopter's remap, not `priority:*`, so the diagnosis points at the
    substrate that actually carries the axis."""
    issue = _make_issue(
        title="[Task] Wire the sandbox allowlist",
        body=("Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."),
        labels=["type:feature"],
    )
    findings = vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
        substrate_map=brownfield_priority_ws_label_map,
    )
    detail = next(f.detail for f in findings if f.label == "classification.priority.missing")
    assert "substrate-map.yaml" in detail
    assert "priority:*" not in detail


def test_no_board_omitted_axis_degrades_not_kit_fallback(
    vi, issue_types, titles, body_format, label_fallback_config, brownfield_type_only_map
) -> None:
    """DEC-036 D2: an axis OMITTED from a present map degrades — it must not
    fall back to demanding kit labels the adopter may be unable to create. The
    old code demanded them, which is the same hazard D2 exists to prevent."""
    found = _no_board_labels(
        vi,
        issue_types,
        titles,
        body_format,
        label_fallback_config,
        labels=["kind/task"],
        substrate_map=brownfield_type_only_map,
    )
    assert "classification.priority.missing" not in found
    assert "classification.workstream.missing" not in found


def test_greenfield_no_board_behaviour_is_unchanged(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    """No map at all ⇒ byte-unchanged: kit labels demanded, same findings."""
    missing = _no_board_labels(
        vi,
        issue_types,
        titles,
        body_format,
        label_fallback_config,
        labels=["type:feature"],
        substrate_map=None,
    )
    assert "classification.priority.missing" in missing
    assert "classification.workstream.missing" in missing
    clean = _no_board_labels(
        vi,
        issue_types,
        titles,
        body_format,
        label_fallback_config,
        labels=["type:feature", "priority:Medium", "workstream:cli"],
        substrate_map=None,
    )
    assert "classification.priority.missing" not in clean
    assert "classification.workstream.missing" not in clean


def test_greenfield_multiple_kit_labels_still_reported(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    """The multiplicity check survives the refactor for the greenfield arm."""
    found = _no_board_labels(
        vi,
        issue_types,
        titles,
        body_format,
        label_fallback_config,
        labels=["type:feature", "priority:High", "priority:Low", "workstream:cli"],
        substrate_map=None,
    )
    assert "classification.priority.multiple" in found


# --- the READER half of the ordering inversion (#708, DEC-051 D4) --------
#
# The presence gate used to open `if not has_board:` — a board-versus-label
# decision taken BEFORE the seam was consulted, so under a configured board
# `priority` and `workstream` never reached the seam and the adopter's own
# binding was not consulted by the reader at all. #742 fixed the no-board half;
# these pin the half a configured board still hid.


def _board_labels(vi, issue_types, titles, body_format, board_config, *, labels, substrate_map):
    return _labels(
        vi._validate_issue(
            issue=_make_issue(
                title="[Task] Wire the sandbox allowlist",
                body=(
                    "Feature: #1\n\n"
                    "## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."
                ),
                labels=labels,
            ),
            issue_types=issue_types,
            titles=titles,
            body_format=body_format,
            config=board_config,
            substrate_map=substrate_map,
        )
    )


def test_board_with_a_label_binding_accepts_the_remapped_label(
    vi,
    issue_types,
    titles,
    body_format,
    board_config,
    brownfield_priority_ws_label_map,
) -> None:
    """THE REPORTED CONFIGURATION (#708): board flag on, map binds priority and
    workstream to the adopter's own labels. The writer already writes `P0` /
    `area/cli` through the seam; the reader must look there too."""
    found = _board_labels(
        vi,
        issue_types,
        titles,
        body_format,
        board_config,
        labels=["type:feature", "P1", "area/cli"],
        substrate_map=brownfield_priority_ws_label_map,
    )
    assert "classification.priority.missing" not in found
    assert "classification.workstream.missing" not in found
    # And nothing claims the axes are board-carried — the map said otherwise.
    assert "classification.priority.unverified" not in found


def test_board_with_a_label_binding_still_refuses_when_absent(
    vi,
    issue_types,
    titles,
    body_format,
    board_config,
    brownfield_priority_ws_label_map,
) -> None:
    """The silent miss, made loud: under a board this gate did not run at all, so
    an issue with NO value on either substrate passed clean. It is a genuine
    missing value — hard-reject, exactly as the no-board case gates it."""
    found = _board_labels(
        vi,
        issue_types,
        titles,
        body_format,
        board_config,
        labels=["type:feature"],
        substrate_map=brownfield_priority_ws_label_map,
    )
    assert "classification.priority.missing" in found
    assert "classification.workstream.missing" in found


def test_board_carried_axis_reports_unverified_not_missing(
    vi,
    issue_types,
    titles,
    body_format,
    board_config,
) -> None:
    """The map binds priority/workstream to the board. The gate must demand no
    kit label AND not claim the value is missing — it reports that it did not
    check. UNVERIFIED is not MISSING and is not satisfied either."""
    findings = vi._validate_issue(
        issue=_make_issue(
            title="[Task] Wire the sandbox allowlist",
            body=(
                "Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."
            ),
            labels=["type:feature"],
        ),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=board_config,
        substrate_map=vi.axis_labels.SubstrateMap(
            axes={"priority": {"board": True}, "workstream": {"board": True}}
        ),
    )
    found = _labels(findings)
    assert "classification.priority.missing" not in found
    assert "classification.workstream.missing" not in found
    assert "classification.priority.unverified" in found
    assert "classification.workstream.unverified" in found


def test_board_carried_unverified_is_a_warning_and_names_the_board(
    vi,
    issue_types,
    titles,
    body_format,
    board_config,
) -> None:
    """No new severity: `warning`, the same one DEC-019's board_membership drift
    knob resolves to for its own `.unverified`. And the message must say where the
    value lives and that the gate did not read it — an adopter sent to "add a
    priority label" for a board-carried axis learns to distrust the gate."""
    findings = vi._validate_issue(
        issue=_make_issue(
            title="[Task] Wire the sandbox allowlist",
            body=(
                "Feature: #1\n\n## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."
            ),
            labels=["type:feature"],
        ),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=board_config,
        substrate_map=vi.axis_labels.SubstrateMap(
            axes={"priority": {"board": True}, "workstream": {"board": True}}
        ),
    )
    unverified = next(f for f in findings if f.label == "classification.priority.unverified")
    assert unverified.severity == vi.SEVERITY_WARNING
    assert "board" in unverified.detail
    assert "UNVERIFIED" in unverified.detail
    assert "NOT a report that the value is missing" in unverified.detail


def test_board_declared_in_the_map_is_also_unverified(
    vi,
    issue_types,
    titles,
    body_format,
    board_config,
) -> None:
    """The `board: true` arm is the one way an axis reaches the board — one
    accessor, one answer."""
    smap = vi.axis_labels.SubstrateMap(axes={"priority": {"board": True}})
    found = _board_labels(
        vi,
        issue_types,
        titles,
        body_format,
        board_config,
        labels=["type:feature"],
        substrate_map=smap,
    )
    assert "classification.priority.unverified" in found
    # `workstream` is absent from a PRESENT map under a board: it degrades, as an
    # omitted axis does board or no board (DEC-062 point 2) — neither on the
    # board nor demanded as a label.
    assert "classification.workstream.unverified" not in found
    assert "classification.workstream.missing" not in found


def test_board_with_an_unsupported_axis_demands_nothing(
    vi,
    issue_types,
    titles,
    body_format,
    label_fallback_config,
) -> None:
    """No board and a present map marking the axis `unsupported`: nothing carries
    it, so nothing is demanded and nothing is reported unverified either — a
    degraded axis is not an unchecked one."""
    smap = vi.axis_labels.SubstrateMap(
        axes={"priority": {"unsupported": True}, "workstream": {"unsupported": True}}
    )
    found = _no_board_labels(
        vi,
        issue_types,
        titles,
        body_format,
        label_fallback_config,
        labels=["type:feature"],
        substrate_map=smap,
    )
    assert "classification.priority.missing" not in found
    assert "classification.priority.unverified" not in found
    assert "classification.workstream.missing" not in found
    assert "classification.workstream.unverified" not in found


# --- an existing issue under a parent its type may not sit under (#1313) --------
# validate-issue reports it — the issue is never rewritten. The parent judged is
# the one the containment seam resolves from the issue's record (the native
# parent wherever one was read, else the one the first line asserts), its type
# read with one more record read; both reads go through the real seam, answered
# here at `containment.read_issue_record`. A refused parent is a hard-reject at
# either phase, since `move-issue` refuses to move such an issue (the
# maintainer's decision on #1313), and the finding names the re-parent.


def _answer_records(vi, monkeypatch, records: dict) -> list[int]:
    """Answer the seam's record read from ``records`` — number → (title, native
    parent number or None, labels[, body]), or None for a read that fails;
    return the numbers read. An issue the table lacks reads as an untyped one."""
    asked: list[int] = []
    seam = vi.containment_graph.containment

    def fake(config, *, issue_number):
        number = int(issue_number)
        asked.append(number)
        answer = records.get(number, ("an untyped issue", None, ()))
        if answer is None:
            return seam.UnreadIssue("gh exited 1")
        title, native, labels, *body = answer
        issue = {
            "title": title,
            "body": body[0] if body else "",
            "labels": [{"name": n} for n in labels],
        }
        parent = seam.NativeParent(native) if native is not None else None
        return seam.IssueRecord(issue=issue, parent=parent)

    monkeypatch.setattr(seam, "read_issue_record", fake)
    return asked


def _validate_containment(vi, issue, *, issue_types, titles, body_format, config, **kw):
    return vi._validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=config,
        issue_number=42,
        **kw,
    )


_VALID_TASK_BODY = "## What\nx\n## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."


def _task(first_line: str) -> dict:
    return _make_issue(
        title="[Task] Install the Claude Code CLI inside the sandbox",
        body=f"{first_line}\n\n{_VALID_TASK_BODY}",
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )


def _containment(findings) -> list:
    return [f for f in findings if f.label == "body.parent-ref.containment"]


def _record_of(issue: dict, native: int | None = None) -> tuple:
    """Issue #42's own record, as the seam reads it: its title, its native parent,
    no labels, and the body the test validates."""
    return (issue["title"], native, (), issue["body"])


def test_an_issue_under_a_parent_its_type_may_not_sit_under_is_reported(
    vi, monkeypatch, issue_types, titles, body_format, label_fallback_config
) -> None:
    issue = _task("Feature: #7")
    asked = _answer_records(
        vi, monkeypatch, {42: _record_of(issue), 7: ("[Task] another", None, ())}
    )
    findings = _validate_containment(
        vi,
        issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
        phase="create",
    )

    assert asked == [42, 7], "the issue's record, then the parent's"
    found = _containment(findings)
    assert [f.severity for f in found] == [vi.SEVERITY_HARD_REJECT]
    assert found[0].detail.startswith(
        "the first line names #7 as the parent, and a task may not sit under #7, which is a task"
    )
    assert "body.parent-ref" not in _labels(findings), "the line's form is fine"


@pytest.mark.parametrize("phase", ["create", "transition"])
@pytest.mark.parametrize("hierarchy", ["gated", "advisory"])
def test_the_violation_is_hard_at_filing_and_at_a_transition(
    vi,
    monkeypatch,
    issue_types,
    titles,
    body_format,
    label_fallback_config,
    phase,
    hierarchy,
) -> None:
    """The graph carries no knob: `hierarchy: advisory` softens only whether a
    parent is required (DEC-036 D4). A violation already made is a hard-reject at
    a transition too, since `move-issue` refuses the move, and the finding names
    the re-parent that mends it."""
    issue = _make_issue(
        title="[Feature] A capability under a capability",
        body="EPIC: #7\n\n## What\nx\n",
        labels=["type:feature", "priority:Medium", "workstream:cli"],
    )
    _answer_records(
        vi, monkeypatch, {42: _record_of(issue), 7: ("[Feature] a capability", None, ())}
    )
    findings = _validate_containment(
        vi,
        issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
        phase=phase,
        hierarchy=hierarchy,
    )
    found = _containment(findings)
    assert [f.severity for f in found] == ["hard-reject"]
    assert found[0].detail.endswith(
        "Move #42 under an epic first: `pkit pm set-field 42 --parent <number>`."
    )


def test_a_native_parent_of_a_forbidden_type_is_reported_with_no_first_line(
    vi, monkeypatch, issue_types, titles, body_format, label_fallback_config
) -> None:
    issue = _task("## Context")
    _answer_records(
        vi, monkeypatch, {42: _record_of(issue, native=7), 7: ("[Task] another", None, ())}
    )
    findings = _validate_containment(
        vi,
        issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
        phase="create",
    )
    found = _containment(findings)
    assert [f.severity for f in found] == [vi.SEVERITY_HARD_REJECT]
    assert found[0].detail.startswith("#42's native parent is #7, and a task may not sit")


def test_a_stale_first_line_under_an_allowed_native_parent_draws_no_containment_finding(
    vi, monkeypatch, issue_types, titles, body_format, label_fallback_config
) -> None:
    """The first line names a Task, the native parent is a Feature: the native
    parent is judged alone, and the stale line is the seam's to settle."""
    issue = _task("Feature: #7")
    asked = _answer_records(
        vi,
        monkeypatch,
        {
            42: _record_of(issue, native=8),
            7: ("[Task] another", None, ()),
            8: ("[Feature] f", None, ()),
        },
    )
    findings = _validate_containment(
        vi,
        issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
        phase="create",
    )
    assert asked == [42, 8]
    assert not [f for f in findings if f.label.startswith("body.parent-ref.containment")]


def test_where_the_issues_record_cannot_be_read_the_first_line_parent_is_judged(
    vi, monkeypatch, issue_types, titles, body_format, label_fallback_config
) -> None:
    _answer_records(vi, monkeypatch, {42: None, 7: ("[Task] another", None, ())})
    findings = _validate_containment(
        vi,
        _task("Feature: #7"),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
        phase="create",
    )
    found = _containment(findings)
    assert [f.severity for f in found] == [vi.SEVERITY_HARD_REJECT]
    assert "#42's record could not be read" in found[0].detail


def test_a_parent_that_cannot_be_read_is_reported_unchecked_not_violated(
    vi, monkeypatch, issue_types, titles, body_format, label_fallback_config
) -> None:
    issue = _task("Umbrella: #7")
    _answer_records(vi, monkeypatch, {42: _record_of(issue), 7: None})
    findings = _validate_containment(
        vi,
        issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )

    assert _containment(findings) == []
    unchecked = [f for f in findings if f.label == "body.parent-ref.containment-unchecked"]
    assert [f.severity for f in unchecked] == [vi.SEVERITY_WARNING]
    assert unchecked[0].detail == (
        "the first line names #7 as the parent, but #7 could not be read (gh exited 1), "
        "so whether a task may sit under it cannot be checked."
    )


@pytest.mark.parametrize(
    "parent",
    [("[Feature] a capability", None, ()), ("an untyped issue", None, ())],
    ids=["allowed", "untyped"],
)
def test_an_allowed_or_untyped_parent_draws_no_containment_finding(
    vi, monkeypatch, issue_types, titles, body_format, label_fallback_config, parent
) -> None:
    issue = _task("Feature: #7")
    asked = _answer_records(vi, monkeypatch, {42: _record_of(issue), 7: parent})
    findings = _validate_containment(
        vi,
        issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    assert asked == [42, 7]
    assert not [f for f in findings if f.label.startswith("body.parent-ref.containment")]


@pytest.mark.parametrize(
    "first_line",
    [
        "Milestone: [#5](../milestone/5)",
        "Milestone: #5",
        "Feature: #42",
        "## What",
        "Related: #7",
    ],
    ids=["milestone", "old-milestone", "names-itself", "no-parent", "related"],
)
def test_no_parent_is_read_where_none_is_asserted(
    vi, monkeypatch, issue_types, titles, body_format, label_fallback_config, first_line
) -> None:
    issue = _task(first_line)
    asked = _answer_records(vi, monkeypatch, {42: _record_of(issue)})
    _validate_containment(
        vi,
        issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    assert asked == [42], "the issue's own record only"


_STORY = {"type": {"title-prefix": {"remap": {"feature": "[Story]", "task": "[Task]"}}}}
_TYPE_BY_LABEL = {"type": {"label": {"remap": {"bug": "kind/bug"}}}}


@pytest.mark.parametrize(
    ("axes", "child_title", "first_line", "parent", "reported"),
    [
        (_STORY, "[Story] A capability under a story", "EPIC: #9", "[Story] a story", True),
        (_STORY, "[Task] A task under a story here", "Feature: #9", "[Story] a story", False),
        (_STORY, "[Task] A task under a task here", "Feature: #9", "[Task] a task", True),
        (_TYPE_BY_LABEL, "[Task] A task under a bug report", "Feature: #9", "[Bug] Login", False),
    ],
    ids=["story-under-story", "task-under-story", "task-under-task", "type-by-label"],
)
def test_under_a_map_both_types_are_told_by_its_title_prefixes(
    vi,
    monkeypatch,
    issue_types,
    titles,
    body_format,
    label_fallback_config,
    axes,
    child_title,
    first_line,
    parent,
    reported,
) -> None:
    """The pair a writer refuses is the pair reported: under a map typing a
    Feature `[Story]`, a `[Story]` under a `[Story]` is a Feature under a Feature;
    where the map does not carry `type` in titles, no type is told and nothing
    is reported."""
    issue = _make_issue(title=child_title, body=f"{first_line}\n\n## What\nx\n", labels=[])
    _answer_records(vi, monkeypatch, {42: _record_of(issue), 9: (parent, None, ())})
    findings = _validate_containment(
        vi,
        issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
        phase="create",
        substrate_map=vi.axis_labels.SubstrateMap(axes=axes),
    )
    assert bool(_containment(findings)) is reported
    assert not [f for f in findings if f.label == "body.parent-ref.containment-unchecked"]


def test_without_the_issue_number_the_tracker_is_not_read(
    vi, monkeypatch, issue_types, titles, body_format, label_fallback_config
) -> None:
    asked = _answer_records(vi, monkeypatch, {})
    vi._validate_issue(
        issue=_task("Feature: #7"),
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        config=label_fallback_config,
    )
    assert asked == []


def _stage_main(vi, tmp_path, monkeypatch, *, map_text: str | None = None) -> None:
    import shutil
    from types import SimpleNamespace

    root = tmp_path / ".pkit" / "capabilities" / "project-management"
    shutil.copytree(
        REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "schemas",
        root / "schemas",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    (root / "project").mkdir(parents=True)
    (root / "project" / "config.yaml").write_text(
        "schema_version: 1\ndefault_branch: main\nworkstreams: [cli]\n", encoding="utf-8"
    )
    if map_text is not None:
        (root / "project" / "substrate-map.yaml").write_text(
            f"schema_version: 1\n{map_text}", encoding="utf-8"
        )
    monkeypatch.setattr(vi, "resolve_capability_root", lambda _explicit: root)
    monkeypatch.setattr(vi.bootstrap_gate, "enforce", lambda *a, **k: True)
    monkeypatch.setattr(vi, "check_membership", lambda *a: SimpleNamespace(allowed=True))
    # A Task's hints of a wait read the default branch through `pkit`; this check
    # reads none of them.
    monkeypatch.setattr(vi, "_wait_hints", lambda *a, **k: lambda _body, _number: [])


@pytest.mark.parametrize("phase", ["create", "transition"])
def test_main_reports_an_existing_violation_at_either_phase(
    vi, tmp_path, monkeypatch, capsys, phase
) -> None:
    """Through main(): the hard-reject makes the exit 1 at `--phase create` and at
    `--phase transition` alike."""
    import json

    _stage_main(vi, tmp_path, monkeypatch)
    issue = _task("Feature: #7")
    monkeypatch.setattr(vi, "_gh_get_issue", lambda _n, _config: issue)
    asked = _answer_records(
        vi,
        monkeypatch,
        {42: _record_of(issue), 7: ("[Bug] a kind-prefixed task", None, ())},
    )
    monkeypatch.setattr(sys, "argv", ["validate-issue", "42", "--json", "--phase", phase])

    code = vi.main()

    out = json.loads(capsys.readouterr().out)
    found = [f for f in out["findings"] if f["label"] == "body.parent-ref.containment"]
    assert asked == [42, 7]
    assert [f["severity"] for f in found] == ["hard-reject"]
    others = [f for f in out["findings"] if f["label"] != "body.parent-ref.containment"]
    assert not [f for f in others if f["severity"] != "warning"], "nothing else blocks"
    assert code == 1


# --- the hints of a wait on a Task (DEC-085 point 7) ---------------------------------


def test_the_hints_of_a_wait_are_read_for_a_task_alone(
    vi, issue_types, titles, body_format, label_fallback_config
) -> None:
    body = (
        "Feature: #1\n\n## What\nOnce #9 lands.\n"
        "## Acceptance criteria\n- [ ] x\n## Doc impact\nnone."
    )
    asked: list[tuple[str, int | None]] = []

    def hints(text: str, number: int | None) -> list[tuple[str, str, str]]:
        asked.append((text, number))
        return [("warning", "body.waits.hint", "the body places the Task after #9")]

    for title, read in (("[Task] Do it", True), ("[Feature] A feature", False)):
        asked.clear()
        issue = {**_make_issue(title=title, body=body, labels=["type:feature"]), "number": 42}
        findings = vi._validate_issue(
            issue=issue,
            issue_types=issue_types,
            titles=titles,
            body_format=body_format,
            config=label_fallback_config,
            wait_hints=hints,
        )
        assert (asked == [(body, 42)]) is read
        assert ("body.waits.hint" in _labels(findings)) is read
