"""What the capability's processes share where a subject's position is worked out: their
states, a position and a gate's answer, and an idea's files read as the location holds them
(lean-business DEC-003 points 1 to 4 and 7; the process area's README, "The predicate
runner").

The engine asks a predicate about one subject, named by its id, and reads one JSON object
from it (COR-033). Each process works out where its subject stands in a module of its own,
on what this one gives, and each changes for its own process's reasons:

- `desk_stage_positions`: a variant's desk stage, its detection and its gates;
- `cycle_positions`: a cycle's lifecycle, its detection and its gates;
- `experiment_positions`: an experiment's lifecycle, its detection and its gates;
- `position_answers`: the subject read from the engine's arguments, and the answer printed
  as the runner reads it.

A subject's position is worked out in its process's module alone. A gate that rests on
another subject's position, such as the experiment's declaring gate on its variant's
shortlisting (DEC-003 point 7), reads that position through the other process's detection,
imported from its module, and never works it out again.

Here are:

- **The states** of each process, and the words the commands and the status say them in,
  which they read here (`SHORTLISTED`, `OPEN`, `CYCLE_STATE_WORDS` and the rest).
- **A position and a gate's answer** (`Position`, `Answer`), and `Unreadable`, which a
  predicate raises where the files cannot tell what it is asked.
- **Reading an idea** (`location`, `contents_of`, `idea`, `why_absent`): the idea's files
  as the location holds them, the ones git sees, as the check reads them (`layout`,
  `model`), and why no file of a subject lies in its place.
- **What the gates share** (`answered`, `unread_file`, `said`): the refusals the files
  show, else no answer where something a gate needs cannot be told, else the move passes.

**Fail closed.** Where the files cannot tell what a predicate is asked, it gives no answer
(`Unreadable`). It says why on standard error and exits non-zero, and the engine reads the
predicate as indeterminate. Such a case is a canvas that does not read, an outcome that is
none of the three, a verdict with no answer, a fingerprint a gate must compare and cannot,
a review whose decision is none of the three, an experiment's decision whose next action is
none of the three, a window, a time box or a suspension whose days do not read, or an
experiment that names something other than a cycle of its idea. A plausible default would
be a confident wrong answer. A refusal that the files do show stands, though, beside what
cannot be told.

**No clock.** Nothing here reads one. The desk stage reads no day, and the positions and
gates of the cycle and the experiment take the day they read, `on`, from their caller
(DEC-003 point 1): each predicate script reads the local date at its entry and passes it in
(`position_answers.as_of`), and the test suite passes a fixed day.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import gates, ids, layout, listing, readings
from _lib import location as locations
from _lib.gates import Refusal
from _lib.model import IdeaModel, Pools

# --- the desk stage's states ----------------------------------------------------------------------

SKETCHED = "sketched"
DESIRABLE = "desirable"
VIABLE = "viable"
FEASIBLE = "feasible"
SHORTLISTED = "shortlisted"
SHELVED = "shelved"
SPLIT = "split"

#: The state a variant with no outcome stands in, by how many steps the person's standing
#: yes verdicts run over from the first (DEC-003 point 2).
BY_STANDING = (SKETCHED, DESIRABLE, VIABLE, FEASIBLE)

#: The state each outcome places a variant in, whatever its verdicts say (DEC-002 point 5;
#: DEC-003 point 1).
BY_OUTCOME = {"shortlisted": SHORTLISTED, "shelved": SHELVED, "split": SPLIT}

#: The outcomes that are final: nothing rests on a shelved or split variant's judgements any
#: more, so none of them goes stale (DEC-002 point 13).
FINAL = (SHELVED, SPLIT)

#: The steps judged against the idea's goal, whose verdicts' fingerprints cover it.
AGAINST_THE_GOAL = gates.JUDGED_AGAINST_THE_GOAL


# --- the cycle's states ---------------------------------------------------------------------------

PLANNED = "planned"
RUNNING = "running"
SUSPENDED = "suspended"
IN_REVIEW = "in-review"
DECIDED = "decided"

#: The states in which a cycle is open, so that an experiment may be declared in it
#: (DEC-003 point 7).
OPEN = (PLANNED, RUNNING)

#: Each of the cycle's states, in words.
CYCLE_STATE_WORDS = {
    PLANNED: "planned",
    RUNNING: "running",
    SUSPENDED: "suspended",
    IN_REVIEW: "in review",
    DECIDED: "decided",
}

#: The decisions a cycle's review records for its winning variant (DEC-003 point 4).
DECISIONS = ("persevere", "pivot", "pause")


# --- the experiment's states ----------------------------------------------------------------------

DRAFTED = "drafted"
DECLARED = "declared"
DUE = "due"

#: Each of the experiment's states, in words. It shares `running` and `decided` with the
#: cycle's states.
EXPERIMENT_STATE_WORDS = {
    DRAFTED: "drafted",
    DECLARED: "declared",
    RUNNING: "running",
    DUE: "due",
    DECIDED: "decided",
}

#: The kinds of experiment, each declared by what it needs (DEC-002 point 9).
KINDS = ("generative", "evaluative")

#: The next actions an experiment's decision records, each in words (DEC-002 point 10).
NEXT_ACTIONS = {
    "correct-course": "correct course",
    "double-down": "double down",
    "stop": "stop the experiment",
}

#: What an experiment's result works out to, in words (`readings.experiment_outcome`).
OUTCOME_WORDS = {
    readings.PASS: "a pass",
    readings.FAIL: "a fail",
    readings.NEITHER: "neither pass nor fail",
}

#: The exit status of a predicate that gives no answer.
NO_ANSWER = 2


class Unreadable(Exception):
    """The files cannot tell what a predicate is asked, so it gives no answer, and the engine
    reads it as indeterminate."""


@dataclass(frozen=True)
class Position:
    """Where a subject stands: a state of its definition, or None where it stands in none,
    and why. A reason is never blank, since it is all that tells a deliberate "none" from an
    accident (the process area's shape page, "How a classifier's answer is read")."""

    state: str | None
    reason: str


@dataclass(frozen=True)
class Answer:
    """A gate's answer: whether the move may happen, and why."""

    result: bool
    reason: str


def as_list(value: object) -> list[Any]:
    """`value` where it is a list, else an empty one."""
    return value if isinstance(value, list) else []


def joined(words: Sequence[str]) -> str:
    """`words` in a sentence: `a`, `a and b`, `a, b and c`."""
    if len(words) < 2:
        return "".join(words)
    return f"{', '.join(words[:-1])} and {words[-1]}"


# --- reading an idea ------------------------------------------------------------------------------


def location(root: Path) -> str | None:
    """The location the project reads (`location.for_reading`), or None where nothing records
    one and the default is no folder, so no idea lies anywhere. Raises Unreadable where the
    configuration cannot be read or records a location the rules refuse."""
    try:
        where = locations.for_reading(root)
    except locations.LocationRefused as exc:
        raise Unreadable(f"the location of the ideas cannot be read: {exc}") from exc
    return where.path if where is not None else None


def contents_of(root: Path, where: str, name: str) -> layout.Contents:
    """The files of the idea `name` at the location `where`, the ones git sees. Raises
    Unreadable where git cannot list them or the id is refused."""
    try:
        return layout.read(root, where, name)
    except listing.ListingFailed as exc:
        raise Unreadable(f"git cannot list the files of the idea `{name}`: {exc}") from exc
    except layout.IdRefused as exc:
        raise Unreadable(str(exc)) from exc


def idea(root: Path, name: str) -> IdeaModel | None:
    """The idea `name`, an idea's id, as the location holds it: the files of its folder git
    sees. None where the location holds no file of it. Raises Unreadable where the location
    or the files cannot be read."""
    where = location(root)
    if where is None:
        return None
    contents = contents_of(root, where, name)
    found = contents.ideas.get(name)
    return IdeaModel(found, Pools.of(contents)) if found is not None else None


def why_absent(root: Path, rel: str, contents: layout.Contents, what: str, astray_from: str) -> str:
    """Why no `what` the capability reads lies at `rel`: something lies there that no reader
    of an idea's files sees; or nothing does, where a file whose path starts `astray_from`
    may lie astray instead."""
    if (root / rel).exists():
        return (
            f"no {what} the capability reads lies at `{rel}`: something lies there, but it is "
            f"a link, or a file git ignores, which no reader of an idea's files sees"
        )
    why = f"no {what} lies at `{rel}`"
    astray = [s for s in contents.strays if s.rel.startswith(astray_from)]
    if astray:
        why += f", and `{astray[0].rel}` lies astray in its folder: {astray[0].why}"
    return why


# --- what the gates share -------------------------------------------------------------------------


def _refused(refusals: Sequence[Refusal]) -> Answer:
    return Answer(False, "; ".join(dict.fromkeys(r.message for r in refusals)))


def answered(refusals: Sequence[Refusal], untold: Sequence[str], passed: str) -> Answer:
    """The refusals the files show, where there are any; else no answer, where something
    the gate needs cannot be told; else the move passes, for `passed`."""
    if refusals:
        return _refused(refusals)
    if untold:
        raise Unreadable(f"{'; '.join(untold)}: so whether the move may happen cannot be told")
    return Answer(True, passed)


def said(value: object) -> bool:
    """Whether `value` is words, not blank: who decided or declared, or a review's reasons."""
    return isinstance(value, str) and bool(value.strip())


def unread_file(model: IdeaModel, namespace: str, qualified: str) -> layout.File | None:
    """The file of the idea's subject `qualified`, a variant's canvas or an experiment, where
    it lies in its place but does not read."""
    if ids.idea_of(qualified) != model.name:
        return None
    own = ids.own(qualified)
    if namespace == ids.CANVAS:
        held = model.idea.variants.get(own)
        file = held.canvas if held is not None else None
    else:
        file = model.idea.experiments.get(own)
    return file if file is not None and file.data is None else None
