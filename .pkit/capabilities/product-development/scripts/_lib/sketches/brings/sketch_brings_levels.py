"""Which statements of a more general level than the models a link names may be brought for it with
no question (product-development DEC-016 point 2; DEC-021 point 4): what the thing was for, and any
other the person picks, save where those models say their own there, name a piece of their own, or
had none. Every other statement of another model still comes only for a question they leave open."""

from __future__ import annotations

from dataclasses import replace

from _lib.real_use.takes_after.takes_after_offers import Offers
from _lib.sketches.real_words.real_word_offers import Research


def told(offers: Offers, research: Research) -> Offers:
    """`offers`, each statement of a more general level that may be brought with what that level
    leaves open, as `research` tells it."""
    link = offers.link
    if not link.models or all(each.meant for each in offers.statements):
        return offers
    of = research.field.models.of([each.id for each in link.models])
    known = {each.name: each.known for each in research.of(link.thing.id, of).lines if each.level}
    return replace(
        offers,
        statements=tuple(
            each if each.meant else replace(each, known=known.get(each.name, ""))
            for each in offers.statements
        ),
    )
