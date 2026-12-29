"""Data points: what each one resolves to, and why (COR-052; COR-053 point 2).

The second layer over the wiring. `connections` resolves who answers each role
and which counterparts reach each point; this module reads that `Wiring` —
never resolving it again — and, for every data point an active provider
defines, combines the point's fillers into one value by its declaration:

- **The fillers**, in precedence order (COR-052 point 4): the project's filler
  file, at the path the point's address maps to under the internal
  documentation root; each capability's contribution (`extensions.contributes`),
  its data written as `value` or printed by a command filler; the definer's
  `default`, which takes part
  `always` — like any other filler, at the lowest precedence — or only `alone`,
  when no other filler is declared (point 2).
- **The policy** (point 3). `single`: the first filler in precedence order
  answers alone; among several contributions the contributor selection picks
  one, and several with none selected leave the point unresolved. `union`:
  entries merged by id — a project entry replaces a capability's whole, a
  capability's replaces the default's — and two capabilities supplying one id
  is an error the project settles by overriding or removing it. `additive`:
  entries merged, any collision an error, the project's included; an entry
  leaves only through a removal override. A point that declares no policy is
  `single` (`connections.Point.policy`).
- **Removal overrides.** `remove` in the project's envelope — each entry an id
  and its reason — drops that id from every other filler before they merge.
- **Command fillers** (point 6). A contribution's `command` is a query: it
  takes no parameter. Its `commands:` leaf must declare the query contract
  (`query-contract: true`), or it is not run; it is run through the shared
  runner under the query policy — from the project root with `--json` alone,
  the offline marker set, the base override removed, in its own process
  group, bounded (read inside another run, by the time that run has left, in
  the outermost run's group) — and prints one filler envelope,
  `{schema_version, value}`, at the point's version. An
  abnormal exit, a timeout, output that is not that envelope, or a value that
  does not fit is no answer — never an empty one. The declaration is trusted,
  not enforced (COR-050 point 2): nothing here holds the command to no network
  (ADR-057 point 4), so each command filler carries whether it declares it,
  for the report.
- **What a command filler reads** (point 6). Its leaf may declare `reads`:
  `history` — the current history, read at HEAD — and `settled` — the default
  branch, as `default_branch.resolve` answers it, never a base named for one
  run: whoever starts the resolution, the query policy removes the override
  from the filler's environment (`validators.QUERY_DROPPED_ENV`). HEAD, whether
  the clone is shallow and the default branch are read once per run, and only
  when a filler declares `reads`. A filler that declares `settled` is not
  started while the default branch resolves to no commit, unless it has none
  yet (`DefaultBranch.unborn`): it is inert, with the fetch and the declaration
  as the fixes and never a base, under the point's inert policy. State that
  does not exist yet is the filler's to answer empty; history cut short of
  what it needs, the filler's to detect. Each filler that was asked carries
  what it declared and the commit it was read at — or that there is none yet,
  or none this clone can read (`Filler.reads`) — which the
  status report, `pkit connections resolve` and the `connections` member's
  report lines name (COR-052 point 7). A `reads` value this reading does not
  understand is the packages member's error, and the filler is not started.
- **Entries that name commands** (point 8). A point whose schema marks the
  fields of a command its entries name (`slot_commands.read_marks`) is read
  only where the schema requires them in the one fixed form; otherwise it
  cannot be applied, and does not resolve. On a marked point every entry the
  schema admits is judged too (`slot_commands.judge`): a capability's entry,
  or the default's, that the judgement refuses leaves its filler without an
  answer. A project's entry its schema or the judgement refuses is set aside
  alone, an error, and the file's other entries and removal overrides stand;
  a set-aside entry still holds its id, so it hides the capability's entry it
  would override in a `union` point, and collides in an `additive` one. The
  point lists each entry set aside, with why (`ResolvedPoint.set_aside`).
  A point that accepts commands that read over the network says so, and each
  entry whether its command carries the networked value
  (`ResolvedPoint.networked`, `Entry.networked`). One that says a person's
  decision rests on its answer, whose marks let the project's entries name a
  file, cannot be applied either, and does not resolve (ADR-122 points 2, 3
  and 6).
- **Entries that are candidate agents** (COR-079 point 1). A point that names an
  agent category is an agent point, whose entries are judged one by one, by the
  rules `agent_points` holds: an entry in error, or written for another version,
  is no candidate and leaves its filler's others standing. The project's removal
  overrides bind whatever version its file targets, and where they cannot be read
  the point does not resolve. An inert filler's names are read, a command filler
  is never run, and the point carries the facts (`ResolvedPoint.agents`).
- **The inert policy** (point 6). A filler meant to answer that cannot — its
  version differs, its command gives no answer, its value does not fit the
  point's schema — is inert.
  `fallback` resolves from the fillers that remain, with a warning naming it;
  `fail` leaves the whole point unresolved, with an error. An `alone` default
  is never promoted because a declared filler broke, and a point never
  resolves to a partial value.

A project filler is the project's to fix, so every defect in it is an error
whatever the point's inert policy (point 2): an envelope that breaks the
envelope schema (`backbone/filler.schema.json`), a version other than the
point's (the wiring's `[project filler version]` finding), a value the point's
schema refuses, removals on a `single` point. A file under the fillers prefix
whose path names no point is warned; one whose point no active provider
defines is inert — its envelope checked, its value never read.

How each resolution ended is one value of a closed set (`Outcome`), given where
the resolution decides that ending, together with the sentence that says why
for people: a reader of the point's document dispatches on the value, never on
the sentence.

`resolve_data_points` reads the repository and the one wiring;
`shared_resolution` computes it once per run of `pkit validate`
(`validators.once_per_run`): the `connections` member reports it, and the
status report shows how each point resolved. `resolve_point` resolves one
point alone, for `pkit connections resolve`: only its fillers are asked, so no
other point's command filler starts. Within a run each point resolves at most
once, whichever reader asks first, and points never read one another, so a
point resolved alone is the point resolved among all. A run of `pkit validate`
spans processes — a capability's validator reads a point through `pkit
connections resolve` — so each resolved point is also kept in the run cache
(`run_cache`), with the findings its resolution made and the bound it was
resolved under: whichever process of the run asks first resolves it, and every
other reads it (`shared_point`), its fillers started once. One resolution is
never kept: one in which a command filler gave no answer for want of the time
its asker had left (`CommandRun.clipped`) — a reader with more time might get
an answer, so the next reader resolves the point itself.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, cast

from jsonschema import Draft202012Validator
from referencing.exceptions import Unresolvable

from project_kit import agent_points as ap
from project_kit import backbone_schemas as bs
from project_kit import connections as cx
from project_kit import default_branch, run_cache, validators
from project_kit import slot_commands as sc
from project_kit.command_runner import (
    COMMANDS_KEY,
    Ending,
    RegisteredCommand,
    commands_of,
    resolve_command,
    run_command,
)
from project_kit.package_validate import PERSON_DECISION_KEY, role_of

# How a point's default takes part (COR-052 point 2), and its inert policy (point 6).
ALWAYS = "always"
ALONE = "alone"
FALLBACK = "fallback"
FAIL = "fail"

# The keys of a data point's declaration this layer reads, of a contribution's
# entry, and of the filler envelope.
DEFAULT_KEY = "default"
PARTICIPATION_KEY = "participation"
INERT_KEY = "inert"
VALUE_KEY = "value"
REMOVE_KEY = "remove"
ID_KEY = "id"
REASON_KEY = "reason"

# The origin of an entry, or of a `single` point's answer, that is not a
# capability. Each holds a space, so no component name can equal it.
PROJECT = "project filler"
DEFAULT = "the default"

# The reference a filler that reads history reads it at (COR-052 point 6).
HEAD = "HEAD"


# --- the model ------------------------------------------------------------


class FillerSource(Enum):
    """The three kinds of filler (COR-052 point 2)."""

    PROJECT = "project filler"
    CONTRIBUTION = "contribution"
    DEFAULT = "default"


class FillerState(Enum):
    """What became of one filler."""

    TAKEN = "taken"  # its answer is part of the point's value
    INERT = "inert"  # it was meant to answer and could not
    PASSED_OVER = "passed over"  # not asked: another answers first, not selected, not delivered


class Outcome(Enum):
    """How the resolution of a data point ended: one value from a closed set, which
    the document `pkit connections resolve --json` prints carries beside `why`, the
    sentence for people. Each is given where the resolution decides that ending,
    with its sentence, so a reader dispatches on this and never on the wording.

    A point that resolves with an inert filler among several is `resolved`: each
    filler's state says what became of it. A contribution that is not delivered —
    its capability provides a role for which it is not the selected provider
    (COR-053 point 1) — is not a declared filler, so a point it alone would fill
    is `unfilled`."""

    RESOLVED = "resolved"  # the point has a value, perhaps empty
    UNDEFINED = "undefined"  # no active provider defines it (`undefined_document`)
    UNFILLED = "unfilled"  # no filler is declared and the point has no default
    NO_ANSWER = "no-answer"  # every filler meant to answer is inert
    INERT_FAIL = "inert-fail"  # a filler meant to answer is inert, under the `fail` policy
    COLLISION = "collision"  # entries of its fillers collide under its combination
    SELECTION_NEEDED = "selection-needed"  # `single`, several contribute, none is selected
    SELECTION_UNMATCHED = "selection-unmatched"  # the selection names no contributor
    DEFINER_DEFECT = "definer-defect"  # its definer's declaration cannot be applied
    # An agent point: the project's file hides what it suppresses (COR-079 point 1).
    PROJECT_FILE_UNREADABLE = "project-file-unreadable"


@dataclass(frozen=True)
class FillerRead:
    """One state a command filler declares it reads beyond the working tree, and
    where it was read (COR-052 points 6 and 7).

    `history`: `ref` is `HEAD` and `commit` its commit — None in a repository
    with no commit yet, and both None when git cannot read HEAD here, history
    that exists and was not read (`default_branch.Head`) — and `shallow`
    whether the clone's history is cut short.
    `settled`: `ref` is the reference the default branch was read from and
    `commit` its commit; with no commit, `ref` is the branch's name when it has
    none yet (`DefaultBranch.unborn`) and None when it resolves to no commit
    here — the filler was then not started. `shallow` is None for `settled`."""

    state: str  # `validators.READS_HISTORY` or `READS_SETTLED`
    ref: str | None
    commit: str | None
    shallow: bool | None = None


@dataclass(frozen=True)
class Filler:
    """One filler considered for a point, and what became of it.

    `name` is who fills: the project filler's path, the contributing
    capability, or the provider whose default it is. `supplies` is how:
    `file`, `value`, `command '<reference>'`, or the default's participation.
    """

    source: FillerSource
    name: str
    supplies: str
    state: FillerState
    reason: str = ""  # why it is inert or passed over
    # A command filler: whether its command declares the query contract — among
    # its limits, needing no network. Declared and trusted, never enforced
    # (COR-050 point 2; ADR-057 point 4). None for any other filler.
    query_contract: bool | None = None
    # A command filler that declares `reads` and was asked: each state it
    # declared, and where it was read (COR-052 point 7). Empty for any other.
    reads: tuple[FillerRead, ...] = ()

    @property
    def label(self) -> str:
        if self.source is FillerSource.PROJECT:
            return f"{PROJECT} {self.name}"
        if self.source is FillerSource.DEFAULT:
            return f"default of {self.name} ({self.supplies})"
        return f"{self.name} ({self.supplies})"


@dataclass(frozen=True)
class Entry:
    """One entry of a `union` or `additive` point's value, with where it came from."""

    id: str
    value: Any
    origin: str  # `PROJECT`, a capability, or `DEFAULT`
    replaces: tuple[str, ...] = ()  # union: the origins whose entry of this id it replaced
    # On a point whose entries name commands: whether the command it names carries
    # the declaration's networked value (ADR-122 point 6). None on any other point.
    networked: bool | None = None


