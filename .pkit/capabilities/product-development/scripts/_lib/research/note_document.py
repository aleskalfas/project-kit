"""The document a researcher hands the research save (DEC-003 point 2): one YAML document in
product-development's folder of the agent workspace (`WORKSPACE`), read from nowhere else and
through no link, holding the note's question, the researcher that wrote it, its findings in prose,
each claim citing an evidence record as `[ev:<slug>]`, and the records its findings cite, each a
record the evidence capability's add takes, with no `note` of its own, since the command gives
each the quote's honest mark (`QUOTED`). What the note serves is the command's argument, and its id
and day the command's, never the document's.

A report, which answers one part of an exploration, also names its part by the slug the
person said yes to, and may hold its leads, each a question worth a deeper look with a sentence on
why, which the command numbers in their order, and its pictures, each named by the study of the
page that shows it, with the picture's own address where the page gives one and a caption taken
from the page's text, which the command marks as the fetching tool's (`PICTURED`), never copied
(DEC-005 point 2). A picture the look kept is named by its `code` alone, and the save takes
everything else about it from what the look kept (`report_pictures`, DEC-010 point 2). Either may
give the `owner` and the `licence` the page's text names, marked so (`RIGHTS_NAMED`), and the
document says under `not-found` what was looked for and not found:

    question: What do studies say about streaks that survive a missed day?
    researcher: product-researcher
    findings: |
      People who kept a streak through a missed day kept going [ev:streak-lapse-study].
    records:
      - id: streak-lapse-study
        source_url: https://example.org/streaks
        fetched_at: 2026-12-10
        excerpt: |
          Participants whose streak survived a lapse kept the habit.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib.common import given_document, ids, workspace
from _lib.common.writes import Refused
from _lib.research import copies

#: The folder of the agent workspace a researcher writes its document in, relative to the project
#: root: product-development's own folder of the workspace.
WORKSPACE = ".agent-workspace/product-development/research"

#: The note each evidence record of a researcher's carries: its excerpt is copied from the fetching
#: tool's output, which answers through a model of its own, and is not checked against the page.
QUOTED = "quoted from the fetching tool's output, not checked against the page"

#: The note each picture of a report carries: its address and caption come from the fetching tool's
#: output, which reads the page's text and sees no picture (DEC-005 point 2).
PICTURED = "address and caption taken from the fetching tool's output, not checked against the page"

#: The note beside an owner or a licence of a picture's, which the researcher gives.
RIGHTS_NAMED = "named by the page's text, as the fetching tool gave it"

#: The keys of the document.
KEYS = ("question", "researcher", "part", "findings", "leads", "pictures", "not-found", "records")

#: The keys whose value is words.
WORDS = ("question", "findings")

#: The keys only a report's document holds.
REPORT_KEYS = ("part", "leads", "pictures", "not-found")

#: The keys of a lead, as the document gives them; of a picture's rights; of a picture linked by its
#: page; and of one the look kept.
LEAD_KEYS = ("question", "why")
RIGHTS_KEYS = ("owner", "licence")
PICTURE_KEYS = ("page", "address", "caption", *RIGHTS_KEYS)
CODE = "code"
KEPT_KEYS = (CODE, *RIGHTS_KEYS)

#: The keys of what the document saves as the note's content, which tells one note from another
#: serving the same thing.
CONTENT = ("question", "researcher", "findings", "leads", "pictures", "not-found")

#: The schemes a picture's own address may use.
_SCHEMES = ("https://", "http://")

#: Why the save refuses an address of a report's that its Markdown copy cannot link.
_UNLINKED = "holds a space, a line break, `<`, `>` or `\\`, and the report's copy cannot link it"


@dataclass(frozen=True)
class Document:
    """What a researcher hands the save: the note's question, the researcher, its findings, and the
    records its findings cite; and, for a report, the slug of the part it answers, its leads, its
    pictures, as the note keeps them once `report_pictures` filled in those the look kept, what was
    not found, and the records of those pictures' pages, which the command writes itself."""

    question: str
    researcher: str
    findings: str
    records: tuple[Mapping[str, Any], ...]
    part: str | None = None
    leads: tuple[Mapping[str, str], ...] = ()
    pictures: tuple[Mapping[str, Any], ...] = ()
    not_found: tuple[str, ...] = ()
    pages: tuple[Mapping[str, Any], ...] = ()

    @property
    def reports(self) -> bool:
        """Whether the document holds what only a report holds."""
        return self.part is not None or any((self.leads, self.pictures, self.not_found))

    @property
    def words(self) -> dict[str, Any]:
        """The note's content as the save writes it, its leads numbered in their order,
        which tells one note from another serving the same thing."""
        words: dict[str, Any] = {
            "question": self.question,
            "researcher": self.researcher,
            "findings": self.findings,
        }
        if self.leads:
            words["leads"] = [
                {"number": number, **lead} for number, lead in enumerate(self.leads, start=1)
            ]
        if self.pictures:
            words["pictures"] = [dict(picture) for picture in self.pictures]
        if self.not_found:
            words["not-found"] = list(self.not_found)
        return words

    @property
    def slugs(self) -> set[str]:
        """The slugs of the records the save writes."""
        return {str(record.get("id")) for record in (*self.records, *self.pages)}

    def marked(self) -> list[dict[str, Any]]:
        """The records as the save writes them, each with its honest mark."""
        return [
            *({**record, "note": QUOTED} for record in self.records),
            *(dict(record) for record in self.pages),
        ]


