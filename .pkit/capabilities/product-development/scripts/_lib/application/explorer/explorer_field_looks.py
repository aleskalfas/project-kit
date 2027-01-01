"""Why what an element takes after needs a look, as the sketch explorer shows it, as plain values
(product-development DEC-016 point 4): for each link an entry a reason, either a part of a thing,
with each statement the field made of it and makes now, or what of it is contested since, or what
was set aside and what takes its place. Which reasons there are is `takes_after_looks`' to work out,
and how a terminal words them `takes_after_look_lines`'."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from _lib.common.plain_text import one_line
from _lib.real_use.models import field_models
from _lib.real_use.models.field_models import Of
from _lib.real_use.places import field_place_lines, field_places
from _lib.real_use.takes_after import takes_after_looks
from _lib.real_use.takes_after.field_said import Field, Said
from _lib.real_use.takes_after.takes_after import Link
from _lib.real_use.takes_after.takes_after_looks import Reason
from _lib.records import look


def by_link(links: Iterable[Link], field: Field) -> dict[str, list[dict[str, Any]]]:
    """Why each of `links` that needs a look needs one, by the link's name."""
    asked = ((each.name, takes_after_looks.reasons(each, field)) for each in links)
    return {name: [_shown(each, field) for each in reasons] for name, reasons in asked if reasons}


def _shown(reason: Reason, field: Field) -> dict[str, Any]:
    """What the reason is about, by its name and its id, and why, as `look` names it; then what of
    it was set `aside`, None where nothing was, and else its `part`, what the field said of that
    `before` and says `now`, what is contested since being all it then says, and whether it is a
    piece of the thing `no_longer`."""
    return {
        "name": field_place_lines.called(reason.about),
        "id": reason.about.id,
        "why": reason.why,
        "aside": _aside(reason, field),
        "part": field_places.SAID.get(reason.part or "", reason.part),
        "before": [_statement(each) for each in reason.before],
        "now": [_statement(each) for each in reason.now],
        "no_longer": reason.no_longer,
    }


def _aside(reason: Reason, field: Field) -> dict[str, Any] | None:
    """The person's why, the name of what takes its place `instead`, None where nothing does, and,
    of a place, the thing in it that the link keeps, `held`."""
    aside = reason.aside
    if aside is None:
        return None
    of = reason.of
    # A model asks for a look only where nothing takes its place, whatever a circle by hand says.
    instead = aside.replaced_by if reason.why != look.MODEL_SET_ASIDE else None
    return {
        "because": one_line(aside.why),
        "instead": _name(instead, field) if instead else None,
        "held": field_place_lines.called(of) if of and of.id != reason.about.id else None,
    }


def _name(thing_or_place: str, field: Field) -> str:
    """The name of a used thing or a field place, by its id, or the id where neither is held."""
    names = {each.id: one_line(each.name) for each in field.places}
    return names.get(thing_or_place) or field_place_lines.called(field.mention(thing_or_place))


def _statement(said: Said) -> dict[str, Any]:
    """A statement's words, and what stands `beside` them: what it holds for, whose it is and, of
    what the field says now, how sure it is."""
    holds_for = f"holds for: {one_line(said.holds_for)}" if said.holds_for else None
    sure = said.sure.told if said.sure is not None else None
    beside = [each for each in (holds_for, _whose(said.of), sure) if each]
    return {"words": one_line(said.words), "beside": beside}


def _whose(of: Of | None) -> str | None:
    """Which models a statement is of, or that none is said or nobody was asked; None where the
    product has none to ask about."""
    if of is None:
        return None
    if of.models:
        return f"of {'; '.join(map(one_line, of.names))}"
    return field_models.SAID_NONE if of.asked else f"model {field_models.NOT_ASKED}"
