"""`renew-claim`, and the reading of GitHub's time a lapse is judged by
(DEC-059 point 9, ADR-041 point 7).

A worker's loop renews its claim on a Task In Progress before each push and at
least once within a part of the topology's limit, so the claim does not lapse
while its work goes on. Every `gh` call reaches an in-memory GitHub
(`tests/pm_ownership_support.FakeGitHub`), never GitHub itself.
"""

from __future__ import annotations

import importlib
import importlib.util
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import ModuleType

import pytest

from tests.pm_ownership_support import EARLIEST_TAKE, FakeGitHub

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts"
CAP_ROOT = SCRIPTS.parent

#: A claim made two days before GitHub's time, and a renewal half a day before.
TWO_DAYS_BEFORE = "2026-10-25T00:00:00Z"
HALF_A_DAY_BEFORE = "2026-10-26T13:00:00Z"


@pytest.fixture(scope="module")
def rc() -> Iterator[ModuleType]:
    sys.path.insert(0, str(SCRIPTS))
    try:
        name = "pm_renew_claim_under_test"
        spec = importlib.util.spec_from_file_location(name, SCRIPTS / "renew-claim.py")
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.path.remove(str(SCRIPTS))


def _clone(rc: ModuleType, gh: FakeGitHub, *, seat: bool = True):
    """Seat worker-2's clone, `k2`, beside worker-1's `k1`, with a limit of a day."""
    claims = rc.instance_claims
    ownership = claims.ownership
    holders = {
        "worker-1": ownership.Holder(ownership.SEAT_HELD, "me", "k1", EARLIEST_TAKE),
        "worker-2": ownership.Holder(ownership.SEAT_HELD, "me", "k2", EARLIEST_TAKE),
    }
    if not seat:
        return claims.Clone(2, "comment", "me", CAP_ROOT)
    reading = claims.claim_lapse.Reading(CAP_ROOT, {}, timedelta(hours=24), gh)
    return claims.Clone(
        2,
        "comment",
        "me",
        CAP_ROOT,
        claims.Seat("worker-2", 2, "worker"),
        "k2",
        holders,
        lapse=reading,
    )


def _stamp(rc: ModuleType, seat: str, number: int, key: str, event: str = "claim") -> str:
    return rc.ownership.format_event_comment(
        event=event, instance=number, seat=seat, seat_number=number, clone=key
    )


def _task(gh: FakeGitHub, *labels: str) -> None:
    gh.add(7, labels=labels or ("state:in-progress",))


def _events(gh: FakeGitHub) -> list[str]:
    return [
        c["body"].split("event=")[1].split()[0]
        for c in gh.issues[7].comments
        if "event=" in c["body"]
    ]


def test_this_clones_claim_on_a_task_in_progress_is_renewed(rc, capsys) -> None:
    gh = FakeGitHub()
    _task(gh)
    gh.post(7, _stamp(rc, "worker-2", 2, "k2"))
    assert rc.renew(7, _clone(rc, gh), {}, gh=gh) == 0
    assert _events(gh) == ["claim", "renew"]
    renewal = gh.issues[7].comments[-1]["body"]
    assert "event=renew instance=2 seat=worker-2 seat_number=2 clone=k2 " in renewal
    assert (
        renewal.splitlines()[0] == "🔄 renew — instance 2 · seat `worker-2` (number 2) · clone `k2`"
    )
    out = capsys.readouterr().out
    assert "[ok] ownership: renewed the claim of seat worker-2 on #7." in out
    assert "Renew it again within 6 hours" in out


def test_a_renewal_keeps_a_claim_from_lapsing(rc) -> None:
    """A claim renewed at once holds the Task past the time it would have lapsed."""
    gh = FakeGitHub()
    _task(gh)
    gh.post(7, _stamp(rc, "worker-2", 2, "k2"), created=TWO_DAYS_BEFORE)
    gh.post(7, _stamp(rc, "worker-2", 2, "k2", event="renew"), created=HALF_A_DAY_BEFORE)
    owner = rc.instance_claims.read_owner(7, _clone(rc, gh), {}, run=gh)
    assert owner is not None and owner.claimants == frozenset({2})


def test_a_lapsed_claim_is_not_renewed(rc, capsys) -> None:
    """A renewal would revive a claim another clone may have taken over."""
    gh = FakeGitHub()
    _task(gh)
    gh.post(7, _stamp(rc, "worker-2", 2, "k2"), created=TWO_DAYS_BEFORE)
    assert rc.renew(7, _clone(rc, gh), {}, gh=gh) == rc.EXIT_NOT_HELD
    assert _events(gh) == ["claim"]
    err = capsys.readouterr().err
    assert "its work has not renewed it within the limit" in err
    assert "Push nothing to #7's branch" in err


# ---- the check before writing (DEC-059 point 9, DEC-086 points 1 and 5) ------------


