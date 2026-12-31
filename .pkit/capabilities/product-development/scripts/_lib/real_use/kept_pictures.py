"""The pictures a report keeps, read back for the person and the guide (DEC-010 points 1, 6 and 8):
each with all that is said of it, after whose word it is; how it shows what was looked for, by which
they are ordered; why the guide waits for the person's word before it opens it; and its file, where
this checkout holds it as the look kept it, on this computer or in the project. One the person
removed has none. One whose new description, by a second look, waits for the person's yes is told by
that one (`with_waiting`). And what the report's findings say of the page each is from. It writes
nothing."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from _lib.common import ids, layout, model
from _lib.common.model import Holdings, Record
from _lib.common.plain_text import one_line
from _lib.common.writes import Refused
from _lib.pictures import field_pictures, picture_things, project_pictures, short_names
from _lib.pictures.looking import picture_description as form
from _lib.pictures.part_pictures import PartPictures
from _lib.pictures.picture_things import Thing
from _lib.pictures.taking import web_address
from _lib.real_use.models import field_models, picture_models
from _lib.real_use.models.field_models import FieldModels, Of
from _lib.research import notes, sentences
from _lib.research.note_document import CODE

#: What a picture nobody looked at has in place of how it shows what was looked for.
UNSEEN = "unseen"

#: What one the person removed has there, whatever it showed.
REMOVED = "removed"

#: How a picture may show what was looked for, in the order the pictures are told in.
SHOWN = ("clearly", "in-part", UNSEEN, "not", REMOVED)

#: What stands before the things an agent named in a picture.
_NAMES = "The agent names in it"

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
    address they stand for, where they do; and, where the words hold several things, each of these
    `apart`."""

    what: str
    words: str
    address: str | None = None
    apart: tuple[str, ...] = ()


@dataclass(frozen=True)
class Against:
    """A picture against what was looked for, by the agent that looked: how it shows it, which
    stands whatever became of the picture since, and why."""

    shown: str
    why: str


@dataclass(frozen=True)
class File:
    """A picture's file, as the look kept it: where it lies, relative to the project root, its
    bytes, and how wide and how high it is, in pixels."""

    rel: str
    image: bytes
    width: int
    height: int


@dataclass(frozen=True)
class Kept:
    """A picture a report keeps: its code; its short name, which every picture has, by
    `short_names`; the kind of its file; how it shows what was looked for, one of `SHOWN`; what was
    looked for; what an agent saw in it, none where nobody looked, and all else that is said of it;
    why the guide waits for the person's word before it opens it, None
    where it need not; and its file, or why there is none to open. Some of what is said stands
    apart too: the things in it, how it stands against what was looked for and what kind of
    picture it is `taken_for`, one of the kinds of the description's form, none where nobody looked,
    the title the agent that looked gave it, None where it gave none, its caption, its page, its
    licence and its owner, and which models it shows, as the person said it, and by their names
    alone in `of`, both None where its product has none. What was `seen` holds no thing's number,
    since it may be written down.
    Where it `awaits_yes`, all this is by a new description that waits for the person's yes."""

    code: str
    short_name: str
    kind: str
    shown: str
    looked_for: str
    seen: tuple[Said, ...]
    found: tuple[Said, ...]
    waits: str | None
    file: File | None
    missing: str | None
    title: str | None
    things: tuple[Thing, ...]
    against: Against | None
    taken_for: str | None
    caption: Said
    page: Said
    licence: Said
    owner: Said
    models: Said | None
    of: Of | None
    awaits_yes: bool = False

    @property
    def said(self) -> tuple[Said, ...]:
        """All that is said of it, each thing an agent named after its number, where it has one."""
        numbered = picture_things.told(self.things, numbered=True)
        apart = picture_things.each_told(self.things, numbered=True)
        seen = (
            replace(each, words=numbered, apart=apart) if each.what == _NAMES else each
            for each in self.seen
        )
        return (*seen, *self.found)


