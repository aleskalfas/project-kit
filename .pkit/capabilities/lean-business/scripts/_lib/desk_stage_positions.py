"""A variant's desk stage: where the variant stands, read from its canvas whenever a process
predicate asks, and the gates of its moves (lean-business DEC-003 points 1 and 2; the
definition `desk-stage.yaml`). What the processes share, such as the states and what cannot
be told (`Unreadable`), is `positions`'s.

- **Reading a variant** (`variant`, `variant_in`): its canvas where the layout puts it, as
  the idea's files hold it.
- **The desk stage** (`desk_stage`): a variant's position, from its outcome and its
  verdicts alone. An outcome outranks the verdicts (DEC-003 point 1). Before one, the
  position is the longest run of the person's standing yes verdicts from the first step
  (`readings.standing`). The detection never reads a box's content or a fingerprint, so a
  stale verdict holds the position (DEC-003 point 2). The experiment's declaring gate reads
  its variant's shortlisting here (`experiment_positions`; DEC-003 point 7).
- **The desk stage's gates** (`passing`, `shortlisting`, `shelving`, `splitting`): what
  each move needs, through the predicates the check shares (`gates`; DEC-002 point 14). The
  engine asks a gate twice: by `can-move` before the command writes, and by `move` after,
  against what it wrote (the process area's README, "Seam-ordering contract"). So each gate
  holds of the data on both sides of the write.
- **Asked of a subject's id** (`desk_stage_of`, `desk_gate`): the detection and a gate,
  asked of the variant a subject's id names, read from the project.

The desk stage reads no day.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import fingerprint, gates, ids, layout, readings
from _lib import location as locations
from _lib import model as models
from _lib.fingerprint import STEPS
from _lib.gates import Refusal
from _lib.model import IdeaModel, Pools
from _lib.positions import (
    AGAINST_THE_GOAL,
    BY_OUTCOME,
    BY_STANDING,
    Answer,
    Position,
    Unreadable,
    answered,
    as_list,
    contents_of,
    joined,
    location,
    unread_file,
    why_absent,
)
from _lib.reading import as_mapping, day

#: What a yes on each step needs of the canvas, in words, as `gates.yes_content` holds it.
JUDGED = {
    "desirability": "each box desirability judges holds an entry",
    "viability": "the revenue streams hold an entry, and the estimate's inputs are given",
    "feasibility": "the first stage's target is given",
}

#: The longest stretch of a person's words a reason quotes.
QUOTED = 120


def _quoted(text: str) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= QUOTED else f"{flat[: QUOTED - 1]}…"


# --- reading a variant ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Variant:
    """A variant, the desk stage's subject: its id, the model of its idea where the idea's
    folder holds a file, where the layout puts its canvas, and the canvas where it lies there.
    `absent` says why there is no canvas, where there is none."""

    id: str
    idea: IdeaModel | None
    rel: str
    canvas: Mapping[str, Any] | None
    absent: str = ""


def _variant_id(subject: str) -> None:
    if not ids.is_idea_qualified(subject):
        raise Unreadable(
            f"`{subject}` is no variant's id: a variant is named `<idea>--<variant>`, each part "
            f"words of lower-case letters and digits joined by single hyphens (DEC-002 point 7)"
        )


def variant_in(model: IdeaModel, subject: str) -> Variant:
    """The variant `subject`, a variant's id, in the idea `model` already read. Raises
    Unreadable where `subject` is no variant's id of that idea, or where its canvas lies in
    its place but does not read."""
    _variant_id(subject)
    if ids.idea_of(subject) != model.name:
        raise Unreadable(f"`{subject}` is no variant of the idea `{model.name}`")
    own = ids.own(subject)
    rel = f"{model.idea.rel}/{layout.VARIANTS}/{own}/{layout.CANVAS}"
    held = model.idea.variants.get(own)
    file = held.canvas if held is not None else None
    if file is None:
        return Variant(subject, model, rel, None, f"no canvas lies at `{rel}`")
    if file.data is None:
        raise Unreadable(f"the canvas at `{rel}` cannot be read: it {file.problem}")
    return Variant(subject, model, rel, file.data)


def variant(root: Path, subject: str) -> Variant:
    """The variant `subject`, a variant's id, as the location holds it. Raises Unreadable
    where `subject` is no variant's id, or where the location, the idea's files or the
    variant's canvas cannot be read."""
    _variant_id(subject)
    where = location(root)
    if where is None:
        return Variant(
            subject,
            None,
            "",
            None,
            f"no idea lies anywhere: nothing records the location, and `{locations.DEFAULT}` "
            f"is no folder",
        )
    name = ids.idea_of(subject)
    rel = layout.path_of(where, "canvas", subject)
    contents = contents_of(root, where, name)
    found = contents.ideas.get(name)
    model = IdeaModel(found, Pools.of(contents)) if found is not None else None
    if model is not None:
        read = variant_in(model, subject)
        if read.canvas is not None:
            return read
    folder = rel.rsplit("/", 1)[0]
    return Variant(
        subject, model, rel, None, why_absent(root, rel, contents, "canvas", f"{folder}/")
    )


