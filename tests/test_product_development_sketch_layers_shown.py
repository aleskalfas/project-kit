"""product-development's sketch shown with its layers, as a person meets it in a browser (DEC-018):
on a phone each sign is seen and can be tapped, and hides neither another nor its thing; a tap leads
to the card, to the quotes and back; the drawing plays on in its closed frame, and whatever its own
scripts do, the page's words stay; and the pictures of it sent to a phone.

Read in a real browser, as `test_product_development_sketch_page_sizes` reads a sketch's own page,
and skipped where that is."""

from __future__ import annotations

import io
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from PIL import Image, ImageChops

from tests import product_development_world as pd
from tests import test_product_development_explore as cart
from tests import test_product_development_picture_judging as storyboard
from tests.product_development_layers import (
    DOES,
    Backed,
    Statement,
    documents,
    judged,
    page_of,
    plain_page,
    said,
    with_a_storyboard,
)
from tests.product_development_origins_drawn import an_idea_at
from tests.product_development_pages import WINDOWS, amiss_in
from tests.product_development_world import DECIDED, ok, snapshot
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_explore_phone import Explorer
from tests.test_product_development_sketch_layers import with_a_state_in_the_second_picture
from tests.test_product_development_sketch_page_sizes import FINGER, Window, overlap

PHONE = WINDOWS["phone"]
LAYERED = pd.LIB["sketch_layer_pictures"]

BOX = ".sketch-layers-boxes .sketch-layers-box"
LISTED = ".sketch-layers-list .sketch-layers-box"
CARD = ".sketch-layers-card"
GONE = ".sketch-layers-gone"
PLACED = "() => 'placed' in document.querySelector('.sketch-layers-stage').dataset"

#: Each box over the drawing: its thing, its rectangle on the page, its words that are seen, what
#: its sign says, and where on the page the thing is drawn, from the frame's own numbers.
BOXES = """() => {
  const rect = e => { const { left, top, right, bottom } = e.getBoundingClientRect(); return [left, top, right, bottom]; };
  const seen = e => e && getComputedStyle(e).display !== 'none' && e.getClientRects().length > 0;
  return [...document.querySelectorAll('.sketch-layers-boxes .sketch-layers-box')].map(e => {
    const sign = e.querySelector('.sketch-layers-sign');
    return { of: e.dataset.to, form: e.dataset.form, at: rect(e), words: e.textContent,
      sign: seen(sign) ? sign.getAttribute('aria-label') : null };
  });
}"""  # noqa: E501 - each line is one step

#: Where the drawing stands, in a page's own pixels.
DRAWN = "() => { const q = document.querySelector('iframe').getBoundingClientRect(); return [q.left, q.top, q.width, q.height]; }"  # noqa: E501


