"""What a request says it shows, as the person gives it (product-development DEC-015 point 1): how
it was, with each element that is real, the real thing it shows and the models meant, or an idea,
which names none. A real thing is a used thing of a field place, given by its id, or the one the
element takes after where it is given alone, or that the element it is a kind of does: what a sketch
says of it comes from there (DEC-020 point 5), so one that no place holds is written there first. A
request that draws a sketch again keeps what the sketch shows, with the real elements of the request
before it that it still brings, but those dropped, and those given anew in place of theirs. Each
refusal is made here, when it is written. And how the question that takes the person's yes says it,
with the warning where an idea names something of the field."""

from __future__ import annotations

import argparse
import re
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NoReturn

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.common.reading import as_list, as_text
from _lib.common.writes import Refused
from _lib.real_use.models import field_model_writes, field_models
from _lib.real_use.models.field_models import FieldModels, Mention
from _lib.real_use.origins import origins
from _lib.real_use.origins.origins import Kept
from _lib.real_use.places import field_places, used_thing_named
from _lib.real_use.places.field_places import FieldPlace
from _lib.sketches.requests import sketch_drawable, sketch_real_things, sketch_request_writes
from _lib.sketches.requests import sketch_requests as requests

#: The flag that says what the sketch shows, the one that gives a real element, and the one that
#: has a redraw leave one out.
SHOWS_FLAG = "--shows"
FLAG = "--real"
DROP_FLAG = "--drop-real"

#: What is to be done of a real thing no field place holds.
_WRITE_IT_FIRST = (
    "One that no place holds is written there first, in this sitting: `pkit product place draft`"
)

Entry = dict[str, Any]


def flags(parser: argparse.ArgumentParser, *, again: bool = False) -> None:
    """Add the flags that say what the sketch shows; for one drawn `again`, whose first request
    most often said it, the one that leaves a real element out too."""
    kept = " Only for a sketch whose requests never said it: a redraw keeps it." if again else ""
    parser.add_argument(
        SHOWS_FLAG,
        required=not again,
        choices=(requests.HOW_IT_WAS, requests.AN_IDEA),
        help="What it shows: `how-it-was`, how something real was, with each real element given by "
        f"`{FLAG}`, or `an-idea`, yours, which may differ from any real thing.{kept}",
    )
    parser.add_argument(
        FLAG,
        action="append",
        nargs="+",
        default=[],
        metavar=("ELEMENT", "THING"),
        help="For how it was, an element that shows a real thing, by its id, then that thing, by "
        "the id of its used thing at a field place, then, where the field has models, each one "
        "meant, by its id or its name, or `not-said`, such as `cafe--el-002-steam-knob "
        "cafe--fp-001-baristas-side--ut-001 cafe--mo-002-faema-e61`. Given alone, the element "
        "shows the one thing it takes after, or that the element it is a kind of does, of the "
        "models that link means. What the sketch says "
        "of the thing comes from the field place, and the element's own words do not. Give it once "
        "for each real element.",
    )
    if again:
        parser.add_argument(
            DROP_FLAG,
            nargs="+",
            default=[],
            metavar="ELEMENT",
            help="Each element the request before this one called real that is not, by its id.",
        )


