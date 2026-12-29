"""How a product's sketches look (product-development DEC-007 point 6): one style file in the
product's folder, in words, with a reference drawing beside it, neither of them a record. Both are
written as copies of those the capability ships, at the latest with the product's first sketch
request, and the words change only on the person's yes, a section at a time, the file keeping who
and the moment of each above its words. A start of a sketcher keeps the fingerprint of both as it
was given them (DEC-008 point 4), which covers neither who nor when."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib.common import emitting, layout
from _lib.common.reading import ReadError, as_list, as_mapping, load_yaml
from _lib.common.writes import Files, Refused
from _lib.records import fingerprint
from _lib.records.acting import Context
from _lib.records.shaping import shaping_writes

#: What the capability ships: the style in words, and its reference drawing.
DEFAULT_WORDS = Path(__file__).with_name("default-style.md")
DEFAULT_DRAWING = Path(__file__).with_name("default-style.html")

#: What a fingerprint of a style is taken of.
STYLE = "sketch-style"

#: The keys of the block above the words, and what an entry of it changed.
HISTORY = "history"
SECTION = "section"

_FENCE = "---\n"
_HEADING = re.compile(r"^## +(?P<name>.*?) *$", re.MULTILINE)

#: A heading of any level as Markdown reads one: a line of one to six `#`, then a space or nothing.
#: One that begins with a colour, such as `#fafafa`, is none.
_ANY_HEADING = re.compile(r"^ {0,3}#{1,6}(?:[ \t]|$)", re.MULTILINE)


@dataclass(frozen=True)
class Style:
    """How a product's sketches look: its words, its reference drawing, and who wrote or changed the
    words and when, the latest last."""

    words: str
    drawing: str
    history: tuple[Mapping[str, Any], ...] = ()

    def fingerprint(self) -> dict[str, Any]:
        """The fingerprint of the words and the drawing, as a start of a sketcher keeps it."""
        taken = {"words": self.words, "drawing": self.drawing}
        return fingerprint.of_record(STYLE, taken).as_data()

    def section(self, asked: str) -> tuple[str, str]:
        """The heading of the section `asked` names, whatever its case, and the words under it.
        Raises Refused where the style has none of that name."""
        name, start, end = self._place(asked)
        return name, self.words[start:end].strip()

    def with_section(self, asked: str, words: str) -> str:
        """The style's words with those of the section `asked` names replaced whole by `words`."""
        _, start, end = self._place(asked)
        after = self.words[end:]
        return f"{self.words[:start]}\n\n{words}\n" + (f"\n{after}" if after else "")

    def _place(self, asked: str) -> tuple[str, int, int]:
        """The heading of the section `asked` names, and where the words under it start and end."""
        found = list(_HEADING.finditer(self.words))
        for index, each in enumerate(found):
            if each["name"].casefold() == asked.strip().casefold():
                last = index + 1 == len(found)
                end = len(self.words) if last else found[index + 1].start()
                return each["name"], each.end(), end
        names = ", ".join(f"`{each['name']}`" for each in found) or "none"
        raise Refused(f"the style has no section `{asked}`: its sections are {names}")


def ensured(ctx: Context, files: Files, product: str) -> Style:
    """The style of `product`, each of its two files that is missing put into `files` as a copy of
    the one the capability ships, the words with who and the moment."""
    words_rel, drawing_rel = _paths(files, product)
    drawing = _read(files, drawing_rel)
    if drawing is None:
        drawing = DEFAULT_DRAWING.read_text(encoding="utf-8")
        files.put_text(drawing_rel, drawing)
    held = _read(files, words_rel)
    if held is None:
        written = (shaping_writes.stamped(ctx, {}),)
        style = Style(DEFAULT_WORDS.read_text(encoding="utf-8"), drawing, written)
        put_words(files, product, style)
        return style
    history, words = _apart(held, words_rel)
    return Style(words, drawing, history)


def started(files: Files, product: str) -> str | None:
    """What to say of each file of the style of `product` that `files` starts, or None where it
    starts neither."""
    words_rel, drawing_rel = _paths(files, product)
    words, drawing = (
        rel in files.texts and not (files.root / rel).is_file() for rel in (words_rel, drawing_rel)
    )
    if words:
        beside = f", with its reference drawing, `{drawing_rel}`" if drawing else ""
        return f"how its sketches look, as product-development ships it, `{words_rel}`{beside}"
    if drawing:
        return (
            f"the reference drawing of how its sketches look, as product-development ships it, "
            f"`{drawing_rel}`, which was missing"
        )
    return None


def put_words(files: Files, product: str, style: Style) -> None:
    """Put the words of `style` into `files` as the style file of `product`, its history above
    them."""
    above = emitting.text({HISTORY: [dict(each) for each in style.history]})
    files.put_text(_paths(files, product)[0], f"{_FENCE}{above}{_FENCE}\n{style.words}")


def copied(files: Files, product: str, new: str) -> bool:
    """Put into `files` the style of `product`, where it has one, as that of `new`: its two files as
    they stand (DEC-006 point 6). Returns whether it has one."""
    found = {
        to: text
        for of, to in zip(_paths(files, product), _paths(files, new), strict=True)
        if (text := _read(files, of)) is not None
    }
    for rel, text in found.items():
        files.put_text(rel, text)
    return bool(found)


def section_words(given: str) -> str:
    """The words `given` for a section, cleaned of the space around them. Raises Refused for none,
    or for words that hold a heading, which would start another section."""
    words = given.strip()
    if not words:
        raise Refused("`--words` is given with no words: write some")
    if _ANY_HEADING.search(words):
        raise Refused(
            "the words of a section hold no heading, a line beginning with `#` and a space: change "
            "one section at a time"
        )
    return words


def _paths(files: Files, product: str) -> tuple[str, str]:
    location = files.location
    return layout.style_path(location, product), layout.style_drawing_path(location, product)


def _read(files: Files, rel: str) -> str | None:
    """The text of the file `rel` as this write leaves it so far, each line's end read alike, or
    None where none stands. Raises Refused where it cannot be read."""
    if rel in files.texts:
        return files.texts[rel]
    path = files.root / rel
    if not path.is_file():
        return None
    try:
        return path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    except (OSError, UnicodeDecodeError) as exc:
        raise Refused(f"`{rel}` cannot be read: {exc}") from exc


def _apart(text: str, rel: str) -> tuple[tuple[Mapping[str, Any], ...], str]:
    """The history above the words of the style file `rel`, none where it holds no such block, and
    its words. Raises Refused where the block cannot be read."""
    if not text.startswith(_FENCE):
        return (), text
    above, fence, words = text.removeprefix(_FENCE).partition(f"\n{_FENCE}")
    if not fence:
        raise Refused(f"`{rel}` begins with `---`, and no such line ends the block above its words")
    try:
        held = as_mapping(load_yaml(above, rel))
    except ReadError as exc:
        raise Refused(f"the block above the words of `{rel}` cannot be read: {exc}") from exc
    return tuple(as_mapping(each) for each in as_list(held.get(HISTORY))), words.lstrip("\n")
