"""Settles, before the person's yes, what a request for a sketch of how something was brings of each
real thing in it (product-development DEC-020 point 5; DEC-021 point 4). What comes by itself needs
no naming, and the guide names beside it what answers the sketch's question. The person may drop any
line, which is kept and told. Where sources disagree, both sides come. A sketch drawn again brings
what the request before it did, as the research model then stands, and keeps dropped what was. Where
that model says neither what a thing was for nor anything of how it was, the request is refused with
what is missing, which is written there first."""

from __future__ import annotations

import argparse
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_text
from _lib.common.writes import Refused
from _lib.real_use.models import field_models
from _lib.real_use.places import field_places
from _lib.real_use.takes_after import field_said, takes_after_offers
from _lib.real_use.takes_after.field_said import Field
from _lib.records.elements import element_values
from _lib.sketches.real_words import real_word, real_word_file, real_word_lines, real_word_offers
from _lib.sketches.real_words.real_word import Line, OfElement
from _lib.sketches.real_words.real_word_file import Kept, KeptOf
from _lib.sketches.real_words.real_word_lines import ALSO_FLAG, WITHOUT_FLAG
from _lib.sketches.real_words.real_word_offers import Research
from _lib.sketches.requests import sketch_requests as requests


def flags(parser: argparse.ArgumentParser, *, again: bool = False) -> None:
    """Add the flags that name lines beside those that come by themselves, and lines to drop; for a
    sketch drawn `again`, on top of what the request before it brought."""
    same = " It brings what the request before this one did, as it now stands." if again else ""
    parser.add_argument(
        ALSO_FLAG,
        action="append",
        nargs="+",
        default=[],
        metavar=("ELEMENT", "LINE"),
        help="For a real element, each line on its real thing that answers the sketch's question, "
        "beside what comes by itself: what the thing was for, how it was worked, and what it acted "
        "on where both are drawn. The question lists those that may be named, such as "
        f"`went-wrong-3fa1c2`. Give it once for each element.{same}",
    )
    parser.add_argument(
        WITHOUT_FLAG,
        action="append",
        nargs="+",
        default=[],
        metavar=("ELEMENT", "LINE"),
        help="For a real element, each line on its real thing that you drop, by its name. The "
        "sketch keeps that you did. Give it once for each element.",
    )


@dataclass(frozen=True)
class _Given:
    """What was given for one real element: the lines to bring too, and those to drop."""

    also: tuple[str, ...] = ()
    without: tuple[str, ...] = ()


def settled(
    root: Path,
    held: Holdings,
    product: str,
    content: Mapping[str, Any],
    args: argparse.Namespace,
    before: Record | None = None,
) -> tuple[OfElement, ...]:
    """What the request `content` of `product` brings of each real thing it shows, by what `args`
    gives and, for a sketch drawn again, by what the request `before` it brought. Raises Refused for
    an element given that is not real there, a line its thing does not offer, and a thing of which
    the research model says too little."""
    real = requests.real(content)
    numbers = [_number(entry) for entry in real]
    given = {
        number: _Given(also=also, without=without)
        for number, also, without in _by_element(args, numbers)
    }
    if not real:
        return ()
    research = real_word_offers.of_product(root, held, product)
    drawn = {str(entry.get(requests.USED_THING)) for entry in real}
    earlier = real_word_file.of_request(held, before.data if before is not None else None)
    return tuple(
        _of_element(research, entry, number, drawn, given.get(number, _Given()), earlier)
        for entry, number in zip(real, numbers, strict=True)
    )


