"""product-development's views of a field's models (DEC-014 point 4), as `pkit product place show`
builds them on the page of field places: the table on top, how much is known of each control in each
compared model, leading to both views; one control across the models, piece by piece, with what is
known only of related models, what is missing, its pictures and what is of no compared model; one
model with all its controls and what is still missing; and one model alone, by a tap, in a real
browser, on a phone and on a wide screen, however many models there are and however long their
names, whose words the table never breaks. And on the page of a report's pictures, which models each
picture shows."""

from __future__ import annotations

import base64
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import (
    BAR,
    BOILER,
    GAUGE,
    LEVER,
    ORDER,
    lay,
    with_a_place,
)
from tests.product_development_models import (
    FAEMA,
    GAGGIA,
    LEVERS,
    LIST_FILE,
    MOVED,
    MUSEUM,
    PICTURES_FILE,
    PRESSING,
    PUMP,
    PUMP_PICTURE,
    SHOWED,
    SWITCH,
    models,
    said_of,
    side,
    till,
    with_models,
)
from tests.product_development_pages import WINDOWS, amiss
from tests.product_development_viewer import PICTURES, PRODUCT, REPORT, Viewer
from tests.product_development_world import World, ok, write
from tests.product_development_world import read as read_file
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_pictures_page import drawn
from tests.test_product_development_places_page import (
    in_the_open,
    leads,
    markup_of,
    page_of,
    parts,
    read,
    those,
)

COMPARED = (GAGGIA, FAEMA, MUSEUM)
UNSAFE = "\"></p></details><script>document.title = 'reached'</script><img src=x onerror=alert(1)>"


@pytest.fixture
def bare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A project with no file of the capability's yet."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    return World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))


@pytest.fixture
def here(bare: World) -> World:
    """The café with its models, three of them compared."""
    with_models(bare)
    return bare


def at(root: Any, anchor: str) -> Any:
    """The one part of the page whose id is `anchor`."""
    found = [tag for tag in root.all() if tag.get("id") == anchor]
    assert len(found) == 1, f"the page has {len(found)} parts `{anchor}`"
    return found[0]


def control(root: Any, thing_id: str = PRESSING) -> Any:
    """The section that compares the control `thing_id`."""
    return at(root, f"compared-{thing_id}")


def classed(place: Any, name: str) -> list[Any]:
    """Each tag in `place` of the class `name`."""
    return [tag for tag in place.all() if name in tag.classes]


def piece(root: Any, head: str) -> Any:
    """The part of the control's section under the heading `head`."""
    found = [
        each
        for each in classed(control(root), "places-piece")
        if head == read(those(each, "h4")[0])
    ]
    assert len(found) == 1, f"{len(found)} pieces stand under `{head}`"
    return found[0]


def cells(place: Any) -> dict[str, Any]:
    """Each model's own part of `place`, by the model's id, in the page's order."""
    return {
        leads(classed(each, "places-name")[0]).popitem()[1].removeprefix("#"): each
        for each in classed(place, "places-cell")
    }


def apart(place: Any) -> dict[str, Any]:
    """What is of no compared model, by the reason."""
    return {read(those(each, "h4")[0]): each for each in classed(place, "places-apart")}


# --- the table --------------------------------------------------------------------------------


def test_the_table_counts_each_control_in_each_compared_model_and_leads_to_both_views(
    here: World,
) -> None:
    root = markup_of(here)
    tables = those(root, "table")
    assert len(tables) == 1
    head, *lines = those(tables[0], "tr")
    assert leads(head) == {
        "Gaggia Classica": f"#{GAGGIA}",
        "Faema E61": f"#{FAEMA}",
        "The E61 in the museum": f"#{MUSEUM}",
    }
    names = [read(those(each, "th")[0]) for each in lines]
    assert names == [
        "Brewing lever",
        "Boiler pressure gauge",
        "The called order",
        "Pressing the water",
    ]
    counted = [
        [" ".join(read(cell).split()).replace(" ,", ",") for cell in those(each, "td")]
        for each in lines
    ]
    assert counted[0] == ["0 of 4", "0 of 4", "0 of 4"]
    assert counted[3] == ["1 of 3", "2 of 4", "1 of 4, 2 in general"]
    looks = [cell.classes[-1] for cell in those(lines[3], "td")]
    assert looks == ["places-known-some"] * 3
    for thing_id, each in zip((LEVER, GAUGE, ORDER, PRESSING), lines, strict=True):
        assert set(leads(each).values()) == {f"#compared-{thing_id}"}
        control(root, thing_id)
    for model_id in COMPARED:
        at(root, model_id)