@dataclass(frozen=True)
class Removal:
    """A removal override of the project filler, and the fillers it dropped the id from."""

    id: str
    reason: str
    removed_from: tuple[str, ...]  # empty when it matched nothing


@dataclass(frozen=True)
class SetAside:
    """A project's entry the point's schema or the judgement of its command refused,
    set aside alone (COR-052 point 8). `id` is None where it has none, so it holds
    none."""

    id: str | None
    reason: str


@dataclass(frozen=True)
class ResolvedPoint:
    """How one data point resolved (COR-052 point 7: shown, with why)."""

    address: str
    provider: str
    policy: str
    inert_policy: str
    participation: str | None  # the default's, when the point declares one
    fillers: tuple[Filler, ...]
    outcome: Outcome  # how the resolution ended
    value: Any = None
    origin: str = ""  # `single`: the filler that answered
    entries: tuple[Entry, ...] = ()  # `union` / `additive`: the value's entries
    removals: tuple[Removal, ...] = ()
    why: str = ""  # why it is unresolved, for people; the outcome is the contract
    set_aside: tuple[SetAside, ...] = ()  # the project's entries set aside, on a marked point
    # Its acceptance of commands that read over the network, on a point whose
    # entries name commands; None where it accepts none (ADR-122 points 2 and 6).
    networked: cx.Networked | None = None
    # What an agent point says beside its value (COR-079 point 1); None on any other.
    agents: ap.AgentPoint | None = None

    @property
    def resolved(self) -> bool:
        return self.outcome is Outcome.RESOLVED


@dataclass(frozen=True)
class DataResolution:
    """Every data point of the project, how each resolved, and the findings."""

    points: tuple[ResolvedPoint, ...]
    filler_files: int  # files under the fillers prefix, strays included
    findings: tuple[validators.Finding, ...]
    notes: tuple[str, ...] = ()

    def point(self, address: str) -> ResolvedPoint | None:
        return next((p for p in self.points if p.address == address), None)


# --- resolving ------------------------------------------------------------


def shared_resolution(target_root: Path) -> DataResolution:
    """The data points, resolved once per run of `pkit validate` over the run's one
    wiring (ADR-057 point 2); outside a run — the status report — afresh."""
    return validators.once_per_run(
        ("data-points", target_root.resolve()), lambda: resolve_data_points(target_root)
    )


def resolve_data_points(target_root: Path) -> DataResolution:
    """Resolve every data point an active provider defines (the module docstring),
    as one run: the wiring, the point schemas and the filler files are each
    computed once for it, whether or not `pkit validate` is running."""
    return validators.as_one_run(lambda: _resolve(target_root))


def _resolve(target_root: Path) -> DataResolution:
    """Every data point, each resolved once per run (`_resolved`): the project
    filler files' findings, then each point's in the wiring's order — the same
    answer whichever point a reader of the run asked for first."""
    run = _data_run(target_root)
    outcomes = [_resolved(run, binding) for binding in _data_points(run.wiring)]
    findings = [*run.envelope_findings, *(f for o in outcomes for f in o.findings)]
    return DataResolution(
        points=tuple(o.point for o in outcomes),
        filler_files=run.filler_files,
        findings=tuple(findings),
        notes=run.notes,
    )


def _data_points(wiring: cx.Wiring) -> list[cx.PointBinding]:
    """The data points the active providers define, in the wiring's order."""
    return [p for p in wiring.points if p.point.kind is cx.PointKind.DATA]


def _data_run(target_root: Path) -> _Run:
    """What every data point of a run reads — the one wiring, the point schemas,
    the project's filler files with their envelopes checked — made once per run."""
    return validators.once_per_run(
        ("data-points-run", target_root.resolve()), lambda: _new_run(target_root)
    )


def _new_run(target_root: Path) -> _Run:
    files = cx.project_fillers(target_root)
    schema, notes = _filler_schema(target_root)
    run = _Run(
        root=target_root,
        wiring=cx.shared_wiring(target_root),
        schemas=cx.container_wiring(target_root).points,
        fillers={f.address: f for f in files if f.address is not None},
        prefix=cx.fillers_prefix(target_root).as_posix(),
        envelope=schema,
        filler_files=len(files),
        notes=notes,
    )
    run.check_envelopes(files)
    run.envelope_findings = tuple(run.findings)
    return run


@dataclass(frozen=True)
class _PointOutcome:
    """One data point resolved, with the findings its resolution made."""

    point: ResolvedPoint
    findings: tuple[validators.Finding, ...]


def _resolved(run: _Run, binding: cx.PointBinding) -> _PointOutcome:
    """The point `binding` resolved, once per run: its fillers are asked — a command
    filler started — at most once, whichever reader asks first, in this process
    or, through the run cache, in any process `pkit validate` started. Points do
    not read one another, so a point resolved alone is the point resolved among all.

    A resolution in which a command filler ran out of the time its asker had
    left is not put in the run cache: another process of the run may have more
    time, and reads the point by resolving it. Within this process it is kept —
    no later reader here has more time than the first."""
    address = binding.point.address

    def resolve() -> _PointOutcome:
        shared = _shared_outcome(run.root, address)
        if shared is not None:
            return shared
        start = len(run.findings)
        resolution = _Point(run, binding)
        outcome = _PointOutcome(resolution.resolve(), tuple(run.findings[start:]))
        if not resolution.clipped:
            run_cache.write(_cache_key(run.root, address), _entry_of(outcome, resolution.bound))
        return outcome

    return validators.once_per_run(("data-point", run.root.resolve(), address), resolve)


# --- sharing a resolved point across the processes of a run ---------------


def _cache_key(target_root: Path, address: str) -> str:
    return f"data-point {target_root.resolve()} {address}"


def _entry_of(outcome: _PointOutcome, bound: float | None) -> dict[str, Any]:
    """A resolved point as the run cache keeps it: its document, the findings its
    resolution made, which the `connections` member reports, and the tightest
    bound a command filler of it ran under — the first asker's; None when none
    ran."""
    return {
        "bound": bound,
        "point": point_document(outcome.point),
        "findings": [
            {
                "location": f.location,
                "message": f.message,
                "severity": f.severity.value,
                "label": f.label,
            }
            for f in outcome.findings
        ],
    }


def _shared_outcome(target_root: Path, address: str) -> _PointOutcome | None:
    """The point `address` as another process of the run resolved it, or None:
    no run cache, the point not yet resolved, or an entry this reading does not
    understand — a miss, never an error; the point is then resolved here."""
    entry = run_cache.read(_cache_key(target_root, address))
    if not isinstance(entry, Mapping):
        return None
    shared = cast("Mapping[str, Any]", entry)
    try:
        findings = tuple(
            validators.Finding(
                str(f["location"]),
                str(f["message"]),
                validators.Severity(f["severity"]),
                str(f["label"]),
            )
            for f in cast("list[Mapping[str, Any]]", shared["findings"])
        )
        return _PointOutcome(point_from_document(shared["point"]), findings)
    except (KeyError, TypeError, ValueError):  # not an entry `_entry_of` wrote
        return None


def _filler_schema(target_root: Path) -> tuple[Mapping[str, Any] | None, tuple[str, ...]]:
    """The envelope's schema from the tree, or None with the note saying why
    (ADR-056 point 1: a tree without it skips the shape check, never substitutes)."""
    try:
        return bs.load_backbone_schema(target_root, bs.FILLER_SCHEMA_KIND), ()
    except bs.BackboneSchemaMissing:
        note = "no filler schema present under .pkit/schemas/backbone/; envelopes not checked."
    except bs.BackboneSchemaInvalid:
        note = (
            "the filler schema does not load (the `schemas` member says why); envelopes not "
            "checked."
        )
    return None, (note,)


@dataclass(frozen=True)
class _Answer:
    """What one filler answered: a value, or why it is no answer."""

    value: Any = None
    inert: str | None = None
    removals: tuple[tuple[str, str, int], ...] = ()  # the project's: (id, reason, index)
    reported: bool = False  # an inert answer another finding already names
    aside: frozenset[int] = frozenset()  # the project's: the indices of its entries set aside

    @property
    def answered(self) -> bool:
        return self.inert is None


def _no_answer(reason: str, *, reported: bool = False) -> _Answer:
    return _Answer(inert=reason, reported=reported)


@dataclass(frozen=True)
class _State:
    """What a filler may read beyond the working tree, as one run reads it (COR-052
    point 6): HEAD — its commit, none yet, or why git cannot read it — whether the
    clone is shallow, and the default branch, resolved as a standing value reads it."""

    head: default_branch.Head
    shallow: bool
    branch: default_branch.DefaultBranch


def _declared_reads(entry: Mapping[Any, Any]) -> tuple[str, ...] | None:
    """The states a command leaf declares it reads beyond the working tree, in
    their canonical order — empty when it declares none — or None for a `reads`
    this reading does not understand: not a non-empty list of distinct known
    states (the package schema's error)."""
    if validators.READS_KEY not in entry:
        return ()
    declared = entry[validators.READS_KEY]
    if not isinstance(declared, list) or not declared:
        return None
    states = cast("list[Any]", declared)
    if any(s not in validators.READS_STATES for s in states) or len(set(states)) != len(states):
        return None
    return tuple(s for s in validators.READS_STATES if s in states)


