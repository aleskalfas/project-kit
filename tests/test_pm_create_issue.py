"""Tests for project-management's create-issue script's pure logic.

Covers title composition, parent-ref line formatting, template body
substitution, frontmatter stripping, the workstream check at filing.
The gh subprocess invocations are not tested at unit level — they're
thin wrappers; their behaviour is the same shape as evidence's
validate.py call path.
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests import pm_assignee_lookup
from tests.pm_board_graphql import FieldsBoard, flag_value, is_seam_read, query_of
from tests.pm_board_world import LABEL_STATE
from tests.pm_ownership_support import EARLIEST_TAKE, FakeGitHub, clone_with, topology_with, use

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = (
    REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts" / "create-issue.py"
)


@pytest.fixture(autouse=True)
def _assignees_are_users(monkeypatch):
    """GitHub answers every bare login these tests assign as a user's account;
    a test of the lookup gives its own answers (DEC-079 point 1)."""
    return pm_assignee_lookup.answer(monkeypatch)


@pytest.fixture(scope="module")
def ci():
    """Load create-issue.py as a module via importlib."""
    module_name = "pm_create_issue_under_test"
    spec = importlib.util.spec_from_file_location(module_name, SCRIPT_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def cr(ci):
    # The kind ↔ structural / kind-drives-title predicates now live in _lib
    # (extracted per COR-007 / issue #410). Loading create-issue puts SCRIPTS on
    # sys.path, so _lib is importable here.
    from _lib import classification_rules

    return classification_rules


# --- classification-faithful title prefix (#356, defect 2) -----------------
# The real schemas drive these — a task's prefix follows the kind label; the
# non-task structural types ignore kind and use their structural prefix.

_CLASSIFICATION = {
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
            },
        },
    },
}


def test_title_prefix_task_bug_kind_yields_bug(ci) -> None:
    """A `--kind bug` Task is prefixed `[Bug]`, not `[Task]` (the core of #356)."""
    type_entry = {"title_prefix": "Task", "title_case": "title"}
    assert ci._title_prefix_for(type_entry, _CLASSIFICATION, "task", "bug") == "Bug"


def test_title_prefix_task_feature_kind_yields_task(ci) -> None:
    type_entry = {"title_prefix": "Task", "title_case": "title"}
    assert ci._title_prefix_for(type_entry, _CLASSIFICATION, "task", "feature") == "Task"


def test_title_prefix_task_each_kind_maps_to_its_prefix(ci) -> None:
    type_entry = {"title_prefix": "Task", "title_case": "title"}
    expected = {
        "docs": "Docs",
        "test": "Test",
        "refactor": "Refactor",
        "maintenance": "Chore",
    }
    for kind, prefix in expected.items():
        assert ci._title_prefix_for(type_entry, _CLASSIFICATION, "task", kind) == prefix


def test_title_prefix_epic_ignores_kind_uses_structural_upper(ci) -> None:
    """EPIC is not kind-driven: kind defaults to feature, prefix stays `EPIC`
    (uppercased), NOT `Task` (what title_prefix_by_value['feature'] would give)."""
    type_entry = {"title_prefix": "EPIC", "title_case": "upper"}
    assert ci._title_prefix_for(type_entry, _CLASSIFICATION, "epic", "feature") == "EPIC"


def test_title_prefix_feature_and_umbrella_ignore_kind(ci) -> None:
    feature_entry = {"title_prefix": "Feature", "title_case": "title"}
    umbrella_entry = {"title_prefix": "Umbrella", "title_case": "title"}
    assert ci._title_prefix_for(feature_entry, _CLASSIFICATION, "feature", "feature") == "Feature"
    assert (
        ci._title_prefix_for(umbrella_entry, _CLASSIFICATION, "umbrella", "feature") == "Umbrella"
    )


def test_title_prefix_degrades_to_structural_on_empty_classification(ci) -> None:
    """Absent classification ⇒ structural prefix (no crash, no kind-driving)."""
    type_entry = {"title_prefix": "Task", "title_case": "title"}
    assert ci._title_prefix_for(type_entry, {}, "task", "bug") == "Task"


def test_kind_drives_title_true_only_for_task(cr) -> None:
    assert cr.kind_drives_title("task", _CLASSIFICATION) is True
    assert cr.kind_drives_title("epic", _CLASSIFICATION) is False
    assert cr.kind_drives_title("feature", _CLASSIFICATION) is False
    assert cr.kind_drives_title("umbrella", _CLASSIFICATION) is False


# --- parent-type detection + label (#356, defect 1) ------------------------


def _ISSUE_TYPES() -> dict:
    return {
        "types": {
            "epic": {"title_prefix": "EPIC", "title_case": "upper"},
            "feature": {"title_prefix": "Feature", "title_case": "title"},
            "umbrella": {"title_prefix": "Umbrella", "title_case": "title"},
            "task": {"title_prefix": "Task", "title_case": "title"},
        }
    }


def test_parent_ref_label_matches_parent_type(ci) -> None:
    types = _ISSUE_TYPES()
    assert ci._parent_ref_label(types, "epic") == "EPIC"
    assert ci._parent_ref_label(types, "feature") == "Feature"
    assert ci._parent_ref_label(types, "umbrella") == "Umbrella"
    assert ci._parent_ref_label(types, "nonsense") is None


def test_parent_ref_line_uses_detected_parent_label(ci) -> None:
    """A Task under an EPIC emits `EPIC: #N`, not the first parent_ref_form label."""
    type_entry = {
        "parent_ref_form": "Feature: #<N> or Umbrella: #<N> or EPIC: #<N>",
    }
    assert ci._parent_ref_line(type_entry, 128, parent_label="EPIC") == "EPIC: #128"


def test_parent_ref_line_label_none_falls_back_to_first_option(ci) -> None:
    """Undetectable parent type degrades to the first parent_ref_form label."""
    type_entry = {
        "parent_ref_form": "Feature: #<N> or Umbrella: #<N> or EPIC: #<N>",
    }
    assert ci._parent_ref_line(type_entry, 128, parent_label=None) == "Feature: #128"


# --- body-file first-line acceptance (#356, criterion 5) -------------------


def test_parent_ref_form_matchers_accept_each_allowed_option(ci) -> None:
    form = "Feature: #<N> or Umbrella: #<N> or EPIC: #<N> or Milestone: [#<N>](../milestone/<N>)"
    matchers = ci._parent_ref_form_matchers(form)

    def accepted(line: str) -> bool:
        return any(m.match(line) for m in matchers)

    # Every allowed form for the type is accepted as-is.
    assert accepted("Feature: #1")
    assert accepted("Umbrella: #2")
    assert accepted("EPIC: #128")
    assert accepted("Milestone: [#6](../milestone/6)")
    # Shapes the validator rejects are not accepted.
    assert not accepted("EPIC: 128")  # missing the `#`
    assert not accepted("Milestone: [#6](../milestone/9)")  # mismatched back-ref
    assert not accepted("just prose")


# --- parent-ref line --------------------------------------------------


def test_parent_ref_line_single_parent_type(ci) -> None:
    type_entry = {
        "parent_ref_form": "Feature: #<N>",
    }
    assert ci._parent_ref_line(type_entry, 42) == "Feature: #42"


def test_parent_ref_line_alternative_parents_picks_first(ci) -> None:
    type_entry = {
        "parent_ref_form": "EPIC: #<N> or Umbrella: #<N>",
    }
    assert ci._parent_ref_line(type_entry, 7) == "EPIC: #7"


def test_parent_ref_line_three_alternatives_picks_first(ci) -> None:
    type_entry = {
        "parent_ref_form": "Feature: #<N> or Umbrella: #<N> or EPIC: #<N>",
    }
    assert ci._parent_ref_line(type_entry, 99) == "Feature: #99"


def test_parent_ref_line_empty_when_no_parent_given(ci) -> None:
    type_entry = {"parent_ref_form": "Feature: #<N>"}
    assert ci._parent_ref_line(type_entry, None) == ""


def test_parent_ref_line_milestone_emits_link_form(ci) -> None:
    """When milestone_num is given and milestone is a valid parent, emit the link form."""
    type_entry = {
        "parent_issue_types": ["feature", "umbrella", "epic", "milestone"],
        "parent_ref_form": (
            "Feature: #<N> or Umbrella: #<N> or EPIC: #<N> or Milestone: [#<N>](../milestone/<N>)"
        ),
    }
    result = ci._parent_ref_line(type_entry, parent_num=None, milestone_num=6)
    assert result == "Milestone: [#6](../milestone/6)"


def test_parent_ref_line_milestone_ignored_when_not_a_valid_parent(ci) -> None:
    """When the type's forms offer no milestone, milestone_num has no effect."""
    type_entry = {
        "parent_issue_types": ["epic"],
        "parent_ref_form": "EPIC: #<N>",
    }
    # Both parent_num and milestone_num given — parent_num wins because
    # milestone is not a valid parent for this type.
    result = ci._parent_ref_line(type_entry, parent_num=3, milestone_num=6)
    assert result == "EPIC: #3"


def test_parent_ref_line_milestone_emits_link_form_for_an_epic(ci) -> None:
    """An EPIC lists no parent type, and its one form is the milestone's: the form,
    not `parent_issue_types`, says a milestone line may be written (#1313)."""
    type_entry = {
        "parent_issue_types": [],
        "parent_ref_form": "Milestone: [#<N>](../milestone/<N>)",
    }
    assert ci._parent_ref_line(type_entry, None, milestone_num=6) == (
        "Milestone: [#6](../milestone/6)"
    )


def test_parent_ref_line_milestone_preferred_over_parent_when_both_given(ci) -> None:
    """milestone_num takes priority when the type's forms offer a milestone."""
    type_entry = {
        "parent_issue_types": ["epic", "milestone"],
        "parent_ref_form": "EPIC: #<N> or Milestone: [#<N>](../milestone/<N>)",
    }
    result = ci._parent_ref_line(type_entry, parent_num=3, milestone_num=6)
    assert result == "Milestone: [#6](../milestone/6)"


def test_compose_body_substitutes_milestone_link_form(ci, tmp_path: Path) -> None:
    """compose_body replaces the `Milestone: #` placeholder with the link form."""
    template = tmp_path / "EPIC.md"
    template.write_text(
        "---\nname: EPIC\n---\nMilestone: #\n\n## Outcome\nfoo\n",
        encoding="utf-8",
    )
    body = ci._compose_body(template, parent_ref="Milestone: [#6](../milestone/6)")
    assert "Milestone: [#6](../milestone/6)" in body
    assert "Milestone: #\n" not in body


# --- frontmatter stripping -------------------------------------------


def test_strip_frontmatter_removes_leading_yaml_block(ci) -> None:
    raw = "---\nname: Task\nabout: foo\nlabels: ['type:feature']\n---\nbody content here\n"
    stripped = ci._strip_issue_template_frontmatter(raw)
    assert stripped.strip() == "body content here"


def test_strip_frontmatter_returns_input_when_no_frontmatter(ci) -> None:
    raw = "no frontmatter, just body."
    assert ci._strip_issue_template_frontmatter(raw) == raw


def test_strip_frontmatter_returns_input_when_unclosed(ci) -> None:
    raw = "---\nname: Task\nno-closing-marker\nstill content"
    assert ci._strip_issue_template_frontmatter(raw) == raw


# --- compose body -----------------------------------------------------


def test_compose_body_substitutes_parent_ref(ci, tmp_path: Path) -> None:
    template = tmp_path / "Task.md"
    template.write_text(
        "---\nname: Task\nlabels: ['type:feature']\n---\nFeature: #\n\n## What\nfoo\n",
        encoding="utf-8",
    )
    body = ci._compose_body(template, parent_ref="Feature: #42")
    assert "Feature: #42" in body
    assert "Feature: #\n" not in body  # the empty placeholder line gone


def test_compose_body_returns_minimal_body_when_template_missing(ci, tmp_path: Path) -> None:
    template = tmp_path / "Missing.md"
    body = ci._compose_body(template, parent_ref="EPIC: #5")
    assert "EPIC: #5" in body


def test_compose_body_no_parent_ref_leaves_template_placeholder(ci, tmp_path: Path) -> None:
    template = tmp_path / "Task.md"
    template.write_text(
        "---\nname: Task\n---\nFeature: #\n\n## What\nfoo\n",
        encoding="utf-8",
    )
    body = ci._compose_body(template, parent_ref="")
    # Placeholder line stays as-is; author fills in.
    assert "Feature: #" in body


# --- titles.yaml checks at filing (#803) ----------------------------
# main() runs against a staged capability tree carrying the SHIPPED titles.yaml,
# with every gh call faked; a refused title must stop before `gh issue create`.

# How the fakes below answer the read create-issue makes of a parent to hold it
# to the containment graph (#1313) — the containment seam's record read, `gh api
# repos/{owner}/{repo}/issues/<N>` — by default with an EPIC, which every type
# but an EPIC may sit under. A parent create-issue cannot read refuses the
# filing, so a fake that answered nothing would refuse them all.
_PARENT_TITLE = "[EPIC] the parent"
_RECORD_READ = re.compile(r"repos/\{owner\}/\{repo\}/issues/(?P<number>\d+)")


def _record_read(cmd) -> int | None:
    """The issue a seam record read asks for — `gh api repos/{owner}/{repo}/issues/<N>`
    and nothing after it — else None."""
    args = [str(c) for c in cmd]
    if len(args) == 3 and args[:2] == ["gh", "api"]:
        m = _RECORD_READ.fullmatch(args[2])
        if m:
            return int(m.group("number"))
    return None


def _issue_record(
    number: int, title: str = _PARENT_TITLE, labels=(), overrides: dict | None = None
) -> str:
    """Issue ``number``'s REST record as the seam reads it, ``overrides`` replacing
    its fields (a `pull_request` key, another `number`)."""
    record = {
        "number": number,
        "title": title,
        "body": "",
        "labels": [{"name": name} for name in labels],
        "state": "open",
        "milestone": None,
        "repository_url": "https://api.github.com/repos/acme/repo",
    }
    return json.dumps({**record, **(overrides or {})})


_SHIPPED_TITLES = (
    REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "schemas" / "titles.yaml"
)


def _stage_filing_tree(tmp_path: Path) -> Path:
    root = tmp_path / ".pkit" / "capabilities" / "project-management"
    (root / "schemas").mkdir(parents=True)
    (root / "templates").mkdir(parents=True)
    (root / "project").mkdir(parents=True)
    (root / "schemas" / "issue-types.yaml").write_text(
        "types:\n"
        "  task:\n"
        "    title_prefix: Task\n"
        "    title_case: title\n"
        "    parent_issue_types: [feature, umbrella, epic, milestone]\n"
        "    parent_ref_form: 'Feature: #<N>'\n"
        "    parent_ref_optional: false\n",
        encoding="utf-8",
    )
    (root / "schemas" / "titles.yaml").write_text(
        _SHIPPED_TITLES.read_text(encoding="utf-8"), encoding="utf-8"
    )
    (root / "templates" / "Task.md").write_text("Feature: #\n\n## What\nfoo\n", encoding="utf-8")
    (root / "project" / "config.yaml").write_text(
        "schema_version: 1\ndefault_branch: main\nworkstreams: [spyre]\n", encoding="utf-8"
    )
    (root / "project" / "members.yaml").write_text("members: []\n", encoding="utf-8")
    (root / "project" / "bootstrap-stamp.yaml").write_text(
        "schema_version: 1\nbootstrap:\n  completed_at: '2026-01-01T00:00:00+00:00'\n"
        "  capability_version: 0.0.0-test\n  by: bootstrap\n  repo:\n",
        encoding="utf-8",
    )
    return root


def _linked(ci):
    """A native link that succeeded, as create-issue reads a link result."""
    from types import SimpleNamespace

    return SimpleNamespace(ok=True, detail="", outcome=ci.LinkOutcome.LINKED, refused=False)


def _file_task(
    ci,
    tmp_path,
    monkeypatch,
    title: str,
    extra: tuple[str, ...] = (),
    invoker: object = None,
    parent: str | None = "1",
    prepare: Callable[[Path], None] | None = None,
) -> tuple[int, list[list[str]]]:
    """Run create-issue main() for a Task titled ``title``, with ``extra`` options,
    as ``invoker``, by default the user's account `filer-login` GitHub answers the
    credential acts as, under `--parent` ``parent``, none where it is None, on the
    staged tree ``prepare`` is handed first, where given; return (rc, every argv
    run)."""
    from _lib.membership import Identity

    resolved = invoker or Identity(github_login="filer-login", email=None, kind="user")
    monkeypatch.setattr(ci, "resolve_invoker_identity", lambda **_k: resolved)
    root = _stage_filing_tree(tmp_path)
    if prepare is not None:
        prepare(root)
    calls: list[list[str]] = []

    def fake_run(cmd, *args, **kwargs):
        class _Proc:
            returncode = 0
            stdout = ""
            stderr = ""

        calls.append(list(cmd))
        if "issue" in cmd and "create" in cmd:
            _Proc.stdout = "https://github.com/acme/repo/issues/55\n"
        elif (number := _record_read(cmd)) is not None:
            _Proc.stdout = _issue_record(number)
        return _Proc()

    monkeypatch.setattr(ci.subprocess, "run", fake_run)
    monkeypatch.setattr(ci.session_guard, "enforce", lambda **k: True)
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _linked(ci))
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            title,
            *(["--parent", parent] if parent is not None else []),
            "--workstream",
            "spyre",
            "--capability-root",
            str(root),
            "--yes",
            *extra,
        ],
    )
    return ci.main(), calls


def _issue_created(calls: list[list[str]]) -> bool:
    return any("issue" in c and "create" in c for c in calls)


# --- instance ownership: the claim at filing (DEC-035 point 3) ------------
# With an instance id set, the filed issue (#55 here) is claimed for this clone
# right after it is filed. The claim's `gh` calls reach an in-memory GitHub.

_CLEAN_TITLE = "Evidence points are keyed so two providers can report one"


def _file_with_instance(
    ci,
    tmp_path,
    monkeypatch,
    *,
    instance: int | None,
    extra: tuple[str, ...] = (),
    invoker: object = None,
) -> tuple[int, list[list[str]], FakeGitHub]:
    github = FakeGitHub(author="filer-login")
    assignee = extra[extra.index("--assignee") + 1] if "--assignee" in extra else "filer-login"
    github.add(55, assignees=(assignee,))
    clone_with(ci.instance_claims, monkeypatch, instance)
    use(ci.instance_claims, monkeypatch, github)
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, extra, invoker)
    return rc, calls, github


@pytest.mark.parametrize("assignee", ["robot[bot]", "app/robot", "@robot"])
def test_filing_refuses_an_assignee_that_names_no_users_account_by_its_form(
    ci, tmp_path, monkeypatch, capsys, assignee
) -> None:
    """Refused with no request and nothing filed (DEC-079 point 1)."""
    asked = pm_assignee_lookup.answer(monkeypatch)
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, ("--assignee", assignee))
    assert rc == 2
    assert not _issue_created(calls)
    assert asked == []
    assert f"error: `{assignee}` names " in capsys.readouterr().err


def test_filing_refuses_a_bare_login_github_does_not_answer_as_a_users(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """The service lets its coding agent be assigned by a login with no suffix,
    so a bare login is looked up."""
    agent = pm_assignee_lookup.membership.LookedUp(login="Copilot", account_type="Bot")
    asked = pm_assignee_lookup.answer(monkeypatch, {"Copilot": agent})
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, ("--assignee", "Copilot"))
    assert rc == 2
    assert not _issue_created(calls)
    assert asked == ["Copilot"]
    assert "`Copilot` names an account of type Bot" in capsys.readouterr().err


def test_with_no_instance_id_filing_is_unchanged(ci, tmp_path, monkeypatch, capsys) -> None:
    rc, _calls, github = _file_with_instance(ci, tmp_path, monkeypatch, instance=None)
    assert rc == 0
    assert github.calls == []
    captured = capsys.readouterr()
    assert "ownership" not in captured.out + captured.err


def test_the_filed_issue_is_claimed_for_this_clone(ci, tmp_path, monkeypatch, capsys) -> None:
    rc, calls, github = _file_with_instance(ci, tmp_path, monkeypatch, instance=2)
    assert rc == 0
    assert _issue_created(calls)
    assert [argv[2] for argv in github.writes()] == ["comment", "edit"]
    claim = github.issues[55].comments[0]["body"]
    assert "event=claim instance=2 " in claim
    out = capsys.readouterr().out
    assert "  ownership:  claimed for instance 2 (comment substrate)" in out
    assert "[ok] ownership: #55 claimed for instance 2 (comment substrate)." in out


def test_an_issue_filed_for_another_person_is_not_claimed(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """DEC-035 point 5: the creating clone's marker does not stick to an issue
    assigned to someone else."""
    rc, _calls, github = _file_with_instance(
        ci, tmp_path, monkeypatch, instance=2, extra=("--assignee", "someone-else")
    )
    assert rc == 0
    assert github.calls == []
    assert "  ownership:  not claimed: assigned to @someone-else" in capsys.readouterr().out


def _file_from_seat(
    ci, tmp_path, monkeypatch, role: str, extra: tuple[str, ...] = ()
) -> tuple[int, list, FakeGitHub]:
    """File from a clone that holds the topology's first seat, of `role`
    (DEC-059), with the key `k1`, and with ``extra`` options."""
    github = FakeGitHub(author="filer-login")
    github.add(55, assignees=("filer-login",))
    claims = ci.instance_claims
    ownership = claims.ownership
    holder = ownership.Holder(ownership.SEAT_HELD, "filer-login", "k1", EARLIEST_TAKE)
    seat = claims.Seat("seat-1", 1, role)
    topology_with(claims, monkeypatch, claims.Topology(seat, {"seat-1": holder}), key="k1")
    use(claims, monkeypatch, github)
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, extra)
    return rc, calls, github


