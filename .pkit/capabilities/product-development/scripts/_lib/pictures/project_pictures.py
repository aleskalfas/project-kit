"""The pictures that stand in the project (DEC-010 point 6), read from each report's record of them
and from the files beside it: where the file of each lies, which stand there, which lie there though
no record places them, which may not once others can read the project, and which reports' pictures
wait for the person's yes. It opens no file."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import ids, layout
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_mapping, as_text
from _lib.common.writes import Refused
from _lib.pictures import field_pictures, picture_rights
from _lib.research import notes

#: The key a record of pictures keeps each yes under that took some in, or none, by their codes.
GIVEN = "given"

#: What is said wherever a picture leaves the project, or others come to read it.
HISTORY = (
    "History keeps what was committed: a picture taken away stays in every earlier commit, and "
    "whoever can read the project can read it there."
)


@dataclass(frozen=True)
class Standing:
    """A picture a record places in the project: its code, what the record holds of it, where its
    file goes, where in the record it stands, and whether the project holds that file."""

    code: str
    picture: Mapping[str, Any]
    file: str
    place: str
    there: bool


def code_of(report: str, picture: Mapping[str, Any]) -> str | None:
    """The code of `picture` in `report`, or None where its id is no picture's of that report."""
    code = (as_text(picture.get(field_pictures.ID)) or "").removeprefix(ids.picture_id(report, ""))
    return code if ids.is_picture_code(code) else None


def recorded(held: Holdings, picture_id: str) -> Mapping[str, Any] | None:
    """The field picture `picture_id` as its report's record holds it, or None where no record
    does."""
    read = ids.read_picture(picture_id)
    record = held.pictures.get(read.report) if read is not None else None
    entries = notes.picture_entries(record.data) if record is not None else []
    return next((each for each in entries if each.get(field_pictures.ID) == picture_id), None)


def read_id(picture_id: str) -> ids.FieldPicture:
    """`picture_id` read. Raises Refused where it is of another form."""
    read = ids.read_picture(picture_id)
    if read is None:
        raise Refused(
            f"`{picture_id}` is no field picture's id: give its report's id and its code there, "
            f"joined by `--`, such as `cafe--ex-001-espresso-machines--01-lever-machines--pic-003`"
        )
    return read


def found(held: Holdings, picture_id: str) -> Mapping[str, Any]:
    """The field picture `picture_id` as its report's record holds it. Raises Refused where no
    record does, or where the id is of another form."""
    report = read_id(picture_id).report
    picture = recorded(held, picture_id)
    if picture is None:
        raise Refused(
            f"no record holds the field picture `{picture_id}`: `pkit product show {report}` "
            f"lists those the report keeps"
        )
    return picture


def by_digest(held: Holdings, product: str) -> dict[str, str]:
    """The id of each field picture a record of `product` holds, by the digest of its file."""
    return {
        str(as_mapping(each.get(field_pictures.FILE)).get(field_pictures.SHA256)): str(each_id)
        for record in held.pictures.values()
        for each in notes.picture_entries(record.data)
        if (read := ids.read_picture(each_id := each.get(field_pictures.ID))) is not None
        and read.product == product
    }


def file_of(record: Record, code: str, picture: Mapping[str, Any]) -> str:
    """Where in the project the file of `picture`, whose code is `code`, goes: in the folder beside
    its report's record, `record`."""
    kind = picture[field_pictures.FILE][field_pictures.KIND]
    return f"{layout.pictures_folder(record.rel)}/{field_pictures.file_name(code, kind)}"


def removal(picture: Mapping[str, Any]) -> str | None:
    """That the person removed `picture`, with who did and the day, or None where nobody did."""
    removed = as_mapping(picture.get(field_pictures.REMOVED))
    return f"removed by {removed.get('by', '')}, {removed.get('on', '')}" if removed else None


def standing(held: Holdings) -> list[Standing]:
    """Each picture a record places in the project, in the order of the records and of each. One of
    another shape than its schema's is the data validation's to find, and is passed over."""
    there = set(held.picture_files)
    found: list[Standing] = []
    for report, record in sorted(held.pictures.items()):
        for index, picture in enumerate(notes.picture_entries(record.data)):
            code = code_of(report, picture)
            if picture.get(field_pictures.IN_PROJECT) is not True or code is None:
                continue
            if field_pictures.kind_of(picture) is None:
                continue
            file = file_of(record, code, picture)
            place = f"{record.rel}#/{notes.PICTURES}/{index}"
            found.append(Standing(code, picture, file, place, file in there))
    return found


def unplaced(held: Holdings) -> list[str]:
    """Each file among the reports' pictures that no record places there."""
    placed = {each.file for each in standing(held)}
    return [file for file in held.picture_files if file not in placed]


def closed(held: Holdings) -> list[tuple[str, str]]:
    """The file of each picture in the project that may not stand in one others can read, with
    why."""
    found = [
        (each.file, why)
        for each in standing(held)
        if (why := picture_rights.closed(each.picture)) is not None
    ]
    return [*found, *((file, "no record places it there") for file in unplaced(held))]


def waiting(held: Holdings, exploration: str) -> list[str]:
    """The reports on `exploration` whose pictures no yes of the person's was given on, in id
    order."""
    return [
        report
        for report in notes.reports_of(held, exploration)
        if (record := held.pictures.get(report)) is not None and not record.data.get(GIVEN)
    ]