@dataclass
class _Candidate:
    """A filler, before it is asked; `ask` evaluates it at most once."""

    source: FillerSource
    name: str
    supplies: str
    evaluate: Callable[[], _Answer]
    location: str  # where a finding about it points
    who: str  # how a finding's message names it
    query_contract: bool | None = None  # a command filler: its command declares the contract
    # A command filler that declares `reads`: where its states are read, once asked.
    reads: Callable[[], tuple[FillerRead, ...]] | None = None
    answer: _Answer | None = None

    def ask(self) -> _Answer:
        if self.answer is None:
            self.answer = self.evaluate()
        return self.answer

    @property
    def origin(self) -> str:
        if self.source is FillerSource.PROJECT:
            return PROJECT
        if self.source is FillerSource.DEFAULT:
            return DEFAULT
        return self.name

    def filler(self, state: FillerState, reason: str = "") -> Filler:
        """The filler as reported. What it reads is named only once it was asked:
        one passed over unasked read nothing."""
        reads = self.reads() if self.reads is not None and self.answer is not None else ()
        return Filler(
            self.source, self.name, self.supplies, state, reason, self.query_contract, reads
        )


@dataclass
class _Run:
    """One resolution: what every point reads, and the findings gathered."""

    root: Path
    wiring: cx.Wiring
    schemas: Mapping[str, bs.ActivePoint]
    fillers: Mapping[str, cx.FillerFile]
    prefix: str
    envelope: Mapping[str, Any] | None  # the filler envelope's schema; None when the tree has none
    filler_files: int = 0  # files under the fillers prefix, strays included
    notes: tuple[str, ...] = ()
    findings: list[validators.Finding] = field(default_factory=list[validators.Finding])
    envelope_findings: tuple[validators.Finding, ...] = ()  # the filler files', before any point
    unsound: dict[str, str] = field(default_factory=dict[str, str])  # address → why it is not read
    state: _State | None = None  # what fillers read beyond the working tree, once read

    def add(self, location: str, message: str, severity: validators.Severity) -> None:
        self.findings.append(validators.Finding(location, message, severity))

    def read_state(self) -> _State:
        """HEAD, whether the clone is shallow, and the default branch as a standing
        value reads it — read once per run, when a filler first declares `reads`."""
        if self.state is None:
            self.state = _State(
                head=default_branch.head(self.root),
                shallow=default_branch.is_shallow(self.root),
                branch=default_branch.resolve(self.root, standing=True),
            )
        return self.state

    def reads_of(self, states: tuple[str, ...]) -> tuple[FillerRead, ...]:
        """Where each of `states` is read in this run (`FillerRead`)."""
        state = self.read_state()
        reads: list[FillerRead] = []
        if validators.READS_HISTORY in states:
            head = state.head
            ref = HEAD if head.commit is not None or head.unborn else None
            reads.append(FillerRead(validators.READS_HISTORY, ref, head.commit, state.shallow))
        if validators.READS_SETTLED in states:
            branch = state.branch
            if branch.commit is not None:
                ref = branch.ref
            else:
                ref = branch.name if branch.unborn else None
            reads.append(FillerRead(validators.READS_SETTLED, ref, branch.commit))
        return tuple(reads)

    def package_location(self, capability: str, pointer: str) -> str:
        component = self.wiring.declarations.by_name(capability)
        if component is None:
            return capability
        return validators.location_of(component.file, self.root, pointer)

    def filler_path(self, address: str) -> str:
        """Where the project filler for `address` lives, whether or not it exists —
        for a finding whose fix is written there."""
        sub = bs.filler_subpath(address)
        return f"{self.prefix}/{sub.as_posix()}" if sub is not None else self.prefix

    def check_envelopes(self, files: Iterable[cx.FillerFile]) -> None:
        """Every file under the prefix: a stray is warned, a malformed envelope is an
        error, a filler whose point no active provider defines is inert."""
        schema = self.envelope
        for file in files:
            if file.address is None:
                self.add(
                    file.path,
                    f"not a project filler: under {self.prefix}/ a filler's path is "
                    f"`<publisher>/<role>/<point>.yaml`, each part a word, and this one names "
                    f"no point, so it binds to nothing; move or remove it (COR-052 point 2).",
                    validators.Severity.WARNING,
                )
                continue
            if file.problem is not None:
                self.unsound[file.address] = "it does not parse"
                self.add(file.path, f"project filler {file.problem}", validators.Severity.ERROR)
                continue
            if schema is not None:
                problems = bs.envelope_findings(file.document, schema)
            elif isinstance(file.document, Mapping) and VALUE_KEY in file.document:
                problems = []
            else:
                problems = [("", "expected a mapping carrying `schema_version` and `value`.")]
            for pointer, message in problems:
                self.add(
                    _at(file.path, pointer),
                    f"{message} (the filler envelope, COR-052 point 2)",
                    validators.Severity.ERROR,
                )
            if problems:
                self.unsound[file.address] = "its envelope is malformed"
            if self.wiring.data_point(file.address) is None:
                self.add(
                    file.path,
                    f"project filler for {file.address!r}: {self._undefined(file.address)}; "
                    f"inert — its envelope is checked, its value is not read (COR-052 point 2).",
                    validators.Severity.REPORT,
                )

    def _undefined(self, address: str) -> str:
        return undefined_why(self.wiring, address)


def undefined_why(wiring: cx.Wiring, address: str) -> str:
    """Why no active provider defines the data point `address`."""
    role = role_of(address) or address
    binding = wiring.role(role)
    if binding is None or binding.active is None:
        return f"role {role!r} has no active provider"
    return (
        f"{binding.active!r}, the active provider of role {role!r}, defines no data "
        f"point {address!r}"
    )


