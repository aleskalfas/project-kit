"""Tests for `handoff-issue` wrapper (DEC-026)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests import pm_assignee_lookup
from tests.pm_ownership_support import EARLIEST_TAKE, FakeGitHub, clone_with, topology_with, use

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = (
    REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts" / "handoff-issue.py"
)


@pytest.fixture(autouse=True)
def _assignees_are_users(monkeypatch):
    """GitHub answers every bare login these tests assign as a user's account;
    a test of the lookup gives its own answers (DEC-079 point 1)."""
    return pm_assignee_lookup.answer(monkeypatch)


@pytest.fixture(scope="module")
def hi():
    lib_dir = SCRIPT.parent
    sys.path.insert(0, str(lib_dir))
    spec = importlib.util.spec_from_file_location("pm_handoff_issue_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["pm_handoff_issue_under_test"] = module
    spec.loader.exec_module(module)
    yield module
    sys.path.remove(str(lib_dir))


def test_reassign_calls_add_and_remove(hi, monkeypatch) -> None:
    captured = {}

    def fake_gh_run(args, config, **kwargs):
        import subprocess

        captured["args"] = args
        return subprocess.CompletedProcess(args=args, returncode=0, stdout="", stderr="")

    monkeypatch.setattr(hi, "gh_run", fake_gh_run)
    hi._reassign(42, "alice", "bob", {})
    args = captured["args"]
    assert "--add-assignee" in args and "bob" in args
    assert "--remove-assignee" in args and "alice" in args


def test_reassign_skips_remove_when_unassigned(hi, monkeypatch) -> None:
    captured = {}

    def fake_gh_run(args, config, **kwargs):
        import subprocess

        captured["args"] = args
        return subprocess.CompletedProcess(args=args, returncode=0, stdout="", stderr="")

    monkeypatch.setattr(hi, "gh_run", fake_gh_run)
    hi._reassign(42, "(unassigned)", "bob", {})
    args = captured["args"]
    assert "--add-assignee" in args
    assert "--remove-assignee" not in args


def test_reassign_propagates_failure(hi, monkeypatch, capsys) -> None:
    def fake_gh_run(args, config, **kwargs):
        import subprocess

        return subprocess.CompletedProcess(
            args=args,
            returncode=1,
            stdout="",
            stderr="not a collaborator",
        )

    monkeypatch.setattr(hi, "gh_run", fake_gh_run)
    assert hi._reassign(42, "alice", "bob", {}) is False
    assert "not a collaborator" in capsys.readouterr().err


def _completed(args, stdout="", returncode=0, stderr=""):
    import subprocess

    return subprocess.CompletedProcess(
        args=args,
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
    )


def test_audit_key_includes_the_reason(hi) -> None:
    """The key names the specific handoff: from, to, the stripped reason and the
    assignment-event count (#902) — not just from→to, as the old stamp did."""
    key = hi._handoff_audit_key("alice", "bob", "vacation", 3)
    assert key.startswith("<!-- pkit-audit-key: handoff-issue:")
    assert key == hi._handoff_audit_key("alice", "bob", "  vacation ", 3)
    assert key != hi._handoff_audit_key("alice", "bob", "reorg", 3)
    assert key != hi._handoff_audit_key("bob", "alice", "vacation", 3)
    assert key != hi._handoff_audit_key("alice", "bob", "vacation", 5)


def test_audit_body_shape(hi) -> None:
    key = hi._handoff_audit_key("alice", "bob", "vacation", 3)
    body = hi._handoff_audit_body("alice", "bob", " vacation ", "2026-09-26", key)
    lines = body.splitlines()
    assert lines[0] == hi.HANDOFF_AUDIT_MARKER
    assert "Handoff: @alice → @bob (2026-09-26, reason: vacation)" in lines
    assert lines[-1] == key


def test_assignment_event_count_reads_the_timeline_total(hi, monkeypatch) -> None:
    captured = {}

    def fake_gh_run(args, config, **kwargs):
        captured["args"] = list(args)
        return _completed(
            args,
            json.dumps({"data": {"repository": {"issue": {"timelineItems": {"totalCount": 4}}}}}),
        )

    monkeypatch.setattr(hi, "gh_run", fake_gh_run)
    assert hi._assignment_event_count(42, {}) == 4
    args = captured["args"]
    assert args[:3] == ["gh", "api", "graphql"]
    assert "number=42" in args
    assert "owner={owner}" in args and "name={repo}" in args


@pytest.mark.parametrize(
    "result",
    [
        pytest.param({"returncode": 1, "stderr": "boom"}, id="gh-failure"),
        pytest.param({"stdout": "not json"}, id="not-json"),
        pytest.param({"stdout": json.dumps({"data": {"repository": None}})}, id="no-issue"),
        pytest.param(
            {
                "stdout": json.dumps(
                    {"data": {"repository": {"issue": {"timelineItems": {"totalCount": "4"}}}}}
                )
            },
            id="non-integer",
        ),
    ],
)
def test_assignment_event_count_is_none_when_unreadable(hi, monkeypatch, result) -> None:
    monkeypatch.setattr(hi, "gh_run", lambda args, config, **kw: _completed(args, **result))
    assert hi._assignment_event_count(42, {}) is None


def test_audit_posts_when_only_someone_elses_legacy_stamp_exists(hi, monkeypatch) -> None:
    """The old from→to stamp, in anyone's comment, used to suppress the record."""
    posts = []

    def fake_gh_run(args, config, **kwargs):
        if args[:3] == ["gh", "api", "graphql"]:
            return _completed(
                args,
                json.dumps(
                    {"data": {"repository": {"issue": {"timelineItems": {"totalCount": 0}}}}}
                ),
            )
        if "view" in args:
            return _completed(
                args,
                json.dumps(
                    {
                        "comments": [
                            {
                                "body": "<!-- pkit-hook: handoff-issue:alice->bob --> ...",
                                "viewerDidAuthor": False,
                                "includesCreatedEdit": False,
                            }
                        ]
                    }
                ),
            )
        posts.append(args)
        return _completed(args)

    monkeypatch.setattr(hi, "gh_run", fake_gh_run)
    assert hi._post_handoff_audit(42, "alice", "bob", "vacation", {}) is True
    assert len(posts) == 1 and posts[0][1:3] == ["issue", "comment"]


# ---- between one person's instances (DEC-035 point 4) -----------------------
#
# `--to-instance <N>` pushes the issue to another of the person's instances,
# `--to-instance self` reclaims it, and `--recursive` does either for the open
# subtree. Each run goes through `main()`, with the ownership calls reaching an
# in-memory GitHub (`tests/pm_ownership_support.FakeGitHub`).


@pytest.fixture
def cap_root(tmp_path: Path) -> Path:
    """A capability root of its own, deep enough for the provenance footer's
    version reading."""
    path = tmp_path / ".pkit" / "capabilities" / "project-management"
    (path / "project").mkdir(parents=True)
    return path


def _claim(hi, instance: int, **seat) -> str:
    return hi.instance_claims.ownership.format_event_comment(
        event="claim", instance=instance, **seat
    )


def _owners(hi, gh: FakeGitHub, n: int, holders=None) -> frozenset[int]:
    issue = gh.issues[n]
    return hi.instance_claims.ownership.resolve_owner(
        comments=issue.comments, labels=issue.labels, assignee_login="me", holders=holders
    ).owners


@pytest.fixture
def run_instances(hi, monkeypatch, cap_root):
    """Returns `run(issue, *flags, instance=2, github=None) -> rc` over stubbed
    gates: this clone is `me`'s, with `instance` as its id (None: no id), and
    the issue `gh issue view` gives the command is open."""
    import importlib

    membership = importlib.import_module("_lib.membership")

    def run(issue: int, *flags: str, instance: int | None = 2, github: FakeGitHub) -> int:
        clone_with(hi.instance_claims, monkeypatch, instance)
        use(hi.instance_claims, monkeypatch, github)
        argv = ["handoff-issue", str(issue), *flags, "--reason", "scope moved", "--yes"]
        monkeypatch.setattr(sys, "argv", argv)
        monkeypatch.setattr(hi, "resolve_capability_root", lambda _e: cap_root)
        monkeypatch.setattr(hi.bootstrap_gate, "enforce", lambda *a, **k: True)
        monkeypatch.setattr(hi.session_guard, "enforce", lambda **k: True)
        monkeypatch.setattr(hi, "load_adopter_config", lambda _r: {})
        monkeypatch.setattr(hi, "_read_members", lambda *a: [])
        me = membership.Identity(github_login="me", email=None, kind="user")
        monkeypatch.setattr(hi, "resolve_invoker_identity", lambda **k: me)
        monkeypatch.setattr(hi, "check_membership", lambda *a: SimpleNamespace(allowed=True))
        monkeypatch.setattr(
            hi, "_gh_get_issue", lambda n, _c: {"state": "OPEN", "assignees": [{"login": "me"}]}
        )
        return hi.main()

    return run


def test_to_instance_pushes_the_owner_and_keeps_the_assignee(hi, run_instances) -> None:
    """The marker flips to the target, with the reason, and no assignee changes."""
    gh = FakeGitHub()
    gh.add(42, comments=())
    gh.post(42, _claim(hi, 2))
    assert run_instances(42, "--to-instance", "3", github=gh) == 0
    assert _owners(hi, gh, 42) == {3}
    assert gh.issues[42].assignees == ["me"]
    assert not [argv for argv in gh.writes() if "--add-assignee" in argv]
    assert "Reason: scope moved" in gh.issues[42].comments[-1]["body"]


def test_to_instance_self_reclaims_from_another_instance(hi, run_instances) -> None:
    gh = FakeGitHub()
    gh.add(42)
    gh.post(42, _claim(hi, 3))
    assert run_instances(42, "--to-instance", "self", github=gh) == 0
    assert _owners(hi, gh, 42) == {2}


def test_to_instance_self_claims_an_issue_no_instance_owns(hi, run_instances) -> None:
    gh = FakeGitHub()
    gh.add(42)
    assert run_instances(42, "--to-instance", "self", github=gh) == 0
    assert _owners(hi, gh, 42) == {2}


def test_to_instance_moves_the_label_in_label_mode(hi, run_instances, cap_root) -> None:
    """The `label` substrate: the target's label in place of the owner's, after a
    comment that records the reason."""
    (cap_root / "project" / "instance-ownership.yaml").write_text("substrate: label\n")
    gh = FakeGitHub()
    gh.add(42, labels=("instance:2",))
    assert run_instances(42, "--to-instance", "3", github=gh) == 0
    assert gh.issues[42].labels == ["instance:3"]
    assert "reason: scope moved" in gh.issues[42].comments[-1]["body"]


def test_recursive_hands_each_open_issue_of_the_subtree(hi, run_instances, monkeypatch) -> None:
    """#5's children are #6, open, and #7, closed; #8 sits under #6. The open
    ones are handed, and the closed one is left."""
    gh = FakeGitHub()
    for n in (5, 6, 7, 8):
        gh.add(n)
        gh.post(n, _claim(hi, 2))
    rows = [
        {"number": 5, "state": "OPEN", "body": "EPIC: none\n"},
        {"number": 6, "state": "OPEN", "body": "Feature: #5\n"},
        {"number": 7, "state": "CLOSED", "body": "Feature: #5\n"},
        {"number": 8, "state": "OPEN", "body": "Feature: #6\n"},
    ]

    def corpus_gh(args, _config):
        if args[1] == "api":  # no native sub-issues on this host
            return _completed(args, returncode=1, stderr="HTTP 410: Gone")
        return _completed(args, json.dumps(rows))

    monkeypatch.setattr(hi.containment, "_gh_call", corpus_gh)
    assert run_instances(5, "--to-instance", "3", "--recursive", github=gh) == 0
    assert {n: _owners(hi, gh, n) for n in (5, 6, 7, 8)} == {5: {3}, 6: {3}, 7: {2}, 8: {3}}


def test_recursive_needs_to_instance(hi, run_instances) -> None:
    gh = FakeGitHub()
    gh.add(42)
    assert run_instances(42, "--to", "you", "--recursive", github=gh) == 2
    assert gh.writes() == []


def test_to_instance_refuses_an_issue_assigned_to_another_account(hi, run_instances) -> None:
    gh = FakeGitHub()
    gh.add(42, assignees=("you",))
    assert run_instances(42, "--to-instance", "3", github=gh) == 2
    assert gh.writes() == []


def test_to_instance_refuses_a_clone_that_takes_no_part(hi, run_instances, capsys) -> None:
    gh = FakeGitHub()
    gh.add(42)
    assert run_instances(42, "--to-instance", "3", instance=None, github=gh) == 2
    assert gh.calls == []
    assert "takes no part in instance ownership" in capsys.readouterr().err


def test_to_instance_hands_to_the_seat_of_that_number_in_a_topology(
    hi, run_instances, monkeypatch
) -> None:
    """In a project with a topology, the number is a seat's, and the handoff
    names that seat, its number and its holder's key, so it counts for it as a
    claim does (ADR-041 point 7)."""
    ic = hi.instance_claims
    tp = ic.topology
    held = ic.ownership.Holder
    holders = {
        "worker-2": held(ic.ownership.SEAT_HELD, "me", "k2", EARLIEST_TAKE),
        "worker-3": held(ic.ownership.SEAT_HELD, "me", "k3", EARLIEST_TAKE),
    }
    seats = (tp.Seat("worker-2", 2, "worker"), tp.Seat("worker-3", 3, "worker"))
    reading = ic.Topology(ic.Seat("worker-2", 2, "worker"), holders, seats=seats)
    gh = FakeGitHub()
    gh.add(42)
    gh.post(42, _claim(hi, 2, seat="worker-2", seat_number=2, clone="k2"))
    topology_with(ic, monkeypatch, reading, key="k2")
    assert run_instances(42, "--to-instance", "3", instance=None, github=gh) == 0
    assert _owners(hi, gh, 42, holders) == {3}
    assert "seat=worker-3" in gh.issues[42].comments[-1]["body"]


def test_to_instance_refuses_a_seat_held_under_another_account(
    hi, run_instances, monkeypatch, capsys
) -> None:
    ic = hi.instance_claims
    tp = ic.topology
    held = ic.ownership.Holder
    holders = {
        "worker-2": held(ic.ownership.SEAT_HELD, "me", "k2", EARLIEST_TAKE),
        "worker-3": held(ic.ownership.SEAT_HELD, "you", "k3", EARLIEST_TAKE),
    }
    seats = (tp.Seat("worker-2", 2, "worker"), tp.Seat("worker-3", 3, "worker"))
    gh = FakeGitHub()
    gh.add(42)
    reading = ic.Topology(ic.Seat("worker-2", 2, "worker"), holders, seats=seats)
    topology_with(ic, monkeypatch, reading, key="k2")
    assert run_instances(42, "--to-instance", "3", instance=None, github=gh) == 2
    assert gh.calls == []
    assert "held under @you" in capsys.readouterr().err


@pytest.mark.parametrize("place", ["seat-label", "description"])
def test_to_instance_writes_the_summary_for_its_new_owner(
    hi, run_instances, monkeypatch, place
) -> None:
    """Where the topology records where owner summaries live, the handoff folds
    the issue's whole log and writes the summary that names the seat it went to,
    in place of the one that named its owner (DEC-086 point 3)."""
    ic = hi.instance_claims
    tp = ic.topology
    ownership = ic.ownership
    held = ownership.Holder
    holders = {
        "worker-2": held(ownership.SEAT_HELD, "me", "k2", EARLIEST_TAKE),
        "worker-3": held(ownership.SEAT_HELD, "me", "k3", EARLIEST_TAKE),
    }
    seats = (tp.Seat("worker-2", 2, "worker"), tp.Seat("worker-3", 3, "worker"))
    reading = ic.Topology(ic.Seat("worker-2", 2, "worker"), holders, summary=place, seats=seats)
    gh = FakeGitHub()
    for seat in ("worker-2", "worker-3"):
        name = ownership.seat_label_name(seat)
        gh.repo_labels.add(name)
        gh.label_descriptions[name] = ownership.seat_label_description(seat)
    if place == "seat-label":
        gh.add(42, labels=("seat:worker-2",))
    else:
        gh.add(42, body=ownership.summary_body("## What\n\nx\n", "worker-2"))
    gh.post(42, _claim(hi, 2, seat="worker-2", seat_number=2, clone="k2"))
    topology_with(ic, monkeypatch, reading, key="k2")
    assert run_instances(42, "--to-instance", "3", instance=None, github=gh) == 0
    issue = gh.issues[42]
    now = ownership.read_summary(
        labels=[{"name": n, "description": gh.label_descriptions.get(n, "")} for n in issue.labels],
        body=issue.body,
        place=place,
        seats=("worker-2", "worker-3"),
    )
    assert now == ownership.Summary(ownership.NAMED, ("worker-3",))
    assert any(argv[1] == "api" and "/issues/42/comments" in argv[2] for argv in gh.calls)
