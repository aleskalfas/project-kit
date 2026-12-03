"""Decision-id collision detection across every id-space (Feature #162).

A decision record's `id` (e.g. `COR-001`, `PRJ-007`, `ADR-003`, `DEC-012`)
must be unique within its **id-space**. Hand-authoring two records with
the same id in parallel checkouts produces a collision that only surfaces
at merge — the DEC-032 incident this check exists to prevent. This module
scans every record, groups by id-space, and reports any id claimed by more
than one file.

The id-spaces (numbering is independent per space):

- **core** — `COR-NNN` under `.pkit/decisions/core/`.
- **project** — `PRJ-NNN` under `.pkit/decisions/project/`.
- **adr** — `ADR-NNN` at the overlay-resolved `<adr-records>` path
  (`.pkit/agents/project/overlay.yaml` → `adr-records[0]`; default
  `docs/architecture/decisions/`), mirroring `pkit new decision adr`.
- **per-capability DEC** — `DEC-NNN` under
  `.pkit/capabilities/<cap>/decisions/`. Uniqueness is scoped to each
  capability: two different capabilities may both hold `DEC-001` without
  collision; only same-capability duplicates count. Each capability is its
  own id-space, labelled `capability:<cap>`.

Rules are a separate identifier family with the same guarantee (COR-051
point 3): a rule id `RS-<SET>-NNN` is unique across every rule set the
location rule finds, so the check also reports a rule id claimed twice — by
two rule sets, or twice within one (`rule_sets.rule_id_collisions`), labelled
`rules`.

Each record's id is read from the YAML frontmatter `id:` field. As a cheap
secondary check, the frontmatter id is compared against the number encoded
in the filename (`<PREFIX>-NNN-<slug>.md`); a mismatch is reported as an
issue too — but the duplicate-id detection is the required behaviour.

The ADR path is resolved best-effort: if the overlay is absent or
misconfigured, ADR records simply aren't scanned (this check is not the
place to enforce overlay setup — `pkit new decision adr` already does, and
an adopter may legitimately have no ADRs). Collision detection over the
spaces that *do* resolve is unaffected. **What cannot be told is said,
never read as no folder** (ADR-110 point 1): where the tree holds no reader
of overlay values or no rule for comparing a repository path, or the overlay
does not read, the id pass reports one error that it cannot tell which
records the ADR id-space holds (`adr_folder_untold`), since the overlay may
name a folder no pass then scans.

**A synced copy is not checked** (COR-055 point 1). In a project that is not
the methodology's source, a core record and a kit-shipped capability's arrive
as synced copies, and an externally-sourced capability's do in any project
(`synced_record_test`). The project cannot mend them, since
the next sync overwrites an edit, so they are checked where they are authored.
Here no issue is reported on one: neither its id against its filename, nor an
id that only synced copies share. A synced copy is still read for its id. So a
project's own record that takes a synced copy's id is reported, on the
project's record, which is the one the project can change. The count of
records checked is the project's own.

**Revision narration is a warning, never an error** (`revision_narration`).
A record states what is true and is refined in place; git history is its
change log (`.pkit/decisions/README.md`, "Refining an accepted record").
Every record that is not superseded is read for the shapes that narrate a
revision instead: an amendment heading, an amendment marker, a revision
stamped with an issue number or a date, and change-log phrasing about what
the record once said. Each is a warning naming the file and line. It warns
for the reason ADR-058 gives reference drift (point 6, "Why drift warns"):
the shapes are read from prose, and a gate that fails on a heuristic reading
of prose fails for the wrong reasons. It is not a `report`, which ADR-058
point 2 keeps for what an owning record says is reported rather than judged —
narration is judged, since it breaks the README's rule. The two permitted
markers — a superseded-by line and a forward refinement pointer
(`(refinement per <record>)`) — match none of the shapes. Fenced code and
inline code are quoted material and are not read. A superseded record is
preserved as it stood, so it is not read either. Nor is a record that arrives
here as a synced copy — a core record or a kit-shipped capability's, in a
project that is not the methodology's source, or an externally-sourced
capability's, in any project (`synced_record_test`, which asks
`is_synced_copy` of the tree's `.pkit/lifecycle/ownership.py`): it is refined
where it is authored, and an edit here would be overwritten by the next sync.
A tree without that module has every record read.

**A record's points are checked too** (`point_findings`, COR-058 point 7),
over the same records as narration: a synced copy and a superseded record
are left out. Each record is read once by `record_points.read_points`, and
each stub is held to its entry by `record_points.hold_stubs`, so no second
reading of points lives here. A malformed `retired-points`, a stub that
disagrees with its entry, a live point on a retired id and a successor the
record neither holds nor retires are errors. A duplicate id, a gap in the
ids and a misspelt point heading are warnings. Of the front matter, only the
field's shape is read, so a project's own fields pass.

**A record's names are checked too** (`check_points` and `point_findings`, COR-067
point 2, COR-076 point 6, ADR-112 points 2 and 4), over the same records. A name
out of the shape ADR-112 point 2 gives it fails, and so does one of another
record's point that names a point of the record itself. A name for a point the
record, or the record it names, does not hold as a live point is a warning, and
so are a point named both a deferred build and needing nothing, the whole record
named as needing nothing where its points have headings, a point taken up that
its record does not name as a deferred build, and a record of the project's own
that is unsettled (`record_standing`). So is a point both marked and named as
needing nothing, or as overturned by a record that stands, at the name, naming
each artefact that marks it: its names read through the home of a record's
points, and its marks through the one lookup of which artefacts mark a point
(`friction_marks_lookup`), which judges each mark by the one judgement of a mark
(ADR-112 point 3). A mark of the record whole counts for each of its points, as a
name of the record whole does (COR-067 point 2). The other records a name points
to are read whether or not they arrive as synced copies, since a name means the
same wherever its record is kept.

**A citation of a point is held to its record too** (`point_citation_findings`,
COR-058 point 1), over the same records. A citation in a record that names a point
its record neither holds nor retires — `DEC-035 D6` where DEC-035 numbers its points,
or `point 9` past its last — is a warning. The
citations are read and resolved by `refs`, which reads agents' and skills' bodies the
same way, so the two checks agree.

**The numbering check reads records as this module finds them.** It compares a
change with its base (COR-058 point 8), so it reads records at a commit too,
where no folder is on disk: `record_space` says which file is a record, of
which id-space, and `record_id_of` reads its id. It names the next unused id
(`next_unused`), a stub's heading (`stub_heading`) and a misspelt heading's
token (`opening_token`) as validation does.
"""

from __future__ import annotations

import functools
import re
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

import click

from project_kit import (
    cli_render,
    decisions,
    document_parts,
    lifecycle_ownership,
    record_points,
    record_standing,
    rule_sets,
)
from project_kit.validators import Finding, Outcome, Severity

# Frontmatter `id:` line, e.g. `id: COR-001`. Captures prefix + number so the
# id can be checked against the filename and grouped into an id-space.
_FRONTMATTER_ID_RE = re.compile(r"^id:\s*([A-Z]+)-(\d+)\s*$", re.MULTILINE)

# Filename shape `<PREFIX>-NNN-<slug>.md`. Captures prefix + number for the
# id-matches-filename sanity check.
_FILENAME_RE = re.compile(r"^([A-Z]+)-(\d+)-.+\.md$")

# Frontmatter `status:` line. A superseded record is not read for narration.
_FRONTMATTER_STATUS_RE = re.compile(r"^status:\s*(\S+)\s*$", re.MULTILINE)

