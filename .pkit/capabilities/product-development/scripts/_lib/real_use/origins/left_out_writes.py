"""What the commands that say what a product leaves out on purpose write (product-development
DEC-020 point 3): in the product's file of links, a used thing of its field places, with why where
the person gives it, on their yes, with who and the moment; a change and a drop with why."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from _lib.common import ids, layout
from _lib.common.model import Holdings, Record
from _lib.common.writes import Files, Refused
from _lib.real_use.origins import left_out, origin_clash, origins
from _lib.real_use.origins.left_out import BECAUSE, LEFT_OUT
from _lib.real_use.places import field_places, used_thing_named
from _lib.real_use.takes_after import links_file, takes_after
from _lib.records import words
from _lib.records.acting import Context
from _lib.records.elements import element_writes, elements
from _lib.records.shaping import shaping, shaping_writes

#: What the person says in words: why the product leaves it out.
WORDS = words.Words(
    layout.TAKES_AFTER,
    {
        BECAUSE: words.Field(
            "why it is left out",
            "Why the product leaves it out, in your words, such as `Nothing burns in ours` of an "
            "old lamp's wick.",
            optional=True,
        ),
    },
)


def new(
    ctx: Context, files: Files, held: Holdings, product: str, thing_id: str, because: str | None
) -> Record:
    """Put into `files` that `product` leaves out the used thing `thing_id`, `because` of what the
    person said, None where they gave no reason; the file of links as it then stands. Raises
    Refused for a used thing no field place of the product holds, or that is set aside, one left
    out already, and one an element of the product takes after."""
    places = field_places.of_product(files.root, held, product)
    _, thing = used_thing_named.in_use(places, product, thing_id, "what is left out")
    keeps = origins.kept(files.root, held, product)
    if any(each.thing.id == thing.id for each in left_out.standing(keeps.left_out)):
        raise Refused(
            f"`{thing.id}` is left out already: change why, `pkit product left-out change`"
        )
    model = {
        number: str(record.data["id"])
        for number, record in elements.by_number(held, product).items()
        if elements.in_the_product_model(record.data)
    }
    origin_clash.leaving_out(keeps, model, thing.id)
    entry = {
        left_out.USED_THING: thing.id,
        **({BECAUSE: because} if because is not None else {}),
        shaping.STATES: [shaping_writes.stamped(ctx, {shaping.STATE: takes_after.ACTIVE})],
    }
    file = links_file.of(held, product)
    return file.put(files, LEFT_OUT, len(file.entries(LEFT_OUT)), entry)


def changed(
    ctx: Context, files: Files, held: Holdings, thing_id: str, because: str | None, why: str
) -> Record | None:
    """The file of links with `because` as why the used thing `thing_id` is left out, None for no
    reason, put into `files`; None where it says that already. Raises Refused where its product
    does not leave it out."""
    product, index = _index(files, held, thing_id)
    file = links_file.of(held, product)
    entry = file.entries(LEFT_OUT)[index]
    after = element_writes.changed(ctx, entry, {BECAUSE: because}, why)
    return file.put(files, LEFT_OUT, index, after) if after != entry else None


def dropped(ctx: Context, files: Files, held: Holdings, thing_id: str, why: str) -> Record:
    """The file of links with the used thing `thing_id` left out no longer, put into `files`.
    Raises Refused where its product does not leave it out."""
    product, index = _index(files, held, thing_id)
    file = links_file.of(held, product)
    state: Mapping[str, Any] = {shaping.STATE: takes_after.DROPPED, shaping.WHY: why}
    entry = shaping_writes.with_entry(ctx, file.entries(LEFT_OUT)[index], shaping.STATES, state)
    return file.put(files, LEFT_OUT, index, entry)


def product_of(thing_id: str) -> str:
    """The product whose field places hold the used thing `thing_id`, by its id. Raises Refused for
    what is no used thing's id."""
    used = ids.read_used_thing(thing_id)
    if used is None:
        raise Refused(
            f"`{thing_id}` is no used thing's id, such as `cafe--fp-001-baristas-side--ut-001`"
        )
    return used.product


def _index(files: Files, held: Holdings, thing_id: str) -> tuple[str, int]:
    """The product the used thing `thing_id` is of, and where its being left out stands."""
    product = product_of(thing_id)
    said: Sequence[left_out.LeftOut] = origins.kept(files.root, held, product).left_out
    for index, each in enumerate(said):
        if each.thing.id == thing_id and each.word.dropped is None:
            return product, index
    raise Refused(f"the product `{product}` does not leave out `{thing_id}`")
