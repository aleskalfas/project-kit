"""The instance-ownership marker seam — ADR-041, both halves.

[ADR-041](../tech-docs/architecture/decisions/ADR-041-instance-ownership-substrate-contract.md)
makes ownership resolution a single fold seam and each ownership write a single
construction point, over two selectable substrates (DEC-043). This file pins:

  * **the read fold** (:func:`resolve_owner`) — authenticity filtering, the
    append-only fold, lowest-wins on a same-instant clash, and comment-log-wins
    over a lingering label (ADR-041 §1-§2);
  * **the write constructors** — the ownership-event comment, the label backend,
    and the derived-mirror full-overwrite (ADR-041 §3-§4);
  * **the guard** (half b) — the ``pkit:instance-owner`` signature, of the old
    stamp the facility still reads and of the mirror region, lives ONLY in the seam
    module and the audit-log facility; no other script embeds it inline. The
    ownership marker's stamp is a distinctive literal signature, so the guard keys
    on it directly (unlike the multi-form ``gh`` argvs the ADR-031 guard must
    AST-resolve).
"""

from __future__ import annotations

import importlib.util
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts"
LIB = SCRIPTS / "_lib"
SEAM_MODULE = LIB / "instance_ownership.py"
SPELLINGS_MODULE = LIB / "machine_notes" / "spellings.py"

# The distinctive stamp signature — the guard's key (half b).
STAMP_SIGNATURE = "pkit:instance-owner"

#: An ownership stamp as the seam wrote it before the audit-log facility.
OLD_STAMP = "<!-- pkit:instance-owner v=1 event={event} instance={instance}{to} ts={ts} -->"