# --- the shapes of revision narration ----------------------------------------
#
# Each is (shape, pattern); a line reports the first shape it matches. The
# shape names are what a report says it found.

# What stamps a revision: an issue number or an ISO date.
_STAMP = r"(?:#\d+|\d{4}-\d{2}-\d{2})"

# The words a stamped revision leads with.
_REVISION_WORD = (
    r"(?:amend(?:ed|ment)|updated?|correct(?:ion|ed)|clarif(?:ication|ied)|closed|revis(?:ion|ed))"
)

_NARRATION_SHAPES: tuple[tuple[str, re.Pattern[str]], ...] = (
    # `## Amendment (2026-08-09)`, `### Amendments`, `## Erratum`.
    (
        "amendment heading",
        re.compile(
            r"^ {0,3}#{1,6}\s+\(?(?:amendments?|amended|addend(?:um|a)|errat(?:um|a)"
            r"|change[- ]?log|revision history)\b",
            re.IGNORECASE,
        ),
    ),
    # `**Amendment 1**`, `> **Amendment (#20) — …**`, `**(Amended 2026-08-20: …)**`,
    # `**Amended by [X].**`, `**Amended in place, not superseded**`, `(amended in place)`.
    (
        "amendment marker",
        re.compile(
            r"\*\*\(?\s*(?:amendment|amended|addendum|erratum)\b|\(\s*amend(?:ed|ment)\b",
            re.IGNORECASE,
        ),
    ),
    # `**Update (#252) — …**`, `**Correction (2026-06-25, issue #304).**`,
    # `## Closed (#823)`, and an inline `(clarified, #813)`.
    (
        "revision stamp",
        re.compile(
            rf"(?:(?:\*\*|^ {{0,3}}#{{1,6}}\s+)\(?\s*{_REVISION_WORD}\s*\(|\(\s*{_REVISION_WORD}\b)"
            rf"[^)\n]{{0,40}}?{_STAMP}",
            re.IGNORECASE,
        ),
    ),
    # The record talking about what it once said.
    (
        "change-log phrasing",
        re.compile(
            r"\b(?:this|the) record (?:originally|previously|initially|formerly)\b"
            r"|\b(?:original|earlier|previous|prior) (?:version|revision|draft|wording)"
            r" of this (?:record|decision)\b"
            r"|\bpreviously,? we (?:believed|thought|assumed)\b"
            r"|\bwe (?:previously|originally|initially|once) (?:believed|thought|assumed)\b"
            r"|\bas (?:originally|first|initially) (?:written|stated|drafted|worded)\b",
            re.IGNORECASE,
        ),
    ),
)

# Markdown fence opener/closer (``` or ~~~, indented under a list or inside a
# block quote too), and an inline code span — blanked to spaces of its own
# length before matching, so a report's position still points into the line
# as written.
_FENCE_RE = re.compile(r"^\s*(?:>\s*)*(`{3,}|~{3,})")
_INLINE_CODE_RE = re.compile(r"(`+)(?:(?!\1).)+?\1")

# How much of the matched line a report quotes.
_EXCERPT_LENGTH = 60


@dataclass(frozen=True)
class DecisionRecord:
    """One decision record located on disk, with its parsed id."""

    path: Path
    id_space: str  # "core" | "project" | "adr" | "capability:<cap>"
    record_id: str | None  # the frontmatter id (e.g. "COR-001"), or None if unparseable


@dataclass(frozen=True)
class DecisionIssue:
    """One finding — a duplicate id, an id/filename mismatch, or a line of revision narration."""

    # path relative to target; "<id-space> :: <id>" for a duplicate, or the project's record
    # when it shares the id with a synced copy; "<path>:<line>" for narration
    location: str
    message: str


@dataclass(frozen=True)
class DecisionValidationReport:
    """Outcome of a decision-id validation run."""

    records_checked: int = 0  # the project's own records; a synced copy is not checked
    issues: tuple[DecisionIssue, ...] = field(default_factory=tuple)
    rules_checked: int = 0  # rules across the rule sets, checked as their own id-space

    @property
    def is_clean(self) -> bool:
        return not self.issues


def validate_decision_ids(target_root: Path) -> DecisionValidationReport:
    """Scan every decision record and report id collisions + id/filename mismatches.

    Walks all four id-spaces, parses each record's frontmatter id, and
    flags any id claimed by more than one file *within the same id-space*
    (cross-id-space duplicates — same number in two capabilities, or a
    `COR-001` alongside a `PRJ-001` — are not collisions). Also flags any
    record whose frontmatter id disagrees with its filename number, and any
    rule id claimed more than once across the rule sets.

    A synced copy is not checked (COR-055 point 1). It is read for its id
    alone, so that a project's record which takes its id is reported, on the
    project's record (`_duplicate_issues`).

    Where which records the ADR id-space holds cannot be told, that is the first
    issue (`adr_folder_untold`), so a check that scanned none of them never reads
    as clean.
    """
    is_synced = synced_record_test(target_root)
    records = discover_decision_records(target_root)
    copies = {record.path for record in records if is_synced(_rel(record.path, target_root))}
    own = [record for record in records if record.path not in copies]
    untold = adr_folder_untold(target_root)
    issues: list[DecisionIssue] = [untold] if untold is not None else []

    # 1. id/filename mismatch + unparseable-id sanity checks, on the project's records.
    for record in own:
        issues.extend(_filename_consistency_issues(record, target_root))

    # 2. Duplicate-id detection, scoped per id-space, over every record.
    by_space_id: dict[tuple[str, str], list[Path]] = {}
    for record in records:
        if record.record_id is None:
            continue
        by_space_id.setdefault((record.id_space, record.record_id), []).append(record.path)

    for (id_space, record_id), paths in sorted(by_space_id.items()):
        if len(paths) < 2:
            continue
        issues.extend(_duplicate_issues(id_space, record_id, paths, copies, target_root))

    # 3. Rule ids, unique across every rule set (COR-051 point 3).
    discovery = rule_sets.discover_rule_sets(target_root)
    issues.extend(_rule_id_issues(discovery))

    return DecisionValidationReport(
        records_checked=len(own),
        issues=tuple(issues),
        rules_checked=len(discovery.rules),
    )


def synced_record_test(target_root: Path) -> Callable[[str], bool]:
    """Whether a record, at its path relative to the root, arrives here as a synced copy.

    The tree's own predicate, `is_synced_copy` of `.pkit/lifecycle/ownership.py`,
    loaded once through the backbone's one loader of it: a core record or a
    kit-shipped capability's, in a project that is not the methodology's
    source, or an externally-sourced capability's, in any project.
    Every check of the `decisions` member leaves such a record out, the
    front-matter check in `validate` included (COR-055 point 1). A tree without
    that module has no synced copy, so every record is read.
    """
    ownership = lifecycle_ownership.load_ownership(target_root)
    if ownership is None:
        return lambda _rel: False
    return functools.partial(ownership.is_synced_copy, target_root)


