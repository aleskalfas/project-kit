"""A page's screen and its first screen, as the viewing step draws them (visual-communication
DEC-080 points 1 and 4): which pages have a screen, how tall it is at each size, the shares the
step holds against the words of `RS-GRAPHIC-001`, and, through each renderer, the image of the
first screen of a page taller than its screen, its frames, its findings, its bands where it is
too tall for one image, and what the report says of each screen.

The pieces are sites of the foundations being built, under the neutral brand, which gives a
site's width at each of the four sizes. No test needs a browser: where a run reads the HTML
renderer's pages, `viewing_browser.draw` is replaced, as the look's own tests replace it."""

from __future__ import annotations

import copy
import json
import re
from collections.abc import Iterator, Mapping
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest

from tests.test_visual_communication_look import (
    COLUMN,
    Browser,
    folder_of,
    html_report,
    name_browser,
    plugins,  # noqa: F401  # an autouse fixture: the renderers a run imports
    previewed,
    report_of,
    reports_hold_their_schema,  # noqa: F401  # an autouse fixture: each report holds its schema
    run_look,
    viewing,
    write_program,
)
from tests.test_visual_communication_site import project_of, site_location
from tests.visual_communication_project import (
    CAPABILITY,
    bound,
    project,
    write,
    write_piece,
    yaml_text,
)

#: The piece every test draws: a site of a short page and a tall one.
SITE = "screens"

#: The four sizes of the foundations' axis `device`, each a key of the piece.
SIZES = ("desktop", "tablet", "phone", "projector")

#: How many cards the tall page holds, one under another: enough that it is taller than its
#: screen at every size.
CARDS = 40


def column() -> dict[str, Any]:
    """The site's own column: its steps down one column, each a card of the starter."""
    held = copy.deepcopy(COLUMN)
    held["parts"]["down"]["draw"] = "starter/card"
    return held


def site_of(
    root: Path, *, sizes: tuple[str, ...] = SIZES, exports: tuple[str, ...] = ("svg",)
) -> Path:
    """The site location, with the site `screens` drawn at `sizes`: its page `short`, a card
    its screen holds whole at every size, and its page `tall`, a column of cards taller than its
    screen at every size, each with no header and no footer."""
    site_location(root)
    portal = project_of(root, "portal").piece
    write_piece(
        root,
        SITE,
        top="foundations/site",
        brand="neutral",
        modes={"device": list(sizes)},
        exports=list(exports),
        lock=dict(portal.lock),
    )
    write(root / "visual/pieces" / SITE / "components" / "column.yaml", yaml_text(column()))
    steps = [
        {"id": f"s{number}", "head": f"Step {number}", "text": "One line of the step's text."}
        for number in range(1, CARDS + 1)
    ]
    content = {
        "pages": [
            {
                "id": "short",
                "layout": "standard",
                "main": {
                    "use": "starter/card",
                    "head": "Short",
                    "text": "A page one screen holds.",
                },
            },
            {
                "id": "tall",
                "layout": "standard",
                "main": {"use": "piece/column", "steps": steps},
            },
        ]
    }
    write(root / "visual/pieces" / SITE / "content.en.yaml", yaml_text(bound("content", **content)))
    return root


@pytest.fixture
def site(tmp_path: Path) -> Path:
    return site_of(project(tmp_path))


def size_of(root: Path, key: str) -> str:
    """The size the key `key` of the site names."""
    drawn = viewing.opened(root, SITE)
    size = drawn.size_of(drawn.size_key(key))
    assert size is not None
    return size


def pages_at(root: Path) -> dict[str, dict[str, Mapping[str, Any]]]:
    """The site's pages at each size, by their ids, as its scenes hold them."""
    drawn = viewing.opened(root, SITE)
    found: dict[str, dict[str, Mapping[str, Any]]] = {}
    for _, result in viewing.scenes(drawn, ["en"], facts=previewed(drawn)):
        size = drawn.size_of(result.scene.size_key)
        assert size is not None
        pages = viewing.pages_of(result.scene.to_dict())
        found[size] = {page["id"].rsplit("[", 1)[-1].rstrip("]"): page for page in pages}
    return found


def screens_in(report: Mapping[str, Any], page: str) -> list[dict[str, Any]]:
    """The images of the first screen of the page whose id ends `[<page>]`, in the report's
    order."""
    return [image for image in report[viewing.FIRST_SCREENS] if image["page"].endswith(f"[{page}]")]


# --- the shares, the rule's words (DEC-080 point 1) ----------------------------------------------

GRAPHIC = CAPABILITY / "rule-sets" / "graphic.md"

#: The words of a share's two numbers, as `RS-GRAPHIC-001` writes them.
COUNTS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "nine": 9, "sixteen": 16}
PARTS = {"halves": 2, "thirds": 3, "quarters": 4, "fifths": 5, "ninths": 9, "sixteenths": 16}