@dataclass
class _Point:
    """The resolution of one data point: its fillers, asked by precedence."""

    run: _Run
    binding: cx.PointBinding
    fillers: list[Filler] = field(default_factory=list[Filler])
    inert: list[_Candidate] = field(default_factory=list[_Candidate])
    validator: Draft202012Validator | None = None
    # The command fillers' runs: the tightest bound one ran under, and whether one
    # gave no answer for want of the time its asker had left (`CommandRun.clipped`).
    bound: float | None = None
    clipped: bool = False
    # A point whose schema marks the fields of a command its entries name, and the
    # project's entries its resolution set aside (COR-052 point 8).
    marks: sc.Marks | None = None
    set_aside: tuple[SetAside, ...] = ()
    address: str = field(init=False)
    policy: str = field(init=False)
    inert_policy: str = field(init=False)
    default: tuple[Any, str] | None = field(init=False)  # (value, participation)

    def __post_init__(self) -> None:
        point = self.binding.point
        declaration = _declared(self.run.wiring.declarations, point.provider, point.pointer)
        self.address = point.address
        self.policy = point.policy or cx.SINGLE
        self.inert_policy = _inert_policy(declaration.get(INERT_KEY))
        self.default = _default(declaration.get(DEFAULT_KEY))

    def resolve(self) -> ResolvedPoint:
        ending = self._ending()
        if self.marks is not None:
            ending["entries"] = tuple(
                dataclasses.replace(entry, networked=self._names_networked(entry, self.marks))
                for entry in ending.get("entries", ())
            )
        category = self.binding.point.agent_category
        if category is not None and "agents" not in ending:
            # Its definer's declaration or schema cannot be applied: no entry is judged.
            ending["agents"] = ap.AgentPoint(category, self._agent_file()[1])
        return ResolvedPoint(
            address=self.address,
            provider=self.binding.point.provider,
            policy=self.policy,
            inert_policy=self.inert_policy,
            participation=self.default[1] if self.default is not None else None,
            **ending,
            set_aside=self.set_aside,
            networked=self.accepts if self.marks is not None else None,
        )

    @property
    def accepts(self) -> cx.Networked | None:
        """The point's acceptance of commands that read over the network, as its
        definer declares it (ADR-122 point 2)."""
        return self.binding.point.networked

    def _names_networked(self, entry: Entry, marks: sc.Marks) -> bool:
        """Whether an entry of the point's value names a command that carries the
        declaration's networked value, wherever the entry comes from."""
        named: object = entry.value
        if not isinstance(named, Mapping):
            return False
        capability = None if entry.origin == PROJECT else entry.origin
        if entry.origin == DEFAULT:
            capability = self.binding.point.provider
        commands: sc.Commands = (
            sc.capability_commands(self.run.wiring.declarations, capability)
            if capability is not None
            else {}
        )
        value = cast("Mapping[str, Any]", named)
        return sc.declares_networked(marks, value, capability=capability, commands=commands)

    def _ending(self) -> dict[str, Any]:
        """How the point resolves: its fillers, its outcome, and its value or why not."""
        if self.policy not in cx.COMBINATIONS:
            return self._unresolved(
                Outcome.DEFINER_DEFECT,
                f"it declares an unknown combination policy {self.policy!r}",
            )
        active = self.run.schemas.get(self.address)
        if active is None or active.validator is None:
            why = active.unavailable if active is not None else "no point schema is loaded"
            point = self.binding.point
            self.run.add(
                self.run.package_location(point.provider, f"{point.pointer}/schema"),
                f"the schema of data point {self.address!r} cannot be applied ({why}); the "
                f"point does not resolve until it can.",
                validators.Severity.WARNING,
            )
            return self._unresolved(Outcome.DEFINER_DEFECT, f"its schema cannot be applied: {why}")
        self.validator = active.validator
        category = self.binding.point.agent_category
        if category is not None:
            return self._agents(category)
        marks, defect = sc.read_marks(active.validator.schema)
        if marks is not None and self.policy == cx.SINGLE:
            marks, defect = (
                None,
                (
                    f"`{sc.MARKS_KEY}` marks a `single` point, which has no entries to name "
                    f"commands; such a point is `union` or `additive`"
                ),
            )
        if (
            defect is None
            and marks is not None
            and marks.project_files
            and self.accepts is not None
            and self.accepts.person_decision
        ):
            marks, defect = (
                None,
                (
                    f"the point says a person's decision rests on its answer "
                    f"(`{PERSON_DECISION_KEY}: true`), and `{sc.PROJECT_FILES_MARK}: true` lets "
                    f"the project's entries name a file, which such a point admits none of "
                    f"(ADR-122 point 2)"
                ),
            )
        if defect is not None:
            point = self.binding.point
            self.run.add(
                self.run.package_location(point.provider, f"{point.pointer}/schema"),
                f"the schema of data point {self.address!r} marks the fields of a command its "
                f"entries name without requiring them in the one form the backbone reads "
                f"(COR-052 point 8): {defect}; the point does not resolve until it does.",
                validators.Severity.WARNING,
            )
            return self._unresolved(
                Outcome.DEFINER_DEFECT,
                f"its schema marks the fields of a command its entries name without requiring "
                f"them: {defect}",
            )
        self.marks = marks
        return self._single() if self.policy == cx.SINGLE else self._merged()

    # --- the candidates

    def _declared_fillers(self) -> tuple[_Candidate | None, list[cx.Binding]]:
        """The project filler and the contributions meant to answer. A contribution
        whose capability is a provider that is not the selected one is not
        delivered (COR-053 point 1): it is passed over here."""
        eligible: list[cx.Binding] = []
        for b in sorted(self.binding.bindings, key=lambda b: b.counterpart.capability):
            if b.counterpart.kind is not cx.CounterpartKind.CONTRIBUTION:
                continue
            if b.status is cx.BindingStatus.INERT_PROVIDER:
                self.fillers.append(
                    self._contribution(b).filler(
                        FillerState.PASSED_OVER,
                        f"not delivered: {b.counterpart.capability!r} provides a role for which "
                        f"it is not the selected provider",
                    )
                )
                continue
            eligible.append(b)
        return self._project(), eligible

    def _project(self) -> _Candidate | None:
        file = self.run.fillers.get(self.address)
        if file is None:
            return None
        return _Candidate(
            FillerSource.PROJECT,
            file.path,
            "file",
            lambda: self._project_answer(file),
            location=file.path,
            who=f"the project filler {file.path}",
        )

    def _contribution(self, b: cx.Binding) -> _Candidate:
        c = b.counterpart
        entry = _declared(self.run.wiring.declarations, c.capability, c.pointer)
        command = None if VALUE_KEY in entry else self._command(c)
        # A `reads` not understood names nothing: the filler is not started.
        states = (_declared_reads(command.entry) if command is not None else ()) or ()
        return _Candidate(
            FillerSource.CONTRIBUTION,
            c.capability,
            _supplies(entry, c),
            lambda: self._contribution_answer(b, entry, command),
            location=self.run.package_location(c.capability, c.pointer),
            who=f"the contribution of {c.capability!r}",
            query_contract=(
                command.entry.get(validators.QUERY_CONTRACT_KEY) is True
                if command is not None
                else None
            ),
            reads=(lambda: self.run.reads_of(states)) if states else None,
        )

    def _command(self, c: cx.Counterpart) -> RegisteredCommand | None:
        """The `commands:` leaf a contribution names as its filler, when it names one
        that exists (the packages member reports one that does not)."""
        component = self.run.wiring.declarations.by_name(c.capability)
        if c.command is None or component is None:
            return None
        commands = commands_of(component.component_dir, component.package.get(COMMANDS_KEY))
        return resolve_command(commands, c.command)

    def _default_candidate(self) -> _Candidate | None:
        if self.default is None:
            return None
        value, participation = self.default
        point = self.binding.point
        return _Candidate(
            FillerSource.DEFAULT,
            point.provider,
            participation,
            lambda: self._value_answer(value, point.provider),
            location=self.run.package_location(
                point.provider, f"{point.pointer}/{DEFAULT_KEY}/{VALUE_KEY}"
            ),
            who=f"the default of {point.provider!r}",
        )

    def _default_takes_part(self, declared: bool) -> bool:
        """`always`, or `alone` with no other filler declared (COR-052 point 2)."""
        return self.default is not None and (self.default[1] == ALWAYS or not declared)

    # --- the answers

    def _project_answer(self, file: cx.FillerFile) -> _Answer:
        unsound = self.run.unsound.get(self.address)
        if unsound is not None:
            return _no_answer(unsound, reported=True)
        if not self.binding.filler_compatible:
            return _no_answer(
                _behind(file.version, self.binding.point.version),
                reported=True,  # the wiring's `[project filler version]` error
            )
        document = cast("Mapping[str, Any]", file.document)
        value = document[VALUE_KEY]
        aside: list[SetAside] = []
        indices: set[int] = set()
        if self.marks is not None:
            found, set_aside = self._marked_problems(value, self.marks)
            for index, entry in set_aside:
                indices.add(index)
                aside.append(entry)
                label = repr(entry.id) if entry.id is not None else f"at /{VALUE_KEY}/{index}"
                self.run.add(
                    _at(file.path, f"/{VALUE_KEY}/{index}"),
                    f"entry {label} of the project filler for {self.address!r} is set aside: "
                    f"{entry.reason}; the file's other entries and its removal overrides stand "
                    f"(COR-052 point 8).",
                    validators.Severity.ERROR,
                )
        else:
            found = self._value_problems(value)
        problems = [(f"/{VALUE_KEY}{p}", m) for p, m in found]
        removals = cast("list[Mapping[str, str]]", document.get(REMOVE_KEY) or [])
        if removals and self.policy == cx.SINGLE:
            problems.append(
                (
                    f"/{REMOVE_KEY}",
                    "a `single` point takes no removal overrides: its one answer is the "
                    "project filler's `value`.",
                )
            )
        for pointer, message in problems:
            self.run.add(
                _at(file.path, pointer),
                f"{message} (the project filler for {self.address!r}, COR-052 point 2)",
                validators.Severity.ERROR,
            )
        if problems:
            return _no_answer("its value does not fit the point", reported=True)
        self.set_aside = tuple(aside)
        return _Answer(
            value,
            removals=tuple((r[ID_KEY], r[REASON_KEY], i) for i, r in enumerate(removals)),
            aside=frozenset(indices),
        )

    def _marked_problems(
        self, value: Any, marks: sc.Marks
    ) -> tuple[list[tuple[str, str]], list[tuple[int, SetAside]]]:
        """A project's value on a marked point: the problems that leave the file
        without an answer whole — the value's own, not one entry's, and its ids —
        or, with none, each entry its schema or the judgement refuses, with its
        index, to set aside alone (COR-052 point 8). Each entry is validated with
        the offline literal in its declaration field, and judged by the value it
        gives (ADR-122 point 3)."""
        found = self._schema_problems(
            [sc.with_offline_declaration(marks, entry) for entry in cast("list[Any]", value)]
            if isinstance(value, list)
            else value
        )
        if isinstance(found, str):
            return [("", found)], []
        whole: list[tuple[str, str]] = []
        refused: dict[int, list[str]] = {}
        for path, message in found:
            if path and path[0].isdigit():
                inner = _pointer(path[1:])
                refused.setdefault(int(path[0]), []).append(
                    f"{inner}: {message}" if inner else message
                )
            else:
                whole.append((_pointer(path), message))
        if not whole:
            # An entry the schema refused is set aside without an id as with one;
            # an id that repeats is the file's, whichever entry the schema refused,
            # as on any other point.
            entries = cast("list[Any]", value)
            whole = [
                (pointer, message)
                for pointer, message in _entry_problems(value)
                if not _set_aside_without_id(pointer, entries, refused)
            ]
        if whole:
            return whole, []
        entries = cast("list[Any]", value)
        judged = {
            index: sc.judge(
                self.run.root,
                marks,
                entry,
                capability=None,
                commands={},
                accepts_networked=self.accepts is not None,
            )
            for index, entry in enumerate(entries)
            if index not in refused
        }
        reasons = {
            **{index: "; ".join(messages) for index, messages in refused.items()},
            **{index: fault for index, fault in judged.items() if isinstance(fault, str)},
        }
        return [], [
            (index, SetAside(_entry_id(entries[index]), reasons[index]))
            for index in sorted(reasons)
        ]

    def _contribution_answer(
        self, b: cx.Binding, entry: Mapping[str, Any], command: RegisteredCommand | None
    ) -> _Answer:
        c = b.counterpart
        if b.status is cx.BindingStatus.INERT_VERSION:
            return _no_answer(
                _behind(c.version, self.binding.point.version),
                reported=self.inert_policy == FALLBACK,  # the wiring's `[point version]` warning
            )
        if VALUE_KEY in entry:
            return self._value_answer(entry[VALUE_KEY], c.capability)
        if c.command is not None:
            return self._command_answer(c.capability, c.command, command)
        return _no_answer("it supplies no data: it declares neither `value` nor `command`")

    def _command_answer(
        self, capability: str, reference: str, command: RegisteredCommand | None
    ) -> _Answer:
        """Run a command filler under the query policy and read its envelope
        (COR-052 point 6; the lifecycle README, "How a registered command is
        run"). It takes no parameter: `--json` alone, and no base named for the
        run reaches it. Anything but a whole, fitting envelope is no answer. The
        first four defects are the packages member's errors as well, so under
        `fallback` they earn no second finding. A filler that declares it reads
        settled state is not started while the default branch cannot be read."""
        if command is None:
            return _no_answer(
                f"its command {reference!r} is not declared in `commands:`", reported=True
            )
        if validators.query_contract(command.entry) is validators.Contract.NETWORKED:
            return _no_answer(
                f"its command {reference!r} {validators.NETWORKED_DECLARED}; a filler needs "
                f"no network, so it is not run",
                reported=True,
            )
        if command.entry.get(validators.QUERY_CONTRACT_KEY) is not True:
            return _no_answer(
                f"its command {reference!r} does not declare the query contract "
                f"(`{validators.QUERY_CONTRACT_KEY}: true`), so it is not run",
                reported=True,
            )
        states = _declared_reads(command.entry)
        if states is None:
            return _no_answer(
                f"its command {reference!r} declares a `{validators.READS_KEY}` that is not a "
                f"list of distinct states among {', '.join(validators.READS_STATES)}, so it "
                f"is not run",
                reported=True,
            )
        if not command.script.is_file():
            return _no_answer(
                f"its command {reference!r} names a script that does not exist", reported=True
            )
        if validators.READS_SETTLED in states:
            refused = self._unreadable_settled(reference)
            if refused is not None:
                return refused
        run = run_command(
            command.script,
            [validators.QUERY_FLAG],
            cwd=self.run.root,
            extra_env=validators.OFFLINE_MARKER,
            drop_env=validators.QUERY_DROPPED_ENV,
        )
        self.bound = run.bound_seconds if self.bound is None else min(self.bound, run.bound_seconds)
        if run.ending is not Ending.ANSWERED:
            self.clipped = self.clipped or run.clipped
            return _no_answer(validators.why_no_answer(run, reference).rstrip("."))
        return self._envelope_answer(capability, reference, run.document)

    def _unreadable_settled(self, reference: str) -> _Answer | None:
        """The refusal of a filler that reads settled state while the default branch
        resolves to no commit (COR-052 point 6): state that exists and cannot be
        reached from this clone gives no answer, never an empty one, so the filler
        is not started. None when the branch has a commit, or has none yet — state
        that does not exist yet holds nothing, and the filler answers empty. The
        fixes are the fetch and the declaration; a base never reaches a filler, so
        naming one is none."""
        branch = self.run.read_state().branch
        if branch.commit is not None or branch.unborn:
            return None
        problem = branch.problem or f"the default branch {branch.name!r} resolves to no commit"
        return _no_answer(
            f"its command {reference!r} reads the default branch, and {problem.rstrip('.')}; "
            f"a base named for the run does not reach a filler"
        )

    def _envelope_answer(self, capability: str, reference: str, document: Any) -> _Answer:
        """A command filler's answer: exactly the envelope — `schema_version` at the
        point's version and `value` — with a value that fits the point."""
        problems = (
            bs.envelope_findings(document, self.run.envelope)
            if self.run.envelope is not None
            else []
        )
        if not isinstance(document, Mapping) or VALUE_KEY not in document:
            problems = problems or [("", "expected the filler envelope `{schema_version, value}`")]
        if problems:
            pointer, message = problems[0]
            where = f" at {pointer}" if pointer else ""
            return _no_answer(
                f"command {reference!r} printed no filler envelope{where}: {message.rstrip('.')}"
            )
        envelope = cast("Mapping[str, Any]", document)
        if REMOVE_KEY in envelope:
            return _no_answer(
                f"command {reference!r} answered with `{REMOVE_KEY}`: removal overrides are "
                f"the project's alone"
            )
        version = envelope.get(bs.POINT_VERSION_FIELD)
        if version != self.binding.point.version:
            return _no_answer(
                f"command {reference!r} answered for version {version}; the point is at "
                f"version {self.binding.point.version}"
            )
        return self._value_answer(envelope[VALUE_KEY], capability)

    def _value_answer(self, value: Any, capability: str) -> _Answer:
        """A capability's value, or the default's — `capability` the one it comes
        from, the provider for the default. On a marked point an entry the
        judgement refuses leaves the whole value without an answer (COR-052
        point 8)."""
        problems = self._value_problems(value)
        if not problems and self.marks is not None:
            return self._judged_answer(value, capability, self.marks)
        if not problems:
            return _Answer(value)
        pointer, message = problems[0]
        where = f" at {pointer}" if pointer else ""
        more = f" (and {len(problems) - 1} more)" if len(problems) > 1 else ""
        return _no_answer(f"its value does not fit the point{where}: {message}{more}")

    def _judged_answer(self, value: Any, capability: str, marks: sc.Marks) -> _Answer:
        commands = sc.capability_commands(self.run.wiring.declarations, capability)
        faults = [
            f"entry {entry_id!r} {fault}"
            for entry_id, entry in _identified(value)
            for fault in [
                sc.judge(
                    self.run.root,
                    marks,
                    entry,
                    capability=capability,
                    commands=commands,
                    accepts_networked=self.accepts is not None,
                )
            ]
            if isinstance(fault, str)
        ]
        if not faults:
            return _Answer(value)
        more = f" (and {len(faults) - 1} more)" if len(faults) > 1 else ""
        return _no_answer(f"{faults[0]}{more}")

    def _value_problems(self, value: Any) -> list[tuple[str, str]]:
        """`(pointer, message)` per way `value` does not fit the point: its schema,
        then — for `union` and `additive` — the entries' ids."""
        found = self._schema_problems(value)
        if isinstance(found, str):
            return [("", found)]
        problems = [(_pointer(path), message) for path, message in found]
        if not problems and self.policy != cx.SINGLE:
            problems = _entry_problems(value)
        return problems

    def _schema_problems(self, value: Any) -> list[tuple[tuple[str, ...], str]] | str:
        """`(path, message)` per way `value` breaks the point's schema, in path
        order, or why the schema could not be applied to it."""
        validator = cast(Draft202012Validator, self.validator)
        try:
            errors = sorted(
                validator.iter_errors(value), key=lambda e: [str(p) for p in e.absolute_path]
            )
        except Unresolvable as exc:
            return f"the point's schema does not resolve `$ref` {exc.ref!r}"
        return [problem for error in errors for problem in bs.expand_schema_error(error)]

    # --- `single`: the first filler in precedence order answers alone

    def _single(self) -> dict[str, Any]:
        project, eligible = self._declared_fillers()
        declared = project is not None or bool(eligible)
        selected = self.binding.selected
        chain = [project] if project is not None else []
        behind: list[_Candidate] = []  # out of step, meant to answer unless the project does
        if selected is not None:
            for b in eligible:
                candidate = self._contribution(b)
                if b.counterpart.capability == selected:
                    chain.append(candidate)
                else:
                    self.fillers.append(
                        candidate.filler(
                            FillerState.PASSED_OVER,
                            f"not selected: the contributor selection names {selected!r}",
                        )
                    )
        else:
            bound = [b for b in eligible if b.status is cx.BindingStatus.BOUND]
            behind = [self._contribution(b) for b in eligible if b not in bound]
            if len(bound) > 1:
                for candidate in [*map(self._contribution, bound), *behind]:
                    self.fillers.append(candidate.filler(FillerState.PASSED_OVER, _AMBIGUOUS))
                return self._single_ambiguous(project)
            chain.extend(self._contribution(b) for b in bound)
        default = self._default_candidate()
        if default is not None and self._default_takes_part(declared):
            chain.append(default)

        answerer = self._ask_in_order(chain)
        for candidate in behind:
            if answerer is not None and answerer.source is FillerSource.PROJECT:
                self.fillers.append(
                    candidate.filler(FillerState.PASSED_OVER, "the project filler answers first")
                )
            else:
                self._mark_inert(candidate, candidate.ask())
        if default is not None and default not in chain:
            self._pass_over_default(default)

        if self.inert and self.inert_policy == FAIL:
            return self._unresolved(Outcome.INERT_FAIL, _FAIL_WHY)
        if answerer is not None:
            return self._resolved(
                value=cast(_Answer, answerer.answer).value, origin=answerer.origin
            )
        if selected is not None and not any(c.name == selected for c in chain):
            return self._unresolved(
                Outcome.SELECTION_UNMATCHED,
                f"the contributor selection names {selected!r}, which does not contribute to it",
            )
        if chain or behind:
            return self._unresolved(Outcome.NO_ANSWER, _NO_ANSWER)
        return self._unresolved(Outcome.UNFILLED, _UNFILLED)

    def _single_ambiguous(self, project: _Candidate | None) -> dict[str, Any]:
        """Several contributions and no selection: only the project filler, which
        precedes them all, can answer; the default never stands in for a choice
        nobody made."""
        default = self._default_candidate()
        if default is not None:
            self.fillers.append(default.filler(FillerState.PASSED_OVER, _AMBIGUOUS))
        answerer = self._ask_in_order([project] if project is not None else [])
        if answerer is not None and not (self.inert and self.inert_policy == FAIL):
            return self._resolved(value=cast(_Answer, answerer.answer).value, origin=PROJECT)
        return self._unresolved(Outcome.SELECTION_NEEDED, _AMBIGUOUS)

    def _ask_in_order(self, chain: list[_Candidate]) -> _Candidate | None:
        """Ask each in turn until one answers; the rest are passed over. Under
        `fail`, an inert filler stops the asking."""
        answerer: _Candidate | None = None
        stopped = False
        for candidate in chain:
            if answerer is not None:
                self.fillers.append(
                    candidate.filler(
                        FillerState.PASSED_OVER, f"{_owner(answerer.origin)} answers first"
                    )
                )
            elif stopped:
                self.fillers.append(candidate.filler(FillerState.PASSED_OVER, _STOPPED))
            else:
                answer = candidate.ask()
                if answer.answered:
                    answerer = candidate
                    self.fillers.append(candidate.filler(FillerState.TAKEN))
                else:
                    self._mark_inert(candidate, answer)
                    stopped = self.inert_policy == FAIL
        return answerer

    # --- `union` and `additive`: every filler answers, merged by id

    def _merged(self) -> dict[str, Any]:
        project, eligible = self._declared_fillers()
        declared = project is not None or bool(eligible)
        contributions = [self._contribution(b) for b in eligible]
        default = self._default_candidate()
        asking = [c for c in (project, *contributions) if c is not None]
        if default is not None and self._default_takes_part(declared):
            asking.append(default)
        for candidate in asking:
            answer = candidate.ask()
            if answer.answered:
                self.fillers.append(candidate.filler(FillerState.TAKEN))
            else:
                self._mark_inert(candidate, answer)
        if default is not None and default not in asking:
            self._pass_over_default(default)
        if self.inert and self.inert_policy == FAIL:
            return self._unresolved(Outcome.INERT_FAIL, _FAIL_WHY)
        taken = [c for c in asking if cast(_Answer, c.answer).answered]
        if taken:
            return self._merge(taken)
        if asking:
            return self._unresolved(Outcome.NO_ANSWER, _NO_ANSWER)
        return self._unresolved(Outcome.UNFILLED, _UNFILLED)

    def _merge(self, taken: list[_Candidate]) -> dict[str, Any]:
        """The answers of `taken`, in precedence order, merged by the point's policy.
        The project's removal overrides first drop their ids from every other filler."""
        project = next((c for c in taken if c.source is FillerSource.PROJECT), None)
        project_answer = project.answer if project is not None else None
        own = _own_entries(project_answer) if project_answer is not None else []
        removals = project_answer.removals if project_answer is not None else ()
        removed = {rid for rid, _reason, _index in removals}
        dropped: dict[str, list[str]] = {}

        def kept(candidate: _Candidate) -> list[tuple[str, Any]]:
            out: list[tuple[str, Any]] = []
            for entry_id, value in _identified(cast(_Answer, candidate.answer).value):
                if entry_id in removed:
                    dropped.setdefault(entry_id, []).append(candidate.origin)
                else:
                    out.append((entry_id, value))
            return out

        capabilities = [(c.origin, kept(c)) for c in taken if c.source is FillerSource.CONTRIBUTION]
        default = next((kept(c) for c in taken if c.source is FillerSource.DEFAULT), [])
        records = tuple(
            Removal(rid, reason, tuple(dropped.get(rid, ()))) for rid, reason, _i in removals
        )
        for (rid, _reason, index), record in zip(removals, records, strict=True):
            if not record.removed_from and project is not None:
                self.run.add(
                    _at(project.name, f"/{REMOVE_KEY}/{index}"),
                    f"removal override {rid!r} matches no entry the other fillers of "
                    f"{self.address!r} supply; it removes nothing.",
                    validators.Severity.INFO,
                )
        merge = _union if self.policy == cx.UNION else _additive
        entries, collisions = merge(own, capabilities, default)
        for collision in collisions:
            self._collision(collision, project)
        if collisions:
            clash = "; ".join(f"{c.id!r} ({c.first}, {c.second})" for c in collisions)
            return self._unresolved(
                Outcome.COLLISION, f"entries collide: {clash}", removals=records
            )
        entries = [e for e in entries if e.value is not _HELD]
        return self._resolved(
            value=[e.value for e in entries], entries=tuple(entries), removals=records
        )

    def _collision(self, collision: _Collision, project: _Candidate | None) -> None:
        path = self.run.filler_path(self.address)
        if collision.index is not None and project is not None:
            location = _at(project.name, f"/{VALUE_KEY}/{collision.index}")
            message = (
                f"entry {collision.id!r} of the project filler collides with the one "
                f"{_owner(collision.first)} supplies to additive point {self.address!r}: an "
                f"additive point merges without overriding — drop theirs under `remove`, with "
                f"a reason, or give yours another id (COR-052 point 3)."
            )
        elif self.policy == cx.UNION:
            location = path
            message = (
                f"{_owner(collision.first)} and {_owner(collision.second)} both supply entry "
                f"{collision.id!r} to union point {self.address!r}; settle it in the project "
                f"filler at {path}: an entry with that id replaces both, or `remove` drops it "
                f"with a reason (COR-052 points 3 and 4)."
            )
        else:
            location = path
            message = (
                f"{_owner(collision.first)} and {_owner(collision.second)} both supply entry "
                f"{collision.id!r} to additive point {self.address!r}; drop the id under "
                f"`remove` in the project filler at {path}, with a reason, and supply the "
                f"entry you want there (COR-052 point 3)."
            )
        self.run.add(location, message, validators.Severity.ERROR)

    # --- an agent point: `union`, its entries judged one by one (COR-079 point 1)

    def _agents(self, category: str) -> dict[str, Any]:
        point = self.binding.point
        declaration = _declared(self.run.wiring.declarations, point.provider, point.pointer)
        defect = ap.point_defect(declaration, point.provider)
        if defect is not None:  # the packages member's error
            return self._unresolved(
                Outcome.DEFINER_DEFECT, f"it cannot be an agent point: {defect[1]}"
            )
        document, file = self._agent_file()
        removals = cast("list[Mapping[str, str]]", document.get(REMOVE_KEY) or [])
        rules = ap.Rules(
            version=point.version,
            suppressed=frozenset(r[ID_KEY] for r in removals),
            name_of=_entry_id,
            schema_problems=self._schema_problems,
            ships=ap.definitions_shipped(self.run.root),
        )
        judged = [
            (candidate, ap.judge(given, rules))
            for candidate, given in self._agent_fillers(document, file)
        ]
        for candidate, filler in judged:
            if filler.inert:
                candidate.answer = candidate.answer or _no_answer(filler.inert)
                self._mark_inert(candidate, candidate.answer)
            else:
                self.fillers.append(candidate.filler(FillerState.TAKEN))
            self._report_refused(candidate, filler)
        self._report_unmatched(removals, [filler for _candidate, filler in judged], file)
        return self._agent_ending(category, file, judged, removals)

    def _agent_file(self) -> tuple[Mapping[str, Any], ap.ProjectFile]:
        """The project's file for an agent point and what it says of itself; an empty
        document where it has none, or where what it suppresses or overrides
        cannot be read."""
        path = self.run.filler_path(self.address)
        file = self.run.fillers.get(self.address)
        if file is None:
            return {}, ap.ProjectFile(path)
        why = self.run.unsound.get(self.address, "")
        if not why:
            document = cast("Mapping[str, Any]", file.document)
            if isinstance(document[VALUE_KEY], list):
                behind = ""
                if not self.binding.filler_compatible:
                    behind = _behind(file.version, self.binding.point.version)
                return document, ap.ProjectFile(
                    file.path, present=True, version=file.version, why=behind
                )
            why = "its value is no list of entries"
            self.run.add(
                _at(file.path, f"/{VALUE_KEY}"),
                f"the project filler for {self.address!r} gives no list of entries, so what it "
                f"overrides cannot be read, which blocks every candidate (COR-079 point 1).",
                validators.Severity.ERROR,
            )
        return {}, ap.ProjectFile(file.path, True, False, file.version, why)

    def _agent_fillers(
        self, document: Mapping[str, Any], file: ap.ProjectFile
    ) -> list[tuple[_Candidate, ap.Given]]:
        """Each filler of an agent point with what it wrote, none of it run or judged:
        its entries are written, never a command's output (COR-079 point 1)."""
        project, eligible = self._declared_fillers()
        out: list[tuple[_Candidate, ap.Given]] = []
        if project is not None:
            withheld = None
            if file.why:
                project.answer = _no_answer(file.why, reported=True)
                reason = ap.NoCandidate.VERSION if file.readable else ap.NoCandidate.PROJECT_FILE
                withheld = (reason, f"the project's file: {file.why}")
            out.append(
                (project, ap.Given(PROJECT, document.get(VALUE_KEY), None, withheld=withheld))
            )
        for b in eligible:
            candidate = self._contribution(b)
            entry = _declared(
                self.run.wiring.declarations, b.counterpart.capability, b.counterpart.pointer
            )
            why, reported = self._static_problem(b, entry)
            if why:
                candidate.answer = _no_answer(why, reported=reported)
            out.append(
                (
                    candidate,
                    ap.Given(
                        candidate.name,
                        entry.get(VALUE_KEY),
                        ap.capability_place(candidate.name),
                        withheld=(ap.NoCandidate.INERT_FILLER, f"its filler is inert: {why}")
                        if why
                        else None,
                    ),
                )
            )
        default = self._default_candidate()
        if default is not None and self.default is not None:
            given = ap.Given(default.name, self.default[0], ap.capability_place(default.name))
            out.append((default, given))
        return out

    def _static_problem(self, b: cx.Binding, entry: Mapping[str, Any]) -> tuple[str, bool]:
        """Why a contribution to an agent point is no answer as a whole, empty where it
        is one, and whether another finding says so already."""
        c = b.counterpart
        if b.status is cx.BindingStatus.INERT_VERSION:
            # The wiring's `[point version]` warning names it.
            return _behind(c.version, self.binding.point.version), True
        if VALUE_KEY in entry:
            return "", False
        if c.command is None:
            return "it supplies no data: it declares no `value`", False
        self.run.add(
            self.run.package_location(c.capability, f"{c.pointer}/command"),
            f"the contribution of {c.capability!r} to {self.address!r} names command "
            f"{c.command!r}, and the point's entries are candidate agents, which are written and "
            f"never a command's output: give them as `value`. The command is not run (COR-079 "
            f"point 1).",
            validators.Severity.ERROR,
        )
        return f"it names command {c.command!r}, and an agent point's entries are written", True

    def _report_refused(self, candidate: _Candidate, filler: ap.Judged) -> None:
        """One finding per entry in error or behind the point: the project's an error,
        a capability's a warning. A suppressed name is the project's word, and a
        filler that is no answer as a whole is reported as one."""
        project = filler.given.project
        if filler.given.withheld is not None or (filler.inert and not project):
            return
        base = f"/{VALUE_KEY}" if candidate.source is not FillerSource.DEFAULT else ""
        for refused in filler.refused:
            if refused.reason is ap.NoCandidate.SUPPRESSED and not project:
                continue
            label = repr(refused.name) if refused.name is not None else f"at {refused.index}"
            separator = ":" if project else ""
            self.run.add(
                f"{candidate.location}{separator}{base}/{refused.index}",
                f"entry {label} of {candidate.who} to {self.address!r} is no candidate: "
                f"{refused.why} (COR-079 point 1).",
                validators.Severity.ERROR if project else validators.Severity.WARNING,
            )

    def _report_unmatched(
        self,
        removals: list[Mapping[str, str]],
        judged: list[ap.Judged],
        file: ap.ProjectFile,
    ) -> None:
        """A suppression naming an agent no filler gives, inert ones counted, may be a
        misspelling (COR-079 point 1)."""
        given = {name for j in judged if not j.given.project for name in j.names}
        for index, removal in enumerate(removals):
            if removal[ID_KEY] not in given:
                self.run.add(
                    _at(file.path, f"/{REMOVE_KEY}/{index}"),
                    f"the project filler for {self.address!r} suppresses {removal[ID_KEY]!r}, "
                    f"which no filler gives; check the spelling (COR-079 point 1).",
                    validators.Severity.WARNING,
                )

    def _agent_ending(
        self,
        category: str,
        file: ap.ProjectFile,
        judged: list[tuple[_Candidate, ap.Judged]],
        removals: list[Mapping[str, str]],
    ) -> dict[str, Any]:
        """The candidates merged as every `union` is, or why the point has none."""
        fillers = [filler for _candidate, filler in judged]
        records = tuple(
            Removal(
                r[ID_KEY],
                r[REASON_KEY],
                tuple(
                    candidate.origin
                    for candidate, filler in judged
                    if not filler.given.project and not filler.inert and r[ID_KEY] in filler.names
                ),
            )
            for r in removals
        )

        def facts(
            entries: Iterable[Entry] = (),
            blocked: Mapping[str, tuple[ap.NoCandidate, str]] | None = None,
        ) -> ap.AgentPoint:
            provider = self.binding.point.provider
            return ap.agent_point(
                category,
                file,
                fillers,
                merged={
                    e.id: (provider if e.origin == DEFAULT else e.origin, e.value) for e in entries
                },
                suppressed=[(r[ID_KEY], r[REASON_KEY]) for r in removals],
                blocked=blocked,
                default=_entry_id(self.default[0][0]) if self.default is not None else None,
            )

        standing = {name for f in fillers for _index, name, _entry in f.candidates}
        if not judged:
            return self._unresolved(Outcome.UNFILLED, _UNFILLED, agents=facts())
        if not file.readable:
            why = f"the project's file cannot be read, which blocks every candidate: {file.why}"
            hidden = dict.fromkeys(standing, (ap.NoCandidate.PROJECT_FILE, why))
            return self._unresolved(
                Outcome.PROJECT_FILE_UNREADABLE, why, agents=facts(blocked=hidden)
            )
        if all(f.inert for f in fillers):
            return self._unresolved(Outcome.NO_ANSWER, _NO_ANSWER, removals=records, agents=facts())
        entries, collisions = _merged_agents(judged)
        if collisions:
            for collision in collisions:
                self._collision(collision, None)
            clash = "; ".join(f"{c.id!r} ({c.first}, {c.second})" for c in collisions)
            why = f"entries collide: {clash}"
            blocked: dict[str, tuple[ap.NoCandidate, str]] = dict.fromkeys(
                standing, (ap.NoCandidate.UNRESOLVED, f"the point does not resolve: {why}")
            )
            for c in collisions:
                blocked[c.id] = (
                    ap.NoCandidate.COLLISION,
                    f"{c.first} and {c.second} both give it, and the project has not settled it",
                )
            return self._unresolved(
                Outcome.COLLISION, why, removals=records, agents=facts(blocked=blocked)
            )
        return self._resolved(
            value=[e.value for e in entries],
            entries=tuple(entries),
            removals=records,
            agents=facts(entries),
        )

    # --- endings

    def _mark_inert(self, candidate: _Candidate, answer: _Answer) -> None:
        self.inert.append(candidate)
        self.fillers.append(candidate.filler(FillerState.INERT, answer.inert or ""))

    def _pass_over_default(self, default: _Candidate) -> None:
        """An `alone` default with another filler declared: it does not answer, and
        a declared filler that broke never promotes it (COR-052 point 6)."""
        reason = (
            "not promoted: a declared filler is inert"
            if self.inert
            else "another filler is declared"
        )
        self.fillers.append(default.filler(FillerState.PASSED_OVER, reason))

    def _resolved(self, **fields: Any) -> dict[str, Any]:
        self._report_inert(resolved=True)
        return {"fillers": tuple(self.fillers), "outcome": Outcome.RESOLVED, **fields}

    def _unresolved(self, outcome: Outcome, why: str, **fields: Any) -> dict[str, Any]:
        """No value, never a partial one: a filler that answered is not taken. The
        ending's outcome and its sentence are given together, where it is decided."""
        self._report_inert(resolved=False)
        fillers = tuple(
            dataclasses.replace(f, state=FillerState.PASSED_OVER, reason=_UNUSED)
            if f.state is FillerState.TAKEN
            else f
            for f in self.fillers
        )
        return {"fillers": fillers, "outcome": outcome, "why": why, **fields}

    def _report_inert(self, *, resolved: bool) -> None:
        """One finding per inert capability filler or default (COR-052 point 6): an
        error under `fail`; under `fallback` a warning, unless another finding
        already names it — an out-of-step contribution is the wiring's warning.
        The project filler's own errors name it whatever the policy."""
        for candidate in self.inert:
            answer = cast(_Answer, candidate.answer)
            if candidate.source is FillerSource.PROJECT:
                continue
            if self.inert_policy == FAIL:
                consequence = "the point's inert policy is `fail`, so it is unresolved"
                severity = validators.Severity.ERROR
            elif answer.reported:
                continue
            else:
                consequence = (
                    "the point resolves from the remaining fillers"
                    if resolved
                    else "no filler remains, so the point is unresolved"
                )
                severity = validators.Severity.WARNING
            self.run.add(
                candidate.location,
                f"{candidate.who} to {self.address!r} is inert: {answer.inert}; {consequence} "
                f"(COR-052 point 6).",
                severity,
            )


