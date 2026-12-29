"""An idea's research: its notes, the evidence records they cite, and the document a
researcher hands `research add` (lean-business DEC-006 point 2; DEC-002 points 2 and 14).

- **What a note cites** (`cited`, `uncited`). A note's findings cite evidence records as
  `[ev:<slug>]`, read as the evidence capability's validator reads a citation (evidence
  DEC-001). `uncited` is the one predicate `research add` refuses by and the check fails by:
  each slug a note cites that the records given do not hold.
- **The records the research folder holds** (`held`): the slugs of its `evidence.yaml`,
  read as YAML and nothing more, since its shape is the evidence capability's.
- **The researcher's document** (`Document`, `read_document`): one YAML document a
  researcher writes in lean-business's folder of the agent workspace (`WORKSPACE`), the
  note's own name, its question and findings, and the records the findings cite. The day is
  the command's, never the document's.
- **The quote's honest mark** (`QUOTED`): the note each record carries, since its excerpt
  is copied from the fetching tool's output, which answers through a model of its own, and
  is not checked against the page (DEC-006 point 2).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib import ids
from _lib.reading import ReadError, load_yaml

#: A citation of an evidence record, as the evidence capability's validator reads one.
CITATION = re.compile(r"\[ev:([a-z0-9][a-z0-9-]*)\]")

#: The folder of the agent workspace where a researcher writes the document `research add`
#: reads, relative to the project root: lean-business's own folder of the workspace.
WORKSPACE = ".agent-workspace/lean-business/research"

#: The note each evidence record of a researcher's carries.
QUOTED = "quoted from the fetching tool's output, not checked against the page"

#: The keys of the researcher's document.
DOCUMENT_KEYS = ("note", "question", "findings", "records")

#: The evidence file's name without its suffix, which no note takes.
EVIDENCE_STEM = "evidence"

#: The fields of a note whose words may cite a record.
CITING = ("question", "findings")


class DocumentRefused(Exception):
    """A document `research add` cannot take: the message says why."""


def cited(note: Mapping[str, Any]) -> list[str]:
    """Each slug the note cites, in its question and its findings, in the order first cited,
    each once."""
    found: list[str] = []
    for key in CITING:
        text = note.get(key)
        if isinstance(text, str):
            found.extend(CITATION.findall(text))
    return list(dict.fromkeys(found))


def uncited(note: Mapping[str, Any], records: set[str]) -> list[str]:
    """Each slug `note` cites that `records` does not hold, in the order first cited."""
    return [slug for slug in cited(note) if slug not in records]


def held(evidence: Mapping[str, Any] | None) -> set[str] | None:
    """The slugs of the records an evidence file holds, or None where it holds no list of
    records that reads, so what it holds cannot be told."""
    if evidence is None:
        return None
    records = evidence.get("records")
    if not isinstance(records, list):
        return None
    return {
        record["id"]
        for record in records
        if isinstance(record, Mapping) and isinstance(record.get("id"), str)
    }


@dataclass(frozen=True)
class Document:
    """What a researcher hands `research add`: the note's own name, its question and
    findings, and the records its findings cite, each a mapping the evidence capability's
    add takes."""

    note: str
    question: str
    findings: str
    records: tuple[Mapping[str, Any], ...]

    @property
    def content(self) -> dict[str, str]:
        """The note's words, which tell one note from another of the same name."""
        return {"question": self.question, "findings": self.findings}


def read_document(text: str, where: str) -> Document:
    """The researcher's document in `text`, the file `where`. Raises DocumentRefused where
    it is not one: no YAML mapping, a key it does not know, a note named by no id, a
    question or findings that are no words, or records that are not a list of mappings,
    one of them with a note of its own, which is the command's to give."""
    try:
        data = load_yaml(text, where)
    except ReadError as exc:
        raise DocumentRefused(f"`{where}` cannot be read: {exc}") from exc
    if not isinstance(data, Mapping):
        raise DocumentRefused(f"`{where}` is no mapping of {', '.join(DOCUMENT_KEYS)}")
    unknown = sorted(str(key) for key in data if key not in DOCUMENT_KEYS)
    if unknown:
        raise DocumentRefused(
            f"`{where}` holds {', '.join(f'`{key}`' for key in unknown)}, and a document "
            f"holds only {', '.join(f'`{key}`' for key in DOCUMENT_KEYS)}"
        )
    note = data.get("note")
    if not isinstance(note, str) or not ids.is_segment(note):
        raise DocumentRefused(
            "its `note`, the note's own name, is no id: words of lower-case letters and "
            "digits, the first beginning with a letter, joined by single hyphens"
        )
    if note == EVIDENCE_STEM:
        raise DocumentRefused(f"a note is not named `{note}`, the evidence file's own name")
    words: dict[str, str] = {}
    for key in CITING:
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            raise DocumentRefused(f"its `{key}` is no words")
        words[key] = value
    records = data.get("records", [])
    if not isinstance(records, list) or not all(isinstance(r, Mapping) for r in records):
        raise DocumentRefused("its `records` is no list of evidence records")
    for record in records:
        if "note" in record:
            raise DocumentRefused(
                f"its record `{record.get('id')}` gives a `note`, which the command writes: "
                f'"{QUOTED}"'
            )
    return Document(note, words["question"], words["findings"], tuple(records))
