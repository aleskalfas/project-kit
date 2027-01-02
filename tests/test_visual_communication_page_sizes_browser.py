"""A page file in a real browser, under a smallest text size (visual-communication DEC-102): the
window shows one size's drawing, a search and a selection agree with what it shows, and a text
and its box shrink together at every width.

The failure it guards: a phone's browser draws no text under a smallest size. Where a page shrank
by writing each text smaller, its texts stopped shrinking and left their boxes. So each test
starts the browser with such a floor set (`FLOOR`), and asks what the browser drew.
"""

from __future__ import annotations

import base64
import contextlib
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load
from tests.test_visual_communication_html import (
    DARK,
    LIGHT,
    fixed,
    of_pages,
    page_of,
    seam,
)
from tests.test_visual_communication_html import (
    draw as draw_one_size,
)
from tests.test_visual_communication_page_sizes import NIGHT, PHONE, ground_box, render
from tests.test_visual_communication_svg import COLOURS, element, line, run, scene
from tests.test_visual_communication_viewing_browser import (
    found_browser,
    real_browser,
    scene_pages,
    sheets_of,
)
from tests.visual_communication_producer import pixel, png

(chromium, viewing_browser, page_scaling) = load(
    "visual-communication", "chromium", "viewing_browser", "page_scaling"
)

pytestmark = real_browser

#: The smallest size a text is drawn at, in px, as a phone's browser may set it.
FLOOR = 8


class _Floored(chromium.Started):
    """A start whose browser draws no text smaller than `FLOOR`."""

    flags = (*chromium.FLAGS, f"--blink-settings=minimumFontSize={FLOOR}")


@contextlib.contextmanager
def opened(document: bytes, tmp_path: Path) -> Iterator[Any]:
    """`document` open in the browser found, under the floor."""
    browser = found_browser()
    assert browser is not None
    file = tmp_path / "page.html"
    file.write_bytes(document)
    try:
        with chromium.running(browser, tmp_path / "local", 800, 1.0, kind=_Floored) as started:
            started.call("Browser.getVersion", within=chromium.START_SECONDS)
            started.open_tab()
            started.open(file.resolve().as_uri())
            yield started
    except viewing_browser.Stopped as stop:
        if stop.sandbox:
            pytest.skip(f"a sandbox stopped the browser: {stop}")
        raise


def resized(started: Any, width: int, height: int = 800) -> None:
    started.call(
        "Emulation.setDeviceMetricsOverride",
        width=width, height=height, deviceScaleFactor=1, mobile=False,
    )  # fmt: skip
    started.ask(chromium.SETTLE)


def button(words: str, size: float, x: float = 20) -> list[dict[str, Any]]:
    """A box with `words` in it, set at `size` px, as a label nearly as wide as its button."""
    label = element(
        "text", "figure/label", x=x + 4, y=20, width=90, height=20, text=words,
        paragraphs=[[run(words, fill="ink", **{"font-size": size})]],
        lines=[line(0, 14, (0, words, 60))], **{"line-height": 20},
    )  # fmt: skip
    return [
        element("box", "figure/button", x=x, y=20, width=98, height=20, fill="accent"),
        label,
    ]


def page(size: str, width: float, height: float, words: str, text: float = 9) -> Any:
    back = ground_box(width, height)
    drawn = scene(back, *button(words, text), width=width, height=height)
    return {**drawn, "size-key": size}


#: A piece of two sizes, 1440 and 390 px wide, each with words of its own, set so small that the
#: floor holds them wherever their page shrinks.
PIECE = {
    "default": page("default", 1440, 400, "Download the game"),
    PHONE: page(PHONE, 390, 600, "Get the free game"),
}