def of_report(root: Path, held: Holdings, report_id: str) -> tuple[Kept, ...]:
    """The pictures the report `report_id` keeps, by its record of them, those that show what was
    looked for first; none where the location holds no such record. Raises Refused where the record
    has another shape than its schema's."""
    record = held.pictures.get(report_id)
    report = ids.read_report(report_id)
    if record is None or report is None:
        return ()
    part = PartPictures(root, report.exploration, report.slug)
    read = ids.named(report.exploration)
    product = read.product if read is not None else None
    models = field_models.of_product(root, held, product or "")
    try:
        found = [
            _kept(part, record, report_id, picture, models)
            for picture in record.data[notes.PICTURES]
        ]
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise Refused(
            f"`{record.rel}` is not of its schema's shape: `pkit validate` says where"
        ) from exc
    return in_order(found)


def in_order(pictures: Iterable[Kept]) -> tuple[Kept, ...]:
    """The `pictures` of a report as they are told, those that show what was looked for first."""
    return tuple(sorted(pictures, key=lambda each: SHOWN.index(each.shown)))


def with_waiting(picture: Kept, description: Mapping[str, Any]) -> Kept:
    """`picture` as the new `description`, which waits for the person's yes, tells it, beside what
    the report says of it until then. Raises KeyError, TypeError, ValueError or AttributeError where
    the description has another shape than its schema's."""
    before = Said(
        "The report still says of it",
        picture.seen[0].words if picture.seen else picture.waits or "",
    )
    return replace(
        picture,
        **_as_seen(description),
        short_name=short_names.of(description, picture.caption.words),
        found=(before, *picture.found),
        awaits_yes=True,
    )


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


def cited_for(picture: Kept, note: Mapping[str, Any], pages: Mapping[str, str]) -> list[str]:
    """The sentences of the findings of the report `note` that cite the page of `picture`, by
    whatever record of it, `pages` giving the address of each page by the slug a report names it
    by."""
    page = _spelled(picture.page.address or "")
    studies = {slug for slug, address in pages.items() if page and _spelled(address) == page}
    return sentences.citing(str(note.get("findings") or ""), studies)


def without_a_record(note: Mapping[str, Any], kept: Sequence[Kept]) -> list[Mapping[str, Any]]:
    """The pictures the report `note` names by their codes that are not among the `kept`, since its
    record of them does not hold them."""
    codes = {each.code for each in kept}
    return [
        each for each in notes.picture_entries(note) if CODE in each and each[CODE] not in codes
    ]


def refuse_without_a_record(note: Record, kept: Sequence[Kept]) -> None:
    """Raise Refused where the report `note` names a picture that is not among the `kept`, so what
    tells of its pictures never leaves one out unsaid."""
    if without := without_a_record(note.data, kept):
        codes = ", ".join(str(each[CODE]) for each in without)
        raise Refused(
            f"the report `{note.data.get('id')}` keeps {codes}, which its record of them, "
            f"`{layout.pictures_path(note.rel)}`, does not hold"
        )


def page_addresses(root: Path, note: Record) -> dict[str, str]:
    """The address of each page the product's evidence file holds, by its slug: the file lies in the
    folder that holds the folder of notes of the report `note`."""
    folder = Path(note.rel).parent.as_posix()
    records = model.evidence_records(root, layout.evidence_beside(folder)) or {}
    return {slug: str(record.get("source_url", "")) for slug, record in records.items()}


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


def _spelled(address: str) -> str | None:
    """The one spelling of a page's `address`, None where it is none of the web."""
    try:
        return str(web_address.read(address))
    except web_address.Unfit:
        return None


