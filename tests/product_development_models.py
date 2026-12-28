"""The café's field with its models as product-development's tests find it (DEC-014), on top of the
field place `product_development_field_place` lays down, whose own words name no model. Its list
holds two types, a group one of them is one of, one single thing, which is one of the other, and a
device built into that other; and two set aside, one for another and one for nothing. Three are
compared: the two types and the single thing.

One control, pressing the water, is made of three pieces, one of them at the till, and says how they
worked together. A fact comes across each kind of tie, each way it may, and the device's must not
cross two, to the single thing. One statement's source names no model, and a *not found* of one
model stands beside a statement of another. Of three pictures, one shows two models, one is not
said, and nobody was asked about the third."""

from __future__ import annotations

import copy
from typing import Any

from tests import product_development_world as pd
from tests.product_development_field_place import (
    BAR,
    BOILER,
    EVIDENCE,
    PLACE,
    data,
    lay,
    with_a_place,
)
from tests.product_development_viewer import FOLDER, PRODUCT, REPORT
from tests.product_development_world import NUMBERING, World, read, write

LIST = f"{PRODUCT}--field-models"
LIST_FILE = f"{FOLDER}/{LIST}.yaml"
PICTURES_FILE = f"{FOLDER}/notes/{REPORT}.pictures.yaml"

#: The models: the group, the two types, the single thing and the device; and those set aside, one
#: for the Faema and one for nothing.
LEVERS = f"{PRODUCT}--mo-001-lever-machines"
GAGGIA = f"{PRODUCT}--mo-002-gaggia-classica"
FAEMA = f"{PRODUCT}--mo-003-faema-e61"
MUSEUM = f"{PRODUCT}--mo-004-museum-e61"
SWITCH = f"{PRODUCT}--mo-005-pump-switch"
SHORT = f"{PRODUCT}--mo-006-e61"
UNKNOWN = f"{PRODUCT}--mo-007-old-bar-machine"

#: The till, where the pump stood.
TILL = f"{PRODUCT}--fp-002-the-till"
TILL_FILE = f"{FOLDER}/{TILL}.yaml"

#: The control, and its pieces in the order they worked.
PRESSING = f"{PLACE}--ut-005"
MOVED = f"{PLACE}--ut-006"
PUMP = f"{TILL}--ut-001"
SHOWED = f"{PLACE}--ut-007"

#: The picture nobody was asked about, beside the bar, which shows two models, and the boiler, whose
#: model is not said.
PUMP_PICTURE = f"{REPORT}--pic-003"

#: The passages the models and what is said of them were drafted from, by their slugs.
PASSAGES = {
    "gaggia-page": "The Classica is a lever machine: a long lever, pulled down by hand.",
    "museum-page": "Our E61, a Faema of 1961, still leaks at its seal.",
    "e61-manual": "Turn the switch to start the pump. The pump pushes the water.",
    "switch-leaflet": "The switch was fitted to the Faema E61. It clicked when it was turned.",
}


def _said(state: str = "active", minute: int = 0, **more: Any) -> dict[str, Any]:
    return {"state": state, **more, "by": pd.PERSON, "at": f"2026-12-12T10:{minute:02}:00+01:00"}


def _model(model_id: str, name: str, kind: str, *states: Any, **more: Any) -> dict[str, Any]:
    compared = model_id in (GAGGIA, FAEMA, MUSEUM)
    return {
        **{"id": model_id, "name": name, "kind": kind, "compared": compared},
        **more,
        "states": [_said(), *states],
    }


def _tie(tie: str, model: str, source: str) -> dict[str, Any]:
    return {"number": 1, "tie": tie, "model": model, "sources": [source], "states": [_said()]}


_MODELS: dict[str, Any] = {
    "pkit_schema": "product-development:field-models",
    "schema_version": 1,
    "id": LIST,
    "models": [
        _model(LEVERS, "Lever machines", "group"),
        _model(
            *(GAGGIA, "Gaggia Classica", "type"),
            ties=[_tie("is-one-of", LEVERS, "gaggia-page")],
        ),
        _model(FAEMA, "Faema E61", "type"),
        _model(
            *(MUSEUM, "The E61 in the museum", "single"),
            ties=[_tie("is-one-of", FAEMA, "museum-page")],
        ),
        _model(
            *(SWITCH, "Pump switch", "device"),
            ties=[_tie("was-built-into", FAEMA, "switch-leaflet")],
        ),
        _model(
            *(SHORT, "E61", "type"),
            _said("set-aside", 5, why="It is the Faema E61.", **{"replaced-by": FAEMA}),
        ),
        _model(
            *(UNKNOWN, "The machine of the old bar", "single"),
            _said("set-aside", 6, why="No source tells which it was."),
        ),
    ],
}


def models() -> dict[str, Any]:
    """The list of models, the caller's own to change."""
    return copy.deepcopy(_MODELS)