def test_the_views_stand_before_the_places_and_every_way_on_the_page_leads_somewhere(
    here: World,
) -> None:
    root = markup_of(here)
    heads = [read(each) for each in those(root, "h2")]
    assert heads[:5] == [
        "What is known, control by control",
        "By control",
        "By model",
        "By place",
        "The barista's side",
    ]
    ids = [tag.get("id") for tag in root.all() if tag.has("id")]
    assert len(ids) == len(set(ids))
    led = {each for each in leads(root).values() if each.startswith("#")}
    assert {each.removeprefix("#") for each in led} <= set(ids)


# --- by control -------------------------------------------------------------------------------


def test_a_control_says_its_purpose_its_names_and_how_its_pieces_worked_together(
    here: World,
) -> None:
    section = control(markup_of(here))
    shown = in_the_open(section)
    assert "It pressed the water through the coffee. Model not said" in shown
    [also] = classed(section, "places-also")
    names = [read(those(each, "p")[0]) for each in those(also, "li")]
    assert names == ["Group (the trade's word)", "The lever group ( Gaggia Classica )"]
    names = those(section, "bdi")
    assert "Gaggia Classica" in [read(each) for each in names]
    [steps] = [each for each in those(section, "ol") if "places-steps" in each.classes]
    assert [read(each) for each in those(steps, "li")] == [
        "The barista moved a lever or a switch. Not reviewed",
        "The water was pressed through the coffee. Not reviewed",
    ]
    assert "In the guide's words" in shown and "Written anew" not in shown


def test_an_explanation_says_what_it_draws_on_that_was_written_anew_since(here: World) -> None:
    place = side()
    place["used-things"][5]["history"] = [
        {"changed": ["how-worked"], "by": pd.PERSON, "at": "2026-12-14T10:00:00+01:00"}
    ]
    lay(here, place)
    shown = in_the_open(control(markup_of(here)))
    assert "Written anew since this was explained" in shown
    assert "how it was worked or ran, of What the barista moved" in shown


def test_each_piece_stands_in_its_order_with_the_models_it_knows_beside_one_another(
    here: World,
) -> None:
    root = markup_of(here)
    heads = [read(those(each, "h4")[0]) for each in classed(control(root), "places-piece")]
    assert heads == [
        "1. What the barista moved",
        "2. The pump",
        "3. What showed the pressure",
        "The whole of it",
    ]
    known = {head: list(cells(piece(root, head))) for head in heads}
    assert known == {
        "1. What the barista moved": list(COMPARED),
        "2. The pump": list(COMPARED),
        "3. What showed the pressure": [],
        "The whole of it": [FAEMA, MUSEUM],
    }
    moved = cells(piece(root, "1. What the barista moved"))
    worked = parts(moved[GAGGIA])["How it was worked or ran"]
    assert in_the_open(worked) == "A long lever was pulled down. Not reviewed"
    assert "A switch was turned." in read(moved[FAEMA])
    assert "A switch was turned." not in read(moved[GAGGIA])
    assert "At The till" in in_the_open(piece(root, "2. The pump"))


def test_what_is_known_of_a_related_model_says_of_which_and_what_it_is_to_this_one(
    here: World,
) -> None:
    root = markup_of(here)
    moved = cells(piece(root, "1. What the barista moved"))
    assert (
        "Known of Faema E61 in general Not known whether this one had it "
        "The tie between them is not judged A switch was turned." in in_the_open(moved[MUSEUM])
    )
    assert "Known of Pump switch , which was built in The switch clicked." in in_the_open(
        moved[FAEMA]
    )
    assert "Known of" not in in_the_open(moved[FAEMA]).partition("What it acted on")[0]
    whole = cells(piece(root, "The whole of it"))
    seen = "Seen in one of them, The E61 in the museum Its seal leaked."
    assert seen in in_the_open(whole[FAEMA])


