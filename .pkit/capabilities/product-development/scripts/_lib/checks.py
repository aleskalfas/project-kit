"""The capability's check, a member of validation (DEC-002 point 11; COR-055 point 3): what the
files of the location show broken, whether a command or a hand edit wrote them, read as they stand
and never with today's date. Each file's shape, a reference that names nothing and an id given twice
are the core's data validation's, so the check reports only what that cannot see: the configuration
it cannot read, a file of the location's kinds outside it, a file whose name and id differ, a
product's record outside its product's folder or answering another product's factor, a study a
research file names that its folder's evidence file does not hold, and a research file serving a
principle or a factor where the location holds none of its kind, which the core only warns of. Each
finding's label is listed in the README's "The check"."""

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
    found.extend(_products(held))
    for served_id, research in held.research.items():
        found.extend(_studies(root, research))
        served = model.served_by(research)
        if served is not None and not held.of_kind(served[0]):
            found.append(_serves_nothing(research, served[0], served_id))
    origin = "recorded" if where.recorded else "the default, not recorded yet"
    count = len(held.principles)
    noun = "principle" if count == 1 else "principles"
    products = len(held.products)
    summary = [
        f"{count} {noun} in `{where.path}` ({origin})",
        f"{products} {'product' if products == 1 else 'products'}",
        SHAPE.format(where.path),
    ]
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
    """A record's file named other than its id, and a research file named other than the principle
    or factor it serves."""
    found: list[Finding] = []
    for kind, records in held.records.items():
        for record_id, record in records.items():
            if layout.name_of(record.rel) != record_id:
                named = layout.name_of(record.rel)
                said = f"the file is named `{named}`, and the {kind}'s id is `{record_id}`"
                found.append(
                    Finding(ERROR, record.rel, f"{said}: name it `{record_id}.yaml`", "name")
                )
    for served_id, record in held.research.items():
        if layout.name_of(record.rel) != served_id:
            named = layout.name_of(record.rel)
            said = f"the research file is named `{named}`, and it serves `{served_id}`"
            wanted = f"{served_id}{layout.RESEARCH_SUFFIX}"
            found.append(Finding(ERROR, record.rel, f"{said}: name it `{wanted}`", "name"))
    return found


def _products(held: model.Holdings) -> list[Finding]:
    """A product's record whose file lies outside its product's folder, and an intended experience
    that answers a factor of another product (DEC-002 point 3)."""
    found: list[Finding] = []
    for kind in (ids.EXPERIENCE_NAMESPACE, ids.QUALITY_NAMESPACE, ids.FACTOR_NAMESPACE):
        for record_id, record in held.of_kind(kind).items():
            named = ids.named(record_id)
            product = named.product if named is not None else None
            lies_in = layout.product_of(held.location, record.rel)
            if product is not None and lies_in != product:
                wanted = layout.product_folder(held.location, product)
                message = f"a record of the product `{product}` lies outside `{wanted}/`: move it"
                found.append(Finding(ERROR, record.rel, message, "product"))
    for record_id, record in held.of_kind(ids.EXPERIENCE_NAMESPACE).items():
        named = ids.named(record_id)
        for index, token in enumerate(as_list(record.data.get("factors"))):
            factor = ids.named(ids.referred(token, ids.FACTOR_NAMESPACE))
            if named is None or factor is None or factor.product == named.product:
                continue
            message = (
                f"the intended experience of `{named.product}` answers `{token}`, a factor of the "
                f"product `{factor.product}`: a product answers only its own factors"
            )
            found.append(Finding(ERROR, f"{record.rel}#/factors/{index}", message, "product"))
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


def _serves_nothing(research: model.Record, kind: str, served_id: str) -> Finding:
    message = (
        f"the research file serves `{ids.reference(kind, served_id)}`, and the location holds no "
        f"{kind}"
    )
    return Finding(ERROR, f"{research.rel}#/{kind}", message, "serves")
