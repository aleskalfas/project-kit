"""The form a design brief keeps, and what breaks it
([software-engineering:DEC-020-design-brief] points 2, 3 and 5).

It decides from what it is handed, the brief as read (`_lib.brief_text`) and what each
picture's file holds, and reads no file itself.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from _lib.brief_text import OPENING, BriefText, Section

#: Three pages, in words, and what a picture and the opening take of them.
MOST_WORDS = 1450
PICTURE_WORDS = 200
MOST_OPENING_WORDS = 250

#: The sections of every record. The count ends with the third, and the last is outside it.
SECTIONS = ("Context", "Decision", "Rationale", "Implications")
LAST_COUNTED, UNCOUNTED = "Rationale", "Implications"

#: The line the template carries, which asks for a person's own consent.
FIXED_LINE = "Accepted by the person alone ([software-engineering:DEC-020] point 5)"


@dataclass(frozen=True)
class Size:
    """How much of its three pages a brief takes."""

    words: int
    pictures: int
    opening: int

    @property
    def counted(self) -> int:
        return self.words + self.pictures * PICTURE_WORDS


@dataclass(frozen=True)
class PictureFile:
    """What the file of a picture holds: its bytes, or None with why it was not read.
    `elsewhere` says that the file lies outside the repository's reach, so a page may show
    it all the same."""

    content: bytes | None
    problem: str = ""
    elsewhere: bool = False


def size(brief: BriefText) -> Size:
    """The brief's size, from its opening to the end of its Rationale."""
    counted = _counted(brief)
    return Size(
        words=sum(section.words for section in counted),
        pictures=sum(len(section.pictures) for section in counted),
        opening=brief.opening.words,
    )


def _counted(brief: BriefText) -> list[Section]:
    """The sections that count: up to the Rationale, or all where it is missing, but never
    the Implications."""
    titles = [section.title.lower() for section in brief.sections]
    last = LAST_COUNTED.lower()
    end = titles.index(last) + 1 if last in titles else len(titles)
    return [s for s in brief.sections[:end] if s.title.lower() != UNCOUNTED.lower()]


def faults(
    brief: BriefText, files: Mapping[str, PictureFile], examples: Mapping[str, bytes]
) -> list[str]:
    """Each way the brief breaks its form, in words. `files` holds what each picture's file
    holds, by each target the brief names, and `examples` each shipped example by its name."""
    return [
        *_length_faults(size(brief)),
        *_section_faults(brief),
        *_main_picture_faults(brief, files),
        *_fixed_line_faults(brief),
        *_example_faults(files, examples),
    ]


def _length_faults(taken: Size) -> list[str]:
    found: list[str] = []
    if taken.counted > MOST_WORDS:
        found.append(
            f"it is over three pages by {taken.counted - MOST_WORDS:,} word(s): it counts "
            f"{taken.counted:,}, {taken.words:,} of text and {taken.pictures} picture(s) at "
            f"{PICTURE_WORDS} each, and at most {MOST_WORDS:,} fit from the opening to the end "
            f"of the {LAST_COUNTED}. Shorten it, or move a choice that is no main choice to a "
            f"record of its own"
        )
    if taken.opening > MOST_OPENING_WORDS:
        found.append(
            f"its opening is over the first page by {taken.opening - MOST_OPENING_WORDS:,} "
            f"word(s): it holds {taken.opening:,}, and at most {MOST_OPENING_WORDS} fit beside the "
            f"main picture. Shorten it"
        )
    return found


def _section_faults(brief: BriefText) -> list[str]:
    found: list[str] = []
    if not _says_something(brief.opening):
        found.append(f"{OPENING} says nothing: say what is built, for whom, and the main choices")
    for title in SECTIONS:
        section = brief.section(title)
        if section is None:
            found.append(f"it lacks the section `## {title}`")
        elif not section.filled:
            found.append(f"its section `## {title}` is empty")
    return found


def _says_something(opening: Section) -> bool:
    """Whether the opening holds words of its own, beside the fixed line."""
    return opening.words > (len(FIXED_LINE.split()) if FIXED_LINE in opening.prose else 0)


def _main_picture_faults(brief: BriefText, files: Mapping[str, PictureFile]) -> list[str]:
    pictures = brief.opening.pictures
    if not pictures:
        return [f"it lacks the main picture, which stands in {OPENING}, before `## Context`"]
    target = pictures[0].target
    if target is None or files[target].content is not None or files[target].elsewhere:
        return []
    return [f"it lacks the main picture: `{target}` {files[target].problem}"]


def _fixed_line_faults(brief: BriefText) -> list[str]:
    if any(FIXED_LINE in section.prose for section in brief.sections):
        return []
    return [f"it lacks the line that keeps its acceptance for the person: `{FIXED_LINE}.`"]


def _example_faults(files: Mapping[str, PictureFile], examples: Mapping[str, bytes]) -> list[str]:
    shipped = {_as_drawn(content): name for name, content in examples.items()}
    return [
        f"its picture `{target}` is the shipped example `{name}`, unchanged: draw the "
        f"brief's own system in it"
        for target, file in files.items()
        if file.content is not None and (name := shipped.get(_as_drawn(file.content)))
    ]


def unread_pictures(files: Mapping[str, PictureFile]) -> list[str]:
    """Each picture whose file was not read, in words, so nobody takes it for compared with
    the examples."""
    return [
        f"its picture `{target}` {file.problem}, so it is not compared with the examples"
        for target, file in files.items()
        if file.content is None
    ]


def _as_drawn(content: bytes) -> bytes:
    """A picture's bytes with the line ends git or an editor may change made one."""
    return content.replace(b"\r\n", b"\n").strip()
