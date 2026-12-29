"""The ladder of the work: what is done, what runs now, what can start now and what
comes after, read from the tracker (#1548).

A person asks what is done and what remains. :func:`build` answers for each EPIC
asked about, from the tracker alone, with no list kept by hand:

- **Groups.** Each Feature or Umbrella under the EPIC, at any depth, is a group,
  and the Tasks directly under the EPIC are a group of their own. A group's steps
  are its Tasks, read down through the containment seam (``reader.children``).
- **Steps in plain words.** A step reads as its Task's title, without the title's
  ``[Task]`` prefix. Issue numbers are left to :func:`render`, which shows them only
  where asked.
- **One state for each step** (:data:`STATES`):

  - :data:`DONE`: closed as completed. A Task closed otherwise, such as not
    planned, is no step.
  - :data:`RUNNING`: in progress or in review, or closed by an open pull request
  - :data:`READY`: in Backlog, and nothing it waits on is open
  - :data:`AFTER`: it waits on an issue whose work has not landed
  - :data:`DECIDE`: it waits on a person's decision: it cites a record the branch
    its change merges into holds only as proposed, or does not hold yet, or it is in
    Todo, not yet scheduled
  - :data:`UNKNOWN`: what it waits on, or where it stands, cannot be told, so it is
    never shown as ready

- **What it waits on** is read as the pool reads it, by the key that turns on the
  checks of waits, as the copy at hand holds the default branch
  ([project-management:DEC-085-issue-waits] points 3 and 11, [pkit:ADR-109] point
  10): with the key off, each open issue the step's ``## Dependencies`` section
  names; with it on, each open wait of its own or its ancestors', through the waits
  seam's one reader, whose answer that is not whole, or a Task that declares
  nothing, leaves the step unknown. Where the key cannot be read, both readings
  count, so a step is ready only where both would take it.
- **Held.** A running step whose change, an open pull request that closes it, is
  held behind a change ahead of it in line, which it clashes with, says so, and by
  which change ([project-management:DEC-090-clashes-caught-before-review] point 6).
  The caller makes the test as the commands make it, and hands the holds in
  :attr:`Facts.held`. A running step whose change is idle and holds another says
  so, since the next test of the change it holds returns it to draft
  ([project-management:DEC-092-idle-changes-leave-line] point 2), from
  :attr:`Facts.idle`.
- **Side by side.** A step ready now that touches no file another open step
  touches can run beside the others. A step touches each file its
  ``## Implementation notes`` section names, and, where an open pull request closes
  it, each file that pull request changes. A step whose notes name no file touches
  none. Every path both steps name counts, a more cautious reading than
  [project-management:DEC-066-fold-tasks-that-share-a-file] point 1, which counts
  a file only where both Tasks change what is already in it.

The order inside a group follows the states, done first, save that a step that
waits comes after each step of its group it waits on, whatever that step's state,
where their waits do not run in a loop. A read that could not be made whole is said in
:attr:`View.reasons`, and the steps it touches are unknown, never ready.

Nothing here writes, and nothing here sets a severity: the ladder only shows.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Protocol

from _lib import body_sections, containment, decision_ids, provenance, waits, waits_key
from _lib.lifecycle_inference import integration_slug

#: The states of a step, in the order a group lists them.
DONE = "done"
RUNNING = "running"
READY = "ready"
AFTER = "after"
DECIDE = "decide"
UNKNOWN = "unknown"
STATES = (DONE, RUNNING, READY, AFTER, DECIDE, UNKNOWN)

#: What each state means, for the legend.
MEANINGS = {
    DONE: "its work is done",
    RUNNING: "running now: in progress, in review, or closed by an open pull request",
    READY: "can start now: nothing it waits on is still open",
    AFTER: "comes after the steps it names, whose work has not landed",
    DECIDE: (
        "waits on a person's decision: a record it cites is not accepted yet, "
        "or it is not scheduled yet"
    ),
    UNKNOWN: "what it waits on cannot be told, so it is not shown as ready",
}
#: What the marks on a ready step mean, for the legend.
SIDE_BY_SIDE = (
    "a ready step that touches no file another ready or running step touches, so it can "
    "run at the same time as them"
)
IN_TURN = (
    "a ready step that touches a file another ready or running step touches, so the two "
    "run one after the other"
)
HELD = (
    "a running step whose change clashes with a change ahead of it in line, so its review "
    "and merge wait until that change lands"
)
IDLE = (
    "a running step whose change has had no work for days and holds a change behind it, "
    "so the next test of that change returns it to draft"
)

#: The lifecycle states of an open Task that run now, and those the ladder reads.
RUNNING_STATES = ("in-progress", "review")
BACKLOG = "backlog"
TODO = "todo"

#: The section whose files a step touches.
NOTES = "Implementation notes"

_TASK = "task"
#: The states a step's issue settles, which nothing that holds a step changes.
_SETTLED = (DONE, RUNNING)
_GROUP_KINDS = ("feature", "umbrella")
_COMPLETED = "COMPLETED"
#: The statuses of a record that wait on a person: proposed, or not on the branch.
_UNDECIDED = ("proposed", None)

_PREFIX = re.compile(r"^\s*\[[^\]]*\]\s*")
_COMMENT = re.compile(r"<!--.*?-->")
_CODE_SPAN = re.compile(r"(`+)(.+?)\1")
#: A path as prose names it outside a code span: a folder and a file with its
#: extension, such as ``scripts/_lib/waits.py``.
_BARE_PATH = re.compile(r"(?<![\w/.:-])(?:[\w.-]+/)+[\w-][\w.-]*\.[A-Za-z][A-Za-z0-9]{0,7}\b")
#: A path as a code span holds it: a folder, or a file with its extension.
_SPAN_PATH = re.compile(r"^(?:\./)?(?:[\w.-]+/)*[\w.-]+(?:/|\.[A-Za-z][A-Za-z0-9]{0,7})$")


@dataclass(frozen=True)
class Untold:
    """A cited record whose status could not be told, and why."""

    why: str


#: The status of each record a step cites, as the branch its change merges into
#: holds it, :class:`Untold` for one whose status could not be told, or why none
#: could be read. A record it gives nothing for holds no step.
RecordStates = Callable[[Sequence[str], str | None], "Mapping[str, str | None | Untold] | str"]
#: For a step's issue, the reader of the statuses of the records it cites, as filing
#: reads them for that issue: ``wait_filing.record_states`` with ``issue``, which
#: gives no status for a record the issue's own branch changes (DEC-085 point 7).
RecordsFor = Callable[[int], RecordStates]


class Source(Protocol):
    """What the ladder reads of the tracker: the waits seam's reader
    (``waits.Reader``), which reads each issue, each child set and each answer once
    a run."""

    def issue(self, number: int) -> dict[str, Any] | containment.UnreadIssue: ...

    def children(self, number: int) -> containment.ChildResolution: ...

    def kind(self, issue: dict[str, Any]) -> str | None: ...

    def read(self, number: int, *, own_only: bool = False) -> waits.Answer: ...


@dataclass(frozen=True)
class Facts:
    """What :func:`build` reads besides the tracker's issues.

    ``key`` is the state of the key that turns on the checks of waits
    (``waits_key``). ``state_of`` gives an open Task's lifecycle state.
    ``still_open`` are the numbers of every open issue, for the key-off reading.
    ``prs`` are the open pull requests, each with the issues it closes and its
    files, or why they could not be read. ``records`` gives, for a step's issue,
    the reader of the status of the records the step cites, as filing reads them for
    that issue, None where nothing reads them. ``held`` gives, for a step whose
    change is held behind a change ahead of it in line, what holds it, in words.
    ``idle`` gives, for a step whose change is idle and holds another, what follows
    for it, in words."""

    source: Source
    key: str
    state_of: Callable[[int], str]
    still_open: Collection[int]
    prs: Sequence[Mapping[str, Any]] | str = ()
    records: RecordsFor | None = None
    held: Mapping[int, str] = field(default_factory=dict)
    idle: Mapping[int, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Awaited:
    """One issue a step comes after: its number, None where the wait names no issue
    of this repository, the wait as recorded, and the ancestor that records it where
    the step inherits it."""

    number: int | None
    reference: str
    through: int | None = None


@dataclass(frozen=True)
class Step:
    """One Task as a step of the ladder."""

    number: int
    words: str
    state: str
    after: tuple[Awaited, ...] = ()
    decide: tuple[str, ...] = ()
    unknown: tuple[str, ...] = ()
    files: tuple[str, ...] = ()
    #: Each other open step that touches a file this one touches, with the file.
    shares: tuple[tuple[int, str], ...] = ()
    #: The open issues a running step waits on, read only to order it.
    ordered_after: tuple[int, ...] = ()
    #: What holds a running step's change behind a change ahead of it, in words.
    held: str = ""
    #: What follows for a running step's change that is idle and holds another.
    idle: str = ""

    @property
    def side_by_side(self) -> bool:
        """Whether the step is ready now and touches no file another open step
        touches."""
        return self.state == READY and not self.shares

    @property
    def waits_on(self) -> tuple[int, ...]:
        """The issues the step comes after in the order of its group."""
        return (
            *(a.number for a in self.after if a.number is not None),
            *self.ordered_after,
        )


@dataclass(frozen=True)
class Group:
    """A container's Tasks as steps, in order."""

    number: int
    words: str
    steps: tuple[Step, ...]
    #: Whether the container is the EPIC itself, whose own Tasks the group holds.
    own: bool = False


