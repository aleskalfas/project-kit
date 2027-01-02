"""The capability's check, a member of validation (DEC-002 point 11; COR-055 point 3): what the
files of the location show broken, whether a command or a hand edit wrote them, read as they stand
and never with today's date. Each file's shape, a reference that names nothing and an id given twice
are the core's data validation's, so the check reports only what that cannot see: the configuration
it cannot read, a file of the location's kinds outside it, a file whose name and id differ, a
product's record or findings file outside its product's folder, a record naming a record of another
product, a study a research file or a research note names that the evidence file of the folder
holding what it serves does not hold, and a research file, a findings file or a research note
serving, or a record or a note set aside naming, a kind of record the location holds none of, which
the core only warns of, and an exploration following a report or a lead that does not resolve; a
number two explorations, or two reports of one, share (`research_numbers`); what a product's shaping
holds broken (`shaping_checks`), what its element tree does (`element_checks`), what its elements
act on (`acts_on_checks`), what those that are a kind of another do (`kind_of_checks`), what its
sketch requests do (`sketch_request_checks`), what its saved sketches and kept views do, whose pages
it reads (`sketch_saved_checks`, `kept_view_checks`), what its field pictures do (`picture_checks`),
what its field places do (`field_place_checks`), what the lists of its field's models do
(`field_model_checks`), what its elements take after does (`takes_after_checks`), with what is
invented and left out on purpose beside it (`origin_checks`), and what a sketch request brings of
that (`sketch_brings_checks`); and, as a warning, each judgement that needs a look (`looks`), what
an element takes after among them, and each Markdown copy of a report, an exploration or a product's
shaping that differs from what it is generated from, or is missing (`copies`, `shaping_copy`). What
is at risk, a factor's support and the findings taken against an earlier version are the status's,
never the check's. Each finding's label is listed in the README's "The check"."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from _lib.application.status import looks
from _lib.common import config, ids, layout, listing, model
from _lib.common import location as locations
from _lib.common.findings import ERROR, WARNING, Finding, ordered
from _lib.common.reading import as_list, as_mapping
from _lib.common.root import CONFIG
from _lib.pictures import picture_checks
from _lib.real_use.models import field_model_checks
from _lib.real_use.origins import origin_checks
from _lib.real_use.places import field_place_checks, field_places
from _lib.real_use.takes_after import takes_after_checks
from _lib.records import kinds
from _lib.records.elements import acts_on_checks, element_checks, elements, kind_of_checks
from _lib.records.references import Reference
from _lib.records.shaping import shaping_checks, shaping_copy
from _lib.research import copies, notes, research_numbers
from _lib.sketches import sketches
from _lib.sketches.brings import sketch_brings_checks
from _lib.sketches.kept_views import kept_view_checks, kept_views
from _lib.sketches.requests import sketch_request_checks, sketch_requests
from _lib.sketches.saving import sketch_saved_checks

#: Where each file's shape, and each reference that names nothing, is checked.
SHAPE = (
    "each file's shape, and each reference that names nothing, is checked by `pkit validate`'s "
    "`data` member, or by `pkit data validate {}`; this check judges what they leave open"
)

#: The kinds of a product's records, each kept in its product's folder.
_OF_PRODUCT = (
    ids.EXPERIENCE_NAMESPACE,
    *ids.PRODUCT_KINDS,
    *dict.fromkeys(ids.SLUGGED_KINDS.values()),
    ids.SPLIT_FROM_NAMESPACE,
    ids.ELEMENT_NAMESPACE,
    ids.VIEW_NAMESPACE,
    ids.FIELD_MODELS_NAMESPACE,
    ids.TAKES_AFTER_NAMESPACE,
)

#: The kinds that keep some references below their top, each with how all it keeps are read.
_NESTED: Mapping[str, Callable[[Mapping[str, Any]], list[Reference]]] = {
    ids.ELEMENT_NAMESPACE: elements.references,
    ids.SKETCH_REQUEST_NAMESPACE: sketch_requests.references,
    ids.SKETCH_NAMESPACE: sketches.references,
    ids.VIEW_NAMESPACE: kept_views.references,
    ids.FIELD_PLACE_NAMESPACE: field_places.references,
}

#: What the person does to a record that needs a look, where it is not edited, by its kind.
_LOOKED = {
    ids.SHAPING_POINT_NAMESPACE: "settle it again, set it aside or open it again",
    ids.SKETCH_NAMESPACE: (
        "have it drawn again, `pkit product sketch request redraw`, or set it aside"
    ),
    ids.VIEW_NAMESPACE: "retire it, `pkit product view retire`",
    ids.TAKES_AFTER_NAMESPACE: (
        "change it, `pkit product element takes-after change`, or its element's words, `pkit "
        "product element change` with `--answers`, or drop it, `drop`"
    ),
}


@dataclass
class Report:
    """What the check found: summary lines, and the findings, the errors first."""

    summary: list[str]
    findings: list[Finding] = field(default_factory=list)


def check(root: Path) -> Report:
    """Check the files of the location the project reads (`location.for_reading`)."""
    try:
        where = locations.for_reading(root)
        visibility = config.read(root).visibility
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
    found.extend(_named_nothing(held))
    found.extend(_looks(root, held))
    for served_id, research in held.research.items():
        found.extend(_studies(root, research))
        served = model.served_by(research)
        if served is not None and not held.of_kind(served[0]):
            found.append(_serves_nothing(research, served[0], served_id))
    if not held.of_kind(model.FINDINGS_SERVE):
        for served_id, findings in held.findings.items():
            found.append(_serves_nothing(findings, model.FINDINGS_SERVE, served_id))
    found.extend(_notes(root, held))
    found.extend(_follows(held))
    found.extend(research_numbers.findings(held))
    found.extend(shaping_checks.findings(held))
    found.extend(element_checks.findings(held))
    found.extend(acts_on_checks.findings(held))
    found.extend(kind_of_checks.findings(held))
    found.extend(sketch_request_checks.findings(root, held))
    found.extend(sketch_saved_checks.findings(root, held))
    found.extend(picture_checks.findings(root, held, visibility))
    found.extend(kept_view_checks.findings(root, held))
    found.extend(field_place_checks.findings(root, held))
    found.extend(field_model_checks.findings(root, held))
    found.extend(takes_after_checks.findings(root, held))
    found.extend(origin_checks.findings(root, held))
    found.extend(sketch_brings_checks.findings(root, held))
    found.extend(_copies(root, held))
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
    """A record's file, or a research note's, named other than its id, and a file that lies beside
    a record, such as a research file, named other than that record."""
    found: list[Finding] = []
    for kind, records in [*held.records.items(), (ids.NOTE_NAMESPACE, held.notes)]:
        for record_id, record in records.items():
            if layout.name_of(record.rel) != record_id:
                named = layout.name_of(record.rel)
                said = (
                    f"the file is named `{named}`, and the {ids.spoken(kind)}'s id is `{record_id}`"
                )
                found.append(
                    Finding(ERROR, record.rel, f"{said}: name it `{record_id}.yaml`", "name")
                )
    for files, what, suffix in (
        (held.research, "research", layout.RESEARCH_SUFFIX),
        (held.findings, "findings", layout.FINDINGS_SUFFIX),
        (held.pictures, "pictures", layout.PICTURES_SUFFIX),
        (held.pictures_yes, "pictures' yes", layout.PICTURES_YES_SUFFIX),
        (held.fact_reviews, "fact review", layout.FACT_REVIEW_SUFFIX),
        (held.place_reviews, "fact review", layout.FACT_REVIEW_SUFFIX),
        (held.models_reviews, "fact review", layout.FACT_REVIEW_SUFFIX),
        (held.brought, "takes-after", layout.BROUGHT_SUFFIX),
    ):
        for served_id, record in files.items():
            if layout.name_of(record.rel) != served_id:
                named = layout.name_of(record.rel)
                said = f"the {what} file is named `{named}`, and it serves `{served_id}`"
                wanted = f"{served_id}{suffix}"
                found.append(Finding(ERROR, record.rel, f"{said}: name it `{wanted}`", "name"))
    return found


def _products(held: model.Holdings) -> list[Finding]:
    """A product's record, or a principle use's findings file, whose file lies outside its
    product's folder, and a record that names a record of another product (DEC-002 point 3)."""
    found: list[Finding] = []
    placed = [
        (record_id, record)
        for kind in _OF_PRODUCT
        for record_id, record in held.of_kind(kind).items()
    ]
    placed.extend(held.findings.items())
    placed.extend(held.pictures_yes.items())
    placed.extend(held.fact_reviews.items())
    placed.extend(held.place_reviews.items())
    placed.extend(held.models_reviews.items())
    placed.extend(held.brought.items())
    for record_id, record in placed:
        named = ids.named(record_id)
        product = named.product if named is not None else None
        lies_in = layout.product_of(held.location, record.rel)
        if product is not None and lies_in != product:
            wanted = layout.product_folder(held.location, product)
            message = f"a record of the product `{product}` lies outside `{wanted}/`: move it"
            found.append(Finding(ERROR, record.rel, message, "product"))
    for kind in (*kinds.NAMES, *_NESTED):
        for record_id, record in held.of_kind(kind).items():
            owner = ids.named(record_id)
            for each in _references(kind, record):
                other = ids.named(each.id)
                if owner is None or other is None or other.product in (None, owner.product):
                    continue
                message = (
                    f"the {ids.spoken(kind)} `{record_id}` names `{each.token}`, a record of the "
                    f"product `{other.product}`: a product's records name only its own records "
                    f"and the shared principles"
                )
                found.append(Finding(ERROR, f"{record.rel}#{each.pointer}", message, "product"))
    return found