def _duplicate_issues(
    id_space: str, record_id: str, paths: list[Path], copies: set[Path], target_root: Path
) -> list[DecisionIssue]:
    """The issues on one id that several records of one id-space claim.

    Claimed by the project's records alone, it is one issue on the id-space.
    Claimed by synced copies alone, it is none: the project cannot change them.
    Claimed by both, it is one issue on each of the project's records, since a
    synced copy keeps its id and the project's record takes another.
    """
    own = sorted(_rel(p, target_root) for p in paths if p not in copies)
    synced = sorted(_rel(p, target_root) for p in paths if p in copies)
    if not own:
        return []
    claimed = (
        f"id {record_id!r} is claimed by {len(paths)} records in the {id_space!r} id-space: "
        + ", ".join(sorted([*own, *synced]))
    )
    if not synced:
        return [DecisionIssue(location=f"{id_space} :: {record_id}", message=claimed)]
    if len(synced) == 1:
        kept = "arrives as a synced copy, which keeps its id"
    else:
        kept = "arrive as synced copies, which keep their ids"
    return [
        DecisionIssue(
            location=rel,
            message=(
                f"{claimed}. {_and(synced)} {kept}, since the next sync overwrites an edit "
                "here. This record takes another id."
            ),
        )
        for rel in own
    ]


def _rule_id_issues(discovery: rule_sets.RuleSetDiscovery) -> list[DecisionIssue]:
    """A rule id claimed more than once in the rule-set space, one issue per id."""
    issues: list[DecisionIssue] = []
    for collision in rule_sets.rule_id_collisions(discovery):
        claims: dict[str, int] = {}
        for path in collision.paths:
            claims[path] = claims.get(path, 0) + 1
        where = ", ".join(
            path if count == 1 else f"{path} ({count} times)" for path, count in claims.items()
        )
        issues.append(
            DecisionIssue(
                location=f"rules :: {collision.rule_id}",
                message=(
                    f"rule id {collision.rule_id!r} is claimed {len(collision.paths)} times "
                    f"across the rule sets: {where}; a rule id names one rule, in the set its "
                    f"id names (COR-051 point 3)."
                ),
            )
        )
    return issues


def adr_folder(target_root: Path) -> str | None:
    """The folder of the ADR id-space, relative to the root, or `None` while the
    overlay names none, or which it names cannot be told (`adr_folder_untold`
    tells the two apart)."""
    found = _resolve_adr_dir_best_effort(target_root)
    if found is None:
        return None
    return PurePosixPath(_rel(found, target_root)).as_posix()


def adr_folder_untold(target_root: Path) -> DecisionIssue | None:
    """Why which folder the overlay names for the ADR id-space cannot be told, as an
    issue at what could not be read, or `None` where it can (ADR-110 point 1).

    It cannot be told where the tree holds no reader of overlay values, or no rule
    for comparing a repository path, that the command can call, or where the
    overlay does not read. A part that reads `adr_folder`'s `None` as no folder asks
    here, so that it says it cannot tell rather than checking no ADR in silence.
    """
    untold = decisions.adr_folder_untold(target_root)
    if untold is None:
        return None
    return DecisionIssue(
        location=untold.location,
        message=(
            "cannot tell which records the ADR id-space holds, so none of them is "
            f"checked: {untold.why}"
        ),
    )


def record_space(rel: str, adr: str | None) -> str | None:
    """The id-space of the record a file at `rel` is, or `None` when it is none.

    `rel` is relative to the root, and `adr` is `adr_folder`'s answer. A record
    is a Markdown file directly in a record folder, its README left out: the
    files `discover_decision_records` finds on disk. The numbering check reads
    records at a commit, where no folder is on disk, so it asks here.
    """
    path = PurePosixPath(rel)
    if path.suffix != ".md" or path.name == "README.md":
        return None
    folder = path.parent
    if folder == PurePosixPath(".pkit/decisions/core"):
        return "core"
    if folder == PurePosixPath(".pkit/decisions/project"):
        return "project"
    if adr is not None and folder == PurePosixPath(adr):
        return "adr"
    parts = folder.parts
    if len(parts) == 4 and parts[:2] == (".pkit", "capabilities") and parts[3] == "decisions":
        return f"capability:{parts[2]}"
    return None


def discover_decision_records(target_root: Path) -> list[DecisionRecord]:
    """Locate every decision record across all id-spaces, parsing each id.

    Returns records in a stable order (by id-space, then path). Records
    whose id can't be parsed from frontmatter carry `record_id=None`; the
    consistency pass reports them, and they're excluded from duplicate
    grouping (a record with no readable id can't collide).
    """
    records: list[DecisionRecord] = []

    fixed_spaces = {
        "core": target_root / ".pkit" / "decisions" / "core",
        "project": target_root / ".pkit" / "decisions" / "project",
    }
    for id_space, decisions_dir in fixed_spaces.items():
        records.extend(_scan_dir(decisions_dir, id_space))

    adr_dir = _resolve_adr_dir_best_effort(target_root)
    if adr_dir is not None:
        records.extend(_scan_dir(adr_dir, "adr"))

    caps_dir = target_root / ".pkit" / "capabilities"
    if caps_dir.is_dir():
        for cap_dir in sorted(caps_dir.iterdir()):
            cap_decisions = cap_dir / "decisions"
            if cap_decisions.is_dir():
                records.extend(_scan_dir(cap_decisions, f"capability:{cap_dir.name}"))

    return records


def revision_narration(target_root: Path) -> tuple[DecisionIssue, ...]:
    """Every place a record the project refines narrates its own revision.

    One finding per line, at `<path>:<line>`, naming the shape found and quoting
    it (see the module docstring for the shapes and what is not read — a
    superseded record, and one that arrives as a synced copy). Warnings, never
    errors (ADR-058 point 6): the shapes are read from prose, so a finding asks
    a person to look rather than blocking a change.
    """
    found: list[DecisionIssue] = []
    for rel, text in _refined_records(target_root):
        found.extend(
            DecisionIssue(
                location=f"{rel}:{line}",
                message=(
                    f"{shape} {excerpt} — a record states what is true; git history is its "
                    "change log."
                ),
            )
            for line, shape, excerpt in find_revision_narration(text)
        )
    return tuple(found)


def _refined_records(target_root: Path) -> Iterator[tuple[str, str]]:
    """Each record the project refines, as `(path relative to the root, text)`.

    A synced copy is left out, since it is refined where it is authored and an
    edit here is overwritten by the next sync. So is a superseded record, whose
    body stays as it stood. An unreadable record is left to the id pass, which
    reports it.
    """
    is_synced = synced_record_test(target_root)
    for record in discover_decision_records(target_root):
        rel = _rel(record.path, target_root)
        if is_synced(rel):
            continue
        try:
            text = record.path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        status = _FRONTMATTER_STATUS_RE.search(_extract_frontmatter(text) or "")
        if status is not None and status.group(1) == "superseded":
            continue
        yield rel, text


def find_revision_narration(text: str) -> list[tuple[int, str, str]]:
    """The narration in one record's text: `(line number, shape, excerpt)` per line.

    Line numbers count from 1 over the whole file, front matter included. The
    front matter, fenced code and inline code spans are not read; a line
    reports the first shape it matches.
    """
    lines = text.splitlines()
    start = _body_start(lines)
    found: list[tuple[int, str, str]] = []
    fence: str | None = None
    for number, raw in enumerate(lines[start:], start=start + 1):
        fence_match = _FENCE_RE.match(raw)
        if fence_match is not None:
            marker = fence_match.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            continue
        if fence is not None:
            continue
        prose = _INLINE_CODE_RE.sub(lambda code: " " * len(code.group(0)), raw)
        for shape, pattern in _NARRATION_SHAPES:
            match = pattern.search(prose)
            if match is not None:
                found.append((number, shape, _excerpt(raw, match.start())))
                break
    return found


def _body_start(lines: list[str]) -> int:
    """The index of the first body line — after the front matter, when there is one."""
    if not lines or lines[0].strip() != "---":
        return 0
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return index + 1
    return 0


