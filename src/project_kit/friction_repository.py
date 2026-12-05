"""The whole-repository friction check: `pkit friction check --all` (COR-050 points 3–9, 11–13).

Every artefact in the declared places at HEAD is checked, at HEAD, against
its **revalidation point** with the rule of point 5: an anchor has changed
when what it stands on differs between the two. The points come from git,
never from a ledger (point 9), through `friction_history`:

- the *revalidation point* is the commit, renames followed, where the
  artefact first carried the parsed `at` it carries — a version carrying it
  where no parent did, and of which no other such version is an ancestor;
  for an artefact without `at`, the commit that first introduced its block
  (point 3). A commit that writes back a value the artefact carried before —
  the revert of a revalidation — is never the point, nor is one side's
  revalidation where a merge kept the other side's, however recent its date.
  Where versions that do not descend from one another each first carried
  the value, each is a point, and an anchor has changed only where it
  differs from every one. The value is read in whatever spelling YAML's
  timestamp grammar allows (`friction_history.stamps_in`), so restating it
  in another is no revalidation. A move after the point with no revalidation
  is reported, since rename detection may hide earlier changes.
- a *deferral point* is the commit that first introduced the deferral entry,
  by anchor kind and value; rewording its reason does not move it, and an
  entry put back with an anchor and a reason the artefact carried before
  keeps the point of the entry it puts back (point 4). A deferral covers its
  anchor as it stood at its point, and answers nothing once a revalidation
  point reaches it.

**When an anchor changed.** Each anchor is measured from its *answering
states* (`_Judge.answering`): every revalidation point, and its deferral
point where no revalidation point reaches it. The anchor is judged as a
whole (`friction_history.changed_since`, the rule the change check judges
the points of a written-back `at` by): it has changed only where what it
stands on differs from what it stood on at every answering state — at
each, some part of it differs, not necessarily the same — never part by
part. A part differs from a state (`friction_history.differs`) as follows:
a path anchor's files by mode and object — HEAD's from its tree, a state's
from the state's tree objects, read through `git cat-file --batch`
(`TreeReader`) — a registered kind's files the same way, followed across
renames; but a Markdown file a place holds at the state or at HEAD, each
state's places read from its own commit (`_Judge.placed_at`, by discovery's
`placed_files`), by its mode and content, every version between read the
same way (`_Judge.placed_in`), so a commit that wrote only its containers is
no change and never dates one; a record anchor by the record's content, read from each version of
the record's file by discovery's one reading (`friction_discovery.
record_content`, `_Judge.standing_in`), followed across renames, so a version
that wrote only the record's container is no change to it; an anchor on a
record's point by what the point stands on, cut from each version of the
record's file through `record_points`, so a version that changed the file
elsewhere is no change to it; an artefact anchor's target by its content,
read at the state's commit, and one on a document's section or its lead by
what the part stands on, its text and the document's own fields, cut from
each version through `artefact_parts` (`_Judge.part_in`). An edit put back,
however many commits made and undid it, is no change. Where a merge lies
between a state and HEAD, every part the anchor stands on at the state or at
HEAD is compared, whatever the history lists — a merge that takes a file
whole from one side lists nothing for it, yet the file may differ; where none
does, the commits between are one line, and a part none of them touched
stands as it stood. The history only dates the debt: each part is measured
from the state it differs from, its origin the oldest change still standing on
the lines that carry it to HEAD (`friction_history.line_changes`,
`friction_history.origin`) — so never an edit a merge discarded — and the
anchor's debt is dated where it came to differ from every state — of each
state's oldest origin, the newest.

**Reading history — from git alone, per file and bounded.** One `git log
--raw -M -c` from HEAD lists every commit with the paths it touched and each
file's mode and object (`read_history`) — a merge commit with the paths it
changed against every parent, git's combined diff, so what a merge itself
wrote is read like any other commit; everything else is matched in memory,
but for what a merge took whole from one side, read from its parents' trees
where a merge lies between a state and HEAD.
A file's earlier versions are read through one `git cat-file --batch`
process (`BlobReader`) by object id, each parsed once by the same reading as
the present (`parse_artefacts`) and only where its bytes could hold what the
walk looks for. The walk goes back to where the file, or the entry in it,
was last added, since only there is it known where the value it carries was
first carried.

**What it reports** (points 7, 8, 11, 12), per artefact, upstream first
along the anchors between artefacts, record anchors on a record that is an
artefact included (`truth_chain_order`): *stale* — an anchor changed since its answering
states, or the artefact moved, or was let back in by `friction.exclude`,
after the point with no revalidation — with its origin (author, date,
change); *deferred* — every deferral, with its point's origin and, in the
human view, its age; *left-out* — a widening of `friction.exclude` since the
point that asks nothing; dead anchors, unresolved kinds and resolvers that
gave no answer, all of them, not only a change's; *over-broad* anchors —
of the newest `OVER_BROAD_WINDOW` commits on the first-parent line, each that
flagged its artefact in more than `OVER_BROAD_SHARE` of them where the line holds
them all, and, of an artefact asked in more than `OVER_BROAD_UNCHANGED_ASKS` of
them for a revalidation that left it as it was, the anchors that drive that
count (`_Flags`, `_driving`, ADR-080), a finding each, which the human views
show as one for the artefact (`over_broad_runs`);
*shared-id* — an artefact anchor on an id two artefacts share, read as naming
the first in walk order and judged so, warned of and never failed;
*whole-and-parts* — an anchor on a record or a document whole beside anchors on
its parts, read from HEAD alone and owing nothing (`_Judge.whole_and_parts`,
ADR-080 point 5). An
artefact with an anchor that cannot be resolved — its kind has no resolver
that may run, or its resolver gave no answer — is **not judged**: its state
is `unresolved`, never `current`, as an artefact whose points lie beyond a
shallow clone is `unreachable` (point 2). Then the two measures: unanchored
artefacts within the places — the forgotten ones counted, and those whose
block gives the reason a person accepted them with none
(`unanchored-because`, point 1) listed apart with it, never counted — and
uncovered surface, excluded paths ignored. It never fails (point 12): exit 0
in either mode. Dormant while no place is declared.

**An artefact under an excluded path** (point 7) is left out of the measures
— the unanchored listing and its count — and so of the debt: it is never
judged stale or deferred and has no state. What it declares is still
checked, since a dead anchor is an error and never silence: its dead
anchors and unresolved kinds are reported. Its anchors are never over-broad,
since no change asks it for an answer (ADR-080 point 1). Whether it is
excluded is read from the artefact, as discovery decided it
(`Artefact.excluded_by`), never by matching its path again.

**Each state under its own exclusions** (point 7). Every answering state is
read under the `friction.exclude` its commit declared — its settings alone,
never a discovery over it (`_Judge.settings_of`) — and HEAD under its own, as
the change check reads its base and head: a deferral point under its own, a
revalidation point under its own. A path anchor's file counts where both
leave it in. Where the exclusions changed between the state and HEAD
(`exclusion_change`), the files the anchor stood on are sought among HEAD's
and every path touched since the state, so no commit's listing is read: a
narrowing — a file it stands on at HEAD that the state left out — is a
change from the commit that let the file in; a widening — a file it stood on
that HEAD leaves out — takes the file as it stood when the newest widening
after the state took it, and is a change where that differs from what it was
at the state, dated from the change before the widening, never from the
widening; otherwise it is reported, against the newest revalidation point.
So a change made while a file was left out never counts where the state or
HEAD leaves it out, and a widening never erases a change nobody answered. An
artefact a narrowing let back in after its point is stale from that commit,
as the change check asked it to revalidate there. A path anchor dead because
a widening left out every file it stood on says so, `excluded since
<commit>`. A state whose exclusions do not read is read under HEAD's and
reported, never read as leaving nothing out.

A shallow clone whose history stops where the file already carries the value
is reported for the artefacts concerned, never guessed at; a value first
carried inside the clone is read as first carried there, and the artefact's
report says the clone was cut (`ArtefactReport.cut`).

The check writes nothing (point 13). The computations it shares with the
change check — discovery, content, the parsed marker, what a path pattern
stands on (`Side.stands_on`), what a dead anchor is, truth-chain order, the
walk to a point — have their one home in `friction_check`,
`friction_discovery` and `friction_history` (ADR-057 point 2).
"""

from __future__ import annotations

import difflib
import json
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any, TypeVar

from project_kit import answer_files, cli_render
from project_kit.answer_files import AnswerHistory, AnswerPoints, Answers, StateAnswers
from project_kit.artefact_parts import AnchoredPart, PartState, part_standing
from project_kit.document_parts import Body, heading_slug
from project_kit.friction_check import (
    ExclusionChange,
    HeadState,
    Listing,
    Side,
    anchors_of,
    counted,
    exclusion_change,
    left_out_message,
    retired_note,
    truth_chain_order,
    uncommitted_paths,
)
from project_kit.friction_discovery import (
    CORE_ANCHOR_KINDS,
    DOCUMENT_SUFFIX,
    HEAD_STATE,
    NOTHING_SET_ASIDE,
    Anchor,
    AnchorKinds,
    Artefact,
    ArtefactKind,
    Discovery,
    FrictionSettings,
    PathIndex,
    RecordContent,
    ResolverCommand,
    SetAside,
    content,
    discover_artefacts,
    placed_content,
    placed_files,
    read_friction_settings,
    record_content,
    registered_anchor_kinds,
    standing_aside,
)
from project_kit.friction_git import (
    SHORT,
    BlobReader,
    CommitTree,
    DiffEntry,
    FrictionCheckError,
    TreeEntry,
    TreeReader,
    commit_of,
)
from project_kit.friction_history import (
    Commit,
    History,
    LineChange,
    MergeEntry,
    Points,
    Version,
    Walker,
    changed,
    changed_since,
    cut_short,
    differs,
    file_entry,
    files_line_changes,
    first_parent_changes,
    line_changes,
    origin,
    read_history,
    shallow_commits,
)
from project_kit.project_config import PROJECT_CONFIG_RELPATH
from project_kit.record_points import (
    PointState,
    RecordPoints,
    Standing,
    read_points_bytes,
    split_anchor,
)

#: How a tree entry's mode opens for a regular file, executable or not: the only blob
#: a record is read from.
_FILE_MODE = "100"

#: How many commits the warning on an over-broad anchor reads (COR-050 point 7; ADR-080
#: point 2): the newest on the first-parent line to HEAD, each against its first parent.
OVER_BROAD_WINDOW = 100

#: An anchor that flagged its artefact in more than this share of the window's commits
#: is over-broad (ADR-080 point 3, the first bar): COR-050 point 7's "most changes",
#: more than half of them. It is judged only where the line holds the whole window.
OVER_BROAD_SHARE = 0.5

#: The second bar names an artefact's anchors until the asks in which only named anchors
#: asked are more than this share of its asks (ADR-080 point 3, `_driving`): the named
#: anchors are then behind most of them, point 7's word reused for a rule that names.
OVER_BROAD_CLEARED = 0.5

#: An artefact asked in more of the window's commits than this for a revalidation that
#: left it as it was has the anchors that drive that count warned of as over-broad
#: (ADR-080 point 3, the second bar): taken by their share, the largest first, until the
#: asks in which only they asked are more than `OVER_BROAD_CLEARED` of its asks
#: (`_driving`). Such an ask is a commit in which an anchor flagged the artefact, whose
#: next revalidation on the line, in that commit or a later one, left its content as it
#: was when the commit flagged it (`_Flags.asks`).
OVER_BROAD_UNCHANGED_ASKS = 10

#: What the second bar's finding says to do, for the artefact as a whole (ADR-080
#: point 3): its last line, under the anchors it names.
ASKED_ADVICE = (
    "narrow the named anchors where a narrower one exists; where none does, split the "
    "artefact or what the anchors stand on, or remove an anchor the artefact does not rest on"
)

# The file a state's `friction.exclude` is written in: a commit that changes the
# exclusions touches it (COR-050 point 14).
_CONFIG = PROJECT_CONFIG_RELPATH.as_posix()

#: How the stale finding on an artefact a narrowed `friction.exclude` let back in
#: after its revalidation point opens (COR-050 point 7); like a move's, it names no anchor.
LET_BACK_IN = "let back in by `friction.exclude`"


# --- findings ----------------------------------------------------------------


class RepositoryFindingKind(Enum):
    """What a finding of the whole-repository check is; the `kind` field of the JSON output."""

    STALE = "stale"
    DEFERRED = "deferred"
    LEFT_OUT = "left-out"
    DEAD_ANCHOR = "dead-anchor"
    UNRESOLVED_KIND = "unresolved-kind"  # a kind nothing installed may resolve
    NO_ANSWER = "no-answer"  # a registered kind's resolver gave no answer
    OVER_BROAD = "over-broad"
    # An artefact anchor on an id two artefacts share: ambiguous, warned of (COR-050 point 7).
    SHARED_ID = "shared-id"
    # An anchor on a record or a document whole, beside anchors on its parts, which ask
    # nothing the whole anchor does not: warned of from HEAD alone, owing nothing (ADR-080
    # point 5).
    WHOLE_AND_PARTS = "whole-and-parts"
    UNREACHABLE = "unreachable"
    UNREADABLE = "unreadable"
    # Two live revalidations of one artefact, neither of which read the other: debt, never
    # stale and never failed (COR-062 point 7).
    ANSWERED_APART = "answered-apart"


#: The findings that leave an anchor unresolved: whether what it denotes changed cannot
#: be told, so its artefact is not judged (`ArtefactState.UNRESOLVED`; COR-050 point 2).
UNRESOLVED_KINDS = frozenset(
    {RepositoryFindingKind.UNRESOLVED_KIND, RepositoryFindingKind.NO_ANSWER}
)


class OverBroadBar(Enum):
    """Which of ADR-080's two bars an over-broad finding crossed; the `bar` field of the
    JSON output."""

    FLAGS = "flags"  # the anchor flagged its artefact in most of the window's commits
    ASKS = "asks"  # it is among the anchors behind most of its artefact's many asks


@dataclass(frozen=True)
class OverBroad:
    """What an over-broad finding counted (ADR-080 point 3): the bar it crossed, the
    window it read, the artefact's asks that left it as it was and the anchor's share of
    them, and the narrower anchor that names less of what it stands on, where the check
    knows one exists. The human views read it to show the second bar's findings on one
    artefact as one (`asked_lines`), and the JSON documents give a second bar's finding
    its share (`RepositoryFinding.share`)."""

    bar: OverBroadBar
    window: str  # "the last 100 commits on the first-parent line", or a shallow clone's
    asks: int
    share: int
    narrower: str | None


class ArtefactState(Enum):
    """What the check found for one artefact with anchors (point 10).

    Two states say the artefact was not judged, and win over the rest:
    `UNREACHABLE` — a point of it lies beyond a shallow clone's history — and
    then `UNRESOLVED` — an anchor of it cannot be resolved (`UNRESOLVED_KINDS`),
    so no reading of it is ever `current`, and no `since` is recorded that the
    unread anchor could predate. Then stale wins over deferred. The stale and
    deferred findings of an unresolved artefact's other anchors are still
    reported.
    """

    CURRENT = "current"
    STALE = "stale"
    DEFERRED = "deferred"
    UNREACHABLE = "unreachable"
    UNRESOLVED = "unresolved"


@dataclass(frozen=True)
class RepositoryFinding:
    """One finding: about an artefact, with the commit it originates in where it has one."""

    kind: RepositoryFindingKind
    message: str
    artefact: str | None = None  # the artefact's id
    location: str | None = None  # `path`, or `path#id` for a collection entry
    anchor: Anchor | None = None
    origin: Commit | None = None
    # A deferral's reason, for the debt listing; the files made apart, for answered apart.
    reason: str | None = field(default=None, compare=False)
    files: tuple[str, ...] = field(default=(), compare=False)
    # What an over-broad finding counted, the bar it crossed among it.
    over_broad: OverBroad | None = field(default=None, compare=False)
    # The anchors on parts a whole-and-parts finding names beside its `anchor`.
    parts: tuple[Anchor, ...] = field(default=(), compare=False)

    @property
    def asked(self) -> bool:
        """It is a second bar's finding: one of the anchors its artefact's view names
        together (ADR-080 point 3)."""
        return self.over_broad is not None and self.over_broad.bar is OverBroadBar.ASKS

    @property
    def bar(self) -> str | None:
        """The bar an over-broad finding crossed, as the JSON documents give it; `None` for
        any other finding."""
        return None if self.over_broad is None else self.over_broad.bar.value

    @property
    def share(self) -> int | None:
        """A second bar's finding's share of its artefact's asks, as the JSON documents
        give it, so a reader need not rely on their order; `None` for any other finding."""
        found = self.over_broad
        return found.share if found is not None and found.bar is OverBroadBar.ASKS else None

    @property
    def parts_json(self) -> list[dict[str, str]] | None:
        """The anchors on parts a whole-and-parts finding names, as the JSON documents give
        them; `None` for any other finding."""
        if not self.parts:
            return None
        return [{"kind": part.kind, "value": part.value} for part in self.parts]

    def as_json(self) -> dict[str, Any]:
        return {
            "artefact": self.artefact,
            "location": self.location,
            "kind": self.kind.value,
            "anchor": (
                None
                if self.anchor is None
                else {"kind": self.anchor.kind, "value": self.anchor.value}
            ),
            "origin": None if self.origin is None else self.origin.as_json(),
            "message": self.message,
            "bar": self.bar,
            "share": self.share,
            "parts": self.parts_json,
        }


