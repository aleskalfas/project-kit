"""The friction change check: `pkit friction check` (COR-050 points 5, 6, 7, 11, 12).

Every artefact with an anchor that changed in a pull request must carry one
of three answers in the same pull request (COR-050 point 5): **updated** (its
content changed and its `at` changed to a new value), **unchanged** (only
`at` changed to a new value, with `outcome: unchanged` and an
`unchanged-because` that changed too), or **deferred** (a deferral for that
anchor, by kind and value, was introduced). An artefact new in the diff
counts as revalidated, whatever `at` it carries. A change to the artefact's
own anchor list, or a move, needs a revalidation as well. Anything else is
*friction*. The check reads the artefacts, never a pull-request description,
so it works for any tool and locally before a commit.

**An `at` written back** (points 3 and 6; `_Behind`). Where the change's live
revalidations carry a value the base's do not, the check asks whether it is new:
the walk `check --all` makes (`friction_history`) over the one log from the
base, across the artefact's block in history and the answer files that named it
(COR-062 point 6). A value the artefact's answers carried before — the revert
of a revalidation — answers nothing and is no bump: the artefact is judged
against that value's revalidation points instead of the base, asked about an
anchor only where it differs, as a whole, from what it stood on at every one of
them (`changed_since`, the rule `check --all` judges by), and only a deferral
that covers the anchor answers it. No live revalidation at all writes back the
block's own marker, judged against the commit that first introduced the block.
Likewise a deferral the change introduces on an anchor it asks about keeps the
point of one it replaces or puts back — the same anchor and reason — and covers
the anchor only as it stood there, and nothing once a revalidation point
reaches it (point 4; `_judge`'s `covers`). An artefact whose history starts
again at a move the change makes carries nothing written back. In a shallow
clone a value first carried inside the clone is read as first carried there,
one already carried at the cut answers nothing, and each artefact read to the
cut is named (`history.cut`).

**Reading the repository — from git alone, never checking anything out.**

- *Head* is the working tree as git sees it: tracked files plus untracked
  ones git does not ignore (`WorkingTree`) — the one listing validation reads
  too (`working_tree`, ADR-057 point 2), so both find the same artefacts in
  the same working tree. *The base* is the merge-base of the base reference
  — the one named, else `$PKIT_CHECK_BASE`, else the default branch, as
  `default_branch` resolves it for every reader (COR-054) — and HEAD, read
  from git objects (`CommitTree`: `git ls-tree`, then `git cat-file
  --batch`, the batch form of `git show <rev>:<path>`).
- *The diff* is `git diff -M --name-status <merge-base>` against the working
  tree, plus untracked files as added — so uncommitted work is part of it, and
  the result says how many paths that was.
- Both sides are discovered through `friction_discovery`'s repository-tree
  seam, each with its own settings, so a place added or removed in the diff
  counts: an artefact appearing in the places is new, one leaving them is
  removed and turns its dependants' anchors dead (COR-050 point 6).
- *A head named* (`--head`, `named_head`) is that commit, read from git
  objects as the base is: the merge-base is taken against it, the diff runs
  between the two commits, and the working tree is not read. Its anchor
  kinds are the ones it registers, as the base's are the base's. A resolver
  is a command run in the working tree, never read from a commit, so one runs
  only where the working tree is that commit, and the check refuses anywhere
  else (`_NamedHeadKinds`). So a run away from the commit named starts nothing
  that commit holds, and `--json` beside `--own-head` gives the refusal as a
  document (`render_refusal_json`). What discovery reads from the working tree
  whichever state it walks — which files are synced copies, where a link
  leads — stays the running checkout's.
- *The change's own head* (`own_head`; COR-062 point 4, ADR-068 point 6) is
  the tree each answer the change adds had to read: the commit `--own-head`
  names beside `--head`, else a head named with `--head`, else the commit
  `$PKIT_CHECK_HEAD` names, else HEAD, read as the working tree. The flag and
  the variable each name the commit checked or a parent of it, anything else
  refused. A host that checks out its merge of the change with its base names
  the change's head there, and a reader of that merge from git objects names
  it beside `--head`, so an answer landed on the base in parallel never fails it.

**Answers read from answer files** (COR-062; `_ChangeAnswers`,
`_FileReading`). At head an artefact's answers are read from the answer files
alone (point 1). The base is history, so an artefact whose block holds answers
there is read from its block, as the base was read when it was made
(`answer_files.StateAnswers`). The change's answers are the live ones
at head in the answer files its diff adds, a file put back — its path and
content held in the base's history — writing none, and an answer moved word
for word out of the base's block (`answer_files.moved`) listed apart, asking
nothing. The change's answers answer as COR-050 point 5 says, against the base's
live answers: an `unchanged-because` must differ from that of each
revalidation it read, a deferral replacing one it read keeps that one's
point, a revisit entry answers where its reason differs from each entry it
replaces, and a value new or written back is judged across both homes'
history behind the base (`_Behind`). Where the change removes a file whose
answer is live, the answer it brings back is judged against its points
(COR-062 point 8). It also finds, failing in enforcing mode (COR-062 point
10): a rewrite of an answer file the base holds; a prune mixed with answers;
an answer the change adds, live at its own head, whose `read` leaves out a
file there answering its artefact — naming `$PKIT_CHECK_HEAD` where it is
unset and HEAD is a merge; and a deferral or revisit entry on what its
artefact does not hold. It reports, failing nothing, an entry whose location
holds no artefact, and each live revalidation on the base's tip that the
change's answer on an artefact did not read (`answered-apart`, point 7). It
flags each revalidation that replaces two answered apart. A head whose answers
have not moved — no answer file, and an artefact's block holding answers — is
refused, the move named once (point 11).

**When an anchor changed** (point 5) — between the base and head, two states,
so an edit undone within the change is none: a *path* anchor when a changed
path matches it that both sides leave in — each side read under its own
`friction.exclude` (point 7) — the artefact's own file ignored, and a
Markdown file a place holds at either side compared by its content and mode
(`file_changed`, `friction_discovery.placed_content`), so a write to its
containers alone, a revalidation say, is none; an anchor of a registered
kind reads the files its resolver names the same way; a *record*
anchor when the record's **content** differs between the two sides — its
body compared textually and its own fields compared parsed, never the
methodology's container, read by discovery's one reading
(`friction_discovery.record_content`) whether or not a place holds the
record, and its whole file where its front matter does not parse to a
mapping — followed across a rename; one on a record's point (`COR-058#4`)
only when what the point stands on differs between the two sides — its
section, the record's status, supersession and title fields, its preamble
and Summary, and the Decision's text outside every point and stub, read
through `record_points`; a point missing at a side, or retired there, stands
on nothing (`record_changed`); an
*artefact* anchor when the target's **content** changed — its body compared
textually and its own fields compared parsed, never the methodology's
container — and one on a document's section or its lead
(`docs/guide.md#installing`, `docs/guide.md#`) only when what the part stands
on differs: its text and the document's own fields, read through
`artefact_parts` (`part_changed`). The cascade follows: a dependant sees a
change only where what it anchors changed, so an `unchanged` revalidation
stops it.

**When `friction.exclude` changed over a path anchor** (point 7;
`exclusion_change`): a narrowing — a file it stands on at head that the base
left out — is always its question; a widening — a file it stood on at the
base that head holds and leaves out — only where the diff changes such a
file too, and is otherwise reported (`left-out`), never owed. A file the
diff removes is a change, never left out. Both are named in one question
with any other change to the anchor. Exclusions cover paths: a record or
artefact anchor is untouched by them. An artefact under an excluded path at
head owes no answer, but what it declares is checked and a change of its
`at` is judged; one the diff lets back in revalidates in the same change, as
a moved one does. A base whose exclusions do not read is read under head's,
and reported.

**A link that asks for a revisit of its targets** (point 16; `_triggers`,
`_revisit_findings`). A capability place may declare links of the artefacts
it holds (`RevisitLink`, read at head from every capability place matching
the source's file, `Discovery.links`): an own field listing the targets by
anchor value, or own fields listing the anchors that stay out, every other
anchor then a target, and trigger fields. A link is triggered where a trigger field
differs, parsed, between a source and its base counterpart — never for a new
source, nor one under an excluded path at head. Each target it lists at both
sides that resolves at head is `revisited` where it changed between the base
and head, by the rule above, or where a revisit entry the change wrote on
the source gives it a new reason (`_FileReading.revisits`); otherwise it is
`unrevisited`, which enforcing mode fails on. The comparison is with the
base, whatever the source's `at` says.

**What it reports** (points 7, 11, 12): friction; answers; a bump with
nothing behind it (`at` changed, but no answer stands); dead anchors *of the
pull request* (resolving to nothing at head, and either added in the diff or
with a target the diff removed, moved or excluded — dead anchors that were
already dead are the whole-repository check's), an anchor on a record's point
among them when the record holds no point with its id or writes its points as
a list, and an ambiguous one, whose id two points share (COR-050 point 7); an
anchor on a section no heading's slug names — a renamed heading's among them,
the diff's — and an ambiguous or refused part anchor, the diff's when it added
the anchor, gave a second heading the slug, or made what it names a record, a
collection file or a collection entry (point 12); an
anchor kind no installed component resolves, separately, where the diff added
the anchor or took the kind's resolver away; an anchor whose resolver gave no
answer; a widening
that asks nothing; an outdated base; front matter that does not parse; and,
reported only, an artefact anchor on an id two artefacts share, read as naming
the first in walk order, where the diff added the anchor, gave a second
artefact the id, or changed which of them the anchor stands on (`shared-id`,
point 7; `_made_shared`).
Findings run upstream first along the anchors between artefacts (truth-chain
order): artefact anchors, and record anchors on a record whose file is an
artefact, read from the one edge set the cycle check reads too
(`upstream_artefacts`).

**What it lists** (COR-050 point 3 and Implications): every answer the change
wrote — each revalidation, deferral, reason for having no anchors and revisit
entry, word for word, and each target it revisited by changing it — read from
the change's own answer files against each head artefact's base counterpart
(`_written_file_answers`), with whether the diff asked for it and whether the
check accepts it (`AnswerStatus`) — `written-back` where it puts
back an `at`, or a deferral that covers nothing, the artefact carried before;
every deferral put back is flagged `put_back`, whether it covers or not. It
is the list the person authorising a merge is shown: derived from the
answer files, never composed. Each answer names the file it is in.

**What it lists of marks** (point 1; COR-067 point 1; `_listed_marks`): the
marks the reviewer of marks works from, failing nothing. Of each artefact that
counts for marks at both the base and head — in a place and under no excluded
path — each mark the change adds, removes or changes, a mark changing where it
names another set of anchors under its point; a change to what those anchors
stand on changes no mark. Each mark of an artefact that counts for marks at
head alone, as added, and of one that counts at the base alone, as removed, so
an artefact brings all its marks where the change adds it, moves it into a
place or lets it back in. An artefact the change moves while it counts at both
is the one artefact the pairing follows. And the other marks of each artefact
that counts at head and that the change asks an answer of, or whose content it
changes, as unchanged. Each mark at head carries the one judgement's reasons it
fails, where it does (`friction_marks`).

**What it lists of the deferrals the change drops** (COR-085 point 2;
`friction_dropped`): each that is live at the base and whose words no live deferral of
its anchor holds at head, with how it went, for the reviewer of the change's answers. It
is told from the two states, and fails nothing.

**Modes** (point 12): `warning` reports and exits 0; `enforcing` exits 1 on
friction, dead anchors, unresolved kinds, a resolver's missing answer, bumps,
targets not revisited and answer files written against COR-062
(`FAILING_KINDS`). An outdated base never fails. Dormant — counts only,
exit 0 — when no place is declared or nothing in the places carries the
container (point 15).

**Resolver limits** (point 2; ADR-057). The anchor kinds capabilities register
(`friction.kinds` in their package metadata) are looked up in
`registered_anchor_kinds`, where a resolver command that does not declare the
query contract — bounded, deterministic, read-only, needing no network — is
refused (`refuse_resolver_without_query_contract`), as is a kind two
capabilities register. A resolver that may run is run once per anchor value
under the query policy (`AnchorKinds`), and answers the files of the working
tree the anchor stands on; the anchor changed in the diff when the diff changed
the content of one of them. A resolver is asked about the head alone, so what
an anchor stood on at the base is not known, and the check fails what it can
lay at the pull request (point 12; `_anchor_problem`): an anchor the diff
added that resolves to nothing or whose kind nothing resolves, and an anchor
the diff kept whose kind the diff left without a resolver that may run — the
base's registrations are read from the base commit. A resolver that gives no
answer fails closed, whoever added the anchor (`no-answer`): the check could
not do its work, and a second run may clear it. An anchor the diff kept whose
resolver names no file is reported, never failed (`dead-unattributed`):
whether the diff removed what it denoted cannot be told, and the
whole-repository check reports it as dead either way. Not a boundary: the
declaration is trusted, not enforced (COR-050 point 2) — no layer of this
distribution holds a single command to "no network" (ADR-057 point 4).

The check writes nothing (point 13).
"""

from __future__ import annotations

import contextlib
import copy
import functools
import heapq
import json
import os
import re
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from enum import Enum
from fnmatch import fnmatchcase
from functools import cached_property
from pathlib import Path, PurePosixPath
from typing import Any, NamedTuple, Self

from project_kit import answer_files, cli_render, default_branch, refs
from project_kit.answer_files import (
    BLOCK_HOME,
    FILES_HOME,
    AnswerHistory,
    Answers,
    ChangedFiles,
    Deferment,
    Entry,
    HistoryNames,
    Liveness,
    LiveRevalidation,
    Moved,
    ParsedFiles,
    Starts,
    StateAnswers,
    WorkingNames,
    block_answers,
    block_holds_answers,
    changed_files,
    commit_files,
    head_locations,
    is_answer_file,
    liveness,
    location_of,
    moved,
    path_of,
    working_tree_files,
)
from project_kit.artefact_parts import AnchoredPart, PartState, anchored_part, whole_target
from project_kit.backbone_schemas import CONTAINER_KEY
from project_kit.deferral_reasons import as_it_was
from project_kit.friction_discovery import (
    CORE_ANCHOR_KINDS,
    NOTHING_SET_ASIDE,
    Anchor,
    AnchorKinds,
    AnchorResolution,
    Artefact,
    ArtefactKind,
    Discovery,
    FrictionSettings,
    PathIndex,
    RecordContent,
    RepositoryTree,
    ResolverCommand,
    Revisit,
    RevisitLink,
    SetAside,
    content,
    discover_artefacts,
    fields_named,
    link_targets,
    own_field,
    parsed_at,
    pattern_matcher,
    placed_content,
    record_content,
    refuse_resolver_without_query_contract,  # noqa: F401 — re-exported: the check's public surface
    registered_anchor_kinds,
    standing_aside,
    unresolved_kind_reason,
)
from project_kit.friction_dropped import (
    DROPPED_QUESTION,
    Across,
    DroppedDeferral,
    dropped_deferrals,
    dropped_lines,
)
from project_kit.friction_git import (
    SHORT,
    BlobReader,
    CommitTree,
    DiffEntry,
    FrictionCheckError,
    commit_of,
    parse_name_status,
    run_git,
)
from project_kit.friction_history import (
    BLOCK,
    Carried,
    Commit,
    Walker,
    changed_since,
    read_history,
    shallow_commits,
)
from project_kit.friction_marks import counts_for_marks, judge_marks
from project_kit.project_config import project_config_path
from project_kit.record_points import (
    AnchoredPoint,
    PointState,
    RecordPoints,
    Standing,
    read_points_bytes,
    split_anchor,
    successors_phrase,
)
from project_kit.working_tree import (
    WorkingTree,  # re-exported: the head side's tree, now the one listing's home
    nul_separated,
)

#: The environment variable that names the base when no reference is given; with
#: neither, the base is the default branch (COR-054 point 3, `default_branch`).
BASE_ENV = default_branch.CHECK_BASE_ENV

#: The environment variable that names the change's own head for a run that reads the
#: working tree: the commit checked, or a parent of it, such as the change's head where a
#: host checks out its merge of the change with its base (ADR-068 point 6). Unset or
#: empty, the own head is HEAD; `--head REV` makes it REV, and it is not read.
HEAD_ENV = default_branch.CHECK_HEAD_ENV
#: The flag that names the change's own head beside `--head`, under the rule `HEAD_ENV`
#: keeps (ADR-068 point 6).
OWN_HEAD_FLAG = "--own-head"

#: The mode in which the change check fails (COR-050 point 12).
ENFORCING = "enforcing"

# A capability decision named as a record anchor: `<capability>:DEC-NNN`, with
# or without its slug (the citation form of COR-017).
_CAPABILITY_RECORD = re.compile(r"^([a-z][a-z0-9-]*[a-z0-9]):(DEC-\d+)((?:-[a-z0-9]+)*)$")

# The record id a record's file name opens with, `COR-050` in `COR-050-anchors.md`; and a
# capability decision's file, `.pkit/capabilities/<capability>/decisions/DEC-NNN….md`.
_RECORD_FILE = re.compile(r"^((?:COR|PRJ|ADR)-\d+)-")
_CAPABILITY_DECISION_FILE = re.compile(
    r"^\.pkit/capabilities/([a-z][a-z0-9-]*[a-z0-9])/decisions/(DEC-\d+)(?:-[^/]*)?\.md$"
)


# --- findings ----------------------------------------------------------------


class FindingKind(Enum):
    """What a finding is. The values are the `kind` field of the JSON output."""

    FRICTION = "friction"
    ANSWERED = "answered"
    REVALIDATED = "revalidated"
    BUMP = "bump"
    DEAD_ANCHOR = "dead-anchor"
    DEAD_UNATTRIBUTED = "dead-unattributed"  # dead at head, and not known to be the diff's
    UNRESOLVED_KIND = "unresolved-kind"
    NO_ANSWER = "no-answer"  # a registered kind's resolver gave no answer
    LEFT_OUT = "left-out"
    OUTDATED_BASE = "outdated-base"
    UNREADABLE = "unreadable"
    # A target of a link the diff triggered (COR-050 point 16): changed in the diff, or
    # answered by a revisit entry the diff wrote — and one with neither.
    REVISITED = "revisited"
    UNREVISITED = "unrevisited"
    # An artefact anchor on an id two artefacts share, which the diff made so: ambiguous,
    # warned of and never failed (COR-050 point 7).
    SHARED_ID = "shared-id"
    # What the change does to the answer folder against COR-062 point 3: it rewrites an
    # answer file its base holds, or it adds answer files beside removing one in which no
    # answer is live at its base, a prune mixed with answers.
    ANSWER_FILE_REWRITTEN = "answer-file-rewritten"
    PRUNE_MIXED = "prune-mixed"
    # An answer the change adds, live at its own head, whose `read` leaves out an answer
    # file there that answers its artefact (COR-062 point 4).
    READ_INCOMPLETE = "read-incomplete"
    # An answer the change writes on what its artefact does not hold: a deferral of an
    # anchor it does not declare, or a revisit entry for a target no link takes (COR-062
    # point 10).
    ANSWERS_NOTHING = "answers-nothing"
    # An entry the change writes whose location holds no artefact at head: it answers
    # nothing, as an answer on what is gone does, and is reported only (COR-062 points 5
    # and 10).
    ANSWER_ON_WHAT_IS_GONE = "answer-on-what-is-gone"
    # A live revalidation on the base's tip that the change's answer on the artefact did
    # not read: merged, the two are answered apart. Reported only (COR-062 point 7).
    ANSWERED_APART = "answered-apart"


#: The findings enforcing mode fails on (COR-050 point 12). An unresolved kind
#: is a dead anchor whose kind nothing resolves, reported separately; a missing
#: answer fails because the check could not tell, and never passes on that.
#:
#: `DEAD_UNATTRIBUTED` is left out on purpose, and this set is the one place that
#: decides it: an anchor of a registered kind the diff kept, whose resolver names
#: no file, is reported and not failed — whether the diff removed what it denoted
#: cannot be told from a resolver asked about the head alone (ADR-057 point 3).
#: Adding the kind here fails it instead; the legend and the failing summary follow
#: this set, so nothing else in the code changes.
#:
#: The answer files a change writes against COR-062 fail too (its point 10): a rewrite
#: or a prune mixed with answers, an answer leaving out a file it had to read, and an
#: answer on what its artefact does not hold. Answers made apart never fail (point 7).
FAILING_KINDS = frozenset(
    {
        FindingKind.FRICTION,
        FindingKind.BUMP,
        FindingKind.DEAD_ANCHOR,
        FindingKind.UNRESOLVED_KIND,
        FindingKind.NO_ANSWER,
        FindingKind.UNREVISITED,
        FindingKind.ANSWER_FILE_REWRITTEN,
        FindingKind.PRUNE_MIXED,
        FindingKind.READ_INCOMPLETE,
        FindingKind.ANSWERS_NOTHING,
    }
)


class Answer(Enum):
    """How an artefact answers a change (COR-050 point 5); `new` counts as revalidated."""

    UPDATED = "updated"
    UNCHANGED = "unchanged"
    DEFERRED = "deferred"
    NEW = "new"


def _anchor_json(anchor: Anchor | None) -> dict[str, str] | None:
    return None if anchor is None else {"kind": anchor.kind, "value": anchor.value}


@dataclass(frozen=True)
class Finding:
    """One finding: about an artefact (`artefact`, `location`), or about the run."""

    kind: FindingKind
    message: str
    artefact: str | None = None  # the artefact's id
    location: str | None = None  # `path`, or `path#id` for a collection entry
    anchor: Anchor | None = None
    answer: Answer | None = None

    def as_json(self) -> dict[str, Any]:
        return {
            "artefact": self.artefact,
            "location": self.location,
            "kind": self.kind.value,
            "anchor": _anchor_json(self.anchor),
            "answer": None if self.answer is None else self.answer.value,
            "message": self.message,
        }


#: The `answer` of an entry of the answers list that is a reason for having no
#: anchors (COR-050 point 1), beside a revalidation's outcome and `deferred`.
UNANCHORED = "unanchored"

#: The `answer` of an entry of the answers list that is a revisit entry (COR-050
#: point 16): a reason a source gives for one target of its links, its `outcome`
#: `unchanged` or `deferred` and its `target` the anchor it names.
REVISITED = "revisited"


