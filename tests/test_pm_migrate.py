"""project-management's migrate: what it applies, and what it records.

A `label-delete` change with `refuse_if_used` (its default) lists the issues that
carry the label first. The listing runs through the one read of issues, which
leaves a state issue out by its marker (DEC-058 point 3, #2139), so a label
that only state issues carry is not in use.

A migration is recorded only once a person answered each of its changes at a
terminal (DEC-017, #3894). With nobody there to answer, `migrate` refuses and
records nothing; a change the person declines is recorded as declined.

`gh` and `git` are stood in for at `subprocess.run`, so no test reaches GitHub.
"""

from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts" / "migrate.py"

MARKER = "<!-- pkit:state-issue v=1 key=seat-planner -->"


@pytest.fixture(scope="module")
def mg():
    module_name = "pm_migrate_under_test"
    spec = importlib.util.spec_from_file_location(module_name, SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _gh(mg, monkeypatch, *, listed=None, list_code: int = 0) -> list[list[str]]:
    """Answer `gh issue list` with `listed` and `gh label delete` with success;
    return every call made."""
    calls: list[list[str]] = []

    def fake_run(cmd, *args, **kwargs):
        calls.append(list(cmd))
        if list(cmd[:3]) == ["gh", "issue", "list"]:
            limit = int(cmd[cmd.index("--limit") + 1])
            rows = (listed or [])[:limit]
            return subprocess.CompletedProcess(cmd, list_code, stdout=json.dumps(rows), stderr="")
        if list(cmd[:3]) == ["gh", "label", "delete"]:
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        raise AssertionError(f"unexpected call: {cmd}")

    monkeypatch.setattr(mg.subprocess, "run", fake_run)
    return calls


def _deleted(calls: list[list[str]]) -> bool:
    return any(call[:3] == ["gh", "label", "delete"] for call in calls)


CHANGE = {"kind": "label-delete", "label": "old-label"}


def test_a_label_an_issue_of_work_uses_is_not_deleted(mg, monkeypatch) -> None:
    calls = _gh(mg, monkeypatch, listed=[{"number": 7, "body": "## What\n"}])
    result = mg._execute_label_delete(dict(CHANGE))
    assert result.status == "failed"
    assert "still used by at least one issue" in result.detail
    assert not _deleted(calls)


def test_a_label_only_a_state_issue_carries_is_deleted(mg, monkeypatch) -> None:
    calls = _gh(mg, monkeypatch, listed=[{"number": 512, "body": f"{MARKER}\n"}])
    result = mg._execute_label_delete(dict(CHANGE))
    assert result.status == "applied"
    assert _deleted(calls)


def test_an_issue_of_work_behind_a_state_issue_still_holds_the_label(mg, monkeypatch) -> None:
    calls = _gh(
        mg,
        monkeypatch,
        listed=[{"number": 512, "body": f"{MARKER}\n"}, {"number": 7, "body": ""}],
    )
    assert mg._execute_label_delete(dict(CHANGE)).status == "failed"
    assert not _deleted(calls)


def test_a_full_page_of_state_issues_still_holds_the_label(mg, monkeypatch) -> None:
    """The issues past a full page were never read, so one of work may be there."""
    states = [{"number": n, "body": f"{MARKER}\n"} for n in range(1, mg._LABEL_USE_PAGE + 2)]
    calls = _gh(mg, monkeypatch, listed=states)
    assert mg._execute_label_delete(dict(CHANGE)).status == "failed"
    assert not _deleted(calls)


def test_an_unused_label_is_deleted(mg, monkeypatch) -> None:
    calls = _gh(mg, monkeypatch, listed=[])
    assert mg._execute_label_delete(dict(CHANGE)).status == "applied"
    assert _deleted(calls)
    assert calls[0][-2:] == ["--json", "number,body"]


def test_a_failed_listing_does_not_hold_the_delete(mg, monkeypatch) -> None:
    """As before: the check refuses only on a listing that answered."""
    calls = _gh(mg, monkeypatch, listed=[{"number": 7, "body": ""}], list_code=1)
    assert mg._execute_label_delete(dict(CHANGE)).status == "applied"
    assert _deleted(calls)


def test_no_listing_when_the_change_allows_a_used_label(mg, monkeypatch) -> None:
    calls = _gh(mg, monkeypatch, listed=[{"number": 7, "body": ""}])
    result = mg._execute_label_delete({**CHANGE, "refuse_if_used": False})
    assert result.status == "applied"
    assert [call[:3] for call in calls] == [["gh", "label", "delete"]]


# ----- who answers a pending migration's changes (#3894) -------------


class _Terminal(io.StringIO):
    """Standard input a person types the given answers into."""

    def isatty(self) -> bool:
        return True


STAMP_BEFORE = (
    "schema_version: 1\n"
    "pkit_schema: project-management:bootstrap-stamp\n"
    "bootstrap:\n"
    "  completed_at: '2026-01-01T00:00:00+00:00'\n"
    "  capability_version: 0.59.0\n"
    "  by: bootstrap\n"
    "  repo: null\n"
)


def _install(tmp_path: Path, *manifests: tuple[str, list[str]]) -> Path:
    """An installed capability with a bootstrap stamp and a pending `label-create`
    manifest for each (version, label names) given."""
    cap = tmp_path / ".pkit" / "capabilities" / "project-management"
    (cap / "project").mkdir(parents=True)
    (cap / "migrations").mkdir()
    (cap / "package.yaml").write_text(
        "schema_version: 2\ncomponent:\n  kind: capability\n"
        "  name: project-management\n  version: 0.61.0\n",
        encoding="utf-8",
    )
    (cap / "project" / "bootstrap-stamp.yaml").write_text(STAMP_BEFORE, encoding="utf-8")
    for version, labels in manifests:
        changes = "".join(f"  - kind: label-create\n    name: {label}\n" for label in labels)
        (cap / "migrations" / f"{version}.yaml").write_text(
            f"schema_version: 1\ntarget_version: {version}\ndescription: Adds labels.\n"
            f"changes:\n{changes}",
            encoding="utf-8",
        )
    return cap


def _label_exists_refusal(name: str) -> str:
    """How `gh label create` refuses a label the repository already has."""
    return (
        f'label with name "{name}" already exists; '
        "use `--force` to update its color and description\n"
    )


def _run_migrate(
    mg,
    monkeypatch,
    cap: Path,
    *,
    stdin: io.StringIO,
    dry_run: bool = False,
    labels: set[str] | None = None,
) -> tuple[int, list[str]]:
    """Run `migrate` as its command does; return its exit code and each label created.

    `labels` stands for the repository's labels, kept across runs: a label
    created is added to it, and creating one it holds is refused as `gh` does.
    """
    created: list[str] = []
    on_github = labels if labels is not None else set()

    def fake_run(cmd, *args, **kwargs):
        cmd = list(cmd)
        if cmd[:3] == ["gh", "label", "create"]:
            if cmd[3] in on_github:
                return subprocess.CompletedProcess(
                    cmd, 1, stdout="", stderr=_label_exists_refusal(cmd[3])
                )
            on_github.add(cmd[3])
            created.append(cmd[3])
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        if cmd[:3] == ["gh", "repo", "view"]:
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="offline")
        if cmd[:3] == ["git", "config", "user.name"]:
            return subprocess.CompletedProcess(cmd, 0, stdout="Tester\n", stderr="")
        if cmd[:3] == ["git", "config", "user.email"]:
            return subprocess.CompletedProcess(cmd, 0, stdout="t@example.com\n", stderr="")
        if cmd[:1] == ["git"]:
            return subprocess.CompletedProcess(cmd, 128, stdout="", stderr="not a repo")
        raise AssertionError(f"unexpected call: {cmd}")

    monkeypatch.setattr(mg.subprocess, "run", fake_run)
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    monkeypatch.setattr(sys, "stdin", stdin)
    argv = ["migrate.py", "--capability-root", str(cap)]
    monkeypatch.setattr(sys, "argv", [*argv, "--dry-run"] if dry_run else argv)
    return mg.main(), created


