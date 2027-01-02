"""A sketch shown with its layers, as product-development's tests have one (DEC-018): the café's
storyboard of how a drink was ordered, saved with a fact review that a test gives its verdicts; what
its page would show; and, for the page alone, a drawing of as many plain things as a test asks for,
with nothing of a project behind it."""

from __future__ import annotations

import copy
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests import test_product_development_picture_judging as storyboard
from tests.in_process import route_pkit
from tests.product_development_viewer import Viewer
from tests.product_development_world import World, kept, write

layered = pd.LIB["sketch_layered"]
documents, statements = pd.LIB["layer_document"], pd.LIB["layer_statements"]
frames, pages = pd.LIB["layer_frame"], pd.LIB["sketch_layers_page"]
Backed, Signal, Statement = statements.Backed, statements.Signal, statements.Statement

#: The sites the answers of a laid review are from, each answer by its number: two of one site,
#: then one of each of two others, one that addresses an AI, and one that is no address.
SOURCES = {
    1: "https://www.wheels.example/one",
    2: "https://shop.wheels.example/two",
    3: "https://bells.example/three",
    4: "http://guests.example/four",
    5: "https://robots.example/five",
    6: "A letter in a drawer",
}
TO_AN_AI = 5


def with_a_storyboard(root: Path, patch: pytest.MonkeyPatch) -> World:
    """A project at `root` with the café, what research quoted of its wheel and its bell, and the
    storyboard of how a drink was ordered, saved after a review of its words. Nothing in it opens a
    browser."""
    patch.setattr(pd.LIB["browser"], "KNOWN", ())
    pkit = route_pkit(patch, pd.LIB["backbone"], Viewer(storyboard.answers))
    here = World(pd.project(root), pkit)
    storyboard.with_passages_read(here)
    storyboard.saved(here)
    return here


def holds(*answers: int) -> dict[str, Any]:
    return said("holds", *answers)


def said(verdict: str, *answers: int, why: str = "") -> dict[str, Any]:
    """One thing a review says of a sentence."""
    return {
        "verdict": verdict,
        **({"answers": list(answers)} if answers else {}),
        **({"why": why} if why else {}),
    }


def judged(
    here: World,
    by_words: Mapping[str, Sequence[dict[str, Any]]] | None = None,
    left_out: Sequence[dict[str, Any]] = (),
    about: Mapping[int, str] | None = None,
    quotes: Mapping[int, str] | None = None,
    **changed: Any,
) -> None:
    """Have the latest review say of each sentence that holds a key of `by_words` what is given
    there, the worst of it standing, and of every other that two sites say it; that `left_out` is
    left out; and that each answer is `about` the order wheel, unless a name is given."""
    verdicts = pd.LIB["fact_verdicts"]
    file = kept(here, storyboard.REVIEW)
    review = copy.deepcopy(file["reviews"][-1])
    for claim in review["claims"]:
        given = next((v for k, v in (by_words or {}).items() if k in claim["words"]), [holds(1, 3)])
        claim["verdict"] = verdicts.worst([each["verdict"] for each in given])
        claim["said"] = [each for each in given if each["verdict"] != "not-judged"]
        if not claim["said"]:
            del claim["said"]
    review["left-out"] = [
        {"number": at, "misleads": True, "how": "They take it for a switch.", **each}
        for at, each in enumerate(left_out, 1)
    ]
    review["answers"] = [
        {
            **{"number": number, "about": (about or {}).get(number, "order wheel")},
            **{"says": f"Answer {number}.", "passage": f"passage-{number}", "source": source},
            "quote": (quotes or {}).get(number, f"Words of {_word(number)} own, page {number}"),
            **({"addresses-an-ai": True} if number == TO_AN_AI else {}),
        }
        for number, source in SOURCES.items()
    ]
    write(here.root, storyboard.REVIEW, {**file, "reviews": [{**review, **changed}]})


def named_since(here: World, *slugs: str) -> None:
    """Have a reading made since name the passages `slugs` as addressing an AI."""
    passages = pd.LIB["fact_passages"].of_product(here.root, pd.LOCATION, storyboard.PRODUCT)
    path = sorted((here.root / storyboard.HOME / "readings").glob("*.yaml"))[0]
    file = path.relative_to(here.root).as_posix()
    named = {slug: passages[slug].fingerprint for slug in slugs}
    write(here.root, file, {**here.read(file), "addressing": named})


def _word(number: int) -> str:
    return ("", "one", "two", "three", "four", "five", "six")[number]


def shown(here: World, sketch: str = storyboard.SKETCH) -> Any:
    """What the page of `sketch` shows, as the files now stand."""
    return read(here, sketch).document


def page_of(here: World, sketch: str = storyboard.SKETCH) -> str:
    of = read(here, sketch)
    return pages.of(of.document, of.framed)


def read(here: World, sketch: str) -> Any:
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    return layered.of(here.root, held, held.find(sketch).record)


def thing(document: Any, name: str) -> Any:
    [found] = [each for each in document.things if each.name == name]
    return found


# --- a page with nothing of a project behind it ---------------------------------------------------

#: What a thing of the plain drawing says it does.
DOES = "Holds the lamp oil"


def plain_thing(number: int, **changed: Any) -> Any:
    """The thing numbered `number`, whose words two websites say."""
    sentence = Statement(f"{DOES}.", Backed.TWO, False, "2 websites say so", beside=True)
    given = {
        **{"number": number, "name": f"Thing {number}", "purpose": f"{DOES}.", "how": ""},
        **{"notes": (), "states": (), "frames": (None,), "said": ((None, sentence),)},
        **{"reviewed": True, "made_up": (), "is_an_idea": False, "changed": False},
        **{"origin": None, "acts": pd.LIB["layer_acts"].Acts(), "inside": False},
    }
    return documents.Thing(**{**given, **changed})


def plain_page(
    places: Sequence[tuple[int, int, int]],
    change: Callable[[int], Mapping[str, Any]] = lambda _: {},
    more: str = "",
    wide: int = 800,
    high: int = 600,
    **changed: Any,
) -> str:
    """The page of a drawing `wide` by `high` of a square at each of `places`, given by the number
    of its thing, its left and its top, with `more` markup in its page. `change` gives what is else
    than plain of a thing, by its number, and `changed` what is of the whole."""
    squares = "".join(
        f'<g data-part="thing-{number}" data-element="el-{number:03d}-thing">'
        f'<rect x="{left}" y="{top}" width="60" height="60" fill="#ddd"/></g>'
        for number, left, top in places
    )
    drawn = (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<title>Things</title>\n</head>\n<body>\n'
        f'<svg data-drawing viewBox="0 0 {wide} {high}">\n<g data-title><text x="40" y="30">'
        f"Some things</text></g>\n{squares}</svg>\n{more}</body>\n</html>\n"
    )
    numbers = dict.fromkeys(number for number, _, _ in places)
    given = {
        **{"sketch": "cafe--sk-001-things", "title": "Some things", "question": "Which things?"},
        **{"rests": documents.Rests.EVIDENCE, "reviewed": True, "frames": (), "said": ()},
        **{"things": tuple(plain_thing(each, **change(each)) for each in numbers)},
        **{"pictures": (), "left_out": (), "opens": ("Checked on a day.",)},
    }
    framed = frames.of(pd.LIB["sketch_page"].put_together(drawn, {}))
    return pages.of(documents.Document(**{**given, **changed}), framed)
