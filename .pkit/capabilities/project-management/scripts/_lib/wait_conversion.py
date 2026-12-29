"""Converting a project's existing ``## Dependencies`` sections into waits
([project-management:DEC-085-issue-waits] point 10, [pkit:ADR-109] points 3 and 5).

Before a project records waits, each issue's ``## Dependencies`` section names the
issues it relates to in prose. Only the section's author knows whether each is a
wait, so the conversion proposes, a person reviews, and only what the person
accepts is written.

The proposal
------------
:func:`propose` reads each open issue's section through the capability's one
section reader (``waits.section``, ``body_sections.references``), and sorts each
issue the section names:

- **proposed:** its line says that this issue waits on it, as in "after #N",
  "depends on #N", "needs #N" or "follows #N"
- **no wait:** the issue itself, its own ancestor, or an issue its line says waits
  on this one, as in "blocks #N" or "needed by #N"
- **unclear:** any other, such as an issue named for context, as in "#N: the
  record it builds on" or a line that says both. It becomes a wait only where the
  person makes it one.

A list item that says nothing of which issue waits on which takes what the line
that opens its list says, where that line names no issue and ends in a colon or is
a heading, as in "Depends on:" followed by a list of issues. A word that places an
issue sorts it where it comes before the issue on its line, or before an earlier
issue on the line that only a comma or an "and" parts from it.

Each proposed wait the writer would refuse is flagged, with why, read through the
writer's own checks (``Writer.check``), so a wait that closes a loop is flagged as
the writer would refuse it. A wait the issue already records, in either form, is
proposed no more. For each open Task that records no wait and is proposed none,
whether or not it has a section, the declaration that it waits for nothing is
proposed, unless it makes it already. So the conversion may run again: it proposes
nothing a run already wrote.

The file
--------
:func:`dump` writes the proposal as a YAML file for the person: each issue, each
issue its section names with how it was sorted, why, and the lines that name it,
each wait and each declaration with ``accept: false``. The person sets ``accept:
true`` on what they accept, may add a wait of their own, and may leave or remove
the rest. :func:`load` reads the file back, refusing the whole file where any part
of it does not read, so nothing of a file a person mistyped is written.

Writing what the person accepted
--------------------------------
:func:`apply` writes each accepted wait and declaration through the writer
(``wait_writes.Writer``), waits in the form the project selects, and leaves the
prose of each section as it stood. The writer checks each wait against the graph
with the waits it wrote before (``wait_graph.Graph.wrote``), so two accepted waits
cannot close a loop between them. :class:`Pacer` paces the writes beneath GitHub's
limits on requests that create content, 80 a minute and 500 an hour: it waits out
the minute's limit, and stops the run where the hour's is reached, saying when to
run it again. A run cut short is resumed by running it again, since a wait or a
declaration already written is written no more.
"""

from __future__ import annotations

import io
import re
import subprocess
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from _lib import body_sections, wait_graph, wait_writes, waits

#: How an issue a section names is sorted.
PROPOSED = "proposed"
NO_WAIT = "no-wait"
UNCLEAR = "unclear"

#: The version of the proposal's file.
VERSION = 1

#: The writes a run makes at most, a minute and an hour: beneath GitHub's limits on
#: requests that create content, 80 a minute and 500 an hour, which other work of
#: the same account shares.
PER_MINUTE = 60
PER_HOUR = 450
#: The writes one wait may take at most: the body, the link, and across an
#: integration branch's edge the link to the branch's owner.
WRITES_A_WAIT = 3

#: Words that place the issue they come before as one this issue waits on, and
#: words that place it as one that waits on this issue. The second are tried first,
#: so "a prerequisite for #N" is no "prerequisite: #N".
_BEFORE = re.compile(
    r"\b(?:(?P<waited_by>blocks|blocking|unblocks?|needed\s+by|required\s+by|"
    r"depended\s+on\s+by|waited\s+on\s+by|followed\s+by|precedes|before|enables|"
    r"prerequisite\s+(?:for|of)|waits?\s+on\s+this)"
    r"|(?P<waits_on>blocked\s+by|depends\s+on|dependent\s+on|depends|after|once|until|"
    r"needs?|requires?|waits?\s+(?:on|for)|builds?\s+on|rests?\s+on|follows?|following|"
    r"comes\s+after|prerequisites?))\b",
    re.IGNORECASE,
)
#: What alone may part two issues one word places: commas, an "and", an "or".
_PARTING = re.compile(r"^[\s,;/&]*(?:(?:and|or)\b[\s,]*)?$", re.IGNORECASE)
#: A list marker at a line's start.
_LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d{1,9}[.)])\s")


