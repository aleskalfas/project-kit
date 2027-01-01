"""The location's files read once, and the one lookup from an id to its file (DEC-002 point 6): each
principle, intended experience, quality, factor, principle use, product choice, exploration, shaping
point, variation, record of where a product was split from, element, sketch request, sketch, kept
view, field place, list of field models and file of links by the id written in it, wherever in the
location its file lies, an element's id read by its number and a kept view's by its numbers and its
letter, so an earlier name still leads to either (DEC-007 point 3; DEC-008 point 1), each research
file by the principle, factor or exploration it names, each findings file by the principle use it
names, each yes to pictures by its exploration and each record of pictures by its report, each
field place's fact review by the place and that of each list of field models by the list, each
sketch request's fact reviews, and what it brings of the real things its elements take after, by
the request, each research note by its id, each product by its folder, and each folder's evidence
slugs. A file that names no schema of the capability is left out, and one that cannot be read is
noted, so
the check and the commands read one answer."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from _lib.common import ids, layout, listing
from _lib.common.reading import ReadError, as_list, as_mapping, read_yaml

#: The kind of record each schema of a record holds, as the namespace it is.
KINDS = {
    layout.PRINCIPLE: ids.PRINCIPLE_NAMESPACE,
    layout.EXPERIENCE: ids.EXPERIENCE_NAMESPACE,
    layout.QUALITY: ids.QUALITY_NAMESPACE,
    layout.FACTOR: ids.FACTOR_NAMESPACE,
    layout.PRINCIPLE_USE: ids.PRINCIPLE_USE_NAMESPACE,
    layout.CHOICE: ids.CHOICE_NAMESPACE,
    layout.EXPLORATION: ids.EXPLORATION_NAMESPACE,
    layout.SHAPING_POINT: ids.SHAPING_POINT_NAMESPACE,
    layout.VARIATION: ids.VARIATION_NAMESPACE,
    layout.SPLIT_FROM: ids.SPLIT_FROM_NAMESPACE,
    layout.ELEMENT: ids.ELEMENT_NAMESPACE,
    layout.SKETCH_REQUEST: ids.SKETCH_REQUEST_NAMESPACE,
    layout.SKETCH: ids.SKETCH_NAMESPACE,
    layout.VIEW: ids.VIEW_NAMESPACE,
    layout.FIELD_PLACE: ids.FIELD_PLACE_NAMESPACE,
    layout.FIELD_MODELS: ids.FIELD_MODELS_NAMESPACE,
    layout.TAKES_AFTER: ids.TAKES_AFTER_NAMESPACE,
}

#: The kinds whose studies the person gives a verdict on, each by the key its research file names
#: it under.
SERVED = (ids.PRINCIPLE_NAMESPACE, ids.FACTOR_NAMESPACE)

#: The kinds a research note, and a research file, may serve, each by the key it names it under: an
#: exploration's reports are notes serving it, and its research file keeps only the reports
#: set aside, never a verdict (DEC-005 points 2 and 3).
NOTES_SERVE = (*SERVED, ids.EXPLORATION_NAMESPACE)

#: The kind a findings file serves, by the key it names it under (DEC-002 point 9).
FINDINGS_SERVE = ids.PRINCIPLE_USE_NAMESPACE

#: The key a field place keeps its used things under, and the key each keeps its number within the
#: place under, which no other one takes (DEC-012 point 1).
USED_THINGS = "used-things"
NUMBER = "number"

#: The key a list of field models keeps its models under, each by its id (DEC-014 point 1).
MODELS = "models"


@dataclass(frozen=True)
class Record:
    """A file of the location: its path relative to the project root, and its value."""

    rel: str
    data: Mapping[str, Any]


@dataclass(frozen=True)
class Found:
    """A record found by its id: its kind, as a namespace, and its file."""

    kind: str
    record: Record


@dataclass
class Holdings:
    """What the location holds: its records by their kind and id, the research files and the
    findings files by the id each serves, the yes to pictures by the exploration it is given on, the
    records of pictures by their report, the fact reviews by their sketch request, those of field
    places, `place_reviews`, by their place, those of lists of field models, `models_reviews`, by
    their list, and by a request too what is `brought` of the real
    things its elements take after, the files that lie among the reports' pictures, the research
    notes by their id, its products by their id with their folders, the file of the ids given, and
    each file that could not be read, with why."""

    location: str
    records: dict[str, dict[str, Record]] = field(
        default_factory=lambda: {kind: {} for kind in KINDS.values()}
    )
    research: dict[str, Record] = field(default_factory=dict)
    findings: dict[str, Record] = field(default_factory=dict)
    pictures_yes: dict[str, Record] = field(default_factory=dict)
    pictures: dict[str, Record] = field(default_factory=dict)
    fact_reviews: dict[str, Record] = field(default_factory=dict)
    place_reviews: dict[str, Record] = field(default_factory=dict)
    models_reviews: dict[str, Record] = field(default_factory=dict)
    brought: dict[str, Record] = field(default_factory=dict)
    picture_files: list[str] = field(default_factory=list)
    notes: dict[str, Record] = field(default_factory=dict)
    products: dict[str, str] = field(default_factory=dict)
    numbering: Record | None = None
    unreadable: list[tuple[str, str]] = field(default_factory=list)

    @property
    def principles(self) -> dict[str, Record]:
        """The principles, by their ids."""
        return self.records[ids.PRINCIPLE_NAMESPACE]

    def of_kind(self, kind: str) -> dict[str, Record]:
        """The records of `kind`, by their ids."""
        return self.records[kind]

    def find(self, record_id: str) -> Found | None:
        """The record whose id is `record_id`, of whatever kind, or None. An element is found by its
        number, and a kept view by its numbers and its letter, whatever names the id gives (DEC-007
        point 3; DEC-008 point 1)."""
        for kind, held in self.records.items():
            if record_id in held:
                return Found(kind, held[record_id])
        element = self.element(record_id)
        if element is not None:
            return Found(ids.ELEMENT_NAMESPACE, element)
        view = self.view(record_id)
        return Found(ids.VIEW_NAMESPACE, view) if view is not None else None

    def element(self, element_id: str) -> Record | None:
        """The element the number in `element_id` names, or None."""
        held = self.records[ids.ELEMENT_NAMESPACE]
        if element_id in held or ids.element_name(element_id) is None:
            return held.get(element_id)
        wanted = ids.read_numbered(element_id)
        return next(
            (record for each, record in held.items() if ids.read_numbered(each) == wanted), None
        )

    def view(self, view_id: str) -> Record | None:
        """The kept view the numbers and the letter in `view_id` name, or None."""
        wanted = ids.read_kept(view_id)
        if wanted is None:
            return None
        for each, record in self.records[ids.VIEW_NAMESPACE].items():
            read = ids.read_kept(each)
            if read is not None and (read.product, read.code) == (wanted.product, wanted.code):
                return record
        return None

    def research_of(self, served_id: str) -> Record | None:
        """The research file that serves the principle or factor `served_id`, or None."""
        return self.research.get(served_id)

    def of_product(self, product: str, kind: str) -> dict[str, Record]:
        """The records of `kind` whose ids name `product`, by their ids, in id order."""
        return {
            record_id: record
            for record_id, record in sorted(self.records[kind].items())
            if (named := ids.named(record_id)) is not None and named.product == product
        }

    def with_record(self, kind: str, record: Record) -> Holdings:
        """These holdings, with `record`, of `kind`, as a write would leave them."""
        records = {**self.records, kind: {**self.records[kind], str(record.data["id"]): record}}
        return replace(self, records=records)

    def with_place_review(self, place_id: str, review: Record) -> Holdings:
        """These holdings, with `review` as the fact review of the field place `place_id`, as a
        write would leave them."""
        return replace(self, place_reviews={**self.place_reviews, place_id: review})

    def with_note(self, note: Record) -> Holdings:
        """These holdings, with the research note `note`, as a write would leave them."""
        return replace(self, notes={**self.notes, str(note.data["id"]): note})

    def with_research(self, served_id: str, research: Record) -> Holdings:
        """These holdings, with `research` as the research file serving `served_id`, as a write
        would leave them."""
        return replace(self, research={**self.research, served_id: research})

    def numbered(self) -> list[ids.Numbered]:
        """Each numbered record's id, a research note's among them, each used thing's within its
        field place and each model's within its product's list, read as its numbering and its
        number."""
        given = [
            *(record_id for held in self.records.values() for record_id in held),
            *self.notes,
            *self._used_things(),
            *self._models(),
        ]
        found = (ids.read_numbered(record_id) for record_id in given)
        return [numbered for numbered in found if numbered is not None]

    def _used_things(self) -> list[str]:
        """The id of each used thing the field places hold, those set aside among them."""
        return [
            ids.used_thing_id(place_id, number)
            for place_id, record in self.records[ids.FIELD_PLACE_NAMESPACE].items()
            for entry in as_list(record.data.get(USED_THINGS))
            if isinstance(number := as_mapping(entry).get(NUMBER), int)
        ]

    def _models(self) -> list[object]:
        """The id of each model the lists of field models hold, those set aside among them."""
        return [
            as_mapping(entry).get("id")
            for record in self.records[ids.FIELD_MODELS_NAMESPACE].values()
            for entry in as_list(record.data.get(MODELS))
        ]


def read(root: Path, location: str) -> Holdings:
    """The files of `location`, as git sees them. Raises listing.ListingFailed."""
    held = Holdings(location)
    if not (root / location).is_dir():
        return held
    for rel in listing.files(root, location):
        if listing.hidden(rel):
            continue
        if layout.pictures_report(rel) is not None:
            held.picture_files.append(rel)
        if not rel.endswith(layout.SUFFIX):
            continue
        product = layout.product_of(location, rel)
        if product is not None:
            held.products.setdefault(product, layout.product_folder(location, product))
        schema = layout.schema_named(root, rel)
        if schema is None:
            continue
        try:
            data = as_mapping(read_yaml(root / rel, rel))
        except ReadError as exc:
            held.unreadable.append((rel, str(exc)))
            continue
        _take(held, schema, Record(rel, data))
    return held


def _take(held: Holdings, schema: str, record: Record) -> None:
    if schema in KINDS and isinstance(record.data.get("id"), str):
        held.records[KINDS[schema]].setdefault(record.data["id"], record)
    elif schema == layout.RESEARCH:
        served = served_by(record)
        if served is not None:
            held.research.setdefault(served[1], record)
    elif schema == layout.FINDINGS:
        served = ids.referred(record.data.get(FINDINGS_SERVE), FINDINGS_SERVE)
        if served is not None:
            held.findings.setdefault(served, record)
    elif schema == layout.PICTURES_YES:
        served = ids.referred(record.data.get("exploration"), ids.EXPLORATION_NAMESPACE)
        if served is not None:
            held.pictures_yes.setdefault(served, record)
    elif schema == layout.REPORT_PICTURES:
        served = ids.referred(record.data.get("report"), ids.NOTE_NAMESPACE)
        if served is not None:
            held.pictures.setdefault(served, record)
    elif schema == layout.FACT_REVIEW:
        served = ids.referred(record.data.get("request"), ids.SKETCH_REQUEST_NAMESPACE)
        if served is not None:
            held.fact_reviews.setdefault(served, record)
    elif schema == layout.FIELD_PLACE_REVIEW:
        served = ids.referred(record.data.get("place"), ids.FIELD_PLACE_NAMESPACE)
        if served is not None:
            held.place_reviews.setdefault(served, record)
    elif schema == layout.FIELD_MODELS_REVIEW:
        served = ids.referred(record.data.get("field-models"), ids.FIELD_MODELS_NAMESPACE)
        if served is not None:
            held.models_reviews.setdefault(served, record)
    elif schema == layout.TAKES_AFTER_BROUGHT:
        served = ids.referred(record.data.get("request"), ids.SKETCH_REQUEST_NAMESPACE)
        if served is not None:
            held.brought.setdefault(served, record)
    elif schema == layout.NOTE and isinstance(record.data.get("id"), str):
        held.notes.setdefault(record.data["id"], record)
    elif schema == layout.NUMBERED and held.numbering is None:
        held.numbering = record


def served_by(research: Record) -> tuple[str, str] | None:
    """The kind and the id of what the research file or research note `research` serves, or None
    where it names none."""
    for kind in NOTES_SERVE:
        served = ids.referred(research.data.get(kind), kind)
        if served is not None:
            return kind, served
    return None


def reports_to(held: Holdings, note: Record, product: str | None) -> bool:
    """Whether the note `note` is a report answering an exploration of `product` the location
    holds."""
    served = served_by(note)
    if served is None or served[0] != ids.EXPLORATION_NAMESPACE:
        return False
    named = ids.named(served[1])
    return (
        named is not None
        and named.product == product
        and served[1] in held.of_kind(ids.EXPLORATION_NAMESPACE)
    )


def evidence_slugs(root: Path, evidence_rel: str) -> set[str] | None:
    """The slugs of the records the evidence file `evidence_rel` holds, read as YAML and nothing
    more, since its shape is the evidence capability's; None where there is no such file, or it
    cannot be read."""
    found = evidence_records(root, evidence_rel)
    return set(found) if found is not None else None


def evidence_records(root: Path, evidence_rel: str) -> dict[str, Mapping[str, Any]] | None:
    """The records the evidence file `evidence_rel` holds, by their slugs, read as YAML and nothing
    more; None where there is no such file, or it cannot be read."""
    path = root / evidence_rel
    if not path.is_file():
        return None
    try:
        data = as_mapping(read_yaml(path, evidence_rel))
    except ReadError:
        return None
    found: dict[str, Mapping[str, Any]] = {}
    for record in as_list(data.get("records")):
        slug = as_mapping(record).get("id")
        if isinstance(slug, str):
            found.setdefault(slug, as_mapping(record))
    return found


def outside(root: Path, location: str) -> list[str]:
    """Each file outside `location`, `.pkit/` and any hidden folder that names a schema of the
    location's files. Raises listing.ListingFailed."""
    found: list[str] = []
    for rel in listing.files(root):
        if rel.startswith((f"{location}/", ".pkit/")) or listing.hidden(rel):
            continue
        if (
            rel.endswith(layout.SUFFIX)
            and layout.schema_named(root, rel) in layout.LOCATION_SCHEMAS
        ):
            found.append(rel)
    return found