@dataclass(frozen=True)
class ArtefactReport:
    """One checked artefact: its points, as derived from git, and its state.

    `revalidation_points` are every revalidation point, newest first — several
    where lines of work that do not descend from one another each first carried
    the value (COR-050 point 3) — and `revalidation_point` the newest of them,
    the one a finding's message names. `cut` says its file's history reaches a
    shallow clone's cut, so the value it carries was read as first carried
    inside the clone.
    """

    artefact: str
    location: str
    state: ArtefactState
    revalidation_point: Commit | None  # `None` when unreachable
    deferral_points: tuple[tuple[Anchor, Commit | None], ...]  # in written order
    cut: bool = False
    revalidation_points: tuple[Commit, ...] = ()
    # Its live answers, where they were read from and the points each keeps (COR-062
    # points 1 and 6): what a component reads `at` through, never the file.
    answers: Mapping[str, Any] | None = field(default=None, compare=False)

    def as_json(self) -> dict[str, Any]:
        return {
            "artefact": self.artefact,
            "location": self.location,
            "answers": self.answers,
            "cut": self.cut,
            "state": self.state.value,
            "revalidation_point": (
                None if self.revalidation_point is None else self.revalidation_point.as_json()
            ),
            "revalidation_points": [point.as_json() for point in self.revalidation_points],
            "deferral_points": [
                {
                    "anchor": {"kind": anchor.kind, "value": anchor.value},
                    "point": None if point is None else point.as_json(),
                }
                for anchor, point in self.deferral_points
            ],
        }


@dataclass(frozen=True)
class AcceptedUnanchored:
    """An artefact with no anchors whose block gives the reason a person accepted it so.

    The unanchored measure lists it apart from the forgotten ones and never
    counts it (COR-050 points 1 and 8). `reason` is its `unanchored-because`,
    whitespace folded.
    """

    artefact: str  # the artefact's id
    location: str  # `path`, or `path#id` for a collection entry
    reason: str

    def as_json(self) -> dict[str, str]:
        return {"artefact": self.artefact, "location": self.location, "reason": self.reason}


@dataclass(frozen=True)
class Selection:
    """The artefacts a run was asked to judge, where not every one (`run_repository_check`):
    the locations named, sorted, and those of them HEAD holds no artefact at."""

    named: tuple[str, ...]
    absent: tuple[str, ...]

    def as_json(self) -> dict[str, list[str]]:
        return {"named": list(self.named), "absent": list(self.absent)}


#: What names the artefacts a run judges: their locations, or a reading of them made when
#: the run needs them — once it has read HEAD, its history and HEAD's answers — so a
#: caller may start the run before it knows them.
Judging = Collection[str] | Callable[[], Collection[str]]


@dataclass(frozen=True)
class RepositoryCheck:
    """The outcome of one run of the whole-repository check. It never fails."""

    mode: str  # the mode in effect: shown, since the check fails in neither
    mode_as_written: Any
    dormant: bool
    places: int
    artefacts: int
    carrying: int  # artefacts carrying the container
    head: HeadState | None  # `None` only while dormant
    shallow: bool | None  # `None` only while dormant
    artefact_reports: tuple[ArtefactReport, ...]  # in report order
    findings: tuple[RepositoryFinding, ...]  # in report order
    # Locations of artefacts without anchors and without an accepted reason — the
    # forgotten ones, the only ones counted — excluded ones left out (point 8).
    unanchored: tuple[str, ...]
    # Artefacts without anchors whose block gives the reason they have none: listed
    # apart, never counted (points 1 and 8); excluded ones left out.
    accepted_unanchored: tuple[AcceptedUnanchored, ...]
    excluded: int  # artefacts under an excluded path, left out of the measures (point 7)
    surface: int  # paths of the declared surface at HEAD, excluded ones left out
    uncovered: tuple[str, ...]  # those of them no artefact anchors to (point 8)
    # The answer files HEAD holds, and those `pkit friction prune` would remove: no answer
    # is live in them, and removing them changes none that is (COR-062 point 8; ADR-068
    # point 4). `None` where a run judged only the artefacts it was given
    # (`run_repository_check`): which files a prune would remove is a reading of every
    # artefact's answers, which such a run does not make.
    answer_files: int = 0
    prunable: tuple[str, ...] | None = ()
    selection: Selection | None = None  # what the run was asked to judge; `None`: every one

    def count(self, kind: RepositoryFindingKind) -> int:
        return sum(1 for f in self.findings if f.kind is kind)

    def state_count(self, state: ArtefactState) -> int:
        return sum(1 for r in self.artefact_reports if r.state is state)

    @property
    def failed(self) -> bool:
        return False

    @property
    def exit_code(self) -> int:
        return 0


class _BlobTree:
    """One commit as discovery reads its settings (`RepositoryTree`): each file on
    request through the check's one `BlobReader`, the listing only if asked for.

    Settings are read from a handful of files — the configuration, the manifest,
    each capability's package metadata — so no `git ls-tree` and no process per
    file is spent on them. A link reads as text that is no mapping, as the
    settings reader reads an unreadable file: the same settings `CommitTree` gives.
    """

    def __init__(self, root: Path, commit: str, blobs: BlobReader) -> None:
        self._root = root
        self._commit = commit
        self._blobs = blobs
        self._listed: Sequence[str] | None = None

    def files(self) -> Sequence[str]:
        if self._listed is None:
            self._listed = CommitTree(self._root, self._commit).files()
        return self._listed

    def read_bytes(self, paths: Sequence[str]) -> Mapping[str, bytes | None]:
        return {rel: self._blobs.read(self._commit, rel) for rel in paths}


def _excludes_nothing(_rel: str) -> bool:
    """A state with no configuration file yet: no path is excluded."""
    return False


# --- points and changes, per artefact ----------------------------------------


@dataclass(frozen=True)
class Change:
    """How a live anchor changed since what answers it (COR-050 points 5 and 9) — since
    one answering state (`_Judge.since`), or since all of them (`_Judge.change`).

    `origin`: the log index of the commit the debt is dated from (`origin`).
    `commits`: the commits behind it — since one state, each after it that
    changed a part of the anchor that differs from what it was there, on the
    lines that carry the part to HEAD (`line_changes`); since all of them,
    those of these after what every state covers, what `explain` lists behind
    the finding with its origin.
    """

    origin: int
    commits: frozenset[int]


@dataclass(frozen=True)
class _Exclusion:
    """What `friction.exclude` changing between one answering state and HEAD did to one
    path anchor (COR-050 point 7), the state read under its own exclusions.

    `moved`: the change itself, the artefact's own names left out
    (`ExclusionChange`). `changed`: of the files it leaves out, each that,
    as it stood when the newest widening after the state took it, differs
    from what it was at the state, with the origin of that change; `touched`,
    the commits behind those. `while_out`: of the files it lets in, each
    changed while it was left out — no change to the anchor, but named — with
    the oldest such commit. `left_by`: the commits that left its files out.
    """

    moved: ExclusionChange
    changed: Mapping[str, int]
    while_out: Mapping[str, int]
    left_by: frozenset[int]
    touched: frozenset[int] = frozenset()

    @property
    def asks(self) -> bool:
        """Whether the change is the anchor's question: it narrows, or a file it
        leaves out changed while the anchor stood on it. A widening over files
        that did not change is reported, never owed."""
        return bool(self.moved.let_in or self.changed)

    def describe(self, commits: Sequence[Commit]) -> str:
        """`ExclusionChange.describe`, each file noted with the change that makes it matter."""
        notes = {
            rel: f"changed since its revalidation point ({commits[index].short})"
            for rel, index in self.changed.items()
        }
        notes.update(
            (rel, f"changed since it was left out ({commits[index].short})")
            for rel, index in self.while_out.items()
        )
        return self.moved.describe(notes)