def said_of(words: str, source: str, *of: str) -> dict[str, Any]:
    """A statement of the models `of`, or of none its source names."""
    return {"words": words, "models": list(of) or "not-said", "sources": [source]}


def marked(mark: str, *of: str) -> dict[str, Any]:
    return {"mark": mark, "models": list(of)}


NO_PUMP = [marked("does-not-apply", GAGGIA)]

_CONTROL: dict[str, Any] = {
    "number": 5,
    "name": "Pressing the water",
    "purpose": [said_of("It pressed the water through the coffee.", "lever-manual")],
    "went-wrong": [said_of("Its seal leaked.", "museum-page", MUSEUM)],
    "pieces": [MOVED, PUMP, SHOWED],
    "worked-together": [
        "The barista moved a lever or a switch.",
        "The water was pressed through the coffee.",
    ],
    "other-names": [
        {"name": "Group", "sources": ["lever-manual"]},
        {"name": "The lever group", "models": [GAGGIA], "sources": ["gaggia-page"]},
    ],
    "states": [_said()],
}
_MOVED: dict[str, Any] = {
    "number": 6,
    "name": "What the barista moved",
    "how-worked": [
        said_of("A long lever was pulled down.", "gaggia-page", GAGGIA),
        said_of("A switch was turned.", "e61-manual", SHORT),
        said_of("It was worked with one hand.", "bar-history", UNKNOWN),
    ],
    "acted-on": [said_of("The switch acted on the pump.", "switch-leaflet", SWITCH)],
    "showed-effect": [
        said_of("The switch clicked.", "switch-leaflet", SWITCH),
        marked("not-found", GAGGIA),
    ],
    "went-wrong": [
        said_of("Let go too early, a lever flew up.", "repair-notes", LEVERS),
        marked("not-found", FAEMA),
    ],
    "field-pictures": [{"picture": BAR, "things": ["brewing lever"]}],
    "states": [_said()],
}
_SHOWED: dict[str, Any] = {
    "number": 7,
    "name": "What showed the pressure",
    "how-worked": "does-not-apply",
    "acted-on": "does-not-apply",
    "showed-effect": "not-found",
    "field-pictures": [{"picture": BOILER, "things": ["boiler pressure gauge"]}],
    "states": [_said()],
}
_TILL: dict[str, Any] = {
    "pkit_schema": "product-development:field-place",
    "schema_version": 1,
    "id": TILL,
    "name": "The till",
    "used-things": [
        {
            "number": 1,
            "name": "The pump",
            "purpose": [said_of("It pushed the water.", "e61-manual", FAEMA), *NO_PUMP],
            "how-worked": [said_of("Nobody touched it.", "e61-manual", FAEMA), *NO_PUMP],
            "acted-on": NO_PUMP,
            "showed-effect": NO_PUMP,
            "went-wrong": NO_PUMP,
            "field-pictures": [{"picture": PUMP_PICTURE, "things": ["pump"]}],
            "states": [_said()],
        }
    ],
    "states": [_said()],
}


def side() -> dict[str, Any]:
    """The barista's side with the control and the pieces that stood there, the caller's own to
    change."""
    place = data()
    place["used-things"] += copy.deepcopy([_CONTROL, _MOVED, _SHOWED])
    return place


def till() -> dict[str, Any]:
    """The till, with the pump, the caller's own to change."""
    return copy.deepcopy(_TILL)


#: What each picture shows, by its code. Nobody was asked about the pump's.
SHOWS: dict[str, Any] = {
    "pic-001": [{"model": GAGGIA, "from": "caption"}, {"model": FAEMA, "from": "plate"}],
    "pic-002": "not-said",
}


@pd.set_up_once
def with_models(here: World) -> None:
    """The café with its models, its two places and its three pictures."""
    with_a_place(here, pump=True)
    evidence = read(here.root, EVIDENCE)
    evidence["records"] += [
        {
            "id": slug,
            "source_url": f"https://cafe.example/{slug}",
            "fetched_at": "2026-12-11",
            "title": slug.replace("-", " ").capitalize(),
            "excerpt": f"{passage}\n",
        }
        for slug, passage in PASSAGES.items()
    ]
    write(here.root, EVIDENCE, evidence)
    write(here.root, LIST_FILE, models())
    lay(here, side())
    lay(here, till())
    pictures = read(here.root, PICTURES_FILE)
    for picture in pictures["pictures"]:
        shows = SHOWS.get(picture["id"].rpartition("--")[2])
        if shows is not None:
            picture["models"] = {"shows": shows, "by": pd.PERSON, "on": "2026-12-12"}
    write(here.root, PICTURES_FILE, pictures)
    numbering = read(here.root, NUMBERING)
    numbering["highest"] |= {
        **{f"{PRODUCT}--mo": 7, f"{PRODUCT}--fp": 2},
        **{f"{PLACE}--ut": 7, f"{TILL}--ut": 1},
    }
    write(here.root, NUMBERING, numbering)
