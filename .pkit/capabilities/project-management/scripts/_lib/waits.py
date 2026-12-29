"""The waits seam's reader: one issue's waits, and whether its answer is whole
([pkit:ADR-109] points 1 to 3 and 6).

[project-management:DEC-085-issue-waits] records a *wait* in one of two forms: the
tracker's own blocked-by link, or a typed ``Blocked by: #N`` line in the issue's
``## Dependencies`` section. Every command that reads waits reads them here, and no
command reads a link, or a body, for waits itself (DEC-085 point 3).

The reader
----------
:class:`Reader` gives one issue's :class:`Answer`, whatever form the project selects
(:class:`axis_labels.WaitsSelection`, which its caller hands it: the seam reads no
configuration):

- **each wait,** the issue's own or an ancestor's, with the issue that records it,
  the awaited issue by its repository and number, the forms it was found in, and
  whether it is open, ended, or of an end the reader cannot tell
- **whether the issue declares** that it waits for nothing (``Blocked by: nothing``)
- **the issues its section names,** which readiness reads while the key is off
- **two verdicts,** on the issue's own waits and on its ancestors', each whole or
  not, and why not
- **findings,** facts of a kind naming the issues they concern (:data:`KINDS`)

It makes its own reads, since whether an answer is whole turns on how its reads were
made (ADR-035 point 5). It reads each issue on the chain once, through the
containment seam's record read, which gives its body and its native parent, and walks
to the ancestors only through :func:`containment.resolve_parent`, following every
parent in this repository it gives. A parent in another repository ends the walk, and
leaves the verdict on the ancestors not whole (ADR-109 point 5). A caller that counts
only the issue's own waits, as the merge gate does, asks for them alone, and the
reader walks no ancestor.

It sets no severity, and reads neither the key nor a role (ADR-109 point 6): each
caller decides what holds or refuses, and how hard (ADR-043).

When an awaited issue's work has landed
---------------------------------------
A wait ends once the awaited issue's work has landed for the issue that waits
(DEC-085 point 1):

- an issue lands once it has closed as completed. One closed otherwise leaves its
  wait open, and the reader reports it.
- a container lands once it has closed as completed and each of its children that
  closed as completed has landed. Its children come from
  :func:`containment.resolve_children`, handed the containment seam's listing of
  every issue, read once a run, with its completeness claim.
- where the awaited issue's body names an integration branch that the waiting
  issue's body does not, it lands only once the branch's owner has landed too: the
  topmost issue above it whose body names that branch, whose work lands once a merged
  pull request that brings the branch into the default branch names it as closed, and
  whose children count toward it by their own landing.

A closed issue whose record says nothing of how it closed, a record that could not be
read, children that could not be read in full or lie in another repository, and an
owner or a merge that could not be told, each leave the wait's end one the reader
cannot tell, and its verdict not whole.

Links, and a tracker without them
---------------------------------
One issue's links are read through REST, a hundred a page, every page. Where many
issues are read, their links come in the listing of issues that lists them
(:func:`list_issues`), the first 50 and their count, and :meth:`Reader.prime` takes
from each row the links it carries whole; an issue with more is read alone. Read
either way, one issue gives the same answer (ADR-109 point 4). `gh issue list` has
no field for links, so that listing is the one read of issues made through GraphQL
(``issue_list.list_issue_nodes``), with each issue's ``blockedBy`` connection in its
selection.

A read of links that fails is attributed by asking the tracker's GraphQL schema
whether its issue type has a ``blockedBy`` field (:func:`tracker_has_links`), at most
once a run, only after a failure, and never stored. Where it has none, the tracker
has no links: the absence is established, and the answer from the typed lines is
whole. Where it has one, or the schema could not be read, the read stays failed, save
where the project selects typed lines and declares that its tracker has no links,
whose declaration then answers it. No status, error text or GraphQL error code is
read as the absence (ADR-109 point 2).
"""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from _lib import axis_labels, body_sections, containment, default_branch, issue_list, wait_lines
from _lib.gh import gh_run
from _lib.lifecycle_inference import integration_slug
from _lib.structural_type import infer_structural_type

GhCall = Callable[..., "subprocess.CompletedProcess[str]"]

#: The section that holds an issue's typed lines and its declaration, and their label,
#: as the section writer builds them (``_lib/wait_lines``).
SECTION = wait_lines.SECTION
LABEL = wait_lines.LABEL

#: The forms a wait is found in (DEC-085 point 1).
LINK = "link"
LINE = "line"

#: A wait's end: open, ended, or an end the reader cannot tell.
OPEN = "open"
ENDED = "ended"
UNKNOWN = "unknown"

#: The kinds of finding (ADR-109 point 6), each a fact naming the issues it
#: concerns. A loop is the graph's to find, and the Tasks started under a container
#: the writer's to list.
UNDECLARED = "undeclared"
DECLARATION_BESIDE_WAIT = "declaration-beside-wait"
OTHER_FORM = "other-form"
CLOSED_NOT_LANDED = "closed-not-landed"
NO_ISSUE = "no-issue-of-the-repository"
ON_ITSELF = "on-itself"
ON_ANCESTOR = "on-ancestor"
NO_LINKS_FALSE = "no-links-declaration-false"
NO_LINKS_ANSWERED = "no-links-declaration-answered"
NOT_NAMED = "open-wait-not-named"
PARENTS_DISAGREE = "parents-disagree"
NEITHER = "line-names-neither"
KINDS = (
    UNDECLARED,
    DECLARATION_BESIDE_WAIT,
    OTHER_FORM,
    CLOSED_NOT_LANDED,
    NO_ISSUE,
    ON_ITSELF,
    ON_ANCESTOR,
    NO_LINKS_FALSE,
    NO_LINKS_ANSWERED,
    NOT_NAMED,
    PARENTS_DISAGREE,
    NEITHER,
)

