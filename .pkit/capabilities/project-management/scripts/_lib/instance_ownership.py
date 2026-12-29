"""The instance-ownership marker seam — one read fold, one construction point
per write, two selectable substrates (ADR-041 / DEC-043 / DEC-035).

DEC-035 records which of one person's concurrent clones owns an issue. DEC-043
made the marker's substrate **selectable**: an ``instance:N`` GitHub *label* where
labels are creatable, and — where they are not — a **label-free** substrate that
is the subject of this module: an append-only log of ownership *events* (claim /
handoff / abandon / release) posted as issue comments (the source of truth), plus
a derived, regenerable **owner-mirror** in the issue description. The formal
contract this module realises is [pkit:ADR-041].

Two halves, mirroring ``_lib/containment.py``:

Read fold (the one resolver)
----------------------------
:func:`resolve_owner` is the single seam that answers "who owns this issue now,
and via which substrate?" It folds the per-instance append-only event log to the
current owner and, over a repo that carries *both* a lingering ``instance:N``
label and a comment-log marker, resolves **comment-log-wins** (ADR-041 §2). Every
pm-layer consumer — the DEC-035 clash guard, the signed listing, and the
description-mirror renderer — resolves through this function; none re-scans
comments itself (ADR-026's one-reader discipline, applied to the ownership axis).

The fold is **authenticity-filtered**: a marker comment is trusted only if it was
authored by the issue's expected assignee account (``author.login``) — a pasted
forgery from another account is ignored (DEC-043 point 3). The same-instant clash
(DEC-035 point 6) resolves **lowest-instance-wins**, computed identically from the
folded set by every clone; comment-create is per-object-atomic, so two concurrent
claims coexist as two markers rather than clobbering (the property a single
mutable comment or a whole-body region could not provide — DEC-043 rejected both).

The log is read whole through the shared reader (:func:`read_log`, the one
``_lib/comment_log`` the state-issue seam reads its logs with), and its events
are parsed by the audit-log facility (``_lib/audit_log``, DEC-044). The fold
takes the events in the order of their comments, which is the order of their ids.
It reads the stamps written before the facility as well (``pkit:instance-owner
v=1``), so an issue claimed under them keeps its owner (DEC-059 Implications).

Write construction (one point per side)
---------------------------------------
Two sole-constructors, each the *only* place its write is built (ADR-041 §3):

  * :func:`ownership_event_comment_args` — the ownership-event comment (claim /
    handoff / abandon / release). The audit-log facility builds its body: the
    stamp, a line a person reads and DEC-052's frame. In a project with a
    topology the event names the seat, the seat's number and the clone's key
    (ADR-041 point 7). Every ownership mutation obtains its event write only here.
  * :func:`render_mirror_body` — regenerates the derived owner-mirror region in the
    issue body by **full overwrite** from the folded resolution (never an append;
    the region is derived, the comment log is its regeneration spine — ADR-041 §4).

The label backend's add/remove (:func:`instance_label_args`) and its lazy
creation (:func:`instance_label_create_args`) are the other covered writes, kept
for the ``label`` selector (DEC-035's original mechanism).

When each write fires — the claim at filing and at start-work, the same-instant
back-off, the release on close — is ``_lib/instance_claims``'s, the lifecycle
side of DEC-035.

The owner summary (DEC-086, ADR-108 point 4)
--------------------------------------------
Where the topology records where owner summaries live, a summary of each issue's
owner steers the listings, and never allows or refuses a write. It lives on a
seat's label, or in a block of the description, in the region that held the
mirror, which it replaces. :func:`read_summary` is the one reader of a summary,
a pure function every reader calls, and answers a seat named, none, doubled or
unreadable. The writes are built only here: :func:`seat_label_args` (a seat's
label on an issue, and :func:`summary_label_writes`, which removes each other
seat's label before it adds its own), :func:`seat_label_create_args` (the
label's creation at setup, with its marker) and :func:`summary_body` (the
block). A label is a seat's only where its name starts with
:data:`SEAT_LABEL_PREFIX` and its description carries the seat's marker
(:func:`seat_of_label`). Where summaries are kept no mirror is rendered.

An end event, a release or an abandon, names the seat, its number and the
clone's key of the claim it ends (:func:`end_fields`), read from the event that
made that instance the owner. The fold still ends the claims of its number, so
clones on older code and newer agree (ADR-108 point 3).

A project with a topology of seats (ADR-041 point 7)
----------------------------------------------------
In a project with a topology (DEC-059), every claim names the claimant's seat,
the seat's number and the clone's key, in the audit-log facility's stamp. The
fold then takes each seat's holder from its caller, as :class:`Holder`, and reads
no other seam: a claim counts only while the clone it names holds the seat it
names, judged when it is read. The holder names its take of the seat, the
comment on the seat's state issue that made it the holder. A claim counts only
where GitHub gave its comment a higher id than the take's, so a seat's release
frees its clone's claims, even where the same clone takes the seat again
(DEC-059 point 5, #2182). That holds while the counted events of the seat's
state issue stand: a take that moves with no release, as where one of them
leaves the log, can revive a released claim or void a live one (ADR-041 point
7). A claim that names no seat does not count, and a
claim whose seat was not read cannot be judged, which no consumer treats as free.

Renewal and lapse (ADR-041 point 7, DEC-059 point 9)
----------------------------------------------------
The owner's work renews its claim with a ``renew`` event, which names the
claim's seat, its number and the clone's key, and changes no owner. Where its
caller passes a :class:`Lapse`, the fold judges each claim that counts against
it: a claim on a Task In Progress lapses, and is void, once the limit has passed
since its last claim, handoff or renewal, by the time GitHub records for each
comment and GitHub's time of reading, which the caller passes. Only a renewal
that names the claim's seat and key renews it, so a renewal reaches no other
seat's claim of the same number. A claim on any issue other than a Task In
Progress never lapses, nor does the claim that started a build that waits, which
the caller names by its seat and key. A claim whose issue's state, or the time of
reading, the caller could not read, where either decides it, is left unjudged.
A renewal made after a lapse revives the claim, since a lapse is judged from the
last renewal. A caller that passes no :class:`Lapse` judges no lapse.

Realm-blindness (ADR-041 §6)
----------------------------
This seam feeds **only** the pm-layer guard, listing, and mirror. It is never an
input to a gate, a transition, or the DEC-034 cascade fold — the deliberate
inverse of ``containment.py``, whose read seam *is* a closure-fold consumer.

Failure-posture neutrality (ADR-041 §5)
---------------------------------------
Constructors build/execute and report a neutral outcome; the caller (claim vs.
back-off vs. durability-check vs. routine render) imposes its own posture. This
module owns the ``gh`` argv construction, the stamp format, the fold, and the
mirror render; it takes no view on what a race or a clobber *means*.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

# Sibling helpers, imported with the defensive fallback the other _lib seams use
# for file-path test loads: the gh helper (DEC-023 host/owner pinning), the
# audit-log facility's builder and parser, and the shared reader of a log.
try:
    from gh import gh_run  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    try:
        from _lib.gh import gh_run  # type: ignore[no-redef]
    except ImportError:  # pragma: no cover
        gh_run = None  # type: ignore[assignment]
try:
    from _lib import account_kind, audit_log, comment_log
    from _lib.body_rules import lines_outside_fences
except ImportError:  # pragma: no cover - a test that puts `_lib` itself on the path
    import account_kind  # type: ignore[no-redef]
    import audit_log  # type: ignore[no-redef]
    import comment_log  # type: ignore[no-redef]
    from body_rules import lines_outside_fences  # type: ignore[no-redef]


# ---- vocabulary ---------------------------------------------------------

#: The ownership event types carried by the append-only comment log (DEC-043
#: point 3).
#: ``claim`` and ``handoff`` assert ownership; ``abandon`` / ``release`` relinquish
#: it; ``renew`` keeps a claim from lapsing, and changes no owner (DEC-059 point
#: 9). The fold reads them in the order of their comments.
EVENTS = audit_log.OWNERSHIP_EVENTS

#: The event by which the owner's work renews its claim (DEC-059 point 9).
RENEW = "renew"

#: Substrate selector values (DEC-043 point 2). ``comment`` is the default (safe where
#: labels cannot be created); ``label`` is the opt-in for repos that can.
SUBSTRATES = ("comment", "label")
DEFAULT_SUBSTRATE = "comment"

# The derived owner-mirror region in the issue body — a fenced, do-not-edit block
# the read seam regenerates by full overwrite (ADR-041 §4; the DEC-009 derived-
# region class). Its content is never authoritative; the comment log is.
MIRROR_BEGIN = "<!-- pkit:instance-owner-mirror:begin -->"
MIRROR_END = "<!-- pkit:instance-owner-mirror:end -->"
_MIRROR_RE = re.compile(
    re.escape(MIRROR_BEGIN) + r".*?" + re.escape(MIRROR_END),
    re.DOTALL,
)


# ---- data carriers ------------------------------------------------------


@dataclass(frozen=True)
class OwnershipEvent:
    """One parsed, authenticated ownership event from the comment log.

    ``instance`` is the acting clone's number; ``to`` is the target on a handoff.
    ``assignee`` is the comment's ``author.login`` (the owning account — the
    ``(assignee, instance)`` pair's first half). ``ts`` is GitHub's time of the
    comment, where the comment carries it, or the time an old stamp holds; the
    fold orders by the comments, never by ``ts``. ``seat``, ``seat_number`` and
    ``clone`` are what a claim names in a project with a topology (ADR-041 point
    7), and ``act`` the id of the act. ``legacy`` marks an old stamp.
    ``comment_id`` is the id GitHub gave the comment, where the comment carries
    it. Content-free about what the event *means* for the guard — that is the
    caller's posture.
    """

    event: str
    instance: int
    assignee: str
    ts: datetime | None = None
    to: int | None = None
    seat: str | None = None
    seat_number: int | None = None
    clone: str | None = None
    act: str | None = None
    legacy: bool = False
    comment_id: int | None = None


# ---- a project with a topology of seats (ADR-041 point 7) ---------------------

#: What a seat's state issue says of it, as the fold's caller read it.
SEAT_HELD = "held"
SEAT_FREE = "free"
SEAT_UNREAD = "unread"

#: How a claim is judged in a project with a topology: it counts, it does not
#: (it is void), or it cannot be judged, which no consumer treats as free.
COUNTS = "counts"
VOID = "void"
UNJUDGED = "unjudged"

#: Why a claim is void, or cannot be judged.
NO_SEAT = "it names no seat"
SEAT_RELEASED = "its clone no longer holds its seat"
MADE_BEFORE_TAKE = "it was made before its seat's current take"
SEAT_UNREAD_REASON = "its seat's holder could not be read"
SEAT_NOT_READ = "its seat is not among the seats read"
NO_COMMENT_ID = "its comment's id could not be read"
LAPSED = "its work has not renewed it within the limit"
STATE_UNREAD = "its issue's state could not be read"
NO_TIME_OF_READING = "the time of reading could not be read"
NO_RENEWAL_TIME = "the time of its last renewal could not be read"


@dataclass(frozen=True)
class Holder:
    """Who holds one seat, as the caller read it from the seat's state issue
    (ADR-041 point 7): a clone, by its account and key, or free, or unread.

    ``take`` is the id of the comment on the seat's state issue whose claim made
    the clone the holder, its current take of the seat. A holder read from a
    state issue always names it. A held seat named with none is a holder not
    read whole, so its clone's claims cannot be judged."""

    state: str
    login: str | None = None
    clone: str | None = None
    take: int | None = None


