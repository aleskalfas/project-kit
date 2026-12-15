"""The specification of a variant: what the method learned about it, as one content model,
worked out from the idea's files when it is handed over or its status is shown, and the
fingerprint taken over it (lean-business DEC-007 points 2 and 4; DEC-008 points 3 and 5).

**What it holds** (`of_variant`), each part a key of the content:

- `purpose`: what the hand-off serves, the product or an experiment, only where one is
  named, so a reader that finds none knows that none was;
- `variant`: where it stands, its judgements gone stale, its archetype and sides, the variant
  it comes from, its authors and its outcome;
- `goal`: the idea's goal;
- `canvas`: each box's entries with their links, the estimate's inputs and the traction
  target, as the canvas holds them;
- `verdicts`: each desk verdict with its reason, and whether it is stale;
- `assumptions`: in rank order, each with its outcome, what it says, its kind, its source,
  the experiments that test it, and, for an open one alone, what the first build needs to
  test it, or None where the person has not said (`first_build`);
- `experiments`: each experiment on the variant, its declaration, its result worked out and
  the person's decision;
- `cycles`: each cycle that explores the variant, with its review;
- `research`: the idea's research notes, each with its sources in full;
- `findings`: the check's findings on the variant's files and on its experiments';
- `unproven`: the open assumptions, neither supported nor refuted, the riskiest first,
  which bound what the first build should be built to test;
- `credit`: the Lean Canvas credit line, since the specification travels without the
  README (DEC-001 point 5).

**The rules its parts keep** (point 2):

- **Nothing read against today.** No position that moves with the date: an experiment's or
  a cycle's state, a time box or a window as suspensions move them, or the days counted.
  The variant's own position, at the desk, moves with no date.
- **Each estimate made alone.** A draft that waits on an estimate, one of its authors having
  given none, gives no bar and no estimate (`withheld`). While any draft of the idea waits,
  each research note's findings and sources are left out too, since the capability cannot
  tell which findings were held back for it (DEC-006 point 6).
- **One way of writing a subject.** What the status's structured form writes of a subject,
  the variant's position, an assumption's rank and outcome, an experiment's kind, its
  expectation and outcome, a cycle's objective, key results and review, a note's question
  and day, is written here by the status's own code (`briefing`), and what it adds is added
  beside it.

**Its subjects** (`subjects`): each part's subjects by their kind and id, which the list
of what changed compares.

**Its fingerprint** (`fingerprint_of`) is taken over the content alone, never the heading
or the list of what changed, by the canonical form's code (`fingerprint.digest`), under the
specification's own form, `FORM`, which a release raises where the specification gains or
loses a part. Form 2 added the purpose and the answers (DEC-008 point 5), so a hand-off
taken under form 1 is never refused, nor reported as current, by a release alone.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from _lib import fingerprint, first_build, grid, ids, layout, research
from _lib.briefing import CycleStatus, ExperimentStatus, IdeaStatus, VariantStatus, goal_data
from _lib.findings import Finding
from _lib.fingerprint import Fingerprint
from _lib.handoff_purpose import Purpose
from _lib.model import IdeaModel
from _lib.reading import as_list, as_mapping

#: The version of what the specification covers, the form a hand-off's fingerprint names.
FORM = 2

#: What the fingerprint covers names it, so it never stands for another kind's.
OF = "hand-off"

#: The keys of the status's structured form that move with the date, which the
#: specification leaves out of a subject it writes as the status does.
DATED = ("state", "why", "window", "time_box")

#: An experiment's keys the specification writes apart from its stored fields.
APART = (
    "pkit_schema",
    "schema_version",
    "id",
    "kind",
    "assumption",
    "cycle",
    "declared",
    "stopped",
    "result",
    "decision",
)

#: A draft's bar, by its kind, and its estimates: what a draft that waits on an estimate
#: withholds.
WITHHELD = ("fit", "expected", "estimates")


def _without(value: object, *keys: str) -> dict[str, Any] | None:
    """The mapping `value` without `keys`, or None where it is no mapping."""
    if not isinstance(value, Mapping):
        return None
    return {key: item for key, item in value.items() if key not in keys}


def _dated_out(data: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in data.items() if key not in DATED}


def waits_on_estimate(experiment: Mapping[str, Any]) -> bool:
    """Whether a draft waits on an estimate: it is not declared, and one of its authors has
    given none, or it names no author and holds none (DEC-002 point 9; DEC-005)."""
    if isinstance(experiment.get("declared"), Mapping):
        return False
    given = {
        entry.get("by")
        for entry in as_list(experiment.get("estimates"))
        if isinstance(entry, Mapping)
    }
    authors = [name for name in as_list(experiment.get("authors")) if isinstance(name, str)]
    if not authors:
        return not given
    return any(name not in given for name in authors)


# --- what it holds --------------------------------------------------------------------------


def of_variant(
    idea: IdeaModel,
    status: IdeaStatus,
    own: str,
    findings: Sequence[Finding],
    purpose: Purpose | None = None,
) -> dict[str, Any] | None:
    """The specification of the variant `own` of `idea`, from its status, `status`, worked
    out by the status's code, and `findings`, the check's findings on the idea, handed over
    for `purpose`, None where none is named; None where its canvas, its file of assumptions
    or the list it holds does not read."""
    variant = idea.qualified(own)
    files = idea.idea.variants.get(own)
    shown = next((each for each in status.variants if each.at.id == variant), None)
    if files is None or files.canvas is None or files.canvas.data is None or shown is None:
        return None
    if shown.assumptions_unread is not None:
        return None
    canvas = files.canvas.data
    listed = files.assumptions.data if files.assumptions is not None else None
    experiments = [e for e in status.experiments if _tests(e, variant)]
    waiting = any(waits_on_estimate(e.data) for e in status.experiments if e.data is not None)
    named = {"purpose": purpose.as_data()} if purpose is not None else {}
    return {
        **named,
        "variant": _variant(shown, canvas),
        "goal": goal_data(idea.goal),
        "canvas": _canvas(canvas),
        "verdicts": _verdicts(canvas, shown.stale),
        "assumptions": _assumptions(idea, shown, listed),
        "experiments": [_experiment(e) for e in experiments],
        "cycles": [_cycle(c) for c in status.cycles if _explores(c, variant)],
        "research": _research(idea, status, waiting),
        "findings": _findings(findings, idea, files, experiments),
        "unproven": [
            a.id for a in shown.assumptions if a.id is not None and first_build.is_open(a.outcome)
        ],
        "credit": grid.CREDIT,
    }


def _variant(shown: VariantStatus, canvas: Mapping[str, Any]) -> dict[str, Any]:
    comes_from = ids.parse_ref(canvas.get("comes-from"), ids.CANVAS)
    return {
        **shown.at.as_data(),
        "stale": list(shown.stale),
        "archetype": canvas.get("archetype"),
        "sides": as_list(canvas.get("sides")),
        "comes_from": comes_from.id if comes_from is not None else None,
        "authors": as_list(canvas.get("authors")),
        "outcome": _without(canvas.get("outcome"), "fingerprint"),
    }


def _canvas(canvas: Mapping[str, Any]) -> dict[str, Any]:
    boxes = as_mapping(canvas.get("boxes"))
    return {
        "boxes": {
            box: [dict(entry) for entry in as_list(boxes.get(box)) if isinstance(entry, Mapping)]
            for box in fingerprint.BOXES
            if box in boxes
        },
        "viability": as_list(canvas.get("viability")),
        "traction": _without(canvas.get("traction")),
    }


def _verdicts(canvas: Mapping[str, Any], stale: Sequence[str]) -> list[dict[str, Any]]:
    held = as_mapping(canvas.get("verdicts"))
    return [
        {"step": step, **(_without(held[step], "fingerprint") or {}), "stale": step in stale}
        for step in fingerprint.STEPS
        if isinstance(held.get(step), Mapping)
    ]


def _assumptions(
    idea: IdeaModel, shown: VariantStatus, listed: Mapping[str, Any] | None
) -> list[dict[str, Any]]:
    """Each assumption in rank order, as the status writes it, with what it says, its kind,
    its source and the experiments that test it, and for an open one, what the first build
    needs, None where not yet said. A settled one shows none, whatever its entry holds."""
    held = {
        entry.get("id"): entry
        for entry in as_list(as_mapping(listed).get("assumptions"))
        if isinstance(entry, Mapping)
    }
    out: list[dict[str, Any]] = []
    for assumption in shown.assumptions:
        entry = as_mapping(held.get(assumption.id))
        tested = idea.experiments_on(assumption.id) if assumption.id is not None else []
        needs = first_build.answer(entry)
        answered = (
            {"first_build": needs.as_data() if needs is not None else None}
            if first_build.is_open(assumption.outcome)
            else {}
        )
        out.append(
            {
                **assumption.as_data(),
                "statement": entry.get("statement"),
                "kind": entry.get("kind"),
                "source": _without(entry.get("source")),
                "tested_by": [idea.qualified(e.own) for e in tested],
                **answered,
            }
        )
    return out


def _tests(experiment: ExperimentStatus, variant: str) -> bool:
    named = ids.parse_ref(as_mapping(experiment.data).get("assumption"), ids.ASSUMPTIONS)
    return named is not None and ids.qualifier(named.id) == variant


def _experiment(experiment: ExperimentStatus) -> dict[str, Any]:
    """An experiment as the status writes it, its position and time box aside, with its
    stored fields, its declaration's record, its result and its decision. A draft that waits
    on an estimate gives no bar and no estimate."""
    data = as_mapping(experiment.data)
    withheld = experiment.data is not None and waits_on_estimate(data)
    skipped = (*APART, *WITHHELD) if withheld else APART
    declared = _without(data.get("declared"), "fingerprint", "rested-on")
    return {
        **_dated_out(experiment.as_data()),
        "expected": None if withheld else experiment.expected(),
        "fields": {key: value for key, value in data.items() if key not in skipped},
        "declared": declared,
        "stopped": _without(data.get("stopped")),
        "result": _without(data.get("result")),
        "decision": _without(data.get("decision")),
        "withheld": withheld,
    }


def _explores(cycle: CycleStatus, variant: str) -> bool:
    return any(
        (named := ids.parse_ref(ref, ids.CANVAS)) is not None and named.id == variant
        for ref in as_list(as_mapping(cycle.data).get("variants"))
    )


def _cycle(cycle: CycleStatus) -> dict[str, Any]:
    """A cycle as the status writes it, its position and its window as worked out aside, with
    its window as planned and its review's reasons and who reviewed it."""
    data = as_mapping(cycle.data)
    window = as_mapping(data.get("window"))
    written = _dated_out(cycle.as_data())
    review = as_mapping(data.get("review"))
    if written.get("review") is not None:
        written["review"] = {
            **written["review"],
            "reasons": review.get("reasons"),
            "by": review.get("by"),
        }
    return {**written, "window": {"start": window.get("start"), "days": window.get("days")}}


