"""One page file shows each window the size that fits it (visual-communication DEC-102 points 1, 2
and 4): which sizes share a file, which a window shows, what the file holds of each, and the
ground it carries on around its pages.

These tests read the file and start no browser; `test_visual_communication_page_sizes_browser.py`
holds what a real browser makes of it.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import pytest

from tests.in_process import load
from tests.test_visual_communication_html import arrow, box, draw, fixed, page_of, said
from tests.test_visual_communication_pipeline import on_devices, project_of, stand_in_scenes
from tests.test_visual_communication_svg import COLOURS, element, scene
from tests.visual_communication_producer import png
from tests.visual_communication_project import importable

(window_sizes, shared_files, page_drawings, page_ground, pl, keys, tokens, seam, html, decl) = load(
    "visual-communication",
    "window_sizes",
    "shared_files",
    "page_drawings",
    "page_ground",
    "pipeline",
    "keys",
    "tokens",
    "plugins.seam",
    "plugins.html",
    "plugins.html_declaration",
)

SHARE = decl.DECLARATION["pages"]["shows-from"]
PAIRS = decl.HOLDS_MODES["html"]
SIZES = decl.HOLDS_SIZES["html"]

PHONE, TABLET, PROJECTOR = "device.phone", "device.tablet", "device.projector"
NIGHT = "colour-scheme.dark"

#: The axes the grouping tests draw over, the devices in the foundations' order.
AXES = {
    "colour-scheme": tokens.Axis("colour-scheme", "value", ("light", "dark"), "light"),
    "device": tokens.Axis("device", "size", ("desktop", "projector", "tablet", "phone"), "desktop"),
    "paper": tokens.Axis("paper", "size", ("a4", "a5"), "a4"),
}


# --- which size a window shows (point 2) --------------------------------------------------------


@pytest.mark.parametrize(
    ("widths", "shown"),
    [
        (
            {"desktop": 1440, "phone": 390},
            {320: "phone", 1079: "phone", 1080: "desktop", 2200: "desktop"},
        ),
        (
            {"desktop": 1280, "tablet": 768, "phone": 390},
            {575: "phone", 576: "tablet", 959: "tablet", 960: "desktop"},
        ),
        ({"desktop": 1000, "tablet": 768}, {768: "tablet", 768.5: "desktop"}),
        ({"desktop": 1024, "tablet": 768}, {768: "tablet", 769: "desktop"}),
        ({"phone": 390, "desktop": 1440}, {1079: "phone", 1080: "desktop"}),
    ],
    ids=["two", "three", "close", "at-the-share-itself", "the-smaller-named-first"],
)
def test_a_window_shows_the_largest_size_it_reaches_three_quarters_of(
    widths: Mapping[str, float], shown: Mapping[float, str]
) -> None:
    ranges = window_sizes.ranges(widths, SHARE)
    assert {window: window_sizes.shown_at(ranges, window) for window in shown} == shown


def test_each_window_shows_one_size_and_no_gap_lies_between_two() -> None:
    ranges = window_sizes.ranges({"desktop": 1000, "tablet": 768, "phone": 390}, SHARE)
    for window in (each / 4 for each in range(0, 6000)):
        assert sum(held.holds(window) for held in ranges.values()) == 1, window


def test_the_ranges_are_media_queries_that_an_xml_file_can_hold() -> None:
    ranges = window_sizes.ranges({"desktop": 1000, "tablet": 768, "phone": 390}, SHARE)
    assert {size: held.media() for size, held in ranges.items()} == {
        "desktop": "(width>768px)",
        "tablet": "(768px>=width>=576px)",
        "phone": "(576px>width)",
    }


# --- which sizes share a file (point 1) ---------------------------------------------------------


def files(widths: Mapping[str, float | None], *schemes: str, **named: list[str]) -> Any:
    """The files of a piece over `named` in `schemes`, `widths` each size's by its key."""
    every = keys.combinations({"colour-scheme": list(schemes or ("light",)), **named}, AXES)
    held = {}
    for combination in every:
        key = keys.key_of(combination, AXES)
        size = keys.key_of({**combination, "colour-scheme": "light"}, AXES)
        held[key] = widths[size]
    return shared_files.files_of(every, AXES, PAIRS, SIZES, held)


