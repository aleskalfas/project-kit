"""The state-issue seam: every read and write of a state issue (DEC-058, ADR-071).

[project-management:DEC-058-state-issues] keeps a piece of shared state that
changes while agents work in a **state issue**: an issue outside the work
hierarchy, whose comments log each change and whose description shows the
current state. [pkit:ADR-071] makes this module the one place that reads and
writes one. No other code reads a state issue's log, builds its marker or writes
its description. It sits beside the ownership seam (``_lib/instance_ownership``,
[pkit:ADR-041]), and neither calls the other. The two share the reader of a
comment log (``_lib/comment_log``) and the audit-log facility's builder and
parser (``_lib/audit_log``), and each keeps a fold of its own.

The marker
----------
A hidden stamp on a line of its own, ``<!-- pkit:state-issue v=1 kind=<kind>
key=<key> -->``, says that an issue is a state issue, of which kind of state and
for which key. Its values are encoded as a stamp's are, so a key may hold any
text. It sits in the first comment and in the description, outside the region
the seam rewrites. The comment's marker decides what a read accepts, and the
description's is the one a listing sees. :func:`read_marker` is the one function
that parses it, and every read of issues tells a state issue by it (ADR-071
point 6). It reads no GitHub.

Reads
-----
:func:`read` finds a state issue by its number. It reads the description and
the whole log, and accepts the issue where the earliest marker comment from an
author who may write names the kind and key. It counts each event comment for
that key whose author may write, and folds them (:func:`fold`): the first claim
on a free state holds, another clone's claim on a held state is void, and stays
void after a release. The fold names the holder's take too: the id of the
comment whose claim made it the holder, which a caller passes on to judge a
claim made elsewhere against it. Beside the holder, it names the session the
holder last recorded as the one that runs a seat's loop, which the release
clears (DEC-081 point 4, DEC-084 point 1). A seat's pace is folded apart from its
holder, by ``_lib/pace`` (DEC-082 point 6): the fold gives the settings that
stand, a release clears none, and the caller, which reads the topology, passes
the seat's directing seat to ``Settings.counting`` for those that count. A read that
finds the description's marker gone restores it, the one write a read makes.
:func:`list_open` asks the one read of issues (``_lib/issue_list``) for the
state issues it left out of a listing of open issues, and :func:`find` reads, in
number order, those whose description's marker names the key. The issue GitHub
numbered first holds the state.

The region's machine line
-------------------------
The region of the description carries a hidden line, which names the holder's
account, the clone's key and the id of its take, or says the state is free
([pkit:ADR-108] point 7). :func:`read_region` is its one reader, and
:func:`region_holders` gives each key's holder from the state rows a listing
gave apart, which its caller hands over unread, or unknown where a row is
missing. The pool and the listing of seats read it as a hint, which the take's
check confirms: every check of a seat folds its state issue's log.

Who may write is the caller's to pass (:class:`Writers`): the members, where the
membership gate is closed, or anyone GitHub records as having write access or
more, where it is open. A :class:`StateRun` asks GitHub once for each author in
a run and keeps the answer. A definite answer of less access, or an author
GitHub no longer has, counts as one who may not write. A call that fails makes
the read incomplete, since dropping a claim could free a held state.

Writes
------
Each change is one comment, built by the audit-log facility and wearing DEC-052's
frame. A claim is a read, the claim's comment and a read again that finds who
holds the state, and the claimant writes nothing more. A release frees the state
its clone holds. A release by force frees whatever holds when it lands, and the
caller checks who may release by force. A session's record is written only by
the clone that holds the state, and only where the record does not already hold
that session; whether a session may replace another is the caller's to judge
(DEC-084 point 3). A pace's setting or clear is one event, whoever holds the seat;
who may write it, and what value, is the caller's to check (DEC-082 point 6).
After each event the seam rewrites the description's region whole, from the fold
of its next read, through the provenance seam ([pkit:ADR-037]). A write to a
closed state issue reopens it first. Where the topology records that owner
summaries live on a seat's label, a take writes the seat's label on its state
issue (:func:`write_label`),
built by the ownership seam's constructor, which the caller passes (ADR-108
points 7 and 8). :func:`create` makes a new one: a title, the description, a lock of its
conversation to collaborators, then the marker's comment and the filing comment.
:func:`finish` completes a creation left half done, where an author who may write
opened the issue, and adopts no issue that one who may not write opened. The lock
and that check narrow who can write on a state issue, and neither makes it a
security boundary (DEC-058 point 5).

What it never reads
-------------------
GitHub's search index, the description as the state, a state issue's labels,
type, parent, assignee, milestone or board fields, GitHub's association of an
author, a time, an issue of work, the topology, any configuration and the
clone's runtime file, or a process. The caller passes the number, the kind and
key, who may write, the clone's key and place, a session it records, and the
versions the provenance footer names.

Failure-posture neutral: every read and write reports its outcome, and the
caller decides what it means (ADR-071 point 9). A state issue is never an input
to a gate, a move of the lifecycle or the cascade.
"""

from __future__ import annotations

import contextlib
import json
import re
import tempfile
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any
from urllib.parse import unquote

try:
    from _lib import account_kind, audit_log, comment_log, pace, provenance
    from _lib.body_rules import lines_outside_fences
except ImportError:  # pragma: no cover - a test that puts `_lib` itself on the path
    import account_kind  # type: ignore[no-redef]
    import audit_log  # type: ignore[no-redef]
    import comment_log  # type: ignore[no-redef]
    import pace  # type: ignore[no-redef]
    import provenance  # type: ignore[no-redef]
    from body_rules import lines_outside_fences  # type: ignore[no-redef]

#: The marker's signature and its version.
MARKER_PREFIX = "pkit:state-issue"
MARKER_VERSION = 1

#: The region of the description the seam rewrites whole.
VIEW_BEGIN = "<!-- pkit:state-view:begin -->"
VIEW_END = "<!-- pkit:state-view:end -->"

#: The kind of the marker's comment in DEC-052's roster.
MARKER_COMMENT_KIND = "state-marker"

#: The event types of a state issue, the audit-log facility's. A session's
#: event records the session that runs a seat's loop (DEC-081 point 4, DEC-084
#: point 1), and a pace's events set and clear a seat's pace (DEC-082 point 6).
CLAIM = "state-claim"
RELEASE = "state-release"
FORCE_RELEASE = "state-force-release"
SESSION = "state-session"
PACE = "state-pace"
PACE_CLEAR = "state-pace-clear"
EVENTS = (CLAIM, RELEASE, FORCE_RELEASE, SESSION, PACE, PACE_CLEAR)