def _named_nothing(held: model.Holdings) -> list[Finding]:
    """Each reference a record keeps to a kind of record the location holds none of, which the
    core's data validation only warns of (DEC-002 point 11)."""
    found: list[Finding] = []
    for kind in (*kinds.NAMES, *_NESTED):
        for record_id, record in held.of_kind(kind).items():
            for each in _references(kind, record):
                if each.id is None or held.of_kind(each.kind):
                    continue
                message = (
                    f"the {ids.spoken(kind)} `{record_id}` names `{each.token}`, and the location "
                    f"holds no {ids.spoken(each.kind)}"
                )
                found.append(Finding(ERROR, f"{record.rel}#{each.pointer}", message, "refers"))
    return found


def _references(kind: str, record: model.Record) -> list[Reference]:
    """Each reference the record `record`, of the kind `kind`, keeps to a record of the
    location."""
    if kind in _NESTED:
        return _NESTED[kind](record.data)
    return [each for refs in kinds.NAMES[kind] for each in refs.references(record.data)]


def _looks(root: Path, held: model.Holdings) -> list[Finding]:
    """Each record a judgement rests on that asks for a look at it, as a warning (DEC-002 point
    11)."""
    found: list[Finding] = []
    for record_id, needs in looks.everything(root, held).items():
        for look in needs.looks:
            message = (
                f"the {needs.spoken} `{record_id}` needs a look: {look.said()}; "
                f"{_LOOKED.get(needs.kind, 'edit it')}, or confirm that it still holds, "
                f"`pkit product confirm {record_id} --because <reason>`"
            )
            place = f"{needs.record.rel}#{look.place}"
            found.append(Finding(WARNING, place, message, "look"))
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