@pytest.mark.parametrize(
    ("devices", "widths", "expected"),
    [
        (["desktop"], {"default": 1440}, [("default",)]),
        (["desktop", "phone"], {"default": 1440, PHONE: 390}, [("default", PHONE)]),
        (
            ["desktop", "tablet", "phone"],
            {"default": 1280, TABLET: 768, PHONE: 390},
            [("default", PHONE, TABLET)],
        ),
        (
            ["desktop", "projector", "phone"],
            {"default": 1440, PROJECTOR: 1920, PHONE: 390},
            [("default", PHONE), (PROJECTOR,)],
        ),
        (
            ["desktop", "tablet", "phone"],
            {"default": 800, TABLET: 800, PHONE: 390},
            [("default", PHONE), (TABLET,)],
        ),
        (
            ["tablet", "phone"],
            {TABLET: 600, PHONE: 600.004},
            [(PHONE,), (TABLET,)],
        ),
        (["desktop", "phone"], {"default": None, PHONE: None}, [("default",), (PHONE,)]),
    ],
    ids=["one", "two", "three", "a-projector", "equal", "equal-as-written", "fixed-pages"],
)
def test_the_sizes_a_window_tells_apart_share_a_file(
    devices: list[str], widths: Mapping[str, float | None], expected: Any
) -> None:
    assert files(widths, device=devices) == expected


def test_each_size_in_a_file_is_there_in_each_mode() -> None:
    widths = {"default": 1440, PHONE: 390}
    assert files(widths, "light", "dark", device=["desktop", "phone"]) == [
        ("default", NIGHT, PHONE, f"{NIGHT}+{PHONE}")
    ]


def test_a_size_axis_no_window_tells_apart_keeps_its_files_apart() -> None:
    widths = {"default": 1440, PHONE: 390, "paper.a5": 1440, f"{PHONE}+paper.a5": 390}
    assert files(widths, device=["desktop", "phone"], paper=["a4", "a5"]) == [
        ("default", PHONE),
        ("paper.a5", f"{PHONE}+paper.a5"),
    ]


def test_a_sizes_width_is_its_widest_pages_and_a_deck_has_none() -> None:
    drawn = {**scene(), "pages": ["a", "b"], "children": [page_of("a", 200, 90)]}
    drawn["children"].append(page_of("b", 340, 90))
    assert shared_files.page_width(drawn) == 340
    assert shared_files.page_width(fixed(drawn)) is None


# --- what the file holds of each size (points 1 and 2) ------------------------------------------


def ground_box(width: float, height: float, fill: str = "surface", **look: Any) -> dict[str, Any]:
    return element("box", "figure/back", x=0, y=0, width=width, height=height, fill=fill, **look)


def sized(size: str, width: float, *children: dict[str, Any], height: float = 200) -> Any:
    """A scene of one size: a page `width` px wide on a ground, holding `children`."""
    drawn = scene(ground_box(width, height), *children, width=width, height=height)
    return {**drawn, "size-key": size}


def render(
    scenes: Mapping[str, Any],
    *,
    colours: Mapping[str, Any] | None = None,
    pictures: Mapping[str, Any] | None = None,
) -> Any:
    """The page file that holds `scenes`, by their keys."""
    from tests.test_visual_communication_html import FILES

    combinations = {
        key: {"colour-scheme": "dark" if NIGHT in key else "light", "contrast": "standard"}
        for key in scenes
    }
    return html.render(
        scenes=scenes,
        form="html",
        keys=combinations,
        colours={key: (colours or {}).get(key, COLOURS) for key in scenes},
        font_file=FILES.__getitem__,
        pictures={key: (pictures or {}).get(key, {}) for key in scenes},
    )


DESKTOP_PAGE = sized("default", 1440, box("figure/a"), said("figure/title", "Plan"))
PHONE_PAGE = sized(PHONE, 390, box("figure/a"), said("figure/title", "Note"))
BOTH = {"default": DESKTOP_PAGE, PHONE: PHONE_PAGE}


def tree(file: bytes) -> ElementTree.Element:
    return ElementTree.fromstring(file)


def drawings(file: bytes) -> dict[str, ElementTree.Element]:
    """Each drawing of the file, by the size it names."""
    mark = decl.MARKS["drawing"]
    return {node.attrib[mark]: node for node in tree(file).iter() if mark in node.attrib}