# ---- the proposal ---------------------------------------------------------------------


@dataclass(frozen=True)
class Named:
    """One issue a section names, as the proposal sorts it: :data:`PROPOSED`,
    :data:`NO_WAIT` or :data:`UNCLEAR`, why, the lines that name it, and, for a
    proposed wait, why the writer would refuse it, None where it would not."""

    number: int
    sort: str
    why: str
    lines: tuple[str, ...]
    refused: str | None = None


@dataclass(frozen=True)
class Proposal:
    """What the conversion proposes for one open issue: each issue its section
    names, and whether it proposes the declaration that the Task waits for nothing.
    ``note`` says why the declaration is not proposed where that is not plain."""

    issue: int
    title: str
    task: bool
    named: tuple[Named, ...]
    declare: bool = False
    note: str | None = None

    @property
    def proposed(self) -> tuple[Named, ...]:
        return tuple(named for named in self.named if named.sort == PROPOSED)


def propose(
    graph: wait_graph.Graph, writer: wait_writes.Writer, reader: waits.Reader
) -> list[Proposal]:
    """The proposal for each open issue the graph lists whose section names an
    issue it does not already wait on, or that is a Task the declaration is
    proposed for, as the module docstring says."""
    proposals: list[Proposal] = []
    for number in graph.issues():
        if not graph.is_open(number):
            continue
        row = graph.row(number) or {}
        proposal = _proposal(number, row, graph, writer, reader)
        if proposal.named or proposal.declare or proposal.note:
            proposals.append(proposal)
    return proposals


def _proposal(
    number: int,
    row: dict[str, Any],
    graph: wait_graph.Graph,
    writer: wait_writes.Writer,
    reader: waits.Reader,
) -> Proposal:
    body = str(row.get("body") or "")
    section = waits.section(body)
    recorded = {wait.awaited for wait in graph.recorded(number) if wait.awaited is not None}
    mentions = _mentions(section.lines)
    named: list[Named] = []
    for awaited, said in mentions.items():
        if awaited in recorded:
            continue
        lines = tuple(dict.fromkeys(line for _, line in said))
        sort, why = _sorted(number, awaited, [sort for sort, _ in said], graph)
        refused = writer.check(number, awaited) if sort == PROPOSED else None
        named.append(Named(awaited, sort, why, lines, refused))
    task = reader.kind(row) == "task"
    declare, note = False, None
    undeclared = task and not recorded and not section.declarations
    if undeclared and not any(item.sort == PROPOSED for item in named):
        if reader.links(number).status == waits.FAILED:
            note = (
                f"#{number}'s blocked-by links could not be read, so whether it records a "
                "wait cannot be told, and the declaration is not proposed"
            )
        else:
            declare = True
    return Proposal(number, str(row.get("title") or ""), task, tuple(named), declare, note)


def _mentions(lines: Sequence[str]) -> dict[int, list[tuple[str | None, str]]]:
    """Each issue the section's ``lines`` name, with what each line that names it
    says of it, :data:`PROPOSED`, :data:`NO_WAIT` or None for nothing, and the line.
    A typed line and the declaration are left out: the first is a wait recorded
    already, the second names none."""
    found: dict[int, list[tuple[str | None, str]]] = {}
    context: str | None = None
    for line in lines:
        kind = body_sections.kind_of(line, label=waits.LABEL)
        if kind is not None:
            continue
        refs = body_sections.references(line)
        if not refs:
            opens = line.rstrip().endswith(":") or line.lstrip().startswith("#")
            context = _said(line) if opens else None
            continue
        if not _LIST_ITEM.match(line):
            context = None
        start = 0
        previous: str | None = None
        for ref in refs:
            lead = line[start : ref.start]
            said = _said(lead)
            if said is None and previous is not None and _PARTING.match(lead):
                said = previous
            if said is None and start == 0:
                said = context
            found.setdefault(ref.number, []).append((said, line.strip()))
            previous, start = said, ref.end
    return found


def _said(text: str) -> str | None:
    """What the last word in ``text`` that places an issue says of the issue after
    it, or None where no word does."""
    last = None
    for match in _BEFORE.finditer(text):
        last = match
    if last is None:
        return None
    return NO_WAIT if last.group("waited_by") is not None else PROPOSED