def _notes(root: Path, held: model.Holdings) -> list[Finding]:
    """Each study a research note cites that the evidence file of the folder holding what it serves
    does not hold; a note serving a kind of record the location holds none of; and a note a
    research file sets aside where the location holds no research note (DEC-002 point 11)."""
    found: list[Finding] = []
    for note in held.notes.values():
        served = model.served_by(note)
        if served is None:
            continue
        kind, served_id = served
        if not held.of_kind(kind):
            found.append(_serves_nothing(note, kind, served_id, "research note"))
            continue
        hit = held.find(served_id)
        if hit is not None:
            found.extend(_cited(root, note, layout.evidence_beside(hit.record.rel)))
    if not held.notes:
        for research in held.research.values():
            for index, note_id in enumerate(notes.set_aside(research)):
                message = (
                    f"the research file sets aside `{ids.reference(ids.NOTE_NAMESPACE, note_id)}`, "
                    f"and the location holds no research note"
                )
                place = f"{research.rel}#/{notes.SET_ASIDE}/{index}/note"
                found.append(Finding(ERROR, place, message, "refers"))
    return found


def _follows(held: model.Holdings) -> list[Finding]:
    """Each exploration that follows a report or a lead that does not resolve: a report
    where the location holds no research note, which the core's data validation only warns of, a
    note that answers no exploration, a report of another product, or a lead the report does not
    hold (DEC-002 point 11; DEC-005 point 1)."""
    found: list[Finding] = []
    for exploration_id, record in held.of_kind(ids.EXPLORATION_NAMESPACE).items():
        follows = as_mapping(record.data.get("follows"))
        report_id = ids.referred(follows.get("report"), ids.NOTE_NAMESPACE)
        if report_id is None:
            continue
        place = f"{record.rel}#/follows"
        token = ids.reference(ids.NOTE_NAMESPACE, report_id)
        if not held.notes:
            message = (
                f"the exploration `{exploration_id}` follows `{token}`, and the location "
                f"holds no research note"
            )
            found.append(Finding(ERROR, f"{place}/report", message, "refers"))
            continue
        report = held.notes.get(report_id)
        if report is None:
            continue
        served = model.served_by(report)
        if served is None or served[0] != ids.EXPLORATION_NAMESPACE:
            message = (
                f"the exploration `{exploration_id}` follows `{token}`, a research note "
                f"that answers no exploration, so it holds no lead"
            )
            found.append(Finding(ERROR, f"{place}/report", message, "follows"))
            continue
        owner, other = ids.named(exploration_id), ids.named(served[1])
        if owner is not None and other is not None and owner.product != other.product:
            message = (
                f"the exploration `{exploration_id}` follows `{token}`, a report of the "
                f"product `{other.product}`: a product's records name only its own records"
            )
            found.append(Finding(ERROR, f"{place}/report", message, "product"))
            continue
        lead = follows.get("lead")
        numbers = [as_mapping(each).get("number") for each in as_list(report.data.get("leads"))]
        if lead not in numbers:
            message = (
                f"the exploration `{exploration_id}` follows lead {lead} of `{token}`, "
                f"which holds no lead {lead}"
            )
            found.append(Finding(ERROR, f"{place}/lead", message, "follows"))
    return found