def under(file: bytes, media: str) -> str:
    """Every rule the file lays under the media query `media`, each block in order."""
    text, found, at = file.decode(), [], 0
    opening = f"@media {media}{{"
    while (at := text.find(opening, at)) >= 0:
        start = at = at + len(opening)
        depth = 1
        while depth:
            depth += {"{": 1, "}": -1}.get(text[at], 0)
            at += 1
        found.append(text[start : at - 1])
    return "".join(found)


def test_a_file_holds_each_sizes_drawing_and_hides_the_others_by_the_windows_width() -> None:
    made = render(BOTH)
    held = drawings(made.document)

    assert list(held) == ["default", PHONE]
    for size, words in (("default", "Plan"), (PHONE, "Note")):
        assert words in "".join(held[size].itertext())
        [page] = [node for node in held[size].iter() if "data-page" in node.attrib]
        assert page.get("data-page") == "figure"
    wide, narrow = under(made.document, "(width>=1080px)"), under(made.document, "(1080px>width)")
    assert '[data-drawing]:not([data-drawing="default"]){display:none}' in wide
    assert f'[data-drawing]:not([data-drawing="{PHONE}"]){{display:none}}' in narrow
    assert "<script" not in made.document.decode()
    assert made.pages == ["figure"]


def test_a_file_of_one_size_holds_no_drawing_of_its_own_and_no_rule_of_a_width() -> None:
    text = render({"default": DESKTOP_PAGE}).document.decode()
    assert 'data-drawing="' not in text
    assert not re.search(r"@media [^{]*width[<>=]", text)


def test_each_size_paints_a_role_in_its_own_value_in_each_mode() -> None:
    def coloured(red: float) -> dict[str, Any]:
        return {**COLOURS, "accent": {"components": [red, 0, 0], "alpha": 1}}

    night_phone = f"{NIGHT}+{PHONE}"
    scenes = {"default": DESKTOP_PAGE, NIGHT: DESKTOP_PAGE, PHONE: PHONE_PAGE}
    scenes[night_phone] = PHONE_PAGE
    reds = {"default": 1.0, NIGHT: 0.8, PHONE: 0.6, night_phone: 0.4}
    made = render(scenes, colours={key: coloured(red) for key, red in reds.items()})

    values = r"--accent:(#[0-9a-f]{6})"
    wide, narrow = under(made.document, "(width>=1080px)"), under(made.document, "(1080px>width)")
    assert re.findall(values, wide) == ["#ff0000", "#cc0000"]
    assert re.findall(values, narrow) == ["#990000", "#660000"]
    assert len(re.findall(values, made.document.decode())) == 4


def test_a_picture_both_sizes_show_lies_in_the_file_once_with_each_face_and_arrowhead(
    tmp_path: Path,
) -> None:
    file = tmp_path / "picture.png"
    file.write_bytes(png(2, 2, (0, 0, 0, 255)))
    image = element(
        "image", "figure/picture", x=0, y=0, width=40, height=40,
        preserveAspectRatio="xMidYMid meet", source="picture-file", file="p.png",
    )  # fmt: skip
    shown = {"figure/picture": seam.Shown(file, seam.PNG)}
    scenes = {
        "default": sized("default", 1440, image, arrow("figure/line"), said("figure/t", "Ab")),
        PHONE: sized(PHONE, 390, image, arrow("figure/line"), said("figure/t", "Bc")),
    }

    made = render(scenes, pictures={"default": shown, PHONE: shown})

    text, root = made.document.decode(), tree(made.document)
    assert made.losses == []
    assert text.count("data:image/png;base64,") == 1
    assert text.count("@font-face") == 1
    ids = [node.attrib["id"] for node in root.iter() if "id" in node.attrib]
    assert len(ids) == len(set(ids))
    outside = set(ids)
    for drawing in drawings(made.document).values():
        outside -= {node.get("id") for node in drawing.iter()}
    pointed = {
        each
        for drawing in drawings(made.document).values()
        for node in drawing.iter()
        for value in node.attrib.values()
        for each in re.findall(r"url\(#([^)]+)\)", value) + re.findall(r"^#(.+)$", value)
    }
    assert pointed and pointed <= outside