def _excerpt(line: str, start: int) -> str:
    """The matched text, from where the shape starts, quoted and trimmed."""
    tail = line[start:].strip()
    if len(tail) > _EXCERPT_LENGTH:
        tail = tail[:_EXCERPT_LENGTH].rstrip() + "…"
    return f'"{tail}"'


# --- citations of a point (COR-058 point 1) ----------------------------------


def point_citation_findings(target_root: Path) -> tuple[DecisionIssue, ...]:
    """Every citation in a record that names a point its record neither holds nor retires.

    The records read are those `revision_narration` reads, and a citation is read and
    held to its record by `refs` (`point_citations`, `CitedPoints`), each cited record
    once. A bare `DEC-NNN` in a capability's record is that capability's decision. One
    finding per point, at `<path>:<line>`. Warnings, never errors: the citations are
    read from prose, for the reason narration warns (ADR-058 point 6).
    """
    from project_kit import refs

    reader = refs.CitedPoints(target_root)
    adr = adr_folder(target_root)
    found: list[DecisionIssue] = []
    for rel, text in _refined_records(target_root):
        space = record_space(Path(rel).as_posix(), adr) or ""
        capability = space.removeprefix("capability:") if space.startswith("capability:") else None
        found.extend(
            DecisionIssue(location=f"{rel}:{unheld.citation.line}", message=unheld.message)
            for unheld in reader.unheld(refs.point_citations(text, capability=capability))
        )
    return tuple(found)


# --- a record's points (COR-058 point 7) -------------------------------------


def point_findings(target_root: Path) -> tuple[Finding, ...]:
    """Every record's points, retired points and stubs, held to COR-058 point 7, and its
    names, held to COR-067 point 2 and COR-076 point 6.

    The records read are those `revision_narration` reads: a synced copy and a
    superseded record are left out, as the points say. Each record's findings
    come from `check_points`, then from what its names find in the other records
    (`_name_references`), then from the marks of what its names say owes none
    (`_marked_and_named`), its errors then its warnings, records in the order the
    id pass finds them. Every record is read once, synced copies among them, for
    the names to be held to and for each record's standing (`record_standing`).
    The artefacts are walked once, and only where some name says a point owes no
    mark (`_Marked`).
    """
    held = _HeldRecords.read(target_root)
    read = [
        (rel, text, held.at(rel) or record_points.read_points(text), held.key_of(rel))
        for rel, text in _refined_records(target_root)
    ]
    marked = _Marked.read(
        target_root,
        [
            point
            for _rel, _text, points, own in read
            for unowed in _unowed(points, own, held)
            for point in unowed.queries
        ],
    )
    found: list[Finding] = []
    for rel, text, points, own in read:
        checked = _check_read(rel, text, points, own)
        checked += _name_references(rel, points, own, held)
        checked += _marked_and_named(rel, points, own, held, marked)
        found += [finding for finding in checked if finding.severity.fails]
        found += [finding for finding in checked if not finding.severity.fails]
    return tuple(found)


def check_points(rel: str, text: str, *, own: str | None = None) -> list[Finding]:
    """One record's points, retired points and stubs (COR-058 point 7), and the shape of
    its names (COR-067 point 2, COR-076 point 6), at `rel`. `own` is the record's id as
    a name writes it, such as `PRJ-001`, where known, so that a name of the record's own
    point among other records' is found.

    The record is read once, by `record_points.read_points`, and each stub is held
    to its entry by `record_points.hold_stubs`. Every finding names the file and
    the id: `<rel>#<id>`, or `<rel>:/retired-points` for the field's shape, its
    message naming the entry's id when it is on one entry. A finding on a name is
    at `<rel>:/<field>`, its message naming the entry. Errors come first:

    - a malformed `retired-points`: a field that cannot be read, or is not a
      mapping, is one error, and nothing that rests on the retired ids is
      checked then
    - a retired id with no stub, a stub whose id is not retired, and a stub
      whose sentence differs from the one its entry gives
    - a live point whose heading uses a retired id
    - a successor the record neither holds nor retires, and a retired id named
      as its own successor

    - a name field that cannot be read, since the front matter does not parse; a
      name field of the wrong type; an entry whose key is no point id or that
      gives no sentence; a name of another record's point in another form, one
      written twice, and one that names a point of the record itself
      (ADR-112 point 2)

    Then the warnings, which never fail: a duplicate id, a gap in the ids
    counting retired ones, and a heading in the Decision that opens with a
    number or a label in a form a point's heading refuses. Of its names: one
    keyed by an id that is no live point of the record, a point named both a
    deferred build and needing nothing, and the whole record named as needing
    nothing where its points have headings. Only the fields' shape is read of
    the front matter, so a project's own fields pass. A record in list form has
    no point heading and no stub, so it fails nothing unless it writes
    `retired-points` or a name out of shape.
    """
    return _check_read(rel, text, record_points.read_points(text), own)


def _check_read(
    rel: str, text: str, points: record_points.RecordPoints, own: str | None
) -> list[Finding]:
    """`check_points` of a record already read."""
    at = _LineOf(document_parts.body_first_line(text, points.body.text), points.body.text)
    unreadable = _unreadable_retired_points(rel, text, points)
    errors: list[Finding] = []
    warnings = [*_duplicate_ids(rel, points, at), *_misspelt_headings(rel, points, at)]
    if unreadable is not None:
        errors.append(unreadable)
    else:
        errors += _malformed_entries(rel, points)
        errors += _stub_mismatches(rel, points, at)
        errors += _live_points_on_retired_ids(rel, points, at)
        errors += _foreign_successors(rel, points)
        warnings += _gaps(rel, points)
    errors += _unreadable_names(rel, text, points)
    errors += _names_out_of_shape(rel, points, own)
    warnings += _own_names(rel, points)
    return [*errors, *warnings]


@dataclass(frozen=True)
class _LineOf:
    """The line of the file a place in the body sits on, counted from 1."""

    first_line: int  # the line the body opens on
    body: str

    def __call__(self, start: int) -> int:
        return self.first_line + self.body.count("\n", 0, start)


# `retired-points` written as a key of the front matter, quoted or not. It is read
# from the front matter's text when that does not parse, so a field nothing can
# read still fails.
_RETIRED_KEY_LINE = re.compile(r"""^["']?retired-points["']?[ \t]*:""", re.MULTILINE)

# What a misspelt heading opens with: a number, dotted or not, or a label.
_OPENING = re.compile(r"^(?:\d+(?:\.\d+)*|[A-Za-z]+\d+)")

# Where a finding on the field's shape points.
_RETIRED_POINTER = f":/{record_points.RETIRED_POINTS_KEY}"


def _unreadable_retired_points(
    rel: str, text: str, points: record_points.RecordPoints
) -> Finding | None:
    """One error when the record writes `retired-points` and it cannot be read as a
    mapping: the front matter does not parse, or the field is not a mapping. A
    field left empty retires nothing, as `record_points.read_points` reads it."""
    front_matter, _body = document_parts.split_front_matter(text)
    if front_matter is None or not _RETIRED_KEY_LINE.search(front_matter):
        return None
    value = points.front_matter.get(record_points.RETIRED_POINTS_KEY)
    if points.front_matter_problem is not None:
        why = f"the front matter does not parse ({points.front_matter_problem})"
    elif value is not None and not isinstance(value, Mapping):
        why = "it is not a mapping of retired ids to their successors"
    else:
        return None
    return Finding(
        rel + _RETIRED_POINTER,
        f"`{record_points.RETIRED_POINTS_KEY}` cannot be read: {why}. Nothing that rests on "
        f"the retired ids is checked until it can (COR-058 point 4).",
    )


