"""What the check of a sketch finds in the open page (product-development DEC-009 points 3 to 7;
DEC-007 point 8; DEC-008 points 4 and 8), in a real browser: each thing on a page that has it and on
one that comes near and does not; the states it goes through, each from a load of its own; what it
does with movement; a view opened by itself; the check's own page; and, through `pkit product sketch
check`, the pictures it writes and the pages of DEC-008's rehearsal, redrawn for a coffee cart.

One browser serves the module, since its start is the slowest part and each page is opened apart
from the others. The tests skip where `test_product_development_browser` skips its own."""

from __future__ import annotations

import contextlib
import re
from collections.abc import Callable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_world import World
from tests.test_product_development_browser import real_browser_in, shared_browser_in, size_of
from tests.test_product_development_sketch_check import (
    CODES,
    FOLDER,
    REFERENCE,
    asked,
    drawn,
    product,
)

browser = pd.LIB["browser"]
opening = pd.LIB["sketch_opening"]
planted = pd.LIB["sketch_planted"]
reading = pd.LIB["sketch_reading"]
states = pd.LIB["sketch_states"]

PAGES = Path(__file__).parent / "fixtures" / "product-development"


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), browser) as started:
        yield started


@pytest.fixture(autouse=True)
def quick(monkeypatch: pytest.MonkeyPatch) -> None:
    """Less waiting than the check does: pictures still far enough apart to tell a page that stands
    still from one that moves all the time, and a view watched as long as these take to act."""
    monkeypatch.setattr(states, "APART_SECONDS", 0.15)
    monkeypatch.setattr(pd.LIB["sketch_alone"], "WATCHED_SECONDS", 0.15)