class AnswerStatus(Enum):
    """Whether the check accepts an answer the change wrote. The values are the
    `status` field of an entry of the JSON output's `answers`: a reader keying on
    `stands` drops nothing the check accepts."""

    # The check accepts it: a new `at` the diff bears out, a deferral it reads as an
    # answer — one put back that covers its anchor as it stood at its point included,
    # flagged `put_back` (COR-050 point 4).
    STANDS = "stands"
    BUMP = "bump"  # `at` changed and the diff does not bear it out: the check's own `bump`
    # No new `at` — `at` untouched, or removed — the outcome or the words changed: nothing
    # is answered and no point moves.
    EDITED = "edited"
    # Answers nothing: an `at` the artefact carried before, written back, or a deferral
    # put back that covers nothing, since it covers only what the entry it puts back did
    # (COR-050 points 3 and 4).
    WRITTEN_BACK = "written-back"


@dataclass(frozen=True)
class KeptDeferral:
    """A deferral a revalidation kept: present at the base and at head, by anchor."""

    anchor: Anchor
    reason: str | None  # its words at head, whitespace folded

    def as_json(self) -> dict[str, Any]:
        return {"anchor": _anchor_json(self.anchor), "reason": self.reason}


@dataclass(frozen=True)
class WrittenAnswer:
    """One answer the change wrote in an artefact's block (`_written_answers`): a
    revalidation, a deferral, or a reason for having no anchors, with its words.

    - `answer`: `updated` or `unchanged` for a revalidation — `None` when its
      `outcome` is neither — `deferred`, or `unanchored`.
    - `anchor`: the deferral's; `None` otherwise. `reason`: the words,
      whitespace folded as the check compares them; `None` where none is written.
    - `kept`: on a revalidation whose `at` changed to a value — new or written
      back — each deferral entry at head whose anchor the base defers too.
    - `asked`: the diff asked for it — for a revalidation, the diff asked the
      artefact anything and the revalidation stands; for a deferral, the diff
      asked about its anchor, it is introduced in the diff, and no revalidation
      stands.
    - `new`: the artefact has no counterpart at the base.
    - `put_back`: a deferral that puts back an entry the artefact carried before,
      the same anchor and reason, so its point is that entry's (COR-050 point 4) —
      `stands` where it covers its anchor as it stood there, `written-back` where
      it covers nothing.
    - `changed`: the anchors the diff from the base changed that the answer is
      about, in the order the check asks them — for a revalidation, each anchor
      the diff asks the artefact about; for a deferral, its anchor where it is
      one of them. Read against the base even for an `at` written back, which is
      judged against earlier points. Empty for anything else, and for a new
      artefact, which nothing asks.
    - For a revisit entry (`answer` is `revisited`, COR-050 point 16):
      `outcome`, `unchanged` or `deferred` as written; `target`, the anchor it
      names; `links`, the fields of the links its places declare that list the
      target at head — a link whose fields list what stays out lists none, so it
      adds none; `fields`, the trigger fields the diff changed, where it
      triggered a link taking the target — empty otherwise. `None` and empty
      for every other answer, whose JSON leaves the four keys out.
    - `file`: the file the answer is in, repository-relative — its answer file, or
      the artefact's own file for an answer in its block; `None` for a target
      revisited by changing it, which leaves no mark (COR-062 point 1).
    - `replaces_apart`: on a revalidation in an answer file, the answer files of
      the revalidations answered apart at the base that it replaces, by name — its
      reason must judge their combined state (COR-062 point 7); empty otherwise.
    - `moved`: an answer moved out of the base's block word for word, listed apart
      from the change's answers (`ChangeCheck.moved`; COR-062 point 3).
    """

    artefact: str  # the artefact's id
    location: str  # `path`, or `path#id` for a collection entry
    answer: str | None
    anchor: Anchor | None
    reason: str | None
    kept: tuple[KeptDeferral, ...]
    asked: bool
    status: AnswerStatus
    new: bool
    put_back: bool = False
    changed: tuple[Anchor, ...] = ()
    outcome: str | None = None
    target: Anchor | None = None
    links: tuple[str, ...] = ()
    fields: tuple[str, ...] = ()
    file: str | None = None
    replaces_apart: tuple[str, ...] = ()
    moved: bool = False

    def as_json(self) -> dict[str, Any]:
        """The entry as the JSON document gives it: a revisit adds `outcome`, `target`,
        `links` and `fields`, which no other answer carries."""
        document: dict[str, Any] = {
            "artefact": self.artefact,
            "location": self.location,
            "answer": self.answer,
            "anchor": _anchor_json(self.anchor),
            "reason": self.reason,
            "kept": [kept.as_json() for kept in self.kept],
            "asked": self.asked,
            "status": self.status.value,
            "new": self.new,
            "put_back": self.put_back,
            "changed": [_anchor_json(anchor) for anchor in self.changed],
            "file": self.file,
            "replaces_apart": list(self.replaces_apart),
            "moved": self.moved,
        }
        if self.answer == REVISITED:
            document["outcome"] = self.outcome
            document["target"] = _anchor_json(self.target)
            document["links"] = list(self.links)
            document["fields"] = list(self.fields)
        return document


class MarkChange(Enum):
    """How a mark the change check lists stands across the change (COR-050 point 1). The
    values are the `change` field of an entry of the JSON output's `marks`."""

    ADDED = "added"
    REMOVED = "removed"
    CHANGED = "changed"  # the same point, another set of anchors
    # Neither, listed because its artefact owes an answer in the change, or the change
    # alters its content.
    UNCHANGED = "unchanged"


def _mark_anchors_json(
    anchors: Mapping[str, tuple[str, ...]] | None,
) -> dict[str, list[str]] | None:
    return None if anchors is None else {kind: list(values) for kind, values in anchors.items()}


@dataclass(frozen=True)
class ListedMark:
    """One mark the change check lists for the reviewer of marks (COR-050 point 1, COR-067
    point 1; `_listed_marks`).

    - `artefact`, `location`: its artefact's, at head, or at the base for a mark
      removed with its artefact or from under an excluded path.
    - `point`: its key, the point it marks, as written.
    - `change`: how it stands across the change (`MarkChange`).
    - `anchors`: what it names at head, by kind; `before`, what it named at the
      base. Each is `None` where the mark is not there, or names nothing that
      reads in the layout of `anchors`.
    - `fails`: at head, why the one judgement of a mark fails it, where it does
      (`friction_marks.judge_marks`); empty for a mark that holds, or is removed.
    """

    artefact: str
    location: str
    point: str
    change: MarkChange
    anchors: Mapping[str, tuple[str, ...]] | None = None
    before: Mapping[str, tuple[str, ...]] | None = None
    fails: tuple[str, ...] = ()

    def as_json(self) -> dict[str, Any]:
        return {
            "artefact": self.artefact,
            "location": self.location,
            "point": self.point,
            "change": self.change.value,
            "anchors": _mark_anchors_json(self.anchors),
            "before": _mark_anchors_json(self.before),
            "fails": list(self.fails),
        }


@dataclass(frozen=True)
class ApartAtTip:
    """An artefact the change revalidates in an answer file, and each live revalidation on
    the base's tip its answer did not read (COR-062 point 7): merged, they would be
    answered apart. The person who authorises the merge is told, as information."""

    artefact: str  # the artefact's id
    location: str
    revalidations: tuple[LiveRevalidation, ...]

    def as_json(self) -> dict[str, Any]:
        return {
            "artefact": self.artefact,
            "location": self.location,
            "revalidations": [
                {
                    "file": None if r.file is None else path_of(r.file),
                    "at": r.written if isinstance(r.written, str) else None,
                    "outcome": r.outcome,
                    "unchanged_because": r.because,
                }
                for r in self.revalidations
            ],
        }


@dataclass(frozen=True)
class BaseState:
    """What the diff was taken against."""

    ref: str  # the base reference as given
    tip: str  # the commit it names
    commit: str  # the merge-base of the tip and HEAD: what was compared
    outdated: bool  # the tip is not an ancestor of HEAD: the base moved on


@dataclass(frozen=True)
class HeadState:
    commit: str  # HEAD, or the commit named with `--head`
    uncommitted: int  # paths the working tree changes beyond HEAD, untracked included
    named: str | None = None  # the revision named with `--head`; `None` reads the working tree
    # The change's own head (`own_head`): what each answer had to read (COR-062 point 4).
    # `None` until it is read; then `commit`, or a parent of it named with `HEAD_ENV`
    # or `OWN_HEAD_FLAG`.
    own: str | None = None
    # `HEAD_ENV` or `OWN_HEAD_FLAG`, whichever named it, else `None`.
    own_source: str | None = None
    merge: bool = False  # the commit checked has more than one parent
    own_rev: str | None = None  # the revision named with `OWN_HEAD_FLAG`

    @property
    def name(self) -> str:
        """How the head is named in what the check says: `HEAD`, or the revision given."""
        return "HEAD" if self.named is None else self.named

    @property
    def own_head(self) -> str:
        """The change's own head: `own`, else the commit checked."""
        return self.commit if self.own is None else self.own

    @property
    def own_named_by(self) -> str:
        """What named the change's own head, as a message says it: the flag, or the
        variable with its `$`."""
        source = self.own_source or ""
        return f"${source}" if source == HEAD_ENV else source


@dataclass(frozen=True)
class ChangeCheck:
    """The outcome of one run of the change check."""

    mode: str  # the mode in effect
    mode_as_written: Any  # `friction.mode` as written, `None` when absent
    dormant: bool
    places: int
    artefacts: int
    carrying: int  # artefacts carrying the container
    base: BaseState | None  # `None` only for a dormant run whose base did not resolve
    head: HeadState | None
    findings: tuple[Finding, ...]
    answers: tuple[WrittenAnswer, ...] = ()  # what the change wrote, in the check's order
    unreadable: tuple[str, ...] = ()  # head files whose front matter does not parse: not listed
    shallow: bool | None = None  # the clone's history is cut; `None` while dormant
    # Locations of the artefacts whose history behind the base was read to a shallow
    # clone's cut: a value first carried inside the clone is read as first carried there.
    cut: tuple[str, ...] = ()
    # The answers the change moved out of its base's blocks word for word, listed apart
    # from `answers`: each asks nothing (COR-062 point 3).
    moved: tuple[WrittenAnswer, ...] = ()
    # Per artefact the change revalidates in an answer file, the live revalidations on the
    # base's tip its answer did not read (COR-062 point 7): reported, never failed.
    apart_at_tip: tuple[ApartAtTip, ...] = ()
    # The marks listed for the reviewer of marks (COR-050 point 1): reported, never failed.
    marks: tuple[ListedMark, ...] = ()
    # The deferrals live at the base that the change drops (COR-085 point 2): reported, never
    # failed.
    dropped: tuple[DroppedDeferral, ...] = ()

    def count(self, kind: FindingKind) -> int:
        return sum(1 for f in self.findings if f.kind is kind)

    @property
    def failing(self) -> tuple[Finding, ...]:
        return tuple(f for f in self.findings if f.kind in FAILING_KINDS)

    @property
    def failed(self) -> bool:
        return not self.dormant and self.mode == ENFORCING and bool(self.failing)

    @property
    def exit_code(self) -> int:
        return 1 if self.failed else 0


# --- git ----------------------------------------------------------------------
#
# The primitives — `run_git`, `commit_of`, `CommitTree`, `DiffEntry`,
# `parse_name_status` and `FrictionCheckError` — live in `friction_git`, one
# layer down, and are re-exported here as the check's surface.


def head_commit(root: Path) -> str:
    """HEAD's commit; refuses before the first commit, when there is nothing to compare."""
    head = commit_of(root, "HEAD")
    if head is None:
        raise FrictionCheckError(
            "HEAD names no commit yet; the change check compares a branch with its base, "
            "so commit first."
        )
    return head


def named_head(root: Path, rev: str, own_rev: str | None = None) -> HeadState:
    """The head named with `--head`: the commit `rev` names, read from git objects, with
    nothing uncommitted — the working tree is not read. `own_rev` is what `--own-head`
    names beside it, which `own_head` reads. Refuses a name that is no commit."""
    commit = None if not rev or rev.startswith("-") else commit_of(root, rev)
    if commit is None:
        raise FrictionCheckError(f"--head {rev!r} names no commit of this repository.")
    return HeadState(commit, 0, rev, own_rev=own_rev)


def own_head(root: Path, head: HeadState) -> HeadState:
    """`head` with the change's own head read (COR-062 point 4; ADR-068 point 6): the tree
    each answer the change adds had to read, wherever the check runs.

    - A head named with `--head` is its own head, unless `--own-head` names another
      beside it: the commit checked or a parent of it, under the variable's rule below.
      `HEAD_ENV` is not read.
    - Else `$PKIT_CHECK_HEAD` names it, read as unset where empty: the commit
      checked, HEAD, or a parent of HEAD — the change's head, where a host checks
      out its merge of the change with its base. Anything else is refused, failing
      closed (`FrictionCheckError`), and says why.
    - Unset, it is HEAD, and the working tree is read as it, uncommitted work
      included, as the rest of the check reads it.

    Whether the commit checked is a merge is read too: unset on a merge, a finding that
    an answer leaves out a file names the variable (`READ_INCOMPLETE`)."""
    listed = run_git(root, "rev-list", "--parents", "-n", "1", head.commit).stdout.decode()
    parents = tuple(listed.split()[1:])
    merge = len(parents) > 1
    if head.named is not None:
        if head.own_rev is None:
            return replace(head, own=head.commit, own_source=None, merge=merge)
        commit = _named_own_head(root, head, parents)
        return replace(head, own=commit, own_source=OWN_HEAD_FLAG, merge=merge)
    value = (os.environ.get(HEAD_ENV) or "").strip()
    if not value:
        return replace(head, own=head.commit, own_source=None, merge=merge)
    commit = None if value.startswith("-") else commit_of(root, value)
    if commit is None:
        raise FrictionCheckError(
            f"${HEAD_ENV} {value!r} names no commit of this repository. It names the change's "
            f"own head, HEAD or a parent of it (ADR-068 point 6): fetch that commit, or unset "
            f"the variable."
        )
    if commit != head.commit and commit not in parents:
        raise FrictionCheckError(
            f"${HEAD_ENV} names {commit[:SHORT]}, which is neither HEAD ({head.commit[:SHORT]}) "
            f"nor a parent of it. The change's own head is the commit checked, or the change's "
            f"head where a host checks out its merge with the base (ADR-068 point 6): check "
            f"out the change or that merge, or unset the variable."
        )
    return replace(head, own=commit, own_source=HEAD_ENV, merge=merge)


def _named_own_head(root: Path, head: HeadState, parents: tuple[str, ...]) -> str:
    """The commit `--own-head` names beside `--head`, under the rule `HEAD_ENV` keeps: the
    commit checked or a parent of it. Anything else is refused, failing closed."""
    value = head.own_rev or ""
    commit = None if not value or value.startswith("-") else commit_of(root, value)
    if commit is None:
        raise FrictionCheckError(
            f"{OWN_HEAD_FLAG} {value!r} names no commit of this repository. It names the "
            f"change's own head, the commit --head names or a parent of it (ADR-068 point "
            f"6): fetch that commit, or leave the flag out."
        )
    if commit != head.commit and commit not in parents:
        raise FrictionCheckError(
            f"{OWN_HEAD_FLAG} names {commit[:SHORT]}, which is neither --head "
            f"{head.name} ({head.commit[:SHORT]}) nor a parent of it. The change's own head "
            f"is the commit checked, or the change's head where --head names its merge with "
            f"the base (ADR-068 point 6)."
        )
    return commit


def resolve_base(
    root: Path,
    ref: str | None = None,
    *,
    resolved: default_branch.Base | None = None,
    head: HeadState | None = None,
) -> BaseState:
    """The base's commit, its merge-base with HEAD — or with the `head` named
    (`named_head`) — and whether it moved on: `ref`, else `$PKIT_CHECK_BASE`, else the
    default branch — computed once for every reader (`default_branch.base`, COR-054
    point 5). `resolved` is that base when the run has read it already
    (`default_branch.settled`), so it is not resolved twice."""
    if head is None:
        head_commit(root)
    head_rev = "HEAD" if head is None else head.commit  # the commit, as the diff reads it
    found = default_branch.base(root, ref, head_rev=head_rev) if resolved is None else resolved
    if found.problem is not None or found.tip is None or found.fork is None:
        raise FrictionCheckError(found.problem or f"the base {found.ref!r} cannot be compared.")
    return BaseState(ref=found.ref, tip=found.tip, commit=found.fork, outdated=bool(found.outdated))


@dataclass(frozen=True)
class Diff:
    """The paths changed between the base and the working tree."""

    entries: tuple[DiffEntry, ...]
    uncommitted: int

    @cached_property
    def paths(self) -> frozenset[str]:
        """Every path the diff names, on either side of a rename."""
        named = {e.path for e in self.entries}
        named.update(e.old_path for e in self.entries if e.old_path is not None)
        return frozenset(named)

    @cached_property
    def renamed_from(self) -> dict[str, str]:
        return {e.path: e.old_path for e in self.entries if e.old_path is not None}

    @cached_property
    def index(self) -> PathIndex:
        """`paths`, for finding those a pattern matches."""
        return PathIndex(self.paths)

    @cached_property
    def by_path(self) -> dict[str, DiffEntry]:
        return {e.path: e for e in self.entries}


def read_diff(root: Path, base_commit: str, head: HeadState | None = None) -> Diff:
    """`git diff -M --name-status` from the base to the working tree, untracked files
    added — or, for a `head` named (`named_head`), to that commit, the working tree
    left unread."""
    to = () if head is None else (head.commit,)
    raw = run_git(
        root,
        "diff",
        "-M",
        "--name-status",
        "-z",
        "--no-color",
        "--relative",
        base_commit,
        *to,
        "--",
    ).stdout
    entries = parse_name_status(nul_separated(raw))
    if head is not None:
        uncommitted = 0
    else:
        known = {e.path for e in entries}
        entries.extend(DiffEntry("A", rel) for rel in _untracked(root) if rel not in known)
        uncommitted = uncommitted_paths(root)
    return Diff(
        entries=tuple(sorted(entries, key=lambda e: (e.path, e.status))), uncommitted=uncommitted
    )


def _untracked(root: Path) -> list[str]:
    return nul_separated(run_git(root, "ls-files", "-z", "--others", "--exclude-standard").stdout)


def uncommitted_paths(root: Path) -> int:
    """How many paths the working tree changes beyond HEAD, untracked ones included."""
    beyond_head = nul_separated(
        run_git(root, "diff", "--name-only", "-z", "--no-color", "--relative", "HEAD", "--").stdout
    )
    return len(set(beyond_head) | set(_untracked(root)))


# --- one side of the diff -----------------------------------------------------


# How a dead record or artefact anchor resolves to nothing; a path anchor's is `Side.why_dead`.
_RESOLVES_NOTHING = {
    "record": "names no record",
    "artefact": "names no artefact in the declared places",
}


class Listing:
    """One state of the repository as `friction.exclude` reads it: its files, and the
    settings whose `exclude` says what it leaves out (COR-050 point 7).

    `settings` are the state's own, unless `read_under` gave it another
    state's — for a state whose own exclusions do not read
    (`FrictionSettings.exclude_unreadable`), which is then read as the state
    it is compared with rather than as one that excludes nothing.
    """

    def __init__(self, files: Iterable[str], settings: FrictionSettings) -> None:
        self.files = frozenset(files)
        self.settings = settings
        self._index: PathIndex | None = None

    def matched(self, pattern: str) -> tuple[str, ...]:
        """This state's files a path `pattern` matches, whatever leaves them out, sorted:
        read through one index of the files (`PathIndex`)."""
        if self._index is None:
            self._index = PathIndex(self.files)
        return self._index.matching(pattern)

    def excluded(self, path: str) -> bool:
        """Whether `friction.exclude` leaves `path` out: discovery's one decision of it."""
        return self.settings.excluded(path)

    def read_under(self, settings: FrictionSettings) -> Self:
        """This state, its exclusions read from `settings` instead of its own."""
        found = copy.copy(self)
        found.settings = settings
        return found

    def stands_on(self, pattern: str) -> Callable[[str], bool]:
        """Whether a path anchor's `pattern` stands on a file: it matches it, this
        state's `friction.exclude` does not leave it out (COR-050 points 2 and 7), and
        it is no answer file (COR-062 point 2).

        The one rule both checks match a path pattern by: whether an anchor
        resolves, whether a changed path changed it, what it matched in
        history, how broad it is, and which paths of the declared surface
        it anchors — the surface's own patterns are read by it too (point 8), so
        the surface leaves the answer files out as well.
        """
        match = pattern_matcher(pattern)
        return lambda rel: match(rel) and not self.excluded(rel) and not is_answer_file(rel)

    def matching(self, pattern: str, files: Iterable[str] | None = None) -> tuple[str, ...]:
        """The files a path anchor's `pattern` stands on (`stands_on`), sorted.

        This state's files by default; with `files`, another listing — a
        commit's, or every path a history touched — read under this state's
        exclusions.
        """
        if files is None:
            return tuple(filter(self.stands_on(pattern), self.matched(pattern)))
        return tuple(sorted(filter(self.stands_on(pattern), files)))

    def left_out(self, pattern: str) -> tuple[str, ...]:
        """The files here a path anchor's `pattern` matches but does not stand on,
        because `friction.exclude` leaves them out (COR-050 point 7), sorted."""
        match = pattern_matcher(pattern)
        return tuple(sorted(rel for rel in self.files if match(rel) and self.excluded(rel)))