class _Judge:
    """Applies COR-050 point 5 to one repository state against its history.

    Each state is read under its own exclusions (point 7): a commit's are what
    discovery's settings reader reads from it (`settings_of`), HEAD's are the
    head's — never a discovery over an older commit, since exclusions are all
    that is read from one. The methods that read a state take its log index:
    a revalidation point, or a deferral point no revalidation point reaches
    (`answering`).

    An anchor has changed where, as a whole, it differs from every answering
    state (`change`, by `changed_since`); a part of it differs from one
    (`since`) by its mode and object, for a file — HEAD's from its tree, a
    state's from the state's tree objects, read through `git cat-file
    --batch` (`TreeReader`) — or by its mode and content, for a file a place
    holds at the state or at HEAD (`by_content`); and by its content as the
    state's commit holds it, for an artefact. The commits a history lists only date the debt
    (`line`, `origin`).
    """

    def __init__(
        self,
        head: Side,
        tree: CommitTree,
        history: History,
        walker: Walker,
        blobs: BlobReader,
        kinds: AnchorKinds,
    ) -> None:
        self.head = head
        self.head_tree = tree
        self.history = history
        self.walker = walker
        self.blobs = blobs
        self.trees = TreeReader(blobs)
        self.across = AnswerHistory(history, walker, blobs)
        """The answer files through the history, beside each artefact's block (COR-062
        point 6): the one reader of answers (`answer_files`)."""
        self.answers: StateAnswers = (
            self.across.head(history.commits[0].sha) if (history.commits) else self.across.state({})
        )
        """HEAD's answer files, judged (COR-062 points 4, 5 and 7)."""
        self._answers: dict[str, Answers] = {}
        self._points: dict[str, AnswerPoints] = {}
        self.kinds = kinds
        """The anchor kinds, as HEAD's registrations declare them, and each registered
        kind's anchors as their resolvers answered — once per anchor value for the run
        (COR-050 point 2), each answer read against HEAD's files: a resolver reads the
        files on disk, the one thing here that does, and a path HEAD does not hold —
        uncommitted work — is no answer, never a file with no history (`head_kinds`)."""
        self.unreadable: dict[str, str] = {}
        """The revalidation points whose `friction.exclude` does not read, and why:
        each read under HEAD's instead, and reported (`unreadable_findings`)."""
        self._head_sha = history.commits[0].sha if history.commits else ""
        self._head_config = blobs.read(self._head_sha, _CONFIG) if self._head_sha else None
        self._by_config: dict[bytes | None, FrictionSettings] = {}
        self._settings: dict[str, FrictionSettings] = {}
        self._as_head: dict[int, bool] = {}
        self._trees: dict[str, CommitTree] = {}
        self._matched: dict[str, tuple[frozenset[str], frozenset[str]]] = {}
        self._history_paths: PathIndex | None = None  # every path the history touched, indexed
        self._matching: dict[tuple[str, tuple[str, ...] | None], frozenset[str]] = {}
        self._after: dict[int, frozenset[str]] = {}
        self._moved: dict[tuple[str, int], ExclusionChange] = {}
        self._exclusions: dict[tuple[Anchor, int, frozenset[str]], _Exclusion] = {}
        self._flips: dict[int, tuple[FrictionSettings, list[Callable[[str], bool]]] | None] = {}
        self._lines: dict[tuple[Any, ...], dict[int, Any]] = {}
        self._records: dict[str, RecordPoints | None] = {}  # by blob: a record's points
        self._contents: dict[tuple[str, SetAside], RecordContent | None] = {}  # by blob
        self._placed: dict[str, frozenset[str]] = {}  # by commit: the files a place holds
        self._placed_contents: dict[tuple[str, SetAside], RecordContent | None] = {}  # by blob
        self.taken: dict[tuple[int, int], set[str]] = {}
        """By merge and answering state, the files a merge took whole from one side that
        `line` read as changes measured from that state: git's combined diff lists none of
        them, and `explain` names them behind the merge (`_touched_by`)."""
        self._flags: _Flags | None = None  # read when an anchor's breadth is first asked

    # --- an artefact's answers --------------------------------------------------------

    def answers_of(self, artefact: Artefact) -> Answers:
        """The artefact's answers at HEAD, from the answer files alone (COR-062 point 1;
        `StateAnswers.answers`), read once."""
        found = self._answers.get(artefact.location)
        if found is None:
            found = self.answers.answers(artefact, self.head.discovery)
            self._answers[artefact.location] = found
        return found

    def points(self, artefact: Artefact) -> AnswerPoints:
        """The points of the artefact's answers at HEAD, found across homes
        (`AnswerHistory.points`), walked once."""
        found = self._points.get(artefact.location)
        if found is None:
            found = self.across.points(artefact, self.answers_of(artefact))
            self._points[artefact.location] = found
        return found

    # --- a state under its own exclusions ------------------------------------------

    def settings_of(self, sha: str) -> FrictionSettings:
        """The friction settings the commit `sha` declares, read as discovery reads a
        commit's (`read_friction_settings`); HEAD's are the head's own.

        Only their exclusions are read from them, and those come from the
        configuration file alone: commits holding the same file share one
        reading, so a history of many commits is read once per configuration.
        """
        if sha == self._head_sha:
            return self.head.settings
        found = self._settings.get(sha)
        if found is None:
            config = self.blobs.read(sha, _CONFIG)
            found = self._by_config.get(config)
            if found is None:
                if config is not None and config == self._head_config:
                    found = self.head.settings
                else:
                    root = self.head.root
                    found = read_friction_settings(root, _BlobTree(root, sha, self.blobs))
                self._by_config[config] = found
            self._settings[sha] = found
        return found

    def reads_as_head(self, point: int) -> bool:
        """Whether the revalidation point at `point` is read under HEAD's exclusions:
        it declares the same, or what it declares does not read — then it is recorded
        in `unreadable`, since a state that cannot be read is never read as one that
        leaves nothing out."""
        found = self._as_head.get(point)
        if found is None:
            head = self.head.settings
            sha = self.history.commits[point].sha
            settings = self.settings_of(sha)
            if settings.exclude_unreadable is not None and head.exclude_unreadable is None:
                self.unreadable.setdefault(sha, settings.exclude_unreadable)
            found = self._as_head[point] = (
                head.exclude_unreadable is not None
                or settings.exclude_unreadable is not None
                or settings is head
                or settings.excludes_as(head)
            )
        return found

    def point_settings(self, point: int) -> FrictionSettings:
        """The settings the revalidation point is read under (`reads_as_head`)."""
        if self.reads_as_head(point):
            return self.head.settings
        return self.settings_of(self.history.commits[point].sha)

    def tree(self, sha: str) -> CommitTree:
        found = self._trees.get(sha)
        if found is None:
            found = self._trees[sha] = CommitTree(self.head.root, sha, self.blobs)
        return found

    def matched_at(self, point: int, pattern: str) -> tuple[str, ...]:
        """The files of the revalidation point a path anchor's `pattern` stands on, under
        the point's own exclusions — listed from git objects, for `explain` alone."""
        sha = self.history.commits[point].sha
        return Listing(self.tree(sha).files(), self.point_settings(point)).matching(pattern)

    def stands_on(self, pattern: str, point: int) -> Callable[[str], bool]:
        """Whether a path anchor's `pattern` stands on a file both at the revalidation point
        and at HEAD, each under its own exclusions: a file whose change is the anchor's.
        Only the point's settings are read, never its files."""
        at_head = self.head.stands_on(pattern)
        if self.reads_as_head(point):
            return at_head
        excluded = self.settings_of(self.history.commits[point].sha).excluded
        return lambda rel: at_head(rel) and not excluded(rel)

    def _matched_by(self, pattern: str) -> tuple[frozenset[str], frozenset[str]]:
        """HEAD's files and the history's paths a path anchor's `pattern` matches,
        whatever excludes them — matched once per pattern."""
        found = self._matched.get(pattern)
        if found is None:
            if self._history_paths is None:
                self._history_paths = PathIndex(self.history.paths)
            found = self._matched[pattern] = (
                frozenset(self.head.matched(pattern)),
                frozenset(self._history_paths.matching(pattern)),
            )
        return found

    def _paths_after(self, point: int) -> frozenset[str]:
        found = self._after.get(point)
        if found is None:
            found = self._after[point] = self.history.paths_after(self.history.ancestors(point))
        return found

    def exclusion_change(self, anchor: Anchor, point: int) -> ExclusionChange:
        """What `friction.exclude` changing from the revalidation point to HEAD did to a
        path anchor (`exclusion_change`); empty for another kind, or where they read alike.

        The files it stood on are sought among HEAD's, every path touched since
        the point, and — where a merge lies between the point and HEAD — every
        path in history the anchor matches that the point's tree holds. On one
        line, a file the point held that no commit touched since is HEAD's
        still, so no tree is read; past a merge, one that took a side whole
        may have removed it, a side cut before the file was added, though no
        listing names it. A file added since, changed while the anchor stood
        on it, and left out later is among them, its change never erased. The
        artefact's own names are the caller's to leave out
        (`ExclusionChange.less`).
        """
        if anchor.kind != "path" or self.reads_as_head(point):
            return ExclusionChange()
        key = (anchor.value, point)
        found = self._moved.get(key)
        if found is None:
            at_head, in_history = self._matched_by(anchor.value)
            since = at_head | (in_history & self._paths_after(point))
            sha = self.history.commits[point].sha
            if self.history.merged(point, 0):
                held = self.trees.entries(sha, sorted(in_history - since))
                since |= {rel for rel, entry in held.items() if entry is not None}
            before = Listing(since, self.settings_of(sha))
            found = exclusion_change(anchor.value, before, Listing(at_head, self.head.settings))
            self._moved[key] = found
        return found

    def counts(self, index: int, rel: str) -> bool:
        """Whether the commit at `index` changed the file at `rel` as one an anchor stood
        on (COR-050 point 7): some parent of it left the file in — a change made while
        it was left out is not the anchor's — and it did not add the file excluded
        already. A state whose exclusions do not read leaves the file in: a change is
        never dropped for what cannot be told."""
        commit = self.history.commits[index]
        parents = [self.settings_of(parent) for parent in commit.parents]
        if parents and all(
            settings.exclude_unreadable is None and settings.excluded(rel) for settings in parents
        ):
            return False
        return not (self.history.added(index, rel) and self.settings_of(commit.sha).excluded(rel))

    def _flip(self, index: int) -> tuple[FrictionSettings, list[Callable[[str], bool]]] | None:
        """The settings a commit that touched the configuration declares, and whether each
        parent left a path out; `None` where it or every parent does not read."""
        if index in self._flips:
            return self._flips[index]
        commit = self.history.commits[index]
        now = self.settings_of(commit.sha)
        parents = [self.settings_of(parent) for parent in commit.parents]
        readable = [s.excluded for s in parents if s.exclude_unreadable is None]
        found = None
        if now.exclude_unreadable is None and (readable or not parents):
            found = (now, readable or [_excludes_nothing])
        self._flips[index] = found
        return found

    def flips(self, files: Sequence[str], covered: frozenset[int], *, excluded: bool) -> set[int]:
        """The commits outside `covered` whose `friction.exclude` left one of `files` out
        (`excluded`) or let one in, otherwise than every parent of it — a merge only
        where it wrote exclusions no parent had, as a merge's revalidation counts."""
        found: set[int] = set()
        if not files:
            return found
        for index in self.history.touched(_CONFIG):
            flip = None if index in covered else self._flip(index)
            if flip is None:
                continue
            now, parents = flip
            if any(
                now.excluded(rel) == excluded and all(was(rel) != excluded for was in parents)
                for rel in files
            ):
                found.add(index)
        return found

    def exclusion(self, anchor: Anchor, state: int, own: frozenset[str]) -> _Exclusion:
        """What `friction.exclude` changing between the answering state at `state` and HEAD
        did to a path anchor, the state read under its own exclusions (`_Exclusion`).

        A file a widening took from the anchor stands, in the later state, as it
        was when the newest widening after the state took it (COR-050 point 5):
        it is the anchor's question where that differs from what it was at the
        state, dated from the oldest change still standing on the lines that
        carry it to the widening (`line_changes`, `origin`). What changed after,
        while it was left out, is not the anchor's.
        """
        key = (anchor, state, own)
        cached = self._exclusions.get(key)
        if cached is not None:
            return cached
        moved = self.left_out_since(anchor, state, own)
        covered = self.history.ancestors(state)
        sha = self.history.commits[state].sha
        changed: dict[str, int] = {}
        touched: set[int] = set()
        for rel in moved.left_out:
            taken = self.flips((rel,), covered, excluded=True)
            at = min(taken) if taken else None
            reference = (
                self.head_tree.entry(rel)
                if at is None
                else self.trees.entry(self.history.commits[at].sha, rel)
            )
            entry = self.trees.entry(sha, rel)
            if not differs(reference, entry):
                continue
            content = self.by_content(rel, state)
            then = self.file_part(content)(rel, entry)
            if self.file_part(content)(rel, reference) == then:
                continue  # read by its content: only its containers differ
            changes = self.line(state, 0 if at is None else at, rel, then, placed=content)
            found = origin(self.history, changes, then)
            if found is not None:
                changed[rel] = found
                touched.update(changes)
        while_out: dict[str, int] = {}
        for rel in moved.let_in:
            out = [
                i for i in self.history.touched(rel) if i not in covered and not self.counts(i, rel)
            ]
            if out:
                while_out[rel] = max(out)
        left_by = frozenset(self.flips(moved.left_out, covered, excluded=True))
        found_exclusion = _Exclusion(moved, changed, while_out, left_by, frozenset(touched))
        self._exclusions[key] = found_exclusion
        return found_exclusion

    def left_out_since(self, anchor: Anchor, point: int, own: frozenset[str]) -> ExclusionChange:
        """`exclusion_change`, the artefact's own names left out, and of the files it leaves
        out only those the anchor stood on: the point held the file, or a commit since
        changed it while the anchor stood on it (`counts`). A file added already left
        out was never the anchor's, so no widening took it away."""
        moved = self.exclusion_change(anchor, point).less(own)
        if not moved.left_out:
            return moved
        reached = self.history.ancestors(point)
        after = self._paths_after(point)
        sha = self.history.commits[point].sha
        stood = tuple(
            rel
            for rel in moved.left_out
            # Listed by no commit since the point: the point held the file, or a merge took
            # it whole from a side — `exclusion` then compares it at the widening with the
            # point, so it asks only where it changed while the anchor stood on it.
            if rel not in after
            or self.blobs.read(sha, rel) is not None
            or any(i not in reached and self.counts(i, rel) for i in self.history.touched(rel))
        )
        return replace(moved, left_out=stood)

    def excluding_commit(self, anchor: Anchor, point: int, own: frozenset[str]) -> int | None:
        """For a path anchor dead at HEAD, the first commit after the revalidation point
        that changed `friction.exclude` to leave out files it stood on there, or `None` —
        the exclusion that is why it is dead."""
        left_out = self.left_out_since(anchor, point, own).left_out
        commits = self.flips(left_out, self.history.ancestors(point), excluded=True)
        return max(commits) if commits else None

    def let_back_in(self, artefact: Artefact, reached: frozenset[int]) -> int | None:
        """The first commit no revalidation point reaches (`reached`) whose
        `friction.exclude` let the artefact's file back in (COR-050 point 7), or `None`:
        the change check asked it to revalidate there, as it asks a moved one."""
        commits = self.flips((artefact.path,), reached, excluded=False)
        return max(commits) if commits else None

    def unreadable_findings(self) -> list[RepositoryFinding]:
        """A finding per revalidation point whose `friction.exclude` does not read."""
        found: list[RepositoryFinding] = []
        index = {commit.sha: commit for commit in self.history.commits}
        for sha, reason in sorted(self.unreadable.items()):
            commit = index[sha]
            found.append(
                RepositoryFinding(
                    RepositoryFindingKind.UNREADABLE,
                    f'`friction.exclude` does not read at {commit.short} "{commit.subject}" '
                    f"({reason}): the artefacts revalidated there are read under HEAD's, so a "
                    f"change to it since asks nothing of them",
                    location=_CONFIG,
                    origin=commit,
                )
            )
        return found

    # --- the rule of point 5 ---------------------------------------------------------

    def problem(self, anchor: Anchor) -> RepositoryFinding | None:
        """A dead anchor, an unresolved kind or a missing answer at HEAD (point 7), else
        `None`.

        An anchor of a registered kind is judged by its resolver's answer, read
        against HEAD's files: no answer leaves it unresolved (`NO_ANSWER`) —
        whether it changed cannot be told, so its artefact is not judged
        (point 2; `ArtefactState.UNRESOLVED`) — and an answer naming no file
        leaves it dead, as a dead anchor of a core kind is: the artefact is
        judged on its other anchors.
        """
        reason = self.kinds.unresolved(anchor.kind)
        if reason is not None:
            message = f"nothing installed resolves this kind: {reason}"
            return RepositoryFinding(RepositoryFindingKind.UNRESOLVED_KIND, message, anchor=anchor)
        if anchor.kind not in CORE_ANCHOR_KINDS:
            resolution = self.kinds.resolve(anchor)
            if resolution.no_answer is not None:
                return RepositoryFinding(
                    RepositoryFindingKind.NO_ANSWER,
                    f"its resolver gave no answer, so whether it changed cannot be told: "
                    f"{resolution.no_answer}",
                    anchor=anchor,
                )
            if not resolution.paths:
                return RepositoryFinding(
                    RepositoryFindingKind.DEAD_ANCHOR, resolution.dead_reason, anchor=anchor
                )
            return None
        if self.head.resolves(anchor):
            return None
        return RepositoryFinding(
            RepositoryFindingKind.DEAD_ANCHOR, self.head.why_dead(anchor), anchor=anchor
        )

    def shared_id(self, anchor: Anchor) -> RepositoryFinding | None:
        """An artefact anchor whose id two artefacts share at HEAD (point 7): ambiguous, and
        warned of, never failed. It is read as naming the first in walk order, and judged
        so; the finding names every artefact with the id and that one."""
        if anchor.kind != "artefact":
            return None
        warning = self.head.part_of(anchor.value).shared_id
        if warning is None:
            return None
        return RepositoryFinding(RepositoryFindingKind.SHARED_ID, warning, anchor=anchor)

    def over_broad(
        self, artefact: Artefact, anchors: Sequence[Anchor]
    ) -> tuple[dict[Anchor, RepositoryFinding], list[RepositoryFinding]]:
        """The over-broad findings on the artefact's live `anchors` (ADR-080 point 3), of
        the newest `OVER_BROAD_WINDOW` commits on the first-parent line (COR-050 point 7),
        counted by `_Flags`: the first bar's, by anchor, and the second bar's, in the
        order it names them.

        The first bar is an anchor's own: it flagged its artefact in more than
        `OVER_BROAD_SHARE` of them. It is judged only where the line holds the whole
        window, since a few commits, of a young history or a shallow clone, say nothing
        of the line. The second is the artefact's: it was asked in more than
        `OVER_BROAD_UNCHANGED_ASKS` of them for a revalidation that left it as it was
        (`_Flags.asks`), and the anchors that drive that count are named (`_driving`), a
        finding each, with its own share, which the human views show as one finding for
        the artefact (`asked_lines`). An anchor over both bars has a finding for each.
        Every kind is counted alike. An artefact that owes no answer is never flagged, so
        none of its anchors is over-broad.

        The asks are among the flags, so they are read only for an artefact whose
        anchors flagged it in more commits than the second bar, or one of whose anchors
        crossed the first, whose message names them too."""
        if artefact.owes_no_answer or not anchors:
            return {}, []
        if self._flags is None:
            changes = first_parent_changes(self.head.root, self.history, OVER_BROAD_WINDOW)
            self._flags = _Flags(self, changes)
        flags = self._flags
        own = flags.own(artefact.path)
        flagged = {anchor: flags.flagged(anchor, own) for anchor in dict.fromkeys(anchors)}
        full = flags.size >= OVER_BROAD_WINDOW
        most = [
            anchor
            for anchor, found in flagged.items()
            if full and len(found) > flags.size * OVER_BROAD_SHARE
        ]
        if not most and len(frozenset[int]().union(*flagged.values())) <= OVER_BROAD_UNCHANGED_ASKS:
            return {}, []
        asks = flags.asks(artefact, flagged)
        many = len(asks) > OVER_BROAD_UNCHANGED_ASKS
        window = f"the last {flags.size} commits on the first-parent line"
        if flags.cut:
            window = (
                f"the {flags.size} commits on the first-parent line that this shallow clone holds"
            )

        def finding(anchor: Anchor, bar: OverBroadBar) -> RepositoryFinding:
            share = sum(anchor in asked for asked in asks.values())
            narrower = self._narrower(anchor)
            if bar is OverBroadBar.FLAGS:
                over = f", more than {OVER_BROAD_SHARE:.0%} of them; in {len(asks)} of them"
            else:
                over = f"; in {len(asks)} of them, more than {OVER_BROAD_UNCHANGED_ASKS},"
            message = (
                f"flagged its artefact in {len(flagged[anchor])} of {window}{over} its anchors "
                f"asked it for a revalidation that left it as it was, this anchor in {share} — "
                f"{self._less(anchor, narrower)}"
            )
            counted = OverBroad(bar, window, len(asks), share, narrower)
            return RepositoryFinding(
                RepositoryFindingKind.OVER_BROAD, message, anchor=anchor, over_broad=counted
            )

        first = {anchor: finding(anchor, OverBroadBar.FLAGS) for anchor in most}
        driving = _driving(asks, list(flagged)) if many else ()
        return first, [finding(anchor, OverBroadBar.ASKS) for anchor in driving]

    def whole_and_parts(
        self, artefact: Artefact, anchors: Sequence[Anchor]
    ) -> list[RepositoryFinding]:
        """A finding for each of the artefact's live `anchors` that stands whole on a record
        or a document others of them name a part of (ADR-080 point 5), naming them. Read
        from HEAD alone. An artefact that owes no answer has none, since its anchors ask
        nothing."""
        if artefact.owes_no_answer:
            return []
        unique = tuple(dict.fromkeys(anchors))
        parts = {anchor: rel for anchor in unique if (rel := self._part_file(anchor)) is not None}
        if not parts:
            return []
        found: list[RepositoryFinding] = []
        for anchor in unique:
            whole = self._whole_file(anchor)
            beside = tuple(part for part, rel in parts.items() if rel == whole)
            if beside:
                named = ", ".join(f"{part.kind} {part.value}" for part in beside)
                message = (
                    f"anchors a record or document whole beside "
                    f"{counted(len(beside), 'anchor', 'anchors')} on its parts, so they ask "
                    f"nothing this one does not: {named} — removing them loses no flag and no "
                    f"ask, but gives up what they still do; removing this one misses a change "
                    f"outside those parts, so do it only where the artefact rests on them alone; "
                    f"a changed anchor list needs a revalidation; nothing is owed"
                )
                found.append(
                    RepositoryFinding(
                        RepositoryFindingKind.WHOLE_AND_PARTS, message, anchor=anchor, parts=beside
                    )
                )
        return found

    def _whole_file(self, anchor: Anchor) -> str | None:
        """The file of the record or document `anchor` stands on whole (ADR-080 point 5): a
        record anchor's, an artefact anchor's, or the one file a path anchor names. `None`
        for anything else: a part anchor, a collection entry, whose file holds others, a
        path anchor on a glob or a folder, and a value of a registered kind."""
        head = self.head
        if anchor.kind == "path":
            return anchor.value if head.matching(anchor.value) == (anchor.value,) else None
        if anchor.kind == "record" and split_anchor(anchor.value)[1] is None:
            return head.record_path(anchor.value)
        if anchor.kind == "artefact":
            part = head.part_of(anchor.value)
            target = part.target
            if (
                target is not None
                and part.state is PartState.WHOLE
                and target.kind is ArtefactKind.DOCUMENT
            ):
                return target.path
        return None

    def _part_file(self, anchor: Anchor) -> str | None:
        """The file of the record or document `anchor` names a part of (COR-050 point 2): a
        live point's record, or the document of a section or the lead. `None` for anything
        else: a whole anchor, a path anchor and a value of a registered kind, which name no
        part, and a retired point, which stands on nothing."""
        head = self.head
        if anchor.kind == "artefact":
            part = head.part_of(anchor.value)
            target = part.target
            return target.path if target is not None and part.state is PartState.LIVE else None
        if anchor.kind == "record":
            rel = head.record_path(anchor.value)
            point = None if rel is None else head.point_of(anchor, rel)
            return rel if point is not None and point.state is PointState.LIVE else None
        return None

    def _narrower(self, anchor: Anchor) -> str | None:
        """The narrower anchor that names less of what an over-broad anchor stands on, where
        the check knows one exists (ADR-080 point 3): a path anchor on several files,
        narrow it; a whole record, or its file, its points; a whole document, or its file,
        its sections or its lead; a section, its sub-sections. `None` where nothing names
        less — a record's point, a lead, a section with no sub-section, a collection
        entry — and where only a registered kind might, which the check cannot tell."""
        head = self.head
        if anchor.kind == "path":
            files = head.matching(anchor.value)
            if len(files) > 1:
                return "narrow it to the files the artefact rests on"
            if not files:  # a dead anchor, which the count never reaches
                return None
            rel = files[0]
            if head.record_named(rel) is not None:
                found = head.record_points(rel)
                return _POINTS if found is not None and found.points else None
            return _narrower_part(head.part_of(rel))
        if anchor.kind == "record":
            rel = head.record_path(anchor.value)
            found = None if rel is None else head.record_points(rel)
            if split_anchor(anchor.value)[1] is None and found is not None and found.points:
                return _POINTS
            return None
        if anchor.kind == "artefact":
            part = head.part_of(anchor.value)
            target = part.target
            if target is not None and part.part is None and head.record_named(target.path):
                return _POINTS
            return _narrower_part(part)
        return None

    def _less(self, anchor: Anchor, narrower: str | None) -> str:
        """What an over-broad anchor's finding says to do, by what the anchor names (ADR-080
        point 3): the `narrower` anchor where one exists (`_narrower`); for a single file
        that is no record, where a kind is registered, a narrower value of a registered
        kind; for an anchor of a registered kind, a narrower value of its kind. Where
        nothing names less — a record's point, a document's lead, a section with no
        sub-section, a collection entry, a file that is neither a record nor a document
        where no kind is registered — it says so, and offers splitting what the anchor
        stands on into parts an anchor can name, or the artefact into parts that each
        rest on less. A single file where a kind is registered gets that offer too, for
        where no kind names a part of it."""
        if narrower is not None:
            return narrower
        split = (
            "remove it unless the artefact rests on all of it, or split what it stands on into "
            "parts an anchor can name, or the artefact into parts that each rest on less"
        )
        if anchor.kind not in ("path", "record", "artefact"):
            return "anchor a narrower value of its kind, one its resolver names less for"
        if anchor.kind == "path" and self.kinds.registry:
            files = self.head.matching(anchor.value)
            if len(files) == 1 and self.head.record_named(files[0]) is None:
                return (
                    "anchor a narrower value of a registered kind, where one names a part of "
                    f"the file the artefact rests on; where none does, {split}"
                )
        return f"nothing names less of what it stands on: {split}"

    def matching_paths(self, pattern: str, point: int) -> frozenset[str]:
        """Every path the history touched that `pattern` stands on at the revalidation
        point and at HEAD (`stands_on`): excluded paths left out, each state's own."""
        reading = None
        if not self.reads_as_head(point):
            settings = self.settings_of(self.history.commits[point].sha)
            reading = tuple(sorted(e.resolved for e in settings.exclude))
        key = (pattern, reading)
        found = self._matching.get(key)
        if found is None:
            _at_head, in_history = self._matched_by(pattern)
            found = frozenset(filter(self.stands_on(pattern, point), in_history))
            self._matching[key] = found
        return found

    def touching(
        self, anchor: Anchor, covered: frozenset[int], own: frozenset[str], point: int
    ) -> set[int]:
        """Every commit outside `covered` that touched what a live path, record or
        registered anchor stands on — what `explain` lists behind a deferral, never
        the change itself, which is a difference between two states (`change`).

        A path anchor: each commit that touched a path it stands on at the
        revalidation point and at HEAD, the artefact's own names (`own`) left
        out; where `friction.exclude` changed since the point (`exclusion`),
        each commit that changed a file it leaves out, lets in or that is gone
        while the anchor stood on the file (`counts`), and each that let one of
        its files in. A record anchor: each commit at which what it stands on —
        the record's content, or what its point stands on, for one on a point —
        differs from what it stood on at every parent of the commit
        (`standing_in`), so a commit that wrote only the record's container is
        none of them. An anchor of a registered kind: each commit that
        changed the content of a file its resolver says it stands on, followed
        through renames as a record's file is, its artefact's own names left
        out as a path anchor's are. One pass over the history's listing,
        however many there are.
        """
        if anchor.kind == "path":
            touched = {
                index
                for rel in self.matching_paths(anchor.value, point) - own
                for index in self.history.touched(rel)
                if index not in covered and self.wrote(index, rel, self.by_content(rel, point))
            }
            moved = self.exclusion_change(anchor, point).less(own)
            for rel in moved.left_out + moved.let_in + moved.gone:
                touched.update(
                    index
                    for index in self.history.touched(rel)
                    if index not in covered and self.counts(index, rel)
                )
            return touched | self.flips(moved.let_in, covered, excluded=False)
        if anchor.kind == "record":
            rel = self.head.record_path(anchor.value)
            standing = self.standing_in(anchor)
            return {
                v.index
                for v in (self.history.versions(rel) if rel is not None else ())
                if v.index not in covered
                and all(
                    standing(source or v.path, None if source is None else before)
                    != standing(v.path, v.entry.after)
                    for before, source in v.parents()
                )
            }
        readings = self.readings(anchor, own, point)
        return {
            v.index
            for rel in self.files_of(anchor, own)
            for v in self.history.versions(rel)
            if v.index not in covered
            and v.entry.changes_content
            and self._wrote_version(rel, v, readings[rel])
        }

    def readings(self, anchor: Anchor, own: frozenset[str], state: int) -> dict[str, bool]:
        """For each path whose change a path anchor, or an anchor of a registered kind, reads,
        whether it is read by its content against the state at `state` (`by_content`):
        decided once per file and state, a registered kind's file under its name there,
        and given to every name the file had — so every version between is read one way."""
        if anchor.kind == "path":
            paths = _paths_behind(self, anchor, own, (state,))
            return {rel: self.by_content(rel, state) for rel in paths}
        found: dict[str, bool] = {}
        for rel in self.files_of(anchor, own):
            names = self.history.names(rel)
            content = self.by_content(rel, state, self._name_at(state, rel, names))
            found.update(dict.fromkeys(names, content))
        return found

    def wrote(self, index: int, rel: str, content: bool) -> bool:
        """Whether the commit at `index`, which touched the path `rel`, changed what a path
        anchor, or one of a registered kind, stands on in it (COR-050 point 5): any touch
        of a file read as stored; for one read by its `content` (`readings`), only an
        addition, a removal, a rename, or a mode and content that differ from the file's
        at every parent — so a commit that wrote only its containers is none."""
        if not content:
            return True
        listed = self.history.touching(index, rel)
        if listed is None or listed.path != rel or listed.status in ("A", "D", "R"):
            return True  # untouched here, moved away, added, removed or renamed in
        now = self.placed_in(rel, listed.after)
        return all(self.placed_in(rel, before) != now for before in listed.before)

    def _wrote_version(self, rel: str, version: Version, content: bool) -> bool:
        """Whether a version of the file now at `rel`, which a registered kind's resolver
        names, changed what the anchor stands on in it: always where it is read as stored;
        where read by its content, only where its mode and content differ from those at
        every parent. Both sides are read under the derived links HEAD sets aside in `rel`
        (`placed_in`), whatever the file's name at either, so a commit that renamed it and
        moved only those links wrote nothing."""
        if not content:
            return True
        now = self.placed_in(rel, version.entry.after)
        return all(
            self.placed_in(rel, None if source is None else before) != now
            for before, source in version.parents()
        )

    def files_of(self, anchor: Anchor, own: frozenset[str]) -> tuple[str, ...]:
        """The files at HEAD a record anchor names or an anchor of a registered kind
        stands on: the record's file, or what its resolver answers, `own` left out; none
        for another kind, or for one that resolves to nothing. A record anchor stands on
        the record's content, read from that file (`standing_in`)."""
        if anchor.kind == "record":
            rel = self.head.record_path(anchor.value)
            return () if rel is None else (rel,)
        return tuple(rel for rel in self.kinds.files(anchor) if rel not in own)

    def answering(self, points: Points, anchor: Anchor) -> tuple[int, ...]:
        """The states an anchor is measured from (COR-050 points 3 and 4): every
        revalidation point, and the anchor's deferral point where no revalidation
        point reaches it — one kept through a revalidation answers nothing."""
        return points.answering(self.history, anchor)

    def _name_at(self, state: int, rel: str, names: Sequence[str]) -> str:
        """The name the file now at `rel` has at the state at `state`: the first of its
        `names` the state holds, `rel` where it holds none."""
        sha = self.history.commits[state].sha
        return next((name for name in names if self.trees.entry(sha, name) is not None), rel)

    def _entry_at(self, state: int, rel: str, names: Sequence[str] = ()) -> TreeEntry | None:
        """The entry of the file `rel` at the state at `state` — under `rel`, else the first
        of its earlier `names` the state holds — `None` where it holds none."""
        sha = self.history.commits[state].sha
        for name in (rel, *names):
            entry = self.trees.entry(sha, name)
            if entry is not None:
                return entry
        return None

    def line(
        self,
        state: int,
        start: int,
        rel: str,
        then: Any,
        *,
        renames: bool = False,
        target: Artefact | None = None,
        record: Anchor | None = None,
        part: str | None = None,
        placed: bool = False,
    ) -> dict[int, Any]:
        """The changes to a part since the answering state at `state`, on the lines that carry
        it to the commit at `start`, where its file is at `rel`, each with the part where it
        changed (`line_changes`) — once per part, state and commit for the run.

        The part is the file's entry, `then` its entry at the state; with `placed`, a
        file a path anchor or an anchor of a registered kind reads by its content
        (`placed_in`), its mode and content, `then` those at the state; for `target`,
        an artefact anchor's, the target's content, `then` its content there, or,
        with `part`, what that section or the lead of the target stands on
        (`part_in`), `then` what it stood on there; for `record`, a record
        anchor, what it stands on — the record's content, or what its point
        stands on (`standing_in`) — `then` what it stood on there. Each merge
        among the changes that lists none of the
        file's names took it whole from one side: recorded in `taken`.
        """
        value: Callable[[str, TreeEntry | None], Any] = file_entry
        key: tuple[Any, ...] = ("file", state, start, rel, renames, then)
        if target is not None and part is not None:
            key = ("part", state, start, rel, renames, target.id, part)
            value = self.part_in(target, part)
        elif target is not None:
            key = ("artefact", state, start, rel, renames, target.id)
            value = self.content_in(target)
        elif record is not None:
            key = ("record", state, start, rel, renames, record.value)
            value = self.standing_in(record)
        elif placed:
            key = ("placed", state, start, rel, renames)
            value = self.placed_as(rel)
        found = self._lines.get(key)
        if found is None:
            found = self._lines[key] = line_changes(
                self.history, state, start, rel, self.trees.entry, value, then=then, renames=renames
            )
            self._record_taken(state, rel, found, renames=renames)
        return found

    def placed_at(self, state: int) -> frozenset[str]:
        """The files a place holds at the state at `state` (COR-050 point 5), read by
        discovery's one matching of the places from that commit (`placed_files`) — its own
        configuration, capabilities and rule-set folders — once per commit; HEAD's are the
        head's walk's."""
        sha = self.history.commits[state].sha
        if sha == self._head_sha:
            return self.head.placed
        found = self._placed.get(sha)
        if found is None:
            # A tree read for this alone, never cached: `_placed` keeps the answer. Its
            # files — the configuration, the manifest, each capability's package metadata —
            # are read through the check's one `BlobReader`, no process started per file.
            found = self._placed[sha] = placed_files(
                self.head.root, CommitTree(self.head.root, sha, self.blobs)
            )
        return found

    def by_content(self, rel: str, state: int, name: str | None = None) -> bool:
        """Whether a path anchor, or an anchor of a registered kind, reads the file now at
        `rel` by its content against the state at `state` (COR-050 point 5): a place holds
        it at HEAD, or at the state under its name there (`name`, `rel` by default). The
        one reading is then applied to every version between (`placed_in`), so a commit
        that wrote only its containers is never a change nor dates one. Only a Markdown
        file a place may hold needs the state's places read."""
        if rel in self.head.placed:
            return True
        then = rel if name is None else name
        return then.endswith(DOCUMENT_SUFFIX) and then in self.placed_at(state)

    def placed_in(self, path: str, entry: TreeEntry | None) -> Any:
        """A file's part as a path anchor reads a file a place holds (COR-050 point 5): its
        mode and its content (`friction_discovery.placed_content`), each blob read once
        for the run; nothing where there is no file; a link or a submodule as its entry,
        which holds no text to read. `path` is the file's at HEAD, the later state: the
        derived links HEAD sets aside in it are read as their words alone, whichever
        version `entry` is."""
        if entry is None or not entry[0].startswith(_FILE_MODE):
            return entry
        key = (entry[1], self.head.aside_of(path))
        if key not in self._placed_contents:
            raw = self.blobs.read_object(entry[1])
            self._placed_contents[key] = None if raw is None else placed_content(raw, key[1])
        return (entry[0], self._placed_contents[key])

    def placed_as(self, rel: str) -> Callable[[str, TreeEntry | None], Any]:
        """`placed_in` for every version of the file now at `rel`, whatever its name there:
        each read under the derived links HEAD sets aside in `rel` (COR-050 point 5)."""

        def placed(_path: str, entry: TreeEntry | None) -> Any:
            return self.placed_in(rel, entry)

        return placed

    def file_part(self, content: bool) -> Callable[[str, TreeEntry | None], Any]:
        """How a file a path anchor or an anchor of a registered kind stands on is read:
        by its mode and content (`placed_in`), or as stored, its entry."""
        return self.placed_in if content else file_entry

    def content_in(self, target: Artefact) -> Callable[[str, TreeEntry | None], Any]:
        """The content of `target` as the file at a path, with an entry, holds it."""
        walker = self.walker

        def content_in(path: str, entry: TreeEntry | None) -> Any:
            return _content_of(walker.artefact_in(entry, path, target))

        return content_in

    def part_in(self, target: Artefact, part: str) -> Callable[[str, TreeEntry | None], Any]:
        """What an anchor on `part` of `target` stands on in the file at a path, with an
        entry (COR-050 point 5): the document read by the same rule as the present, its
        section or lead cut by the one reading of an artefact anchor's part
        (`artefact_parts.part_standing`); nothing where there is no file, or where the
        file at that path is a record's, whose sections are refused."""
        walker = self.walker
        head = self.head

        def part_in(path: str, entry: TreeEntry | None) -> Any:
            if head.record_named(path) is not None:
                return None
            return part_standing(walker.artefact_in(entry, path, target), part)

        return part_in

    def lines(
        self, state: int, start: int, thens: Mapping[str, TreeEntry | None]
    ) -> dict[str, dict[int, Any]]:
        """`line` for several files at once, each part a file's entry under its one path,
        `thens` each one's entry at the state — those not read yet read in one walk
        (`files_line_changes`)."""
        keys = {rel: ("file", state, start, rel, False, then) for rel, then in thens.items()}
        unread = {rel: then for rel, then in thens.items() if keys[rel] not in self._lines}
        if unread:
            read = files_line_changes(
                self.history, state, start, unread, self.trees.entry, self.trees.differing
            )
            for rel, found in read.items():
                self._lines[keys[rel]] = found
                self._record_taken(state, rel, found, renames=False)
        return {rel: self._lines[key] for rel, key in keys.items()}

    def _record_taken(
        self, state: int, rel: str, changes: Mapping[int, Any], *, renames: bool
    ) -> None:
        """Record in `taken` each merge among `changes` that lists none of the file's names:
        it took the file whole from one side."""
        history = self.history
        names = history.names(rel) if renames else (rel,)
        covered = history.ancestors(state)
        for index in changes:
            if (
                index not in covered
                and len(history.commits[index].parents) > 1
                and all(history.touching(index, name) is None for name in names)
            ):
                self.taken.setdefault((index, state), set()).add(rel)

    def change(
        self, anchor: Anchor, answering: Sequence[int], own: frozenset[str]
    ) -> Change | None:
        """Whether a live anchor changed since its `answering` states, and where
        (COR-050 points 3 to 5 and 9).

        The anchor is judged as a whole (`changed_since`, the rule the change
        check judges the points of a written-back `at` by): it has changed only
        where what it stands on differs from what it stood on at every answering
        state — at each some part of it differs, not necessarily the same — never
        part by part. Each state is read on its own (`since`), under its own
        `friction.exclude` (point 7). The debt is dated where the anchor came to
        differ from every state: of each state's origin — the oldest commit from
        which one of its parts has differed, without returning, from what it was
        there (point 9) — the newest. The commits behind it are those after what
        every state covers that changed a part differing from what it was at a
        state, on the lines that carry the part to HEAD (`line_changes`): what a
        deferral postponed is listed behind the deferral, never here.
        """
        readings: dict[int, Change | None] = {}

        def differs_from(state: int) -> bool:
            readings[state] = self.since(anchor, state, own)
            return readings[state] is not None

        if not changed_since(answering, differs_from):
            return None
        found = [reading for reading in readings.values() if reading is not None]
        covered = self.history.reached(answering)
        return Change(
            min(reading.origin for reading in found),
            frozenset(c for reading in found for c in reading.commits if c not in covered),
        )

    def since(self, anchor: Anchor, state: int, own: frozenset[str]) -> Change | None:
        """How a live anchor differs from what it stood on at the answering state at
        `state`: `None` where every part of it stands as it stood there; else the oldest
        origin among the parts that differ (`origin`, each measured from this state) and
        the changes after the state behind them.

        Each part is compared as HEAD's trees and the state's hold it: a path
        anchor's files it stands on at the state and at HEAD, each under its own
        exclusions, those a widening took (`exclusion`), those gone under an
        exclusion, and those a narrowing let in, which always count; what a
        record anchor stands on, the record's content or what its point stands
        on (`_record_since`), and a registered kind's files, followed across
        renames; an artefact's content, read at the state's commit. Where a merge lies
        between the state and HEAD, every such part is compared, whatever the
        history lists, so one a merge took whole from one side is never missed;
        where none does, the commits between are one line, and a part none of
        them touched stands as it stood (`_touched_since`). An edit put back is
        no change. The history dates what differs: each part from the changes on
        the lines that carry it to HEAD (`line_changes`).
        """
        if anchor.kind == "artefact":
            found = self.head.part_of(anchor.value)
            if found.target is None:
                return None
            if found.names_part:
                return self._part_since(anchor, state)
            return self._target_since(found.target, state)
        if anchor.kind == "path":
            return self._path_since(anchor, state, own)
        if anchor.kind == "record":
            return self._record_since(anchor, state)
        covered = self.history.ancestors(state)
        merged = self.history.merged(state, 0)
        origins: list[int] = []
        commits: set[int] = set()
        for rel in self.files_of(anchor, own):
            names = self.history.names(rel)
            if not merged and not any(self._touched_since(name, covered) for name in names):
                continue  # one line, and no commit since the state touched the file
            entry = self._entry_at(state, rel, names[1:])
            if not differs(self.head_tree.entry(rel), entry):
                continue
            content = self.by_content(rel, state, self._name_at(state, rel, names))
            then = self.file_part(content)(rel, entry)
            if self.file_part(content)(rel, self.head_tree.entry(rel)) == then:
                continue  # read by its content: only its containers differ
            changes = self.line(state, 0, rel, then, renames=True, placed=content)
            found = origin(self.history, changes, then)
            if found is not None:
                origins.append(found)
                commits.update(changes)
        return Change(max(origins), frozenset(commits)) if origins else None

    def _touched_since(self, rel: str, covered: frozenset[int]) -> bool:
        """Whether a commit outside `covered` touched the path `rel` — either side of a
        rename."""
        return any(index not in covered for index in self.history.touched(rel))

    def _path_since(self, anchor: Anchor, state: int, own: frozenset[str]) -> Change | None:
        """`since` for a path anchor: its files it stands on at the state and at HEAD, and
        those gone under an exclusion — where a merge lies between the state and HEAD,
        every one, read at the state from its root (`TreeReader.entries`); otherwise
        those a commit since touched."""
        covered = self.history.ancestors(state)
        merged = self.history.merged(state, 0)
        moved = self.exclusion_change(anchor, state).less(own)
        candidates = [*sorted(self.matching_paths(anchor.value, state) - own), *moved.gone]
        if merged:
            at_state = self.trees.entries(self.history.commits[state].sha, candidates)
        else:
            candidates = [rel for rel in candidates if self._touched_since(rel, covered)]
            at_state = {rel: self._entry_at(state, rel) for rel in candidates}
        thens: dict[str, TreeEntry | None] = {}
        placed: dict[str, Any] = {}  # read by content: what each stood on at the state
        for rel in candidates:
            now = None if rel in moved.gone else self.head_tree.entry(rel)
            if not differs(now, at_state[rel]):
                continue
            if self.by_content(rel, state):
                then = self.placed_in(rel, at_state[rel])
                if self.placed_in(rel, now) != then:
                    placed[rel] = then
            else:
                thens[rel] = at_state[rel]
        lines: dict[str, dict[int, Any]] = dict(self.lines(state, 0, thens))
        for rel, then in placed.items():
            lines[rel] = self.line(state, 0, rel, then, placed=True)
        origins: list[int] = []
        behind: set[int] = set()
        for rel, then in {**thens, **placed}.items():
            changes = lines[rel]
            if rel in moved.gone:  # removed under an exclusion: only where the anchor stood on it
                changes = {c: entry for c, entry in changes.items() if self.counts(c, rel)}
            found = origin(self.history, changes, then)
            if found is not None:
                origins.append(found)
                behind.update(changes)
        exclusion = self.exclusion(anchor, state, own)
        origins.extend(exclusion.changed.values())
        behind |= exclusion.touched
        if moved.let_in:
            let_in = {
                i
                for rel in moved.let_in
                for i in self.history.touched(rel)
                if i not in covered and self.counts(i, rel)
            } | self.flips(moved.let_in, covered, excluded=False)
            if let_in:
                origins.append(max(let_in))
                behind |= let_in
        return Change(max(origins), frozenset(behind)) if origins else None

    def _target_since(self, target: Artefact, state: int) -> Change | None:
        """`since` for an artefact anchor: `target`'s content at HEAD against its content at
        the state's commit, never anything in its container.

        The state's content is read from its tree, under the file's name there as
        the history follows it, else under the name it has at HEAD — so a file
        deleted and restored as it was after the state reads as the state held
        it — and not at all where the state holds the file as HEAD does. On one
        line, where no commit since the state touched the file, it stands as it
        stood.
        """
        reached = self.history.ancestors(state)
        versions = list(self.history.versions(target.path))
        if not self.history.merged(state, 0) and all(v.index in reached for v in versions):
            return None  # one line, and no commit since the state touched the target's file
        version = next((v for v in versions if v.index in reached), None)
        name = target.path if version is None else version.path
        entry = self.trees.entry(self.history.commits[state].sha, name)
        if name == target.path and entry == self.head_tree.entry(target.path):
            return None  # the same file: the same content
        then = _content_of(self.walker.artefact_in(entry, name, target))
        if content(target) == then:
            return None
        changes = self.line(state, 0, target.path, then, renames=True, target=target)
        found = origin(self.history, changes, then)
        return None if found is None else Change(found, frozenset(changes))

    def _part_since(self, anchor: Anchor, state: int) -> Change | None:
        """`since` for an anchor on a document's section or its lead: what the part stands
        on at HEAD against what it stood on at the state (COR-050 point 5), the document's
        file followed across renames, as an artefact anchor's is.

        The part is cut from each version of the file (`part_in`): a section no
        heading's slug names at a version stands on nothing there. So a version
        that changed the document elsewhere is no change to the part, and debt is
        dated from the oldest version from which what it stands on has differed
        without returning (point 9). On one line, where no commit since the state
        touched the file, it stands as it stood.
        """
        found = self.head.part_of(anchor.value)
        target, part = found.target, found.part
        if target is None or part is None:
            return None
        reached = self.history.ancestors(state)
        versions = list(self.history.versions(target.path))
        if not self.history.merged(state, 0) and all(v.index in reached for v in versions):
            return None  # one line, and no commit since the state touched the document's file
        then = self.part_standing_at(anchor, state)
        if found.standing == then:
            return None
        changes = self.line(state, 0, target.path, then, renames=True, target=target, part=part)
        origin_at = origin(self.history, changes, then)
        return None if origin_at is None else Change(origin_at, frozenset(changes))

    def part_standing_at(self, anchor: Anchor, state: int) -> Standing | None:
        """What an anchor on a document's section or its lead stood on at the state at
        `state` (COR-050 point 5): the document read from the state's tree, under the
        file's name there as the history follows it, else under the name it has at HEAD."""
        found = self.head.part_of(anchor.value)
        target, part = found.target, found.part
        if target is None or part is None:
            return None
        reached = self.history.ancestors(state)
        version = next((v for v in self.history.versions(target.path) if v.index in reached), None)
        name = target.path if version is None else version.path
        entry = self.trees.entry(self.history.commits[state].sha, name)
        return self.part_in(target, part)(name, entry)

    def _record_since(self, anchor: Anchor, state: int) -> Change | None:
        """`since` for a record anchor: what it stands on at HEAD against what it stood on
        at the state (COR-050 point 5), the record's file followed across renames.

        What it stands on is read from each version of the file (`standing_in`): the
        record's content for an anchor on the whole record, never its container; what
        the point stands on for one on a point, where a point missing at a version, or
        retired there, stands on nothing. So a version that wrote only the record's
        container is no change to a whole anchor, one that changed the file elsewhere
        is no change to a point, and debt is dated from the oldest version from which
        what the anchor stands on has differed without returning (point 9). On one
        line, where no commit since the state touched the file, it stands as it stood.
        """
        rel = self.head.record_path(anchor.value)
        if rel is None:
            return None
        reached = self.history.ancestors(state)
        versions = list(self.history.versions(rel))
        if not self.history.merged(state, 0) and all(v.index in reached for v in versions):
            return None  # one line, and no commit since the state touched the record's file
        then = self.standing_at(anchor, state)
        if self.head.record_standing(anchor, rel, self.head.aside_of(rel)) == then:
            return None
        changes = self.line(state, 0, rel, then, renames=True, record=anchor)
        found = origin(self.history, changes, then)
        return None if found is None else Change(found, frozenset(changes))

    def standing_at(self, anchor: Anchor, state: int) -> Standing | RecordContent | None:
        """What a record anchor stood on at the state at `state` (COR-050 point 5): the
        record read from the state's tree, under the file's name there as the history
        follows it, else under the name it has at HEAD (`standing_in`)."""
        rel = self.head.record_path(anchor.value)
        if rel is None:
            return None
        reached = self.history.ancestors(state)
        version = next((v for v in self.history.versions(rel) if v.index in reached), None)
        name = rel if version is None else version.path
        entry = self.trees.entry(self.history.commits[state].sha, name)
        return self.standing_in(anchor)(name, entry)

    def standing_in(
        self, anchor: Anchor
    ) -> Callable[[str, TreeEntry | None], Standing | RecordContent | None]:
        """What a record anchor stands on in the record's file at a path, with an entry,
        each blob read once for the run, and nothing where there is no file: for an
        anchor on the whole record, its content (`friction_discovery.record_content`);
        for one on a point, the point cut from the blob (`record_points.read_points`).
        Every version is read under the derived links HEAD sets aside in the record's
        file (COR-050 point 5)."""
        point = split_anchor(anchor.value)[1]
        rel = self.head.record_path(anchor.value)
        aside = NOTHING_SET_ASIDE if rel is None else self.head.aside_of(rel)

        def standing(_path: str, entry: TreeEntry | None) -> Standing | RecordContent | None:
            if entry is None or not entry[0].startswith(_FILE_MODE):
                return None  # no file there, or a link or a submodule, which holds no record
            if point is None:
                return self._record_content(entry[1], aside)
            if entry[1] not in self._records:
                raw = self.blobs.read_object(entry[1])
                self._records[entry[1]] = None if raw is None else read_points_bytes(raw)
            points = self._records[entry[1]]
            if points is None:
                return None
            return standing_aside(points.anchored(point).standing, aside)

        return standing

    def _record_content(self, blob: str, aside: SetAside) -> RecordContent | None:
        """The content of the record the blob `blob` holds, the derived links of `aside`
        read as their words alone, read once for the run; `None` where the blob does not
        read."""
        key = (blob, aside)
        if key not in self._contents:
            raw = self.blobs.read_object(blob)
            self._contents[key] = None if raw is None else record_content(raw, aside)
        return self._contents[key]


