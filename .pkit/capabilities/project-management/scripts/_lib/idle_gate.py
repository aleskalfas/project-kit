"""An author with an idle pull request starts no new work until it is dealt with
([project-management:DEC-094-idle-changes-gate-new-work]).

The commands that start a Task, `start-work` and the pool's take, `next-task`, ask
:func:`check` before anything is written (point 1). It reads the open pull requests
whose author is the account that runs it. Where the project runs seats, it keeps
those that close a Task the running clone's seat owns, since one person's account
often holds every seat; where it runs none, it keeps them all, those opened by hand
included. It judges each idle as
[project-management:DEC-092-idle-changes-leave-line] point 1 defines it, a draft too:
no work on it for the days ``idle_change_days`` sets, not held by a live change, and
waiting on no person. A draft is held by nothing, and where ``clash_checks`` is
``false`` there is no line, so nothing holds a change either.

A bypass, ``--bypass-idle "<reason>"`` for ``--bypass-idle-for`` whole days, is
posted as its audit on the Task being started (:func:`post_bypass`), naming each
pull request it passes over and the moment it ends. Until then the gate passes those
over for every start by the same account (point 2). It reads bypasses only from such
audits, posted unedited under the account that runs it within the last seven days,
on the Tasks assigned to the person whose work this is (:func:`read_bypasses`).

Whatever cannot be read leaves a pull request not idle, so the gate never refuses a
start on a guess; a bypass that cannot be read passes nothing over.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from _lib import audit, clashes, comment, idle_changes, instance_claims, topology, waits_key
from _lib.gh import gh_run

#: The bypass, and its companion that sets how many whole days it lasts (point 2,
#: [project-management:DEC-046-override-flag-convention] point 1).
BYPASS = "--bypass-idle"
BYPASS_FOR = "--bypass-idle-for"
#: How long a bypass lasts where its companion is not given, and at most.
DEFAULT_BYPASS_DAYS = 1
MOST_BYPASS_DAYS = 7

#: How far back the gate reads bypasses: no bypass lasts longer.
_READ_BACK = timedelta(days=MOST_BYPASS_DAYS)
#: The writer the audit's idempotency key names.
_WRITER = "idle-gate-bypass"
#: How the audit marks what it passes over, and until when, for the gate to read.
_MARKER_PREFIX = "<!-- pkit-idle-bypass "
_MARKER = _MARKER_PREFIX + "until={until} prs={prs} -->"
#: How many issues one page of the read of bypasses holds, and how many of each
#: one's latest comments it reads.
_PAGE = 50
_COMMENTS = 100

_BYPASS_QUERY = """
query($owner: String!, $repo: String!, $assignee: String!, $since: DateTime!, $after: String) {
  repository(owner: $owner, name: $repo) {
    issues(first: PAGE, after: $after, states: [OPEN, CLOSED],
           filterBy: {assignee: $assignee, since: $since}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        comments(last: COMMENTS) {
          nodes { body createdAt viewerDidAuthor includesCreatedEdit }
        }
      }
    }
  }
}
""".replace("PAGE", str(_PAGE)).replace("COMMENTS", str(_COMMENTS))


# ---- the command line --------------------------------------------------------------


def bypass_days(value: str) -> int:
    """A ``--bypass-idle-for``: a whole number of days, from one to seven."""
    try:
        days = int(value)
    except ValueError:
        days = 0
    if not DEFAULT_BYPASS_DAYS <= days <= MOST_BYPASS_DAYS:
        raise argparse.ArgumentTypeError(
            f"{value!r} is not a whole number of days from 1 to {MOST_BYPASS_DAYS}"
        )
    return days


def add_arguments(parser: argparse.ArgumentParser) -> None:
    """The bypass and its companion, on a command that starts a Task."""
    parser.add_argument(
        BYPASS,
        dest="bypass_idle",
        default=None,
        metavar="REASON",
        help=(
            "Start the Task although this account has idle pull requests of its own "
            "(bypassable-with-audit per DEC-014, DEC-094 point 2): the reason is posted on "
            "the Task as an audit comment, naming each pull request passed over and when "
            "the bypass ends, and later starts by this account pass them over until then."
        ),
    )
    parser.add_argument(
        BYPASS_FOR,
        dest="bypass_idle_for",
        type=bypass_days,
        default=None,
        metavar="DAYS",
        help=(
            f"How many whole days {BYPASS} lasts: {DEFAULT_BYPASS_DAYS} where not given, "
            f"at most {MOST_BYPASS_DAYS}."
        ),
    )


def argument_error(args: argparse.Namespace) -> str | None:
    """Why the bypass's arguments cannot be taken, or None."""
    reason = args.bypass_idle
    if reason is not None and not reason.strip():
        return f"{BYPASS} needs a reason."
    if args.bypass_idle_for is not None and reason is None:
        return f"{BYPASS_FOR} sets how long {BYPASS} lasts, so it needs {BYPASS}."
    return None