# --- the desk stage ---------------------------------------------------------------------------


def desk_stage(subject: Variant) -> Position:
    """Where the variant `subject` stands in its desk stage (DEC-003 points 1 and 2): the
    state its outcome places it in, whatever its verdicts say; else the state the longest
    run of the person's standing yes verdicts from the first step places it in; None where
    it has no canvas. Raises Unreadable where its outcome, or a verdict the run reaches,
    cannot be read."""
    canvas = subject.canvas
    if canvas is None:
        return Position(
            None,
            f"`{subject.id}` stands in none of the desk stage's states, which start with a "
            f"canvas: {subject.absent}",
        )
    outcome = _outcome(subject)
    if outcome is not None:
        return outcome
    run = _standing(subject)
    return Position(BY_STANDING[len(run)], _why_standing(canvas, run))


def _outcome(subject: Variant) -> Position | None:
    """The position the variant's outcome places it in, or None where it records none."""
    assert subject.canvas is not None
    recorded = subject.canvas.get("outcome")
    if recorded is None:
        return None
    kind = recorded.get("kind") if isinstance(recorded, Mapping) else None
    if not isinstance(kind, str) or kind not in BY_OUTCOME:
        raise Unreadable(
            f"the canvas at `{subject.rel}` records an outcome that is none of shortlisted, "
            f"shelved and split, so where the variant stands cannot be told: an outcome "
            f"outranks the verdicts"
        )
    when = day(as_mapping(recorded).get("when"))
    on = f" on {when}" if when is not None else ""
    if kind == "shortlisted":
        why = f"the person shortlisted the variant{on}, which outranks its verdicts"
    elif kind == "shelved":
        reason = as_mapping(recorded).get("reason")
        said = f": {_quoted(reason)}" if isinstance(reason, str) and reason.strip() else ""
        why = f"the person shelved the variant{on}{said}"
    else:
        into = [
            ref.id
            for ref in (
                ids.parse_ref(v, ids.CANVAS) for v in as_list(as_mapping(recorded).get("into"))
            )
            if ref is not None
        ]
        named = f" into {joined([f'`{v}`' for v in into])}" if into else ""
        why = f"the person split the variant{on}{named}"
    return Position(BY_OUTCOME[kind], why)


def _standing(subject: Variant) -> tuple[str, ...]:
    """The steps the person's yes stands on (`readings.standing`), once every verdict the
    run reaches is read: a verdict that holds no answer, where the run reaches it, leaves how
    far the run goes untold."""
    assert subject.canvas is not None
    verdicts = subject.canvas.get("verdicts")
    if verdicts is None:
        return ()
    if not isinstance(verdicts, Mapping):
        raise Unreadable(
            f"the canvas at `{subject.rel}` keeps its verdicts as something other than one "
            f"verdict for each step, so how far the person's yes runs cannot be told"
        )
    for step in STEPS:
        if verdicts.get(step) is None:
            break
        answer = readings.answer(subject.canvas, step)
        if answer is None:
            raise Unreadable(
                f"the verdict on {step} at `{subject.rel}` holds no answer, `yes` or `no`, so "
                f"how far the person's yes runs cannot be told"
            )
        if answer == "no":
            break
    return readings.standing(subject.canvas)


def _why_standing(canvas: Mapping[str, Any], run: tuple[str, ...]) -> str:
    if len(run) == len(STEPS):
        return f"the person's yes stands on {joined(list(run))}, and the variant has no outcome yet"
    following = STEPS[len(run)]
    has = "a no" if readings.answer(canvas, following) == "no" else "no verdict"
    if not run:
        return f"a canvas exists, and desirability has {has}"
    return f"the person's yes stands on {joined(list(run))}, and {following} has {has}"


# --- the desk stage's gates -------------------------------------------------------------------