#: The field of the one read of issues that carries each issue's links, and what a
#: listing says of them: listed in its rows, established absent, or not listed.
LINKS_FIELD = "blockedBy"
#: Each issue's links as a listing asks for them in its GraphQL selection: the
#: first 50 and their count.
LINKS_SELECTION = f"{LINKS_FIELD}(first:50){{totalCount nodes{{number url}}}}"
LISTED = "listed"
ABSENT = "absent"
UNLISTED = "unlisted"

#: How a read of one issue's links went: answered, the tracker established to have
#: none, a failed read the project's no-links declaration answered, or failed.
READ = "read"
DECLARED = "declared"
FAILED = "failed"

#: The question put to the tracker's schema after a failed read of links.
SCHEMA_QUERY = 'query{__type(name:"Issue"){fields{name}}}'

_COMPLETED = "COMPLETED"
_CLOSED = "CLOSED"
_TASK = "task"


# ---- the answer -----------------------------------------------------------------


@dataclass(frozen=True)
class Wait:
    """One wait the reader found.

    ``holder`` is the issue on the chain that records it: the issue read, or one of
    its ancestors (``inherited``). ``reference`` is the awaited issue as recorded,
    ``#12``, ``owner/repo#12`` or a URL, and ``awaited`` its number where it names an
    issue of this repository, None where it names none. ``forms`` are the forms it
    was found in. ``end`` is :data:`OPEN`, :data:`ENDED` or :data:`UNKNOWN`, and
    ``why`` says why its end cannot be told, or why a closed issue's wait stays open.
    """

    holder: int
    reference: str
    awaited: int | None
    forms: tuple[str, ...]
    end: str
    inherited: bool = False
    why: str | None = None


@dataclass(frozen=True)
class Verdict:
    """Whether an answer is whole, and each reason it is not."""

    reasons: tuple[str, ...] = ()

    @property
    def whole(self) -> bool:
        return not self.reasons


@dataclass(frozen=True)
class Finding:
    """A fact the reader found, of one of :data:`KINDS`, naming the issues it
    concerns, in a sentence."""

    kind: str
    issues: tuple[int, ...]
    detail: str


@dataclass(frozen=True)
class Answer:
    """One issue's waits, as :class:`Reader` gives them.

    ``ancestors`` is None where the caller asked for the issue's own waits alone."""

    issue: int
    waits: tuple[Wait, ...]
    declares_nothing: bool
    named: tuple[int, ...]
    own: Verdict
    ancestors: Verdict | None
    findings: tuple[Finding, ...]

    @property
    def own_waits(self) -> tuple[Wait, ...]:
        return tuple(wait for wait in self.waits if not wait.inherited)

    @property
    def inherited_waits(self) -> tuple[Wait, ...]:
        return tuple(wait for wait in self.waits if wait.inherited)

    def of_kind(self, kind: str) -> tuple[Finding, ...]:
        return tuple(finding for finding in self.findings if finding.kind == kind)


# ---- the section ------------------------------------------------------------------


def section(body: str, *, own: int | None = None) -> body_sections.Section:
    """The issue's ``## Dependencies`` section, read by the capability's one section
    reader for its typed lines and its declaration, with ``own``, the issue's own
    number, left out of the issues it names (ADR-109 point 7)."""
    return body_sections.read(body, SECTION, label=LABEL, own=own)


def section_names(body: str, *, own: int | None = None) -> tuple[int, ...]:
    """The issues the ``## Dependencies`` section names, as readiness reads them
    while the key is off (DEC-085 point 11)."""
    return section(body, own=own).named


# ---- the tracker's links --------------------------------------------------------


@dataclass(frozen=True)
class Linked:
    """One issue a link names: its repository, as the link places it, None where
    the link names none, and its number. ``record`` is what a REST read gave of the
    issue, in the shape of the containment seam's record, None where the link came
    from a listing."""

    repository: str | None
    number: int
    pull_request: bool = False
    record: dict[str, Any] | None = field(default=None, compare=False)


@dataclass(frozen=True)
class Links:
    """One issue's links, and how their read went (:data:`READ`, :data:`ABSENT`,
    :data:`DECLARED` or :data:`FAILED`), with why where it failed."""

    status: str
    items: tuple[Linked, ...] = ()
    why: str | None = None


@dataclass(frozen=True)
class Listing:
    """A listing of issues made through :func:`list_issues`, and what it says of
    their links: :data:`LISTED` in its rows, :data:`ABSENT` where the tracker was
    established to have none, or :data:`UNLISTED`, with why, where the listing that
    asked for them failed for another cause and was made again without them."""

    listing: issue_list.IssueListing
    links: str
    why: str | None = None


#: The run's answer to whether the tracker has blocked-by links, by host: asked at
#: most once a run, after a failed read, and never stored (ADR-109 point 2).
_schema: dict[str, bool | None] = {}


def forget_service_answers() -> None:
    """Forget the run's answer from the tracker's schema, as a new process holds
    none."""
    _schema.clear()


def _gh_call(
    argv: list[str], config: dict[str, Any], **kwargs: Any
) -> subprocess.CompletedProcess[str]:
    kwargs.setdefault("check", False)
    return gh_run(argv, config, **kwargs)


def tracker_has_links(config: dict[str, Any], *, gh_call: GhCall | None = None) -> bool | None:
    """Whether the tracker's issue type has a ``blockedBy`` field, as its GraphQL
    schema answers: True, False, or None where the schema could not be read. Asked
    at most once a run (ADR-109 point 2)."""
    gh = config.get("gh")
    host = str(gh.get("host") or "") if isinstance(gh, dict) else ""
    if host not in _schema:
        _schema[host] = _ask_schema(config, gh_call)
    return _schema[host]


