"""What of the person's uses a thing of a product's field, which is what makes a fact of it matter:
they name it; a sketch of how it was shows it (product-development DEC-015 point 1), drawn or asked
for; or an element takes after it (DEC-016 point 1). A thing made of others brings its pieces, after
all that is used itself. What is set aside, dropped, withdrawn or retired uses nothing."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field

from _lib.common.model import Holdings, Record
from _lib.common.plain_text import one_line
from _lib.common.reading import as_text
from _lib.real_use.models import field_models
from _lib.real_use.takes_after import takes_after
from _lib.real_use.takes_after.field_said import Field
from _lib.real_use.takes_after.takes_after import Link
from _lib.sketches import sketches
from _lib.sketches.requests import sketch_requests as requests


@dataclass(frozen=True)
class Use:
    """One use of a thing: how prose says it, and the models it means, by the ids they are read as,
    none for any."""

    said: str
    models: frozenset[str] = frozenset()

    def means(self, models: frozenset[str]) -> bool:
        """Whether it means what is said of `models`, none for what names no model."""
        return not self.models or not models or bool(self.models & models)


@dataclass
class Used:
    """A used thing, by its id, with what uses it; and the id of the thing it is a piece of, where
    only that one is used."""

    thing: str
    uses: list[Use] = field(default_factory=list)
    piece_of: str | None = None

    def means(self, models: frozenset[str]) -> bool:
        return any(each.means(models) for each in self.uses)


def of_product(
    held: Holdings, field_kept: Field, links: Iterable[Link], named: Iterable[str]
) -> dict[str, Used]:
    """The things of the field of a product that something of the person's uses, by their ids, those
    they `named` first, then those a sketch is asked for, then those one shows, then those an
    element takes after, and at last the pieces of all these."""
    found: dict[str, Used] = {}
    uses = (
        *((each, Use("you named it")) for each in named),
        *_shown(held, field_kept),
        *_taken_after(links),
    )
    for thing, use in uses:
        if thing in field_kept.things and field_kept.set_aside(thing) is None:
            found.setdefault(thing, Used(thing)).uses.append(use)
    for whole in tuple(found.values()):
        for piece in field_kept.things[whole.thing][1].pieces:
            stands = piece.id in field_kept.things and field_kept.set_aside(piece.id) is None
            if stands and piece.id not in found:
                found[piece.id] = Used(piece.id, whole.uses, piece_of=whole.thing)
    return found


def _shown(held: Holdings, field_kept: Field) -> Iterator[tuple[str, Use]]:
    """Each thing a sketch of how it was is asked to show, or shows."""
    product = field_kept.product
    for request_id, record in requests.open_ones(held, product).items():
        yield from _real(record, field_kept, f"the sketch asked for in `{request_id}` shows it")
    for sketch_id, sketch in sketches.of_product(held, product).items():
        if sketches.is_set_aside(sketch.data):
            continue
        request = sketches.request_of(held, sketches.latest(sketch.data))
        if request is not None:
            yield from _real(request, field_kept, f"the sketch `{sketch_id}` shows it")


def _real(request: Record, field_kept: Field, said: str) -> Iterator[tuple[str, Use]]:
    if requests.shows(request.data) != requests.HOW_IT_WAS:
        return
    for each in requests.real(request.data):
        thing = as_text(each.get(requests.USED_THING))
        of = field_kept.models.of(each.get(field_models.MODELS))
        if thing is not None:
            yield thing, Use(said, field_kept.read_as(of.models if of is not None else ()))


def _taken_after(links: Iterable[Link]) -> Iterator[tuple[str, Use]]:
    for each in takes_after.standing(links):
        if each.set_aside is None and not each.retired:
            by = one_line(each.element_id or str(each.element))
            yield each.thing.id, Use(f"`{by}` takes after it", each.read_as)