# --- a record's names (COR-067 point 2, COR-076 point 6, ADR-112 point 2) -------------

_NAMES_RULE = "COR-067 point 2, COR-076 point 6 and ADR-112 point 2"


def _name_key_line(key: str) -> re.Pattern[str]:
    """A name field written as a key of the front matter, quoted or not."""
    return re.compile(rf"""^["']?{re.escape(key)}["']?[ \t]*:""", re.MULTILINE)


_NAME_KEY_LINES = {key: _name_key_line(key) for key in record_points.NAME_FIELDS}


def _unreadable_names(rel: str, text: str, points: record_points.RecordPoints) -> Iterator[Finding]:
    """One error for each name field the record writes when its front matter does not
    parse, so a name nothing can read still fails."""
    if points.front_matter_problem is None:
        return
    front_matter, _body = document_parts.split_front_matter(text)
    if front_matter is None:
        return
    for key, line in _NAME_KEY_LINES.items():
        if line.search(front_matter):
            yield Finding(
                f"{rel}:/{key}",
                f"`{key}` cannot be read: the front matter does not parse "
                f"({points.front_matter_problem}). It names nothing until it can "
                f"({_NAMES_RULE}).",
            )


def _names_out_of_shape(
    rel: str, points: record_points.RecordPoints, own: str | None
) -> Iterator[Finding]:
    """Each name out of shape, as `record_points.read_names` finds it, and each name of
    another record's point that names a point of the record itself."""
    for problem in points.names.problems:
        entry = "" if problem.entry is None else f"`{problem.entry}` in "
        yield Finding(
            f"{rel}:/{problem.field}",
            f"{entry}`{problem.field}` {problem.why}, so it names nothing. "
            f"{_NAME_SHAPES[problem.field]} ({_NAMES_RULE}).",
        )
    if own is None:
        return
    for key, point in points.names.others:
        named = record_points.split_named(point)
        if named is not None and named[0] == own:
            yield Finding(
                f"{rel}:/{key}",
                f"`{point}` in `{key}` names a point of the record itself. `{key}` names "
                f"other records' points; a record's own point is named by "
                f"`{record_points.NOTHING_TO_CARRY_OUT_KEY}` or "
                f"`{record_points.DEFERRED_BUILDS_KEY}` ({_NAMES_RULE}).",
            )


_OWN_SHAPE = 'maps each of the record\'s point ids to one sentence, such as `"6": "…"`'
_OTHER_SHAPE = "lists other records' points, one to an entry, such as `PRJ-001#4`"
_NAME_SHAPES = {
    record_points.NOTHING_TO_CARRY_OUT_KEY: (
        f"The field {_OWN_SHAPE}, or is one sentence for a record with no point headings"
    ),
    record_points.DEFERRED_BUILDS_KEY: f"The field {_OWN_SHAPE}, the build's start",
    record_points.OVERTURNS_KEY: f"The field {_OTHER_SHAPE}",
    record_points.TAKES_UP_KEY: f"The field {_OTHER_SHAPE}",
}


def _own_names(rel: str, points: record_points.RecordPoints) -> Iterator[Finding]:
    """A name of the record's own point that keys no live point, a point named both a
    deferred build and needing nothing, and the whole record named as needing nothing
    where its points have headings."""
    names = points.names
    for key, ids in (
        (record_points.NOTHING_TO_CARRY_OUT_KEY, names.nothing_to_carry_out),
        (record_points.DEFERRED_BUILDS_KEY, names.deferred_builds),
    ):
        for point_id in ids:
            if points.is_live(point_id):
                continue
            yield Finding(
                f"{rel}:/{key}",
                f"`{point_id}` in `{key}` {_not_live(points, point_id)}. A name keys a live "
                f"point ({_NAMES_RULE}).",
                severity=Severity.WARNING,
            )
    for point_id in names.deferred_builds:
        if point_id in names.nothing_to_carry_out:
            yield Finding(
                f"{rel}:/{record_points.DEFERRED_BUILDS_KEY}",
                f"point `{point_id}` is named both a deferred build and needing nothing to "
                f"carry it out, and a point cannot be both. Bring the names to the point's "
                f"text (COR-076 point 6).",
                severity=Severity.WARNING,
            )
    if names.whole is not None and points.level is not None:
        yield Finding(
            f"{rel}:/{record_points.NOTHING_TO_CARRY_OUT_KEY}",
            f"`{record_points.NOTHING_TO_CARRY_OUT_KEY}` names the whole record, whose points "
            f"have headings. It counts for each of its points until it is moved to them, "
            f"each by its id (COR-067 point 2).",
            severity=Severity.WARNING,
        )


def _not_live(points: record_points.RecordPoints, point_id: str, record: str = "the record") -> str:
    """Why `record` holds no live point with the id, as a clause."""
    if points.in_list_form:
        return f"keys no point an id names for good, since the points of {record} are a list"
    if point_id in points.retired:
        return f"keys an id {record} retires"
    return f"keys no point of {record}"


@dataclass(frozen=True)
class _HeldRecords:
    """Every record on disk, synced copies among them, each read once: by its key as a
    name writes it, and by its path, with each record's standing (`record_standing`)."""

    by_key: Mapping[str, record_points.RecordPoints]
    by_rel: Mapping[str, tuple[str, record_points.RecordPoints]]
    standing: record_standing.Standing

    @classmethod
    def read(cls, target_root: Path) -> _HeldRecords:
        by_key: dict[str, record_points.RecordPoints] = {}
        by_rel: dict[str, tuple[str, record_points.RecordPoints]] = {}
        held: list[record_standing.Held] = []
        for record in discover_decision_records(target_root):
            if record.record_id is None:
                continue
            try:
                raw = record.path.read_bytes()
            except OSError:
                continue
            points = record_points.read_points_bytes(raw)
            if points is None:
                continue
            key = record_standing.record_key(record.id_space, record.record_id)
            by_rel[_rel(record.path, target_root)] = (key, points)
            by_key.setdefault(key, points)
            held.append(record_standing.Held(key, points))
        return cls(by_key, by_rel, record_standing.standing(held))

    def at(self, rel: str) -> record_points.RecordPoints | None:
        found = self.by_rel.get(rel)
        return None if found is None else found[1]

    def key_of(self, rel: str) -> str | None:
        found = self.by_rel.get(rel)
        return None if found is None else found[0]