def handed_on(args: argparse.Namespace) -> list[str]:
    """The bypass's arguments, as a command that runs `start-work` hands them on."""
    if args.bypass_idle is None:
        return []
    days = [] if args.bypass_idle_for is None else [BYPASS_FOR, str(args.bypass_idle_for)]
    return [BYPASS, args.bypass_idle, *days]


# ---- what the gate finds -----------------------------------------------------------


@dataclass(frozen=True)
class Idle:
    """An idle pull request of the author's: its number, its title, whether it is a
    draft, and its last activity, the latest of its last commit, its last review or
    verdict and the moment it was last marked ready (DEC-092 point 1)."""

    number: int
    title: str
    draft: bool
    since: datetime

    def days(self, now: datetime) -> int:
        """How many whole days it has been idle at ``now``."""
        return max((now - self.since).days, 0)


@dataclass(frozen=True)
class Bypass:
    """One bypass read from its audit: the pull requests it passes over, by number,
    and the moment it ends."""

    numbers: frozenset[int]
    until: datetime


@dataclass(frozen=True)
class Gate:
    """What the gate found at ``now``: each idle pull request no bypass passes over;
    each one a bypass passes over, with the moment it ends; and each read that could
    not be made, a line each."""

    now: datetime
    idle: tuple[Idle, ...] = ()
    passed: tuple[tuple[Idle, datetime], ...] = ()
    notes: tuple[str, ...] = ()

    @property
    def refuses(self) -> bool:
        """Whether the start is refused, unless a bypass is given."""
        return bool(self.idle)

    def listed(self) -> list[str]:
        """Each idle pull request no bypass passes over, a line each."""
        return [f"PR #{pr.number}{_named(pr)}, idle {_days(pr.days(self.now))}" for pr in self.idle]

    def passed_lines(self) -> list[str]:
        """What the gate passed over, and until when, a line each."""
        return [
            f"  idle:      PR #{pr.number} is idle {_days(pr.days(self.now))}, passed over by a "
            f"bypass until {stamp(until)}"
            for pr, until in self.passed
        ]


def refusal(verb: str, number: int | None, gate: Gate, *, again: str) -> str:
    """The refusal of a start while ``gate`` finds idle pull requests: each with how
    long it has been idle, and the ways to deal with it (point 1). ``again`` is the
    command that starts the Task, which the bypass is given on."""
    task = f" #{number}" if number is not None else ""
    lines = [
        f"[refused] {verb}{task}: this account has pull requests of its own that have sat "
        "idle, so it starts no new work until each is dealt with (project-management "
        "DEC-094 point 1):",
        *(f"  - {line}" for line in gate.listed()),
        "  → finish it: push the work it still needs and mark it ready for review "
        "(`pkit pm review-work <Task>`)",
        "  → or close it, and send its Task back to Backlog or close the Task as won't-do",
        f'  → or, on the person\'s word, start anyway: `{again} {BYPASS} "<reason>" '
        f"[{BYPASS_FOR} <days>]`, {DEFAULT_BYPASS_DAYS} day where not given and at most "
        f"{MOST_BYPASS_DAYS}; the reason is posted on the Task, and later starts pass these "
        "over until it ends",
        "  Nothing was written.",
    ]
    return "\n".join(lines)


def stamp(moment: datetime) -> str:
    """A moment as the gate's lines name it, to the minute, in UTC."""
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _named(pr: Idle) -> str:
    said = [part for part in (pr.title, "a draft" if pr.draft else "") if part]
    return f" ({', '.join(said)})" if said else ""