def _kept(
    part: PartPictures,
    record: Record,
    report_id: str,
    picture: Mapping[str, Any],
    models: FieldModels,
) -> Kept:
    code = picture[field_pictures.ID].removeprefix(ids.picture_id(report_id, ""))
    kind = picture[field_pictures.FILE][field_pictures.KIND]
    if not ids.is_picture_code(code) or kind not in field_pictures.SUFFIXES:
        raise ValueError(f"{code}, {kind}")
    description = picture.get(field_pictures.DESCRIPTION)
    told = (
        _unseen(picture[field_pictures.NOT_LOOKED_AT])
        if description is None
        else _as_seen(description)
    )
    if removed := project_pictures.removal(picture):
        told |= {"shown": REMOVED, "waits": None}
        file, missing = None, f"it was {removed}"
    else:
        file, missing = _file(part, record, code, picture)
    caption, page, licence = _caption(picture), _page(picture), _licence(picture)
    shows = _shows(picture, models)
    return Kept(
        code=code,
        short_name=short_names.of(description, picture[field_pictures.CAPTION]),
        kind=kind,
        looked_for=one_line(picture[field_pictures.LOOKED_FOR]),
        found=(*_found(picture, caption, page, licence), *([shows] if shows else [])),
        file=file,
        missing=missing,
        caption=caption,
        page=page,
        licence=licence,
        owner=_owner(picture),
        models=shows,
        of=picture_models.of(models, picture),
        **told,
    )


def _as_seen(description: Mapping[str, Any]) -> dict[str, Any]:
    """What a `Kept` holds by the `description` of its picture."""
    looked_for, title = description[form.LOOKED_FOR], description.get(form.TITLE)
    if looked_for[form.SHOWN] not in SHOWN:
        raise ValueError(looked_for[form.SHOWN])
    things = picture_things.of(description)
    return {
        "shown": looked_for[form.SHOWN],
        "waits": _addressed(description[form.TO_THE_VIEWER]),
        "seen": tuple(_seen(description, things)),
        "title": one_line(title) if title else None,
        "things": things,
        "against": _against(looked_for),
        "taken_for": description[form.KIND],
    }


def _unseen(missing: Mapping[str, Any]) -> dict[str, Any]:
    """What a `Kept` holds in its place where nobody looked."""
    return {
        "shown": UNSEEN,
        "waits": f"nobody looked at it: {one_line(missing[field_pictures.WORDS])}",
        "seen": (),
        "title": None,
        "things": (),
        "against": None,
        "taken_for": None,
    }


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
        kept = picture[field_pictures.FILE]
        if field_pictures.digest(image) == kept[field_pictures.SHA256]:
            return File(rel, image, int(kept["width"]), int(kept["height"])), None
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


def _seen(seen: Mapping[str, Any], things: Sequence[Thing]) -> list[Said]:
    """What the agent that looked says of the picture."""
    looked_for, caption = seen[form.LOOKED_FOR], seen[form.CAPTION]
    said = [Said("An agent saw", one_line(seen[form.VISIBLE]))]
    if title := seen.get(form.TITLE):
        said.append(Said("The agent's title for it", one_line(title)))
    if things:
        said.append(Said(_NAMES, picture_things.told(things, numbered=False)))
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
    if yes := picture.get(notes.SECOND_LOOK):
        said.append(
            Said(
                "Its description is a second look's",
                f"taken in on the word of {one_line(yes['by'])} on {yes['on']}",
            )
        )
    return said


def _shows(picture: Mapping[str, Any], models: FieldModels) -> Said | None:
    """Which models the picture shows, where its product has any (DEC-014 point 2)."""
    told = picture_models.told(models, picture)
    return Said("Which model it shows", told) if told is not None else None


def _named(names: Sequence[Mapping[str, Any]], unknown: str) -> str:
    """The names given, each with where it came from, or `unknown`."""
    given = [f"{one_line(each[field_pictures.NAME])}, {_whose(each)}" for each in names]
    return "; ".join(given) or unknown


def _whose(name: Mapping[str, Any]) -> str:
    """Whose word a name is."""
    if name[field_pictures.FROM] == field_pictures.FROM_PERSON:
        return f"by the word of {one_line(name['by'])} on {name['on']}"
    return _FROM[name[field_pictures.FROM]]
