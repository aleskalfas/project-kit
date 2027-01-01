"""The pages product-development builds for a person, as the tests of their shared base find them
(ADR-128): both pages that only show and the page that finds, built from the café, and the sketch
explorer, built from the coffee cart, each with all that stands on it at once; the windows each page
is held to; and what of a page falls short of a small screen there; and how to draw a page once
more, from what its command gave it alone."""

from __future__ import annotations

import contextlib
import io
import webbrowser
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from tests import product_development_world as pd
from tests import test_product_development_all_pictures as every
from tests import test_product_development_explore as cart
from tests import test_product_development_picture_purposes as purposes
from tests import test_product_development_pictures_page as pictures
from tests.in_process import route_pkit
from tests.product_development_field_place import BAR, LEVER, data, lay
from tests.product_development_models import (
    GAGGIA,
    LIST_FILE,
    PICTURES_FILE,
    models,
    said_of,
    side,
    with_models,
)
from tests.product_development_viewer import PRODUCT, REPORT, Viewer
from tests.product_development_world import DECIDED, World, ok, write
from tests.test_product_development_sketch_page_sizes import FINGER, Shown, Window

#: The windows each page is held to (ADR-128 point 6): a small phone held upright and sideways, and
#: a wide one a mouse points in. A sketch's share of the window is not asked here.
WINDOWS = {
    "phone": Window(360, 740, True, 0),
    "phone-sideways": Window(780, 340, True, 0),
    "wide": Window(1200, 800, False, 0),
}

#: Words no line of a phone holds.
LONG = "lever-" * 30

#: One word no line of a phone holds, with nowhere to break it.
UNBROKEN = "lever" * 40

#: What the coffee stand takes after, in a field place of its product.
SHOP = f"{cart.CART}--fp-001-corner-shop"
BELL = f"{SHOP}--ut-001"

#: On whose word a picture shows a model, and the day.
SAID = {"by": pd.PERSON, "on": "2026-12-12"}


#: The module that draws each page, as the page's command holds it.
DRAWS = {
    "pictures": pd.SCRIPT["research_show_pictures"].pictures_page,
    "all-pictures": pd.SCRIPT["research_show_pictures"].all_pictures_page,
    "places": pd.SCRIPT["place_show"].places_page,
    "explorer": pd.SCRIPT["explore"].explorer_page,
}


@contextlib.contextmanager
def drawn() -> Iterator[dict[str, Callable[[], str]]]:
    """While pages are built, how to draw each once more from what its command gave it, by the
    page's name."""
    again: dict[str, Callable[[], str]] = {}

    def kept(name: str, draw: Callable[..., str]) -> Callable[..., str]:
        def of(*given: Any, **named: Any) -> str:
            again[name] = lambda: draw(*given, **named)
            return draw(*given, **named)

        return of

    with pytest.MonkeyPatch.context() as patch:
        for name, module in DRAWS.items():
            patch.setattr(module, "of", kept(name, module.of))
        yield again


def pages(root: Path) -> dict[str, str]:
    """Each page laid out in advance, by the name its own style has, built in projects under
    `root`: both that only show, and the one that finds."""
    with pytest.MonkeyPatch.context() as patch:
        of_a_report = _page_of_pictures(_world(root / "pictures", patch))
    with pytest.MonkeyPatch.context() as patch:
        of_places = _page_of_places(_world(root / "places", patch))
    with pytest.MonkeyPatch.context() as patch:
        of_all = _page_of_all_pictures(_world(root / "all-pictures", patch), patch)
    return {"pictures": of_a_report, "places": of_places, "all-pictures": of_all}


def _world(root: Path, patch: pytest.MonkeyPatch) -> World:
    patch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    patch.setattr(webbrowser, "open", lambda _: True)
    pd.project(root)
    patch.chdir(root)
    return World(root, route_pkit(patch, pd.LIB["backbone"], Viewer()))


