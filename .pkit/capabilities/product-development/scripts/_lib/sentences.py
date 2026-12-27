"""The sentences of prose an agent wrote, such as a report's findings, and those among them that
cite a study, as `[ev:<slug>]`. A place that may not end a sentence, as after an abbreviation, ends
none, so two may stay joined and none is cut short."""

from __future__ import annotations

import re
from collections.abc import Collection

from _lib import notes
from _lib.plain_text import one_line

#: Where the prose breaks whatever its signs: an empty line, and the start of a heading or of an
#: item of a list.
_ITEM = r"(?:[-*+]|#{1,6}|\d{1,2}[.)])\s"
_BREAK = re.compile(rf"\n\s*\n|\n(?=\s*{_ITEM})")
_ITEM_SIGN = re.compile(rf"\s*{_ITEM}")

#: What may end a sentence: its sign, the quotes and brackets it closes, and the citations after it.
_END = re.compile(rf"[.!?][\"'\u201d\u2019)]*(?:\s*{notes.CITATION.pattern})*\s+")

#: What a sentence may open with before its first letter.
_OPENS = "\"'\u201c\u2018(["

_LAST_WORD = re.compile(r"[^\s(\[\"'\u201c\u2018]+$")
_SHORTENED = frozenset(
    {"approx", "ca", "cf", "dr", "etc", "fig", "figs", "inc", "jr", "ltd", "mr", "mrs", "ms"}
    | {"no", "nos", "prof", "sr", "st", "vol", "vs"}
)

#: Citations that stand together, with the brackets around them and the space before.
_TOGETHER = rf"{notes.CITATION.pattern}(?:\s*(?:[,;]\s*)?(?:and\s+)?{notes.CITATION.pattern})*"
_CITED = re.compile(rf"\s*\(\s*{_TOGETHER}\s*\)|\s*{_TOGETHER}")


def split(prose: str) -> list[str]:
    """The sentences of `prose`, each on one line, with its citations."""
    found: list[str] = []
    for block in _BREAK.split(prose):
        text = one_line(_ITEM_SIGN.sub("", block, count=1) if _ITEM_SIGN.match(block) else block)
        start = 0
        for end in _END.finditer(text):
            if _ends(text, end):
                found.append(text[start : end.end()].strip())
                start = end.end()
        found.append(text[start:])
    return [each for each in found if each]


def citing(prose: str, studies: Collection[str]) -> list[str]:
    """The sentences of `prose` that cite any of `studies`, by their slugs, each once and without
    its citations."""
    found = (
        _CITED.sub("", each).strip()
        for each in split(prose)
        if not set(notes.CITATION.findall(each)).isdisjoint(studies)
    )
    return list(dict.fromkeys(each for each in found if any(sign.isalnum() for sign in each)))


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