@dataclass(frozen=True)
class Ladder:
    """One EPIC's groups."""

    number: int
    words: str
    groups: tuple[Group, ...]


@dataclass(frozen=True)
class View:
    """The ladders asked for, each way the reads behind them were not whole, and
    the words of every issue a step names."""

    ladders: tuple[Ladder, ...]
    reasons: tuple[str, ...] = ()
    words: Mapping[int, str] = field(default_factory=dict)

    @property
    def whole(self) -> bool:
        return not self.reasons


def words_of(title: str) -> str:
    """A title as plain words: without its leading ``[Type]`` prefix."""
    return _PREFIX.sub("", title, count=1).strip()


# ---- building ----------------------------------------------------------------------


def build(epics: Sequence[int], facts: Facts) -> View:
    """The ladder of each EPIC in ``epics``, from what ``facts`` reads."""
    reasons: list[str] = []
    words: dict[int, str] = {}
    shaped: list[tuple[int, str, list[tuple[int, str, bool, list[int]]]]] = []
    for epic in epics:
        known = facts.source.issue(epic)
        if isinstance(known, containment.UnreadIssue):
            _add(reasons, f"#{epic} could not be read ({known.detail})")
            continue
        words[epic] = words_of(str(known.get("title") or ""))
        shaped.append((epic, words[epic], _groups(epic, facts.source, reasons, words)))
    prs = _pull_requests(facts.prs, reasons)
    steps: dict[int, Step] = {}
    for *_, groups in shaped:
        for *_, numbers in groups:
            for number in numbers:
                if number not in steps:
                    step = _step(number, facts, prs)
                    if step is not None:
                        steps[number] = step
    _decisions(steps, facts, reasons)
    _shares(steps)
    for step in steps.values():
        for awaited in step.after:
            if awaited.number is not None and awaited.number not in words:
                words[awaited.number] = _issue_words(facts.source, awaited.number)
            if awaited.through is not None and awaited.through not in words:
                words[awaited.through] = _issue_words(facts.source, awaited.through)
    depth = _depths(steps)

    def order(step: Step) -> tuple[int, int, int]:
        return STATES.index(step.state), depth.get(step.number, 0), step.number

    ladders = tuple(
        Ladder(
            epic,
            epic_words,
            tuple(
                Group(
                    group,
                    group_words,
                    _ordered([steps[n] for n in numbers if n in steps], order),
                    own=own,
                )
                for group, group_words, own, numbers in groups
            ),
        )
        for epic, epic_words, groups in shaped
    )
    return View(ladders, tuple(reasons), words)


