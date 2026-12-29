"""What is worked out from a research note each time it is read, never stored (DEC-002 point 10;
DEC-003 point 3): the studies it cites, as `[ev:<slug>]` in its question and findings, read as the
evidence capability reads a citation (evidence DEC-001), and a report's pictures by the page that
shows each; the notes the person set aside, kept in the research file of what they serve; and
whether a note waits on the person. A note waits, unless the person set it aside, while any study
it cites has no verdict that judged what it serves as it now stands, and a note citing no study
waits too, since an empty search is what the person needs to see. A report, a note serving an
exploration, waits until the person sets it aside, whatever it cites, since nothing gives
a verdict on its sources (DEC-005 point 3). A note moves no support: only the verdicts do
(`support`)."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib import ids, model, support
from _lib.reading import as_list, as_mapping, as_text

#: A citation of an evidence record, as the evidence capability's validator reads one.
CITATION = re.compile(r"\[ev:([a-z0-9][a-z0-9-]*)\]")

#: The fields of a note whose words may cite a study.
CITING = ("question", "findings")

#: The key a research file keeps the notes set aside under, each by a reference to it.
SET_ASIDE = "set-aside"

#: The key a report keeps its pictures under, and the key each names the study of its page by.
PICTURES = "pictures"
PAGE = "page"

#: The key a picture, in a report and in its record of them alike, keeps who said yes to a second
#: look's description under, and the day (DEC-013 point 3).
SECOND_LOOK = "second-look"

#: The key a report keeps what was looked for and not found under.
NOT_FOUND = "not-found"


@dataclass(frozen=True)
class Waiting:
    """A note that waits on the person: its id, its question and the day it was saved."""

    note: str
    question: str
    on: str


def picture_entries(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The pictures that `data`, a report or its record of them, holds."""
    return [as_mapping(each) for each in as_list(data.get(PICTURES))]


def cited(note: Mapping[str, Any]) -> list[str]:
    """Each slug the note cites, in its question and its findings, then each its pictures' pages
    name, in the order first cited, each once."""
    found: list[str] = []
    for key in CITING:
        text = note.get(key)
        if isinstance(text, str):
            found.extend(CITATION.findall(text))
    for picture in as_list(note.get(PICTURES)):
        page = as_mapping(picture).get(PAGE)
        if isinstance(page, str):
            found.append(page)
    return list(dict.fromkeys(found))


def set_aside(research: model.Record | None) -> list[str]:
    """The ids of the notes the research file `research` keeps as set aside, in its order."""
    if research is None:
        return []
    kept = (as_mapping(entry).get("note") for entry in as_list(research.data.get(SET_ASIDE)))
    found = (ids.referred(token, ids.NOTE_NAMESPACE) for token in kept)
    return [note for note in found if note is not None]


def waits(held: model.Holdings, note: model.Record) -> bool:
    """Whether the note `note` waits on the person. One whose principle or factor the location
    does not hold cannot be judged, and waits."""
    served = model.served_by(note)
    if served is None:
        return True
    kind, served_id = served
    research = held.research_of(served_id)
    if note.data.get("id") in set_aside(research):
        return False
    if kind == ids.EXPLORATION_NAMESPACE:
        return True
    hit = held.find(served_id)
    if hit is None or hit.kind != kind:
        return True
    current = {
        each.study for each in support.verdicts(kind, hit.record.data, research) if each.current
    }
    studies = cited(note.data)
    return not studies or any(study not in current for study in studies)


def waiting_on(held: model.Holdings, served_id: str) -> list[Waiting]:
    """The notes serving the principle, factor or exploration `served_id` that wait on the
    person, in id order."""
    found: list[Waiting] = []
    for note_id, note in sorted(held.notes.items()):
        served = model.served_by(note)
        if served is None or served[1] != served_id or not waits(held, note):
            continue
        question = as_text(note.data.get("question")) or ""
        found.append(Waiting(note_id, question, as_text(note.data.get("on")) or ""))
    return found


def report_on(held: model.Holdings, exploration_id: str, part: str) -> str | None:
    """The id of the report on the part of the exploration whose slug is `part`, or None."""
    for note_id in reports_of(held, exploration_id):
        report = ids.read_report(note_id)
        if report is not None and report.slug == part:
            return note_id
    return None


def reports_to(held: model.Holdings, note: model.Record, product: str | None) -> bool:
    """Whether the note `note` is a report answering an exploration of `product` the location
    holds."""
    served = model.served_by(note)
    if served is None or served[0] != ids.EXPLORATION_NAMESPACE:
        return False
    named = ids.named(served[1])
    return (
        named is not None
        and named.product == product
        and served[1] in held.of_kind(ids.EXPLORATION_NAMESPACE)
    )


def reports_of(held: model.Holdings, exploration_id: str) -> dict[str, model.Record]:
    """The reports answering the exploration `exploration_id`, by their ids, in id order."""
    return {
        note_id: note
        for note_id, note in sorted(held.notes.items())
        if model.served_by(note) == (ids.EXPLORATION_NAMESPACE, exploration_id)
    }