#: Access levels GitHub records that count as write access or more.
WRITE_LEVELS = frozenset({"admin", "maintain", "write"})

# Outcomes of a read.
READ = "read"
INCOMPLETE = "incomplete"
NO_STATE_ISSUE = "no-state-issue"
FAILED = "failed"

# Outcomes of a write.
WROTE = "wrote"
ALREADY = "already"
UNCHANGED = "unchanged"
REBUILT = "rebuilt"

# Outcomes of a claim, a release and a creation.
CLAIMED = "claimed"
HELD = "held"
HELD_ELSEWHERE = "held-elsewhere"
LOST = "lost"
RELEASED = "released"
NOTHING = "nothing"
NOT_HOLDER = "not-holder"
CREATED = "created"
FINISHED = "finished"
RECORDED = "recorded"
UNCOUNTED = "uncounted"

_KIND = re.compile(r"[a-z][a-z0-9-]*")
_MARKER = re.compile(r"<!--\s*pkit:state-issue((?:\s+[^\s>]+)*)\s*-->")
_ISSUE_URL = re.compile(r"/issues/([0-9]{1,9})\s*$")
# A version is ASCII digits of bounded length, so no marker a hand writes can
# make the reader fail on it.
_NUMBER = re.compile(r"[0-9]{1,6}")

#: A ``gh`` runner: takes the argv, returns what ``subprocess.run`` returns.
Gh = Callable[[list[str]], Any]


# ---- the marker (ADR-071 point 6) ---------------------------------------------


@dataclass(frozen=True)
class Marker:
    """What a state issue's marker names. ``kind`` or ``key`` is empty, and
    ``version`` 0, where a marker carries none."""

    kind: str
    key: str
    version: int

    def names(self, kind: str, key: str) -> bool:
        """Whether this marker is this version's, for ``kind`` and ``key``,
        matched exactly, case included."""
        return self.version == MARKER_VERSION and self.kind == kind and self.key == key


def marker_line(kind: str, key: str) -> str:
    """The marker of the state issue that holds the ``kind`` of state ``key``."""
    if not _KIND.fullmatch(kind):
        raise ValueError(f"a kind of state is lowercase words joined by hyphens: {kind!r}")
    if not key:
        raise ValueError("a state issue's key is not empty")
    return f"<!-- {MARKER_PREFIX} v={MARKER_VERSION} kind={kind} key={audit_log.encode(key)} -->"


def read_marker(text: str) -> Marker | None:
    """The marker in ``text``, a description or a comment, or None.

    A marker counts on a line of its own, outside a fenced code block, so an
    issue of work that quotes one stays an issue of work. A marker of any
    version counts as one, whatever it names, so a later version of the stamp
    still keeps a state issue out of the listings of work.
    """
    for line in lines_outside_fences(text or ""):
        match = _MARKER.fullmatch(line.strip())
        if not match:
            continue
        attrs: dict[str, str] = {}
        for token in match.group(1).split():
            name, sep, value = token.partition("=")
            if sep and name not in attrs:
                attrs[name] = unquote(value)
        version = attrs.get("v", "")
        return Marker(
            kind=attrs.get("kind", ""),
            key=attrs.get("key", ""),
            version=int(version) if _NUMBER.fullmatch(version) else 0,
        )
    return None


def is_state_issue(text: str) -> bool:
    """Whether ``text``, an issue's description, marks its issue a state issue."""
    return read_marker(text) is not None


# ---- who may write, and one run ------------------------------------------------


@dataclass(frozen=True)
class Writers:
    """Who may write on a state issue, as the caller passes it (ADR-071 point 3).

    Where the membership gate is closed, the members' logins; where it is open,
    anyone GitHub records as having write access or more. The caller says which,
    so the seam never infers the gate's mode.
    """

    gate_open: bool
    logins: frozenset[str] = frozenset()

    @classmethod
    def closed(cls, logins: Iterable[str]) -> Writers:
        return cls(gate_open=False, logins=frozenset(str(x) for x in logins if x))

    @classmethod
    def open(cls) -> Writers:
        return cls(gate_open=True)


class StateRun:
    """One run of one command, from its start to its exit (ADR-071 point 8).

    It holds the ``gh`` runner, who may write, and the versions the provenance
    footer names. It keeps each author's judged access for the run, and nothing
    outlives it.
    """

    def __init__(self, gh: Gh, writers: Writers, versions: Any) -> None:
        self.gh = gh
        self.writers = writers
        self.versions = versions
        self._judged: dict[str, bool] = {}

    def may_write(self, login: str | None) -> tuple[bool | None, str | None]:
        """Whether ``login`` may write: ``(answer, None)``, or ``(None, cause)``
        when the call that would tell failed."""
        if not login:
            return False, None
        if not self.writers.gate_open:
            return login in self.writers.logins, None
        if login in self._judged:
            return self._judged[login], None
        try:
            proc = self.gh(permission_args(login))
        except FileNotFoundError:
            return None, "`gh` is not on PATH"
        if getattr(proc, "returncode", 1) != 0:
            if "HTTP 404" in str(getattr(proc, "stderr", "") or ""):
                self._judged[login] = False
                return False, None
            return None, f"the access of {login} could not be read: {comment_log.said(proc)}"
        try:
            data = json.loads(getattr(proc, "stdout", "") or "")
        except (TypeError, ValueError):
            data = None
        if not isinstance(data, dict) or not (data.get("permission") or data.get("role_name")):
            return None, f"GitHub gave no access level for {login}"
        answer = data.get("permission") in WRITE_LEVELS or data.get("role_name") in WRITE_LEVELS
        self._judged[login] = answer
        return answer, None


def permission_args(login: str) -> list[str]:
    """The ``gh api`` call that reads ``login``'s access to the repository."""
    return ["gh", "api", f"repos/{{owner}}/{{repo}}/collaborators/{login}/permission"]


# ---- the fold (ADR-071 point 4) -------------------------------------------------


@dataclass(frozen=True)
class Holder:
    """The clone that holds the state: the claim's author, the clone's key and
    the place the claim named."""

    account: str
    clone: str
    place: str

    def is_clone(self, account: str, clone: str) -> bool:
        return self.account == account and self.clone == clone


