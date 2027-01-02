"""An oil lamp of the 1900s as product-development's tests find it (DEC-020; DEC-021), a second
place of the café's product, on top of the barista's side, which has nothing to do with it.

The lamp is made of two things, and one of these, setting the light, of two more: the knob and the
wick. The knob's statement of what it acted on names the wick, and the one of what showed its effect
the flame, which is a piece of the lamp itself.

Its models stand on three levels: lamps in general, lamps with a wick, and two makers' lamps with a
wick, one of which has a single lamp in a museum and a burner built into it. The two makers' lamps
and the museum's are compared."""

from __future__ import annotations

import copy
from typing import Any

from tests import product_development_world as pd
from tests.product_development_field_place import EVIDENCE, lay, with_a_place
from tests.product_development_viewer import FOLDER, PRODUCT
from tests.product_development_world import NUMBERING, World, write

TABLE = f"{PRODUCT}--fp-002-the-table"
TABLE_FILE = f"{FOLDER}/{TABLE}.yaml"
LAMP, SETTING, KNOB, WICK, FLAME = (f"{TABLE}--ut-00{number}" for number in range(1, 6))

#: The levels: the two kinds, the two makers' lamps, the one in the museum, and the burner.
LIST = f"{PRODUCT}--field-models"
LIST_FILE = f"{FOLDER}/{LIST}.yaml"
LAMPS = f"{PRODUCT}--mo-001-oil-lamps"
WICKED = f"{PRODUCT}--mo-002-lamps-with-a-wick"
TALL = f"{PRODUCT}--mo-003-tall-lamp"
SMALL = f"{PRODUCT}--mo-004-small-lamp"
OWN = f"{PRODUCT}--mo-005-museum-lamp"
BURNER = f"{PRODUCT}--mo-006-round-burner"

_PASSAGES = {
    "lamp-book": "An oil lamp is set by its knob. Turning the knob raised the wick.",
    "maker-leaflet": "The tall lamp is one of our lamps with a wick. Its knob stands at the side.",
}
_SAID = {"state": "active", "by": pd.PERSON, "at": "2026-12-12T10:00:00+01:00"}


def said(words: str, *of: str, **more: Any) -> dict[str, Any]:
    """A statement of the models `of`, or of none its source names."""
    return {"words": words, "models": list(of) or "not-said", **more, "sources": ["lamp-book"]}


def thing(number: int, name: str, **parts: Any) -> dict[str, Any]:
    """A used thing with its `parts`, each by its key, `_` for `-`."""
    written = {key.replace("_", "-"): part for key, part in parts.items()}
    return {"number": number, "name": name, **written, "states": [_SAID]}


def table(*things: dict[str, Any]) -> dict[str, Any]:
    """The place, with the lamp and all it was made of, each of `things` in the place of the one
    with its number, or beside them."""
    acted = said("Turning it raised the wick, never the flame.", TALL, **{"used-things": [WICK]})
    showed = said("The flame grew.", TALL, **{"used-things": [FLAME]})
    held = [
        thing(1, "The oil lamp", pieces=[SETTING, FLAME]),
        thing(2, "Setting the light", pieces=[KNOB, WICK]),
        thing(3, "The knob", acted_on=[acted], showed_effect=[showed]),
        thing(4, "The wick"),
        thing(5, "The flame"),
    ]
    by_number = {each["number"]: each for each in (*held, *things)}
    return {
        "pkit_schema": "product-development:field-place",
        "schema_version": 1,
        "id": TABLE,
        "name": "The table",
        "used-things": list(by_number.values()),
        "states": [_SAID],
    }


def tie(model: str, tie: str = "is-one-of", number: int = 1) -> dict[str, Any]:
    return {
        **{"number": number, "tie": tie, "model": model},
        "sources": ["maker-leaflet"],
        "states": [_SAID],
    }


def model(model_id: str, name: str, kind: str, *ties: dict[str, Any]) -> dict[str, Any]:
    return {
        **{"id": model_id, "name": name, "kind": kind},
        "compared": model_id in (TALL, SMALL, OWN),
        **({"ties": list(ties)} if ties else {}),
        "states": [_SAID],
    }


def levels(*changed: dict[str, Any]) -> dict[str, Any]:
    """The list of models, each of `changed` in the place of the one with its id, or beside them."""
    held = [
        model(LAMPS, "Oil lamps", "group"),
        model(WICKED, "Lamps with a wick", "group", tie(LAMPS)),
        model(TALL, "Tall lamp", "type", tie(WICKED)),
        model(SMALL, "Small lamp", "type", tie(WICKED)),
        model(OWN, "The lamp in the museum", "single", tie(TALL)),
        model(BURNER, "Round burner", "device", tie(TALL, "was-built-into")),
    ]
    by_id = {each["id"]: each for each in (*held, *changed)}
    return {
        "pkit_schema": "product-development:field-models",
        "schema_version": 1,
        "id": LIST,
        "models": list(by_id.values()),
    }


def knob(**parts: Any) -> dict[str, Any]:
    """The place, its knob with these parts alone."""
    return table(thing(3, "The knob", **parts))


@pd.set_up_once
def with_a_lamp(here: World) -> None:
    """The café's product with the table and its levels beside what it held."""
    with_a_place(here)
    evidence = here.read(EVIDENCE)
    evidence["records"] += [
        {
            "id": slug,
            "source_url": f"https://lamp.example/{slug}",
            "fetched_at": "2026-12-11",
            "title": slug.replace("-", " ").capitalize(),
            "excerpt": f"{passage}\n",
        }
        for slug, passage in _PASSAGES.items()
    ]
    write(here.root, EVIDENCE, evidence)
    write(here.root, LIST_FILE, levels())
    lay(here, table())
    numbering = copy.deepcopy(here.read(NUMBERING))
    numbering["highest"] |= {f"{PRODUCT}--mo": 6, f"{PRODUCT}--fp": 2, f"{TABLE}--ut": 9}
    write(here.root, NUMBERING, numbering)
