"""Whether an issue's type may sit under its parent's — the containment graph
``schemas/issue-types.yaml`` declares, checked wherever a parent is written.

[project-management:DEC-005-linking-and-containment] fixes which type may sit
under which: each type's ``parent_issue_types`` lists the types it may sit
under, ``can_contain`` names the same edges from the parent's end, and the
schema's ``containment_invariants`` say in prose what the edges leave out (no
EPIC in an EPIC, no Feature in a Feature, no Umbrella in a Feature, no issue in
a Task). A filing or re-parent that breaks the graph is refused before anything
is written, at ``[validation-severity:hard-reject]``: no ``--bypass``, neither
verb exposes ``--force``, and no severity knob a ``hierarchy: advisory``
substrate-map could soften
([project-management:DEC-036-substrate-pluggable-adoption] D4).

Where it is checked:

- ``create-issue`` and ``set-field --parent`` refuse such a parent before they
  write a body, a native link or a label (:func:`check_parent` on
  :func:`read_parent`). ``create-issue`` without ``--parent`` holds the parent
  its body's first line asserts the same way (:func:`asserted_parent`).
- ``link-parent`` reports an issue whose first line names such a parent and
  does not link it (:func:`check_parent` on :func:`typed_parent`, from the
  parent's title and labels in the issue list it already holds).
- ``move-issue`` refuses to move an issue that already sits under such a
  parent, and names the re-parent that mends it (:func:`existing_parent`,
  :func:`mend_hint`). The one move it lets through, with a warning, is the move
  to done that follows a merged pull request, since the merge has already been
  made.
- ``validate-issue`` reports an issue already under one, at hard-reject, and
  never rewrites it (:func:`parent_findings`).

The two that judge an issue already filed judge the parent the containment
seam resolves for it (``containment.resolve_parent``): the native parent
wherever one was read, else the parent the first line asserts.

**One typing.** Every one of them tells an issue's type — the child's and the
parent's, a writer's and the validator's — through :func:`issue_type`, which
takes the substrate map as a required argument and asks it how the map binds
``type`` (``axis_labels.axis_expects_kit_labels``), never whether a map is
present ([project-management:DEC-062-axes-chosen-in-the-map] point 4). Where the
kit's own labels carry ``type`` — no map, or a map binding ``type`` with
``kit-label: true`` — the kit's prefixes, the kind-driven Task prefixes
(``[Bug]``, ``[Docs]``, …) and, for a title carrying none, the ``type:*`` label
tell it. Where the map binds ``type`` to a title prefix, only the map's prefixes
tell it, and the kit's are never read (ADR-026 point 2). A map that binds
``type`` any other way tells none. So a writer and the validator cannot judge
the same pair in two vocabularies.

**Outside the graph.** An issue whose type cannot be told — child or parent —
is not refused: a writer warns once that nothing was checked, the validator
and a move say nothing, and a legacy tree stays linkable. Two other parents
cannot be checked, and are told apart from it:

- a parent that **cannot be read** — nothing can be checked, so a writer
  refuses, ``validate-issue`` reports that it could not check, and a move goes
  on;
- a number that **names no issue here** — a pull request, or an issue
  transferred elsewhere — is no parent, so a writer refuses it,
  ``validate-issue`` reports that it could not check, and a move goes on.

A type whose first-line forms name no issue — an EPIC, whose container is a
milestone — takes no issue parent (:func:`takes_an_issue_parent`), so
``create-issue`` refuses its ``--parent``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import Enum
from typing import Any

from _lib import axis_labels, body_parent_ref, containment
from _lib.structural_type import infer_structural_type

SEVERITY_HARD_REJECT = "hard-reject"
SEVERITY_WARNING = "warning"

# The findings `parent_findings` reports, in the `body.parent-ref` family
# validate-issue reports the first line's form under.
LABEL_VIOLATION = "body.parent-ref.containment"
LABEL_UNCHECKED = "body.parent-ref.containment-unchecked"

# How a refusal names the record that fixes the graph.
_GRAPH = "the containment graph in issue-types.yaml (DEC-005)"

# What an untyped issue is, said after a warning that nothing was checked.
_OUTSIDE = "an issue whose type cannot be told is outside the containment graph"


class Verdict(Enum):
    """What :func:`check_parent` says of one parent.

    ALLOWED       — the child's type may sit under the parent's.
    REFUSED       — it may not.
    UNTYPED       — the child's type or the parent's cannot be told, so nothing
                    was checked.
    UNREAD        — the parent could not be read, so nothing could be checked.
    NOT_AN_ISSUE  — the number names no issue here (a pull request, or an issue
                    transferred elsewhere), so it is no parent.
    FOREIGN       — an issue already filed has a native parent in another
                    repository, whose type is not read from here
                    (:func:`judge_existing` alone).
    """

    ALLOWED = "allowed"
    REFUSED = "refused"
    UNTYPED = "untyped"
    UNREAD = "unread"
    NOT_AN_ISSUE = "not-an-issue"
    FOREIGN = "foreign"


@dataclass(frozen=True)
class ParentRead:
    """What one read of a parent says of its type.

    ``structural_type`` is ``None`` for an untyped parent, and for one that
    could not be read, which ``unread`` then says why; ``not_issue`` says the
    read found no issue numbered so here (``containment.UnreadIssue``).
    """

    number: int
    structural_type: str | None = None
    unread: str | None = None
    not_issue: bool = False


@dataclass(frozen=True)
class ParentCheck:
    """A parent held to the containment graph (:func:`check_parent`).

    ``message`` says why a parent is refused, unread, no issue or not checked,
    in a sentence a caller prints after its own prefix; ``None`` where it is
    allowed.
    """

    verdict: Verdict
    message: str | None = None

    @property
    def refuses(self) -> bool:
        """Whether a writer stops here: the parent is refused, unread, or no
        issue."""
        return self.verdict in (Verdict.REFUSED, Verdict.UNREAD, Verdict.NOT_AN_ISSUE)


def issue_type(
    title: str,
    issue_types: dict,
    *,
    classification: dict | None,
    substrate_map: Any | None,
    labels: Iterable[Any] | None = None,
) -> str | None:
    """An issue's structural type, as the containment graph tells it — the one
    typing, for the child and the parent alike, in every verb that checks.

    ``substrate_map`` is required, ``None`` where the project has none: a caller
    that does not pass it is a ``TypeError``, never a silent read of a mapped
    tracker in the kit's vocabulary. What the map binds ``type`` to decides,
    never whether a map is present (DEC-062 point 4). Where the kit's own labels
    carry ``type`` (``axis_labels.axis_expects_kit_labels``: no map, or a
    ``kit-label: true`` binding), the kit's prefixes tell it, then the
    kind-driven Task prefixes ``classification`` declares, then — for a title
    carrying none — the ``type:*`` label among ``labels`` (names, or the
    ``{"name": …}`` objects the tracker returns), which only ever tells a Task.
    Elsewhere the type is told only through the map's ``type`` title-prefix
    binding (``structural_type.infer_structural_type``'s first arm): a map that
    binds ``type`` any other way, or not at all, tells no type, and neither the
    kit's prefixes nor ``labels`` are consulted (ADR-026 point 2).
    """
    kit_labels = axis_labels.axis_expects_kit_labels("type", substrate_map)
    names = _label_names(labels) if kit_labels else None
    return infer_structural_type(
        title,
        issue_types,
        classification=classification,
        labels=names,
        substrate_map=substrate_map,
    )


def takes_an_issue_parent(issue_types: dict, child_type: str) -> bool:
    """Whether a writer's parent number names an issue for a child of this type:
    its ``parent_ref_form`` offers a form naming one. False for an EPIC, whose
    container is a milestone."""
    return body_parent_ref.form_names_an_issue(_form(issue_types, child_type))


def typed_parent(
    number: int,
    title: str,
    issue_types: dict,
    *,
    classification: dict | None,
    substrate_map: Any | None,
    labels: Iterable[Any] | None = None,
) -> ParentRead:
    """The parent ``number`` whose title (and labels) are in hand, typed by
    :func:`issue_type`."""
    parent_type = issue_type(
        title,
        issue_types,
        classification=classification,
        substrate_map=substrate_map,
        labels=labels,
    )
    return ParentRead(number, parent_type)


def read_parent(
    number: int,
    config: dict[str, Any],
    issue_types: dict,
    *,
    classification: dict | None,
    substrate_map: Any | None,
    record: containment.IssueRecord | containment.UnreadIssue | None = None,
) -> ParentRead:
    """Read parent ``number``'s record through the containment seam
    (``containment.read_issue_record``, one read) and type it
    (:func:`typed_parent`), its labels with it — or type the ``record`` the
    caller already holds, reading nothing. Quiet: a read that fails is
    returned as unread, with why, and a number that names a pull request or a
    transferred issue as no issue, for the caller to say."""
    if record is None:
        record = containment.read_issue_record(config, issue_number=number)
    if isinstance(record, containment.UnreadIssue):
        return ParentRead(number, unread=record.detail, not_issue=record.not_issue)
    return typed_parent(
        number,
        str(record.issue.get("title") or ""),
        issue_types,
        classification=classification,
        substrate_map=substrate_map,
        labels=record.issue.get("labels"),
    )


def check_parent(issue_types: dict, child_type: str | None, parent: ParentRead) -> ParentCheck:
    """Hold ``parent`` to the graph for a child of ``child_type`` (``None``: a
    child whose type cannot be told).

    A number that names no issue, and a parent that could not be read, are
    said first: neither is known to be an issue at all. Then a child or a parent
    whose type cannot be told is outside the graph. Otherwise the parent is
    refused where its type is not in the child type's ``parent_issue_types``,
    the message naming both types and the first-line forms the child's type
    allows.
    """
    n = parent.number
    child = _a(child_type) if child_type is not None else "this issue"
    if parent.not_issue:
        return ParentCheck(
            Verdict.NOT_AN_ISSUE,
            f"#{n} is not an issue in this repository — {parent.unread} — so {child} "
            "cannot sit under it",
        )
    if parent.unread is not None:
        return ParentCheck(
            Verdict.UNREAD,
            f"#{n} could not be read ({parent.unread}), so whether {child} may sit "
            "under it cannot be checked",
        )
    if child_type is None:
        return ParentCheck(
            Verdict.UNTYPED,
            f"this issue's type cannot be told, so whether it may sit under #{n} was not "
            f"checked ({_OUTSIDE})",
        )
    if parent.structural_type is None:
        return ParentCheck(
            Verdict.UNTYPED,
            f"#{n}'s type cannot be told, so whether {child} may sit under it was not "
            f"checked ({_OUTSIDE})",
        )
    if parent.structural_type in _parent_types(issue_types, child_type):
        return ParentCheck(Verdict.ALLOWED)
    return ParentCheck(
        Verdict.REFUSED,
        f"{child} may not sit under #{n}, which is {_a(parent.structural_type)}: "
        f"{child}'s parent is one of `{_form(issue_types, child_type).strip()}` — "
        f"{_GRAPH}. Choose a parent of one of those types, or change the issue's type",
    )


def asserted_parent(body: str, child_type: str | None, issue_types: dict) -> int | None:
    """The parent a body's first line asserts, for a check of the graph to hold
    — or ``None``.

    The check is a refusal, so a first line asserts a parent only under an
    issue type's own label (``body_parent_ref.type_labels``: ``EPIC``,
    ``Feature``, ``Umbrella``, ``Task``, matched exactly), in a form
    ``child_type`` allows or not — so ``Feature: #9`` on a Feature asserts #9,
    while ``Related: #45`` or ``Supersedes: #120`` asserts nothing, though every
    reader of the parent (the close gate among them) still takes the issue it
    names. A milestone line names no issue.
    """
    line = body_parent_ref.read_first_line(body, child_type, issue_types)
    if line.issue is None or line.label not in body_parent_ref.type_labels(issue_types):
        return None
    return line.issue


@dataclass(frozen=True)
class ExistingParent:
    """An issue already filed, its parent held to the graph (:func:`judge_existing`).

    ``issue`` is the issue, of ``child_type``. ``said`` names its parent and how
    it was found, as a clause a finding or a refusal opens with. ``check`` is the
    graph's verdict on that parent.
    """

    issue: int
    child_type: str
    said: str
    check: ParentCheck

    @property
    def refused(self) -> bool:
        """Whether the issue sits under a parent its type may not sit under."""
        return self.check.verdict is Verdict.REFUSED


def judge_existing(
    resolution: containment.ParentResolution,
    child_type: str | None,
    issue_types: dict,
    *,
    read: Callable[[int], ParentRead],
) -> ExistingParent | None:
    """An existing issue's parent, held to the graph — or ``None`` where there is
    none to judge.

    The parent judged is the one the containment seam resolves
    (``containment.resolve_parent``): the native parent wherever one was read —
    alone, where the first line names another, since a stale line is the
    seam's to settle, not a containment violation — else the parent the first
    line asserts (:func:`asserted_parent`'s rule: an issue type's own label),
    which is also the one judged where the issue's record could not be read. A
    native parent in another repository cannot be typed from here, and is
    judged :attr:`Verdict.FOREIGN`.

    ``read`` is asked for the parent's type once, only where there is a parent
    to judge and the child's type can be told: an issue whose type cannot be
    told is outside the graph, and ``None``.
    """
    if child_type is None:
        return None
    native = resolution.native
    issue = resolution.issue
    if native is not None and native.repository is not None:
        return ExistingParent(
            issue,
            child_type,
            f"#{issue}'s native parent is {native.ref}, in another repository",
            ParentCheck(
                Verdict.FOREIGN,
                f"whether {_a(child_type)} may sit under it was not checked",
            ),
        )
    if native is not None:
        number = native.number
        said = f"#{issue}'s native parent is #{number}"
    else:
        named = resolution.line.issue
        if named is None or resolution.line.label not in body_parent_ref.type_labels(issue_types):
            return None
        number = named
        said = f"the first line names #{number} as the parent"
        if resolution.unread is not None:
            said += f" (#{issue}'s record could not be read, so its native parent is not known)"
    return ExistingParent(
        issue, child_type, said, check_parent(issue_types, child_type, read(number))
    )


def existing_parent(
    config: dict[str, Any],
    issue_number: int,
    *,
    title: str,
    labels: Iterable[Any] | None,
    body: str,
    issue_types: dict,
    classification: dict | None,
    substrate_map: Any | None,
    read_record: Callable[[int], containment.IssueRecord | containment.UnreadIssue] | None = None,
) -> ExistingParent | None:
    """Issue ``issue_number``'s parent held to the graph, read from the tracker:
    the issue typed by :func:`issue_type` from ``title`` and ``labels``, its
    parent resolved through the containment seam (one read of its record, its
    ``body`` read for the first line only where that read fails), and the
    parent's type read once more (:func:`read_parent`), only where there is a
    parent to judge (:func:`judge_existing`). An issue whose type cannot be told
    is outside the graph, and nothing is read for it.

    ``read_record`` reads an issue's record in the seam's place
    (``containment.read_issue_record``), for a caller that reads the same
    records again and keeps each it has read."""
    if read_record is None:

        def read_record(number: int) -> containment.IssueRecord | containment.UnreadIssue:
            return containment.read_issue_record(config, issue_number=number)

    child_type = issue_type(
        title,
        issue_types,
        classification=classification,
        substrate_map=substrate_map,
        labels=labels,
    )
    if child_type is None:
        return None
    resolution = containment.resolve_parent(
        config,
        issue_number=issue_number,
        structural_type=child_type,
        issue_types=issue_types,
        record=read_record(issue_number),
        body=body,
    )
    return judge_existing(
        resolution,
        child_type,
        issue_types,
        read=lambda number: read_parent(
            number,
            config,
            issue_types,
            classification=classification,
            substrate_map=substrate_map,
            record=read_record(number),
        ),
    )


def mend_hint(existing: ExistingParent, issue_types: dict) -> str:
    """The re-parent that mends an issue under a parent its type may not sit
    under, as a sentence: the types it may sit under, and the ``set-field``
    command that moves it."""
    allowed = [_a(t) for t in _parent_types(issue_types, existing.child_type) if t != "milestone"]
    under = _either(allowed) if allowed else "a parent its type may sit under"
    return (
        f"Move #{existing.issue} under {under} first: "
        f"`pkit pm set-field {existing.issue} --parent <number>`"
    )


def parent_findings(
    existing: ExistingParent | None, issue_types: dict
) -> list[tuple[str, str, str]]:
    """``(severity, label, detail)`` findings for an existing issue's parent
    (:func:`judge_existing`) — reported, never rewritten.

    A refused parent is a hard-reject at every phase, since a move of the issue
    is refused for it (:func:`mend_hint` says how to mend it); one that could not
    be read, that is no issue, or that is in another repository is a warning
    that it was not checked, never a violation; an untyped one, or none, draws
    nothing.
    """
    if existing is None:
        return []
    check = existing.check
    if check.verdict is Verdict.REFUSED:
        detail = f"{existing.said}, and {check.message}. {mend_hint(existing, issue_types)}."
        return [(SEVERITY_HARD_REJECT, LABEL_VIOLATION, detail)]
    if check.verdict in (Verdict.UNREAD, Verdict.NOT_AN_ISSUE, Verdict.FOREIGN):
        joint = "so" if check.verdict is Verdict.FOREIGN else "but"
        return [(SEVERITY_WARNING, LABEL_UNCHECKED, f"{existing.said}, {joint} {check.message}.")]
    return []


def _label_names(labels: Iterable[Any] | None) -> list[str] | None:
    """Label names from names or ``{"name": …}`` objects, ``None`` for none."""
    if labels is None:
        return None
    names = [str(lbl.get("name", "")) if isinstance(lbl, dict) else str(lbl) for lbl in labels]
    return [name for name in names if name]


def _parent_types(issue_types: dict, child_type: str) -> list[str]:
    """The types ``issue_types`` lets ``child_type`` sit under."""
    entry = _entry(issue_types, child_type)
    parents = entry.get("parent_issue_types") if entry else None
    return [str(p) for p in parents] if isinstance(parents, list) else []


def _form(issue_types: dict, child_type: str) -> str:
    entry = _entry(issue_types, child_type)
    form = entry.get("parent_ref_form") if entry else None
    return str(form) if isinstance(form, str) else ""


def _entry(issue_types: dict, structural_type: str) -> dict | None:
    types = issue_types.get("types") if isinstance(issue_types, dict) else None
    entry = types.get(structural_type) if isinstance(types, dict) else None
    return entry if isinstance(entry, dict) else None


def _either(items: list[str]) -> str:
    """``items`` joined as a choice: a, b or c."""
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} or {items[-1]}"


def _a(noun: str) -> str:
    """``noun`` with its indefinite article: a task, an epic, an umbrella."""
    return f"{'an' if noun[:1].lower() in 'aeiou' else 'a'} {noun}"