@dataclass(frozen=True)
class Session:
    """The session that runs a seat's loop, as its event records it (DEC-081
    point 4, DEC-084 point 1): the name the harness puts on its messages, the
    machine it runs on, its messaging address in the form the adapter's
    declaration gives, and its process, by the name the backbone gives it, which
    this seam stores and passes whole ([pkit:ADR-103] point 2). The address and
    the process are None where the session recorded none. No folder."""

    name: str
    machine: str
    address: str | None = None
    process: str | None = None


@dataclass(frozen=True)
class StateEvent:
    """One counted event of a state issue's log. ``void`` marks one that
    changed nothing. ``session`` is the session a session's event records, and
    ``pace_act`` what a pace's event sets or clears."""

    comment_id: int
    author: str
    type: str
    clone: str
    place: str
    reason: str | None = None
    act: str | None = None
    void: bool = False
    session: Session | None = None
    pace_act: pace.Act | None = None


@dataclass(frozen=True)
class Fold:
    """The state the counted events give: who holds it, or free, and the
    events, the void ones marked, for a person to read.

    ``take`` is the id of the comment whose claim made the holder hold the
    state, its current take, or None where the state is free. A caller orders
    another issue's comment against it by GitHub's ids (#2182). ``session`` is
    the session the holder last recorded, or None where it recorded none since
    its take. ``pace_settings`` are the settings of a seat's pace that
    stand, whoever holds the seat (DEC-082 point 6)."""

    holder: Holder | None
    events: tuple[StateEvent, ...] = ()
    take: int | None = None
    session: Session | None = None
    pace_settings: pace.Settings = field(default_factory=pace.Settings)

    @property
    def free(self) -> bool:
        return self.holder is None


def fold(events: Iterable[StateEvent]) -> Fold:
    """Fold counted events, in their order, to who holds the state.

    A claim on a free state makes its claimant the holder. A claim by the
    holder's account and key changes nothing, and any other claim on a held
    state is void. A release frees the state where it names the holder's account
    and key, and any other is void. A release by force frees whatever holds when
    it lands. The claim that makes a holder is its take, and a claim by the same
    clone after a release is a new take. A session's event counts only from the
    holder's account and key, under its claim, and the latest one counted is the
    holder's session, which a release clears (DEC-081 point 4). A pace's event
    changes the settings alone, whoever holds the seat, and no release clears
    one (DEC-082 point 6). The fold takes no time.
    """
    holder: Holder | None = None
    take: int | None = None
    session: Session | None = None
    settings = pace.Settings()
    out: list[StateEvent] = []
    for ev in events:
        void = False
        if ev.type == CLAIM:
            if holder is None:
                holder, take = Holder(ev.author, ev.clone, ev.place), ev.comment_id
            elif not holder.is_clone(ev.author, ev.clone):
                void = True
        elif ev.type == RELEASE:
            if holder is not None and holder.is_clone(ev.author, ev.clone):
                holder, take, session = None, None, None
            else:
                void = True
        elif ev.type == FORCE_RELEASE:
            if holder is not None:
                holder, take, session = None, None, None
            else:
                void = True
        elif ev.type == SESSION:
            if holder is not None and holder.is_clone(ev.author, ev.clone) and ev.session:
                session = ev.session
            else:
                void = True
        elif ev.type in (PACE, PACE_CLEAR):
            before = settings
            settings = settings.after(ev.pace_act) if ev.pace_act is not None else settings
            void = settings == before
        else:
            continue
        out.append(replace(ev, void=void))
    return Fold(holder, tuple(out), take, session, settings)


# ---- reads (ADR-071 points 2 and 3) ---------------------------------------------


@dataclass(frozen=True)
class StateRead:
    """What one read of a state issue found.

    ``outcome`` is READ, INCOMPLETE (with ``cause``), NO_STATE_ISSUE or FAILED.
    On READ, ``fold`` is the state, ``open`` whether the issue is open and
    ``description`` its body as read. ``restored`` is the outcome of restoring a
    missing marker to the description, where the read did. ``acts`` holds the id
    of every act the log records, for a retry to find its own.
    """

    outcome: str
    number: int
    kind: str
    key: str
    fold: Fold | None = None
    open: bool | None = None
    description: str = ""
    cause: str | None = None
    restored: str | None = None
    acts: frozenset[str] = frozenset()


def read(number: int, kind: str, key: str, run: StateRun) -> StateRead:
    """Read the state issue ``number`` for the ``kind`` of state ``key``."""
    issue, cause = _view(number, run)
    if issue is None:
        return StateRead(FAILED, number, kind, key, cause=cause)
    log = comment_log.read_log(number, run.gh)
    if not log.complete:
        return StateRead(INCOMPLETE, number, kind, key, cause=log.cause)
    accepted, cause = _accepts(log.comments, kind, key, run)
    if cause is not None:
        return StateRead(INCOMPLETE, number, kind, key, cause=cause)
    if not accepted:
        return StateRead(
            NO_STATE_ISSUE,
            number,
            kind,
            key,
            cause=f"#{number} is no state issue for the {kind} {key!r}",
        )
    events, cause = _counted(log.comments, key, run)
    if cause is not None:
        return StateRead(INCOMPLETE, number, kind, key, cause=cause)
    folded = fold(events)
    body = str(issue.get("body") or "")
    restored = None
    marker = read_marker(body)
    if marker is None or not marker.names(kind, key):
        restored = _write_description(number, description(kind, key, folded, run.versions), run)
    acts = frozenset(
        ev.act
        for ev in (audit_log.parse(c.body) for c in log.comments)
        if ev is not None and ev.act
    )
    return StateRead(
        READ,
        number,
        kind,
        key,
        fold=folded,
        open=str(issue.get("state") or "").upper() == "OPEN",
        description=body,
        restored=restored.outcome if restored is not None else None,
        acts=acts,
    )


def _accepts(
    comments: Iterable[comment_log.LogComment], kind: str, key: str, run: StateRun
) -> tuple[bool, str | None]:
    """Whether the earliest marker comment from an author who may write names
    ``kind`` and ``key``; or the cause where an author could not be judged."""
    for comment in comments:
        marker = read_marker(comment.body)
        if marker is None:
            continue
        may, cause = run.may_write(comment.author)
        if cause is not None:
            return False, cause
        if may:
            return marker.names(kind, key), None
    return False, None