def _days(days: int) -> str:
    return f"{days} day{'' if days == 1 else 's'}"


# ---- the check ---------------------------------------------------------------------


def read_days(capability_root: Path) -> idle_changes.Days:
    """The days of no work after which a pull request is idle, as the default branch
    holds them; ``0`` turns the gate off (point 3)."""
    return idle_changes.read_days(capability_root)


def runs_seats(capability_root: Path) -> bool | None:
    """Whether the default branch declares a topology of seats; None where it cannot
    be read."""
    try:
        return topology.read(capability_root) is not None
    except topology.Unresolved:
        return None


def now() -> datetime:
    return datetime.now(timezone.utc)


def check(
    capability_root: Path,
    config: dict[str, Any],
    *,
    clone: instance_claims.Clone | None,
    person: str,
) -> Gate:
    """The gate on a start by the account that runs it, the person whose work this is
    being ``person``, from the clone ``clone`` (None where it takes no part in
    instance ownership)."""
    at = now()
    days = read_days(capability_root)
    if days.days is None:
        return Gate(at, notes=(f"{days.said}, so no pull request is told idle",))
    if not days.on:
        return Gate(at)
    nodes = clashes.read_open(config)
    if isinstance(nodes, str):
        return Gate(at, notes=(f"the open pull requests could not be read ({nodes})",))
    quiet = _quiet([node for node in nodes if node.get("viewerDidAuthor") is True], days.days, at)
    counted, note = _counted(quiet, clone, capability_root, config)
    notes = () if note is None else (note,)
    judges = _Judges(nodes, days.days, at, config, capability_root)
    idle = [pr for pr, node in counted if judges.idle(node)]
    if not idle:
        return Gate(at, notes=notes)
    found = read_bypasses(config, person, at)
    if isinstance(found, str):
        notes = (*notes, f"the bypasses of this gate could not be read ({found})")
        found = []
    passed = [(pr, until) for pr in idle if (until := passed_until(found, pr.number, at))]
    over = {pr.number for pr, _until in passed}
    return Gate(at, tuple(pr for pr in idle if pr.number not in over), tuple(passed), notes)


def _signs(node: Mapping[str, Any]) -> idle_changes.Signs | None:
    """What the host's read of the pull request ``node`` says of whether it is idle."""
    place = clashes.place_of(node)
    return None if place is None else idle_changes.signs_of(node, place)


def _alone(
    number: int,
    signs: idle_changes.Signs,
    days: int,
    at: datetime,
    approved: idle_changes.Approved,
) -> bool:
    """Whether pull request ``number`` is idle, judged outside any line, as a draft is:
    nothing holds it."""
    judge = idle_changes.Judge([number], {number: signs}, days, at, _never, approved)
    return judge.idle(number)


def _never(*_args: object) -> bool:
    return False


def _quiet(
    nodes: Iterable[Mapping[str, Any]], days: int, at: datetime
) -> list[tuple[Idle, Mapping[str, Any]]]:
    """The pull requests ``nodes`` that had no work for ``days`` and wait on no
    review or finding of a person's: those of DEC-092 point 1's conditions that the
    host's read of each answers alone, before anything more is read."""
    found: list[tuple[Idle, Mapping[str, Any]]] = []
    for node in nodes:
        number = node.get("number")
        signs = _signs(node)
        if not isinstance(number, int) or signs is None:
            continue
        if _alone(number, signs, days, at, approved=_never):
            title = str(node.get("title") or "")
            found.append(
                (Idle(number, title, node.get("isDraft") is True, signs.last_activity), node)
            )
    return found


def _counted(
    quiet: list[tuple[Idle, Mapping[str, Any]]],
    clone: instance_claims.Clone | None,
    capability_root: Path,
    config: dict[str, Any],
) -> tuple[list[tuple[Idle, Mapping[str, Any]]], str | None]:
    """The pull requests of ``quiet`` the gate counts (point 1): where the project
    runs seats, those that close a Task the running clone's seat owns, and none where
    the clone holds no seat; where it runs none, all. Where whether it runs seats
    cannot be told, none counts, and a line says why."""
    if not quiet:
        return [], None
    if clone is None:
        seats = runs_seats(capability_root)
        if seats is None:
            return [], (
                "the topology could not be read from the default branch, so whether this "
                "clone's pull requests are a seat's cannot be told"
            )
        return ([], None) if seats else (quiet, None)
    if clone.holders is None:
        return quiet, None
    if clone.seat is None:
        return [], None
    owned: dict[int, bool] = {}

    def owns(task: int) -> bool:
        if task not in owned:
            owned[task] = _seat_owns(task, clone, config)
        return owned[task]

    return [(pr, node) for pr, node in quiet if any(owns(task) for task in _closes(node))], None