def _groups(
    epic: int, source: Source, reasons: list[str], words: dict[int, str]
) -> list[tuple[int, str, bool, list[int]]]:
    """The EPIC's groups, each its container, its words, whether it is the EPIC
    itself, and the numbers of its Tasks: the EPIC's own first, then each Feature or
    Umbrella as the walk down meets it."""
    groups: dict[int, list[int]] = {epic: []}
    queue = [epic]
    seen = {epic}
    while queue:
        container = queue.pop(0)
        children = source.children(container)
        if not children.complete:
            _add(
                reasons,
                f"the children of #{container} could not be read in full "
                f"({children.incomplete_reason})",
            )
        for child in children.numbers:
            if child in seen:
                continue
            seen.add(child)
            known = source.issue(child)
            if isinstance(known, containment.UnreadIssue):
                _add(reasons, f"#{child}, under #{container}, could not be read ({known.detail})")
                continue
            kind = source.kind(known)
            words[child] = words_of(str(known.get("title") or ""))
            if kind == _TASK:
                groups[container].append(child)
            elif kind in _GROUP_KINDS:
                groups[child] = []
                queue.append(child)
    return [
        (number, words[number], number == epic, numbers)
        for number, numbers in groups.items()
        if number != epic or numbers
    ]


@dataclass(frozen=True)
class _Prs:
    """The open pull requests, as the ladder reads them: the issues each closes,
    and the files each changes, by the issue it closes."""

    closing: frozenset[int]
    files: Mapping[int, tuple[str, ...]]


