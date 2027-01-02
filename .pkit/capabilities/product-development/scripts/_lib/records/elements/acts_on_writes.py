"""What the commands that say what acts on what write (product-development DEC-020 point 3): in the
file of the element that acts, each other element with how, in a word or two, on the person's yes.
Its history keeps what stood before each change, with why, who and the moment. Several may be said
on one yes, in the files of several elements. What an element says itself of what it acts on stands
instead of what it would take over from a more general one (DEC-021 point 3), so the first it says
and the last it drops change that too, and both are told."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.phrasing import line
from _lib.common.reading import as_list, as_mapping
from _lib.common.writes import Files, Refused
from _lib.records import recording
from _lib.records.acting import Context
from _lib.records.elements import acts_on, element_writes, taken_over
from _lib.records.elements.acts_on import ACTS_ON, HOW, OTHER
from _lib.records.recording import Acted


@dataclass(frozen=True)
class Pair:
    """That one element acts on another, as a command gives it: each by its id, or by its name
    where the same command writes it, and how."""

    element: str
    other: str
    how: str

    @property
    def told(self) -> str:
        """The pair as a question, and the answer after it, say it."""
        return f"`{self.element}` {self.how} `{self.other}`"


@dataclass(frozen=True)
class Written:
    """What a call wrote: each pair, by present ids, and each thing that an element took over from a
    more general one before it, and does no longer, as a question says it."""

    pairs: tuple[Pair, ...]
    no_longer: tuple[str, ...]


def pairs(given: Iterable[Sequence[str]]) -> tuple[Pair, ...]:
    """Each of `given`, an element, the other and how. Raises Refused as `short` does."""
    return tuple(Pair(element, other, short(how)) for element, other, how in given)


def short(how: str) -> str:
    """`how`, on one line. Raises Refused for no words, and for more than a word or two."""
    said = line(how)
    if not said:
        raise Refused("say how one acts on the other, in a word or two, such as `brightens`")
    if len(said) > acts_on.LONGEST:
        raise Refused(
            f"`{said}` is more than a word or two, such as `brightens`: how it does so belongs to "
            f"how the element works"
        )
    return said


def put(
    ctx: Context, files: Files, held: Holdings, product: str, given: Iterable[Pair], why: str
) -> Written:
    """Put into `files` that each element `given` names acts on the other. Raises Refused for an
    element `product` does not hold, one retired, one that would act on itself, and a pair that is
    written already, or given twice."""
    records: dict[str, Record] = {}
    written: list[Pair] = []
    added: dict[str, list[dict[str, Any]]] = {}
    for each in given:
        record = element_writes.in_use(held, product, each.element)
        element_id = str(record.data["id"])
        records[element_id] = record
        new = added.setdefault(element_id, [])
        entry = _entry(held, product, element_id, each, [*_entries(record.data), *new])
        new.append(entry)
        written.append(Pair(element_id, _other_of(entry), each.how))
    for element_id, new in added.items():
        record = records[element_id]
        fields = {ACTS_ON: [*_entries(record.data), *new]}
        files.put(record.rel, element_writes.changed(ctx, record.data, fields, why))
    no_longer = (_no_longer(held, element_id, records[element_id].data) for element_id in added)
    return Written(tuple(written), tuple(each for each in no_longer if each))


def started(
    held: Holdings, product: str, given: Iterable[Pair], new: Mapping[str, str]
) -> dict[str, dict[str, Any]]:
    """What each new element of one call acts on, by its name, as its file starts with it, each
    other a new one, by its name, or one `product` holds, by its id; `new` gives the ids of the new
    ones. Raises Refused as `put` does, and for a pair whose first is no new element."""
    found: dict[str, list[dict[str, Any]]] = {}
    for each in given:
        if each.element not in new:
            raise Refused(
                f"`{each.element}` is no element of this call: what one the product holds acts on "
                f"is written by `pkit product element acts-on new`, with why"
            )
        entries = found.setdefault(each.element, [])
        if each.other in new:
            pair = Pair(each.element, new[each.other], each.how)
            _once(new[each.element], pair, entries)
            entries.append({**OTHER.content({ids.ELEMENT_NAMESPACE: [pair.other]}), HOW: pair.how})
        elif ids.is_name(each.other):
            raise Refused(f"`{each.element}` is to act on `{each.other}`, which no call names")
        else:
            entries.append(_entry(held, product, new[each.element], each, entries))
    return {name: {ACTS_ON: entries} for name, entries in found.items()}


def reworded(ctx: Context, acted: Acted, other: str, how: str, why: str) -> dict[str, Any]:
    """The element `acted` with `how` in place of how it acts on the element `other`. Raises
    Refused where it acts on no such element."""
    at = _index(acted, other)
    entries = _entries(acted.record.data)
    entries[at] = {**entries[at], HOW: how}
    return element_writes.changed(ctx, acted.record.data, {ACTS_ON: entries}, why)


def dropped(ctx: Context, acted: Acted, other: str, why: str) -> dict[str, Any]:
    """The element `acted`, acting on the element `other` no longer. Raises Refused where it acts
    on no such element."""
    at = _index(acted, other)
    entries = _entries(acted.record.data)
    del entries[at]
    return element_writes.changed(ctx, acted.record.data, {ACTS_ON: entries or None}, why)


def again(acted: Acted, after: Mapping[str, Any]) -> str:
    """What the element `acted`, as `after` has it, takes over again of what its general one acts
    on, as a question says it; nothing where it still says its own, or there is none."""
    general = _taken_over(acted.held, after)
    return f"`{acted.id}` then acts on others as {general}" if general else ""


def _no_longer(held: Holdings, element_id: str, before: Mapping[str, Any]) -> str:
    """What the element `element_id`, as `before` has it, takes over of what its general one acts
    on, and no longer does once it says its own."""
    general = _taken_over(held, before)
    return f"`{element_id}` no longer acts on others as {general}" if general else ""


def _taken_over(held: Holdings, data: Mapping[str, Any]) -> str:
    """Whose acts the element `data` takes over, and which; nothing where it takes over none."""
    said = taken_over.words(held, data).get(ACTS_ON)
    if said is None or said.taken_from is None:
        return ""
    acts = (f"{each.how} `{each.element}`" for each in acts_on.of(held, {ACTS_ON: said.value}))
    return f"`{said.taken_from}` does: {'; '.join(acts)}"


def _entry(
    held: Holdings,
    product: str,
    element_id: str,
    pair: Pair,
    stand: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    """The pair as the file of `element_id`, which holds those that `stand`, keeps it."""
    other = str(element_writes.in_use(held, product, pair.other).data["id"])
    _once(element_id, Pair(element_id, other, pair.how), stand)
    return {**recording.referenced(held, product, OTHER, [other]), HOW: pair.how}


def _once(element_id: str, pair: Pair, stand: Iterable[Mapping[str, Any]]) -> None:
    """Refuse an element that would act on itself, or twice on one other."""
    other = ids.read_numbered(pair.other)
    if other == ids.read_numbered(element_id):
        raise Refused(f"`{element_id}` cannot act on itself: say that in how it works")
    if any(ids.read_numbered(_other_of(each)) == other for each in stand):
        raise Refused(
            f"`{element_id}` acts on `{pair.other}` already: change how, `pkit product element "
            f"acts-on change`"
        )


def _index(acted: Acted, other: str) -> int:
    wanted = ids.read_numbered(other)
    for index, each in enumerate(_entries(acted.record.data)):
        if wanted is not None and ids.read_numbered(_other_of(each)) == wanted:
            return index
    said = taken_over.words(acted.held, acted.record.data).get(ACTS_ON)
    acts = acts_on.of(acted.held, {ACTS_ON: said.value}) if said is not None else ()
    if said is not None and any(ids.read_numbered(each.element) == wanted for each in acts):
        raise Refused(
            f"the element `{acted.id}` does not say itself that it acts on `{other}`: it takes "
            f"that over from `{said.taken_from}`, so change or drop it there, or say what "
            f"`{acted.id}` acts on itself, `pkit product element acts-on new`, which then stands "
            f"instead"
        )
    raise Refused(f"the element `{acted.id}` does not act on `{other}`")


def _entries(data: Mapping[str, Any]) -> list[dict[str, Any]]:
    return [dict(as_mapping(each)) for each in as_list(data.get(ACTS_ON))]


def _other_of(entry: Mapping[str, Any]) -> str:
    return next(iter(OTHER.ids(entry)), "")