SHOWN = """() => {
  const seen = (node) => node.getClientRects().length > 0;
  const rect = (node) => { const {left, top, right, bottom, width, height} =
    node.getBoundingClientRect(); return {left, top, right, bottom, width, height}; };
  const shown = [...document.querySelectorAll('[data-page]')].filter(seen);
  const found = (query) => shown.flatMap((page) => [...page.querySelectorAll(query)]).map(rect);
  getSelection().removeAllRanges();
  getSelection().selectAllChildren(document.body);
  const selected = getSelection().toString().trim();
  getSelection().removeAllRanges();
  return {
    pages: shown.map(rect),
    drawing: shown[0].closest('[data-drawing]')?.dataset.drawing,
    words: shown.map((page) => page.textContent.trim()).join(' '),
    selected,
    labels: found('[data-span]'),
    buttons: found('[data-id="figure/button"]'),
    sideways: document.documentElement.scrollWidth - innerWidth,
  };
}"""

FINDS = """(words) => {
  getSelection().removeAllRanges();
  const found = window.find(words, true, false, true);
  getSelection().removeAllRanges();
  return found;
}"""

WIDTHS = (320, 384, 500, 800, 1079, 1080, 1100, 1300, 1440, 2200)


def test_a_text_and_its_box_shrink_together_at_every_width(tmp_path: Path) -> None:
    with opened(render(PIECE).document, tmp_path) as started:
        for width in WIDTHS:
            resized(started, width)
            shown = started.ask(SHOWN)
            own = 390 if width < 1080 else 1440
            [held], [label], [box] = shown["pages"], shown["labels"], shown["buttons"]
            scale = min(width, own) / own
            assert held["width"] == pytest.approx(own * scale, abs=0.5), width
            assert box["width"] == pytest.approx(98 * scale, abs=0.5), width
            assert box["left"] <= label["left"] and label["right"] <= box["right"], width
            assert label["top"] >= box["top"] - 1 and label["bottom"] <= box["bottom"] + 1, width
            assert shown["sideways"] <= 0, width
            if scale == 1:
                continue
            resized(started, own)
            [whole] = started.ask(SHOWN)["labels"]
            assert label["width"] == pytest.approx(whole["width"] * scale, rel=0.005), width


@pytest.mark.parametrize("device", [0.625, 1.089, 1.858, 3.217])
def test_a_page_that_gets_its_own_width_is_not_scaled_at_any_device_scale(
    tmp_path: Path, device: float
) -> None:
    """A browser rounds the page's width down to a part of a device pixel, here at all of these
    scales but the first. Scaled by the hair it takes off, a page lost the screen's smoothing of
    its text on Linux, where the viewing step's first read then stopped."""
    asked = "(mark) => getComputedStyle(document.querySelector(`[${mark}]`)).scale"
    file = tmp_path / "page.html"
    file.write_bytes(draw_one_size(PIECE["default"]).document)
    browser = found_browser()
    assert browser is not None
    try:
        with chromium.running(browser, tmp_path / "local", 1504, device) as started:
            started.call("Browser.getVersion", within=chromium.START_SECONDS)
            started.open_tab()
            started.open(file.resolve().as_uri())
            scale = started.ask(asked, viewing_browser.MARKS["scaled"])
    except viewing_browser.Stopped as stop:
        if stop.sandbox:
            pytest.skip(f"a sandbox stopped the browser: {stop}")
        raise
    assert scale == "1"


def test_the_floor_takes_a_text_out_of_its_box_where_no_page_is_scaled_whole(
    tmp_path: Path,
) -> None:
    """The test above sees the failure it guards: in the same file without the rules that scale a
    page whole, each text a narrower page writes smaller keeps the floor's size."""
    made = render(PIECE).document.decode().replace(page_scaling.SCALED_SHEET, "")
    made = made.replace('data-scaled=""', 'data-scaled="" data-unscaled=""')
    unscaled = made.replace("</style>", "[data-unscaled]{display:contents}</style>")
    with opened(unscaled.encode(), tmp_path) as started:
        resized(started, 320)
        shrunk = started.ask(SHOWN)["labels"][0]["width"]
        resized(started, 390)
        whole = started.ask(SHOWN)["labels"][0]["width"]
    assert shrunk > whole * 320 / 390 * 1.05