def _pull_requests(prs: Sequence[Mapping[str, Any]] | str, reasons: list[str]) -> _Prs:
    if isinstance(prs, str):
        _add(
            reasons,
            f"the open pull requests could not be read ({prs}), so a step a pull request "
            "closes reads as its state says, and the files they change are not counted",
        )
        return _Prs(frozenset(), {})
    closing: set[int] = set()
    files: dict[int, list[str]] = {}
    for pr in prs:
        closes = [
            ref["number"]
            for ref in pr.get("closingIssuesReferences") or ()
            if isinstance(ref, dict) and isinstance(ref.get("number"), int)
        ]
        changed = [
            entry["path"]
            for entry in pr.get("files") or ()
            if isinstance(entry, dict) and isinstance(entry.get("path"), str)
        ]
        for number in closes:
            closing.add(number)
            files.setdefault(number, []).extend(changed)
    return _Prs(frozenset(closing), {n: tuple(dict.fromkeys(f)) for n, f in files.items()})


def _step(number: int, facts: Facts, prs: _Prs) -> Step | None:
    """Task ``number`` as a step, or None where it closed otherwise than as
    completed."""
    known = facts.source.issue(number)
    if isinstance(known, containment.UnreadIssue):
        return Step(
            number, f"#{number}", UNKNOWN, unknown=(f"it could not be read ({known.detail})",)
        )
    words = words_of(str(known.get("title") or ""))
    body = str(known.get("body") or "")
    if str(known.get("state") or "").upper() != "OPEN":
        reason = known.get("stateReason")
        if reason is None or str(reason).upper() == _COMPLETED:
            return Step(number, words, DONE)
        return None
    files = tuple(dict.fromkeys([*notes_files(body), *prs.files.get(number, ())]))
    lifecycle = facts.state_of(number)
    after: list[Awaited] = []
    unknown: list[str] = []
    decide: list[str] = []
    if facts.key != waits_key.ON:
        for named in waits.section_names(body, own=number):
            if named in facts.still_open:
                _await(after, Awaited(named, f"#{named}"))
    if facts.key != waits_key.OFF:
        _by_waits(facts.source.read(number), after, unknown)
    if lifecycle in RUNNING_STATES or number in prs.closing:
        # A running step's waits only order it: its state is its issue's.
        ordered = tuple(dict.fromkeys(a.number for a in after if a.number is not None))
        held = facts.held.get(number, "")
        idle = facts.idle.get(number, "")
        return Step(
            number, words, RUNNING, files=files, ordered_after=ordered, held=held, idle=idle
        )
    if lifecycle == TODO:
        decide.append("it is not scheduled yet")
    elif lifecycle != BACKLOG:
        unknown.append("where it stands in its lifecycle cannot be told")
    step = Step(
        number,
        words,
        READY,
        after=tuple(after),
        decide=tuple(decide),
        unknown=tuple(unknown),
        files=files,
    )
    return replace(step, state=_settled(step))