def _summaries(rc: ModuleType, gh: FakeGitHub, clone, *seats: str):
    """``clone`` where owner summaries live on the seats' labels, the Task
    carrying the label of each of ``seats``."""
    ownership = rc.ownership
    for seat in ("worker-1", "worker-2"):
        gh.label_descriptions[ownership.seat_label_name(seat)] = ownership.seat_label_description(
            seat
        )
    gh.issues[7].labels.extend(ownership.seat_label_name(seat) for seat in seats)
    return replace(clone, summary=ownership.SUMMARY_SEAT_LABEL)


def _seat_labels(gh: FakeGitHub) -> list[str]:
    return [label for label in gh.issues[7].labels if label.startswith("seat:")]


def test_a_check_that_loses_by_the_higher_number_abandons_its_claim(rc, capsys) -> None:
    """DEC-086 point 5: a claim of a lower number, made after this clone's take
    and past what a read of the Task gives, counts beside this clone's. The check
    folds the whole log, posts an abandon naming this clone's seat, its number and
    its key, mends the summary to name the winner, and pushes nothing."""
    gh = FakeGitHub(view_comments=1)
    _task(gh)
    gh.post(7, _stamp(rc, "worker-2", 2, "k2"))
    for _ in range(120):
        gh.post(7, "a comment")
    gh.post(7, _stamp(rc, "worker-1", 1, "k1"))
    clone = _summaries(rc, gh, _clone(rc, gh), "worker-2")
    assert rc.renew(7, clone, {}, gh=gh) == rc.EXIT_NOT_HELD
    assert _events(gh) == ["claim", "claim", "abandon"]
    abandon = gh.issues[7].comments[-1]["body"]
    assert "event=abandon instance=2 seat=worker-2 seat_number=2 clone=k2 " in abandon
    assert _seat_labels(gh) == ["seat:worker-1"]
    err = capsys.readouterr().err
    assert "the claim of seat worker-1, instance 1, a lower number, counts on #7" in err
    assert "Push nothing to #7's branch" in err


def test_a_dry_run_of_a_check_that_loses_posts_nothing(rc, capsys) -> None:
    gh = FakeGitHub()
    _task(gh)
    gh.post(7, _stamp(rc, "worker-1", 1, "k1"))
    gh.post(7, _stamp(rc, "worker-2", 2, "k2"))
    assert rc.renew(7, _clone(rc, gh), {}, gh=gh, dry_run=True) == rc.EXIT_NOT_HELD
    assert gh.writes() == []
    assert "would post an abandon of the claim of seat worker-2" in capsys.readouterr().out


def test_an_abandon_that_cannot_be_posted_fails(rc, capsys) -> None:
    gh = FakeGitHub()
    _task(gh)
    gh.post(7, _stamp(rc, "worker-1", 1, "k1"))
    gh.post(7, _stamp(rc, "worker-2", 2, "k2"))
    gh.failing.add("comment")
    assert rc.renew(7, _clone(rc, gh), {}, gh=gh) == rc.EXIT_GITHUB
    assert _events(gh) == ["claim", "claim"]
    assert "push nothing meanwhile" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("number", "seat"),
    [
        pytest.param(1, "worker-9", id="a-lower-number"),
        pytest.param(3, "worker-9", id="a-higher-number"),
    ],
)
def test_a_check_writes_nothing_beside_a_claim_it_cannot_judge(rc, capsys, number, seat) -> None:
    """ADR-108 point 2: a claim whose seat is not among the seats read cannot be
    judged, and the check writes nothing beside it, whichever claim wins."""
    gh = FakeGitHub()
    _task(gh)
    gh.post(7, _stamp(rc, "worker-2", 2, "k2"))
    gh.post(7, _stamp(rc, seat, number, "k9"))
    assert rc.renew(7, _clone(rc, gh), {}, gh=gh) == rc.EXIT_GITHUB
    assert gh.writes() == []
    err = capsys.readouterr().err
    assert f"the claim of seat {seat}, instance {number} cannot be judged" in err
    assert "writes nothing beside it" in err


def test_a_check_never_decides_from_the_summary(rc) -> None:
    """DEC-086 point 1: a summary that names another seat lets no other clone's
    claim beat this clone's, and one that names this clone's seat lets no void
    claim of this clone's hold."""
    gh = FakeGitHub()
    _task(gh)
    gh.post(7, _stamp(rc, "worker-2", 2, "k2"))
    clone = _summaries(rc, gh, _clone(rc, gh), "worker-1")
    assert rc.renew(7, clone, {}, gh=gh) == 0
    assert _events(gh) == ["claim", "renew"]

    gh = FakeGitHub()
    _task(gh)
    gh.post(7, _stamp(rc, "worker-2", 2, "k2"), created=TWO_DAYS_BEFORE)
    clone = _summaries(rc, gh, _clone(rc, gh), "worker-2")
    assert rc.renew(7, clone, {}, gh=gh) == rc.EXIT_NOT_HELD
    assert _events(gh) == ["claim"]