@dataclass(frozen=True)
class ClaimJudgement:
    """How the fold judged one instance's claim in a project with a topology:
    the claim's seat, its clone's key, the verdict, and why where it is not
    ``COUNTS``. ``renewed`` is the time GitHub records for the claim's last
    claim, handoff or renewal, where the fold judged its lapse."""

    instance: int
    seat: str | None
    clone: str | None
    verdict: str
    reason: str | None = None
    renewed: datetime | None = None


@dataclass(frozen=True)
class Lapse:
    """What decides whether a claim on one issue lapsed, as the fold takes it
    from its caller (ADR-041 point 7).

    ``in_progress`` says whether the issue is a Task In Progress, the one issue
    whose claim lapses, and is None where the caller could not read its state.
    ``limit`` is the topology's. ``now`` is GitHub's time of reading, None where
    the caller could not read it. ``waiting`` names, by its seat and its clone's
    key, the claim that started each build on the Task that waits on a question
    or on its hand-back, which does not lapse."""

    in_progress: bool | None
    limit: timedelta
    now: datetime | None = None
    waiting: frozenset[tuple[str, str]] = frozenset()


@dataclass(frozen=True)
class OwnershipResolution:
    """The folded current ownership of one issue — the seam's return.

    ``owners`` is the set of currently-owning instance numbers (normally one;
    two-plus only in the same-instant-clash window before back-off). ``winner`` is
    the lowest-numbered owner (lowest wins, DEC-035 point 6), or ``None`` when the issue
    is unclaimed (a *commons* issue — the DEC-045 unassigned fallback and DEC-035
    ``start-work`` claim target). ``substrate`` records which substrate resolved
    the owner (``comment`` wins over a lingering ``label`` — ADR-041 §2).

    In a project with a topology, ``owners`` holds only the claims that count,
    and ``judgements`` says how each claim was judged (ADR-041 point 7), and
    ``lapse`` what its lapse was judged by, where it was.
    """

    assignee: str | None
    owners: frozenset[int]
    substrate: str | None
    events: tuple[OwnershipEvent, ...] = field(default_factory=tuple)
    judgements: tuple[ClaimJudgement, ...] = field(default_factory=tuple)
    #: What the fold judged each claim's lapse by, or None where it judged none.
    lapse: Lapse | None = None

    @property
    def winner(self) -> int | None:
        return min(self.owners) if self.owners else None

    @property
    def claimed(self) -> bool:
        return bool(self.owners)

    @property
    def unjudged(self) -> tuple[ClaimJudgement, ...]:
        """The claims the fold could not judge (ADR-041 point 7)."""
        return tuple(j for j in self.judgements if j.verdict == UNJUDGED)

    @property
    def claimants(self) -> frozenset[int]:
        """Every instance whose claim counts or cannot be judged: no consumer
        treats such an issue as free (ADR-041 point 5)."""
        return self.owners | {j.instance for j in self.unjudged}

    def judgement(self, instance: int) -> ClaimJudgement | None:
        """How ``instance``'s claim was judged, or None where no topology is."""
        return next((j for j in self.judgements if j.instance == instance), None)


