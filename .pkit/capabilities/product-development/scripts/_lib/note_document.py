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
(DEC-005 point 2):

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

from _lib import copies, ids
from _lib.reading import ReadError, load_yaml
from _lib.writes import Refused

#: The folder of the agent workspace a researcher writes its document in, relative to the project
#: root: product-development's own folder of the workspace.
WORKSPACE = ".agent-workspace/product-development/research"

#: The note each evidence record of a researcher's carries: its excerpt is copied from the fetching
#: tool's output, which answers through a model of its own, and is not checked against the page.
QUOTED = "quoted from the fetching tool's output, not checked against the page"

#: The note each picture of a report carries: its address and caption come from the fetching tool's
#: output, which reads the page's text and sees no picture (DEC-005 point 2).
PICTURED = "address and caption taken from the fetching tool's output, not checked against the page"

#: The keys of the document.
KEYS = ("question", "researcher", "part", "findings", "leads", "pictures", "records")

#: The keys whose value is words.
WORDS = ("question", "findings")

#: The keys only a report's document holds.
REPORT_KEYS = ("part", "leads", "pictures")

#: The keys of a lead, and of a picture, as the document gives them.
LEAD_KEYS = ("question", "why")
PICTURE_KEYS = ("page", "address", "caption")

#: The keys of what the document saves as the note's content, which tells one note from another
#: serving the same thing.
CONTENT = ("question", "researcher", "findings", "leads", "pictures")

#: The schemes a picture's own address may use.
_SCHEMES = ("https://", "http://")

#: Why the save refuses an address of a report's that its Markdown copy cannot link.
_UNLINKED = "holds a space, a line break, `<`, `>` or `\\`, and the report's copy cannot link it"


@dataclass(frozen=True)
class Document:
    """What a researcher hands the save: the note's question, the researcher, its findings, and the
    records its findings cite; and, for a report, the slug of the part it answers, its leads and its
    pictures."""

    question: str
    researcher: str
    findings: str
    records: tuple[Mapping[str, Any], ...]
    part: str | None = None
    leads: tuple[Mapping[str, str], ...] = ()
    pictures: tuple[Mapping[str, str], ...] = ()

    @property
    def reports(self) -> bool:
        """Whether the document holds what only a report holds."""
        return self.part is not None or bool(self.leads) or bool(self.pictures)

    @property
    def words(self) -> dict[str, Any]:
        """The note's content as the save writes it, its leads numbered in their order and its
        pictures marked, which tells one note from another serving the same thing."""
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
            words["pictures"] = [{**picture, "note": PICTURED} for picture in self.pictures]
        return words

    @property
    def slugs(self) -> set[str]:
        """The slugs of the records the document gives."""
        return {str(record.get("id")) for record in self.records}

    def marked(self) -> list[dict[str, Any]]:
        """The records as the save writes them, each with the quote's honest mark."""
        return [{**record, "note": QUOTED} for record in self.records]


def source(root: Path, given: Path) -> Path:
    """The document `given`, relative to the working directory where it is not absolute. Raises
    Refused where it is no file in product-development's folder of the agent workspace of `root`,
    or is reached through a link."""
    folder = root / WORKSPACE
    path = given if given.is_absolute() else Path.cwd() / given
    steps = (folder.parent.parent, folder.parent, folder, path)
    if any(step.is_symlink() for step in steps) or not path.resolve().is_relative_to(
        folder.resolve()
    ):
        raise Refused(
            f"`{given}` lies outside `{WORKSPACE}/`, and a document is read only from there"
        )
    if not path.is_file():
        raise Refused(f"`{given}` is no file")
    return path


def read(text: str, where: str) -> Document:
    """The document in `text`, the file `where`. Raises Refused where it is none: no YAML mapping,
    a key it does not know, a question or findings that are no words, a researcher named by no
    name, or records that are no list of mappings, one of them with a note of its own; and, for a
    report, a record's address or a picture's that its Markdown copy cannot link."""
    try:
        data = load_yaml(text, where)
    except ReadError as exc:
        raise Refused(f"`{where}` cannot be read: {exc}") from exc
    if not isinstance(data, Mapping):
        raise Refused(f"`{where}` is no mapping of {', '.join(KEYS)}")
    unknown = sorted(str(key) for key in data if key not in KEYS)
    if unknown:
        raise Refused(
            f"`{where}` holds {', '.join(f'`{key}`' for key in unknown)}, and a document holds "
            f"only {', '.join(f'`{key}`' for key in KEYS)}"
        )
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
    )


def _entries(value: object, key: str, keys: tuple[str, ...], where: str) -> list[Mapping[str, Any]]:
    """`value`, the document's `key`, as a list of mappings holding only `keys`. Raises Refused
    where it is none."""
    if not isinstance(value, list) or not all(isinstance(each, Mapping) for each in value):
        raise Refused(f"`{where}`: its `{key}` is no list of mappings")
    for index, entry in enumerate(value, start=1):
        unknown = sorted(str(name) for name in entry if name not in keys)
        if unknown:
            named = ", ".join(f"`{name}`" for name in unknown)
            allowed = ", ".join(f"`{name}`" for name in keys)
            raise Refused(
                f"`{where}`: its `{key}` entry {index} holds {named}, and one holds only {allowed}"
            )
    return value


def _words(entry: Mapping[str, Any], name: str, key: str, index: int, where: str) -> str:
    """The words `entry`, the `index`th of the document's `key`, gives as `name`. Raises Refused
    where it gives none."""
    value = entry.get(name)
    if not isinstance(value, str) or not value.strip():
        raise Refused(f"`{where}`: its `{key}` entry {index} gives no words as `{name}`")
    return value


def _leads(value: object, where: str) -> tuple[Mapping[str, str], ...]:
    """The document's leads, each a question and why it is worth a deeper look."""
    leads = _entries(value, "leads", LEAD_KEYS, where)
    return tuple(
        {name: _words(lead, name, "leads", index, where) for name in LEAD_KEYS}
        for index, lead in enumerate(leads, start=1)
    )


def _pictures(value: object, where: str) -> tuple[Mapping[str, str], ...]:
    """The document's pictures, each the study of its page, its own address where the page gives
    one, and its caption."""
    found: list[Mapping[str, str]] = []
    for index, picture in enumerate(_entries(value, "pictures", PICTURE_KEYS, where), start=1):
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
                    f"`{where}`: its `pictures` entry {index} gives an `address` that is no web "
                    f"address"
                )
            if not copies.linkable(address):
                raise Refused(
                    f"`{where}`: its `pictures` entry {index} gives an `address` that {_UNLINKED}"
                )
            kept["address"] = address
        kept["caption"] = _words(picture, "caption", "pictures", index, where)
        found.append(kept)
    return tuple(found)