def _name_references(
    rel: str, points: record_points.RecordPoints, own: str | None, held: _HeldRecords
) -> list[Finding]:
    """What a record's names of other records' points find there, and whether the record
    is unsettled, as warnings: a point named that no record here holds as a live point,
    a point taken up that its record does not name as a deferred build, and a record
    whose standing its names leave unsettled (ADR-112 point 4)."""
    found: list[Finding] = []
    for key, point in points.names.others:
        named = record_points.split_named(point)
        if named is None or named[0] == own:
            continue  # out of shape, or the record's own point: an error already
        record, point_id = named
        target = held.by_key.get(record)
        if target is None:
            why = f"keys a point of `{record}`, and no record `{record}` is here"
        elif not target.is_live(point_id):
            why = _not_live(target, point_id, f"`{record}`")
        else:
            why = None
        if why is not None:
            found.append(
                Finding(
                    f"{rel}:/{key}",
                    f"`{point}` in `{key}` {why}. A name keys a live point (COR-067 point 2, "
                    f"COR-076 point 6).",
                    severity=Severity.WARNING,
                )
            )
        if (
            key == record_points.TAKES_UP_KEY
            and target is not None
            and point_id not in target.names.deferred_builds
        ):
            found.append(
                Finding(
                    f"{rel}:/{key}",
                    f"`{point}` in `{key}` names a point `{record}` does not name as a "
                    f"deferred build in its `{record_points.DEFERRED_BUILDS_KEY}`. Only a "
                    f"deferred build is taken up (COR-076 point 6).",
                    severity=Severity.WARNING,
                )
            )
    if own is not None and held.standing.of.get(own) is record_standing.Stand.UNSETTLED:
        status = points.front_matter.get("status")
        if status in record_standing.STATUSES:
            turns_on = held.standing.turns_on(own)
            on = f", which turns on {_and(f'`{k}`' for k in turns_on)}" if turns_on else ""
            found.append(
                Finding(
                    rel,
                    f"{own} is unsettled: whether it stands is settled only by assuming it"
                    f"{on}. Each record that overturns, takes up or replaces another is "
                    f"accepted after it, so the names of one of them break that rule "
                    f"(ADR-112 point 4).",
                    severity=Severity.WARNING,
                )
            )
    return found


@dataclass(frozen=True)
class _Unowed:
    """A name saying a point, or a record whole, owes no mark (COR-067 point 2).

    - `field`: the name field it is in: `nothing-to-carry-out` or `overturns`.
    - `key`: what it names, as a mark's key names it: `PRJ-001#4`, or `PRJ-001` for a
      record named whole.
    - `queries`: the points, as a mark's key names them, whose marks contradict it:
      `key` itself, and for a record named whole, each of its live points too, since
      a name of the whole counts for each of them.
    """

    field: str
    key: str
    queries: tuple[str, ...]


def _unowed(
    points: record_points.RecordPoints, own: str | None, held: _HeldRecords
) -> list[_Unowed]:
    """Each name of the record `own` saying a live point, or the record whole, owes no
    mark: a point of its own named as needing nothing, the whole record so named, and,
    while the record stands, a point of another record it overturns whole. A name for a
    point that is not live is warned of already, so it is left out here."""
    if own is None:
        return []
    nothing = record_points.NOTHING_TO_CARRY_OUT_KEY
    names = points.names
    found = [
        _Unowed(nothing, f"{own}#{point_id}", (f"{own}#{point_id}",))
        for point_id in names.nothing_to_carry_out
        if points.is_live(point_id)
    ]
    if names.whole is not None:
        each = tuple(dict.fromkeys(f"{own}#{point.id}" for point in points.points))
        found.append(_Unowed(nothing, own, (own, *each)))
    if held.standing.stands(own):
        for point in names.overturns:
            named = record_points.split_named(point)
            if named is None or named[0] == own:
                continue  # out of shape, or the record's own point: an error already
            target = held.by_key.get(named[0])
            if target is not None and target.is_live(named[1]):
                found.append(_Unowed(record_points.OVERTURNS_KEY, point, (point,)))
    return found


@dataclass(frozen=True)
class _Marked:
    """Which artefacts mark each point a name says owes no mark, read once for the pass
    through the one lookup of which artefacts mark a point (`friction_marks_lookup`),
    which judges each mark by the one judgement of a mark (ADR-112 point 3).

    `by_point` gives, for each point asked, each mark that counts for it as `(artefact,
    file, key)`: the marks keyed by the point, then those of its record whole, which
    count for each of the record's points (COR-067 point 2)."""

    by_point: Mapping[str, tuple[tuple[str, str, str], ...]]

    @classmethod
    def read(cls, target_root: Path, queries: Iterable[str]) -> _Marked:
        asked = tuple(dict.fromkeys(queries))
        if not asked:
            return cls({})  # no name says a point owes no mark: no walk
        from project_kit import friction_marks_lookup

        by_point: dict[str, tuple[tuple[str, str, str], ...]] = {}
        for entry in friction_marks_lookup.read(target_root, asked).points:
            record = record_points.split_anchor(entry.point)[0]
            by_point[entry.point] = (
                *((m.artefact, m.path, entry.point) for m in entry.marks),
                *((m.artefact, m.path, record) for m in entry.whole_marks),
            )
        return cls(by_point)

    def of(self, unowed: _Unowed) -> list[str]:
        """Each artefact that marks what `unowed` names, once, in the walk's order, with
        the mark it holds where that mark names other than what the name names."""
        found: list[str] = []
        for query in unowed.queries:
            for artefact, path, key in self.by_point.get(query, ()):
                which = f"`{path}`" if artefact == path else f"`{artefact}` in `{path}`"
                said = which if key == unowed.key else f"{which} (its mark of `{key}`)"
                if said not in found:
                    found.append(said)
        return found


def _marked_and_named(
    rel: str,
    points: record_points.RecordPoints,
    own: str | None,
    held: _HeldRecords,
    marked: _Marked,
) -> list[Finding]:
    """A point both marked and named as needing nothing or as overturned, as a warning at
    the name, naming the record, the point and each artefact that marks it (COR-067
    point 2): a point named so owes no mark, so one of the two is untrue."""
    found: list[Finding] = []
    for unowed in _unowed(points, own, held):
        artefacts = marked.of(unowed)
        if not artefacts:
            continue
        by = f"marked as carried out by {_and(artefacts)}"
        if unowed.field == record_points.OVERTURNS_KEY:
            said = (
                f"`{unowed.key}` in `{unowed.field}` names a point `{own}` overturns whole, "
                f"which owes nothing while `{own}` stands, yet it is {by}"
            )
        elif unowed.key == own:
            said = (
                f"`{unowed.field}` names the whole of `{own}` as needing nothing to carry "
                f"it out, yet it is {by}"
            )
        else:
            point_id = record_points.split_anchor(unowed.key)[1]
            said = (
                f"point `{point_id}` of `{own}` is named as needing nothing to carry it "
                f"out, yet it is {by}"
            )
        found.append(
            Finding(
                f"{rel}:/{unowed.field}",
                f"{said}. Remove the marks or the name, whichever is untrue (COR-067 point 2).",
                severity=Severity.WARNING,
            )
        )
    return found


def _malformed_entries(rel: str, points: record_points.RecordPoints) -> Iterator[Finding]:
    """An entry whose id is no point id, or whose successors are not a list of ids."""
    for problem in points.retired_problems:
        yield Finding(
            rel + _RETIRED_POINTER,
            f'{problem}: each entry maps a retired id to a list of ids, such as `"6": ["7", '
            f'"16"]` (COR-058 point 4).',
        )


def _stub_mismatches(
    rel: str, points: record_points.RecordPoints, at: _LineOf
) -> Iterator[Finding]:
    """Each stub held to its entry, both ways, by `record_points.hold_stubs`."""
    kind = record_points.StubMismatchKind
    for mismatch in record_points.hold_stubs(points):
        stub = mismatch.stub
        where = "" if stub is None else f" at line {at(stub.extent.start)}"
        if mismatch.kind is kind.NO_STUB:
            successors = points.retired.get(mismatch.id, ())
            heading = f"{'#' * _points_level(points)} {stub_heading(mismatch.id)}"
            message = (
                f"retired point `{mismatch.id}` has no stub. Where the point was, write the "
                f'heading `{heading}` and the sentence "'
                f'{record_points.stub_sentence(successors)}" (COR-058 point 4).'
            )
        elif mismatch.kind is kind.NOT_RETIRED:
            mend = (
                "Mend the malformed entry of `retired-points` that should retire it, or add "
                "the entry"
                if points.retired_problems
                else "Add the entry"
            )
            message = (
                f"the stub of `{mismatch.id}`{where} retires no id: `retired-points` has no "
                f"entry for `{mismatch.id}`. {mend}, with the points that took its text, or "
                f"give a live point a title other than `{record_points.STUB_TITLE}` (COR-058 "
                f"points 1 and 4)."
            )
        else:
            found = f'reads "{mismatch.found}"' if mismatch.found else "holds no sentence"
            message = (
                f"the stub of retired point `{mismatch.id}`{where} {found}. Its entry gives "
                f'"{mismatch.expected}" (COR-058 point 4).'
            )
        yield Finding(f"{rel}#{mismatch.id}", message)