class _Flags:
    """The window's commits in which each anchor flagged its artefact (COR-050 point 7;
    ADR-080 point 1): the commits on the first-parent line (`first_parent_changes`), each
    read against its first parent alone, in which what the anchor stands on differs; and,
    for an artefact, those that asked it for a revalidation that left it as it was (`asks`).

    The anchor is HEAD's, read as the whole check reads a part at HEAD — under
    HEAD's exclusions, places and derived links — so the count is the anchor's as
    it stands, whatever the artefact declared when each commit was made, or
    whether it was there. Each part is read by the judge's own readings: a path
    anchor's files by mode and object, a Markdown file HEAD's places hold by its
    content (`placed_in`), so a commit that wrote only its containers flags
    nothing; a registered kind's files the same way, each followed across the
    window's renames; a record anchor by what it stands on (`standing_in`); an
    artefact anchor by its target's content, or by what its section or lead stands
    on (`part_in`). So an artefact or record anchor flags where what it leads to
    changed — a flag reached through another artefact passes where that artefact's
    content changed in the commit, and stops where it did not, whatever its
    revalidation's outcome, as the change check's cascade reads it. Each anchor value
    is counted once for the run, whichever artefacts declare it. The flags take in the
    commits before the artefact was there, as every flag measures the anchor's breadth;
    the asks do not (ADR-080 point 3).
    """

    def __init__(self, judge: _Judge, changes: Sequence[LineChange]) -> None:
        self.judge = judge
        self._changes = tuple(changes)
        self.size = len(changes)
        """How many commits the window holds: `OVER_BROAD_WINDOW`, or fewer where the
        first-parent line holds fewer."""
        self.cut = cut_short(judge.history, changes, OVER_BROAD_WINDOW)
        """Whether a shallow clone cut the window short: the line holds more commits than
        the clone does, so no share of the window is judged (ADR-080 point 2)."""
        self._by_path: list[dict[str, DiffEntry]] = [
            {entry.path: entry for entry in change.entries} for change in changes
        ]
        self._touching: dict[str, list[tuple[int, DiffEntry]]] = {}
        for position, change in enumerate(changes):
            for entry in change.entries:
                for path in dict.fromkeys((entry.path, entry.old_path)):
                    if path is not None:
                        self._touching.setdefault(path, []).append((position, entry))
        self._index = PathIndex(self._touching)
        self._matched: dict[str, tuple[str, ...]] = {}
        self._by_file: dict[str, frozenset[int]] = {}
        self._versions: dict[str, tuple[tuple[int, DiffEntry], ...]] = {}
        self._by_value: dict[tuple[str, str], frozenset[int]] = {}
        self._unchanged: dict[str, frozenset[int]] = {}
        self._revalidated: dict[str, frozenset[int]] = {}

    def own(self, rel: str) -> frozenset[str]:
        """The names the artefact's file at `rel` had over the window: a change under one
        is never an anchor's (`Points.own_paths`)."""
        names = {rel}
        for _position, entry in self.versions(rel):
            if entry.old_path is not None:
                names.add(entry.old_path)
        return frozenset(names)

    def flagged(self, anchor: Anchor, own: frozenset[str]) -> frozenset[int]:
        """The positions of the window's commits in which `anchor` flagged its artefact,
        the artefact's own names (`own`) left out of what a path or registered anchor
        stands on."""
        judge = self.judge
        if anchor.kind == "path":
            flagged = [self._file(rel) for rel in self._matching(anchor.value) if rel not in own]
        elif anchor.kind not in CORE_ANCHOR_KINDS:
            flagged = [self._by(("file", rel)) for rel in judge.files_of(anchor, own)]
        else:
            flagged = [self._by((anchor.kind, anchor.value))]
        return frozenset[int]().union(*flagged)

    def asks(
        self, artefact: Artefact, flagged: Mapping[Anchor, frozenset[int]]
    ) -> dict[int, frozenset[Anchor]]:
        """The positions of the window's commits that asked `artefact` for a revalidation
        that left it as it was (ADR-080 point 3), each with the anchors that flagged it
        there. Such a commit is one in which an anchor flagged the artefact (`flagged`),
        and whose ask the artefact's next revalidation on the line answered with its
        content as it was when the commit flagged it: the newest commit, that one or a
        later one, that revalidated it (`revalidated`), with each commit from the flag
        to it leaving the artefact as it was (`left_as_it_was`). A flag that no
        revalidation follows in the window, still owed or deferred, is no such ask.
        Each commit counts once, whichever anchors flagged it there."""
        flagging = frozenset[int]().union(*flagged.values())
        unchanged = self.left_as_it_was(artefact)
        if not unchanged & flagging:
            return {}
        revalidated = self.revalidated(artefact)
        found: dict[int, frozenset[Anchor]] = {}
        answered = False  # the newest revalidation from here on left the artefact as it was
        for position in range(max(flagging) + 1):
            if position in revalidated:
                answered = position in unchanged
            else:
                answered = answered and position in unchanged
            if answered and position in flagging:
                found[position] = frozenset(
                    anchor for anchor, positions in flagged.items() if position in positions
                )
        return found

    def revalidated(self, artefact: Artefact) -> frozenset[int]:
        """The positions of the window's commits that revalidated `artefact` against their
        first parents, as the answer reader reads what one commit wrote for it
        (`AnswerHistory.revalidated_in`): its block, where the commit changed its file,
        and the answer files the commit added or rewrote. Read once for each artefact."""
        found = self._revalidated.get(artefact.location)
        if found is None:
            walker, across = self.judge.walker, self.judge.across
            versions = dict(self.versions(artefact.path))
            positions: set[int] = set()
            for position, change in enumerate(self._changes):
                before = after = None
                entry = versions.get(position)
                if entry is not None:
                    state = entry.before[0] if entry.before else None
                    before = walker.artefact_in(state, entry.old_path or entry.path, artefact)
                    after = walker.artefact_in(entry.after, entry.path, artefact)
                if across.revalidated_in(artefact, change.index, change.entries, before, after):
                    positions.add(position)
            found = self._revalidated[artefact.location] = frozenset(positions)
        return found

    def left_as_it_was(self, artefact: Artefact) -> frozenset[int]:
        """The positions of the window's commits that left `artefact` as it was: it was
        there at the commit's first parent, and its content was the same on both sides,
        read by the check's own reading of an artefact's content (`content_in`; COR-050
        point 5). Its file's changes are read down the line, renames followed, to the
        newest at whose first parent the artefact was not there; that commit and every
        older one are left out, as an ask before the artefact was there changed nothing
        of it. Read once for each artefact, and only where an anchor of it needs them
        (`_Judge.over_broad`)."""
        found = self._unchanged.get(artefact.location)
        if found is None:
            reading = self.judge.content_in(artefact)
            there_since = self.size
            changed: set[int] = set()
            for position, entry in self.versions(artefact.path):
                before = reading(
                    entry.old_path or entry.path, entry.before[0] if entry.before else None
                )
                if before is None:
                    there_since = position
                    break
                if before != reading(entry.path, entry.after):
                    changed.add(position)
            found = frozenset(range(there_since)) - changed
            self._unchanged[artefact.location] = found
        return found

    def versions(self, rel: str) -> tuple[tuple[int, DiffEntry], ...]:
        """The window's commits to the file now at `rel`, newest first, each with its entry:
        down the line, renames followed to the file's earlier name, back to where it was
        last added."""
        found = self._versions.get(rel)
        if found is None:
            listed: list[tuple[int, DiffEntry]] = []
            name = rel
            for position, by_path in enumerate(self._by_path):
                entry = by_path.get(name)
                if entry is None:
                    continue
                listed.append((position, entry))
                if entry.status == "A":
                    break
                if entry.status == "R" and entry.old_path is not None:
                    name = entry.old_path
            found = self._versions[rel] = tuple(listed)
        return found

    def _matching(self, pattern: str) -> tuple[str, ...]:
        """The paths the window's commits touched that a path anchor's `pattern` stands on
        under HEAD's exclusions (`Side.stands_on`), matched once per pattern."""
        found = self._matched.get(pattern)
        if found is None:
            stands_on = self.judge.head.stands_on(pattern)
            found = tuple(filter(stands_on, self._index.matching(pattern)))
            self._matched[pattern] = found
        return found

    def _file(self, rel: str) -> frozenset[int]:
        """The commits that changed what a path anchor stands on at the path `rel`: each
        that touched it, but one that changed a file HEAD's places hold in place, leaving
        its content as it was (`placed_in`)."""
        found = self._by_file.get(rel)
        if found is None:
            placed = rel in self.judge.head.placed
            found = self._by_file[rel] = frozenset(
                position
                for position, entry in self._touching.get(rel, ())
                if not (placed and entry.status == "M" and entry.path == rel)
                or self._differs(entry, self.judge.placed_as(rel))
            )
        return found

    def _by(self, key: tuple[str, str]) -> frozenset[int]:
        """The commits in which what a part stands on differs from its first parent: a
        registered kind's file (`("file", rel)`), a record anchor's or an artefact
        anchor's value — counted once per part for the run."""
        found = self._by_value.get(key)
        if found is None:
            found = self._by_value[key] = frozenset(self._changed(*key))
        return found

    def _changed(self, kind: str, value: str) -> Iterator[int]:
        judge = self.judge
        if kind == "file":
            rel = value
            reading = judge.placed_as(rel) if rel in judge.head.placed else file_entry
        elif kind == "record":
            found = judge.head.record_path(value)
            if found is None:
                return
            rel, reading = found, judge.standing_in(Anchor(kind, value))
        else:
            part = judge.head.part_of(value)
            if part.target is None:
                return
            rel = part.target.path
            if part.names_part and part.part is not None:
                reading = judge.part_in(part.target, part.part)
            else:
                reading = judge.content_in(part.target)
        for position, entry in self.versions(rel):
            if self._differs(entry, reading):
                yield position

    @staticmethod
    def _differs(entry: DiffEntry, reading: Callable[[str, TreeEntry | None], Any]) -> bool:
        """Whether what `reading` reads of a file differs across a change's `entry`: at the
        first parent, under the file's name there, and after the change."""
        before = entry.before[0] if entry.before else None
        return reading(entry.old_path or entry.path, before) != reading(entry.path, entry.after)