# ---- the log and its events ---------------------------------------------


def read_log(issue_number: int, gh: comment_log.Gh) -> comment_log.LogRead:
    """The issue's whole comment log, through the reader both seams share.

    A fold reads the log whole, paged to its end, and never the comments a
    listing returns, which may be cut short (ADR-041 point 1). ``gh`` runs one
    call; the caller's posture decides what an incomplete read means.
    """
    return comment_log.read_log(issue_number, gh)


def _parse_ts(raw: str | None) -> datetime | None:
    """Parse an ISO-8601 time; tolerate a trailing ``Z``. None when absent or
    unreadable."""
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def _field(comment: Any, name: str) -> Any:
    if isinstance(comment, dict):
        return comment.get(name)
    return getattr(comment, name, None)


def _author_of(comment: Any) -> str:
    """The comment's author: a log comment's ``author``, or the ``author`` /
    ``user`` login of a comment as ``gh`` returns it."""
    if isinstance(comment, dict):
        for key in ("author", "user"):
            who = comment.get(key)
            if isinstance(who, dict) and who.get("login"):
                return str(who["login"])
        return ""
    return str(getattr(comment, "author", "") or "")


def _from_a_bot(author: str) -> bool:
    """Whether the comment's author is spelled as a bot's account,
    ``<name>[bot]`` as the REST API gives it or ``app/<name>`` as ``gh`` does
    (DEC-079 point 2)."""
    return account_kind.of_form(author) == account_kind.BOT


def _created_at(comment: Any) -> str | None:
    for name in ("created_at", "createdAt"):
        value = _field(comment, name)
        if value:
            return str(value)
    return None


#: The end of a comment's address, which holds the id GitHub gave the comment.
_COMMENT_URL = re.compile(r"#issuecomment-([0-9]{1,15})$")


def _comment_id(comment: Any) -> int | None:
    """The id GitHub gave the comment, or None where it carries none.

    The log and GitHub's REST answer give it as ``id``. ``gh issue view`` gives
    a node id there, and the number at the end of the comment's ``url``."""
    cid = _field(comment, "id")
    if isinstance(cid, int) and not isinstance(cid, bool):
        return cid
    for name in ("url", "html_url"):
        match = _COMMENT_URL.search(str(_field(comment, name) or ""))
        if match:
            return int(match.group(1))
    return None


def _int(value: str | None) -> int | None:
    """The number ``value`` holds, ASCII digits of bounded length, or None, so
    no text a comment carries can make the fold fail."""
    if value is None or not re.fullmatch(r"[0-9]{1,9}", value):
        return None
    return int(value)