def content(
    root: Path,
    held: Holdings,
    product: str,
    shows: str | None,
    given: Sequence[Sequence[str]],
    brought: Collection[str],
    before: Mapping[str, Any] | None = None,
    dropped: Sequence[str] = (),
) -> dict[str, Any]:
    """What a request of `product` that brings `brought` keeps of what it `shows`, and of the real
    elements `given`, each its id, the real thing and the models meant; for one that draws a sketch
    again, on top of what the request `before` it says, but the elements `dropped`. Raises Refused
    where nothing says what it shows, where a redraw would change it, where an idea names a real
    element, where how it was names none, and as `_given`, `_carried` and `_Field` do."""
    kept = requests.shows(before or {})
    if kept is not None and shows is not None:
        raise Refused(
            f"the sketch shows {sketch_real_things.SAID[kept]}, and drawn again it stays so: leave "
            f"`{SHOWS_FLAG}` out, or ask for a new sketch"
        )
    shows = kept or shows
    if shows is None:
        raise Refused(
            f"nothing says yet whether the sketch shows how something real was or an idea: say it, "
            f"`{SHOWS_FLAG} {requests.HOW_IT_WAS}` or `{SHOWS_FLAG} {requests.AN_IDEA}`"
        )
    if shows == requests.AN_IDEA:
        if given or dropped:
            raise Refused(
                f"an idea has no real element: leave `{FLAG if given else DROP_FLAG}` out, or ask "
                f"for a sketch of how it was"
            )
        return {requests.SHOWS: shows}
    anew = _given(root, held, product, given, brought)
    entries = {**_carried(held, before or {}, dropped, brought), **anew}
    if both := [each for each in dropped if each in anew]:
        raise Refused(f"`{both[0]}` is both given to `{FLAG}` and to `{DROP_FLAG}`: do one")
    if not entries:
        raise Refused(
            f"a sketch of how it was says what in it is real: give each such element with the used "
            f"thing of a field place it shows, `{FLAG} <element> <thing>`"
        )
    field = _Field(
        product,
        field_places.of_product(root, held, product),
        field_models.of_product(root, held, product),
    )
    for element_id, entry in entries.items():
        if element_id not in anew:
            field.still_in_use(element_id, entry)
    real = [field.settled(element_id, entry) for element_id, entry in entries.items()]
    return {requests.SHOWS: shows, requests.REAL: real}


def _given(
    root: Path,
    held: Holdings,
    product: str,
    given: Sequence[Sequence[str]],
    brought: Collection[str],
) -> dict[str, Entry]:
    """The real elements `given`, by their ids, each with its thing and its models as they were
    typed, or those of the one thing it takes after. Raises Refused for one with no thing that
    takes after none or several, one given twice, one the product does not hold or
    that is retired, and one not among `brought`."""
    found: dict[str, Entry] = {}
    for element_id, *words in given:
        named = sketch_request_writes.in_tree(held, product, requests.IS_REAL, [element_id])
        gone = sketch_drawable.not_brought(held, element_id, brought)
        if gone is not None:
            raise Refused(
                f"`{FLAG}` names `{element_id}`, which {gone}: have it drawn too, `--elements`, or "
                f"leave it out"
            )
        [present] = requests.IS_REAL.ids(named)
        if present in found:
            raise Refused(f"`{element_id}` is given twice to `{FLAG}`: say in one what it shows")
        thing, *models = [one_line(each) for each in words] or _taken_after(
            root, held, product, present
        )
        key = requests.THING if ids.read_used_thing(thing) is None else requests.USED_THING
        found[present] = {**named, key: thing, **({field_models.MODELS: models} if models else {})}
    return found


def _taken_after(root: Path, held: Holdings, product: str, element_id: str) -> list[str]:
    """The used thing the element `element_id` of `product` takes after, or that the element it is a
    kind of does, where its origin is that one's (DEC-021 point 3), and the models the link means,
    each by its id. Raises Refused where there is none, or several."""
    links = _linked_things(held, origins.kept(root, held, product), element_id)[0]
    if len(links) == 1:
        [(thing_id, models)] = links.items()
        meant = [each.id for each in models]
        if not meant and field_models.of_product(root, held, product).in_use:
            meant = [field_models.NOT_SAID]
        return [thing_id, *meant]
    things = ", ".join(f"`{each}`" for each in links)
    after = f"takes after {things}" if links else "takes after nothing"
    raise Refused(
        f"`{FLAG}` names `{element_id}` and no real thing, and it {after}: say after it which used "
        f"thing of a field place it shows, by its id. {_WRITE_IT_FIRST}"
    )


def _linked_things(
    held: Holdings, keeps: Kept, element_id: str
) -> tuple[dict[str, tuple[Mention, ...]], str | None]:
    """The used things the element `element_id` comes from, by what its product's file of links
    `keeps`, each by its id with the models meant; and the id of the element it is a kind of whose
    origin that is, None where it is its own."""
    record = held.element(element_id)
    if record is None:
        return {}, None
    origin = origins.of_element(held, record.data, keeps)
    after = {each.thing_id: each.models for each in origin.after if each.thing_id is not None}
    return after, origin.taken_from