class Side(Listing):
    """One state of the repository as the check reads it: its files and its artefacts."""

    def __init__(self, root: Path, tree: RepositoryTree, discovery: Discovery) -> None:
        super().__init__(tree.files(), discovery.settings)
        self.root = root
        self.tree = tree
        self.discovery = discovery
        self._records: dict[str, RecordPoints | None] = {}
        self._contents: dict[tuple[str, SetAside], RecordContent | None] = {}
        self._placed: dict[tuple[str, SetAside], RecordContent | None] = {}
        self._modes: dict[str, dict[str, str]] = {}
        self._paths: dict[str, str | None] = {}
        self._adr_folder = refs.adr_folder_once(root)
        self._parts: dict[str, AnchoredPart] = {}
        self._named: dict[str, str | None] = {}

    def find(self, reference: str) -> Artefact | None:
        return self.discovery.find(reference)

    def resolves(self, anchor: Anchor) -> bool:
        """Whether an anchor of a core kind resolves to something here (COR-050 point 7).

        An anchor on a record's point resolves when the record holds one live
        point with the id, or retires the id: an anchor on a retired point
        stands on nothing, and is no dead anchor. One whose id two live points
        share is ambiguous, an error reported where a dead anchor is. An
        artefact anchor resolves when it names an artefact whole, one section
        or the lead (`part_of`): a slug two headings share is ambiguous, and a
        part COR-050 point 2 refuses is an error, each reported where a dead
        anchor is.
        """
        if anchor.kind == "path":
            return any(map(self.stands_on(anchor.value), self.matched(anchor.value)))
        if anchor.kind == "record":
            rel = self.record_path(anchor.value)
            if rel is None:
                return False
            found = self.point_of(anchor, rel)
            return found is None or found.state in (PointState.LIVE, PointState.RETIRED)
        return self.part_of(anchor.value).resolves

    def why_dead(self, anchor: Anchor) -> str:
        """How an anchor of a core kind that does not resolve here resolves to nothing.

        A path anchor says which way it is dead (COR-050 point 7): it matches
        no file, or only files `friction.exclude` leaves out — a typo and a
        glob over excluded code read apart. An anchor on a record's point says
        whether the record holds no such point, writes its points as a list,
        or holds two with its id. An anchor on a document's section or lead
        says whether no heading has its slug, two have it, or the part is
        refused, and why (`AnchoredPart.problem`).
        """
        if anchor.kind == "path":
            excluded = len(self.left_out(anchor.value))
            if excluded:
                return f"matches only excluded files ({excluded})"
            match = pattern_matcher(anchor.value)
            answers = sum(1 for rel in self.files if is_answer_file(rel) and match(rel))
            if answers:
                return f"matches only answer files ({answers}), on which no anchor stands"
            return "matches no file"
        if anchor.kind == "record":
            rel = self.record_path(anchor.value)
            found = None if rel is None else self.point_of(anchor, rel)
            if found is not None:
                return point_problem(split_anchor(anchor.value)[0], found)
        if anchor.kind == "artefact":
            problem = self.part_of(anchor.value).problem
            if problem is not None:
                return problem
        return _RESOLVES_NOTHING[anchor.kind]

    def part_of(self, value: str) -> AnchoredPart:
        """What the artefact anchor `value` finds here, read once (`artefact_parts.
        anchored_part`): an artefact whole, a section or the lead of a document, or a
        part that is dead, ambiguous or refused (COR-050 points 2 and 7)."""
        found = self._parts.get(value)
        if found is None:
            found = self._parts[value] = anchored_part(self.discovery, value, self.record_named)
        return found

    def record_named(self, path: str) -> str | None:
        """The record anchor that names the file at `path` (`record_naming`), read once."""
        if path not in self._named:
            self._named[path] = record_naming(self.root, path)
        return self._named[path]

    def record_path(self, value: str) -> str | None:
        """The file a record anchor names here, through the record resolver, or None,
        resolved once per record.

        An anchor on one of the record's points names the record's file too:
        the point is read from it (`point_of`).
        """
        record = split_anchor(value)[0]
        if record not in self._paths:
            self._paths[record] = record_file(
                self.root, self.files, record, adr_folder=self._adr_folder
            )
        return self._paths[record]

    def record_points(self, rel: str) -> RecordPoints | None:
        """The record at `rel` here, its points read once (`record_points.read_points`),
        or `None` when this state holds no such file or it is no text."""
        if rel not in self._records:
            raw = self.tree.read_bytes([rel]).get(rel) if rel in self.files else None
            self._records[rel] = None if raw is None else read_points_bytes(raw)
        return self._records[rel]

    def record_content(self, rel: str, aside: SetAside = NOTHING_SET_ASIDE) -> RecordContent | None:
        """The record at `rel` here, its content read once (`friction_discovery.
        record_content`, COR-050 point 5), the derived links of `aside` read as their
        words alone, or `None` when this state holds no such file."""
        key = (rel, aside)
        if key not in self._contents:
            raw = self.tree.read_bytes([rel]).get(rel) if rel in self.files else None
            self._contents[key] = None if raw is None else record_content(raw, aside)
        return self._contents[key]

    @property
    def placed(self) -> frozenset[str]:
        """Every file a place holds here (COR-050 point 5), as discovery found them
        (`Discovery.placed`): a rule set's included, never a held document, a synced copy
        or a link, which no place walks."""
        return self.discovery.placed

    def modes_since(self, commit: str) -> Mapping[str, str]:
        """The mode of each file this state, the working tree, holds otherwise than the
        commit `commit` does, as git reads it under the repository's own settings: one
        `git diff --raw` per commit for the run, renames read as a removal and an
        addition."""
        found = self._modes.get(commit)
        if found is None:
            listed = run_git(
                self.root,
                "diff",
                "--raw",
                "--no-renames",
                "-z",
                "--no-color",
                "--relative",
                commit,
                "--",
            ).stdout
            tokens = nul_separated(listed)
            found = self._modes[commit] = {
                path: meta.lstrip(":").split(" ")[1]
                for meta, path in zip(tokens[::2], tokens[1::2], strict=False)
            }
        return found

    def placed_content(self, rel: str, aside: SetAside = NOTHING_SET_ASIDE) -> RecordContent | None:
        """The file at `rel` here, read once as a path anchor reads a file a place holds
        (`friction_discovery.placed_content`), the derived links of `aside` read as their
        words alone, or `None` when this state holds no such file."""
        key = (rel, aside)
        if key not in self._placed:
            raw = self.tree.read_bytes([rel]).get(rel) if rel in self.files else None
            self._placed[key] = None if raw is None else placed_content(raw, aside)
        return self._placed[key]

    def aside_of(self, rel: str) -> SetAside:
        """The derived links set aside in the file at `rel` here (COR-050 point 5): those
        the capability places matching it declare (`Discovery.aside_of`). A comparison
        reads both its states under the later one's."""
        return self.discovery.aside_of(rel)

    def point_of(self, anchor: Anchor, rel: str) -> AnchoredPoint | None:
        """What an anchor on a point of the record at `rel` finds there (COR-050 point 7),
        or `None` for an anchor on the whole record. A record that does not read holds no
        point."""
        point = split_anchor(anchor.value)[1]
        if point is None:
            return None
        points = self.record_points(rel)
        if points is None:
            return AnchoredPoint(point, PointState.MISSING)
        return points.anchored(point)

    def standing(
        self, anchor: Anchor, rel: str | None, aside: SetAside = NOTHING_SET_ASIDE
    ) -> Standing | None:
        """What an anchor on a record's point stands on here, the record at `rel`
        (COR-050 point 5), the derived links of `aside` read as their words alone:
        `None` where it stands on nothing — no such file, a retired id, or no point
        with the id."""
        found = None if rel is None else self.point_of(anchor, rel)
        return None if found is None else standing_aside(found.standing, aside)

    def record_standing(
        self, anchor: Anchor, rel: str | None, aside: SetAside = NOTHING_SET_ASIDE
    ) -> Standing | RecordContent | None:
        """What a record anchor stands on here, the record at `rel` (COR-050 point 5): the
        record's content for an anchor on the whole record (`record_content`), what the
        point stands on for one on a point (`standing`), the derived links of `aside`
        read as their words alone; `None` where there is no file."""
        if split_anchor(anchor.value)[1] is not None:
            return self.standing(anchor, rel, aside)
        return None if rel is None else self.record_content(rel, aside)


def record_file(
    root: Path,
    files: Collection[str],
    record: str,
    *,
    adr_folder: Callable[[], Path | None] | None = None,
) -> str | None:
    """The file a record id names among `files`, through the record resolver, or None.

    A core, project or architectural record by its id (`refs.resolve_record`, which
    reads the ADR folder through `adr_folder` where given); a capability's decision as
    `<capability>:DEC-NNN`, with or without its slug.
    """
    if refs.RECORD_RE.match(record):
        found = refs.resolve_record(root, record, files=files, adr_folder=adr_folder)
        return None if found is None else found.relative_to(root).as_posix()
    match = _CAPABILITY_RECORD.match(record)
    if match is None:
        return None
    capability, number, slug = match.groups()
    directory = f".pkit/capabilities/{capability}/decisions"
    if slug:
        rel = f"{directory}/{number}{slug}.md"
        return rel if rel in files else None
    candidates = sorted(
        rel
        for rel in files
        if number in rel  # a name of either form holds the number; skip the parse
        and PurePosixPath(rel).parent.as_posix() == directory
        and (
            PurePosixPath(rel).name == f"{number}.md"
            or fnmatchcase(PurePosixPath(rel).name, f"{number}-*.md")
        )
    )
    return candidates[0] if candidates else None


def record_naming(root: Path, path: str) -> str | None:
    """The record anchor that names the file at `path` (COR-050 point 2), or None.

    The id its name opens with, `COR-050` for `COR-050-anchors-and-friction.md`,
    or `<capability>:DEC-NNN` for a capability decision's file, where the record
    resolver (`record_file`) names the file by that id. Read from the file's own
    name and folder, so a file one state holds reads as another state holds it.
    """
    opening = _RECORD_FILE.match(PurePosixPath(path).name)
    if opening is not None:
        record = opening.group(1)
    else:
        decision = _CAPABILITY_DECISION_FILE.match(path)
        if decision is None:
            return None
        record = f"{decision.group(1)}:{decision.group(2)}"
    return record if record_file(root, (path,), record) == path else None


def point_problem(record: str, found: AnchoredPoint) -> str:
    """How an anchor on a point of `record` that is dead or ambiguous fails (COR-050
    point 7), as both checks and validation say it."""
    if found.state is PointState.AMBIGUOUS:
        return f"is ambiguous: {found.sharing} points of {record} have the id {found.id}"
    if found.state is PointState.LIST_FORM:
        return (
            f"{record} writes its points as a list, whose numbers are not permanent, so no "
            f"anchor names one until the record is converted to point headings (COR-058 "
            f"point 9)"
        )
    return f"{record} holds no point {found.id}"


# How many of an exclusion change's files a message names before counting the rest.
_NAMED = 3


@dataclass(frozen=True)
class ExclusionChange:
    """What `friction.exclude` changing between an earlier and a later state did to
    one path anchor (COR-050 point 7), each sorted.

    - `left_out`: files it stood on in the earlier state that the later one
      holds and leaves out — a widening. A widening is the anchor's question
      only where such a file changed; otherwise it is reported.
    - `let_in`: files it stands on in the later state that the earlier one
      left out — a narrowing, always the anchor's question.
    - `gone`: files it stood on in the earlier state that the later one no
      longer holds, under a path the later one leaves out. A file that is not
      there is not left out, so none is ever named as left out; its removal
      is a change like any other.

    False when it neither leaves out nor lets in a file: the two states leave
    out the same paths, or the change covers none of the anchor's files.
    """

    left_out: tuple[str, ...] = ()
    let_in: tuple[str, ...] = ()
    gone: tuple[str, ...] = ()

    def __bool__(self) -> bool:
        return bool(self.left_out or self.let_in)

    def less(self, own: frozenset[str]) -> ExclusionChange:
        """The change without the artefact's own file under any of its names (`own`)."""
        return ExclusionChange(
            tuple(rel for rel in self.left_out if rel not in own),
            tuple(rel for rel in self.let_in if rel not in own),
            tuple(rel for rel in self.gone if rel not in own),
        )

    def describe(self, notes: Mapping[str, str] | None = None) -> str:
        """`now leaves out a, b`, `now lets in c`, or both — what the change did, each
        file followed by its note in `notes`, where it has one: `now leaves out a,
        which this diff also changes, and b`."""
        notes = notes or {}
        parts: list[str] = []
        for verb, files in (("now leaves out", self.left_out), ("now lets in", self.let_in)):
            if files:
                parts.append(f"{verb} {_noted(files, notes)}")
        return "; ".join(parts)


def _noted(files: Sequence[str], notes: Mapping[str, str]) -> str:
    """`files`, those sharing a note listed together and followed by it, the rest last."""
    groups: dict[str | None, list[str]] = {}
    for rel in files:
        groups.setdefault(notes.get(rel), []).append(rel)
    items = [f"{_listed(named)}, {note}" for note, named in groups.items() if note is not None]
    if None in groups:
        items.append(_listed(groups[None]))
    return ", and ".join(items)


def _listed(paths: Sequence[str]) -> str:
    named = ", ".join(paths[:_NAMED])
    rest = len(paths) - _NAMED
    return f"{named} and {rest} more" if rest > 0 else named


def left_out_message(files: Sequence[str], stood: str, unchanged: str) -> str:
    """A widening that asks nothing, as both checks report it (COR-050 point 7): what
    `friction.exclude` now leaves out that a path anchor stood on — `stood` says
    where — and that none of it changed, `unchanged` saying over what."""
    them = "it" if len(files) == 1 else "them"
    return (
        f"`friction.exclude` now leaves out {counted(len(files), 'file', 'files')} this anchor "
        f"stood on {stood} ({_listed(files)}); no change to {them} {unchanged}"
    )


def exclusion_change(pattern: str, before: Listing, after: Listing) -> ExclusionChange:
    """What `friction.exclude` changing from `before` to `after` did to a path anchor's
    `pattern` (`ExclusionChange`), each state's files read under its own exclusions —
    the one reading both checks give such a change: the change check between the base
    and head, the whole-repository check between the revalidation point and HEAD.

    Nothing moved where the states leave out the same paths, or where either
    state's exclusions do not read (`exclude_unreadable`): what such a state
    leaves out cannot be told, so it is never read as a change.
    """
    if (
        before.settings.exclude_unreadable is not None
        or after.settings.exclude_unreadable is not None
        or before.settings.excludes_as(after.settings)
    ):
        return ExclusionChange()
    match = pattern_matcher(pattern)
    left_out: list[str] = []
    gone: list[str] = []
    for rel in sorted(before.files):
        if match(rel) and not before.excluded(rel) and after.excluded(rel):
            (left_out if rel in after.files else gone).append(rel)
    let_in = sorted(
        rel
        for rel in after.files
        if match(rel) and not after.excluded(rel) and before.excluded(rel)
    )
    return ExclusionChange(tuple(left_out), tuple(let_in), tuple(gone))


# --- matching an artefact with its base -----------------------------------------
#
# The one pairing of a change's base and head artefacts, with its comparison of
# content (ADR-057 point 2): the change check and `pkit rule-sets altered` both
# call `pair_artefacts`, so what one takes for the same artefact the other does.


def _key(artefact: Artefact, path: str | None = None) -> tuple[str, str | None]:
    entry = artefact.id if artefact.kind is ArtefactKind.ENTRY else None
    return (artefact.path if path is None else path, entry)


def _has_own_id(artefact: Artefact) -> bool:
    """An entry's key, or a document's own `id` field — an identity that survives a move."""
    if artefact.kind is ArtefactKind.ENTRY:
        return True
    own = artefact.carrier.get("id")
    return isinstance(own, str) and bool(own)


def record_standings(
    anchor: Anchor, head: Side, base: Side, entry: DiffEntry
) -> tuple[Standing | RecordContent | None, Standing | RecordContent | None]:
    """What a record anchor stood on at the base and stands on at head (COR-050 point 5),
    the record's file being `entry` of the diff: read at the base under its name there,
    and as nothing where the diff added the file (`Side.record_standing`). Both sides read
    the derived links head sets aside in the record's file (COR-050 point 5)."""
    before = None if entry.status == "A" else (entry.old_path or entry.path)
    aside = head.aside_of(entry.path)
    return (
        base.record_standing(anchor, before, aside),
        head.record_standing(anchor, entry.path, aside),
    )


def record_changed(anchor: Anchor, head: Side, base: Side, entry: DiffEntry) -> bool:
    """Whether what a record anchor stands on differs between the base and head (COR-050
    points 5 and 6). An anchor on the whole record: the record's content, never its
    container. One on a point: the point's section, the record's status, supersession and
    title fields, its preamble and Summary, or the Decision's text outside every point and
    stub. A point that is not there, or a retired one, stands on nothing."""
    before, after = record_standings(anchor, head, base, entry)
    return before != after


def part_changed(anchor: Anchor, head: Side, base: Side) -> bool:
    """Whether what an anchor on a document's section or its lead stands on differs
    between the base and head (COR-050 points 5 and 6): the part's text, or the
    document's own fields. A section with no heading of its slug at a side, or a part
    refused there, stands on nothing (`AnchoredPart.standing`). Both sides read the
    derived links head's target sets aside (`AnchoredPart.aside`)."""
    now = head.part_of(anchor.value)
    return now.standing != base.part_of(anchor.value).standing_with(now.aside)


def retired_note(anchor: Anchor, side: Side) -> str | None:
    """For an anchor on a point its record retires at `side`, where the point's content
    went: `PRJ-002 retires point 6, its content in points 7 and 16: re-point the anchor`
    (COR-050 point 7); `None` for any other anchor."""
    if anchor.kind != "record":
        return None
    rel = side.record_path(anchor.value)
    found = None if rel is None else side.point_of(anchor, rel)
    if found is None or found.state is not PointState.RETIRED:
        return None
    record = split_anchor(anchor.value)[0]
    return (
        f"{record} retires point {found.id}, its content in "
        f"{successors_phrase(found.successors)}: re-point the anchor"
    )


def file_changed(rel: str, later: Side, earlier: Side, earlier_rel: str | None = None) -> bool:
    """Whether a file a diff names changed what a path anchor, or one of a registered
    kind, stands on in it (COR-050 point 5): the file at `rel` in the later state, at
    `earlier_rel` — its name there, `rel` by default — in the earlier.

    A file a place holds at either state is compared by its content
    (`Side.placed_content`) and its mode, so a write to its containers alone, a
    revalidation say, changes nothing. The derived links the later state sets aside in
    it are read as their words alone at both states (COR-050 point 5), so a change to
    them alone changes nothing either. One added or removed changed. Any other file the
    diff names changed: it is compared as stored, and the diff names it because it
    differs.
    """
    before = rel if earlier_rel is None else earlier_rel
    if rel not in later.placed and before not in earlier.placed:
        return True
    if rel not in later.files or before not in earlier.files:
        return True
    aside = later.aside_of(rel)
    if later.placed_content(rel, aside) != earlier.placed_content(before, aside):
        return True
    return _mode_changed(later, earlier, rel, before)


def _mode_changed(later: Side, earlier: Side, rel: str, before: str) -> bool:
    """Whether the file's mode differs between the two states, as git reads it — the
    working tree's under the repository's own settings (`git diff --raw`)."""
    if not isinstance(earlier.tree, CommitTree):
        return False  # the earlier state is always a commit; nothing else is compared
    then = earlier.tree.entry(before)
    if isinstance(later.tree, CommitTree):
        now = later.tree.entry(rel)
        return then is None or now is None or then[0] != now[0]
    mode = later.modes_since(earlier.tree.commit).get(rel)
    if mode is None:
        return False  # git lists no change to it: the working tree holds it as the commit does
    return then is None or mode != then[0]


def content_differs(artefact: Artefact, other: Artefact) -> bool:
    """Whether two artefacts differ in content (COR-050 point 5): the body compared as
    text, the own fields compared parsed, never the methodology's container — so a
    change that only writes a revalidation changes no content. `artefact` is the later
    state's: both are read under the derived links it sets aside (`Artefact.aside`), so
    friction reads a change to those links alone as none (COR-050 point 5)."""
    return content(artefact) != content(other, artefact.aside)


def alters(artefact: Artefact, other: Artefact) -> bool:
    """Whether a change alters an artefact, `other` its earlier state and `artefact` its
    later: their content differs as COR-050's content is defined, the container never
    counted and nothing set aside. So a change to derived links alone alters it, and the
    rule-set reviewer judges it, as before derived links were set aside for friction
    (COR-057 point 1)."""
    return content(artefact, NOTHING_SET_ASIDE) != content(other, NOTHING_SET_ASIDE)


@dataclass(frozen=True)
class Alteration:
    """One artefact a change altered: added (`before` is `None`), removed (`after` is
    `None`), or paired across the change with content that differs."""

    before: Artefact | None
    after: Artefact | None

    @property
    def kind(self) -> str:
        """`added`, `removed` or `changed`."""
        if self.before is None:
            return "added"
        return "removed" if self.after is None else "changed"


@dataclass(frozen=True)
class Pairing:
    """A change's base and head artefacts, paired (`pair_artefacts`).

    `counterparts` maps each head artefact's walk index to its base
    counterpart; a head artefact that is no key is new. `altered` lists what
    the change altered: each head artefact that is new or whose content
    differs from its counterpart's (`alters`), in the head's walk order, then
    each base artefact no head artefact pairs with, removed, in the base's walk
    order. So a move the pairing follows, keeping the content, alters nothing,
    while a change to derived links alone alters an artefact, as friction does
    not read it (COR-050 point 5). `unaltered` lists the rest of the head, each
    with its counterpart.
    """

    base: tuple[Artefact, ...]
    head: tuple[Artefact, ...]
    counterparts: Mapping[int, Artefact]

    @cached_property
    def altered(self) -> tuple[Alteration, ...]:
        found: list[Alteration] = []
        for index, artefact in enumerate(self.head):
            before = self.counterparts.get(index)
            if before is None or alters(artefact, before):
                found.append(Alteration(before, artefact))
        paired = {id(before) for before in self.counterparts.values()}
        found.extend(Alteration(b, None) for b in self.base if id(b) not in paired)
        return tuple(found)

    @cached_property
    def unaltered(self) -> tuple[tuple[Artefact, Artefact], ...]:
        """Each head artefact paired with a base counterpart whose content is the same,
        as `(before, after)`, in the head's walk order: what `altered` leaves out of the
        head, a move the pairing follows included."""
        found: list[tuple[Artefact, Artefact]] = []
        for index, artefact in enumerate(self.head):
            before = self.counterparts.get(index)
            if before is not None and not alters(artefact, before):
                found.append((before, artefact))
        return tuple(found)


