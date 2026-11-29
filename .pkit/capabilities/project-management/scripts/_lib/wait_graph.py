"""The graph of every issue's waits ([pkit:ADR-109] points 4 and 5).

[project-management:DEC-085-issue-waits] point 4 has the writer refuse a wait that
closes a loop of waits, and has each loop reported, whatever closed it. A loop is a
property of every issue's waits and children, so it is found here, over every issue
at once: in the writer's loop check, in the conversion of the existing sections, and
in the check of the project's waits a person or a schedule runs. Never in a gate
(ADR-109 point 4).

What the graph reads
--------------------
:meth:`Graph.read` lists every issue, open and closed, through the one read of
issues under the containment seam's ceiling, with each issue's links in the
listing (``waits.list_issues``), and judges the listing whole as the containment
seam judges its corpus (``containment.corpus_of``). Closed issues are read, since a
wait on an issue closed otherwise stays open, so a chain of waits can pass through
one. Each issue's typed lines come from its body in the listing. The reader the
graph is handed takes the listing as its own, so every read the graph makes
through it is made once a run: an issue's links read alone where the listing did
not carry them whole, a container's children, and whether an awaited issue's work
has landed.

Nothing is read upward. A container's children are resolved through
``containment.resolve_children`` only for the containers the checks reach: each
container that records a wait, and every container under it, for the waits the
issues under it inherit; and each container a search passes, for its wait on its
children. Which issues inherit a wait is read down from the container that records
it, through the seam that answers an issue's parents from the other end.

The edges
---------
An :class:`Edge` says that its source's work cannot land before its target's:

- :data:`WAIT`: a wait the source records, in either form, on an issue of this
  repository
- :data:`INHERITED`: a wait one of the source's ancestors records, which the
  source inherits (DEC-085 point 1)
- :data:`CHILD`: the source, a container, on one of its children, since a
  container reaches Done only once they have

A wait across an integration branch's edge is an edge to the awaited issue and one
to the branch's owner. A wait whose work has landed for its source is no edge, nor
is a child closed otherwise than as completed, or one whose work has landed. A
wait or a child whose end cannot be told is an edge that may hold: a search passes
it only once no chain of edges that hold closes the loop, and a loop that passes it
is one whose closing cannot be told.

Whether it is whole
-------------------
The graph is whole only where the listing is whole under the ceiling, each issue's
links were read whole, and each child set it needs resolved whole (ADR-109 point
4). :attr:`Graph.reasons` says each way the graph as a whole is not, and each
search says each read it needed that failed. A check that met either says so, and
reports no loop as absent.

The writer's waits
------------------
:meth:`Graph.wrote` records a wait the writer wrote or removed in this run, so a
command that writes several, as the conversion does, checks each against the graph
with the waits it wrote before, and two of them cannot close a loop between them
(ADR-109 point 5).
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from _lib import axis_labels, containment, waits
from _lib.lifecycle_inference import integration_slug

#: The fields the graph lists each issue with; its links come in the listing too.
FIELDS = "number,title,body,state,stateReason,labels,url"
#: The containment seam's ceiling, past which no listing is whole.
LIMIT = containment.CORPUS_CEILING

#: The kinds of edge.
WAIT = "wait"
INHERITED = "inherited"
CHILD = "child"

#: The kinds of wait the writer would refuse, as the check of the project's waits
#: reports them: the reader's kinds where it has one (``waits.KINDS``), and a
#: container's wait on an issue under it, which the writer refuses as a loop.
ON_ITSELF = waits.ON_ITSELF
NO_ISSUE = waits.NO_ISSUE
ON_ANCESTOR = waits.ON_ANCESTOR
UNDER = "on-an-issue-under-it"

_CLOSED = "CLOSED"
_COMPLETED = "COMPLETED"


@dataclass(frozen=True)
class Edge:
    """One edge of the graph: ``source`` waits on ``target``.

    ``holder`` is the issue that records the wait, the source itself or, for an
    inherited wait, the ancestor that records it; for a child, the container.
    ``awaited`` is the issue the wait names, which is ``target`` save across an
    integration branch's edge, where ``target`` is the branch's owner. ``end`` is
    ``waits.OPEN`` for an edge that holds, ``waits.UNKNOWN`` for one that may, with
    ``why``."""

    source: int
    target: int
    kind: str
    holder: int
    awaited: int
    end: str
    why: str | None = None

    @property
    def holds(self) -> bool:
        return self.end == waits.OPEN

    def says(self) -> str:
        """The edge in a sentence's clause."""
        if self.kind == CHILD:
            text = f"#{self.source} waits on its child #{self.target}"
        else:
            on = (
                f"#{self.awaited}"
                if self.target == self.awaited
                else f"#{self.target}, the owner of #{self.awaited}'s integration branch"
            )
            text = (
                f"#{self.source} waits on {on}"
                if self.kind == WAIT
                else f"#{self.source} inherits #{self.holder}'s wait on {on}"
            )
        if not self.holds:
            text += f" (whether this still holds cannot be told: {self.why})"
        return text


