"""DEC-028 reviewer-verdict *posted-comment* parsing — the single source of truth.

Scope: this module is the single source of truth for parsing a reviewer's
verdict out of a *posted PR comment* — a comment whose FIRST line is one of
the two recognised shapes below. It is NOT the source of truth for extracting
a verdict from an agent's *raw output*: DEC-028's raw-output contract is "scan
for the first grammar-matching line ANYWHERE in the output" (an agent emits
preamble before its verdict line), which is a different rule from this module's
first-line-of-a-posted-comment parse. `review-pr` owns that raw-output scan
inline and does NOT route through this module — do not repurpose
`parse_verdict_line` (first-line-only) for raw-output extraction.

DEC-028 has reviewer agents post their verdict as a PR comment whose first
line is one of two recognised shapes:

    remote path:  Reviewer agent: APPROVED | CHANGES_REQUESTED
    local path:   Reviewer agent (local, <name>): APPROVED | CHANGES_REQUESTED

Every consumer reads these comments through this module and MUST agree on
what they say (COR-007 — one parser, not one per consumer):

  * `done-work`'s agent-mode gate collapses to the latest verdict *token* per
    reviewer (restricted to the resolved required set), keeps it only when it
    is fresh, and checks every required reviewer has a fresh APPROVED.
  * `review-pr` makes the same gate selection (`gate_candidates`, judged by
    the same freshness rule) to skip a required reviewer whose latest verdict
    is still fresh (#1178), so what it skips is exactly what the gate would
    count.
  * `show-pr --field review` surfaces the latest verdict *token and body* per
    reviewer so an operator can read the reasons through the governed pm
    surface (issue #544); `show-pr --field review-history` surfaces the full
    sequence behind that reduction (`all_verdicts`, issue #905).
  * `land-work`'s hold on `[person]` findings (#1405) reads the gate's
    selection too (`gate_candidates`, judged by the same freshness rule), so
    the findings it shows and holds a run on are those of the verdicts the
    gate reads ([project-management:DEC-055-pr-lists-answers] point 3).

The findings under a verdict carry tags (DEC-028 "Finding tags"), and this
module reads them too (`findings`), so every consumer tells a `[block]`, an
`[advisory]` and a `[person]` finding apart alike.

What counts as fresh is not decided here: each consumer hands in the one
freshness predicate (`_lib.verdict_freshness`, #1179), and this module only
applies it — to each reviewer's latest verdict, after the reduction. A
verdict a later one superseded never counts, fresh or not: freshness decides
whether a reviewer's current verdict stands, never which verdict is current.

The gate needs only the token; the read surface needs the body too. So the
shared record (`Verdict`) carries the token, the full comment body, the
reviewer identity, the path, the timestamp and the head the verdict reviewed —
the gate ignores the fields it does not need. The "latest verdict per
reviewer, selected by timestamp" rule (DEC-028 step 5 — a later
CHANGES_REQUESTED must override an earlier APPROVED regardless of `gh`'s
array order) lives here once, so the consumers cannot diverge on which
comment is a reviewer's current verdict.

This module owns NO `gh` wiring: each consumer fetches the PR's comments via
its own governed `gh_run` helper and passes the resulting comment list in.
That keeps this module pure-logic and unit-testable without a live repo.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass

APPROVED = "APPROVED"
CHANGES_REQUESTED = "CHANGES_REQUESTED"

# Provenance marker the reviewer path stamps on a verdict comment (#593). The
# **gate** counts a verdict only when its body carries this marker, so a bare
# verdict-grammar line posted by any *other* path (a hand-typed comment, a
# freeform note that slipped the DEC-047 write-side guard, a future tool) never
# satisfies the merge gate. The read surface (`show-pr --field review`) stays
# permissive — it displays every verdict-shaped comment, marked or not. Reuses
# the HTML-marker convention (`pkit-provenance`, `pkit-hook`, `pkit-freeform`).
#
# `review-pr` also names the PR head the reviewer was shown in the marker, and
# the base branch's head at the time — `<!-- pkit-verdict sha=<oid>
# base=<oid> -->` (#1179) — which is what the freshness rule reads
# (`_lib.verdict_freshness`). The bare form is still a marker: a verdict
# carrying it has no recorded head and is fresh by when the PR's head arrived.
# A marker naming a head but no base predates the base pin; its base is not
# checked.
VERDICT_MARKER = "<!-- pkit-verdict -->"

# A recorded head is a full object name (40 hex digits, or 64 in a SHA-256
# repository), never an abbreviation that could later become ambiguous.
_OBJECT_NAME = r"[0-9a-f]{40}|[0-9a-f]{64}"
_OBJECT_NAME_RE = re.compile(rf"(?:{_OBJECT_NAME})")

# Every marker form; `sha` is the reviewed head and `base` the reviewed base
# when they are named.
_VERDICT_MARKER_RE = re.compile(
    rf"<!-- pkit-verdict(?: sha=(?P<sha>{_OBJECT_NAME})(?: base=(?P<base>{_OBJECT_NAME}))?)? -->"
)


# What `review-pr` ends the text of an incomplete verdict with, just above the verdict
# marker: one that lacks a reading of a reviewer that reads a change more than once
# ([project-management:DEC-106-readings-of-one-reviewer] point 3). The gate reads such
# a verdict as any other; the next review runs its reviewer again.
INCOMPLETE_MARKER = "<!-- pkit-incomplete-verdict -->"


def is_incomplete(body: str) -> bool:
    """Whether the verdict comment `body` lacks a reading of its reviewer. Only the
    marker in its own place counts, so a finding that quotes it makes nothing
    incomplete."""
    lines = _VERDICT_MARKER_RE.sub("", body).rstrip().splitlines()
    return bool(lines) and lines[-1].strip() == INCOMPLETE_MARKER


def _object_name(oid: str) -> bool:
    return bool(oid) and _OBJECT_NAME_RE.fullmatch(oid) is not None


def verdict_marker(sha: str = "", base: str = "") -> str:
    """The verdict marker, naming the reviewed head when `sha` is a full
    object name, and the reviewed base too when `base` is one. A malformed
    head yields the bare marker, a malformed base a marker naming the head
    alone — a marker naming a malformed object would not be recognised, and
    the verdict would not gate."""
    if not _object_name(sha):
        return VERDICT_MARKER
    if _object_name(base):
        return f"<!-- pkit-verdict sha={sha} base={base} -->"
    return f"<!-- pkit-verdict sha={sha} -->"


def stamp_verdict(body: str, sha: str = "", base: str = "") -> str:
    """Stamp a verdict comment body with the verdict marker (idempotent).

    Any marker already in the body — a reviewer agent is asked to end its
    output with the bare one — is replaced, so the body carries exactly one,
    naming `sha`, the head `review-pr` showed the reviewer, and `base`, the
    base branch's head at the time. Without a `sha` the bare marker is
    stamped.
    """
    unmarked = _VERDICT_MARKER_RE.sub("", body).rstrip()
    return f"{unmarked}\n\n{verdict_marker(sha, base)}\n"


def read_marker(body: str) -> tuple[bool, str, str]:
    """Whether `body` carries a verdict marker, and the head and base it names.

    Returns `(marked, sha, base)`; `sha` and `base` are "" where the marker
    names none, and both are "" for the bare marker or no marker. When a body
    carries several markers the last one counts — the stamp is appended at
    the end.
    """
    matches = list(_VERDICT_MARKER_RE.finditer(body))
    if not matches:
        return False, "", ""
    last = matches[-1]
    return True, last.group("sha") or "", last.group("base") or ""


# Verdict-comment path (DEC-028): a remote reviewer posts under its GitHub
# login; a local reviewer names itself in the first line.
PATH_REMOTE = "remote"
PATH_LOCAL = "local"

# DEC-028 remote-path first lines. Fixed strings (the reviewer identity is the
# comment's GitHub author, not embedded in the line).
_REMOTE_VERDICT_LINES = {
    f"Reviewer agent: {APPROVED}": APPROVED,
    f"Reviewer agent: {CHANGES_REQUESTED}": CHANGES_REQUESTED,
}

# DEC-028 local-path first line, generalised to any registered name (the
# singleton cap lifted in DEC-032 D3). Kept identical to the pattern
# `review-pr` writes and `done-work` matched inline before extraction.
_LOCAL_VERDICT_RE = re.compile(
    r"^Reviewer agent \(local, (?P<name>[^)]+)\): "
    rf"(?P<verdict>{APPROVED}|{CHANGES_REQUESTED})$"
)


# The heading over each reading in a joined verdict (DEC-106 point 3), naming the
# reading's own verdict, which `findings` reads that reading's findings under, and its
# focus where it has one ([project-management:DEC-107-focus-of-each-reading] point 3).
_NO_VERDICT = "no verdict"
_READING_HEADING_RE = re.compile(
    r'### Reading \d+ of \d+(?:, ".+")?: '
    rf"(?P<verdict>{APPROVED}|{CHANGES_REQUESTED}|{_NO_VERDICT})"
)


def reading_heading(number: int, of: int, token: str | None, focus: str = "") -> str:
    """The heading over reading `number` of `of`, whose verdict is `token` and whose
    focus is named `focus`, "" for none."""
    named = f', "{focus}"' if focus else ""
    return f"### Reading {number} of {of}{named}: {token or _NO_VERDICT}"


@dataclass(frozen=True)
class Verdict:
    """One reviewer's verdict, as parsed from a DEC-028 comment.

    * `reviewer` — the reviewer's identity: the GitHub login on the remote
      path, the registered name embedded in the line on the local path. This
      is the latest-per-reviewer key.
    * `token` — `APPROVED` or `CHANGES_REQUESTED`.
    * `path` — `PATH_REMOTE` or `PATH_LOCAL`.
    * `body` — the full comment body (the reasons the read surface shows).
    * `timestamp` — the comment's `createdAt` (ISO-8601 UTC; string-comparable
      for the latest-by-timestamp selection).
    * `url` — the comment's `url` (empty when the source comment carried none);
      lets a consumer link back to the exact comment — e.g. `done-work`'s
      per-reviewer-override audit pointing at the block comment it waived
      (project-management:DEC-050).
    * `sha` — the PR head the reviewer was shown, named by the verdict marker
      (#1179); empty when the marker names none.
    * `base` — the base branch's head when the reviewer was shown `sha`,
      named by the verdict marker (#1179); empty when the marker names none.
    """

    reviewer: str
    token: str
    path: str
    body: str
    timestamp: str
    url: str = ""
    sha: str = ""
    base: str = ""


def parse_verdict_line(first_line: str) -> tuple[str | None, str, str | None]:
    """Recognise a DEC-028 verdict from a comment's first line.

    Returns `(token, path, name)`:
      * remote match → `(token, PATH_REMOTE, None)` (identity is the author),
      * local match  → `(token, PATH_LOCAL, name)`,
      * no match     → `(None, "", None)`.

    Owns the shape both `done-work` and `show-pr` recognise, so neither
    re-derives the line grammar.
    """
    remote_token = _REMOTE_VERDICT_LINES.get(first_line)
    if remote_token is not None:
        return remote_token, PATH_REMOTE, None
    match = _LOCAL_VERDICT_RE.match(first_line)
    if match is not None:
        return match.group("verdict"), PATH_LOCAL, match.group("name")
    return None, "", None


def all_verdicts(
    comments: list,
    *,
    remote_reviewer_ok: Callable[[str], bool] = lambda _login: True,
    local_reviewer_ok: Callable[[str], bool] = lambda _name: True,
    require_marker: bool = False,
) -> list[Verdict]:
    """Every recognised DEC-028 verdict on a PR, in posting order.

    The full sequence behind `latest_verdicts_per_reviewer`'s reduction: the
    same recognition (`parse_verdict_line` on the comment's first line) and the
    same injected filters (marker, reviewer predicates — see
    `latest_verdicts_per_reviewer` for their semantics), but nothing is
    collapsed — a verdict a later round superseded is still returned. This is
    what `show-pr --field review-history` reads to show earlier review rounds
    (issue #905).

    Its defaults are the same permissive read-surface defaults as
    `latest_verdicts_per_reviewer`, and NOT safe for the merge gate; a gate
    path goes through `gate_verdicts`.

    Posting order is by `createdAt` (ISO-8601 UTC, string-comparable). The sort
    is stable, so verdicts with an identical timestamp keep `gh`'s array order —
    which is what lets `reduce_latest_per_reviewer` keep the first-seen verdict
    on an exact tie, as the latest-per-reviewer selection always has.
    """
    verdicts: list[Verdict] = []
    for comment in comments:
        if not isinstance(comment, dict):
            continue
        body = comment.get("body") or ""
        first_line = body.split("\n", 1)[0].strip()
        token, path, name = parse_verdict_line(first_line)
        if token is None:
            continue

        # Gate path (#593): only a marker-carrying verdict counts, so a bare
        # verdict-grammar line posted by any non-reviewer path never gates.
        marked, sha, base = read_marker(body)
        if require_marker and not marked:
            continue

        if path == PATH_REMOTE:
            reviewer = (comment.get("author") or {}).get("login") or ""
            if not remote_reviewer_ok(reviewer):
                continue
        else:
            reviewer = name or ""
            if not local_reviewer_ok(reviewer):
                continue

        verdicts.append(
            Verdict(
                reviewer=reviewer,
                token=token,
                path=path,
                body=body,
                timestamp=str(comment.get("createdAt") or ""),
                url=str(comment.get("url") or ""),
                sha=sha,
                base=base,
            )
        )

    return sorted(verdicts, key=lambda v: v.timestamp)


def reduce_latest_per_reviewer(verdicts: list[Verdict]) -> list[Verdict]:
    """Collapse a verdict sequence to the latest verdict per reviewer.

    The "latest by timestamp" rule (DEC-028 step 5), stated once. A reviewer is
    keyed by `(path, reviewer)` so a remote and a local verdict from names that
    happen to collide never overwrite each other. Strict `>` keeps the
    first-seen verdict on an exact tie (deterministic). Returns the input's own
    `Verdict` objects (no copies), so a caller holding the full sequence can
    tell by identity which entry is each reviewer's current verdict. Ordered by
    reviewer identity for deterministic output.
    """
    latest: dict[tuple[str, str], Verdict] = {}
    for verdict in verdicts:
        key = (verdict.path, verdict.reviewer)
        prior = latest.get(key)
        # ISO-8601 (UTC `Z`) timestamps compare correctly as strings.
        if prior is None or verdict.timestamp > prior.timestamp:
            latest[key] = verdict
    return sorted(latest.values(), key=lambda v: (v.path, v.reviewer))


def latest_verdicts_per_reviewer(
    comments: list,
    *,
    remote_reviewer_ok: Callable[[str], bool] = lambda _login: True,
    local_reviewer_ok: Callable[[str], bool] = lambda _name: True,
    require_marker: bool = False,
) -> list[Verdict]:
    """Collapse a PR's comments to the latest verdict per reviewer (DEC-028).

    This is the permissive *read-surface* primitive: `show-pr --field review`
    calls it directly to show every posted verdict (latest per reviewer). Its
    defaults are deliberately permissive — no marker required, allow-all
    membership — and it judges no freshness, because a read surface shows
    whatever verdicts exist. Those defaults are NOT safe for the merge gate: a
    caller that wants gate semantics must go through `gate_verdicts` (below),
    whose freshness and membership filters are required, non-defaulted
    arguments. Do not call this primitive from a gate path — the permissive
    default would silently count every verdict from anyone at any age
    (self-approval included).

    Recognises the DEC-028 verdict shapes in `comments` (the
    `gh pr view --json comments` array) via `all_verdicts`, then reduces them
    with `reduce_latest_per_reviewer` to the latest verdict *per reviewer*,
    selected by timestamp (DEC-028 step 5) — a later CHANGES_REQUESTED
    correctly supersedes an earlier APPROVED and vice versa, regardless of
    how `gh` ordered the array.

    The two consumers share this selection but scope it differently, so the
    filters are injected rather than baked in:

      * `remote_reviewer_ok` / `local_reviewer_ok` — predicates on the
        reviewer identity. The gate (via `gate_verdicts`) passes
        membership-in-the-required-set predicates (and its remote predicate
        also excludes the PR author, per DEC-028 step 3); `show-pr` accepts
        every reviewer (it shows whatever verdicts exist).
      * `require_marker` — when set, only a verdict carrying the verdict
        marker is considered (#593); the gate path sets it.

    Freshness is not a filter here. It applies to the reduction's result —
    `gate_verdicts` keeps a reviewer's latest verdict only when it is fresh —
    so a stale latest verdict is never replaced by an older fresh one.
    `show-pr` marks a stale current verdict by the same predicate and still
    displays it.

    A reviewer is keyed by `(path, reviewer)` so a remote and a local verdict
    from names that happen to collide never overwrite each other. The returned
    list is ordered by reviewer identity for deterministic output.
    """
    return reduce_latest_per_reviewer(
        all_verdicts(
            comments,
            remote_reviewer_ok=remote_reviewer_ok,
            local_reviewer_ok=local_reviewer_ok,
            require_marker=require_marker,
        )
    )


def marked_candidates(comments: list) -> list[Verdict]:
    """Each reviewer's latest marker-carrying verdict, whoever the reviewer:
    the gate's selection before its membership predicates (`gate_candidates`
    is this, filtered by them).

    Not a gate path (ADR-042 D6): a consumer reads it only to ask whether any
    such verdict has some property — land-work's check that one carries a
    `[person]` finding before it resolves the required set. Membership keys on
    the same reviewer identity the latest-per-reviewer reduction does, so what
    `gate_candidates` selects is always a subset of this, and a check that
    finds nothing here finds nothing there.
    """
    return latest_verdicts_per_reviewer(comments, require_marker=True)


def gate_candidates(
    comments: list,
    *,
    local_reviewer_ok: Callable[[str], bool],
    remote_reviewer_ok: Callable[[str], bool],
) -> list[Verdict]:
    """Each required reviewer's current verdict as the gate reads it, before
    freshness is judged (DEC-028 steps 2, 3 and 5).

    The latest marker-carrying verdict per reviewer (`marked_candidates`,
    #593) from an identity the membership predicates accept. The membership
    predicates are REQUIRED keyword arguments, so a verdict from an unrequired
    identity — the PR author's self-approval included — cannot reach the gate
    through a forgotten filter. `gate_verdicts` keeps the fresh ones; a consumer
    that has to say why a reviewer's current verdict does not count — a
    refusal, `review-pr`'s re-run — reads this, so it describes exactly the
    verdict the gate judged.

    The marker filter closes the read side of the DEC-047 spoof: a bare
    verdict-grammar line — however it reached the PR — counts only if the
    reviewer path stamped it with a verdict marker.

      * `local_reviewer_ok` / `remote_reviewer_ok` — membership predicates
        scoping the count to the resolved required set (and excluding the PR
        author on the remote path, DEC-028 step 3).
    """
    return [
        verdict
        for verdict in marked_candidates(comments)
        if (remote_reviewer_ok if verdict.path == PATH_REMOTE else local_reviewer_ok)(
            verdict.reviewer
        )
    ]


#: How `gh` prefixes the login of a PR author that has no user id (an app).
_APP_PREFIX = "app/"


def pr_author(pr_view: object) -> str:
    """The login of the PR's author in a `gh pr view --json author` answer, or
    "" when it cannot be read: no `author`, one that is not an object, or a
    login that is missing, not a string, or blank — `app/` with nothing after
    it included, which is how `gh` writes an author GitHub returns as null
    (an author with no user id is written as an app, `app/<login>`). Each
    consumer that judges whose verdicts count — the merge gate and
    land-work's findings step — reads the author here, so none takes an
    author it could not read for a login no reviewer has (#1485). A login it
    can read is returned as `gh` wrote it."""
    author = pr_view.get("author") if isinstance(pr_view, dict) else None
    login = author.get("login") if isinstance(author, dict) else None
    return login if _names_an_author(login) else ""


def _names_an_author(login: object) -> bool:
    """Whether `login` names someone: a string with a login after any `app/`."""
    return isinstance(login, str) and bool(login.removeprefix(_APP_PREFIX).strip())


def gate_membership(
    *,
    remote_baseline: Iterable[str],
    required_local: Iterable[str],
    author_login: str,
) -> tuple[Callable[[str], bool], Callable[[str], bool]]:
    """Whose verdicts the gate reads: `(remote_reviewer_ok, local_reviewer_ok)`
    for `gate_candidates` and `gate_verdicts` (DEC-028 steps 2 and 3, DEC-032 D1).

    A remote verdict counts only from a login in `remote_baseline` that is not
    `author_login`, the PR's author; a local verdict only from a name in
    `required_local`, the PR's resolved required set, with no author
    exclusion — the developer attests they ran the agent (DEC-028 step 3).
    Stated once, so the gate and land-work's hold on `[person]` findings agree
    on whose verdicts count.

    An author that could not be read — `author_login` empty, as `pr_author`
    returns it, or one `pr_author` would not return — leaves no remote
    reviewer known to be someone else, so the remote predicate accepts nobody.
    Excluding an empty login would exclude nobody, and every remote reviewer
    would count as independent of an author nobody read (#1485): the remote
    path fails closed instead (DEC-032 D5). The local predicate never reads the
    author, so a local verdict counts as it does with the author read. The
    callers say why to whoever runs them.
    """
    remote = frozenset(remote_baseline) if _names_an_author(author_login) else frozenset()
    local = frozenset(required_local)

    def remote_reviewer_ok(login: str) -> bool:
        return login in remote and login != author_login

    def local_reviewer_ok(name: str) -> bool:
        return name in local

    return remote_reviewer_ok, local_reviewer_ok


def gate_verdicts(
    comments: list,
    *,
    is_fresh: Callable[[Verdict], bool],
    local_reviewer_ok: Callable[[str], bool],
    remote_reviewer_ok: Callable[[str], bool],
) -> list[Verdict]:
    """Strict, gate-facing verdict selection for the merge gate (DEC-028).

    Each reviewer's current verdict (`gate_candidates`), kept only when
    `is_fresh` holds it fresh. The security-relevant filters are REQUIRED
    (non-defaulted) keyword arguments — there is no way to call this
    permissively. That makes the fail-open default of the read-surface
    primitive unreachable from the gate path: the gate's correctness does not
    depend on `done-work` *remembering* to inject a freshness predicate and
    membership/author-exclusion predicates; forgetting one is a `TypeError` at
    the call site, not a silently weakened gate.

    Freshness is judged after the latest-per-reviewer reduction, never before
    it: a reviewer's latest verdict is its current opinion, and when that
    verdict is stale the reviewer has no verdict that counts. An older verdict
    it superseded never stands in, however fresh — otherwise a stale
    CHANGES_REQUESTED would hand the gate back the APPROVED it overrode.

      * `is_fresh` — the freshness predicate (`_lib.verdict_freshness`); a
        reviewer's current verdict counts only when it holds it fresh
        (DEC-028 steps 4 and 5). Required so a stale APPROVED can never slip
        through as fresh.
      * `local_reviewer_ok` / `remote_reviewer_ok` — as for `gate_candidates`.
    """
    return [
        verdict
        for verdict in gate_candidates(
            comments,
            local_reviewer_ok=local_reviewer_ok,
            remote_reviewer_ok=remote_reviewer_ok,
        )
        if is_fresh(verdict)
    ]


# ---- finding tags (DEC-028 "Finding tags", #1405) ----------------------------
#
# Each finding under a verdict is a top-level item of a bulleted or numbered
# list, with a tag at its head saying what it does to the merge. The verdict
# line alone decides the gate; the tags tell a consumer which findings block,
# which a person must judge, and which only inform.

#: An objective failure the change owns: it withholds the approval.
TAG_BLOCK = "block"
#: Any other finding: it withholds and holds nothing. An untagged finding is one.
TAG_ADVISORY = "advisory"
#: A finding the person who authorises the merge judges: it withholds no
#: approval, and the landing command shows it and holds on it (DEC-055 point 3).
TAG_PERSON = "person"
TAGS = (TAG_BLOCK, TAG_ADVISORY, TAG_PERSON)

#: Words read as a tag though they are not one: the validation severities
#: `pm-reviewer` classified its findings by before the tags (#1405). It now
#: writes its severity after the tag, as `[block] (hard-reject)`, but an
#: adopter's copy of the agent may still write the severity alone. A
#: compatibility reading of that copy's words, not a tag of DEC-028's.
TAG_ALIASES = {
    "hard-reject": TAG_BLOCK,
    "warning": TAG_ADVISORY,
}
#: The severity whose meaning hung on its audit comment: that copy approved
#: with it only when the audit was there, so it reads as the verdict says —
#: `[block]` under a CHANGES_REQUESTED, `[advisory]` under an APPROVED.
_BY_VERDICT = "bypassable-with-audit"


@dataclass(frozen=True)
class Finding:
    """One finding of a verdict: a top-level list item, with its sub-items.

    * `tag` — `TAG_BLOCK`, `TAG_ADVISORY` or `TAG_PERSON`; an untagged
      finding counts as `TAG_ADVISORY` (DEC-028).
    * `text` — the item as written, its list marker dropped and its
      continuation lines and sub-items kept under it, unindented to the
      item's own text, joined by newlines; the tag stays where it was written.
    * `tagged` — whether the item began with a tag, or with an alias of one.
    * `judged` — for a judged block, written `[block] (judged: <the line>)`,
      the line it judges, as its document words it; "" for any other finding
      ([project-management:DEC-091-judged-blocks] point 1).
    """

    tag: str
    text: str
    tagged: bool
    judged: str = ""

    @property
    def first_line(self) -> str:
        return self.text.split("\n", 1)[0]


# A list item's first line: up to three spaces, a bullet or a number, then its
# text after at least one space (or nothing at all).
_ITEM_RE = re.compile(
    r"^(?P<indent> {0,3})(?P<marker>[-*+]|\d{1,9}[.)])(?P<gap>[ ]+|$)(?P<text>.*)$"
)
# A fence opening or closing a fenced block.
_FENCE_RE = re.compile(r"^(?P<indent> *)(?P<fence>`{3,}|~{3,})")
# A tag at the head of an item's text, in any of the forms DEC-028's grammar
# reads leniently: `[person]`, bold or italic (`**[person]**`, `**person**`,
# `*[person]*`), backticks (`` `person` ``), a trailing colon (`person:`,
# `**person**:`), any case. A bare word is a tag only with its colon; the tag
# ends where the text does or at anything but a letter, a digit or `_` — a
# space, a dash, a comma, a parenthesis.
_TAG_RE = re.compile(
    r"(?P<wrap>\*\*|__|\*|_|`)?(?P<bracket>\[)?(?P<word>[A-Za-z][A-Za-z-]*)(?(bracket)\])"
    r"(?P<inner>:)?(?(wrap)(?P=wrap))(?P<outer>:)?(?=\W|$)"
)


def _tag_of(text: str, token: str | None) -> str | None:
    """The tag `text` begins with — an alias read as the tag it stands for,
    under a verdict of `token` (None when the body names none) — or None when
    it begins with none."""
    match = _TAG_RE.match(text)
    if match is None:
        return None
    if not (match["wrap"] or match["bracket"] or match["inner"] or match["outer"]):
        return None
    word = match["word"].lower()
    if word in TAGS:
        return word
    if word == _BY_VERDICT:
        return TAG_ADVISORY if token == APPROVED else TAG_BLOCK
    return TAG_ALIASES.get(word)


#: What follows a judged block's tag: `(judged: <the line>)`, its parentheses
#: balanced, so a line that holds parentheses of its own is read whole.
_JUDGED_OPENING = re.compile(r"\s*\(judged:\s*", re.IGNORECASE)


def _judged_of(text: str) -> str:
    """The line a judged block's first line `text` judges, or "": only a
    `[block]` tag itself, never an alias of it, followed by `(judged: …)`
    makes one (DEC-091 point 1)."""
    match = _TAG_RE.match(text)
    if match is None or match["word"].lower() != TAG_BLOCK:
        return ""
    opening = _JUDGED_OPENING.match(text, match.end())
    if opening is None:
        return ""
    depth = 1
    for at in range(opening.end(), len(text)):
        if text[at] == "(":
            depth += 1
        elif text[at] == ")":
            depth -= 1
            if depth == 0:
                return text[opening.end() : at].strip()
    return ""


def _columns(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


@dataclass(frozen=True)
class _Item:
    """A list item as `_items` reads it: its first line's text, the lines under it, the
    column its text starts at, and the verdict it stands under."""

    first: str
    rest: list[str]
    column: int
    token: str | None


def findings(body: str) -> list[Finding]:
    """The findings of a verdict comment's `body`, in the order written.

    A finding is a top-level item of a bulleted or numbered list, with its
    continuation lines and its sub-items (DEC-028, "Finding tags"). The
    verdict line — the comment's first line, when it is one — and the verdict
    marker are not findings, and text in a fenced block carries no tag: a
    fence inside an item belongs to that item, one outside every item to none,
    and an item's fence it never closes ends with the item.
    A line indented to an item's text continues the item, as does an
    unindented line straight after it; a blank line followed by an unindented
    one ends it.
    In a joined verdict each finding is read under its own reading's verdict
    (`reading_heading`), as the reading read alone gives it.
    """
    found: list[Finding] = []
    for item in _items(body)[0]:
        while item.rest and not item.rest[-1]:
            item.rest.pop()
        under = [line[min(item.column, _columns(line)) :] for line in item.rest]
        tag = _tag_of(item.first, item.token)
        found.append(
            Finding(
                tag=tag or TAG_ADVISORY,
                text="\n".join([item.first, *under]),
                tagged=tag is not None,
                judged=_judged_of(item.first) if tag == TAG_BLOCK else "",
            )
        )
    return found


def fence_left_open(text: str) -> str:
    """The line that closes the fenced block `text` leaves open, as `findings` reads
    fences, or "". A fence an item leaves open ends with the item, so it needs none."""
    return _items(text)[1]


def _items(body: str) -> tuple[list[_Item], str]:
    """The top-level list items of `body`, as `findings` describes them, and the line
    that closes a fenced block left open outside every item, or ""."""
    lines = body.expandtabs(4).splitlines()
    token = parse_verdict_line(lines[0].strip())[0] if lines else None
    if token is not None:
        lines = lines[1:]
    items: list[_Item] = []
    current: list[str] | None = None
    content = 0
    fence = closing_line = ""
    in_item = False
    blank = False
    for line in lines:
        if fence and in_item and line.strip() and _columns(line) < content:
            # A line indented less than the item's text ends the item, and a
            # fence the item left open with it, as CommonMark reads it: a
            # finding after an unclosed fence is never swallowed.
            fence, in_item, current = "", False, None
        if fence:
            if in_item and current is not None:
                current.append(line)
            closing = _FENCE_RE.match(line)
            if (
                closing is not None
                and closing["fence"][0] == fence[0]
                and len(closing["fence"]) >= len(fence)
                and not line[closing.end() :].strip()
            ):
                fence = ""
            continue
        if not line.strip():
            if current is not None:
                current.append("")
            blank = True
            continue
        if _VERDICT_MARKER_RE.fullmatch(line.strip()):
            current, blank = None, True
            continue
        indent = _columns(line)
        opening = _FENCE_RE.match(line)
        if current is not None and indent >= content:
            current.append(line)
            if opening is not None:
                fence, in_item = opening["fence"], True
            blank = False
            continue
        item = _ITEM_RE.match(line)
        if item is not None:
            current = []
            content = len(item["indent"]) + len(item["marker"]) + max(len(item["gap"]), 1)
            items.append(_Item(item["text"].strip(), current, content, token))
            blank = False
            continue
        if opening is not None:
            current, fence, in_item = None, opening["fence"], False
            closing_line = opening["indent"] + fence
            blank = False
            continue
        if current is not None and not blank:
            current.append(line)
            continue
        heading = _READING_HEADING_RE.fullmatch(line.rstrip())
        if heading is not None:
            token = None if heading["verdict"] == _NO_VERDICT else heading["verdict"]
        current = None
        blank = False
    return items, closing_line if fence and not in_item else ""


def tagged(body: str, tag: str) -> list[Finding]:
    """The findings of `body` that count as `tag` — an untagged one as
    `TAG_ADVISORY`."""
    return [finding for finding in findings(body) if finding.tag == tag]