def pair_artefacts(base: Discovery, head: Discovery, diff: Diff) -> Pairing:
    """Pair each head artefact with its base counterpart, by the head artefact's walk index.

    By location first, following the diff's renames; then, for an artefact
    with an identity of its own, by that identity among base artefacts whose
    location is gone at head — a move git did not detect as a rename, or an
    entry moved between collection files; last, by that identity across the
    two kinds — an entry that became a document of its own, or a document
    that became an entry, each with an identity of its own (COR-050 point 3).
    Each pass pairs only one candidate, so an identity two base artefacts
    share pairs neither. What finds none is new. The diff is the change
    check's own (`read_diff`), whichever caller pairs.
    """
    base_artefacts, head_artefacts = base.artefacts, head.artefacts
    base_by_key: dict[tuple[str, str | None], Artefact] = {}
    for artefact in base_artefacts:
        base_by_key.setdefault(_key(artefact), artefact)
    matched: dict[int, Artefact] = {}
    claimed: set[int] = set()
    for index, artefact in enumerate(head_artefacts):
        before = base_by_key.get(_key(artefact, diff.renamed_from.get(artefact.path)))
        if before is not None and id(before) not in claimed:
            matched[index] = before
            claimed.add(id(before))
    head_keys = {_key(a) for a in head_artefacts}

    def same_kind(artefact: Artefact, b: Artefact) -> bool:
        return b.kind is artefact.kind

    def other_kind(artefact: Artefact, b: Artefact) -> bool:
        return b.kind is not artefact.kind and _has_own_id(b)

    for may_pair in (same_kind, other_kind):  # one kind first: no pairing across takes its place
        for index, artefact in enumerate(head_artefacts):
            if index in matched or not _has_own_id(artefact):
                continue
            candidates = [
                b
                for b in base_artefacts
                if id(b) not in claimed
                and may_pair(artefact, b)
                and b.id == artefact.id
                and _key(b) not in head_keys
            ]
            if len(candidates) == 1:
                matched[index] = candidates[0]
                claimed.add(id(candidates[0]))
    return Pairing(base=base_artefacts, head=head_artefacts, counterparts=matched)


# --- what the diff says about one artefact ------------------------------------


def anchors_of(artefact: Artefact) -> list[Anchor]:
    return [Anchor(kind, value) for kind, values in artefact.anchors.items() for value in values]


@dataclass(frozen=True)
class _Revalidation:
    """A change of `at` in the diff: the answer it gives, or why it gives none."""

    answer: Answer | None
    bump: str | None = None


def _anchor_changed(
    anchor: Anchor, own: frozenset[str], head: Side, base: Side, diff: Diff
) -> bool:
    """Whether a live anchor of a core kind changed in the diff (COR-050 point 5).

    A path anchor, when a changed path it stands on at both sides — each read
    under its own exclusions — is not its own file (`_path_reading`). A record
    anchor, when the diff changed the record's file, followed across a rename,
    and what the anchor stands on differs between the two sides
    (`record_changed`): the record's content for the whole record, so an edit
    to its container alone changes nothing; what the point stands on for one on
    a point. An artefact anchor, when the target's content differs; one on a
    document's section or its lead, only when what the part stands on differs
    (`part_changed`).
    """
    if anchor.kind == "path":
        return bool(_path_reading(anchor, own, head, base, diff).changed)
    if anchor.kind == "record":
        rel = head.record_path(anchor.value)
        entry = diff.by_path.get(rel) if rel is not None else None
        if entry is None or not entry.changes_content:
            return False
        return record_changed(anchor, head, base, entry)
    if head.part_of(anchor.value).names_part:
        return part_changed(anchor, head, base)
    target = head.find(anchor.value)
    before = base.find(anchor.value)
    return target is not None and (before is None or content_differs(target, before))


@dataclass(frozen=True)
class _PathReading:
    """What the diff did to a path anchor (COR-050 points 5 and 7), the artefact's
    own file under either of its names left out.

    `changed`: the files the diff changed that it stands on at both sides, each
    read under its own exclusions — or stood on at the base and removed, where
    head leaves their path out (`ExclusionChange.gone`). `moved`: what the
    diff's `friction.exclude` did to it. `touched`: of `moved`'s files, those
    the diff changes too.
    """

    changed: tuple[str, ...]
    moved: ExclusionChange
    touched: frozenset[str]

    @property
    def asks(self) -> bool:
        """Whether the exclusion change is a question: a narrowing always is, a
        widening where a file it leaves out changes in the diff too."""
        return bool(self.moved.let_in) or any(rel in self.touched for rel in self.moved.left_out)


def _path_reading(
    anchor: Anchor, own: frozenset[str], head: Side, base: Side, diff: Diff
) -> _PathReading:
    moved = exclusion_change(anchor.value, base, head).less(own)
    stood, stands = base.stands_on(anchor.value), head.stands_on(anchor.value)
    changed = tuple(
        sorted(
            rel
            for rel in diff.index.matching(anchor.value)
            if rel not in own
            and stood(rel)
            and (stands(rel) or rel in moved.gone)
            and file_changed(rel, head, base)
        )
    )
    touched = frozenset(
        rel
        for rel in moved.left_out + moved.let_in
        if rel in diff.paths and file_changed(rel, head, base)
    )
    return _PathReading(changed, moved, touched)


@dataclass(frozen=True)
class _Question:
    """Something in the diff the artefact must answer."""

    subject: str  # how the finding's message opens
    anchor: Anchor | None = None  # a changed anchor; None for the anchor list, a move or a let-in
    topic: str = "anchor"  # what it asks about: `anchor`, `anchors`, `place` or `let-in`

    @property
    def key(self) -> tuple[str, Anchor | None]:
        return (self.topic, self.anchor)


# What a file an exclusion change names says of itself when the diff changes it too.
_ALSO_CHANGED = "which this diff also changes"


@dataclass(frozen=True)
class _Wording:
    """How a question names the earlier state it compares head with: the base, or the
    revalidation point of an `at` the diff writes back (COR-050 point 6)."""

    where: str = "in this diff"  # `changed <where>`
    stood: str = "at the base"  # where a widening's files stood
    unchanged: str = "in this diff"  # over what they did not change
    also: str = _ALSO_CHANGED  # a widened file that changed too
    let_in: str = "this diff's `friction.exclude` lets it back in"


_AGAINST_BASE = _Wording()


def _anchor_question(
    anchor: Anchor,
    own: frozenset[str],
    head: Side,
    base: Side,
    diff: Diff,
    kinds: AnchorKinds,
    wording: _Wording = _AGAINST_BASE,
) -> tuple[_Question | None, str | None]:
    """What the diff asks of a live anchor, or `None`, and for a path anchor what the
    diff's widening of `friction.exclude` took from it when that asks nothing — the
    message of a `left-out` finding (COR-050 points 5 and 7).

    A path anchor's changed files and its exclusion change are both named: a
    widening never hides a change to the same anchor. The exclusion change is a
    question where it narrows, or where a file it leaves out changes in the
    diff too (`_PathReading.asks`); a widening over files the diff leaves alone
    is reported, never owed — what changed under them before the diff is the
    whole-repository check's, as friction already there always is. An anchor
    of a registered kind is asked when the diff changed the content of a file
    its resolver says it stands on, its artefact's own file left out, as a
    path anchor's is; exclusions cover path anchors alone, as for a record.
    `base` is the earlier state, `diff` the diff from it, and `wording` how the
    question names it.
    """
    where = wording.where
    if anchor.kind not in CORE_ANCHOR_KINDS:
        changed = tuple(
            rel
            for rel in kinds.files(anchor)
            if rel not in own and (entry := diff.by_path.get(rel)) is not None
            if entry.changes_content and file_changed(rel, head, base, entry.old_path)
        )
        if not changed:
            return None, None
        return _Question(f"changed {where} ({_listed(changed)})", anchor), None
    if anchor.kind != "path":
        if not _anchor_changed(anchor, own, head, base, diff):
            return None, None
        note = retired_note(anchor, head)
        return _Question(f"changed {where}" + (f" ({note})" if note else ""), anchor), None
    reading = _path_reading(anchor, own, head, base, diff)
    moved = reading.moved
    if not reading.asks:
        note = left_out_message(moved.left_out, wording.stood, wording.unchanged) if moved else None
        question = _Question(f"changed {where}", anchor) if reading.changed else None
        return question, note
    described = moved.describe(dict.fromkeys(reading.touched, wording.also))
    if reading.changed:
        subject = (
            f"changed {where} ({_listed(reading.changed)}), and `friction.exclude` "
            f"changed over it ({described})"
        )
    else:
        subject = f"`friction.exclude` changed over it {where} ({described})"
    return _Question(subject, anchor), None


def _questions(
    artefact: Artefact,
    before: Artefact,
    resolving: Collection[Anchor],
    head: Side,
    earlier: Side,
    diff: Diff,
    kinds: AnchorKinds,
    wording: _Wording,
) -> tuple[list[_Question], list[tuple[Anchor, str]]]:
    """What the diff from an earlier state asks one artefact — `before` is the artefact
    as `earlier` holds it — and, per path anchor, what a widening of `friction.exclude`
    took from it without asking (COR-050 points 5 to 7).

    Each anchor the artefact kept from `before` and that resolves at head
    (`resolving`) is asked where it changed (`_anchor_question`); a changed
    anchor list, a move and a let-in each need a revalidation. An artefact
    under an excluded path at head owes no answer, so nothing asks it anything,
    nor does one the project receives by sync (COR-062 point 9).
    """
    if artefact.owes_no_answer:
        return [], []
    questions: list[_Question] = []
    notes: list[tuple[Anchor, str]] = []
    own = frozenset({artefact.path, before.path})
    earlier_anchors = frozenset(anchors_of(before))
    for anchor in anchors_of(artefact):
        if anchor not in resolving or anchor not in earlier_anchors:
            continue
        question, note = _anchor_question(anchor, own, head, earlier, diff, kinds, wording)
        if question is not None:
            questions.append(question)
        if note is not None:
            notes.append((anchor, note))
    if frozenset(anchors_of(artefact)) != earlier_anchors:
        questions.append(_Question(f"its anchor list changed {wording.where}", topic="anchors"))
    if before.location != artefact.location:
        questions.append(
            _Question(f"it moved here from {before.location} {wording.where}", topic="place")
        )
    if earlier.excluded(before.path):
        questions.append(_Question(wording.let_in, topic="let-in"))
    return questions, notes


# --- the history behind the base ----------------------------------------------------


@dataclass(frozen=True)
class _Point:
    """A revalidation point of an `at` the diff writes back, read as the check reads its
    base: the artefact as it held it, that commit's side, and the diff from it to head."""

    index: int  # its log index in the history behind the base
    commit: Commit
    before: Artefact
    side: Side
    diff: Diff

    @property
    def wording(self) -> _Wording:
        where = (
            f"since its revalidation point {self.commit.short} ({self.commit.day}), whose "
            f"`at` this diff writes back"
        )
        return _Wording(
            where=where,
            stood="at its revalidation point",
            unchanged="since",
            also="which changed since too",
            let_in=f"`friction.exclude` lets it back in {where}",
        )


@dataclass(frozen=True)
class _WrittenBack:
    """An `at` the diff writes back: a value the artefact carried before (COR-050 point 3).

    `points` are that value's revalidation points; empty where a shallow
    clone is cut where the file already carried it — the value answers
    nothing, and the artefact is judged against the base.
    """

    points: tuple[_Point, ...]


@dataclass(frozen=True)
class _PutBack:
    """A deferral the diff writes that keeps earlier points: one that puts back an anchor
    and a reason the artefact carried before keeps the point of the entry it puts back
    (COR-050 point 4), and one in an answer file that replaces deferrals of its anchor
    it read keeps theirs (COR-062 point 6). `points` is empty where they lie beyond a
    shallow clone; `commit` is the newest point's. `reachable`: a revalidation point
    may reach them — by ancestry for a block, and for an answer file only where a live
    revalidation keeps the deferral or read its file (COR-062 point 5)."""

    points: tuple[int, ...]
    commit: Commit | None
    reachable: bool = True


def _same_file(artefact: Artefact, before: Artefact, diff: Diff) -> bool:
    """Whether head's artefact lives in its base counterpart's file — the same file, or
    one the diff renamed — so the file's history behind the base is the artefact's.
    An entry moved to another collection file, a document matched by its own id
    across a move git did not pair, and an artefact of the other kind — an entry
    that became a document, even in the file git paired with its collection —
    start their history at the move (COR-050 point 3), as `check --all` reads it."""
    same = diff.renamed_from.get(artefact.path, artefact.path) == before.path
    return same and artefact.kind is before.kind


class _Behind:
    """The history behind the base, read only where a change alters an artefact's answers
    or brings a deferral back (COR-050 point 6): the one log from the base
    (`read_history`), read once per run, and the walk `check --all` makes
    (`friction_history.Walker`). In a shallow clone each artefact read without history
    beyond the cut is listed (`cut`).

    **Across homes** (COR-062 point 6). Where a commit behind the base touched the
    answer folder (`folder_touched`, one `git log` asking), a value or a deferral
    an answer file named the artefact with may have been carried there: the walk
    then reads both homes (`answer_files.AnswerHistory`). Where none did, every answer
    behind the base is in a block, and the reading is the block's alone.
    """

    def __init__(self, root: Path, base: BaseState, named: HeadState | None, head: Side) -> None:
        self._root = root
        self._base = base
        self._named = named
        self._head = head
        self.shallow = bool(shallow_commits(root))
        self.cut: list[str] = []
        self._blobs: BlobReader | None = None
        self._walker: Walker | None = None
        self._states: dict[str, tuple[Side, Diff]] = {}
        self._folder: bool | None = None
        self._parsed: ParsedFiles | None = None
        self._answers: AnswerHistory | None = None
        self._base_answers: StateAnswers | None = None

    def close(self) -> None:
        if self._blobs is not None:
            self._blobs.close()

    @property
    def walker(self) -> Walker:
        if self._walker is None:
            history = read_history(self._root, self._base.commit)
            self._blobs = BlobReader(self._root)
            self._walker = Walker(history, self._blobs)
        return self._walker

    @property
    def blobs(self) -> BlobReader:
        """The one `git cat-file --batch` reader of the run, started with the walk."""
        self.walker  # noqa: B018 — reading it starts the reader
        assert self._blobs is not None
        return self._blobs

    @property
    def parsed(self) -> ParsedFiles:
        """The answer files the run has parsed, those of every state and history it reads."""
        if self._parsed is None:
            self._parsed = ParsedFiles(self.blobs)
        return self._parsed

    @property
    def answers(self) -> AnswerHistory:
        """The answer files through the history behind the base, beside each artefact's
        block (COR-062 point 6), read with the walk."""
        if self._answers is None:
            self._answers = AnswerHistory(self.walker.history, self.walker, self.blobs, self.parsed)
        return self._answers

    def base_answers(self) -> StateAnswers:
        """The base's answer files, judged with the history behind it, read once. The base
        is history: an artefact whose block holds answers there is read from its block, as
        the base was read when it was made (COR-062 point 1)."""
        if self._base_answers is None:
            self._base_answers = self.answers.head(self._base.commit, history=True)
        return self._base_answers

    @property
    def folder_touched(self) -> bool:
        """Whether a commit behind the base touched the answer folder: one `git log`, asked
        once. Where none did, no answer file ever named an artefact there."""
        if self._folder is None:
            listed = run_git(
                self._root,
                "log",
                "-1",
                "--format=%H",
                self._base.commit,
                "--",
                answer_files.FOLDER,
            ).stdout
            self._folder = bool(listed.strip())
        return self._folder

    def across(self, before: Artefact) -> bool:
        """Whether an answer file behind the base ever named `before`: its answers' history
        is then read in both homes."""
        return self.folder_touched and self.answers.ever_named(before)

    def carried(self, before: Artefact, value: Any) -> Carried:
        """Where the artefact's answers behind the base first carried `value`, in either
        home (`AnswerHistory.carried`); the block's walk alone where no answer file ever
        named it (`Walker.carried`)."""
        if self.across(before):
            return self.answers.carried(before, value)
        return self.walker.carried(before, value)

    def value_back(
        self, artefact: Artefact, before: Artefact, values: Iterable[Any]
    ) -> _WrittenBack | None:
        """Where the head's live revalidations carry `values` the base's do not, read from
        answer files, whether the artefact's answers carried them before (COR-050 point 3,
        COR-062 point 8): `None` where none of them was, so each is new; else every point
        of each — the block's own marker, `None` meaning no live revalidation, judged
        against the commit that first introduced the block. Empty where one lies beyond
        a shallow clone: then the artefact is judged against the base."""
        points: dict[int, None] = {}
        for value in values:
            found = self.carried(before, BLOCK if value is None else value)
            if found.cut:
                self._note_cut(artefact)
            if found.unreachable:
                return _WrittenBack(())
            points.update(dict.fromkeys(found.points))
        if not points:
            return None
        return _WrittenBack(tuple(self._point(index, before) for index in sorted(points)))

    def _note_cut(self, artefact: Artefact) -> None:
        if artefact.location not in self.cut:
            self.cut.append(artefact.location)

    def _point(self, index: int, before: Artefact) -> _Point:
        """The revalidation point at `index`: the artefact as that commit held it, read from
        its file's version there, or, for a point an answer file made, from that commit's
        tree (COR-062 point 6)."""
        history = self.walker.history
        commit = history.commits[index]
        version = next((v for v in history.versions(before.path) if v.index == index), None)
        if version is not None:
            then = self.walker.same_at(version, before)
        else:
            then = self.answers.artefact_at(before, commit.sha)
        side, diff = self.state(commit.sha)
        return _Point(index, commit, before if then is None else then, side, diff)

    def state(self, sha: str) -> tuple[Side, Diff]:
        """The commit `sha` read as the check reads its base, and the diff from it to head;
        exclusions that do not read there are read as head's."""
        found = self._states.get(sha)
        if found is None:
            tree = CommitTree(self._root, sha, self.blobs)
            side = Side(self._root, tree, discover_artefacts(self._root, tree=tree))
            if side.settings.exclude_unreadable is not None:
                side = side.read_under(self._head.settings)
            found = self._states[sha] = (side, read_diff(self._root, sha, self._named))
        return found

    def kept_back(
        self, points: Sequence[int], *, unreachable: bool, reachable: bool = True
    ) -> _PutBack | None:
        """A deferral that keeps `points` (`_PutBack`): `None` where it keeps none, so it
        is new; empty where they lie beyond a shallow clone."""
        if unreachable:
            return _PutBack((), None, reachable)
        if not points:
            return None
        newest = min(points)  # the log lists the newest commit first
        return _PutBack(tuple(points), self.walker.history.commits[newest], reachable)

    def points_of(self, before: Artefact) -> tuple[int, ...]:
        """The revalidation points of the `at` the base carries."""
        at = parsed_at(before)
        return self.carried(before, BLOCK if at is None else at).points

    def reaches(self, points: Sequence[int], index: int) -> bool:
        return index in self.walker.history.reached(points)

    def differs_since(
        self,
        index: int,
        anchor: Anchor,
        own: frozenset[str],
        head: Side,
        kinds: AnchorKinds,
    ) -> bool:
        """Whether `anchor` at head differs from what it stood on at the commit at
        `index` (COR-050 point 5), read as the check reads a change from its base."""
        side, diff = self.state(self.walker.history.commits[index].sha)
        question, _note = _anchor_question(anchor, own, head, side, diff, kinds)
        return question is not None


@dataclass(frozen=True)
class _Trigger:
    """A target a triggered link asks after (COR-050 point 16): the fields of the links
    listing it, the fields of the links that take it as none of their fields lists it
    (`left_out`), and the trigger fields the diff changed."""

    anchor: Anchor
    links: tuple[str, ...]
    fields: tuple[str, ...]
    left_out: tuple[str, ...] = ()


def _triggers(
    artefact: Artefact,
    before: Artefact | None,
    links: Sequence[RevisitLink],
    resolving: Collection[Anchor],
) -> tuple[_Trigger, ...]:
    """The targets the diff asks the source `artefact` to revisit (COR-050 point 16), in
    the order its links and their targets are written.

    A link is triggered when one of its trigger fields differs, parsed, between
    the base counterpart `before` and head — absent at one side and present at
    the other included. A source new in the diff triggers nothing, nor one under
    an excluded path at head, nor one received by sync (COR-062 point 9); a
    removed one is no head artefact. A triggered
    link asks after each target it lists at both sides that resolves at head
    (`resolving`): one it lists anew was linked against the new state, and a dead
    one is a dead anchor already.
    """
    if before is None or artefact.owes_no_answer:
        return ()
    found: dict[Anchor, tuple[dict[str, None], dict[str, None], dict[str, None]]] = {}
    for link in links:
        changed = [f for f in link.when if own_field(artefact, f) != own_field(before, f)]
        if not changed:
            continue
        earlier = frozenset(link_targets(before, link))
        for anchor in link_targets(artefact, link):
            if anchor not in earlier or anchor not in resolving:
                continue
            names, fields, left_out = found.setdefault(anchor, ({}, {}, {}))
            if link.targets is not None:
                names[link.targets] = None
            else:
                left_out.update(dict.fromkeys(link.all_but))
            fields.update(dict.fromkeys(changed))
    return tuple(
        _Trigger(anchor, tuple(names), tuple(fields), tuple(left_out))
        for anchor, (names, fields, left_out) in found.items()
    )


#: The outcomes a revisit entry may give (COR-050 point 16): friction's own, but
#: `updated`, which a target answers by changing in the diff.
REVISIT_OUTCOMES: tuple[str, ...] = (Answer.UNCHANGED.value, Answer.DEFERRED.value)


@dataclass(frozen=True)
class WrittenRevisit:
    """A revisit entry the diff wrote (`revisits_written`): the entry, and whether its
    reason is new — not among the base's reasons for its target. Only an entry with a
    new reason answers (COR-050 point 16): one whose outcome alone changed is edited."""

    entry: Revisit
    new_reason: bool
    file: str | None = None  # the file it is in: the artefact's, or an answer file


def _fields_named(fields: Sequence[str]) -> str:
    """Trigger or link fields as a finding names them: `` `statement` and `measure` ``."""
    return fields_named(fields)


def _taken(trigger: _Trigger) -> str:
    """How the triggered links take the target, as a finding says it: `` `verified-by`
    lists this target ``, `` the link takes every anchor `actors` and `refines` do not
    list, this target among them ``, or both, joined by "and" (COR-050 point 16)."""
    said: list[str] = []
    if trigger.links:
        lists = "lists" if len(trigger.links) == 1 else "list"
        said.append(f"{_fields_named(trigger.links)} {lists} this target")
    if trigger.left_out:
        verb = "does" if len(trigger.left_out) == 1 else "do"
        among = "it among them" if said else "this target among them"
        said.append(
            f"the link takes every anchor {_fields_named(trigger.left_out)} {verb} not list, "
            f"{among}"
        )
    return ", and ".join(said)