def _untold(subject: Variant, steps: Sequence[str], *, against_the_goal: bool) -> list[str]:
    """What a gate needs and the files cannot tell: whether each yes on `steps` is stale,
    where its fingerprint cannot be compared with what it judged, which `gates` reads as
    fresh; and the idea's goal, where its file does not read and the move, or a yes it rests
    on, judges the variant against it."""
    assert subject.canvas is not None and subject.idea is not None
    model = subject.idea
    found: list[str] = []
    needs_goal = against_the_goal
    for step in steps:
        if readings.answer(subject.canvas, step) != "yes":
            continue
        if step in AGAINST_THE_GOAL and model.goal_unread:
            needs_goal = True
            continue
        checked = fingerprint.check_verdict(step, subject.canvas, model.goal)
        if checked.outcome == fingerprint.UNREADABLE:
            found.append(f"the verdict on {step} keeps no fingerprint that reads as one")
        elif checked.outcome == fingerprint.UNKNOWN_FORM:
            found.append(
                f"the verdict on {step} keeps a fingerprint of the canonical form "
                f"{checked.form}, which this version of the capability does not know"
            )
        elif checked.outcome == fingerprint.NO_TEXT:
            found.append(f"the fingerprint of the verdict on {step} cannot be taken: {checked.why}")
    if needs_goal and model.goal_unread:
        assert model.idea.goal is not None
        found.append(
            f"the idea's goal at `{model.idea.goal.rel}` cannot be read, and the move judges "
            f"the variant against it"
        )
    return found


def _sifted(subject: Variant, refusals: Sequence[Refusal]) -> list[Refusal]:
    """`refusals`, but where the idea's goal does not read, without those that call a verdict
    judged against the goal stale: compared with no goal, such a verdict reads as changed,
    and whether it is cannot be told (`_untold`). A refusal points into the canvas, and
    `gates` points a stale verdict's at its fingerprint."""
    assert subject.idea is not None
    if not subject.idea.goal_unread:
        return list(refusals)
    compared = {f"/verdicts/{step}/fingerprint" for step in AGAINST_THE_GOAL}
    return [refusal for refusal in refusals if refusal.pointer not in compared]


def passing(subject: Variant, step: str) -> Answer:
    """Whether the person's yes on `step` may move the variant into that step's state
    (DEC-003 point 2): the goal set, where the step judges the variant against it
    (`gates.judging`); each box the step judges holding an entry (`gates.yes_content`); and
    a yes that is not stale on each step before it (`gates.stale_before`). A missing link
    between entries is the check's warning, never a refusal. Before the command writes the
    yes and after, the gate reads the same canvas, the yes aside."""
    assert subject.canvas is not None and subject.idea is not None
    model = subject.idea
    before = STEPS[: STEPS.index(step)]
    refusals = [
        *gates.judging(step, model.goal_for_gates()),
        *gates.yes_content(step, subject.canvas),
        *gates.stale_before(step, subject.canvas, model.goal),
    ]
    held: list[str] = []
    if before:
        stale = "neither" if len(before) == 2 else "not"
        held.append(f"the variant has a yes on {joined(list(before))}, {stale} stale")
    if step in AGAINST_THE_GOAL:
        held.append("the idea's goal is set")
    held.append(JUDGED[step])
    return answered(
        _sifted(subject, refusals),
        _untold(subject, before, against_the_goal=step in AGAINST_THE_GOAL),
        f"a yes on {step} may stand: {'; '.join(held)}",
    )


def shortlisting(subject: Variant) -> Answer:
    """Whether the person's shortlisting may move the variant into shortlisted, or take its
    fingerprint anew where it is shortlisted already (DEC-003 point 2): a yes on all three
    steps (`gates.shortlisting`), none stale (`gates.stale_verdicts`). The shortlisting
    itself is the move, so the gate reads only the verdicts it rests on, which the command's
    write leaves as they were."""
    assert subject.canvas is not None and subject.idea is not None
    refusals = [
        *gates.shortlisting(subject.canvas),
        *gates.stale_verdicts(subject.canvas, subject.idea.goal),
    ]
    return answered(
        _sifted(subject, refusals),
        _untold(subject, STEPS, against_the_goal=True),
        f"the variant may be shortlisted: it has a yes on {joined(list(STEPS))}, none stale",
    )


def shelving(subject: Variant) -> Answer:
    """Whether the person's shelving may move the variant into shelved, from any state but
    shelved and split (DEC-003 point 2): a shelving records its reason. Before the command
    writes it, nothing recorded refuses it, since the variant has no outcome yet or is
    shortlisted. After, the canvas records it shelved with a reason that is not blank."""
    assert subject.canvas is not None
    recorded = subject.canvas.get("outcome")
    if recorded is None:
        return Answer(
            True,
            "the variant may be shelved: it has no outcome yet, and a shelving records its reason",
        )
    kind = recorded.get("kind") if isinstance(recorded, Mapping) else None
    if kind == "shortlisted":
        return Answer(
            True,
            "the variant may be shelved: a shortlisted variant may be, and a shelving records "
            "its reason",
        )
    if kind == "split":
        return Answer(False, "the variant is split, which is final: no split variant is shelved")
    if kind != "shelved":
        raise Unreadable(
            f"the canvas at `{subject.rel}` records an outcome that is none of shortlisted, "
            f"shelved and split, so whether the variant may be shelved cannot be told"
        )
    reason = as_mapping(recorded).get("reason")
    if isinstance(reason, str) and reason.strip():
        return Answer(True, "the canvas records the variant shelved, with its reason")
    return Answer(
        False, "the canvas records the variant shelved without a reason: a shelving says why"
    )