def _page_of_pictures(here: World) -> str:
    """Numbers and none, what a thing was for, which models a picture shows, a warning, more
    sentences of the report than stand open, a new description that waits, a picture nobody looked
    at, one linked, and one with no file here."""
    pictures.with_places(here)
    place = data()
    place["name"] = LONG
    lay(here, place)
    named = models()
    named["models"][1]["name"] = LONG
    write(here.root, LIST_FILE, named)
    pictures.report_says(
        here, " ".join(f"{LONG} {number} was long {{story}}." for number in range(1, 6))
    )
    note = here.read(pictures.NOTE)
    note |= {"question": LONG, "not-found": [LONG]}
    note["pictures"][-1]["caption"] = LONG
    write(here.root, pictures.NOTE, note)
    record = here.read(pictures.RECORD)
    shown = record["pictures"][1]
    shown["page"]["title"] = shown["description"]["title"] = LONG
    shown["description"]["things"][0]["name"] = LONG
    shown["models"] = {"shows": [{"model": GAGGIA, "from": "page"}]} | SAID
    record["pictures"][2]["models"] = {"shows": "not-said"} | SAID
    write(here.root, pictures.RECORD, record)
    ok(here, "research_look_again", f"{REPORT}--pic-005", DECIDED)
    (here.root / pictures.PICTURES / "pic-005.png").unlink()
    return pictures.page_of(here)


class Copying:
    """The imaging library as a page of samples needs it: in this process, with none started."""

    def __init__(self, _limits: Any) -> None:
        pass

    def __enter__(self) -> Copying:
        return self

    def __exit__(self, *_: object) -> None:
        pass

    def copy(self, file: bytes, size: Any) -> Any:
        copied, out = Image.open(io.BytesIO(file)), io.BytesIO()
        copied.thumbnail((size.longer_side, size.longer_side))
        copied.save(out, "WEBP", quality=size.quality)
        made = pd.LIB["page_copies"].picture_copies.Copy
        return made(out.getvalue(), *copied.size)


def _page_of_all_pictures(here: World, patch: pytest.MonkeyPatch) -> str:
    """Two explorations, one with its reports in groups; used things, one with another name; a
    picture of each way to show what was looked for, one nobody looked at, one whose words address
    whoever looks, and one with no file here; and words no line holds wherever one stands."""
    patch.setattr(pd.LIB["page_copies"], "PictureCopies", Copying)
    every.with_many_reports(here)
    file = every.record_of(every.PUMP)
    record = here.read(file)
    shown, warned, unseen = record["pictures"]
    shown["caption"] = shown["description"]["title"] = LONG
    shown["description"]["things"] = purposes.IN_THE_BAR
    shown["description"]["against-looked-for"]["shown"] = "in-part"
    shown["models"] = {"shows": [{"model": GAGGIA, "from": "page"}]} | SAID
    warned["description"]["to-the-viewer"] = {"any": True, "asks": LONG}
    del unseen["description"]
    unseen["not-looked-at"] = {"why": "no-run", "words": LONG, "told": LONG}
    write(here.root, file, record)
    note = here.read(f"{every.FOLDER}/notes/{every.SHARED}.yaml")
    write(here.root, f"{every.FOLDER}/notes/{every.SHARED}.yaml", note | {"question": LONG})
    (here.root / every.folder_of(every.LIGHTS) / "pic-002.png").unlink()
    place = side()
    place["used-things"][0]["other-names"] = [{"name": LONG, "sources": ["lever-manual"]}]
    lay(here, place)
    ok(here, "research_show_pictures", "--product", every.PRODUCT, "--no-open")
    return (here.root / every.PAGE).read_text(encoding="utf-8")


