"""The sentences of prose an agent wrote, such as a report's findings, and those among them that
cite a study, as `[ev:<slug>]`, one that starts by pointing back told with the sentence it points
to. A place that may not end a sentence, as after an abbreviation, ends
none, so two may stay joined and none is cut short."""

from __future__ import annotations

import re
from collections.abc import Collection, Iterator

from _lib.common.plain_text import one_line
from _lib.research import notes

#: Where the prose breaks whatever its signs: an empty line, and the start of a heading or of an
#: item of a list.
_ITEM = r"(?:[-*+]|#{1,6}|\d{1,2}[.)])\s"
_BREAK = re.compile(rf"\n\s*\n|\n(?=\s*{_ITEM})")
_ITEM_SIGN = re.compile(rf"\s*{_ITEM}")

#: A heading, which ends with its line.
_HEADING = re.compile(r"^([ \t]*#{1,6}[ \t].*)$", re.MULTILINE)

#: What may end a sentence: its sign, the quotes and brackets it closes, and the citations after it.
_END = re.compile(rf"[.!?][\"'\u201d\u2019)]*(?:\s*{notes.CITATION.pattern})*\s+")

#: What a sentence may open with before its first letter.
_OPENS = "\"'\u201c\u2018(["

_LAST_WORD = re.compile(r"[^\s(\[\"'\u201c\u2018]+$")
_SHORTENED = frozenset(
    {"approx", "ca", "cf", "dr", "etc", "fig", "figs", "inc", "jr", "ltd", "mr", "mrs", "ms"}
    | {"no", "nos", "prof", "sr", "st", "vol", "vs"}
)

#: How a sentence starts that points back to the one before it, and how one ends that it may point
#: to from the next paragraph or from an item.
_POINTS_BACK = re.compile(rf"[{re.escape(_OPENS)}]*(?:They|Those|These|This|It|He|She|Its|Their)\b")
_WHOLE = re.compile(r"[.!?:][\"'\u201d\u2019)]*$")

#: Citations that stand together, with the brackets around them and the space before.
_TOGETHER = rf"{notes.CITATION.pattern}(?:\s*(?:[,;]\s*)?(?:and\s+)?{notes.CITATION.pattern})*"
_CITED = re.compile(rf"\s*\(\s*{_TOGETHER}\s*\)|\s*{_TOGETHER}")


def split(prose: str) -> list[str]:
    """The sentences of `prose`, each on one line, with its citations."""
    return [each for _, block in _blocks(prose) for each in block]


def citing(prose: str, studies: Collection[str]) -> list[str]:
    """The sentences of `prose` that cite any of `studies`, by their slugs, each once and without
    its citations. One that starts by pointing back, as "They were read together", stands with the
    sentence before it."""
    found: list[str] = []
    told: set[str] = set()
    last = ""
    for before, each in _with_the_one_before(prose):
        words = _CITED.sub("", each).strip()
        cites = not set(notes.CITATION.findall(each)).isdisjoint(studies)
        if not cites or words in told or not any(sign.isalnum() for sign in words):
            continue
        told.add(words)
        before = _CITED.sub("", before).strip() if _POINTS_BACK.match(words) else ""
        if before and before == last:
            found[-1] += f" {words}"
        else:
            found.append(f"{before} {words}".lstrip())
        last = words
    return found


def _with_the_one_before(prose: str) -> Iterator[tuple[str, str]]:
    """Each sentence of `prose`, after the one it may point back to, empty where there is none: the
    one before it in its paragraph or item or, for the first there, the last of a paragraph just
    before. No heading is one, nor an item for what stands outside it."""
    before = ""
    for marked, block in _blocks(prose):
        for each in block:
            yield before, each
            before = each
        if marked or not _WHOLE.search(_CITED.sub("", before).strip()):
            before = ""


def _blocks(prose: str) -> Iterator[tuple[bool, list[str]]]:
    """Each paragraph, heading and item of a list in `prose`, by its sentences, each on one line,
    and whether it is a heading or an item."""
    for block in _BREAK.split(_HEADING.sub(r"\n\1\n", prose)):
        marked = _ITEM_SIGN.match(block)
        text = one_line(block[marked.end() :] if marked else block)
        found: list[str] = []
        start = 0
        for end in _END.finditer(text):
            if _ends(text, end):
                found.append(text[start : end.end()].strip())
                start = end.end()
        found.append(text[start:])
        if found := [each for each in found if each]:
            yield marked is not None, found


def _ends(text: str, end: re.Match[str]) -> bool:
    """Whether a sentence of `text` ends at `end`: the next one opens with no small letter, and the
    word before is no abbreviation and no initial."""
    if text[end.end() :].lstrip(_OPENS)[:1].islower():
        return False
    if not end.group().startswith("."):
        return True
    last = _LAST_WORD.search(text[: end.start()])
    word = last.group().lower() if last else ""
    return not (word in _SHORTENED or "." in word or (len(word) == 1 and word.isalpha()))