def _revisit_findings(
    artefact: Artefact,
    before: Artefact | None,
    triggers: Sequence[_Trigger],
    own: frozenset[str],
    head: Side,
    base: Side,
    diff: Diff,
    kinds: AnchorKinds,
    revisits: Sequence[WrittenRevisit],
) -> tuple[list[Finding], tuple[Anchor, ...]]:
    """The findings on each target the diff asks the source to revisit (COR-050 points 12
    and 16), and the targets the diff answered by changing them. `revisits` are the
    revisit entries the change wrote on the source (`revisits_written`, or an answer
    file's, `_FileReading.revisits`).

    A target is revisited when what it stands on differs between the base and
    head, by point 5's rule (`_anchor_question`, the source's own file left out),
    or when a revisit entry the diff wrote names it with an outcome of
    `REVISIT_OUTCOMES` and a new reason — `revisited`, never failing. A target with
    neither is `unrevisited`, which enforcing mode fails on. An entry whose outcome
    alone changed answers nothing: an old reason would answer a new change.
    """
    written: dict[Anchor, Revisit] = {}
    for found in revisits:
        if found.new_reason:
            written.setdefault(found.entry.anchor, found.entry)
    findings: list[Finding] = []
    changed: list[Anchor] = []
    for trigger in triggers:
        anchor = trigger.anchor
        subject = f"its {_fields_named(trigger.fields)} changed in this diff, and {_taken(trigger)}"
        question, _note = _anchor_question(anchor, own, head, base, diff, kinds)
        entry = written.get(anchor)
        if question is not None:
            kind, answer = FindingKind.REVISITED, Answer.UPDATED
            changed.append(anchor)
            message = f"{subject}; revisited: the target changed in this diff"
        elif entry is not None and entry.outcome in REVISIT_OUTCOMES and entry.reason:
            kind, answer = FindingKind.REVISITED, Answer(entry.outcome)
            message = f"{subject}; revisited: {entry.outcome} — {entry.reason}"
        else:
            kind, answer = FindingKind.UNREVISITED, None
            message = (
                f"{subject}, which neither changed in this diff nor carries an answer: change "
                f"it, or record on the source why it still stands (`unchanged`) or which "
                f"follow-up revisits it (`deferred`) in `revisited`"
            )
        findings.append(Finding(kind, message, artefact.id, artefact.location, anchor, answer))
    return findings, tuple(changed)


@dataclass(frozen=True)
class _Judged:
    """What the answers list reads of `_judge`'s reading of one artefact: the
    revalidation as judged, whether its `at` is written back — a value it carried
    before, never an `at` removed — the deferrals put back, those that answered a
    question, and the anchors the diff from the base changed under it (`changed`),
    each once in the order the diff asks them. Against the base always: an `at`
    written back is judged against earlier points, whose questions can name an
    anchor this change never touched. `triggers` are the targets the diff asked
    the source to revisit, and `changed_targets` those the diff answered by
    changing them (COR-050 point 16)."""

    revalidation: _Revalidation | None = None
    written_back: bool = False
    put_back: frozenset[Anchor] = frozenset()
    covering: frozenset[Anchor] = frozenset()
    changed: tuple[Anchor, ...] = ()
    triggers: tuple[_Trigger, ...] = ()
    changed_targets: tuple[Anchor, ...] = ()
    revisits: tuple[WrittenRevisit, ...] = ()  # the revisit entries the change wrote


#: An artefact's answers where it has none: at the base where it has no counterpart there,
#: and at head where the change holds no answer file.
_NO_ANSWERS = Answers(
    FILES_HOME, liveness=liveness((), frozenset(), lambda _reader, _names: frozenset())
)


class _FileReading:
    """An artefact's answers read from answer files at head (COR-062 point 1): the reading
    of every artefact carrying the block (`_ChangeAnswers.reading`).

    The change's answers are the live ones at head in the answer files it wrote —
    added, never put back (`_ChangeAnswers.wrote`) — save those moved word for
    word out of the base's block (`moves`; COR-062 point 3), which write no answer.
    The base's answers are the base's live ones, from its block or its answer files
    (`StateAnswers.answers`). Against them, as COR-050 point 5 judges:

    - **The revalidation** (`own`, `judged_rev`). One with a value the base's live
      revalidations do not carry answers where its value is new behind the base, in
      either home (`_Behind.value_back`): `updated` with a content change,
      `unchanged` without one and with an `unchanged-because` that differs from each
      revalidation it read (COR-062 point 5), else a bump. One whose value the
      artefact's answers carried before is written back and answers nothing. One
      the base's live revalidations carry is no new value. With none of the
      change's own, where the live revalidations at head differ from the base's —
      an answer file removed brings back one it replaced (COR-062 point 8) — the
      artefact is judged against their points, as a value written back is.
    - **Deferrals** (`mine`, `introduced`, `kept`). A deferral of the change is new,
      covering its anchor as it stands at head, unless it replaces deferrals of its
      anchor it read, keeping their points, or puts back an anchor and a reason
      the artefact carried before, keeping that one's (COR-062 point 6;
      `AnswerHistory.deferral_points`). A revalidation reaches it only where a live
      one keeps it or read its file (`Liveness.kept`). Every other live deferral is
      kept from the base.
    - **Revisit entries** (`revisits`). One of the change answers its target where
      its reason differs from each entry it replaces (COR-062 point 5). One that
      repeats such an entry's words is not written.
    """

    def __init__(
        self,
        artefact: Artefact,
        before: Artefact | None,
        change: _ChangeAnswers,
        behind: _Behind,
    ) -> None:
        self.artefact = artefact
        self.before = before
        self._behind = behind
        # Its history starts again at a move the change makes (`_same_file`): no value or
        # deferral it carries is one its history carried before (COR-050 point 3).
        self._starts_again = before is not None and not _same_file(artefact, before, change.diff)
        head = change.head_answers(artefact)
        assert head.liveness is not None  # read from answer files
        self.head = head
        self.judged: Liveness = head.liveness
        self.base = change.base_answers(before)
        self.moves: dict[Entry, Moved] = {
            e: moved(e, self.base) for e in self.judged.entries if change.wrote(e.file)
        }
        self.base_values = frozenset(r.at for r in self.base.revalidations)
        self.base_deferred = frozenset(d.anchor for d in self.base.deferrals)
        self.own: tuple[Entry, ...] = tuple(
            e
            for e in self.judged.revalidations
            if e in self.moves and not self.moves[e].revalidation
        )
        self.judged_rev: Entry | None = next(
            (e for e in self.own if _value(e) not in self.base_values),
            self.own[0] if self.own else None,
        )
        self.mine: tuple[tuple[Entry, Deferment], ...] = tuple(
            (e, d)
            for e, d in self.judged.deferrals
            if e in self.moves and d.index not in self.moves[e].deferrals
        )
        self.introduced = frozenset(d.anchor for _e, d in self.mine)
        self.kept = frozenset(d.anchor for e, d in self.judged.deferrals if (e, d) not in self.mine)
        self._backs: dict[tuple[Entry, Deferment], _PutBack | None] = {}
        self._values: dict[Any, _WrittenBack | None] = {}

    # --- the revalidation ------------------------------------------------------------

    def _value_back(self, value: Any) -> _WrittenBack | None:
        if self._starts_again:
            return None
        if value not in self._values:
            assert self.before is not None
            self._values[value] = self._behind.value_back(self.artefact, self.before, (value,))
        return self._values[value]

    def written_back(self) -> _WrittenBack | None:
        if self._starts_again:
            return None
        rev = self.judged_rev
        if rev is not None:
            value = _value(rev)
            return None if value in self.base_values else self._value_back(value)
        at_head = frozenset(_value(e) for e in self.judged.revalidations)
        if at_head == self.base_values:
            return None
        assert self.before is not None
        found = self._behind.value_back(self.artefact, self.before, at_head or (None,))
        return _WrittenBack(()) if found is None else found

    def wrote_back(self, written: _WrittenBack | None) -> bool:
        return written is not None and self.judged_rev is not None

    def revalidation(self) -> _Revalidation | None:
        return None if self.judged_rev is None else self._verdict(self.judged_rev)

    def _verdict(self, entry: Entry) -> _Revalidation | None:
        """What the change's revalidation in `entry` answers, its value new (COR-050 point
        5); `None` where the base's live revalidations carry its value."""
        rev = entry.revalidation
        assert rev is not None and self.before is not None
        if rev.at in self.base_values:
            return None
        changed = content_differs(self.artefact, self.before)
        if rev.outcome == Answer.UPDATED.value:
            if changed:
                return _Revalidation(Answer.UPDATED)
            return _Revalidation(
                None, "`at` changed with `outcome: updated`, but the content did not change"
            )
        if rev.outcome == Answer.UNCHANGED.value:
            if changed:
                return _Revalidation(
                    None, "`at` changed with `outcome: unchanged`, but the content changed"
                )
            if rev.because is None or rev.because in self.read_becauses(entry):
                return _Revalidation(
                    None,
                    "`at` changed with `outcome: unchanged`, but `unchanged-because` is the "
                    "same as that of a revalidation it read — say why the content holds "
                    "against this change",
                )
            return _Revalidation(Answer.UNCHANGED)
        return _Revalidation(None, "`at` changed without an `outcome` of `updated` or `unchanged`")

    def read_becauses(self, entry: Entry) -> frozenset[str | None]:
        """The `unchanged-because` of each revalidation on the artefact the entry read
        (COR-062 point 5), and the base's block's while the base reads it from there."""
        read = self.judged.reads.get(entry, frozenset())
        found: set[str | None] = {
            other.revalidation.because
            for other in self.judged.entries
            if other.file != entry.file and other.file in read and other.revalidation is not None
        }
        if self.base.home == BLOCK_HOME:
            found.update(r.because for r in self.base.revalidations)
        return frozenset(found)

    def status(self, entry: Entry) -> AnswerStatus:
        """How the answers list gives the change's revalidation in `entry`."""
        if _value(entry) in self.base_values:
            return AnswerStatus.EDITED
        if self._value_back(_value(entry)) is not None:
            return AnswerStatus.WRITTEN_BACK
        verdict = self._verdict(entry)
        if verdict is None:
            return AnswerStatus.EDITED
        return AnswerStatus.BUMP if verdict.answer is None else AnswerStatus.STANDS

    def replaces_apart(self, entry: Entry) -> tuple[str, ...]:
        """The answer files of the revalidations answered apart at the base that the
        revalidation in `entry` replaces, reading both of a pair (COR-062 point 7)."""
        read = self.judged.reads.get(entry, frozenset())
        return tuple(sorted({f for pair in self.base.apart if set(pair) <= read for f in pair}))

    # --- deferrals -------------------------------------------------------------------

    def back_of(self, entry: Entry, deferral: Deferment) -> _PutBack | None:
        """The points a live deferral at head keeps (`_PutBack`), or `None` where it keeps
        none, so it is new (COR-062 point 6)."""
        if self._starts_again:
            return None
        key = (entry, deferral)
        if key not in self._backs:
            assert self.before is not None
            points, unreachable = self._behind.answers.deferral_points(
                self.before, self.judged, entry, deferral
            )
            self._backs[key] = self._behind.kept_back(
                points, unreachable=unreachable, reachable=key in self.judged.kept
            )
        return self._backs[key]

    def put_back(self, anchor: Anchor) -> _PutBack | None:
        backs = [self.back_of(e, d) for e, d in self.mine if d.anchor == anchor]
        found = [back for back in backs if back is not None]
        if not backs or len(found) < len(backs):
            return None  # one of them is new: it covers the anchor as it stands at head
        return _joined(found)

    @property
    def put_backs(self) -> frozenset[Anchor]:
        return frozenset(
            d.anchor
            for e, d in self.mine
            if not self.judged.inherited(e, d) and self.back_of(e, d) is not None
        )

    def kept_back(self, anchor: Anchor) -> _PutBack | None:
        found = [
            back
            for e, d in self.judged.deferrals
            if d.anchor == anchor and (e, d) not in self.mine
            if (back := self.back_of(e, d)) is not None
        ]
        return _joined(found) if found else None

    def base_points(self) -> tuple[int, ...]:
        assert self.before is not None
        if not self.base.from_files:
            return self._behind.points_of(self.before)
        return self._behind.answers.points(self.before, self.base).points.revalidations

    # --- words -----------------------------------------------------------------------

    def text(self, answer: Answer, anchor: Anchor | None = None) -> str:
        if answer is Answer.UNCHANGED and self.judged_rev is not None:
            rev = self.judged_rev.revalidation
            return f"unchanged — {None if rev is None else rev.because}"
        if answer is Answer.DEFERRED and anchor is not None:
            reason = next((d.reason for _e, d in self.mine if d.anchor == anchor), None)
            return f"deferred — {reason}" if reason else "deferred"
        return answer.value

    def revisits(self) -> list[WrittenRevisit]:
        found: list[WrittenRevisit] = []
        for entry, revisit in self.judged.revisits:
            if entry not in self.moves or revisit.index in self.moves[entry].revisits:
                continue
            read = self.judged.reads.get(entry, frozenset())
            replaced = [
                other
                for o in self.judged.entries
                if o.file != entry.file and o.file in read
                for other in o.revisits
                if other.anchor == revisit.anchor
            ]
            if self.base.home == BLOCK_HOME:
                words = [
                    (b.outcome, b.reason) for b in self.base.revisits if b.anchor == revisit.anchor
                ]
            else:
                words = []
            words.extend((r.outcome, r.reason) for r in replaced)
            if (revisit.outcome, revisit.reason) in words:
                continue  # it repeats an entry it replaces: nothing written
            found.append(
                WrittenRevisit(
                    Revisit(revisit.index, revisit.anchor, revisit.outcome, revisit.reason),
                    revisit.reason not in {reason for _outcome, reason in words},
                    path_of(entry.file),
                )
            )
        return found

    def entries(self) -> tuple[Entry, ...]:
        """The change's entries naming the artefact that hold an answer live at head."""
        live = set(self.judged.revalidations)
        live.update(e for e, _d in self.judged.deferrals)
        live.update(e for e, _r in self.judged.revisits)
        return tuple(e for e in self.judged.entries if e in self.moves and e in live)


def _value(entry: Entry) -> Any:
    """The parsed `at` of the revalidation in `entry`."""
    return None if entry.revalidation is None else entry.revalidation.at


def _joined(backs: Sequence[_PutBack]) -> _PutBack:
    """Several deferrals' kept points as one: every point, the newest point's commit, and
    reachable where any is (COR-062 point 7: each deferral made apart adds its point)."""
    points = tuple(sorted({p for back in backs for p in back.points}))
    newest = next(
        (back.commit for back in backs if points and back.points and min(back.points) == points[0]),
        None,
    )
    return _PutBack(points, newest, any(back.reachable for back in backs))


def _judge(
    artefact: Artefact,
    before: Artefact | None,
    head: Side,
    base: Side,
    diff: Diff,
    kinds: AnchorKinds,
    resolved_at_base: Callable[[str], bool],
    behind: _Behind,
    links: Sequence[RevisitLink],
    answers: _FileReading,
) -> tuple[list[Finding], list[_Question], _Judged]:
    """The findings about one head artefact carrying the `friction` block, the questions
    the diff asked it — none for a new or an excluded one — and what the answers list
    reads of the judgement (`_written_file_answers`).

    Its answers are read from the answer files at head, against its answers at the
    base (`answers`, `_FileReading`; COR-062 point 1).

    Last, the targets of the `links` its places declare that the diff asks it to
    revisit (COR-050 point 16; `_triggers`, `_revisit_findings`), judged against
    the base whatever its `at` says: the question is about this diff.

    An artefact under an excluded path at head owes no answer (COR-050 point
    7), as the whole-repository check never judges one stale: nothing in the
    diff asks it anything, and what it declares is still checked — the dead
    anchors and unresolved kinds of the diff — as is a change of its `at`,
    judged like any other, so a marker bumped while excluded is a bump. One
    the diff's `friction.exclude` lets back in must revalidate in the same
    change, as a moved one must (point 3): the base never asked it anything.

    An `at` the diff writes back (point 3; `_FileReading.written_back`) answers
    nothing and is no bump: the artefact is judged against that value's
    revalidation points instead of the base, asked about an anchor only where
    it differs, as a whole, from what it stood on at every point
    (`changed_since`, the rule `check --all` judges by), with the left-out
    notes of every point. A deferral answers a question where it covers the
    anchor (point 4; `covers`).
    """

    def finding(
        kind: FindingKind, message: str, anchor: Anchor | None = None, answer: Answer | None = None
    ) -> Finding:
        return Finding(kind, message, artefact.id, artefact.location, anchor, answer)

    base_anchors = frozenset(anchors_of(before)) if before is not None else frozenset[Anchor]()
    findings: list[Finding] = []
    resolving: set[Anchor] = set()  # the anchors that resolve at head
    for anchor in anchors_of(artefact):
        added = anchor not in base_anchors
        problem = _anchor_problem(anchor, added, head, base, kinds, resolved_at_base)
        if problem is None:
            resolving.add(anchor)
        else:
            kind, message = problem
            if message is not None:
                findings.append(finding(kind, message, anchor))
        shared = _made_shared(anchor, added, head, base, diff)
        if shared is not None:
            findings.append(finding(FindingKind.SHARED_ID, shared, anchor))

    if before is None:
        if artefact.excluded:
            return findings, [], _Judged()
        message = "new in this diff: counts as revalidated"
        if any(u.path == artefact.path for u in base.discovery.unreadable):
            message += " (its base version's front matter does not parse, so there is no before)"
        findings.append(finding(FindingKind.ANSWERED, message, None, Answer.NEW))
        return findings, [], _Judged()

    written = answers.written_back()
    points = () if written is None else written.points
    if points:
        readings = [
            _questions(artefact, p.before, resolving, head, p.side, p.diff, kinds, p.wording)
            for p in points
        ]
        asked_at = [frozenset(q.key for q in found) for found, _notes in readings]
        questions = [
            q
            for q in readings[0][0]
            if changed_since(asked_at, lambda keys, key=q.key: key in keys)
        ]
        notes = list(dict.fromkeys(note for _asked, noted in readings for note in noted))
        revalidation = None
        against_base, _left_out = _questions(
            artefact, before, resolving, head, base, diff, kinds, _AGAINST_BASE
        )
    else:
        questions, notes = _questions(
            artefact, before, resolving, head, base, diff, kinds, _AGAINST_BASE
        )
        against_base = questions
        revalidation = None if written is not None else answers.revalidation()
    standing = revalidation.answer if revalidation is not None else None
    introduced, kept = answers.introduced, answers.kept
    own = frozenset({artefact.path, before.path})

    def covers(anchor: Anchor) -> bool:
        """Whether a deferral answers the question on `anchor` (COR-050 point 4).

        One introduced in the diff covers the anchor as it stands at head —
        unless it keeps earlier points: it puts back an entry the artefact
        carried before, or, in an answer file, replaces deferrals of its anchor
        it read (COR-062 point 6). Then, like any entry with its point behind
        the base, it covers the anchor only as it stood at one of those points,
        and nothing once a revalidation point reaches it — for an answer file,
        only where a live revalidation keeps the deferral or read its file
        (COR-062 point 5). An entry kept from the base answers nothing new
        against the base; against the point of a written-back `at`, it covers
        by the same rule.
        """
        if anchor in introduced:
            back = answers.put_back(anchor)
            if back is None:
                return True
        elif anchor in kept and points:
            back = answers.kept_back(anchor)
            if back is None:
                return False
        else:
            return False
        reaching = [p.index for p in points] if points else list(answers.base_points())
        for point in back.points:
            if back.reachable and behind.reaches(reaching, point):
                continue
            if not behind.differs_since(point, anchor, own, head, kinds):
                return True
        return False

    covering: set[Anchor] = set()
    for question in questions:
        anchor = question.anchor
        if standing is not None:
            answer = standing
        elif anchor is not None and covers(anchor):
            answer = Answer.DEFERRED
            covering.add(anchor)
        else:
            back = answers.put_back(anchor) if anchor in introduced else None
            message = _friction_message(
                question, deferral_predates=anchor in kept, back=back, written=bool(points)
            )
            findings.append(finding(FindingKind.FRICTION, message, anchor))
            continue
        message = f"{question.subject}; answered: {answers.text(answer, anchor)}"
        findings.append(finding(FindingKind.ANSWERED, message, anchor, answer))
    findings.extend(finding(FindingKind.LEFT_OUT, note, anchor) for anchor, note in notes)
    if revalidation is not None and revalidation.bump is not None:
        findings.append(finding(FindingKind.BUMP, revalidation.bump))
    if standing is not None and not questions:
        message = f"revalidated with no changed anchor: {answers.text(standing)}"
        findings.append(finding(FindingKind.REVALIDATED, message, None, standing))
    triggers = _triggers(artefact, before, links, resolving)
    revisits = tuple(answers.revisits())
    revisit_findings, changed_targets = _revisit_findings(
        artefact, before, triggers, own, head, base, diff, kinds, revisits
    )
    findings.extend(revisit_findings)
    judged = _Judged(
        revalidation,
        answers.wrote_back(written),
        answers.put_backs,
        frozenset(covering),
        tuple(dict.fromkeys(q.anchor for q in against_base if q.anchor is not None)),
        triggers,
        changed_targets,
        revisits,
    )
    return findings, questions, judged


