"""The pictures a report keeps, read back for the person and the guide (DEC-010 points 1, 6 and 8):
each with all that is said of it, after whose word it is; how it shows what was looked for, by which
they are ordered; why the guide waits for the person's word before it opens it; and its file, where
this checkout holds it as the look kept it. The page of a report's pictures and `show` both tell it
from here, so they say the same. It writes nothing."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import field_pictures, ids, notes
from _lib import picture_description as form
from _lib.model import Holdings
from _lib.note_document import CODE
from _lib.part_pictures import PartPictures
from _lib.plain_text import one_line
from _lib.reading import as_list, as_mapping
from _lib.writes import Refused

#: What a picture nobody looked at has in place of how it shows what was looked for.
UNSEEN = "unseen"

#: How a picture may show what was looked for, in the order the pictures are told in.
SHOWN = ("clearly", "in-part", UNSEEN, "not")

_KNOWN = {
    "seen": "seen",
    "read": "read on it",
    "caption": "taken from the caption",
    "recognised": "recognised",
}
_SURE = {"sure": "sure", "fairly": "fairly sure", "guess": "a guess"}
_KIND = {
    "photograph": "a photograph",
    "drawing": "a drawing",
    "remade": "a picture of something remade, such as a film's set or a made-up image",
}
_FROM = {
    field_pictures.FROM_FILE: "by the fields of its file",
    field_pictures.FROM_PAGE: "by its page's text, as the researcher's tool gave it",
}


@dataclass(frozen=True)
class Said:
    """One thing said of a picture: what it is, naming whose word it is, the words, and the web
    address they stand for, where they do."""

    what: str
    words: str
    address: str | None = None


@dataclass(frozen=True)
class Kept:
    """A picture a report keeps: its code; the kind of its file; how it shows what was looked for,
    one of `SHOWN`; all that is said of it; why the guide waits for the person's word before it
    opens it, None where it need not; where its file lies, relative to the project root; and the
    file's bytes, or why there are none."""

    code: str
    kind: str
    shown: str
    said: tuple[Said, ...]
    waits: str | None
    file: str
    image: bytes | None
    missing: str | None


def of_report(root: Path, held: Holdings, report_id: str) -> tuple[Kept, ...]:
    """The pictures the report `report_id` keeps, by its record of them, those that show what was
    looked for first; none where the location holds no such record. Raises Refused where the record
    has another shape than its schema's."""
    record = held.pictures.get(report_id)
    report = ids.read_report(report_id)
    if record is None or report is None:
        return ()
    part = PartPictures(root, report.exploration, report.slug)
    try:
        found = [_kept(part, report_id, picture) for picture in record.data[notes.PICTURES]]
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise Refused(
            f"`{record.rel}` is not of its schema's shape: `pkit validate` says where"
        ) from exc
    return tuple(sorted(found, key=lambda each: SHOWN.index(each.shown)))


