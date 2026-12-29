"""What the commands share by which the person decides on a report's pictures (DEC-010 points 6 and
7; DEC-013 point 3; DEC-014 point 2), taking them or a new description of them in, stating their
rights and the models they show, and removing them: the report's record, read under the capability's
lock; the pictures a command names, by their codes; the bytes of one as the look kept
it; and the record written again, with the report's Markdown copy where it differs, as one does that
an earlier version of the capability wrote."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from _lib.common import config, ids, layout, numbering, writes
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_mapping
from _lib.common.writes import Files, Refused
from _lib.pictures import field_pictures
from _lib.pictures import project_pictures as standing
from _lib.pictures.part_pictures import PartPictures
from _lib.records import recording
from _lib.research import copies, notes


@dataclass(frozen=True)
class Acted:
    """A report whose pictures a command acts on: the files it writes, the location's, its id, the
    record of its pictures, those it holds by their codes, and the part's folder on this
    computer."""

    files: Files
    held: Holdings
    report: str
    record: Record
    pictures: Mapping[str, Mapping[str, Any]]
    part: PartPictures

    def named(self, codes: Iterable[str]) -> list[str]:
        """The pictures `codes` name, each once, in the record's order. Raises Refused for a code
        the report keeps no picture under."""
        wanted = set(codes)
        if unknown := sorted(wanted - self.pictures.keys()):
            raise Refused(f"the report `{self.report}` keeps no picture {quoted(unknown)}")
        return [code for code in self.pictures if code in wanted]

    def file(self, code: str) -> str:
        """Where in the project the file of the picture `code` goes."""
        return standing.file_of(self.record, code, self.pictures[code])

    def image(self, code: str) -> bytes | None:
        """The bytes the look kept of the picture `code`, None where this checkout does not hold
        them."""
        picture = self.pictures[code]
        try:
            image = self.part.file(code, picture).read_bytes()
        except OSError:
            return None
        digest = picture[field_pictures.FILE].get(field_pictures.SHA256)
        return image if field_pictures.digest(image) == digest else None

    def put(
        self,
        changed: Mapping[str, Mapping[str, Any]],
        *,
        note: Mapping[str, Any] | None = None,
        **more: Any,
    ) -> None:
        """Write the record with each picture `changed` names in place of what it holds, and the
        keys `more`; the report as `note`, where that is given; and the report's Markdown copy."""
        pictures = [dict(changed.get(code, each)) for code, each in self.pictures.items()]
        self.files.put(self.record.rel, {**self.record.data, **more, notes.PICTURES: pictures})
        report = self.held.notes[self.report]
        if note is not None:
            self.files.put(report.rel, note)
            report = replace(report, data=note)
        copies.put(self.files, self.held, report)

    @property
    def copied(self) -> str:
        """What to say of the report's Markdown copy, after a space, where the write changes it."""
        copy = layout.copy_path(self.held.notes[self.report].rel)
        return f" Wrote its Markdown copy again, `{copy}`." if copy in self.files.texts else ""


@contextmanager
def acting_on(root: Path, report_id: str) -> Iterator[Acted]:
    """The report `report_id`, whose pictures a command acts on, under the capability's lock. Raises
    Refused where the location holds no such report, or none of its pictures, or their record is of
    another shape than its schema's."""
    with numbering.locked(root):
        files = Files(root, writes.for_writing(root))
        held = recording.held(files)
        report = ids.read_report(report_id)
        if report is None or report_id not in held.notes:
            raise Refused(f"`{held.location}/` holds no report `{report_id}`")
        record = held.pictures.get(report_id)
        if record is None:
            raise Refused(f"the report `{report_id}` keeps no picture that was looked for")
        part = PartPictures(root, report.exploration, report.slug)
        yield Acted(files, held, report_id, record, _by_code(report_id, record), part)


def visibility(root: Path) -> config.Visibility | None:
    """The person's word on who can read the project, None until they gave it. Raises Refused where
    the configuration cannot be read."""
    try:
        return config.read(root).visibility
    except config.ConfigRefused as exc:
        raise Refused(str(exc)) from exc


def quoted(codes: Iterable[str]) -> str:
    """The pictures `codes`, as a sentence names them."""
    return ", ".join(f"`{code}`" for code in codes)


def _by_code(report: str, record: Record) -> dict[str, Mapping[str, Any]]:
    """The pictures of `record` by their codes. Raises Refused where one lacks what the commands
    read of it."""
    found: dict[str, Mapping[str, Any]] = {}
    for picture in notes.picture_entries(record.data):
        code = standing.code_of(report, picture)
        rights = as_mapping(picture.get(field_pictures.RIGHTS))
        named = [rights.get(key) for key in (field_pictures.OWNER, field_pictures.LICENCE)]
        if (
            code is None
            or field_pictures.kind_of(picture) is None
            or not all(isinstance(each, list) for each in named)
        ):
            raise Refused(
                f"`{record.rel}` is not of its schema's shape: `pkit validate` says where"
            )
        found[code] = picture
    return found