def source(root: Path, given: Path) -> Path:
    """The document `given`, relative to the working directory where it is not absolute. Raises
    Refused where it is no file in product-development's folder of the agent workspace of `root`,
    or is reached through a link."""
    path = workspace.inside(root, WORKSPACE, given, "a document")
    if not path.is_file():
        raise Refused(f"`{given}` is no file")
    return path


def read(text: str, where: str) -> Document:
    """The document in `text`, the file `where`. Raises Refused where it is none: no YAML mapping,
    a key it does not know, a question or findings that are no words, a researcher named by no
    name, or records that are no list of mappings, one of them with a note of its own; and, for a
    report, a record's address or a picture's that its Markdown copy cannot link."""
    data = given_document.mapping(text, where, KEYS)
    words: dict[str, str] = {}
    for key in WORDS:
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            raise Refused(f"`{where}`: its `{key}` is no words")
        words[key] = value
    researcher = data.get("researcher")
    if not isinstance(researcher, str) or not ids.is_segment(researcher):
        raise Refused(
            f"`{where}`: its `researcher` names no researcher, such as `product-researcher`"
        )
    records = data.get("records", [])
    if not isinstance(records, list) or not all(isinstance(each, Mapping) for each in records):
        raise Refused(f"`{where}`: its `records` is no list of evidence records")
    for record in records:
        if "note" in record:
            raise Refused(
                f"`{where}`: its record `{record.get('id')}` gives a `note`, which the command "
                f'writes: "{QUOTED}"'
            )
    part = data.get("part")
    if part is not None and (not isinstance(part, str) or not ids.is_segment(part)):
        raise Refused(
            f"`{where}`: its `part` is no slug of lower-case words joined by single hyphens, such "
            f"as `roadside-repairs`"
        )
    if part is not None:
        for record in records:
            address = record.get("source_url")
            if isinstance(address, str) and not copies.linkable(address):
                raise Refused(
                    f"`{where}`: its record `{record.get('id')}` gives a `source_url` that "
                    f"{_UNLINKED}"
                )
    return Document(
        words["question"],
        researcher,
        words["findings"],
        tuple(records),
        part,
        _leads(data.get("leads", []), where),
        _pictures(data.get("pictures", []), where),
        _not_found(data.get("not-found", []), where),
    )


def _leads(value: object, where: str) -> tuple[Mapping[str, str], ...]:
    """The document's leads, each a question and why it is worth a deeper look."""
    leads = given_document.entries(value, "leads", LEAD_KEYS, where)
    return tuple(
        {name: given_document.words(lead, name, "leads", index, where) for name in LEAD_KEYS}
        for index, lead in enumerate(leads, start=1)
    )


def _pictures(value: object, where: str) -> tuple[Mapping[str, Any], ...]:
    """The document's pictures: each the look kept by its code, and each other linked by its page
    (`_linked`), either with the owner and the licence its page's text names."""
    found: list[Mapping[str, Any]] = []
    pictures = given_document.entries(value, "pictures", (*PICTURE_KEYS, CODE), where)
    for index, picture in enumerate(pictures, start=1):
        rights = {
            key: given_document.words(picture, key, "pictures", index, where)
            for key in RIGHTS_KEYS
            if key in picture
        }
        if rights:
            rights["rights-note"] = RIGHTS_NAMED
        if CODE not in picture:
            found.append({**_linked(picture, index, where), **rights})
            continue
        [picture] = given_document.entries([picture], "pictures", KEPT_KEYS, where)
        if not ids.is_picture_code(picture[CODE]):
            raise Refused(
                f"`{where}`: its `pictures` entry {index} gives a `code` that names no picture the "
                f"look kept, such as `pic-003`"
            )
        found.append({CODE: picture[CODE], **rights})
    return tuple(found)


def _linked(picture: Mapping[str, Any], index: int, where: str) -> dict[str, str]:
    """A picture nobody looked at, as the note keeps it: the study of its page, its own address
    where the page gives one, its caption, and the honest mark."""
    page = picture.get("page")
    if not isinstance(page, str) or not ids.is_slug(page):
        raise Refused(
            f"`{where}`: its `pictures` entry {index} names its page by no study's slug, such "
            f"as `cell-wear-guide`"
        )
    kept = {"page": page}
    address = picture.get("address")
    if address is not None:
        if not isinstance(address, str) or not address.startswith(_SCHEMES):
            raise Refused(
                f"`{where}`: its `pictures` entry {index} gives an `address` that is no web address"
            )
        if not copies.linkable(address):
            raise Refused(
                f"`{where}`: its `pictures` entry {index} gives an `address` that {_UNLINKED}"
            )
        kept["address"] = address
    kept["caption"] = given_document.words(picture, "caption", "pictures", index, where)
    return {**kept, "note": PICTURED}


def _not_found(value: object, where: str) -> tuple[str, ...]:
    """What the researcher looked for and did not find, each in words."""
    if not isinstance(value, list) or not all(
        isinstance(each, str) and each.strip() for each in value
    ):
        raise Refused(f"`{where}`: its `not-found` is no list of words")
    return tuple(value)