def _research(idea: IdeaModel, status: IdeaStatus, waiting: bool) -> list[dict[str, Any]]:
    """Each research note as the status writes it, with its findings and each source it cites
    in full: its address, the day it was read and its excerpt. While a draft of the idea
    waits on an estimate, its findings and sources are withheld."""
    evidence = idea.idea.evidence
    records = {
        record.get("id"): record
        for record in as_list(as_mapping(evidence.data if evidence else None).get("records"))
        if isinstance(record, Mapping)
    }
    out: list[dict[str, Any]] = []
    for note in status.research:
        data = as_mapping(note.data)
        findings = data.get("findings")
        sources = [
            {"id": slug, **(_without(records.get(slug), "id") or {})}
            for slug in research.cited(data)
        ]
        out.append(
            {
                **note.as_data(),
                "findings": None if waiting else findings,
                "sources": [] if waiting else sources,
                "withheld": waiting,
            }
        )
    return out


def _findings(
    findings: Sequence[Finding],
    idea: IdeaModel,
    files: layout.Variant,
    experiments: Sequence[ExperimentStatus],
) -> list[dict[str, Any]]:
    """The check's findings on the variant's canvas, its assumptions and the files of the
    experiments that test them."""
    rels = {file.rel for file in (files.canvas, files.assumptions) if file is not None}
    for experiment in experiments:
        held = idea.idea.experiments.get(ids.own(experiment.at.id))
        if held is not None:
            rels.add(held.rel)
    return [f.as_data() for f in findings if f.location.split("#", 1)[0] in rels]