def test_two_sizes_with_gradients_share_no_id_and_hide_none() -> None:
    def lit(red: float) -> dict[str, Any]:
        ends = ({"components": [red, 0, 0], "alpha": 1}, {"components": [0, 0, red], "alpha": 1})
        return {**COLOURS, "accent": {**COLOURS["accent"], "gradient": running(*ends)}}

    made = render(BOTH, colours={"default": lit(1.0), PHONE: lit(0.5)})

    root = tree(made.document)
    defined = [n.get("id") for n in root.iter() if n.tag.endswith("Gradient")]
    assert len(defined) == len(set(defined)) >= 2
    inside = [
        node
        for drawing in drawings(made.document).values()
        for node in drawing.iter()
        if node.tag.endswith("Gradient")
    ]
    assert inside == []


@pytest.mark.parametrize(
    "scenes",
    [
        {"default": sized("default", 400), PHONE: sized(PHONE, 400)},
        {"default": fixed(sized("default", 1440)), PHONE: fixed(sized(PHONE, 390))},
    ],
    ids=["equal-widths", "fixed-pages"],
)
def test_a_file_of_sizes_no_window_tells_apart_is_refused(scenes: Mapping[str, Any]) -> None:
    with pytest.raises(ValueError, match="no window's width tells the sizes"):
        render(scenes)


def test_a_loss_of_one_size_names_its_keys_and_one_of_every_size_names_none() -> None:
    odd = element("polygon", "figure/odd", x=0, y=0, width=9, height=9)
    night_phone = f"{NIGHT}+{PHONE}"
    phone = sized(PHONE, 390, odd)
    one = render({"default": sized("default", 1440), PHONE: phone, night_phone: phone})
    assert [(loss.what, loss.key) for loss in one.losses] == [
        ("figure/odd", PHONE),
        ("figure/odd", night_phone),
    ]
    both = render({"default": sized("default", 1440, odd), PHONE: phone})
    assert [(loss.what, loss.key) for loss in both.losses] == [("figure/odd", None)]


def test_a_colour_lacking_in_a_sizes_one_key_names_that_key() -> None:
    lacking = {role: colour for role, colour in COLOURS.items() if role != "accent"}
    made = render(BOTH, colours={PHONE: lacking})
    assert {(loss.what, loss.key) for loss in made.losses} == {("figure/a", PHONE)}


# --- the ground around the pages (point 4) ------------------------------------------------------

WHITE = {"components": [1.0, 1.0, 1.0], "alpha": 1}
RED = {"components": [1.0, 0.0, 0.0], "alpha": 1}


def on_ground(colour: Mapping[str, Any] | None, *more: dict[str, Any], **look: Any) -> Any:
    """What a file whose page's ground box paints `colour` carries on around it."""
    page = page_of("figure", 200, 100, *more, ground_box(200, 100, "back", **look))
    return page_ground.ground([page], {"back": colour, "red": RED})


def running(first: Mapping[str, Any], last: Mapping[str, Any]) -> dict[str, Any]:
    """A gradient from the colour `first` to the colour `last`, as the code holds it."""
    return {"angle": 90, "stops": [{**first, "position": 0}, {**last, "position": 1}]}


def test_the_ground_is_the_plain_fill_of_the_first_box_that_covers_the_page() -> None:
    assert on_ground(RED) == RED
    lit = {**RED, "gradient": running(WHITE, RED)}
    assert on_ground(lit) == lit
    small = element("box", "figure/s", x=0, y=0, width=199, height=100, fill="red")
    assert on_ground(WHITE, small) == WHITE
    over = element("box", "figure/o", x=-5, y=-5, width=300, height=200, fill="red")
    assert on_ground(WHITE, over) == RED


@pytest.mark.parametrize(
    "colour",
    [
        None,
        {**RED, "alpha": 0.9},
        {**RED, "gradient": running(WHITE, {**RED, "alpha": 0.5})},
        {**RED, "glass": {"blur": 4, "tint": {**WHITE, "alpha": 0.4}}},
    ],
    ids=["no-colour", "see-through", "a-see-through-stop", "glass"],
)
def test_the_browsers_ground_stays_where_any_of_the_fill_lets_what_lies_under_it_show(
    colour: Any,
) -> None:
    assert on_ground(colour) is None


def test_the_browsers_ground_stays_where_no_box_covers_the_page_or_its_corners_are_round() -> None:
    assert page_ground.ground([page_of("figure", 200, 100)], {"back": RED}) is None
    assert on_ground(RED, rx=8) is None
    assert page_ground.ground([], {}) is None