def _anchor_problem(
    anchor: Anchor,
    added: bool,
    head: Side,
    base: Side,
    kinds: AnchorKinds,
    resolved_at_base: Callable[[str], bool],
) -> tuple[FindingKind, str | None] | None:
    """`None` when the anchor resolves at head; otherwise its finding kind and message.

    The message is `None` when the problem is not the diff's: an anchor that
    was already dead at the base is the whole-repository check's, not this
    check's (COR-050 points 7 and 12). A path anchor the diff's
    `friction.exclude` left standing on nothing says so: `…, excluded since
    this diff`.

    A kind nothing resolves at head is the diff's when the diff added the
    anchor, or kept it and took the kind's resolver away — the base could
    resolve the kind (`resolved_at_base`): the capability uninstalled, a
    second registrant added, the declaration or the leaf dropped. One the base
    could not resolve either was already there.

    An anchor of a registered kind is judged by its resolver's answer, which
    is the head's alone — what it stood on at the base is not known:

    - no answer fails closed, whoever added the anchor (`NO_ANSWER`): the
      check cannot tell whether the diff changed what it denotes, and never
      passes on that (COR-050 point 2);
    - an answer naming no file makes an anchor the diff added dead
      (`DEAD_ANCHOR`), and one it kept dead with nobody to lay it at
      (`DEAD_UNATTRIBUTED`) — reported, and failed only if `FAILING_KINDS`
      says so.
    """
    reason = kinds.unresolved(anchor.kind)
    if reason is not None:
        if added:
            return (
                FindingKind.UNRESOLVED_KIND,
                f"nothing installed resolves this kind: {reason}; the anchor was added in this "
                f"diff",
            )
        if resolved_at_base(anchor.kind):
            return (
                FindingKind.UNRESOLVED_KIND,
                f"nothing installed resolves this kind, and this diff took its resolver away: "
                f"{reason}",
            )
        return FindingKind.UNRESOLVED_KIND, None
    if anchor.kind not in CORE_ANCHOR_KINDS:
        resolution = kinds.resolve(anchor)
        if resolution.no_answer is not None:
            return (
                FindingKind.NO_ANSWER,
                f"its resolver gave no answer, so whether this diff changed what it denotes "
                f"cannot be told: {resolution.no_answer} — run again; if it gives none again, "
                f"`pkit sync`, or the resolver needs mending",
            )
        if resolution.paths:
            return None
        if added:
            return (
                FindingKind.DEAD_ANCHOR,
                f"{resolution.dead_reason}; the anchor was added in this diff",
            )
        return (
            FindingKind.DEAD_UNATTRIBUTED,
            f"{resolution.dead_reason}; whether this diff removed what it denoted "
            "cannot be told — the whole-repository check reports it as dead",
        )
    if head.resolves(anchor):
        return None
    if added:
        return (
            FindingKind.DEAD_ANCHOR,
            f"{head.why_dead(anchor)}; the anchor was added in this diff",
        )
    if _made_ambiguous(anchor, head, base):
        given = "point its id" if anchor.kind == "record" else "heading its slug"
        return (
            FindingKind.DEAD_ANCHOR,
            f"{head.why_dead(anchor)}; the diff gave another {given}",
        )
    refused = _made_refused(anchor, head, base)
    if refused is not None:
        return (
            FindingKind.DEAD_ANCHOR,
            f"{head.why_dead(anchor)}; the diff made {refused}",
        )
    if base.resolves(anchor):
        if anchor.kind == "path" and exclusion_change(anchor.value, base, head).left_out:
            return FindingKind.DEAD_ANCHOR, f"{head.why_dead(anchor)}, excluded since this diff"
        if anchor.kind == "artefact" and head.part_of(anchor.value).target is not None:
            return (
                FindingKind.DEAD_ANCHOR,
                f"{head.why_dead(anchor)}; the diff renamed or removed its heading",
            )
        return (
            FindingKind.DEAD_ANCHOR,
            f"{head.why_dead(anchor)}; the diff removed or moved its target",
        )
    return FindingKind.DEAD_ANCHOR, None


def _made_refused(anchor: Anchor, head: Side, base: Side) -> str | None:
    """What the diff made of what an artefact anchor names, where that is why the anchor
    is refused at head and was not at the base (COR-050 point 12): `docs/terms.md a
    collection file`; else `None`."""
    if anchor.kind != "artefact":
        return None
    found = head.part_of(anchor.value)
    if found.state is not PartState.REFUSED or found.refusal is None:
        return None
    if base.part_of(anchor.value).state is PartState.REFUSED:
        return None
    return f"{found.name} {found.refusal.value}"


def _made_shared(anchor: Anchor, added: bool, head: Side, base: Side, diff: Diff) -> str | None:
    """The warning on an artefact anchor on an id two artefacts share at head, where the
    diff made it so (COR-050 points 7 and 12): it added the anchor; no two artefacts had
    the id at the base; or the artefact the anchor stands on — the first in walk order —
    differs between the base and head, a file renamed in the diff read as itself.
    Otherwise it is the whole-repository check's. It is given whatever else the anchor
    finds, and fails nothing."""
    if anchor.kind != "artefact":
        return None
    found = head.part_of(anchor.value)
    warning = found.shared_id
    if warning is None:
        return None
    if added:
        return f"{warning}; the anchor was added in this diff"
    before = base.part_of(anchor.value)
    if not before.namesakes:
        return f"{warning}; no two artefacts had the id at the base"
    if found.target is None or before.target is None:
        return None
    was = diff.renamed_from.get(found.target.path, found.target.path)
    if (was, found.target.id) != (before.target.path, before.target.id):
        return f"{warning}; the diff changed which of them it stands on"
    return None


def _made_ambiguous(anchor: Anchor, head: Side, base: Side) -> bool:
    """Whether the diff made an anchor on a record's point, or on a document's section,
    ambiguous (COR-050 point 12): two points share its id, or two headings its slug, at
    head and did not at the base, whether the anchor resolved there or was dead already."""
    if anchor.kind == "artefact":
        found = head.part_of(anchor.value)
        return (
            found.state is PartState.AMBIGUOUS
            and base.part_of(anchor.value).state is not PartState.AMBIGUOUS
        )
    if anchor.kind != "record":
        return False
    rel = head.record_path(anchor.value)
    found = None if rel is None else head.point_of(anchor, rel)
    if found is None or found.state is not PointState.AMBIGUOUS:
        return False
    before_rel = base.record_path(anchor.value)
    before = None if before_rel is None else base.point_of(anchor, before_rel)
    return before is None or before.state is not PointState.AMBIGUOUS


def _friction_message(
    question: _Question,
    *,
    deferral_predates: bool,
    back: _PutBack | None = None,
    written: bool = False,
) -> str:
    """What a question nothing answers says: a deferral put back covers only what the
    entry it puts back did (`back`), and a written-back `at` (`written`) answered only
    what its revalidation saw (COR-050 points 3 and 4)."""
    if question.anchor is None:
        return f"{question.subject}, which needs a revalidation (a new `at`) in the same change"
    if back is not None:
        since = "" if back.commit is None else f" (since {back.commit.short})"
        return (
            f"{question.subject} and carries no answer: its deferral repeats one it carried "
            f"before{since}, which covers only what that one did — revalidate the artefact, or "
            f"defer with a new reason"
        )
    if written:
        return (
            f"{question.subject} — that revalidation answered only what it saw; revalidate the "
            f"artefact, or defer the anchor"
        )
    if deferral_predates:
        return (
            f"{question.subject} and carries no answer: its deferral predates this diff, so it "
            f"covers only earlier changes — revalidate the artefact"
        )
    return f"{question.subject} and carries no answer: revalidate the artefact, or defer the anchor"


# --- the answers the change wrote ------------------------------------------------


#: A revalidation's outcomes (COR-050 point 3).
_OUTCOMES = (Answer.UPDATED.value, Answer.UNCHANGED.value)


def _written_revisits(
    artefact: Artefact,
    before: Artefact | None,
    judged: _Judged,
    links: Sequence[RevisitLink],
    written: Sequence[WrittenRevisit],
) -> list[WrittenAnswer]:
    """The revisits the change made on the artefact's targets (COR-050 points 12 and 16),
    sorted by target, each with the fields of the links listing its target at head, and
    the trigger fields the diff changed where one of them was triggered:

    - **A target the change answered by changing it**, outcome `updated`, with no
      words: it leaves no mark on the artefact, so the list is where the reviewer
      meets it. Always asked for.
    - **A revisit entry** the change wrote — new, or its outcome or reason
      rewritten — a target written twice, validation's error, listing each entry.
      One whose reason is new `stands`, and is asked for where its target owes
      an answer — a target of a link the diff triggered, whether the entry or
      the target's own change answered it — the first written for that target
      only (COR-050 point 16, "Who decides"). One whose outcome alone changed is
      `edited`, and answers nothing.

    `written` are the revisit entries the change wrote in answer files
    (`_FileReading.revisits`).
    """
    triggered = {trigger.anchor: trigger for trigger in judged.triggers}
    listing: dict[Anchor, dict[str, None]] = {}
    for link in links:
        for anchor in link_targets(artefact, link):
            names = listing.setdefault(anchor, {})
            if link.targets is not None:
                names[link.targets] = None

    def revisit(
        target: Anchor,
        outcome: str | None,
        reason: str | None,
        status: AnswerStatus,
        asked: bool,
        file: str | None = None,
    ) -> WrittenAnswer:
        trigger = triggered.get(target)
        return WrittenAnswer(
            artefact.id,
            artefact.location,
            REVISITED,
            None,
            reason,
            (),
            asked,
            status,
            new=before is None,
            outcome=outcome,
            target=target,
            links=tuple(listing.get(target, {})),
            fields=trigger.fields if trigger is not None else (),
            file=file,
        )

    found: list[tuple[Anchor, int, WrittenAnswer]] = [
        (target, 0, revisit(target, Answer.UPDATED.value, None, AnswerStatus.STANDS, True))
        for target in judged.changed_targets
    ]
    answered: set[Anchor] = set()
    for one in written:
        entry = one.entry
        target = entry.anchor
        asked = one.new_reason and target in triggered and target not in answered
        if asked:
            answered.add(target)
        status = AnswerStatus.STANDS if one.new_reason else AnswerStatus.EDITED
        found.append(
            (target, 1, revisit(target, entry.outcome, entry.reason, status, asked, one.file))
        )
    found.sort(key=lambda item: (item[0].kind, item[0].value, item[1]))
    return [answer for _target, _rank, answer in found]


def _written_file_answers(
    artefact: Artefact,
    before: Artefact | None,
    questions: Sequence[_Question],
    judged: _Judged,
    reading: _FileReading,
    links: Sequence[RevisitLink],
) -> tuple[list[WrittenAnswer], list[WrittenAnswer]]:
    """The answers the change wrote on one head artefact in answer files (COR-062 points 1
    and 3), and apart, those it moved out of the base's block word for word, read from
    the change's entries live at head (`_FileReading.entries`), in the order of their
    files, each with its file, with whether the diff asked for it and whether the check
    accepts it (`AnswerStatus`; COR-050 point 3 and Implications).

    - A **revalidation** is listed with its status (`_FileReading.status`): `stands`
      or a `bump` for a value new behind the base, `written-back` for one the
      artefact's answers carried before, `edited` for one the base's live
      revalidations carry. Each deferral its own entry keeps whose anchor the base
      defers is named with it, and so are the revalidations answered apart it
      replaces (`replaces_apart`). It is asked for where it stands and answers the
      diff's questions.
    - A **deferral** that replaces deferrals of its anchor it read keeps their point
      (COR-062 point 6): listed `edited` where its reason is new, else not at all,
      as a kept entry, one holding the reasons of two made apart included (COR-085
      point 1). Any other is introduced: flagged `put_back` where it puts
      back an anchor and a reason carried before, `written-back` where it then
      covers nothing. Of an anchor's deferrals introduced, the first is asked for
      where it answered a question.
    - A **reason for having no anchors** stays in the block, listed where it was
      added or differs. **Revisits** as `_written_revisits` gives them, from the
      entries the change wrote (`_FileReading.revisits`).
    - A **new** artefact lists only what carries words, never a bare `at`: nothing
      in it was asked for.
    - An answer **moved** out of the base's block asks nothing, and is listed apart.

    Each answer names the anchors the diff from the base changed that it is about
    (`changed`, read from `judged`): a revalidation every one, a deferral its own
    anchor where it is one. What the change removed is not listed here: each deferral
    it drops is in a list of its own (`friction_dropped`).
    """
    changed = judged.changed
    new = before is None

    def answer(
        kind: str | None,
        anchor: Anchor | None,
        reason: str | None,
        file: str,
        *,
        status: AnswerStatus = AnswerStatus.STANDS,
        asked: bool = False,
        kept: tuple[KeptDeferral, ...] = (),
        put_back: bool = False,
        replaces_apart: tuple[str, ...] = (),
        moved_out: bool = False,
    ) -> WrittenAnswer:
        about = ((anchor,) if anchor in changed else ()) if anchor is not None else changed
        return WrittenAnswer(
            artefact.id,
            artefact.location,
            kind,
            anchor,
            reason,
            kept,
            asked,
            status,
            new=new,
            put_back=put_back,
            changed=() if moved_out else about,
            file=file,
            replaces_apart=replaces_apart,
            moved=moved_out,
        )

    listed: list[WrittenAnswer] = []
    moved_out: list[WrittenAnswer] = []
    live_deferrals = set(reading.judged.deferrals)
    asked_for: set[Anchor] = set()
    for entry in reading.entries():
        moves = reading.moves[entry]
        file = path_of(entry.file)
        rev = entry.revalidation
        if rev is not None and entry in reading.judged.revalidations:
            outcome = rev.outcome if rev.outcome in _OUTCOMES else None
            if moves.revalidation:
                moved_out.append(answer(outcome, None, rev.because, file, moved_out=True))
            elif new:
                if rev.because is not None:
                    listed.append(answer(outcome, None, rev.because, file))
            else:
                status = reading.status(entry)
                kept = (
                    ()
                    if status is AnswerStatus.EDITED
                    else tuple(
                        KeptDeferral(d.anchor, d.reason)
                        for d in sorted(
                            entry.deferrals, key=lambda d: (d.anchor.kind, d.anchor.value)
                        )
                        if d.anchor in reading.base_deferred
                    )
                )
                listed.append(
                    answer(
                        outcome,
                        None,
                        rev.because,
                        file,
                        status=status,
                        asked=bool(questions)
                        and status is AnswerStatus.STANDS
                        and entry == reading.judged_rev,
                        kept=kept,
                        replaces_apart=reading.replaces_apart(entry),
                    )
                )
        for deferral in sorted(entry.deferrals, key=lambda d: (d.anchor.kind, d.anchor.value)):
            if (entry, deferral) not in live_deferrals:
                continue
            anchor = deferral.anchor
            if deferral.index in moves.deferrals:
                moved_out.append(
                    answer(Answer.DEFERRED.value, anchor, deferral.reason, file, moved_out=True)
                )
                continue
            if new:
                listed.append(answer(Answer.DEFERRED.value, anchor, deferral.reason, file))
                continue
            inherited = reading.judged.inherited(entry, deferral)
            if inherited:
                if not as_it_was(deferral.reason, [earlier.reason for _e, earlier in inherited]):
                    listed.append(
                        answer(
                            Answer.DEFERRED.value,
                            anchor,
                            deferral.reason,
                            file,
                            status=AnswerStatus.EDITED,
                        )
                    )
                continue
            put_back = reading.back_of(entry, deferral) is not None
            covering = anchor in judged.covering
            listed.append(
                answer(
                    Answer.DEFERRED.value,
                    anchor,
                    deferral.reason,
                    file,
                    status=(
                        AnswerStatus.WRITTEN_BACK
                        if put_back and not covering
                        else AnswerStatus.STANDS
                    ),
                    asked=covering and anchor not in asked_for,
                    put_back=put_back,
                )
            )
            asked_for.add(anchor)
        for revisit in entry.revisits:
            if revisit.index in moves.revisits:
                moved_out.append(
                    replace(
                        answer(REVISITED, None, revisit.reason, file, moved_out=True),
                        outcome=revisit.outcome,
                        target=revisit.anchor,
                    )
                )
    unanchored = artefact.unanchored_because
    if unanchored is not None and (before is None or unanchored != before.unanchored_because):
        listed.append(replace(answer(UNANCHORED, None, unanchored, artefact.path), changed=()))
    listed.extend(_written_revisits(artefact, before, judged, links, reading.revisits()))
    return listed, moved_out


# --- the answer files of the change ---------------------------------------------------


class _ChangeAnswers:
    """The answer files one run of the change check reads (COR-062; ADR-068 point 6).

    `active` where the diff touches the answer folder or either side holds an answer
    file; otherwise no artefact has an answer at head, the base's are its blocks', and
    nothing here reads a history. Each state's answer files are read once, as first asked
    for, each judged with the names history agrees with (`answer_files.HistoryNames`):

    - `head`: the state checked — the working tree, its uncommitted entries
      honoured by HEAD's files (`WorkingNames`), or the commit `--head` names —
      read with the head's history;
    - `base`: the merge-base's, read with the history behind it (`_Behind.answers`);
    - `own`: the change's own head's (`HeadState.own`), against which each answer
      the change adds is asked what it read: the head's where it is the commit
      checked, else that commit's, read with the head's history (COR-062 point 4);
    - `tip`: the base's tip's, where it is not the merge-base, read with its own
      history: what the answered-apart report reads (COR-062 point 7).

    Each is read with where each artefact was last added in that history
    (`answer_files.Starts`): an entry removed and added back starts its answers again.

    An answer file the change adds is one it **wrote** (`wrote`) unless it puts back
    a file its base's history held, its path and content (COR-062 point 3).
    """

    def __init__(
        self,
        root: Path,
        diff: Diff,
        head_side: Side,
        base_side: Side,
        base_state: BaseState,
        head_state: HeadState,
        behind: _Behind,
    ) -> None:
        self.root = root
        self.diff = diff
        self.head_side = head_side
        self.base_side = base_side
        self.base_state = base_state
        self.head_state = head_state
        self.behind = behind
        self.changed: ChangedFiles = changed_files(diff.entries)
        self.active = (
            self.changed.touched
            or any(map(is_answer_file, head_side.files))
            or any(map(is_answer_file, base_side.files))
        )
        self._names: dict[str, HistoryNames] = {}
        self._head_starts: Starts | None = None
        self._head: StateAnswers | None = None
        self._own: StateAnswers | None = None
        self._tip: StateAnswers | None = None
        self._put_back: dict[str, bool] = {}
        self._prunable: frozenset[str] | None = None
        self._located: dict[str, Artefact] | None = None

    # --- the states ------------------------------------------------------------------

    def names_at(self, commit: str) -> HistoryNames:
        """The names the history of `commit` agrees with (`HistoryNames`), each history read
        once: the base's is the one the walk behind it reads (`_Behind.answers`)."""
        found = self._names.get(commit)
        if found is None:
            if commit == self.base_state.commit:
                found = self.behind.answers.names
            else:
                found = HistoryNames(
                    read_history(self.root, commit), self.behind.blobs, self.behind.parsed
                )
            self._names[commit] = found
        return found

    def locations(self, artefact: Artefact) -> tuple[str, ...]:
        """Every location an answer at head may name `artefact` by: under each name its
        file had in the head's history, and, where the diff renamed it in the working
        tree, under each its earlier name had (COR-062 point 10)."""
        history = self.head_names.history
        names = dict.fromkeys(history.names(artefact.path))
        earlier = self.diff.renamed_from.get(artefact.path)
        if earlier is not None:
            names.update(dict.fromkeys(history.names(earlier)))
        return tuple(location_of(artefact, name) for name in names)

    @property
    def head_names(self) -> HistoryNames:
        """The names the head's history agrees with."""
        return self.names_at(self.head_state.commit)

    @property
    def head_starts(self) -> Starts:
        """Where each artefact starts in the head's history (`Starts`), read once."""
        if self._head_starts is None:
            walker = Walker(self.head_names.history, self.behind.blobs)
            self._head_starts = Starts(self.head_names, walker)
        return self._head_starts

    @property
    def head(self) -> StateAnswers:
        if self._head is None:
            names, parsed = self.head_names, self.behind.parsed
            predates = self.head_starts.predates
            commit = CommitTree(self.root, self.head_state.commit, self.behind.blobs)
            if self.head_state.named is None:
                files = working_tree_files(self.root, parsed)
                honoured = WorkingNames(commit_files(commit, parsed), names).honoured
            else:
                honoured, files = names.honoured, commit_files(commit, parsed)
            self._head = StateAnswers(files, honoured, self.locations, predates=predates)
        return self._head

    @property
    def base(self) -> StateAnswers:
        return self.behind.base_answers()

    @property
    def own(self) -> StateAnswers:
        own = self.head_state.own_head
        if own == self.head_state.commit:
            return self.head
        if self._own is None:
            tree = CommitTree(self.root, own, self.behind.blobs)
            self._own = StateAnswers(
                commit_files(tree, self.behind.parsed),
                self.head_names.honoured,
                self.locations,
                predates=self.head_starts.predates,
            )
        return self._own

    @property
    def tip(self) -> StateAnswers:
        if self.base_state.tip == self.base_state.commit:
            return self.base
        if self._tip is None:
            names = self.names_at(self.base_state.tip)
            starts = Starts(names, Walker(names.history, self.behind.blobs))
            tree = CommitTree(self.root, self.base_state.tip, self.behind.blobs)
            self._tip = StateAnswers(
                commit_files(tree, self.behind.parsed),
                names.honoured,
                head_locations(names.history),
                predates=starts.predates,
            )
        return self._tip

    # --- the files ---------------------------------------------------------------------

    def put_back(self, name: str) -> bool:
        """Whether the change adds the answer file `name` with a path and a content its
        base's history held: it puts back an answer, and writes none (COR-062 point 3)."""
        if name not in self._put_back:
            rel = path_of(name)
            raw = self.head_side.tree.read_bytes([rel]).get(rel)
            self._put_back[name] = self.behind.answers.held(rel, raw)
        return self._put_back[name]

    def wrote(self, name: str) -> bool:
        """Whether the change wrote the answer file `name`: it adds it, and puts back none."""
        return name in self.changed.added and not self.put_back(name)

    @property
    def prunable_at_base(self) -> frozenset[str]:
        """The answer files of the base in which no answer is live there (COR-062 point 8)."""
        if self._prunable is None:
            self._prunable = frozenset(self.base.not_live(self.base_side.discovery))
        return self._prunable

    def head_answers(self, artefact: Artefact) -> Answers:
        """The artefact's answers at head, from the answer files alone (COR-062 point 1): none
        where the change is not `active`, read with no history."""
        if not self.active:
            return _NO_ANSWERS
        return self.head.answers(artefact, self.head_side.discovery)

    def base_answers(self, before: Artefact | None) -> Answers:
        """The answers of `before` at the base, read as history holds them (COR-062 point 1):
        from its block where the block holds an answer, else from the answer files. None
        where the artefact has no counterpart there."""
        if before is None:
            return _NO_ANSWERS
        if not self.active:
            return block_answers(before) if block_holds_answers(before) else _NO_ANSWERS
        return self.base.answers(before, self.base_side.discovery)

    def reading(self, artefact: Artefact, before: Artefact | None) -> _FileReading:
        """The reading of the artefact's answers: the answer files at head, against its
        answers at the base (`_FileReading`)."""
        return _FileReading(artefact, before, self, self.behind)

    def across(self, pairing: Pairing) -> Iterator[Across]:
        """Each artefact of the base with its answers there and at head, where its history
        goes on (`_same_file`): what the deferrals the change drops are told from. Left out
        are one received by sync, whose answers are its source's (COR-062 point 9), and one
        whose file does not read at head, which the check names as unreadable."""
        paired = {id(b): pairing.head[index] for index, b in pairing.counterparts.items()}
        unreadable = {
            self.diff.renamed_from.get(u.path, u.path) for u in self.head_side.discovery.unreadable
        }
        for before in pairing.base:
            if before.received:
                continue
            base = self.base_answers(before)
            after = paired.get(id(before))
            if not base.deferrals or (after is None and before.path in unreadable):
                continue
            goes_on = after is not None and _same_file(after, before, self.diff)
            head = self.head_answers(after) if after is not None and goes_on else _NO_ANSWERS
            yield Across(before, base, after, goes_on, head)

    # --- what the change does wrong ---------------------------------------------------

    def file_findings(self) -> list[Finding]:
        """What the change does to the answer folder against COR-062 point 3, and each entry
        it wrote whose location holds no artefact at head (point 5), each at its file."""
        findings = [
            Finding(
                FindingKind.ANSWER_FILE_REWRITTEN,
                "this change rewrites an answer file its base holds, which no change does: "
                "a landed answer is never rewritten — restore it, and write the answer in a "
                "new answer file that names it in `read` (COR-062 point 3)",
                location=path_of(name),
            )
            for name in self.changed.rewritten
        ]
        written = [name for name in self.changed.added if self.wrote(name)]
        if written:
            findings.extend(
                Finding(
                    FindingKind.PRUNE_MIXED,
                    f"this change removes an answer file in which no answer is live at its "
                    f"base, beside adding {counted(len(written), 'answer file', 'answer files')}"
                    f": a prune is a change of its own, which adds nothing — restore it here, "
                    f"and prune apart (COR-062 point 3)",
                    location=path_of(name),
                )
                for name in self.changed.removed
                if name in self.prunable_at_base
            )
        located = self._locate()
        for name in written:
            answer_file = self.head.files.get(name)
            for entry in () if answer_file is None else answer_file.entries:
                if entry.location not in located:
                    findings.append(
                        Finding(
                            FindingKind.ANSWER_ON_WHAT_IS_GONE,
                            f"its entry {entry.index} names {entry.location}, which holds no "
                            f"artefact at head, followed through the renames of its file: it "
                            f"answers nothing, reported and never failed — name the artefact "
                            f"by its location, or take the entry out (COR-062 points 5 and 10)",
                            location=path_of(name),
                        )
                    )
        return findings

    def _locate(self) -> Mapping[str, Artefact]:
        """Each location an answer at head may name an artefact by, to that artefact."""
        if self._located is None:
            found: dict[str, Artefact] = {}
            for artefact in self.head_side.discovery.artefacts:
                for location in self.locations(artefact):
                    found.setdefault(location, artefact)
            self._located = found
        return self._located

    def findings(self, artefact: Artefact, before: Artefact | None) -> list[Finding]:
        """What the change's answers on one artefact do wrong (COR-062 points 4 and 10): a
        deferral or a revisit entry it wrote naming no anchor or target of the artefact,
        and an answer it added, live at its own head, whose `read` leaves out an answer
        file there that answers the artefact. An answer moved out of the base's block
        reads nothing it must name."""
        if not self.active:
            return []

        def finding(kind: FindingKind, message: str, anchor: Anchor | None = None) -> Finding:
            return Finding(kind, message, artefact.id, artefact.location, anchor)

        found: list[Finding] = []
        declared = frozenset(anchors_of(artefact))
        targets = frozenset(
            anchor
            for link in self.head_side.discovery.links(artefact)
            for anchor in link_targets(artefact, link)
        )
        for entry in self.head.entries(artefact):
            if not self.wrote(entry.file):
                continue
            file = path_of(entry.file)
            for deferral in entry.deferrals:
                if deferral.anchor not in declared:
                    found.append(
                        finding(
                            FindingKind.ANSWERS_NOTHING,
                            f"{file} defers an anchor the artefact does not declare: it answers "
                            f"nothing — defer one of its anchors, or take the deferral out "
                            f"(COR-062 point 10)",
                            deferral.anchor,
                        )
                    )
            for revisit in entry.revisits:
                if revisit.anchor not in targets:
                    found.append(
                        finding(
                            FindingKind.ANSWERS_NOTHING,
                            f"{file} revisits a target no link of the artefact takes: it "
                            f"answers nothing — revisit a target of its links, or take the "
                            f"entry out (COR-062 point 10)",
                            revisit.anchor,
                        )
                    )
        own = self.own
        judged = own.liveness(artefact, self.head_side.discovery)
        live = set(judged.revalidations)
        live.update(e for e, _d in judged.deferrals)
        live.update(e for e, _r in judged.revisits)
        base = self.base_answers(before)
        for entry in judged.entries:
            if not self.wrote(entry.file) or entry not in live:
                continue
            if moved(entry, base).whole(entry):
                continue
            missing = sorted({o.file for o in judged.entries} - {entry.file} - set(entry.read))
            if missing:
                found.append(
                    finding(FindingKind.READ_INCOMPLETE, self._read_message(entry, missing))
                )
        return found

    def _read_message(self, entry: Entry, missing: Sequence[str]) -> str:
        head = self.head_state
        named = "this change's own head"
        if head.own_source is not None:
            named += f" ({head.own_head[:SHORT]}, from {head.own_named_by})"
        message = (
            f"{path_of(entry.file)} answers it, live at {named}, and its `read` leaves out "
            f"{_listed(missing)}, which answer it there: an answer names every other answer "
            f"file on its artefact present at the change's own head — add "
            f"{'it' if len(missing) == 1 else 'them'} to `read` (COR-062 point 4)"
        )
        if head.own_source is None and head.merge:
            if head.named is None:
                message += (
                    f". HEAD is a merge: where it is a host's merge of the change with its "
                    f"base, set ${HEAD_ENV} to the change's own head, a parent of HEAD"
                )
            else:
                message += (
                    f". --head {head.named} is a merge: where it is a host's merge of the "
                    f"change with its base, name the change's own head with {OWN_HEAD_FLAG}"
                )
        return message

    # --- answered apart on the base's tip ---------------------------------------------

    def apart_at_tip(
        self, artefact: Artefact, before: Artefact | None, reading: _FileReading
    ) -> ApartAtTip | None:
        """The live revalidations on the base's tip on an artefact the change revalidates in
        an answer file that its answer did not read (COR-062 point 7): merged, they and
        the change's would be answered apart. `None` where there is none, and where the
        artefact's history starts again at a move the change makes — an entry moved to
        another file, an artefact of another kind: the tip's answers on where it was then
        answer nothing (COR-062 point 10)."""
        if not reading.own:
            return None
        if before is not None and not _same_file(artefact, before, self.diff):
            return None
        read: set[str] = set()
        for entry in reading.own:
            read.update(entry.read)
            read.add(entry.file)
        like = artefact if before is None else before
        judged = self.tip.liveness(like)
        found = tuple(
            LiveRevalidation(
                e.file,
                e.revalidation.at,
                e.revalidation.written,
                e.revalidation.outcome,
                e.revalidation.because,
            )
            for e in judged.revalidations
            if e.revalidation is not None
            and e.file not in read
            and e.file not in self.changed.added
        )
        if not found:
            return None
        return ApartAtTip(artefact.id, artefact.location, found)