def _ask_schema(config: dict[str, Any], gh_call: GhCall | None) -> bool | None:
    try:
        argv = ["gh", "api", "graphql", "-f", f"query={SCHEMA_QUERY}"]
        proc = (gh_call or _gh_call)(argv, config)
    except FileNotFoundError:
        return None
    if proc.returncode != 0:
        return None
    try:
        document = json.loads(proc.stdout or "")
        fields = document["data"]["__type"]["fields"]
    except (ValueError, KeyError, TypeError):
        return None
    if not isinstance(fields, list):
        return None
    names = {entry.get("name") for entry in fields if isinstance(entry, dict)}
    return LINKS_FIELD in names


def list_issues(
    config: dict[str, Any],
    *,
    state: str,
    limit: int,
    fields: str,
    gh_call: GhCall | None = None,
) -> Listing:
    """The one read of issues made through GraphQL (``issue_list.list_issue_nodes``),
    ``state`` and up to ``limit`` of them in ``fields``, with each issue's links asked
    for in it: the first 50 and their count (ADR-109 point 3).

    Where the listing that asked for links fails, the tracker's schema is asked
    whether it has them. Where it has none, the listing is made again without them,
    and says they are :data:`ABSENT`. Where it has them, or could not say, the
    listing is made again without them too, so its caller has its rows, and says
    they are :data:`UNLISTED`, and why: :meth:`Reader.prime` takes no links from
    it, and the reader reads each issue's links alone. A listing that fails without
    links is returned as it failed."""
    gh = gh_call or _gh_call

    def listed(selection: str) -> issue_list.IssueListing:
        return issue_list.list_issue_nodes(
            config, state=state, limit=limit, fields=fields, selection=selection, gh_call=gh
        )

    asked = listed(LINKS_SELECTION)
    if asked.rows is not None:
        return Listing(asked, LISTED)
    has = tracker_has_links(config, gh_call=gh)
    again = listed("")
    if has is False:
        return Listing(again, ABSENT)
    return Listing(
        again,
        UNLISTED,
        why=(
            "the listing of issues that asked for each issue's blocked-by links failed"
            + (f" {asked.why}" if asked.why else "")
            + f", and {_not_absent(has)}"
        ),
    )


def _not_absent(has: bool | None) -> str:
    if has is None:
        return "whether the tracker has blocked-by links could not be asked of its schema"
    return "the tracker's schema has blocked-by links, so the failure is not their absence"


def _first_line(text: str | None) -> str:
    """The first line `gh` printed, which says what failed; any after it only
    help."""
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return lines[0] if lines else ""


_REPOSITORY_URL = re.compile(r"/repos/(?P<repo>[^/]+/[^/]+)/?$")
_ISSUE_URL = re.compile(r"^https?://[^/]+/(?P<repo>[^/]+/[^/]+)/(?P<kind>issues|pull)/\d+/?$")


def _placed(repo: str | None) -> str | None:
    return repo if repo is not None and containment.is_repository_name(repo) else None


def _from_rest(entry: dict[str, Any]) -> Linked | None:
    """One issue a REST read of links lists, with its record."""
    number = entry.get("number")
    if not isinstance(number, int) or isinstance(number, bool):
        return None
    m = _REPOSITORY_URL.search(str(entry.get("repository_url") or ""))
    labels = [
        {"name": str(label.get("name", "")) if isinstance(label, dict) else str(label)}
        for label in entry.get("labels") or []
    ]
    record = {
        "title": str(entry.get("title") or ""),
        "body": str(entry.get("body") or ""),
        "labels": labels,
        "state": str(entry.get("state") or "").upper(),
        "stateReason": str(entry["state_reason"]).upper() if entry.get("state_reason") else None,
    }
    return Linked(
        repository=_placed(m.group("repo")) if m else None,
        number=number,
        pull_request="pull_request" in entry,
        record=record,
    )


def _from_listing(node: Any) -> Linked | None:
    """One issue a listing's links name, placed by its URL."""
    if not isinstance(node, dict):
        return None
    number = node.get("number")
    if not isinstance(number, int) or isinstance(number, bool):
        return None
    m = _ISSUE_URL.match(str(node.get("url") or ""))
    return Linked(
        repository=_placed(m.group("repo")) if m else None,
        number=number,
        pull_request=bool(m and m.group("kind") == "pull"),
    )


def _listed_links(row: Any) -> Links | None:
    """The links a listing's row carries, where it carries them whole: every one
    its count says it has. None otherwise, so the reader reads them alone."""
    carried = row.get(LINKS_FIELD) if isinstance(row, dict) else None
    if not isinstance(carried, dict):
        return None
    nodes, count = carried.get("nodes"), carried.get("totalCount")
    if not isinstance(nodes, list) or not isinstance(count, int) or len(nodes) != count:
        return None
    items = [_from_listing(node) for node in nodes]
    if any(item is None for item in items):
        return None
    return Links(READ, tuple(item for item in items if item is not None))


# ---- what an awaited issue's end turns on ----------------------------------------


@dataclass(frozen=True)
class _End:
    end: str
    why: str | None = None
    #: Where the awaited issue closed with its work not landed, a sentence saying so.
    unlanded: str | None = None


_ENDED = _End(ENDED)


@dataclass(frozen=True)
class _Merges:
    """The merged pull requests that bring an integration branch into the default
    branch: how many there are, and the issues they name as closed."""

    count: int
    closing: frozenset[int]


# ---- the reader -----------------------------------------------------------------