def test_a_planners_seat_files_with_no_owner(ci, tmp_path, monkeypatch, capsys) -> None:
    """DEC-059 point 7: the planner's work enters the shared pool."""
    rc, calls, github = _file_from_seat(ci, tmp_path, monkeypatch, "planner")
    assert rc == 0
    assert _issue_created(calls)
    assert github.calls == []
    assert (
        "  ownership:  not claimed: seat seat-1, instance 1 is a planner's seat, which files "
        "with no owner, so the issue enters the shared pool"
    ) in capsys.readouterr().out


@pytest.mark.parametrize("role", ["worker", "lead"])
def test_any_other_seat_claims_what_it_files(ci, tmp_path, monkeypatch, capsys, role) -> None:
    rc, _calls, github = _file_from_seat(ci, tmp_path, monkeypatch, role)
    assert rc == 0
    claim = github.issues[55].comments[0]["body"]
    assert "event=claim instance=1 seat=seat-1 seat_number=1 clone=k1 " in claim
    assert "#55 claimed for seat seat-1, instance 1" in capsys.readouterr().out


def test_a_leads_seat_files_for_its_workers_with_no_owner(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """DEC-081 point 3: what a lead leaves to its workers is ready for them, so
    the lead's clone claims none of it at creation."""
    rc, calls, github = _file_from_seat(ci, tmp_path, monkeypatch, "lead", ("--for-workers",))
    assert rc == 0
    assert _issue_created(calls)
    assert github.calls == []
    assert (
        "  ownership:  not claimed: seat seat-1, instance 1 is a lead's seat, which files with "
        "no owner the work it leaves to its workers, so the issue becomes ready for them"
    ) in capsys.readouterr().out


def test_a_planners_seat_may_name_its_filing_for_workers(ci, tmp_path, monkeypatch) -> None:
    rc, calls, github = _file_from_seat(ci, tmp_path, monkeypatch, "planner", ("--for-workers",))
    assert rc == 0
    assert _issue_created(calls)
    assert github.calls == []


def test_a_workers_seat_may_not_file_for_workers(ci, tmp_path, monkeypatch, capsys) -> None:
    rc, calls, github = _file_from_seat(ci, tmp_path, monkeypatch, "worker", ("--for-workers",))
    assert rc == 2
    assert not _issue_created(calls)
    assert github.calls == []
    assert (
        "[refused] create-issue: --for-workers files with no owner the work a lead's seat "
        "leaves to its workers, and seat seat-1, instance 1 is a worker's seat; nothing was filed."
    ) in capsys.readouterr().err


def test_a_clone_with_no_seat_may_not_file_for_workers(ci, tmp_path, monkeypatch, capsys) -> None:
    rc, calls, _github = _file_with_instance(
        ci, tmp_path, monkeypatch, instance=2, extra=("--for-workers",)
    )
    assert rc == 2
    assert not _issue_created(calls)
    assert "and this clone holds no seat of a topology" in capsys.readouterr().err


def test_a_failed_claim_leaves_the_issue_filed(ci, tmp_path, monkeypatch, capsys) -> None:
    github = FakeGitHub(author="filer-login", failing={"comment"})
    github.add(55, assignees=("filer-login",))
    clone_with(ci.instance_claims, monkeypatch, 2)
    use(ci.instance_claims, monkeypatch, github)
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE)
    assert rc == 0
    assert _issue_created(calls)
    assert "[warn] ownership: the claim on #55 failed" in capsys.readouterr().err


def test_filing_refuses_a_conventional_commits_title_before_gh(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    rc, calls = _file_task(
        ci, tmp_path, monkeypatch, "fix(igw): support a prompt file for the gateway"
    )

    assert rc == 2
    assert not _issue_created(calls)
    assert "title.conventional-commits-prefix" in capsys.readouterr().err


def test_filing_warns_on_a_scope_prefix_and_files(ci, tmp_path, monkeypatch, capsys) -> None:
    rc, calls = _file_task(ci, tmp_path, monkeypatch, "interaction-gateway: support a prompt file")

    assert rc == 0
    assert _issue_created(calls)
    assert "[warning] title.scope-prefix" in capsys.readouterr().err


def test_filing_a_clean_title_raises_no_title_finding(ci, tmp_path, monkeypatch, capsys) -> None:
    rc, calls = _file_task(
        ci, tmp_path, monkeypatch, "Evidence points are keyed so two providers can report one"
    )

    assert rc == 0
    assert _issue_created(calls)
    assert "title." not in capsys.readouterr().err


# --- the bypass of the title and body checks (DEC-103 point 5) ---------------------


def _h1_bypassable_with_a_heading(root: Path) -> None:
    """Declare the rule on a heading of the first level bypassable-with-audit, which
    no shipped body rule is, and stamp a Task body that holds one."""
    (root / "schemas" / "body-format.yaml").write_text(
        "universal_body_rules:\n"
        "  - id: body.h1\n"
        "    severity: '[validation-severity:bypassable-with-audit]'\n",
        encoding="utf-8",
    )
    (root / "templates" / "Task.md").write_text(
        "Feature: #\n\n## What\nfoo\n\n# A heading\n", encoding="utf-8"
    )


def _comment_bodies(calls: list[list[str]]) -> list[str]:
    """The body of each comment posted, in the order posted."""
    return [c[c.index("--body") + 1] for c in calls if c[1:3] == ["issue", "comment"]]


def test_a_bypassable_body_finding_refuses_the_filing(ci, tmp_path, monkeypatch, capsys) -> None:
    rc, calls = _file_task(
        ci, tmp_path, monkeypatch, _CLEAN_TITLE, prepare=_h1_bypassable_with_a_heading
    )
    assert rc == 2
    assert not _issue_created(calls)
    err = capsys.readouterr().err
    assert "body refused [bypassable-with-audit] body.h1" in err
    assert '--bypass "<reason>"' in err


def test_bypass_files_it_and_posts_the_reason_first_on_the_new_issue(
    ci, tmp_path, monkeypatch
) -> None:
    rc, calls = _file_task(
        ci,
        tmp_path,
        monkeypatch,
        _CLEAN_TITLE,
        ("--bypass", "the heading is the point"),
        prepare=_h1_bypassable_with_a_heading,
    )
    assert rc == 0
    assert _issue_created(calls)
    audit, *later = _comment_bodies(calls)
    assert audit.startswith("<!-- pkit-audit -->\nBypassed: the heading is the point\n")
    assert "#55 was filed past these findings (--bypass):" in audit
    assert "- [bypassable-with-audit] body.h1:" in audit
    assert any("<!-- pkit-provenance:filing -->" in body for body in later)


def test_bypass_clears_no_hard_reject(ci, tmp_path, monkeypatch, capsys) -> None:
    rc, calls = _file_task(
        ci,
        tmp_path,
        monkeypatch,
        "fix(igw): support a prompt file for the gateway",
        ("--bypass", "on the person's word"),
    )
    assert rc == 2
    assert not _issue_created(calls)
    assert "[hard-reject] title.conventional-commits-prefix" in capsys.readouterr().err


# --- a credential that names no user's account (DEC-076) -------------------------
#
# Under a GitHub App installation's token GitHub refuses `gh api user`, and the
# backbone's reading names a bot's account or none. The default assignee is the
# person the agent works for, `PM_INVOKER_LOGIN`, and a filing with no person and
# no `--assignee` refuses; a clone under such a credential claims nothing.

FORBIDDEN = "`gh api user` failed: gh: Resource not accessible by integration (HTTP 403)"


def _unresolved(works_for: str | None = None, cause: str = "refused"):
    """The identity where the reading names no account: GitHub gave no answer
    (`refused`, an unresolved identity), or refused an integration's token."""
    from _lib.membership import Identity

    return Identity(
        github_login=None,
        email=None,
        unresolved_cause=FORBIDDEN,
        cause=cause,
        works_for=works_for,
    )


def _app(works_for: str | None = "filer-login"):
    from _lib.membership import Identity

    return Identity(github_login="robot[bot]", email=None, kind="bot", works_for=works_for)


@pytest.mark.parametrize(
    "invoker",
    [_unresolved, lambda: _app(None), lambda: _unresolved(cause="integration-refused")],
    ids=["none", "bot", "cannot-look-itself-up"],
)
def test_no_person_named_refuses_the_default_assignee_and_says_how_to_name_one(
    ci, tmp_path, monkeypatch, capsys, invoker
) -> None:
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, invoker=invoker())
    assert rc == 2
    assert not _issue_created(calls)
    err = capsys.readouterr().err
    assert "error: could not resolve the default assignee: " in err
    assert "PM_INVOKER_LOGIN is not set, so no person is named" in err
    assert err.rstrip().endswith("Or pass --assignee.")


@pytest.mark.parametrize(
    "invoker",
    [_app, lambda: _unresolved("filer-login", cause="integration-refused")],
    ids=["bot", "cannot-look-itself-up"],
)
def test_the_default_assignee_is_the_person_the_agent_works_for(
    ci, tmp_path, monkeypatch, capsys, invoker
) -> None:
    asked = pm_assignee_lookup.answer(monkeypatch)
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, invoker=invoker())
    assert rc == 0
    created = next(c for c in calls if "issue" in c and "create" in c)
    assert created[created.index("--assignee") + 1] == "filer-login"
    assert asked == ["filer-login"]  # no answer of GitHub's about the credential


def test_an_assignee_named_files_where_no_person_is(ci, tmp_path, monkeypatch) -> None:
    rc, calls = _file_task(
        ci, tmp_path, monkeypatch, _CLEAN_TITLE, ("--assignee", "alice"), invoker=_unresolved()
    )
    assert rc == 0
    assert _issue_created(calls)


@pytest.mark.parametrize("instance", [None, 2])
@pytest.mark.parametrize(
    "invoker",
    [_app, lambda: _unresolved("filer-login", cause="integration-refused")],
    ids=["bot", "unnamed"],
)
def test_an_apps_credential_claims_nothing_it_files(
    ci, tmp_path, monkeypatch, capsys, instance, invoker
) -> None:
    rc, calls, github = _file_with_instance(
        ci, tmp_path, monkeypatch, instance=instance, invoker=invoker()
    )
    assert rc == 0
    assert _issue_created(calls)
    assert github.writes() == []
    out = capsys.readouterr().out
    if instance is None:
        assert "ownership" not in out
    else:
        assert "  ownership:  not claimed: a clone under a credential that names no user's" in out