# --- its subjects and its fingerprint -------------------------------------------------------


def subjects(content: Mapping[str, Any]) -> dict[tuple[str, str], Any]:
    """Each subject the specification holds, by its kind and its id, with what it holds: the
    variant, the goal, each canvas entry, the estimate's inputs, the traction target, each
    verdict by its step, each assumption, experiment, cycle and research note, and each of
    the check's findings by its words."""
    found: dict[tuple[str, str], Any] = {}
    variant = as_mapping(content.get("variant"))
    found[("variant", str(variant.get("id")))] = dict(variant)
    found[("goal", "goal")] = content.get("goal")
    canvas = as_mapping(content.get("canvas"))
    for box, entries in as_mapping(canvas.get("boxes")).items():
        for index, entry in enumerate(as_list(entries)):
            held = as_mapping(entry)
            named = held.get("id") if isinstance(held.get("id"), str) else f"{box}#{index + 1}"
            found[("entry", named)] = {"box": box, **held}
    found[("inputs", "viability")] = canvas.get("viability")
    found[("traction", "target")] = canvas.get("traction")
    for kind, part, key in (
        ("verdict", "verdicts", "step"),
        ("assumption", "assumptions", "id"),
        ("experiment", "experiments", "id"),
        ("cycle", "cycles", "id"),
        ("research-note", "research", "id"),
    ):
        for index, item in enumerate(as_list(content.get(part))):
            held = as_mapping(item)
            named = held.get(key) if isinstance(held.get(key), str) else f"#{index + 1}"
            found[(kind, named)] = dict(held)
    for item in as_list(content.get("findings")):
        held = as_mapping(item)
        words = (
            f"{held.get('severity')} {held.get('location')} [{held.get('label')}]: "
            f"{held.get('message')}"
        )
        found[("finding", words)] = dict(held)
    return found


def fingerprint_of(content: Mapping[str, Any]) -> Fingerprint:
    """The fingerprint of the specification `content`, under its form. Raises
    fingerprint.FingerprintError where a value of it has no canonical text."""
    return Fingerprint(FORM, fingerprint.digest({"of": OF, "content": content}))