# --- order ---------------------------------------------------------------------


@dataclass(frozen=True)
class Upstream:
    """One anchor by which an artefact rests on an artefact (COR-050 points 5 and 11):
    `index`, the artefact it counts as one on, by its place in discovery's walk — the
    artefact carrying it, for an anchor on itself or on a part of itself."""

    index: int
    anchor: Anchor


def upstream_artefacts(
    discovery: Discovery, record_path: Callable[[str], str | None]
) -> tuple[tuple[Upstream, ...], ...]:
    """Each artefact's anchors on artefacts, in walk order, each anchor in written order:
    the one edge set of the cycle check and of truth-chain order (COR-050 points 5 and
    11; ADR-057 point 2).

    - **An artefact anchor** counts as one on the artefact it names, an anchor on
      a document's section or its lead as one on the document
      (`artefact_parts.whole_target`).
    - **A record anchor**, whole or on a point, counts as one on the record, where
      the record's file is an artefact: `record_path` gives the file the anchor
      names, through the record resolver, and the document artefact at that path
      is the record. A record no place holds is no artefact, so no edge reaches it.
    - **A path anchor, and an anchor of a registered kind,** name files, so neither
      is followed.

    An anchor naming nothing gives no edge: it is a dead anchor, the checks' finding.
    """
    artefacts = discovery.artefacts
    position = {id(a): i for i, a in enumerate(artefacts)}
    documents: dict[str, int] = {}
    for index, artefact in enumerate(artefacts):
        if artefact.kind is ArtefactKind.DOCUMENT:
            documents.setdefault(artefact.path, index)
    edges: list[tuple[Upstream, ...]] = []
    for artefact in artefacts:
        found: list[Upstream] = []
        for anchor in anchors_of(artefact):
            target: int | None = None
            if anchor.kind == "artefact":
                named = whole_target(discovery, anchor.value)  # a part counts as its artefact
                target = None if named is None else position[id(named)]
            elif anchor.kind == "record":
                rel = record_path(anchor.value)  # a point counts as its record
                target = None if rel is None else documents.get(rel)
            if target is not None:
                found.append(Upstream(target, anchor))
        edges.append(tuple(found))
    return tuple(edges)


def truth_chain_order(discovery: Discovery, record_path: Callable[[str], str | None]) -> list[int]:
    """Artefact indices upstream first along the anchors between artefacts (COR-050
    point 11), read from the one edge set (`upstream_artefacts`): artefact anchors, a
    section or the lead counting as its artefact, and record anchors, whole or on a
    point, on a record whose file is an artefact. `record_path` gives the file a record
    anchor names at the state ordered (`Side.record_path`).

    A target comes before every artefact anchored to it; ties keep walk order.
    Members of a cycle — a validation error — and what hangs below them follow
    in walk order, so the order is total and stable either way.
    """
    artefacts = discovery.artefacts
    upstream: dict[int, set[int]] = {i: set() for i in range(len(artefacts))}
    downstream: dict[int, set[int]] = {i: set() for i in range(len(artefacts))}
    for index, edges in enumerate(upstream_artefacts(discovery, record_path)):
        for edge in edges:
            if edge.index != index:
                upstream[index].add(edge.index)
                downstream[edge.index].add(index)
    waiting = {i: len(ups) for i, ups in upstream.items()}
    ready = [i for i, count in waiting.items() if count == 0]
    heapq.heapify(ready)
    order: list[int] = []
    while ready:
        index = heapq.heappop(ready)
        order.append(index)
        for child in downstream[index]:
            waiting[child] -= 1
            if waiting[child] == 0:
                heapq.heappush(ready, child)
    placed = set(order)
    order.extend(i for i in range(len(artefacts)) if i not in placed)
    return order


# --- the check ---------------------------------------------------------------------


class ResolverElsewhere(FrictionCheckError):
    """The check refused a resolver a head named with `--head` needs, since the working
    tree is not that commit (`_NamedHeadKinds`). `render_refusal_json` gives it to a
    reader as a document, with the sentence its message says."""

    def __init__(self, message: str, *, head: str, anchor: Anchor, working_tree: str) -> None:
        super().__init__(message)
        self.head = head
        self.anchor = anchor
        self.working_tree = working_tree


class _NamedHeadKinds(AnchorKinds):
    """The anchor kinds of a head named with `--head` (`named_head`), and what their
    resolvers answer for it, read against that commit's files and naming it.

    A resolver is a command run in the working tree, which reads what is on disk:
    it is never read from a commit. So one runs only where the working tree is
    the commit named — HEAD at it, nothing uncommitted — and anywhere else the
    check refuses (`ResolverElsewhere`) rather than read the disk as that commit.
    Only an anchor whose resolver would run is refused; an anchor of a core kind,
    or of a kind nothing may resolve, reads the same from any checkout.

    That refusal is a promise, not only a guard (ADR-068 point 6): a run away from
    the commit named starts nothing that commit holds. A reader may run the check
    on a commit it does not trust, from a working tree of its own.
    """

    def __init__(
        self,
        target_root: Path,
        registry: Mapping[str, ResolverCommand],
        files: Collection[str],
        head: HeadState,
    ) -> None:
        super().__init__(
            target_root, registry, files, f"commit {head.commit[:SHORT]} ({head.name})"
        )
        self._head = head
        self._elsewhere: str | None = None
        self._checked = False

    def resolve(self, anchor: Anchor) -> AnchorResolution:
        if anchor.kind not in CORE_ANCHOR_KINDS and self.unresolved(anchor.kind) is None:
            elsewhere = self._working_tree_elsewhere()
            if elsewhere is not None:
                name = self._head.name
                raise ResolverElsewhere(
                    f"--head {name}: the anchor {anchor.kind} {anchor.value!r} is resolved by "
                    f"its capability's command, which runs in the working tree and reads what "
                    f"is there — and the working tree is not {name} ({elsewhere}). Run from a "
                    f"checkout at {name}: HEAD at {self._head.commit[:SHORT]}, nothing "
                    f"uncommitted.",
                    head=self._head.commit,
                    anchor=anchor,
                    working_tree=elsewhere,
                )
        return super().resolve(anchor)

    def _working_tree_elsewhere(self) -> str | None:
        """How the working tree differs from the commit named, or `None` when it is that
        commit; asked once, when the first resolver would run."""
        if not self._checked:
            self._checked = True
            at = commit_of(self.target_root, "HEAD")
            if at != self._head.commit:
                self._elsewhere = (
                    "HEAD names no commit" if at is None else f"HEAD is at {at[:SHORT]}"
                )
            else:
                uncommitted = uncommitted_paths(self.target_root)
                if uncommitted:
                    self._elsewhere = counted(uncommitted, "uncommitted path", "uncommitted paths")
        return self._elsewhere


class _Counts(NamedTuple):
    """What the head's discovery found: places, artefacts, and those carrying the container."""

    places: int
    artefacts: int
    carrying: int


def run_change_check(
    target_root: Path,
    base_ref: str | None = None,
    *,
    registry: Mapping[str, ResolverCommand] | None = None,
    resolved: default_branch.Base | None = None,
    named: HeadState | None = None,
) -> ChangeCheck:
    """Run the change check of the working tree — or of the commit `named` with `--head`
    (`named_head`), read from git objects — against the merge-base of `base_ref` with it;
    without one, `$PKIT_CHECK_BASE`, else the default branch (COR-054 point 3).
    `resolved` is that base when the caller has read it already (`resolve_base`).
    The anchor kinds are the registry's, the head's read from the package
    metadata on disk — a `named` head's from that commit — and the base's from
    the base commit; a `registry` handed in stands for both. A `named` head's
    resolvers run only where the working tree is that commit (`_NamedHeadKinds`).

    Raises `FrictionCheckError` when it cannot run — outside a git repository,
    before the first commit, or with a base that does not resolve — except
    while dormant, where there is nothing to compare and a missing base is
    only left out of the report.
    """
    with contextlib.ExitStack() as trees:
        return _change_check(target_root, base_ref, registry, resolved, named, trees)


def _change_check(
    target_root: Path,
    base_ref: str | None,
    registry: Mapping[str, ResolverCommand] | None,
    resolved: default_branch.Base | None,
    named: HeadState | None,
    trees: contextlib.ExitStack,
) -> ChangeCheck:
    """`run_change_check`, each tree it reads at a commit left to `trees` to close."""
    head_tree: RepositoryTree = (
        WorkingTree(target_root)
        if named is None
        else trees.enter_context(CommitTree(target_root, named.commit))
    )
    head_discovery = discover_artefacts(target_root, tree=head_tree)
    settings = head_discovery.settings
    counts = _Counts(
        len(head_discovery.places),
        len(head_discovery.artefacts),
        len(head_discovery.with_container),
    )
    if head_discovery.is_dormant:
        dormant_base, dormant_head = _dormant_context(target_root, base_ref, resolved, named)
        return ChangeCheck(
            mode=settings.mode_or_default,
            mode_as_written=settings.mode,
            dormant=True,
            base=dormant_base,
            head=dormant_head,
            findings=(),
            answers=(),
            unreadable=(),
            places=counts.places,
            artefacts=counts.artefacts,
            carrying=counts.carrying,
        )

    head = Side(target_root, head_tree, head_discovery)
    held = [rel for rel in head.files if is_answer_file(rel)]
    answer_files.refuse_unmoved(head_discovery.artefacts, held)  # COR-062 point 11
    base_state = resolve_base(target_root, base_ref, resolved=resolved, head=named)
    diff = read_diff(target_root, base_state.commit, named)
    base_tree = trees.enter_context(CommitTree(target_root, base_state.commit))
    base = Side(target_root, base_tree, discover_artefacts(target_root, tree=base_tree))
    if named is None:
        kinds = AnchorKinds(
            target_root,
            registered_anchor_kinds(target_root) if registry is None else registry,
            head.files,
        )
    else:
        kinds = _NamedHeadKinds(
            target_root,
            registered_anchor_kinds(target_root, head_tree) if registry is None else registry,
            head.files,
            named,
        )

    @functools.cache
    def base_registry() -> Mapping[str, ResolverCommand]:
        """The base's registrations, read from the base commit when first asked for."""
        return registered_anchor_kinds(target_root, base_tree) if registry is None else registry

    def resolved_at_base(kind: str) -> bool:
        return unresolved_kind_reason(kind, base_registry()) is None

    head_state = own_head(
        target_root,
        HeadState(head_commit(target_root), diff.uncommitted) if named is None else named,
    )
    findings: list[Finding] = []
    if base_state.outdated:
        findings.append(
            Finding(FindingKind.OUTDATED_BASE, _outdated_message(base_state, head_state))
        )
    unreadable = base.settings.exclude_unreadable
    if unreadable is not None:
        # What the base left out cannot be told: read it as head, never as leaving nothing out.
        base = base.read_under(head.settings)
        findings.append(
            Finding(
                FindingKind.UNREADABLE,
                f"`friction.exclude` does not read at the base ({unreadable}); the base is read "
                f"under head's, so a change to it in this diff asks nothing",
                location=_config_path(target_root),
            )
        )
    pairing = pair_artefacts(base.discovery, head.discovery, diff)
    counterparts = pairing.counterparts
    asked: set[int] = set()  # the head artefacts the change asks an answer of
    answers: list[WrittenAnswer] = []
    moved_out: list[WrittenAnswer] = []
    apart: list[ApartAtTip] = []
    behind = _Behind(target_root, base_state, named, head)
    change = _ChangeAnswers(target_root, diff, head, base, base_state, head_state, behind)
    try:
        for index in truth_chain_order(head_discovery, head.record_path):
            artefact = head_discovery.artefacts[index]
            before = counterparts.get(index)
            if artefact.has_friction_block:
                links = head_discovery.links(artefact)
                reading = change.reading(artefact, before)
                found, questions, judgement = _judge(
                    artefact,
                    before,
                    head,
                    base,
                    diff,
                    kinds,
                    resolved_at_base,
                    behind,
                    links,
                    reading,
                )
                findings.extend(found)
                if questions:
                    asked.add(index)
                listed, carried = _written_file_answers(
                    artefact, before, questions, judgement, reading, links
                )
                answers.extend(listed)
                moved_out.extend(carried)
                at_tip = change.apart_at_tip(artefact, before, reading)
                if at_tip is not None:
                    apart.append(at_tip)
                    findings.extend(_apart_findings(at_tip))
            findings.extend(change.findings(artefact, before))
        if change.active:
            findings.extend(change.file_findings())
        dropped = dropped_deferrals(change.across(pairing), change.changed.gone)
    finally:
        behind.close()
    for unreadable in sorted(head_discovery.unreadable, key=lambda u: u.path):
        findings.append(
            Finding(
                FindingKind.UNREADABLE,
                f"front matter does not parse ({unreadable.reason}); its artefacts cannot be "
                f"checked — `pkit validate` fails on it",
                location=unreadable.path,
            )
        )
    return ChangeCheck(
        mode=settings.mode_or_default,
        mode_as_written=settings.mode,
        dormant=False,
        base=base_state,
        head=head_state,
        findings=tuple(findings),
        answers=tuple(answers),
        unreadable=tuple(sorted({u.path for u in head_discovery.unreadable})),
        shallow=behind.shallow,
        cut=tuple(behind.cut),
        places=counts.places,
        artefacts=counts.artefacts,
        carrying=counts.carrying,
        moved=tuple(moved_out),
        apart_at_tip=tuple(apart),
        marks=_listed_marks(pairing, asked, head),
        dropped=dropped,
    )


def _listed_marks(pairing: Pairing, asked: Collection[int], head: Side) -> tuple[ListedMark, ...]:
    """The marks the change check lists for the reviewer of marks (COR-050 point 1, COR-067
    point 1), in head's walk order, then the base's for an artefact no head artefact pairs
    with; within an artefact, its marks in written order at head, then those removed in
    written order at the base.

    - **An artefact that counts for marks at both states** (`counts_for_marks`):
      each mark the change adds, removes, or changes to name another set of
      anchors under its point. What those anchors stand on is not read. Where
      the change asks the artefact an answer (`asked`, by head's walk index) or
      alters its content (`content_differs`), its other marks too, unchanged.
    - **One that counts at head alone:** each mark, added. **At the base alone:**
      each mark, removed. So a pairing across a move lists only what the move
      changes, while one into a place, or out from under an excluded path, brings
      every mark.

    A mark at head carries why the one judgement fails it, where it does.
    """
    listed: list[ListedMark] = []
    for index, artefact in enumerate(pairing.head):
        now = counts_for_marks(artefact)
        before = pairing.counterparts.get(index)
        if before is not None and not counts_for_marks(before):
            before = None
        if not now and before is None:
            continue
        judged = {m.key: m for m in judge_marks(artefact, head.record_named)} if now else {}
        earlier = {} if before is None else {m.key: m for m in before.marks}
        owed = now and before is not None and (index in asked or content_differs(artefact, before))
        for key, mark in judged.items():
            was = earlier.get(key)
            if was is None:
                change = MarkChange.ADDED
            elif was.anchors != mark.anchors:
                change = MarkChange.CHANGED
            elif owed:
                change = MarkChange.UNCHANGED
            else:
                continue
            listed.append(
                ListedMark(
                    artefact.id,
                    artefact.location,
                    key,
                    change,
                    mark.anchors,
                    None if was is None else was.anchors,
                    mark.fails,
                )
            )
        where = artefact if now or before is None else before
        listed.extend(
            ListedMark(where.id, where.location, key, MarkChange.REMOVED, before=was.anchors)
            for key, was in earlier.items()
            if key not in judged
        )
    paired = {id(before) for before in pairing.counterparts.values()}
    for before in pairing.base:
        if id(before) in paired or not counts_for_marks(before):
            continue
        listed.extend(
            ListedMark(before.id, before.location, m.key, MarkChange.REMOVED, before=m.anchors)
            for m in before.marks
        )
    return tuple(listed)