def rule_shares() -> tuple[dict[str, Fraction], str]:
    """The share of a page's width `RS-GRAPHIC-001`'s words give its screen at each size, and the
    size whose share a page takes at any other, or drawn at no size."""
    text = GRAPHIC.read_text(encoding="utf-8")
    [said] = re.findall(r"A page's screen is as wide as the page, and as tall as (.*?)\. ", text)
    given, _, rest = said.partition(", and as at ")
    [default] = re.findall(r"^`(\w+)` at any other size", rest)
    shares: dict[str, Fraction] = {}
    for count, part, sizes in re.findall(
        r"(\w+) (\w+)(?: of that width)? ((?:(?:and )?at `\w+`(?: and |, | )?)+)", given
    ):
        for size in re.findall(r"`(\w+)`", sizes):
            shares[size] = Fraction(COUNTS[count], PARTS[part])
    return shares, default


def test_the_step_holds_the_shares_the_rule_s_words_give() -> None:
    shares, default = rule_shares()
    assert shares == viewing.SCREEN_SHARES
    assert default == viewing.SCREEN_DEFAULT
    assert set(shares) == set(SIZES)


@pytest.mark.parametrize(
    ("size", "height"),
    [
        ("desktop", 720.0),
        ("projector", 720.0),
        ("tablet", 1600.0),
        ("phone", 2275.56),
        ("print", 720.0),
        (None, 720.0),
    ],
)
def test_a_screen_is_as_tall_as_its_size_s_share_of_the_page_s_width(
    size: str | None, height: float
) -> None:
    """At a size the rule gives no share, or drawn at no size, a page takes the desktop's."""
    page = {"width": 1280.0, "height": 9000.0}
    assert viewing.screen_height(page, size) == height


def test_the_line_is_the_screen_s_height_with_no_margin() -> None:
    assert viewing.holds_whole({"width": 1280.0, "height": 720.0}, 720.0)
    assert not viewing.holds_whole({"width": 1280.0, "height": 720.01}, 720.0)


def test_a_first_screen_is_one_strip_from_the_top_or_none_where_the_screen_holds_the_page() -> None:
    page = {"width": 390.0, "height": 5000.0, "children": []}
    assert viewing.first_screen(page, 1.0, 693.33) == (viewing.Region(0.0, 693.33),)
    assert viewing.first_screen({**page, "height": 693.33}, 1.0, 693.33) == ()


def test_a_first_screen_too_tall_for_one_image_is_cut_as_the_page_s_bands_are() -> None:
    page = {"width": 390.0, "height": 5000.0, "children": []}
    scale = viewing.LONG_EDGE / 400
    cut = viewing.first_screen(page, scale, 693.33)
    assert cut == viewing.bands(page, scale, 693.33)
    assert len(cut) == 2
    assert cut[0].top == 0 and cut[-1].top + cut[-1].height == pytest.approx(693.33)
    assert all(viewing.pixels(each.height, scale) <= viewing.LONG_EDGE for each in cut)


# --- which pages have a screen (DEC-080 point 1) ---------------------------------------------

#: The content of a figure, a page alone.
FIGURE = {"body": {"use": "starter/card", "head": "A figure", "text": "Its body."}}


def test_a_site_s_pages_have_a_screen(site: Path) -> None:
    assert viewing.has_screen(project_of(site, SITE))


def test_a_page_alone_and_a_page_of_a_top_that_asks_for_a_height_have_none(tmp_path: Path) -> None:
    root = site_location(project(tmp_path))
    lock = dict(project_of(root, "portal").piece.lock)
    write_piece(root, "figure", top="foundations/figure", brand="neutral", lock=lock)
    write_piece(root, "slides", top="foundations/deck", brand="neutral", lock=lock)
    slide = {"id": "claim", "layout": "slide", "title": "A claim"}
    for name, content in (("figure", FIGURE), ("slides", {"slides": [slide]})):
        write(
            root / f"visual/pieces/{name}/content.en.yaml", yaml_text(bound("content", **content))
        )
    assert not viewing.has_screen(project_of(root, "figure"))
    assert not viewing.has_screen(project_of(root, "slides"))


# --- the first screen through the SVG renderer (DEC-080 point 4) ------------------------------


def test_the_pages_hold_what_the_tests_ask_of_them(site: Path) -> None:
    """The short page fits its screen at every size, and the tall page is taller than its
    screen at every size."""
    for size, pages in pages_at(site).items():
        short, tall = pages["short"], pages["tall"]
        assert viewing.holds_whole(short, viewing.screen_height(short, size)), size
        assert not viewing.holds_whole(tall, viewing.screen_height(tall, size)), size