def splitting(subject: Variant) -> Answer:
    """Whether the person's split may move the variant into split, from sketched or a
    verdict's state (DEC-003 point 2): a split names the variants it was split into, each of
    which exists and names this one as the variant it comes from (DEC-002 point 5). Before
    the command writes the split, the variant has no outcome, and nothing recorded refuses
    it: the variants it will name are the command's, which the gate cannot see. After, the
    canvas records the variant split into at least one variant, each name a reference its
    idea's canvases resolve (`model.resolve`), and each variant it finds another, which names
    this one, through the predicate the check shares (`gates.split`; DEC-002 point 14). A
    name whose canvas lies in its place but does not read leaves the split untold, where
    nothing else refuses it."""
    assert subject.canvas is not None and subject.idea is not None
    recorded = subject.canvas.get("outcome")
    if recorded is None:
        return Answer(
            True,
            "the variant may be split: it has no outcome yet, and a split names the variants it "
            "was split into, each of which exists and names it as the variant it comes from",
        )
    kind = recorded.get("kind") if isinstance(recorded, Mapping) else None
    if kind == "shortlisted":
        return Answer(
            False,
            "the variant is shortlisted, and a variant is split only from sketched or a "
            "verdict's state",
        )
    if kind == "shelved":
        return Answer(False, "the variant is shelved, which is final: no shelved variant is split")
    if kind != "split":
        raise Unreadable(
            f"the canvas at `{subject.rel}` records an outcome that is none of shortlisted, "
            f"shelved and split, so whether the variant may be split cannot be told"
        )
    written = as_mapping(recorded).get("into")
    if written is not None and not isinstance(written, list):
        return Answer(
            False,
            "the canvas records the variants the variant was split into as something other "
            "than a list of them: a split names each variant it was split into",
        )
    if not written:
        return Answer(
            False,
            "the canvas records the variant split into no variant: a split names the variants "
            "it was split into",
        )
    model = subject.idea
    named: list[tuple[int, Mapping[str, Any]]] = []
    into: list[str] = []
    refusals: list[Refusal] = []
    untold: list[str] = []
    for index, value in enumerate(written):
        pointer = f"/outcome/into/{index}"
        lookup = model.resolve(value, ids.CANVAS)
        if isinstance(lookup, models.Found):
            named.append((index, lookup.subject.data))
            reference = ids.parse_ref(value, ids.CANVAS)
            into.append(f"`{reference.id if reference is not None else value}`")
        elif isinstance(lookup, models.NoReference):
            refusals.append(
                Refusal(
                    pointer,
                    f"the variant named at place {index + 1} of the split is no reference to a "
                    f"variant's canvas, `[canvas:<idea>--<variant>]`",
                )
            )
        elif isinstance(lookup, models.Foreign):
            refusals.append(
                Refusal(
                    pointer,
                    f"the variant is split into `{lookup.id}`, a variant of another idea, which "
                    f"an idea never names",
                )
            )
        else:
            unread = unread_file(model, ids.CANVAS, lookup.id)
            if unread is not None:
                untold.append(
                    f"the canvas of `{lookup.id}` at `{unread.rel}`, which the split names, "
                    f"cannot be read, so whether it names this variant as the one it comes "
                    f"from cannot be told"
                )
            else:
                refusals.append(
                    Refusal(
                        pointer,
                        f"the variant is split into `{lookup.id}`, which no canvas holds as its "
                        f"id: each variant a split names exists",
                    )
                )
    refusals.extend(gates.split(subject.id, named))
    return answered(
        refusals,
        untold,
        f"the canvas records the variant split into {joined(into)}, each of which exists and "
        f"names it as the variant it comes from",
    )


# --- asked of a subject's id ----------------------------------------------------------------------


def desk_stage_of(root: Path, subject: str) -> Position:
    """Where the variant `subject` stands in its desk stage, read from the project at
    `root`."""
    return desk_stage(variant(root, subject))


def desk_gate(judge: Callable[[Variant], Answer]) -> Callable[[Path, str], Answer]:
    """A desk stage's gate, `judge`, asked of the variant a subject's id names. A variant
    with no canvas stands in no state of the desk stage, so no move of it is open."""

    def asked(root: Path, subject: str) -> Answer:
        read = variant(root, subject)
        if read.canvas is None:
            return Answer(
                False,
                f"no move of the desk stage is open to `{subject}`, which stands in none of its "
                f"states without a canvas: {read.absent}",
            )
        return judge(read)

    return asked
