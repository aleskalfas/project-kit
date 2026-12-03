"""A clash between two changes made at once, caught before review and before merge —
`_lib/clashes` ([project-management:DEC-090-clashes-caught-before-review]).

The test runs on real git repositories: each change is a branch whose head the test
merges onto the base's tip and the changes ahead of it, from objects alone. The host's
read of the line is stood in for with the answer it would give.
"""

from __future__ import annotations

import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.clash_repo import LINES, T0, Repo
from tests.in_process import load

(clashes,) = load("project-management", "clashes")


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Repo:
    made = Repo(tmp_path / "repo")
    monkeypatch.chdir(made.root)
    return made


def _change(number: int, head: str, minutes: int = 0, title: str = "") -> Any:
    return clashes.Change(number, head, T0 + timedelta(minutes=minutes), title)


# ---- the test (point 2) ------------------------------------------------------------


def test_a_change_with_no_clash_passes(repo: Repo) -> None:
    ahead = repo.edit("feat/1-a", "a.txt", 1, "ahead")
    head = repo.edit("feat/2-b", "a.txt", 9, "mine")
    assert clashes.run_test(head, repo.tip(), [_change(1, ahead)]) is None


def test_a_clash_with_the_base_names_its_files(repo: Repo) -> None:
    head = repo.edit("feat/2-b", "a.txt", 3, "mine")
    repo.edit("main", "a.txt", 3, "the base moved")
    found = clashes.run_test(head, repo.tip(), [])
    assert isinstance(found, clashes.Clash)
    assert found.ahead is None
    assert found.files == ("a.txt",)


def test_a_clash_with_a_change_ahead_names_that_change_and_its_files(repo: Repo) -> None:
    ahead = repo.edit("feat/1-a", "b.txt", 5, "ahead")
    head = repo.edit("feat/2-b", "b.txt", 5, "mine")
    found = clashes.run_test(head, repo.tip(), [_change(1, ahead)])
    assert isinstance(found, clashes.Clash)
    assert found.ahead is not None and found.ahead.number == 1
    assert found.files == ("b.txt",)
    assert not found.left_out


def test_the_first_change_ahead_whose_addition_clashes_is_named(repo: Repo) -> None:
    first = repo.edit("feat/1-a", "a.txt", 1, "first")
    second = repo.edit("feat/3-c", "b.txt", 7, "second")
    head = repo.edit("feat/2-b", "b.txt", 7, "mine")
    found = clashes.run_test(head, repo.tip(), [_change(1, first), _change(3, second, 5)])
    assert isinstance(found, clashes.Clash)
    assert found.ahead is not None and found.ahead.number == 3


def test_a_left_out_change_ahead_is_still_tested_against(repo: Repo) -> None:
    """A change ahead that conflicts with the base is left out of the stack, and a
    clash of the head with it, in another file, is still found."""
    ahead = repo.edit("feat/1-a", "a.txt", 2, "ahead")
    repo.git("checkout", "-q", "feat/1-a")
    lines = LINES.replace("line 4\n", "ahead too\n")
    repo.write({"b.txt": lines})
    repo.git("commit", "-q", "-am", "ahead edits b")
    ahead = repo.git("rev-parse", "HEAD")
    repo.git("checkout", "-q", "main")
    repo.edit("main", "a.txt", 2, "the base moved")
    head = repo.edit("feat/2-b", "b.txt", 4, "mine")
    found = clashes.run_test(head, repo.tip(), [_change(1, ahead)])
    assert isinstance(found, clashes.Clash)
    assert found.ahead is not None and found.ahead.number == 1
    assert found.left_out
    assert found.files == ("b.txt",)


def test_a_left_out_change_ahead_holds_nothing_it_does_not_clash_with(repo: Repo) -> None:
    ahead = repo.edit("feat/1-a", "a.txt", 2, "ahead")
    repo.edit("main", "a.txt", 2, "the base moved")
    head = repo.edit("feat/2-b", "b.txt", 9, "mine")
    assert clashes.run_test(head, repo.tip(), [_change(1, ahead)]) is None


def test_a_test_git_cannot_make_is_untested_never_a_pass(repo: Repo) -> None:
    head = repo.edit("feat/2-b", "b.txt", 9, "mine")
    found = clashes.run_test(head, repo.tip(), [_change(1, "f" * 40)])
    assert isinstance(found, clashes.Untested)
    assert found.against is not None and found.against.number == 1