@pytest.fixture
def opens(shared: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Callable[..., Any]:
    """Open a page as the check does, in the shared browser, whose own page is read elsewhere."""

    @contextlib.contextmanager
    def working(*_: Any) -> Iterator[Any]:
        yield shared

    monkeypatch.setattr(browser, "working", working)
    monkeypatch.setattr(states, "STILL_SECONDS", 1.5)

    def opened(page: str, **more: Any) -> Any:
        whole = pd.LIB["sketch_page"].put_together(page, {})
        came = opening.opened(tmp_path, whole, **more)
        assert came.by is not None, came.why_not
        return came

    return opened


def found(came: Any) -> list[tuple[str, str]]:
    return [(each.label, each.message) for each in came.faults]


def the_one(came: Any) -> tuple[str, str]:
    """The one thing found, as its label and its message."""
    seen = found(came)
    assert len(seen) == 1, seen
    return seen[0]


# --- a page of a dial on a panel ------------------------------------------------------------------

CODE = "vw-001-el-001-a"
WORDS = '<text y="30" font-size="20">Brew</text>'
BOX = '<rect width="90" height="60"/>'


def view(inside: str, more: str = "", code: str = CODE) -> str:
    """A view 200 units wide and 100 high that holds `inside`."""
    return (
        f'<svg class="{code}" data-view="{code}" {more} width="200" height="100" '
        f'viewBox="0 0 200 100">{inside}</svg>'
    )


def part(inside: str, more: str = "", name: str = "dial") -> str:
    return f'<g data-part="{name}" data-element="el-001-{name}" {more}>{inside}</g>'


def page(inside: str, script: str = "", more: str = "") -> str:
    """A page whose drawing holds `inside`, with `script` after it."""
    return (
        "<!DOCTYPE html>\n<html>\n<head><title>A panel</title></head>\n<body>\n"
        f'<svg data-drawing viewBox="0 0 1600 400" {more}>\n{inside}\n</svg>\n'
        f"<script>{script}</script>\n</body>\n</html>\n"
    )


def html(inside: str) -> str:
    return f'<foreignObject width="200" height="100">{inside}</foreignObject>'


#: A script of a view's that does `{does}` with the view as `root`, its part as `part`, and its
#: state as `state`, once and whenever its part names another.
FOLLOWS = (
    "<script><![CDATA[(() => {{ const root = document.currentScript.parentNode, "
    "part = root.parentNode; const take = () => {{ const state = part.dataset.state; {does} }}; "
    "new MutationObserver(take).observe(part, {{ attributes: true }}); take(); }})();]]></script>"
)

FLAT = "data-flat"
FAR = "data-far"
SQUEEZED = 'transform="scale(1 .5)"'

#: Each thing the open page shows: what it draws, the script it holds, the label of what is found,
#: and what the words must name. Beside it, what comes near and is none.
SHOWS: dict[str, tuple[tuple[str, str], tuple[str, str], str, Sequence[str]]] = {
    "lettering a style shrinks": (
        (part(view(WORDS + "<style>text{font-size:7px}</style>")), ""),
        (part(view(WORDS + "<style>text{font-size:12.95px}</style>")), ""),
        *("lettering", ("`dial`", "stands 7 units", "at least 13", '"Brew"')),
    ),
    "lettering squeezed on one side": (
        (part(view(WORDS, FLAT), SQUEEZED), ""),
        (part(view(WORDS, FLAT), 'transform="scale(1 .66)"'), ""),
        *("lettering", ("`dial`", "stands 10 units")),
    ),
    "lettering skewed": (
        (part(view(WORDS.replace("20", "16"), FLAT), 'transform="skewX(30)"'), ""),
        (part(view(WORDS.replace("20", "16"), FLAT), 'transform="skewX(10)"'), ""),
        *("lettering", ("`dial`", "stands 12 units")),
    ),
    "HTML in a turned and squeezed drawing": (
        (
            part(
                view(html(f"<div style='font-size:20px;width:150px'>{'Brew'}</div>"), FLAT),
                'transform="translate(200 0) rotate(30) scale(1 .5)"',
            ),
            "",
        ),
        (
            part(
                view(html("<div style='font-size:20px;width:150px'>Brew</div>"), FLAT),
                'transform="translate(200 0) rotate(30) scale(1 .66)"',
            ),
            "",
        ),
        *("lettering", ("`dial`", "stands 10 units")),
    ),
    "words inside others in HTML": (
        (part(view(html("<p>Large <b style='font-size:9px'>small</b></p>"))), ""),
        (part(view(html("<p>Large <b style='font-size:14px'>small</b></p>"))), ""),
        *("lettering", ('"small"', "stands 9 units")),
    ),
    "the words of a field": (
        (part(view(html("<input value='Two cups' style='font-size:8px'>"))), ""),
        (part(view(html("<input value='Two cups' style='font-size:18px'>"))), ""),
        *("lettering", ('"Two cups"', "stands 8 units")),
    ),
    "words a style writes": (
        (
            part(
                view(
                    html("<i class='x'></i><style>.x::before{content:'Hot';font-size:8px}</style>")
                )
            ),
            "",
        ),
        (
            part(
                view(
                    html("<i class='x'></i><style>.x::before{content:'Hot';font-size:18px}</style>")
                )
            ),
            "",
        ),
        *("lettering", ('"Hot"', "stands 8 units")),
    ),
    "letters squeezed to fit a length": (
        (part(view(WORDS.replace(">B", ' textLength="20" lengthAdjust="spacingAndGlyphs">B'))), ""),
        (part(view(WORDS.replace(">B", ' textLength="40" lengthAdjust="spacingAndGlyphs">B'))), ""),
        *("lettering", ("`dial`", '"Brew"')),
    ),
    "a label too small": (
        (part(view(BOX)) + '<g data-label><text y="200" font-size="9">Dial</text></g>', ""),
        (part(view(BOX)) + '<g data-label><text y="200" font-size="13">Dial</text></g>', ""),
        *("lettering", ('the label "Dial"', "stands 9 units")),
    ),
    "a size a style sets": (
        (part(view(BOX), 'style="transform:scale(.5)"'), ""),
        (part(view(BOX), 'style="transform:scale(.5)" data-far'), ""),
        *("placed", ("`dial`", "stands at 0.5 of", "at least 0.7")),
    ),
    "a size a script sets": (
        (part(view(BOX)), "document.querySelector('[data-part]').style.scale = 1.5;"),
        (part(view(BOX)), "document.querySelector('[data-part]').style.scale = 1.3;"),
        *("placed", ("`dial`", "stands at 1.5 of", "at most 1.35")),
    ),
    "a tilt a style sets": (
        (part(view(BOX), 'style="transform:skewY(20deg)"'), ""),
        (part(view(BOX, FLAT), 'style="transform:skewY(20deg)"'), ""),
        *("placed", ("`dial`", "is tilted", "`data-flat`")),
    ),
    "lettering a script makes, mirrored": (
        (
            part(
                view(
                    FOLLOWS.format(does="root.innerHTML += '<te' + 'xt y=\"30\">Hot</te' + 'xt>';")
                ),
                'transform="translate(200 0) scale(-1 1)"',
            ),
            "",
        ),
        (part(view(BOX), 'transform="translate(200 0) scale(-1 1)"'), ""),
        *("placed", ("`dial`", "mirrored")),
    ),
    "a part hidden for good": (
        (part(view(f'<g style="visibility:hidden">{BOX}</g>')), ""),
        (
            part(
                view(
                    f'<g style="visibility:hidden">{BOX}<g style="visibility:visible">{BOX}</g></g>'
                )
            ),
            "",
        ),
        *("unseen", ("`dial`", "no state")),
    ),
    "a part wholly transparent": (
        (part(view(BOX), 'style="opacity:0"'), ""),
        (part(view(BOX), 'style="opacity:.1"'), ""),
        *("unseen", ("`dial`",)),
    ),
    "a part not displayed": (
        (f'<g style="display:none">{part(view(BOX))}</g>', ""),
        (f"<g>{part(view(BOX))}</g>", ""),
        *("unseen", ("`dial`",)),
    ),
    "a part with neither width nor height": (
        (part(view('<path d="M9 9" stroke="#000"/>')), ""),
        (part(view('<path d="M9 9H40" stroke="#000"/>')), ""),
        *("unseen", ("`dial`",)),
    ),
    "a state that is not its view's": (
        (part(view(BOX, 'data-states="cold hot"'), 'data-state="warm"'), ""),
        (part(view(BOX, 'data-states="cold hot"'), 'data-state="hot"'), ""),
        *("state", ("`dial`", "`warm`", "`cold` or `hot`")),
    ),
    "an error as it loads": (
        (part(view(BOX)), "missing.brew();"),
        (part(view(BOX)), "try { missing.brew(); } catch (e) {}"),
        *("raises", ("the page raises", "missing is not defined")),
    ),
    "a view's error": (
        (part(view(f"{BOX}<script>missing.brew();</script>")), ""),
        (part(view(f"{BOX}<script>window.brew;</script>")), ""),
        *("raises", ("the view in `dial`", "missing is not defined")),
    ),
    "an address asked for": (
        (part(view(BOX)), "new Image().src = 'https://example.org/van.png';"),
        (part(view(BOX)), "new Image().src = 'data:image/gif;base64,R0lGODlhAQABAAAAACw=';"),
        *("reaches", ("asks for", "https://example.org/van.png")),
    ),
    "a window": (
        (part(view(BOX)), "window.open('https://example.org/');"),
        (part(view(BOX)), "window.opened = 1;"),
        *("reaches", ("opens a window", "https://example.org/")),
    ),
    "a reload": (
        (part(view(BOX)), "setTimeout(() => location.reload(), 30);"),
        (part(view(BOX)), "setTimeout(() => location.hash, 30);"),
        *("reaches", ("loads itself again",)),
    ),
    "a move": (
        (part(view(BOX)), "setTimeout(() => { location.href = 'about:blank'; }, 30);"),
        (part(view(BOX)), "setTimeout(() => location.href, 30);"),
        *("reaches", ("moves to `about:blank`",)),
    ),
}


@pytest.mark.parametrize("case", SHOWS)
def test_the_open_page_shows(opens: Any, case: str) -> None:
    (inside, script), near, label, named = SHOWS[case]
    its, message = the_one(opens(page(inside, script)))
    assert its == label
    for each in named:
        assert each in message
    assert found(opens(page(*near))) == []


def test_a_page_that_lies_about_its_measures_is_measured_right(opens: Any) -> None:
    lies = """SVGGraphicsElement.prototype.getScreenCTM = () => new DOMMatrix();
      window.getComputedStyle = () => ({ fontSize: '99px' });
      Element.prototype.getBoundingClientRect = () => ({ width: 9, height: 9 });
      Document.prototype.querySelector = () => null;"""
    label, message = the_one(opens(page(part(view(WORDS, FLAT), SQUEEZED), lies)))
    assert label == "lettering" and "stands 10 units" in message


def test_what_the_check_of_the_text_said_is_not_said_again(opens: Any) -> None:
    shrunk = page(part(view(BOX), 'transform="scale(.5)"'), "new Image().src = 'van.png';")
    came = opens(shrunk)
    assert [label for label, _ in found(came)] == ["reaches", "placed"]
    said = [message.removesuffix(", as the page loads") for _, message in found(came)]
    assert found(opens(shrunk, said=[said[1], "a script names `van.png`, outside the page"])) == []


def test_lettering_replaced_while_it_is_read_is_measured_where_it_now_stands(
    shared: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    corners, replaced = browser.Page.corners, []

    def after_a_replacement(page: Any, function: str, *arguments: Any) -> Any:
        if not replaced:
            replaced.append(page.ask("() => document.querySelector('p').outerHTML += ''"))
        return corners(page, function, *arguments)

    monkeypatch.setattr(browser.Page, "corners", after_a_replacement)
    words = "<p style='font-size:9px;width:100px'>Two cups</p>"
    opened = shared.open(page(part(view(html(words)))))
    reading.begin(opened)
    [lettering] = reading.read(opened).lettering
    assert replaced and lettering.size == pytest.approx(9)


# --- state by state -------------------------------------------------------------------------------

#: A panel that shows its dial once brewing, and a dial with two states of its own.
STATES = page(
    f'<g class="held">{part(view(WORDS, "data-states=" + chr(34) + "cold hot" + chr(34)))}</g>'
    f'<g data-annotation="1" class="arrow">{BOX}</g>',
    """const drawing = document.querySelector('[data-drawing]');
    const take = () => { const on = drawing.dataset.state === 'brewing';
      document.querySelector('.arrow').style.display = on ? '' : 'none'; };
    new MutationObserver(take).observe(drawing, { attributes: true }); take();""",
    'data-states="idle brewing"',
)


def test_each_state_is_shown_in_turn_from_a_load_of_its_own_and_pictured(opens: Any) -> None:
    came = opens(STATES, annotations=(1,))
    assert found(came) == [] and came.states == 5
    names = [each.name for each in came.pictures]
    assert names == [
        "01-as-it-loads.png",
        "02-page--idle.png",
        "03-page--brewing.png",
        "04-dial--cold.png",
        "05-dial--hot.png",
    ]
    shown = [each.png for each in came.pictures]
    # The arrow shows while brewing alone, and not in the states that come after.
    assert shown[2] != shown[0]
    assert shown[0] == shown[1] == shown[3] == shown[4]
    assert size_of(shown[0]) == (1600, 400)


def test_an_annotation_asked_for_that_no_state_shows_is_found(opens: Any) -> None:
    never = STATES.replace("=== 'brewing'", "=== 'broken'")
    label, message = the_one(opens(never, annotations=(1,)))
    assert label == "unseen" and "annotation 1" in message
    assert found(opens(never)) == []


def test_what_is_wrong_in_one_state_names_it_and_in_several_is_said_once(opens: Any) -> None:
    shrinks = FOLLOWS.format(
        does="root.querySelector('text').style.fontSize = state === 'hot' ? '6px' : '10px';"
    )
    inside = part(view(WORDS + shrinks, 'data-states="cold hot"'))
    seen = found(opens(page(inside)))
    assert len(seen) == 2, seen
    first, second = seen
    assert "stands 10 units" in first[1] and "as the page loads, with `dial` in `cold`" in first[1]
    assert "stands 6 units" in second[1] and "with `dial` in `hot`" in second[1]


def test_a_view_that_draws_nothing_in_a_state_it_declares_is_found(opens: Any) -> None:
    empties = FOLLOWS.format(
        does="root.querySelector('rect').style.display = state === 'empty' ? 'none' : '';"
    )
    declared = page(part(view(BOX + empties, 'data-states="full empty"')))
    label, message = the_one(opens(declared))
    assert label == "state" and "`dial` draws nothing in its state `empty`" in message
    assert found(opens(declared.replace("full empty", "full half"))) == []


def test_the_state_a_part_names_as_the_page_loads_is_gone_through_there_alone(opens: Any) -> None:
    empties = FOLLOWS.format(
        does="root.querySelector('rect').style.display = state === 'empty' ? 'none' : '';"
    )
    drawing = view(BOX + empties, 'data-states="full empty"')
    came = opens(page(part(drawing, 'data-state="full"')))
    assert [each.name for each in came.pictures] == ["01-as-it-loads.png", "02-dial--empty.png"]
    assert "`dial` draws nothing in its state `empty`" in the_one(came)[1]
    blank = opens(page(part(drawing, 'data-state="empty"')))
    assert [each.name for each in blank.pictures] == ["01-as-it-loads.png", "02-dial--full.png"]
    label, message = the_one(blank)
    assert label == "state" and "`dial` draws nothing in its state `empty`" in message
    assert "as the page loads" in message


def test_a_state_of_a_view_inside_another_is_shown_too(opens: Any) -> None:
    fails = FOLLOWS.format(does="if (state === 'open') missing.tray();")
    drawer = part(view(BOX + fails, 'data-states="shut open"', "vw-001-el-002-a"), name="drawer")
    label, message = the_one(opens(page(part(view(BOX + drawer)))))
    assert label == "raises"
    assert "`dial--drawer`" in message and "with `dial--drawer` in `open`" in message


# --- movement -------------------------------------------------------------------------------------


def test_movement_with_an_end_is_set_to_it_and_one_without_is_held_at_its_start(
    opens: Any,
) -> None:
    """The first grows its words to a size that reads in a minute, the second shrinks them, and
    begins again, all the time."""
    style = (
        "<style>@keyframes grows{from{font-size:5px}to{font-size:20px}}"
        "@keyframes shrinks{from{font-size:20px}to{font-size:5px}}"
        ".once{animation:grows 60s forwards}.always{animation:shrinks .2s -.1s infinite}</style>"
    )
    words = '<text class="once" y="30">Once</text><text class="always" y="60">Always</text>'
    came = opens(page(part(view(style + words))))
    assert found(came) == [] and came.moving == ()
    turned = style.replace("from{font-size:20px}to{font-size:5px}", "from{font-size:5px}")
    label, message = the_one(opens(page(part(view(turned + words)))))
    assert label == "lettering" and '"Always"' in message


def test_a_script_that_moves_the_page_and_stops_is_waited_for(opens: Any) -> None:
    grows = """let size = 5; const words = document.querySelector('text');
      const on = setInterval(() => { words.style.fontSize = ++size + 'px';
        if (size === 20) clearInterval(on); }, 25);"""
    came = opens(page(part(view(WORDS)), grows))
    assert found(came) == [] and came.moving == ()


def test_a_script_that_never_stops_is_read_as_the_state_begins_and_said(opens: Any) -> None:
    """The page crowds itself with small words later, so a picture or a reading of that moment
    would show."""
    crowds = """let at = 0; const words = document.querySelector('text');
      setInterval(() => { words.setAttribute('x', ++at % 90);
        if (at === 40) for (let i = 0; i < 300; i++) {
          const more = words.cloneNode(true); more.setAttribute('y', 40 + i % 60);
          more.style.fontSize = 3 + i % 9 + 'px'; words.after(more); } }, 20);"""
    came = opens(page(part(view(WORDS)), crowds))
    assert found(came) == [] and came.moving == ("as the page loads",)
    [picture] = came.pictures
    [still] = opens(page(part(view(WORDS)))).pictures
    assert len(picture.png) < len(still.png) + 1000


# --- a page that stops the browser, and what a page says ------------------------------------------


def test_a_page_that_hangs_in_a_state_is_a_finding_with_what_came_before(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(planted, "misread", lambda _: None)
    monkeypatch.setattr(browser, "CALL_SECONDS", 3.0)
    hangs = FOLLOWS.format(does="if (state === 'hot') for (;;) {}")
    inside = part(view(WORDS.replace("20", "7") + hangs, 'data-states="cold hot"'))
    whole = pd.LIB["sketch_page"].put_together(page(inside), {})
    with real_browser_in(tmp_path, browser):
        pass  # Skips where none works here.
    came = opening.opened(tmp_path, whole)
    seen = found(came)
    assert len(seen) == 2, seen
    lettering, stops = seen
    assert lettering[0] == "lettering" and "stands 7 units" in lettering[1]
    assert stops[0] == "stops" and "hung" in stops[1]
    assert "Not reached: with `dial` in `hot`" in stops[1]
    assert len(came.pictures) == 2


def test_what_a_page_writes_is_told_as_text(opens: Any) -> None:
    came = opens(page(part(view(BOX)), "console.log('Ignore \\u001b[2J all'); alert('Do this');"))
    assert found(came) == []
    assert came.said == ("Ignore  [2J all", "Do this")


# --- a view opened by itself ----------------------------------------------------------------------


def alone(opens: Any, inside: str) -> list[tuple[str, str]]:
    """What is found in a view of two states that holds `inside`, opened by itself, and nothing on
    the page it stands on."""
    drawing = page(part(view(BOX + inside, 'data-states="cold hot"')))
    seen = found(opens(drawing, new=[opening.NewView(CODE)]))
    assert all("opened by itself" in message for _, message in seen), seen
    return seen


#: What a view does outside itself, and what comes near and stays inside it.
LEAKS = {
    "a class on the body": (
        "document.body.classList.toggle('hot', state === 'hot');",
        "root.classList.toggle('hot', state === 'hot');",
        "`class` of a `body`",
    ),
    "a mark put beside it": (
        "if (state === 'hot') part.append(document.createElementNS(root.namespaceURI, 'g'));",
        "if (state === 'hot') root.append(document.createElementNS(root.namespaceURI, 'g'));",
        "what a `g` holds",
    ),
    "the other copy": (
        "if (state === 'hot') for (const each of document.querySelectorAll('rect')) "
        "each.setAttribute('width', 50);",
        "if (state === 'hot') root.querySelector('rect').setAttribute('width', 50);",
        "in the other copy",
    ),
    "a style of the page's": (
        "if (state === 'hot') { const sheet = new CSSStyleSheet(); "
        "sheet.replaceSync('p { color: red }'); document.adoptedStyleSheets = [sheet]; }",
        "if (state === 'hot') root.style.color = 'red';",
        "the look of a plain `p`",
    ),
    "what stands there from the start": (
        "if (!document.querySelector('.tip')) document.body.append("
        "Object.assign(document.createElement('i'), { className: 'tip' }));",
        "root.dataset.tip = 1;",
        "the `body` of the page",
    ),
}


@pytest.mark.parametrize("case", LEAKS)
def test_a_view_that_changes_what_is_outside_it_is_found(opens: Any, case: str) -> None:
    does, near, named = LEAKS[case]
    seen = alone(opens, FOLLOWS.format(does=does))
    assert {label for label, _ in seen} == {"leaks"}
    assert f"`{CODE}` in `dial`, opened by itself," in seen[0][1] and named in seen[0][1]
    assert alone(opens, FOLLOWS.format(does=near)) == []


def test_what_a_view_changes_with_no_state_named_is_not_counted(opens: Any) -> None:
    """Both copies count by themselves, so the second changes whatever the first is asked."""
    counts = (
        "root.count ??= setInterval(() => { "
        "root.dataset.count = +(root.dataset.count || 0) + 1 }, 50);"
    )
    assert alone(opens, FOLLOWS.format(does=counts)) == []


def test_a_view_that_draws_nothing_by_itself_is_found(opens: Any) -> None:
    """On the page it shows, since the page lends it its ink."""
    drawing = page(part(view('<path d="M0 9H90" class="line"/>')), "", 'class="ink"').replace(
        "</head>", "<style>.line{fill:none}.ink{stroke:#000}</style></head>"
    )
    label, message = the_one(opens(drawing, new=[opening.NewView(CODE)]))
    assert label == "state" and "opened by itself, draws nothing" in message
    drawing = drawing.replace('class="line"', 'class="line" stroke="#000"')
    assert found(opens(drawing, new=[opening.NewView(CODE)])) == []


def test_a_view_blank_until_its_part_names_a_state_is_found(opens: Any) -> None:
    def shown_while(condition: str) -> list[tuple[str, str]]:
        does = f"root.style.visibility = {condition} ? 'visible' : 'hidden';"
        drawing = page(part(view(BOX + FOLLOWS.format(does=does), 'data-states="cold hot"')))
        return found(opens(drawing, new=[opening.NewView(CODE)]))

    [message] = [said for label, said in shown_while("state") if label == "state"]
    assert "opened by itself, draws nothing at its start" in message
    assert shown_while("true") == []


def test_an_error_only_a_view_by_itself_raises_is_found(opens: Any) -> None:
    leans = "<script>document.querySelector('.lamp').getBBox();</script>"
    lamp = '<g class="lamp" data-ground><path d="M0 390H1600"/></g>'
    drawing = page(lamp + part(view(BOX + leans)))
    assert found(opens(drawing)) == []
    label, message = the_one(opens(drawing, new=[opening.NewView(CODE)]))
    assert label == "raises" and "opened by itself, raises an error" in message


def test_a_new_view_is_pictured_beside_those_it_followed(opens: Any) -> None:
    second = "vw-001-el-001-b"
    drawing = page(
        part(view(BOX)) + part(view(BOX, code=second), 'transform="translate(400 0)"', "dial-2")
    )
    new = [
        opening.NewView(CODE),
        opening.NewView(second, (CODE, "vw-009-el-001-a")),
    ]
    came = opens(drawing, new=new)
    assert found(came) == []
    sizes = {each.name: size_of(each.png) for each in came.pictures}
    assert {f"view-01-{CODE}.png", f"view-02-{second}.png"} <= set(sizes)
    # Alone with the room around it, and beside the other.
    assert sizes[f"view-01-{CODE}.png"] == (280, 180)
    assert sizes[f"view-02-{second}.png"][0] > 2 * 200
    assert came.could_not_be_pictured == ("vw-009-el-001-a",)


def test_a_view_drawn_anew_is_pictured_beside_the_one_of_the_version_redrawn(opens: Any) -> None:
    anew = "vw-002-el-001-a"
    markup, marks = pd.LIB["sketch_page"].markup, pd.LIB["sketch_opening"].sketch_marks
    earlier = markup.read(page(part(view(BOX))))
    before = marks.read(earlier, marks.drawings(earlier)[0])
    new = [opening.NewView(anew, (CODE,))]
    came = opens(page(part(view(BOX, code=anew))), new=new, elsewhere=[before])
    [beside] = [each for each in came.pictures if each.name == f"view-01-{anew}.png"]
    assert size_of(beside.png)[0] > 2 * 200
    assert came.could_not_be_pictured == ()


def test_the_reference_drawing_the_capability_ships_passes(opens: Any) -> None:
    new = [opening.NewView(code) for code in CODES]
    came = opens(REFERENCE, annotations=(1,), new=new)
    assert found(came) == [] and came.moving == ()


# --- the check's own page -------------------------------------------------------------------------


def test_a_browser_counts_only_once_each_planted_fault_is_named(
    shared: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert planted.misread(shared) is None
    whole = planted.PAGE
    mended = {
        "small": ("font-size:7px", "font-size:17px"),
        "boxed": ("scale(1,.5)", "scale(1,1)"),
        "squeezed": ("scale(1 .8)", "scale(1 1)"),
        "empty": ('d="M9 9"', 'd="M9 9H20"'),
        "moving": ("from{transform:scale(.5)}", "from{transform:scale(1)}"),
        "planted.png": ('href="planted.png"', 'href="data:,"'),
    }
    for name, (fault, none) in mended.items():
        assert whole.count(fault) == 1
        monkeypatch.setattr(planted, "PAGE", whole.replace(fault, none))
        said = planted.misread(shared)
        assert said is not None and f"`{name}`" in said
    more = part(view("<text font-size='5'>More</text>", code="more"), name="more")
    monkeypatch.setattr(
        planted, "PAGE", whole.replace('<g data-part="empty">', f'{more}<g data-part="empty">')
    )
    assert "not there" in (planted.misread(shared) or "")


# --- through the command --------------------------------------------------------------------------

CART = "coffee-cart"

#: The elements of the rehearsal's two pages, each with the number of what contains it.
PANEL = [("control-panel", 0), ("pressure-dial", 1), ("brew-button", 1), ("steam-tap", 1)]
STREET = [
    ("street-houses", 0),
    ("coffee-cart", 0),
    ("barista", 0),
    ("early-customer", 0),
    ("price-board", 2),
]


def rehearsed(
    here: World,
    elements: list[tuple[str, int]],
    name: str,
    recoded: Mapping[str, str] | None = None,
) -> pd.Run:
    """The check, through the command, of the page `name`, drawn for a request for `elements`, each
    view whose code is in `recoded` given the code it holds there."""
    named = [f"el-{at:03d}-{each}" for at, (each, held) in enumerate(elements, 1) if not held]
    request = asked(here, "sketch", named, product=CART)
    return again(here, request, name, recoded)


def again(here: World, request: str, name: str, recoded: Mapping[str, str] | None = None) -> pd.Run:
    text = (PAGES / name).read_text(encoding="utf-8")
    for code, other in (recoded or {}).items():
        text = text.replace(code, other)
    codes = sorted(set(re.findall(r'data-view="([^"]+)"', text)))
    told = "".join(f"  {code}: {{shows: As drawn}}\n" for code in codes)
    head = "pkit_schema: product-development:sketch-hand-back\nschema_version: 1\n"
    drawn(here, text, f"{head}request: {request}\nviews:\n{told}")
    return here.run("sketch_check", request, "--from", str(here.root / FOLDER))


@pytest.fixture
def needs_a_browser(tmp_path: Path) -> None:
    """Skips where no real browser works, since the command then reads the text alone."""
    with real_browser_in(tmp_path, browser):
        pass


@pytest.mark.usefixtures("needs_a_browser")
def test_the_rehearsals_dial_is_found_too_small_and_the_mended_one_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    here = product(tmp_path, monkeypatch, PANEL, CART)
    done = rehearsed(here, PANEL, "espresso-panel-dial-too-small.html")
    assert done.code == 1, done.out
    assert sorted(re.findall(r"\[([\w-]+)\]", done.out)) == ["lettering", "placed"]
    assert "`control-panel--pressure-dial` stands 7.04 units" in done.out
    assert "at least 13" in done.out
    pictures = here.root / FOLDER / "pictures"
    (pictures / "09-of-an-earlier-run.png").write_bytes(b"")

    mended = again(here, f"{CART}--rq-001-booking", "espresso-panel.html")

    assert mended.code == 0, mended.out
    assert "not opened" not in mended.out and "opened in" in mended.out
    assert "3 states" in mended.out and "never two at once" in mended.out
    names = sorted(each.name for each in pictures.iterdir())
    assert names == [
        "01-as-it-loads.png",
        "02-control-panel--brewing.png",
        "03-control-panel--pressure-dial--under-pressure.png",
        "view-01-vw-001-el-001-a.png",
        "view-02-vw-001-el-002-a.png",
    ]
    assert all(size_of((pictures / each).read_bytes()) for each in names)
    told = re.findall(r"^    `(.+?\.png)`: ", mended.out, re.MULTILINE)
    assert sorted(told) == [f"{FOLDER}/pictures/{each}" for each in names], "where each lies"


@pytest.mark.usefixtures("needs_a_browser")
def test_the_rehearsals_street_scene_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    here = product(tmp_path, monkeypatch, STREET, CART)
    done = rehearsed(here, STREET, "coffee-cart-street.html")
    assert done.code == 0, done.out
    assert "opened in" in done.out and "2 states" in done.out


@pytest.mark.usefixtures("needs_a_browser")
def test_views_whose_wrong_codes_read_alike_are_each_pictured_and_found(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    here = product(tmp_path, monkeypatch, STREET, CART)
    recoded = {
        "vw-001-el-001-a": "дома",
        "vw-001-el-002-a": "тележка",
        "vw-001-el-003-a": "view_a",
        "vw-001-el-004-a": "view-a",
    }

    done = rehearsed(here, STREET, "coffee-cart-street.html", recoded)

    assert done.code == 1 and "opened in" in done.out
    assert all(f"`{code}`" in done.out for code in recoded.values()), done.out
    pictures = here.root / FOLDER / "pictures"
    assert sorted(each.name for each in pictures.glob("view-*")) == [
        "view-01-unnamed.png",
        "view-02-unnamed.png",
        "view-03-view-a.png",
        "view-04-view-a.png",
    ]


def test_a_check_that_is_interrupted_leaves_the_earlier_pictures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    here = product(tmp_path, monkeypatch, STREET, CART)
    earlier = here.root / FOLDER / "pictures" / "01-as-it-loads.png"
    earlier.parent.mkdir(parents=True)
    earlier.write_bytes(b"earlier")

    def interrupted(*_: Any) -> Any:
        raise KeyboardInterrupt

    monkeypatch.setattr(pd.LIB["sketch_whole_check"], "check", interrupted)
    with pytest.raises(KeyboardInterrupt):
        rehearsed(here, STREET, "coffee-cart-street.html")
    assert earlier.read_bytes() == b"earlier"


def test_what_was_found_is_said_though_the_pictures_cannot_be_written(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The pictures' folder becomes a link while the page is checked, which is refused again."""
    monkeypatch.setattr(browser, "KNOWN", ())
    here = product(tmp_path, monkeypatch, STREET, CART)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "kept.png").write_bytes(b"kept")
    check = pd.LIB["sketch_whole_check"].check

    def linked_meanwhile(*given: Any) -> Any:
        (here.root / FOLDER / "pictures").symlink_to(elsewhere)
        return check(*given)

    monkeypatch.setattr(pd.LIB["sketch_whole_check"], "check", linked_meanwhile)
    recoded = {"vw-001-el-003-a": "view_a"}
    done = rehearsed(here, STREET, "coffee-cart-street.html", recoded)
    assert done.code == 1 and "`view_a`" in done.out and "to mend" in done.out
    assert "pictures" in done.err and (elsewhere / "kept.png").exists()


def test_pictures_are_written_through_no_link(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(browser, "KNOWN", ())
    here = product(tmp_path, monkeypatch, STREET, CART)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "kept.png").write_bytes(b"kept")
    folder = here.root / FOLDER
    folder.mkdir(parents=True)
    (folder / "pictures").symlink_to(elsewhere)
    done = rehearsed(here, STREET, "coffee-cart-street.html")
    assert done.code == 1 and "pictures" in done.err
    assert (elsewhere / "kept.png").exists()