def _sorted(
    number: int, awaited: int, said: Sequence[str | None], graph: wait_graph.Graph
) -> tuple[str, str]:
    """How issue ``number``'s section sorts issue ``awaited``, and why."""
    if awaited == number:
        return NO_WAIT, "the issue itself"
    under, _ = graph.under(awaited)
    if number in under:
        return NO_WAIT, f"#{awaited} is #{number}'s own ancestor"
    waits_on = PROPOSED in said
    waited_by = NO_WAIT in said
    if waits_on and waited_by:
        return (
            UNCLEAR,
            "its lines say both that the issue waits on it and that it waits on the issue",
        )
    if waits_on:
        return PROPOSED, f"its line says that #{number} waits on #{awaited}"
    if waited_by:
        return NO_WAIT, f"its line says that #{awaited} waits on #{number}"
    return UNCLEAR, "its line does not say which of the two waits on the other"


# ---- the file ---------------------------------------------------------------------------

HEADER = """\
# The waits each open issue's `## Dependencies` section means, as the conversion
# proposes them (project-management DEC-085 point 10). Nothing is written until you
# accept it: set `accept: true` on each wait and each declaration you accept, then run
#   pkit pm convert-waits --apply <this file>
# `sorted` says how the conversion read the lines that name the issue: `proposed`, the
# line says the issue waits on it; `no-wait`, the issue itself, its own ancestor, or an
# issue that waits on this one; `unclear`, anything else. `refused` says why the writer
# would refuse the wait. You may add a wait of your own as `- on: <N>` with
# `accept: true`. The prose of each section stays as it stands.
"""


def dump(proposals: Sequence[Proposal], reasons: Sequence[str] = ()) -> str:
    """The proposal as the YAML file a person reviews, nothing accepted."""
    document: dict[str, Any] = {"version": VERSION}
    if reasons:
        document["not_whole"] = list(reasons)
    issues: list[dict[str, Any]] = []
    for proposal in proposals:
        entry: dict[str, Any] = {"issue": proposal.issue, "title": proposal.title}
        entry["waits"] = [_wait_entry(named) for named in proposal.named]
        if proposal.task:
            entry["declare_nothing"] = {"proposed": proposal.declare, "accept": False}
        if proposal.note:
            entry["note"] = proposal.note
        issues.append(entry)
    document["issues"] = issues
    yaml = YAML()
    yaml.default_flow_style = False
    yaml.width = 4096
    out = io.StringIO()
    yaml.dump(document, out)
    return HEADER + out.getvalue()


def _wait_entry(named: Named) -> dict[str, Any]:
    entry: dict[str, Any] = {"on": named.number, "sorted": named.sort, "why": named.why}
    entry["lines"] = list(named.lines)
    if named.refused is not None:
        entry["refused"] = named.refused
    entry["accept"] = False
    return entry


@dataclass(frozen=True)
class Accepted:
    """What a person accepted in a proposal's file: each wait, as the waiting issue
    and the awaited one, and each issue whose declaration they accepted, in the
    file's order."""

    waits: tuple[tuple[int, int], ...]
    declarations: tuple[int, ...]

    @property
    def empty(self) -> bool:
        return not self.waits and not self.declarations


def load(text: str) -> Accepted | list[str]:
    """What the file ``text`` accepts, or each way it does not read, in which case
    nothing of it counts."""
    try:
        document = YAML(typ="safe").load(text)
    except YAMLError as exc:
        return [f"the file is not YAML: {exc}"]
    if not isinstance(document, dict):
        return ["the file holds no mapping"]
    problems: list[str] = []
    if document.get("version") != VERSION:
        problems.append(f"`version` is {document.get('version')!r}, not {VERSION}")
    issues = document.get("issues")
    if not isinstance(issues, list):
        return [*problems, "`issues` is not a list"]
    accepted_waits: list[tuple[int, int]] = []
    declarations: list[int] = []
    seen: set[int] = set()
    for position, entry in enumerate(issues, start=1):
        where = f"issue entry {position}"
        if not isinstance(entry, dict) or not _number(entry.get("issue")):
            problems.append(f"{where} names no issue number")
            continue
        number = int(entry["issue"])
        where = f"#{number}'s entry"
        if number in seen:
            problems.append(f"{where} appears more than once")
            continue
        seen.add(number)
        mine = _accepted_waits(entry.get("waits"), where, problems)
        declare = _accepted_declaration(entry.get("declare_nothing"), where, problems)
        if mine and declare:
            problems.append(
                f"{where} accepts a wait and the declaration that it waits for nothing, which "
                "do not stand together"
            )
        accepted_waits.extend((number, awaited) for awaited in mine)
        if declare:
            declarations.append(number)
    if problems:
        return problems
    return Accepted(tuple(accepted_waits), tuple(declarations))