def test_the_test_moves_no_branch_and_checks_nothing_out(repo: Repo) -> None:
    ahead = repo.edit("feat/1-a", "b.txt", 5, "ahead")
    head = repo.edit("feat/2-b", "a.txt", 5, "mine")
    refs = repo.git("for-each-ref")
    status = repo.git("status", "--porcelain")
    clashes.run_test(head, repo.tip(), [_change(1, ahead)])
    assert repo.git("for-each-ref") == refs
    assert repo.git("status", "--porcelain") == status


# ---- the line (point 1) ------------------------------------------------------------


def _node(
    number: int,
    *,
    created: str,
    ready: str | None = None,
    draft: bool = False,
    comments: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "number": number,
        "title": f"change {number}",
        "isDraft": draft,
        "createdAt": created,
        "headRefOid": f"{number:040d}",
        "baseRefName": "main",
        "timelineItems": {"nodes": [{"createdAt": ready}] if ready else []},
        "comments": {"nodes": comments or []},
    }


def test_a_pull_request_that_cannot_be_placed_leaves_the_line_untold() -> None:
    """Leaving it out could hide the clash it holds, so no line is told at all."""
    placed = _node(4, created="2026-12-03T10:00:00Z")
    assert clashes.unreadable([placed, _node(5, created="", draft=True)]) is None
    no_state = {**_node(5, created="2026-12-03T10:05:00Z"), "isDraft": None}
    no_head = {**_node(6, created="2026-12-03T10:05:00Z"), "headRefOid": None}
    no_moment = _node(7, created="")
    assert "PR #5" in (clashes.unreadable([placed, no_state]) or "")
    assert "PR #6" in (clashes.unreadable([placed, no_head]) or "")
    assert "PR #7" in (clashes.unreadable([placed, no_moment]) or "")


def test_the_line_orders_changes_by_when_each_was_last_marked_ready() -> None:
    line = clashes.line_of(
        [
            _node(5, created="2026-12-03T09:00:00Z", ready="2026-12-03T11:00:00Z"),
            _node(6, created="2026-12-03T10:30:00Z"),
            _node(7, created="2026-12-03T08:00:00Z", draft=True),
            _node(4, created="2026-12-03T10:30:00Z"),
        ],
        "main",
    )
    assert [change.number for change in line.changes] == [4, 6, 5]
    assert [change.number for change in line.ahead_of(5)] == [4, 6]
    assert line.ahead_of(7) == ()


def test_a_persons_go_ahead_moves_a_change_just_before_the_one_it_names() -> None:
    go_ahead = {
        "body": "<!-- pkit-audit -->\nBypassed: urgent\n<!-- pkit-clash-ahead of=4 head=abc -->",
        "createdAt": "2026-12-03T12:00:00Z",
        "authorAssociation": "OWNER",
    }
    forged = {**go_ahead, "authorAssociation": "NONE", "body": go_ahead["body"].replace("4", "6")}
    line = clashes.line_of(
        [
            _node(4, created="2026-12-03T10:00:00Z"),
            _node(6, created="2026-12-03T10:10:00Z"),
            _node(5, created="2026-12-03T10:20:00Z", comments=[go_ahead]),
            _node(8, created="2026-12-03T10:30:00Z", comments=[forged]),
        ],
        "main",
    )
    assert [change.number for change in line.changes] == [5, 4, 6, 8]


# ---- the third clash (point 8) -----------------------------------------------------


def _merge_base_into(repo: Repo, branch: str, resolution: str, at: datetime) -> str:
    """Merge main into ``branch``, resolving a conflict in `a.txt` with
    ``resolution``; the merge."""
    repo.git("checkout", "-q", branch)
    subprocess.run(["git", "merge", "-q", "main"], cwd=repo.root, capture_output=True, check=False)
    repo.write({"a.txt": resolution})
    repo.git("add", "a.txt")
    repo.git("commit", "-q", "--no-edit", date=at)
    merge = repo.git("rev-parse", "HEAD")
    repo.git("checkout", "-q", "main")
    return merge


def _twice_resolved(repo: Repo) -> str:
    """A branch that merged the base twice, each merge resolving a clash in `a.txt`;
    its head."""
    repo.edit("feat/2-b", "a.txt", 1, "mine 1")
    repo.edit("main", "a.txt", 1, "base 1")
    first = LINES.replace("line 1\n", "both 1\n")
    _merge_base_into(repo, "feat/2-b", first, T0 + timedelta(hours=1))
    repo.edit("feat/2-b", "a.txt", 2, "mine 2")
    repo.edit("main", "a.txt", 2, "base 2")
    return _merge_base_into(
        repo, "feat/2-b", LINES.replace("line 1\n", "both 1\n").replace("line 2\n", "both 2\n"),
        T0 + timedelta(hours=2),
    )  # fmt: skip


