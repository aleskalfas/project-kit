"""What a sketch request says it shows (product-development DEC-015 point 1): how it was, an idea,
or neither, for a request written before anyone was asked. And, of how it was, each real thing: the
element that shows it, the name of the thing, the used thing of a field place it is, where one holds
it, and the models of the field meant. Everything that tells of a request's real things reads them
here: `show`, the sketch explorer and the question that takes the person's yes."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common.plain_text import one_line
from _lib.common.reading import as_text
from _lib.real_use.models import field_models
from _lib.real_use.models.field_models import Of
from _lib.real_use.places.field_places import Around
from _lib.sketches.requests import sketch_requests as requests

#: How prose says what a sketch shows, and that nobody was asked.
SAID = {requests.HOW_IT_WAS: "how it was", requests.AN_IDEA: "an idea"}
NOT_ASKED = "not asked"


@dataclass(frozen=True)
class RealThing:
    """A real thing a sketch shows: the id of the `element` that shows it; its `name`, the person's
    or, for a used thing, the one its field place gives it; the id of that `used_thing`, None for
    one named in words; and the models meant, None where the product has none to ask about."""

    element: str
    name: str
    used_thing: str | None
    of: Of | None

    @property
    def models(self) -> str | None:
        """How prose says, after its name, which models are meant; None where there is nothing to
        ask."""
        if self.of is None:
            return None
        if self.of.models:
            return f"of {', '.join(map(one_line, self.of.names))}"
        return field_models.SAID_NONE if self.of.asked else f"model {field_models.NOT_ASKED}"

    @property
    def said(self) -> str:
        """How a line of prose says it."""
        held = f" (`{self.used_thing}`)" if self.used_thing is not None else ""
        return f"{self.name}{held}{f', {self.models}' if self.models else ''}"


def shown(data: Mapping[str, Any]) -> str:
    """How prose says what the request `data` shows."""
    return SAID.get(requests.shows(data) or "", NOT_ASKED)


def of_request(data: Mapping[str, Any], read_by: Around) -> tuple[RealThing, ...]:
    """The real things the request `data` names, in its order, by what its product keeps of its
    field, `read_by`. A used thing the product does not hold is named by its id."""

    def name(entry: Mapping[str, Any], used_thing: str | None) -> str:
        if used_thing is None:
            return as_text(entry.get(requests.THING)) or ""
        return read_by.things.get(used_thing) or used_thing

    return tuple(
        RealThing(
            element=next(iter(requests.IS_REAL.ids(entry)), ""),
            name=one_line(name(entry, used_thing)),
            used_thing=used_thing,
            of=read_by.models.of(entry.get(field_models.MODELS)),
        )
        for entry in requests.real(data)
        for used_thing in (as_text(entry.get(requests.USED_THING)),)
    )