# --- merging --------------------------------------------------------------


@dataclass(frozen=True)
class _Collision:
    """One id two fillers supply. `index` is the project entry's, when one is involved."""

    id: str
    first: str
    second: str
    index: int | None = None


# What a project's entry set aside merges as (COR-052 point 8): it still holds its
# id, so it replaces a capability's entry of that id in a `union` point and
# collides with one in an `additive` point, and it leaves the value afterwards.
_HELD = object()


def _own_entries(answer: _Answer) -> list[tuple[int, str, Any]]:
    """The project's entries as the merge reads them, `(index, id, entry)`: each
    entry set aside that has an id stands as `_HELD`, and one without an id holds
    none, so it is left out."""
    own: list[tuple[int, str, Any]] = []
    for index, entry in enumerate(cast("list[Any]", answer.value)):
        entry_id = _entry_id(entry)
        if entry_id is not None:
            own.append((index, entry_id, _HELD if index in answer.aside else entry))
    return own


def _union(
    own: list[tuple[int, str, Any]],
    capabilities: list[tuple[str, list[tuple[str, Any]]]],
    default: list[tuple[str, Any]],
) -> tuple[list[Entry], list[_Collision]]:
    """Entries by id: the default's, each replaced whole by a capability's, each
    replaced whole by the project's; two capabilities with one id collide unless
    the project supplies it. Sorted by id — a union is a set."""
    result = {entry_id: Entry(entry_id, value, DEFAULT) for entry_id, value in default}
    owners: dict[str, list[str]] = {}
    for origin, entries in capabilities:
        for entry_id, value in entries:
            owners.setdefault(entry_id, []).append(origin)
            if len(owners[entry_id]) == 1:
                replaced = (DEFAULT,) if entry_id in result else ()
                result[entry_id] = Entry(entry_id, value, origin, replaced)
    for _index, entry_id, value in own:
        replaced = tuple(owners.get(entry_id, ())) or (
            (result[entry_id].origin,) if entry_id in result else ()
        )
        result[entry_id] = Entry(entry_id, value, PROJECT, replaced)
    own_ids = {entry_id for _index, entry_id, _value in own}
    collisions = [
        _Collision(entry_id, names[0], names[1])
        for entry_id, names in sorted(owners.items())
        if len(names) > 1 and entry_id not in own_ids
    ]
    return [result[entry_id] for entry_id in sorted(result)], collisions