@dataclass(frozen=True)
class Loop:
    """A chain of edges, in order, each leading from the last one's target."""

    edges: tuple[Edge, ...]

    @property
    def holds(self) -> bool:
        """Whether every edge of the chain holds, so the loop is certain."""
        return all(edge.holds for edge in self.edges)

    @property
    def issues(self) -> tuple[int, ...]:
        found: list[int] = []
        for edge in self.edges:
            for number in (edge.source, edge.target):
                if number not in found:
                    found.append(number)
        return tuple(found)

    def says(self) -> str:
        return "; ".join(edge.says() for edge in self.edges)


@dataclass(frozen=True)
class Search:
    """What a search found: the chain it found, None where it found none, and each
    read it needed that failed, which leaves a chain it did not find untold."""

    loop: Loop | None
    untold: tuple[str, ...] = ()


@dataclass(frozen=True)
class Refused:
    """A wait an issue records that the writer would refuse, of one of the kinds
    above, in a sentence."""

    issue: int
    reference: str
    awaited: int | None
    kind: str
    detail: str


@dataclass(frozen=True)
class Report:
    """What the check of the project's waits found: each loop, each wait the writer
    would refuse, and each way the graph, or a read the check needed, was not
    whole."""

    loops: tuple[Loop, ...]
    refused: tuple[Refused, ...]
    reasons: tuple[str, ...]

    @property
    def whole(self) -> bool:
        return not self.reasons