def _by_waits(answer: waits.Answer, after: list[Awaited], unknown: list[str]) -> None:
    """What the waits seam's answer says of a step: each open wait it comes after,
    and each reason its answer is not whole (DEC-085 point 3)."""
    for wait in answer.waits:
        if wait.end == waits.OPEN:
            _await(
                after,
                Awaited(wait.awaited, wait.reference, wait.holder if wait.inherited else None),
            )
    if answer.of_kind(waits.UNDECLARED):
        unknown.append("it declares neither what it waits on nor that it waits for nothing")
    unknown.extend(
        f"its waits could not be read in full: {reason}" for reason in answer.own.reasons
    )
    if answer.ancestors is not None:
        unknown.extend(
            f"its ancestors' waits could not be read in full: {reason}"
            for reason in answer.ancestors.reasons
        )


def _await(after: list[Awaited], awaited: Awaited) -> None:
    if all(item.number != awaited.number or item.reference != awaited.reference for item in after):
        after.append(awaited)


def _decisions(steps: dict[int, Step], facts: Facts, reasons: list[str]) -> None:
    """Mark each open step that is not running with the records it cites that the
    branch its change merges into holds only as proposed, or does not hold yet, as
    filing reads them for the step's issue, and settle each step's state: after,
    then a person's decision, then unknown, then ready.

    Each step's reader is asked with every record the steps of its branch cite, so
    a reader that looks the records up once for each list of ids, as
    ``decision_ids.once`` does, looks them up once for each branch."""
    for slug, cited_by in _cited(steps, facts.source).items():
        if facts.records is None:
            break
        ids = list(dict.fromkeys(record for cited in cited_by.values() for record in cited))
        branch = f"`integration/{slug}`" if slug else "the default branch"
        for number, cited in cited_by.items():
            states = facts.records(number)(ids, slug)
            step = steps[number]
            if isinstance(states, str):
                _add(
                    reasons,
                    f"whether the records the steps cite are accepted on {branch} could not "
                    f"be read ({states})",
                )
                why = f"whether the records it cites are accepted could not be read ({states})"
                steps[number] = replace(step, unknown=(*step.unknown, why))
                continue
            untold: list[str] = []
            held: list[str] = []
            for record in cited:
                if record not in states:
                    continue
                status = states[record]
                if isinstance(status, Untold):
                    _add(
                        reasons,
                        f"whether {record} is accepted on {branch} could not be read "
                        f"({status.why})",
                    )
                    untold.append(f"whether {record} is accepted could not be read ({status.why})")
                elif status in _UNDECIDED:
                    held.append(_undecided(record, status, branch))
            steps[number] = replace(
                step, decide=(*step.decide, *held), unknown=(*step.unknown, *untold)
            )
    for number, step in steps.items():
        if step.state not in _SETTLED:
            steps[number] = replace(step, state=_settled(step))


def _cited(steps: Mapping[int, Step], source: Source) -> dict[str | None, dict[int, list[str]]]:
    """The records each open step that is not running cites, by the integration
    branch its body names, None for the default branch."""
    asked: dict[str | None, dict[int, list[str]]] = {}
    for number, step in steps.items():
        if step.state in _SETTLED:
            continue
        known = source.issue(number)
        if isinstance(known, containment.UnreadIssue):
            continue
        body = str(known.get("body") or "")
        cited = decision_ids.cited(body)
        if cited:
            asked.setdefault(integration_slug(body), {})[number] = cited
    return asked