def test_a_ground_moved_by_its_group_covers_the_page_where_it_lies() -> None:
    back = element("box", "figure/back", x=-10, y=-10, width=200, height=100, fill="back")
    group = element("group", "figure/g", x=10, y=10, width=9, height=9, children=[back])
    assert page_ground.ground([page_of("figure", 200, 100, group)], {"back": RED}) == RED
    off = {**group, "x": 12}
    assert page_ground.ground([page_of("figure", 200, 100, off)], {"back": RED}) is None


def test_pages_of_one_ground_carry_it_on_and_pages_that_differ_keep_the_browsers() -> None:
    def two(second: str) -> Any:
        pages = [
            page_of("one", 200, 100, ground_box(200, 100, "red")),
            page_of("two", 300, 100, ground_box(300, 100, second)),
        ]
        return page_ground.ground(pages, {"red": RED, "white": WHITE, "also-red": dict(RED)})

    assert two("also-red") == RED
    assert two("white") is None


def paged(*fills: str) -> dict[str, Any]:
    """A scene of a page for each of `fills`, its ground."""
    pages = [
        page_of(f"p{at}", 200, 100, ground_box(200, 100, fill)) for at, fill in enumerate(fills)
    ]
    return {**scene(), "pages": [page["id"] for page in pages], "children": pages}


GROUND_RULES = "screen and (forced-colors:none)"


def test_a_file_carries_its_ground_on_a_screen_in_each_mode_and_not_under_forced_colours() -> None:
    dark = {**COLOURS, "surface": {"components": [0, 0, 0], "alpha": 1}}
    see_through = {**COLOURS, "surface": {**COLOURS["surface"], "alpha": 0.5}}
    combinations = {
        "default": {"colour-scheme": "light", "contrast": "standard"},
        NIGHT: {"colour-scheme": "dark", "contrast": "standard"},
    }
    for night, said_there in ((dark, "#000000"), (see_through, "Canvas")):
        file = draw(
            paged("surface"), keys=combinations, colours={"default": COLOURS, NIGHT: night}
        ).document
        text = file.decode()
        assert re.findall(r"--_around:([^;}]+)", text) == ["#ffffff", said_there]
        assert "html{background:var(--_around,Canvas)}" in under(file, GROUND_RULES)
        assert text.count("var(--_around") == 1


def test_the_gap_between_two_pages_keeps_the_browsers_ground() -> None:
    made = draw(paged("surface", "surface", "surface")).document
    body = made.decode().split("<body>")[1]
    assert body.count(page_ground.GAP) == 2
    assert "[data-gap]{height:24px;margin-bottom:-24px;background:Canvas}" in under(
        made, GROUND_RULES
    )
    apart = draw(paged("surface", "ink")).document.decode()
    assert page_ground.GAP not in apart and "--_around" not in apart


def test_a_file_of_fixed_pages_keeps_its_backdrop() -> None:
    text = draw(fixed(paged("surface", "surface"))).document.decode()
    assert "--_around" not in text and page_ground.GAP not in text


# --- through the engine -------------------------------------------------------------------------


def test_a_piece_on_two_devices_gives_one_file_named_by_its_first_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    importable(monkeypatch, html)
    project = project_of(
        on_devices(
            tmp_path, modes={"colour-scheme": ["light", "dark"], "device": ["desktop", "phone"]}
        )
    )
    [(language, held, made)] = pl.drawn(project, stand_in_scenes(project), "html")
    assert (language, held) == ("en", ("default", NIGHT, PHONE, f"{NIGHT}+{PHONE}"))
    assert list(drawings(made.document)) == ["default", PHONE]


def test_a_file_holds_the_sizes_whose_scenes_are_at_hand(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    importable(monkeypatch, html)
    project = project_of(on_devices(tmp_path))
    phone = [each for each in stand_in_scenes(project) if each[1].scene.size_key == PHONE]
    [(_, held, made)] = pl.drawn(project, phone, "html")
    assert held == (PHONE,)
    assert drawings(made.document) == {}


def test_two_languages_may_group_their_sizes_otherwise() -> None:
    """Each language's widths group its own files, so the grouping takes one language's."""
    wide = files({"default": 800, PHONE: 390}, device=["desktop", "phone"])
    alike = files({"default": 390, PHONE: 390}, device=["desktop", "phone"])
    assert (wide, alike) == ([("default", PHONE)], [("default",), (PHONE,)])
