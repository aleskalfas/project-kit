"""The pictures a report keeps, read back for the person and the guide (DEC-010 points 1, 6 and 8):
each with all that is said of it, after whose word it is; how it shows what was looked for, by which
they are ordered; why the guide waits for the person's word before it opens it; and its file, where
this checkout holds it as the look kept it, on this computer or in the project. One the person
removed has none. The page of a report's pictures and `show` both tell it from here, so they say the
same. It writes nothing."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import field_pictures, ids, notes, project_pictures
from _lib import picture_description as form
from _lib.model import Holdings, Record
from _lib.note_document import CODE
from _lib.part_pictures import PartPictures
from _lib.plain_text import one_line
from _lib.writes import Refused

#: What a picture nobody looked at has in place of how it shows what was looked for.
UNSEEN = "unseen"

#: What one the person removed has there, whatever it showed.
REMOVED = "removed"

#: How a picture may show what was looked for, in the order the pictures are told in.
SHOWN = ("clearly", "in-part", UNSEEN, "not", REMOVED)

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
class Thing:
    """One thing the agent that looked names in a picture: its name; how the agent knows it and how
    sure it is, where that is not simply that it saw it, empty where it is; and whether it is
    clearly there. What only the caption tells, and a guess, are not."""

    name: str
    how: str
    clear: bool


@dataclass(frozen=True)
class Against:
    """A picture against what was looked for, by the agent that looked: how it shows it, which
    stands whatever became of the picture since, and why."""

    shown: str
    why: str


@dataclass(frozen=True)
class File:
    """A picture's file, as the look kept it: where it lies, relative to the project root, and its
    bytes."""

    rel: str
    image: bytes


@dataclass(frozen=True)
class Kept:
    """A picture a report keeps: its code; the kind of its file; how it shows what was looked for,
    one of `SHOWN`; what was looked for; what an agent saw in it, none where nobody looked, and all
    else that is said of it; why the guide waits for the person's word before it opens it, None
    where it need not; and its file, or why there is none to open. Some of what is said stands
    apart too: the things in it and how it stands against what was looked for, none where nobody
    looked, and its caption, its page, its licence and its owner."""

    code: str
    kind: str
    shown: str
    looked_for: str
    seen: tuple[Said, ...]
    found: tuple[Said, ...]
    waits: str | None
    file: File | None
    missing: str | None
    things: tuple[Thing, ...]
    against: Against | None
    caption: Said
    page: Said
    licence: Said
    owner: Said

    @property
    def said(self) -> tuple[Said, ...]:
        """All that is said of it."""
        return (*self.seen, *self.found)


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
        found = [_kept(part, record, report_id, picture) for picture in record.data[notes.PICTURES]]
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise Refused(
            f"`{record.rel}` is not of its schema's shape: `pkit validate` says where"
        ) from exc
    return tuple(sorted(found, key=lambda each: SHOWN.index(each.shown)))


def named(root: Path, held: Holdings, picture_ids: Iterable[str]) -> dict[str, Kept]:
    """Each of the pictures `picture_ids` names that a report's record holds, by its id. Raises
    Refused as `of_report` does."""
    wanted = list(picture_ids)
    reports = dict.fromkeys(read.report for each in wanted if (read := ids.read_picture(each)))
    kept = {
        ids.picture_id(report, each.code): each
        for report in reports
        for each in of_report(root, held, report)
    }
    return {each: kept[each] for each in wanted if each in kept}


def linked(note: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The pictures the report `note` links by their pages, of which nothing is kept."""
    return [each for each in notes.picture_entries(note) if CODE not in each]


def without_a_record(note: Mapping[str, Any], kept: Sequence[Kept]) -> list[Mapping[str, Any]]:
    """The pictures the report `note` names by their codes that are not among the `kept`, since its
    record of them does not hold them."""
    codes = {each.code for each in kept}
    return [
        each for each in notes.picture_entries(note) if CODE in each and each[CODE] not in codes
    ]


def not_looked_at(held: Holdings, exploration_id: str) -> dict[str, list[str]]:
    """The codes of the pictures nobody looked at, by each report on `exploration_id` that keeps
    any. One the person removed is none of them."""
    found: dict[str, list[str]] = {}
    for report_id in notes.reports_of(held, exploration_id):
        record = held.pictures.get(report_id)
        if record is None:
            continue
        codes = [
            str(picture.get(field_pictures.ID, "")).removeprefix(ids.picture_id(report_id, ""))
            for picture in notes.picture_entries(record.data)
            if field_pictures.NOT_LOOKED_AT in picture and not project_pictures.removal(picture)
        ]
        if codes:
            found[report_id] = codes
    return found


