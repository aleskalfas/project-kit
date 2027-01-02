"""A passage with what was quoted of it marked in its own words, as a page shows it to the person:
a quote alone may end before the words that carry what was said, and several quotes of one passage
repeat each other. A long passage is told by the sentences around its quotes, and the rest of it is
there to open."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from itertools import pairwise

from _lib.common.plain_text import one_line
from _lib.research import sentences
from _lib.research.facts import fact_findings, fact_passages
from _lib.research.facts.fact_findings import Quote
from _lib.research.facts.fact_passages import Passage

#: How many words a passage may have and still be told whole at once, and how few left out of a
#: longer one are not worth a press.
_SHORT = 60
_FEW = 15

#: How many sentences are told on either side of one that is quoted.
_AROUND = 1


@dataclass(frozen=True)
class Piece:
    """A run of a passage's words: whether it was `quoted`, and whether it stands `near` what was,
    so that it is told at once."""

    words: str
    quoted: bool = False
    near: bool = True


@dataclass(frozen=True)
class Quoted:
    """A passage as the quotes of it are shown: its words in `pieces`, which together are all of
    them; the `title` of its page, empty where that has none; the address it is from; and the
    model it is of, None where none is named. Where the passage no longer holds a quote, that alone
    stands, and is not `as_kept`."""

    pieces: tuple[Piece, ...]
    title: str
    source: str
    model: str | None
    as_kept: bool = True


def of(quotes: Iterable[Quote], passages: Mapping[str, Passage]) -> tuple[Quoted, ...]:
    """Each passage `quotes` are from, by the `passages` research keeps, in the order they are first
    quoted. Two of one page with the same words are one."""
    found: dict[tuple[str, str, bool], list[tuple[Quote, str]]] = {}
    for each in quotes:
        kept = [passages[slug] for slug in each.passages if slug in passages]
        holding = next((one for one in kept if one.quoted(each.quote)), None)
        shown = holding or next(iter(kept), None)
        words = holding.words if holding is not None else each.quote
        title = shown.title if shown is not None else ""
        found.setdefault((each.source, words, holding is not None), []).append((each, title))
    return tuple(
        Quoted(
            pieces=pieces(words, [each.quote for each, _ in alike])
            if as_kept
            else (Piece(words, quoted=True),),
            title=next((title for _, title in alike if title), ""),
            source=source,
            model=fact_findings.models_of(each.model for each, _ in alike),
            as_kept=as_kept,
        )
        for (source, words, as_kept), alike in found.items()
    )


def pieces(words: str, quotes: Iterable[str]) -> tuple[Piece, ...]:
    """The `words` of a passage in pieces, by those of `quotes` that stand in them. All of it is
    near where none does. An empty one marks nothing."""
    given = filter(one_line, quotes)
    marked = _joined(filter(None, (fact_passages.place_of(words, each) for each in given)))
    near = _near(words, marked)
    edges = sorted({0, len(words), *(edge for span in (*marked, *near) for edge in span)})
    return tuple(
        Piece(words[start:end], _within(start, marked), _within(start, near))
        for start, end in pairwise(edges)
    )


def _joined(spans: Iterable[tuple[int, int]]) -> list[tuple[int, int]]:
    """`spans` in their order, those that meet as one."""
    found: list[tuple[int, int]] = []
    for start, end in sorted(spans):
        if found and start <= found[-1][1]:
            found[-1] = (found[-1][0], max(found[-1][1], end))
        else:
            found.append((start, end))
    return found


def _within(at: int, spans: Iterable[tuple[int, int]]) -> bool:
    return any(start <= at < end for start, end in spans)


def _near(words: str, marked: Sequence[tuple[int, int]]) -> list[tuple[int, int]]:
    """Where the sentences around what is `marked` stand in `words`; all of it where it is short,
    where nothing is marked, or where hardly more is left."""
    whole = [(0, len(words))]
    if not marked or fact_passages.words_in(words) <= _SHORT:
        return whole
    every = list(_sentences(words))
    told = {
        beside
        for at, (start, end) in enumerate(every)
        if any(start < last and first < end for first, last in marked)
        for beside in range(at - _AROUND, at + _AROUND + 1)
    }
    near = _joined(span for at, span in enumerate(every) if at in told)
    told_words = sum(fact_passages.words_in(words[start:end]) for start, end in near)
    return near if fact_passages.words_in(words) - told_words >= _FEW else whole


def _sentences(words: str) -> Iterator[tuple[int, int]]:
    """Where each sentence of `words` stands, with the space after it."""
    starts: list[int] = []
    after = 0
    for each in sentences.split(words):
        start = words.find(each, after)
        if start < 0:
            continue
        after = start + len(each)
        starts.append(start)
    yield from pairwise([0, *starts[1:], len(words)])


def quoted_sentences(whole: Sequence[Piece]) -> tuple[tuple[Piece, ...], ...]:
    """The sentences of the passage whose words are `whole` that hold a quote, in pieces, those
    that follow each other as one run: a quote may end before the words that carry the line."""
    words = "".join(each.words for each in whole)
    marked = _spans(whole)
    runs = _joined(
        (start, end)
        for start, end in _sentences(words)
        if any(start < last and first < end for first, last in marked)
    )
    return tuple(
        tuple(
            Piece(words[max(start, first) : min(end, last)], each.quoted)
            for each, (first, last) in _placed(whole)
            if start < last and first < end
        )
        for start, end in runs
    )


def _spans(whole: Sequence[Piece]) -> list[tuple[int, int]]:
    return [span for each, span in _placed(whole) if each.quoted]


def _placed(whole: Sequence[Piece]) -> Iterator[tuple[Piece, tuple[int, int]]]:
    """Each piece with where it stands in the passage."""
    at = 0
    for each in whole:
        yield each, (at, at + len(each.words))
        at += len(each.words)