# --- the check ---------------------------------------------------------------------


def head_kinds(
    head: Side, registry: Mapping[str, ResolverCommand], anchors: Iterable[Anchor]
) -> AnchorKinds:
    """The anchor kinds as HEAD's registrations declare them, with `anchors` resolved,
    each against HEAD's files, before history is read (`AnchorKinds.resolve_each`).

    The check runs inside a query's run when a filler reads it, so each
    resolver it starts has only the time that run has left (ADR-057 point 3).
    Started first, a resolver has the most of it, and however long reading
    history then takes, it takes none of a resolver's time. `anchors` are
    those the check will ask about, in its order, so no resolver runs that the
    check would not run, and one that overruns does so on the value it would
    have.
    """
    kinds = AnchorKinds(head.root, registry, head.files, HEAD_STATE)
    kinds.resolve_each(anchors)
    return kinds


def run_repository_check(
    target_root: Path,
    *,
    registry: Mapping[str, ResolverCommand] | None = None,
    judging: Judging | None = None,
) -> RepositoryCheck:
    """Run the whole-repository check of HEAD against its history.

    `judging`, where given, names the artefacts to judge by their locations (`Judging`),
    so a reader that needs a few artefacts' state does not pay for every artefact's
    judgement; an empty list judges none (ADR-079 point 2). Each is judged by the one
    judgement of the whole check (`_check_artefact`), which reads HEAD, the history,
    the artefact's own answers and what its anchors stand on, never another
    artefact's judgement. Every anchor's resolver is run as for the whole check, in
    its order, since the measures read every answer. So where every anchor of an
    artefact gets an answer in both runs, a selection judges it as the whole check
    does. Whether an anchor gets an answer depends on its resolver and the time left,
    and can differ between two runs either way. The reports are the named artefacts'
    alone, and so are the findings, but for unreadable front matter, reported wherever
    it is, and a revalidation point whose `friction.exclude` does not read, reported
    where a named artefact's point reaches it. The measures and the count of answer
    files stay the whole repository's. Which answer files a prune would remove is a
    reading of every artefact's answers, so it is not read (`prunable` is `None`). The
    result says what was named, and which of the locations HEAD holds no artefact at
    (`Selection`). `None` judges every artefact.

    Raises `FrictionCheckError` when it cannot run — outside a git repository,
    or before the first commit — except while dormant, when no place is
    declared and nothing is demanded.
    """
    try:
        head_sha = commit_of(target_root, "HEAD")
    except FrictionCheckError:
        head_sha = None  # not a git repository: dormant demands none (point 15)
    if head_sha is None:
        settings = read_friction_settings(target_root)
        if not settings.places:
            return _dormant(settings.mode_or_default, settings.mode, places=0)
        raise FrictionCheckError(
            "HEAD names no commit (or this is not a git repository); the whole-repository check "
            "reads history, so commit first."
        )
    # One `git cat-file` process serves the whole check: HEAD's files as discovery and
    # the anchors read them, and the history's blobs — none started per file read.
    blobs = BlobReader(target_root)
    try:
        return _check_head(target_root, head_sha, blobs, registry, judging)
    finally:
        blobs.close()