def test_what_is_missing_beside_what_is_known_is_one_folded_line_with_each_reason(
    here: World,
) -> None:
    root = markup_of(here)
    pump = cells(piece(root, "2. The pump"))
    assert in_the_open(pump[GAGGIA]) == "Gaggia Classica Does not apply"
    assert in_the_open(pump[FAEMA]).endswith("Still missing: 3 things")
    lacks = [read(each) for each in classed(pump[FAEMA], "places-lacks")]
    assert lacks == ["Not written yet what it acted on, what showed the effect, what went wrong"]
    moved = cells(piece(root, "1. What the barista moved"))
    assert [read(each) for each in classed(moved[GAGGIA], "places-lacks")] == [
        "Not written yet what it acted on",
        "Not found what showed the effect",
    ]


def test_what_is_known_of_a_related_model_is_no_gap_beside_it(here: World) -> None:
    root = markup_of(here)
    moved = cells(piece(root, "1. What the barista moved"))
    lacks = [read(each) for each in classed(moved[MUSEUM], "places-lacks")]
    assert lacks == ["Not written yet what it acted on, what showed the effect, what went wrong"]


def test_the_models_nothing_is_known_of_share_one_line_that_opens_why(here: World) -> None:
    root = markup_of(here)
    showed = piece(root, "3. What showed the pressure")
    [nothing] = classed(showed, "places-nothing")
    assert in_the_open(nothing) == (
        "Nothing known yet: Gaggia Classica , Faema E61 , The E61 in the museum"
    )
    assert "Faema E61 Not asked yet what showed the effect Not written yet what went wrong" in (
        read(nothing)
    )
    [whole] = classed(piece(root, "The whole of it"), "places-nothing")
    assert in_the_open(whole) == "Nothing known yet: Gaggia Classica"


def test_a_purpose_said_above_the_models_is_not_said_again_at_one(here: World) -> None:
    place = side()
    place["used-things"][5]["purpose"] = [
        said_of("It started the water.", "switch-leaflet", SWITCH)
    ]
    lay(here, place)
    moved = piece(markup_of(here), "1. What the barista moved")
    assert read(moved).count("It started the water.") == 1
    assert "It started the water." in in_the_open(moved)


def test_a_picture_stands_whole_at_its_piece_and_its_model_with_the_pieces_name(
    here: World,
) -> None:
    root = markup_of(here)
    moved = cells(piece(root, "1. What the barista moved"))
    for model_id in (GAGGIA, FAEMA):
        [figure] = those(moved[model_id], "figure")
        assert "What the barista moved" in in_the_open(figure)
        assert f"#{BAR}" in leads(figure).values()
        [image] = [tag for tag in those(figure, "span") if tag.get("role") == "img"]
        assert image.get("style") == "--places-ratio:60/40"
        told = parts(figure)
        assert "all rights reserved" in told["Its licence"].words
    assert those(moved[MUSEUM], "figure") == []
    [small] = [tag for tag in those(moved[MUSEUM], "a") if "places-small" in tag.classes]
    assert "Known of Faema E61 in general" in read(small)
    assert "No picture is said to show this" in read(cells(piece(root, "2. The pump"))[FAEMA])


def test_a_picture_of_a_related_model_stands_whole_once_at_a_piece(here: World) -> None:
    pictures = read_file(here.root, PICTURES_FILE)
    pictures["pictures"][0]["models"]["shows"] = [{"model": LEVERS, "from": "caption"}]
    write(here.root, PICTURES_FILE, pictures)
    listed = models()
    listed["models"][3]["ties"][0]["model"] = LEVERS
    write(here.root, LIST_FILE, listed)
    moved = piece(markup_of(here), "1. What the barista moved")
    assert those(cells(moved)[FAEMA], "figure") == []
    [figure] = those(moved, "figure")
    assert "Known of Lever machines in general" in in_the_open(figure)
    [whole] = those(cells(moved)[GAGGIA], "figure")
    assert whole is figure
    [small] = [tag for tag in those(cells(moved)[MUSEUM], "a") if "places-small" in tag.classes]
    assert "Known of Lever machines in general" in read(small)