def test_an_unresolved_identity_files_nothing_on_a_clone_with_an_instance_id(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    rc, calls, _github = _file_with_instance(
        ci, tmp_path, monkeypatch, instance=2, invoker=_unresolved("filer-login")
    )
    assert rc != 0
    assert not _issue_created(calls)
    assert "this clone holds an instance id" in capsys.readouterr().err


# --- parent-requiredness gate under hierarchy mode (DEC-036 D4, #272) -----


def test_parent_requiredness_gated_under_greenfield(ci) -> None:
    """Greenfield / `hierarchy: gated`: a required parent-ref hard-rejects (gates).
    Byte-unchanged from today's behaviour."""
    type_entry = {"parent_ref_required_severity": "[validation-severity:hard-reject]"}
    assert ci._parent_requiredness_is_gated(type_entry, "gated") is True


def test_parent_requiredness_gated_default_when_knob_absent(ci) -> None:
    """A type with no `parent_ref_required_severity` defaults to hard-reject — the
    greenfield gate holds even before the knob is authored."""
    assert ci._parent_requiredness_is_gated({}, "gated") is True


def test_parent_requiredness_advisory_under_advisory_hierarchy(ci) -> None:
    """`hierarchy: advisory`: the parent-requiredness rule degrades to a warning —
    NOT gated. create-issue files parentless and advises. This is the relaxation
    flat brownfield trackers need (a parent the repo can't express)."""
    type_entry = {"parent_ref_required_severity": "[validation-severity:hard-reject]"}
    assert ci._parent_requiredness_is_gated(type_entry, "advisory") is False


def test_parent_requiredness_advisory_softens_even_without_explicit_knob(ci) -> None:
    """Advisory softens regardless of the authored knob — the mode is what
    degrades requiredness; the knob just confirms a rule exists to degrade."""
    assert ci._parent_requiredness_is_gated({}, "advisory") is False


def test_advisory_softens_requiredness_gate_real_guard(ci) -> None:
    """REAL guard over shipped code (requiredness side): the final assertion
    exercises the production `ci._parent_requiredness_is_gated`, confirming
    advisory does NOT gate. Unlike the containment `_illustration` tests in
    test_pm_substrate_map_schema.py (which model a non-existent production
    function locally), the requiredness gate IS a real function, so this guards
    its behaviour directly.

    The `buggy_is_gated` below is a LOCAL model of the inverse bug — advisory
    wrongly KEEPING the gate — shown only to make the failure mode the real
    assertion catches explicit. It is not production code.
    """

    def buggy_is_gated(type_entry, hierarchy):
        # BUG: ignores the hierarchy mode, always gates.
        return True

    # Under advisory the buggy model still gates...
    assert buggy_is_gated({}, "advisory") is True
    # ...which a not-gated assertion would reject:
    with pytest.raises(AssertionError):
        assert buggy_is_gated({}, "advisory") is False
    # The REAL production function correctly does NOT gate under advisory.
    assert ci._parent_requiredness_is_gated({}, "advisory") is False


# --- gh issue create milestone form (#223 regression) -----------------


def test_gh_create_issue_passes_milestone_by_name_not_number(ci, monkeypatch) -> None:
    """`gh issue create --milestone` matches by name only (#223).

    Regression: the resolver normalises --milestone to the milestone
    NUMBER for parent-ref URL composition, but the gh create call must
    receive the milestone TITLE. Passing the number fails with
    "could not add to milestone '<N>': '<N>' not found".
    """
    captured: dict = {}

    class _Proc:
        returncode = 0
        stdout = "https://example.test/owner/repo/issues/1\n"
        stderr = ""

    def fake_run(cmd, *args, **kwargs):
        captured["cmd"] = cmd
        return _Proc()

    monkeypatch.setattr(ci.subprocess, "run", fake_run)

    url = ci._gh_create_issue(
        title="[Task] x",
        body="Milestone: [#7](../milestone/7)\n\n## What\n\ny\n",
        labels=["type:bug"],
        assignee="someone",
        milestone_title="Milestone 2: CLI + discipline polish round 1",
        config={},
    )

    assert url == "https://example.test/owner/repo/issues/1"
    cmd = captured["cmd"]
    assert "--milestone" in cmd
    ms_value = cmd[cmd.index("--milestone") + 1]
    # The NAME, not the number — this is the whole point of #223.
    assert ms_value == "Milestone 2: CLI + discipline polish round 1"
    assert ms_value != "7"


def test_gh_create_issue_omits_milestone_flag_when_none(ci, monkeypatch) -> None:
    """No --milestone flag when no milestone title is given."""
    captured: dict = {}

    class _Proc:
        returncode = 0
        stdout = "https://example.test/owner/repo/issues/2\n"
        stderr = ""

    def fake_run(cmd, *args, **kwargs):
        captured["cmd"] = cmd
        return _Proc()

    monkeypatch.setattr(ci.subprocess, "run", fake_run)

    ci._gh_create_issue(
        title="[Task] x",
        body="Feature: #1\n\n## What\n\ny\n",
        labels=["type:feature"],
        assignee="someone",
        milestone_title=None,
        config={},
    )

    assert "--milestone" not in captured["cmd"]


# --- board-item / project-node resolution for the set-board-field hook ----
# (DEC-037 §3 — the non-label per-create field default. The hook needs the
#  new item's node id + the project node id, captured/resolved here at create.)


def test_owner_from_issue_url_extracts_the_owner(ci) -> None:
    assert ci._owner_from_issue_url("https://github.com/acme/repo/issues/9") == "acme"


def test_owner_from_issue_url_none_on_malformed(ci) -> None:
    assert ci._owner_from_issue_url("not-a-url") is None


def test_add_to_board_returns_created_item_id(ci, monkeypatch) -> None:
    """`_gh_add_to_board` reads the created item's node id off
    `gh project item-add --format json` so the `set-board-field` hook can
    target THIS new item. Without this, the field default never seeds."""
    captured: dict = {}

    class _Proc:
        returncode = 0
        stdout = '{"id": "PVTI_newitem", "title": "x"}'
        stderr = ""

    def fake_run(cmd, *args, **kwargs):
        captured["cmd"] = cmd
        return _Proc()

    monkeypatch.setattr(ci.subprocess, "run", fake_run)

    item_id, why = ci._gh_add_to_board(7, "https://github.com/acme/repo/issues/9", config={})
    assert item_id == "PVTI_newitem" and why == ""
    # The membership write asks for json so the item id is recoverable.
    assert "--format" in captured["cmd"]
    assert captured["cmd"][captured["cmd"].index("--format") + 1] == "json"


def test_add_to_board_none_on_gh_failure(ci, monkeypatch) -> None:
    class _Proc:
        returncode = 1
        stdout = ""
        stderr = "boom"

    monkeypatch.setattr(ci.subprocess, "run", lambda *a, **k: _Proc())
    assert ci._gh_add_to_board(7, "https://github.com/acme/repo/issues/9", config={}) == (
        None,
        "boom",
    )


@pytest.mark.parametrize(
    ("stdout", "says"),
    [
        ("not json", "names no card"),
        ('{"title": "x"}', "names no card"),
        (
            '{"id": "PVTI_other", "url": "https://github.com/acme/repo/issues/8"}',
            "holding https://github.com/acme/repo/issues/8, not",
        ),
    ],
    ids=["unparseable", "no-card", "another-issue"],
)
def test_an_add_is_made_only_where_the_board_answers_with_the_issues_card(
    ci, monkeypatch, stdout, says
) -> None:
    """Whatever the tool's exit status, an add counts as made only where the
    board answers with the issue's card ([pkit:ADR-096] point 3)."""

    proc = subprocess.CompletedProcess(["gh"], 0, stdout, "")
    monkeypatch.setattr(ci.subprocess, "run", lambda *a, **k: proc)
    item_id, why = ci._gh_add_to_board(7, "https://github.com/acme/repo/issues/9", config={})
    assert item_id is None
    assert says in why


# --- #453: `gh project` calls thread GH_HOST + --owner via the sole-constructor ---
# `_gh_add_to_board` routes through `gh_project_run`,
# which threads `GH_HOST` from `config['gh']['host']` and splices `--owner`
# (prefer `gh.default_owner`, else the URL-derived owner). A raw `subprocess.run`
# would land on github.com and fail on a GHES/org-owned board. These pin the
# GHES-shaped fixture (host != github.com, org board) at each routed site, and
# that the github.com path is undisturbed.


def _capture_gh_argv_and_env(ci, monkeypatch) -> dict:
    """Capture the argv + env the real `gh_run` hands to subprocess.run.

    `gh_project_run` → `gh_run` → `subprocess.run`; patching the shared
    `subprocess.run` lets the real constructor run (splicing host+owner) so the
    test observes exactly what would reach `gh`.
    """
    captured: dict = {}

    class _Proc:
        returncode = 0
        stdout = '{"id": "PVT_x", "number": 7}'
        stderr = ""

    def fake_run(cmd, *args, **kwargs):
        captured["cmd"] = cmd
        captured["env"] = kwargs.get("env", {})
        return _Proc()

    monkeypatch.setattr(ci.subprocess, "run", fake_run)
    return captured


def test_add_to_board_ghes_threads_host_and_default_owner(ci, monkeypatch) -> None:
    """GHES fixture: `_gh_add_to_board` runs under the configured host and carries
    `--owner` from `gh.default_owner` (which wins over the URL-derived owner)."""
    captured = _capture_gh_argv_and_env(ci, monkeypatch)
    config = {"gh": {"host": "github.ibm.com", "default_owner": "ai-platform-incubation"}}

    ci._gh_add_to_board(2, "https://github.ibm.com/acme/repo/issues/9", config=config)

    assert captured["env"].get("GH_HOST") == "github.ibm.com"
    assert "--owner" in captured["cmd"]
    assert captured["cmd"][captured["cmd"].index("--owner") + 1] == "ai-platform-incubation"


def test_add_to_board_ghes_falls_back_to_url_owner(ci, monkeypatch) -> None:
    """GHES host, no configured owner: the URL-derived owner supplies `--owner`,
    still under the configured host."""
    captured = _capture_gh_argv_and_env(ci, monkeypatch)
    config = {"gh": {"host": "github.ibm.com"}}

    ci._gh_add_to_board(2, "https://github.ibm.com/acme-org/repo/issues/9", config=config)

    assert captured["env"].get("GH_HOST") == "github.ibm.com"
    assert captured["cmd"][captured["cmd"].index("--owner") + 1] == "acme-org"


def test_add_to_board_github_com_path_unchanged(ci, monkeypatch) -> None:
    """The non-GHES path: no host override in config → GH_HOST is not forced to a
    GHES value, and `--owner` is the URL-derived owner exactly as before."""
    captured = _capture_gh_argv_and_env(ci, monkeypatch)

    ci._gh_add_to_board(7, "https://github.com/acme/repo/issues/9", config={})

    # No gh.host in config → no forced GH_HOST override (ambient passes through).
    assert captured["env"].get("GH_HOST") in (None, "github.com")
    assert captured["cmd"][captured["cmd"].index("--owner") + 1] == "acme"


# --- main() integration: the create-context ASSEMBLY (#295) ----------------
# The unit tests above prove the helpers return the right ids and that the hook
# seeds GIVEN a hand-built context. These drive the REAL main() to pin the wiring
# the fix actually repairs: that after a successful create + board-add, main()
# ASSEMBLES a context whose `issue.board_item_id` + top-level `project_node_id`
# are populated — the exact `{number,title}`-only context that bug #295 fixed —
# and that the REAL `set-board-field` hook reads those keys and reaches the seam.
#
# The hook runs for real here (a staged hooks.yaml + the real fire_hooks the
# script imports), so the asserted keys are the ones `_lib/hooks.py` actually
# reads. A future refactor that renames `board_item_id` / `project_node_id` in
# EITHER file drifts the cross-file contract and fails this test (critic Gap 4 +
# Gap 5).


def _mark_bootstrapped(cap_root: Path) -> None:
    """Make a staged tree look like the bootstrapped project it stands in for.

    Every pm verb except the five setup/diagnosis ones refuses a project with no
    bootstrap stamp or no adopter config (the #747 prerequisite gate); a staged
    tree standing in for a live project is a bootstrapped one. The config is
    seeded only when absent, so a test that stages its own keeps it, and the
    stamp is left unbound (`repo:` null) so no git remote is needed in a tmp tree.
    """
    project = cap_root / "project"
    project.mkdir(parents=True, exist_ok=True)
    config = project / "config.yaml"
    if not config.is_file():
        config.write_text(
            "schema_version: 1\ndefault_branch: main\nworkstreams: []\n",
            encoding="utf-8",
        )
    (project / "bootstrap-stamp.yaml").write_text(
        "schema_version: 1\n"
        "bootstrap:\n"
        "  completed_at: '2026-01-01T00:00:00+00:00'\n"
        "  capability_version: 0.0.0-test\n"
        "  by: bootstrap\n"
        "  repo:\n",
        encoding="utf-8",
    )


def _stage_capability_tree(tmp_path: Path, *, has_board: bool) -> Path:
    """Stage a minimal but REAL pm capability tree main() can run against.

    Carries just enough for the create + (optional) board path: the schemas
    main() reads, a Task template, an adopter config (board on/off), an empty
    members file (open mode — any identity passes), and a hooks.yaml declaring
    the `set-board-field` hook so the REAL fire_hooks exercises the assembled
    context end-to-end.
    """
    root = tmp_path / ".pkit" / "capabilities" / "project-management"
    (root / "schemas").mkdir(parents=True)
    (root / "templates").mkdir(parents=True)
    (root / "project").mkdir(parents=True)

    (root / "schemas" / "issue-types.yaml").write_text(
        "types:\n"
        "  task:\n"
        "    title_prefix: Task\n"
        "    title_case: title\n"
        "    parent_issue_types: [feature, umbrella, epic, milestone]\n"
        "    parent_ref_form: 'Feature: #<N>'\n"
        "    parent_ref_optional: false\n"
        "    parent_ref_required_severity: '[validation-severity:hard-reject]'\n",
        encoding="utf-8",
    )
    (root / "schemas" / "titles.yaml").write_text(
        "formats:\n  issue-task:\n    pattern: '^\\[(Task|Bug|Docs|Test|Refactor|Chore)\\] .+$'\n",
        encoding="utf-8",
    )
    (root / "schemas" / "body-format.yaml").write_text("sections: {}\n", encoding="utf-8")

    (root / "templates" / "Task.md").write_text(
        "---\nname: Task\n---\nFeature: #\n\n## What\nfoo\n", encoding="utf-8"
    )

    config_lines = ["workstreams: [spyre]\n"]
    if has_board:
        config_lines.append("has_projects_v2_board: true\n")
        config_lines.append("projects_v2_board_id: 7\n")
    (root / "project" / "config.yaml").write_text("".join(config_lines), encoding="utf-8")

    # Empty members → open mode (membership passes for any resolved identity).
    (root / "project" / "members.yaml").write_text("members: []\n", encoding="utf-8")

    # The set-board-field hook: this is what reads the assembled context keys.
    (root / "project" / "hooks.yaml").write_text(
        "schema_version: 1\n"
        "hooks:\n"
        "  after_create_issue:\n"
        "    - kind: set-board-field\n"
        "      field_id: PVTF_workstream\n"
        "      single_select_option_id: OPT_spyre\n",
        encoding="utf-8",
    )
    _mark_bootstrapped(root)
    return root


def _gh_command_dispatcher(create_url: str, board: FieldsBoard | None = None):
    """Build a fake subprocess.run that answers the gh calls main() makes.

    Routes on the gh subcommand: `issue create` → the created URL; `project
    item-add` → the new item node id; a read of the board through the seam →
    ``board``, board #7 of acme, node `PVT_project`, by default; `repo view` →
    owner/name; a parent's record read → an EPIC (`_issue_record`). Any other gh
    call returns a benign empty success.
    """
    board = board or FieldsBoard([], node="PVT_project", number=7, owner="acme")
    repository = "/".join(create_url.split("/")[3:5])

    def fake_run(cmd, *args, **kwargs):
        class _Proc:
            returncode = 0
            stdout = ""
            stderr = ""

        proc = _Proc()
        argv = [str(c) for c in cmd]
        joined = " ".join(argv)
        if is_seam_read(argv):
            return board.reply(argv)
        if "issue" in cmd and "create" in cmd:
            proc.stdout = create_url + "\n"
        elif "project" in cmd and "item-add" in cmd:
            proc.stdout = json.dumps({"id": "PVTI_newitem", "title": "x", "url": create_url})
        elif (number := _record_read(cmd)) is not None:
            proc.stdout = _issue_record(number)
        elif "repo" in cmd and "view" in cmd:
            proc.stdout = repository if "--jq" in cmd else json.dumps({"nameWithOwner": repository})
        elif "api" in cmd and "user" in joined:
            proc.stdout = "filer-login"
        return proc

    return fake_run


def test_main_board_path_assembles_context_hook_reads_and_seeds(ci, tmp_path, monkeypatch) -> None:
    """BOARD path: after create + board-add, main() fires the hook with a
    context carrying `issue.board_item_id` and top-level `project_node_id`
    (the keys `_lib/hooks.py` reads), and the REAL set-board-field hook reaches
    the seam targeting the NEW item — the wiring #295 repairs."""
    root = _stage_capability_tree(tmp_path, has_board=True)

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/42"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            "--workstream",
            "spyre",
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    # The seam the hook reaches lives on the hooks module create-issue imported.
    # Resolve it BEFORE wrapping ci.fire_hooks (the wrapper's __module__ is this
    # test, not the hooks module).
    hooks_module = _hooks_module(ci)

    # Capture the REAL context main() hands fire_hooks, without stubbing the
    # hook out — the wrapped real fire_hooks still runs the staged set-board-field
    # hook, so the seam capture below proves the keys were read, not just present.
    captured_context: dict = {}
    real_fire_hooks = ci.fire_hooks

    def capturing_fire_hooks(event, context, config, **kwargs):
        captured_context.update(context)
        return real_fire_hooks(event, context, config, **kwargs)

    monkeypatch.setattr(ci, "fire_hooks", capturing_fire_hooks)

    # Patch write_field_value on that hooks module to capture the field write
    # the hook drives.
    seam_call: dict = {}

    class _WriteResult:
        ok = True
        detail = "set field"
        error = None

    def fake_write(config, **kwargs):
        seam_call.update(kwargs)
        return _WriteResult()

    monkeypatch.setattr(hooks_module.substrate_writes, "write_field_value", fake_write)

    rc = ci.main()
    assert rc == 0

    # Gap 4: main() ASSEMBLED the populated context (not the {number,title}-only
    # shape #295 fixed).
    assert captured_context["issue"]["board_item_id"] == "PVTI_newitem"
    assert captured_context["project_node_id"] == "PVT_project"

    # Gap 5: the REAL hook read those keys and reached the seam for the NEW item.
    assert seam_call["item_id"] == "PVTI_newitem"
    assert seam_call["project_id"] == "PVT_project"
    assert seam_call["field_id"] == "PVTF_workstream"
    assert seam_call["single_select_option_id"] == "OPT_spyre"


def test_main_label_fallback_path_omits_board_keys_hook_skips(ci, tmp_path, monkeypatch) -> None:
    """LABEL-FALLBACK path (no board configured): main() assembles a context
    with NEITHER `issue.board_item_id` NOR a populated `project_node_id`, so the
    REAL set-board-field hook skips and no field write is attempted."""
    root = _stage_capability_tree(tmp_path, has_board=False)

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/43"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            "--workstream",
            "spyre",
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    hooks_module = _hooks_module(ci)

    captured_context: dict = {}
    real_fire_hooks = ci.fire_hooks

    def capturing_fire_hooks(event, context, config, **kwargs):
        captured_context.update(context)
        return real_fire_hooks(event, context, config, **kwargs)

    monkeypatch.setattr(ci, "fire_hooks", capturing_fire_hooks)

    def boom(*a, **k):  # pragma: no cover — must not be reached
        raise AssertionError("no field write may run on the label-fallback path")

    monkeypatch.setattr(hooks_module.substrate_writes, "write_field_value", boom)

    rc = ci.main()
    assert rc == 0

    # Neither board key is populated → the hook (had it run) reads nothing to
    # target, and skips. The seam `boom` above asserts no write was attempted.
    assert "board_item_id" not in captured_context["issue"]
    assert captured_context["project_node_id"] is None


# --- the card's first Status (DEC-006, #2276) --------------------------------
# Where the board's Status is a projection the project keeps — a board, and the
# state not carried on it — the card create-issue adds gets the Status of the
# state the new issue is in: Todo, or Backlog where it was filed with a
# milestone, as `_lib/lifecycle_inference` reads it.


#: A map that puts priority, workstream and state on the board, and keeps type on
#: the kit's own labels.
BOARD_AXES: dict = {
    "type": {"kit-label": True},
    "priority": {"board": True},
    "workstream": {"board": True},
    "state": {"board": True},
}


def _status_kept_filing(
    ci,
    tmp_path: Path,
    monkeypatch,
    *,
    axes: dict | None,
    repository: str = "acme/repo",
    calls: list[list[str]] | None = None,
    extra: tuple[str, ...] = (),
    link_fails: bool = False,
):
    """Stage a board filing in ``repository``, whose owner owns the board, #7,
    and route the board's calls to a `BoardTracker`. ``calls`` collects every
    command run; ``extra`` adds to the filing's arguments; ``link_fails`` makes
    `pkit report link` fail."""
    import shutil

    from tests.pm_board_world import BoardTracker

    root = _stage_capability_tree(tmp_path, has_board=True)
    shutil.copy(SCRIPT_PATH.parent.parent / "schemas" / "workflow.yaml", root / "schemas")
    board = BoardTracker()
    board.repository, board.owner = repository, repository.split("/", 1)[0]
    board.graph.number = 7
    benign = _gh_command_dispatcher(f"https://github.com/{repository}/issues/42")

    def run(cmd, *args, **kwargs):
        argv = [str(c) for c in cmd]
        if calls is not None:
            calls.append(argv)
        if argv[:2] == ["gh", "project"] or argv[1:3] == ["api", "graphql"]:
            return board.gh(argv)
        if link_fails and argv[:3] == ["pkit", "report", "link"]:
            return subprocess.CompletedProcess(argv, 1, "", "the report is not open")
        return benign(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)
    substrate_map = None if axes is None else ci.axis_labels.SubstrateMap(axes=axes)
    monkeypatch.setattr(ci.axis_labels, "load_substrate_map", lambda *a, **kw: substrate_map)
    monkeypatch.setattr(ci, "fire_hooks", lambda *a, **kw: None)
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    argv = ["create-issue.py", "--type", "task", "--title", "do a thing", "--parent", "1"]
    monkeypatch.setattr(ci.sys, "argv", [*argv, *extra, "--capability-root", str(root), "--yes"])
    return board


def _filed(calls: list[list[str]]) -> bool:
    """Whether the run filed an issue."""
    return any(argv[1:3] == ["issue", "create"] for argv in calls)


@pytest.mark.parametrize(
    "repository",
    [
        pytest.param("acme/repo", id="an-organisations-board"),
        pytest.param("alice/repo", id="a-persons-board"),
    ],
)
def test_a_filed_issues_card_gets_its_first_status(
    ci, tmp_path, monkeypatch, capsys, repository
) -> None:
    """With no `gh.default_owner`, the board is found under the owner the new
    issue's url names, the repository's (the README, the `gh:` block)."""
    from tests.pm_board_world import LABEL_STATE

    board = _status_kept_filing(ci, tmp_path, monkeypatch, axes=LABEL_STATE, repository=repository)

    assert ci.main() == 0

    assert board.adds == [42]
    assert board.edits == [(42, "Todo")]
    assert "[board] #42: Status set to 'Todo'" in capsys.readouterr().out
    owner = repository.split("/", 1)[0]
    reads = [argv for argv in board.calls if "repositoryOwner(login:" in query_of(argv)]
    adds = [argv for argv in board.calls if argv[1:3] == ["project", "item-add"]]
    assert reads and {flag_value(argv, "owner") for argv in reads} == {owner}
    assert {argv[argv.index("--owner") + 1] for argv in adds} == {owner}


def test_a_first_status_not_written_is_one_line_and_the_issue_stands(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    from tests.pm_board_world import LABEL_STATE

    board = _status_kept_filing(ci, tmp_path, monkeypatch, axes=LABEL_STATE)
    del board.options["Todo"]

    assert ci.main() == 0

    assert board.adds == [42] and board.edits == []
    assert (
        "[warn] #42: the board's Status was not set to 'Todo': the board's Status field has "
        "no 'Todo' option; the issue is filed, and `pkit pm sync-board 42` sets it"
    ) in capsys.readouterr().err


def test_the_first_status_is_the_states_source_where_the_board_carries_it(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """The map binds state to the board: its Status is the state's source
    (DEC-062 point 5), and the new card's Status puts the issue where it is filed,
    Todo with no milestone (#2271)."""
    board = _status_kept_filing(ci, tmp_path, monkeypatch, axes=BOARD_AXES)

    assert ci.main() == 0

    assert board.adds == [42] and board.edits == [(42, "Todo")]
    out = capsys.readouterr().out
    assert "the state the issue is filed into, the state's source (DEC-062 point 5)" in out
    assert "[board] #42: Status set to 'Todo'" in out


def test_a_first_status_not_written_where_the_board_carries_the_state_says_so(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """The first Status is a write the filing requires where the board carries
    the state: not made, the issue stands, and the filing exits with its own
    code for a later step failed, leading with the filed issue ([pkit:ADR-096]
    point 4)."""
    board = _status_kept_filing(ci, tmp_path, monkeypatch, axes=BOARD_AXES)
    board.fail_edits.add(42)

    assert ci.main() == 5

    err = capsys.readouterr().err
    assert "[failed] https://github.com/acme/repo/issues/42 is filed" in err
    assert "the board carries the state, so its position cannot be read until its card" in err
    assert "sync-board" not in err


# --- the board read before filing, and a write the filing requires ([pkit:ADR-096]) ---

#: The state on the kit's own labels, so the board's Status mirrors it.
MIRRORED: dict = LABEL_STATE


@pytest.mark.parametrize(
    "axes", [MIRRORED, BOARD_AXES], ids=["status-mirrors", "board-carries-state"]
)
def test_a_board_that_did_not_answer_refuses_the_filing_before_it_files(
    ci, tmp_path, monkeypatch, capsys, axes
) -> None:
    """An issue owes its card from its filing, so the board is read first, and
    a board that did not answer refuses the filing with the broken tool's code
    before anything is written, in the seam's words ([pkit:ADR-096] point 4)."""
    calls: list[list[str]] = []
    board = _status_kept_filing(ci, tmp_path, monkeypatch, axes=axes, calls=calls)
    board.fail_reads.add("fields")

    assert ci.main() == 3

    assert not _filed(calls) and board.adds == []
    err = capsys.readouterr().err
    assert "[refused] nothing was filed: board #7, which the issue would be added to" in err
    assert "missing required scopes [read:project]" in err


def test_a_board_whose_answer_names_another_board_refuses_the_filing(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """Under another owner, the board's own read answers no board: the board did
    not answer, and nothing is filed ([pkit:ADR-096] point 1)."""
    calls: list[list[str]] = []
    board = _status_kept_filing(ci, tmp_path, monkeypatch, axes=MIRRORED, calls=calls)
    board.owner = "someone-else"

    assert ci.main() == 3
    assert not _filed(calls)
    assert "Could not resolve to a ProjectV2 with the number 7" in capsys.readouterr().err


def test_a_dry_run_reads_the_board_and_refuses_where_it_did_not_answer(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    calls: list[list[str]] = []
    board = _status_kept_filing(
        ci, tmp_path, monkeypatch, axes=MIRRORED, calls=calls, extra=("--dry-run",)
    )
    board.fail_reads.add("fields")

    assert ci.main() == 3
    assert not _filed(calls)


@pytest.mark.parametrize(
    ("setup", "says"),
    [
        ("no-option", "its Status field has no 'Todo' option"),
        ("no-field", "the board has no `Status` field"),
        ("not-single-select", "is a ProjectV2Field, not a single-select"),
    ],
)
def test_where_the_board_carries_the_state_its_lack_refuses_the_filing(
    ci, tmp_path, monkeypatch, capsys, setup, says
) -> None:
    """The board answered, and lacks what the first Status needs: a single-select
    Status field with the option of the state the issue is filed into. That
    write is one the filing requires, so the filing is refused before it files."""
    calls: list[list[str]] = []
    board = _status_kept_filing(ci, tmp_path, monkeypatch, axes=BOARD_AXES, calls=calls)
    if setup == "no-option":
        del board.options["Todo"]
    elif setup == "no-field":
        board.field_name = "Stage"
    else:
        board.field_type = "ProjectV2Field"

    assert ci.main() == 1

    assert not _filed(calls) and board.adds == []
    err = capsys.readouterr().err
    assert "[refused] nothing was filed: the board carries the state" in err
    assert says in err


def test_where_the_status_mirrors_a_board_with_no_status_field_goes_on(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    from tests.pm_board_world import LABEL_STATE

    board = _status_kept_filing(ci, tmp_path, monkeypatch, axes=LABEL_STATE)
    board.field_name = "Stage"

    assert ci.main() == 0

    assert board.adds == [42] and board.edits == []
    assert "the board has no `Status` field" in capsys.readouterr().err


def test_the_first_status_rests_on_the_read_made_before_the_filing(
    ci, tmp_path, monkeypatch
) -> None:
    """Where filing writes a first Status, the read that answers is the one that
    Status is written from: no read of the board is added ([pkit:ADR-096],
    Implications)."""
    from tests.pm_board_world import LABEL_STATE

    calls: list[list[str]] = []
    board = _status_kept_filing(ci, tmp_path, monkeypatch, axes=LABEL_STATE, calls=calls)

    assert ci.main() == 0

    assert board.edits == [(42, "Todo")]
    reads = [argv for argv in calls if is_seam_read(argv)]
    assert len(reads) == 1 and "fields(first:" in query_of(reads[0])
    created = next(i for i, argv in enumerate(calls) if argv[1:3] == ["issue", "create"])
    assert calls.index(reads[0]) < created


@pytest.mark.parametrize(
    "axes", [MIRRORED, BOARD_AXES], ids=["status-mirrors", "board-carries-state"]
)
def test_a_card_not_added_leaves_the_issue_filed_and_exits_for_a_later_step(
    ci, tmp_path, monkeypatch, capsys, axes
) -> None:
    """The card is a write the filing requires (DEC-019): not added, the issue
    stands, the message leads with it, and the code says a later step failed. It
    names the sync, run for the issue, as what adds the card, and, where the board
    holds the state, the Status the filing would have written (DEC-072 point 4)."""
    board = _status_kept_filing(ci, tmp_path, monkeypatch, axes=axes)
    board.fail_adds.add(42)

    assert ci.main() == 5

    err = capsys.readouterr().err
    assert "[failed] https://github.com/acme/repo/issues/42 is filed" in err
    assert (
        "its card was not added to board #7: HTTP 502: Bad Gateway. "
        "`pkit pm sync-board 42` adds its card"
    ) in err
    assert "do not file it again" in err
    assert "gh project item-add" not in err
    if axes is BOARD_AXES:
        assert (
            "only in a run at a terminal or with the project's switch "
            "`sync_board.adds_with_no_terminal` on, and its Status is then set on the board, "
            "since the card the sync adds carries none: set it to 'Todo', the state the issue "
            "was filed into"
        ) in err
    else:
        assert "sync_board.adds_with_no_terminal" not in err


@pytest.mark.parametrize(
    "axes", [MIRRORED, BOARD_AXES], ids=["status-mirrors", "board-carries-state"]
)
def test_a_card_not_added_with_no_number_names_the_sync_for_the_whole_board(
    ci, tmp_path, monkeypatch, capsys, axes
) -> None:
    """Where the host's answer to the filing gave no number for the issue, the
    message names the sync run for the whole board, which adds this card with
    every other one missing, never the host's own add, which keeps none of the
    sync's rules. Where the board holds the state, it still names the Status the
    filing would have written (DEC-072 point 4)."""
    board = _status_kept_filing(ci, tmp_path, monkeypatch, axes=axes)
    board.fail_adds.add(42)
    monkeypatch.setattr(ci, "_extract_issue_number_from_url", lambda url: None)

    assert ci.main() == 5

    err = capsys.readouterr().err
    assert "[failed] https://github.com/acme/repo/issues/42 is filed" in err
    assert (
        "its card was not added to board #7: HTTP 502: Bad Gateway. The host's answer to the "
        "filing gave no number for the issue. `pkit pm sync-board`, run for the whole board, "
        "adds its card and the card of every other open issue that lacks one"
    ) in err
    assert "gh project item-add" not in err
    if axes is BOARD_AXES:
        assert (
            "lacks one, only in a run at a terminal or with the project's switch "
            "`sync_board.adds_with_no_terminal` on, and its Status is then set on the board, "
            "since the card the sync adds carries none: set it to 'Todo', the state the issue "
            "was filed into"
        ) in err
    else:
        assert "sync_board.adds_with_no_terminal" not in err


def test_a_card_not_added_beside_a_failed_link_names_both_and_takes_its_own_code(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """Where the add and the --from-report link both fail, filing names each and
    takes the code for a later step failed, not the link's (DEC-048 point 4, as
    [pkit:ADR-096] point 4 narrows it)."""
    board = _status_kept_filing(
        ci, tmp_path, monkeypatch, axes=MIRRORED, extra=("--from-report", "9"), link_fails=True
    )
    board.fail_adds.add(42)

    assert ci.main() == 5

    err = capsys.readouterr().err
    assert "its card was not added" in err
    assert "its link into report #9's Tracked by failed" in err


def test_a_failed_link_alone_keeps_its_code_where_every_required_write_was_made(
    ci, tmp_path, monkeypatch
) -> None:
    from tests.pm_board_world import LABEL_STATE

    board = _status_kept_filing(
        ci, tmp_path, monkeypatch, axes=LABEL_STATE, extra=("--from-report", "9"), link_fails=True
    )
    board.fail_edits.add(42)

    # The mirrored Status not written is one line; the link's code stands.
    assert ci.main() == 4
    assert board.adds == [42]


def test_a_stored_node_addresses_the_filings_read_and_must_agree(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """A stored board id is only a name: it addresses the board's own read, and
    a stored node of another board is a board that did not answer, never an
    answer ([pkit:ADR-096] point 6)."""
    calls: list[list[str]] = []
    _status_kept_filing(ci, tmp_path, monkeypatch, axes=MIRRORED, calls=calls)
    root = Path(ci.sys.argv[ci.sys.argv.index("--capability-root") + 1])
    config_path = root / "project" / "config.yaml"
    config_path.write_text(
        config_path.read_text(encoding="utf-8") + "projects_v2_node_id: PVT_stale\n",
        encoding="utf-8",
    )

    assert ci.main() == 3
    assert not _filed(calls)
    assert "PVT_stale" in capsys.readouterr().err


def test_a_project_with_no_board_reads_none(ci, tmp_path, monkeypatch) -> None:
    """A project with no board makes no call for the board (ADR-053 point 3)."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    calls: list[list[str]] = []
    benign = _gh_command_dispatcher("https://github.com/acme/repo/issues/42")

    def run(cmd, *args, **kwargs):
        calls.append([str(c) for c in cmd])
        return benign(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(ci, "fire_hooks", lambda *a, **kw: None)
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    argv = ["create-issue.py", "--type", "task", "--title", "do a thing", "--parent", "1"]
    argv += ["--workstream", "spyre", "--capability-root", str(root), "--yes"]
    monkeypatch.setattr(ci.sys, "argv", argv)

    assert ci.main() == 0
    assert _filed(calls)
    assert not [argv for argv in calls if argv[1:2] == ["project"] or is_seam_read(argv)]


def test_no_first_status_is_written_where_the_state_degrades(ci, tmp_path, monkeypatch) -> None:
    """A present map leaving the state out writes no Status (DEC-062 point 5)."""
    axes = {axis: binding for axis, binding in BOARD_AXES.items() if axis != "state"}
    board = _status_kept_filing(ci, tmp_path, monkeypatch, axes=axes)

    assert ci.main() == 0

    assert board.adds == [42] and board.edits == []
    assert not [argv for argv in board.calls if argv[2:3] == ["field-list"]]


# --- a board option that does not name the configured board (DEC-070, DEC-071) ---
# Every issue belongs on the configured board, board 7 here, and every command
# but filing reads and writes that board alone, so a `--board` naming another is
# refused in every project before anything is run or asked, the foreign-repo
# question included, and so is any `--board` where no board is configured. A
# number below 1 is refused first, with a message of its own.

#: The configured board, as `_stage_capability_tree` writes it.
CONFIGURED_BOARD = "has_projects_v2_board: true\nprojects_v2_board_id: 7\n"

#: A board declared with no number.
NO_BOARD_NUMBER = "has_projects_v2_board: true\n"

#: What the refusal says wherever the configuration names a board.
ANOTHER_BOARD = "names a board other than the configured one"

#: What the refusal says where the board holds the state.
HOLDS_THE_STATE = "the substrate map binds the state to the board"

#: The map that leaves the state out, so it degrades.
STATE_DEGRADES: dict = {axis: binding for axis, binding in BOARD_AXES.items() if axis != "state"}

#: Each map under which the board does not hold the state.
STATE_OFF_THE_BOARD = [
    pytest.param(LABEL_STATE, id="state-on-labels"),
    pytest.param(None, id="no-map"),
    pytest.param(STATE_DEGRADES, id="state-degrades"),
]

#: Each map, the one under which the board holds the state among them.
EVERY_MAP = [pytest.param(BOARD_AXES, id="board-holds-state"), *STATE_OFF_THE_BOARD]

#: A filing at the terminal, and a dry run.
FILING_OR_DRY_RUN = [pytest.param((), id="filing"), pytest.param(("--dry-run",), id="dry-run")]


def _filing_onto_board(
    ci,
    tmp_path: Path,
    monkeypatch,
    *,
    axes: dict | None,
    board: int | None,
    board_config: str = CONFIGURED_BOARD,
    extra: tuple[str, ...] = (),
):
    """Stage a filing with `--board board`, or with no `--board` where ``board``
    is None, at a terminal, without `--yes`, in a project whose config declares
    ``board_config``. The board that answers is board 7, the configured one,
    which a filing that goes on reads. Return the board, every command run and
    every question asked, the foreign-repo guard's among them."""
    board_world = _status_kept_filing(ci, tmp_path, monkeypatch, axes=axes)
    root = tmp_path / ".pkit" / "capabilities" / "project-management"
    config = root / "project" / "config.yaml"
    config.write_text(f"workstreams: [spyre]\n{board_config}", encoding="utf-8")
    ran: list[list[str]] = []
    asked: list[str] = []
    run = subprocess.run

    def recording(cmd, *args, **kwargs):
        ran.append([str(c) for c in cmd])
        return run(cmd, *args, **kwargs)

    def guard(**kwargs) -> bool:
        asked.append("the foreign-repo question")
        return True

    def answer(prompt: str = "") -> str:
        asked.append(prompt)
        return "y"

    monkeypatch.setattr(subprocess, "run", recording)
    monkeypatch.setattr(ci.session_guard, "enforce", guard)
    monkeypatch.setattr("builtins.input", answer)
    monkeypatch.setattr(ci.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    argv = ["create-issue.py", "--type", "task", "--title", "do a thing", "--parent", "1"]
    argv += ["--workstream", "spyre", "--capability-root", str(root)]
    if board is not None:
        argv += ["--board", str(board)]
    monkeypatch.setattr(ci.sys, "argv", [*argv, *extra])
    return board_world, ran, asked


def _gh_calls(ran: list[list[str]]) -> list[list[str]]:
    """The `gh` calls among the commands run, but for the read of who is filing:
    before the refusal only the reads of who is filing run, and the one of them
    that is `gh`, `gh api user`, asks which account the credential acts as
    (DEC-021), so nothing is written there and no board is read."""
    return [argv for argv in ran if argv[:1] == ["gh"] and argv[1:3] != ["api", "user"]]


def _refused_before_anything(ci, ran: list[list[str]], asked: list[str], capsys) -> str:
    """Run the staged filing, hold that it is refused for its options before
    anything is run or asked and before any board is read, and return what it
    said on standard error."""
    assert ci.main() == 2

    assert _gh_calls(ran) == [] and asked == []
    captured = capsys.readouterr()
    assert "about to create issue" not in captured.out
    return captured.err


@pytest.mark.parametrize("extra", FILING_OR_DRY_RUN)
def test_another_board_is_refused_where_the_board_holds_the_state(
    ci, tmp_path, monkeypatch, capsys, extra
) -> None:
    _, ran, asked = _filing_onto_board(
        ci, tmp_path, monkeypatch, axes=BOARD_AXES, board=9, extra=extra
    )

    err = _refused_before_anything(ci, ran, asked, capsys)

    assert f"--board 9 {ANOTHER_BOARD}, board 7, and is refused: {HOLDS_THE_STATE}" in err
    assert "every command reads an open issue's position from its card on the configured" in err
    assert "To file the issue onto board 7, leave --board out." in err
    assert "`gh project item-add 9 --owner <owner> --url <the issue's url>`" in err
    assert "That card carries no position." in err


@pytest.mark.parametrize("extra", FILING_OR_DRY_RUN)
@pytest.mark.parametrize("axes", STATE_OFF_THE_BOARD)
def test_another_board_is_refused_where_the_board_does_not_hold_the_state(
    ci, tmp_path, monkeypatch, capsys, axes, extra
) -> None:
    """Every issue belongs on the configured board, which every command reads
    and writes, so the refusal reaches every project with a board (DEC-071
    point 1), in that case's own words (point 3)."""
    _, ran, asked = _filing_onto_board(ci, tmp_path, monkeypatch, axes=axes, board=9, extra=extra)

    err = _refused_before_anything(ci, ran, asked, capsys)

    assert (
        f"--board 9 {ANOTHER_BOARD}, board 7, and is refused: every issue belongs on the "
        "configured board, which every command reads and writes, so an issue filed onto "
        "board 9 would have no card where every command looks for one"
    ) in err
    assert "To file the issue onto board 7, leave --board out." in err
    assert "`gh project item-add 9 --owner <owner> --url <the issue's url>`" in err
    assert "That card is the project's own: no command reads or writes it." in err
    assert HOLDS_THE_STATE not in err


@pytest.mark.parametrize("extra", FILING_OR_DRY_RUN)
@pytest.mark.parametrize("axes", EVERY_MAP)
def test_where_no_board_is_configured_any_board_option_is_refused(
    ci, tmp_path, monkeypatch, capsys, axes, extra
) -> None:
    """The project gives no board to compare the option with, and a filing
    adds the issue to no board, so the option would do nothing (DEC-071 point
    2). The message says so, and the board's holding the state is no part of
    it, since no board is configured to hold it (point 3)."""
    _, ran, asked = _filing_onto_board(
        ci, tmp_path, monkeypatch, axes=axes, board=7, board_config="", extra=extra
    )

    err = _refused_before_anything(ci, ran, asked, capsys)

    assert (
        "--board 7 is refused: project/config.yaml configures no board "
        "(`has_projects_v2_board`), so a filing adds the issue to no board"
    ) in err
    assert "To file the issue, leave --board out." in err
    assert "`gh project item-add 7 --owner <owner> --url <the issue's url>`" in err
    assert HOLDS_THE_STATE not in err and ANOTHER_BOARD not in err


@pytest.mark.parametrize("axes", EVERY_MAP)
def test_with_no_board_number_the_refusal_names_that_fault(
    ci, tmp_path, monkeypatch, capsys, axes
) -> None:
    """Every board a filing names is another where the configuration gives no
    number. The message names the missing number as the fault, and says the
    board holds the state where the map binds the state to the board, and
    nowhere else (DEC-071 point 3)."""
    _, ran, asked = _filing_onto_board(
        ci, tmp_path, monkeypatch, axes=axes, board=7, board_config=NO_BOARD_NUMBER
    )

    err = _refused_before_anything(ci, ran, asked, capsys)

    assert "--board 7 is refused: " in err
    assert (
        "project/config.yaml declares a board (`has_projects_v2_board: true`) but gives no "
        "number for it (`projects_v2_board_id`), so the filing has no board to file onto. "
        "That is the fault to mend"
    ) in err
    assert "leave --board out" not in err
    assert (HOLDS_THE_STATE in err) == (axes is BOARD_AXES)


@pytest.mark.parametrize(
    "board_id",
    [pytest.param("7", id="a-number"), pytest.param("'7'", id="a-string")],
)
@pytest.mark.parametrize("axes", EVERY_MAP)
def test_the_configured_boards_own_number_goes_on(
    ci, tmp_path, monkeypatch, capsys, axes, board_id
) -> None:
    """The two are compared as numbers, so a number the configuration writes as a
    string names the same board as the option."""
    board_config = f"has_projects_v2_board: true\nprojects_v2_board_id: {board_id}\n"
    board, ran, _ = _filing_onto_board(
        ci, tmp_path, monkeypatch, axes=axes, board=7, board_config=board_config
    )

    assert ci.main() == 0

    assert _issue_created(ran)
    assert board.adds == [42]
    assert "is refused" not in capsys.readouterr().err


#: Each project's case, as its configuration and map make it. ``{board}`` stands
#: for the option's own number, so the last case configures a board whose number
#: is the option's: the option is refused there only if the check of a number
#: below 1 comes before the comparison with the configured board.
EVERY_CASE = [
    pytest.param(BOARD_AXES, CONFIGURED_BOARD, id="board-holds-state"),
    pytest.param(LABEL_STATE, CONFIGURED_BOARD, id="state-on-labels"),
    pytest.param(STATE_DEGRADES, CONFIGURED_BOARD, id="state-degrades"),
    pytest.param(BOARD_AXES, NO_BOARD_NUMBER, id="no-board-number"),
    pytest.param(None, "", id="no-board"),
    pytest.param(
        BOARD_AXES,
        "has_projects_v2_board: true\nprojects_v2_board_id: {board}\n",
        id="configured-board-of-that-number",
    ),
]


@pytest.mark.parametrize("extra", FILING_OR_DRY_RUN)
@pytest.mark.parametrize(("axes", "board_config"), EVERY_CASE)
def test_a_number_below_1_is_refused_first_in_every_project(
    ci, tmp_path, monkeypatch, capsys, axes, board_config, extra
) -> None:
    """No board has such a number, so the option is refused with a message of its
    own, which takes the place of the case's own, DEC-070's where the board holds
    the state among them (DEC-071 point 3)."""
    _, ran, asked = _filing_onto_board(
        ci,
        tmp_path,
        monkeypatch,
        axes=axes,
        board=0,
        board_config=board_config.format(board=0),
        extra=extra,
    )

    err = _refused_before_anything(ci, ran, asked, capsys)

    assert (
        "--board 0 is refused: no board has the number 0, since a board's number is 1 or more"
    ) in err
    assert "Leave --board out to file the issue as project/config.yaml has it." in err
    for case_said in (ANOTHER_BOARD, HOLDS_THE_STATE, "configures no board", "gives no number"):
        assert case_said not in err


def test_a_negative_number_is_refused_as_below_1(ci, tmp_path, monkeypatch, capsys) -> None:
    _, ran, asked = _filing_onto_board(ci, tmp_path, monkeypatch, axes=BOARD_AXES, board=-1)

    err = _refused_before_anything(ci, ran, asked, capsys)

    assert "--board -1 is refused: no board has the number -1" in err
    assert ANOTHER_BOARD not in err


# --- a board declared with no number (#3244) -----------------------------------
# DEC-019 rejects an issue with no card on the configured board at filing, so a
# configuration that declares a board and gives no number of 1 or more for
# the board, read as a number, leaves a filing no board to add the
# issue to. It is refused before anything is run or asked, as a `--board` that
# does not name the configured board is, rather than filed onto no board.

#: Each such configuration, and what the refusal says it gives for the number.
NO_USABLE_BOARD_NUMBER = [
    pytest.param(NO_BOARD_NUMBER, "gives no number for it", id="missing"),
    pytest.param(f"{NO_BOARD_NUMBER}projects_v2_board_id: null\n", "gives no number", id="null"),
    pytest.param(
        f"{NO_BOARD_NUMBER}projects_v2_board_id: 0\n",
        "gives it `projects_v2_board_id: 0`, which is no board's number",
        id="zero",
    ),
    pytest.param(
        f"{NO_BOARD_NUMBER}projects_v2_board_id: ''\n",
        'gives it `projects_v2_board_id: ""`, which is no board\'s number',
        id="empty",
    ),
]


@pytest.mark.parametrize("extra", FILING_OR_DRY_RUN)
@pytest.mark.parametrize(("board_config", "gives"), NO_USABLE_BOARD_NUMBER)
def test_a_board_with_no_number_refuses_the_filing_before_anything(
    ci, tmp_path, monkeypatch, capsys, board_config, gives, extra
) -> None:
    _, ran, asked = _filing_onto_board(
        ci,
        tmp_path,
        monkeypatch,
        axes=LABEL_STATE,
        board=None,
        board_config=board_config,
        extra=extra,
    )

    err = _refused_before_anything(ci, ran, asked, capsys)

    assert (
        "error: project/config.yaml declares a board (`has_projects_v2_board: true`) but "
    ) in err
    assert gives in err
    assert "so the filing has no board to add the issue to" in err
    assert "Nothing was filed." in err
    assert "Set `projects_v2_board_id: <N>` in project/config.yaml" in err


def test_a_board_option_where_the_configured_number_is_0_names_the_number_as_the_fault(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """A configured `0` is no board's number, so a `--board` meets the refusal of
    a board configured with no number, and never one naming a board 0."""
    _, ran, asked = _filing_onto_board(
        ci,
        tmp_path,
        monkeypatch,
        axes=LABEL_STATE,
        board=7,
        board_config=f"{NO_BOARD_NUMBER}projects_v2_board_id: 0\n",
    )

    err = _refused_before_anything(ci, ran, asked, capsys)

    assert "--board 7 is refused: with no number for the configured board" in err
    assert "gives it `projects_v2_board_id: 0`, which is no board's number" in err
    assert ANOTHER_BOARD not in err


# --- the board a filing's hooks write to (#3240) --------------------------------
# A filing that named another board once added its card there and handed the
# `after_create_issue` hooks the configured board's node, cached in the
# configuration, so the field a hook seeds was written against the wrong board.
# Filing now refuses another board (DEC-071), so a filing's hooks only ever get
# the configured board's card, beside that board's node from its own answer,
# which the cached node addresses and must agree with.

#: The cached node, which `_gh_command_dispatcher`'s board answers to.
CACHED_NODE = "projects_v2_node_id: PVT_project\n"


def _file_with_cached_node(ci, tmp_path, monkeypatch, board: tuple[str, ...]) -> SimpleNamespace:
    """File a Task onto board 7, whose node the configuration caches, with
    ``board`` as its board option; record every `gh` call, each context the
    hooks are handed, and each field write the real `set-board-field` hook makes."""
    root = _stage_capability_tree(tmp_path, has_board=True)
    config = root / "project" / "config.yaml"
    config.write_text(config.read_text(encoding="utf-8") + CACHED_NODE, encoding="utf-8")
    calls: list[list[str]] = []
    answer = _gh_command_dispatcher("https://github.com/acme/repo/issues/42")

    def run(cmd, *args, **kwargs):
        calls.append([str(c) for c in cmd])
        return answer(cmd, *args, **kwargs)

    monkeypatch.setattr(ci.subprocess, "run", run)
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    argv = ["create-issue.py", "--type", "task", "--title", "do a thing", "--parent", "1"]
    argv += ["--workstream", "spyre", "--capability-root", str(root), "--yes", *board]
    monkeypatch.setattr(ci.sys, "argv", argv)

    hooks_module = _hooks_module(ci)
    contexts: list[dict] = []
    writes: list[dict] = []
    real_fire_hooks = ci.fire_hooks

    def capturing_fire_hooks(event, context, config, **kwargs):
        contexts.append(context)
        return real_fire_hooks(event, context, config, **kwargs)

    def fake_write(config, **kwargs):
        writes.append(kwargs)
        return SimpleNamespace(ok=True, detail="set field", error=None)

    monkeypatch.setattr(ci, "fire_hooks", capturing_fire_hooks)
    monkeypatch.setattr(hooks_module.substrate_writes, "write_field_value", fake_write)
    rc = ci.main()
    return SimpleNamespace(rc=rc, calls=calls, contexts=contexts, writes=writes)


def test_a_filing_naming_another_board_writes_no_board_field_while_a_node_is_cached(
    ci, tmp_path, monkeypatch
) -> None:
    run = _file_with_cached_node(ci, tmp_path, monkeypatch, ("--board", "9"))

    assert run.rc == 2
    assert not _filed(run.calls)
    assert not [argv for argv in run.calls if argv[1:3] == ["project", "item-add"]]
    assert run.contexts == [] and run.writes == []


@pytest.mark.parametrize(
    "board",
    [pytest.param((), id="no-board-option"), pytest.param(("--board", "7"), id="its-own-number")],
)
def test_a_filings_hooks_write_to_the_board_its_card_was_added_to(
    ci, tmp_path, monkeypatch, board
) -> None:
    run = _file_with_cached_node(ci, tmp_path, monkeypatch, board)

    assert run.rc == 0
    adds = [argv for argv in run.calls if argv[1:3] == ["project", "item-add"]]
    assert [argv[3] for argv in adds] == ["7"]
    (context,) = run.contexts
    assert context["issue"]["board_item_id"] == "PVTI_newitem"
    assert context["project_node_id"] == "PVT_project"
    assert [(w["item_id"], w["project_id"]) for w in run.writes] == [
        ("PVTI_newitem", "PVT_project")
    ]


def _hooks_module(ci):
    """The hooks module object create-issue.py imported its `fire_hooks` from.

    create-issue does `from _lib.hooks import fire_hooks`, so the function's
    `__module__` names the loaded hooks module; reach it through sys.modules to
    patch the `substrate_writes` seam the hook actually calls.
    """
    return sys.modules[ci.fire_hooks.__module__]


# --- native sub-issue link on --parent (DEC-005, #344) ---------------------
# create-issue sets GitHub's native sub-issue link IN ADDITION to the textual
# first-line parent-ref. These drive the real main() with the containment seam
# stubbed (offline) to prove: the native link is invoked on --parent; the
# textual ref is still written; and a native no-op (unsupported instance) never
# fails the create.


def test_main_parent_invokes_native_sub_issue_link_and_writes_textual_ref(
    ci, tmp_path, monkeypatch
) -> None:
    """On --parent, main() calls the containment seam to set the native link AND
    the created issue body still carries the textual first-line parent-ref
    (DEC-005: native is added, textual is unchanged)."""
    root = _stage_capability_tree(tmp_path, has_board=False)

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/55"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")

    # Capture the body passed to the create call (the textual ref must be there).
    created_body: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created_body["body"] = kwargs["body"]
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)

    # Stub the containment seam: capture the call, report LINKED (no network).
    link_calls: list[dict] = []

    def fake_link(config, *, parent_number, child_number):
        link_calls.append({"parent": parent_number, "child": child_number})
        return _FakeLink("linked", ok=True)

    monkeypatch.setattr(ci, "link_sub_issue", fake_link)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            "--workstream",
            "spyre",
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    rc = ci.main()
    assert rc == 0
    # The native link was invoked for the new child (#55) under parent #1.
    assert link_calls == [{"parent": 1, "child": 55}]
    # The textual first-line parent-ref is still written into the body.
    assert "Feature: #1" in created_body["body"]


def test_main_no_parent_does_not_invoke_native_link(ci, tmp_path, monkeypatch) -> None:
    """Without --parent (milestone parent), the native sub-issue link is NOT
    invoked — a milestone is not a sub-issue relationship."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    # Make milestone an acceptable parent so the no-parent task is allowed.
    (root / "schemas" / "issue-types.yaml").write_text(
        "types:\n"
        "  task:\n"
        "    title_prefix: Task\n"
        "    title_case: title\n"
        "    parent_issue_types: [feature, milestone]\n"
        "    parent_ref_form: 'Feature: #<N>'\n"
        "    parent_ref_optional: true\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/56"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")

    def boom(*a, **k):  # pragma: no cover — must not be reached
        raise AssertionError("native link must not fire without an issue parent")

    monkeypatch.setattr(ci, "link_sub_issue", boom)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--workstream",
            "spyre",
            "--capability-root",
            str(root),
            "--yes",
        ],
    )
    assert ci.main() == 0


def _create_with_link(ci, tmp_path, monkeypatch, link: _FakeLink) -> int:
    """Run `create-issue --parent 1` for issue #57 with the native link stubbed."""
    root = _stage_capability_tree(tmp_path, has_board=False)

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/57"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: link)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            "--workstream",
            "spyre",
            "--capability-root",
            str(root),
            "--yes",
        ],
    )
    return ci.main()


def test_main_parent_native_link_unsupported_does_not_fail_create(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """A native no-op (unsupported instance) never fails the create — main()
    still returns 0 and the issue is created with its textual ref, which
    create-issue (not the seam) says it recorded. Nothing is left to fix, so no
    way back or way out is suggested."""
    link = _FakeLink(
        "native sub-issues unsupported on this instance",
        ok=False,
        outcome=ci.LinkOutcome.UNSUPPORTED,
    )
    assert _create_with_link(ci, tmp_path, monkeypatch, link) == 0
    err = capsys.readouterr().err
    assert "[warn] native sub-issues unsupported on this instance; textual ref recorded" in err
    assert "link-parent" not in err
    assert "containment: textual" not in err


def test_main_parent_native_link_failure_warns_and_names_the_way_back(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """#808: a failed link — a 422 GitHub refused for a reason other than an
    absent feature, say — is not an unsupported instance. The create still
    succeeds on its textual ref (the spine), but the warning carries the seam's
    sentence with GitHub's words and names the command that makes the link once
    the cause is fixed."""
    detail = (
        "GitHub refused to link #57 under #1 (HTTP 422) for a reason pm does not "
        'recognise. GitHub said: "Parent issue is locked"'
    )
    link = _FakeLink(detail, ok=False, outcome=ci.LinkOutcome.FAILED, refused=True)
    assert _create_with_link(ci, tmp_path, monkeypatch, link) == 0
    err = capsys.readouterr().err
    assert f"[warn] {detail}\n" in err
    assert "#57 is filed under #1 by its first line only" in err
    assert "`pkit pm link-parent 57`" in err
    # GitHub refused it, and pm never reads a refusal as an instance without
    # sub-issues (ADR-035): the way out follows.
    assert (
        "  → If this GitHub does not offer sub-issues, set `containment: textual` in "
        "project/substrate-map.yaml and pm stops attempting the native link."
    ) in err


def test_main_parent_native_link_failure_github_did_not_refuse_has_no_way_out(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """A failure GitHub did not refuse (a missing `gh`, a server error) still
    names the way back, but not the textual-mode way out — nothing suggests the
    instance lacks sub-issues."""
    link = _FakeLink(
        "`gh` not on PATH; native sub-issue link skipped",
        ok=False,
        outcome=ci.LinkOutcome.FAILED,
    )
    assert _create_with_link(ci, tmp_path, monkeypatch, link) == 0
    err = capsys.readouterr().err
    assert "`pkit pm link-parent 57`" in err
    assert "containment: textual" not in err


class _FakeLink:
    """Minimal stand-in for containment.LinkResult — carries `ok`, `detail` and,
    for a link that is not `ok`, the `outcome` create-issue reports on and
    whether GitHub `refused` it."""

    def __init__(
        self, detail: str, *, ok: bool, outcome: object = None, refused: bool = False
    ) -> None:
        self.detail = detail
        self.ok = ok
        self.outcome = outcome
        self.refused = refused


# --- #356 end-to-end: classification-faithful create via main() ------------
# These drive the REAL main() against the REAL shipped schemas (issue-types,
# titles, classification) to prove the two acceptance criteria that the unit
# tests above only prove piecewise: a Task under an EPIC opens `EPIC: #N`, and
# `--kind bug` produces a `[Bug]` title.


def _stage_real_schema_tree(tmp_path: Path) -> Path:
    """Stage a capability tree using the REAL shipped schemas + a Task template.

    Symlinks the actual issue-types / titles / classification schemas so the test
    exercises the real vocabulary (EPIC/Feature/Umbrella/Task, the kind→prefix
    map) rather than a hand-rolled fixture that could drift from what ships.
    """
    root = tmp_path / ".pkit" / "capabilities" / "project-management"
    (root / "schemas").mkdir(parents=True)
    (root / "templates").mkdir(parents=True)
    (root / "project").mkdir(parents=True)

    real_schemas = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "schemas"
    for name in ("issue-types.yaml", "titles.yaml", "classification.yaml"):
        (root / "schemas" / name).write_text(
            (real_schemas / name).read_text(encoding="utf-8"), encoding="utf-8"
        )
    (root / "schemas" / "body-format.yaml").write_text("sections: {}\n", encoding="utf-8")

    (root / "templates" / "Task.md").write_text(
        "---\nname: Task\n---\nFeature: #\n\n## What\nfoo\n", encoding="utf-8"
    )
    (root / "project" / "config.yaml").write_text("workstreams: [spyre]\n", encoding="utf-8")
    (root / "project" / "members.yaml").write_text("members: []\n", encoding="utf-8")
    _mark_bootstrapped(root)
    return root


def _dispatcher_with_parent_title(create_url: str, parent_title: str):
    """fake subprocess.run answering a parent's record read with a chosen title."""

    def fake_run(cmd, *args, **kwargs):
        class _Proc:
            returncode = 0
            stdout = ""
            stderr = ""

        proc = _Proc()
        joined = " ".join(str(c) for c in cmd)
        if "issue" in cmd and "create" in cmd:
            proc.stdout = create_url + "\n"
        elif (number := _record_read(cmd)) is not None:
            proc.stdout = _issue_record(number, parent_title)
        elif "repo" in cmd and "view" in cmd:
            proc.stdout = "acme/repo"
        elif "api" in cmd and "user" in joined:
            proc.stdout = "filer-login"
        return proc

    return fake_run


def test_main_task_under_epic_emits_epic_parent_ref(ci, tmp_path, monkeypatch) -> None:
    """Acceptance 2: filing a Task under EPIC #128 opens the body `EPIC: #128`."""
    root = _stage_real_schema_tree(tmp_path)
    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _dispatcher_with_parent_title(
            "https://github.com/acme/repo/issues/355", "[EPIC] A grand thesis here"
        ),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))

    created: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created.update(kwargs)
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "fix the faithful create bug here",
            "--kind",
            "bug",
            "--parent",
            "128",
            "--workstream",
            "spyre",
            "--capability-root",
            str(root),
            "--yes",
        ],
    )
    assert ci.main() == 0
    first_line = created["body"].lstrip().split("\n", 1)[0]
    assert first_line == "EPIC: #128"
    assert "Feature: #128" not in created["body"]
    # Acceptance 3: --kind bug ⇒ [Bug] title prefix.
    assert created["title"].startswith("[Bug] ")


def test_main_body_file_accepts_any_allowed_parent_ref_form(ci, tmp_path, monkeypatch) -> None:
    """Acceptance 5: a --body-file whose first line is any allowed parent-ref form
    for the type is accepted as-is (here `EPIC: #128` for a Task)."""
    root = _stage_real_schema_tree(tmp_path)
    body_file = tmp_path / "body.md"
    body_file.write_text(
        "EPIC: #128\n\n## What\n\nthe work\n\n## Acceptance criteria\n\n- [ ] done\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _dispatcher_with_parent_title(
            "https://github.com/acme/repo/issues/360", "[EPIC] A grand thesis here"
        ),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))

    created: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created.update(kwargs)
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "file with a prepared body here",
            "--kind",
            "bug",
            "--parent",
            "128",
            "--workstream",
            "spyre",
            "--body-file",
            str(body_file),
            "--capability-root",
            str(root),
            "--yes",
        ],
    )
    assert ci.main() == 0
    # Body used verbatim — the supplied EPIC parent-ref is preserved.
    assert created["body"].lstrip().split("\n", 1)[0] == "EPIC: #128"


# --- --body-file first-line check honours hierarchy: advisory (#557) --------
# The greenfield contract "the first line MUST be a parent-ref form" degrades on
# a flat brownfield tracker exactly as the requiredness gate above it does: under
# `hierarchy: advisory` a non-parent-ref first line is ACCEPTED (parentless, body
# verbatim) — the #218 prepared-body path an agent uses to file a parentless
# issue. The check reuses the SAME `_parent_requiredness_is_gated` predicate, so
# it can never disagree with the requiredness gate. Greenfield / `gated` is byte
# unchanged: a non-parent-ref first line still hard-rejects.


def _write_hierarchy_advisory_map(root: Path) -> None:
    """Stage a present substrate-map declaring `hierarchy: advisory`.

    Minimal but schema-shaped: schema_version + the top-level `hierarchy:` key +
    an empty `axes` map (so no axis is served — a flat tracker binds nothing).
    """
    (root / "project" / "substrate-map.yaml").write_text(
        "schema_version: 1\nhierarchy: advisory\naxes: {}\n", encoding="utf-8"
    )


def test_main_body_file_advisory_non_parent_ref_first_line_files_parentless(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """#557: `hierarchy: advisory` + a `--body-file` whose first line is not a
    parent-ref + no `--parent` ⇒ create SUCCEEDS (rc 0), the body is used verbatim
    (parentless), and the `[advisory]` warning is emitted (by the requiredness
    gate, for the missing parent) — mirroring the template-composition path."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    _write_hierarchy_advisory_map(root)
    body_file = tmp_path / "body.md"
    body_file.write_text("## What\n\nthe work\n", encoding="utf-8")

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/70"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))

    created: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created.update(kwargs)
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "file a parentless prepared body here",
            # No --parent — the whole point of #557 on a flat tracker.
            "--body-file",
            str(body_file),
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    assert ci.main() == 0
    # Body used verbatim — the non-parent-ref first line is preserved.
    assert created["body"].lstrip().split("\n", 1)[0] == "## What"
    err = capsys.readouterr().err
    assert "[advisory]" in err
    assert "not gated under hierarchy: advisory" in err


def test_main_body_file_advisory_valid_parent_ref_first_line_accepted(
    ci, tmp_path, monkeypatch
) -> None:
    """#557: under advisory a VALID parent-ref first line is still accepted as-is
    (the ref is recorded when the tracker can express it) — advisory relaxes the
    requirement, it does not reject a supplied ref."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    _write_hierarchy_advisory_map(root)
    body_file = tmp_path / "body.md"
    body_file.write_text("Feature: #1\n\n## What\n\nthe work\n", encoding="utf-8")

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/71"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))

    created: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created.update(kwargs)
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "file a prepared body with a ref here",
            "--parent",
            "1",
            "--body-file",
            str(body_file),
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    assert ci.main() == 0
    assert created["body"].lstrip().split("\n", 1)[0] == "Feature: #1"


def test_main_body_file_advisory_parent_given_non_parent_ref_first_line_silent(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """#557: under advisory a `--parent`-given body whose first line is NOT a ref
    is accepted SILENTLY (rc 0, body verbatim). The requiredness gate owns the sole
    advisory warning and does not fire here (a parent WAS supplied); the body-file
    check does not re-warn — the native `--parent` linkage is what matters, and
    body-text refs aren't machine-checked under advisory."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    _write_hierarchy_advisory_map(root)
    body_file = tmp_path / "body.md"
    body_file.write_text("## What\n\nthe work\n", encoding="utf-8")

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/74"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))

    created: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created.update(kwargs)
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "file a prepared body with a parent but no ref line",
            "--parent",
            "1",
            "--body-file",
            str(body_file),
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    assert ci.main() == 0
    assert created["body"].lstrip().split("\n", 1)[0] == "## What"
    # Accepted silently: no parent-handling advisory warning fires. Neither the
    # (removed) body-file second warning nor the requiredness gate's advisory
    # (which only fires when NO --parent is given) appears. (Unrelated axis-
    # labelling advisories may still print; we assert only on the parent path.)
    err = capsys.readouterr().err
    assert "first line is not a parent-ref form" not in err
    assert "not gated under hierarchy: advisory" not in err


def test_main_body_file_greenfield_non_parent_ref_first_line_hard_errors(
    ci, tmp_path, monkeypatch
) -> None:
    """#557: greenfield (no substrate-map ⇒ `hierarchy: gated`) + a `--body-file`
    whose first line is not a parent-ref form ⇒ the hard error is UNCHANGED (rc 2).
    `--parent` is supplied so the requiredness gate passes and the body-file
    first-line check is the gate that fires."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    # No substrate-map ⇒ greenfield ⇒ gated.
    body_file = tmp_path / "body.md"
    body_file.write_text("## What\n\nthe work\n", encoding="utf-8")

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/72"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "file a prepared body here",
            "--parent",
            "1",
            "--workstream",
            "spyre",
            "--body-file",
            str(body_file),
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    assert ci.main() == 2


def test_main_body_file_parent_ref_optional_type_skips_first_line_check(
    ci, tmp_path, monkeypatch
) -> None:
    """#557 / unchanged: a `parent_ref_optional` type never runs the first-line
    check (it short-circuits on `not parent_ref_optional`), so a non-parent-ref
    first line is accepted even greenfield — independent of hierarchy mode."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    # Rebind the `task` type as parent_ref_optional so the check is short-circuited.
    (root / "schemas" / "issue-types.yaml").write_text(
        "types:\n"
        "  task:\n"
        "    title_prefix: Task\n"
        "    title_case: title\n"
        "    parent_issue_types: [feature, umbrella, epic, milestone]\n"
        "    parent_ref_form: 'Feature: #<N>'\n"
        "    parent_ref_optional: true\n",
        encoding="utf-8",
    )
    body_file = tmp_path / "body.md"
    body_file.write_text("## What\n\nthe work\n", encoding="utf-8")

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/73"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))

    created: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created.update(kwargs)
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "file an optional-parent body here",
            "--workstream",
            "spyre",
            "--body-file",
            str(body_file),
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    assert ci.main() == 0
    assert created["body"].lstrip().split("\n", 1)[0] == "## What"


# --- the containment substrate selector on --parent (DEC-039 D2 / ADR-035, #357)
# A `containment:` selector in the adopter's substrate-map gates the native link.
# `textual` ⇒ skip the native link entirely (the textual child-side ref already
# written is the record); `native` / absent-map ⇒ fire it as #344 does. These
# drive the real main() with the containment seam stubbed (offline) and a staged
# substrate-map to prove each branch of the single decision point.


def _write_substrate_map(root: Path, containment: str | None) -> None:
    """Stage a minimal substrate-map.yaml under the capability tree.

    `containment` None omits the key entirely (so the loader's default — native —
    applies); a string writes `containment: <value>`. A minimal but schema-valid
    map (schema_version + an empty axes map) so the loader parses a present map.
    """
    body = "schema_version: 1\naxes: {}\n"
    if containment is not None:
        body += f"containment: {containment}\n"
    (root / "project" / "substrate-map.yaml").write_text(body, encoding="utf-8")


def test_main_parent_textual_containment_skips_native_link_keeps_textual_ref(
    ci, tmp_path, monkeypatch
) -> None:
    """`containment: textual` ⇒ the native sub-issue link is NOT attempted, but
    the textual first-line parent-ref is STILL written (the universal spine,
    DEC-039 D3). The textual ref is the containment record in this mode."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    _write_substrate_map(root, "textual")

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/58"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")

    created_body: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created_body["body"] = kwargs["body"]
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)

    def boom(*a, **k):  # pragma: no cover — must not be reached
        raise AssertionError("native link must not fire under containment: textual")

    monkeypatch.setattr(ci, "link_sub_issue", boom)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            "--workstream",
            "spyre",
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    rc = ci.main()
    assert rc == 0
    # The textual parent-ref is still the record — written regardless of mode.
    assert "Feature: #1" in created_body["body"]


def test_main_parent_native_containment_invokes_native_link(ci, tmp_path, monkeypatch) -> None:
    """An explicit `containment: native` ⇒ the native sub-issue link fires exactly
    as #344 (greenfield-equivalent)."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    _write_substrate_map(root, "native")

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/59"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")

    link_calls: list[dict] = []

    def fake_link(config, *, parent_number, child_number):
        link_calls.append({"parent": parent_number, "child": child_number})
        return _FakeLink("linked", ok=True)

    monkeypatch.setattr(ci, "link_sub_issue", fake_link)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            "--workstream",
            "spyre",
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    rc = ci.main()
    assert rc == 0
    assert link_calls == [{"parent": 1, "child": 59}]


def test_main_parent_absent_containment_key_defaults_to_native_link(
    ci, tmp_path, monkeypatch
) -> None:
    """A present map with NO `containment:` key keeps the native default — the
    native link fires (absent ⇒ native, the safe direction toward the ideal)."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    _write_substrate_map(root, None)  # present map, containment key omitted

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/60"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")

    link_calls: list[dict] = []

    def fake_link(config, *, parent_number, child_number):
        link_calls.append({"parent": parent_number, "child": child_number})
        return _FakeLink("linked", ok=True)

    monkeypatch.setattr(ci, "link_sub_issue", fake_link)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            "--workstream",
            "spyre",
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    rc = ci.main()
    assert rc == 0
    assert link_calls == [{"parent": 1, "child": 60}]


# --- workstream-requiredness gate honours the substrate-map degrade (#443) --
# The label-fallback (no board) gate must not demand a `--workstream` when the
# substrate-map declares the `workstream` axis `unsupported` — the downstream
# `_build_labels`/`resolve_write` path already DEGRADEs and drops the label, so a
# brownfield adopter with no workstream substrate can file without a throwaway
# value. The gate keys on the SAME `axis_disposition` signal that degradation
# uses, so gate and resolution cannot disagree. Greenfield and a SERVED
# workstream axis are unchanged (still required); the board path already skips.


def _write_workstream_unsupported_map(root: Path) -> None:
    """Stage a present substrate-map declaring the `workstream` axis unsupported.

    Minimal but schema-shaped: schema_version + an `axes` map binding only
    `workstream: {unsupported: true}`. Absence would degrade identically
    (absent ≡ unsupported), but declaring it explicitly makes the intent the
    test asserts on unambiguous.
    """
    (root / "project" / "substrate-map.yaml").write_text(
        "schema_version: 1\naxes:\n  workstream:\n    unsupported: true\n",
        encoding="utf-8",
    )


def test_main_label_fallback_workstream_unsupported_files_without_workstream(
    ci, tmp_path, monkeypatch
) -> None:
    """#443: label-fallback + `workstream: unsupported` + no `--workstream` ⇒
    create SUCCEEDS (rc 0), and no workstream label is written (the axis
    DEGRADEs downstream, exactly as `_build_labels` already does)."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    _write_workstream_unsupported_map(root)

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/61"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))

    created: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created.update(kwargs)
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            # NOTE: no --workstream — the whole point of #443.
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    rc = ci.main()
    assert rc == 0
    # The workstream axis DEGRADEd: no `workstream:*` label was written.
    assert not any(lbl.startswith("workstream:") for lbl in created["labels"])


def test_main_label_fallback_greenfield_still_requires_workstream(
    ci, tmp_path, monkeypatch
) -> None:
    """The unchanged path: label-fallback with NO substrate-map (greenfield) and
    no `--workstream` still hard-refuses (rc 2) — the kit's `workstream:*` label
    IS the adopter's substrate there, so a value is genuinely required."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    # No substrate-map staged ⇒ greenfield ⇒ workstream axis is SERVED.

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/62"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            # No --workstream, and greenfield ⇒ the gate must still fire.
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    assert ci.main() == 2


def test_main_label_fallback_workstream_served_map_still_requires_workstream(
    ci, tmp_path, monkeypatch
) -> None:
    """A present map that BINDS `workstream` (SERVED, not unsupported) keeps the
    requirement — a bound axis has a substrate to write to, so omitting the value
    is still a refusal (rc 2). This pins that the fix keys on `unsupported`, not
    merely on the presence of a map."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    # A present map binding workstream to a label remap ⇒ SERVED.
    (root / "project" / "substrate-map.yaml").write_text(
        "schema_version: 1\naxes:\n  workstream:\n    label:\n      remap:\n        spyre: Spyre\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/63"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            # No --workstream; the axis is SERVED ⇒ the gate must still fire.
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    assert ci.main() == 2


def test_main_label_fallback_workstream_served_default_files_without_workstream(
    ci, tmp_path, monkeypatch
) -> None:
    """#559: label-fallback + a SERVED `workstream` axis carrying a `default:` +
    no `--workstream` ⇒ create SUCCEEDS (rc 0) and the workstream label is written
    FROM THE DEFAULT. The requiredness gate must consult `axis_default` — the SAME
    seed `_build_labels` applies (`value or axis_default(...)`) — so it never
    demands a value the adopter deliberately defaulted. Without the fix the gate
    fired first (rc 2), making the declared default unreachable in label-fallback
    mode."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    # A present map binding workstream to a label remap AND declaring a default ⇒
    # SERVED with a seedable value.
    (root / "project" / "substrate-map.yaml").write_text(
        "schema_version: 1\n"
        "axes:\n"
        "  workstream:\n"
        "    label:\n"
        "      remap:\n"
        "        spyre: Spyre\n"
        "    default: spyre\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/64"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))

    created: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created.update(kwargs)
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            # No --workstream — the default supplies it, so the gate must not fire.
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    assert ci.main() == 0
    # The workstream label was written from the declared default (remapped `Spyre`).
    assert "Spyre" in created["labels"]