def parse_events(comments: Iterable[Any], assignee_login: str | None) -> list[OwnershipEvent]:
    """Extract authenticated ownership events from an issue's comments.

    ``comments`` are the log's (:func:`read_log`) or ``gh``'s comment entries.
    The authenticity filter (ADR-041 §1 / DEC-043 point 3): a stamped comment counts
    **only** if its author equals the issue's expected ``assignee_login`` — a
    forged stamp pasted from another account is ignored. With no assignee
    (``None``), no marker authenticates, so the issue reads as unclaimed. A stamp
    from an account spelled as a bot's never counts, even on an issue assigned to
    that account, which the service lets some bots be (DEC-079 point 2). Returned
    in the order of the comments, which GitHub lists in the order of their ids.

    Not built yet: a stamp whose author is of a kind unknown, such as a bot's
    account the service gives with no suffix, still counts on an issue whose
    assignee bears its login. DEC-079 point 2 holds it, neither counted nor
    freed, and waits on this fold reading each author's kind, which the log
    gives (:func:`read_log`, ADR-094 point 3).
    """
    out: list[OwnershipEvent] = []
    if not assignee_login:
        return out
    for c in comments:
        author = _author_of(c)
        if author != assignee_login:
            continue  # forgery / another account — not trusted
        if _from_a_bot(author):
            continue  # a bot answers for no claim on work
        ev = audit_log.parse(str(_field(c, "body") or ""))
        if ev is None or ev.type not in EVENTS:
            continue
        instance = _int(ev.get("instance"))
        if instance is None:
            continue
        out.append(
            OwnershipEvent(
                event=ev.type,
                instance=instance,
                assignee=author,
                ts=_parse_ts(ev.get("ts") if ev.legacy else _created_at(c)),
                to=_int(ev.get("to")),
                seat=ev.get("seat"),
                seat_number=_int(ev.get("seat_number")),
                clone=ev.get("clone"),
                act=ev.act,
                legacy=ev.legacy,
                comment_id=_comment_id(c),
            )
        )
    return out


# ---- the read fold seam -------------------------------------------------


def fold_events(events: list[OwnershipEvent]) -> frozenset[int]:
    """Fold the append-only event log to the set of currently-owning instances.

    Per-instance semantics: a ``claim`` (or a ``handoff to=N``) adds an owner; an
    ``abandon`` / ``release`` by an instance (or a ``handoff`` *away* from it)
    removes it. Replaying in the order of the comments yields the live owner set —
    normally a singleton, two-plus only in the same-instant clash window (both
    claimants' markers coexist because comment-create is atomic; DEC-035 point 6). The
    caller reads :attr:`OwnershipResolution.winner` for the lowest-wins tie-break.
    """
    return frozenset(_owning_events(events))


def _owning_events(events: list[OwnershipEvent]) -> dict[int, OwnershipEvent]:
    """Each owning instance, with the event that made it the owner: its claim,
    or the handoff to it, which names the target's seat and key (ADR-041
    point 7)."""
    owners: dict[int, OwnershipEvent] = {}
    for e in events:
        if e.event == "claim":
            owners[e.instance] = e
        elif e.event == "handoff":
            owners.pop(e.instance, None)
            if e.to is not None:
                owners[e.to] = e
        elif e.event in ("abandon", "release"):
            owners.pop(e.instance, None)
    return owners


def end_fields(resolution: OwnershipResolution, instance: int) -> dict[str, Any]:
    """The fields an end event that ends ``instance``'s claim names: the seat,
    its number and the clone's key of that claim, read from the event that made
    ``instance`` the owner, its claim or the handoff to it (ADR-108 point 3).
    Empty where that event names no seat, or the fold holds no such owner. The
    fold ends the claims of an end event's number whatever it names."""
    owner = _owning_events(list(resolution.events)).get(instance)
    if owner is None or not owner.seat:
        return {}
    return {"seat": owner.seat, "seat_number": owner.seat_number, "clone": owner.clone}


def judge_claim(
    instance: int, event: OwnershipEvent, holders: Mapping[str, Holder]
) -> ClaimJudgement:
    """Judge ``instance``'s claim, made by ``event``, against the seats' holders
    (ADR-041 point 7).

    It counts only while the clone it names holds the seat it names: the seat's
    holder has the claim's key, and its account where the holder names one. A
    claim that names no seat, or whose seat is free or held by another clone, is
    void. A seat that is unread, or not among the holders, leaves it unjudged.

    A seat's release frees its clone's claims (DEC-059 point 5), so a claim
    counts only where it came after the holder's take of the seat. GitHub
    numbers the comments of every issue from one sequence, so the claim's id is
    then the higher. A claim made before the take is void, even where the same
    clone took the seat again, and so is one made before a take that moved with
    no release (ADR-041 point 7). One whose id was not read is unjudged (#2182),
    and so is one whose seat is held by its clone with no take named, since its
    seat's holder was not read whole."""
    if not event.seat:
        return ClaimJudgement(instance, None, event.clone, VOID, NO_SEAT)
    holder = holders.get(event.seat)
    if holder is None:
        return ClaimJudgement(instance, event.seat, event.clone, UNJUDGED, SEAT_NOT_READ)
    if holder.state == SEAT_UNREAD:
        return ClaimJudgement(instance, event.seat, event.clone, UNJUDGED, SEAT_UNREAD_REASON)
    same_account = holder.login is None or holder.login == event.assignee
    if not (holder.state == SEAT_HELD and holder.clone == event.clone and same_account):
        return ClaimJudgement(instance, event.seat, event.clone, VOID, SEAT_RELEASED)
    if holder.take is None:
        return ClaimJudgement(instance, event.seat, event.clone, UNJUDGED, SEAT_UNREAD_REASON)
    if event.comment_id is None:
        return ClaimJudgement(instance, event.seat, event.clone, UNJUDGED, NO_COMMENT_ID)
    if event.comment_id <= holder.take:
        return ClaimJudgement(instance, event.seat, event.clone, VOID, MADE_BEFORE_TAKE)
    return ClaimJudgement(instance, event.seat, event.clone, COUNTS)