def _applied(cap: Path) -> list[dict]:
    from ruamel.yaml import YAML

    path = cap / "project" / "migrations-applied.yaml"
    return list(YAML(typ="safe").load(path.read_text(encoding="utf-8"))["applied"])


def _stamp(cap: Path) -> str:
    return (cap / "project" / "bootstrap-stamp.yaml").read_text(encoding="utf-8")


def test_with_nobody_at_a_terminal_a_pending_migration_is_refused(
    mg, monkeypatch, tmp_path
) -> None:
    cap = _install(tmp_path, ("0.60.0", ["type:new"]))
    code, created = _run_migrate(mg, monkeypatch, cap, stdin=io.StringIO(""))
    assert code == 2
    assert created == []
    assert not (cap / "project" / "migrations-applied.yaml").exists()
    assert _stamp(cap) == STAMP_BEFORE


def test_the_refusal_names_each_pending_migration_and_the_command(
    mg, monkeypatch, tmp_path, capsys
) -> None:
    cap = _install(tmp_path, ("0.60.0", ["type:new"]), ("0.61.0", ["type:newer"]))
    _run_migrate(mg, monkeypatch, cap, stdin=io.StringIO(""))
    err = capsys.readouterr().err
    assert "0.60.0" in err
    assert "0.61.0" in err
    assert "pkit project-management migrate" in err


