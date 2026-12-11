"""The capability's check, a member of validation (DEC-002 point 11; COR-055 point 3): what the
files of the location show broken, whether a command or a hand edit wrote them, read as they stand
and never with today's date. Each file's shape, a reference that names nothing and an id given twice
are the core's data validation's, so the check reports only what that cannot see: the configuration
it cannot read, a file of the location's kinds outside it, a file whose name and id differ, a study
a research file names that its folder's evidence file does not hold, and a research file serving a
principle where the location holds none, which the core only warns of. Each finding's label is
listed in the README's "The check"."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from _lib import config, ids, layout, listing, model
from _lib import location as locations
from _lib.findings import ERROR, Finding, ordered
from _lib.reading import as_list, as_mapping
from _lib.root import CONFIG

#: Where each file's shape, and each reference that names nothing, is checked.
SHAPE = (
    "each file's shape, and each reference that names nothing, is checked by `pkit validate`'s "
    "`data` member, or by `pkit data validate {}`; this check judges what they leave open"
)


@dataclass
class Report:
    """What the check found: summary lines, and the findings, the errors first."""

    summary: list[str]
    findings: list[Finding] = field(default_factory=list)


def check(root: Path) -> Report:
    """Check the files of the location the project reads (`location.for_reading`)."""
    try:
        where = locations.for_reading(root)
    except config.ConfigRefused as exc:
        return Report(
            ["the configuration cannot be read"], [Finding(ERROR, CONFIG, str(exc), "config")]
        )
    if where is None:
        return Report(
            [f"no principles: nothing is recorded, and `{locations.DEFAULT}` is no folder"]
        )
    try:
        held = model.read(root, where.path)
        found = [_outside(rel, where.path) for rel in model.outside(root, where.path)]
    except listing.ListingFailed as exc:
        failed = Finding(ERROR, where.path, f"git cannot list the files: {exc}", "listing")
        return Report(["the files cannot be listed"], [failed])
    found.extend(_names(held))
    for principle_id, research in held.research.items():
        found.extend(_studies(root, research))
        if not held.principles:
            found.append(_serves_nothing(research, principle_id))
    origin = "recorded" if where.recorded else "the default, not recorded yet"
    count = len(held.principles)
    noun = "principle" if count == 1 else "principles"
    summary = [f"{count} {noun} in `{where.path}` ({origin})", SHAPE.format(where.path)]
    return Report(summary, ordered(found))


def _outside(rel: str, location: str) -> Finding:
    return Finding(
        ERROR,
        rel,
        f"a file of the capability's data lies outside the location, `{location}/`: move it there, "
        f"or remove it",
        "outside",
    )


def _names(held: model.Holdings) -> list[Finding]:
    """A principle's file named other than its id, and a research file named other than the
    principle it serves."""
    found: list[Finding] = []
    for principle_id, record in held.principles.items():
        if layout.name_of(record.rel) != principle_id:
            named = layout.name_of(record.rel)
            said = f"the file is named `{named}`, and the principle's id is `{principle_id}`"
            found.append(
                Finding(ERROR, record.rel, f"{said}: name it `{principle_id}.yaml`", "name")
            )
    for principle_id, record in held.research.items():
        if layout.name_of(record.rel) != principle_id:
            named = layout.name_of(record.rel)
            said = f"the research file is named `{named}`, and it serves `{principle_id}`"
            wanted = f"{principle_id}{layout.RESEARCH_SUFFIX}"
            found.append(Finding(ERROR, record.rel, f"{said}: name it `{wanted}`", "name"))
    return found


def _studies(root: Path, research: model.Record) -> list[Finding]:
    """Each study the research file names that the evidence file of its folder does not hold."""
    evidence = layout.evidence_beside(research.rel)
    slugs = model.evidence_slugs(root, evidence)
    found: list[Finding] = []
    for index, entry in enumerate(as_list(research.data.get("studies"))):
        slug = as_mapping(entry).get("study")
        if not isinstance(slug, str) or (slugs is not None and slug in slugs):
            continue
        held = (
            f"`{evidence}` holds no record `{slug}`"
            if slugs is not None
            else f"no `{evidence}` can be read"
        )
        message = f"{held}: add the study with `pkit evidence add`, or take its verdict out"
        found.append(Finding(ERROR, f"{research.rel}#/studies/{index}/study", message, "study"))
    return found


def _serves_nothing(research: model.Record, principle_id: str) -> Finding:
    message = (
        f"the research file serves `{ids.reference(ids.PRINCIPLE_NAMESPACE, principle_id)}`, and "
        f"the location holds no principle"
    )
    return Finding(ERROR, f"{research.rel}#/principle", message, "serves")