def test_a_piece_no_picture_shows_says_so(here: World) -> None:
    place = side()
    del place["used-things"][6]["field-pictures"]
    lay(here, place)
    root = markup_of(here)
    assert in_the_open(piece(root, "3. What showed the pressure")).endswith(
        "No picture shows this."
    )
    assert "No picture shows this" not in read(piece(root, "1. What the barista moved"))


def test_what_is_of_no_compared_model_stands_at_the_end_with_why(here: World) -> None:
    groups = apart(control(markup_of(here)))
    assert list(groups) == [
        "Said of no named model",
        "Which model: not asked yet",
        "Of models not compared",
    ]
    said, waits, others = groups.values()
    assert f"#{BOILER}" in leads(said).values()
    assert f"#{PUMP_PICTURE}" in leads(waits).values()
    shown = in_the_open(others)
    assert "It was worked with one hand. Which model: The machine of the old bar" in shown
    assert "Above already, at the models they belong with: 3 statements." in shown
    assert "The switch clicked." not in read(others)


def test_a_piece_set_aside_or_not_held_says_so_in_its_place(here: World) -> None:
    pump = till()
    pump["used-things"][0]["states"].append(
        {"state": "set-aside", "why": "double", "by": pd.PERSON, "at": "2026-12-13T10:00:00+01:00"}
    )
    lay(here, pump)
    place = side()
    place["used-things"][4]["pieces"].append(f"{PUMP[:-3]}009")
    lay(here, place)
    root = markup_of(here)
    assert "It was set aside, and this control still names it" in in_the_open(
        piece(root, "2. The pump")
    )
    assert "The product does not hold it" in in_the_open(piece(root, f"4. C{PUMP[1:-3]}009"))
    assert "Nobody touched it" not in read(control(root))
    assert "Set aside the whole piece" in in_the_open(at(root, FAEMA))


def test_the_card_of_a_thing_leads_to_where_it_is_compared(here: World) -> None:
    root = markup_of(here)
    for thing_id in (PRESSING, MOVED, PUMP, SHOWED):
        assert f"#compared-{PRESSING}" in leads(at(root, thing_id)).values()
    made_of = parts(at(root, PRESSING))["What it was made of"]
    assert list(leads(made_of).values()) == [f"#{MOVED}", f"#{PUMP}", f"#{SHOWED}"]
    assert "How it was worked or ran" not in parts(at(root, PRESSING))


# --- by model ---------------------------------------------------------------------------------


def test_a_model_says_what_it_is_and_how_it_belongs_with_others_each_with_its_source(
    here: World,
) -> None:
    faema = at(markup_of(here), FAEMA)
    shown = in_the_open(faema)
    assert shown.startswith("Faema E61 A type. Known over all controls: ")
    assert "The E61 in the museum is one of Faema E61 . 1 source" in shown
    assert "Pump switch was built into Faema E61 . 1 source" in shown
    assert "Our E61, a Faema of 1961" in read(faema)


def test_a_model_holds_all_its_controls_with_what_is_said_and_what_is_still_missing(
    here: World,
) -> None:
    faema = at(markup_of(here), FAEMA)
    by_control = {
        read(those(each, "h4")[0]): in_the_open(each)
        for each in classed(faema, "places-by-control")
    }
    assert list(by_control) == [
        "Brewing lever",
        "Boiler pressure gauge",
        "The called order",
        "Pressing the water",
    ]
    pressing = by_control["Pressing the water"]
    assert "2 of 4." not in pressing and "2 of 4" in pressing
    assert "Seen in one of them, The E61 in the museum Its seal leaked." in pressing
    assert "1. What the barista moved How it was worked or ran A switch was turned." in pressing
    assert "2. The pump What it was for It pushed the water." in pressing
    assert by_control["The called order"].endswith("Nothing is said of it here.")
    related, missing = (
        [in_the_open(line) for line in each.tags if f"#compared-{PRESSING}" in leads(line).values()]
        for each in those(faema, "ul")
        if "places-missing" in each.classes
    )
    assert "Known only of related models" in in_the_open(faema)
    assert related == [
        "Pressing the water What the barista moved What it acted on, what showed the effect"
    ]
    assert missing == [
        "Pressing the water "
        "What the barista moved Not found what went wrong "
        "The pump Not written yet what it acted on, what showed the effect, what went wrong "
        "What showed the pressure Not asked yet what showed the effect "
        "Not written yet what went wrong "
        "The whole of it Not written yet what went wrong"
    ]