def _merged_agents(
    judged: Iterable[tuple[_Candidate, ap.Judged]],
) -> tuple[list[Entry], list[_Collision]]:
    """An agent point's candidates merged as any `union`'s entries are. The project's
    entry that is no candidate still holds its name, so no other filler's answers
    in its place."""
    own: list[tuple[int, str, Any]] = []
    capabilities: list[tuple[str, list[tuple[str, Any]]]] = []
    default: list[tuple[str, Any]] = []
    for candidate, filler in judged:
        entries: list[tuple[str, Any]] = [(name, entry) for _i, name, entry in filler.candidates]
        if candidate.source is FillerSource.CONTRIBUTION:
            capabilities.append((candidate.origin, entries))
        elif candidate.source is FillerSource.DEFAULT:
            default = entries
        else:
            own.extend(filler.candidates)
            own.extend(
                (index, refused.name, _HELD)
                for index, refused in enumerate(filler.refused)
                if refused.name is not None
            )
    merged, collisions = _union(own, capabilities, default)
    return [entry for entry in merged if entry.value is not _HELD], collisions


def _additive(
    own: list[tuple[int, str, Any]],
    capabilities: list[tuple[str, list[tuple[str, Any]]]],
    default: list[tuple[str, Any]],
) -> tuple[list[Entry], list[_Collision]]:
    """Entries in precedence order — the project's, each capability's, the
    default's; any id supplied twice collides, the project's included."""
    entries = [Entry(entry_id, value, PROJECT) for _index, entry_id, value in own]
    seen = {entry_id: PROJECT for _index, entry_id, _value in own}
    own_index = {entry_id: index for index, entry_id, _value in own}
    collisions: list[_Collision] = []
    for origin, supplied in [*capabilities, (DEFAULT, default)]:
        for entry_id, value in supplied:
            first = seen.get(entry_id)
            if first is None:
                seen[entry_id] = origin
                entries.append(Entry(entry_id, value, origin))
            elif first == PROJECT:
                collisions.append(_Collision(entry_id, origin, PROJECT, own_index[entry_id]))
            else:
                collisions.append(_Collision(entry_id, first, origin))
    return entries, collisions