def _carried(
    held: Holdings, before: Mapping[str, Any], dropped: Sequence[str], brought: Collection[str]
) -> dict[str, Entry]:
    """The real elements of the request `before`, by their ids, but those `dropped`, and those no
    longer among `brought`, of which a drawing that lacks them says nothing. Raises Refused for one
    dropped that it does not call real, and for one brought that is retired, which no sketcher
    could be started on."""
    kept = {
        element_id: dict(entry)
        for entry in requests.real(before)
        for element_id in requests.IS_REAL.ids(entry)
    }
    for element_id in dict.fromkeys(dropped):
        record = held.element(element_id)
        if kept.pop(str(record.data["id"]) if record is not None else element_id, None) is None:
            listed = ", ".join(f"`{each}`" for each in kept) or "none"
            raise Refused(
                f"the request before this one does not call `{element_id}` real: it does {listed}"
            )
    carried = {element_id: entry for element_id, entry in kept.items() if element_id in brought}
    for element_id in carried:
        gone = sketch_drawable.not_brought(held, element_id, brought)
        if gone is not None:
            raise Refused(
                f"the request before this one calls `{element_id}` real, which {gone}: leave it "
                f"out, `{DROP_FLAG} {element_id}`"
            )
    return carried


@dataclass(frozen=True)
class _Field:
    """What `product` keeps of its field, to which each real thing is held: its field `places` and
    its `models`."""

    product: str
    places: Sequence[FieldPlace]
    models: FieldModels

    def still_in_use(self, element_id: str, entry: Entry) -> None:
        """Raises Refused where the real thing `entry` that `element_id` shows, which the request
        before this one named, was set aside since."""
        used_thing = as_text(entry.get(requests.USED_THING))
        for place in self.places:
            for thing in place.used_things:
                aside = used_thing_named.said_aside(place, thing)
                if thing.id == used_thing and aside is not None:
                    raise Refused(
                        f"the request before this one has `{element_id}` show the used thing "
                        f"`{used_thing}`, {aside}. Give it another thing, `{FLAG} {element_id} "
                        f"<thing>`, or call it real no longer, `{DROP_FLAG} {element_id}`"
                    )

    def settled(self, element_id: str, entry: Entry) -> Entry:
        """The real thing `entry` that the element `element_id` shows, as the request keeps it, each
        model by its id. Raises Refused as `used_thing_named.in_use`, `_name` and `_meant` do."""
        used_thing = as_text(entry.get(requests.USED_THING))
        if used_thing is not None:
            used_thing_named.in_use(self.places, self.product, used_thing, f"`{FLAG}`")
        else:
            self._name(element_id, str(entry[requests.THING]))
        thing = {key: value for key, value in entry.items() if key != field_models.MODELS}
        return {**thing, **self._meant(element_id, entry.get(field_models.MODELS))}

    def _name(self, element_id: str, name: str) -> NoReturn:
        """Refuse a plain name: one a field place knows a used thing by is named there, and any
        other is written at one first."""
        if "--" in name and " " not in name:
            raise Refused(
                f"`{name}`, given for `{element_id}`, is no used thing's id, such as "
                f"`cafe--fp-001-baristas-side--ut-003`"
            )
        known = [
            thing.id
            for place in self.places
            if place.set_aside is None
            for thing in place.in_use
            for called in (thing.name, *(other.name for other in thing.other_names))
            if one_line(called).casefold() == name.casefold()
        ]
        if known:
            listed = " or ".join(f"`{each}`" for each in dict.fromkeys(known))
            raise Refused(
                f"a field place holds the `{name}` given for `{element_id}`: name it there, "
                f"`{FLAG} {element_id} <id>`, by {listed}"
            )
        raise Refused(
            f"no field place holds the `{name}` that `{element_id}` is to show, and what a sketch "
            f"of how it was says comes from there. {_WRITE_IT_FIRST}. Then name it, `{FLAG} "
            f"{element_id} <id>`"
        )

    def _meant(self, element_id: str, given: object) -> Entry:
        """The models meant, of those `given`, as the request keeps them. Raises Refused for one the
        product's list lacks or that is set aside, and where the field has models and none is
        given."""
        if given in (field_models.NOT_SAID, [field_models.NOT_SAID]):
            return {field_models.MODELS: field_models.NOT_SAID}
        where = f"`{FLAG}`, for `{element_id}`,"
        named = [
            field_model_writes.in_use(self.models, self.product, str(each), where).id
            for each in as_list(given)
        ]
        if named:
            return {field_models.MODELS: list(dict.fromkeys(named))}
        if self.models.in_use:
            listed = ", ".join(f"`{each.id}`" for each in self.models.in_use)
            raise Refused(
                f"the field has models, so say which `{element_id}` shows: after the real thing, "
                f"each by its id or its name, of {listed}, or `{field_models.NOT_SAID}`"
            )
        return {}