def _accepted_waits(waits_: Any, where: str, problems: list[str]) -> list[int]:
    if waits_ is None:
        return []
    if not isinstance(waits_, list):
        problems.append(f"{where}: `waits` is not a list")
        return []
    found: list[int] = []
    for position, item in enumerate(waits_, start=1):
        if not isinstance(item, dict) or not _number(item.get("on")):
            problems.append(f"{where}: wait {position} names no issue in `on`")
            continue
        accept = item.get("accept", False)
        if not isinstance(accept, bool):
            problems.append(
                f"{where}: the wait on #{item['on']} has an `accept` that is not true or false"
            )
            continue
        if accept and int(item["on"]) not in found:
            found.append(int(item["on"]))
    return found


def _accepted_declaration(entry: Any, where: str, problems: list[str]) -> bool:
    if entry is None:
        return False
    if not isinstance(entry, dict):
        problems.append(f"{where}: `declare_nothing` is not a mapping")
        return False
    accept = entry.get("accept", False)
    if not isinstance(accept, bool):
        problems.append(f"{where}: `declare_nothing` has an `accept` that is not true or false")
        return False
    return accept


def _number(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


# ---- writing what the person accepted ------------------------------------------------------

GhCall = Callable[..., "subprocess.CompletedProcess[str]"]


class Pacer:
    """A ``gh`` call for the writer's writes, which paces them: at most
    :data:`PER_MINUTE` in any minute, waiting out the rest of the minute where the
    next would pass it, and, through :meth:`room`, at most :data:`PER_HOUR` in any
    hour."""

    def __init__(
        self,
        gh_call: GhCall,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        per_minute: int = PER_MINUTE,
        per_hour: int = PER_HOUR,
    ) -> None:
        self._gh_call = gh_call
        self._clock = clock
        self._sleep = sleep
        self._per_minute = per_minute
        self._per_hour = per_hour
        self._made: list[float] = []

    def __call__(
        self, argv: list[str], config: dict[str, Any], **kwargs: Any
    ) -> subprocess.CompletedProcess[str]:
        now = self._clock()
        recent = [at for at in self._made if now - at < 60]
        if len(recent) >= self._per_minute:
            self._sleep(60 - (now - recent[0]))
        self._made.append(self._clock())
        return self._gh_call(argv, config, **kwargs)

    @property
    def made(self) -> int:
        return len(self._made)

    def room(self, writes: int) -> bool:
        """Whether ``writes`` more writes stay within the hour's limit."""
        now = self._clock()
        return sum(1 for at in self._made if now - at < 3600) + writes <= self._per_hour

    def wait_for_room(self, writes: int) -> float:
        """How many seconds until ``writes`` more writes stay within the hour's limit."""
        now = self._clock()
        within = sorted(at for at in self._made if now - at < 3600)
        over = len(within) + writes - self._per_hour
        if over <= 0:
            return 0.0
        return 3600 - (now - within[over - 1])


@dataclass(frozen=True)
class Applied:
    """What a run of :func:`apply` did: each write's result, in order, and, where it
    stopped before the end, why, with when to run it again."""

    results: tuple[wait_writes.Written, ...]
    paused: str | None = None


def apply(accepted: Accepted, writer: wait_writes.Writer, pacer: Pacer) -> Applied:
    """Write each wait and declaration ``accepted`` holds through ``writer``, whose
    writes go through ``pacer``: each issue's waits in the file's order, then its
    declaration, until the hour's limit is reached."""
    results: list[wait_writes.Written] = []
    order: list[tuple[str, int, int]] = [
        ("wait", waiting, awaited) for waiting, awaited in accepted.waits
    ]
    order += [("declare", number, number) for number in accepted.declarations]
    for position, (what, waiting, awaited) in enumerate(order):
        needed = WRITES_A_WAIT if what == "wait" else 1
        if not pacer.room(needed):
            seconds = pacer.wait_for_room(needed)
            left = len(order) - position
            return Applied(
                tuple(results),
                paused=(
                    f"the run stopped before {left} of what was accepted, to stay beneath "
                    f"GitHub's limit of writes an hour: run the same command again in "
                    f"{max(1, round(seconds / 60))} minutes, and it writes the rest"
                ),
            )
        if what == "wait":
            results.append(writer.add(waiting, awaited))
        else:
            results.append(writer.declare(waiting))
    return Applied(tuple(results))
