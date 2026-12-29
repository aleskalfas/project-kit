"""What a used thing keeps beside its parts, as the page of a product's field places writes it
(DEC-014 point 3): the trade's names for it and what each model called it, with their sources; what
it was made of; and how its pieces worked together, marked as the guide's words, with what they draw
on that was written anew since."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, text
from _lib.pages.blocks import statement_markup
from _lib.real_use.models.field_comparison import WrittenSince
from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import field_places
from _lib.real_use.places.field_places import OtherName, UsedThing

_GUIDES = "In the guide's words, which cite no source and say only what the statements here say."


def names(thing: UsedThing) -> str:
    """The other names for the thing, beside its plain one, with whose each is; where they are from
    is folded away."""
    if not thing.other_names:
        return ""
    said = "; ".join(f"<bdi>{line(each.name)}</bdi> ({_whose(each)})" for each in thing.other_names)
    whence = "".join(
        f'<p dir="auto"><b>{line(each.name)}</b></p>' + statement_markup.passages(each.sources)
        for each in thing.other_names
    )
    return (
        f'<div class="places-also"><p>Also called: {said}</p>'
        f"{page_base.fold('Where these names are from', whence)}</div>"
    )


def steps(told: Iterable[str]) -> str:
    """What was done step by step, each with its number."""
    lines = "".join(f'<li class="places-step">{each}</li>' for each in told)
    return f'<ol class="places-steps">{lines}</ol>'


def made_of(pieces: Sequence[Mention], names: Mapping[str, str]) -> str:
    """What a thing was made of, each piece leading to its card, in the order they worked. `names`
    holds the name of each used thing on the page, by its id."""
    said = "".join(
        f"<li>{page_base.way(f'#{each.id}', line(names[each.id]))}</li>"
        if each.id in names
        else f'<li dir="auto">{line(each.name or each.id)}, {_gone(each)}</li>'
        for each in pieces
    )
    return f'<ol class="places-made-of">{said}</ol>'


def together(thing: UsedThing, since: Sequence[WrittenSince]) -> str:
    """How the pieces of the thing worked together, and what of it was written anew `since`."""
    if not thing.worked_together:
        return statement_markup.mark(field_places.NOT_WRITTEN)
    told = steps(f'<p dir="auto">{line(each)}</p>' for each in thing.worked_together)
    return f'<div class="places-together">{told}{page_base.note(_GUIDES)}{_anew(since)}</div>'


def _whose(name: OtherName) -> str:
    if name.of is None:
        return "the trade's word"
    models = "; ".join(f"<bdi>{line(each)}</bdi>" for each in name.of.names)
    return models or text(name.of.missing)


def _gone(piece: Mention) -> str:
    return "set aside" if piece.name is not None else "which the product does not hold"


def _anew(since: Sequence[WrittenSince]) -> str:
    """That what the explanation draws on was written anew since."""
    if not since:
        return ""
    what = "; ".join(
        f"{', '.join(field_places.SAID[key] for key in each.parts)}, of "
        f"<bdi>{line(each.of.name or each.of.id)}</bdi>"
        for each in since
    )
    return page_base.notice(
        f"Written anew since this was explained, so it may no longer hold: {what}.", page_base.WARN
    )