def _live_points_on_retired_ids(
    rel: str, points: record_points.RecordPoints, at: _LineOf
) -> Iterator[Finding]:
    """A live point whose heading uses an id `retired-points` retires."""
    for point in points.points:
        if point.id in points.retired:
            unused = next_unused(_held_ids(points), point.id)
            yield Finding(
                f"{rel}#{point.id}",
                f"point `{point.id}` at line {at(point.extent.start)} uses a retired id: "
                f"`retired-points` retires `{point.id}`, and no id is reused. A new point "
                f"takes the next unused number, `{unused}` (COR-058 point 3).",
            )


def _held_ids(points: record_points.RecordPoints) -> tuple[str, ...]:
    """The ids a record holds or retires: its points', its stubs' and its retired ids."""
    return (*(p.id for p in points.points), *(s.id for s in points.stubs), *points.retired)


def _foreign_successors(rel: str, points: record_points.RecordPoints) -> Iterator[Finding]:
    """A successor the record neither holds nor retires, and a retired id named as
    its own successor. A record in list form holds the points of its list."""
    held = {p.id for p in points.points} | {p.id for p in points.list_points}
    for retired_id, successors in points.retired.items():
        for successor in successors:
            if successor == retired_id:
                message = f"retired point `{retired_id}` names itself as its successor"
            elif successor not in held and successor not in points.retired:
                message = (
                    f"`{successor}`, a successor of retired point `{retired_id}`, is neither a "
                    f"point of this record nor a retired id"
                )
            else:
                continue
            yield Finding(
                f"{rel}#{retired_id}",
                f"{message}. Every successor is a point of the same record (COR-058 point 5).",
            )


def _duplicate_ids(rel: str, points: record_points.RecordPoints, at: _LineOf) -> Iterator[Finding]:
    """An id two live points take, or two stubs. A point that takes a retired id
    fails on its own (`_live_points_on_retired_ids`), and a stub whose id is not
    retired fails as a stub."""
    for kind, headings in (("points", points.points), ("stubs", points.stubs)):
        by_id: dict[str, list[int]] = {}
        for heading in headings:
            by_id.setdefault(heading.id, []).append(at(heading.extent.start))
        for point_id, lines in by_id.items():
            if len(lines) > 1:
                yield Finding(
                    f"{rel}#{point_id}",
                    f"{len(lines)} {kind} take the id `{point_id}`, at lines "
                    f"{_and(str(line) for line in lines)}. A record's ids are unique across "
                    f"all its groups (COR-058 point 1).",
                    severity=Severity.WARNING,
                )


def _gaps(rel: str, points: record_points.RecordPoints) -> Iterator[Finding]:
    """An id below the highest of its series that no point, retired id or stub holds.

    Only a record whose points are headings is read: a record in list form keeps
    renumbering until it is converted (COR-058 point 9). One warning per run of
    missing ids, at the first of them. The runs are found between neighbours of
    the held ids, so a very high id costs no more than a low one.
    """
    if points.level is None:
        return
    held = [p.id for p in (*points.points, *points.stubs)] + list(points.retired)
    by_series: dict[str, set[int]] = {}
    for point_id in held:
        series = record_points.id_series(point_id)
        if series is not None:
            by_series.setdefault(series[0], set()).add(series[1])
    for prefix, numbers in sorted(by_series.items()):
        for first, last in _missing_runs(numbers):
            if first == last:
                skipped, them = f"`{prefix}{first}`", "it"
            else:
                skipped, them = f"`{prefix}{first}` to `{prefix}{last}`", "them"
            yield Finding(
                f"{rel}#{prefix}{first}",
                f"the ids skip {skipped}: no point holds {them}, and `retired-points` does not "
                f"retire {them}. A dropped point keeps its id in `retired-points`, with a stub "
                f"where it was (COR-058 points 3 and 4).",
                severity=Severity.WARNING,
            )


def _misspelt_headings(
    rel: str, points: record_points.RecordPoints, at: _LineOf
) -> Iterator[Finding]:
    """A heading in the Decision that opens with a number or a label in a form a
    point's heading refuses, as `record_points.read_points` finds it."""
    for heading in points.misspelt:
        token = opening_token(heading.title)
        yield Finding(
            f"{rel}#{token}",
            f"the heading `{'#' * heading.level} {heading.title}` at line {at(heading.start)} "
            f"opens with `{token}` in a form a point's heading refuses, so it is no point. A "
            f"point's heading is `5. Title` or `D1 — Title`, and a sub-section's opens with "
            f"no number or label (COR-058 point 1).",
            severity=Severity.WARNING,
        )


def _points_level(points: record_points.RecordPoints) -> int:
    """The points' level, or one below the Decision's while it has no point heading."""
    if points.level is not None:
        return points.level
    decision = points.decision.heading if points.decision is not None else None
    return decision.level + 1 if decision is not None else 3


def opening_token(title: str) -> str:
    """What a misspelt point heading's title opens with: a number, dotted or not, or a
    label; else its first word. A finding on the heading names it as the id."""
    opening = _OPENING.match(title)
    return opening.group(0) if opening is not None else title.split()[0]


def stub_heading(point_id: str) -> str:
    """A stub's heading after its `#`s: `6. Retired`, or `D6 — Retired` for a label."""
    if point_id.isdigit():
        return f"{point_id}. {record_points.STUB_TITLE}"
    return f"{point_id} — {record_points.STUB_TITLE}"


def next_unused(held: Iterable[str], point_id: str) -> str:
    """The next unused id of `point_id`'s series: one past the highest of that series
    in `held`, the ids a record holds or retires (COR-058 point 3), or the series'
    first when `held` has none of it."""
    series = record_points.id_series(point_id)
    if series is None:
        return point_id
    prefix = series[0]
    numbers = [
        found[1]
        for held_id in held
        if (found := record_points.id_series(held_id)) is not None and found[0] == prefix
    ]
    return f"{prefix}{max(numbers, default=0) + 1}"


def _missing_runs(numbers: set[int]) -> Iterator[tuple[int, int]]:
    """The runs of numbers from 1 to the highest of `numbers` that `numbers` lacks,
    as `(first, last)` each, found between neighbours."""
    previous = 0
    for number in sorted(numbers):
        if number > previous + 1:
            yield previous + 1, number - 1
        previous = max(previous, number)


def _and(items: Iterable[str]) -> str:
    """`a`, `a and b`, `a, b and c`."""
    listed = list(items)
    return listed[0] if len(listed) == 1 else f"{', '.join(listed[:-1])} and {listed[-1]}"