def _counted(
    comments: Iterable[comment_log.LogComment], key: str, run: StateRun
) -> tuple[list[StateEvent], str | None]:
    """The events for ``key`` whose author may write, in the log's order."""
    out: list[StateEvent] = []
    for comment in comments:
        ev = audit_log.parse(comment.body)
        if ev is None or ev.type not in EVENTS or ev.get("key") != key:
            continue
        may, cause = run.may_write(comment.author)
        if cause is not None:
            return [], cause
        if not may:
            continue
        act, cause = _pace_of(ev, comment) if ev.type in (PACE, PACE_CLEAR) else (None, None)
        if cause is not None:
            return [], cause
        out.append(
            StateEvent(
                comment_id=comment.id,
                author=str(comment.author),
                type=ev.type,
                clone=ev.get("clone") or "",
                place=ev.get("place") or "",
                reason=ev.get("reason"),
                act=ev.act,
                session=_session_of(ev) if ev.type == SESSION else None,
                pace_act=act,
            )
        )
    return out, None


def _pace_of(
    ev: audit_log.Event, comment: comment_log.LogComment
) -> tuple[pace.Act | None, str | None]:
    """What a pace's event sets or clears, or, last, the cause that leaves the read
    incomplete: an act as a person's whose author is of a kind unknown, since
    whether it counts cannot be told, and dropping it could raise a pace a person
    lowered (DEC-083 point 1, ADR-071 point 3)."""
    setter = ev.get("setter") or ""
    kind = account_kind.of_record(comment.author, comment.author_type)
    if setter == pace.PERSON and kind is None:
        return None, (
            f"the account {comment.author}, which set or cleared a pace as a person, is of a kind "
            f"unknown, so a person deletes its comment {comment.id}"
        )
    return (
        pace.Act(
            setter=setter,
            value=(ev.get("value") or "") if ev.type == PACE else None,
            whose=ev.get("whose") if ev.type == PACE_CLEAR else None,
            seat=ev.get("seat"),
            clone=ev.get("clone"),
            by_user=kind == account_kind.USER,
        ),
        None,
    )


def _session_of(ev: audit_log.Event) -> Session | None:
    """The session a session's event records, or None where it names no name or
    no machine."""
    name, machine = ev.get("name"), ev.get("machine")
    if not name or not machine:
        return None
    return Session(
        name=name,
        machine=machine,
        address=ev.get("address") or None,
        process=ev.get("process") or None,
    )


@dataclass(frozen=True)
class Found:
    """What :func:`find` found for one kind and key.

    ``read`` is the state issue that holds the state, the one GitHub numbered
    first. ``duplicates`` are later state issues for the same key, and
    ``half_done`` the issues whose description is marked with no marker comment,
    a creation left half done.
    """

    outcome: str
    read: StateRead | None = None
    duplicates: tuple[int, ...] = ()
    half_done: tuple[int, ...] = ()
    cause: str | None = None


#: How many open issues one listing of state issues reads.
OPEN_LIMIT = 1000


@dataclass(frozen=True)
class Listed:
    """The open state issues the one read of issues left out of its listing.

    ``rows`` is None where the listing failed, and ``cause`` says why.
    ``cut`` says that the listing reached its limit, so a state issue past it
    was not read."""

    rows: tuple[dict[str, Any], ...] | None
    cause: str | None = None
    cut: bool = False


def list_open(run: StateRun, *, limit: int = OPEN_LIMIT) -> Listed:
    """Ask the one read of issues for the state issues among the open ones
    (ADR-071 point 2), never GitHub's search, whose results lag."""
    try:
        from _lib import issue_list
    except ImportError:  # pragma: no cover - a test that puts `_lib` itself on the path
        import issue_list  # type: ignore[no-redef]

    def gh_call(argv: list[str], _config: Any, **_kwargs: Any) -> Any:
        return run.gh(argv)

    try:
        listing = issue_list.list_issues(
            {}, ["--state", "open", "--limit", str(limit)], fields="number", gh_call=gh_call
        )
    except FileNotFoundError:
        return Listed(None, "`gh` is not on PATH")
    if listing.rows is None:
        said = listing.stderr.strip().splitlines()
        return Listed(
            None, f"the open issues could not be listed: {said[-1] if said else 'no list'}"
        )
    rows = tuple(row for row in listing.state_rows if isinstance(row, dict))
    return Listed(rows, cut=listing.returned >= limit)


def find(kind: str, key: str, rows: Iterable[dict[str, Any]], run: StateRun) -> Found:
    """Find the state issue for ``kind`` and ``key`` among ``rows``.

    ``rows`` are the state issues the one read of issues left out of a listing
    of open issues (:func:`list_open`, ``IssueListing.state_rows``), each with
    its ``number`` and ``body``. Those whose description's marker names the kind
    and key are read by number, lowest first. A caller that claims lists again
    before it claims, and again when it reads after claiming, and writes only to
    the first (DEC-058 point 2).
    """
    numbers = sorted(
        int(row["number"])
        for row in rows
        if isinstance(row, dict)
        and isinstance(row.get("number"), int)
        and (read_marker(str(row.get("body") or "")) or Marker("", "", 0)).names(kind, key)
    )
    first: StateRead | None = None
    duplicates: list[int] = []
    half_done: list[int] = []
    for number in numbers:
        found = read(number, kind, key, run)
        if found.outcome in (INCOMPLETE, FAILED) and first is None:
            return Found(found.outcome, cause=found.cause)
        if found.outcome == NO_STATE_ISSUE:
            half_done.append(number)
        elif found.outcome == READ:
            if first is None:
                first = found
            else:
                duplicates.append(number)
    if first is None:
        return Found(NO_STATE_ISSUE, half_done=tuple(half_done))
    return Found(READ, read=first, duplicates=tuple(duplicates), half_done=tuple(half_done))


def _view(number: int, run: StateRun) -> tuple[dict | None, str | None]:
    """The issue's description and whether it is open: one call."""
    try:
        proc = run.gh(["gh", "issue", "view", str(number), "--json", "number,state,body"])
    except FileNotFoundError:
        return None, "`gh` is not on PATH"
    if getattr(proc, "returncode", 1) != 0:
        return None, f"#{number} could not be read: {comment_log.said(proc)}"
    try:
        data = json.loads(getattr(proc, "stdout", "") or "")
    except (TypeError, ValueError):
        return None, f"#{number} read as no JSON"
    if not isinstance(data, dict):
        return None, f"#{number} read as no JSON object"
    return data, None


# ---- the description (ADR-071 point 5) ------------------------------------------


#: The region's machine line, which names the holder and its take, or says the
#: state is free, for the code (ADR-108 point 7). The text around it is for a
#: person, and its wording may change.
HOLDER_PREFIX = "pkit:state-holder"
HOLDER_VERSION = 1
_HOLDER_LINE = re.compile(r"<!--\s*pkit:state-holder((?:\s+[^\s>]+)*)\s*-->")