def test_main_label_fallback_workstream_title_prefix_bound_no_gate(
    ci, tmp_path, monkeypatch
) -> None:
    """#559: label-fallback + a `title-prefix`-bound `workstream` axis + no
    `--workstream` ⇒ create SUCCEEDS (rc 0) and NO workstream label is written.
    A title-prefix axis is TITLE-carried, so `_build_labels` skips it before
    resolution and writes no label — demanding `--workstream` for it would refuse
    a filing for a value that is never label-written (the over-fire the corrected
    gate excludes via `axis_is_label_bound`/`axis_expects_kit_labels`)."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    (root / "project" / "substrate-map.yaml").write_text(
        "schema_version: 1\n"
        "axes:\n"
        "  workstream:\n"
        "    title-prefix:\n"
        "      remap:\n"
        "        spyre: '[Spyre]'\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/65"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))

    created: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created.update(kwargs)
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            # No --workstream — a title-carried axis is not label-written, so the
            # gate must not fire.
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    assert ci.main() == 0
    assert not any(lbl.startswith("workstream:") for lbl in created["labels"])


def test_main_label_fallback_workstream_derive_bound_no_gate(ci, tmp_path, monkeypatch) -> None:
    """#559: label-fallback + a `derive`-bound `workstream` axis + no
    `--workstream` ⇒ create SUCCEEDS (rc 0) and NO workstream label is written.
    A derive axis has no write-label (`resolve_write` DEGRADEs unconditionally on
    the derive arm), so the corrected gate — which asks the writer's own
    `resolve_write` — does not demand a value that would never be written."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    (root / "project" / "substrate-map.yaml").write_text(
        "schema_version: 1\n"
        "axes:\n"
        "  workstream:\n"
        "    derive:\n"
        "      from: open-closed\n"
        "      states: {}\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/66"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))

    created: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created.update(kwargs)
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            # No --workstream — a derive axis is never label-written, so the gate
            # must not fire.
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    assert ci.main() == 0
    assert not any(lbl.startswith("workstream:") for lbl in created["labels"])