def _kept(part: PartPictures, record: Record, report_id: str, picture: Mapping[str, Any]) -> Kept:
    code = picture[field_pictures.ID].removeprefix(ids.picture_id(report_id, ""))
    seen = picture.get(field_pictures.DESCRIPTION)
    if seen is None:
        shown = UNSEEN
        why = one_line(picture[field_pictures.NOT_LOOKED_AT][field_pictures.WORDS])
        waits = f"nobody looked at it: {why}"
    else:
        shown = seen[form.LOOKED_FOR][form.SHOWN]
        waits = _addressed(seen[form.TO_THE_VIEWER])
    kind = picture[field_pictures.FILE][field_pictures.KIND]
    if not ids.is_picture_code(code) or shown not in SHOWN or kind not in field_pictures.SUFFIXES:
        raise ValueError(f"{code}, {shown}, {kind}")
    if removed := project_pictures.removal(picture):
        shown, waits, file, missing = REMOVED, None, None, f"it was {removed}"
    else:
        file, missing = _file(part, record, code, picture)
    caption, page, licence = _caption(picture), _page(picture), _licence(picture)
    return Kept(
        code=code,
        kind=kind,
        shown=shown,
        looked_for=one_line(picture[field_pictures.LOOKED_FOR]),
        seen=tuple(_seen(seen)) if seen else (),
        found=tuple(_found(picture, caption, page, licence)),
        waits=waits,
        file=file,
        missing=missing,
        things=tuple(_thing(each) for each in seen[form.THINGS]) if seen else (),
        against=_against(seen[form.LOOKED_FOR]) if seen else None,
        caption=caption,
        page=page,
        licence=licence,
        owner=_owner(picture),
    )


def _addressed(viewer: Mapping[str, Any]) -> str | None:
    """That words in the picture address whoever looks, and what the agent says they ask."""
    if not viewer[form.ANY]:
        return None
    return (
        "words in it address whoever looks, an AI or a program, and nobody follows them. By the "
        f"agent that looked, they ask: {one_line(viewer[form.ASKS])}"
    )


def _file(
    part: PartPictures, record: Record, code: str, picture: Mapping[str, Any]
) -> tuple[File | None, str | None]:
    """The file of `picture` that holds what the look kept: its copy on this computer, or else the
    one in the project, where its record places it there. Where neither does, why."""
    in_project = picture[field_pictures.IN_PROJECT] is True
    places = [f"{part.rel}/{part.file(code, picture).name}"]
    if in_project:
        places.append(project_pictures.file_of(record, code, picture))
    changed = False
    for rel in places:
        try:
            image = (part.root / rel).read_bytes()
        except OSError:
            continue
        if field_pictures.digest(image) == picture[field_pictures.FILE][field_pictures.SHA256]:
            return File(rel, image), None
        changed = True
    if changed:
        return None, "its file was changed since the look kept it"
    if in_project:
        return None, (
            "its file is not in this checkout, though its record places it in the project: restore "
            "it from version control"
        )
    return None, (
        "its file is not in this checkout, since a picture lies only in the one its research ran "
        "in until it is taken into the project"
    )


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


def _thing(thing: Mapping[str, Any]) -> Thing:
    known, sure = thing[form.KNOWN], thing[form.SURE]
    how = [_KNOWN[known]] if known != "seen" else []
    if sure != "sure":
        how.append(_SURE[sure])
    clear = known != "caption" and sure != "guess"
    return Thing(one_line(thing[form.NAME]), ", ".join(how), clear)


def _against(looked_for: Mapping[str, Any]) -> Against:
    return Against(looked_for[form.SHOWN], one_line(looked_for[form.WHY]))


def _caption(picture: Mapping[str, Any]) -> Said:
    return Said("Its page says with it", one_line(picture[field_pictures.CAPTION]))


def _page(picture: Mapping[str, Any]) -> Said:
    page, day = picture[field_pictures.PAGE], str(picture[field_pictures.FETCHED_AT])[:10]
    address = one_line(page[field_pictures.ADDRESS])
    title = one_line(page[field_pictures.TITLE]) or address
    return Said(f"Its page, as read on {day}", title, address)


def _owner(picture: Mapping[str, Any]) -> Said:
    named = picture[field_pictures.RIGHTS][field_pictures.OWNER]
    return Said("Its owner", _named(named, "nobody is named"))


def _licence(picture: Mapping[str, Any]) -> Said:
    named = picture[field_pictures.RIGHTS][field_pictures.LICENCE]
    return Said("Its licence", _named(named, "none is named: read it as all rights reserved"))


def _found(picture: Mapping[str, Any], caption: Said, page: Said, licence: Said) -> list[Said]:
    """What the researcher looked for, what the page says, and the rights as each is named."""
    rights = picture[field_pictures.RIGHTS]
    said = [
        Said("The researcher looked for", one_line(picture[field_pictures.LOOKED_FOR])),
        caption,
        page,
        _owner(picture),
        licence,
    ]
    if notice := rights.get(field_pictures.NOTICE):
        said.append(Said("The notice in its file", one_line(notice)))
    return said


def _named(names: Sequence[Mapping[str, Any]], unknown: str) -> str:
    """The names given, each with where it came from, or `unknown`."""
    given = [f"{one_line(each[field_pictures.NAME])}, {_whose(each)}" for each in names]
    return "; ".join(given) or unknown


def _whose(name: Mapping[str, Any]) -> str:
    """Whose word a name is."""
    if name[field_pictures.FROM] == field_pictures.FROM_PERSON:
        return f"by the word of {one_line(name['by'])} on {name['on']}"
    return _FROM[name[field_pictures.FROM]]