#: What a region says of its holder (:func:`read_region`).
REGION_HELD = "held"
REGION_FREE = "free"
REGION_UNKNOWN = "unknown"


def holder_line(folded: Fold) -> str:
    """The region's machine line for ``folded``: the holder's account, the
    clone's key and the id of its take, or free."""
    holder = folded.holder
    if holder is None:
        return f"<!-- {HOLDER_PREFIX} v={HOLDER_VERSION} state=free -->"
    take = "" if folded.take is None else f" take={folded.take}"
    return (
        f"<!-- {HOLDER_PREFIX} v={HOLDER_VERSION} state=held"
        f" account={audit_log.encode(holder.account)} clone={audit_log.encode(holder.clone)}"
        f"{take} -->"
    )


@dataclass(frozen=True)
class RegionHolder:
    """A state's holder as its region's machine line gives it (ADR-108 point
    7): held, with the account, the clone's key and the take; free; or unknown,
    where the region holds no line the reader can read. A hint, never a check:
    every check of a seat folds its state issue's log."""

    state: str
    account: str | None = None
    clone: str | None = None
    take: int | None = None


def read_region(description: str) -> RegionHolder:
    """The holder the machine line of ``description``'s region names, the one
    reader of it. Reads no GitHub."""
    text = description or ""
    begin, end = text.find(VIEW_BEGIN), text.find(VIEW_END)
    if begin < 0 or end < begin:
        return RegionHolder(REGION_UNKNOWN)
    found: RegionHolder | None = None
    for line in text[begin + len(VIEW_BEGIN) : end].split("\n"):
        match = _HOLDER_LINE.fullmatch(line.strip())
        if match is None:
            continue
        if found is not None:
            return RegionHolder(REGION_UNKNOWN)
        found = _region_holder(match.group(1))
    return found if found is not None else RegionHolder(REGION_UNKNOWN)


def _region_holder(raw: str) -> RegionHolder:
    attrs: dict[str, str] = {}
    for token in raw.split():
        name, sep, value = token.partition("=")
        if not sep or name in attrs:
            return RegionHolder(REGION_UNKNOWN)
        attrs[name] = unquote(value)
    if attrs.get("v") != str(HOLDER_VERSION):
        return RegionHolder(REGION_UNKNOWN)
    if attrs.get("state") == REGION_FREE:
        return RegionHolder(REGION_FREE)
    take = attrs.get("take", "")
    if attrs.get("state") != REGION_HELD or not attrs.get("account") or not attrs.get("clone"):
        return RegionHolder(REGION_UNKNOWN)
    return RegionHolder(
        REGION_HELD,
        attrs["account"],
        attrs["clone"],
        int(take) if re.fullmatch(r"[0-9]{1,15}", take) else None,
    )


def region_holders(
    rows: Iterable[Any], kind: str, numbers: Mapping[str, int]
) -> dict[str, RegionHolder]:
    """Each key's holder as its state issue's region shows it, from ``rows``,
    the state rows a listing of open issues gave apart (``state_rows``), handed
    over unread, and ``numbers``, each key's state-issue number as the caller
    read it (ADR-108 point 7). Unknown where the key's row is missing, as for a
    state issue a person closed, or its description's marker names another
    state. Reads no GitHub."""
    by_number = {
        row["number"]: str(row.get("body") or "")
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("number"), int)
    }
    out: dict[str, RegionHolder] = {}
    for key, number in numbers.items():
        body = by_number.get(number)
        marker = read_marker(body) if body is not None else None
        if body is None or marker is None or not marker.names(kind, key):
            out[key] = RegionHolder(REGION_UNKNOWN)
        else:
            out[key] = read_region(body)
    return out


def view_text(kind: str, key: str, folded: Fold) -> str:
    """The region of the description: the state the comments give, for a
    person, and the machine line that names its holder, for the code."""
    lines = [
        holder_line(folded),
        "> [!NOTE]",
        f"> This issue holds the state of the {kind} {_code(key)}. Its comments are the"
        " record, and this part shows the state they give.",
        ">",
    ]
    holder = folded.holder
    if holder is None:
        lines.append("> **Free.**")
    else:
        lines.append(
            f"> **Held** by the account {_code(holder.account)}, clone"
            f" {_code(holder.clone)}, at {audit_log.one_line(holder.place) or 'an unnamed place'}."
        )
        session = folded.session
        if session is not None:
            lines += [
                ">",
                f"> Its loop runs in the session {_code(session.name)} on"
                f" {_code(session.machine)}.",
            ]
    lines += _pace_lines(folded.pace_settings)
    return "\n".join(lines)


def _pace_lines(settings: pace.Settings) -> list[str]:
    """The settings of a seat's pace that stand, one to a line of the region."""
    lines: list[str] = []
    if settings.person is not None:
        lines += [">", f"> **Pace:** {_code(settings.person.pace.written)}, set by a person."]
    for setting in settings.seats:
        lines += [
            ">",
            f"> **Pace:** {_code(setting.pace.written)}, set by the seat"
            f" {_code(setting.seat or '')}, which counts while the topology has that seat direct"
            " this one.",
        ]
    return lines


def description(kind: str, key: str, folded: Fold, versions: Any) -> str:
    """The whole description: the marker, the region and the provenance footer."""
    head = "\n".join(
        [marker_line(kind, key), "", VIEW_BEGIN, view_text(kind, key, folded), VIEW_END]
    )
    return provenance.stamp(head, versions)


def rewrite_view(after: StateRead, run: StateRun, *, previous: Fold | None = None) -> str:
    """Rewrite the region whole from the fold of ``after``, a read that followed
    an event, and say what the write did.

    UNCHANGED where the description already shows that state, REBUILT where a
    hand had changed it from what ``previous``, the fold before the event,
    showed, WROTE otherwise, or FAILED. The region is a view, so a failed write
    loses nothing.
    """
    if after.outcome != READ or after.fold is None:
        return FAILED
    if after.restored == WROTE:
        return UNCHANGED
    new = description(after.kind, after.key, after.fold, run.versions)
    current = after.description
    if provenance.strip_footer(current) == provenance.strip_footer(new):
        return UNCHANGED
    hand = previous is not None and provenance.strip_footer(current) != provenance.strip_footer(
        description(after.kind, after.key, previous, run.versions)
    )
    written = _write_description(after.number, new, run)
    if written.outcome != WROTE:
        return FAILED
    return REBUILT if hand else WROTE