def last_renewed(events: list[OwnershipEvent], owner: OwnershipEvent) -> datetime | None:
    """The time GitHub records for the last renewal of the claim ``owner``
    made, its claim or the handoff to it: ``owner`` itself, or a later renewal
    that names the same number, seat and clone's key (DEC-059 point 9). None
    where no such time was read."""
    number = owner.to if owner.event == "handoff" else owner.instance
    start = next(i for i, e in enumerate(events) if e is owner)
    times = [owner.ts] + [
        e.ts
        for e in events[start + 1 :]
        if e.event == RENEW
        and e.instance == number
        and e.seat == owner.seat
        and e.clone == owner.clone
    ]
    known = [
        t if t.tzinfo is not None else t.replace(tzinfo=timezone.utc)
        for t in times
        if t is not None
    ]
    return max(known) if known else None


def judge_lapse(
    judgement: ClaimJudgement,
    owner: OwnershipEvent,
    events: list[OwnershipEvent],
    lapse: Lapse,
) -> ClaimJudgement:
    """Judge whether the claim ``judgement`` counts, made by ``owner``, has
    lapsed (ADR-041 point 7, DEC-059 point 9).

    A claim on any issue but a Task In Progress does not lapse, nor does the
    claim that started a build that waits. Otherwise it lapses once the limit
    has passed since its last renewal. Where the issue's state, the time of
    reading or the time of the last renewal decides the claim and was not
    read, the claim is left unjudged. A judgement that is not ``COUNTS`` is
    returned as it is."""
    if judgement.verdict != COUNTS or lapse.in_progress is False:
        return judgement
    if (owner.seat, owner.clone) in lapse.waiting:
        return judgement

    def unjudged(reason: str, renewed: datetime | None = None) -> ClaimJudgement:
        return ClaimJudgement(
            judgement.instance, judgement.seat, judgement.clone, UNJUDGED, reason, renewed
        )

    if lapse.now is None:
        return unjudged(NO_TIME_OF_READING)
    renewed = last_renewed(events, owner)
    if renewed is None:
        return unjudged(NO_RENEWAL_TIME)
    if lapse.now - renewed <= lapse.limit:
        return ClaimJudgement(
            judgement.instance, judgement.seat, judgement.clone, COUNTS, None, renewed
        )
    if lapse.in_progress is None:
        return unjudged(STATE_UNREAD, renewed)
    return ClaimJudgement(
        judgement.instance, judgement.seat, judgement.clone, VOID, LAPSED, renewed
    )


def _resolve_with_seats(
    comments: Iterable[Any],
    labels: Iterable[dict[str, Any] | str],
    assignee_login: str | None,
    holders: Mapping[str, Holder],
    lapse: Lapse | None = None,
) -> OwnershipResolution:
    """The fold in a project with a topology (ADR-041 point 7): each owner
    judged against the seats' holders, and, where ``lapse`` is given, whether
    its claim lapsed. A label names no seat, so a label owner with no comment
    marker is void."""
    events = parse_events(comments, assignee_login)
    owning = _owning_events(events)
    judgements = [judge_claim(n, owning[n], holders) for n in sorted(owning)]
    if lapse is not None:
        judgements = [judge_lapse(j, owning[j.instance], events, lapse) for j in judgements]
    judgements += [
        ClaimJudgement(n, None, None, VOID, NO_SEAT)
        for n in sorted(_label_owners(labels) - set(owning))
    ]
    owners = frozenset(j.instance for j in judgements if j.verdict == COUNTS)
    return OwnershipResolution(
        assignee=assignee_login if owners else None,
        owners=owners,
        substrate="comment" if owners else None,
        events=tuple(events),
        judgements=tuple(judgements),
        lapse=lapse,
    )


def _label_owners(labels: Iterable[dict[str, Any] | str]) -> frozenset[int]:
    """Instance numbers carried by ``instance:N`` labels (the label backend)."""
    out: set[int] = set()
    for lab in labels:
        name = lab if isinstance(lab, str) else (lab.get("name") or "")
        m = re.fullmatch(r"instance:(\d+)", name)
        if m:
            out.add(int(m.group(1)))
    return frozenset(out)


def resolve_owner(
    *,
    comments: Iterable[Any],
    labels: Iterable[dict[str, Any] | str],
    assignee_login: str | None,
    selector: str = DEFAULT_SUBSTRATE,
    holders: Mapping[str, Holder] | None = None,
    lapse: Lapse | None = None,
) -> OwnershipResolution:
    """The one seam: resolve an issue's current owner, comment-log-wins on a mix.

    Consumers (clash guard, signed listing, mirror renderer) call *this*, never a
    private comment scan. Resolution (ADR-041 §2):

      * fold the authenticated comment event log → comment-log owner set;
      * if that set is non-empty it is authoritative (``substrate='comment'``) and
        any coexisting ``instance:N`` label is treated as **residual** — the
        comment-log-wins invariant over the label→comment forward-switch union;
      * else fall back to the label owner set (``substrate='label'``), i.e. either a
        ``label``-selector repo or a comment-mode repo not yet claimed via a marker.

    ``holders`` is each seat's holder, which the caller passes in a project with
    a topology: the comment log is then the substrate, and each owner is judged
    against the holders (ADR-041 point 7). ``lapse`` is what decides whether a
    claim lapsed, which only a fold with ``holders`` judges.

    Returns an :class:`OwnershipResolution`; an empty ``owners`` means *commons*
    (unclaimed) — the DEC-035 ``start-work`` claim target and the DEC-045
    unassigned-workstream fallback.
    """
    if holders is not None:
        return _resolve_with_seats(comments, labels, assignee_login, holders, lapse)
    events = parse_events(comments, assignee_login)
    comment_owners = fold_events(events)
    label_owners = _label_owners(labels)
    # The selector picks which substrate is primary. `comment` mode (default) is
    # comment-log-wins — the label→comment forward-switch union where a lingering
    # `instance:N` label is residual (ADR-041 §2). `label` mode is the symmetric
    # case: the label is authoritative and a stray comment marker is the residual.
    if selector == "label":
        primary, primary_sub = label_owners, "label"
        secondary, secondary_sub = comment_owners, "comment"
    else:
        primary, primary_sub = comment_owners, "comment"
        secondary, secondary_sub = label_owners, "label"
    if primary:
        owners, substrate = primary, primary_sub
    elif secondary:
        owners, substrate = secondary, secondary_sub
    else:
        owners, substrate = frozenset(), None
    return OwnershipResolution(
        assignee=assignee_login if owners else None,
        owners=owners,
        substrate=substrate,
        events=tuple(events),
    )