def _check_head(
    target_root: Path,
    head_sha: str,
    blobs: BlobReader,
    registry: Mapping[str, ResolverCommand] | None,
    judging: Judging | None = None,
) -> RepositoryCheck:
    """The whole-repository check of the commit HEAD names, `head_sha`, its files and
    its history's blobs read through `blobs`, judging the artefacts `judging` names, or
    every one (`run_repository_check`)."""
    tree = CommitTree(target_root, head_sha, blobs)
    discovery = discover_artefacts(target_root, tree=tree)
    settings = discovery.settings
    if not discovery.places:
        return _dormant(settings.mode_or_default, settings.mode, places=0)
    answer_files.refuse_unmoved(
        discovery.artefacts,
        [rel for rel in tree.files() if answer_files.is_answer_file(rel)],
        target_root=target_root,
    )

    head = Side(target_root, tree, discovery)
    registry = registered_anchor_kinds(target_root, tree) if registry is None else registry
    order = truth_chain_order(discovery, head.record_path)
    # The judging asks about every artefact's anchors, each artefact with one being
    # judged, so its resolvers are run first, in the judging's order.
    kinds = head_kinds(
        head, registry, (a for i in order for a in anchors_of(discovery.artefacts[i]))
    )
    history = read_history(target_root, head_sha)
    judge = _Judge(head, tree, history, Walker(history, blobs), blobs, kinds)
    named = None if judging is None else frozenset(judging() if callable(judging) else judging)
    reports: list[ArtefactReport] = []
    findings: list[RepositoryFinding] = []
    for index in order:
        artefact = discovery.artefacts[index]
        if named is not None and artefact.location not in named:
            continue
        if _judged(artefact, judge):
            report, found = _check_artefact(artefact, judge)
            if report is not None:
                reports.append(report)
            findings.extend(found)
    findings.extend(judge.unreadable_findings())
    for unreadable in sorted(discovery.unreadable, key=lambda u: u.path):
        findings.append(
            RepositoryFinding(
                RepositoryFindingKind.UNREADABLE,
                f"front matter does not parse ({unreadable.reason}); its artefacts cannot be "
                f"checked — `pkit validate` fails on it",
                location=unreadable.path,
            )
        )
    surface, uncovered = _uncovered_surface(head, discovery, judge.kinds)
    unanchored, accepted = _unanchored(discovery)
    return RepositoryCheck(
        mode=settings.mode_or_default,
        mode_as_written=settings.mode,
        dormant=False,
        places=len(discovery.places),
        artefacts=len(discovery.artefacts),
        carrying=len(discovery.with_container),
        head=HeadState(head_sha, uncommitted_paths(target_root)),
        shallow=bool(history.shallow),
        artefact_reports=tuple(reports),
        findings=tuple(findings),
        unanchored=unanchored,
        accepted_unanchored=accepted,
        excluded=sum(1 for a in discovery.artefacts if a.excluded),
        surface=surface,
        uncovered=uncovered,
        answer_files=len(judge.answers.files),
        prunable=_prunable(judge, discovery, named),
        selection=None if named is None else _selection(named, discovery),
    )


def _prunable(
    judge: _Judge, discovery: Discovery, named: frozenset[str] | None
) -> tuple[str, ...] | None:
    """The answer files a prune would remove; `None` where a run judges only the
    artefacts `named`, since it reads every artefact's answers (`RepositoryCheck`)."""
    if named is not None:
        return None
    return () if judge.answers.dormant else judge.answers.prune(discovery).remove


def _selection(named: frozenset[str], discovery: Discovery) -> Selection:
    """What a run was asked to judge, and which of it HEAD holds no artefact at."""
    held = {artefact.location for artefact in discovery.artefacts}
    return Selection(tuple(sorted(named)), tuple(sorted(named - held)))


def _judged(artefact: Artefact, judge: _Judge) -> bool:
    """Whether the check judges the artefact: it carries a `friction` block, and anchors
    or a live deferral (COR-050 point 4, COR-062 point 5)."""
    if not artefact.has_friction_block:
        return False
    return bool(anchors_of(artefact)) or bool(judge.answers_of(artefact).deferrals)


def _unanchored(discovery: Discovery) -> tuple[tuple[str, ...], tuple[AcceptedUnanchored, ...]]:
    """The unanchored measure (COR-050 point 8), in walk order: the locations of the
    artefacts with no anchors and no reason — the forgotten ones — and, apart, those
    whose block gives the reason a person accepted them with none (point 1).
    Excluded artefacts are in neither (point 7)."""
    forgotten: list[str] = []
    accepted: list[AcceptedUnanchored] = []
    for artefact in discovery.artefacts:
        if artefact.excluded or anchors_of(artefact):
            continue
        reason = artefact.unanchored_because
        if reason is None:
            forgotten.append(artefact.location)
        else:
            accepted.append(AcceptedUnanchored(artefact.id, artefact.location, reason))
    return tuple(forgotten), tuple(accepted)


def _dormant(mode: str, mode_as_written: Any, *, places: int) -> RepositoryCheck:
    return RepositoryCheck(
        mode=mode,
        mode_as_written=mode_as_written,
        dormant=True,
        places=places,
        artefacts=0,
        carrying=0,
        head=None,
        shallow=None,
        artefact_reports=(),
        findings=(),
        unanchored=(),
        accepted_unanchored=(),
        excluded=0,
        surface=0,
        uncovered=(),
    )


def _check_artefact(
    artefact: Artefact, judge: _Judge
) -> tuple[ArtefactReport | None, list[RepositoryFinding]]:
    """The report and findings about one artefact carrying anchors or deferrals.

    An artefact under an excluded path has no report and no stale or deferred
    finding — it is left out of the debt as of the measures (point 7) — and
    only what it declares is checked: dead anchors, unresolved kinds and missing
    answers — never an over-broad anchor, since no change asks it for an answer.
    So it is with an artefact the project
    receives by sync, which owes it no answer (COR-062 point 9). Only a live anchor
    can be over-broad: one already reported dead, or not resolved, stands on
    nothing that could be counted at HEAD. An artefact
    with an anchor that cannot be resolved is not judged
    (`ArtefactState.UNRESOLVED`): what its other anchors owe is still found and
    reported, and its state says the reading is not whole.
    """

    def finding(
        kind: RepositoryFindingKind,
        message: str,
        anchor: Anchor | None = None,
        origin: int | None = None,
        reason: str | None = None,
    ) -> RepositoryFinding:
        commit = None if origin is None else judge.history.commits[origin]
        return RepositoryFinding(
            kind, message, artefact.id, artefact.location, anchor, commit, reason=reason
        )

    stale: list[RepositoryFinding] = []
    deferred: list[RepositoryFinding] = []
    problems: list[RepositoryFinding] = []
    broad: list[RepositoryFinding] = []
    live: list[Anchor] = []
    for anchor in anchors_of(artefact):
        problem = judge.problem(anchor)
        if problem is None:
            live.append(anchor)
        else:
            problems.append(finding(problem.kind, problem.message, anchor))

    def located(over: RepositoryFinding) -> RepositoryFinding:
        return replace(over, artefact=artefact.id, location=artefact.location)

    over_broad, asked = judge.over_broad(artefact, live)
    for anchor in anchors_of(artefact):
        over = over_broad.get(anchor)
        if over is not None:
            broad.append(located(over))
        shared = judge.shared_id(anchor)
        if shared is not None:
            broad.append(finding(shared.kind, shared.message, anchor))
    broad.extend(located(found) for found in judge.whole_and_parts(artefact, live))
    # The second bar's, in the order it names them, together: one finding for the artefact
    # in the human views (`over_broad_runs`).
    broad.extend(located(over) for over in asked)
    if artefact.owes_no_answer:
        return None, problems + broad

    answers = judge.answers_of(artefact)
    found_points = judge.points(artefact)
    points = found_points.points
    commits = judge.history.commits
    described = _answers_json(answers, found_points, commits)
    deferral_points = dict(points.deferrals)
    if points.unreachable is not None or points.revalidation is None:
        what = points.unreachable or "its revalidation point"
        message = (
            f"friction cannot be judged: {what} is not in this clone's history — fetch the "
            f"full history (`git fetch --unshallow`) and run again"
        )
        report = ArtefactReport(
            artefact.id,
            artefact.location,
            ArtefactState.UNREACHABLE,
            None if points.revalidation is None else commits[points.revalidation],
            tuple((a, None if p is None else commits[p]) for a, p in points.deferrals),
            revalidation_points=tuple(commits[p] for p in points.revalidations),
            answers=described,
        )
        unreachable = [finding(RepositoryFindingKind.UNREACHABLE, message)]
        return report, unreachable + problems + broad

    point = commits[points.revalidation]
    reached = judge.history.reached(points.revalidations)
    problems = [
        _named_exclusion(judge, found, points.revalidation, points.own_paths) for found in problems
    ]
    for move in points.moves:
        moved = commits[move.index]
        stale.append(
            finding(
                RepositoryFindingKind.STALE,
                f'moved here from {move.entry.old_path} in {moved.short} "{moved.subject}" '
                f"({moved.author}, {moved.day}) after its revalidation point {point.short} "
                f"({point.day}), with no revalidation since — revalidate the artefact",
                origin=move.index,
            )
        )
    let_in = judge.let_back_in(artefact, reached)
    if let_in is not None:
        by = commits[let_in]
        stale.append(
            finding(
                RepositoryFindingKind.STALE,
                f'{LET_BACK_IN} in {by.short} "{by.subject}" ({by.author}, '
                f"{by.day}) after its revalidation point {point.short} ({point.day}), with no "
                f"revalidation since — revalidate the artefact",
                origin=let_in,
            )
        )
    left_out: list[RepositoryFinding] = []
    own = points.own_paths
    for anchor in live:
        deferral_point = deferral_points.get(anchor)
        answering = judge.answering(points, anchor)
        # A widening that asks nothing is reported against the newest revalidation point.
        newest = judge.exclusion(anchor, points.revalidation, own)
        if newest.moved.left_out and not newest.asks:
            left_out.append(_left_out_finding(finding, newest, anchor, commits))
        change = judge.change(anchor, answering, own)
        if change is None:
            continue
        came = commits[change.origin]
        message = (
            f"changed after its revalidation point {point.short} ({point.day}): first in "
            f'{came.short} "{came.subject}" ({came.author}, {came.day}), a change not put '
            f"back since"
        )
        retired = retired_note(anchor, judge.head)
        if retired is not None:
            message += f"; {retired}"
        asking = next(
            (found for found in (judge.exclusion(anchor, s, own) for s in answering) if found.asks),
            None,
        )
        if asking is not None:
            message += f"; `friction.exclude` changed over it since ({asking.describe(commits)})"
        if deferral_point is not None:
            message += (
                f"; its deferral at {commits[deferral_point].short} covers only earlier changes"
            )
        message += " — revalidate the artefact, or defer the anchor again"
        stale.append(finding(RepositoryFindingKind.STALE, message, anchor, change.origin))
    for anchor, deferral_point, reason in _deferrals(answers, found_points):
        if deferral_point is None:
            continue
        since = commits[deferral_point]
        message = (
            f"deferred{' — ' + reason if reason else ''}; since {since.short} "
            f'"{since.subject}" ({since.author}, {since.day})'
        )
        deferred.append(
            finding(RepositoryFindingKind.DEFERRED, message, anchor, deferral_point, reason)
        )
    apart: list[RepositoryFinding] = []
    for first, second in answers.apart:
        origin = judge.across.first_holding(first, second)
        message = (
            f"answered apart: the revalidations in {first} and {second} each read neither, so "
            f"nobody has judged their combined state"
        )
        if origin is not None:
            by = commits[origin]
            message += f'; both held since {by.short} "{by.subject}" ({by.author}, {by.day})'
        message += " — the next revalidation that reads both judges it"
        apart.append(
            replace(
                finding(RepositoryFindingKind.ANSWERED_APART, message, origin=origin),
                files=(first, second),
            )
        )

    if any(found.kind in UNRESOLVED_KINDS for found in problems):
        state = ArtefactState.UNRESOLVED
    elif stale:
        state = ArtefactState.STALE
    elif deferred:
        state = ArtefactState.DEFERRED
    else:
        state = ArtefactState.CURRENT
    report = ArtefactReport(
        artefact.id,
        artefact.location,
        state,
        point,
        tuple((a, None if p is None else commits[p]) for a, p in points.deferrals),
        cut=points.cut,
        revalidation_points=tuple(commits[p] for p in points.revalidations),
        answers=described,
    )
    return report, stale + deferred + apart + left_out + problems + broad


def _deferrals(answers: Answers, found: AnswerPoints) -> list[tuple[Anchor, int | None, str]]:
    """Each live deferral with the point its debt is dated from, the oldest point it keeps
    (COR-062 point 6), and its reason."""
    return [
        (deferral.anchor, max(points) if points else None, deferral.reason or "")
        for deferral, points in zip(answers.deferrals, found.deferrals, strict=True)
    ]


def _answers_json(
    answers: Answers, found: AnswerPoints, commits: Sequence[Commit]
) -> dict[str, Any]:
    """The artefact's live answers as the check's machine-readable output gives them, each
    with the points it keeps, and the answer folder's path (COR-062 Implications)."""
    document = answers.as_json()
    document["folder"] = answer_files.FOLDER
    for item, points in zip(document["revalidations"], found.revalidations, strict=True):
        item["points"] = [commits[p].as_json() for p in points]
    for item, points in zip(document["deferrals"], found.deferrals, strict=True):
        item["points"] = [commits[p].as_json() for p in points]
    return document


def _left_out_finding(
    finding: Callable[..., RepositoryFinding],
    exclusion: _Exclusion,
    anchor: Anchor,
    commits: Sequence[Commit],
) -> RepositoryFinding:
    """A widening since the revalidation point that asks nothing (COR-050 point 7):
    reported, with the commit that first left the files out as its origin."""
    message = left_out_message(exclusion.moved.left_out, "at its revalidation point", "since")
    origin = max(exclusion.left_by) if exclusion.left_by else None
    if origin is not None:
        by = commits[origin]
        message += f', left out in {by.short} "{by.subject}" ({by.author}, {by.day})'
    return finding(RepositoryFindingKind.LEFT_OUT, message, anchor, origin)


def _named_exclusion(
    judge: _Judge, found: RepositoryFinding, point: int, own: frozenset[str]
) -> RepositoryFinding:
    """A dead path anchor's finding, naming the exclusion that killed it where a change
    to `friction.exclude` since the revalidation point left out what it stood on there
    (COR-050 point 7): `…, excluded since <commit> "<change>" (<author>, <date>)`."""
    anchor = found.anchor
    if found.kind is not RepositoryFindingKind.DEAD_ANCHOR or anchor is None:
        return found
    since = judge.excluding_commit(anchor, point, own)
    if since is None:
        return found
    commit = judge.history.commits[since]
    return replace(
        found,
        message=(
            f'{found.message}, excluded since {commit.short} "{commit.subject}" '
            f"({commit.author}, {commit.day})"
        ),
    )


def _uncovered_surface(
    head: Side, discovery: Discovery, kinds: AnchorKinds
) -> tuple[int, tuple[str, ...]]:
    """How many paths the declared surface holds at HEAD, and those no artefact anchors to.

    The surface is what the project and its capabilities say ought to be
    described (COR-050 point 8), excluded paths left out. A path is anchored
    when any artefact's path anchor stands on it (`Side.stands_on`), a record
    anchor names it, an artefact anchor names the artefact it holds, or the
    resolver of a registered kind answers it for an anchor (`AnchorKinds.files`).
    """
    surface: set[str] = set()
    for declared in head.settings.surface:
        surface.update(head.matching(declared.resolved))
    if not surface:
        return 0, ()
    anchored: set[str] = set()
    for artefact in discovery.artefacts:
        for anchor in anchors_of(artefact):
            if anchor.kind == "path":
                anchored.update(rel for rel in head.matching(anchor.value) if rel in surface)
            elif anchor.kind == "record":
                rel = head.record_path(anchor.value)
                if rel is not None:
                    anchored.add(rel)
            elif anchor.kind == "artefact":
                found = head.part_of(anchor.value)  # a section or the lead names its file too
                if found.resolves and found.target is not None:
                    anchored.add(found.target.path)
            else:
                anchored.update(kinds.files(anchor))
    return len(surface), tuple(sorted(surface - anchored))


# --- one artefact, with the commits behind each finding ------------------------------
#
# `pkit friction explain` judges one artefact exactly as the check does — through
# `_check_artefact`, on a judge built as `run_repository_check` builds it — and adds,
# per finding, the commits behind it, read from the same history by the same rules,
# and per path anchor the files it stands on, matched by the rule the check decides
# a dead anchor by (`Side.matching`), each state under its own `friction.exclude`,
# with those HEAD's leaves out.


