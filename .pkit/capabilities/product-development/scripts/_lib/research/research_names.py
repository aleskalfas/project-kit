"""The short name a person knows an exploration or a report by (product-development DEC-010 point
10): the last part of its id, its words as its own sentence writes them, so
`cafe--ex-002-faema-e61-pumps`, whose field is "How the pumps of the Faema E61 were worked", is
"Faema E61 pumps". No file holds it."""

from __future__ import annotations

import re

from _lib.common import ids, written_words
from _lib.common.plain_text import capital

#: What an id keeps of a word: its letters and digits, a hyphen wherever another sign stood.
_NOT_KEPT = re.compile(r"[^a-z0-9]+")


def of(record_id: str, sentence: str) -> str:
    """The short name of the exploration or the report `record_id`, whose words are those of
    `sentence` where it has them, and the id's own where it lacks them."""
    report = ids.read_report(record_id)
    slug = report.slug if report is not None else ids.slug_of(record_id)
    left = tuple((slug or record_id).split("-"))
    written = _written(sentence)
    named: list[str] = []
    while left:
        # One written word may be several of the id's, as `e-bike` is.
        many = next((end for end in range(len(left), 1, -1) if left[:end] in written), 1)
        named.append(written.get(left[:many], left[0]))
        left = left[many:]
    return capital(" ".join(named))


def _written(sentence: str) -> dict[tuple[str, ...], str]:
    """Each word of `sentence` by what an id would keep of it. The first word has a capital letter
    by its place, so one written the same further on goes before it."""
    words = written_words.of(sentence)
    found: dict[tuple[str, ...], str] = {}
    for word in (*words[1:], *words[:1]):
        for form in (word, written_words.without_possessive(word)):
            kept = _NOT_KEPT.sub(" ", written_words.alike(form)).split()
            found.setdefault(tuple(kept), form)
    return found
