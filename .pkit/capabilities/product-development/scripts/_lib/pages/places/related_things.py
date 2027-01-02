"""What stands between a used thing and the others, on its card on the page of a product's field
places (DEC-020 points 1, 2 and 6): its pieces, each leading to its card, and opened one into
another where they have pieces of their own; what it is a piece of; and what acted on it, and what
it showed the effect of, each by the thing that is said at, which opens the passages."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from _lib.common.phrasing import count
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line
from _lib.pages.blocks import statement_markup
from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import field_places
from _lib.real_use.places.acts import Act
from _lib.real_use.places.thing_relations import Nested, Relations

_PIECE_OF = "What it was a piece of"
_ACTED_ON_BY = "What acted on it"
_SHOWED_EFFECT_OF = "What it showed the effect of"


def at_cards(relations: Mapping[str, Relations]) -> dict[str, str]:
    """The facts on the card of each used thing, by its id, empty for one that stands alone."""
    return {thing_id: _facts(each) for thing_id, each in relations.items()}


def _facts(of: Relations) -> str:
    made_of = line(field_places.SAID[field_places.PIECES])
    return "".join(
        [
            *([page_base.fact(made_of, _pieces(of.pieces))] if of.pieces else []),
            *([page_base.fact(_PIECE_OF, _ways(of.piece_of))] if of.piece_of else []),
            *_acts(_ACTED_ON_BY, of.acted_on_by),
            *_acts(_SHOWED_EFFECT_OF, of.showed_effect_of),
        ]
    )


def _pieces(pieces: Iterable[Nested]) -> str:
    """The pieces, in the order they worked, each with its own folded away under it."""
    return f'<ol class="places-made-of">{"".join(map(_piece, pieces))}</ol>'


def _piece(piece: Nested) -> str:
    if not piece.stands:
        gone = "set aside" if piece.named.name is not None else "which the product does not hold"
        return f'<li dir="auto">{line(piece.named.name or piece.named.id)}, {gone}</li>'
    own = ""
    if piece.pieces:
        own = page_base.fold(_made_of(len(piece.pieces)), _pieces(piece.pieces), quiet=True)
    elif piece.not_repeated:
        own = f", {_made_of(piece.not_repeated).lower()}, listed on its own card"
    return f"<li>{_way(piece.named)}{own}</li>"


def _made_of(many: int) -> str:
    return f"Made of {count(many, 'thing', 'things')}"


def _acts(what: str, done: Iterable[Act]) -> list[str]:
    entries = [
        statement_markup.named_entry(_way(each.by), each.statement, each.sure, each.judged)
        for each in done
    ]
    return [page_base.fact(what, statement_markup.listed(entries))] if entries else []


def _ways(things: Iterable[Mention]) -> str:
    return page_base.listed(map(_way, things), page_base.CLOSE)


def _way(thing: Mention) -> str:
    return page_base.way(f"#{thing.id}", line(thing.name or thing.id))