class Reader:
    """One run's reader of issues' waits. It reads each record, each issue's links,
    the listing of every issue and each child set at most once, however many issues
    it answers for.

    ``selection`` is the project's form of waits and its no-links declaration, from
    the substrate map's one parse. ``issue_types``, ``classification`` and
    ``substrate_map`` tell each issue's structural type, as the capability tells it
    everywhere (``_lib/structural_type``)."""

    def __init__(
        self,
        config: dict[str, Any],
        *,
        selection: axis_labels.WaitsSelection,
        issue_types: dict[str, Any],
        classification: dict[str, Any] | None = None,
        substrate_map: axis_labels.SubstrateMap | None = None,
    ) -> None:
        self._config = config
        self._selection = selection
        self._issue_types = issue_types
        self._classification = classification
        self._substrate_map = substrate_map
        self._records: dict[int, containment.IssueRecord | containment.UnreadIssue] = {}
        self._known: dict[int, dict[str, Any]] = {}
        self._links: dict[int, Links] = {}
        self._children: dict[int, containment.ChildResolution] = {}
        self._corpus: containment.IssueCorpus | None = None
        self._corpus_read = False
        self._owners: dict[tuple[int, str], int | str] = {}
        self._merged: dict[str, _Merges | str] = {}

    # ---- entries ---------------------------------------------------------------

    def prime(self, listing: Listing) -> None:
        """Take from a listing made through :func:`list_issues` the links each of its
        rows carries whole, so the reader reads them alone only for the rest, and
        what each row says of its issue's state, so an awaited issue the listing
        holds costs no read of its own."""
        for row in listing.listing.rows or ():
            number = row.get("number") if isinstance(row, dict) else None
            if not isinstance(number, int):
                continue
            if number not in self._records and "state" in row and "body" in row:
                self._known.setdefault(number, _row_record(row))
            if number in self._links:
                continue
            if listing.links == ABSENT:
                self._links[number] = Links(ABSENT)
            elif listing.links == LISTED:
                carried = _listed_links(row)
                if carried is not None:
                    self._links[number] = carried

    def read_listing(self, listing: Listing, *, own_only: bool = False) -> dict[int, Answer]:
        """The answer for each issue a listing holds, its links taken from the
        listing where it carries them whole (ADR-109 point 4)."""
        self.prime(listing)
        numbers = [
            row["number"]
            for row in listing.listing.rows or ()
            if isinstance(row, dict) and isinstance(row.get("number"), int)
        ]
        return {number: self.read(number, own_only=own_only) for number in numbers}

    def read(self, number: int, *, own_only: bool = False) -> Answer:
        """Issue ``number``'s waits, its two verdicts and its findings. With
        ``own_only``, its own waits alone: no ancestor is walked, and the answer
        gives no verdict on the ancestors."""
        findings: list[Finding] = []
        own: list[str] = []
        above: list[str] = []
        record = self._record(number)
        if isinstance(record, containment.UnreadIssue):
            why = f"#{number}'s record could not be read ({record.detail})"
            return Answer(
                issue=number,
                waits=(),
                declares_nothing=False,
                named=(),
                own=Verdict((why,)),
                ancestors=None if own_only else Verdict((why,)),
                findings=(),
            )
        body = str(record.issue.get("body") or "")
        mine = section(body, own=number)
        holders: list[tuple[int, containment.IssueRecord]] = [(number, record)]
        if not own_only:
            holders.extend(self._ancestors(number, record, above, findings))
        chain = {holder for holder, _ in holders}
        given = integration_slug(body)
        waits: list[Wait] = []
        for holder, held in holders:
            reasons = own if holder == number else above
            waits.extend(
                self._waits_of(holder, held, number, chain, given, mine, reasons, findings)
            )
        own_waits = [wait for wait in waits if not wait.inherited]
        declares = bool(mine.declarations)
        if declares and own_waits:
            _add(
                findings,
                Finding(
                    DECLARATION_BESIDE_WAIT,
                    (number,),
                    f"#{number} declares that it waits for nothing beside its waits, "
                    "which count; remove the declaration",
                ),
            )
        if not declares and not own_waits and not own and self._is_task(record.issue):
            _add(
                findings,
                Finding(
                    UNDECLARED,
                    (number,),
                    f"#{number} declares neither its waits nor that it waits for nothing "
                    f"(`{wait_lines.declaration_text()}` in its `## {SECTION}` section)",
                ),
            )
        return Answer(
            issue=number,
            waits=tuple(waits),
            declares_nothing=declares,
            named=mine.named,
            own=Verdict(tuple(own)),
            ancestors=None if own_only else Verdict(tuple(above)),
            findings=tuple(findings),
        )

    # ---- the chain -------------------------------------------------------------

    def _ancestors(
        self,
        number: int,
        record: containment.IssueRecord,
        above: list[str],
        findings: list[Finding],
    ) -> list[tuple[int, containment.IssueRecord]]:
        """Every ancestor in this repository, each read once, walked through the
        containment seam."""
        found: list[tuple[int, containment.IssueRecord]] = []
        seen = {number}
        queue: list[tuple[int, containment.IssueRecord]] = [(number, record)]
        while queue:
            child, held = queue.pop(0)
            resolution = containment.resolve_parent(
                self._config,
                issue_number=child,
                structural_type=self._kind(held.issue),
                issue_types=self._issue_types,
                record=held,
            )
            if resolution.native is not None and resolution.native.repository is not None:
                _add_reason(
                    above,
                    f"#{child}'s parent {resolution.native.ref} is in another repository, "
                    "whose waits are not read",
                )
            if resolution.fact is not None:
                _add(findings, Finding(PARENTS_DISAGREE, (child,), resolution.fact))
            for parent in resolution.local_parents:
                if parent in seen:
                    continue
                seen.add(parent)
                parent_record = self._record(parent)
                if isinstance(parent_record, containment.UnreadIssue):
                    _add_reason(
                        above,
                        f"#{child}'s parent #{parent}'s record could not be read "
                        f"({parent_record.detail})",
                    )
                    continue
                found.append((parent, parent_record))
                queue.append((parent, parent_record))
        return found

    def _waits_of(
        self,
        holder: int,
        record: containment.IssueRecord,
        issue: int,
        chain: set[int],
        given: str | None,
        mine: body_sections.Section,
        reasons: list[str],
        findings: list[Finding],
    ) -> list[Wait]:
        """The waits issue ``holder`` on ``issue``'s chain records, each with its end."""
        here = record.issue.get("repository")
        body = str(record.issue.get("body") or "")
        lines = section(body, own=holder) if holder != issue else mine
        links = self._links_of(holder)
        if links.status == FAILED:
            _add_reason(reasons, f"#{holder}'s blocked-by links could not be read: {links.why}")
        elif links.status == DECLARED:
            _add(
                findings,
                Finding(
                    NO_LINKS_ANSWERED,
                    (holder,),
                    f"#{holder}'s blocked-by links could not be read ({links.why}), and the "
                    f"project's `{axis_labels.NO_LINKS_KEY}: true` answered the read",
                ),
            )
        elif links.status == READ and self._selection.no_links:
            _add(
                findings,
                Finding(
                    NO_LINKS_FALSE,
                    (holder,),
                    f"the project declares `{axis_labels.NO_LINKS_KEY}: true`, yet #{holder}'s "
                    "blocked-by links were read, so the tracker has them",
                ),
            )
        for item in links.items:
            if item.record is not None and placed_here(item, here):
                self._known.setdefault(item.number, item.record)
        for line in lines.neither:
            _add(
                findings,
                Finding(
                    NEITHER,
                    (holder,),
                    f"#{holder}'s line `{line.strip()}` names neither an issue nor `nothing`, "
                    "so it is no wait and no declaration",
                ),
            )
        waits: list[Wait] = []
        for wait in recorded(lines, links, here=here):
            waits.append(
                self._wait(
                    holder, wait.reference, wait.awaited, wait.forms, issue, chain, given, mine,
                    reasons, findings,
                )
            )  # fmt: skip
        return waits

    def _wait(
        self,
        holder: int,
        reference: str,
        awaited: int | None,
        forms: tuple[str, ...],
        issue: int,
        chain: set[int],
        given: str | None,
        mine: body_sections.Section,
        reasons: list[str],
        findings: list[Finding],
    ) -> Wait:
        inherited = holder != issue
        if awaited is not None:
            known = self._issue(awaited)
            if isinstance(known, containment.UnreadIssue) and known.not_issue:
                awaited = None
        if awaited is None:
            why = f"#{holder}'s wait on {reference} names no issue of this repository"
            _add(findings, Finding(NO_ISSUE, (holder,), why))
            _add_reason(reasons, why)
            return Wait(holder, reference, None, forms, UNKNOWN, inherited, why)
        if awaited == holder:
            _add(findings, Finding(ON_ITSELF, (holder,), f"#{holder} waits on itself"))
        elif awaited == issue:
            _add(
                findings,
                Finding(
                    ON_ITSELF,
                    (holder, issue),
                    f"#{holder} waits on {reference}, which is under it and inherits the "
                    "wait, so waits on itself",
                ),
            )
        elif awaited in chain:
            whose = "its own ancestor" if holder == issue else f"an ancestor of #{issue}"
            _add(
                findings,
                Finding(ON_ANCESTOR, (holder, awaited), f"#{holder} waits on {reference}, {whose}"),
            )
        selected = LINK if self._selection.form == axis_labels.WAITS_NATIVE else LINE
        if selected not in forms:
            other = "a typed line" if selected == LINK else "a blocked-by link"
            how = (
                f"link #{holder} as blocked by {reference}"
                if selected == LINK
                else f"write `{wait_lines.typed_text(reference)}` in #{holder}'s "
                f"`## {SECTION}` section"
            )
            _add(
                findings,
                Finding(
                    OTHER_FORM,
                    (holder, awaited),
                    f"#{holder}'s wait on {reference} is recorded only as {other}, the form the "
                    f"project did not select: {how}, or remove it",
                ),
            )
        end = self._end(awaited, given, frozenset())
        if end.end == UNKNOWN and end.why is not None:
            _add_reason(reasons, end.why)
        if end.unlanded is not None:
            _add(findings, Finding(CLOSED_NOT_LANDED, (holder, awaited), end.unlanded))
        if end.end == OPEN and awaited != issue and awaited not in mine.named:
            _add(
                findings,
                Finding(
                    NOT_NAMED,
                    (issue, awaited),
                    f"#{issue}'s `## {SECTION}` section does not name {reference}, which "
                    f"#{holder} waits on, so the wait holds nothing while the key is off",
                ),
            )
        return Wait(holder, reference, awaited, forms, end.end, inherited, end.why or end.unlanded)

    # ---- an awaited issue's end ----------------------------------------------------

    def _end(self, number: int, given: str | None, seen: frozenset[int]) -> _End:
        """Whether issue ``number``'s work has landed for an issue whose body names
        the integration branch ``given``, or none (DEC-085 point 1)."""
        closed = self._closed_landed(number, given, seen)
        if closed.end != ENDED:
            return closed
        known = self._issue(number)
        assert not isinstance(known, containment.UnreadIssue)
        slug = integration_slug(str(known.get("body") or ""))
        if slug is None or slug == given:
            return _ENDED
        return self._across(number, slug, seen)

    def _closed_landed(self, number: int, given: str | None, seen: frozenset[int]) -> _End:
        """Whether issue ``number`` closed as completed and each of its children that
        closed as completed has landed."""
        known = self._issue(number)
        if isinstance(known, containment.UnreadIssue):
            return _End(UNKNOWN, f"#{number}'s record could not be read ({known.detail})")
        if known.get("state") != _CLOSED:
            return _End(OPEN)
        reason = known.get("stateReason")
        if reason is None:
            return _End(UNKNOWN, f"#{number} is closed, and its record does not say how it closed")
        if reason != _COMPLETED:
            how = str(reason).lower().replace("_", " ")
            return _End(
                OPEN,
                unlanded=(
                    f"#{number} closed as {how}, so its work has not landed and the wait on it "
                    "stays open: point the wait at the issue that carries the work, or remove it"
                ),
            )
        if not self._may_contain(known):
            return _ENDED
        return self._children_landed(number, given, seen | {number})

    def _children_landed(self, number: int, given: str | None, seen: frozenset[int]) -> _End:
        children = self._child_set(number)
        if not children.complete:
            return _End(
                UNKNOWN,
                f"#{number}'s children could not be read in full ({children.incomplete_reason})",
            )
        if children.foreign:
            refs = ", ".join(child.ref for child in children.foreign)
            return _End(
                UNKNOWN,
                f"#{number} has children in another repository ({refs}), whose landing is not read",
            )
        for child in children.numbers:
            if child in seen:
                continue
            known = self._issue(child)
            if isinstance(known, containment.UnreadIssue):
                return _End(
                    UNKNOWN,
                    f"#{number}'s child #{child}'s record could not be read ({known.detail})",
                )
            if known.get("state") != _CLOSED:
                continue
            if known.get("stateReason") is None:
                return _End(
                    UNKNOWN,
                    f"#{number}'s child #{child} is closed, and its record does not say how it "
                    "closed",
                )
            if known.get("stateReason") != _COMPLETED:
                continue
            landed = self._end(child, given, seen)
            if landed.end == UNKNOWN:
                return landed
            if landed.end == OPEN:
                return _End(
                    OPEN,
                    unlanded=(
                        f"#{number} closed as completed before its child #{child}'s work landed"
                    ),
                )
        return _ENDED

    def _across(self, number: int, slug: str, seen: frozenset[int]) -> _End:
        """Whether the owner of the integration branch ``slug``, above issue
        ``number``, has landed: a merged pull request bringing the branch into the
        default branch names it as closed, and its children have landed."""
        owner = self._owner(number, slug)
        if isinstance(owner, str):
            return _End(UNKNOWN, owner)
        merged = self._merges(slug)
        if isinstance(merged, str):
            return _End(UNKNOWN, merged)
        if owner not in merged.closing:
            return _End(OPEN)
        return self._children_landed(owner, slug, seen | {owner})

    def _owner(self, number: int, slug: str) -> int | str:
        """The owner of integration branch ``slug``: the topmost issue at or above
        ``number`` whose body names it, or why it cannot be told."""
        key = (number, slug)
        if key not in self._owners:
            self._owners[key] = self._walk_to_owner(number, slug)
        return self._owners[key]

    def _walk_to_owner(self, number: int, slug: str) -> int | str:
        cannot = f"the owner of `integration/{slug}` above #{number} cannot be told"
        current, seen = number, {number}
        while True:
            record = self._record(current)
            if isinstance(record, containment.UnreadIssue):
                return f"{cannot}: #{current}'s record could not be read ({record.detail})"
            resolution = containment.resolve_parent(
                self._config,
                issue_number=current,
                structural_type=self._kind(record.issue),
                issue_types=self._issue_types,
                record=record,
            )
            if resolution.native is not None and resolution.native.repository is not None:
                elsewhere = resolution.native.ref
                return f"{cannot}: #{current}'s parent {elsewhere} is in another repository"
            marked: list[int] = []
            for parent in resolution.local_parents:
                held = self._record(parent)
                if isinstance(held, containment.UnreadIssue):
                    return f"{cannot}: #{parent}'s record could not be read ({held.detail})"
                if integration_slug(str(held.issue.get("body") or "")) == slug:
                    marked.append(parent)
            if len(marked) > 1:
                names = ", ".join(f"#{parent}" for parent in marked)
                return f"{cannot}: #{current}'s parents {names} each name it"
            if not marked or marked[0] in seen:
                return current
            current = marked[0]
            seen.add(current)

    def _merges(self, slug: str) -> _Merges | str:
        """The merged pull requests that bring ``integration/<slug>`` into the default
        branch, or why they cannot be read."""
        if slug in self._merged:
            return self._merged[slug]
        answer: _Merges | str
        base = _default_branch(self._config)
        if base is None:
            answer = (
                f"which merge brought `integration/{slug}` into the default branch cannot be "
                "read: the default branch could not be told"
            )
        else:
            answer = self._read_merged(slug, base)
        self._merged[slug] = answer
        return answer

    def _read_merged(self, slug: str, base: str) -> _Merges | str:
        argv = [
            "gh", "pr", "list", "--state", "merged", "--base", base,
            "--head", f"integration/{slug}", "--json", "number,closingIssuesReferences",
            "--limit", "100",
        ]  # fmt: skip
        cannot = f"the merges of `integration/{slug}` into `{base}` could not be read"
        try:
            proc = _gh_call(argv, self._config)
        except FileNotFoundError:
            return f"{cannot}: `gh` is not on PATH"
        if proc.returncode != 0:
            said = _first_line(proc.stderr)
            return f"{cannot}: gh exited {proc.returncode}" + (f" ({said})" if said else "")
        try:
            rows = json.loads(proc.stdout or "")
        except ValueError:
            return f"{cannot}: gh's answer was not JSON"
        if not isinstance(rows, list) or len(rows) >= 100:
            return f"{cannot}: gh's answer was not a whole list of pull requests"
        closing: set[int] = set()
        for row in rows:
            refs = row.get("closingIssuesReferences") if isinstance(row, dict) else None
            for ref in refs if isinstance(refs, list) else ():
                number = ref.get("number") if isinstance(ref, dict) else None
                if isinstance(number, int) and not isinstance(number, bool):
                    closing.add(number)
        return _Merges(len(rows), frozenset(closing))

    # ---- reads the writer shares -----------------------------------------------

    def record(self, number: int) -> containment.IssueRecord | containment.UnreadIssue:
        """Issue ``number``'s record, read once a run through the containment seam."""
        return self._record(number)

    def ancestors(
        self, number: int
    ) -> tuple[tuple[tuple[int, containment.IssueRecord], ...], tuple[str, ...]]:
        """Every ancestor of issue ``number`` in this repository with its record, the
        nearest first, and why the walk is not whole, where it is not."""
        record = self._record(number)
        if isinstance(record, containment.UnreadIssue):
            return (), (f"#{number}'s record could not be read ({record.detail})",)
        above: list[str] = []
        found = self._ancestors(number, record, above, [])
        return tuple(found), tuple(above)

    def links(self, number: int) -> Links:
        """Issue ``number``'s links, read once a run, the failed read attributed."""
        return self._links_of(number)

    def owner_of(self, number: int, slug: str) -> int | str:
        """The owner of integration branch ``slug`` above issue ``number``: the
        topmost issue at or above it whose body names the branch, or why it cannot
        be told."""
        return self._owner(number, slug)

    def branch_merged(self, slug: str) -> bool | str:
        """Whether a merged pull request brought ``integration/<slug>`` into the
        default branch, or why that cannot be told."""
        merges = self._merges(slug)
        return merges if isinstance(merges, str) else merges.count > 0

    def kind(self, issue: dict[str, Any]) -> str | None:
        """The structural type of an issue's record, as the capability tells it."""
        return self._kind(issue)

    # ---- reads the graph shares --------------------------------------------------

    def use_corpus(self, corpus: containment.IssueCorpus) -> None:
        """Take ``corpus``, a listing of every issue the caller made, as this run's
        listing of every issue, so the reader lists them no more: the graph hands
        the reader its own listing (ADR-109 point 4). A listing already read stays."""
        if not self._corpus_read:
            self._corpus_read = True
            self._take(corpus)

    def issue(self, number: int) -> dict[str, Any] | containment.UnreadIssue:
        """What this run knows of issue ``number``: its record, a listing's row, or
        what a read of links gave of it, read only where none of those holds it."""
        return self._issue(number)

    def children(self, number: int) -> containment.ChildResolution:
        """Issue ``number``'s children, resolved once a run through the containment
        seam, handed this run's listing of every issue."""
        return self._child_set(number)

    def may_contain(self, issue: dict[str, Any]) -> bool:
        """Whether an issue may have children: a type that contains others, or a
        type that cannot be told."""
        return self._may_contain(issue)

    def end(self, number: int, given: str | None) -> tuple[str, str | None]:
        """Whether issue ``number``'s work has landed for an issue whose body names
        the integration branch ``given``, or none: :data:`OPEN`, :data:`ENDED` or
        :data:`UNKNOWN`, with why its end cannot be told, or why a closed issue's
        wait stays open (DEC-085 point 1)."""
        end = self._end(number, given, frozenset())
        return end.end, end.why or end.unlanded

    def forget(self, number: int) -> None:
        """Forget what this run read of issue ``number``'s record and links, after a
        write to it."""
        self._records.pop(number, None)
        self._known.pop(number, None)
        self._links.pop(number, None)

    # ---- reads -------------------------------------------------------------------

    def _record(self, number: int) -> containment.IssueRecord | containment.UnreadIssue:
        if number not in self._records:
            self._records[number] = containment.read_issue_record(self._config, issue_number=number)
        return self._records[number]

    def _issue(self, number: int) -> dict[str, Any] | containment.UnreadIssue:
        """What the reader knows of issue ``number``: its record, or what a REST read
        of links gave of it, which costs no read of its own."""
        if number in self._records:
            record = self._records[number]
            return record if isinstance(record, containment.UnreadIssue) else record.issue
        if number in self._known:
            return self._known[number]
        record = self._record(number)
        return record if isinstance(record, containment.UnreadIssue) else record.issue

    def _links_of(self, number: int) -> Links:
        if number not in self._links:
            self._links[number] = self._read_links(number)
        return self._links[number]

    def _read_links(self, number: int) -> Links:
        argv = [
            "gh", "api", "--paginate", "--slurp",
            f"repos/{{owner}}/{{repo}}/issues/{number}/dependencies/blocked_by?per_page=100",
        ]  # fmt: skip
        try:
            proc = _gh_call(argv, self._config)
        except FileNotFoundError:
            return self._failed("`gh` is not on PATH")
        if proc.returncode != 0:
            said = _first_line(proc.stderr)
            return self._failed(f"gh exited {proc.returncode}" + (f" ({said})" if said else ""))
        try:
            pages = json.loads(proc.stdout or "")
        except ValueError:
            return self._failed("gh's answer was not JSON")
        entries = _flatten(pages)
        if entries is None:
            return self._failed("gh's answer was not a list of issues")
        items = [_from_rest(entry) for entry in entries]
        if any(item is None for item in items):
            return self._failed("gh's answer listed an issue with no number")
        return Links(READ, tuple(item for item in items if item is not None))

    def _failed(self, why: str) -> Links:
        """A failed read of links, attributed by asking the tracker's schema."""
        has = tracker_has_links(self._config)
        if has is False:
            return Links(ABSENT)
        if self._selection.no_links:
            return Links(DECLARED, why=why)
        return Links(FAILED, why=f"{why}, and {_not_absent(has)}")

    def _child_set(self, number: int) -> containment.ChildResolution:
        if number not in self._children:
            corpus = self._every_issue()
            if corpus is None:
                self._children[number] = containment.resolve_children(
                    self._config, parent_number=number, corpus={}, corpus_complete=False
                )
            else:
                self._children[number] = containment.resolve_children(
                    self._config,
                    parent_number=number,
                    corpus=corpus.bodies,
                    corpus_complete=corpus.complete,
                )
        return self._children[number]

    def _every_issue(self) -> containment.IssueCorpus | None:
        """The containment seam's listing of every issue, read once a run, and the
        state and close of each issue it holds."""
        if not self._corpus_read:
            self._corpus_read = True
            self._take(
                containment.fetch_issue_corpus(
                    self._config, fields="number,title,body,state,stateReason,labels"
                )
            )
        return self._corpus

    def _take(self, corpus: containment.IssueCorpus | None) -> None:
        self._corpus = corpus
        for row in corpus.rows if corpus is not None else ():
            number = row.get("number")
            if isinstance(number, int) and number not in self._records:
                self._known.setdefault(number, _row_record(row))

    # ---- kinds -------------------------------------------------------------------

    def _kind(self, issue: dict[str, Any]) -> str | None:
        labels = [
            str(label.get("name", "")) if isinstance(label, dict) else str(label)
            for label in issue.get("labels") or []
        ]
        return infer_structural_type(
            str(issue.get("title") or ""),
            self._issue_types,
            classification=self._classification,
            labels=labels,
            substrate_map=self._substrate_map,
        )

    def _is_task(self, issue: dict[str, Any]) -> bool:
        return self._kind(issue) == _TASK

    def _may_contain(self, issue: dict[str, Any]) -> bool:
        """Whether the issue may have children: a type that contains others, or a
        type that cannot be told."""
        kind = self._kind(issue)
        if kind is None:
            return True
        entry = (self._issue_types.get("types") or {}).get(kind)
        return bool(entry.get("can_contain")) if isinstance(entry, dict) else True


