"""What is wrong in the marks a sketch's page draws beside its parts, held to the request (DEC-007
points 2, 4, 7 and 8): its annotations, its behaviour notes, whose words are the person's, and a
storyboard's frames."""

from __future__ import annotations

from collections.abc import Iterator

from _lib.common import ids
from _lib.common.markup import Tag
from _lib.sketches import sketch_marks as marks
from _lib.sketches.checks.sketch_faults import ANNOTATION, FRAME, MISSING, NOTE, Fault
from _lib.sketches.requests.sketch_asked import Asked, Note
from _lib.sketches.sketch_marks import Marks, called


def faults(marked: Marks, asked: Asked) -> Iterator[Fault]:
    """Each fault in the page's annotations, notes and frames."""
    yield from _annotations(marked, asked)
    yield from _notes(marked, asked)
    yield from _frames(marked, asked)


def _annotations(marked: Marks, asked: Asked) -> Iterator[Fault]:
    drawn: set[int] = set()
    for annotation in marked.annotations:
        given = annotation.get(marks.ANNOTATION)
        number = marks.number(given)
        if number is None:
            yield Fault(
                annotation, f"an annotation has no number, `{marks.ANNOTATION}`", ANNOTATION
            )
        elif number not in asked.annotations:
            yield Fault(annotation, f"the request asks for no annotation {number}", ANNOTATION)
        else:
            drawn.add(number)
    for number in asked.annotations:
        if number not in drawn:
            why = f"the request asks for annotation {number}, and the page does not draw it"
            yield Fault(marked.drawing, why, MISSING)


def _notes(marked: Marks, asked: Asked) -> Iterator[Fault]:
    notes = {note.number: note for note in asked.notes}
    drawn: set[int] = set()
    for tag in marked.notes:
        number = marks.number(tag.get(marks.NOTE))
        note = notes.get(number or 0)
        if note is None:
            which = (
                f"note {number}" if number is not None else f"a note with no number, `{marks.NOTE}`"
            )
            why = "you set it aside" if number in asked.aside else "the request holds none such"
            yield Fault(tag, f"the page draws {which}, and {why}", NOTE)
            continue
        drawn.add(note.number)
        yield from _note(tag, note, asked)
    shown = {marks.shown(part) for part in marked.parts}
    for note in asked.notes:
        if note.number not in drawn:
            why = f"the request holds note {note.number}, and the page does not draw it"
            yield Fault(marked.drawing, why, MISSING)
        for number in note.elements:
            if number not in shown:
                named = asked.held.get(number) or ids.drawn_number(number)
                why = f"note {note.number} names `{named}`, which the page does not show"
                yield Fault(marked.drawing, why, NOTE)


def _note(tag: Tag, note: Note, asked: Asked) -> Iterator[Fault]:
    """Where `tag` draws `note` with other words, or names other elements."""
    words = " ".join(note.words.split())
    if tag.words != words:
        yield Fault(tag, f'note {note.number} reads "{tag.words}", and is "{words}"', NOTE)
    wanted = {str(element) for each in note.elements if (element := asked.held.get(each))}
    given = set((tag.get(marks.NOTE_ELEMENTS) or "").split())
    if given != wanted:
        names = " ".join(sorted(wanted))
        yield Fault(tag, f"note {note.number} names `{names}` in `{marks.NOTE_ELEMENTS}`", NOTE)


def _frames(marked: Marks, asked: Asked) -> Iterator[Fault]:
    if not asked.storyboard:
        for frame in marked.frames[:1]:
            yield Fault(frame, "the request asks for a sketch, and the page holds frames", FRAME)
        return
    if not marked.frames:
        yield Fault(
            marked.drawing, "the request asks for a storyboard, and the page has no frame", FRAME
        )
        return
    for place, frame in enumerate(marked.frames, 1):
        given = frame.get(marks.FRAME)
        if marks.number(given) != place:
            yield Fault(frame, f"frame {place} in the page's order is numbered `{given}`", FRAME)
        captions = [
            each.words
            for each in frame.all()
            if each.has(marks.CAPTION) and each.around(marks.VIEW) is None
        ]
        if not any(captions):
            yield Fault(frame, f"frame {place} has no caption, `{marks.CAPTION}`", FRAME)
    drawn = {marks.number(frame.get(marks.FRAME)) for frame in marked.frames}
    for number in asked.frames:
        if number not in drawn:
            why = f"the request says what happens in frame {number}, and the page has no such frame"
            yield Fault(marked.drawing, why, MISSING)
    for part in marked.parts:
        if part.around(marks.VIEW) is None and marks.frame_of(part) is None:
            yield Fault(part, f"the part `{called(part)}` stands in no frame", FRAME)