def _by_element(
    args: argparse.Namespace, numbers: Collection[int]
) -> Iterable[tuple[int, tuple[str, ...], tuple[str, ...]]]:
    """Each element's number with the lines `args` gives to each of the two flags for it."""
    found: dict[int, dict[str, list[str]]] = {}
    for flag, given in ((ALSO_FLAG, args.real_also), (WITHOUT_FLAG, args.real_without)):
        for element_id, *names in given:
            read = ids.read_numbered(element_id)
            if read is None or read.number not in numbers:
                raise Refused(
                    f"`{flag}` names `{element_id}`, which the sketch does not show as a real "
                    f"thing: leave it out"
                )
            if not names:
                raise Refused(f"`{flag}` names `{element_id}` and no line: say which, after it")
            found.setdefault(read.number, {}).setdefault(flag, []).extend(names)
    for number, by_flag in found.items():
        also, without = (tuple(by_flag.get(each, ())) for each in (ALSO_FLAG, WITHOUT_FLAG))
        if both := set(also) & set(without):
            raise Refused(
                f"`{min(both)}` is given to `{ALSO_FLAG}` and to `{WITHOUT_FLAG}`: do one"
            )
        yield number, also, without


def _number(entry: Mapping[str, Any]) -> int:
    return element_values.number(requests.IS_REAL.ids(entry)[0])


def _of_element(
    research: Research,
    entry: Mapping[str, Any],
    number: int,
    drawn: Collection[str],
    given: _Given,
    earlier: Mapping[int, KeptOf],
) -> OfElement:
    element_id = requests.IS_REAL.ids(entry)[0]
    thing_id = as_text(entry.get(requests.USED_THING)) or ""
    meant = research.field.models.of(entry.get(field_models.MODELS))
    offers = research.of(thing_id, meant)
    for flag, names in ((ALSO_FLAG, given.also), (WITHOUT_FLAG, given.without)):
        for name in names:
            if offers.named(name) is None:
                raise Refused(real_word_lines.not_offered(element_id, flag, name, offers))
    was = earlier.get(number)
    if was is not None and was.thing != thing_id:
        was = None
    kept = _names(was.lines, research.field) if was is not None else {}
    gone = _names(was.dropped, research.field) if was is not None else {}
    dropped = {*given.without, *(gone.keys() - set(given.also))}
    again = {each.name for each in offers.lines if each.name in kept and _still_drawn(each, drawn)}
    wanted = {*(each.name for each in offers.by_itself(drawn)), *given.also, *again} - dropped
    wanted |= _other_sides(offers.lines, wanted)
    brings = OfElement(
        number=number,
        element_id=element_id,
        of=meant,
        offers=offers,
        lines=_in_order(each for each in offers.lines if each.name in wanted - dropped),
        dropped=_in_order(each for each in offers.lines if each.name in dropped),
        no_longer=tuple(says for name, says in kept.items() if offers.named(name) is None),
    )
    if all(each.part in field_places.NAMING_PARTS for each in brings.lines):
        raise Refused(real_word_lines.too_little(brings))
    return brings


def _names(lines: Sequence[Kept], field: Field) -> dict[str, str]:
    """The name each of `lines`, which a request brought, now goes by, with the words it had."""
    return {name_of(each, field): each.says for each in lines}


def name_of(kept: Kept, field: Field) -> str:
    """The name of the line `kept` beside a request, as the field would now offer it."""
    return takes_after_offers.name_of(
        field.mention(kept.thing), kept.part, field_said.shown(kept.said(field))
    )


def _still_drawn(line: Line, drawn: Collection[str]) -> bool:
    """Whether the `line` acts on nothing, or on one of the used things `drawn`: what a thing acted
    on comes again only where both still are."""
    return not line.on or not line.on.isdisjoint(drawn)


def _other_sides(lines: Sequence[Line], wanted: Collection[str]) -> set[str]:
    """The names of those of `lines` that other sources say where one `wanted` is disagreed with, in
    the same part of the same thing."""
    disputed = {(each.thing.id, each.part) for each in lines if _disputed(each, wanted)}
    return {
        each.name for each in lines if each.disagrees and (each.thing.id, each.part) in disputed
    }


def _disputed(line: Line, wanted: Collection[str]) -> bool:
    return line.disagrees and line.name in wanted


def _in_order(lines: Iterable[Line]) -> tuple[Line, ...]:
    return tuple(sorted(lines, key=lambda each: real_word.PARTS.index(each.part)))
