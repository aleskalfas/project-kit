"""All the field pictures a product's reports keep, collected for whatever shows them together
(product-development DEC-010 point 10): its explorations, the reports of each in groups by the one
model their question names, and each picture with its label and with all that the page of its report
is given of it. A report set aside stays, and a picture the person removed does not come. An
exploration or a report that keeps no picture is left out. It draws nothing and writes nothing."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from _lib.application.second_look import picture_unnumbered, waiting_descriptions
from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.plain_text import one_line
from _lib.common.reading import as_mapping, as_text
from _lib.common.writes import Refused
from _lib.pictures import field_pictures, project_pictures
from _lib.real_use import kept_pictures
from _lib.real_use.kept_pictures import Kept
from _lib.real_use.models import asked_models, field_models
from _lib.real_use.models.field_models import FieldModels
from _lib.real_use.places import field_place_sureness, field_places, things_at_places
from _lib.real_use.places.things_at_places import AtPlace
from _lib.research import notes, research_names

#: The folder of the pages that show a product's pictures together, `<product>.html` for all
#: of them, relative to the project root.
WORKSPACE = ".agent-workspace/product-development/all-pictures"

#: Where a picture lies, as `Picture.lies` says it.
IN_PROJECT = "in-project"
ON_COMPUTER = "on-this-computer"
NOT_HERE = "not-here"


@dataclass(frozen=True)
class Picture:
    """A picture a report keeps: its `label`, such as `pic-1-2-14`, its id, and what the page of its
    report is given of it: all that is `kept`, the sentences of the report that cite its page, the
    used things of field places it shows, and why it has no numbers, empty where nothing is to be
    said. `in_project` is whether its record places it in the project."""

    label: str
    id: str
    kept: Kept
    cited: tuple[str, ...]
    at_places: tuple[AtPlace, ...]
    unnumbered: str
    in_project: bool

    @property
    def short_name(self) -> str:
        """What it goes by where many stand together, which every picture has."""
        return self.kept.short_name

    @property
    def lies(self) -> str:
        """Whether it is in the project, on this computer alone, or not here, which `kept.missing`
        gives the reason for."""
        if self.kept.file is None:
            return NOT_HERE
        return IN_PROJECT if self.in_project else ON_COMPUTER


@dataclass(frozen=True)
class Report:
    """A report that keeps pictures: its number within its exploration, its id, its short name, its
    question, and its pictures, those that show what was looked for first."""

    number: int
    id: str
    short_name: str
    question: str
    pictures: tuple[Picture, ...]


@dataclass(frozen=True)
class Group:
    """Reports of an exploration whose questions name the one model named `model`, and no other;
    None for those whose question names none or several, and for all of them where no other group
    stands beside it, so that there is none to show. It says what was asked, never what a picture
    shows."""

    model: str | None
    reports: tuple[Report, ...]


@dataclass(frozen=True)
class Exploration:
    """An exploration whose reports keep pictures: its number within the product, its id, its short
    name, the sentence that says which field it explores, and its reports in their groups, those
    about no one model first and then in the order of the product's list of models."""

    number: int
    id: str
    short_name: str
    sentence: str
    groups: tuple[Group, ...]

    @property
    def reports(self) -> Iterator[Report]:
        return (report for group in self.groups for report in group.reports)

    @property
    def pictures(self) -> Iterator[Picture]:
        return (picture for report in self.reports for picture in report.pictures)


@dataclass(frozen=True)
class AllPictures:
    product: str
    explorations: tuple[Exploration, ...]

    @property
    def reports(self) -> Iterator[Report]:
        return (report for each in self.explorations for report in each.reports)

    @property
    def pictures(self) -> Iterator[Picture]:
        return (picture for each in self.explorations for picture in each.pictures)

    def of_exploration(self, exploration_id: str) -> AllPictures:
        """Those of the exploration `exploration_id` alone."""
        alone = tuple(each for each in self.explorations if each.id == exploration_id)
        return AllPictures(self.product, alone)


def how_many(held: Holdings, product: str) -> int:
    """How many pictures `of_product` gives, by the records alone: it opens no file."""
    return sum(
        not project_pictures.removal(picture)
        for record in _records(held, product).values()
        for picture in notes.picture_entries(record.data)
    )


