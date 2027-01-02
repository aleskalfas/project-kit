"""The words of a passage research quoted, as each page that shows one writes them: what was quoted
marked, by a line under it beside its colour, and of a long one the sentences around that, with one
press for the rest. Nothing of it needs a script, and on paper it stands whole. Its look is
`passage_markup.css`."""

from __future__ import annotations

from collections.abc import Sequence
from html import escape

from _lib.research.facts import fact_quoted
from _lib.research.facts.fact_quoted import Piece


def of(pieces: Sequence[Piece]) -> str:
    """The passage whose words are `pieces`."""
    words = f'<blockquote class="passage-markup-words" dir="auto">{_run(pieces)}</blockquote>'
    if all(each.near for each in pieces):
        return words
    return (
        f'<div class="passage-markup-long">{words}<details class="passage-markup-more">'
        '<summary class="passage-markup-says"><span class="passage-markup-all">Show the whole '
        'passage</span><span class="passage-markup-less">Show less of it</span></summary>'
        "</details></div>"
    )


def quoted_alone(pieces: Sequence[Piece]) -> str:
    """The sentences that were quoted of the passage whose words are `pieces`, without the rest."""
    runs = fact_quoted.quoted_sentences(pieces)
    words = " … ".join("".join(map(_near, run)).strip() for run in runs)
    return f'<blockquote class="passage-markup-words" dir="auto">{words}</blockquote>'


def _run(pieces: Sequence[Piece]) -> str:
    return "".join(_near(each) if each.near else _rest(each) for each in pieces)


def _near(piece: Piece) -> str:
    words = escape(piece.words)
    return f'<mark class="passage-markup-quoted">{words}</mark>' if piece.quoted else words


def _rest(piece: Piece) -> str:
    """Words that stand there once the person opens them, and until then a sign that some do."""
    return (
        '<span class="passage-markup-gap">… </span>'
        f'<span class="passage-markup-rest">{escape(piece.words)}</span>'
    )