def _page_of_places(here: World) -> str:
    """The models compared, numbers on a picture, a warning, a source with no passage, words written
    anew, and an element that takes after a thing."""
    with_models(here)
    record = here.read(PICTURES_FILE)
    bar, boiler = (each["description"] for each in record["pictures"][:2])
    bar |= {"title": LONG, "things": purposes.IN_THE_BAR}
    boiler["to-the-viewer"] = {"any": True, "asks": LONG}
    write(here.root, PICTURES_FILE, record)
    place = side()
    lever, gauge, *_ = things = place["used-things"]
    lever["name"] = LONG
    lever["purpose"][0] |= {"words": LONG, "sources": ["lever-manual", "lost-page"]}
    lever["field-pictures"] = [{"picture": BAR, "things": ["Brewing lever"]}]
    gauge["field-pictures"] = [{"picture": BAR, "things": ["Steam tap"]}]
    changed = {"changed": ["how-worked"], "by": pd.PERSON, "at": "2026-12-14T10:00:00+01:00"}
    things[5]["history"] = [changed]
    lay(here, place)
    grinder = ("--element", LONG[:-1], "product", "Grinds the beans")
    ok(here, "element_new_together", PRODUCT, *grinder, DECIDED)
    [made] = here.root.glob(f"{pd.LOCATION}/products/{PRODUCT}/{PRODUCT}--el-*.yaml")
    after = (made.stem, LEVER, "--take", LONG, "--models", GAGGIA)
    ok(here, "element_takes_after_new", *after, DECIDED)
    return purposes.places_page(here)


#: A page of the explorer for each kind of thing it shows, and for an address that names none.
EXPLORED = {
    "first": "",
    "history": "history",
    "looks": "looks",
    "element": cart.STAND,
    "element-retired-view": cart.HOUSES,
    "sketch": cart.SKETCH,
    "earlier-version": cart.V1,
    "view": cart.BARISTA_VIEW,
    "view-retired": cart.HOUSES_VIEW,
    "request": cart.FIRST,
    "request-open": cart.OPEN,
    "redraw": cart.NOON,
    "experience": cart.EXPERIENCE,
    "takes-after-link": f"{cart.STAND}:{BELL}",
    "nothing": "nowhere",
}


