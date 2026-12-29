"""What a design brief's Markdown shows its reader: its sections, the words of each, and its
pictures ([software-engineering:DEC-020-design-brief] point 2).

The words are those a page shows. So a link counts by its text, and an HTML comment, a tag
and a picture's own text count for nothing. A superseded-by line and a refinement pointer
count for nothing either, as the record says. A word holds a letter or a digit, so a table's
rules and a lone dash are none.

A picture is a Markdown image, an HTML `<img>`, or a `mermaid` fence, which a page shows as
a diagram. A picture the text only quotes, in a code span or another fence, is none.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

#: The section every brief starts with, before its first heading.
OPENING = "the opening"

_FENCE = re.compile(r"^\s*(`{3,}|~{3,})\s*([\w-]*)")
_HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$")
_CODE_OR_COMMENT = re.compile(r"(?P<ticks>(?<!`)`+(?!`))(?P<code>.+?)(?<!`)(?P=ticks)(?!`)|<!--")
_DEFINITION = re.compile(
    r"^ {0,3}\[(?P<label>[^\]]+)\]:\s*(?P<target><[^>]*>|\S+).*$", re.MULTILINE
)

_TARGET = r"(?:<[^>\n]*>|(?:[^\s()]|\([^\s()]*\))*)"
_TITLE = r"""(?:\s+(?:"[^"]*"|'[^']*'|\([^)]*\)))?"""
_LABEL = r"(?:[^\[\]]|\[[^\[\]]*\])*"
_PICTURE = re.compile(
    rf"!\[(?P<alt>{_LABEL})\]"
    rf"(?:\(\s*(?P<target>{_TARGET}){_TITLE}\s*\)|\[(?P<label>[^\]]*)\])?"
    r"|<img\b(?P<attributes>[^>]*)>",
    re.IGNORECASE,
)
_SOURCE = re.compile(r"""\bsrc\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))""", re.IGNORECASE)
_LINK = re.compile(rf"\[(?P<text>{_LABEL})\]\(\s*{_TARGET}{_TITLE}\s*\)")
_TAG = re.compile(r"</?[A-Za-z][\w-]*(?:\s[^>]*)?/?>")
_SUPERSEDED_BY = re.compile(r"^\W*(?:partially\s+)?superseded\s+by\b", re.IGNORECASE)
_REFINEMENT = re.compile(r"\(refinement\s+per\s[^()]*\)", re.IGNORECASE)

#: What stands for the Markdown and HTML signs a code span quotes, so none is read as one.
_QUOTED_SIGN = "\u00b7"
_SIGNS = str.maketrans(dict.fromkeys("<>[]()!", _QUOTED_SIGN))


@dataclass(frozen=True)
class Picture:
    """A picture, by where its file lies as the text names it, or None for a diagram drawn
    from the text itself, which has no file."""

    target: str | None


@dataclass(frozen=True)
class Section:
    """A section of the brief, by its heading or `OPENING`: its prose with each run of white
    space one space, the words it shows, headings and fences included, whether anything
    stands under its headings, and its pictures."""

    title: str
    prose: str
    words: int
    filled: bool
    pictures: tuple[Picture, ...]


@dataclass(frozen=True)
class BriefText:
    """A brief as its reader sees it: its sections in order, the opening first."""

    sections: tuple[Section, ...]

    @property
    def opening(self) -> Section:
        return self.sections[0]

    def section(self, title: str) -> Section | None:
        return next((s for s in self.sections if s.title.lower() == title.lower()), None)


@dataclass
class _Part:
    """A section while its lines are read: its prose, and its fences' words and pictures."""

    title: str
    prose: list[str]
    fenced_words: int = 0
    diagrams: int = 0


def read(body: str) -> BriefText:
    """The brief whose Markdown, below its front matter, is `body`."""
    parts = list(_parts(body))
    targets = {
        found["label"].strip().lower(): found["target"]
        for part in parts
        for found in _DEFINITION.finditer("\n".join(part.prose))
    }
    return BriefText(tuple(_section(part, targets) for part in parts))


def _parts(body: str) -> Iterator[_Part]:
    """The body cut at its second-level headings, its comments left out and its fences set
    apart from its prose."""
    part = _Part(OPENING, [])
    fence: str | None = None
    diagram = commented = False
    for line in body.splitlines():
        if fence is not None:
            closing = line.strip()
            if closing.startswith(fence) and not closing.strip(fence[0]):
                fence = None
            elif not diagram:
                part.fenced_words += _words(line)
            continue
        opened = None if commented else _FENCE.match(line)
        if opened:
            fence, diagram = opened[1], opened[2].lower() == "mermaid"
            part.diagrams += diagram
            part.prose.append("")
            continue
        shown, commented = _uncommented(line, commented)
        heading = _HEADING.match(shown)
        if heading and len(heading[1]) == 2:
            yield part
            part = _Part((heading[2] or "").strip(), [])
        part.prose.append(shown)
    yield part


def _uncommented(line: str, commented: bool) -> tuple[str, bool]:
    """The line without its comments, the signs its code spans quote made plain, and whether
    a comment is still open at its end."""
    shown = ""
    while True:
        if commented:
            _, closed, line = line.partition("-->")
            if not closed:
                return shown, True
            commented = False
        found = _CODE_OR_COMMENT.search(line)
        if found is None:
            return shown + line, False
        shown += line[: found.start()]
        line = line[found.end() :]
        if found["code"] is None:
            commented = True
        else:
            shown += found["code"].translate(_SIGNS)


def _section(part: _Part, targets: dict[str, str]) -> Section:
    prose = _DEFINITION.sub("", "\n".join(part.prose))
    if part.title == OPENING:
        prose = _without_superseded_by(prose)
    pictures = [Picture(None)] * part.diagrams

    def take(found: re.Match[str]) -> str:
        target = _picture_target(found, targets)
        if target is None:
            return found[0]
        pictures.append(Picture(target))
        return " "

    prose = _LINK.sub(lambda link: link["text"], _PICTURE.sub(take, prose))
    prose = _REFINEMENT.sub(" ", _TAG.sub(" ", prose))
    under_headings = [line for line in prose.splitlines() if not _HEADING.match(line)]
    return Section(
        title=part.title,
        prose=" ".join(prose.split()),
        words=_words(prose) + part.fenced_words,
        filled=bool(pictures or part.fenced_words or _words("\n".join(under_headings))),
        pictures=tuple(pictures),
    )


def _picture_target(found: re.Match[str], targets: dict[str, str]) -> str | None:
    """Where the file of the picture `found` lies, or None where a page shows no picture:
    a reference that nothing defines."""
    if found["attributes"] is not None:
        source = _SOURCE.search(found["attributes"])
        return next((given for given in source.groups() if given), "") if source else ""
    target = found["target"]
    if target is None:
        target = targets.get((found["label"] or found["alt"]).strip().lower())
    return None if target is None else target.strip("<>")


def _without_superseded_by(prose: str) -> str:
    """The opening's prose without the paragraphs that say what supersedes the record."""
    paragraphs = re.split(r"\n[ \t]*\n", prose)
    return "\n\n".join(p for p in paragraphs if not _SUPERSEDED_BY.match(p.strip()))


def _words(text: str) -> int:
    return sum(any(char.isalnum() for char in token) for token in text.split())