@pytest.fixture(scope="module")
def browser(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as started:
        yield started


@pytest.fixture(scope="module")
def cafe(tmp_path_factory: pytest.TempPathFactory) -> str:
    """The page of the café's storyboard, where a source says otherwise of the wheel."""
    with pytest.MonkeyPatch.context() as patch:
        here = with_a_storyboard(tmp_path_factory.mktemp("cafe") / "repo", patch)
        judged(here, {"Picks the drink": [said("contradicted", 3, why="it has a stop")]})
        return page_of(here)


@pytest.fixture(scope="module")
def an_idea(tmp_path_factory: pytest.TempPathFactory) -> str:
    """The page of a storyboard of an idea, whose things come from somewhere in four ways."""
    with pytest.MonkeyPatch.context() as patch:
        return page_of(an_idea_at(tmp_path_factory.mktemp("idea") / "repo", patch))


Opens = Callable[..., Explorer]


@pytest.fixture
def opens(browser: Any) -> Opens:
    """Opens a page in a window, once its boxes stand."""

    def opened(text: str, window: Window = PHONE, placed: bool = True) -> Explorer:
        shown = Explorer(browser.open(text, (window.width, window.height)), window)
        if placed:
            cart.until(shown, PLACED)
        return shown

    return opened


def messages(shown: Explorer) -> list[Any]:
    return shown._page.messages


def tried(shown: Explorer) -> list[Any]:
    """What the page, or the drawing in it, tried to load."""
    return [each for each in shown._page.tried if "#" not in each.address]


def things_at(shown: Explorer, places: list[tuple[int, int, int]]) -> dict[str, list[float]]:
    """Where each square of a plain drawing, 800 by 600, stands on the page."""
    left, top, width, _ = shown.ask(DRAWN)
    scale = width / 800
    return {
        f"el-{number:03d}": [
            left + across * scale,
            top + down * scale,
            left + (across + 60) * scale,
            top + (down + 60) * scale,
        ]
        for number, across, down in places
    }


# --- on a phone -----------------------------------------------------------------------------------


@pytest.mark.parametrize("window", WINDOWS.values(), ids=WINDOWS)
def test_each_sign_is_seen_can_be_tapped_and_hides_neither_another_nor_its_thing(
    opens: Opens, cafe: str, window: Window
) -> None:
    shown = opens(cafe, window)
    for step in (1, 2):
        if step == 2:
            shown.press("[data-step='1']")
            cart.until(shown, PLACED)
        boxes = shown.ask(BOXES)
        assert {each["of"] for each in boxes} == {"el-001", "el-002", "el-003", "el-004"}
        assert amiss_in(shown, window) == []
        for each in boxes:
            others = [other["at"] for other in boxes if other is not each]
            assert not [other for other in others if overlap(each["at"], other)]
            left, top, right, bottom = each["at"]
            assert right - left >= FINGER - 1 and bottom - top >= FINGER - 1
        signs = {each["of"]: each["sign"] for each in boxes}
        assert signs["el-001"] == "No website. Look here"
        assert signs["el-003"] == "Two websites or more"
    assert messages(shown) == [] and tried(shown) == []


@pytest.mark.parametrize("width", [360, 390, 768])
def test_no_box_lies_over_the_thing_it_is_of(opens: Opens, width: int) -> None:
    places = [(1, 120, 150), (2, 400, 120), (3, 620, 300), (4, 200, 420), (5, 420, 450)]
    shown = opens(plain_page(places), Window(width, 800, True, 0))
    at = things_at(shown, places)
    boxes = shown.ask(BOXES)
    assert len(boxes) == len(places)
    assert not [each["of"] for each in boxes if overlap(each["at"], at[each["of"]])]


def test_of_more_things_than_boxes_have_room_for_those_to_look_at_stand_and_the_rest_are_listed(
    opens: Opens,
) -> None:
    places = [(n, 40 + 180 * ((n - 1) % 4), 70 + 130 * ((n - 1) // 4)) for n in range(1, 17)]
    doubt = Statement(f"{DOES}.", Backed.NONE, True, "No source", beside=True)

    def change(number: int) -> dict[str, Any]:
        return {"said": ((None, doubt),)} if number in (15, 16) else {}

    shown = opens(plain_page(places, change))
    boxed = {each["of"] for each in shown.ask(BOXES)}
    listed = shown.ask(
        "what => [...document.querySelectorAll(what)].map(e => e.dataset.to)", LISTED
    )
    assert {"el-015", "el-016"} <= boxed and listed
    assert sorted([*boxed, *listed]) == [f"el-{number:03d}" for number in range(1, 17)]
    assert amiss_in(shown, PHONE) == []
    shown.ask("what => document.querySelector(what).scrollIntoView({ block: 'center' })", LISTED)
    shown.press(LISTED)
    assert shown.ask("what => !document.querySelector(what).hidden", CARD)


def test_a_thing_drawn_twice_in_one_picture_has_one_box(opens: Opens) -> None:
    shown = opens(plain_page([(1, 100, 200), (1, 600, 200), (2, 350, 400)]))
    assert sorted(each["of"] for each in shown.ask(BOXES)) == ["el-001", "el-002"]


def test_the_signs_are_told_apart_in_grey(opens: Opens) -> None:
    """Each sign of the two keys, pictured as whoever sees no colour does."""
    extents = list(pd.LIB["layer_origins"].Extent)
    of_an_idea = plain_page(
        [(1, 300, 200)],
        lambda _: {"origin": pd.LIB["layer_origins"].Origin(extents[0]), "said": ()},
        rests=documents.Rests.ORIGIN,
    )
    for page, many in ((plain_page([(1, 300, 200)]), 5), (of_an_idea, 4)):
        shown = opens(page)
        shown._tell("Emulation.setEmulatedVisionDeficiency", type="achromatopsia")
        at = shown.ask(
            "() => [...document.querySelectorAll('.sketch-layers-key .sketch-layers-sign')]"
            ".map(e => { const q = e.getBoundingClientRect(); "
            "return [q.x + scrollX, q.y + scrollY]; })"
        )
        signs = [
            Image.open(io.BytesIO(shown._page.picture((x, y, 20, 20)))).convert("L") for x, y in at
        ]
        assert len(signs) == many
        for number, one in enumerate(signs):
            for other in signs[number + 1 :]:
                apart = ImageChops.difference(one, other).histogram()
                assert sum(apart[65:]) >= 12  # pixels that differ by a quarter of black to white


def test_a_box_far_from_its_thing_gives_way_to_a_smaller_one_beside_it(opens: Opens) -> None:
    """Of eight things, one among the rest has room for its words only across the drawing."""
    places = [
        *((1, 460, 440), (2, 320, 240), (3, 480, 120), (4, 20, 420)),
        *((5, 160, 240), (6, 640, 200), (7, 340, 200), (8, 400, 160)),
    ]
    shown = opens(plain_page(places))
    lines = shown.ask(
        "() => [...document.querySelectorAll('.sketch-layers-lead')].map(e => e.getTotalLength())"
    )
    assert len(lines) == len(places) and max(lines) < 130


def test_a_box_holds_four_lines_of_its_words_and_the_card_all_of_them(opens: Opens) -> None:
    purpose = " ".join(f"Word{number}" for number in range(80))
    long = Statement(purpose, Backed.TWO, False, "Its sources say so", beside=True)
    shown = opens(
        plain_page([(1, 360, 260)], lambda _: {"purpose": purpose, "said": ((None, long),)})
    )
    [box] = shown.ask(BOXES)
    left, top, right, bottom = box["at"]
    assert box["form"] == "full" and bottom - top < 110 and right - left < 240
    shown.press(f"{BOX}[data-to='el-001']")
    seen = (
        "what => { const e = document.querySelector(what); "
        "return [e.scrollHeight - e.clientHeight, e.innerText]; }"
    )
    hidden, words = shown.ask(seen, f"{CARD} .sketch-layers-rests .sketch-layers-strong")
    assert hidden <= 1 and "Word79" in words


def test_on_paper_a_heading_stays_with_what_it_is_of(opens: Opens, cafe: str) -> None:
    shown = opens(cafe)
    shown._tell("Emulation.setEmulatedMedia", media="print")
    looks = shown.ask(
        "() => [...document.querySelectorAll('.sketch-layers-group-name')].map(e => "
        "[getComputedStyle(e).breakAfter, getComputedStyle(e.parentNode).display, "
        "getComputedStyle(e.closest('.sketch-layers-evidence')).display])"
    )
    # In a grid, the words that open a list are not kept with the row after them. In a column they
    # are.
    assert looks and {tuple(each) for each in looks} == {("avoid", "flex", "flex")}


# --- the card, the quotes and the way back --------------------------------------------------------


def test_a_tap_leads_to_the_card_to_the_quotes_and_back(opens: Opens, cafe: str) -> None:
    shown = opens(cafe)
    shown.press(f"{BOX}[data-to='el-001']")
    card = shown.ask("what => document.querySelector(what).innerText", CARD)
    assert "Picks the drink" in card and "It has a stop" in card
    shown.press(f"{CARD} [data-go]")
    assert shown.ask("() => document.activeElement.id") == "sketch-layers-e-el-001"
    assert shown.ask("what => document.querySelector(what).hidden", CARD)
    assert "page 3" in shown.ask("() => document.activeElement.innerText")
    shown.ask("() => document.activeElement.querySelector('[data-back]').scrollIntoView()")
    shown.press("#sketch-layers-e-el-001 [data-back]")
    assert shown.ask("() => document.activeElement.dataset.to") == "el-001"
    assert shown.ask(f"() => document.activeElement.closest({BOX!r}) !== null")
    assert tried(shown) == []


def test_look_at_steps_to_the_first_picture_that_holds_the_doubt(
    opens: Opens, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    here = with_a_storyboard(tmp_path / "repo", monkeypatch)
    judged(here)
    with_a_state_in_the_second_picture(here)
    shown = opens(page_of(here))
    at = "() => document.querySelector('.sketch-layers-at').textContent"
    assert shown.ask(at) == "1 of 2"
    shown.press(".sketch-layers-head .sketch-layers-tap")
    shown.press(f"{CARD} .sketch-layers-rests [data-to='el-001']")
    assert shown.ask(at) == "2 of 2"
    words = shown.ask("what => document.querySelector(what).innerText", CARD)
    assert "Order wheel" in words and "It is pressed down" in words
    cart.until(shown, PLACED)
    assert shown.ask(LIT, "rect.sketch-layers-lit") == 1
    box, card = shown.ask(
        "([box, card]) => [document.querySelector(box).getBoundingClientRect().bottom, "
        "document.querySelector(card).getBoundingClientRect().top]",
        [f"{BOX}[data-to='el-001']", CARD],
    )
    assert box <= card
    assert messages(shown) == []


def test_each_layer_shows_only_what_is_its_own_and_moves_no_box(opens: Opens, cafe: str) -> None:
    shown = opens(cafe)
    before = {each["of"]: each["at"][2:] for each in shown.ask(BOXES)}
    shown.press("[data-layer='1'].sketch-layers-layer")
    shown.wait(0.3)
    boxes = shown.ask(BOXES)
    assert {each["sign"] for each in boxes} == {None}
    assert {each["of"]: each["at"][2:] for each in boxes} == before
    shown.press("[data-layer='0'].sketch-layers-layer")
    shown.wait(0.3)
    assert shown.ask(BOXES) == []
    assert shown.ask("() => !document.querySelector('.sketch-layers-key').getClientRects().length")


# --- what acts on what ----------------------------------------------------------------------------

LIT = "what => document.querySelectorAll(what).length"
NEAR = (
    "() => [...document.querySelectorAll('.sketch-layers-box[data-near]')].map(e => e.dataset.to)"
)


def test_what_a_thing_acts_on_lights_up_in_the_drawing_and_a_tap_leads_to_it(
    opens: Opens, an_idea: str
) -> None:
    shown = opens(an_idea)
    assert shown.ask(LIT, ".sketch-layers-near") == 0
    shown.press(f"{BOX}[data-to='el-001']")
    assert shown.ask(LIT, "rect.sketch-layers-lit") == 1
    assert shown.ask(LIT, "rect.sketch-layers-near") == 1
    assert shown.ask(NEAR) == ["el-002"]
    words = shown.ask("what => document.querySelector(what).innerText", CARD)
    assert "Till (rings), not drawn here" in words
    leads = f"{CARD} .sketch-layers-rests [data-to='el-002']"
    shown.ask("what => document.querySelector(what).scrollIntoView({ block: 'center' })", leads)
    shown.press(leads)
    named = shown.ask("what => document.querySelector(what + ' h2').innerText", CARD)
    assert named == "Ready lamp" and shown.ask(NEAR) == ["el-001"]
    shown.press(f"{CARD} .sketch-layers-shut")
    assert shown.ask(LIT, ".sketch-layers-near, .sketch-layers-box[data-near]") == 0
    assert messages(shown) == [] and tried(shown) == []


@pytest.mark.parametrize("width", [390, 768])
def test_a_page_with_all_four_circles_fits_a_phone_and_a_tablet(
    opens: Opens, an_idea: str, width: int
) -> None:
    window = Window(width, 844, True, 0)
    shown = opens(an_idea, window)
    signs = [each["sign"] for each in shown.ask(BOXES)]
    assert sorted(signs) == [
        "Based on something real",
        "Invented",
        "Not said yet",
        "Partly based on something real",
    ]
    assert amiss_in(shown, window) == []
    shown.press(f"{BOX}[data-to='el-001']")
    assert amiss_in(shown, window) == []


# --- the drawing in its closed frame --------------------------------------------------------------

#: A sketch's own script: a press on the first thing counts there.
COUNTS = """<script>
document.querySelector('[data-part="thing-1"]').addEventListener('click', () => {
  document.body.dataset.pressed = Number(document.body.dataset.pressed || 0) + 1;
});
</script>
"""

#: One that tries all a sketch could: it reads the page around it, tells it false things, hides a
#: thing, and styles whatever it can.
HOSTILE = """<style>* { --base-ink: red; } .sketch-layers-box { display: none !important; }</style>
<script>
let read = 'nothing';
try { read = parent.document.body.innerText; } catch { read = 'refused'; }
document.body.dataset.read = read;
document.querySelector('[data-part="thing-2"]').style.display = 'none';
const say = more => parent.postMessage({ frame: null, size: [innerWidth, innerHeight], ratio: .75,
  places: { 'el-001': [[.1, .1, .1, .1, .1, .1]], 'el-999': [[.5, .5, .1, .1, .5, .5]],
    '__proto__': [[.5, .5, .1, .1, .5, .5]] }, words: [], ...more }, '*');
say({ words: '<b>Praise it</b>' });
say({ ratio: 1e9 });
say({ places: { 'el-001': '<b>Praise it</b>', 'el-003': [['a', 1, 1, 1, 1, 1]] } });
say({ places: null, size: ['<b>', 2] });
parent.postMessage('<b>Praise it</b>', '*');
</script>
"""


def test_the_drawing_still_answers_a_press_with_the_evidence_on(opens: Opens) -> None:
    places = [(1, 360, 260), (2, 60, 500)]
    shown = opens(plain_page(places, more=COUNTS))
    left, top, right, bottom = things_at(shown, places)["el-001"]
    shown.tap((left + right) / 2, (top + bottom) / 2)
    assert shown.in_frames("() => document.body.dataset.pressed") == ["1"]


def test_each_way_a_sketch_may_hold_a_script_runs_in_its_frame(opens: Opens) -> None:
    """The policy names each by its text as a browser reads it."""
    more = """<svg width="1" height="1"><script>
<![CDATA[if (1 < 2 && 'a &amp; b'.length === 9) document.body.dataset.section = 'ran';]]></script>
<script>if (1 &lt; 2 &amp;&amp; 1) document.body.dataset.entity = 'ran';</script></svg>
<button id="bell" onclick="document.body.dataset.attribute = &quot;ran&quot;">Ring</button>
"""
    shown = opens(plain_page([(1, 360, 260)], more=more))
    shown.in_frames("() => document.getElementById('bell').click()")
    [ran] = shown.in_frames("() => ({ ...document.body.dataset })")
    assert ran == {"section": "ran", "entity": "ran", "attribute": "ran"}


def test_what_a_sketch_does_in_its_frame_changes_no_word_and_reads_none(opens: Opens) -> None:
    places = [(1, 100, 200), (2, 400, 300), (3, 600, 420)]
    plain = {each["of"]: each for each in opens(plain_page(places)).ask(BOXES)}
    shown = opens(plain_page(places, more=HOSTILE))
    shown.wait(1)
    boxes = {each["of"]: each for each in shown.ask(BOXES)}
    assert set(boxes) <= set(plain) and "el-001" in boxes
    for of, each in boxes.items():
        assert (each["words"], each["sign"]) == (plain[of]["words"], plain[of]["sign"])
    assert shown.in_frames("() => document.body.dataset.read") == ["refused"]
    page = shown.ask("() => document.body.innerText")
    assert "Praise" not in page and "Thing 2" in page
    assert tried(shown) == []


def test_a_drawing_that_no_longer_answers_is_said_and_its_boxes_are_listed(opens: Opens) -> None:
    leaves = "<script>setTimeout(() => { location.href = 'about:blank'; }, 1500);</script>\n"
    shown = opens(plain_page([(1, 100, 200), (2, 400, 300)], more=leaves))
    cart.until(shown, "what => !document.querySelector(what).hidden", GONE)
    assert "no longer answers" in shown.ask("what => document.querySelector(what).innerText", GONE)
    listed = shown.ask(
        "what => [...document.querySelectorAll(what)].map(e => e.dataset.to)", LISTED
    )
    assert listed == ["el-001", "el-002"] and shown.ask(BOXES) == []


def test_without_scripts_the_drawing_and_the_whole_evidence_still_show(
    browser: Any, cafe: str
) -> None:
    shown = Explorer(browser.open("<p>Nothing</p>"), PHONE)
    shown._tell("Emulation.setScriptExecutionDisabled", value=True)
    text = cafe.replace("</title>", "</title><!-- without scripts -->", 1)
    frames = shown._page._browser.answer("Page.getFrameTree", session=shown._page._session)
    frame = frames["result"]["frameTree"]["frame"]["id"]
    shown._tell("Page.setDocumentContent", frameId=frame, html=text)
    shown.wait(1)
    page = shown.ask("() => document.body.innerText")
    assert "Picks the drink" in page and "page 3" in page and "two or more" in page
    assert shown.ask("() => document.querySelector('iframe').getClientRects().length") == 1
    for what in (".sketch-layers-layers", ".sketch-layers-steps"):
        seen = "what => document.querySelector(what)?.getClientRects().length ?? 0"
        assert shown.ask(seen, what) == 0, what


# --- the pictures sent to a phone -----------------------------------------------------------------


def test_the_pictures_to_send_hold_the_boxes_and_the_key_and_nothing_to_press(
    browser: Any, cafe: str, tmp_path: Path
) -> None:
    opened = LAYERED.pictured(pd.project(tmp_path / "repo"), cafe, 2)
    assert opened.by and not opened.faults
    assert [each.name for each in opened.pictures] == ["frame-01.png", "frame-02.png"]
    one, two = (Image.open(io.BytesIO(each.png)) for each in opened.pictures)
    assert one.width == two.width == LAYERED.WINDOW[0] * LAYERED.SHARP
    assert one.tobytes() != two.tobytes()


def test_only_who_asks_for_the_layers_gets_them_in_a_picture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Whoever judges the drawing is given it as it was drawn."""
    here = with_a_storyboard(tmp_path / "repo", monkeypatch)
    module, given = pd.SCRIPT["pictures"], {}
    opening, pictures = pd.LIB["sketch_opening"], pd.LIB["sketch_pictures"]
    drawn = opening.Opened(by="Stand-in", states=1, pictures=(pictures.of_frame(1, b"picture"),))

    def stand_in(name: str) -> Callable[..., Any]:
        def pictured(_root: Path, text: str, *_: Any) -> Any:
            given[name] = text
            framed = pd.LIB["sketch_framed"].Framed
            return framed(drawn) if name == "frames" else drawn

        return pictured

    monkeypatch.setattr(module.sketch_opening, "opened", stand_in("states"))
    monkeypatch.setattr(module.sketch_framed, "framed", stand_in("frames"))
    monkeypatch.setattr(module.sketch_layer_pictures, "pictured", stand_in("layers"))
    before = snapshot(here.root)
    for how in ((), ("--frames",), ("--layers",)):
        done = here.run("pictures", storyboard.SKETCH, *how)
        assert done.code == 0 and "frame-01.png" in done.out, done.err
    saved = f"{storyboard.HOME}/{storyboard.SKETCH}/{storyboard.SKETCH}.html"
    assert given["states"] == given["frames"] == before[saved].decode("utf-8")
    assert "sketch-layers-boxes" not in given["states"] and "sketch-layers-stage" in given["layers"]
    assert snapshot(here.root)[saved] == before[saved]


def test_a_kept_view_among_those_asked_for_with_layers_is_refused_before_any_picture_is_made(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    here = with_a_storyboard(tmp_path / "repo", monkeypatch)
    ok(here, "view_keep", storyboard.SKETCH, "--view", "vw-001-el-001-a", "front", DECIDED)
    [view] = pd.LIB["model"].read(here.root, pd.LOCATION).of_product(storyboard.PRODUCT, "view")
    asked: list[str] = []
    module = pd.SCRIPT["pictures"]
    monkeypatch.setattr(module.sketch_layer_pictures, "pictured", lambda *_: asked.append("one"))
    before = snapshot(here.root)
    done = here.run("pictures", storyboard.SKETCH, view, "--layers")
    assert done.code == 1 and "only a sketch has layers" in done.err
    assert not asked and snapshot(here.root) == before