def _seat_owns(task: int, clone: instance_claims.Clone, config: dict[str, Any]) -> bool:
    """Whether the claim that holds Task ``task`` is this clone's seat's, folded as the
    clash guard folds it; False where it cannot be read."""
    resolution = instance_claims.read_owner(task, clone, config)
    if resolution is None or not resolution.claimants:
        return False
    return min(resolution.claimants) == clone.instance and clone.instance in resolution.owners


def _closes(node: Mapping[str, Any]) -> list[int]:
    """The numbers of the issues the pull request ``node`` closes."""
    issues = idle_changes.nodes_of(idle_changes.dig(node, "closingIssuesReferences", "nodes"))
    return [issue["number"] for issue in issues if isinstance(issue.get("number"), int)]


@dataclass
class _Judges:
    """Whether each pull request is idle, by DEC-092 point 1 whole: a draft, and any
    pull request where there is no line, alone; a change in line, against the changes
    ahead of it in its base's line, each line's judge made once."""

    nodes: Sequence[Mapping[str, Any]]
    days: int
    at: datetime
    config: dict[str, Any]
    capability_root: Path
    _lines: dict[str, idle_changes.Judge] = field(default_factory=dict[str, idle_changes.Judge])
    _line_on: bool | None = None

    def idle(self, node: Mapping[str, Any]) -> bool:
        number = node.get("number")
        base = str(node.get("baseRefName") or "")
        signs = _signs(node)
        if not isinstance(number, int) or signs is None:
            return False
        if node.get("isDraft") is True or not base or not self.line_on:
            approved = idle_changes.approved_by_gate(self.config, self.capability_root)
            return _alone(number, signs, self.days, self.at, approved)
        if base not in self._lines:
            line = clashes.line_of(self.nodes, base)
            self._lines[base] = clashes.line_judge(
                line, base, self.days, self.config, self.capability_root, tip=_tip_of(base)
            )
        return self._lines[base].idle(number)

    @property
    def line_on(self) -> bool:
        """Whether there is a line: the checks of clashes are on (DEC-090 point 11)."""
        if self._line_on is None:
            self._line_on = clashes.read_key(self.capability_root).state != waits_key.OFF
        return self._line_on


def _tip_of(base: str) -> Callable[[], str]:
    """The tip of ``base``, read the first time it is asked; nothing where it cannot
    be read, so no change into it is told held or idle by a test."""
    read: list[str] = []

    def tip() -> str:
        if not read:
            read.append(clashes.base_tip(base)[0])
        return read[0]

    return tip


# ---- the bypass --------------------------------------------------------------------


def passed_until(bypasses: Iterable[Bypass], number: int, at: datetime) -> datetime | None:
    """The latest moment a bypass that names pull request ``number`` ends, where one
    has not ended at ``at``; None where none passes it over."""
    ends = [bypass.until for bypass in bypasses if number in bypass.numbers and bypass.until > at]
    return max(ends) if ends else None


def bypasses_in(comments: Iterable[Mapping[str, Any]], at: datetime) -> list[Bypass]:
    """The bypasses the comments ``comments`` of one issue carry at ``at``: the audits
    this gate posts, unedited and under the account that reads them, posted within the
    last seven days. No bypass lasts past seven days from its audit. No I/O."""
    found: list[Bypass] = []
    key = f"{audit.AUDIT_KEY_PREFIX}{_WRITER}:"
    for said in comments:
        if not audit.is_own_unedited_comment(said):
            continue
        posted = idle_changes.instant(said.get("createdAt"))
        if posted is None or not at - _READ_BACK <= posted <= at:
            continue
        lines = [line.strip() for line in str(said.get("body") or "").splitlines()]
        marks = [line for line in lines if line.startswith(_MARKER_PREFIX) and line.endswith("-->")]
        if not marks or not any(line.startswith(key) for line in lines):
            continue
        fields = dict(
            item.split("=", 1)
            for item in marks[-1][len(_MARKER_PREFIX) : -3].split()
            if "=" in item
        )
        until = idle_changes.instant(fields.get("until"))
        numbers = frozenset(int(n) for n in fields.get("prs", "").split(",") if n.isdigit())
        if until is not None and numbers:
            found.append(Bypass(numbers, min(until, posted + _READ_BACK)))
    return found