# ---- writes (ADR-071 point 5) ---------------------------------------------------


@dataclass(frozen=True)
class Write:
    """What one write did: WROTE, ALREADY (the act had landed) or FAILED."""

    outcome: str
    cause: str | None = None


@dataclass(frozen=True)
class Clone:
    """The clone that writes: its account, its key and where it lies, in words a
    person reads, such as its machine and folder (DEC-058 point 5)."""

    account: str
    key: str
    place: str


@dataclass(frozen=True)
class Outcome:
    """What a claim, a release or a creation did.

    ``holder`` holds the state once the step is over, as its last read found;
    ``freed`` is the holder a release freed. ``view`` is the outcome of the
    region's rewrite, and ``read`` the last read.
    """

    outcome: str
    number: int | None
    holder: Holder | None = None
    freed: Holder | None = None
    cause: str | None = None
    view: str | None = None
    read: StateRead | None = None


def comment_args(number: int, body: str) -> list[str]:
    """The ``gh`` call that posts one comment on a state issue."""
    return ["gh", "issue", "comment", str(number), "--body", body]


def description_args(number: int, path: str) -> list[str]:
    """The ``gh`` call that writes a state issue's description from a file."""
    return ["gh", "issue", "edit", str(number), "--body-file", path]


def create_args(title: str, path: str) -> list[str]:
    """The ``gh`` call that creates a state issue: a title and a description,
    and no type, parent, label, assignee or milestone."""
    return ["gh", "issue", "create", "--title", title, "--body-file", path]


def lock_args(number: int) -> list[str]:
    """The ``gh`` call that locks a state issue's conversation, so GitHub lets
    fewer accounts comment on it, such as those with write access."""
    return ["gh", "issue", "lock", str(number)]


def issue_args(number: int) -> list[str]:
    """The ``gh api`` call that reads who opened an issue and whether its
    conversation is locked. It gives the opener's login in the form the comment
    log gives each author's."""
    return ["gh", "api", f"repos/{{owner}}/{{repo}}/issues/{int(number)}"]


def reopen_args(number: int) -> list[str]:
    return ["gh", "issue", "reopen", str(number)]


def close_args(number: int) -> list[str]:
    return ["gh", "issue", "close", str(number)]


def marker_comment(kind: str, key: str, versions: Any) -> str:
    """The marker's comment, posted first on a new state issue."""
    return "\n".join(
        [
            f"📌 {MARKER_COMMENT_KIND} — this issue holds the {kind} {_code(key)}",
            "",
            marker_line(kind, key),
            audit_log.kind_marker(MARKER_COMMENT_KIND),
            "",
            provenance.render_comment_footer(versions),
        ]
    )


def post_event(
    number: int, ev: audit_log.Event, run: StateRun, *, after_failure: bool = False
) -> Write:
    """Post one event's comment on the state issue ``number``.

    Always posted, whatever the audit projection says (ADR-071 point 5). A retry
    after a failed post passes ``after_failure``: the log is read first, and
    nothing is posted where the act had landed (DEC-044 point 2).
    """
    if ev.type not in EVENTS:
        raise ValueError(f"not a state-issue event: {ev.type!r}")
    if after_failure and ev.act:
        log = comment_log.read_log(number, run.gh)
        if not log.complete:
            return Write(FAILED, log.cause)
        if audit_log.posted((c.body for c in log.comments), ev.act):
            return Write(ALREADY)
    return _run_write(comment_args(number, audit_log.build(ev, versions=run.versions)), run)


def claim(
    number: int, kind: str, key: str, clone: Clone, run: StateRun, *, act: str | None = None
) -> Outcome:
    """Claim the state for ``clone``: a read, the claim's comment, a read again.

    No comment is posted where the first read finds the state held, by this
    clone (HELD) or another (HELD_ELSEWHERE). Otherwise the second read says
    whether this clone holds it (CLAIMED) or another clone claimed first (LOST).
    The claimant writes no further event, whatever that read finds.
    """
    first = read(number, kind, key, run)
    if first.outcome != READ or first.fold is None:
        return Outcome(first.outcome, number, cause=first.cause, read=first)
    holder = first.fold.holder
    if holder is not None:
        held = holder.is_clone(clone.account, clone.key)
        return Outcome(HELD if held else HELD_ELSEWHERE, number, holder=holder, read=first)
    ev = audit_log.event(CLAIM, key=key, clone=clone.key, place=clone.place, id=act)
    return _post_and_reread(first, ev, clone, run, success=CLAIMED)


def release(
    number: int, kind: str, key: str, clone: Clone, run: StateRun, *, act: str | None = None
) -> Outcome:
    """Release the state ``clone`` holds. NOTHING where it is free, and
    NOT_HOLDER, with no write, where another clone holds it."""
    first = read(number, kind, key, run)
    if first.outcome != READ or first.fold is None:
        return Outcome(first.outcome, number, cause=first.cause, read=first)
    holder = first.fold.holder
    if holder is None:
        return Outcome(NOTHING, number, read=first)
    if not holder.is_clone(clone.account, clone.key):
        return Outcome(NOT_HOLDER, number, holder=holder, read=first)
    ev = audit_log.event(RELEASE, key=key, clone=clone.key, place=clone.place, id=act)
    return _post_and_reread(first, ev, clone, run, success=RELEASED, freed=holder)


def force_release(
    number: int,
    kind: str,
    key: str,
    clone: Clone,
    reason: str,
    run: StateRun,
    *,
    act: str | None = None,
) -> Outcome:
    """Release the state by force, with its reason, whoever holds it.

    The caller checks first that its author may release by force (DEC-059 point
    5). The holder is read just before the write, so a holder that changes in
    between is the one it frees. NOTHING where the state is free.
    """
    if not reason.strip():
        raise ValueError("a release by force carries its reason")
    first = read(number, kind, key, run)
    if first.outcome != READ or first.fold is None:
        return Outcome(first.outcome, number, cause=first.cause, read=first)
    holder = first.fold.holder
    if holder is None:
        return Outcome(NOTHING, number, read=first)
    ev = audit_log.event(
        FORCE_RELEASE, key=key, clone=clone.key, place=clone.place, reason=reason.strip(), id=act
    )
    return _post_and_reread(first, ev, clone, run, success=RELEASED, freed=holder)


