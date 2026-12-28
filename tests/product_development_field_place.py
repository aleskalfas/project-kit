"""The café's field place as product-development's tests find it (DEC-012): the barista's side of a
bar of the 1950s, whole, over a report that keeps two pictures of its machine and the evidence
records it was drafted from. It holds two sources that disagree, a part no passage says, one that
does not apply and one not written yet, things the viewer named in the pictures, a thing set aside
for another, and an open question with its guess beside one on a finding that claims more than its
passage. It is laid down as its file, on top of what the commands wrote."""

from __future__ import annotations

import copy
from typing import Any

from tests import product_development_world as pd
from tests.product_development_viewer import (
    EXPLORATION,
    FOLDER,
    PART,
    PRODUCT,
    REPORT,
    SEEN,
    allowed,
    document,
)
from tests.product_development_world import NUMBERING, World, ok, write
from tests.test_product_development_pictures_page import drawn, picture

PLACE = f"{PRODUCT}--fp-001-baristas-side"
PLACE_FILE = f"{FOLDER}/{PLACE}.yaml"
EVIDENCE = f"{FOLDER}/evidence.yaml"

#: The used things of the place, by their ids: the last was set aside for the first.
LEVER, GAUGE, ORDER, HANDLE = (f"{PLACE}--ut-00{number}" for number in (1, 2, 3, 4))

#: The report's pictures: the bar from the front, and the boiler.
BAR, BOILER = (f"{REPORT}--pic-00{number}" for number in (1, 2))

#: What the viewer named in each picture.
NAMED = {
    "pic-001": ("brewing lever", "drip tray"),
    "pic-002": ("boiler pressure gauge", "second lever"),
}

#: One more picture, for a test that asks for it by `with_a_report`: the pump, below the bar.
PUMP_NAMED = {"pic-003": ("pump",)}

#: The passages the place was drafted from, by their slugs.
PASSAGES = {
    "lever-manual": "Pull the lever down to fill the chamber. The spring drives it back up and\n"
    "presses the water through the coffee.",
    "barista-memoir": "We held the lever down until the cup was full, then pushed it up by hand.",
    "bar-history": "The till called each order, and the barista called it back.",
    "repair-notes": "A lever let go too early flew up and could break a jaw.",
}


def _statement(words: str, *sources: str, holds_for: str | None = None) -> dict[str, Any]:
    only = {"holds-for": holds_for} if holds_for else {}
    return {"words": words, **only, "sources": list(sources)}


def _said(state: str, minute: int, **more: str) -> dict[str, str]:
    return {"state": state, **more, "by": pd.PERSON, "at": f"2026-12-11T10:{minute:02}:00+01:00"}