def of_product(root: Path, held: Holdings, product: str) -> AllPictures:
    """The pictures the reports of `product` keep. Raises Refused where some would be missing or
    could not be told apart: where a report and its record of pictures disagree, a record has
    another shape than its schema's or no report, or a label names two pictures."""
    models = field_models.of_product(root, held, product)
    sureness = field_place_sureness.of_product(root, held, product)
    at_places = things_at_places.by_picture(field_places.of_product(root, held, product), sureness)
    explorations: list[Exploration] = []
    read: set[str] = set()
    for exploration_id, record in held.of_product(product, ids.EXPLORATION_NAMESPACE).items():
        answering = notes.reports_of(held, exploration_id)
        read |= answering.keys()
        reports = [_report(root, held, each, note, at_places) for each, note in answering.items()]
        if with_pictures := [each for each in reports if each.pictures]:
            explorations.append(_exploration(exploration_id, record, with_pictures, models))
    _refuse_without_a_report(_records(held, product), read)
    found = AllPictures(product, tuple(explorations))
    _refuse_one_label_twice(found.pictures)
    return found


def _records(held: Holdings, product: str) -> dict[str, Record]:
    """The records of the pictures of `product`, by their reports."""
    return {
        report_id: record
        for report_id, record in held.pictures.items()
        if (report := ids.read_report(report_id)) is not None
        and (named := ids.named(report.exploration)) is not None
        and named.product == product
    }


def _exploration(
    exploration_id: str, record: Record, reports: Sequence[Report], models: FieldModels
) -> Exploration:
    sentence = one_line(as_text(as_mapping(record.data.get("task")).get("field")) or "")
    return Exploration(
        number=_number(exploration_id),
        id=exploration_id,
        short_name=research_names.of(exploration_id, sentence),
        sentence=sentence,
        groups=_groups(reports, models),
    )


def _groups(reports: Sequence[Report], models: FieldModels) -> tuple[Group, ...]:
    under: dict[str | None, list[Report]] = {}
    for report in reports:
        asked = asked_models.named_alone(models, report.question)
        under.setdefault(asked.id if asked is not None else None, []).append(report)
    if len(under) == 1:
        return (Group(None, tuple(reports)),)
    named = {None: None, **{each.id: one_line(each.name) for each in models.in_use}}
    return tuple(
        Group(name, tuple(under[model_id])) for model_id, name in named.items() if model_id in under
    )


def _report(
    root: Path,
    held: Holdings,
    report_id: str,
    note: Record,
    at_places: Mapping[str, tuple[AtPlace, ...]],
) -> Report:
    question = one_line(as_text(note.data.get("question")) or "")
    return Report(
        number=_number(report_id),
        id=report_id,
        short_name=research_names.of(report_id, question),
        question=question,
        pictures=_pictures(root, held, report_id, note, at_places),
    )


def _pictures(
    root: Path,
    held: Holdings,
    report_id: str,
    note: Record,
    at_places: Mapping[str, tuple[AtPlace, ...]],
) -> tuple[Picture, ...]:
    kept = waiting_descriptions.shown(root, held, report_id)
    kept_pictures.refuse_without_a_record(note, kept)
    if not kept:
        return ()
    standing = {
        ids.picture_id(report_id, each.code): each
        for each in kept
        if each.shown != kept_pictures.REMOVED
    }
    recorded = {
        each.get(field_pictures.ID): each
        for each in notes.picture_entries(held.pictures[report_id].data)
    }
    addresses = kept_pictures.page_addresses(root, note)
    unnumbered = picture_unnumbered.why(held, standing)
    return tuple(
        Picture(
            label=str(ids.label_of(picture_id)),
            id=picture_id,
            kept=each,
            cited=tuple(kept_pictures.cited_for(each, note.data, addresses)),
            at_places=at_places.get(picture_id, ()),
            unnumbered=unnumbered.get(picture_id, ""),
            in_project=recorded[picture_id].get(field_pictures.IN_PROJECT) is True,
        )
        for picture_id, each in standing.items()
    )


def _number(record_id: str) -> int:
    numbered = ids.read_numbered(record_id)
    if numbered is None:
        raise ValueError(f"`{record_id}` holds no number")
    return numbered.number


def _refuse_without_a_report(records: Mapping[str, Record], read: Iterable[str]) -> None:
    for report_id in sorted(records.keys() - set(read)):
        raise Refused(
            f"`{records[report_id].rel}` holds the pictures of `{report_id}`, and the location "
            f"holds no such report on an exploration of the product: `pkit validate` says what is "
            f"broken"
        )


def _refuse_one_label_twice(pictures: Iterable[Picture]) -> None:
    owners: dict[str, str] = {}
    for picture in pictures:
        owner = owners.setdefault(picture.label, picture.id)
        if owner != picture.id:
            raise Refused(
                f"`{owner}` and `{picture.id}` have one label, `{picture.label}`, so no link leads "
                f"to one of them alone: `pkit product check` says which number was given twice"
            )