# ---- helpers ----------------------------------------------------------------------


def _default_branch(config: dict[str, Any]) -> str | None:
    """The default branch's name, or None where the backbone cannot say it."""
    try:
        return default_branch.name(config)
    except default_branch.Unanswered:
        return None


def _flatten(pages: Any) -> list[Any] | None:
    """The entries of a paginated, slurped answer: a list of pages, each a list."""
    if not isinstance(pages, list):
        return None
    if all(isinstance(page, list) for page in pages):
        return [entry for page in pages for entry in page]
    if all(isinstance(entry, dict) for entry in pages):
        return pages
    return None


def _row_record(row: dict[str, Any]) -> dict[str, Any]:
    """A listing's row in the shape of the containment seam's record."""
    reason = row.get("stateReason")
    return {
        "title": str(row.get("title") or ""),
        "body": str(row.get("body") or ""),
        "labels": row.get("labels") or [],
        "state": str(row.get("state") or "").upper(),
        "stateReason": str(reason).upper() if reason else None,
    }


def _ref(item: Linked) -> str:
    if item.repository is None:
        return f"#{item.number}"
    return f"{item.repository}#{item.number}"


@dataclass(frozen=True)
class Recorded:
    """One wait an issue records, in either form or both: the awaited issue as
    recorded, its number where it names an issue of this repository, None where
    it names none, and the forms it was found in."""

    reference: str
    awaited: int | None
    forms: tuple[str, ...]


