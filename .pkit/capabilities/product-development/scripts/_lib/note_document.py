"""The document a researcher hands the research save (DEC-003 point 2): one YAML document in
product-development's folder of the agent workspace (`WORKSPACE`), read from nowhere else and
through no link, holding the note's question, the researcher that wrote it, its findings in prose,
each claim citing an evidence record as `[ev:<slug>]`, and the records its findings cite, each a
record the evidence capability's add takes, with no `note` of its own, since the command gives
each the quote's honest mark (`QUOTED`). What the note serves is the command's argument, and its id
and day the command's, never the document's:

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

from _lib import ids
from _lib.reading import ReadError, load_yaml
from _lib.writes import Refused

#: The folder of the agent workspace a researcher writes its document in, relative to the project
#: root: product-development's own folder of the workspace.
WORKSPACE = ".agent-workspace/product-development/research"

#: The note each evidence record of a researcher's carries: its excerpt is copied from the fetching
#: tool's output, which answers through a model of its own, and is not checked against the page.
QUOTED = "quoted from the fetching tool's output, not checked against the page"

#: The keys of the document.
KEYS = ("question", "researcher", "findings", "records")

#: The keys whose value is words.
WORDS = ("question", "findings")


@dataclass(frozen=True)
class Document:
    """What a researcher hands the save: the note's question, the researcher, its findings, and the
    records its findings cite."""

    question: str
    researcher: str
    findings: str
    records: tuple[Mapping[str, Any], ...]

    @property
    def words(self) -> dict[str, str]:
        """The note's words, which tell one note from another serving the same principle or
        factor."""
        return {"question": self.question, "researcher": self.researcher, "findings": self.findings}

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
    name, or records that are no list of mappings, one of them with a note of its own."""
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
    return Document(words["question"], researcher, words["findings"], tuple(records))
