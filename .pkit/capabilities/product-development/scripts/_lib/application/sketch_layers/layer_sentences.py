"""The sentences that the evidence of a sketch of how something real was tells of, each with what it
is of (product-development DEC-018 points 3 to 5). They are those its sketcher was given: an
element's words as the sketch's start kept them, and the rest as its request holds it. Where the
start kept no words of an element, or a behaviour note was set aside since, the review that judged
the words still holds them. So nothing that was found goes once an element is retired or moved: what
the product's tree says now is not asked."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any

from _lib.application.sketch_layers import layer_statements
from _lib.application.sketch_layers.layer_passages import Passages
from _lib.application.sketch_layers.layer_statements import (
    AtPlace,
    AtPlaces,
    Levels,
    Placed,
    Stands,
)
from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.places import field_places
from _lib.records import kinds
from _lib.records.elements import element_values
from _lib.research import sentences
from _lib.research.facts import fact_reviews
from _lib.research.facts.fact_verdicts import Claim
from _lib.sketches import sketch_versions, sketches
from _lib.sketches.real_words import real_word_file
from _lib.sketches.real_words.real_word_file import Kept, KeptOf
from _lib.sketches.requests import sketch_element_words, sketch_real_things
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.requests.sketch_element_words import ElementWords, Said
from _lib.sketches.reviews import sketch_proposal
from _lib.sketches.reviews.sketch_reviews import Review

#: The words each element had when the sketch was drawn, by its number.
DrawnFrom = Mapping[int, ElementWords]


def unasked(drawn_from: DrawnFrom) -> list[Placed]:
    """Each sentence of `drawn_from`, not checked, for a sketch of which nobody asked what is
    real."""
    claims = [
        Claim(0, place, words, True) for each in drawn_from.values() for place, words in each.placed
    ]
    return layer_statements.of(claims, None, Passages(), {}, {})


def of_sketch(
    root: Path,
    held: Holdings,
    product: str,
    sketch: Mapping[str, Any],
    request: Mapping[str, Any],
    drawn_from: DrawnFrom,
    review: Review | None,
    passages: Passages,
) -> list[Placed]:
    """What is said of `sketch`, one of `product`, and of its real things, drawn for `request` with
    the words `drawn_from`, as `review` judged it, by the `passages` research keeps."""
    read_by = field_places.around(root, held, product)
    proposal = sketch_proposal.of(held, product, request, read_by, drawn_from)
    if proposal is None:
        return []
    # The review tells a thing by the name it had, which the request's file kept.
    kept = real_word_file.of_request(held, request)
    real = {
        number: {each.name, *({kept[number].name} if number in kept else ())}
        for each in sketch_real_things.of_request(request, read_by)
        if each.element
        for number in (element_values.number(each.element),)
    }
    claims = [*proposal.claims, *_judged_alone(proposal.claims, drawn_from, review)]
    notes = _notes(held, sketch, request)
    placed = layer_statements.of(
        claims, review, passages, notes, real, _levels(drawn_from), _at_places(kept)
    )
    return [(Stands(of.elements & real.keys(), of.frame), said) for of, said in placed]


def _judged_alone(
    given: Iterable[Claim], drawn_from: DrawnFrom, review: Review | None
) -> Iterable[Claim]:
    """Each claim `review` judged that stands where none of those `given` does; but not one of the
    words of an element whose own, as it was drawn, `drawn_from` holds."""
    if review is None:
        return
    places = {one_line(each.place) for each in given}
    kept = {number for number, words in drawn_from.items() if words.said}
    for entry in map(as_mapping, as_list(review.data.get(fact_reviews.CLAIMS))):
        place = one_line(as_text(entry.get(fact_reviews.PLACE)) or "")
        words = as_text(entry.get(fact_reviews.WORDS)) or ""
        of = layer_statements.stands(place, {})
        if words and place not in places and not of.elements & kept:
            yield Claim(0, place, words, True)


def _notes(
    held: Holdings, sketch: Mapping[str, Any], request: Mapping[str, Any]
) -> dict[int, frozenset[int]]:
    """The elements each behaviour note the sketch was drawn from involves, by the note's number,
    those set aside since among them."""
    every = [note for _, note in sketch_versions.notes(held, sketches.versions(sketch))]
    return {
        number: frozenset(map(element_values.number, kinds.INVOLVES.ids(each)))
        for each in (*every, *requests.notes(request))
        if isinstance(number := each.get(requests.NUMBER), int)
    }


def _levels(drawn_from: DrawnFrom) -> Levels:
    """What is open of each sentence of `drawn_from` that is of a more general level, by its place
    and its words."""
    return {
        at: each.known
        for words in drawn_from.values()
        for each in words.said
        if each.level
        for at in _sentences(words, each)
    }


def _at_places(kept: Mapping[int, KeptOf]) -> AtPlaces:
    """How each line `kept` beside the request was had at its field place as the person let it
    through, by the place and the words of each sentence of it."""
    found: dict[tuple[str, str], list[AtPlace]] = {}
    for number, of in kept.items():
        for line in of.lines:
            words = sketch_element_words.of_lines(number, [line])
            for each in words.said:
                for at in _sentences(words, each):
                    found.setdefault(at, []).append(_at_place(line))
    return found


def _at_place(line: Kept) -> AtPlace:
    if line.contested:
        return AtPlace.CONTESTED
    return AtPlace.ALSO_CONTESTED if line.also_contested else AtPlace.STANDS


def _sentences(words: ElementWords, said: Said) -> Iterator[tuple[str, str]]:
    """Each sentence `said` in `words`, by its place among those of a request."""
    for sentence in sentences.split(one_line(said.words)):
        yield words.place(said), one_line(sentence)
