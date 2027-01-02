"""What the commands that say which elements are a kind of another write (product-development
DEC-021 point 3), on the person's yes, several at once in the files of several elements: in a
kind's, the more general element and the parts of it left out; in a part's, the general part it
stands in place of; and in any, that it is not built by itself. Each file's history keeps what stood
before, with why, who and the moment. A write that would have an element go back to itself, or say
of a part what changes nothing, is refused by what the check would find of it (`kind_of_checks`)."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.writes import Files, Refused
from _lib.records import recording
from _lib.records.acting import Context
from _lib.records.elements import element_writes, elements, kind_of, kind_of_checks
from _lib.records.elements.kind_of import (
    GENERAL,
    IN_PLACE_OF,
    KIND_OF,
    LEAVES_OUT,
    LEFT,
    NOT_BUILT,
    REPLACED,
)
from _lib.records.recording import Acted
from _lib.records.references import Refs

#: The flags that give each, as the commands take them.
FLAGS = {key: f"--{key}" for key in kind_of.KEYS}

#: What an element may be said to be of one other alone, as a refusal of a second says it.
_OF_ONE = {KIND_OF: "is a kind of one other", IN_PLACE_OF: "stands in place of one other"}
ANY_FLAG = ", ".join(f"`{each}`" for each in FLAGS.values())


def add_flags(parser: argparse.ArgumentParser, *, by: str) -> None:
    """Add the flags that say which elements are a kind of another and what differs in each, one
    of them given `by` its id, or by its name in the call."""
    pairs = (
        (
            KIND_OF,
            ("ELEMENT", "GENERAL"),
            f"An element, by {by}, and the more general one it is a kind of",
        ),
        (
            IN_PLACE_OF,
            ("PART", "GENERAL-PART"),
            f"A part of a kind, by {by}, and the part of the general element it stands in place of",
        ),
        (
            LEAVES_OUT,
            ("ELEMENT", "GENERAL-PART"),
            f"A kind, by {by}, and a part of the general element it does not have",
        ),
    )
    for key, metavar, asks in pairs:
        parser.add_argument(
            FLAGS[key],
            action="append",
            nargs=2,
            default=[],
            metavar=metavar,
            help=f"{asks}; give it once for each.",
        )
    parser.add_argument(
        FLAGS[NOT_BUILT],
        action="append",
        default=[],
        metavar="ELEMENT",
        help=f"An element there only for its kinds to take over, by {by}; give it once for each.",
    )


@dataclass(frozen=True)
class Given:
    """What a command says of kinds, each element by its id, or by its name where the same command
    writes it: of an element, the general one it is a `kind_of`; of a part, the general part it
    stands `in_place_of`; of an element, the general parts it `leaves_out`; and each element that is
    `not_built` by itself."""

    kind_of: Mapping[str, str] = field(default_factory=dict)
    in_place_of: Mapping[str, str] = field(default_factory=dict)
    leaves_out: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    not_built: tuple[str, ...] = ()

    @property
    def named(self) -> tuple[str, ...]:
        """Each element it says something of, once."""
        every = (*self.kind_of, *self.in_place_of, *self.leaves_out, *self.not_built)
        return tuple(dict.fromkeys(every))


def given(args: argparse.Namespace) -> Given:
    """What `args` gives by the flags of `add_flags`. Raises Refused for an element given two
    general ones, or standing in place of two."""
    return Given(
        _once(KIND_OF, args.kind_of),
        _once(IN_PLACE_OF, args.in_place_of),
        left(args.leaves_out),
        tuple(dict.fromkeys(args.not_built_by_itself)),
    )


def left(pairs: Iterable[Sequence[str]]) -> dict[str, tuple[str, ...]]:
    """The parts each element of `pairs` is given with, each once."""
    found: dict[str, list[str]] = {}
    for element, other in pairs:
        found.setdefault(element, []).append(other)
    return {element: tuple(dict.fromkeys(others)) for element, others in found.items()}


def put(
    ctx: Context, files: Files, held: Holdings, product: str, said: Given, why: str
) -> tuple[str, ...]:
    """Put into `files` what `said` says of elements `product` holds, and return each thing it says,
    as a question puts it. Raises Refused for one it does not hold, or retired, for what an element
    says already, or is given twice, by whichever of its names, and as the module says."""
    said = _by_present_ids(said, lambda each: _in_use(held, product, each))
    edit = _Edit(held, product)
    for element, general in said.kind_of.items():
        element_id, data = edit.of(element)
        if stands := GENERAL.ids(data):
            raise Refused(
                f"`{element_id}` is a kind of `{stands[0]}` already, and an element is a kind of "
                f"one other: change which, `pkit product element kind-of change`"
            )
        edit.put(element_id, _tokens(GENERAL, [general]))
        edit.told.append(f"`{element_id}` is a kind of `{general}`")
    for part, replaced in said.in_place_of.items():
        element_id, data = edit.of(part)
        if stands := REPLACED.ids(data):
            raise Refused(f"`{element_id}` stands in place of `{stands[0]}` already: drop that")
        edit.put(element_id, _tokens(REPLACED, [replaced]))
        edit.told.append(f"`{element_id}` stands in place of `{replaced}`")
    for element, left in said.leaves_out.items():
        element_id, data = edit.of(element)
        before, present = _left(held, data), left
        if again := [each for each in present if each in before]:
            raise Refused(f"`{element_id}` leaves out `{again[0]}` already")
        edit.put(element_id, _tokens(LEFT, [*before, *present]))
        edit.told.append(f"`{element_id}` leaves out {_listed(present)}")
    for element in said.not_built:
        element_id, data = edit.of(element)
        if kind_of.is_not_built(data):
            raise Refused(f"`{element_id}` is marked as not built by itself already")
        edit.put(element_id, {NOT_BUILT: True})
        edit.told.append(f"`{element_id}` is not built by itself")
    return edit.written(ctx, files, why)


def reworked(ctx: Context, acted: Acted, general: str, why: str) -> tuple[str, ...]:
    """Put into the write that the element `acted` is a kind of `general` in place of the one it
    was. Raises Refused where it is a kind of nothing, and as `put` does."""
    held, product = acted.held, acted.product
    edit = _Edit(held, product)
    element_id, data = edit.of(acted.id)
    stands = GENERAL.ids(data)
    if not stands:
        raise Refused(
            f"`{element_id}` is a kind of nothing yet: `pkit product element kind-of new`"
        )
    other = _in_use(held, product, general)
    edit.put(element_id, _tokens(GENERAL, [other]))
    edit.told.append(f"`{element_id}` is a kind of `{other}`, where it was one of `{stands[0]}`")
    return edit.written(ctx, acted.files, why)


@dataclass(frozen=True)
class Gone:
    """What a command says is so no longer: each element that is a `kind_of` another, each part that
    stands `in_place_of` one, the parts an element `leaves_out`, and each `not_built` by itself."""

    kind_of: tuple[str, ...] = ()
    in_place_of: tuple[str, ...] = ()
    leaves_out: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    not_built: tuple[str, ...] = ()


def dropped(
    ctx: Context, files: Files, held: Holdings, product: str, gone: Gone, why: str
) -> tuple[str, ...]:
    """Put into `files` that what `gone` names is so no longer, and return each, as a question puts
    it. Raises Refused where it was not so, for an element that would be left with nothing said of
    what it is for, and as the module says."""
    edit = _Edit(held, product)

    def present_id(element: str) -> str:
        return edit.of(element, retired=True)[0]

    for element in _each(present_id, gone.kind_of):
        element_id, data = edit.of(element, retired=True)
        stands = GENERAL.ids(data)
        if not stands:
            raise Refused(f"`{element_id}` is a kind of nothing")
        if not data.get(elements.PURPOSE):
            raise Refused(
                f"`{element_id}` says nothing of its own of what it is for, and takes that over "
                f"from `{stands[0]}`: write it first, `pkit product element change {element_id} "
                f"--purpose`"
            )
        edit.put(element_id, {KIND_OF: None})
        edit.told.append(f"`{element_id}` is no longer a kind of `{stands[0]}`")
    for part in _each(present_id, gone.in_place_of):
        element_id, data = edit.of(part, retired=True)
        stands = REPLACED.ids(data)
        if not stands:
            raise Refused(f"`{element_id}` stands in place of nothing")
        edit.put(element_id, {IN_PLACE_OF: None})
        edit.told.append(f"`{element_id}` no longer stands in place of `{stands[0]}`")
    leaves_out = _left_by_present_ids(gone.leaves_out, present_id, lambda each: _id(held, each))
    for element, present in leaves_out.items():
        element_id, data = edit.of(element, retired=True)
        before = _left(held, data)
        if none := [each for each in present if each not in before]:
            raise Refused(f"`{element_id}` does not leave out `{none[0]}`")
        kept = [each for each in before if each not in present]
        edit.put(element_id, _tokens(LEFT, kept))
        edit.told.append(f"`{element_id}` no longer leaves out {_listed(present)}")
    for element in _each(present_id, gone.not_built):
        element_id, data = edit.of(element, retired=True)
        if not kind_of.is_not_built(data):
            raise Refused(f"`{element_id}` is not marked as not built by itself")
        edit.put(element_id, {NOT_BUILT: None})
        edit.told.append(f"`{element_id}` is built by itself too")
    return edit.written(ctx, files, why)


def started(
    held: Holdings, product: str, said: Given, new: Mapping[str, str]
) -> dict[str, dict[str, Any]]:
    """What each new element of one call says of kinds, by its name, as its file starts with it,
    each other a new one, by its name, or one `product` holds, by its id; `new` gives the ids of the
    new ones. Raises Refused for an element that is none of the call, and for another neither holds
    or that is retired."""
    for element in said.named:
        if element not in new:
            raise Refused(
                f"`{element}` is no element of this call: what one the product holds is a kind of "
                f"is written by `pkit product element kind-of new`, with why"
            )

    def naming(refs: Refs, others: Iterable[str]) -> dict[str, Any]:
        found: list[str] = []
        for other in others:
            if other not in new and ids.is_name(other):
                raise Refused(f"`--{refs.flag}` names `{other}`, which no call names")
            found.append(new[other] if other in new else _in_use(held, product, other))
        return refs.content({ids.ELEMENT_NAMESPACE: list(dict.fromkeys(found))})

    fields: dict[str, dict[str, Any]] = {element: {} for element in said.named}
    for element, general in said.kind_of.items():
        fields[element] |= naming(GENERAL, [general])
    for part, replaced in said.in_place_of.items():
        fields[part] |= naming(REPLACED, [replaced])
    for element, left in said.leaves_out.items():
        fields[element] |= naming(LEFT, left)
    for element in said.not_built:
        fields[element][NOT_BUILT] = True
    return fields


def holds(before: Holdings, after: Holdings, product: str) -> None:
    """Refuse a write that leaves `product` as `after`, where the check would find of its kinds what
    it does not find `before`."""
    found = {each.message for each in kind_of_checks.of_product(before, product)}
    for each in kind_of_checks.of_product(after, product):
        if each.message not in found:
            raise Refused(f"nothing was written, since then {each.message}")


@dataclass
class _Edit:
    """The fields several entries of one call change in the elements of `product`, by their ids, and
    what each entry says."""

    held: Holdings
    product: str
    fields: dict[str, dict[str, Any]] = field(default_factory=dict)
    told: list[str] = field(default_factory=list)

    def of(self, element: str, *, retired: bool = False) -> tuple[str, Mapping[str, Any]]:
        """The present id of `element` and what its file holds. Raises Refused where the product
        does not hold it, and, save where `retired` ones may be changed, for a retired one."""
        record = _held(self.held, self.product, element, retired=retired)
        return str(record.data["id"]), record.data

    def put(self, element_id: str, fields: Mapping[str, Any]) -> None:
        self.fields.setdefault(element_id, {}).update(fields)

    def written(self, ctx: Context, files: Files, why: str) -> tuple[str, ...]:
        after = self.held
        for element_id, fields in self.fields.items():
            record = recording.found(self.held, element_id, [ids.ELEMENT_NAMESPACE]).record
            data = element_writes.changed(ctx, record.data, fields, why)
            files.put(record.rel, data)
            after = after.with_record(ids.ELEMENT_NAMESPACE, Record(record.rel, data))
        holds(self.held, after, self.product)
        return tuple(self.told)


def _by_present_ids(said: Given, present: Callable[[str], str]) -> Given:
    """`said`, each element in it by its `present` id, so that one given by two of its names is one.
    Raises Refused for one that is then given two general ones, or stands in place of two."""
    return Given(
        _once(KIND_OF, ((present(each), present(of)) for each, of in said.kind_of.items())),
        _once(IN_PLACE_OF, ((present(each), present(of)) for each, of in said.in_place_of.items())),
        _left_by_present_ids(said.leaves_out, present, present),
        _each(present, said.not_built),
    )


def _left_by_present_ids(
    leaves_out: Mapping[str, tuple[str, ...]],
    present: Callable[[str], str],
    part: Callable[[str], str],
) -> dict[str, tuple[str, ...]]:
    """What each element leaves out, both by their present ids, which `present` gives of an element
    and `part` of what it leaves out."""
    return left((present(each), part(of)) for each, parts in leaves_out.items() for of in parts)


def _each(present: Callable[[str], str], elements_given: Iterable[str]) -> tuple[str, ...]:
    """Each of `elements_given` once, by its `present` id."""
    return tuple(dict.fromkeys(map(present, elements_given)))


def _once(key: str, pairs: Iterable[Sequence[str]]) -> dict[str, str]:
    found: dict[str, str] = {}
    for element, other in pairs:
        if element in found:
            raise Refused(f"`{FLAGS[key]}` is given twice for `{element}`, which {_OF_ONE[key]}")
        found[element] = other
    return found


def _held(held: Holdings, product: str, element: str, *, retired: bool = False) -> Record:
    if not retired:
        return element_writes.in_use(held, product, element)
    recording.referenced(held, product, GENERAL, [element])
    return recording.found(held, element, [ids.ELEMENT_NAMESPACE]).record


def _in_use(held: Holdings, product: str, element: str) -> str:
    """The present id of `element`. Raises Refused for one `product` does not hold, or retired."""
    return str(element_writes.in_use(held, product, element).data["id"])


def _id(held: Holdings, element: str) -> str:
    """The present id of `element`, or `element` where the location holds none."""
    record = held.element(element)
    return str(record.data["id"]) if record is not None else element


def _tokens(refs: Refs, element_ids: Iterable[str]) -> dict[str, Any]:
    """The elements `element_ids`, as `refs` has a file keep them, None under its key for none."""
    return {refs.flag: refs.content({ids.ELEMENT_NAMESPACE: element_ids}).get(refs.flag)}


def _left(held: Holdings, data: Mapping[str, Any]) -> list[str]:
    return [_id(held, each) for each in LEFT.ids(data)]


def _listed(element_ids: Iterable[str]) -> str:
    return ", ".join(f"`{each}`" for each in element_ids)