# --- in the question that takes the person's yes --------------------------------------------------


def asked(root: Path, held: Holdings, product: str, data: Mapping[str, Any]) -> Iterator[str]:
    """What the request `data` of `product` shows, and each real thing in it, as a question lists
    them."""
    yield f"showing {sketch_real_things.shown(data)}"
    if requests.real(data):
        read_by = field_places.around(root, held, product)
        keeps = origins.kept(root, held, product)
        for each in sketch_real_things.of_request(data, read_by):
            after, general = _linked_things(held, keeps, each.element)
            whose = (
                f", which `{general}` takes after, the element it is a kind of"
                if general is not None and each.used_thing in after
                else ""
            )
            yield f"`{each.element}` real: {each.said}{whose}"


def no_longer_real(
    held: Holdings, product: str, before: Mapping[str, Any], data: Mapping[str, Any]
) -> Iterator[str]:
    """Each element the request `before` calls real and the request `data` of `product`, which draws
    its sketch again, does not, as a question lists them: one dropped, or one it no longer
    brings."""
    brought = requests.brought(held, product, data)
    still = {each for entry in requests.real(data) for each in requests.IS_REAL.ids(entry)}
    for entry in requests.real(before):
        for element_id in requests.IS_REAL.ids(entry):
            if element_id not in still:
                why = "" if element_id in brought else ", since the sketch no longer draws it"
                yield f"`{element_id}` no longer called real{why}"


def warning(root: Path, held: Holdings, product: str, data: Mapping[str, Any]) -> str:
    """The sentence that warns, after a space, where the request `data` of `product` is for an idea
    and yet names a model of the field, by its id or its name, or a field picture; empty
    otherwise."""
    if requests.shows(data) != requests.AN_IDEA:
        return ""
    words = [one_line(each).casefold() for each in _words(data)]
    named = [
        f"the model {one_line(each.name)}"
        for each in field_models.of_product(root, held, product).models
        if any(_says(text, one_line(each.name)) or _says(text, each.id) for text in words)
    ]
    pictures = (each.get(requests.PICTURE) for each in requests.field_pictures(data))
    named += [f"the field picture `{each}`" for each in pictures]
    if not named:
        return ""
    return (
        f" An idea is not reviewed against what research found, though this one names "
        f"{', '.join(dict.fromkeys(named))}: where it is to show how something real was, say "
        f"`{SHOWS_FLAG} {requests.HOW_IT_WAS}`."
    )


def _words(data: Mapping[str, Any]) -> Iterator[str]:
    """Each of the person's words the request `data` holds."""
    told: Iterable[Mapping[str, Any]] = (
        *requests.changed(data),
        *requests.annotations(data),
        *requests.notes(data),
        *requests.frames(data),
        *(each for frame in requests.frames(data) for each in requests.element_states(frame)),
        *requests.field_pictures(data),
    )
    given = [data.get(requests.QUESTION), data.get(requests.ASKS)]
    yield from filter(None, map(as_text, [*given, *(each.get(requests.WORDS) for each in told)]))


def _says(text: str, name: str) -> bool:
    """Whether `text`, its case folded, says `name` as words of its own."""
    return bool(name) and re.search(rf"(?<!\w){re.escape(name.casefold())}(?!\w)", text) is not None
