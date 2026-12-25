"""A page's markup, read from its text: its tags, what holds what, and the words between them, with
the standard library's reader. It names nothing of a sketch.

It reads a page as a browser does where that bears on what a check asks: of an attribute given twice
the first counts; `/>` ends a tag only inside an `svg`; an `svg`'s `style` and `script` may stand in
a CDATA section, or write `<` as an entity. It does not mend a page as a browser does: a tag no end
tag closes holds all that follows in what holds it. It opens nothing and runs nothing."""

from __future__ import annotations

import html
from bisect import bisect_right
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from html.parser import HTMLParser

#: The tags of HTML that hold nothing, and have no end tag.
_EMPTY = frozenset(
    ("area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source")
) | {"track", "wbr"}

#: The tags whose words are not shown on the page.
_UNSHOWN = frozenset(("script", "style", "title", "desc", "metadata", "template"))

#: How deep tags hold each other: a browser puts a tag that would stand deeper beside the last.
_DEEPEST = 512

_CDATA = "<![CDATA["
_CDATA_END = "]]>"


@dataclass(eq=False)
class Tag:
    """A tag: its name and its attributes' names in lower case, the tag that holds it, the line it
    starts on, and what it holds, tags and words in their order. `start` and `end` are where it
    stands in the page's text, and `opened` where its own tag ends and what it holds begins.
    `foreign` says whether it is read by SVG's rules, not HTML's, and `depth` how many tags hold
    it."""

    name: str
    attributes: Mapping[str, str]
    holder: Tag | None
    line: int
    start: int
    foreign: bool = False
    depth: int = 0
    opened: int = 0
    end: int = 0
    held: list[Tag | str] = field(default_factory=list)

    def get(self, attribute: str) -> str | None:
        """What `attribute` gives, empty where it is named alone, or None where it is not there."""
        return self.attributes.get(attribute)

    def has(self, attribute: str) -> bool:
        return attribute in self.attributes

    @property
    def classes(self) -> list[str]:
        """The names its `class` gives."""
        return (self.get("class") or "").split()

    @property
    def tags(self) -> list[Tag]:
        """The tags right inside it."""
        return [each for each in self.held if isinstance(each, Tag)]

    def all(self) -> Iterator[Tag]:
        """Every tag inside it, at any depth, in the page's order."""
        for each in self.tags:
            yield each
            yield from each.all()

    def holders(self) -> Iterator[Tag]:
        """Every tag that holds it, the nearest first."""
        holder = self.holder
        while holder is not None:
            yield holder
            holder = holder.holder

    def around(self, attribute: str) -> Tag | None:
        """The nearest tag that holds it and has `attribute`."""
        return next((each for each in self.holders() if each.has(attribute)), None)

    @property
    def words(self) -> str:
        """The words it shows, at any depth, each run of space as one."""
        return " ".join("".join(self._shown()).split())

    def _shown(self) -> Iterator[str]:
        for each in self.held:
            if isinstance(each, str):
                yield each
            elif each.name not in _UNSHOWN:
                yield from each._shown()

    @property
    def code(self) -> str:
        """The text of a `style` or a `script`, as the browser hands it on."""
        text = "".join(each for each in self.held if isinstance(each, str))
        inner = text.strip()
        if inner.startswith(_CDATA) and inner.endswith(_CDATA_END):
            return inner.removeprefix(_CDATA).removesuffix(_CDATA_END)
        return html.unescape(text) if self.foreign else text


@dataclass(frozen=True)
class Page:
    """A page's text, the tag that stands for the whole of it, and where its last `</body>`
    starts, None where it has none."""

    text: str
    root: Tag
    body_ends: int | None

    def source(self, tag: Tag) -> str:
        """The text of `tag`, whole."""
        return self.text[tag.start : tag.end]


def read(text: str) -> Page:
    """The markup of the page `text`."""
    reader = _Reader(text)
    reader.feed(text)
    reader.close()
    return reader.page()


class _Reader(HTMLParser):
    def __init__(self, text: str) -> None:
        super().__init__(convert_charrefs=True)
        self._text = text
        self._lines = [0, *(at + 1 for at, each in enumerate(text) if each == "\n")]
        self._root = Tag("", {}, None, 1, 0, end=len(text))
        self._open = self._root
        self._body_ends: int | None = None

    def page(self) -> Page:
        self._close(self._root, len(self._text))
        return Page(self._text, self._root, self._body_ends)

    # HTMLParser's own names, called as it reads.

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        opened = self._take(tag, attrs)
        if (opened.foreign or tag not in _EMPTY) and opened.depth < _DEEPEST:
            self._open = opened

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._foreign(tag):
            self._take(tag, attrs)
        else:
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        at = self._at()
        if tag == "body":
            self._body_ends = at
        closed = next(
            (each for each in (self._open, *self._open.holders()) if each.name == tag), None
        )
        if closed is None or closed.holder is None:
            return
        self._close(closed, at)
        closed.end = self._text.find(">", at) + 1 or len(self._text)
        self._open = closed.holder

    def handle_data(self, data: str) -> None:
        self._open.held.append(data)

    def unknown_decl(self, data: str) -> None:
        if self._foreign("") and data.startswith("CDATA["):
            self._open.held.append(data.removeprefix("CDATA["))

    def _take(self, tag: str, attrs: list[tuple[str, str | None]]) -> Tag:
        attributes: dict[str, str] = {}
        for name, value in attrs:
            attributes.setdefault(name, value or "")
        start = self._at()
        line = bisect_right(self._lines, start)
        made = Tag(
            tag, attributes, self._open, line, start, self._foreign(tag), self._open.depth + 1
        )
        made.opened = made.end = start + len(self.get_starttag_text() or "")
        self._open.held.append(made)
        return made

    def _close(self, closed: Tag, at: int) -> None:
        """End at `at` each tag still open inside `closed`."""
        each = self._open
        while each is not closed and each.holder is not None:
            each.end = at
            each = each.holder

    def _at(self) -> int:
        """Where the reader stands in the text."""
        line, column = self.getpos()
        return self._lines[line - 1] + column

    def _foreign(self, tag: str) -> bool:
        """Whether a tag named `tag`, opened here, is read by SVG's rules."""
        if tag == "svg":
            return True
        holder = self._open
        return holder.foreign and holder.name not in ("foreignobject", "desc", "title")