def test_the_report_gives_each_page_s_screen_at_each_key_and_whether_it_holds_the_page(
    site: Path,
) -> None:
    shown = run_look(site, SITE, "--every-key")
    assert shown.returncode == 0, shown.stderr
    report = report_of(site, SITE)
    pages = pages_at(site)
    keys = sorted({image["key"] for image in report["images"]})
    assert len(keys) == len(SIZES)
    expected = []
    for key in keys:
        size = size_of(site, key)
        for number, name in enumerate(("short", "tall"), 1):
            page = pages[size][name]
            height = viewing.screen_height(page, size)
            expected.append(
                {
                    "language": "en",
                    "key": key,
                    "page": page["id"],
                    "number": number,
                    "height": height,
                    "holds-whole": name == "short",
                }
            )
    held = sorted(report[viewing.SCREENS], key=lambda each: (each["key"], each["number"]))
    assert held == sorted(expected, key=lambda each: (each["key"], each["number"]))


def test_the_first_screen_of_a_page_taller_than_its_screen_is_an_image_of_its_own_at_each_size(
    site: Path,
) -> None:
    assert run_look(site, SITE, "--every-key").returncode == 0
    report, pages = report_of(site, SITE), pages_at(site)
    assert screens_in(report, "short") == []
    assert all(".first-screen" not in image["image"] for image in report["images"])
    firsts = screens_in(report, "tall")
    assert sorted(image["key"] for image in firsts) == sorted(
        {image["key"] for image in report["images"]}
    )
    for image in firsts:
        size = size_of(site, image["key"])
        page = pages[size]["tall"]
        scale = viewing.page_scale(page)
        assert image["image"] == f"{SITE}.en.{image['key']}.2.first-screen.png"
        assert "band" not in image
        assert image["pixels"] == {
            "width": viewing.pixels(page["width"], scale),
            "height": viewing.pixels(viewing.screen_height(page, size), scale),
        }
        assert (folder_of(site, SITE) / image["image"]).is_file()


def test_beside_a_first_screen_lie_the_frames_of_what_it_shows_and_it_takes_its_page_s_findings(
    site: Path,
) -> None:
    assert run_look(site, SITE).returncode == 0
    report = report_of(site, SITE)
    [first] = screens_in(report, "tall")
    own = [image for image in report["images"] if image["page"] == first["page"]]
    assert first["findings"] == own[0]["findings"]
    assert first["measured-by"] == own[0]["measured-by"]
    frames = (folder_of(site, SITE) / first["frames"]).read_text(encoding="utf-8")
    held = json.loads(frames)
    assert held[viewing.FIRST_SCREEN] is True
    page = pages_at(site)["desktop"]["tall"]
    screen = viewing.screen_height(page, "desktop")
    shown = {frame["id"] for frame in held["elements"]}
    below = [element["id"] for element, _, top in viewing._placed(page) if top > screen]
    assert below and not shown & set(below)
    assert page["id"] in shown


def test_the_run_prints_each_screen_and_the_images_of_each_first_screen(site: Path) -> None:
    shown = run_look(site, SITE)
    assert shown.returncode == 0, shown.stderr
    lines = shown.stdout.splitlines()
    [short, tall] = report_of(site, SITE)[viewing.SCREENS]
    assert (
        f"screen: {short['page']} (en, default): {short['height']:g} px tall, and holds the page "
        f"whole, which its own image shows"
    ) in lines
    assert (
        f"first screen: {tall['page']} (en, default): {tall['height']:g} px tall, top to bottom: "
        f"{SITE}.en.default.2.first-screen.png"
    ) in lines
    assert not any(line.startswith("bands:") and "first-screen" in line for line in lines)


def test_a_page_alone_takes_no_screen_and_no_first_screen(tmp_path: Path) -> None:
    root = site_location(project(tmp_path))
    lock = dict(project_of(root, "portal").piece.lock)
    write_piece(
        root, "figure", top="foundations/figure", brand="neutral", exports=["svg"], lock=lock
    )
    write(root / "visual/pieces/figure/content.en.yaml", yaml_text(bound("content", **FIGURE)))
    assert run_look(root, "figure").returncode == 0
    report = report_of(root, "figure")
    assert report[viewing.SCREENS] == []
    assert report[viewing.FIRST_SCREENS] == []


