"""Settles, before the person's yes, what a request for a sketch of how something was brings of each
real thing in it (product-development DEC-020 point 5; DEC-021 point 4). What comes by itself needs
no naming, and the guide names beside it what answers the sketch's question. The person may drop any
line, which is kept and told. Where sources disagree, both sides come. A sketch drawn again brings
what the request before it did of that which still stands as it was given, says why the rest does
not come, and keeps dropped what was, where it is still offered as it was. Where that model says
neither what a thing was for nor anything of how it was, the request is refused with what is
missing, which is written there first."""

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
from _lib.real_use.models.field_models import Of
from _lib.real_use.places import field_places
from _lib.records.elements import element_values
from _lib.sketches.real_words import (
    real_word,
    real_word_file,
    real_word_lines,
    real_word_offers,
    real_word_standing,
)
from _lib.sketches.real_words.real_word import Line, OfElement, Offers
from _lib.sketches.real_words.real_word_file import KeptOf
from _lib.sketches.real_words.real_word_lines import ALSO_FLAG, WITHOUT_FLAG
from _lib.sketches.real_words.real_word_offers import Research
from _lib.sketches.real_words.real_word_standing import quoted
from _lib.sketches.requests import sketch_requests as requests


def flags(parser: argparse.ArgumentParser, *, again: bool = False) -> None:
    """Add the flags that name lines beside those that come by themselves, and lines to drop; for a
    sketch drawn `again`, on top of what the request before it brought."""
    same = " It brings what the request before this one did, as it now stands." if again else ""
    stays = (
        f" One dropped before stays out while its field place says it as it did, unless "
        f"`{ALSO_FLAG}` names it. Where that says it no longer, the question says so."
        if again
        else ""
    )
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
        f"sketch keeps that you did. Give it once for each element.{stays}",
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
    every = [
        _chosen(research, entry, number, drawn, given.get(number, _Given()), earlier)
        for entry, number in zip(real, numbers, strict=True)
    ]
    _bring_other_sides(every)
    brought = {name for each in every for name in each.wanted}
    return tuple(_of_element(each, brought) for each in every)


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


@dataclass
class _Chosen:
    """What is chosen for the element numbered `number`, of all that is offered of its real thing
    for the models meant, `of`: the names of the lines `wanted` and `dropped`; of each line the
    request before this one brought that does not come again for itself, by its name, why; and of
    each dropped before that is not offered as it was, why, `undropped`."""

    number: int
    element_id: str
    of: Of | None
    offers: Offers
    wanted: set[str]
    dropped: frozenset[str]
    not_again: dict[str, str]
    undropped: tuple[str, ...]


def _chosen(
    research: Research,
    entry: Mapping[str, Any],
    number: int,
    drawn: Collection[str],
    given: _Given,
    earlier: Mapping[int, KeptOf],
) -> _Chosen:
    """What comes by itself, what is `given`, and what was brought `earlier` and still stands."""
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
    gone = {real_word_standing.name_of(each, research.field) for each in was.dropped} if was else ()
    dropped = {*given.without, *gone} - set(given.also)
    before = {each.thing for each in earlier.values()} - {thing_id}
    again, not_again = (
        _again(research, was, offers, meant, drawn, before) if was else (set[str](), {})
    )
    undropped = tuple(_undropped(research, was, offers, meant)) if was else ()
    wanted = {*(each.name for each in offers.by_itself(drawn)), *given.also, *again} - dropped
    return _Chosen(
        number, element_id, meant, offers, wanted, frozenset(dropped), not_again, undropped
    )


def _undropped(research: Research, was: KeptOf, offers: Offers, meant: Of | None) -> Iterable[str]:
    """Of each line the person dropped of the element `was`, that is not offered now as it was, why.
    So what the field says in its stead is not taken for what they dropped."""
    for each in was.dropped:
        found = real_word_standing.offering(research, each, meant, offers)
        if found.named(real_word_standing.name_of(each, research.field)) is None:
            yield real_word_standing.lost(each, found, research.field) or ""


def _again(
    research: Research,
    was: KeptOf,
    offers: Offers,
    meant: Of | None,
    drawn: Collection[str],
    before: Collection[str],
) -> tuple[set[str], dict[str, str]]:
    """Which of the lines the element `was` given come again, by their names, and why each other
    does not. What a thing acted on, which came by itself since both were drawn as real `before`,
    comes only where both are still `drawn` so; one the person named comes again all the same. An
    other side comes only with the line it stands against, which is the review's to say anew."""
    by_itself = {each.name for each in offers.by_itself(before)}
    again: set[str] = set()
    not_again: dict[str, str] = {}
    for each in was.lines:
        name = real_word_standing.name_of(each, research.field)
        found = real_word_standing.offering(research, each, meant, offers)
        line, why = found.named(name), real_word_standing.lost(each, found, research.field)
        if why is not None or line is None:
            not_again[name] = why or ""
        elif each.other_side:
            not_again[name] = f"{quoted(each.says)} stands against no line given now"
        elif each.contested or name not in by_itself or not line.on or line.on & set(drawn):
            again.add(name)
        else:
            other = real_word_standing.named_things(line.on & set(before), research.field)
            not_again[name] = (
                f"{quoted(each.says)} came since the sketch showed {other} as real too, and it no "
                f"longer does"
            )
    return again, not_again


def _bring_other_sides(every: Sequence[_Chosen]) -> None:
    """Add to what each of `every` is given what a review names against a line of it, wherever that
    stands: at the element that shows the very thing it is of, or else beside the line, under the
    name of that thing. Nothing the person dropped."""
    waiting = [(each, name) for each in every for name in sorted(each.wanted)]
    while waiting:
        chosen, name = waiting.pop(0)
        line = chosen.offers.named(name)
        for other in chosen.offers.against(line) if line is not None else ():
            home = next((each for each in every if _shows(each, other)), chosen)
            settled = any(other.name in (*each.wanted, *each.dropped) for each in (home, chosen))
            if not settled:
                home.wanted.add(other.name)
                waiting.append((home, other.name))


def _shows(chosen: _Chosen, line: Line) -> bool:
    """Whether the element of `chosen` shows the thing the `line` is of, which is offered there."""
    offers = chosen.offers
    return offers.thing.id == line.thing.id and any(
        not each.at.isdisjoint(line.at) for each in offers.lines
    )


def _of_element(chosen: _Chosen, brought: Collection[str]) -> OfElement:
    """What is `chosen` as the request brings it, where its elements are given the lines `brought`,
    by their names. Raises Refused where that says too little of the thing to draw it."""
    offers = chosen.offers
    brings = OfElement(
        number=chosen.number,
        element_id=chosen.element_id,
        of=chosen.of,
        offers=offers,
        lines=_in_order(each for each in offers.every if each.name in chosen.wanted),
        dropped=_in_order(each for each in offers.every if each.name in chosen.dropped),
        no_longer=tuple(
            why
            for name, why in chosen.not_again.items()
            if name not in brought and name not in chosen.dropped
        ),
        undropped=chosen.undropped,
    )
    if all(each.other_side or each.part in field_places.NAMING_PARTS for each in brings.lines):
        raise Refused(real_word_lines.too_little(brings))
    return brings


def _in_order(lines: Iterable[Line]) -> tuple[Line, ...]:
    return tuple(sorted(lines, key=lambda each: real_word.PARTS.index(each.part)))