@dataclass(frozen=True)
class CommitBehind:
    """One commit behind a finding, and the paths behind the finding it touched.

    `paths`, sorted — what a reader limits the commit to. A path anchor: the
    paths it stands on in history that the commit touched, the artefact's own
    file under any of its names left out (`_Judge.matching_paths` less the
    walk's own paths) — exactly what the check reads as the anchor's change,
    which the anchor's `AnchorFiles` are not — and the configuration file
    where the commit changed `friction.exclude` over the anchor's files. A
    record or artefact anchor: the file it names, under the names the commit
    touched. A move: the artefact's file under both its names. Either side of
    a rename counts, as the check counts it, and a merge touched a path it
    took whole from one side where the check reads that as a change — bringing
    back what the file was before an answering state — which git's combined
    diff does not list.
    """

    commit: Commit
    paths: tuple[str, ...]

    def as_json(self) -> dict[str, Any]:
        return {**self.commit.as_json(), "paths": list(self.paths)}


@dataclass(frozen=True)
class TracedFinding:
    """A finding of the whole-repository check about one artefact, and the commits behind it.

    `commits` are oldest first, each with the paths behind the finding it
    touched (`CommitBehind`). Stale on an anchor: every commit after what the
    answering states cover that changed a part of the anchor differing from
    what it was at a state, on the lines that carry the part to HEAD
    (`_Judge.change`), and the finding's origin; stale by a move: the
    rename. Deferred: the changes the deferral postpones —
    after the revalidation point, up to the deferral point; none for a dead
    anchor, whose deferral postpones no friction (COR-050 point 4) since the
    anchor is an error (point 7). A dead `path` anchor: where its files went —
    for each path it matched in history, the last commit that touched it,
    whether before or after the revalidation point, so an anchor revalidated
    over while dead still shows its deletions, and each commit since the point
    that changed `friction.exclude` to leave its files out; a dead record or
    artefact anchor names no file whose history could be read. Any other
    finding, or an artefact whose points lie beyond a shallow clone: none.
    """

    finding: RepositoryFinding
    commits: tuple[CommitBehind, ...]


@dataclass(frozen=True)
class AnchorFiles:
    """The files a path anchor stands on at the revalidation point and at HEAD, and
    the files at HEAD its glob covers that `friction.exclude` leaves out.

    Each sorted. `point` and `head` are matched as the check decides a dead
    anchor (`Side.matching`) — never as it decides a changed one, which reads
    the paths commits touched, the artefact's own file left out (a finding's
    commits carry those). Each state is read under its own exclusions, as the
    check reads it (COR-050 point 7): `point` under the revalidation point's
    `friction.exclude`, so an anchor an exclusion added since killed still
    shows what it stood on; `head` and `excluded` under HEAD's. `point` is
    `None` when there is no revalidation point to read: it lies beyond a
    shallow clone's history, or the artefact is under an excluded path and has
    no points. `head` is empty for a dead anchor, and `excluded`
    (`Side.left_out`) says whether it is dead by a typo — nothing excluded
    either — or by a glob that covers only excluded files.
    """

    point: tuple[str, ...] | None
    head: tuple[str, ...]
    excluded: tuple[str, ...]

    def as_json(self) -> dict[str, list[str] | None]:
        return {
            "point": None if self.point is None else list(self.point),
            "head": list(self.head),
            "excluded": list(self.excluded),
        }


@dataclass(frozen=True)
class ArtefactCheck:
    """One artefact at HEAD, judged as the whole-repository check judges it.

    `report` is `None` when there is nothing to judge — no `friction` block, or
    neither anchors nor deferrals, the artefacts the check passes over — and
    `findings` and `files` are then empty. It is `None` too for an artefact
    under an excluded path, which is never judged stale or deferred; `findings`
    are then what the check reports of its declarations. Otherwise both are the
    check's own for this artefact, the findings in its order. Whenever it is
    judged, `files` holds each path anchor's files (`AnchorFiles`) — with no
    point's for an excluded artefact, which has no points. `diffs` holds, for
    each stale anchor on a record's point or on a document's section or its
    lead, what changed in what the part stands on (`_part_diffs`).
    """

    head: HeadState
    shallow: bool
    artefact: Artefact  # as it stands at HEAD
    report: ArtefactReport | None
    findings: tuple[TracedFinding, ...]
    files: Mapping[Anchor, AnchorFiles] = field(default_factory=dict[Anchor, AnchorFiles])
    diffs: Mapping[Anchor, tuple[str, ...]] = field(default_factory=dict[Anchor, tuple[str, ...]])
    # Its answers at HEAD, read from the answer files (`answer_files`); `None` where it
    # carries no `friction` block, or neither anchors nor answers to read.
    answers: Answers | None = None


def run_artefact_check(
    target_root: Path,
    select: Callable[[Discovery], Artefact],
    *,
    registry: Mapping[str, ResolverCommand] | None = None,
) -> ArtefactCheck | None:
    """The whole-repository check of the one artefact `select` picks from HEAD's artefacts.

    `None` while dormant: no place is declared at HEAD. Raises
    `FrictionCheckError` when the check cannot run, as `run_repository_check`
    does, and whatever `select` raises when it names no artefact. Writes
    nothing (COR-050 point 13).
    """
    try:
        head_sha = commit_of(target_root, "HEAD")
    except FrictionCheckError:
        head_sha = None
    if head_sha is None:
        if not read_friction_settings(target_root).places:
            return None
        raise FrictionCheckError(
            "HEAD names no commit (or this is not a git repository); the whole-repository check "
            "reads history, so commit first."
        )
    # One `git cat-file` process serves the check, as it serves `run_repository_check`.
    blobs = BlobReader(target_root)
    try:
        return _check_one(target_root, head_sha, blobs, select, registry)
    finally:
        blobs.close()


def _check_one(
    target_root: Path,
    head_sha: str,
    blobs: BlobReader,
    select: Callable[[Discovery], Artefact],
    registry: Mapping[str, ResolverCommand] | None,
) -> ArtefactCheck | None:
    """`run_artefact_check` of the commit HEAD names, `head_sha`, its files and its
    history's blobs read through `blobs`."""
    tree = CommitTree(target_root, head_sha, blobs)
    discovery = discover_artefacts(target_root, tree=tree)
    if not discovery.places:
        return None
    artefact = select(discovery)
    head = HeadState(head_sha, uncommitted_paths(target_root))
    held = [rel for rel in tree.files() if answer_files.is_answer_file(rel)]
    answer_files.refuse_unmoved(discovery.artefacts, held, target_root=target_root)
    # With no anchors and no answer file, no live deferral can make it judged (`_judged`).
    unanswered = not anchors_of(artefact) and not held
    if not artefact.has_friction_block or unanswered:
        return ArtefactCheck(head, bool(shallow_commits(target_root)), artefact, None, ())
    registry = registered_anchor_kinds(target_root, tree) if registry is None else registry
    side = Side(target_root, tree, discovery)
    kinds = head_kinds(side, registry, anchors_of(artefact))
    history = read_history(target_root, head_sha)
    judge = _Judge(side, tree, history, Walker(history, blobs), blobs, kinds)
    answers = judge.answers_of(artefact)
    if not _judged(artefact, judge):
        return ArtefactCheck(head, bool(history.shallow), artefact, None, (), answers=answers)
    report, findings = _check_artefact(artefact, judge)
    traced = _traced(artefact, judge, findings)
    point = None if report is None else _index_of(history, report)
    files = _anchor_files(judge, artefact, point)
    stale = {f.anchor for f in findings if f.kind is RepositoryFindingKind.STALE}
    diffs = _part_diffs(judge, stale, point)
    return ArtefactCheck(
        head, bool(history.shallow), artefact, report, traced, files, diffs, answers
    )


def _index_of(history: History, report: ArtefactReport) -> int | None:
    """The log index of a report's revalidation point, `None` when it has none."""
    point = report.revalidation_point
    if point is None:
        return None
    return next((i for i, c in enumerate(history.commits) if c.sha == point.sha), None)


def _anchor_files(
    judge: _Judge, artefact: Artefact, point: int | None
) -> dict[Anchor, AnchorFiles]:
    """Each path anchor's files at the revalidation point and at HEAD, and those
    `friction.exclude` leaves out at HEAD (`AnchorFiles`).

    The point's files are listed from git objects, once, and only when the
    artefact has a path anchor; each state is matched under its own exclusions
    (`_Judge.matched_at`).
    """
    anchors = [anchor for anchor in anchors_of(artefact) if anchor.kind == "path"]
    if not anchors:
        return {}
    head = judge.head
    return {
        anchor: AnchorFiles(
            None if point is None else judge.matched_at(point, anchor.value),
            head.matching(anchor.value),
            head.left_out(anchor.value),
        )
        for anchor in anchors
    }


def _part_diffs(
    judge: _Judge, stale: Collection[Anchor | None], point: int | None
) -> dict[Anchor, tuple[str, ...]]:
    """For each stale anchor on a record's point, or on a document's section or its lead,
    what changed in what the part stands on from the revalidation point to HEAD, as a
    unified diff of its lines (`Standing.lines`): the part's diff alone, never the rest
    of the record or the document (COR-050 point 13)."""
    if point is None:
        return {}
    commit = judge.history.commits[point]
    diffs: dict[Anchor, tuple[str, ...]] = {}
    for anchor in stale:
        if anchor is None:
            continue
        if anchor.kind == "record" and split_anchor(anchor.value)[1] is not None:
            then = _point_standing(judge.standing_at(anchor, point))
            record = judge.head.record_path(anchor.value)
            aside = NOTHING_SET_ASIDE if record is None else judge.head.aside_of(record)
            now = judge.head.standing(anchor, record, aside)
        elif anchor.kind == "artefact" and judge.head.part_of(anchor.value).names_part:
            then = judge.part_standing_at(anchor, point)
            now = judge.head.part_of(anchor.value).standing
        else:
            continue
        if then == now:
            continue
        diffs[anchor] = tuple(
            difflib.unified_diff(
                [] if then is None else then.lines(),
                [] if now is None else now.lines(),
                fromfile=f"{anchor.value} at {commit.short}",
                tofile=f"{anchor.value} at HEAD",
                lineterm="",
            )
        )
    return diffs


def _point_standing(found: Standing | RecordContent | None) -> Standing | None:
    """What an anchor on a record's point stood on, as `_Judge.standing_at` reads it for
    any record anchor: a point's standing, never a whole record's content."""
    return found if isinstance(found, Standing) else None


def _traced(
    artefact: Artefact, judge: _Judge, findings: Sequence[RepositoryFinding]
) -> tuple[TracedFinding, ...]:
    """Each finding with the commits behind it (see `TracedFinding`)."""
    if artefact.owes_no_answer:  # only its declarations were checked: nothing lies behind them
        return tuple(TracedFinding(f, ()) for f in findings)
    history = judge.history
    points = judge.points(artefact).points  # the check's own walk, kept
    if points.unreachable is not None or points.revalidation is None:
        return tuple(TracedFinding(f, ()) for f in findings)
    point, own = points.revalidation, points.own_paths
    position = {commit.sha: index for index, commit in enumerate(history.commits)}
    reached = history.reached(points.revalidations)
    deferral_points = {anchor: at for anchor, at in points.deferrals if at is not None}
    let_in = judge.let_back_in(artefact, reached)
    traced: list[TracedFinding] = []
    for finding in findings:
        anchor = finding.anchor
        answering = points.revalidations if anchor is None else judge.answering(points, anchor)
        behind: set[int] = set()
        configured: set[int] = set()  # commits behind it through `friction.exclude`
        if finding.kind is RepositoryFindingKind.STALE and finding.origin is not None:
            came = position[finding.origin.sha]
            behind.add(came)
            if anchor is None and came == let_in:
                configured.add(came)
            elif anchor is not None:
                change = judge.change(anchor, answering, own)
                if change is not None:
                    behind.update(change.commits)
                for state in answering if anchor.kind == "path" else ():
                    exclusion = judge.exclusion(anchor, state, own)
                    after = history.ancestors(state)
                    configured.update(judge.flips(exclusion.moved.let_in, after, excluded=False))
                    if exclusion.asks:
                        configured.update(exclusion.left_by)
        elif finding.kind is RepositoryFindingKind.LEFT_OUT and anchor is not None:
            configured.update(judge.exclusion(anchor, point, own).left_by)
        elif (
            finding.kind is RepositoryFindingKind.DEAD_ANCHOR
            and anchor is not None
            and anchor.kind == "path"
        ):
            removed, excluding = _where_it_went(judge, anchor, own, point)
            behind.update(removed)
            configured.update(excluding)
        elif (
            finding.kind is RepositoryFindingKind.DEFERRED
            and anchor in deferral_points
            and judge.problem(anchor) is None
        ):
            postponed = history.ancestors(deferral_points[anchor])
            changed = _changes(judge, anchor, reached, own, point)
            behind.update(index for index in changed if index in postponed)
        behind |= configured
        readings = (
            [judge.readings(anchor, own, state) for state in answering]
            if behind and anchor is not None and anchor.kind not in ("record", "artefact")
            else []
        )
        touched = (
            _touched_by(
                judge, _paths_behind(judge, anchor, own, answering), behind, answering, readings
            )
            if behind
            else {}
        )
        if anchor is None and let_in in configured:
            touched.pop(let_in, None)  # a let-in changed the configuration, not the artefact
        for index in configured:
            # A commit that changed the exclusions over the anchor's files touched none of
            # them: the configuration file is the change it made.
            touched.setdefault(index, set()).add(_CONFIG)
        commits = tuple(
            CommitBehind(history.commits[index], tuple(sorted(touched.get(index, ()))))
            for index in sorted(behind, reverse=True)
        )
        traced.append(TracedFinding(finding, commits))
    return tuple(traced)


def _paths_behind(
    judge: _Judge, anchor: Anchor | None, own: frozenset[str], states: Sequence[int]
) -> frozenset[str]:
    """Every path whose change a finding on `anchor` reads (`CommitBehind`), measured
    from the answering `states`.

    A path anchor's paths are the check's own at each state
    (`_Judge.matching_paths`, and the files an exclusion change since it left
    out, let in or found gone, less `own`); a record or artefact anchor's the
    names of the file it names; a registered kind's the names of each file its
    resolver answers, less `own`; a move's (no anchor) the artefact's own names.
    """
    if anchor is None:
        return own
    if anchor.kind == "path":
        paths: set[str] = set()
        for state in states:
            moved = judge.exclusion_change(anchor, state)
            paths.update(judge.matching_paths(anchor.value, state))
            paths.update(moved.left_out + moved.let_in + moved.gone)
        return frozenset(paths) - own
    if anchor.kind == "artefact":
        target = judge.head.part_of(anchor.value).target  # a section or the lead: its file
        return frozenset() if target is None else _names(judge.history, target.path)
    names = frozenset[str]().union(
        *(_names(judge.history, rel) for rel in judge.files_of(anchor, own))
    )
    return names if anchor.kind == "record" else names - own


def _names(history: History, path: str) -> frozenset[str]:
    """Every name the file now at `path` had in `history`, renames followed."""
    names = {path}
    for version in history.versions(path):
        names.add(version.path)
        names.update(source for source in version.sources if source is not None)
    return frozenset(names)


def _touched_by(
    judge: _Judge,
    paths: frozenset[str],
    commits: set[int],
    states: Sequence[int],
    readings: Sequence[Mapping[str, bool]] = (),
) -> dict[int, set[str]]:
    """Of `paths`, those each of `commits` touched, by commit — one pass over their history
    — and, for a merge, each it took whole from one side as a change measured from one of
    the answering `states` (`_Judge.taken`), which git's combined diff does not list: never
    one it merged as it merges any file, whose side's commits carry the change. With
    `readings` — for a path anchor or an anchor of a registered kind, whether each path
    is read by its content against each state (`_Judge.readings`) — a file read by its
    content against every state is left out where the commit wrote only its containers
    (`_Judge.wrote`)."""
    history = judge.history
    touched: dict[int, set[str]] = {}
    for rel in paths:
        for index in history.touched(rel):
            if index in commits and (
                not readings or any(judge.wrote(index, rel, r.get(rel, False)) for r in readings)
            ):
                touched.setdefault(index, set()).add(rel)
    for index in commits:
        for state in states:
            taken = judge.taken.get((index, state), set()) & paths
            if taken:
                touched.setdefault(index, set()).update(taken)
    return touched


def _where_it_went(
    judge: _Judge, anchor: Anchor, own: frozenset[str], point: int
) -> tuple[set[int], set[int]]:
    """Where a dead path anchor's files went: for each path it matched in history, the
    artefact's own names left out, the last commit that touched it — its removal, or its
    rename away — wherever that lies against the revalidation point; and, apart, each
    commit since the point that changed `friction.exclude` to leave its files out."""
    removed = {
        judge.history.touched(rel)[0] for rel in judge.matching_paths(anchor.value, point) - own
    }
    left_out = judge.left_out_since(anchor, point, own).left_out
    return removed, judge.flips(left_out, judge.history.ancestors(point), excluded=True)


def _changes(
    judge: _Judge, anchor: Anchor, covered: frozenset[int], own: frozenset[str], point: int
) -> set[int]:
    """Every commit outside `covered` that touched a live anchor's target — what a
    deferral postpones, listed behind a deferred finding (COR-050 point 4).

    A path or a record: `_Judge.touching`. An artefact: each commit at which
    the target's content differs from its content at every parent of the
    commit (`changed`); for an anchor on a document's section or its lead, at
    which what the part stands on differs so (`_Judge.part_in`).
    """
    if anchor.kind == "artefact":
        found = judge.head.part_of(anchor.value)
        target = found.target
        if target is None:
            return set()
        if found.part is not None:
            part_in = judge.part_in(target, found.part)
            return {
                version.index
                for version in judge.history.versions(target.path)
                if version.index not in covered
                and all(
                    part_in(source or version.path, None if source is None else before)
                    != part_in(version.path, version.entry.after)
                    for before, source in version.parents()
                )
            }
        walker = judge.walker
        return {
            version.index
            for version in judge.history.versions(target.path)
            if version.index not in covered
            and changed(
                _content_of,
                walker.same_at(version, target),
                walker.same_in_parents(version, target),
            )
        }
    return judge.touching(anchor, covered, own, point)