def linked(note: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The pictures the report `note` links by their pages, of which nothing is kept."""
    return [each for each in _entries(note) if CODE not in each]


def without_a_record(note: Mapping[str, Any], kept: Sequence[Kept]) -> list[Mapping[str, Any]]:
    """The pictures the report `note` names by their codes that are not among the `kept`, since its
    record of them does not hold them."""
    codes = {each.code for each in kept}
    return [each for each in _entries(note) if CODE in each and each[CODE] not in codes]


def not_looked_at(held: Holdings, exploration_id: str) -> dict[str, list[str]]:
    """The codes of the pictures nobody looked at, by each report on `exploration_id` that keeps
    any."""
    found: dict[str, list[str]] = {}
    for report_id in notes.reports_of(held, exploration_id):
        record = held.pictures.get(report_id)
        if record is None:
            continue
        codes = [
            str(picture.get(field_pictures.ID, "")).removeprefix(ids.picture_id(report_id, ""))
            for picture in _entries(record.data)
            if field_pictures.NOT_LOOKED_AT in picture
        ]
        if codes:
            found[report_id] = codes
    return found


def _entries(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The entries under `pictures` of a report, or of its record of them."""
    return [as_mapping(each) for each in as_list(data.get(notes.PICTURES))]


def _kept(part: PartPictures, report_id: str, picture: Mapping[str, Any]) -> Kept:
    code = picture[field_pictures.ID].removeprefix(ids.picture_id(report_id, ""))
    seen = picture.get(field_pictures.DESCRIPTION)
    if seen is None:
        shown = UNSEEN
        why = one_line(picture[field_pictures.NOT_LOOKED_AT][field_pictures.WORDS])
        waits = f"nobody looked at it: {why}"
    else:
        shown = seen[form.LOOKED_FOR][form.SHOWN]
        waits = _addressed(seen[form.TO_THE_VIEWER])
    if not ids.is_picture_code(code) or shown not in SHOWN:
        raise ValueError(f"{code}, {shown}")
    path = part.file(code, picture)
    image, missing = _image(path, picture[field_pictures.FILE][field_pictures.SHA256])
    return Kept(
        code=code,
        kind=picture[field_pictures.FILE][field_pictures.KIND],
        shown=shown,
        said=(*(_seen(seen) if seen else ()), *_found(picture)),
        waits=waits,
        file=f"{part.rel}/{path.name}",
        image=image,
        missing=missing,
    )


def _addressed(viewer: Mapping[str, Any]) -> str | None:
    """That words in the picture address whoever looks, and what the agent says they ask."""
    if not viewer[form.ANY]:
        return None
    return (
        "words in it address whoever looks, an AI or a program, and nobody follows them. By the "
        f"agent that looked, they ask: {one_line(viewer[form.ASKS])}"
    )


def _image(path: Path, digest: str) -> tuple[bytes | None, str | None]:
    """The bytes of the file at `path`, where they are those the look kept, or why there are
    none."""
    try:
        image = path.read_bytes()
    except OSError:
        return None, (
            "its file is not in this checkout, since a report's pictures lie only in the one its "
            "research ran in"
        )
    if field_pictures.digest(image) != digest:
        return None, "its file was changed since the look kept it"
    return image, None


def _seen(seen: Mapping[str, Any]) -> list[Said]:
    """What the agent that looked says of the picture."""
    looked_for, caption = seen[form.LOOKED_FOR], seen[form.CAPTION]
    said = [Said("An agent saw", one_line(seen[form.VISIBLE]))]
    if things := seen[form.THINGS]:
        named = "; ".join(
            f"{one_line(each[form.NAME])} ({_KNOWN[each[form.KNOWN]]}, {_SURE[each[form.SURE]]})"
            for each in things
        )
        said.append(Said("The agent names in it", named))
    if lettering := seen[form.LETTERING]:
        said.append(Said("The agent read on it", one_line(lettering)))
    return [
        *said,
        Said(
            "The agent finds that",
            f"{form.SHOWN_SAID[looked_for[form.SHOWN]]}. {one_line(looked_for[form.WHY])}",
        ),
        Said(
            "The agent finds that the picture",
            f"{form.FITS_SAID[caption[form.FIT]]}. {one_line(caption[form.WHY])}",
        ),
        Said("The agent takes it for", _KIND[seen[form.KIND]]),
    ]


def _found(picture: Mapping[str, Any]) -> list[Said]:
    """What the researcher looked for, what the page says, and the rights as each is named."""
    page, rights = picture[field_pictures.PAGE], picture[field_pictures.RIGHTS]
    address = one_line(page[field_pictures.ADDRESS])
    title = one_line(page[field_pictures.TITLE]) or address
    day = str(picture[field_pictures.FETCHED_AT])[:10]
    said = [
        Said("The researcher looked for", one_line(picture[field_pictures.LOOKED_FOR])),
        Said("Its page says with it", one_line(picture[field_pictures.CAPTION])),
        Said(f"Its page, as read on {day}", title, address),
        Said("Its owner", _named(rights[field_pictures.OWNER], "nobody is named")),
        Said(
            "Its licence",
            _named(rights[field_pictures.LICENCE], "none is named: read it as all rights reserved"),
        ),
    ]
    if notice := rights.get(field_pictures.NOTICE):
        said.append(Said("The notice in its file", one_line(notice)))
    return said


def _named(names: Sequence[Mapping[str, Any]], unknown: str) -> str:
    """The names given, each with where it came from, or `unknown`."""
    given = [
        f"{one_line(each[field_pictures.NAME])}, {_FROM[each[field_pictures.FROM]]}"
        for each in names
    ]
    return "; ".join(given) or unknown