def test_main_label_fallback_workstream_unsupported_skips_value_validation(
    ci, tmp_path, monkeypatch
) -> None:
    """#559 (Fix 2): label-fallback + `workstream: unsupported` + an EXPLICIT
    `--workstream` value NOT in config.yaml's list ⇒ create SUCCEEDS (rc 0) and
    no workstream label is written. The value-validation is substrate-aware: under
    `unsupported` the writer discards the value, so validating it against the
    adopter's declared list would false-refuse a filing for a value that is never
    written. Greenfield still refuses an unknown value (the sibling test below)."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    _write_workstream_unsupported_map(root)

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/67"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))

    created: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created.update(kwargs)
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            # `quantum` is NOT in config.yaml's `workstreams: [spyre]`, but the axis
            # is unsupported ⇒ the value is discarded, so validation must be skipped.
            "--workstream",
            "quantum",
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    assert ci.main() == 0
    assert not any(lbl.startswith("workstream:") for lbl in created["labels"])


def test_main_label_fallback_greenfield_rejects_unknown_workstream_value(
    ci, tmp_path, monkeypatch
) -> None:
    """The unchanged path: greenfield (no map) + an EXPLICIT `--workstream` NOT in
    config.yaml's declared list ⇒ hard-refuse (rc 2). The value WILL be written as
    a `workstream:*` label here, so the typo-catch stays — Fix 2's skip is scoped
    to `unsupported`, never greenfield."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    # No substrate-map staged ⇒ greenfield ⇒ the value is label-written ⇒ validated.

    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _gh_command_dispatcher("https://github.com/acme/repo/issues/68"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            "--workstream",
            "quantum",  # not in `workstreams: [spyre]`
            "--capability-root",
            str(root),
            "--yes",
        ],
    )

    assert ci.main() == 2