_DATA: dict[str, Any] = {
    "pkit_schema": "product-development:field-place",
    "schema_version": 1,
    "id": PLACE,
    "name": "The barista's side",
    "account": {
        "purpose": [_statement("Coffee was made there, one cup at a time.", "barista-memoir")],
        "steps": [
            {
                "statements": [_statement("The barista called the order back.", "bar-history")],
                "used-things": [ORDER],
            },
            {
                "statements": [
                    _statement("The barista pulled the lever down.", "lever-manual"),
                ],
                "used-things": [LEVER],
            },
        ],
        "received": [_statement("Each order, called from the till.", "bar-history")],
        "passed-on": "not-found",
    },
    "used-things": [
        {
            "number": 1,
            "name": "Brewing lever",
            "purpose": [
                _statement("It pressed the water through the coffee.", "lever-manual"),
            ],
            "how-worked": [
                _statement(
                    "It was pulled down, and a spring drove it back up.",
                    "lever-manual",
                    holds_for="Machines with a spring",
                ),
                _statement("It was held down, then pushed up by hand.", "barista-memoir"),
            ],
            "acted-on": [_statement("The water in the chamber.", "lever-manual")],
            "showed-effect": "not-found",
            "went-wrong": [_statement("Let go too early, it flew up.", "repair-notes")],
            "field-pictures": [{"picture": BAR, "things": ["brewing lever"]}],
            "states": [_said("active", 0)],
            "history": [
                {
                    "changed": ["went-wrong"],
                    "by": pd.OTHER,
                    "at": "2026-12-14T09:00:00+01:00",
                }
            ],
        },
        {
            "number": 2,
            "name": "Boiler pressure gauge",
            "purpose": [_statement("It showed the boiler's pressure.", "lever-manual")],
            "how-worked": "does-not-apply",
            "acted-on": "does-not-apply",
            "showed-effect": "does-not-apply",
            "went-wrong": "not-found",
            "field-pictures": [{"picture": BOILER, "things": ["boiler pressure gauge"]}],
            "states": [_said("active", 1)],
        },
        {
            "number": 3,
            "name": "The called order",
            "purpose": [_statement("It told the barista what to make.", "bar-history")],
            "how-worked": [_statement("It was called, and called back.", "bar-history")],
            "acted-on": [_statement("The next cup.", "bar-history")],
            "showed-effect": [_statement("The barista called it back.", "bar-history")],
            "field-pictures": "does-not-apply",
            "states": [_said("active", 2)],
        },
        {
            "number": 4,
            "name": "The long handle",
            "purpose": "not-found",
            "states": [
                _said("active", 3),
                _said("set-aside", 9, why="It is the brewing lever.", **{"replaced-by": LEVER}),
            ],
        },
    ],
    "questions": [
        {
            "number": 1,
            "question": "What was the second lever for?",
            "guess": {"words": "It let the steam out", "why": "It sits by the boiler"},
            "states": [_said("open", 4)],
        },
        {
            "number": 2,
            "question": "How long did one cup take?",
            "claimed": {
                "report": f"[research-note:{REPORT}]",
                "words": "A cup took thirty seconds",
            },
            "states": [_said("open", 5)],
        },
        {
            "number": 3,
            "question": "Who called the orders?",
            "states": [_said("open", 6), _said("answered", 7)],
        },
    ],
    "states": [_said("active", 0)],
    "history": [
        {"changed": ["received", "passed-on"], "by": pd.PERSON, "at": "2026-12-11T10:08:00+01:00"}
    ],
}


def data() -> dict[str, Any]:
    """The place's file, the caller's own to change."""
    return copy.deepcopy(_DATA)


@pd.set_up_once
def with_a_report(here: World, *, pump: bool = False) -> None:
    """The café's report on its lever machines, with the two pictures and the evidence records, and,
    where `pump`, the picture of the pump."""
    allowed(here, keep=3 if pump else 2)
    pictures: dict[str, Any] = {}
    for code, names in {**NAMED, **(PUMP_NAMED if pump else {})}.items():
        pictures[code] = picture(int(code[-1]), "clearly")
        things = [{"name": name, "known": "seen", "sure": "sure"} for name in names]
        pictures[code]["description"] = {**copy.deepcopy(SEEN), "things": things}
    part = pd.LIB["part_pictures"].PartPictures(here.root, EXPLORATION, PART)
    part.write(
        pd.LIB["part_pictures"].Ledger(
            pages=2, looks=len(pictures), last=len(pictures), pictures=pictures
        )
    )
    for code in pictures:
        (part.folder / f"{code}.png").write_bytes(drawn(int(code[-1])))
    records = [
        {
            "id": slug,
            "source_url": f"https://cafe.example/{slug}",
            "fetched_at": "2026-12-10",
            "title": slug.replace("-", " ").capitalize(),
            "excerpt": f"{passage}\n",
        }
        for slug, passage in PASSAGES.items()
    ]
    given = document(
        here,
        "report.yaml",
        question="How was the lever machine worked?",
        researcher="product-researcher",
        part=PART,
        findings="A cup took thirty seconds "
        + " ".join(f"[ev:{slug}]" for slug in PASSAGES)
        + ".\n",
        pictures=[{"code": code} for code in pictures],
        records=records,
    )
    ok(here, "research_add", EXPLORATION, "--from", given)


@pd.set_up_once
def with_a_place(here: World, *, pump: bool = False) -> None:
    """`with_a_report`, and the barista's side, its numbers given."""
    with_a_report(here, pump=pump)
    lay(here, data())
    numbering = here.read(NUMBERING)
    numbering["highest"] |= {f"{PRODUCT}--fp": 1, f"{PLACE}--ut": 4}
    write(here.root, NUMBERING, numbering)


def lay(here: World, place: dict[str, Any]) -> str:
    """Lay down the file of the field place `place`, as the commands lay files out; its path."""
    product = place["id"].split("--", 1)[0]
    rel = f"{pd.LOCATION}/products/{product}/{place['id']}.yaml"
    path = here.root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(pd.LIB["emitting"].text(place), encoding="utf-8")
    return rel