# ---- comment-event sole-constructor (comment backend) -------------------


def ownership_event(
    *,
    event: str,
    instance: int,
    to: int | None = None,
    name: str | None = None,
    seat: str | None = None,
    seat_number: int | None = None,
    clone: str | None = None,
    act: str | None = None,
    reason: str | None = None,
) -> audit_log.Event:
    """The ownership event, as the audit-log facility records it (DEC-044).

    ``name`` is the optional DEC-045 display name, shown for a person. In a
    project with a topology, ``seat``, ``seat_number`` and ``clone`` name the
    claim's seat, its number and the clone's key, and a renewal those of the
    claim it renews; a handoff names those of the
    instance it goes to (ADR-041 point 7), and the reason it was handed, which
    no other event carries. ``act`` is the id the caller made once
    for this act, so a retry finds the comment it already posted; the facility
    makes one where none is passed. ``ValueError`` on an unknown event.
    """
    if event not in EVENTS:
        raise ValueError(f"unknown ownership event: {event!r}")
    return audit_log.event(
        event,
        instance=instance,
        to=to if event == "handoff" else None,
        reason=reason if event == "handoff" else None,
        seat=seat,
        seat_number=seat_number,
        clone=clone,
        name=name,
        id=act,
    )


def format_event_comment(*, versions: Any = None, **fields: Any) -> str:
    """Compose one ownership-event comment body, through the audit-log facility.

    The sole composer of a marker comment body: :func:`ownership_event` takes
    ``fields``, and the facility builds the stamp, the line a person reads and
    the kind's marker. ``versions`` adds DEC-052's provenance footer. The stamp
    carries the instance numbers and, in a project with a topology, the seat
    and the clone's key, never the assignee, which is the comment's author.
    """
    return audit_log.build(ownership_event(**fields), versions=versions)


def ownership_event_comment_args(
    *, issue_number: int | str, versions: Any = None, **fields: Any
) -> list[str]:
    """Construct the ``gh issue comment`` argv for an ownership event.

    The sole constructor of the ownership-event comment write (ADR-041 §3). Every
    ownership mutation — ``create-issue`` claim, ``start-work`` commons-claim,
    ``handoff-issue``, terminal release — obtains its event write only here; no
    script string-builds ``gh issue comment`` for a marker inline. The guard test
    enforces that structurally. ``fields`` are :func:`ownership_event`'s.
    """
    body = format_event_comment(versions=versions, **fields)
    return ["gh", "issue", "comment", str(issue_number), "--body", body]


# ---- label backend (label selector) -------------------------------------


def instance_label(instance: int) -> str:
    """The ``instance:N`` label name for the label backend (DEC-035 point 2)."""
    return f"instance:{instance}"


def instance_label_args(
    *, issue_number: int | str, instance: int, remove: bool = False
) -> list[str]:
    """Construct the ``gh issue edit`` add/remove argv for an ``instance:N`` label.

    The label backend's write constructor (the ``label`` selector). Kept for repos
    that opt into DEC-035's original label mechanism. A comment-mode repo calls it
    only to remove a residual label left from a label-mode past (ADR-041 §2). The
    label's creation is :func:`instance_label_create_args`.
    """
    flag = "--remove-label" if remove else "--add-label"
    return ["gh", "issue", "edit", str(issue_number), flag, instance_label(instance)]


def instance_label_create_args(*, instance: int) -> list[str]:
    """Construct the ``gh label create`` argv for an ``instance:N`` label.

    DEC-035 point 2 creates the label lazily, on its first use, so bootstrap
    stays untouched: a ``label``-mode claim whose add fails asks for this once,
    then adds again. Only a repo that selected ``label`` calls it, which is the
    adopter's word that labels are creatable there (DEC-043 point 2).
    """
    return [
        "gh",
        "label",
        "create",
        instance_label(instance),
        "--description",
        f"Owned by instance {instance} of its assignee (instance ownership)",
    ]


# ---- derived owner-mirror (description regenerator) ----------------------


def render_mirror_region(
    resolution: OwnershipResolution, *, names: dict[int, str] | None = None
) -> str:
    """Render the derived owner-mirror block from a folded resolution.

    A derived view (ADR-041 §4) — never authoritative; the comment log is its
    spine. Fenced by the do-not-edit markers so :func:`render_mirror_body` can
    full-overwrite it and validate-body (the DEC-009 derived-region class) can
    exempt it from wording/scope checks.
    """
    names = names or {}
    if not resolution.claimed:
        inner = "_Unclaimed_ — no instance currently owns this issue."
    else:
        who = ", ".join(
            f"instance {n}" + (f" ({names[n]})" if n in names else "")
            for n in sorted(resolution.owners)
        )
        tie = (
            ""
            if len(resolution.owners) == 1
            else f" (contested — instance {resolution.winner} wins)"
        )
        inner = f"**Owner:** {who}{tie} · via {resolution.substrate}-log"
    return f"{MIRROR_BEGIN}\n> [!NOTE]\n> {inner}\n{MIRROR_END}"