def test_the_drawing_shown_a_search_and_a_selection_agree(tmp_path: Path) -> None:
    desktop, phone = "Download the game", "Get the free game"
    with opened(render(PIECE).document, tmp_path) as started:
        for width in WIDTHS:
            resized(started, width)
            shown = started.ask(SHOWN)
            size, words, other = (
                (PHONE, phone, desktop) if width < 1080 else ("default", desktop, phone)
            )
            assert (shown["drawing"], shown["words"]) == (size, words), width
            assert shown["selected"] == words, width
            assert started.ask(FINDS, words) is True, width
            assert started.ask(FINDS, other) is False, width


def test_three_sizes_and_two_close_ones_each_show_in_their_own_window(tmp_path: Path) -> None:
    three = {
        "default": page("default", 1280, 300, "Wide"),
        PHONE: page(PHONE, 390, 300, "Small"),
        "device.tablet": page("device.tablet", 768, 300, "Middle"),
    }
    close = {
        "default": page("default", 1000, 300, "Wide"),
        "device.tablet": page("device.tablet", 768, 300, "Middle"),
    }
    for at, (piece, expected) in enumerate(
        (
            (three, {575: "Small", 576: "Middle", 959: "Middle", 960: "Wide"}),
            (close, {768: "Middle", 769: "Wide"}),
        )
    ):
        place = tmp_path / str(at)
        place.mkdir()
        with opened(render(piece).document, place) as started:
            for width, words in expected.items():
                resized(started, width)
                assert started.ask(SHOWN)["words"] == words, width


def test_a_print_takes_the_size_that_fits_the_sheet(tmp_path: Path) -> None:
    """The sheet's area is the window: an upright A4 prints the phone's page, 2,600 px high, over
    three sheets, and a sheet 20 in wide the desktop's, 400 px high, on one."""
    piece = {**PIECE, PHONE: page(PHONE, 390, 2600, "Get the free game")}
    margins = {f"margin{side}": 0.4 for side in ("Top", "Bottom", "Left", "Right")}
    with opened(render(piece).document, tmp_path) as started:
        counted = [
            sheets_of(
                base64.b64decode(
                    started.call("Page.printToPDF", paperWidth=w, paperHeight=h, **margins)["data"]
                )
            )
            for w, h in ((8.27, 11.69), (20.0, 11.69))
        ]
    assert counted == [3, 1]


def test_in_print_each_length_is_a_share_of_the_page_as_the_renderer_writes_it(
    tmp_path: Path,
) -> None:
    with opened(render(PIECE).document, tmp_path) as started:
        resized(started, 300)
        started.call("Emulation.setEmulatedMedia", media="print")
        scaled = started.ask(
            "() => getComputedStyle(document.querySelectorAll('[data-scaled]')[1]).display"
        )
        shown = started.ask(SHOWN)
    assert scaled == "contents"
    assert shown["pages"][0]["width"] == pytest.approx(300, abs=0.5)
    assert shown["buttons"][0]["width"] == pytest.approx(98 * 300 / 390, abs=0.5)


# --- a window larger than the page (point 4) ----------------------------------------------------

INK = {"components": [0.0, 0.0, 0.4], "alpha": 1}
PAPER = {"components": [1.0, 0.8, 0.6], "alpha": 1}
GROUNDS = {"light": (255, 204, 153), "dark": (0, 0, 102)}


def colour_at(started: Any, x: float, y: float) -> tuple[int, ...]:
    """The colour the browser painted at a point of the window."""
    return pixel(started.picture({"x": x, "y": y, "width": 2, "height": 1}))[:3]


def two_pages(second: str = "surface") -> dict[str, Any]:
    fills = {"one": "surface", "two": second}
    return of_pages(
        *(page_of(name, 390, 200, ground_box(390, 200, fill)) for name, fill in fills.items())
    )


def in_both_schemes(drawn: Mapping[str, Any]) -> bytes:
    """A page file of `drawn`, its surface `PAPER` in light and `INK` in dark."""
    return draw_one_size(
        drawn,
        keys={"default": LIGHT, NIGHT: DARK},
        colours={
            "default": {**COLOURS, "surface": PAPER},
            NIGHT: {**COLOURS, "surface": INK},
        },
    ).document


