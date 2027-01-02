"""How `show` and `status`, and the commands that write it, tell where a product's elements come
from and what it leaves out on purpose (product-development DEC-020 point 3; DEC-007 point 4). What
an element takes after is told link by link by `takes_after_lines`, and whether that is all of it is
told here. Words that name a used thing come from what others wrote, so each stands on one line,
with no sign a terminal acts on."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.phrasing import count, line
from _lib.common.plain_text import one_line
from _lib.real_use.origins import left_out, origins
from _lib.real_use.origins.left_out import LeftOut
from _lib.real_use.origins.on_word import OnWord, Reworded
from _lib.real_use.origins.origins import Extent, Kept, Origin
from _lib.real_use.persons_yes import Yes
from _lib.real_use.places import field_place_lines
from _lib.real_use.takes_after.takes_after import Dropped
from _lib.records.elements import elements

#: How each extent reads.
TOLD = {
    Extent.FULL: "takes after a real thing, nothing new named",
    Extent.PARTLY: "takes after a real thing, and partly new",
    Extent.INVENTED: "invented",
    Extent.NOT_SAID: "not said yet",
}

#: How a count of the elements of each extent reads, after its number.
COUNTED = {
    Extent.FULL: "from real things in full",
    Extent.PARTLY: "partly new",
    Extent.INVENTED: "invented",
    Extent.NOT_SAID: "not said yet",
}


# --- what `show` and `status` tell ----------------------------------------------------------------


def of_element(held: Holdings, keeps: Kept, record: Record) -> list[str]:
    """Where the element `record` comes from: how much of it from a real thing, where it is a part
    of the product model, what is new in it, and the names a split kept."""
    numbered = ids.read_numbered(record.data.get("id"))
    element = numbered.number if numbered is not None else 0
    lines: list[str] = []
    if elements.in_the_product_model(record.data):
        origin = origins.of_element(held, record.data, keeps)
        told = _what(origin) if origin.taken_from else ""
        lines.append(f"  origin: {TOLD[origin.extent]}{_whose(origin)}{told}")
    for each in keeps.names:
        if each.element == element:
            lines += [f"    after: {_name(each.name)}{_dropped(each.word)}"]
    for each in keeps.invented:
        if each.element == element:
            lines.append(f"    {_new(each.new)}{_dropped(each.word)}")
            lines += _told(each.word, "      ")
    return lines


def of_used_thing(keeps: Kept, thing_id: str, indent: str) -> list[str]:
    """That the product leaves out the used thing `thing_id` on purpose; nothing where it does
    not."""
    found = [each for each in left_out.standing(keeps.left_out) if each.thing.id == thing_id]
    return [f"{indent}left out of the product on purpose{_because(each)}" for each in found]


def of_file(keeps: Kept) -> list[str]:
    """What the file of links keeps beside its links, what is dropped among it."""
    lines: list[str] = []
    for each in keeps.names:
        named = each.element_id or f"the element {each.element}, not held"
        lines.append(f"  {named} takes after {_name(each.name)}{_dropped(each.word)}")
        lines += _told(each.word, "    ")
    for each in keeps.invented:
        named = each.element_id or f"the element {each.element}, not held"
        lines.append(f"  {named}, {_new(each.new)}{_dropped(each.word)}")
        lines += _told(each.word, "    ")
    for each in keeps.left_out:
        lines.append(f"  left out on purpose: {_thing(each)}{_dropped(each.word)}")
        lines += _told(each.word, "    ")
    return lines


def of_product(held: Holdings, product: str, keeps: Kept, indent: str) -> list[str]:
    """Where each element of the product model of `product` comes from, and each real thing the
    product leaves out on purpose; nothing where it holds no such element and leaves none out."""
    return _product(
        origins.of_product(held, product, keeps), left_out.standing(keeps.left_out), indent, True
    )


def summary(held: Holdings, product: str, keeps: Kept, indent: str) -> list[str]:
    """What `of_product` tells, counted, for `status`, which lists the elements already."""
    return _product(
        origins.of_product(held, product, keeps), left_out.standing(keeps.left_out), indent, False
    )


def _product(
    found: Mapping[str, Origin], out: Collection[LeftOut], indent: str, listed: bool
) -> list[str]:
    lines: list[str] = []
    if found:
        said = (
            f"{number} {COUNTED[extent]}"
            for extent in Extent
            if (number := sum(each.extent is extent for each in found.values()))
        )
        lines.append(f"{indent}where its elements come from: {'; '.join(said)}")
        lines += _by_extent(found, f"{indent}  ") if listed else []
    if out:
        lines.append(f"{indent}left out on purpose: {count(len(out), 'real thing', 'real things')}")
        lines += [f"{indent}  {_thing(each)}" for each in out] if listed else []
    return lines


def _by_extent(found: Mapping[str, Origin], indent: str) -> list[str]:
    """Each element of `found`, by where it comes from, with what it takes after and what is new."""
    return [
        f"{indent}{element_id}  {TOLD[origin.extent]}{_whose(origin)}{_what(origin)}"
        for extent in Extent
        for element_id, origin in found.items()
        if origin.extent is extent
    ]


def _whose(origin: Origin) -> str:
    """Whose origin it is, where it is that of the element's general one."""
    return f", as {origin.taken_from}, which it is a kind of," if origin.taken_from else ""