def recorded(
    lines: body_sections.Section, links: Links, *, here: str | None
) -> tuple[Recorded, ...]:
    """The waits one issue records: its links, read as ``links``, and the typed
    lines of its section, read as ``lines``, a wait found in both forms counting
    once (DEC-085 point 3). ``here`` is this repository's name, as the issue's
    record or a listing names it, None where neither names it."""
    found: dict[str, tuple[str, int | None, list[str]]] = {}

    def count(reference: str, awaited: int | None, form: str) -> None:
        key = f"#{awaited}" if awaited is not None else reference
        entry = found.setdefault(key, (reference, awaited, []))
        if form not in entry[2]:
            entry[2].append(form)

    for item in links.items:
        awaited = item.number if placed_here(item, here) else None
        count(f"#{item.number}" if awaited is not None else _ref(item), awaited, LINK)
    for typed in lines.typed:
        count(typed.reference if typed.issue is None else f"#{typed.issue}", typed.issue, LINE)
    return tuple(Recorded(ref, awaited, tuple(forms)) for ref, awaited, forms in found.values())


def placed_here(item: Linked, here: str | None) -> bool:
    """Whether a link names an issue of this repository: no pull request, and a
    repository that is this one's. A link that names no repository, or a
    ``here`` that names none, is placed here, as the containment seam places a
    sub-issue's number-only entry."""
    if item.pull_request:
        return False
    return item.repository is None or here is None or item.repository.lower() == here.lower()


def repository_of(url: str) -> str | None:
    """The repository an issue's URL names, ``owner/repo``, or None where it names
    none, as a listing's ``url`` field gives it."""
    m = _ISSUE_URL.match(url)
    return _placed(m.group("repo")) if m else None


def _add(findings: list[Finding], finding: Finding) -> None:
    if finding not in findings:
        findings.append(finding)


def _add_reason(reasons: list[str], reason: str) -> None:
    if reason not in reasons:
        reasons.append(reason)