def test_a_window_larger_than_its_pages_shows_their_ground_and_the_gap_the_browsers(
    tmp_path: Path,
) -> None:
    with opened(in_both_schemes(two_pages()), tmp_path) as started:
        resized(started, 600, 900)
        for scheme, ground in GROUNDS.items():
            started.emulate({"prefers-color-scheme": scheme, "forced-colors": "none"})
            below, beside, page_ = ((300, 850), (20, 100), (300, 100))
            assert colour_at(started, *below) == ground, scheme
            assert colour_at(started, *beside) == ground, scheme
            assert colour_at(started, *page_) == ground, scheme
            gap, beside_gap = (300, 212), (20, 212)
            assert colour_at(started, *gap) == colour_at(started, *beside_gap) != ground, scheme
            assert colour_at(started, 300, 199) == colour_at(started, 300, 225) == ground, scheme
        started.emulate({"prefers-color-scheme": "light", "forced-colors": "active"})
        assert colour_at(started, 300, 850) == (255, 255, 255)


def test_pages_of_different_grounds_and_a_decks_keep_what_the_browser_shows(
    tmp_path: Path,
) -> None:
    for at, drawn in enumerate((two_pages("accent"), fixed(two_pages()))):
        place = tmp_path / str(at)
        place.mkdir()
        with opened(in_both_schemes(drawn), place) as started:
            resized(started, 600, 900)
            started.emulate({"prefers-color-scheme": "light"})
            assert colour_at(started, 300, 850) not in GROUNDS.values()


def test_each_sizes_scene_runs_past_its_own_page_and_no_window_scrolls_sideways(
    tmp_path: Path,
) -> None:
    """A phone's page shown in a window wider than it shows its scene's 100 px past each side,
    and the ground beyond, and so does a desktop's (DEC-099 point 4)."""
    image = {"x": 0, "y": 0, "height": 300, "output": "scene", "overhang": 100}
    pictures = {}
    piece = {
        key: {
            **scene(
                element("image", "figure/scene", width=width, **image), width=width, height=300
            ),
            "size-key": key,
        }
        for key, width in (("default", 1440), (PHONE, 390))
    }
    for key, width in (("default", 1640), (PHONE, 590)):
        file = tmp_path / f"{key}.png"
        file.write_bytes(png(width // 10, 30, (200, 30, 30, 255)))
        pictures[key] = {"figure/scene": seam.Shown(file, seam.PNG)}
    document = render(piece, pictures=pictures).document
    with opened(document, tmp_path) as started:
        for window, width in ((320, 320), (1000, 390), (1080, 1080), (2000, 1440)):
            resized(started, window)
            assert started.ask(SHOWN)["sideways"] <= 0, window
            edge = (window - width) / 2
            if not edge:
                continue
            white = (255, 255, 255)
            assert colour_at(started, edge - 50, 150) != white, window
            assert colour_at(started, window - edge + 50, 150) != white, window
            assert colour_at(started, edge - 130, 150) == white, window


# --- the viewing step draws each size (point 5) -------------------------------------------------


def test_the_viewing_step_draws_each_size_of_one_file_and_reads_that_size_alone(
    tmp_path: Path,
) -> None:
    """Both sizes' pages carry one trace id, so a read of the page not shown would name its
    words as wrong."""
    browser = found_browser()
    assert browser is not None
    file = tmp_path / "piece.html"
    file.write_bytes(render(PIECE).document)
    for drawn, pixels in ((PIECE["default"], (1440, 400)), (PIECE[PHONE], (390, 600))):
        try:
            drawing = viewing_browser.draw(
                file, scene_pages(drawn), 1.0, browser, tmp_path / "local"
            )
        except viewing_browser.Stopped as stop:
            if stop.sandbox:
                pytest.skip(f"a sandbox stopped the browser: {stop}")
            raise
        [shown] = drawing.shown
        [image] = shown.images
        assert (image.width, image.height) == pixels
        assert (shown.read.words, shown.read.dropped, shown.read.no_face) == ((), (), ())