def _content_of(artefact: Artefact | None) -> tuple[str, dict[str, Any]] | None:
    return None if artefact is None else content(artefact)


def _driving(
    asks: Mapping[int, frozenset[Anchor]], anchors: Sequence[Anchor]
) -> tuple[Anchor, ...]:
    """The anchors the second bar names of an artefact over it (ADR-080 point 3), in the
    order it names them: those that asked it, in order of their share of its `asks`, the
    largest first and a tie in the order `anchors` declares them, until the asks in which
    only named anchors asked are more than `OVER_BROAD_CLEARED` of the asks. Narrowing the
    named anchors together then brings the count to half or below, which narrowing the
    first of two anchors that always ask together would not. Where each ask comes from a
    commit that touched several anchors, it can name anchors with a share of one, and it
    does not always name the fewest anchors that would do."""
    shares = {anchor: sum(anchor in asked for asked in asks.values()) for anchor in anchors}
    named: list[Anchor] = []
    for anchor in sorted(
        (anchor for anchor in anchors if shares[anchor]), key=shares.__getitem__, reverse=True
    ):
        held = frozenset(named)
        cleared = sum(asked <= held for asked in asks.values())
        if cleared > len(asks) * OVER_BROAD_CLEARED:
            break
        named.append(anchor)
    return tuple(named)


#: What an over-broad anchor on a whole record, or its file, says to anchor instead.
_POINTS = "anchor only the points of the record the artefact rests on"


def _narrower_part(part: AnchoredPart) -> str | None:
    """What an over-broad artefact anchor's finding says to anchor instead, where the
    document it names holds a narrower part (COR-050 point 2): a whole document, its
    sections or its lead; a section, its sub-sections. `None` for a lead, a section that
    holds none, a document with no section, or a collection entry, cited whole."""
    target = part.target
    if target is None or target.kind is not ArtefactKind.DOCUMENT:
        return None
    body = Body.read(target.body)
    named = [heading for heading in body.headings if heading_slug(heading.title)]
    if part.part is None:
        lead = body.lead()
        if any(heading.start >= lead.end for heading in named):
            return "anchor only the sections of it, or its lead, that the artefact rests on"
        return None
    extent = part.extent
    if extent is None or extent.heading is None:
        return None
    level = extent.heading.level
    if any(extent.start < h.start < extent.end and h.level > level for h in named):
        return "anchor only the sub-sections of it the artefact rests on"
    return None


# --- output --------------------------------------------------------------------------

_Item = TypeVar("_Item")


def over_broad_runs(
    items: Iterable[_Item], finding_of: Callable[[_Item], RepositoryFinding]
) -> Iterator[list[_Item]]:
    """`items`, each holding a finding, in report order, in runs that the human views show
    as one finding each: the second bar's findings on one artefact together, every other
    finding alone (ADR-080 point 3). The JSON documents list them one by one."""
    run: list[_Item] = []
    for item in items:
        found = finding_of(item)
        if run and found.asked:
            last = finding_of(run[-1])
            if last.asked and last.location == found.location:
                run.append(item)
                continue
        if run:
            yield run
        run = [item]
    if run:
        yield run


def asked_lines(named: Sequence[RepositoryFinding]) -> tuple[str, list[str]]:
    """The second bar's findings on one artefact as the one finding the human views show
    (ADR-080 point 3): its message, then the lines under it, each anchor `named` with its
    share, the largest first, and the narrower anchor beside it where one exists. The
    advice for the artefact as a whole, `ASKED_ADVICE`, is the view's to add, as its last
    line or as what clears the finding."""
    counted = [finding.over_broad for finding in named if finding.over_broad is not None]
    first = counted[0]
    message = (
        f"the artefact was asked in {first.asks} of {first.window}, more than "
        f"{OVER_BROAD_UNCHANGED_ASKS}, for a revalidation that left it as it was; the anchors "
        f"behind most of those asks, by their share of them, the largest first:"
    )
    cells = [_anchor_cell(finding) for finding in named]
    width = max(len(cell) for cell in cells)
    share_width = max(len(str(found.share)) for found in counted)
    rows = [
        f"{cell:{width}}  {found.share:>{share_width}}"
        + (f"  {found.narrower}" if found.narrower else "")
        for cell, found in zip(cells, counted, strict=True)
    ]
    return message, rows


#: The version of the document `render_json` returns. It rises only when one of the
#: document's own keys, or a value of one of its sets, goes, a break the changeset
#: declares at `major`; never for a key or a value added. No key or value comes to
#: mean anything else, in place or by coming back (ADR-097 points 4 and 5). A
#: document without it comes from a backbone that predates it: version 1.
REPOSITORY_SCHEMA_VERSION = 1


def render_json(result: RepositoryCheck) -> str:
    """The stable machine-readable document, in the change check's style (COR-050 Implications)."""
    document = {
        "schema_version": REPOSITORY_SCHEMA_VERSION,
        "check": "repository",
        "mode": result.mode,
        "dormant": result.dormant,
        "failed": result.failed,
        "head": (
            None
            if result.head is None
            else {"commit": result.head.commit, "uncommitted_paths": result.head.uncommitted}
        ),
        "history": None if result.shallow is None else {"shallow": result.shallow},
        "counts": {
            "places": result.places,
            "artefacts": result.artefacts,
            "carrying": result.carrying,
            "checked": len(result.artefact_reports),
            "excluded": result.excluded,
            "surface": result.surface,
            **{kind.value: result.count(kind) for kind in RepositoryFindingKind},
        },
        "states": {state.value: result.state_count(state) for state in ArtefactState},
        "artefacts": [report.as_json() for report in result.artefact_reports],
        "findings": [finding.as_json() for finding in result.findings],
        "measures": {
            "unanchored": list(result.unanchored),
            "accepted_unanchored": [entry.as_json() for entry in result.accepted_unanchored],
            "uncovered_surface": list(result.uncovered),
        },
        "answers": {
            "folder": answer_files.FOLDER,
            "files": result.answer_files,
            "prunable": None if result.prunable is None else list(result.prunable),
        },
        "selection": None if result.selection is None else result.selection.as_json(),
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


_LEGEND: dict[RepositoryFindingKind, str] = {
    RepositoryFindingKind.STALE: (
        "an anchor differs from what it stood on at the revalidation point, or the artefact "
        "moved or was let back in, with no answer"
    ),
    RepositoryFindingKind.DEFERRED: "friction deliberately postponed, since its deferral point",
    RepositoryFindingKind.LEFT_OUT: (
        "`friction.exclude` took files from an anchor, none changed since the point: owes nothing"
    ),
    RepositoryFindingKind.DEAD_ANCHOR: "an anchor resolving to nothing",
    RepositoryFindingKind.UNRESOLVED_KIND: (
        "an anchor of a kind nothing installed resolves: its artefact is not judged"
    ),
    RepositoryFindingKind.NO_ANSWER: (
        "a resolver gave no answer for an anchor: its artefact is not judged — run again"
    ),
    RepositoryFindingKind.OVER_BROAD: (
        f"an anchor that flagged its artefact in more than {OVER_BROAD_SHARE:.0%} of the last "
        f"{OVER_BROAD_WINDOW} commits on the first-parent line; or, of an artefact asked in "
        f"more than {OVER_BROAD_UNCHANGED_ASKS} of them for a revalidation that left it as it "
        f"was, the anchors behind most of those asks, in one finding for the artefact"
    ),
    RepositoryFindingKind.SHARED_ID: (
        "an anchor on an id two artefacts share, read as naming the first: reported only"
    ),
    RepositoryFindingKind.WHOLE_AND_PARTS: (
        "an anchor on a record or document whole beside anchors on its parts, which ask nothing "
        "it does not: reported only, nothing owed"
    ),
    RepositoryFindingKind.UNREACHABLE: "a point beyond this clone's history",
    RepositoryFindingKind.ANSWERED_APART: (
        "two revalidations made apart, neither reading the other: debt until the next "
        "revalidation reads both, never stale"
    ),
    RepositoryFindingKind.UNREADABLE: (
        "front matter, or a revalidation point's `friction.exclude`, the check cannot read"
    ),
}


def render_human(result: RepositoryCheck, *, now: datetime | None = None) -> str:
    """The read view: header, findings grouped by artefact upstream first, measures, legend."""
    now = datetime.now(UTC) if now is None else now
    title = cli_render.style("title", "Friction whole-repository check")
    if result.dormant:
        return "\n".join([f"{title} — dormant", "", *_dormant_lines(result)]) + "\n"

    lines = [
        f"{title} — {_summary(result) or 'nothing stale or deferred'}"
        + cli_render.style("muted", "   (reports only; the blocks: pkit validate)"),
        "",
        *_header_lines(result),
        "",
        cli_render.style("heading", "FINDINGS")
        + cli_render.style("muted", " — upstream first along the anchors between artefacts"),
    ]
    rows = [f for f in result.findings if f.location is not None and f.artefact is not None]
    unreadable = [f for f in result.findings if f.kind is RepositoryFindingKind.UNREADABLE]
    if not rows and not unreadable:
        lines.append("  nothing to report")
    runs = list(over_broad_runs(rows, _itself))
    kind_width = max((len(f.kind.value) for f in rows + unreadable), default=0)
    anchor_width = max((len(_run_cell(run)) for run in runs), default=0)
    points: dict[str | None, ArtefactReport] = {r.location: r for r in result.artefact_reports}
    current: str | None = None
    for run in runs:
        finding = run[0]
        if finding.location != current:
            current = finding.location
            lines.append(f"  {current}{_point_note(points.get(current))}")
        cells = f"{finding.kind.value:{kind_width}}  {_run_cell(run):{anchor_width}}"
        if finding.asked:
            message, under = asked_lines(run)
            lines.append(f"    {cells}  {message}")
            lines.extend(f"      {line}" for line in [*under, ASKED_ADVICE])
            continue
        message = finding.message
        if finding.kind is RepositoryFindingKind.DEFERRED and finding.origin is not None:
            message += f", {_age(now, finding.origin.date)}"
        lines.append(f"    {cells}  {message}".rstrip())
    for finding in unreadable:
        lines.append(f"  {finding.location}")
        lines.append(f"    {finding.kind.value:{kind_width}}  {finding.message}")

    lines.extend(["", *_measure_lines(result)])
    lines.extend(["", _result_line(result)])
    shown = [kind for kind in _LEGEND if result.count(kind)]
    if shown:
        width = max(len(kind.value) for kind in shown)
        lines.extend(["", cli_render.style("heading", "Legend")])
        lines.extend(f"  {kind.value:{width}}  {_LEGEND[kind]}" for kind in shown)
    lines.extend(
        [
            "",
            cli_render.style("heading", "Commands"),
            "  pkit friction check --all --json   the same report, machine-readable",
            "  pkit friction check                the change check: working tree against base",
            "  pkit validate                      the blocks, deferrals and cycles themselves",
        ]
    )
    return "\n".join(lines) + "\n"


def _anchor_cell(finding: RepositoryFinding) -> str:
    return "—" if finding.anchor is None else f"{finding.anchor.kind} {finding.anchor.value}"


def _run_cell(run: Sequence[RepositoryFinding]) -> str:
    """The anchor cell of a run's one finding: none for the second bar's, which is the
    artefact's and names its anchors under it."""
    return "—" if run[0].asked else _anchor_cell(run[0])


def _itself(finding: RepositoryFinding) -> RepositoryFinding:
    return finding


def _shown(result: RepositoryCheck, kind: RepositoryFindingKind) -> int:
    """How many findings of `kind` the human view shows: the second bar's on one artefact
    count once (`over_broad_runs`)."""
    return sum(1 for _ in over_broad_runs((f for f in result.findings if f.kind is kind), _itself))


def _point_note(report: ArtefactReport | None) -> str:
    if report is None or report.revalidation_point is None:
        return ""
    point = report.revalidation_point
    cut = "; the clone is cut before it" if report.cut else ""
    return cli_render.style("muted", f"   (revalidation point {point.short}, {point.day}{cut})")


def _age(now: datetime, then: datetime) -> str:
    days = (now.astimezone(UTC) - then.astimezone(UTC)).days
    if days <= 0:
        return "today"
    return f"{counted(days, 'day', 'days')} ago"


def _header_lines(result: RepositoryCheck) -> list[str]:
    lines: list[str] = []
    if result.head is not None:
        lines.append(f"  Head: {result.head.commit[:SHORT]}")
        if result.head.uncommitted:
            lines.append(
                f"  ⚠ {counted(result.head.uncommitted, 'uncommitted path', 'uncommitted paths')} "
                f"not read: the check reads HEAD and its history — commit first to include them"
            )
    if result.shallow:
        lines.append(
            "  History: shallow clone — a value the clone's first commit already carries is "
            "unreachable, never guessed; one first carried inside the clone is read as first "
            "carried there, and its artefact says the clone was cut"
        )
    else:
        lines.append("  History: full")
    if result.selection is not None:
        named = result.selection.named
        line = f"  Judged: only the {counted(len(named), 'artefact', 'artefacts')} named"
        if result.selection.absent:
            line += f"; HEAD holds none at {', '.join(result.selection.absent)}"
        lines.append(line)
    lines.append(
        f"  Mode: {result.mode}"
        + cli_render.style("muted", "   (reports only: the whole-repository check never fails)")
    )
    lines.extend(_mode_warning(result))
    return lines


def _dormant_lines(result: RepositoryCheck) -> list[str]:
    return ["  no places declared; dormant.", *_mode_warning(result)]


def _mode_warning(result: RepositoryCheck) -> list[str]:
    if result.mode_as_written is None or result.mode_as_written == result.mode:
        return []
    return [
        f"  ⚠ friction.mode {result.mode_as_written!r} is not a mode; read as {result.mode} "
        f"— `pkit validate` fails on it"
    ]


def _measure_lines(result: RepositoryCheck) -> list[str]:
    lines = [
        cli_render.style("heading", "MEASURES")
        + cli_render.style("muted", " — reported, never failed (COR-050 point 8)")
    ]
    measured = result.artefacts - result.excluded
    unanchored = f"  Unanchored artefacts: {len(result.unanchored)} of {measured} in the places"
    accepted = result.accepted_unanchored
    notes: list[str] = []
    if accepted:
        notes.append(f"{len(accepted)} accepted with a reason, listed apart")
    if result.excluded:
        notes.append(
            f"excluded paths left out: {counted(result.excluded, 'artefact', 'artefacts')}"
        )
    if notes:
        unanchored += f" ({'; '.join(notes)})"
    lines.append(unanchored)
    lines.extend(f"    {location}" for location in result.unanchored)
    if accepted:
        lines.append(f"  Accepted unanchored: {len(accepted)}, not counted — each with its reason")
        width = max(len(entry.location) for entry in accepted)
        lines.extend(f"    {entry.location:{width}}  {entry.reason}" for entry in accepted)
    if result.surface:
        surface = f"{len(result.uncovered)} of {result.surface} paths in the declared surface"
    else:
        surface = "no surface declared"
    lines.append(f"  Uncovered surface: {surface}")
    lines.extend(f"    {rel}" for rel in result.uncovered)
    if result.answer_files and result.prunable is None:
        lines.append(
            f"  Answer files: {result.answer_files} in {answer_files.FOLDER}/; which a prune "
            f"would remove is not read when only some artefacts are judged"
        )
    elif result.answer_files:
        lines.append(
            f"  Answer files: {result.answer_files} in {answer_files.FOLDER}/, "
            f"{len(result.prunable or ())} with no live answer, which a prune would remove "
            f"(`pkit friction prune`)"
        )
    return lines


def _summary(result: RepositoryCheck) -> str:
    parts = [
        (RepositoryFindingKind.STALE, "stale", "stale"),
        (RepositoryFindingKind.DEFERRED, "deferred", "deferred"),
        (RepositoryFindingKind.LEFT_OUT, "left-out anchor", "left-out anchors"),
        (RepositoryFindingKind.DEAD_ANCHOR, "dead anchor", "dead anchors"),
        (RepositoryFindingKind.UNRESOLVED_KIND, "unresolved kind", "unresolved kinds"),
        (RepositoryFindingKind.NO_ANSWER, "missing answer", "missing answers"),
        (RepositoryFindingKind.OVER_BROAD, "over-broad", "over-broad"),
        (RepositoryFindingKind.SHARED_ID, "anchor on a shared id", "anchors on a shared id"),
        (
            RepositoryFindingKind.WHOLE_AND_PARTS,
            "whole anchor beside its parts",
            "whole anchors beside their parts",
        ),
        (RepositoryFindingKind.UNREACHABLE, "unreachable", "unreachable"),
        (RepositoryFindingKind.ANSWERED_APART, "answered apart", "answered apart"),
    ]
    return ", ".join(
        counted(_shown(result, kind), one, many) for kind, one, many in parts if result.count(kind)
    )


def _result_line(result: RepositoryCheck) -> str:
    states = ", ".join(
        f"{result.state_count(state)} {state.value}"
        for state in ArtefactState
        if result.state_count(state)
    )
    checked = counted(len(result.artefact_reports), "artefact", "artefacts")
    detail = f"{checked} checked" + (f": {states}" if states else "")
    return cli_render.style("strong", "Result: reported") + f"   ({detail})"


__all__ = [
    "ASKED_ADVICE",
    "LET_BACK_IN",
    "OVER_BROAD_CLEARED",
    "OVER_BROAD_SHARE",
    "OVER_BROAD_UNCHANGED_ASKS",
    "OVER_BROAD_WINDOW",
    "REPOSITORY_SCHEMA_VERSION",
    "UNRESOLVED_KINDS",
    "AcceptedUnanchored",
    "AnchorFiles",
    "ArtefactCheck",
    "ArtefactReport",
    "ArtefactState",
    "BlobReader",
    "Commit",
    "CommitBehind",
    "History",
    "MergeEntry",
    "OverBroad",
    "OverBroadBar",
    "RepositoryCheck",
    "RepositoryFinding",
    "RepositoryFindingKind",
    "TracedFinding",
    "Version",
    "asked_lines",
    "over_broad_runs",
    "read_history",
    "render_human",
    "render_json",
    "run_artefact_check",
    "run_repository_check",
]