def test_each_merge_of_the_base_that_resolved_a_clash_is_counted(repo: Repo) -> None:
    head = _twice_resolved(repo)
    found = clashes.resolved_merges(head, repo.tip(), T0)
    assert isinstance(found, tuple)
    assert len(found) == 2
    assert all(merge.files == ("a.txt",) for merge in found)
    assert found[-1].brought_by[0].endswith("main: a.txt line 2")


def test_merges_before_the_place_or_a_persons_go_on_are_not_counted(repo: Repo) -> None:
    head = _twice_resolved(repo)
    assert clashes.resolved_merges(head, repo.tip(), T0 + timedelta(hours=3)) == ()
    assert clashes.resolved_merges(head, repo.tip(), T0, (head,)) == ()


# ---- the check a command makes -----------------------------------------------------


@pytest.fixture
def world(repo: Repo, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """The check's reads stood in for: the key on, the line as `world["line"]` holds
    it, the base's tip as `main` holds it, and each audit posted recorded."""
    state: dict[str, Any] = {"line": [], "posted": []}
    on = clashes.waits_key.Key(clashes.waits_key.ON, "on in a test")
    monkeypatch.setattr(clashes, "read_key", lambda root: on)
    monkeypatch.setattr(
        clashes, "read_line", lambda base, config: clashes.Line(base, tuple(state["line"]))
    )
    monkeypatch.setattr(clashes, "base_tip", lambda base: (repo.tip(), ""))
    monkeypatch.setattr(clashes, "now", lambda: T0 + timedelta(hours=2, minutes=5))

    def post(number: int, key: str, body: str, config: dict[str, Any]) -> bool:
        state["posted"].append((number, body))
        return True

    monkeypatch.setattr(clashes, "post_audit", post)
    return state


def _asked(number: int, head: str, phase: str = "review", bypass: str | None = None) -> Any:
    pr = {"number": number, "headRefOid": head, "baseRefName": "main", "isDraft": False}
    return clashes.Asked(pr, phase, f"pkit pm review-pr {number}", bypass)


def test_a_clash_with_a_change_ahead_holds_and_says_what_to_run(
    repo: Repo, world: dict[str, Any], tmp_path: Path
) -> None:
    ahead = repo.edit("feat/1-a", "b.txt", 5, "ahead")
    head = repo.edit("feat/2-b", "b.txt", 5, "mine")
    world["line"] = [_change(1, ahead, title="the first"), _change(2, head, 20)]
    outcome = clashes.check(_asked(2, head), tmp_path, {})
    assert outcome.kind == clashes.HELD
    assert outcome.holder == 1
    said = "\n".join(outcome.lines)
    assert "PR #1 (the first), ahead of it" in said
    assert "ready for review for 2h 5m" in said
    assert "`b.txt`" in said
    assert "pkit pm review-pr 2" in said


def test_a_clash_with_the_base_stops_with_the_merge_to_make(
    repo: Repo, world: dict[str, Any], tmp_path: Path
) -> None:
    head = repo.edit("feat/2-b", "a.txt", 3, "mine")
    repo.edit("main", "a.txt", 3, "the base moved")
    world["line"] = [_change(2, head)]
    outcome = clashes.check(_asked(2, head), tmp_path, {})
    assert outcome.kind == clashes.BASE
    assert "merge main into the branch" in "\n".join(outcome.lines)


def test_a_change_behind_holds_nothing(repo: Repo, world: dict[str, Any], tmp_path: Path) -> None:
    head = repo.edit("feat/1-a", "b.txt", 5, "mine")
    behind = repo.edit("feat/2-b", "b.txt", 5, "behind")
    world["line"] = [_change(1, head), _change(2, behind, 20)]
    assert clashes.check(_asked(1, head), tmp_path, {}).kind == clashes.CLEAR


def test_a_draft_is_outside_the_line(repo: Repo, world: dict[str, Any], tmp_path: Path) -> None:
    ahead = repo.edit("feat/1-a", "b.txt", 5, "ahead")
    head = repo.edit("feat/2-b", "b.txt", 5, "mine")
    world["line"] = [_change(1, ahead)]
    asked = _asked(2, head)
    asked = clashes.Asked({**asked.pr, "isDraft": True}, asked.phase, asked.again)
    assert clashes.check(asked, tmp_path, {}).kind == clashes.OUTSIDE


def test_an_untested_review_goes_on_and_an_untested_merge_says_nothing_merged(
    repo: Repo, world: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    head = repo.edit("feat/2-b", "b.txt", 5, "mine")
    monkeypatch.setattr(clashes, "read_line", lambda base, config: "gh exited 1")
    review = clashes.check(_asked(2, head), tmp_path, {})
    merge = clashes.check(_asked(2, head, "merge"), tmp_path, {})
    assert review.kind == merge.kind == clashes.UNTESTED
    assert "the review goes on" in review.lines[0]
    assert "Nothing was merged" in merge.lines[0]


def test_the_key_off_turns_every_check_off(
    repo: Repo, world: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ahead = repo.edit("feat/1-a", "b.txt", 5, "ahead")
    head = repo.edit("feat/2-b", "b.txt", 5, "mine")
    world["line"] = [_change(1, ahead), _change(2, head, 20)]
    off = clashes.waits_key.Key(clashes.waits_key.OFF, "off")
    monkeypatch.setattr(clashes, "read_key", lambda root: off)
    assert clashes.check(_asked(2, head), tmp_path, {}).kind == clashes.OFF


def test_a_persons_bypass_lets_a_held_change_go_first(
    repo: Repo, world: dict[str, Any], tmp_path: Path
) -> None:
    ahead = repo.edit("feat/1-a", "b.txt", 5, "ahead")
    head = repo.edit("feat/2-b", "b.txt", 5, "mine")
    world["line"] = [_change(1, ahead), _change(2, head, 20)]
    outcome = clashes.check(_asked(2, head, bypass="the release waits on it"), tmp_path, {})
    assert outcome.kind == clashes.CLEAR
    [(number, body)] = world["posted"]
    assert number == 2
    assert f"<!-- pkit-clash-ahead of=1 head={head} -->" in body
    assert "the release waits on it" in body


def test_a_third_clash_stops_and_asks_the_person(
    repo: Repo, world: dict[str, Any], tmp_path: Path
) -> None:
    head = _twice_resolved(repo)
    ahead = repo.edit("feat/1-a", "a.txt", 2, "ahead")
    world["line"] = [_change(1, ahead), _change(2, head, 20)]
    outcome = clashes.check(_asked(2, head), tmp_path, {})
    assert outcome.kind == clashes.ASK
    said = "\n".join(outcome.lines)
    assert "clashes a third time" in said
    assert "now: with PR #1" in said
    assert "--bypass-clash" in said


def test_a_persons_go_on_past_a_third_clash_leaves_the_hold(
    repo: Repo, world: dict[str, Any], tmp_path: Path
) -> None:
    head = _twice_resolved(repo)
    ahead = repo.edit("feat/1-a", "a.txt", 2, "ahead")
    world["line"] = [_change(1, ahead), _change(2, head, 20)]
    outcome = clashes.check(_asked(2, head, bypass="one more round"), tmp_path, {})
    assert outcome.kind == clashes.HELD
    [(_number, body)] = world["posted"]
    assert f"<!-- pkit-clash-go-on head={head} -->" in body


# ---- the view of the work (point 6) ------------------------------------------------


def test_the_view_holds_each_change_behind_a_change_ahead_it_clashes_with(
    repo: Repo, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = repo.edit("feat/1-a", "b.txt", 5, "first")
    held = repo.edit("feat/2-b", "b.txt", 5, "held")
    clear = repo.edit("feat/3-c", "a.txt", 9, "clear")
    line = clashes.Line(
        "main", (_change(1, first, 0, "first"), _change(2, held, 10), _change(3, clear, 20))
    )
    monkeypatch.setattr(clashes, "read_lines", lambda config: {"main": line})
    monkeypatch.setattr(clashes, "base_tip", lambda base: (repo.tip(), ""))
    found = clashes.holds({})
    assert list(found.held) == [2]
    assert found.held[2].ahead is not None and found.held[2].ahead.number == 1
    assert found.reasons == ()


def test_the_view_says_which_changes_it_could_not_test(
    repo: Repo, monkeypatch: pytest.MonkeyPatch
) -> None:
    head = repo.edit("feat/2-b", "b.txt", 5, "held")
    line = clashes.Line("main", (_change(1, "f" * 40), _change(2, head, 10)))
    monkeypatch.setattr(clashes, "read_lines", lambda config: {"main": line})
    monkeypatch.setattr(clashes, "base_tip", lambda base: (repo.tip(), ""))
    monkeypatch.setattr(clashes, "fetch_head", lambda change, base: None)
    found = clashes.holds({})
    assert found.held == {}
    assert found.reasons[0].startswith("PR #2 could not be tested for clashes")