# --- #1933: the workstreams file is the allowed set at filing ----------------
# DEC-018 makes `project/workstreams.yaml` authoritative, and DEC-012 refuses a
# value outside the allowed set. The legacy `workstreams:` key of config.yaml is
# read only where the file is absent.

_WORKSTREAMS_FILE = (
    "schema_version: 1\n"
    "workstreams:\n"
    "  spyre:\n"
    "    name: spyre\n"
    "    status: active\n"
    "  legacy:\n"
    "    name: legacy\n"
    "    status: deprecated\n"
)


def _stage_with_workstreams_file(tmp_path: Path, *, legacy: str) -> Path:
    """A label-fallback tree whose workstreams live in the file, the config's key `legacy`."""
    root = _stage_capability_tree(tmp_path, has_board=False)
    (root / "project" / "config.yaml").write_text(legacy, encoding="utf-8")
    (root / "project" / "workstreams.yaml").write_text(_WORKSTREAMS_FILE, encoding="utf-8")
    return root


def _file_with_workstream(ci, monkeypatch, root: Path, workstream: str) -> tuple[int, dict]:
    """Run create-issue main() for a Task in ``workstream``; return (rc, what it created)."""
    monkeypatch.setattr(
        ci.subprocess, "run", _gh_command_dispatcher("https://github.com/acme/repo/issues/69")
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))
    created: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created.update(kwargs)
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            "task",
            "--title",
            "do a thing",
            "--parent",
            "1",
            "--workstream",
            workstream,
            "--capability-root",
            str(root),
            "--yes",
        ],
    )
    return ci.main(), created


def test_filing_refuses_a_workstream_the_file_lacks_where_the_legacy_key_is_empty(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """The reported gap: an empty legacy key, as in project-kit, let any value through."""
    root = _stage_with_workstreams_file(tmp_path, legacy="workstreams: []\n")
    rc, created = _file_with_workstream(ci, monkeypatch, root, "no-such-workstream")
    err = capsys.readouterr().err
    assert rc == 2
    assert created == {}
    assert "'no-such-workstream' is not in project/workstreams.yaml" in err
    assert "Its active workstreams: spyre." in err


def test_filing_refuses_a_deprecated_workstream(ci, tmp_path, monkeypatch, capsys) -> None:
    root = _stage_with_workstreams_file(tmp_path, legacy="workstreams: []\n")
    rc, created = _file_with_workstream(ci, monkeypatch, root, "legacy")
    assert rc == 2
    assert created == {}
    assert "'legacy' is deprecated in project/workstreams.yaml" in capsys.readouterr().err


def test_filing_takes_an_active_workstream_of_the_file(ci, tmp_path, monkeypatch) -> None:
    root = _stage_with_workstreams_file(tmp_path, legacy="workstreams: []\n")
    rc, created = _file_with_workstream(ci, monkeypatch, root, "spyre")
    assert rc == 0
    assert "workstream:spyre" in created["labels"]


def test_a_workstream_add_workstream_adds_is_taken_at_the_next_filing(
    ci, tmp_path, monkeypatch
) -> None:
    """The other half of the gap: the 0.5.0 migration left `[spyre]` in config.yaml,
    and a workstream added since lives only in the file."""
    root = _stage_with_workstreams_file(tmp_path, legacy="workstreams: [spyre]\n")
    spec = importlib.util.spec_from_file_location(
        "pm_add_workstream_for_filing", SCRIPT_PATH.parent / "add-workstream.py"
    )
    assert spec is not None and spec.loader is not None
    add_workstream = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(add_workstream)
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(add_workstream.session_guard, "enforce", lambda **k: True)
    monkeypatch.setattr(
        add_workstream.sys,
        "argv",
        ["add-workstream.py", "quantum", "--skip-label", "--capability-root", str(root), "--yes"],
    )
    assert add_workstream.main() == 0

    rc, created = _file_with_workstream(ci, monkeypatch, root, "quantum")
    assert rc == 0
    assert "workstream:quantum" in created["labels"]


# --- #454: a title-prefix-bound axis writes NO label -----------------------
# In brownfield with a `substrate-map.yaml` binding the `type` axis via
# `title-prefix` (structural remap task:[Task], feature:[Feature], …),
# `--kind feature` used to resolve `feature` through the `type` axis to the
# STRING `[Feature]`, which `_build_labels` applied as a `gh --label` — but there
# are no bracket labels (the brackets are TITLE prefixes), so `gh issue create`
# hard-failed `'[Feature]' not found`. `--kind feature` (the default kind) is the
# sole kind whose name collides with the structural-type remap key. The fix: a
# title-prefix-bound axis is title-carried, so it contributes NO write-label.


def _type_title_prefix_map(ci):
    """A brownfield map binding `type` via title-prefix WITH a `feature:` entry.

    This is the #454 collision shape (the reference AUJ map omits `feature`; the
    adopter's real map includes it). `priority` is label-bound so the greenfield-
    analogue label path stays exercised alongside the title-carried type axis.
    """
    return ci.axis_labels.SubstrateMap(
        axes={
            "type": {
                "title-prefix": {
                    "remap": {
                        "task": "[Task]",
                        "epic": "[EPIC]",
                        "feature": "[Feature]",
                        "umbrella": "[Umbrella]",
                    }
                }
            },
            "priority": {"label": {"remap": {"High": "P0", "Medium": "P1", "Low": "P2"}}},
        }
    )


def test_build_labels_title_prefix_type_kind_feature_writes_no_label(ci) -> None:
    """#454 core: `--kind feature` under a title-prefix-bound `type` axis writes
    NO `[Feature]` label — the axis is title-carried, so it contributes no label
    (and no advisory: it is served in the title, not degraded)."""
    substrate_map = _type_title_prefix_map(ci)
    labels, advisories, resolved_by_axis = ci._build_labels(
        kind="feature",
        priority="Medium",
        workstream=None,
        config={},
        substrate_map=substrate_map,
    )
    assert "[Feature]" not in labels
    assert "type" not in resolved_by_axis
    # Not a DEGRADE → no "unsupported" advisory for the type axis.
    assert not any("type" in a for a in advisories)


def test_build_labels_title_prefix_type_no_label_for_any_kind(ci) -> None:
    """The title-carried skip is per-AXIS, not per-value: a kind whose value DOES
    resolve to a prefix (`task` → `[Task]`) also writes no label — the whole
    `type` axis is title-carried, so no bracket string ever reaches a label."""
    substrate_map = _type_title_prefix_map(ci)
    for kind in ("task", "feature", "epic", "umbrella"):
        labels, _adv, resolved = ci._build_labels(
            kind=kind,
            priority="Medium",
            workstream=None,
            config={},
            substrate_map=substrate_map,
        )
        assert not any(lbl.startswith("[") for lbl in labels), kind
        assert "type" not in resolved, kind


def test_build_labels_title_prefix_map_still_writes_label_bound_axis(ci) -> None:
    """The fix is scoped to the title-carried axis: a `label`-bound axis in the
    SAME map still writes its remapped label (here `priority: Medium` → `P1`),
    so the map's other axes are unaffected."""
    substrate_map = _type_title_prefix_map(ci)
    labels, _adv, resolved = ci._build_labels(
        kind="feature",
        priority="Medium",
        workstream=None,
        config={},
        substrate_map=substrate_map,
    )
    assert "P1" in labels
    assert resolved["priority"] == "P1"


def test_build_labels_greenfield_type_still_writes_kit_label(ci) -> None:
    """The greenfield (no-map) path is unchanged: `--kind feature` still writes
    the kit's own `type:feature` label — the title-carried skip only fires under a
    title-prefix binding, never in greenfield."""
    labels, _adv, resolved = ci._build_labels(
        kind="feature",
        priority="Medium",
        workstream=None,
        config={},
        substrate_map=None,
    )
    assert "type:feature" in labels
    assert resolved["type"] == "type:feature"


# --- carriage decides the label, per axis (#712 / DEC-051) -------------------
#
# `priority` / `workstream` used to be appended to the resolution list only
# `if not has_board` — a board-versus-label decision taken BEFORE the seam was
# consulted. Under a configured board a label-bound axis never reached the seam,
# so no label was written for an axis whose own map said labels carry it, and
# nothing wrote the board field either: the value landed nowhere (#708).

_BOARD_CONFIG_ONLY = {"has_projects_v2_board": True, "projects_v2_board_id": 7}


def test_build_labels_map_binding_beats_the_board_flag(ci) -> None:
    """A `label` binding governs the axis it names, board flag or not — the label
    is written, and it is the ADOPTER's (`P0`), not the kit's `priority:High`."""
    sm = ci.axis_labels.SubstrateMap(axes={"priority": {"label": {"remap": {"High": "P0"}}}})
    labels, advisories, resolved = ci._build_labels(
        kind="feature",
        priority="High",
        workstream=None,
        config=_BOARD_CONFIG_ONLY,
        substrate_map=sm,
    )
    assert "P0" in labels
    assert resolved["priority"] == "P0"
    assert not any("priority" in a for a in advisories)


def test_build_labels_board_carried_axis_writes_no_label_and_no_advisory(ci) -> None:
    """The map binds `priority` to the board, so the board carries it: no label —
    and NO "unsupported" advisory, because the axis is SERVED. `resolve_write`
    returns DEGRADE for a board-carried axis exactly as it does for an absent one,
    so a writer keying on the resolver alone would report a served axis as
    unsupported (ADR-053 decision point 6)."""
    labels, advisories, resolved = ci._build_labels(
        kind="feature",
        priority="High",
        workstream=None,
        config=_BOARD_CONFIG_ONLY,
        substrate_map=ci.axis_labels.SubstrateMap(
            axes={"type": {"kit-label": True}, "priority": {"board": True}}
        ),
    )
    assert not any(lbl.startswith("priority") or lbl == "P0" for lbl in labels)
    assert "priority" not in resolved
    assert not any("priority" in a for a in advisories)


def test_build_labels_declared_unsupported_axis_still_advises(ci) -> None:
    """The advisory is not removed, only narrowed to the axes it is true of: an
    axis the adopter declared `unsupported`, with no board to fall through to,
    genuinely has no substrate and still says so."""
    sm = ci.axis_labels.SubstrateMap(axes={"priority": {"unsupported": True}})
    labels, advisories, _resolved = ci._build_labels(
        kind="feature",
        priority="High",
        workstream=None,
        config={"has_projects_v2_board": False},
        substrate_map=sm,
    )
    assert not any(lbl.startswith("priority") for lbl in labels)
    assert any("priority" in a and "unsupported" in a for a in advisories)


def test_build_labels_label_bound_type_still_writes_its_label(ci) -> None:
    """A `label`-bound (greenfield-analogue) `type` axis still writes its remapped
    label — the skip keys on the `title-prefix` binding KIND, not merely on the
    presence of a map, so a brownfield adopter who label-binds `type` is
    unaffected."""
    label_bound = ci.axis_labels.SubstrateMap(
        axes={"type": {"label": {"remap": {"feature": "kind/feature"}}}}
    )
    labels, _adv, resolved = ci._build_labels(
        kind="feature",
        priority="Medium",
        workstream=None,
        config={},
        substrate_map=label_bound,
    )
    assert "kind/feature" in labels
    assert resolved["type"] == "kind/feature"


# --- the native link from the body's first line (#1033) ----------------------
# A body filed from a file linked natively only when --parent was also passed;
# the parent written on its first line was recorded as text but never linked.
# Without --parent, create-issue now links the issue parent the first line names,
# under the same containment-mode gate as --parent. These drive the REAL main()
# against the REAL shipped schemas, filing under a milestone (the flag that lets
# a Task be filed without --parent) with the containment seam stubbed offline.


_MILESTONE_ROWS = [
    {"number": 5, "title": "Milestone 5: the release"},
    {"number": 6, "title": "Milestone 6: the next one"},
]


def _dispatcher_with_milestone(create_url: str):
    """fake subprocess.run: `issue create` → the URL; the open-milestones read →
    milestones #5 and #6; a parent's record read → an EPIC; everything else a
    benign empty success."""

    def fake_run(cmd, *args, **kwargs):
        class _Proc:
            returncode = 0
            stdout = ""
            stderr = ""

        proc = _Proc()
        joined = " ".join(str(c) for c in cmd)
        if "issue" in cmd and "create" in cmd:
            proc.stdout = create_url + "\n"
        elif "milestones" in joined:
            proc.stdout = json.dumps(_MILESTONE_ROWS)
        elif (number := _record_read(cmd)) is not None:
            proc.stdout = _issue_record(number)
        elif "repo" in cmd and "view" in cmd:
            proc.stdout = "acme/repo"
        elif "api" in cmd and "user" in joined:
            proc.stdout = "filer-login"
        return proc

    return fake_run


def _file_from_body(
    ci,
    tmp_path,
    monkeypatch,
    *,
    body: str,
    extra: list[str],
    issue_type: str = "task",
    root: Path | None = None,
):
    """Run create-issue with a prepared body; return (rc, link calls, created)."""
    root = root or _stage_real_schema_tree(tmp_path)
    body_file = tmp_path / "body.md"
    body_file.write_text(body, encoding="utf-8")
    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _dispatcher_with_milestone("https://github.com/acme/repo/issues/400"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")

    link_calls: list[dict] = []

    def fake_link(config, *, parent_number, child_number):
        link_calls.append({"parent": parent_number, "child": child_number})
        return _FakeLink(f"linked #{child_number} under #{parent_number}", ok=True)

    monkeypatch.setattr(ci, "link_sub_issue", fake_link)
    created: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created.update(kwargs)
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            issue_type,
            "--title",
            "a prepared body filed here",
            "--workstream",
            "spyre",
            "--body-file",
            str(body_file),
            "--capability-root",
            str(root),
            "--yes",
            *extra,
        ],
    )
    return ci.main(), link_calls, created