def read_bypasses(config: dict[str, Any], person: str, at: datetime) -> list[Bypass] | str:
    """The bypasses posted on the Tasks assigned to ``person`` that changed within the
    last seven days, page by page; or why they could not be read."""
    since = (at - _READ_BACK).strftime("%Y-%m-%dT%H:%M:%SZ")
    found: list[Bypass] = []
    after: str | None = None
    while True:
        argv = ["gh", "api", "graphql", "-f", f"query={_BYPASS_QUERY}"]
        argv += ["-F", "owner={owner}", "-F", "repo={repo}"]
        argv += ["-f", f"assignee={person}", "-f", f"since={since}"]
        if after is not None:
            argv += ["-f", f"after={after}"]
        try:
            proc = gh_run(argv, config, check=False)
        except FileNotFoundError:
            return "`gh` is not on PATH"
        if proc.returncode != 0:
            said = [line for line in (proc.stderr or "").strip().splitlines() if line]
            return f"gh exited {proc.returncode}" + (f" ({said[-1]})" if said else "")
        try:
            payload = json.loads(proc.stdout or "null")
        except ValueError:
            return "gh's answer was not JSON"
        page = idle_changes.dig(payload, "data", "repository", "issues")
        issues = idle_changes.dig(page, "nodes")
        if not isinstance(issues, list):
            return "gh's answer names no issues"
        for issue in idle_changes.nodes_of(issues):
            found += bypasses_in(
                idle_changes.nodes_of(idle_changes.dig(issue, "comments", "nodes")), at
            )
        if idle_changes.dig(page, "pageInfo", "hasNextPage") is not True:
            return found
        cursor = idle_changes.dig(page, "pageInfo", "endCursor")
        if not isinstance(cursor, str) or not cursor:
            return "gh's answer gave no next page of issues"
        after = cursor


def bypass_body(
    capability_root: Path, number: int, reason: str, gate: Gate, until: datetime
) -> tuple[str, str]:
    """The audit a bypass posts on Task ``number``, and its idempotency key: the
    canonical reason line, then each pull request it passes over and the moment it
    ends (point 2)."""
    numbers = sorted(pr.number for pr in gate.idle)
    prs = ",".join(str(n) for n in numbers)
    ends = until.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    key = audit.audit_key(_WRITER, str(number), reason, prs, ends)
    said = (
        f"The idle gate passes over {'; '.join(gate.listed())} for every start by this "
        f"account until {stamp(until)} (project-management DEC-094 point 2)."
    )
    marker = _MARKER.format(until=ends, prs=prs)
    body = "\n\n".join((audit.render_audit_comment(capability_root, reason), said))
    return f"{body}\n{marker}\n\n{key}", key


def post_bypass(
    capability_root: Path,
    config: dict[str, Any],
    number: int,
    reason: str,
    days: int | None,
    gate: Gate,
) -> datetime | None:
    """Post the bypass's audit on Task ``number``, once, before the start writes
    anything else; the moment it ends, or None where it could not be posted. It is
    posted whatever the audit projection, since the gate reads it."""
    until = (gate.now + timedelta(days=days or DEFAULT_BYPASS_DAYS)).replace(microsecond=0)
    body, key = bypass_body(capability_root, number, reason.strip(), gate, until)
    if not comment.post_audit_once("issue", number, key, body, config, run=_gh):
        return None
    return until


def _gh(argv: list[str], config: dict[str, Any], **kwargs: Any) -> Any:
    """Every `gh` call of the bypass's audit, through the gh helper (DEC-023)."""
    return gh_run(argv, config, check=False)
