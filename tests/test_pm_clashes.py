"""A clash between two changes made at once, caught before review and before merge —
`_lib/clashes` ([project-management:DEC-090-clashes-caught-before-review]).

The test runs on real git repositories: each change is a branch whose head the test
merges onto the base's tip and the changes ahead of it, from objects alone. The host's
read of the line is stood in for with the answer it would give.
"""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.clash_repo import LINES, T0, Repo
from tests.in_process import load

(clashes, pr_review, required_reviewers) = load(
    "project-management", "clashes", "pr_review", "required_reviewers"
)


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


# ---- an idle change that holds another goes back to draft (DEC-092) ---------------

#: The review mode whose gate requires no verdict, so no test here asks the host.
HUMAN = {"review": {"mode": "human"}}
#: Long enough ago that a change with no work since is idle at the check's `now`.
LONG_AGO = T0 - timedelta(days=10)


def _signs(at: datetime = LONG_AGO, **more: Any) -> Any:
    return clashes.idle_changes.Signs(last_activity=at, **more)


def _idle_change(number: int, head: str, minutes: int = 0, **more: Any) -> Any:
    return clashes.Change(
        number, head, T0 + timedelta(minutes=minutes), f"change {number}", _signs(**more)
    )


@pytest.fixture
def returns(world: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    """The days at seven, as where the key is absent, and each return to draft
    recorded and made."""
    made: list[Any] = []
    seven = clashes.idle_changes.Days(7, "absent, so 7 days")
    monkeypatch.setattr(clashes, "read_days", lambda root: seven)

    def returned(notice: Any, config: dict[str, Any]) -> Any:
        made.append(notice)
        return clashes.idle_changes.Returned(True, commented=True)

    monkeypatch.setattr(clashes, "return_to_draft", returned)
    return made


def test_an_idle_change_ahead_that_holds_goes_back_to_draft_and_the_test_runs_again(
    repo: Repo, world: dict[str, Any], returns: list[Any], tmp_path: Path
) -> None:
    ahead = repo.edit("feat/1-a", "b.txt", 5, "ahead")
    head = repo.edit("feat/2-b", "b.txt", 5, "mine")
    world["line"] = [_idle_change(1, ahead), _change(2, head, 20)]
    outcome = clashes.check(_asked(2, head), tmp_path, HUMAN)
    assert outcome.kind == clashes.CLEAR
    assert outcome.returned == (1,)
    [notice] = returns
    assert (notice.number, notice.held, notice.files) == (1, 2, ("b.txt",))
    said = "\n".join(outcome.lines)
    assert "PR #1 went back to draft" in said
    assert "since 2026-11-23" in said
    assert "it held PR #2 in `b.txt`" in said
    assert "its author is told on it" in said


def test_the_comment_names_the_last_activity_the_change_held_and_how_to_come_back() -> None:
    notice = clashes.idle_changes.Notice(1, "a" * 40, _signs(), 2, ("b.txt",))
    body = notice.body
    assert "since 2026-11-23" in body
    assert "it held PR #2, behind it in line, which clashes with it in `b.txt`" in body
    assert "Its commits, reviews and verdicts stay" in body
    assert "takes a new place at the end of the line" in body
    # The same return writes the same words, so it is posted once.
    assert clashes.idle_changes.Notice(1, "a" * 40, _signs(), 2, ("b.txt",)).body == body
    assert body.splitlines()[-1] == notice.key


@pytest.mark.parametrize(
    "signs",
    [
        pytest.param({"at": T0 - timedelta(days=6)}, id="work-within-the-days"),
        pytest.param({"asked_of_person": True}, id="a-persons-review-requested"),
        pytest.param({"finding_for_person": True}, id="a-finding-for-a-person"),
    ],
)
def test_a_change_ahead_that_is_not_idle_still_holds(
    repo: Repo,
    world: dict[str, Any],
    returns: list[Any],
    tmp_path: Path,
    signs: dict[str, Any],
) -> None:
    ahead = repo.edit("feat/1-a", "b.txt", 5, "ahead")
    head = repo.edit("feat/2-b", "b.txt", 5, "mine")
    world["line"] = [_idle_change(1, ahead, **signs), _change(2, head, 20)]
    outcome = clashes.check(_asked(2, head), tmp_path, HUMAN)
    assert outcome.kind == clashes.HELD and outcome.holder == 1
    assert returns == [] and outcome.returned == ()


def test_a_change_ahead_whose_required_verdicts_all_approve_waits_on_the_person(
    repo: Repo,
    world: dict[str, Any],
    returns: list[Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """In agent review mode, a change its reviewers approved waits on the person who
    authorises the merge, so it is not idle; one they did not approve is."""
    ahead = repo.edit("feat/1-a", "b.txt", 5, "ahead")
    head = repo.edit("feat/2-b", "b.txt", 5, "mine")
    world["line"] = [_idle_change(1, ahead), _change(2, head, 20)]
    answers = {True: clashes.HELD, False: clashes.CLEAR}
    for approved, kind in answers.items():
        monkeypatch.setattr(
            clashes.idle_changes,
            "_all_approve",
            lambda number, config, root, approved=approved: approved,
        )
        assert clashes.check(_asked(2, head), tmp_path, {}).kind == kind


def test_an_idle_change_held_by_a_live_change_ahead_of_it_still_holds(
    repo: Repo, world: dict[str, Any], returns: list[Any], tmp_path: Path
) -> None:
    """PR #3 waits behind live PR #1, which it clashes with in `b.txt`, so it waits
    because the line tells it to, and still holds PR #2 in `a.txt`."""
    live = repo.edit("feat/1-a", "b.txt", 5, "live")
    repo.edit("feat/3-c", "a.txt", 3, "held")
    held = repo.edit("feat/3-c", "b.txt", 5, "held")
    head = repo.edit("feat/2-b", "a.txt", 3, "mine")
    world["line"] = [_change(1, live), _idle_change(3, held, 10), _change(2, head, 20)]
    outcome = clashes.check(_asked(2, head), tmp_path, HUMAN)
    assert outcome.kind == clashes.HELD and outcome.holder == 3
    assert returns == []


def test_a_change_held_only_by_idle_changes_is_idle_and_one_that_holds_nobody_stays(
    repo: Repo, world: dict[str, Any], returns: list[Any], tmp_path: Path
) -> None:
    """As above, but PR #1 is idle too: PR #3 waits on nobody who will move, so it
    goes back to draft; PR #1 holds PR #2 in nothing, so it is left alone."""
    first = repo.edit("feat/1-a", "b.txt", 5, "first")
    repo.edit("feat/3-c", "a.txt", 3, "held")
    held = repo.edit("feat/3-c", "b.txt", 5, "held")
    head = repo.edit("feat/2-b", "a.txt", 3, "mine")
    world["line"] = [_idle_change(1, first), _idle_change(3, held, 10), _change(2, head, 20)]
    outcome = clashes.check(_asked(2, head), tmp_path, HUMAN)
    assert outcome.kind == clashes.CLEAR
    assert [notice.number for notice in returns] == [3]


def test_a_return_that_fails_is_said_and_the_change_holds_as_before(
    repo: Repo,
    world: dict[str, Any],
    returns: list[Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ahead = repo.edit("feat/1-a", "b.txt", 5, "ahead")
    head = repo.edit("feat/2-b", "b.txt", 5, "mine")
    world["line"] = [_idle_change(1, ahead), _change(2, head, 20)]
    failed = clashes.idle_changes.Returned(False, why="gh exited 1 (forbidden)")
    monkeypatch.setattr(clashes, "return_to_draft", lambda notice, config: failed)
    outcome = clashes.check(_asked(2, head), tmp_path, HUMAN)
    assert outcome.kind == clashes.HELD and outcome.holder == 1
    said = outcome.lines[0]
    assert "could not go back to draft (gh exited 1 (forbidden)), so it stays in line" in said


def test_a_dry_run_returns_nothing_and_says_what_it_would(
    repo: Repo, world: dict[str, Any], returns: list[Any], tmp_path: Path
) -> None:
    ahead = repo.edit("feat/1-a", "b.txt", 5, "ahead")
    head = repo.edit("feat/2-b", "b.txt", 5, "mine")
    world["line"] = [_idle_change(1, ahead), _change(2, head, 20)]
    asked = clashes.Asked(_asked(2, head).pr, "merge", "pkit pm done-work 2", dry_run=True)
    outcome = clashes.check(asked, tmp_path, HUMAN)
    assert outcome.kind == clashes.CLEAR
    assert returns == [] and outcome.returned == ()
    assert "a run that is not a dry run returns it to draft" in outcome.lines[0]


def test_days_at_zero_turn_the_return_off(
    repo: Repo,
    world: dict[str, Any],
    returns: list[Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ahead = repo.edit("feat/1-a", "b.txt", 5, "ahead")
    head = repo.edit("feat/2-b", "b.txt", 5, "mine")
    world["line"] = [_idle_change(1, ahead), _change(2, head, 20)]
    off = clashes.idle_changes.Days(0, "0")
    monkeypatch.setattr(clashes, "read_days", lambda root: off)
    assert clashes.check(_asked(2, head), tmp_path, HUMAN).kind == clashes.HELD
    assert returns == []


def test_the_last_activity_is_the_latest_work_and_no_other_comment() -> None:
    """The last commit, review, verdict or mark as ready counts; a comment that is
    no verdict does not, whoever posts it."""
    verdict = "Reviewer agent (local, reviewer): APPROVED\n\n<!-- pkit-verdict -->"
    node = {
        **_node(4, created="2026-11-01T10:00:00Z", ready="2026-11-02T10:00:00Z"),
        "commits": {"nodes": [{"commit": {"committedDate": "2026-11-03T10:00:00Z"}}]},
        "reviews": {"nodes": [{"submittedAt": "2026-11-04T10:00:00Z"}]},
        "comments": {
            "nodes": [
                {"body": verdict, "createdAt": "2026-11-05T10:00:00Z"},
                {"body": "still on it", "createdAt": "2026-11-20T10:00:00Z"},
            ]
        },
    }
    place = clashes.line_of([node], "main").changes[0].place
    signs = clashes.idle_changes.signs_of(node, place)
    assert signs is not None
    assert signs.last_activity == datetime.fromisoformat("2026-11-05T10:00:00+00:00")
    assert not signs.asked_of_person and not signs.finding_for_person


def test_a_persons_review_or_a_finding_for_a_person_at_the_head_is_read() -> None:
    head = f"{4:040d}"
    finding = (
        "Reviewer agent (local, reviewer): APPROVED\n\n- [person] the person judges this\n\n"
        f"<!-- pkit-verdict sha={head} -->"
    )
    node = {
        **_node(4, created="2026-11-01T10:00:00Z"),
        "commits": {"nodes": [{"commit": {"committedDate": "2026-11-03T10:00:00Z"}}]},
        "reviewRequests": {"nodes": [{"requestedReviewer": {"__typename": "User"}}]},
        "comments": {"nodes": [{"body": finding, "createdAt": "2026-11-05T10:00:00Z"}]},
    }
    signs = clashes.idle_changes.signs_of(node, T0)
    assert signs is not None and signs.asked_of_person and signs.finding_for_person
    bot = {**node, "reviewRequests": {"nodes": [{"requestedReviewer": {"__typename": "Bot"}}]}}
    by_bot = clashes.idle_changes.signs_of(bot, T0)
    assert by_bot is not None and not by_bot.asked_of_person
    # Without its head commit's moment, the last activity cannot be told.
    assert clashes.idle_changes.signs_of({**node, "commits": {"nodes": []}}, T0) is None


@pytest.mark.parametrize(
    ("held", "days"),
    [({}, 7), ({"idle_change_days": 3}, 3), ({"idle_change_days": 0}, 0)],
)
def test_the_days_are_read_as_the_default_branch_holds_them(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, held: dict[str, Any], days: int
) -> None:
    found = clashes.waits_key.Held(held, "main at abc1234")
    monkeypatch.setattr(clashes.idle_changes.waits_key, "held_config", lambda root, key: found)
    read = clashes.idle_changes.read_days(tmp_path)
    assert read.days == days and read.on == bool(days)


@pytest.mark.parametrize("value", ["seven", -1, True])
def test_days_that_are_no_whole_number_are_unread_and_return_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, value: object
) -> None:
    found = clashes.waits_key.Held({"idle_change_days": value}, "main at abc1234")
    monkeypatch.setattr(clashes.idle_changes.waits_key, "held_config", lambda root, key: found)
    read = clashes.idle_changes.read_days(tmp_path)
    assert read.days is None and not read.on
    assert "not a whole number of days" in read.said


def test_the_view_marks_an_idle_holder_and_does_not_hold_a_change_only_it_holds(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The view returns nothing to draft: it marks the idle change, and shows held
    only a change a live change holds."""
    idle = repo.edit("feat/1-a", "b.txt", 5, "idle")
    held = repo.edit("feat/2-b", "b.txt", 5, "held")
    line = clashes.Line("main", (_idle_change(1, idle), _change(2, held, 10)))
    monkeypatch.setattr(clashes, "read_lines", lambda config: {"main": line})
    monkeypatch.setattr(clashes, "base_tip", lambda base: (repo.tip(), ""))
    monkeypatch.setattr(clashes, "now", lambda: T0 + timedelta(hours=1))
    seven = clashes.idle_changes.Days(7, "absent, so 7 days")
    monkeypatch.setattr(clashes, "read_days", lambda root: seven)
    drafted: list[Any] = []
    monkeypatch.setattr(clashes, "return_to_draft", lambda *args: drafted.append(args))
    found = clashes.holds(HUMAN, tmp_path)
    assert found.held == {}
    assert found.idle == {1: clashes.Idle("2026-11-23", (2,))}
    assert drafted == []
    # Without the capability's root, as before, the idle change holds.
    assert list(clashes.holds(HUMAN).held) == [2]


def test_the_gate_asks_each_required_verdict_approve_the_head_in_agent_mode_alone(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The host's answers stood in for: a change whose required reviewer approved
    its head waits on the person; one asked for changes does not; and in human
    mode the gate requires no verdict, so nothing is read."""
    idle = clashes.idle_changes
    head = "a" * 40
    approve = f"Reviewer agent (local, reviewer): APPROVED\n\n<!-- pkit-verdict sha={head} -->"
    resolution = required_reviewers.Resolution(required_local=("reviewer",))
    review = pr_review.PrReview(resolution, idle.author_delta, idle.base_kept)
    monkeypatch.setattr(idle, "resolve_pr_review", lambda *args, **kwargs: review)

    def host(body: str) -> None:
        comments = [{"body": body, "createdAt": "2026-11-05T10:00:00Z", "author": {"login": "a"}}]
        data = {"author": {"login": "a"}, "headRefOid": head, "comments": comments}
        answer = subprocess.CompletedProcess([], 0, json.dumps(data), "")
        monkeypatch.setattr(idle, "gh_run", lambda argv, config, check=False: answer)

    host(approve)
    assert idle._all_approve(7, {}, tmp_path) is True
    host(approve.replace("APPROVED", "CHANGES_REQUESTED"))
    assert idle._all_approve(7, {}, tmp_path) is False
    gate = idle.approved_by_gate({}, tmp_path)
    assert gate(7, _signs()) is False
    assert gate(7, _signs(labels=("review:human",))) is False
    host(approve)
    assert gate(7, _signs()) is True
    assert gate(7, _signs(labels=("review:human",))) is False


@pytest.mark.parametrize(("author", "answer"), [("app/", None), ("a", True)])
def test_a_remote_verdict_with_the_author_unread_cannot_be_told_approved(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, author: str, answer: bool | None
) -> None:
    """With the author unread, no remote verdict counts (#1485), so a reviewer only a
    remote verdict satisfies cannot be told approved, and the change is not idle."""
    idle = clashes.idle_changes
    head = "a" * 40
    config = {"review": {"agents": {"remote_registered": [{"github_login": "remote-bot"}]}}}
    review = pr_review.PrReview(required_reviewers.Resolution(), idle.author_delta, idle.base_kept)
    monkeypatch.setattr(idle, "resolve_pr_review", lambda *args, **kwargs: review)
    approve = f"Reviewer agent: APPROVED\n\n<!-- pkit-verdict sha={head} -->"
    comments = [
        {"body": approve, "createdAt": "2026-11-05T10:00:00Z", "author": {"login": "remote-bot"}}
    ]
    data = {"author": {"login": author}, "headRefOid": head, "comments": comments}
    reply = subprocess.CompletedProcess([], 0, json.dumps(data), "")
    monkeypatch.setattr(idle, "gh_run", lambda argv, config, check=False: reply)
    assert idle._all_approve(7, config, tmp_path) is answer