@pytest.mark.parametrize("state", ["state:review", "state:backlog"])
def test_a_check_out_of_progress_finds_a_claim_its_seat_no_longer_holds(rc, capsys, state) -> None:
    """DEC-059 point 9: a claim passed to another clone holds no Task, whatever
    its state, though only a claim on a Task In Progress lapses."""
    gh = FakeGitHub()
    _task(gh, state)
    gh.post(7, _stamp(rc, "worker-2", 2, "k-old"))
    assert rc.renew(7, _clone(rc, gh), {}, gh=gh) == rc.EXIT_NOT_HELD
    assert gh.writes() == []
    assert "its clone no longer holds its seat" in capsys.readouterr().err


@pytest.mark.parametrize("state", ["state:review", "state:backlog"])
def test_a_task_out_of_progress_needs_no_renewal(rc, capsys, state) -> None:
    gh = FakeGitHub()
    _task(gh, state)
    gh.post(7, _stamp(rc, "worker-2", 2, "k2"), created=TWO_DAYS_BEFORE)
    assert rc.renew(7, _clone(rc, gh), {}, gh=gh) == 0
    assert _events(gh) == ["claim"]
    assert "[ok]" in capsys.readouterr().out


def test_a_dry_run_posts_nothing(rc, capsys) -> None:
    gh = FakeGitHub()
    _task(gh)
    gh.post(7, _stamp(rc, "worker-2", 2, "k2"))
    assert rc.renew(7, _clone(rc, gh), {}, gh=gh, dry_run=True) == 0
    assert gh.writes() == []
    assert "[dry-run] renew-claim #7: would renew the claim of seat worker-2." in (
        capsys.readouterr().out
    )


def test_a_clone_that_holds_no_seat_renews_nothing(rc, capsys) -> None:
    gh = FakeGitHub()
    _task(gh)
    assert rc.renew(7, _clone(rc, gh, seat=False), {}, gh=gh) == rc.EXIT_NO_SEAT
    assert rc.renew(7, None, {}, gh=gh) == rc.EXIT_NO_SEAT
    assert gh.writes() == []
    assert "holds no seat of a topology" in capsys.readouterr().err


def test_where_githubs_time_cannot_be_read_nothing_is_renewed(rc, capsys) -> None:
    gh = FakeGitHub(now=None)
    _task(gh)
    gh.post(7, _stamp(rc, "worker-2", 2, "k2"))
    assert rc.renew(7, _clone(rc, gh), {}, gh=gh) == rc.EXIT_GITHUB
    assert gh.writes() == []
    assert "the time of reading could not be read" in capsys.readouterr().err


def test_a_renewal_that_cannot_be_posted_fails(rc, capsys) -> None:
    gh = FakeGitHub()
    _task(gh)
    gh.post(7, _stamp(rc, "worker-2", 2, "k2"))
    gh.failing.add("comment")
    assert rc.renew(7, _clone(rc, gh), {}, gh=gh) == rc.EXIT_GITHUB
    assert _events(gh) == ["claim"]


def test_a_task_that_cannot_be_read_is_not_renewed(rc) -> None:
    gh = FakeGitHub()
    _task(gh)
    gh.failing.add("view")
    assert rc.renew(7, _clone(rc, gh), {}, gh=gh) == rc.EXIT_GITHUB


# ---- GitHub's time of reading ---------------------------------------------------


def _answer(stdout: str, returncode: int = 0):
    def gh(argv: list[str]) -> subprocess.CompletedProcess[str]:
        assert argv == ["gh", "api", "--include", "rate_limit"]
        return subprocess.CompletedProcess(argv, returncode, stdout, "")

    return gh


@pytest.fixture(scope="module")
def lapse() -> Iterator[ModuleType]:
    sys.path.insert(0, str(SCRIPTS))
    try:
        yield importlib.import_module("_lib.claim_lapse")
    finally:
        sys.path.remove(str(SCRIPTS))


def test_githubs_time_is_read_from_the_date_of_its_answer(lapse) -> None:
    head = "HTTP/2.0 200 OK\r\nDate: Tue, 27 Oct 2026 01:00:00 GMT\r\nX-Other: 1\r\n\r\n"
    body = '{"date": "Mon, 01 Jan 2001 00:00:00 GMT"}'
    assert lapse.github_time(_answer(head + body)) == datetime(2026, 10, 27, 1, tzinfo=UTC)


@pytest.mark.parametrize(
    ("stdout", "returncode"),
    [
        pytest.param("HTTP/2.0 200 OK\r\n\r\n{}", 0, id="no-date"),
        pytest.param("HTTP/2.0 200 OK\r\nDate: soon\r\n\r\n{}", 0, id="no-time"),
        pytest.param("", 1, id="a-failed-call"),
        pytest.param("{}\r\nDate: Tue, 27 Oct 2026 01:00:00 GMT\r\n", 0, id="a-date-past-the-head"),
    ],
)
def test_a_time_that_cannot_be_read_is_none(lapse, stdout, returncode) -> None:
    assert lapse.github_time(_answer(stdout, returncode)) is None