def _entry_problems(value: Any) -> list[tuple[str, str]]:
    """A `union` or `additive` value is a list of entries, each a string — its own
    id — or a mapping carrying a string `id`, no id twice."""
    if not isinstance(value, list):
        return [("", "a union or additive point's value is a list of entries.")]
    problems: list[tuple[str, str]] = []
    seen: set[str] = set()
    for index, entry in enumerate(cast("list[Any]", value)):
        entry_id = _entry_id(entry)
        if entry_id is None:
            problems.append(
                (
                    f"/{index}",
                    "an entry is a string — its own id — or a mapping with a string `id`.",
                )
            )
        elif entry_id in seen:
            problems.append((f"/{index}", f"entry id {entry_id!r} appears twice."))
        else:
            seen.add(entry_id)
    return problems


def _set_aside_without_id(pointer: str, entries: list[Any], refused: Mapping[int, Any]) -> bool:
    """Whether a problem `_entry_problems` found at `pointer` is only that an entry
    the schema refused has no id, which setting the entry aside answers: an id
    that appears twice is never such a problem, whichever entry carries it."""
    index = pointer.removeprefix("/")
    return index.isdigit() and int(index) in refused and _entry_id(entries[int(index)]) is None


def _entry_id(entry: Any) -> str | None:
    if isinstance(entry, str) and entry:
        return entry
    if isinstance(entry, Mapping):
        entry_id = cast("Mapping[str, Any]", entry).get(ID_KEY)
        return entry_id if isinstance(entry_id, str) and entry_id else None
    return None


def _identified(value: Any) -> list[tuple[str, Any]]:
    """`(id, entry)` for each entry of a value `_entry_problems` accepted."""
    return [(cast(str, _entry_id(e)), e) for e in cast("list[Any]", value)]


# --- reading the declarations ---------------------------------------------


def _declared(declarations: cx.Declarations, capability: str, pointer: str) -> Mapping[str, Any]:
    """The mapping at the JSON Pointer `pointer` in `capability`'s package, or an empty one."""
    component = declarations.by_name(capability)
    node: Any = component.package if component is not None else None
    for token in pointer.split("/")[1:]:
        if isinstance(node, list) and token.isdigit() and int(token) < len(node):
            node = cast("list[Any]", node)[int(token)]
        elif isinstance(node, Mapping):
            node = cast("Mapping[str, Any]", node).get(token.replace("~1", "/").replace("~0", "~"))
        else:
            return {}
    return cast("Mapping[str, Any]", node) if isinstance(node, Mapping) else {}