def record_session(
    number: int,
    kind: str,
    key: str,
    clone: Clone,
    session: Session,
    run: StateRun,
    *,
    act: str | None = None,
) -> Outcome:
    """Record ``session`` as the one that runs the loop of the state ``clone``
    holds: a read, the session's event, a read again (DEC-081 point 4).

    NOT_HOLDER, with no write, where the first read finds the state free or
    another clone holding it, since only the holder's event counts. UNCHANGED,
    with no write, where the holder's record already holds this session, so the
    log grows only when the session changes. Otherwise RECORDED where the read
    after finds the session recorded, NOT_HOLDER where the clone no longer
    holds the state, and LOST where another of its sessions recorded after.
    Whether the clone may replace the recorded session is the caller's to judge
    (DEC-084 point 3), and the seam judges no process.
    """
    first = read(number, kind, key, run)
    if first.outcome != READ or first.fold is None:
        return Outcome(first.outcome, number, cause=first.cause, read=first)
    holder = first.fold.holder
    if holder is None or not holder.is_clone(clone.account, clone.key):
        return Outcome(NOT_HOLDER, number, holder=holder, read=first)
    if first.fold.session == session:
        return Outcome(UNCHANGED, number, holder=holder, read=first)
    ev = audit_log.event(
        SESSION,
        key=key,
        clone=clone.key,
        name=session.name,
        machine=session.machine,
        address=session.address,
        process=session.process,
        id=act,
    )
    return _post_and_reread(first, ev, clone, run, success=RECORDED, recorded=session)


def record_pace(
    number: int,
    kind: str,
    key: str,
    act: pace.Act,
    run: StateRun,
    *,
    forced: bool = False,
    act_id: str | None = None,
) -> Outcome:
    """Set or clear the pace of the state ``key``, as ``act`` says: a read, the one
    event and a read again (DEC-082 point 6).

    The caller checks first who may write it, and its value against the ceiling
    and the settings that stand. ``forced`` marks a person's act written by force
    under a credential that names no user's account (DEC-083 point 2). RECORDED
    where the read after counts the event, and UNCOUNTED where the event landed
    and changed nothing, such as one a bot's account posted as a person's.
    """
    first = read(number, kind, key, run)
    if first.outcome != READ or first.fold is None:
        return Outcome(first.outcome, number, cause=first.cause, read=first)
    given = {"value": act.value} if act.value is not None else {"whose": act.whose}
    ev = audit_log.event(
        PACE if act.value is not None else PACE_CLEAR,
        key=key,
        setter=act.setter,
        seat=act.seat,
        clone=act.clone,
        forced="yes" if forced else None,
        id=act_id,
        **given,
    )
    after = _post_then_read(first, ev, run)
    if after.outcome != READ or after.read is None or after.read.fold is None:
        return after
    folded = after.read.fold
    counted = any(e.act == ev.act and not e.void for e in folded.events)
    return replace(after, outcome=RECORDED if counted else UNCOUNTED, holder=folded.holder)


def _post_and_reread(
    first: StateRead,
    ev: audit_log.Event,
    clone: Clone,
    run: StateRun,
    *,
    success: str,
    freed: Holder | None = None,
    recorded: Session | None = None,
) -> Outcome:
    """Post ``ev``, an event of who holds the state, and judge by the read after it
    whether ``clone`` holds the state, and its session is ``recorded``."""
    after = _post_then_read(first, ev, run, freed=freed)
    if after.outcome != READ or after.read is None or after.read.fold is None:
        return after
    folded = after.read.fold
    holds = folded.holder is not None and folded.holder.is_clone(clone.account, clone.key)
    outcome = success
    if ev.type == CLAIM and not holds:
        outcome = LOST
    elif ev.type == SESSION and not holds:
        outcome = NOT_HOLDER
    elif ev.type == SESSION and folded.session != recorded:
        outcome = LOST
    return replace(after, outcome=outcome, holder=folded.holder)


def _post_then_read(
    first: StateRead, ev: audit_log.Event, run: StateRun, *, freed: Holder | None = None
) -> Outcome:
    """Post ``ev`` on the state issue ``first`` read, reopened where it is closed,
    read it again and rewrite its region. READ, with that read, for the caller to
    judge what the event did; otherwise what failed."""
    number = first.number
    if first.open is False:
        reopened = _run_write(reopen_args(number), run)
        if reopened.outcome != WROTE:
            return Outcome(FAILED, number, cause=reopened.cause, read=first)
    posted = post_event(number, ev, run)
    second = read(number, first.kind, first.key, run)
    landed = second.outcome == READ and ev.act in second.acts
    if posted.outcome == FAILED and not landed:
        return Outcome(FAILED, number, cause=posted.cause, read=second)
    if second.outcome != READ or second.fold is None:
        return Outcome(
            second.outcome,
            number,
            freed=freed,
            cause=f"the {ev.type} was posted, but the read after it did not end: {second.cause}",
            read=second,
        )
    view = rewrite_view(second, run, previous=first.fold)
    return Outcome(READ, number, freed=freed, view=view, read=second)


def create(kind: str, key: str, title: str, run: StateRun) -> Outcome:
    """Create a state issue for ``kind`` and ``key``, then complete it.

    The issue takes ``title``, for people, and the description, and no type,
    parent, label, assignee or milestone. Its conversation is locked before any
    read or comment. The marker's comment is then posted first, and DEC-041's
    filing comment after it. A lock that fails is said in the outcome's cause
    and stops nothing, since the seam judges every author.
    """
    body = description(kind, key, Fold(None), run.versions)
    proc, cause = _with_file(body, lambda path: run.gh(create_args(title, path)))
    if proc is None or getattr(proc, "returncode", 1) != 0:
        return Outcome(FAILED, None, cause=cause or comment_log.said(proc))
    match = _ISSUE_URL.search(str(getattr(proc, "stdout", "") or "").strip())
    if match is None:
        return Outcome(FAILED, None, cause="`gh issue create` printed no issue's URL")
    number = int(match.group(1))
    lock_note = _lock(number, run)
    done = _complete(number, kind, key, run, lock=False)
    if lock_note is not None:
        done = replace(done, cause=", and ".join(c for c in (lock_note, done.cause) if c))
    return replace(done, outcome=CREATED) if done.outcome == FINISHED else done