def _copies(root: Path, held: model.Holdings) -> list[Finding]:
    """Each Markdown copy of a report, an exploration or a product's shaping that is missing, or
    differs from what it is generated from, as a warning (DEC-002 point 11; DEC-005 point 2;
    DEC-006 point 8)."""
    found: list[Finding] = []
    expected = {**copies.expected(root, held), **shaping_copy.expected(held)}
    for rel, text in expected.items():
        path = root / rel
        try:
            standing = path.read_bytes().decode("utf-8") if path.is_file() else None
        except (OSError, UnicodeDecodeError):
            standing = ""
        if standing == text:
            continue
        said = "is missing" if standing is None else "differs from what it is generated from"
        message = (
            f"the Markdown copy {said}: the commands write it again whenever what it is generated "
            f"from changes; until then, restore it from version control, such as "
            f"`git restore {rel}`, and never edit it"
        )
        found.append(Finding(WARNING, rel, message, "copy"))
    return found


def _cited(root: Path, note: model.Record, evidence: str) -> list[Finding]:
    """Each study the research note `note` cites that the evidence file `evidence` does not
    hold."""
    slugs = model.evidence_slugs(root, evidence)
    missing = [slug for slug in notes.cited(note.data) if slugs is None or slug not in slugs]
    if not missing:
        return []
    named = ", ".join(f"`{slug}`" for slug in missing)
    held = (
        f"`{evidence}` holds no record {named}"
        if slugs is not None
        else (f"no `{evidence}` can be read, to hold {named}")
    )
    message = f"{held}: add each study there with `pkit evidence add`"
    return [Finding(ERROR, f"{note.rel}#/findings", message, "study")]


def _serves_nothing(
    served_by: model.Record, kind: str, served_id: str, what: str | None = None
) -> Finding:
    """A file serving a kind of record the location holds none of: a research file, a findings
    file, or, where `what` names it, a research note."""
    if what is None:
        what = "findings file" if kind == model.FINDINGS_SERVE else "research file"
    message = (
        f"the {what} serves `{ids.reference(kind, served_id)}`, and the location holds no "
        f"{ids.spoken(kind)}"
    )
    return Finding(ERROR, f"{served_by.rel}#/{kind}", message, "serves")