def _apart_findings(apart: ApartAtTip) -> list[Finding]:
    """One `answered-apart` finding per live revalidation on the base's tip that the
    change's answer did not read (COR-062 point 7): reported, never failed."""
    return [
        Finding(
            FindingKind.ANSWERED_APART,
            f"the base's tip holds a live revalidation in {path_of(r.file or '')}"
            + (f" (at {r.written})" if isinstance(r.written, str) else "")
            + " that this change's answer did not read: merged, the two are answered apart, "
            "debt until a revalidation reads both (COR-062 point 7)",
            apart.artefact,
            apart.location,
        )
        for r in apart.revalidations
    ]


def _config_path(root: Path) -> str:
    """The backbone configuration file, repository-relative: where `friction.exclude` is."""
    return project_config_path(root).relative_to(root).as_posix()


def _dormant_context(
    root: Path,
    base_ref: str | None,
    resolved: default_branch.Base | None,
    named: HeadState | None = None,
) -> tuple[BaseState | None, HeadState | None]:
    """What a dormant run can say about its base and head; it demands neither (point 15)."""
    try:
        base: BaseState | None = resolve_base(root, base_ref, resolved=resolved, head=named)
    except FrictionCheckError:
        base = None
    if named is not None:
        return base, named
    try:
        commit = commit_of(root, "HEAD")
        head = None if commit is None else HeadState(commit, uncommitted_paths(root))
    except FrictionCheckError:
        head = None
    return base, head


def _outdated_message(base: BaseState, head: HeadState) -> str:
    """The fact of an outdated base, and no remedy: whether and how a branch takes in
    its base is the project's workflow to decide (COR-050 point 12)."""
    return (
        f"the base {base.ref} is at {base.tip[:SHORT]}, which is not an ancestor of "
        f"{head.name}: it moved on after this branch left it at {base.commit[:SHORT]}; results "
        "hold only against an up-to-date base"
    )


# --- output --------------------------------------------------------------------------

#: The version of the document `render_json` returns. It rises only when one of the
#: document's own keys, or a value of one of its sets, goes, a break the changeset
#: declares at `major`; never for a key or a value added. No key or value comes to
#: mean anything else, in place or by coming back (ADR-097 points 4 and 5). A
#: document without it comes from a backbone that predates it: version 1.
CHANGE_SCHEMA_VERSION = 1


#: The kind of refusal `render_refusal_json` gives: the one a reader answers by running
#: from a checkout at the head, if it may start what that head holds.
RESOLVER_ELSEWHERE = "resolver-elsewhere"


def render_refusal_json(refused: ResolverElsewhere) -> str:
    """The check's refusal of a resolver away from the commit named, as a document (ADR-068
    point 6): a reader tells it from any other failure by `refused.kind`, not by a sentence.
    It holds no `answers`, so no reader takes it for a check that ran, and it says `failed`
    as the run's exit code does. It goes only to a caller that names `--own-head`: one
    older than that flag would read a document with no `answers` as an older backbone's."""
    document = {
        "schema_version": CHANGE_SCHEMA_VERSION,
        "check": "change",
        "failed": True,
        "refused": {
            "kind": RESOLVER_ELSEWHERE,
            "head": refused.head,
            "anchor": {"kind": refused.anchor.kind, "value": refused.anchor.value},
            "working_tree": refused.working_tree,
            "message": refused.message,
        },
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def render_json(result: ChangeCheck) -> str:
    """The stable machine-readable document other components consume (COR-050 Implications)."""
    document = {
        "schema_version": CHANGE_SCHEMA_VERSION,
        "check": "change",
        "mode": result.mode,
        "dormant": result.dormant,
        "failed": result.failed,
        "base": (
            None
            if result.base is None
            else {
                "ref": result.base.ref,
                "tip": result.base.tip,
                "commit": result.base.commit,
                "outdated": result.base.outdated,
            }
        ),
        "head": (
            None
            if result.head is None
            else {
                "commit": result.head.commit,
                "uncommitted_paths": result.head.uncommitted,
                "own": result.head.own_head,
            }
        ),
        "counts": {
            "places": result.places,
            "artefacts": result.artefacts,
            "carrying": result.carrying,
            **{kind.value: result.count(kind) for kind in FindingKind},
        },
        "findings": [finding.as_json() for finding in result.findings],
        "answers": [answer.as_json() for answer in result.answers],
        "moved": [answer.as_json() for answer in result.moved],
        "answered_apart_at_tip": [apart.as_json() for apart in result.apart_at_tip],
        "marks": [mark.as_json() for mark in result.marks],
        "dropped": [deferral.as_json() for deferral in result.dropped],
        "unreadable": list(result.unreadable),
        "history": (
            None if result.shallow is None else {"shallow": result.shallow, "cut": list(result.cut)}
        ),
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


_LEGEND: dict[FindingKind, str] = {
    FindingKind.FRICTION: (
        "an anchor, the anchor list or the artefact's place changed, or `friction.exclude` let "
        "it back in, and no answer stands"
    ),
    FindingKind.ANSWERED: "the artefact answers the change: updated, unchanged, deferred or new",
    FindingKind.REVALIDATED: "revalidated in this diff with no changed anchor",
    FindingKind.BUMP: "`at` changed with nothing behind it",
    FindingKind.DEAD_ANCHOR: "the diff left an anchor resolving to nothing",
    FindingKind.DEAD_UNATTRIBUTED: (
        "an anchor the diff kept resolves to nothing, and whether the diff did it cannot be told"
        + ("" if FindingKind.DEAD_UNATTRIBUTED in FAILING_KINDS else ": reported only")
    ),
    FindingKind.UNRESOLVED_KIND: (
        "an anchor of a kind nothing installed resolves: added in the diff, or its resolver "
        "taken away by it"
    ),
    FindingKind.NO_ANSWER: (
        "a resolver gave no answer, so its anchor could not be checked: a second run may clear it"
    ),
    FindingKind.LEFT_OUT: (
        "`friction.exclude` took files from an anchor and the diff changes none: reported only"
    ),
    FindingKind.UNREADABLE: "front matter, or the base's `friction.exclude`, the check cannot read",
    FindingKind.REVISITED: (
        "a target of a link the diff triggered: it changed in the diff, or the source answers "
        "for it"
    ),
    FindingKind.UNREVISITED: (
        "a target of a link the diff triggered that neither changed nor carries an answer on "
        "the source"
    ),
    FindingKind.SHARED_ID: (
        "the diff left an anchor on an id two artefacts share, read as naming the first: "
        "reported only"
    ),
    FindingKind.ANSWER_FILE_REWRITTEN: "the change rewrites an answer file its base holds",
    FindingKind.PRUNE_MIXED: (
        "the change adds answer files and removes one in which no answer is live at its base"
    ),
    FindingKind.READ_INCOMPLETE: (
        "an answer the change adds leaves out of `read` an answer file on its artefact at the "
        "change's own head"
    ),
    FindingKind.ANSWERS_NOTHING: (
        "an answer the change wrote defers or revisits what its artefact does not hold"
    ),
    FindingKind.ANSWER_ON_WHAT_IS_GONE: (
        "an answer the change wrote names a location that holds no artefact: reported only"
    ),
    FindingKind.ANSWERED_APART: (
        "a live revalidation on the base's tip the change's answer did not read: reported only"
    ),
}

_MODE_GLOSS = {
    ENFORCING: "fails on friction, dead anchors, unresolved kinds, missing answers, bumps, "
    "targets not revisited and answer files written against COR-062; an outdated base only "
    "reports",
    "warning": "reports and passes",
}


def render_human(result: ChangeCheck) -> str:
    """The read view: header, findings grouped by artefact upstream first, result, legend,
    then the answers the change wrote and the deferrals it drops, word for word, and last
    the marks it lists for the reviewer of marks — what the repository wrote shown with any
    character a terminal would act on escaped (`printable`)."""
    title = cli_render.style("title", "Friction change check")
    if result.dormant:
        return "\n".join([f"{title} — dormant", "", *_dormant_lines(result)]) + "\n"

    summary = _failing_summary(result) or "nothing to answer"
    lines = [
        f"{title} — {summary}" + cli_render.style("muted", "   (the blocks: pkit validate)"),
        "",
    ]
    lines.extend(_header_lines(result))

    rows = [f for f in result.findings if f.location is not None and f.artefact is not None]
    # A file's own findings, about no artefact: an unreadable one, an answer file's.
    unreadable = [f for f in result.findings if f.location is not None and f.artefact is None]
    lines.append("")
    lines.append(
        cli_render.style("heading", "FINDINGS")
        + cli_render.style("muted", " — upstream first along the anchors between artefacts")
    )
    if not rows and not unreadable:
        lines.append("  nothing anchored changed in this diff")
    kind_width = max((len(f.kind.value) for f in rows + unreadable), default=0)
    anchor_width = max((len(_anchor_cell(f)) for f in rows), default=0)
    current: str | None = None
    for finding in rows:
        if finding.location != current:
            current = finding.location
            lines.append(f"  {printable(current or '')}")
        cells = f"{finding.kind.value:{kind_width}}  {_anchor_cell(finding):{anchor_width}}"
        lines.append(f"    {cells}  {printable(finding.message)}".rstrip())
    for finding in unreadable:
        lines.append(f"  {printable(finding.location or '')}")
        lines.append(f"    {finding.kind.value:{kind_width}}  {printable(finding.message)}")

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
            "  pkit friction check --json   the same findings and answers, machine-readable",
            "  pkit validate                the blocks, deferrals and cycles themselves",
            "",
            *_answers_lines(result),
            *_dropped_lines(result),
            *_marks_lines(result),
        ]
    )
    return "\n".join(lines) + "\n"


def _anchor_cell(finding: Finding) -> str:
    if finding.anchor is None:
        return "—"
    return printable(f"{finding.anchor.kind} {finding.anchor.value}")


def printable(text: str) -> str:
    """`text` as the human view prints it: each character that is not printable — a
    control character such as an escape, a bidirectional override, a zero-width
    character — written as its escape (`\\x1b`, `\\u202e`), never raw. Words read
    from an artefact then cannot move the cursor, erase a line or reorder what
    follows on the terminal the list is read on; the JSON document escapes them
    itself."""
    if text.isprintable():
        return text
    return "".join(ch if ch.isprintable() else ascii(ch)[1:-1] for ch in text)


#: The question the answers list answers, stated once above it: the reviewer of
#: a change's answers reads each answer against it (COR-050 point 3).
ANSWERS_QUESTION = (
    "these documents rely on something this change modifies, and each answer says whether "
    "the document is still true"
)

#: Each answer as the list says it: whether the document is still true.
OUTCOME_WORDS = {
    Answer.UPDATED.value: "updated in this change",
    Answer.UNCHANGED.value: "still accurate",
    Answer.DEFERRED.value: "out of date, fixed later",
    UNANCHORED: "not tied to anything",
}
#: A revalidation whose `outcome` is neither `updated` nor `unchanged`.
NO_OUTCOME = "no decision recorded"

# What an anchor of a core kind is named in the list; another kind is `kind:value`.
_ANCHOR_NOUNS = {"path": "", "record": "decision record ", "artefact": "document "}


def _answers_lines(result: ChangeCheck) -> list[str]:
    """The closing section: the question once, then each answer the change wrote, its
    words in full (`_answer_lines`)."""
    lines = [
        cli_render.style("heading", "Answers written in this change")
        + cli_render.style("muted", f" — {ANSWERS_QUESTION}")
    ]
    for answer in result.answers:
        lines.extend(f"  {line}" for line in _answer_lines(answer))
    if not result.answers:
        lines.append("  none")
    if result.moved:
        lines.append(
            cli_render.style("heading", "Answers moved in this change")
            + cli_render.style("muted", " — out of the documents into answer files, word for word")
        )
        for answer in result.moved:
            lines.extend(f"  {line}" for line in _answer_lines(answer))
    if result.unreadable:
        files = counted(len(result.unreadable), "file", "files")
        lines.append(
            f"  {files} whose front matter does not parse could not be read for answers "
            f"(`unreadable` above)"
        )
    return lines


def _dropped_lines(result: ChangeCheck) -> list[str]:
    """The deferrals the change drops (COR-085 point 2), as `friction_dropped` says them.
    Nothing where the change drops none."""
    if not result.dropped:
        return []
    return [
        "",
        cli_render.style("heading", "Deferrals dropped in this change")
        + cli_render.style("muted", f" — {DROPPED_QUESTION}"),
        *(f"  {printable(line)}" for line in dropped_lines(result.dropped, _anchor_named)),
    ]


#: What the heading of the marks says once: each says the document carries a point out.
MARKS_QUESTION = (
    "each says the document carries out a point of a decision record, through what it names; "
    "check that it holds"
)

#: How each change of a mark reads in the human view.
_MARK_CHANGE_WORDS = {
    MarkChange.ADDED: "added",
    MarkChange.REMOVED: "removed, so the point is no longer said to be carried out here",
    MarkChange.CHANGED: "changed",
    MarkChange.UNCHANGED: "unchanged, on a document this change asks or edits",
}


def _marks_lines(result: ChangeCheck) -> list[str]:
    """The marks listed for the reviewer of marks (COR-050 point 1): one line each, its
    document, the point, how it changed and what it names, then why it fails, if it
    does. Nothing where the change lists none."""
    if not result.marks:
        return []
    lines = [
        "",
        cli_render.style("heading", "Marks in this change")
        + cli_render.style("muted", f" — {MARKS_QUESTION}"),
    ]
    for mark in result.marks:
        named = mark.before if mark.change is MarkChange.REMOVED else mark.anchors
        through = _mark_through(named)
        lines.append(
            printable(
                f"  {mark.location} marks {mark.point}: {_MARK_CHANGE_WORDS[mark.change]}{through}"
            )
        )
        lines.extend(printable(f"    (fails: {why})") for why in mark.fails)
    return lines


def _mark_through(anchors: Mapping[str, tuple[str, ...]] | None) -> str:
    """What a mark names, as its line says it: `, through src/cache.py`, `, through its own
    text` for `{}`, nothing where its value does not read."""
    if anchors is None:
        return ""
    values = [_anchor_named(Anchor(kind, v)) for kind, vs in anchors.items() for v in vs]
    return f", through {_and(values)}" if values else ", through its own text"


def _anchor_named(anchor: Anchor) -> str:
    """An anchor as the list names it: a path as written, a record or an artefact by
    what it is, another kind as `kind:value`."""
    noun = _ANCHOR_NOUNS.get(anchor.kind)
    return f"{noun}{anchor.value}" if noun is not None else f"{anchor.kind}:{anchor.value}"


def _and(items: Sequence[str]) -> str:
    """`a`, `a and b`, `a, b and c`."""
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def _answer_flags(answer: WrittenAnswer) -> list[str]:
    """Every flag the check puts on an answer, in plain words."""
    flags = ["new document"] if answer.new else []
    if not answer.asked and not answer.moved:
        flags.append("not asked for by this change")
    if answer.status is AnswerStatus.BUMP:
        flags.append("re-check date changed with nothing behind it")
    if answer.status is AnswerStatus.EDITED:
        flags.append(
            "outcome changed without a new reason, which answers nothing"
            if answer.answer == REVISITED
            else "edited without a new re-check"
        )
    if answer.status is AnswerStatus.WRITTEN_BACK:
        flags.append(
            "re-check date set back to one it had before, which answers nothing"
            if answer.anchor is None
            else "an entry it had before, which covers only what that one did"
        )
    elif answer.put_back:
        flags.append("an entry it had before, covering the anchor as it stood then")
    if answer.replaces_apart:
        flags.append(
            f"replaces re-checks made apart in {_and(list(answer.replaces_apart))}: its reason "
            f"judges them together"
        )
    if answer.moved:
        flags.append("moved word for word from the document, which asks nothing")
    return flags


def _answer_lines(answer: WrittenAnswer) -> list[str]:
    """`<location> relies on <changed anchors>, which this change modifies. <Outcome>
    (<flag>) (<flag>): "<words>"`, then each deferral a revalidation kept on a line
    of its own. A deferral the change did not ask about names its anchor without
    saying the change modifies it, and an answer about no anchor reads `<location> —
    <outcome>`. Every word written, any character that is not printable escaped
    (`printable`)."""
    if answer.answer == REVISITED:
        return [printable(_revisit_line(answer))]
    outcome = OUTCOME_WORDS.get(answer.answer, answer.answer) if answer.answer else NO_OUTCOME
    sentence = outcome[:1].upper() + outcome[1:]
    if answer.changed:
        relied = _and([_anchor_named(anchor) for anchor in answer.changed])
        line = f"{answer.location} relies on {relied}, which this change modifies. {sentence}"
    elif answer.anchor is not None:
        line = f"{answer.location} relies on {_anchor_named(answer.anchor)}. {sentence}"
    else:
        line = f"{answer.location} — {outcome}"
    line += "".join(f" ({flag})" for flag in _answer_flags(answer))
    if answer.reason is not None:
        line += f': "{answer.reason}"'
    kept = [
        f"  (still out of date for changes to {_anchor_named(held.anchor)}, fixed later"
        + ("" if held.reason is None else f': "{held.reason}"')
        + ")"
        for held in answer.kept
    ]
    return [printable(text) for text in (line, *kept)]


def _revisit_line(answer: WrittenAnswer) -> str:
    """A revisit entry as the list says it (COR-050 point 16): `<location> names <target>
    through <links>, and this change modifies its <fields>. <Outcome> (<flag>):
    "<words>"`. Without links, or where the change triggered none, that part is left out:
    the outcome is about the target, never the source."""
    target = _anchor_named(answer.target) if answer.target is not None else "a target"
    line = f"{answer.location} names {target}"
    if answer.links:
        line += f" through {_and(list(answer.links))}"
    if answer.fields:
        line += f", and this change modifies its {_and(list(answer.fields))}"
    outcome = OUTCOME_WORDS.get(answer.outcome or "", answer.outcome or NO_OUTCOME)
    line += f". {outcome[:1].upper() + outcome[1:]}"
    line += "".join(f" ({flag})" for flag in _answer_flags(answer))
    if answer.reason is not None:
        line += f': "{answer.reason}"'
    return line


def _header_lines(result: ChangeCheck) -> list[str]:
    lines: list[str] = []
    against = "HEAD" if result.head is None else result.head.name
    if result.base is not None:
        lines.append(
            f"  Base: {result.base.ref} at {result.base.commit[:SHORT]}"
            + cli_render.style("muted", f"   (merge-base with {against})")
        )
    if result.head is not None and result.head.named is not None:
        lines.append(
            f"  Head: {result.head.commit[:SHORT]} ({result.head.named})"
            + cli_render.style("muted", "   (--head: the working tree is not read)")
        )
    elif result.head is not None:
        uncommitted = counted(result.head.uncommitted, "uncommitted path", "uncommitted paths")
        working = (
            f"+ working tree, {uncommitted}" if result.head.uncommitted else "(working tree clean)"
        )
        lines.append(f"  Head: {result.head.commit[:SHORT]} {working}")
    if result.head is not None and result.head.own_source is not None:
        lines.append(
            f"  Own head: {result.head.own_head[:SHORT]}"
            + cli_render.style(
                "muted", f"   ({result.head.own_named_by}: what each answer had to read)"
            )
        )
    if result.shallow:
        read = counted(len(result.cut), "artefact", "artefacts")
        named = f" ({printable(_listed(result.cut))})" if result.cut else ""
        lines.append(f"  History: shallow — {read} read without history beyond the cut{named}")
    gloss = _MODE_GLOSS.get(result.mode, "")
    lines.append(f"  Mode: {result.mode}" + cli_render.style("muted", f"   ({gloss})"))
    lines.extend(_mode_warning(result))
    for finding in result.findings:
        if finding.kind is FindingKind.OUTDATED_BASE:
            lines.append(f"  ⚠ outdated base: {printable(finding.message)}")
    return lines


def _dormant_lines(result: ChangeCheck) -> list[str]:
    if not result.places:
        counts = "no places declared; dormant."
    else:
        counts = (
            f"{result.places} place(s), {result.artefacts} artefact(s), none carrying the "
            f"`{CONTAINER_KEY}` container; dormant."
        )
    lines = [f"  {counts}"]
    if result.base is not None:
        lines.append(f"  Base: {result.base.ref} at {result.base.commit[:SHORT]}")
    lines.extend(_mode_warning(result))
    return lines


def _mode_warning(result: ChangeCheck) -> list[str]:
    """A line when `friction.mode` is not a mode: read as the default, never silently."""
    if result.mode_as_written is None or result.mode_as_written == result.mode:
        return []
    return [
        f"  ⚠ friction.mode {result.mode_as_written!r} is not a mode; read as {result.mode} "
        f"— `pkit validate` fails on it"
    ]


def _failing_summary(result: ChangeCheck) -> str:
    """What the run found of the kinds enforcing mode fails on (`FAILING_KINDS`), counted."""
    parts = [
        (FindingKind.FRICTION, "friction", "friction"),
        (FindingKind.DEAD_ANCHOR, "dead anchor", "dead anchors"),
        (FindingKind.DEAD_UNATTRIBUTED, "dead anchor kept", "dead anchors kept"),
        (FindingKind.UNRESOLVED_KIND, "unresolved kind", "unresolved kinds"),
        (FindingKind.NO_ANSWER, "missing answer", "missing answers"),
        (FindingKind.BUMP, "bump", "bumps"),
        (FindingKind.UNREVISITED, "target not revisited", "targets not revisited"),
        (FindingKind.ANSWER_FILE_REWRITTEN, "answer file rewritten", "answer files rewritten"),
        (FindingKind.PRUNE_MIXED, "prune mixed with answers", "prunes mixed with answers"),
        (FindingKind.READ_INCOMPLETE, "answer leaving out a file", "answers leaving out files"),
        (FindingKind.ANSWERS_NOTHING, "answer naming nothing", "answers naming nothing"),
    ]
    return ", ".join(
        counted(result.count(kind), one, many)
        for kind, one, many in parts
        if kind in FAILING_KINDS and result.count(kind)
    )


def counted(count: int, one: str, many: str) -> str:
    return f"{count} {one if count == 1 else many}"


def _result_line(result: ChangeCheck) -> str:
    summary = _failing_summary(result)
    if result.failed:
        return cli_render.style("strong", "Result: failed") + f"   (enforcing: {summary})"
    if summary and result.mode != ENFORCING:
        return (
            cli_render.style("strong", "Result: passed")
            + f"   (warning mode: {summary} reported, not failed)"
        )
    return cli_render.style("strong", "Result: passed") + f"   ({result.mode})"