# --- fewer models -----------------------------------------------------------------------------


def compare(here: World, *model_ids: str) -> None:
    """Have `model_ids` compared, and no other."""
    listed = models()
    for each in listed["models"]:
        each["compared"] = each["id"] in model_ids
    write(here.root, LIST_FILE, listed)


def test_where_no_model_is_compared_the_card_says_how_the_pieces_worked_together(
    here: World,
) -> None:
    compare(here)
    root = markup_of(here)
    assert those(root, "table") == [] and "By control" not in read(root)
    card = parts(at(root, PRESSING))
    assert "How its pieces worked together" in card
    told = card["How its pieces worked together"]
    assert "The barista moved a lever or a switch." in read(told)


def test_one_compared_model_has_nothing_to_choose(here: World) -> None:
    compare(here, FAEMA)
    root = markup_of(here)
    assert those(root, "input") == []
    assert list(cells(piece(root, "2. The pump"))) == [FAEMA]


# --- what it may do ---------------------------------------------------------------------------


def test_every_word_is_text_and_each_pictures_bytes_stand_twice_at_the_most(here: World) -> None:
    listed = models()
    for each in listed["models"]:
        each["name"] = UNSAFE
    write(here.root, LIST_FILE, listed)
    place = side()
    pressing = place["used-things"][4]
    pressing["name"] = pressing["worked-together"][0] = UNSAFE
    pressing["other-names"][0]["name"] = UNSAFE
    lay(here, place)
    text = page_of(here)
    tags = list(pd.LIB["markup"].read(text).root.all())
    assert not {tag.name for tag in tags} & {"script", "link", "iframe", "form"}
    assert not [name for tag in tags for name in tag.attributes if name.startswith("on")]
    assert all(tag.get("src").startswith("data:image/") for tag in tags if tag.has("src"))
    assert text.count(base64.b64encode(drawn(1)).decode()) == 2


# --- in a browser -----------------------------------------------------------------------------


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module, since its start is slow."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as browser:
        yield browser


#: What of the views is laid out: the models whose own parts are, and whether anything is said of no
#: compared model.
SEEN = """() => {
  const seen = (each) => each.getClientRects().length > 0;
  const cells = [...document.querySelectorAll('.places-cell .places-name a')].filter(seen);
  const nothing = [...document.querySelectorAll('.places-nothing summary')].filter(seen);
  const own = [...document.querySelectorAll('.places-board-tinted')].filter(seen);
  return { cells: [...new Set(cells.map(each => each.hash.slice(1)))],
           sections: own.map(each => each.id),
           nothing: [...new Set(nothing.map(each => each.innerText.trim()))].sort(),
           columns: [...document.querySelectorAll('thead a')].filter(seen).length,
           apart: [...document.querySelectorAll('.places-apart')].some(seen),
           controls: [...document.querySelectorAll('[id^="compared-"]')].filter(seen).length };
}"""

TAP = """(words) => {
  const seen = [...document.querySelectorAll('label')].filter(each => each.getClientRects().length);
  seen.find(each => each.textContent.includes(words)).click();
}"""


