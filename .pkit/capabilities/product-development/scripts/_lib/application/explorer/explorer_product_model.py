"""The product model as the sketch explorer shows it, as plain values (product-development DEC-020
points 3 and 6; DEC-021 points 3 and 5): of each element its words, with whose each is, what it acts
on and what acts on it, where it comes from, and what it is a kind of, with its parts as they stand
in it; and what the product leaves out on purpose. All of it comes from `acts_on`, `taken_over` and
`origins`, which `show` tells the same from, and here it is only turned round: what acts on an
element, and what stands for it or leaves it out elsewhere, are the other ends of theirs."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from typing import Any

from _lib.common.model import Holdings, Record
from _lib.common.plain_text import one_line
from _lib.common.reading import as_text
from _lib.real_use.origins import left_out, origins
from _lib.real_use.origins.origins import Kept, Origin
from _lib.real_use.places import field_place_lines
from _lib.records.elements import acts_on, elements, kind_of, taken_over
from _lib.records.elements.taken_over import Part, Said, Whole

_NOT_SAID = Said(None)


def by_element(held: Holdings, product: str, keeps: Kept) -> dict[str, dict[str, Any]]:
    """What the product model says of each element of `product`, by its id. Whatever is taken over
    has the element it is taken from under `from`, None where it is the element's own. `keeps` is
    what the product's file of links keeps."""
    records = elements.of_product(held, product)
    wholes = taken_over.of_product(held, product)
    come_from = origins.of_product(held, product, keeps)
    acts = {each: _acts(held, whole) for each, whole in wholes.items()}
    instead_of = {each: _replaced(held, record) for each, record in records.items()}
    replaces = {
        each: [replaced]
        for each, replaced in instead_of.items()
        if replaced is not None and not elements.is_retired(records[each].data)
    }
    acted_on, replaced_by = _acted_on(acts), _naming(replaces)
    left_out_by = _naming({each: whole.leaves_out for each, whole in wholes.items()})
    return {
        element_id: {
            **_worded("purpose", whole.words.get(elements.PURPOSE, _NOT_SAID)),
            **_worded("how_it_works", whole.words.get(elements.HOW_IT_WORKS, _NOT_SAID)),
            "acts_on": acts[element_id],
            "acted_on_by": acted_on[element_id],
            "origin": _origin(come_from.get(element_id)),
            "kind_of": next(iter(whole.kind_of), None),
            "kinds": list(whole.kinds),
            "parts": _parts(whole.parts, set(), own=True, top=True) if whole.kind_of else None,
            "leaves_out": list(whole.leaves_out),
            "in_place_of": instead_of[element_id],
            "replaced_by": replaced_by[element_id],
            "left_out_by": left_out_by[element_id],
            "not_built": kind_of.is_not_built(records[element_id].data),
        }
        for element_id, whole in wholes.items()
    }


def left_out_on_purpose(keeps: Kept) -> list[dict[str, Any]]:
    """Each real thing the product leaves out on purpose, by what its file of links `keeps`, with
    why, None where the person gave no reason."""
    return [
        {
            "thing": field_place_lines.called(each.thing),
            "used_thing": each.thing.id,
            "because": one_line(each.because) if each.because else None,
            "set_aside": each.set_aside is not None,
        }
        for each in left_out.standing(keeps.left_out)
    ]


def _worded(key: str, said: Said) -> dict[str, Any]:
    return {key: as_text(said.value), f"{key}_from": said.taken_from}


# --- what acts on what ----------------------------------------------------------------------------


def _acts(held: Holdings, whole: Whole) -> list[dict[str, Any]]:
    said = whole.words.get(acts_on.ACTS_ON, _NOT_SAID)
    return [
        {"element": each.element, "how": each.how, "from": said.taken_from}
        for each in acts_on.of(held, {acts_on.ACTS_ON: said.value})
    ]


def _acted_on(acts: Mapping[str, Iterable[Mapping[str, Any]]]) -> Mapping[str, list[Any]]:
    """What acts on each element, by what each of them `acts` on, in id order."""
    found: dict[str, list[Any]] = defaultdict(list)
    for element_id, each_act in acts.items():
        for act in each_act:
            found[act["element"]].append({**act, "element": element_id})
    return found


# --- where an element comes from ------------------------------------------------------------------


def _origin(origin: Origin | None) -> dict[str, Any] | None:
    """Where an element comes from; None for one that is no part of the product model. What to take
    from each real thing stands with the links themselves (`explorer_taken_after`)."""
    if origin is None:
        return None
    return {
        "extent": origin.extent.value,
        "after": [
            {
                "thing": one_line(each.name),
                "set_aside": each.set_aside,
                "by_name": each.thing_id is None,
            }
            for each in origin.after
        ],
        "new": one_line(origin.new) if origin.new else None,
        "from": origin.taken_from,
    }


# --- what is a kind of what -----------------------------------------------------------------------


def _parts(parts: Iterable[Part], told: set[int], *, own: bool, top: bool) -> list[dict[str, Any]]:
    return [_part(each, told, own=own, top=top) for each in parts]


def _part(part: Part, told: set[int], *, own: bool, top: bool) -> dict[str, Any]:
    """A part of a kind, with how it stands there: taken over `from` a general element,
    `in_place_of` a general part, or `added`; none of these for a retired one, and for one that
    stands as what holds it does. `own` says that the kind takes over nothing that holds it, and
    `top` that no other part does hold it. The parts of one told before, by what was `told`, are
    only counted, as `not_repeated`."""
    own = own and part.taken_from is None
    differs = own and not elements.is_retired(part.record.data)
    replaced = part.in_place_of if differs else None
    repeated = taken_over.told_before(part.parts, told)
    return {
        "id": part.element,
        "from": part.taken_from,
        "in_place_of": replaced,
        "added": differs and top and replaced is None,
        "parts": [] if repeated else _parts(part.parts, told, own=own, top=False),
        "not_repeated": len(part.parts) if repeated else 0,
    }


def _replaced(held: Holdings, record: Record) -> str | None:
    """The general part the element `record` says it stands in place of, by its present id."""
    named = next(iter(kind_of.REPLACED.ids(record.data)), None)
    found = held.element(named) if named is not None else None
    return str(found.data["id"]) if found is not None else named


def _naming(named: Mapping[str, Iterable[str]]) -> Mapping[str, list[str]]:
    """The elements that name each other one, by those each of them has `named`."""
    found: dict[str, list[str]] = defaultdict(list)
    for element_id, others in named.items():
        for each in others:
            found[each].append(element_id)
    return found
