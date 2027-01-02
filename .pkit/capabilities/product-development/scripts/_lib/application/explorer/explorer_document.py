"""Everything the sketch explorer shows of a product, as one document of plain values
(product-development DEC-007 points 3 to 6; DEC-008 point 1): its elements as a tree, its sketch
requests, its sketches with each version, the views those place or the person kept, each other
record one of them names, what the elements take after and what of that a request brought, the
product model they make (`explorer_product_model`), what happened and what needs a look. It is
gathered through the modules `show` and `status` read the product by, so the page never says
otherwise than they do, and it is never stored.

What the page shows, it finds here by its id, a view by its code. `elements`, `requests`, `sketches`
and `views` hold their own by it, `others` the shaping points, product choices and other records
named, and `left_out` the real things the product leaves out on purpose (DEC-020 point 3). `tree`
holds the elements as `status` lists them, each with those it contains `inside`, and
once even where a broken file has some contain each other. `events` holds what happened, in order,
and `looks` what needs a look, in the order `status` gives. `frames` holds the page each version and
each view is shown by, in pieces, between which `shipped` stands: every page holds that same style
and script, so the document holds them once. `pictures` holds how `many` field pictures the
product's reports keep, none of which the explorer shows, and the address of the `page` that shows
them, None where there is none (DEC-010 point 10)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from _lib.application import all_pictures
from _lib.application.explorer import (
    explorer_field_looks,
    explorer_history,
    explorer_names,
    explorer_product_model,
    explorer_real_words,
    explorer_sketches,
    explorer_taken_after,
    explorer_views,
)
from _lib.application.status import looks
from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.origins import origins
from _lib.real_use.origins.origins import Kept
from _lib.real_use.places import field_places
from _lib.real_use.places.field_places import Around
from _lib.real_use.takes_after import field_said
from _lib.real_use.takes_after.takes_after import Link
from _lib.records import kinds
from _lib.records.elements import elements
from _lib.records.shaping import shaping
from _lib.sketches import sketch_versions
from _lib.sketches.brings import sketch_brings_shown
from _lib.sketches.real_words import real_word_file, real_word_offers, real_word_since
from _lib.sketches.real_words.real_word_offers import Research
from _lib.sketches.requests import sketch_element_words, sketch_real_things
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.reviews import sketch_review_lines
from _lib.sketches.saving import sketch_page

#: Where a record of another kind keeps the words the page names it by, the first it has.
_NAMED_BY = (shaping.QUESTION, "title", shaping.IDEA, "intended", "mechanism", "shows")

#: What each element, by its id, is named or shown by.
ByElement = Mapping[str, list[Any]]

#: Things of one kind as the page shows them, each by what it is found by.
Things = Mapping[str, Mapping[str, Any]]


def of(root: Path, held: Holdings, product: str, pictures_page: str | None) -> dict[str, Any]:
    """The document of `product`, one of those `held` in the project at `root`, whose pictures the
    page at the address `pictures_page` shows, None where no such page is built."""
    drawn = explorer_sketches.of_product(root, held, product)
    placed = explorer_views.of_product(root, held, product, drawn.versions)
    keeps = origins.kept(root, held, product)
    every = _elements(held, product, drawn.sketches, placed.views, keeps)
    read_by = field_places.around(root, held, product)
    research = real_word_offers.of_product(root, held, product)
    asked = {
        request_id: _request(held, product, record, read_by, research)
        for request_id, record in requests.of_product(held, product).items()
    }
    needing = _looks(root, held, product, keeps.links)
    shipped = sketch_page.shipped()
    saved = {each.cited: each.page for each in drawn.versions if each.page is not None}
    return {
        "product": product,
        "tree": _tree(held, product),
        "elements": every,
        "requests": asked,
        "sketches": drawn.sketches,
        "views": placed.views,
        "others": {
            **_others(held, every, asked, needing),
            **explorer_taken_after.needing_a_look(keeps.links, (each["id"] for each in needing)),
        },
        "left_out": explorer_product_model.left_out_on_purpose(keeps),
        "events": explorer_history.of_product(held, product),
        "looks": needing,
        "pictures": {"many": all_pictures.how_many(held, product), "page": pictures_page},
        "frames": {each: page.split(shipped) for each, page in (saved | placed.frames).items()},
        "shipped": shipped,
    }


def _looks(root: Path, held: Holdings, product: str, links: Iterable[Link]) -> list[dict[str, Any]]:
    """What needs a look in `product`, in the order `status` gives it, with the `reasons` in its
    words or, for one of `links`, what the `field` says otherwise. The page reads it here alone, so
    whatever kind of record comes to need one shows once `looks` lists it."""
    otherwise = explorer_field_looks.by_link(links, field_said.of_product(root, held, product))
    return [
        {
            "id": record_id,
            "kind": needs.spoken,
            "reasons": [] if record_id in otherwise else [look.said() for look in needs.looks],
            "field": otherwise.get(record_id, []),
            "grounds": [look.ground for look in needs.looks],
        }
        for record_id, needs in looks.of_product(root, held, product).items()
    ]


def _present(held: Holdings, named: Iterable[str]) -> list[str]:
    """The elements `named`, by whatever name, each once by its present id; one the location does
    not hold by the id given."""
    found = ((each, held.element(each)) for each in named)
    present = (str(record.data["id"]) if record is not None else each for each, record in found)
    return list(dict.fromkeys(present))


# --- the elements -----------------------------------------------------------------------------


def _tree(held: Holdings, product: str) -> list[dict[str, Any]]:
    """The element tree of `product`, from its roots down."""
    found: list[dict[str, Any]] = []
    above: list[dict[str, Any]] = []
    for each in elements.tree(held, product):
        placed: dict[str, Any] = {"id": each.element, "inside": []}
        beside = above[each.depth - 1]["inside"] if each.depth else found
        beside.append(placed)
        above[each.depth :] = [placed]
    return found


def _elements(
    held: Holdings, product: str, drawn: Things, placed: Things, keeps: Kept
) -> dict[str, dict[str, Any]]:
    """The elements of `product`, each with what it contains, what it takes after and where it comes
    from by what the file of links `keeps`, and everything that names or shows it, the sketches
    `drawn` and the views `placed` among them, gathered in one pass over what does rather than one
    for each element."""
    found = elements.of_product(held, product)
    containers = {each: elements.container_of(held, record.data) for each, record in found.items()}
    contains: dict[str, list[str]] = defaultdict(list)
    for element_id, container in containers.items():
        contains[container or ""].append(element_id)
    views: dict[str, list[str]] = defaultdict(list)
    for code, view in placed.items():
        views[view["element"] or ""].append(code)
    naming, asked_in = _naming(held, product), _asked_in(held, product)
    notes, showing = _notes(held, product), _showing(drawn)
    after = explorer_taken_after.by_element(keeps.links)
    modelled = explorer_product_model.by_element(held, product, keeps)
    return {
        element_id: {
            **_named(record.data),
            **modelled[element_id],
            "container": containers[element_id],
            "contains": contains[element_id],
            "takes_after": after.get(element_id, []),
            "views": views[element_id],
            "shown_in": showing[element_id],
            "notes": notes[element_id],
            "asked_in": asked_in[element_id],
            "named_by": naming[element_id],
        }
        for element_id, record in found.items()
    }


def _named(data: Mapping[str, Any]) -> dict[str, Any]:
    """What the file of the element `data` says of its names, its mark and what it stands for."""
    stood = as_mapping(data.get(elements.STANDS_FOR))
    return {
        "name": elements.name_of(data),
        "former_names": elements.former_names(data),
        "mark": data.get(elements.MARK),
        "retired": elements.is_retired(data),
        "stands_for": elements.stood_said(stood) if stood else None,
        "stands_for_id": next(iter(kinds.STANDS_FOR.ids(stood)), None),
    }


def _naming(held: Holdings, product: str) -> ByElement:
    """The shaping points, first, and the product choices that name each element."""
    found: dict[str, list[Any]] = defaultdict(list)
    for kind in (ids.SHAPING_POINT_NAMESPACE, ids.CHOICE_NAMESPACE):
        for record_id, record in held.of_product(product, kind).items():
            for element_id in _present(held, kinds.CONCERNS.ids(record.data)):
                found[element_id].append(record_id)
    return found


def _asked_in(held: Holdings, product: str) -> ByElement:
    """The requests that name each element to draw it, to change it or to draw it afresh."""
    found: dict[str, list[Any]] = defaultdict(list)
    for request_id, record in requests.of_product(held, product).items():
        named = [*kinds.DRAWS.ids(record.data), *requests.drawn_anew(record.data)]
        for element_id in _present(held, named):
            found[element_id].append(request_id)
    return found


def _notes(held: Holdings, product: str) -> ByElement:
    """The behaviour notes that name each element, each by its request and its place there."""
    found: dict[str, list[Any]] = defaultdict(list)
    for request_id, record in requests.of_product(held, product).items():
        for at, note in enumerate(requests.notes(record.data)):
            for element_id in _present(held, kinds.INVOLVES.ids(note)):
                found[element_id].append({"request": request_id, "at": at})
    return found


def _showing(drawn: Things) -> ByElement:
    """The versions of the sketches `drawn` that show each element, each sketch's latest first,
    with the parts that do, as each is cited."""
    found: dict[str, list[Any]] = defaultdict(list)
    for sketch in drawn.values():
        for version in reversed(sketch["versions"]):
            parts: dict[str, list[str]] = defaultdict(list)
            for part in version["parts"]:
                parts[part["element"] or ""].append(part["cited"])
            latest = version is sketch["versions"][-1]
            for element_id, cited in parts.items():
                place = {"version": version["id"], "latest": latest, "parts": cited}
                found[element_id].append(place)
    return found


# --- the requests, and whatever else is named --------------------------------------------------


def _request(
    held: Holdings, product: str, record: Record, read_by: Around, research: Research
) -> dict[str, Any]:
    """What the page shows of the request `record` of `product`, each real thing named by what the
    product keeps of its field, `read_by`, with what the request brought of it, and what `research`
    says otherwise since."""
    data = record.data
    asked = _present(held, kinds.DRAWS.ids(data))
    brought = requests.brought(held, product, data)
    purpose = sketch_versions.purpose(held, data)
    kept = real_word_file.of_request(held, data)
    since = real_word_since.of_request(research, held, data) if kept else {}
    words = {
        element_id: sketch_element_words.of(held, data, each.data)
        for element_id, each in brought.items()
    }
    numbered = elements.ids_by_number(held, product)
    return {
        "slug": as_text(data.get(requests.SKETCH_SLUG)) or ids.slug_of(str(data["id"])),
        "kind": purpose.get(requests.KIND, requests.SKETCH),
        "question": as_text(purpose.get(requests.QUESTION)),
        "serves": requests.served(purpose),
        "shows": sketch_real_things.shown(data),
        "how_it_was": requests.shows(data) == requests.HOW_IT_WAS,
        "real": [
            {
                "element": next(iter(_present(held, [each.element])), None),
                "thing": each.name,
                "used_thing": each.used_thing,
                "models": each.models,
                **explorer_real_words.of_element(each.element, kept, since),
            }
            for each in sketch_real_things.of_request(data, read_by)
        ],
        "review": sketch_review_lines.document(held, data),
        "takes_after": sketch_brings_shown.document(held, record),
        "again": _again(held, product, data),
        "state": requests.state(data),
        "elements": asked,
        "brings": [each for each in brought if each not in asked],
        "words": {element_id: each.purpose for element_id, each in words.items()},
        "words_from": {
            element_id: numbered.get(each.purpose_from) if each.purpose_from is not None else None
            for element_id, each in words.items()
        },
        "field_pictures": [
            {
                "id": as_text(each.get(requests.PICTURE)),
                "words": as_text(each.get(requests.WORDS)),
            }
            for each in requests.field_pictures(data)
        ],
        "annotations": [_numbered(each) for each in requests.annotations(data)],
        "notes": [
            {**_numbered(each), "elements": _present(held, kinds.INVOLVES.ids(each))}
            for each in requests.notes(data)
        ],
        "frames": [
            {
                **_numbered(each),
                "states": [
                    {
                        "element": next(iter(_present(held, requests.STANDS_IN.ids(state))), None),
                        "words": as_text(state.get(requests.WORDS)),
                    }
                    for state in requests.element_states(each)
                ],
            }
            for each in requests.frames(data)
        ],
        "made": [
            ids.version_cited(sketch, state.entry.get(requests.VERSION, ""))
            for state in shaping.states(data)
            for sketch in requests.MADE_IN.ids(state.entry)
        ],
    }


def _again(held: Holdings, product: str, data: Mapping[str, Any]) -> dict[str, Any] | None:
    """What the request `data` asks of the version it draws again, None where it is for a new
    sketch: the person's words for it, each element to be changed or drawn afresh, and their answer
    to each reason the sketch needed a look."""
    sketch = requests.redraws(data)
    if sketch is None:
        return None
    of_number = elements.by_number(held, product)
    return {
        "version": ids.version_cited(sketch, data.get(requests.VERSION, "")),
        "asks": as_text(data.get(requests.ASKS)),
        "changed": [
            {
                "element": next(iter(_present(held, requests.CHANGES_ONE.ids(one))), None),
                "words": as_text(one.get(requests.WORDS)),
                "from": as_list(one.get(requests.FROM)),
            }
            for one in requests.changed(data)
        ],
        "afresh": _present(held, kinds.AFRESH.ids(data)),
        "answers": [
            {
                "of": each.get(requests.OF),
                "element": str(record.data["id"])
                if (record := of_number.get(each.get(requests.NUMBER, 0))) is not None
                else None,
                "view": each.get(requests.VIEW),
                "holds": each.get(requests.ANSWER) == requests.HOLDS,
            }
            for each in requests.looks(data)
        ],
        "new_style": data.get(requests.NEW_STYLE) is True,
    }


def _numbered(entry: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "number": entry.get(requests.NUMBER),
        "words": as_text(entry.get(requests.WORDS)),
    }


def _others(
    held: Holdings,
    every: Things,
    asked: Things,
    needing: Iterable[Mapping[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Each record that is no element, request, sketch or view and that one of them, or what needs a
    look, names: its kind, the words the page names it by, whole and cut to a name, its
    state, and the elements it concerns."""
    named = [
        *(each for element in every.values() for each in element["named_by"]),
        *(element["stands_for_id"] for element in every.values()),
        *(request["serves"] for request in asked.values()),
        *(each for look in needing for each in (look["id"], *look["grounds"])),
    ]
    shown = (
        *(ids.ELEMENT_NAMESPACE, ids.SKETCH_REQUEST_NAMESPACE),
        *(ids.SKETCH_NAMESPACE, ids.VIEW_NAMESPACE),
    )
    found: dict[str, dict[str, Any]] = {}
    for record_id in dict.fromkeys(each for each in named if each):
        hit = held.find(record_id)
        if hit is None or hit.kind in shown:
            continue
        data = hit.record.data
        state = shaping.latest(data)
        words = next((each for key in _NAMED_BY if (each := as_text(data.get(key)))), None)
        found[record_id] = {
            "kind": ids.spoken(hit.kind),
            "words": words,
            "name": explorer_names.of_sentence(words),
            "state": shaping.called(state.name) if state is not None else None,
            "concerns": _present(held, kinds.CONCERNS.ids(data)),
        }
    return found