@pytest.mark.parametrize(
    ("issue_type", "first_line", "parent"),
    [
        ("task", "Feature: #77", 77),
        ("task", "EPIC: #78", 78),
        ("task", "Umbrella: #79", 79),
        ("feature", "EPIC: #80", 80),
        ("umbrella", "Umbrella: #81", 81),
    ],
)
def test_body_first_line_issue_parent_is_linked_without_parent_flag(
    ci, tmp_path, monkeypatch, capsys, issue_type, first_line, parent
) -> None:
    """No --parent, and the first line names an EPIC / Feature / Umbrella: the
    new issue is linked natively under it, exactly as --parent would link it."""
    rc, link_calls, created = _file_from_body(
        ci,
        tmp_path,
        monkeypatch,
        body=f"{first_line}\n\n## What\n\nthe work\n",
        extra=["--milestone", "5"],
        issue_type=issue_type,
    )
    assert rc == 0
    assert link_calls == [{"parent": parent, "child": 400}]
    # The body is still used verbatim — the textual record is unchanged.
    assert created["body"].lstrip().split("\n", 1)[0] == first_line
    # The pre-flight says where the parent came from.
    assert f"#{parent}  (from the body's first line)" in capsys.readouterr().out


def test_body_first_line_milestone_parent_links_nothing(ci, tmp_path, monkeypatch) -> None:
    """A `Milestone:` first line names no issue: nothing is linked natively (a
    milestone scopes issues through its own Milestone field)."""
    rc, link_calls, _created = _file_from_body(
        ci,
        tmp_path,
        monkeypatch,
        body="Milestone: [#5](../milestone/5)\n\n## What\n\nthe work\n",
        extra=["--milestone", "5"],
    )
    assert rc == 0
    assert link_calls == []


def test_parent_flag_disagreeing_with_first_line_is_refused_before_filing(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """--parent and a first line naming a different issue would leave the native
    link and the textual record disagreeing from the start: refused, nothing filed."""
    rc, link_calls, created = _file_from_body(
        ci,
        tmp_path,
        monkeypatch,
        body="Feature: #78\n\n## What\n\nthe work\n",
        extra=["--parent", "77"],
    )
    assert rc == 2
    assert created == {}, "nothing may be filed"
    assert link_calls == []
    err = capsys.readouterr().err
    assert "#77" in err and "#78" in err


@pytest.mark.parametrize("first_line", ["Feature: #2 — auth", "Epic: #2", "Related: #2"])
def test_parent_flag_disagreeing_with_a_loose_first_line_is_refused_under_advisory(
    ci, tmp_path, monkeypatch, capsys, first_line
) -> None:
    """Under `hierarchy: advisory` a body whose first line is not an allowed form
    is filed as written — but a loose line still names its parent for every
    reader, the close gate included, so `--parent 3` beside a line naming #2 is
    two parents from birth: refused, nothing filed (#1281)."""
    root = _stage_real_schema_tree(tmp_path)
    _write_hierarchy_advisory_map(root)
    rc, link_calls, created = _file_from_body(
        ci,
        tmp_path,
        monkeypatch,
        body=f"{first_line}\n\n## What\n\nthe work\n",
        extra=["--parent", "3"],
        root=root,
    )
    assert rc == 2
    assert created == {}, "nothing may be filed"
    assert link_calls == []
    assert "(#3 vs #2)" in capsys.readouterr().err


def test_parent_flag_naming_the_loose_lines_issue_is_no_disagreement(
    ci, tmp_path, monkeypatch
) -> None:
    root = _stage_real_schema_tree(tmp_path)
    _write_hierarchy_advisory_map(root)
    rc, link_calls, created = _file_from_body(
        ci,
        tmp_path,
        monkeypatch,
        body="Feature: #2 — auth\n\n## What\n\nthe work\n",
        extra=["--parent", "2"],
        root=root,
    )
    assert rc == 0
    assert link_calls == [{"parent": 2, "child": 400}]
    assert created["body"].lstrip().split("\n", 1)[0] == "Feature: #2 — auth"


def test_parent_flag_agreeing_with_first_line_links_once(ci, tmp_path, monkeypatch) -> None:
    """The same issue on both is no conflict: one link, under that parent."""
    rc, link_calls, _created = _file_from_body(
        ci,
        tmp_path,
        monkeypatch,
        body="Feature: #77\n\n## What\n\nthe work\n",
        extra=["--parent", "77"],
    )
    assert rc == 0
    assert link_calls == [{"parent": 77, "child": 400}]


def test_body_first_line_parent_in_textual_mode_skips_link_and_refreshes_view(
    ci, tmp_path, monkeypatch
) -> None:
    """`containment: textual` gates the derived link exactly as it gates --parent:
    no native link, and the named parent's children view is refreshed."""
    root = _stage_real_schema_tree(tmp_path)
    _write_substrate_map(root, "textual")
    refreshed: list[dict] = []

    def fake_refresh(config, *, parent_number, containment_mode):
        refreshed.append({"parent": parent_number, "mode": containment_mode})

    monkeypatch.setattr(ci, "_refresh_parent_children_view", fake_refresh)
    rc, link_calls, _created = _file_from_body(
        ci,
        tmp_path,
        monkeypatch,
        body="Feature: #77\n\n## What\n\nthe work\n",
        extra=["--milestone", "5"],
        root=root,
    )
    assert rc == 0
    assert link_calls == [], "native link must not fire under containment: textual"
    assert refreshed == [{"parent": 77, "mode": "textual"}]


# --- the containment graph refuses a parent the type may not sit under (#1313) --
# DEC-005 refuses a filing that breaks issue-types.yaml's containment graph
# before anything is written (hard-reject: no --bypass, no --force). The pairings
# come from the shipped schema: every type that takes an issue parent, against
# every type, refused where the parent's type is not among the child's
# `parent_issue_types`. The parent is read through the containment seam.


def _shipped_issue_types() -> dict:
    from ruamel.yaml import YAML

    shipped = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "schemas"
    return YAML(typ="safe").load((shipped / "issue-types.yaml").read_text(encoding="utf-8"))


_TYPES = _shipped_issue_types()["types"]
_PAIRINGS = [
    (child, parent)
    for child, entry in sorted(_TYPES.items())
    if any(p != "milestone" for p in entry["parent_issue_types"])
    for parent in sorted(_TYPES)
]
_IMPOSSIBLE = [(c, p) for c, p in _PAIRINGS if p not in _TYPES[c]["parent_issue_types"]]
_ALLOWED = [(c, p) for c, p in _PAIRINGS if p in _TYPES[c]["parent_issue_types"]]


def _type_prefix(structural_type: str) -> str:
    entry = _TYPES[structural_type]
    prefix = entry["title_prefix"]
    return prefix.upper() if entry.get("title_case") == "upper" else prefix


def _a(noun: str) -> str:
    return f"{'an' if noun[0] in 'aeiou' else 'a'} {noun}"


def _write_map(root: Path, text: str) -> None:
    (root / "project" / "substrate-map.yaml").write_text(
        f"schema_version: 1\n{text}", encoding="utf-8"
    )


# A map typing issues by the kit's own prefixes, under `hierarchy: advisory`: the
# graph is checked wherever both types can be told, advisory or not.
_ADVISORY_TYPED_BY_TITLE = (
    "hierarchy: advisory\n"
    "axes:\n"
    "  type:\n"
    "    title-prefix:\n"
    "      remap: {epic: '[EPIC]', feature: '[Feature]', umbrella: '[Umbrella]', task: '[Task]'}\n"
)
# A map typing a Feature as `[Story]`, and a map whose type is not title-carried.
_STORY_MAP = (
    "axes:\n  type:\n    title-prefix:\n      remap: {feature: '[Story]', task: '[Task]'}\n"
)
_TYPE_BY_LABEL_MAP = "axes:\n  type:\n    label:\n      remap: {bug: 'kind/bug'}\n"


def _file_under(
    ci,
    tmp_path,
    monkeypatch,
    *,
    child: str,
    parent_title: str | None,
    extra: tuple[str, ...] = ("--parent", "9"),
    root: Path | None = None,
    parent_labels: tuple[str, ...] = (),
    parent_record: dict | None = None,
):
    """Run create-issue for a new `child` with #9's record answering `parent_title`
    (None: the read fails) and `parent_labels`, `parent_record` overriding its
    fields. Returns (rc, the created issue's fields, link calls, every gh argv run,
    the issue numbers the seam read)."""
    root = root or _stage_real_schema_tree(tmp_path)
    calls: list[list[str]] = []
    read: list[int] = []

    def fake_run(cmd, *args, **kwargs):
        class _Proc:
            returncode = 0
            stdout = ""
            stderr = ""

        proc = _Proc()
        calls.append([str(c) for c in cmd])
        joined = " ".join(str(c) for c in cmd)
        if "issue" in cmd and "create" in cmd:
            proc.stdout = "https://github.com/acme/repo/issues/500\n"
        elif (number := _record_read(cmd)) is not None:
            read.append(number)
            if parent_title is None:
                proc.returncode = 1
                proc.stderr = "HTTP 502: Bad Gateway"
            else:
                proc.stdout = _issue_record(number, parent_title, parent_labels, parent_record)
        elif "milestones" in joined:
            proc.stdout = json.dumps(_MILESTONE_ROWS)
        elif "repo" in cmd and "view" in cmd:
            proc.stdout = "acme/repo"
        elif "api" in cmd and "user" in joined:
            proc.stdout = "filer-login"
        return proc

    monkeypatch.setattr(ci.subprocess, "run", fake_run)
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    link_calls: list[dict] = []

    def fake_link(config, *, parent_number, child_number):
        link_calls.append({"parent": parent_number, "child": child_number})
        return _FakeLink(f"linked #{child_number} under #{parent_number}", ok=True)

    monkeypatch.setattr(ci, "link_sub_issue", fake_link)
    created: dict = {}
    real_create = ci._gh_create_issue

    def capturing_create(**kwargs):
        created.update(kwargs)
        return real_create(**kwargs)

    monkeypatch.setattr(ci, "_gh_create_issue", capturing_create)
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            child,
            "--title",
            "a filing under a parent",
            "--workstream",
            "spyre",
            "--capability-root",
            str(root),
            "--yes",
            *extra,
        ],
    )
    return ci.main(), created, link_calls, calls, read


def _nothing_written(created: dict, link_calls: list, calls: list[list[str]]) -> bool:
    """No issue filed, no native link, no label or body written, no comment."""
    writes = [c for c in calls if {"create", "edit", "comment", "item-add"} & set(c)]
    return created == {} and link_calls == [] and writes == []


def test_the_shipped_schema_defines_impossible_and_allowed_pairings() -> None:
    assert ("task", "task") in _IMPOSSIBLE and ("feature", "feature") in _IMPOSSIBLE
    assert ("umbrella", "feature") in _IMPOSSIBLE
    assert ("task", "epic") in _ALLOWED and ("feature", "umbrella") in _ALLOWED


@pytest.mark.parametrize(("child", "parent"), _IMPOSSIBLE)
@pytest.mark.parametrize("dry_run", [False, True], ids=["write", "dry-run"])
def test_parent_flag_of_a_type_the_child_may_not_sit_under_is_refused(
    ci, tmp_path, monkeypatch, capsys, child: str, parent: str, dry_run: bool
) -> None:
    """Refused before anything is written, `--dry-run` alike, exit 2: the message
    names the child's type, the parent's, and the forms the child's type allows."""
    extra = ("--parent", "9", *(("--dry-run",) if dry_run else ()))
    rc, created, link_calls, calls, read = _file_under(
        ci,
        tmp_path,
        monkeypatch,
        child=child,
        parent_title=f"[{_type_prefix(parent)}] x",
        extra=extra,
    )
    out, err = capsys.readouterr()

    assert rc == 2
    assert read == [9], "the parent is read once, through the seam"
    assert _nothing_written(created, link_calls, calls)
    assert "[dry-run]" not in out and "about to create issue" not in out
    assert f"error: {_a(child)} may not sit under #9, which is {_a(parent)}" in err
    assert f"`{_TYPES[child]['parent_ref_form']}`" in err
    assert "Nothing was filed." in err


@pytest.mark.parametrize(("child", "parent"), _ALLOWED)
def test_parent_flag_of_a_type_the_child_may_sit_under_is_filed_and_linked(
    ci, tmp_path, monkeypatch, capsys, child: str, parent: str
) -> None:
    rc, created, link_calls, _calls, _read = _file_under(
        ci, tmp_path, monkeypatch, child=child, parent_title=f"[{_type_prefix(parent)}] x"
    )

    assert rc == 0
    assert created["body"].lstrip().split("\n", 1)[0] == f"{_type_prefix(parent)}: #9"
    assert link_calls == [{"parent": 9, "child": 500}]
    assert "[warn]" not in capsys.readouterr().err