def explorer(root: Path, words: str = UNBROKEN) -> str:
    """The sketch explorer of the coffee cart, built in a project under `root`, with all it tells
    of: views kept, retired and marked, what nobody described, a note set aside, an annotation, a
    field picture, what an element takes after and what of that a sketcher was given, and `words`
    wherever a person writes some."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(webbrowser, "open", lambda _: True)
        here = pd.world(root, patch)
        cart.with_a_street_sketched(here)
        ok(here, "sketch_note_set_aside", f"{cart.SKETCH}--n1", "--why", words, DECIDED)
        cart.asked_at_noon(here)
        cart.with_views_kept(here)
        for name, more in {
            cart.STAND: {"purpose": words, "how-it-works": words},
            cart.BARISTA_KEPT: {"shows": words, "undescribed": [words, "A lamp"]},
            cart.FIRST: {
                "question": words,
                "field-pictures": [{"picture": f"{cart.CART}--{words}", "words": words}],
                "annotations": [{"number": 1, "words": words}],
            },
            cart.NOON: {"asks": words},
        }.items():
            file = f"{cart.HOME}/{name}.yaml"
            write(here.root, file, {**here.read(file), **more})
        _takes_after(here, words)
        return cart.page_of(here, "--no-open")


def _takes_after(here: World, words: str) -> None:
    """The coffee stand takes after the bell of a corner shop, of which the field says otherwise by
    now; the first request brought two lines on it, and its sketcher did not say that it read
    them."""
    told = {"by": pd.PERSON, "at": "2026-12-12T11:00:00+01:00"}
    states = [{"state": "active", **told}]
    purpose = [said_of(words, "shop-history")]
    bell = {"number": 1, "name": words, "purpose": purpose, "states": states}
    place = {"id": SHOP, "name": "The corner shop", "used-things": [bell], "states": states}
    kind = {"pkit_schema": "product-development:field-place", "schema_version": 1}
    write(here.root, f"{cart.HOME}/{SHOP}.yaml", kind | place)
    after = {
        **{"element": 2, "used-thing": BELL, "take": words, "states": states},
        "said": [{"used-thing": BELL, "purpose": [{"words": "It rang."}]}],
    }
    kind = {"pkit_schema": "product-development:takes-after", "schema_version": 1}
    links = {"id": f"{cart.CART}--takes-after", "links": [after]}
    write(here.root, f"{cart.HOME}/{cart.CART}--takes-after.yaml", kind | links)
    lines = [
        {"part": "purpose", "words": words, "holds-for": words, "of": words, "question": words},
        {"asked": "worked-6", "question": words, "nothing": "not-written-yet"},
    ]
    given = {
        **{"element": 2, "used-thing": BELL, "name": words, "of": words, "take": words},
        "lines": lines,
    }
    kind = {"pkit_schema": "product-development:takes-after-brought", "schema_version": 1}
    brought = {"request": f"[sketch-request:{cart.FIRST}]", "takes-after": [given]}
    file = f"{cart.FIRST}.takes-after.yaml"
    write(here.root, f"{cart.HOME}/{file}", kind | brought)
    request = f"{cart.HOME}/{cart.FIRST}.yaml"
    write(here.root, request, here.read(request) | {"takes-after": file})
    sketch = f"{cart.HOME}/{cart.SKETCH}/{cart.SKETCH}.yaml"
    held = here.read(sketch)
    held["versions"][0]["takes-after-read"] = False
    write(here.root, sketch, held)


#: With every fold open, each thing that `held` selects and that reaches past the window, and each
#: that `pressed` selects and that has less than `least` pixels each way for a finger, with how much
#: it has. A link within a sentence is asked for none, and a number beside a picture for 34 across,
#: since up to seven stand in a row.
_AMISS = """(held, pressed, least) => {
  document.querySelectorAll('details').forEach(each => { each.open = true });
  const laid = what => [...document.querySelectorAll(what)].filter(e => e.getClientRects().length);
  const named = each => `${each.localName}.${each.className.baseVal ?? each.className}`;
  const wide = document.documentElement.clientWidth;
  const past = laid(held).filter(each => !each.closest('.places-scroll *'))
    .filter(each => {
      const { left, right } = each.getBoundingClientRect(); return left < -1 || right > wide + 1; })
    .map(each => `${named(each)} reaches past the window`);
  const room = each => {
    const box = each.getBoundingClientRect(), after = getComputedStyle(each, '::after');
    const more = after.position === 'absolute' ? after : { width: 0, height: 0 };
    return [Math.max(box.width, parseFloat(more.width)), Math.max(box.height, parseFloat(more.height))];
  };
  const inline = each => each.nodeType === Node.TEXT_NODE
    || each.nodeType === Node.ELEMENT_NODE && getComputedStyle(each).display.startsWith('inline');
  const sentence = each => each.localName === 'a' && inline(each) && [...each.parentElement.childNodes]
    .some(other => other !== each && inline(other) && other.textContent.trim());
  const small = laid(pressed).filter(each => !sentence(each)).flatMap(each => {
    const [across, down] = room(each);
    const enough = each.closest('.picture-numbers-place') ? 34 : least;
    return across >= enough - 0.5 && down >= least - 0.5 ? []
      : [`${named(each)} has ${Math.round(across)} by ${Math.round(down)}`];
  });
  return [...new Set([...past, ...small])];
}"""  # noqa: E501 - each line is one step

#: Whatever a person presses. What stands unseen is pressed by its label.
PRESSED = "a, summary, button, label, input:not([type=radio], [type=checkbox])"


def amiss(browser: Any, text: str, window: Window, pressed: str = PRESSED) -> list[str]:
    """What of the page `text` falls short of ADR-128 point 6 in `window`, of all that is on it and
    of what `pressed` selects among what a person presses. Nothing is asked of what a mouse
    presses."""
    shown = Shown(browser.open(text, (window.width, window.height)), window)
    return amiss_in(shown, window, pressed)


def amiss_in(shown: Shown, window: Window, pressed: str = PRESSED) -> list[str]:
    """The same of a page already `shown` in `window`, as it stands."""
    return shown.ask(_AMISS, "body *", pressed, FINGER if window.touched else 0)