def outcome(target_root: Path) -> Outcome:
    """The `decisions` member of `pkit validate`: every record's front matter
    (`validate.decision_frontmatter_issues`), the id spaces (`validate_decision_ids`) and
    the errors on records' points and names (`point_findings`), then revision narration
    (`revision_narration`), the warnings on records' points and names and the citations of a
    point a record does not hold (`point_citation_findings`). Each leaves a synced copy
    of a record out (`synced_record_test`), so the member reports nothing on one."""
    from project_kit.validate import decision_frontmatter_issues

    front_matter = decision_frontmatter_issues(target_root)
    report = validate_decision_ids(target_root)
    narration = revision_narration(target_root)
    points = point_findings(target_root)
    citations = point_citation_findings(target_root)
    errors = (
        *(Finding(issue.location, issue.diagnosis) for issue in front_matter),
        *(Finding(issue.location, issue.message) for issue in report.issues),
        *(finding for finding in points if finding.severity.fails),
    )
    warnings = (
        *(Finding(issue.location, issue.message, severity=Severity.WARNING) for issue in narration),
        *(finding for finding in points if not finding.severity.fails),
        *(Finding(issue.location, issue.message, severity=Severity.WARNING) for issue in citations),
    )
    rules = f" and {report.rules_checked} rule(s)" if report.rules_checked else ""
    summary = (
        f"{report.records_checked} decision record(s){rules} checked; "
        f"{len(errors)} error(s), {len(warnings)} warning(s).",
    )
    return Outcome(summary, (*errors, *warnings))


def print_report(report: DecisionValidationReport) -> None:
    """Render the report to stdout, mirroring `pkit schemas validate`'s style."""
    rules = f" and {report.rules_checked} rule(s)" if report.rules_checked else ""
    if report.is_clean:
        if report.records_checked == 0 and report.rules_checked == 0:
            click.echo("  No decision record of the project's own found to validate.")
        else:
            click.echo(
                "  "
                + cli_render.style(
                    "strong",
                    f"Validated {report.records_checked} decision record(s){rules}. "
                    "No id collisions found.",
                )
            )
        return

    click.echo(
        "  "
        + cli_render.style(
            "strong",
            f"{len(report.issues)} issue(s) found across "
            f"{report.records_checked} decision record(s){rules}:",
        )
    )
    for issue in report.issues:
        click.echo(f"    {issue.location}")
        click.echo(f"      → {issue.message}")


def print_narration(narration: tuple[DecisionIssue, ...]) -> None:
    """Render the revision-narration warnings, after the id report; nothing when there are none."""
    if not narration:
        return
    click.echo(
        "  "
        + cli_render.style(
            "strong",
            f"{len(narration)} warning(s) of revision narration, which do not fail the "
            'check (.pkit/decisions/README.md, "Refining an accepted record"):',
        )
    )
    for issue in narration:
        click.echo(f"    {issue.location}")
        click.echo(f"      → {issue.message}")


def print_point_citations(citations: tuple[DecisionIssue, ...]) -> None:
    """Render the warnings of a citation naming a point its record does not hold, after
    the findings on records' points; nothing when there are none."""
    if not citations:
        return
    click.echo(
        "  "
        + cli_render.style(
            "strong",
            f"{len(citations)} warning(s) of a citation naming a point its record does not "
            'hold, which do not fail the check (.pkit/decisions/README.md, "Citing"):',
        )
    )
    for issue in citations:
        click.echo(f"    {issue.location}")
        click.echo(f"      → {issue.message}")


def print_points(findings: tuple[Finding, ...]) -> None:
    """Render the findings on records' points and names, after the narration; nothing
    when there are none. Errors fail the command, and warnings do not (COR-058 point 7,
    COR-076 point 6)."""
    if not findings:
        return
    errors = sum(1 for finding in findings if finding.severity.fails)
    click.echo(
        "  "
        + cli_render.style(
            "strong",
            f"{errors} error(s) and {len(findings) - errors} warning(s) on records' points "
            "and names (COR-058 point 7, COR-067 point 2, COR-076 point 6):",
        )
    )
    for finding in findings:
        click.echo(f"    {finding.severity.value:<9}{finding.location}")
        click.echo(f"      → {finding.message}")


def _scan_dir(decisions_dir: Path, id_space: str) -> list[DecisionRecord]:
    """Parse every `*.md` record in one directory into a `DecisionRecord`."""
    if not decisions_dir.is_dir():
        return []
    records: list[DecisionRecord] = []
    for path in sorted(decisions_dir.glob("*.md")):
        if not path.is_file():
            continue
        if path.name == "README.md":
            continue
        records.append(
            DecisionRecord(
                path=path,
                id_space=id_space,
                record_id=_parse_frontmatter_id(path),
            )
        )
    return records


def _parse_frontmatter_id(path: Path) -> str | None:
    """Read a record's frontmatter `id:` field, returning e.g. `COR-001` or None.

    Reads only the leading frontmatter region (between the first two `---`
    fences) so a stray `id:` line deeper in the body can't be mistaken for
    the record's id.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    return record_id_of(text)


def record_id_of(text: str) -> str | None:
    """A record's frontmatter `id:` (e.g. `COR-001`), read from its text, or None."""
    frontmatter = _extract_frontmatter(text)
    if frontmatter is None:
        return None
    match = _FRONTMATTER_ID_RE.search(frontmatter)
    if match is None:
        return None
    return f"{match.group(1)}-{match.group(2)}"


def _extract_frontmatter(text: str) -> str | None:
    """Return the YAML frontmatter block (without the `---` fences), or None."""
    if not text.startswith("---"):
        return None
    # Split on the fence lines. The frontmatter is the content between the
    # first `---` and the next `---` on its own line.
    rest = text[len("---") :]
    end = rest.find("\n---")
    if end == -1:
        return None
    return rest[:end]


def _filename_consistency_issues(record: DecisionRecord, target_root: Path) -> list[DecisionIssue]:
    """Check a record's frontmatter id against its filename number (cheap sanity)."""
    rel = _rel(record.path, target_root)
    if record.record_id is None:
        return [
            DecisionIssue(
                location=rel,
                message="could not parse an `id:` from the record's frontmatter.",
            )
        ]
    filename_match = _FILENAME_RE.match(record.path.name)
    if filename_match is None:
        # Not a numbered record filename; the id parsed fine, so nothing to
        # cross-check. (Unlikely given the glob, but don't false-positive.)
        return []
    # Compare the numeric portion. `COR-001` vs filename `COR-1-...` should
    # match (both → 1); zero-padding differences are not a defect.
    id_prefix, id_num = record.record_id.split("-", 1)
    file_prefix, file_num = filename_match.group(1), filename_match.group(2)
    if id_prefix != file_prefix or int(id_num) != int(file_num):
        return [
            DecisionIssue(
                location=rel,
                message=(
                    f"frontmatter id {record.record_id!r} disagrees with the "
                    f"filename ({file_prefix}-{file_num})."
                ),
            )
        ]
    return []


def _resolve_adr_dir_best_effort(target_root: Path) -> Path | None:
    """Resolve the ADR-records directory, or None if the overlay isn't set up.

    Reuses `decisions.adr_records_dir_or_none` (on the resolver `pkit new decision
    adr` uses): a missing or unconfigured overlay simply means "no ADRs to scan
    here", which is a legitimate state for this check (unlike for stamping a new
    ADR). A folder that cannot be told is None here too; `adr_folder_untold` says so.
    """
    try:
        return decisions.adr_records_dir_or_none(target_root)
    except decisions.AdrFolderUntold:
        return None


def _rel(path: Path, target_root: Path) -> str:
    """Render a path relative to target_root when possible; otherwise absolute."""
    try:
        return str(path.relative_to(target_root))
    except ValueError:
        return str(path)