def test_a_kind_prefixed_task_is_read_as_a_task_and_refused_as_a_parent(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """A Task's title may carry its kind's prefix (`[Bug]`, `[Docs]`, …): the
    parent is read as the Task it is, and a Task under it is refused."""
    rc, created, link_calls, calls, _read = _file_under(
        ci, tmp_path, monkeypatch, child="task", parent_title="[Bug] a kind-prefixed task"
    )

    assert rc == 2
    assert _nothing_written(created, link_calls, calls)
    assert "a task may not sit under #9, which is a task" in capsys.readouterr().err


def test_an_untitled_kind_labelled_parent_is_a_task_in_greenfield(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """With no type prefix on its title, a parent's `type:bug` label says it is a
    Task, so a Task under it is refused."""
    rc, created, link_calls, calls, _read = _file_under(
        ci,
        tmp_path,
        monkeypatch,
        child="task",
        parent_title="Login crashes",
        parent_labels=("type:bug",),
    )

    assert rc == 2
    assert _nothing_written(created, link_calls, calls)
    assert "a task may not sit under #9, which is a task" in capsys.readouterr().err


def test_parent_whose_type_cannot_be_told_is_filed_under_with_a_warning(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """An untyped parent is outside the containment graph: the filing goes ahead,
    the first line takes the form's first option, and one warning says nothing
    was checked — a legacy tree stays linkable."""
    rc, created, link_calls, _calls, _read = _file_under(
        ci, tmp_path, monkeypatch, child="task", parent_title="no type prefix"
    )
    err = capsys.readouterr().err

    assert rc == 0
    assert created["body"].lstrip().split("\n", 1)[0] == "Feature: #9"
    assert link_calls == [{"parent": 9, "child": 500}]
    warning = (
        "[warn] #9's type cannot be told, so whether a task may sit under it was not "
        "checked (an issue whose type cannot be told is outside the containment graph)."
    )
    assert err.count(warning) == 1


@pytest.mark.parametrize("dry_run", [False, True], ids=["write", "dry-run"])
def test_parent_that_cannot_be_read_is_refused_as_a_tracker_failure(
    ci, tmp_path, monkeypatch, capsys, dry_run: bool
) -> None:
    """Nothing can be checked against a parent that cannot be read: refused before
    anything is written, with the gh-failure exit code, 3."""
    extra = ("--parent", "9", *(("--dry-run",) if dry_run else ()))
    rc, created, link_calls, calls, _read = _file_under(
        ci, tmp_path, monkeypatch, child="task", parent_title=None, extra=extra
    )

    assert rc == 3
    assert _nothing_written(created, link_calls, calls)
    assert (
        'error: #9 could not be read (gh exited 1. gh said: "HTTP 502: Bad Gateway"), so '
        "whether a task may sit under it cannot be checked. Nothing was filed."
    ) in capsys.readouterr().err


@pytest.mark.parametrize(
    ("record", "said"),
    [
        ({"pull_request": {"url": "u"}}, "#9 is a pull request"),
        ({"number": 30}, "the record gh returned is #30's, not #9's"),
    ],
    ids=["pull-request", "redirected"],
)
def test_a_parent_number_that_names_no_issue_here_is_refused(
    ci, tmp_path, monkeypatch, capsys, record, said
) -> None:
    """A pull request, or an issue transferred elsewhere, is no parent: the filing
    is refused as a request it cannot honour, exit 2."""
    rc, created, link_calls, calls, _read = _file_under(
        ci,
        tmp_path,
        monkeypatch,
        child="task",
        parent_title="[Feature] looks like a parent",
        parent_record=record,
    )
    err = capsys.readouterr().err

    assert rc == 2
    assert _nothing_written(created, link_calls, calls)
    assert f"error: #9 is not an issue in this repository — {said}" in err
    assert "so a task cannot sit under it. Nothing was filed." in err


def test_first_line_parent_of_a_type_the_child_may_not_sit_under_is_refused(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """Without --parent the parent is the one the body's first line asserts, and
    it is held to the graph the same way."""
    root = _stage_real_schema_tree(tmp_path)
    body_file = tmp_path / "body.md"
    body_file.write_text("Feature: #9\n\n## What\n\nthe work\n", encoding="utf-8")
    rc, created, link_calls, calls, _read = _file_under(
        ci,
        tmp_path,
        monkeypatch,
        child="task",
        parent_title="[Task] another task",
        extra=("--body-file", str(body_file), "--milestone", "5"),
        root=root,
    )

    assert rc == 2
    assert _nothing_written(created, link_calls, calls)
    assert "a task may not sit under #9, which is a task" in capsys.readouterr().err


def test_containment_stays_hard_under_hierarchy_advisory(ci, tmp_path, monkeypatch, capsys) -> None:
    """`hierarchy: advisory` relaxes whether a parent is required, never which
    type may sit under which (DEC-036 D4): a Task under a Task is still refused
    wherever the map tells both types."""
    root = _stage_real_schema_tree(tmp_path)
    _write_map(root, _ADVISORY_TYPED_BY_TITLE)
    rc, created, link_calls, calls, _read = _file_under(
        ci, tmp_path, monkeypatch, child="task", parent_title="[Task] another", root=root
    )

    assert rc == 2
    assert _nothing_written(created, link_calls, calls)
    assert "a task may not sit under #9, which is a task" in capsys.readouterr().err


def test_an_advisory_feature_body_asserting_a_feature_parent_is_refused(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """`Feature: #9` is not a form a Feature may have, and `hierarchy: advisory`
    lets the body through the form check — but the line asserts #9 under a type's
    own label, so a Feature under that Feature is refused all the same."""
    root = _stage_real_schema_tree(tmp_path)
    _write_map(root, _ADVISORY_TYPED_BY_TITLE)
    body_file = tmp_path / "body.md"
    body_file.write_text("Feature: #9\n\n## What\n\nthe work\n", encoding="utf-8")
    rc, created, link_calls, calls, read = _file_under(
        ci,
        tmp_path,
        monkeypatch,
        child="feature",
        parent_title="[Feature] a capability",
        extra=("--body-file", str(body_file)),
        root=root,
    )

    assert rc == 2
    assert read == [9]
    assert _nothing_written(created, link_calls, calls)
    assert "a feature may not sit under #9, which is a feature" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("child", "first_line", "map_text"),
    [
        ("epic", "Supersedes: #120", None),
        ("task", "Related: #45", _ADVISORY_TYPED_BY_TITLE),
    ],
    ids=["epic-supersedes", "advisory-related"],
)
def test_a_first_line_naming_an_issue_under_another_word_asserts_no_parent(
    ci, tmp_path, monkeypatch, child, first_line, map_text
) -> None:
    """The refusal holds only a line under an issue type's own label: an EPIC
    opening `Supersedes: #120`, or an advisory Task opening `Related: #45`, files,
    and no parent is read."""
    root = _stage_real_schema_tree(tmp_path)
    if map_text is not None:
        _write_map(root, map_text)
    body_file = tmp_path / "body.md"
    body_file.write_text(f"{first_line}\n\n## What\n\nthe work\n", encoding="utf-8")
    rc, created, link_calls, _calls, read = _file_under(
        ci,
        tmp_path,
        monkeypatch,
        child=child,
        parent_title="[Task] never read",
        extra=("--body-file", str(body_file)),
        root=root,
    )

    assert rc == 0
    assert read == [], "the parent reader is never called"
    assert link_calls == []
    assert created["body"].lstrip().split("\n", 1)[0] == first_line


def test_under_a_story_map_a_feature_under_a_story_is_refused(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """Under a map typing a Feature `[Story]`, the parent is typed by the map's
    prefixes: a `[Story]` is a Feature, and a Feature may not sit under it."""
    root = _stage_real_schema_tree(tmp_path)
    _write_map(root, _STORY_MAP)
    rc, created, link_calls, calls, _read = _file_under(
        ci, tmp_path, monkeypatch, child="feature", parent_title="[Story] a story", root=root
    )

    assert rc == 2
    assert _nothing_written(created, link_calls, calls)
    assert "a feature may not sit under #9, which is a feature" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("parent_title", "parent_labels"),
    [("[Bug] Login crashes", ()), ("Login crashes", ("type:bug",))],
    ids=["kind-prefixed", "kind-labelled"],
)
def test_under_a_map_not_carrying_type_in_titles_no_parent_is_typed(
    ci, tmp_path, monkeypatch, capsys, parent_title, parent_labels
) -> None:
    """A map whose `type` is not title-carried tells no type: the kit's prefixes
    and labels are not read on a mapped tracker, so the parent is outside the
    graph — filed under, with the warning."""
    root = _stage_real_schema_tree(tmp_path)
    _write_map(root, _TYPE_BY_LABEL_MAP)
    rc, created, _link_calls, _calls, _read = _file_under(
        ci,
        tmp_path,
        monkeypatch,
        child="task",
        parent_title=parent_title,
        parent_labels=parent_labels,
        root=root,
    )

    assert rc == 0
    assert created["body"].lstrip().split("\n", 1)[0] == "Feature: #9"
    assert "[warn] #9's type cannot be told" in capsys.readouterr().err


def test_an_epics_parent_flag_is_refused_before_anything_is_read(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """An EPIC's container is a milestone, and issue and milestone numbers are
    separate: `--parent` on an EPIC is refused, exit 2, before any gh call, and
    the error names `--milestone`."""
    rc, created, link_calls, calls, read = _file_under(
        ci,
        tmp_path,
        monkeypatch,
        child="epic",
        parent_title="[Task] an issue numbered 5",
        extra=("--parent", "5"),
    )

    assert rc == 2
    assert [c for c in calls if c[:1] == ["gh"]] == [], "no gh call"
    assert read == [] and created == {} and link_calls == []
    err = capsys.readouterr().err
    assert "error: --parent does not apply to an epic: its container is a milestone" in err
    assert "--milestone" in err


def test_an_epics_milestone_opens_its_body_and_reaches_the_filing(
    ci, tmp_path, monkeypatch
) -> None:
    """`--milestone 6` on an EPIC — the way to place one — writes the milestone's
    link form as the body's first line, and the milestone's title reaches
    `gh issue create`. Nothing is read or linked as a parent."""
    root = _stage_real_schema_tree(tmp_path)
    (root / "templates" / "EPIC.md").write_text(
        "---\nname: EPIC\n---\nMilestone: #\n\n## Outcome\nfoo\n", encoding="utf-8"
    )
    rc, created, link_calls, _calls, read = _file_under(
        ci,
        tmp_path,
        monkeypatch,
        child="epic",
        parent_title="[Task] never read",
        extra=("--milestone", "6"),
        root=root,
    )

    assert rc == 0
    assert read == [] and link_calls == []
    assert created["body"].lstrip().split("\n", 1)[0] == "Milestone: [#6](../milestone/6)"
    assert created["milestone_title"] == "Milestone 6: the next one"


def test_the_shipped_epic_template_carries_the_line_a_milestone_replaces(ci) -> None:
    template = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "templates"
    lines = ci._compose_body(
        template / "EPIC.md", parent_ref="Milestone: [#6](../milestone/6)"
    ).split("\n")
    assert "Milestone: [#6](../milestone/6)" in lines
    assert "Milestone: #" not in lines


# --- the body rules, checked before anything is written (DEC-010, #1932) -----
# create-issue checks a body against `body-format.yaml` as validate-issue does,
# through the one reader they share (`_lib/body_rules`): a missing required
# section or a heading of the first level refuses, before any write and under
# --dry-run too; a rule that only warns is printed, and filing goes on.

_COMPLETE_TASK_BODY = (
    "Feature: #77\n\n"
    "## What\n\nthe work\n\n"
    "## Acceptance criteria\n\n- [ ] it holds\n\n"
    "## Doc impact\n\nNo doc impact: internal only.\n"
)
_PARENT = ["--parent", "77"]


def _stage_shipped_body_tree(tmp_path: Path) -> Path:
    """The real-schema tree, with the shipped body-format.yaml and templates."""
    root = _stage_real_schema_tree(tmp_path)
    shipped = REPO_ROOT / ".pkit" / "capabilities" / "project-management"
    (root / "schemas" / "body-format.yaml").write_text(
        (shipped / "schemas" / "body-format.yaml").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    for name in ("EPIC.md", "Feature.md", "Umbrella.md", "Task.md"):
        (root / "templates" / name).write_text(
            (shipped / "templates" / name).read_text(encoding="utf-8"), encoding="utf-8"
        )
    return root


def test_a_body_missing_a_required_section_is_refused_and_nothing_written(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    body = _COMPLETE_TASK_BODY.replace("## Doc impact\n\nNo doc impact: internal only.\n", "")
    rc, link_calls, created = _file_from_body(
        ci, tmp_path, monkeypatch, body=body, extra=_PARENT, root=_stage_shipped_body_tree(tmp_path)
    )
    assert rc == 2
    assert created == {}, "nothing may be filed"
    assert link_calls == []
    err = capsys.readouterr().err
    assert "body.required-section" in err
    assert "'## Doc impact'" in err


def test_the_refusal_holds_under_dry_run(ci, tmp_path, monkeypatch, capsys) -> None:
    """The failing example of #1932: a --dry-run of a body with no `## Doc impact`
    exited 0 and printed its summary."""
    body = _COMPLETE_TASK_BODY.replace("## Doc impact\n\nNo doc impact: internal only.\n", "")
    rc, _link_calls, created = _file_from_body(
        ci,
        tmp_path,
        monkeypatch,
        body=body,
        extra=[*_PARENT, "--dry-run"],
        root=_stage_shipped_body_tree(tmp_path),
    )
    assert rc == 2
    assert created == {}
    out, err = capsys.readouterr()
    assert "about to create issue" not in out
    assert "'## Doc impact'" in err


def test_a_heading_of_the_first_level_is_refused(ci, tmp_path, monkeypatch, capsys) -> None:
    body = _COMPLETE_TASK_BODY.replace("## What", "# The task\n\n## What")
    rc, _link_calls, created = _file_from_body(
        ci, tmp_path, monkeypatch, body=body, extra=_PARENT, root=_stage_shipped_body_tree(tmp_path)
    )
    assert rc == 2
    assert created == {}
    assert "body.h1" in capsys.readouterr().err


def test_each_rule_that_only_warns_is_printed_and_the_task_filed(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    body = _COMPLETE_TASK_BODY + "\nSee foo/bar.py:42.\n\n## Implementation\n\nstep one\n"
    rc, _link_calls, created = _file_from_body(
        ci, tmp_path, monkeypatch, body=body, extra=_PARENT, root=_stage_shipped_body_tree(tmp_path)
    )
    assert rc == 0
    assert created["body"].startswith("Feature: #77")
    err = capsys.readouterr().err
    assert "[warning] body.file-line-refs" in err
    assert "[warning] body.implementation-recipe" in err


def test_a_complete_body_raises_no_body_rule(ci, tmp_path, monkeypatch, capsys) -> None:
    rc, _link_calls, created = _file_from_body(
        ci,
        tmp_path,
        monkeypatch,
        body=_COMPLETE_TASK_BODY,
        extra=_PARENT,
        root=_stage_shipped_body_tree(tmp_path),
    )
    assert rc == 0
    assert created
    err = capsys.readouterr().err
    for label in ("body.required-section", "body.h1", "body.file-line-refs"):
        assert label not in err


@pytest.mark.parametrize(
    ("issue_type", "parent"),
    [
        ("epic", []),
        ("feature", ["--parent", "9"]),
        ("umbrella", ["--parent", "9"]),
        ("task", ["--parent", "9"]),
    ],
)
def test_each_shipped_template_composes_a_body_the_rules_accept(
    ci, tmp_path, monkeypatch, capsys, issue_type, parent
) -> None:
    """A body stamped from a type's shipped template holds each section the type
    requires, so the check refuses no filing that names no body file."""
    root = _stage_shipped_body_tree(tmp_path)
    monkeypatch.setattr(
        ci.subprocess,
        "run",
        _dispatcher_with_milestone("https://github.com/acme/repo/issues/400"),
    )
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci, "link_sub_issue", lambda *a, **k: _FakeLink("ok", ok=True))
    monkeypatch.setattr(
        ci.sys,
        "argv",
        [
            "create-issue.py",
            "--type",
            issue_type,
            "--title",
            "a stamped body filed from the template",
            "--workstream",
            "spyre",
            "--capability-root",
            str(root),
            "--dry-run",
            *parent,
        ],
    )
    assert ci.main() == 0
    err = capsys.readouterr().err
    assert "body.required-section" not in err
    assert "body.h1" not in err


def test_the_children_view_is_rendered_from_issues_of_work_alone(ci, monkeypatch) -> None:
    """#2139: the corpus the children view renders from comes through the one
    read of issues, which leaves a state issue out, even one whose first line
    names the parent (DEC-058 point 3)."""
    rows = [
        {"number": 7, "title": "[Task] child", "body": "Feature: #5\n## What\n"},
        {
            "number": 8,
            "title": "Seat planner",
            "body": "Feature: #5\n<!-- pkit:state-issue v=1 key=seat-planner -->\n",
        },
    ]

    def fake_gh(args, config):
        return subprocess.CompletedProcess(args, 0, stdout=json.dumps(rows), stderr="")

    seen: dict = {}

    def fake_refresh(config, *, parent_number, corpus, containment_mode, titles=None):
        seen.update(corpus=corpus, titles=titles)
        return SimpleNamespace(ok=True, detail="children view refreshed")

    monkeypatch.setattr(ci.containment, "_gh_call", fake_gh)
    monkeypatch.setattr(ci.containment, "refresh_children_comment", fake_refresh)
    ci._refresh_parent_children_view({}, parent_number=5, containment_mode="textual")
    assert set(seen["corpus"]) == {7}
    assert set(seen["titles"]) == {7}


# ---- pools of workers (DEC-061 point 6) ----------------------------------------------


def _file_pooled(ci, tmp_path, monkeypatch, *, yes: bool, pool_line: str = "Pool: alpha"):
    """File a Task into milestone #6, whose description carries ``pool_line``,
    in a topology that declares alpha; return (rc, every argv run)."""
    from types import SimpleNamespace

    root = _stage_filing_tree(tmp_path)
    calls: list[list[str]] = []

    def fake_run(cmd, *args, **kwargs):
        calls.append(list(cmd))
        stdout = "https://github.com/acme/repo/issues/55\n" if "create" in cmd else ""
        return SimpleNamespace(returncode=0, stdout=stdout, stderr="")

    rows = [
        {"number": 6, "title": "Sprint 6", "description": f"Close trigger: either\n{pool_line}"}
    ]
    monkeypatch.setenv("PM_INVOKER_LOGIN", "filer-login")
    monkeypatch.setattr(ci.subprocess, "run", fake_run)
    monkeypatch.setattr(ci.session_guard, "enforce", lambda **k: True)
    milestone = SimpleNamespace(number=6, title="Sprint 6")
    monkeypatch.setattr(ci, "resolve_milestone", lambda _a, _c: milestone)
    monkeypatch.setattr(ci, "list_open_milestones", lambda _c, gh=None: rows)
    monkeypatch.setattr(ci.pools, "declared_pools", lambda _r: (("alpha",), None))
    monkeypatch.setattr(ci.pools.consent, "at_a_terminal", lambda: False)
    argv = ["create-issue.py", "--type", "task", "--title", "File the authentication work now"]
    argv += ["--milestone", "6", "--workstream", "spyre", "--capability-root", str(root)]
    monkeypatch.setattr(ci.sys, "argv", [*argv, *(["--yes"] if yes else [])])
    return ci.main(), calls


def test_a_task_filed_into_a_pool_off_a_terminal_without_yes_is_refused(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    rc, calls = _file_pooled(ci, tmp_path, monkeypatch, yes=False)
    assert rc == 1
    assert not _issue_created(calls)
    assert "Putting the new Task into the pool alpha is the person's to authorise" in (
        capsys.readouterr().err
    )


def test_a_task_filed_into_a_pool_with_consent_logs_it_on_the_task(
    ci, tmp_path, monkeypatch
) -> None:
    rc, calls = _file_pooled(ci, tmp_path, monkeypatch, yes=True)
    assert rc == 0
    comments = [c for c in calls if c[:3] == ["gh", "issue", "comment"]]
    consent = [c[c.index("--body") + 1] for c in comments if "pool-consent" in c[-1]]
    assert len(consent) == 1
    assert "into milestone #6, pool none → alpha, with the person's consent" in consent[0]


def test_a_task_filed_into_a_milestone_of_no_pool_asks_nothing(ci, tmp_path, monkeypatch) -> None:
    rc, calls = _file_pooled(ci, tmp_path, monkeypatch, yes=False, pool_line="")
    assert rc == 0
    assert _issue_created(calls)
    assert not any("pool-consent" in c[-1] for c in calls if c)


# --- what the filed issue waits on (DEC-085, ADR-109 point 8) ----------------------


def _waits_world(ci, monkeypatch):
    """GitHub as the waits seam reads and writes it: Feature #1, the parent each
    filing here names, open #20, and #55, the issue filed."""
    from tests.pm_waits_world import Issue, World

    world = World().add(
        Issue(1, title="[Feature] A feature", body="Milestone: [#3](../milestone/3)\n"),
        Issue(20),
        Issue(55, body="Feature: #1\n\n## What\nfoo\n", parent=1),
    )
    for module in (ci.waits, ci.containment, ci.wait_writes, ci.wait_writes.wait_links):
        monkeypatch.setattr(module, "_gh_call", world)
    monkeypatch.setattr(ci.waits, "_default_branch", lambda config: "main")
    ci.waits.forget_service_answers()
    return world


def _key(ci, monkeypatch, state: str) -> None:
    said = f"`waits_checks` is {state}"
    monkeypatch.setattr(ci.waits_key, "read", lambda *_a, **_k: ci.waits_key.Key(state, said))


def _filed_body(calls: list[list[str]]) -> str:
    create = next(c for c in calls if "issue" in c and "create" in c)
    return create[create.index("--body") + 1]


def test_a_wait_on_the_parent_it_is_filed_under_refuses_the_filing(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    world = _waits_world(ci, monkeypatch)
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, ("--waits-on", "1"))
    assert rc == 2
    assert not _issue_created(calls)
    assert world.writes == []
    assert "#1 is an ancestor of the issue" in capsys.readouterr().err


def test_a_wait_refused_after_one_that_passes_files_nothing(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    # Every `--waits-on` is checked before anything is filed, so one refused leaves
    # no issue filed and no link of the waits before it written.
    world = _waits_world(ci, monkeypatch)
    rc, calls = _file_task(
        ci, tmp_path, monkeypatch, _CLEAN_TITLE, ("--waits-on", "20", "--waits-on", "1")
    )
    assert rc == 2
    assert not _issue_created(calls)
    assert world.writes == []
    assert "--waits-on 1 is refused" in capsys.readouterr().err


def test_a_wait_asked_for_is_named_in_the_body_and_linked_once_filed(
    ci, tmp_path, monkeypatch
) -> None:
    world = _waits_world(ci, monkeypatch)
    _key(ci, monkeypatch, "off")
    world.issues[55].body = (
        "Feature: #1\n\n## What\nfoo\n\n## Dependencies\n\n"
        "- Waits for #20, recorded as a blocked-by link\n"
    )
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, ("--waits-on", "20"))
    assert rc == 0
    assert "- Waits for #20, recorded as a blocked-by link" in _filed_body(calls)
    assert world.writes == [("link", 55, 20)]


def test_a_link_not_written_once_filed_is_a_later_step_that_failed(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    world = _waits_world(ci, monkeypatch)
    world.links_refuse[55] = "Blocking issue limit reached"
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, ("--waits-on", "20"))
    assert rc == 5
    assert _issue_created(calls)
    assert "pkit pm edit-issue 55 --add-wait 20" in capsys.readouterr().err


def test_with_the_key_on_a_task_declaring_neither_is_refused_before_filing(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    _waits_world(ci, monkeypatch)
    _key(ci, monkeypatch, "on")
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE)
    assert rc == 2
    assert not _issue_created(calls)
    assert "body.waits.undeclared" in capsys.readouterr().err


def test_with_the_key_on_the_declaration_files_the_task(ci, tmp_path, monkeypatch) -> None:
    _waits_world(ci, monkeypatch)
    _key(ci, monkeypatch, "on")
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, ("--waits-on-nothing",))
    assert rc == 0
    assert "Blocked by: nothing" in _filed_body(calls).splitlines()


@pytest.mark.parametrize("state", ["off", "unread"])
def test_with_the_key_off_or_unread_a_task_declaring_neither_is_filed_and_reported(
    ci, tmp_path, monkeypatch, capsys, state: str
) -> None:
    _waits_world(ci, monkeypatch)
    _key(ci, monkeypatch, state)
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE)
    assert rc == 0 and _issue_created(calls)
    err = capsys.readouterr().err
    assert "[warning] body.waits.undeclared" in err
    assert ("body.waits.key-unread" in err) == (state == "unread")


def test_a_typed_line_in_a_body_given_is_filed_as_given_and_reported(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    _waits_world(ci, monkeypatch)
    _key(ci, monkeypatch, "on")
    body = tmp_path / "body.md"
    body.write_text(
        "Feature: #1\n\n## What\n\nIt is.\n\n## Acceptance criteria\n\n- [ ] it is\n\n"
        "## Doc impact\n\nNo doc impact: none.\n\n## Dependencies\n\n- Blocked by: #1\n",
        encoding="utf-8",
    )
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, ("--body-file", str(body)))
    assert rc == 0
    assert "- Blocked by: #1" in _filed_body(calls)
    err = capsys.readouterr().err
    assert "body.waits.refused-line" in err and "#1 is an ancestor" in err
    # The project selects links, so the line is in the form it did not select.
    assert "body.waits.other-form" in err


# --- claims on deferred builds and watch issues (DEC-087 points 1 to 3) ------------

_WATCH_BODY = (
    "## What\n\nWatches for the reads to repeat.\n\n## Acceptance criteria\n\n- [ ] it holds\n\n"
    "## Doc impact\n\nNo doc impact: none.\n\n## Dependencies\n\n- Blocked by: nothing\n\n"
    "## Deferred builds\n\nWatches: once measurements show the same reads repeating\n"
)


def _body_file(tmp_path, text: str):
    path = tmp_path / "body.md"
    path.write_text(text, encoding="utf-8")
    return str(path)


def _owing(ci, monkeypatch, *points: str) -> None:
    builds = tuple(
        ci.build_claims.Build(p, p.split("#")[0], p.split("#")[1], "once", "accepted", True)
        for p in points
    )
    monkeypatch.setattr(
        ci.build_claims, "owed_on_default_branch", lambda _root: ci.build_claims.Owed(builds)
    )


def test_a_watch_issue_is_filed_with_no_parent(ci, tmp_path, monkeypatch, capsys) -> None:
    _waits_world(ci, monkeypatch)
    _key(ci, monkeypatch, "off")
    extra = ("--body-file", _body_file(tmp_path, _WATCH_BODY))
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, extra, parent=None)
    assert rc == 0, capsys.readouterr().err
    assert "Watches: once measurements" in _filed_body(calls)
    assert "--parent is required" not in capsys.readouterr().err


def test_a_watch_issue_given_a_parent_is_refused_before_filing(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    _waits_world(ci, monkeypatch)
    _key(ci, monkeypatch, "off")
    extra = ("--body-file", _body_file(tmp_path, "Feature: #1\n\n" + _WATCH_BODY))
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, extra)
    assert rc == 2
    assert not _issue_created(calls)
    err = capsys.readouterr().err
    assert "body.deferred-builds.watch-parent" in err and "given #1" in err


def test_a_watch_issue_given_a_parent_is_refused_as_a_watch_before_its_parent_is_read(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    """A watch issue has no parent (DEC-087 point 2), so the parent given is not
    read to be held to the containment graph: the refusal is the watch's."""
    world = _waits_world(ci, monkeypatch)
    _key(ci, monkeypatch, "off")
    extra = ("--body-file", _body_file(tmp_path, "Feature: #1\n\n" + _WATCH_BODY))
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, extra)
    assert rc == 2
    assert "body.deferred-builds.watch-parent" in capsys.readouterr().err
    reads_of_the_parent = [
        argv for argv in world.calls if "repos/{owner}/{repo}/issues/1" in argv
    ] + [argv for argv in calls if _record_read(argv) == 1]
    assert reads_of_the_parent == []


def test_a_builds_line_that_is_no_claim_refuses_the_filing(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    _waits_world(ci, monkeypatch)
    _key(ci, monkeypatch, "off")
    body = "Feature: #1\n\n## What\n\nIt builds.\n\n## Deferred builds\n\nBuilds: DEC-004#2\n"
    extra = ("--body-file", _body_file(tmp_path, body))
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, extra)
    assert rc == 2
    assert not _issue_created(calls)
    err = capsys.readouterr().err
    assert "body.deferred-builds.no-claim" in err and "without its capability" in err


def test_a_claim_with_no_wait_on_a_watch_issue_is_filed_and_reported(
    ci, tmp_path, monkeypatch, capsys
) -> None:
    _waits_world(ci, monkeypatch)
    _key(ci, monkeypatch, "off")
    _owing(ci, monkeypatch, "PRJ-012#4")
    body = "Feature: #1\n\n## What\n\nIt builds.\n\n## Deferred builds\n\nBuilds: PRJ-012#4\n"
    extra = ("--body-file", _body_file(tmp_path, body), "--waits-on", "20")
    rc, calls = _file_task(ci, tmp_path, monkeypatch, _CLEAN_TITLE, extra)
    assert rc == 0 and _issue_created(calls)
    err = capsys.readouterr().err
    assert "[warning] body.deferred-builds.no-watch" in err
    assert "body.deferred-builds.not-owed" not in err