def _inert_policy(value: Any) -> str:
    """`fallback` when absent. A value the schema refuses reads as `fail`: the
    reading under which a gate never passes on less than it meant to check."""
    if value is None:
        return FALLBACK
    return value if value in (FALLBACK, FAIL) else FAIL


def _default(value: Any) -> tuple[Any, str] | None:
    """`(value, participation)`, or None when the point declares no well-formed
    default (the packages member reports a malformed one)."""
    if not isinstance(value, Mapping):
        return None
    block = cast("Mapping[str, Any]", value)
    participation = block.get(PARTICIPATION_KEY)
    if VALUE_KEY not in block or participation not in (ALWAYS, ALONE):
        return None
    return block[VALUE_KEY], cast(str, participation)


def _supplies(entry: Mapping[str, Any], counterpart: cx.Counterpart) -> str:
    """How a contribution supplies its data, as the status report names it."""
    if VALUE_KEY in entry:
        return VALUE_KEY
    if counterpart.command is not None:
        return f"command {counterpart.command!r}"
    return "nothing"  # the answer says so: neither `value` nor `command`


# --- wording ----------------------------------------------------------------


def _behind(targets: int | None, version: int) -> str:
    return f"it targets version {targets}; the point is at version {version}"


_AMBIGUOUS = "several capabilities contribute and none is selected"
_STOPPED = "not asked: a filler before it is inert, and the point's inert policy is `fail`"
_FAIL_WHY = "a filler meant to answer is inert, and the point's inert policy is `fail`"
_NO_ANSWER = "no filler answered"
_UNFILLED = "unfilled: no filler is declared and the point has no default"
_UNUSED = "answered, but the point does not resolve"


def _owner(origin: str) -> str:
    """An origin as a sentence names it."""
    if origin == PROJECT:
        return "the project filler"
    return origin if origin == DEFAULT else repr(origin)


def _at(path: str, pointer: str) -> str:
    return f"{path}:{pointer}" if pointer else path


def _pointer(path: Iterable[Any]) -> str:
    return "".join(f"/{_token(segment)}" for segment in path)


def _token(segment: Any) -> str:
    return str(segment).replace("~", "~0").replace("/", "~1")


# --- `pkit validate` ----------------------------------------------------------


def summary_lines(resolution: DataResolution) -> list[str]:
    """The data points' lines under the `connections` heading: a count; then, for
    each command filler that reads beyond the working tree and was taken or went
    inert, what it read and at which commit — its answer depends on them (COR-052
    point 7); then any note."""
    if not resolution.points and not resolution.filler_files:
        return []
    resolved = sum(1 for p in resolution.points if p.resolved)
    reads = [
        f"{point.address}: {filler.label} reads {reads_described(filler.reads)}"
        for point in resolution.points
        for filler in point.fillers
        if filler.reads and filler.state in (FillerState.TAKEN, FillerState.INERT)
    ]
    return [
        f"{len(resolution.points)} data point(s): {resolved} resolved, "
        f"{len(resolution.points) - resolved} unresolved; "
        f"{resolution.filler_files} project filler file(s).",
        *reads,
        *resolution.notes,
    ]


# How many characters of a commit a report line shows.
_SHORT = 12


def reads_described(reads: Iterable[FillerRead]) -> str:
    """What a filler read and where, as a report line names it: `history (HEAD
    <sha12>, shallow clone) and the default branch (<ref> at <sha12>)`."""
    return " and ".join(_read_described(read) for read in reads)


def _read_described(read: FillerRead) -> str:
    if read.state == validators.READS_HISTORY:
        if read.ref is None:
            return f"history (git cannot read {HEAD} here)"
        if read.commit is None:
            return f"history ({read.ref}, no commit yet)"
        shallow = ", shallow clone" if read.shallow else ""
        return f"history ({read.ref} {read.commit[:_SHORT]}{shallow})"
    if read.commit is not None:
        return f"the default branch ({read.ref} at {read.commit[:_SHORT]})"
    if read.ref is not None:
        return f"the default branch ({read.ref}, no commit yet)"
    return "the default branch (it resolves to no commit here)"


# --- `pkit connections resolve` ------------------------------------------------


def resolve_point(target_root: Path, address: str) -> tuple[ResolvedPoint | None, str]:
    """The data point `address` resolved, or None with why no active provider
    defines it — as one run, so the wiring is resolved once for both answers.

    Only that point resolves: its fillers are asked, and no other point's command
    filler starts. Within a run the wiring, the filler files and any point
    already resolved are shared (`validators.once_per_run`), so the point is the
    one `pkit validate` and `pkit status` resolve among all the others."""

    def run() -> tuple[ResolvedPoint | None, str]:
        data_run = _data_run(target_root)
        for binding in _data_points(data_run.wiring):
            if binding.point.address == address:
                return _resolved(data_run, binding).point, ""
        return None, undefined_why(data_run.wiring, address)

    return validators.as_one_run(run)


def shared_point(target_root: Path, address: str) -> ResolvedPoint | None:
    """The data point `address` as the run in progress already resolved it — in
    `pkit validate`, or in another command the run started — or None: outside
    a live run, or not yet kept in it (`_resolved` keeps no resolution cut short
    by its asker's time). Read before `resolve_point`, it spares even the wiring
    (the run cache, `run_cache`)."""
    shared = _shared_outcome(target_root, address)
    return shared.point if shared is not None else None


# Where the point a reading command prints came from: resolved by the command
# itself, or read from what the run in progress resolved (`shared_point`).
FROM_RESOLUTION = "resolution"
FROM_RUN_CACHE = "run-cache"

#: The version of the document `point_document` and `undefined_document` return,
#: under the rule every reading document follows (the CLI README, "Friction
#: checks"). It rises only when one of the document's own keys, or a value of one of
#: its sets such as `outcome`, goes, a break the changeset declares at `major`; never
#: for a key or a value added, which a reader reads as "could not tell". No key or
#: value comes to mean anything else, in place or by coming back (ADR-097 points 3
#: to 5).
DOCUMENT_SCHEMA_VERSION = 1


def point_document(point: ResolvedPoint, *, source: str = FROM_RESOLUTION) -> dict[str, Any]:
    """One resolved data point as the stable document `pkit connections resolve
    --json` prints — the read a capability's own script uses to consume a point
    it defines, without importing this package (the CLI README, "Connections
    commands"). Everything the status report shows, as data: `value` is None
    when the point does not resolve, and never a partial value. `outcome` is how
    the resolution ended (`Outcome`), the contract a reader dispatches on; `why`
    is its sentence. `from` says whether this command resolved it or read the
    run's resolution. Each filler's `reads` names, for a command filler that
    declares it reads beyond the working tree and was asked, each state and where
    it was read (`FillerRead`): `{state, ref, commit}`, and `shallow` on
    `history`. `set_aside` lists, on a point whose entries name commands, each
    project's entry its resolution set aside, `{id, reason}` (COR-052 point 8).
    `agent_point` holds, on a point whose entries are candidate agents, what
    `agent_points.as_document` prints, and None on any other."""
    return {
        "schema_version": DOCUMENT_SCHEMA_VERSION,
        "address": point.address,
        "defined": True,
        "from": source,
        "provider": point.provider,
        "policy": point.policy,
        "inert_policy": point.inert_policy,
        "participation": point.participation,
        "resolved": point.resolved,
        "outcome": point.outcome.value,
        "why": point.why,
        "value": point.value if point.resolved else None,
        "origin": point.origin,
        "networked": (
            {"person_decision": point.networked.person_decision}
            if point.networked is not None
            else None
        ),
        "entries": [
            {
                "id": e.id,
                "origin": e.origin,
                "replaces": list(e.replaces),
                "value": e.value,
                "networked": e.networked,
            }
            for e in point.entries
        ],
        "removals": [
            {"id": r.id, "reason": r.reason, "removed_from": list(r.removed_from)}
            for r in point.removals
        ],
        "set_aside": [{"id": a.id, "reason": a.reason} for a in point.set_aside],
        "agent_point": ap.as_document(point.agents) if point.agents is not None else None,
        "fillers": [
            {
                "source": f.source.value,
                "name": f.name,
                "supplies": f.supplies,
                "state": f.state.value,
                "reason": f.reason,
                "query_contract": f.query_contract,
                "reads": [_read_document(read) for read in f.reads],
            }
            for f in point.fillers
        ],
    }


def _read_document(read: FillerRead) -> dict[str, Any]:
    document: dict[str, Any] = {"state": read.state, "ref": read.ref, "commit": read.commit}
    if read.state == validators.READS_HISTORY:
        document["shallow"] = read.shallow
    return document


def point_from_document(document: Mapping[str, Any]) -> ResolvedPoint:
    """The inverse of `point_document`: the resolved point a document states.
    Raises KeyError, TypeError or ValueError on a document it did not write."""
    return ResolvedPoint(
        address=document["address"],
        provider=document["provider"],
        policy=document["policy"],
        inert_policy=document["inert_policy"],
        participation=document["participation"],
        fillers=tuple(
            Filler(
                FillerSource(f["source"]),
                f["name"],
                f["supplies"],
                FillerState(f["state"]),
                f["reason"],
                f["query_contract"],
                tuple(
                    FillerRead(r["state"], r["ref"], r["commit"], r.get("shallow"))
                    for r in f["reads"]
                ),
            )
            for f in document["fillers"]
        ),
        outcome=Outcome(document["outcome"]),
        value=document["value"],
        origin=document["origin"],
        entries=tuple(
            Entry(e["id"], e["value"], e["origin"], tuple(e["replaces"]), e["networked"])
            for e in document["entries"]
        ),
        removals=tuple(
            Removal(r["id"], r["reason"], tuple(r["removed_from"])) for r in document["removals"]
        ),
        why=document["why"],
        set_aside=tuple(SetAside(a["id"], a["reason"]) for a in document["set_aside"]),
        networked=(
            cx.Networked(bool(document["networked"]["person_decision"]))
            if document["networked"] is not None
            else None
        ),
        agents=(
            ap.from_document(document["agent_point"])
            if document["agent_point"] is not None
            else None
        ),
    )


def undefined_document(address: str, why: str) -> dict[str, Any]:
    """The document for an address no active provider defines as a data point."""
    return {
        "schema_version": DOCUMENT_SCHEMA_VERSION,
        "address": address,
        "defined": False,
        "from": FROM_RESOLUTION,
        "resolved": False,
        "outcome": Outcome.UNDEFINED.value,
        "why": why,
        "value": None,
    }