def render_mirror_body(body: str, region: str) -> str:
    """Full-overwrite the owner-mirror region into an issue body (never append).

    The sole constructor of the mirror region in the body (ADR-041 §3/§4). If the
    fenced region exists it is replaced wholesale (regeneration from the log heals
    any human edit / drift — the region is derived); otherwise the region is
    appended once. Returns the new body; the caller runs the ``gh issue edit
    --body`` write. A per-instance *append* is deliberately impossible here — the
    whole-body read-modify-write race DEC-043 rejected.
    """
    body = body or ""
    if _MIRROR_RE.search(body):
        return _MIRROR_RE.sub(lambda _m: region, body)
    sep = "" if body.endswith("\n\n") else ("\n" if body.endswith("\n") else "\n\n")
    return f"{body}{sep}{region}\n"


# ---- the owner summary (DEC-086, ADR-108 point 4) ---------------------------------

#: Where summaries live, as the topology records it (DEC-086 point 2). Neither
#: value is one the ownership selector takes (:data:`SUBSTRATES`), so the
#: setting is never read as the place of the ownership marker.
SUMMARY_SEAT_LABEL = "seat-label"
SUMMARY_DESCRIPTION = "description"
SUMMARY_PLACES = (SUMMARY_SEAT_LABEL, SUMMARY_DESCRIPTION)

#: The prefix the capability reserves for a seat's label, and the marker its
#: description carries. A label's name and description each fit GitHub's
#: bounds for every seat's name, which is at most 40 characters.
SEAT_LABEL_PREFIX = "seat:"
_SEAT_MARKER = "(pkit:seat={seat})"

#: How a summary reads (:func:`read_summary`).
NAMED = "named"
NO_OWNER = "none"
DOUBLED = "doubled"
UNREADABLE = "unreadable"

#: The block's stamp, on a line of its own in the description's region.
SUMMARY_PREFIX = "pkit:owner-summary"
SUMMARY_VERSION = 1
_SUMMARY_LINE = re.compile(r"<!--\s*pkit:owner-summary\b(?P<rest>.*?)-->")
_SUMMARY_STAMP = re.compile(r"\s+v=(?P<v>[0-9]{1,6})(?:\s+seat=(?P<seat>[^\s>]*))?\s*")


@dataclass(frozen=True)
class Summary:
    """What one issue's summary says (ADR-108 point 4): a seat named, none,
    doubled, with the seats it names, or unreadable, where a seat's label or a
    block names no seat of the run's topology, or a block cannot be parsed."""

    reading: str
    seats: tuple[str, ...] = ()

    @property
    def seat(self) -> str | None:
        """The seat it names, where it names one alone."""
        return self.seats[0] if self.reading == NAMED else None

    def names(self, seat: str) -> bool:
        """Whether it names ``seat``, alone or doubled."""
        return self.reading in (NAMED, DOUBLED) and seat in self.seats

    def holds(self) -> bool:
        """Whether it can hold: it names one seat, or none."""
        return self.reading in (NAMED, NO_OWNER)


def seat_label_name(seat: str) -> str:
    """The name of ``seat``'s label."""
    return f"{SEAT_LABEL_PREFIX}{seat}"


def seat_label_description(seat: str) -> str:
    """The description of ``seat``'s label, which carries the seat's marker."""
    return f"Owner summary of a pkit seat {_SEAT_MARKER.format(seat=seat)}"


def _label_fields(label: Mapping[str, Any] | str) -> tuple[str, str]:
    if isinstance(label, str):
        return label, ""
    return str(label.get("name") or ""), str(label.get("description") or "")


def seat_of_label(label: Mapping[str, Any] | str) -> str | None:
    """The seat whose label ``label`` is, or None: its name starts with the
    reserved prefix and its description carries the seat's marker. A label
    given by its name alone carries no description, so it is no seat's."""
    name, description = _label_fields(label)
    if not name.startswith(SEAT_LABEL_PREFIX):
        return None
    seat = name[len(SEAT_LABEL_PREFIX) :]
    if not seat or _SEAT_MARKER.format(seat=seat) not in description:
        return None
    return seat


def read_summary(
    *,
    labels: Iterable[Mapping[str, Any] | str],
    body: str,
    place: str,
    seats: Iterable[str],
) -> Summary:
    """The summary an issue carries, under ``place``, the setting: the one
    reader every reader of a summary calls (ADR-108 point 4). ``labels`` and
    ``body`` are the issue's, as a listing or a read of one issue gives them,
    and ``seats`` the names of the run's topology's seats. Reads no GitHub."""
    known = frozenset(seats)
    if place == SUMMARY_SEAT_LABEL:
        named = tuple(dict.fromkeys(s for s in map(seat_of_label, labels) if s is not None))
    elif place == SUMMARY_DESCRIPTION:
        found = _blocks(body)
        if any(seat is None for seat in found):
            return Summary(UNREADABLE)
        if len(found) > 1:
            return Summary(DOUBLED, tuple(s for s in found if s))
        named = tuple(s for s in found if s)
    else:
        return Summary(NO_OWNER)
    if len(named) > 1:
        return Summary(DOUBLED, named)
    if not named:
        return Summary(NO_OWNER)
    if named[0] not in known:
        return Summary(UNREADABLE, named)
    return Summary(NAMED, named)