@pytest.fixture(scope="module")
def io():
    """Load the seam via importlib (sibling _lib import path)."""
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location("pm_instance_ownership_under_test", SEAM_MODULE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["pm_instance_ownership_under_test"] = module
    spec.loader.exec_module(module)
    return module


def _comment(io, *, event, instance, author, to=None, name=None, **topology):
    """A GitHub-comment dict carrying a real ownership stamp authored by `author`."""
    body = io.format_event_comment(event=event, instance=instance, to=to, name=name, **topology)
    return {"body": body, "author": {"login": author}}


def _old_comment(*, event, instance, author, to=None, ts="2026-07-07T12:00:00+00:00"):
    stamp = OLD_STAMP.format(
        event=event, instance=instance, to=f" to={to}" if to is not None else "", ts=ts
    )
    return {"body": f"**Old** — instance {instance}\n{stamp}", "author": {"login": author}}


# ---- stamp round-trip ----------------------------------------------------


def test_stamp_formats_and_parses_round_trip(io) -> None:
    comments = [_comment(io, event="claim", instance=2, author="alice")]
    events = io.parse_events(comments, "alice")
    assert len(events) == 1
    e = events[0]
    assert (e.event, e.instance, e.assignee) == ("claim", 2, "alice")
    assert e.act and not e.legacy


def test_stamp_carries_no_assignee_only_instance(io) -> None:
    """The stamp encodes instance (+ event + optional `to`) but NOT the assignee —
    the owner's account is the comment's author.login (DEC-043 point 3) — and no time:
    the fold takes the comment's time from GitHub (ADR-041 point 7)."""
    body = io.format_event_comment(event="claim", instance=2)
    assert "instance=2" in body
    assert "assignee" not in body and " ts=" not in body
    assert "<!-- pkit-claim -->" in body  # DEC-052's kind marker


def test_the_new_stamp_names_the_seat_its_number_and_the_clones_key(io) -> None:
    comments = [
        _comment(
            io, event="claim", instance=3, author="alice", seat="worker", seat_number=3, clone="k9"
        )
    ]
    (e,) = io.parse_events(comments, "alice")
    assert (e.seat, e.seat_number, e.clone) == ("worker", 3, "k9")


def test_the_old_stamps_still_read(io) -> None:
    """A claim made before the facility keeps its owner (DEC-059 Implications)."""
    comments = [
        _old_comment(event="claim", instance=2, author="alice"),
        _old_comment(event="handoff", instance=2, to=4, author="alice"),
    ]
    res = io.resolve_owner(comments=comments, labels=[], assignee_login="alice")
    assert res.owners == frozenset({4})
    assert all(e.legacy for e in res.events)
    assert res.events[0].ts is not None


def test_old_and_new_stamps_fold_in_the_order_of_their_comments(io) -> None:
    comments = [
        _old_comment(event="claim", instance=2, author="alice", ts="2030-01-01T00:00:00+00:00"),
        _comment(io, event="release", instance=2, author="alice"),
    ]
    res = io.resolve_owner(comments=comments, labels=[], assignee_login="alice")
    assert not res.claimed  # the release follows the claim, whatever its stamp's time


def test_the_event_carries_the_id_its_caller_made_for_the_act(io) -> None:
    args = io.ownership_event_comment_args(issue_number=4, event="abandon", instance=2, act="a1")
    (e,) = io.parse_events([{"body": args[5], "author": {"login": "x"}}], "x")
    assert e.act == "a1"


# ---- the fold ------------------------------------------------------------


def test_claim_yields_owner(io) -> None:
    res = io.resolve_owner(
        comments=[_comment(io, event="claim", instance=2, author="alice")],
        labels=[],
        assignee_login="alice",
    )
    assert res.owners == frozenset({2})
    assert res.winner == 2
    assert res.substrate == "comment"
    assert res.claimed is True


def test_handoff_transfers_ownership(io) -> None:
    comments = [
        _comment(io, event="claim", instance=2, author="alice"),
        _comment(io, event="handoff", instance=2, to=3, author="alice"),
    ]
    res = io.resolve_owner(comments=comments, labels=[], assignee_login="alice")
    assert res.owners == frozenset({3})


def test_abandon_and_release_return_to_commons(io) -> None:
    for terminal in ("abandon", "release"):
        comments = [
            _comment(io, event="claim", instance=2, author="alice"),
            _comment(io, event=terminal, instance=2, author="alice"),
        ]
        res = io.resolve_owner(comments=comments, labels=[], assignee_login="alice")
        assert not res.claimed, f"{terminal} should return the issue to commons"
        assert res.winner is None


def test_same_instant_clash_lowest_wins(io) -> None:
    """Two clones claim at the same instant — both markers coexist (comment-create
    is atomic), and the winner is the lowest instance number (DEC-035 point 6)."""
    comments = [
        _comment(io, event="claim", instance=3, author="alice"),
        _comment(io, event="claim", instance=2, author="alice"),
    ]
    res = io.resolve_owner(comments=comments, labels=[], assignee_login="alice")
    assert res.owners == frozenset({2, 3})
    assert res.winner == 2  # lowest wins; instance 3 backs off


# ---- authenticity --------------------------------------------------------


def test_forged_marker_from_another_account_is_ignored(io) -> None:
    """A stamped comment authored by someone other than the issue assignee is a
    forgery and does not count (ADR-041 §1 / DEC-043 point 3)."""
    comments = [_comment(io, event="claim", instance=9, author="mallory")]
    res = io.resolve_owner(comments=comments, labels=[], assignee_login="alice")
    assert not res.claimed


@pytest.mark.parametrize("login", ["robot[bot]", "Robot[BOT]", "app/robot"])
def test_a_marker_from_an_account_spelled_as_a_bots_never_counts(io, login) -> None:
    """Not even on an issue assigned to that account, which the service lets
    some bots be (DEC-079 point 2)."""
    comments = [_comment(io, event="claim", instance=2, author=login)]
    res = io.resolve_owner(comments=comments, labels=[], assignee_login=login)
    assert not res.claimed


def test_a_log_comment_from_a_bot_never_counts(io) -> None:
    """The log's reader gives a bot's login with its suffix (DEC-079 point 2)."""
    body = io.format_event_comment(event="claim", instance=2)
    log = sys.modules["_lib.comment_log"]
    at = "2026-07-07T12:00:00Z"
    bots = log.LogComment(id=1, author="robot[bot]", created_at=at, body=body, author_type="Bot")
    users = log.LogComment(id=1, author="alice", created_at=at, body=body, author_type="User")
    assert not io.resolve_owner(comments=[bots], labels=[], assignee_login="robot[bot]").claimed
    assert io.resolve_owner(comments=[users], labels=[], assignee_login="alice").claimed


def test_no_assignee_means_no_authentic_marker(io) -> None:
    comments = [_comment(io, event="claim", instance=2, author="alice")]
    res = io.resolve_owner(comments=comments, labels=[], assignee_login=None)
    assert not res.claimed


# ---- mixed-mode: comment-log-wins ---------------------------------------


def test_comment_log_wins_over_lingering_label(io) -> None:
    """A repo forward-switched label→comment may hold both; the comment-log owner
    is authoritative, the lingering `instance:N` label is residual (ADR-041 §2)."""
    comments = [_comment(io, event="claim", instance=2, author="alice")]
    res = io.resolve_owner(
        comments=comments,
        labels=[{"name": "instance:5"}],
        assignee_login="alice",
    )
    assert res.substrate == "comment"
    assert res.owners == frozenset({2})  # label:5 is residual, ignored


def test_label_resolves_when_no_comment_marker(io) -> None:
    res = io.resolve_owner(
        comments=[],
        labels=[{"name": "instance:4"}, {"name": "priority:High"}],
        assignee_login="alice",
    )
    assert res.substrate == "label"
    assert res.owners == frozenset({4})


def test_unclaimed_when_neither_substrate_marks(io) -> None:
    res = io.resolve_owner(comments=[], labels=[{"name": "type:feature"}], assignee_login="alice")
    assert not res.claimed
    assert res.substrate is None


# ---- write constructors --------------------------------------------------


def test_event_comment_constructor_shape(io) -> None:
    args = io.ownership_event_comment_args(issue_number=42, event="claim", instance=2)
    assert args[:4] == ["gh", "issue", "comment", "42"]
    assert args[4] == "--body"
    assert "<!-- pkit:audit v=1 event=claim instance=2 " in args[5]
    assert "instance 2" in args[5]  # visible human text, so the comment isn't blank


def test_event_comment_refuses_unknown_event(io) -> None:
    with pytest.raises(ValueError):
        io.format_event_comment(event="frobnicate", instance=2)


def test_label_backend_constructor(io) -> None:
    assert io.instance_label_args(issue_number=7, instance=3) == [
        "gh",
        "issue",
        "edit",
        "7",
        "--add-label",
        "instance:3",
    ]
    assert io.instance_label_args(issue_number=7, instance=3, remove=True)[-2] == "--remove-label"


def test_label_create_constructor(io) -> None:
    """DEC-035 point 2 creates the label lazily; the seam builds that write too."""
    args = io.instance_label_create_args(instance=3)
    assert args[:4] == ["gh", "label", "create", "instance:3"]
    assert "--description" in args


# ---- derived mirror ------------------------------------------------------


def test_mirror_region_reflects_owner(io) -> None:
    res = io.resolve_owner(
        comments=[_comment(io, event="claim", instance=2, author="alice")],
        labels=[],
        assignee_login="alice",
    )
    region = io.render_mirror_region(res, names={2: "data"})
    assert io.MIRROR_BEGIN in region and io.MIRROR_END in region
    assert "instance 2 (data)" in region


def test_mirror_region_unclaimed(io) -> None:
    res = io.resolve_owner(comments=[], labels=[], assignee_login="alice")
    region = io.render_mirror_region(res)
    assert "Unclaimed" in region


def test_mirror_body_overwrites_not_appends(io) -> None:
    """Regeneration is a FULL OVERWRITE of the fenced region — a stray human edit
    is healed, and the region never accumulates (ADR-041 §4). Never an append."""
    res1 = io.resolve_owner(
        comments=[_comment(io, event="claim", instance=2, author="alice")],
        labels=[],
        assignee_login="alice",
    )
    body0 = "## What\n\nSome issue text.\n"
    body1 = io.render_mirror_body(body0, io.render_mirror_region(res1))
    assert body1.count(io.MIRROR_BEGIN) == 1
    assert "Some issue text." in body1  # existing content preserved

    # Re-render with a different owner — the region is replaced, not duplicated.
    res2 = io.resolve_owner(
        comments=[
            _comment(io, event="claim", instance=2, author="alice"),
            _comment(io, event="handoff", instance=2, to=3, author="alice"),
        ],
        labels=[],
        assignee_login="alice",
    )
    body2 = io.render_mirror_body(body1, io.render_mirror_region(res2))
    assert body2.count(io.MIRROR_BEGIN) == 1  # still one region
    assert "instance 3" in body2 and "instance 2" not in body2.split(io.MIRROR_BEGIN)[1]


# ---- selector ------------------------------------------------------------


def test_selector_defaults_to_comment(io) -> None:
    assert io.resolve_substrate(None) == "comment"
    assert io.resolve_substrate({}) == "comment"


def test_selector_reads_own_schema_home(io) -> None:
    # `settings` is the parsed instance-ownership.yaml (top-level `substrate`).
    assert io.resolve_substrate({"substrate": "label"}) == "label"
    # An unknown value falls back to the safe default.
    assert io.resolve_substrate({"substrate": "bogus"}) == "comment"


# ---- a project with a topology of seats (ADR-041 point 7) -----------------


#: The take of each seat `_holders` gives as held, and the id GitHub gives a
#: seat's comment by default, after that take.
_TAKE = 100
_AFTER_THE_TAKE = _TAKE + 1


def _seat_comment(
    io,
    *,
    event,
    instance,
    seat,
    key,
    author="alice",
    to=None,
    created=None,
    cid=_AFTER_THE_TAKE,
):
    """A claim or a handoff that names `seat`, the seat's number and the clone's
    `key`, through the audit-log facility's stamp. `cid` is the id GitHub gave
    the comment, in its `url`, as `gh issue view` gives it, or None for none."""
    number = to if event == "handoff" else instance
    body = io.format_event_comment(
        event=event, instance=instance, to=to, seat=seat, seat_number=number, clone=key
    )
    comment = {"body": body, "author": {"login": author}}
    if created is not None:
        comment["createdAt"] = created
    if cid is not None:
        comment["url"] = f"https://github.com/o/r/issues/7#issuecomment-{cid}"
    return comment


def _holders(io, **seats):
    """Each seat's holder: a key held by `alice` since the take `_TAKE`, `free`
    or `unread`."""
    out = {}
    for seat, value in seats.items():
        if value in ("free", "unread"):
            out[seat.replace("_", "-")] = io.Holder(value)
        else:
            out[seat.replace("_", "-")] = io.Holder(io.SEAT_HELD, "alice", value, _TAKE)
    return out


def test_a_seat_stamp_round_trips_with_its_seat_key_and_github_time(io) -> None:
    comment = _seat_comment(
        io, event="claim", instance=2, seat="w-2", key="k2", created="2026-10-26T08:00:00Z"
    )
    (event,) = io.parse_events([comment], "alice")
    assert (event.event, event.instance, event.seat, event.seat_number, event.clone) == (
        "claim",
        2,
        "w-2",
        2,
        "k2",
    )
    assert event.ts == datetime(2026, 10, 26, 8, 0, tzinfo=UTC)
    assert "instance 2 · seat `w-2` (number 2) · clone `k2`" in comment["body"]


def test_a_claim_counts_while_its_clone_holds_its_seat(io) -> None:
    comments = [_seat_comment(io, event="claim", instance=1, seat="w-1", key="k1")]
    res = io.resolve_owner(
        comments=comments, labels=[], assignee_login="alice", holders=_holders(io, w_1="k1")
    )
    assert res.owners == frozenset({1})
    assert res.claimants == frozenset({1})
    assert res.judgement(1) == io.ClaimJudgement(1, "w-1", "k1", io.COUNTS)


@pytest.mark.parametrize(
    ("holder", "verdict", "reason"),
    [
        ("free", "void", "its clone no longer holds its seat"),
        ("k9", "void", "its clone no longer holds its seat"),
        ("unread", "unjudged", "its seat's holder could not be read"),
        (None, "unjudged", "its seat is not among the seats read"),
    ],
)
def test_a_claim_is_judged_against_its_seats_holder(io, holder, verdict, reason):
    """A seat's release frees its clone's claims when they are read (DEC-059 point
    5), and a seat that was not read leaves the claim unjudged (ADR-041 point 7)."""
    comments = [_seat_comment(io, event="claim", instance=1, seat="w-1", key="k1")]
    holders = _holders(io, w_1=holder) if holder is not None else {}
    res = io.resolve_owner(comments=comments, labels=[], assignee_login="alice", holders=holders)
    assert res.owners == frozenset()
    assert res.judgement(1).verdict == verdict
    assert res.judgement(1).reason == reason
    assert res.claimants == (frozenset({1}) if verdict == "unjudged" else frozenset())


def test_a_holder_under_another_account_does_not_hold_the_claim(io) -> None:
    comments = [_seat_comment(io, event="claim", instance=1, seat="w-1", key="k1")]
    holders = {"w-1": io.Holder(io.SEAT_HELD, "bob", "k1", _TAKE)}
    res = io.resolve_owner(comments=comments, labels=[], assignee_login="alice", holders=holders)
    assert res.judgement(1).verdict == io.VOID


def test_under_a_topology_a_typed_number_claim_and_a_label_are_void(io) -> None:
    """DEC-059 point 9: neither names a seat."""
    comments = [
        _comment(io, event="claim", instance=2, author="alice"),
        _old_comment(event="claim", instance=4, author="alice"),
    ]
    res = io.resolve_owner(
        comments=comments, labels=["instance:3"], assignee_login="alice", holders={}
    )
    assert res.owners == frozenset()
    assert [(j.instance, j.verdict, j.reason) for j in res.judgements] == [
        (2, "void", "it names no seat"),
        (4, "void", "it names no seat"),
        (3, "void", "it names no seat"),
    ]


def test_under_a_topology_the_log_folds_in_githubs_order(io) -> None:
    """A stamp's time is a clone's and decides nothing (ADR-041 point 7): a claim
    listed after an abandon holds, whatever time the abandon's old stamp holds."""
    abandon = _old_comment(event="abandon", instance=1, author="alice", ts="2030-01-01T00:00:00Z")
    claim = _seat_comment(io, event="claim", instance=1, seat="w-1", key="k1")
    holders = _holders(io, w_1="k1")
    res = io.resolve_owner(
        comments=[abandon, claim], labels=[], assignee_login="alice", holders=holders
    )
    assert res.owners == frozenset({1})


def test_a_handoff_to_a_seat_counts_for_the_target(io) -> None:
    comments = [
        _seat_comment(io, event="claim", instance=1, seat="w-1", key="k1"),
        _seat_comment(
            io, event="handoff", instance=1, seat="w-2", key="k2", to=2, cid=_AFTER_THE_TAKE + 1
        ),
    ]
    holders = _holders(io, w_1="k1", w_2="k2")
    res = io.resolve_owner(comments=comments, labels=[], assignee_login="alice", holders=holders)
    assert res.owners == frozenset({2})
    assert res.judgement(2).seat == "w-2"


def test_a_comments_id_comes_from_the_log_or_from_its_url(io) -> None:
    """The log and GitHub's REST answer give a comment's id as `id`, and `gh
    issue view` in the `url` it gives beside a node id, which the fold leaves."""
    body = io.format_event_comment(event="claim", instance=1)
    logged = io.comment_log.LogComment(41, "alice", "2026-10-26T00:00:00Z", body)
    rest = {"id": 42, "user": {"login": "alice"}, "body": body}
    viewed = {
        "id": "IC_kwDOAbCd",
        "author": {"login": "alice"},
        "body": body,
        "url": "https://github.com/o/r/issues/7#issuecomment-43",
    }
    bare = {"author": {"login": "alice"}, "body": body}
    events = io.parse_events([logged, rest, viewed, bare], "alice")
    assert [e.comment_id for e in events] == [41, 42, 43, None]


@pytest.mark.parametrize(
    ("cid", "verdict", "reason"),
    [
        pytest.param(9, "void", "it was made before its seat's current take", id="before-the-take"),
        pytest.param(11, "counts", None, id="after-the-take"),
        pytest.param(None, "unjudged", "its comment's id could not be read", id="no-id"),
    ],
)
def test_a_claim_counts_only_where_it_came_after_its_clones_take_of_its_seat(
    io, cid, verdict, reason
) -> None:
    """DEC-059 point 5: a seat's release frees its clone's claims, so the same
    clone, taking the seat again, revives none of them (#2182). The claim's
    comment and the take's are ordered by the ids GitHub gave them, whatever
    moved the take (ADR-041 point 7)."""
    comments = [_seat_comment(io, event="claim", instance=1, seat="w-1", key="k1", cid=cid)]
    holders = {"w-1": io.Holder(io.SEAT_HELD, "alice", "k1", take=10)}
    res = io.resolve_owner(comments=comments, labels=[], assignee_login="alice", holders=holders)
    judged = res.judgement(1)
    assert judged is not None
    assert (judged.verdict, judged.reason) == (verdict, reason)
    assert res.owners == (frozenset({1}) if verdict == "counts" else frozenset())
    assert res.claimants == (frozenset() if verdict == "void" else frozenset({1}))


@pytest.mark.parametrize(
    ("key", "verdict", "reason"),
    [
        pytest.param("k1", "unjudged", "its seat's holder could not be read", id="its-clone"),
        pytest.param("k9", "void", "its clone no longer holds its seat", id="another-clone"),
    ],
)
def test_a_seat_held_with_no_take_named_judges_no_claim_of_its_clone(
    io, key, verdict, reason
) -> None:
    """A holder carries its take of the seat (ADR-041 point 7), so a seat held
    with none named was not read whole: its clone's claim is unjudged, never
    counted on the clone alone. Another clone's claim is void by the clone the
    holder names."""
    comments = [_seat_comment(io, event="claim", instance=1, seat="w-1", key="k1")]
    holders = {"w-1": io.Holder(io.SEAT_HELD, "alice", key)}
    res = io.resolve_owner(comments=comments, labels=[], assignee_login="alice", holders=holders)
    judged = res.judgement(1)
    assert judged is not None
    assert (judged.verdict, judged.reason) == (verdict, reason)
    assert res.owners == frozenset()
    assert res.claimants == (frozenset({1}) if verdict == "unjudged" else frozenset())


def test_a_handoff_made_before_its_targets_take_does_not_count(io) -> None:
    """A handoff counts for its target as a claim does (ADR-041 point 7), so
    one made before the target's clone last took its seat counts for nothing."""
    comments = [
        _seat_comment(io, event="claim", instance=1, seat="w-1", key="k1", cid=5),
        _seat_comment(io, event="handoff", instance=1, seat="w-2", key="k2", to=2, cid=6),
    ]
    holders = {
        "w-1": io.Holder(io.SEAT_HELD, "alice", "k1", take=1),
        "w-2": io.Holder(io.SEAT_HELD, "alice", "k2", take=8),
    }
    res = io.resolve_owner(comments=comments, labels=[], assignee_login="alice", holders=holders)
    assert res.owners == frozenset()
    judged = res.judgement(2)
    assert judged is not None and judged.verdict == io.VOID


# ---- renewal and lapse (ADR-041 point 7, DEC-059 point 9) -----------------

#: The topology's limit in these tests, and the times around it.
_LIMIT = timedelta(hours=24)
_CLAIMED = "2026-10-26T08:00:00Z"
_CLAIMED_AT = datetime(2026, 10, 26, 8, 0, tzinfo=UTC)


def _lapse(io, *, hours_after: float | None, in_progress: bool | None = True, waiting=frozenset()):
    """What decides a lapse, read `hours_after` the claim, or with no time of
    reading where None."""
    now = None if hours_after is None else _CLAIMED_AT + timedelta(hours=hours_after)
    return io.Lapse(in_progress, _LIMIT, now, waiting)


def _claimed(io, *, renewals=(), cid=_AFTER_THE_TAKE):
    """Seat w-1's claim, made at `_CLAIMED`, then a renewal at each time of
    `renewals`, given as (seat, key, time)."""
    comments = [
        _seat_comment(
            io, event="claim", instance=1, seat="w-1", key="k1", created=_CLAIMED, cid=cid
        )
    ]
    for i, (seat, key, created) in enumerate(renewals, start=1):
        comments.append(
            _seat_comment(
                io, event="renew", instance=1, seat=seat, key=key, created=created, cid=cid + i
            )
        )
    return comments


def _judged(io, comments, lapse):
    res = io.resolve_owner(
        comments=comments,
        labels=[],
        assignee_login="alice",
        holders=_holders(io, w_1="k1", w_2="k2"),
        lapse=lapse,
    )
    return res, res.judgement(1)


def test_a_claim_on_a_task_in_progress_lapses_once_its_work_stops(io) -> None:
    """DEC-059 point 9: a claim its work has not renewed within the limit lapses,
    by GitHub's times, so the Task returns to the pool."""
    res, judged = _judged(io, _claimed(io), _lapse(io, hours_after=25))
    assert (judged.verdict, judged.reason) == (
        "void",
        "its work has not renewed it within the limit",
    )
    assert judged.renewed == _CLAIMED_AT
    assert res.owners == frozenset() and res.claimants == frozenset()


def test_a_claim_counts_within_the_limit(io) -> None:
    res, judged = _judged(io, _claimed(io), _lapse(io, hours_after=23))
    assert judged.verdict == "counts" and res.owners == frozenset({1})


def test_a_renewal_runs_the_limit_from_itself(io) -> None:
    """The limit runs from the claim's last renewal, so a Task whose work goes on
    stays its seat's past the limit from its claim."""
    comments = _claimed(io, renewals=[("w-1", "k1", "2026-10-27T06:00:00Z")])
    res, judged = _judged(io, comments, _lapse(io, hours_after=40))
    assert judged.verdict == "counts" and res.owners == frozenset({1})
    assert judged.renewed == datetime(2026, 10, 27, 6, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("seat", "key"),
    [pytest.param("w-2", "k1", id="another-seat"), pytest.param("w-1", "k9", id="another-key")],
)
def test_only_a_renewal_naming_the_claims_seat_and_key_renews_it(io, seat, key) -> None:
    comments = _claimed(io, renewals=[(seat, key, "2026-10-27T06:00:00Z")])
    res, judged = _judged(io, comments, _lapse(io, hours_after=40))
    assert judged.verdict == "void" and res.owners == frozenset()


def test_a_renewal_changes_no_owner(io) -> None:
    """A renewal from an instance that holds no claim makes it no owner."""
    comments = [
        _seat_comment(io, event="renew", instance=2, seat="w-2", key="k2", created=_CLAIMED)
    ]
    res = io.resolve_owner(
        comments=comments, labels=[], assignee_login="alice", holders=_holders(io, w_2="k2")
    )
    assert res.owners == frozenset() and res.judgements == ()


@pytest.mark.parametrize(
    "lapse",
    [
        pytest.param({"in_progress": False}, id="not-a-task-in-progress"),
        pytest.param({"waiting": frozenset({("w-1", "k1")})}, id="its-build-waits"),
    ],
)
def test_a_claim_that_does_not_lapse_counts_past_the_limit(io, lapse) -> None:
    """A claim on a Task in Review, in Backlog or on a container never lapses,
    and nor does the claim that started a build that waits on a question or on
    its hand-back (DEC-059 point 9, DEC-063 point 6)."""
    res, judged = _judged(io, _claimed(io), _lapse(io, hours_after=200, **lapse))
    assert judged.verdict == "counts" and res.owners == frozenset({1})


def test_a_waiting_build_keeps_only_the_claim_that_started_it(io) -> None:
    _res, judged = _judged(
        io, _claimed(io), _lapse(io, hours_after=200, waiting=frozenset({("w-2", "k2")}))
    )
    assert judged.verdict == "void"


@pytest.mark.parametrize(
    ("hours_after", "in_progress", "reason"),
    [
        pytest.param(None, True, "the time of reading could not be read", id="no-time"),
        pytest.param(30, None, "its issue's state could not be read", id="no-state"),
    ],
)
def test_a_lapse_that_cannot_be_judged_leaves_the_claim_unjudged(
    io, hours_after, in_progress, reason
) -> None:
    """ADR-041 point 7: an unjudged claim is never treated as free."""
    res, judged = _judged(
        io, _claimed(io), _lapse(io, hours_after=hours_after, in_progress=in_progress)
    )
    assert (judged.verdict, judged.reason) == ("unjudged", reason)
    assert res.claimants == frozenset({1})


def test_a_claim_within_the_limit_counts_whatever_its_issues_state(io) -> None:
    _res, judged = _judged(io, _claimed(io), _lapse(io, hours_after=2, in_progress=None))
    assert judged.verdict == "counts"


def test_a_lapse_takes_no_view_of_a_claim_that_does_not_count(io) -> None:
    _res, judged = _judged(io, _claimed(io, cid=_TAKE - 1), _lapse(io, hours_after=200))
    assert (judged.verdict, judged.reason) == ("void", "it was made before its seat's current take")


def test_a_claim_taken_over_after_a_lapse_leaves_the_new_claim_the_owner(io) -> None:
    """The pool offers a Task whose claim lapsed, and the take's claim then holds
    it, even beside the lapsed claim of a lower number."""
    comments = [
        *_claimed(io),
        _seat_comment(
            io,
            event="claim",
            instance=2,
            seat="w-2",
            key="k2",
            created="2026-10-28T08:00:00Z",
            cid=_AFTER_THE_TAKE + 5,
        ),
    ]
    res, _judged_one = _judged(io, comments, _lapse(io, hours_after=49))
    assert res.owners == frozenset({2}) and res.winner == 2


def test_with_no_lapse_passed_the_fold_judges_none(io) -> None:
    res = io.resolve_owner(
        comments=_claimed(io), labels=[], assignee_login="alice", holders=_holders(io, w_1="k1")
    )
    assert res.owners == frozenset({1}) and res.lapse is None


# ========================================================================
# Half (b) — the guard: the stamp is built ONLY in the seam
# ========================================================================


def _scanned_scripts() -> list[Path]:
    return [
        p
        for p in sorted(SCRIPTS.rglob("*.py"))
        if p not in (SEAM_MODULE, SPELLINGS_MODULE) and "__pycache__" not in p.parts
    ]


@pytest.mark.parametrize("path", _scanned_scripts(), ids=lambda p: str(p.relative_to(SCRIPTS)))
def test_no_script_embeds_the_ownership_stamp_inline(path: Path) -> None:
    """No pm script embeds the `pkit:instance-owner` literal except the seam,
    whose mirror region carries it, and the library of machine-read notes, which
    reads the old stamps (ADR-041 §3 part b, ADR-119 point 2). The seam constructs
    every ownership-event / mirror write; a script that hard-codes the stamp
    bypasses it."""
    src = path.read_text(encoding="utf-8")
    assert STAMP_SIGNATURE not in src, (
        f"{path.name} embeds the ownership stamp `{STAMP_SIGNATURE}` inline — "
        "construct ownership writes only via _lib.instance_ownership "
        "(ownership_event_comment_args / render_mirror_region)."
    )


def test_seam_and_library_are_where_the_signature_lives() -> None:
    """The seam's mirror and the library's reader of the old stamp hold the
    signature — pins that they live there (the guard above excludes them by name)."""
    assert STAMP_SIGNATURE in SEAM_MODULE.read_text(encoding="utf-8")
    assert STAMP_SIGNATURE in SPELLINGS_MODULE.read_text(encoding="utf-8")