def _settled(step: Step) -> str:
    """A step's state from what holds it: what it comes after first, then a person's
    decision, then what cannot be told; ready where nothing holds it."""
    if step.after:
        return AFTER
    if step.decide:
        return DECIDE
    return UNKNOWN if step.unknown else READY


def _undecided(record: str, status: str | None, branch: str) -> str:
    if status is None:
        return f"{record} is not on {branch} yet"
    return f"{record} is {status}, not accepted yet"


def _shares(steps: dict[int, Step]) -> None:
    """Mark each step ready now with each other open step, ready or running, that
    touches a file it touches."""
    active = [step for step in steps.values() if step.state in (READY, RUNNING)]
    for step in active:
        if step.state != READY:
            continue
        shares: list[tuple[int, str]] = []
        for other in active:
            if other.number == step.number:
                continue
            common = [path for path in step.files if path in other.files]
            if common:
                shares.append((other.number, common[0]))
        if shares:
            steps[step.number] = replace(step, shares=tuple(shares))


def _ordered(
    members: Sequence[Step], key: Callable[[Step], tuple[int, int, int]]
) -> tuple[Step, ...]:
    """A group's steps by ``key``, save that a step never comes before a step of the
    group it waits on, whatever their states: each place takes the first step by
    ``key`` whose waits inside the group are all placed. Where waits run in a loop,
    which the writer of waits refuses, the loop is broken at its first step by
    ``key``."""
    left = sorted(members, key=key)
    inside = {step.number for step in left}
    placed: set[int] = set()
    ordered: list[Step] = []
    while left:
        free = (
            step
            for step in left
            if all(
                awaited in placed
                for awaited in step.waits_on
                if awaited in inside and awaited != step.number
            )
        )
        chosen = next(free, left[0])
        ordered.append(chosen)
        placed.add(chosen.number)
        left.remove(chosen)
    return tuple(ordered)


def _depths(steps: Mapping[int, Step]) -> dict[int, int]:
    """For each step, how many steps of the ladder it comes after, one after
    another, so a step that waits lists after the step it waits on."""
    depth: dict[int, int] = {}

    def of(number: int, seen: frozenset[int]) -> int:
        if number in depth:
            return depth[number]
        step = steps.get(number)
        if step is None or number in seen:
            return 0
        below = [of(awaited, seen | {number}) + 1 for awaited in step.waits_on if awaited in steps]
        depth[number] = max(below, default=0)
        return depth[number]

    for number in steps:
        of(number, frozenset())
    return depth


def _issue_words(source: Source, number: int) -> str:
    known = source.issue(number)
    if isinstance(known, containment.UnreadIssue):
        return f"#{number}"
    return words_of(str(known.get("title") or "")) or f"#{number}"


def notes_files(body: str) -> tuple[str, ...]:
    """The files a Task's ``## Implementation notes`` section names, each once, in
    the order it first names them: a path in a code span, a folder or a file with
    its extension, and a path in prose that names a folder and a file with its
    extension. The section is found by the capability's one section reader."""
    text = provenance.strip_footer(body or "")
    lines = text.splitlines()
    found: list[str] = []
    for place in body_sections.locate(text, NOTES):
        for index in place.lines:
            line = _COMMENT.sub(" ", lines[index])
            for span in _CODE_SPAN.finditer(line):
                inner = span.group(2).strip()
                if _SPAN_PATH.match(inner) and "://" not in inner:
                    found.append(_path(inner))
            for match in _BARE_PATH.finditer(_CODE_SPAN.sub(" ", line)):
                found.append(_path(match.group(0)))
    return tuple(dict.fromkeys(found))


def _path(text: str) -> str:
    return text.removeprefix("./").rstrip("/")


def _add(reasons: list[str], reason: str) -> None:
    if reason not in reasons:
        reasons.append(reason)


# ---- rendering ---------------------------------------------------------------------