def _blocks(body: str) -> list[str | None]:
    """Each block's seat in ``body``, in order: a seat's name, ``""`` for a
    block that names none, or None for a stamp that cannot be parsed."""
    out: list[str | None] = []
    for line in lines_outside_fences(body or ""):
        match = _SUMMARY_LINE.fullmatch(line.strip())
        if match is None:
            continue
        stamp = _SUMMARY_STAMP.fullmatch(match.group("rest"))
        if stamp is None or int(stamp.group("v")) != SUMMARY_VERSION:
            out.append(None)
        else:
            out.append(stamp.group("seat") or "")
    return out


def seat_label_args(*, issue_number: int | str, seat: str, remove: bool = False) -> list[str]:
    """Construct the ``gh issue edit`` argv that adds ``seat``'s label to an
    issue, or removes it (ADR-108 point 4): the summary's write under a seat's
    label, and the seat's label a take writes on its state issue (point 7)."""
    flag = "--remove-label" if remove else "--add-label"
    return ["gh", "issue", "edit", str(issue_number), flag, seat_label_name(seat)]


def seat_label_create_args(*, seat: str) -> list[str]:
    """Construct the ``gh label create`` argv for ``seat``'s label, with its
    marker: the setup's creation of it (DEC-086 point 4)."""
    return [
        "gh",
        "label",
        "create",
        seat_label_name(seat),
        "--description",
        seat_label_description(seat),
    ]


def summary_label_writes(
    *, issue_number: int | str, labels: Iterable[Mapping[str, Any] | str], seat: str | None
) -> list[list[str]]:
    """The writes that leave ``seat``'s label, or none where ``seat`` is None,
    as the issue's summary, from ``labels``, the issue's as its read or its
    listing's row shows them: the removal of each other seat's label first, and
    then the addition of its own, where it is not there (ADR-108 point 4). Empty
    where the labels already say so."""
    present = [s for s in map(seat_of_label, labels) if s is not None]
    writes = [
        seat_label_args(issue_number=issue_number, seat=other, remove=True)
        for other in dict.fromkeys(present)
        if other != seat
    ]
    if seat is not None and seat not in present:
        writes.append(seat_label_args(issue_number=issue_number, seat=seat))
    return writes


def summary_block(seat: str | None) -> str:
    """The block that names ``seat`` as the owner, or none, in the region that
    held the mirror (DEC-086 point 4)."""
    stamp = (
        f"<!-- {SUMMARY_PREFIX} v={SUMMARY_VERSION}" + (f" seat={seat}" if seat else "") + " -->"
    )
    said = f"**Owner:** the seat `{seat}`." if seat else "**Owner:** no seat owns this issue now."
    note = "A summary for the listings: the issue's comments decide who owns it."
    return f"{MIRROR_BEGIN}\n{stamp}\n> [!NOTE]\n> {said} {note}\n{MIRROR_END}"


def summary_body(body: str, seat: str | None) -> str:
    """``body`` with its block naming ``seat``, or none: the block's write
    (ADR-108 point 4). The block takes the place of the first region, every
    other region and every stray stamp leaves, so one block is left where two
    were, and a body with no region gains one at its end, save that a body with
    neither a region nor a stamp names no owner already, and is left as it is
    by a clear. The caller writes the result only where it differs."""
    body = body or ""
    block = summary_block(seat)
    token = "\x00pkit-owner-summary\x00"
    placed = False

    def first(_match: re.Match[str]) -> str:
        nonlocal placed
        if placed:
            return ""
        placed = True
        return token

    rest = _MIRROR_RE.sub(first, body)
    lines = rest.split("\n")
    kept = [line for line in lines if _SUMMARY_LINE.fullmatch(line.strip()) is None]
    rest = "\n".join(kept)
    if placed:
        return rest.replace(token, block)
    if seat is None and len(kept) == len(lines):
        return body
    sep = "" if not rest or rest.endswith("\n\n") else ("\n" if rest.endswith("\n") else "\n\n")
    return f"{rest}{sep}{block}\n"


#: A region with the blank lines around it, which its clear closes up.
_REGION_AROUND = re.compile(r"\n*" + _MIRROR_RE.pattern + r"\n*", re.DOTALL)


def summary_body_cleared(body: str) -> str:
    """``body`` with no region and no block: the clear of the description
    where owner summaries live on the seats' labels, under which the region
    holds nothing (ADR-108 point 4, DEC-095 point 2). Each region, a mirror's
    among them, and each stray stamp leave, and the blank lines around a
    region close up. The caller writes the result only where it differs."""
    body = body or ""
    rest = _REGION_AROUND.sub("\n\n", body)
    lines = rest.split("\n")
    kept = [line for line in lines if _SUMMARY_LINE.fullmatch(line.strip()) is None]
    if rest == body and len(kept) == len(lines):
        return body
    cleared = "\n".join(kept).strip("\n")
    return f"{cleared}\n" if cleared else ""


# ---- selector resolution ------------------------------------------------


def resolve_substrate(settings: dict[str, Any] | None) -> str:
    """Resolve the active ownership substrate (DEC-043 point 2), default ``comment``.

    ``settings`` is the adopter's parsed ``instance-ownership.yaml`` — this marker's
    own schema home, **not** ``substrate-map.yaml`` (whose mere presence would
    degrade unlisted axes under DEC-036 emergent activation) — or ``None`` / ``{}``
    when the file is absent. Absent ⇒ the safe default ``comment`` (works on
    label-locked repos); ``label`` is the explicit opt-in, valid only where labels
    are creatable (a precondition bootstrap establishes — not re-derived here). An
    unrecognised value falls back to the safe default.
    """
    if not settings:
        return DEFAULT_SUBSTRATE
    sub = settings.get("substrate")
    return sub if sub in SUBSTRATES else DEFAULT_SUBSTRATE


def gh_call(args: list[str], config: dict[str, Any]) -> Any:
    """Execute a constructed ownership write through the gh helper (DEC-023)."""
    if gh_run is not None:
        return gh_run(args, config, check=False)
    import subprocess

    return subprocess.run(args, capture_output=True, text=True, check=False)