@pytest.mark.parametrize("wide", [360, 1200])
def test_a_tap_shows_one_model_alone_and_another_all_of_them_again(
    here: World, shared: Any, wide: int
) -> None:
    page = shared.open(page_of(here), (wide, 740))
    every = page.ask(SEEN)
    assert every == {
        "cells": list(COMPARED),
        "sections": list(COMPARED),
        "nothing": [
            "Nothing known yet: Gaggia Classica",
            "Nothing known yet: Gaggia Classica, Faema E61, The E61 in the museum",
        ],
        "columns": 3,
        "apart": True,
        "controls": 4,
    }
    page.ask(TAP, "Faema E61")
    assert page.ask(SEEN) == {
        "cells": [FAEMA],
        "sections": [FAEMA],
        "nothing": ["Nothing known yet: Faema E61"],
        "columns": 1,
        "apart": False,
        "controls": 4,
    }
    page.ask(TAP, "Show all models")
    assert page.ask(SEEN) == every
    assert page.tried == [] and page.messages == []


def test_the_way_back_to_all_models_has_room_for_a_finger(here: World, shared: Any) -> None:
    every, one = ('id="places-only-every" checked', 'id="places-only-2"')
    text = page_of(here)
    assert text.count(every) == text.count(one) == 1
    alone = text.replace(every, every.removesuffix(" checked")).replace(one, f"{one} checked")
    for window in WINDOWS.values():
        assert amiss(shared, alone, window) == []
    page = shared.open(alone, (360, 740))
    assert page.ask(SEEN)["sections"] == [FAEMA]


@pytest.mark.parametrize("wide", [360, 780, 1200])
def test_the_models_stand_beside_one_another_where_there_is_room(
    here: World, shared: Any, wide: int
) -> None:
    page = shared.open(page_of(here), (wide, 740))
    assert page.ask("() => document.querySelectorAll('.places-cells').length") > 0
    lefts = page.ask(
        "() => new Set([...document.querySelector('.places-cells').children]"
        ".map(each => Math.round(each.getBoundingClientRect().left))).size"
    )
    assert lefts == (3 if wide == 1200 else 1)
    ratios = page.ask(
        "() => [...document.querySelectorAll('.places-whole')]"
        ".map(each => each.getBoundingClientRect())"
        ".map(box => Math.round(100 * box.width / box.height))"
    )
    assert ratios and set(ratios) == {150}


def _with_long_names(here: World) -> None:
    listed = models()
    for number, each in enumerate(listed["models"][:5]):
        each["name"] = f"{number} " + "The coffee machine of the old station bar " * 3
        each["compared"] = True
    listed["models"][1]["name"] = "g" * 120
    write(here.root, LIST_FILE, listed)
    place = side()
    for each in place["used-things"]:
        each["name"] = "What the barista moved to press the water " * 3
    place["used-things"][5]["how-worked"][0]["words"] = "lever-" * 40
    lay(here, place)


def _with_twelve_controls_and_six_models(here: World) -> None:
    listed = models()
    semiautomatic = {"id": f"{PRODUCT}--mo-008-semiautomatic", "name": "Semiautomatic machines"}
    listed["models"].append({**listed["models"][0], **semiautomatic})
    for each in listed["models"]:
        each["compared"] = True
    write(here.root, LIST_FILE, listed)
    place = side()
    for number in range(8, 17):
        order = {**place["used-things"][2], "number": number, "name": f"Order {number}"}
        place["used-things"].append(order)
    lay(here, place)


def _with_words_from_right_to_left(here: World) -> None:
    listed = models()
    for each in listed["models"]:
        each["name"] = "מכונת הקפה הישנה"
    write(here.root, LIST_FILE, listed)
    place = side()
    for each in place["used-things"]:
        each["name"] = "הלחץ על המים"
    lay(here, place)


#: Each pair of the parts of the views that stand side by side or one under another, and lie over
#: each other; and each part that reaches out of the window but in the table.
AMISS = """() => {
  document.querySelectorAll('details').forEach(each => { each.open = true });
  const found = [];
  const box = (each) => each.getBoundingClientRect();
  const rows = '.places-cells, .places-choose, .places-board, .base-box, .places-cell, tr';
  for (const row of document.querySelectorAll(rows)) {
    const inside = [...row.children].filter(each => each.getClientRects().length);
    inside.forEach((one, at) => inside.slice(at + 1).forEach(other => {
      const [a, b] = [box(one), box(other)];
      const wide = Math.min(a.right, b.right) - Math.max(a.left, b.left);
      const high = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      if (wide > 1 && high > 1) found.push([one.className, other.className, wide, high]);
    }));
  }
  for (const each of document.querySelectorAll('main *')) {
    if (each.closest('.places-scroll') || !each.getClientRects().length) continue;
    if (box(each).right > document.documentElement.clientWidth + 1) found.push(each.className);
  }
  return found;
}"""