def render(view: View, *, numbers: bool = False, before_legend: Sequence[str] = ()) -> str:
    """The view for a person: each EPIC, each group and each step in plain words,
    its state marked, then ``before_legend``, such as the deferred builds
    (``_lib/build_listing``), then the legend. ``numbers`` adds each issue's number."""
    places: dict[int, tuple[int, int]] = {}
    for ladder in view.ladders:
        for group in ladder.groups:
            for index, step in enumerate(group.steps, start=1):
                places.setdefault(step.number, (group.number, index))
    out = ["The ladder of the work, read from the tracker"]
    if not view.whole:
        out.append("")
        out.append(
            "[partial] some reads were not whole, so what they touch is unknown or could "
            "not be told:"
        )
        out.extend(f"  - {reason}" for reason in view.reasons)
    if not view.ladders:
        out.append("")
        out.append("No EPIC to show.")
    width = max(len(state) for state in STATES) + 2
    for ladder in view.ladders:
        out.append("")
        out.append(_named(ladder.words, ladder.number, numbers))
        if not ladder.groups:
            out.append("  No step is filed under it yet.")
        for group in ladder.groups:
            heading = (
                "Filed under the EPIC itself"
                if group.own
                else _named(group.words, group.number, numbers)
            )
            out.append(f"  {heading}")
            if not group.steps:
                out.append("    No step is filed yet.")
            for index, step in enumerate(group.steps, start=1):
                tag = f"[{step.state}]".ljust(width)
                line = f"    {index:>2}. {tag} {_named(step.words, step.number, numbers)}"
                detail = _detail(step, group.number, places, view.words, numbers)
                out.append(line + (f" — {detail}" if detail else ""))
    if before_legend:
        out.append("")
        out.extend(before_legend)
    legend = [
        *((f"[{state}]", MEANINGS[state]) for state in STATES),
        ("side by side", SIDE_BY_SIDE),
        ("in turn", IN_TURN),
        ("held", HELD),
        ("idle", IDLE),
    ]
    column = max(len(label) for label, _meaning in legend)
    out.append("")
    out.append("Legend:")
    out.extend(f"  {label.ljust(column)}  {meaning}" for label, meaning in legend)
    return "\n".join(out)


def _named(words: str, number: int, numbers: bool) -> str:
    return f"{words} (#{number})" if numbers else words


def _detail(
    step: Step,
    group: int,
    places: Mapping[int, tuple[int, int]],
    words: Mapping[int, str],
    numbers: bool,
) -> str:
    parts: list[str] = []
    if step.state == RUNNING and step.held:
        parts.append(f"held: {step.held}")
    if step.state == RUNNING and step.idle:
        parts.append(f"idle: {step.idle}")
    if step.state == READY:
        if step.shares:
            parts.append(
                "in turn: "
                + "; ".join(
                    f"shares `{path}` with {_step_ref(other, group, places, words, numbers)}"
                    for other, path in step.shares
                )
            )
        else:
            parts.append("side by side")
    if step.after:
        parts.append(
            "after "
            + ", ".join(_awaited(item, group, places, words, numbers) for item in step.after)
        )
    if step.decide:
        parts.append("waits on a person's decision: " + "; ".join(step.decide))
    if step.unknown and step.state in (UNKNOWN, AFTER, DECIDE):
        parts.append("cannot be told: " + "; ".join(step.unknown))
    return " — ".join(parts)


def _awaited(
    item: Awaited,
    group: int,
    places: Mapping[int, tuple[int, int]],
    words: Mapping[int, str],
    numbers: bool,
) -> str:
    if item.number is None:
        said = f"{item.reference}, which names no issue of this repository"
    else:
        said = _step_ref(item.number, group, places, words, numbers)
    if item.through is not None:
        said += f", which {_quoted(item.through, words, numbers)} waits on"
    return said


def _step_ref(
    number: int,
    group: int,
    places: Mapping[int, tuple[int, int]],
    words: Mapping[int, str],
    numbers: bool,
) -> str:
    place = places.get(number)
    if place is not None and place[0] == group:
        return f"step {place[1]}" + (f" (#{number})" if numbers else "")
    return _quoted(number, words, numbers)


def _quoted(number: int, words: Mapping[int, str], numbers: bool) -> str:
    said = words.get(number, f"#{number}")
    return f"“{said}”" + (f" (#{number})" if numbers else "")