def _what(origin: Origin) -> str:
    after = ", ".join(one_line(each.name) for each in origin.after)
    new = one_line(origin.new) if origin.new else ""
    said = [*([f"after {after}"] if after else []), *([f"new: {new}"] if new else [])]
    return f"  ({'; '.join(said)})" if said else ""


# --- what the commands ask and say ----------------------------------------------------------------


def then(before: Mapping[str, Origin], after: Mapping[str, Origin]) -> str:
    """Where each element that `after` has come from elsewhere than `before` has it then comes from:
    a sentence for each, as a question says them; nothing where none does. One that only takes after
    fewer or other real things comes from as much of them as it did."""
    return " ".join(
        f"Where `{element_id}` comes from then reads: "
        f"{line(f'{TOLD[each.extent]}{_whose(each)}{_what(each)}').rstrip(',')}."
        for element_id, each in after.items()
        if element_id not in before
        or (before[element_id].extent, before[element_id].taken_from)
        != (each.extent, each.taken_from)
    )


def invented_said(element_id: str, new: str | None) -> str:
    """That an element is invented, or what is new in it, as a question puts it."""
    return f"`{element_id}`, {_new(new)}"


def left_out_said(keeps: Kept, thing_id: str) -> str:
    """The used thing `thing_id`, which the product leaves out by what its file of links `keeps`,
    as a question puts it."""
    found = left_out.standing(keeps.left_out)
    return next((_thing(each) for each in found if each.thing.id == thing_id), thing_id)


def still(keeps: Kept, things: Collection[str]) -> list[str]:
    """A sentence for each of the used `things`, by their ids, that the product leaves out on
    purpose, and goes on naming so once those are set aside."""
    return [
        f"{field_place_lines.called(each.thing)} (`{each.thing.id}`) is still named as left out on "
        f"purpose, until you drop that."
        for each in left_out.standing(keeps.left_out)
        if each.thing.id in things
    ]


def _new(new: str | None) -> str:
    return f"new or different in it: {one_line(new)}" if new else "invented"


def _name(name: str) -> str:
    return f"{one_line(name)}, kept by name since the product was split off"


def _thing(each: LeftOut) -> str:
    aside = field_place_lines.aside(each.set_aside)
    return f"{field_place_lines.called(each.thing)} ({each.thing.id}){aside}{_because(each)}"


def _because(each: LeftOut) -> str:
    return f": {one_line(each.because)}" if each.because else ", no reason given"


def _dropped(word: OnWord) -> str:
    gone = word.dropped
    if gone is None:
        return ""
    return f", dropped because {one_line(gone.why)} ({_signed(gone)})"


def _signed(yes: Yes | Dropped | Reworded) -> str:
    """Who gave a yes, and the moment."""
    return f"{one_line(yes.by)}, {one_line(yes.moment)}"


def _told(word: OnWord, indent: str) -> Iterable[str]:
    """On whose word an entry was written and since when, and each change of its words, the latest
    last."""
    if word.given is not None:
        yield f"{indent}written on the word of: {_signed(word.given)}"
    for each in word.changes:
        yield f"{indent}changed, because {one_line(each.why)} ({_signed(each)})"
        yield f"{indent}  before: {one_line(each.before) if each.before else 'nothing named'}"