#: Each word of the table that stands on more than one line.
BROKEN = """() => {
  const broken = [];
  for (const each of document.querySelectorAll('.places-scroll a')) {
    const words = document.createTreeWalker(each, NodeFilter.SHOW_TEXT);
    while (words.nextNode()) {
      for (const word of words.currentNode.data.matchAll(/[^\\s]+/g)) {
        const range = document.createRange();
        range.setStart(words.currentNode, word.index);
        range.setEnd(words.currentNode, word.index + word[0].length);
        const tops = [...range.getClientRects()].map(box => Math.round(box.top));
        if (new Set(tops).size > 1) broken.push(word[0]);
      }
    }
  }
  return broken;
}"""


_CHANGES = (_with_long_names, _with_twelve_controls_and_six_models, _with_words_from_right_to_left)


@pytest.mark.parametrize("window", WINDOWS.values(), ids=WINDOWS)
@pytest.mark.parametrize("change", _CHANGES)
def test_the_views_work_on_a_phone_however_many_models_there_are_and_however_long_their_names(
    here: World, shared: Any, change: Callable[[World], None], window: Any
) -> None:
    change(here)
    assert amiss(shared, page_of(here), window) == []


@pytest.mark.parametrize("wide", [360, 1200])
@pytest.mark.parametrize("change", _CHANGES)
def test_nothing_lies_over_anything_and_the_table_alone_scrolls_to_the_side(
    here: World, shared: Any, change: Callable[[World], None], wide: int
) -> None:
    change(here)
    page = shared.open(page_of(here), (wide, 740))
    assert page.ask("() => document.querySelectorAll('.places-scroll').length") == 1
    assert page.ask(AMISS) == []
    assert page.ask("() => document.documentElement.scrollWidth") <= wide
    assert {word.lower() for word in page.ask(BROKEN)} <= {"g" * 120}, "a word no line holds"
    left, width = page.ask(
        """() => {
          const table = document.querySelector('.places-scroll');
          table.scrollLeft = 9999;
          const name = document.querySelector('tbody th').getBoundingClientRect();
          return [name.left, name.width];
        }"""
    )
    assert 0 <= left < 60 and width < wide / 2


# --- the page of a report's pictures ----------------------------------------------------------


def pictures_page(here: World) -> Any:
    """The markup of the page of the report's pictures."""
    ok(here, "research_show_pictures", REPORT, "--no-open")
    text = (here.root / PICTURES / f"{REPORT}.html").read_text(encoding="utf-8")
    return pd.LIB["markup"].read(text).root


def test_the_page_of_a_reports_pictures_says_which_model_each_shows(here: World) -> None:
    root = pictures_page(here)
    [tiles] = classed(root, "pictures-tiles")
    small = {each.get("href"): read(each) for each in those(tiles, "a")}
    models = {
        "#pic-001": "Gaggia Classica; Faema E61",
        "#pic-002": "Model not said",
        "#pic-003": "Which model: not asked yet",
    }
    assert small.keys() == models.keys()
    assert all(models[picture] in words for picture, words in small.items()), small
    headers = {
        each.get("id"): in_the_open(those(each, "header")[0]) for each in those(root, "article")
    }
    assert (
        "Which model it shows: Gaggia Classica, by its caption; Faema E61, by a maker's"
        in (headers["pic-001"])
    )
    assert "Which model it shows: model not said, on the word of" in headers["pic-002"]
    assert "Which model it shows: not asked yet" in headers["pic-003"]


def test_the_page_of_pictures_asks_of_no_model_where_the_product_has_none(bare: World) -> None:
    with_a_place(bare)
    root = pictures_page(bare)
    assert "Which model" not in read(root) and "Model not said" not in read(root)