class Graph:
    """Every issue's waits, parents and children, read at once. Built by
    :meth:`read`; its reads go through ``reader``, once a run."""

    def __init__(
        self,
        reader: waits.Reader,
        *,
        rows: dict[int, dict[str, Any]],
        here: str | None,
        reasons: Sequence[str] = (),
        links_listed: bool = True,
    ) -> None:
        self._reader = reader
        self._rows = rows
        self._here = here
        self._reasons: list[str] = list(reasons)
        self._links_listed = links_listed
        self._recorded: dict[int, tuple[waits.Recorded, ...]] = {}
        self._added: dict[int, list[int]] = {}
        self._removed: dict[int, set[int]] = {}
        self._inherit: dict[int, tuple[int, ...]] | None = None
        self._edges: dict[int, tuple[tuple[Edge, ...], tuple[str, ...]]] = {}
        self._under: dict[int, tuple[frozenset[int], tuple[str, ...]]] = {}
        self._ends: dict[tuple[int, str | None], tuple[str, str | None]] = {}

    @classmethod
    def read(
        cls,
        config: dict[str, Any],
        reader: waits.Reader,
        *,
        selection: axis_labels.WaitsSelection,
    ) -> Graph:
        """The graph of every issue, open and closed, listed under the containment
        seam's ceiling with each issue's links, and handed to ``reader`` as its
        listing of every issue."""
        listing = waits.list_issues(
            config, ["--state", "all", "--limit", str(LIMIT)], fields=FIELDS
        )
        corpus = containment.corpus_of(listing.listing, limit=LIMIT)
        if corpus is None:
            said = _last_line(listing.listing.stderr)
            return cls(
                reader,
                rows={},
                here=None,
                reasons=(
                    "the listing of every issue could not be read"
                    + (f" (gh said: {said!r})" if said else ""),
                ),
                links_listed=False,
            )
        reasons: list[str] = []
        if not corpus.complete:
            reasons.append(
                f"the listing of every issue reached the containment seam's ceiling of "
                f"{LIMIT} issues, so the issues past it were not read"
            )
        links_listed = listing.links != waits.UNLISTED
        if not links_listed and not selection.no_links:
            reasons.append(f"{listing.why}, so no issue's blocked-by links were read")
        reader.prime(listing)
        reader.use_corpus(corpus)
        rows: dict[int, dict[str, Any]] = {}
        here: str | None = None
        for row in corpus.rows:
            number = row.get("number")
            if isinstance(number, int) and not isinstance(number, bool):
                rows[number] = row
                here = here or waits.repository_of(str(row.get("url") or ""))
        return cls(reader, rows=rows, here=here, reasons=reasons, links_listed=links_listed)

    # ---- what the graph holds ------------------------------------------------------

    @property
    def reasons(self) -> tuple[str, ...]:
        """Each way the graph is not whole, as far as its reads have gone."""
        return tuple(self._reasons)

    @property
    def whole(self) -> bool:
        return not self._reasons

    def issues(self) -> tuple[int, ...]:
        """Every issue the listing holds, open and closed, by number."""
        return tuple(sorted(self._rows))

    def row(self, number: int) -> dict[str, Any] | None:
        """Issue ``number`` as the listing gives it, None where it does not hold it."""
        return self._rows.get(number)

    def is_open(self, number: int) -> bool:
        row = self._rows.get(number)
        return row is not None and str(row.get("state") or "").upper() == "OPEN"

    def recorded(self, number: int) -> tuple[waits.Recorded, ...]:
        """The waits issue ``number`` records, in either form, with those this run
        wrote and removed (:meth:`wrote`)."""
        if number not in self._recorded:
            self._recorded[number] = self._read_recorded(number)
        return self._recorded[number]

    def wrote(
        self, waiting: int, *, added: Sequence[int] = (), removed: Sequence[int] = ()
    ) -> None:
        """Record the waits on ``added`` the writer wrote for issue ``waiting``, and
        those on ``removed`` it removed, so every later check of this run counts
        them."""
        for number in added:
            self._removed.get(waiting, set()).discard(number)
            if number not in self._added.setdefault(waiting, []):
                self._added[waiting].append(number)
        for number in removed:
            self._removed.setdefault(waiting, set()).add(number)
            if number in self._added.get(waiting, []):
                self._added[waiting].remove(number)
        self._recorded.pop(waiting, None)
        self._inherit = None
        self._edges.clear()

    def under(self, number: int) -> tuple[frozenset[int], tuple[str, ...]]:
        """Every issue under issue ``number``, at any depth, read down through the
        containment seam, and each read that failed on the way."""
        if number not in self._under:
            self._under[number] = self._read_under(number)
        return self._under[number]

    # ---- the edges ---------------------------------------------------------------

    def edges(self, number: int) -> tuple[tuple[Edge, ...], tuple[str, ...]]:
        """The edges out of issue ``number``, and each read they needed that failed."""
        if number not in self._edges:
            self._edges[number] = self._read_edges(number)
        return self._edges[number]

    def _read_edges(self, number: int) -> tuple[tuple[Edge, ...], tuple[str, ...]]:
        found: list[Edge] = []
        untold: list[str] = []
        given = self._slug(number)
        found += self._wait_edges(number, number, WAIT, given, untold)
        for holder in self._inheritance().get(number, ()):
            found += self._wait_edges(number, holder, INHERITED, given, untold)
        known = self._reader.issue(number)
        if not isinstance(known, containment.UnreadIssue) and self._reader.may_contain(known):
            children = self._reader.children(number)
            if not children.complete:
                untold.append(
                    f"#{number}'s children could not be read in full ({children.incomplete_reason})"
                )
            for child in children.numbers:
                edge = self._child_edge(number, child, given)
                if edge is not None:
                    found.append(edge)
        return tuple(found), tuple(dict.fromkeys(untold))

    def _wait_edges(
        self, source: int, holder: int, kind: str, given: str | None, untold: list[str]
    ) -> list[Edge]:
        found: list[Edge] = []
        for wait in self.recorded(holder):
            if wait.awaited is None:
                continue
            targets = [wait.awaited]
            owner = self._owner(wait.awaited, given)
            if isinstance(owner, str):
                untold.append(owner)
            elif owner is not None:
                targets.append(owner)
            for target in targets:
                end, why = self._end(target, given)
                if end != waits.ENDED:
                    found.append(Edge(source, target, kind, holder, wait.awaited, end, why))
        return found

    def _child_edge(self, container: int, child: int, given: str | None) -> Edge | None:
        known = self._reader.issue(child)
        if isinstance(known, containment.UnreadIssue):
            why = f"#{child}'s record could not be read ({known.detail})"
            return Edge(container, child, CHILD, container, child, waits.UNKNOWN, why)
        if str(known.get("state") or "").upper() != _CLOSED:
            return Edge(container, child, CHILD, container, child, waits.OPEN)
        reason = known.get("stateReason")
        if reason is None:
            why = f"#{child} is closed, and its record does not say how it closed"
            return Edge(container, child, CHILD, container, child, waits.UNKNOWN, why)
        if str(reason).upper() != _COMPLETED:
            return None
        end, why = self._end(child, given)
        if end == waits.ENDED:
            return None
        return Edge(container, child, CHILD, container, child, end, why)

    def _owner(self, awaited: int, given: str | None) -> int | str | None:
        """The owner of the integration branch the awaited issue's body names, where
        a wait from an issue whose body names ``given`` crosses that branch's edge;
        None where it crosses none, or the owner is the awaited issue itself."""
        known = self._reader.issue(awaited)
        if isinstance(known, containment.UnreadIssue):
            return None
        slug = integration_slug(str(known.get("body") or ""))
        if slug is None or slug == given:
            return None
        owner = self._reader.owner_of(awaited, slug)
        if isinstance(owner, str):
            return f"#{awaited} is on `integration/{slug}`, and {owner}"
        return None if owner == awaited else owner

    def _end(self, number: int, given: str | None) -> tuple[str, str | None]:
        key = (number, given)
        if key not in self._ends:
            self._ends[key] = self._reader.end(number, given)
        return self._ends[key]

    def _slug(self, number: int) -> str | None:
        known = self._reader.issue(number)
        if isinstance(known, containment.UnreadIssue):
            return None
        return integration_slug(str(known.get("body") or ""))

    # ---- what each issue records -------------------------------------------------

    def _read_recorded(self, number: int) -> tuple[waits.Recorded, ...]:
        row = self._rows.get(number)
        base: tuple[waits.Recorded, ...] = ()
        if row is not None:
            lines = waits.section(str(row.get("body") or ""), own=number)
            links = self._reader.links(number) if self._links_listed else waits.Links(waits.ABSENT)
            if links.status == waits.FAILED:
                self._add_reason(f"#{number}'s blocked-by links could not be read: {links.why}")
            base = waits.recorded(lines, links, here=self._here)
        removed = self._removed.get(number, set())
        kept = [wait for wait in base if wait.awaited not in removed]
        have = {wait.awaited for wait in kept}
        kept += [
            waits.Recorded(f"#{target}", target, (waits.LINK,))
            for target in self._added.get(number, ())
            if target not in have
        ]
        return tuple(kept)

    def _inheritance(self) -> dict[int, tuple[int, ...]]:
        """For each issue under a container that records a wait, the containers
        above it whose waits it inherits."""
        if self._inherit is None:
            holders: dict[int, list[int]] = {}
            for number in sorted({*self._rows, *self._added}):
                if not any(wait.awaited is not None for wait in self.recorded(number)):
                    continue
                known = self._reader.issue(number)
                if isinstance(known, containment.UnreadIssue):
                    continue
                if not self._reader.may_contain(known):
                    continue
                under, untold = self.under(number)
                for why in untold:
                    self._add_reason(why)
                for issue in sorted(under):
                    holders.setdefault(issue, []).append(number)
            self._inherit = {issue: tuple(found) for issue, found in holders.items()}
        return self._inherit

    def _read_under(self, number: int) -> tuple[frozenset[int], tuple[str, ...]]:
        found: set[int] = set()
        untold: list[str] = []
        queue = deque([number])
        seen = {number}
        while queue:
            parent = queue.popleft()
            known = self._reader.issue(parent)
            if isinstance(known, containment.UnreadIssue):
                untold.append(f"#{parent}'s record could not be read ({known.detail})")
                continue
            if not self._reader.may_contain(known):
                continue
            children = self._reader.children(parent)
            if not children.complete:
                untold.append(
                    f"#{parent}'s children could not be read in full ({children.incomplete_reason})"
                )
            for child in children.numbers:
                if child not in seen:
                    seen.add(child)
                    found.add(child)
                    queue.append(child)
        return frozenset(found), tuple(dict.fromkeys(untold))

    def _add_reason(self, reason: str) -> None:
        if reason not in self._reasons:
            self._reasons.append(reason)

    # ---- searches ----------------------------------------------------------------

    def search(self, starts: Iterable[int], goals: set[int]) -> Search:
        """The shortest chain of edges from one of ``starts`` to one of ``goals``:
        through edges that hold where one does, else through edges that may hold
        too. A start among the goals is a chain of no edge."""
        starts = tuple(starts)
        untold: list[str] = []
        for holding_only in (True, False):
            path = self._walk(starts, goals, holding_only=holding_only, untold=untold)
            if path is not None:
                return Search(Loop(path), tuple(dict.fromkeys(untold)))
        return Search(None, tuple(dict.fromkeys(untold)))

    def _walk(
        self,
        starts: tuple[int, ...],
        goals: set[int],
        *,
        holding_only: bool,
        untold: list[str],
        within: set[int] | None = None,
    ) -> tuple[Edge, ...] | None:
        came: dict[int, Edge | None] = {start: None for start in starts}
        queue = deque(starts)
        while queue:
            number = queue.popleft()
            if number in goals:
                path: list[Edge] = []
                edge = came[number]
                while edge is not None:
                    path.append(edge)
                    edge = came[edge.source]
                return tuple(reversed(path))
            edges, failed = self.edges(number)
            untold.extend(failed)
            for edge in edges:
                if holding_only and not edge.holds:
                    continue
                if within is not None and edge.target not in within:
                    continue
                if edge.target not in came:
                    came[edge.target] = edge
                    queue.append(edge.target)
        return None

    def closes_loop(self, waiting: int | None, awaited: int, *, ancestors: Sequence[int]) -> Search:
        """Whether a wait of issue ``waiting`` on issue ``awaited`` closes a loop of
        waits (DEC-085 point 4, ADR-109 point 5): the awaited issue is under the
        waiting issue, or reaches, through a chain of edges, the waiting issue, an
        issue under it, which inherits the wait, or one of its ``ancestors``, which
        waits on what is under it. A Task not yet filed has no number: ``waiting``
        is None, and ``ancestors`` are the parents it is filed under and theirs."""
        untold: list[str] = []
        goals = set(ancestors)
        if waiting is not None:
            goals.add(waiting)
            under, failed = self.under(waiting)
            untold.extend(failed)
            goals |= under
        found = self.search((awaited,), goals)
        return Search(found.loop, tuple(dict.fromkeys([*untold, *found.untold])))

    # ---- the check of the project's waits ------------------------------------------

    def check(self) -> Report:
        """Each loop of the project's waits, and each wait the writer would refuse,
        wherever it was recorded (ADR-109 point 4)."""
        untold: list[str] = []
        refused = self._refused(untold)
        loops = self._loops(refused, untold)
        reasons = [*self._reasons, *(why for why in untold if why not in self._reasons)]
        return Report(tuple(loops), tuple(refused), tuple(dict.fromkeys(reasons)))

    def _refused(self, untold: list[str]) -> list[Refused]:
        found: list[Refused] = []
        for number in self.issues():
            for wait in self.recorded(number):
                why = self._refusal(number, wait, untold)
                if why is not None:
                    kind, detail = why
                    found.append(Refused(number, wait.reference, wait.awaited, kind, detail))
        return found

    def _refusal(
        self, number: int, wait: waits.Recorded, untold: list[str]
    ) -> tuple[str, str] | None:
        awaited = wait.awaited
        if awaited is None:
            return (
                NO_ISSUE,
                f"#{number}'s wait on {wait.reference} names no issue of this repository",
            )
        if awaited == number:
            return ON_ITSELF, f"#{number} waits on itself"
        if awaited not in self._rows:
            known = self._reader.issue(awaited)
            if isinstance(known, containment.UnreadIssue):
                if known.not_issue:
                    return (
                        NO_ISSUE,
                        f"#{number}'s wait on #{awaited} names no issue of this repository: "
                        f"{known.detail}",
                    )
                untold.append(
                    f"whether #{number}'s wait on #{awaited} names an issue of this repository "
                    f"could not be told: its record could not be read ({known.detail})"
                )
                return None
        above, failed = self._under_if_container(awaited)
        untold.extend(failed)
        if number in above:
            return ON_ANCESTOR, f"#{number} waits on #{awaited}, its own ancestor"
        below, failed = self._under_if_container(number)
        untold.extend(failed)
        if awaited in below:
            return (
                UNDER,
                f"#{number} waits on #{awaited}, which is under it and inherits the wait, so "
                "waits on itself",
            )
        return None

    def _under_if_container(self, number: int) -> tuple[frozenset[int], tuple[str, ...]]:
        known = self._reader.issue(number)
        if isinstance(known, containment.UnreadIssue) or not self._reader.may_contain(known):
            return frozenset(), ()
        return self.under(number)

    def _loops(self, refused: Sequence[Refused], untold: list[str]) -> list[Loop]:
        """One loop for each set of issues that wait on one another round, where a
        wait of it is not reported among the waits the writer would refuse."""
        reported = {(item.issue, item.awaited) for item in refused}
        sources = [
            number
            for number in self.issues()
            if any(wait.awaited is not None for wait in self.recorded(number))
        ]
        sources += sorted(self._inheritance())
        loops: list[Loop] = []
        for component in self._components(dict.fromkeys(sources), untold):
            inside = [
                edge
                for number in sorted(component)
                for edge in self.edges(number)[0]
                if edge.target in component and edge.kind != CHILD
            ]
            if not inside:
                continue
            if all((edge.holder, edge.awaited) in reported for edge in inside):
                continue
            loop = self._cycle(component, inside, untold)
            if loop is not None:
                loops.append(loop)
        return sorted(loops, key=lambda loop: loop.issues)

    def _cycle(self, component: set[int], inside: list[Edge], untold: list[str]) -> Loop | None:
        """A chain round ``component`` that starts with one of its waits, through
        edges that hold where one does."""
        first = sorted(inside, key=lambda edge: (not edge.holds, edge.source, edge.target))[0]
        if first.target == first.source:
            return Loop((first,))
        for holding_only in (True, False):
            back = self._walk(
                (first.target,),
                {first.source},
                holding_only=holding_only,
                untold=untold,
                within=component,
            )
            if back is not None:
                return Loop((first, *back))
        return None

    def _components(self, starts: Iterable[int], untold: list[str]) -> list[set[int]]:
        """The strongly connected sets of issues reached from ``starts``, each of more
        than one issue or of one that has an edge to itself (Tarjan's algorithm,
        walked without recursion)."""
        index: dict[int, int] = {}
        low: dict[int, int] = {}
        stack: list[int] = []
        on_stack: set[int] = set()
        found: list[set[int]] = []
        counter = 0
        for start in starts:
            if start in index:
                continue
            work: list[tuple[int, int]] = [(start, 0)]
            while work:
                number, at = work.pop()
                if at == 0:
                    index[number] = low[number] = counter
                    counter += 1
                    stack.append(number)
                    on_stack.add(number)
                edges, failed = self.edges(number)
                untold.extend(failed)
                targets = [edge.target for edge in edges]
                descended = False
                for position in range(at, len(targets)):
                    target = targets[position]
                    if target not in index:
                        work.append((number, position + 1))
                        work.append((target, 0))
                        descended = True
                        break
                    if target in on_stack:
                        low[number] = min(low[number], index[target])
                if descended:
                    continue
                if low[number] == index[number]:
                    component: set[int] = set()
                    while True:
                        member = stack.pop()
                        on_stack.discard(member)
                        component.add(member)
                        if member == number:
                            break
                    if len(component) > 1 or number in targets:
                        found.append(component)
                if work:
                    parent = work[-1][0]
                    low[parent] = min(low[parent], low[number])
        return found


def _last_line(text: str | None) -> str:
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return lines[-1] if lines else ""
