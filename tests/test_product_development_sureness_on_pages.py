"""How sure each line of a field place is, on the page of field places (product-development DEC-017
point 5; DEC-012 point 6), in the comparison of models (DEC-014 point 4) and on the card of a
picture: each state beside what it is of, opening the passages; the person's why where they kept a
line against its review; what they left out, beside its part; a contested line that makes no row
known and is missing as such; the same told by `show`; and the page whole on a phone, with every
state on it, and what is open plain to see there without its colour."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_every_state as every
from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_every_state import every_state, with_every_state
from tests.product_development_field_place import GAUGE, LEVER, PASSAGES, PLACE, lay
from tests.product_development_models import (
    FAEMA,
    GAGGIA,
    LEVERS,
    MOVED,
    PICTURES_FILE,
    PRESSING,
    TILL,
    said_of,
)
from tests.product_development_pages import LONG, WINDOWS, amiss
from tests.product_development_place_review import reviewed
from tests.product_development_viewer import PICTURES, PRODUCT, REPORT, Viewer
from tests.product_development_world import World, ok, write
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_comparison_page import cells, classed, control, piece
from tests.test_product_development_field_comparison import control as compared
from tests.test_product_development_places_page import (
    account,
    at,
    in_the_open,
    leads,
    markup_of,
    page_of,
    parts,
    read,
    statements,
    those,
)

MOVED_HEAD = "1. What the barista moved"
UNREAD = f"{every.UNREAD} passages not read"


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    world = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_every_state(world)
    return world


def sure(part: Any) -> list[str]:
    """What the line that opens each statement of a part says."""
    return [said for _, said in statements(part)]


# --- beside each statement and mark ---------------------------------------------------------------


def test_each_statement_says_how_sure_it_is_and_opens_its_passages(here: World) -> None:
    lever = parts(at(markup_of(here), LEVER))
    assert sure(lever["What it was for"]) == ["On 2 sites"]
    assert sure(lever["How it was worked or ran"]) == ["Sources disagree"] * 2
    assert sure(lever["What it acted on"]) == ["No source that counts"]
    assert sure(lever["What went wrong"]) == ["Not reviewed"]
    [fold] = those(lever["What went wrong"], "details")
    assert [each.words for each in those(fold, "blockquote")] == [PASSAGES["repair-notes"]]


def test_what_the_review_quoted_is_marked_in_its_passage_and_nothing_where_it_quoted_none(
    here: World,
) -> None:
    lever = parts(at(markup_of(here), LEVER))
    marked = those(lever["What it was for"], "mark")
    assert marked and all(each.words in " ".join(PASSAGES.values()) for each in marked)
    assert those(lever["What went wrong"], "mark") == []


def test_a_statement_says_how_many_passages_were_not_read_for_it(here: World) -> None:
    worked = parts(at(markup_of(here), MOVED))["How it was worked or ran"]
    assert sure(worked) == [*[f"On one site {UNREAD}"] * 2, f"Contested {UNREAD}"]


def test_a_step_another_name_and_the_account_say_it_too(here: World) -> None:
    root = markup_of(here)
    steps = account(root, PLACE)["How the work ran"]
    assert set(sure(steps)) == {"On one site"}
    [also] = classed(at(root, PRESSING), "places-also")
    assert sure(also) == ["On one site"] * 2


def test_a_mark_says_it_where_it_needs_a_look_and_opens_why_it_was_kept(here: World) -> None:
    root = markup_of(here)
    assert in_the_open(parts(at(root, LEVER))["What showed the effect"]) == "Not found"
    wrong = parts(at(root, GAUGE))["What went wrong"]
    assert in_the_open(wrong) == "Not found Contested Why it was kept"
    assert every.KEPT_MARK in read(wrong)
    shown = in_the_open(parts(at(root, MOVED))["What showed the effect"])
    assert f"Not found {UNREAD} Which model: Gaggia Classica" in shown


def test_a_contested_line_opens_the_persons_why_before_its_passages(here: World) -> None:
    worked = parts(at(markup_of(here), MOVED))["How it was worked or ran"]
    [*others, contested] = those(worked, "details")
    told = read(contested)
    assert f"Why it was kept all the same {every.KEPT_LEVER} On the word of {pd.PERSON}" in told
    assert told.index(every.KEPT_LEVER) < told.index("The Classica is a lever machine")
    assert not any("Why it was kept" in read(each) for each in others)


def test_how_pieces_worked_together_is_as_sure_as_the_least_sure_it_rests_on(here: World) -> None:
    [steps] = classed(control(markup_of(here)), "places-steps")
    assert [read(each).endswith(f"Contested {UNREAD}") for each in those(steps, "li")] == [True] * 2


def test_a_place_nobody_reviewed_reads_so_on_each_line(here: World) -> None:
    (here.root / f"{pd.LOCATION}/products/{PRODUCT}/{PLACE}.fact-review.yaml").unlink()
    lever = parts(at(markup_of(here), LEVER))
    assert sure(lever["How it was worked or ran"]) == ["Not reviewed"] * 2
    assert in_the_open(lever["What showed the effect"]) == "Not found Not reviewed"


# --- what was left out ----------------------------------------------------------------------------


def test_what_was_left_out_stands_in_the_open_beside_its_part_with_the_persons_why(
    here: World,
) -> None:
    root = markup_of(here)
    steps, wrong = (
        account(root, PLACE)["How the work ran"],
        parts(at(root, LEVER))["What went wrong"],
    )
    for part, words in ((steps, every.LEFT_OUT_STEP), (wrong, every.LEFT_OUT_LEVER)):
        left = f"Left out here {words} Why: {every.WHY_LEFT_OUT} On the word of {pd.PERSON}"
        assert left in in_the_open(part)
    assert "Left out" not in read(parts(at(root, LEVER))["What it was for"])


def test_what_was_left_out_of_a_part_that_holds_nothing_has_the_part_shown(here: World) -> None:
    place = every_state()
    place["used-things"][4]["left-out"] += every.left_out("acted-on", "The seal held the water.")
    lay(here, place)
    told = parts(at(markup_of(here), PRESSING))
    assert "What it acted on" in told
    shown = in_the_open(told["What it acted on"])
    assert shown.startswith("Not written yet Left out here The seal held the water.")


def test_a_control_says_once_above_the_models_what_was_left_out_of_each_part(here: World) -> None:
    lever = control(markup_of(here), LEVER)
    assert in_the_open(lever).count(f"Left out of what went wrong {every.LEFT_OUT_LEVER}") == 1
    assert every.LEFT_OUT_TOGETHER in in_the_open(control(markup_of(here)))


def test_a_model_says_what_was_left_out_of_a_part_it_shows(here: World) -> None:
    place = every_state()
    place["used-things"][5]["left-out"] = every.left_out("how-worked", "It took both hands.")
    lay(here, place)
    root = markup_of(here)
    assert "Left out of how it was worked or ran It took both hands." in read(at(root, FAEMA))
    assert "both hands" in in_the_open(piece(root, MOVED_HEAD))


# --- the comparison -------------------------------------------------------------------------------


def test_a_contested_line_makes_no_row_known_and_is_missing_as_contested(here: World) -> None:
    found = compared(here)
    assert str(found.counted(GAGGIA)) == "0 of 3, 1 in general"
    missing = {(each.piece.id, each.part): each for each in found.missing(GAGGIA) if each.piece}
    assert missing[MOVED, "how-worked"].why == "contested"
    reviewed(here, PLACE)
    assert str(compared(here).counted(GAGGIA)) == "1 of 3"


def test_the_page_counts_and_lists_a_contested_line_so_and_still_shows_it(here: World) -> None:
    root = markup_of(here)
    row = next(each for each in those(root, "tr") if "Pressing the water" in read(each))
    assert read(those(row, "td")[0]).replace(" ,", ",") == "0 of 3, 1 in general"
    gaggia = cells(piece(root, MOVED_HEAD))[GAGGIA]
    assert "A long lever was pulled down. Contested" in in_the_open(gaggia)
    lacks = [read(each) for each in classed(gaggia, "places-lacks")]
    assert lacks[0] == "Contested how it was worked or ran"
    [missing] = [each for each in classed(at(root, GAGGIA), "places-missing")][-1:]
    assert "What the barista moved Contested how it was worked or ran" in read(missing)


def test_a_contested_line_of_a_related_model_is_counted_through_no_tie(here: World) -> None:
    reviewed(here, PLACE, {"/used-things/5/went-wrong/0": {"verdict": "contradicted"}})
    found = compared(here)
    missing = {(each.piece.id, each.part): each for each in found.missing(GAGGIA) if each.piece}
    lost = missing[MOVED, "went-wrong"]
    assert (lost.why, lost.through) == ("not written yet", False)


def test_a_related_model_hides_no_contested_line_of_the_models_own(here: World) -> None:
    place = every_state()
    place["used-things"][5]["how-worked"].append(
        said_of("A lever was pulled.", "lever-manual", LEVERS)
    )
    lay(here, place)
    reviewed(here, PLACE, {every.LONG_LEVER: {"verdict": "says-more"}})
    missing = [each for each in compared(here).missing(GAGGIA) if each.part == "how-worked"]
    assert [(each.why, each.through, each.is_gap) for each in missing] == [
        ("contested", True, True)
    ]
    gaggia = cells(piece(markup_of(here), MOVED_HEAD))[GAGGIA]
    assert "Contested how it was worked or ran" in read(gaggia)


def test_show_tells_the_same_of_a_model(here: World) -> None:
    lines = [each.strip() for each in ok(here, "show", GAGGIA).splitlines()]
    contested = f"- A long lever was pulled down.  (contested; {UNREAD})"
    assert contested in lines
    assert lines[lines.index(contested) + 1].startswith(
        f"kept against its review, because {every.KEPT_LEVER}"
    )
    assert any("how it was worked or ran (contested)" in each for each in lines)


# --- on a picture's card --------------------------------------------------------------------------


def test_the_card_of_a_picture_says_how_sure_it_is_what_a_thing_was_for(here: World) -> None:
    record = here.read(PICTURES_FILE)
    record["pictures"][0]["description"]["things"][0]["name"] = "Brewing lever"
    write(here.root, PICTURES_FILE, record)
    place = every_state()
    lever = place["used-things"][0]
    lever["field-pictures"][0]["things"] = ["Brewing lever"]
    lever["left-out"] += every.left_out("purpose", "It warmed the cups too.")
    lay(here, place)
    ok(here, "research_show_pictures", REPORT, "--no-open")
    text = (here.root / PICTURES / f"{REPORT}.html").read_text(encoding="utf-8")
    told, *_ = classed(pd.LIB["markup"].read(text).root, "picture-purposes-one")
    shown = in_the_open(told)
    assert "It pressed the water through the coffee. Which model: not asked yet On 2 sites" in shown
    assert "Left out here It warmed the cups too." in shown
    assert leads(told) == {} and those(told, "details") == []


# --- the page's own words, and a small screen -----------------------------------------------------


def test_every_word_of_a_persons_why_is_text(here: World) -> None:
    unsafe = "</p></details><script>document.title = 'reached'</script>"
    place = every_state()
    place["account"]["left-out"][0] |= {"words": unsafe, "why": unsafe, "by": unsafe}
    place["used-things"][5]["kept-against"][0]["why"] = unsafe
    lay(here, place)
    tags = {tag.name for tag in markup_of(here).all()}
    assert "script" not in tags


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module, since its start is slow."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as browser:
        yield browser


def _as_it_is(here: World) -> None:
    pass


def _with_long_words(here: World) -> None:
    place = every_state()
    place["account"]["left-out"][0] |= {"words": LONG, "why": LONG, "by": LONG}
    place["used-things"][5]["kept-against"][0] |= {"why": LONG, "by": LONG}
    place["used-things"][1]["kept-against"][0] |= {"why": LONG, "by": LONG}
    lay(here, place)


@pytest.mark.parametrize("window", WINDOWS.values(), ids=WINDOWS)
@pytest.mark.parametrize("change", [_as_it_is, _with_long_words])
def test_the_page_with_every_state_on_it_stays_whole_and_has_room_for_a_finger(
    here: World, shared: Any, change: Callable[[World], None], window: Any
) -> None:
    change(here)
    assert amiss(shared, page_of(here), window) == []


#: How each state looks where it first stands in sight: how heavy its letters are, how wide its
#: edge is, and how large they are.
_LOOKS = """() => Object.fromEntries([...document.querySelectorAll('summary span')]
  .filter(each => each.getClientRects().length && !each.children.length).reverse()
  .map(each => [each.textContent, getComputedStyle(each)])
  .map(([words, look]) => [words,
    [Number(look.fontWeight), parseFloat(look.borderTopWidth), parseFloat(look.fontSize)]]))"""


@pytest.mark.parametrize("wide", [390, 1280])
def test_what_is_open_stands_out_without_its_colour_and_what_is_fine_stays_quiet(
    here: World, shared: Any, wide: int
) -> None:
    page = shared.open(page_of(here), (wide, 844))
    looks = page.ask(_LOOKS)
    quiet = ("On one site", "On 2 sites", UNREAD)
    framed = ("Contested", "Sources disagree", "No source that counts")
    assert looks.keys() >= {*quiet, *framed}
    for fine in quiet:
        weight, edge, size = looks[fine]
        assert (weight, edge) == (400, 0) and size < 17
    for doubted in framed:
        weight, edge, _ = looks[doubted]
        assert weight >= 600 and edge >= 1, doubted
    assert looks["Contested"][1] > looks["Sources disagree"][1]


def test_the_till_stands_as_sure_as_its_own_review_says(here: World) -> None:
    pump = parts(at(markup_of(here), f"{TILL}--ut-001"))
    assert sure(pump["What it was for"]) == ["On one site"]