def test_a_first_screen_too_tall_for_one_image_is_drawn_in_bands_in_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A long edge of 400 pixels leaves a phone's first screen too tall for one image."""
    root = site_of(project(tmp_path), sizes=("phone",))
    monkeypatch.setattr(viewing, "LONG_EDGE", 400)
    shown = run_look(root, SITE)
    assert shown.returncode == 0, shown.stderr
    report = report_of(root, SITE)
    firsts = screens_in(report, "tall")
    assert len(firsts) > 1
    page = pages_at(root)["phone"]["tall"]
    screen = viewing.screen_height(page, "phone")
    cut = viewing.first_screen(page, viewing.page_scale(page), screen)
    assert [image["band"] for image in firsts] == [
        {"number": number, "of": len(cut), "top": top, "height": height}
        for number, (top, height) in enumerate(cut, 1)
    ]
    assert [image["image"] for image in firsts] == [
        f"{SITE}.en.{firsts[0]['key']}.2.first-screen.band-{number}.png"
        for number in range(1, len(cut) + 1)
    ]
    assert all(max(image["pixels"].values()) <= 400 for image in firsts)
    names = ", ".join(image["image"] for image in firsts)
    assert any(line.endswith(f"top to bottom: {names}") for line in shown.stdout.splitlines())


# --- the first screen through the HTML renderer (DEC-080 point 4) ----------------------------


@pytest.fixture
def drawing(monkeypatch: pytest.MonkeyPatch) -> Iterator[Browser]:
    """The browser `draw` and `draw_forced` are handed, in place of one."""
    drawn = Browser()
    monkeypatch.setattr(viewing.viewing_browser, "draw", drawn)
    monkeypatch.setattr(viewing.viewing_browser, "draw_forced", drawn.forced)
    yield drawn


def html_site(tmp_path: Path, **sizes: Any) -> Path:
    root = site_of(project(tmp_path), exports=("html",), **sizes)
    name_browser(root, write_program(tmp_path / "browser" / "chromium"))
    return root


def width_of(pages: Mapping[str, Mapping[str, Any]]) -> float:
    """The width of a size, its widest page's."""
    return max(page["width"] for page in pages.values())


def drawn_through(root: Path, drawing: Browser) -> None:
    """The pages of each size of a page file were handed to the browser with the regions of each
    first screen, cut at the scale that size was drawn at, and the report names an image of each
    region in order, with its band where the first screen has more than one."""
    report, pages = html_report(root, SITE), pages_at(root)
    for call in drawing.calls:
        [held] = [entry["keys"] for entry in report["page-files"] if entry["file"] == call["name"]]
        [key] = [key for key in held if width_of(pages[size_of(root, key)]) == call["width"]]
        size = size_of(root, key)
        for handed in call["pages"]:
            page = next(each for each in pages[size].values() if each["id"] == handed.id)
            screen = viewing.screen_height(page, size)
            assert handed.screen == viewing.first_screen(page, call["scale"], screen)
            images = [
                image
                for image in report[viewing.FIRST_SCREENS]
                if image["key"] == key and image["page"] == handed.id
            ]
            many = len(handed.screen) > 1
            assert [image.get("band") for image in images] == [
                {"number": number, "of": len(handed.screen), "top": top, "height": height}
                if many
                else None
                for number, (top, height) in enumerate(handed.screen, 1)
            ]
            assert all(image[viewing.FORCED] is None for image in images)


def test_through_a_browser_the_first_screen_is_drawn_at_each_size_at_the_file_s_scale(
    tmp_path: Path, drawing: Browser
) -> None:
    """The short page asks a phone's file for a scale at which the tall page's first screen is
    too tall for one image, so that first screen is drawn in bands."""
    root = html_site(tmp_path)
    shown = run_look(root, SITE, "--every-key")
    assert shown.returncode == 0, shown.stderr
    through_html = html_report(root, SITE)
    drawn_through(root, drawing)
    assert any("band" in image for image in screens_in(through_html, "tall"))
    assert screens_in(through_html, "short") == []
    assert run_look(root, SITE, "--every-key", "--renderer", "svg").returncode == 0
    through_svg = report_of(root, SITE)
    # The HTML renderer's run goes file by file, and the projector's file is its own.
    html_screens, svg_screens = (
        sorted(report[viewing.SCREENS], key=lambda each: (each["key"], each["number"]))
        for report in (through_html, through_svg)
    )
    assert html_screens == svg_screens


def test_through_a_browser_a_first_screen_too_tall_for_one_image_is_cut_as_a_page_is(
    tmp_path: Path, drawing: Browser, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = html_site(tmp_path, sizes=("phone",))
    monkeypatch.setattr(viewing, "LONG_EDGE", 400)
    assert run_look(root, SITE).returncode == 0
    drawn_through(root, drawing)
    assert len(screens_in(html_report(root, SITE), "tall")) > 1


def test_no_first_screen_is_drawn_under_a_forced_palette(tmp_path: Path, drawing: Browser) -> None:
    root = html_site(tmp_path, sizes=("desktop",))
    assert run_look(root, SITE, viewing.ASK_FORCED).returncode == 0
    report = html_report(root, SITE)
    assert [image[viewing.FORCED] for image in screens_in(report, "tall")] == [None]
    [plain, forced] = drawing.calls
    assert [page.screen != () for page in plain["pages"]] == [False, True]
    assert all(page.screen == () for page in forced["pages"])