def finish(number: int, kind: str, key: str, run: StateRun) -> Outcome:
    """Finish a creation left half done, where an author who may write opened
    the issue: lock its conversation where it is not locked, post the marker's
    comment where none from an author who may write is there, and the filing
    comment where it is missing.

    NO_STATE_ISSUE, with nothing written, where an author who may not write
    opened the issue, or an account GitHub no longer has, so ``finish`` adopts
    no issue such an author opened. NO_STATE_ISSUE too where an
    earlier marker comment names another key. FAILED where the issue could not
    be read, and INCOMPLETE where its opener could not be judged.
    """
    opener, locked, cause = _opened(number, run)
    if cause is not None:
        return Outcome(FAILED, number, cause=cause)
    may, cause = run.may_write(opener)
    if cause is not None:
        return Outcome(INCOMPLETE, number, cause=cause)
    if not may:
        who = f"the account {opener}" if opener else "an account GitHub no longer has"
        return Outcome(
            NO_STATE_ISSUE,
            number,
            cause=f"#{number} was opened by {who}, who may not write, so it is no state issue",
        )
    return _complete(number, kind, key, run, lock=not locked)


def _complete(number: int, kind: str, key: str, run: StateRun, *, lock: bool) -> Outcome:
    """Lock the issue where ``lock`` says, then post the marker's comment and
    the filing comment where each is missing. NO_STATE_ISSUE, with nothing
    written, where an earlier marker comment names another key."""
    log = comment_log.read_log(number, run.gh)
    if not log.complete:
        return Outcome(INCOMPLETE, number, cause=log.cause)
    accepted, cause = _accepts(log.comments, kind, key, run)
    if cause is not None:
        return Outcome(INCOMPLETE, number, cause=cause)
    if not accepted and any(
        read_marker(c.body) for c in log.comments if _authored_by_writer(c, run)
    ):
        return Outcome(NO_STATE_ISSUE, number, cause=f"#{number} holds another state")
    notes: list[str] = []
    lock_note = _lock(number, run) if lock else None
    if lock_note is not None:
        notes.append(lock_note)
    if not accepted:
        posted = _run_write(comment_args(number, marker_comment(kind, key, run.versions)), run)
        if posted.outcome != WROTE:
            return Outcome(FAILED, number, cause=", and ".join([*notes, str(posted.cause)]))
    if not any(provenance.FILING_MARKER in c.body for c in log.comments):
        filing = provenance.render_filing_comment(run.versions)
        posted = _run_write(comment_args(number, filing), run)
        if posted.outcome != WROTE:
            notes.append(f"the filing comment failed: {posted.cause}")
    return Outcome(FINISHED, number, cause=", and ".join(notes) or None)


def _opened(number: int, run: StateRun) -> tuple[str | None, bool, str | None]:
    """Who opened the issue, None for an account GitHub no longer has, and
    whether its conversation is locked; or, last, the cause where the read
    failed."""
    try:
        proc = run.gh(issue_args(number))
    except FileNotFoundError:
        return None, False, "`gh` is not on PATH"
    if getattr(proc, "returncode", 1) != 0:
        return None, False, f"#{number} could not be read: {comment_log.said(proc)}"
    try:
        data = json.loads(getattr(proc, "stdout", "") or "")
    except (TypeError, ValueError):
        data = None
    if not isinstance(data, dict):
        return None, False, f"#{number} read as no JSON object"
    user = data.get("user")
    login = user.get("login") if isinstance(user, dict) else None
    return (login if isinstance(login, str) and login else None), data.get("locked") is True, None


def _lock(number: int, run: StateRun) -> str | None:
    """Lock the issue's conversation: None once locked, else a note that says
    what failed and what a person does, since no later run locks it."""
    locked = _run_write(lock_args(number), run)
    if locked.outcome == WROTE:
        return None
    return f"the lock failed ({locked.cause}), so lock #{number} on GitHub"


def _authored_by_writer(comment: comment_log.LogComment, run: StateRun) -> bool:
    may, _cause = run.may_write(comment.author)
    return bool(may)


def write_label(remove: list[str], add: list[str], run: StateRun) -> Write:
    """Write a label on a state issue: ``remove``, then ``add``, two ``gh``
    calls the caller built (ADR-108 points 7 and 8), so the add changes the
    issue's labels whether or not the label was there. A removal GitHub refuses
    since the label is not on the issue counts as done. The seam reads no state
    issue's labels. WROTE once the add lands, else FAILED, saying which write
    failed."""
    removed = _run_write(remove, run)
    if removed.outcome != WROTE and not _not_there(removed.cause):
        return Write(FAILED, f"the removal of the label failed: {removed.cause}")
    added = _run_write(add, run)
    if added.outcome != WROTE:
        return Write(FAILED, f"the addition of the label failed: {added.cause}")
    return added


def _not_there(cause: str | None) -> bool:
    """Whether a failed removal of a label says the label is not on the issue."""
    said = (cause or "").lower()
    return "not found" in said or "does not have" in said


def close(number: int, run: StateRun) -> Write:
    """Close a state issue whose state has left use, as its caller says."""
    return _run_write(close_args(number), run)


def _write_description(number: int, body: str, run: StateRun) -> Write:
    proc, cause = _with_file(body, lambda path: run.gh(description_args(number, path)))
    if proc is None:
        return Write(FAILED, cause)
    return _outcome(proc)


def _with_file(body: str, call: Callable[[str], Any]) -> tuple[Any, str | None]:
    """Run ``call`` with the path of a file that holds ``body``, as every
    body write does (``--body-file``)."""
    with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8", delete=False) as f:
        f.write(body)
        path = f.name
    try:
        return call(path), None
    except FileNotFoundError:
        return None, "`gh` is not on PATH"
    finally:
        with contextlib.suppress(OSError):
            Path(path).unlink()


def _run_write(argv: list[str], run: StateRun) -> Write:
    try:
        proc = run.gh(argv)
    except FileNotFoundError:
        return Write(FAILED, "`gh` is not on PATH")
    return _outcome(proc)


def _outcome(proc: Any) -> Write:
    if getattr(proc, "returncode", 1) == 0:
        return Write(WROTE)
    return Write(FAILED, comment_log.said(proc))


def _code(value: str) -> str:
    """A value as a code span on one line, so no value starts a line of its
    own ahead of a marker."""
    return audit_log.code(value)


def runner(config: dict[str, Any]) -> Gh:
    """A ``gh`` runner through the gh helper (DEC-023), for a caller to pass."""

    def run(argv: list[str]) -> Any:
        try:
            from _lib.gh import gh_run
        except ImportError:  # pragma: no cover
            from gh import gh_run  # type: ignore[no-redef]
        return gh_run(argv, config, check=False)

    return run