def test_a_declined_change_is_recorded_as_declined(mg, monkeypatch, tmp_path) -> None:
    cap = _install(tmp_path, ("0.60.0", ["type:yes", "type:no"]))
    code, created = _run_migrate(mg, monkeypatch, cap, stdin=_Terminal("y\nn\n"))
    assert code == 0
    assert created == ["type:yes"]
    [entry] = _applied(cap)
    assert entry["version"] == "0.60.0"
    assert entry["changes"] == ["label-create `type:yes`"]
    assert entry.get("declined") == ["label-create `type:no`"]


def test_every_change_confirmed_records_the_migration_and_refreshes_the_stamp(
    mg, monkeypatch, tmp_path
) -> None:
    cap = _install(tmp_path, ("0.60.0", ["type:new"]))
    code, created = _run_migrate(mg, monkeypatch, cap, stdin=_Terminal("y\n"))
    assert code == 0
    assert created == ["type:new"]
    [entry] = _applied(cap)
    assert entry["version"] == "0.60.0"
    assert entry["changes"] == ["label-create `type:new`"]
    assert "by: migrate" in _stamp(cap)


def test_an_answer_cut_short_at_a_terminal_records_nothing(mg, monkeypatch, tmp_path) -> None:
    """Input that ends before a change is answered is no answer from a person."""
    cap = _install(tmp_path, ("0.60.0", ["type:new"]))
    code, created = _run_migrate(mg, monkeypatch, cap, stdin=_Terminal(""))
    assert code == 2
    assert created == []
    assert not (cap / "project" / "migrations-applied.yaml").exists()
    assert _stamp(cap) == STAMP_BEFORE


def test_with_nobody_at_a_terminal_and_nothing_pending_none_is_reported(
    mg, monkeypatch, tmp_path, capsys
) -> None:
    cap = _install(tmp_path)
    code, _ = _run_migrate(mg, monkeypatch, cap, stdin=io.StringIO(""))
    assert code == 0
    assert "No pending migrations." in capsys.readouterr().out


def test_a_dry_run_with_nobody_at_a_terminal_prints_the_plan_and_writes_nothing(
    mg, monkeypatch, tmp_path, capsys
) -> None:
    cap = _install(tmp_path, ("0.60.0", ["type:new"]))
    code, created = _run_migrate(mg, monkeypatch, cap, stdin=io.StringIO(""), dry_run=True)
    assert code == 0
    assert created == []
    assert "label-create `type:new`" in capsys.readouterr().out
    assert not (cap / "project" / "migrations-applied.yaml").exists()
    assert _stamp(cap) == STAMP_BEFORE


# ----- a label a run cut short already created -----------------------


def test_a_migration_cut_short_goes_through_when_run_again(mg, monkeypatch, tmp_path) -> None:
    """The label created before the input ended exists on the second run, and
    counts as applied rather than failing the migration."""
    cap = _install(tmp_path, ("0.60.0", ["type:first", "type:second"]))
    on_github: set[str] = set()
    code, created = _run_migrate(mg, monkeypatch, cap, stdin=_Terminal("y\n"), labels=on_github)
    assert code == 2
    assert created == ["type:first"]
    assert not (cap / "project" / "migrations-applied.yaml").exists()

    code, created = _run_migrate(mg, monkeypatch, cap, stdin=_Terminal("y\ny\n"), labels=on_github)
    assert code == 0
    assert created == ["type:second"]
    [entry] = _applied(cap)
    assert entry["changes"] == ["label-create `type:first`", "label-create `type:second`"]
    assert entry.get("declined") == []
    assert "by: migrate" in _stamp(cap)


def test_a_label_create_refused_for_another_reason_still_fails(mg, monkeypatch) -> None:
    def fake_run(cmd, *args, **kwargs):
        return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="HTTP 403: Forbidden\n")

    monkeypatch.setattr(mg.subprocess, "run", fake_run)
    result = mg._execute_label_create({"kind": "label-create", "name": "type:new"})
    assert result.status == "failed"
    assert "HTTP 403" in result.detail
