"""A brand's gradients (visual-communication DEC-095): what a brand writes beside a colour, how
aliases, modes and an order's steps carry it, how each renderer draws it, what forced colours
do with it, and what the checks measure and report.

- **The brand** is a copy of the test brand, or of the neutral brand being built, whose token
  files a test edits, so each test goes through the reader a piece's brand goes through. The
  starter's `layers` is drawn from the library's own file, which no test edits.
- **The renderers** draw one scene, handed colours as the pipeline hands them. Each file is
  read back: the SVG and the HTML as XML, the PDF by its shadings. What each draws is held to
  one gradient worked out here from the record's own words, so the three agree.
- **A project's commands,** the check and the release, run whole on a project whose own brand
  gives gradients: the reader keeps a finding beside the brand it returns, so a test that
  reads the brand's values alone passes over it.
- **The check of contrast** reads real letters: the runs name the test brand's committed font,
  and each case places a word where the plain colour passes, or fails, by the arithmetic
  beside it.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Callable, Mapping, Sequence
from fractions import Fraction
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import pytest

from tests.in_process import load, run_main
from tests.test_visual_communication_before_after import committed
from tests.test_visual_communication_trunks import drawn as drawn_ties
from tests.visual_communication_project import (
    RELEASED_FOUNDATIONS,
    TEST_BRAND,
    bound,
    copy_library,
    hold_shipped,
    importable,
    made_flat,
    project,
    version_folder,
    write,
    write_list,
    write_piece,
    yaml_text,
)

(
    canvas,
    check,
    checks,
    code,
    colour_steps,
    contrast,
    css,
    dtcg,
    findings,
    gradient_laying,
    gradient_losses,
    gradients,
    html,
    html_declaration,
    json_writer,
    pdf,
    pdf_declaration,
    pl,
    release,
    render,
    seam,
    svg,
    svg_declaration,
    switching,
    text,
    tokens,
) = load(
    "visual-communication",
    "canvas",
    "check.py",
    "checks",
    "code",
    "colour_steps",
    "contrast",
    "plugins.css",
    "plugins.dtcg",
    "findings",
    "gradient_laying",
    "gradient_losses",
    "gradients",
    "plugins.html",
    "plugins.html_declaration",
    "plugins.json",
    "plugins.pdf",
    "plugins.pdf_declaration",
    "pipeline",
    "release.py",
    "render.py",
    "plugins.seam",
    "plugins.svg",
    "plugins.svg_declaration",
    "switching",
    "text",
    "tokens",
)

FONT = TEST_BRAND / "fonts" / "SourceSansPro-Regular.otf"
KEY = "pkit.visual-communication"
DARK = "colour-scheme.dark"
#: Each code writer, with the file a declaration names and the form of its spelling.
WRITERS = {
    "css": ("web/brand.css", 1),
    "json": ("web/brand.json", 2),
    "dtcg": ("web/dtcg/brand.resolver.json", 1),
}
SVG = "{http://www.w3.org/2000/svg}"


def srgb(red: float, green: float, blue: float, alpha: float = 1) -> dict[str, Any]:
    return {"colorSpace": "srgb", "components": [red, green, blue], "alpha": alpha}


BLACK, WHITE = srgb(0, 0, 0), srgb(1, 1, 1)
DEEP, PALE = srgb(0.4, 0.05, 0.1), srgb(1, 0.75, 0.5)


def stop(position: float, colour: Any) -> dict[str, Any]:
    """A stop as a brand writes it."""
    return {"color": colour, "position": position}


def held(position: float, colour: Mapping[str, Any]) -> dict[str, Any]:
    """A stop as the code holds it."""
    return {
        "position": position,
        "components": list(colour["components"]),
        "alpha": colour["alpha"],
    }


def running(*stops: tuple[float, Mapping[str, Any]], **direction: Any) -> dict[str, Any]:
    """A gradient as the code holds it, through `stops`."""
    return {**direction, "stops": [held(position, colour) for position, colour in stops]}


# --- what a brand writes ----------------------------------------------------------------------


def edited(file: Path, edit: Callable[[dict[str, Any]], None]) -> None:
    given = json.loads(file.read_text(encoding="utf-8"))
    edit(given)
    file.write_text(json.dumps(given), encoding="utf-8")


def with_gradients(token: dict[str, Any], **held_: Any) -> None:
    """Writes the gradients `held_` beside the plain colour of a token, `line` a line's."""
    named = {"line-gradient" if key == "line" else "gradient": each for key, each in held_.items()}
    token["$extensions"] = {KEY: named}


def read_brand(
    tmp_path: Path,
    edit: Callable[[dict[str, Any]], None],
    dark: Callable[[dict[str, Any]], None] | None = None,
) -> Any:
    """The test brand with its base token file edited, and its dark one, read as a piece's
    brand is."""
    root = project(tmp_path)
    foundations = copy_library(root, RELEASED_FOUNDATIONS, "foundations", "1.0.0")
    brand = copy_library(root, TEST_BRAND, "test-brand", "1.0.0")
    edited(brand / "tokens" / "base.tokens.json", edit)
    if dark is not None:
        edited(brand / "tokens" / "dark.tokens.json", dark)
    return tokens.read_brand(brand, tokens.read_scope({"foundations": foundations}))


STRAIGHT = {"angle": 80, "stops": [stop(0, DEEP), stop(1, PALE)]}
TAIL = {"stops": [stop(0, {**DEEP, "alpha": 0}), stop(1, DEEP)]}


def test_a_gradient_lies_beside_the_plain_colour_and_an_alias_carries_it(tmp_path: Path) -> None:
    """The accent's role aliases the private token that holds the gradient, so it takes it, and
    the document of values still holds the plain colour alone."""

    def edit(given: dict[str, Any]) -> None:
        with_gradients(given["scheme"]["accent"], fill=STRAIGHT, line=TAIL)

    brand = read_brand(tmp_path, edit)

    assert list(brand.findings) == []
    assert brand.gradients_of("accent", {}) == {
        "gradient": running((0, DEEP), (1, PALE), angle=80),
        "line-gradient": running((0, {**DEEP, "alpha": 0}), (1, DEEP)),
    }
    assert set(brand.resolve("accent", {})) == {"colorSpace", "components", "alpha"}
    assert brand.gradients_of("text-primary", {}) == {}


def test_a_token_takes_from_its_alias_each_key_it_does_not_hold_itself(tmp_path: Path) -> None:
    own = {"center": [0.5, -0.25], "stops": [stop(0, WHITE), stop(1, "{palette.black}")]}

    def edit(given: dict[str, Any]) -> None:
        with_gradients(given["scheme"]["accent"], fill=STRAIGHT, line=TAIL)
        with_gradients(given["accent"], fill=own)

    brand = read_brand(tmp_path, edit)

    taken = brand.gradients_of("accent", {})
    assert taken == {
        "gradient": running((0, WHITE), (1, BLACK), center=[0.5, -0.25]),
        "line-gradient": running((0, {**DEEP, "alpha": 0}), (1, DEEP)),
    }


def test_a_stop_takes_the_plain_colour_of_what_it_aliases_its_own_token_among_them(
    tmp_path: Path,
) -> None:
    def edit(given: dict[str, Any]) -> None:
        with_gradients(
            given["accent"], fill={"angle": 0, "stops": [stop(0, "{accent}"), stop(1, WHITE)]}
        )

    brand = read_brand(tmp_path, edit)

    plain = brand.resolve("accent", {})
    assert brand.gradients_of("accent", {}) == {
        "gradient": running((0, plain), (1, WHITE), angle=0)
    }


def test_a_mode_that_gives_the_token_a_value_replaces_it_whole_and_any_other_keeps_it(
    tmp_path: Path,
) -> None:
    """The dark scheme gives the accent's private token a plain colour, so it draws flat there;
    the surface's gradient stands on a token the dark scheme leaves, whose stops alias colours
    it changes."""

    def edit(given: dict[str, Any]) -> None:
        with_gradients(given["scheme"]["accent"], fill=STRAIGHT)
        ends = [stop(0, "{scheme.ink}"), stop(1, "{scheme.paper}")]
        with_gradients(given["surface"], fill={"angle": 0, "stops": ends})

    brand = read_brand(tmp_path, edit)
    dark = {"colour-scheme": "dark"}

    assert brand.gradients_of("accent", dark) == {}
    for at in ({}, dark):
        ink, paper = brand.resolve("text-primary", at), brand.resolve("background", at)
        assert brand.gradients_of("surface", at) == {
            "gradient": running((0, ink), (1, paper), angle=0)
        }
    assert brand.gradients_of("surface", {}) != brand.gradients_of("surface", dark)


@pytest.mark.parametrize(
    ("given", "said"),
    [
        ({"stops": [stop(0, DEEP), stop(1, PALE)]}, "holds `stops` and one of `angle` and"),
        ({**STRAIGHT, "center": [0, 0]}, "holds `stops` and one of `angle` and"),
        ({**STRAIGHT, "angle": "80"}, "has an `angle` that is no number of degrees"),
        ({"center": [0], "stops": STRAIGHT["stops"]}, "has a `center` that is no two numbers"),
        ({"angle": 0, "stops": [stop(0, DEEP)]}, "lists fewer than two `stops`"),
        ({"angle": 0, "stops": [stop(0.5, DEEP), stop(0.5, PALE)]}, "has a stop 2 at 0.5, not"),
        ({"angle": 0, "stops": [stop(0, DEEP), stop(1.2, PALE)]}, "whose `position` is no"),
        ({"angle": 0, "stops": [stop(0, "red"), stop(1, PALE)]}, "has a stop 1 whose `color`"),
    ],
)
def test_a_gradient_of_another_shape_is_refused_naming_what_is_wrong(
    tmp_path: Path, given: dict[str, Any], said: str
) -> None:
    with pytest.raises(tokens.TokenError) as refused:
        read_brand(tmp_path, lambda held_: with_gradients(held_["accent"], fill=given))
    [found] = refused.value.findings
    assert (found.code, found.where) == ("token-value", "accent")
    assert said in found.message


def test_only_a_colour_takes_one_and_a_line_gives_its_own_direction(tmp_path: Path) -> None:
    with pytest.raises(tokens.TokenError) as refused:
        read_brand(tmp_path / "line", lambda given: with_gradients(given["accent"], line=STRAIGHT))
    assert "a line gives its own direction" in refused.value.findings[0].message

    def on_a_space(given: dict[str, Any]) -> None:
        with_gradients(given["space"]["1"], fill=STRAIGHT)

    with pytest.raises(tokens.TokenError) as refused:
        read_brand(tmp_path / "space", on_a_space)
    assert refused.value.findings[0].code == "tokens-shape"


@pytest.mark.parametrize("given", [None, {}, {"files": {}, "measure": "file"}])
def test_a_colour_holds_its_gradients_and_nothing_else_there(tmp_path: Path, given: Any) -> None:
    def edit(held_: dict[str, Any]) -> None:
        held_["accent"]["$extensions"] = {KEY: given}

    with pytest.raises(tokens.TokenError) as refused:
        read_brand(tmp_path, edit)
    [found] = refused.value.findings
    assert (found.code, found.where) == ("tokens-shape", "accent")


@pytest.mark.parametrize(
    ("place", "lone", "fix"),
    [
        (("scheme", "accent"), "gradient", "`$value`"),
        (("scheme", "accent"), "line-gradient", "`$value`"),
        (("scheme",), "gradient", "the token of each colour"),
        ((), "gradient", "the token of each colour"),
    ],
    ids=["a-fills", "a-lines", "a-group-of-tokens", "the-files-top"],
)
def test_a_gradient_with_no_value_beside_it_gives_nothing_and_asks_for_attention(
    tmp_path: Path, place: tuple[str, ...], lone: str, fix: str
) -> None:
    """It fails nothing, as `tight-lines` in a group's `$extensions` does not (DEC-053 point
    4), and the token keeps what the base file gives it."""

    def dark(given: dict[str, Any]) -> None:
        node = given
        for name in place:
            node = node[name]
        node.pop("$value", None)
        node["$extensions"] = {KEY: {lone: TAIL if lone == "line-gradient" else STRAIGHT}}

    brand = read_brand(tmp_path, lambda given: None, dark)

    assert [each.code for each in brand.findings] == ["gradient-alone"]
    [found] = brand.findings
    assert (found.level, found.where) == (findings.ATTENTION, ".".join(place))
    assert found.file.endswith("tokens/dark.tokens.json")
    assert found.who == "the releaser of the brand `test-brand`"
    assert f"`{lone}`" in found.message
    assert fix in found.fix
    assert brand.gradients_of("accent", {"colour-scheme": "dark"}) == {}


# --- a brand's pairs --------------------------------------------------------------------------


def ground(*stops: tuple[float, Any], plain: Any = WHITE) -> Callable[[dict[str, Any]], None]:
    """An edit that gives the page's ground `plain` and a gradient through `stops`."""

    def edit(given: dict[str, Any]) -> None:
        given["background"]["$value"] = plain
        with_gradients(
            given["background"], fill={"angle": 0, "stops": [stop(at, each) for at, each in stops]}
        )

    return edit


def on_the_ground(brand: Any) -> tuple[list[str], list[str]]:
    """What the brand's findings, and its facts, say of the primary text on it."""
    return tuple(  # pyright: ignore[reportReturnType] two lists, one of each
        [
            f"{each.code} {each.level}"
            for each in found
            if "`text-primary` on" in each.message and "`default`" in each.message
        ]
        for found in (brand.findings, brand.facts)
    )


def test_a_pair_over_a_gradient_fails_where_no_colour_passes_and_states_where_some_fall_short(
    tmp_path: Path,
) -> None:
    grey = srgb(0.3, 0.3, 0.3)
    some = read_brand(tmp_path / "some", ground((0, WHITE), (1, grey)))
    none = read_brand(tmp_path / "none", ground((0, srgb(0.2, 0.2, 0.2)), (1, grey)))
    every = read_brand(tmp_path / "every", ground((0, WHITE), (1, srgb(0.9, 0.9, 0.9))))

    assert on_the_ground(every) == ([], [])
    assert on_the_ground(some) == ([], [f"pair-gradient {findings.FACT}"])
    assert on_the_ground(none) == ([f"pair-contrast {findings.FAILS}"], [])


def test_a_pair_s_plain_colour_still_fails_and_a_see_through_stop_leaves_it_to_the_drawing(
    tmp_path: Path,
) -> None:
    dark = srgb(0.2, 0.2, 0.2)
    plain = read_brand(tmp_path / "plain", ground((0, WHITE), (1, WHITE), plain=dark))
    clear = read_brand(tmp_path / "clear", ground((0, WHITE), (1, {**dark, "alpha": 0.5})))

    assert on_the_ground(plain) == ([f"pair-contrast {findings.FAILS}"], [])
    assert on_the_ground(clear) == ([f"pair-translucent {findings.ATTENTION}"], [])


@pytest.mark.parametrize(
    ("plain", "first", "said", "mended"),
    [
        (1, 1, "its `gradient` is see-through at stop 2 (at 1) in", "that stop"),
        (1, 0.5, "see-through at stop 1 (at 0) and stop 2 (at 1) in", "those stops"),
        (0.5, 1, "`background` is translucent", "`background`"),
    ],
    ids=["one-stop", "two-stops", "the-plain-colour"],
)
def test_a_see_through_pair_names_what_is_see_through(
    tmp_path: Path, plain: float, first: float, said: str, mended: str
) -> None:
    stops = ((0, {**WHITE, "alpha": first}), (1, {**WHITE, "alpha": 0.5}))
    brand = read_brand(tmp_path, ground(*stops, plain={**WHITE, "alpha": plain}))

    [found] = [
        each
        for each in brand.findings
        if "`text-primary` on" in each.message and "`default`" in each.message
    ]
    assert found.code == "pair-translucent"
    assert said in found.message
    assert ("is translucent" in found.message) == (plain < 1)
    assert found.fix.startswith(f"give {mended} an opaque colour")


# --- an order's steps and ends ----------------------------------------------------------------


def test_a_step_mixes_the_ends_at_each_stop_of_either_in_the_first_ends_direction() -> None:
    grey = srgb(0.5, 0.5, 0.5)
    first = {**BLACK, "gradient": running((0, BLACK), (0.5, grey), angle=30)}
    last = {**WHITE, "gradient": running((0, WHITE), (1, BLACK), center=[0, 0])}
    names = {share: f"step(first,last,{share})" for share in ("0", "1/2", "1")}
    scene = {"children": [{"type": "box", "fill": name} for name in names.values()]}

    values = colour_steps.values_at(scene, {"first": first, "last": last})

    assert values[names["0"]] == first
    assert values[names["1"]] == last
    middle = values[names["1/2"]]["gradient"]
    assert middle["angle"] == 30
    assert "center" not in middle
    assert [each["position"] for each in middle["stops"]] == [0, 0.5, 1]
    half = Fraction(1, 2)
    at_half = colour_steps.spread(grey, colour_steps.spread(WHITE, BLACK, half), half)
    assert middle["stops"][1]["components"] == at_half["components"]


def test_an_end_with_no_gradient_counts_as_its_plain_colour_and_a_step_has_none_for_a_line() -> (
    None
):
    first = {**BLACK, "line-gradient": running((0, BLACK), (1, WHITE))}
    last = {**WHITE, "gradient": running((0, WHITE), (1, BLACK), angle=10)}
    scene = {"children": [{"type": "box", "fill": f"step(first,last,{s})"} for s in ("0", "1/2")]}

    plain, middle = colour_steps.values_at(scene, {"first": first, "last": last}).values()

    assert set(plain) == {"colorSpace", "components", "alpha"}
    assert set(middle) == {"colorSpace", "components", "alpha", "gradient"}
    assert middle["gradient"]["stops"][1]["components"] == [0, 0, 0]


def order(tmp_path: Path, first: Any, last: Any, ink: Any = BLACK, *, ends: Any = None) -> set[str]:
    """What the neutral brand being built, made flat, finds of its order, light: its ends'
    gradients through `first` and `last`, over the ends' plain colours `ends`, and its text
    `ink`."""
    root = project(tmp_path)
    held_ = {name: hold_shipped(root, name) for name in ("foundations", "neutral")}
    folders = {name: version_folder(root, name, each.version) for name, each in held_.items()}

    def edit(given: dict[str, Any]) -> None:
        scheme = given["scheme"]["order"]
        for place, (end, stops) in enumerate((("first", first), ("last", last))):
            scheme[end]["$value"] = (ends or (stops[0][1], stops[0][1]))[place]
            if len(stops) > 1:
                line = [stop(at, colour) for at, colour in stops]
                with_gradients(scheme[end], fill={"angle": 0, "stops": line})
        given["family"]["order"]["text"]["$value"] = ink

    edited(made_flat(folders["neutral"]) / "tokens" / "base.tokens.json", edit)
    scope = tokens.read_scope({"foundations": folders["foundations"]})
    brand = tokens.read_brand(folders["neutral"], scope)
    return {
        each.code
        for each in brand.findings
        if each.code.startswith("order-") and "`default`" in each.message
    }


def test_an_orders_text_lies_on_one_side_of_every_colour_of_both_ends_gradients(
    tmp_path: Path,
) -> None:
    mid, pale, dark = srgb(0.7, 0.7, 0.7), srgb(0.9, 0.9, 0.9), srgb(0.05, 0.05, 0.05)
    ink = srgb(0.2, 0.2, 0.2)

    assert order(tmp_path / "one", [(0, mid), (1, pale)], [(0, pale)], ink) == set()
    # The first end's plain colour is lighter than the text, and its gradient ends darker.
    crossed = order(tmp_path / "crossed", [(0, mid), (1, dark)], [(0, pale)], ink)
    assert "order-text-between" in crossed


def test_which_end_stands_out_most_is_read_from_average_colours(tmp_path: Path) -> None:
    """On the white page, ends of one mid grey, whose gradients part them: the last runs to a
    darker grey, so its average stands out more, though both plain colours are alike."""
    mid, pale, deep = srgb(0.7, 0.7, 0.7), srgb(0.95, 0.95, 0.95), srgb(0.55, 0.55, 0.55)
    ends = (mid, mid)

    right = order(tmp_path / "right", [(0, mid), (1, deep)], [(0, mid), (1, pale)], ends=ends)
    wrong = order(tmp_path / "wrong", [(0, mid), (1, pale)], [(0, mid), (1, deep)], ends=ends)

    assert (right, wrong) == (set(), {"order-first-weaker"})


# --- how a gradient lies ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("angle", "start", "end"),
    [
        (0, (50, 40), (50, 0)),
        (90, (0, 20), (100, 20)),
        (180, (50, 0), (50, 40)),
        # CSS's line for 45 degrees: |w sin| + |h cos| long, through the middle.
        (45, (15, 55), (85, -15)),
    ],
)
def test_an_angle_lies_as_csss_linear_gradient_does(
    angle: float, start: tuple[float, float], end: tuple[float, float]
) -> None:
    laid = gradient_laying.on_frame(running((0, BLACK), (1, WHITE), angle=angle), (0, 0, 100, 40))
    assert laid.start == pytest.approx(start)
    assert laid.end == pytest.approx(end)


def test_a_centre_is_a_circle_whose_end_falls_on_the_farthest_corner() -> None:
    round_ = running((0, BLACK), (1, WHITE), center=[0.25, -0.5])
    laid = gradient_laying.on_frame(round_, (10, 10, 100, 40))
    assert laid.start == (35, -10)
    assert laid.radius == pytest.approx(math.hypot(75, 60))
    assert laid.position(110, 50) == pytest.approx(1)


@pytest.mark.parametrize(
    ("through", "shares_trunk", "word"),
    [
        ([(0, 0), (50, 0), (50, 40), (100, 40)], False, None),
        ([(0, 0), (50, 0), (50, 40), (100, 40)], True, "shares-trunk"),
        ([(0, 0), (120, 0), (120, 40), (100, 40)], False, "runs-back"),
        ([(0, 0), (50, 0), (50, 50), (0, 50), (0, 0)], False, "ends-meet"),
    ],
)
def test_a_line_that_can_carry_none_is_told_by_its_geometry(
    through: list[tuple[float, float]], shares_trunk: bool, word: str | None
) -> None:
    assert gradient_laying.plain_word(through, shares_trunk=shares_trunk) == word


def test_the_engine_marks_each_line_of_a_shared_trunk_and_no_other() -> None:
    def marks(result: Any) -> list[Any]:
        found = [result.scene.find(f"top/links[{key}s]/l") for key in "ab"]
        return [element.properties.get("no-gradient") for element in found]

    assert marks(drawn_ties("ab", "to", slot_y="=@space.4")) == ["shares-trunk", "shares-trunk"]
    assert marks(drawn_ties("ab", slot_y="=@space.4")) == [None, None]


# --- the three renderers ----------------------------------------------------------------------


CLEAR = {**DEEP, "alpha": 0.2}
#: A fill's gradient with a see-through stop, a round one, and a line that fades from its tail.
FADING = {**DEEP, "gradient": running((0, CLEAR), (0.5, PALE), (1, DEEP), angle=90)}
GLOW = {**PALE, "gradient": running((0, WHITE), (1, DEEP), center=[0.5, 0.5])}
ARROW = {**DEEP, "line-gradient": running((0, {**DEEP, "alpha": 0}), (1, PALE))}
FLAT = srgb(0.2, 0.4, 0.6)
COLOURS = {"fading": FADING, "glow": GLOW, "arrow": ARROW, "flat": FLAT, "paper": WHITE}


def element(kind: str, trace: str, **properties: Any) -> dict[str, Any]:
    named = {name.replace("_", "-"): value for name, value in properties.items()}
    return {"type": kind, "id": trace, **named, "sources": {}}


def box(trace: str, fill: str, *, at: Sequence[float] = (0, 0, 100, 40), **more: Any) -> Any:
    x, y, width, height = at
    return element("box", trace, x=x, y=y, width=width, height=height, fill=fill, **more)


def line(trace: str, *points: tuple[float, float], stroke: str = "arrow", **more: Any) -> Any:
    (x1, y1), (x2, y2) = points[0], points[-1]
    bends = {"points": [{"x": x, "y": y} for x, y in points]} if len(points) > 2 else {}
    given = {"x": 0, "y": 0, "width": 0, "height": 0, "x1": x1, "y1": y1, "x2": x2, "y2": y2}
    return element("line", trace, **given, stroke=stroke, stroke_width=2, **bends, **more)


def scene(*children: dict[str, Any]) -> dict[str, Any]:
    page = element("group", "figure", x=0, y=0, width=200, height=100, page=True)
    return {
        "piece": "flow",
        "language": "en",
        "size-key": "default",
        "pages": ["figure"],
        "children": [{**page, "children": list(children)}],
    }


def handed(colours: Mapping[str, Any]) -> dict[str, Any]:
    """Colours as the pipeline hands a renderer them."""
    return gradients.handed(colours)


def as_svg(drawn: dict[str, Any], colours: Mapping[str, Any] = COLOURS) -> tuple[Any, Any]:
    made = svg.render(
        drawn, key="default", colours=handed(colours), font_file=lambda _: FONT, pictures={}
    )
    return ElementTree.fromstring(made.pages[0].svg), made.losses


#: The combinations a file that switches modes holds here.
HELD = {"default": {"colour-scheme": "light"}, DARK: {"colour-scheme": "dark"}}


def by_key(
    render: Callable[..., Any], form: str, drawn: dict[str, Any], light: Any, dark: Any
) -> Any:
    """A file of `form` that holds both schemes, each with its own colours."""
    return render(
        scenes=dict.fromkeys(HELD, drawn),
        form=form,
        keys=HELD,
        colours={"default": handed(light), DARK: handed(dark)},
        font_file=lambda _: FONT,
        pictures={"default": {}, DARK: {}},
    )


def as_html(drawn: dict[str, Any], light: Any = COLOURS, dark: Any = None) -> tuple[Any, Any]:
    made = by_key(html.render, "html", drawn, light, dark or light)
    return ElementTree.fromstring(made.document.decode().split("\n", 1)[1]), made.losses


def as_pdf(drawn: dict[str, Any], colours: Mapping[str, Any] = COLOURS) -> tuple[str, Any]:
    made = pdf.render(
        drawn, key="default", colours=handed(colours), font_file=lambda _: FONT, pictures={}
    )
    return made.document.decode("latin-1"), made.losses


def painted(root: Any, trace: str) -> Any:
    """The element of a file drawn for the trace id `trace`."""
    [found] = [each for each in root.iter() if each.get("data-id") == trace]
    return found


def shows(root: Any, reference: str) -> dict[str, Any]:
    """What a paint `reference` of an SVG or HTML file draws: a gradient's kind, its place and its
    stops, each its position, its colour and its opacity. A page file's property is read in its
    plain rule."""
    named = re.fullmatch(r"var\((--[^)]+)\)", reference)
    if named:
        sheet = "".join(each.text or "" for each in root.iter() if each.tag.endswith("style"))
        plain = sheet[sheet.index(":root{") : sheet.index("}", sheet.index(":root{"))]
        reference = plain.split(f"{named.group(1)}:")[1].split(";")[0]
    found = re.fullmatch(r"url\(#(.+)\)", reference)
    if found is None:
        return {"colour": reference}
    [defined] = [each for each in root.iter() if each.get("id") == found.group(1)]
    place = {
        name: float(value) for name, value in defined.items() if name not in ("id", "gradientUnits")
    }
    stops = [
        (
            float(each.get("offset", "")),
            each.get("stop-color"),
            float(each.get("stop-opacity", "1")),
        )
        for each in defined
    ]
    return {"kind": defined.tag.removeprefix(SVG), "place": place, "stops": stops}


def shadings(written: str) -> list[dict[str, Any]]:
    """Each shading of a PDF, as its kind, its place, the positions its colours change at and its
    colours there."""
    found = []
    for kind, space, coords, body in re.findall(
        r"/ShadingType (\d) /ColorSpace /(\w+) /Coords \[([^\]]*)\] /Function (.*?) /Extend",
        written,
    ):
        firsts = [tuple(map(float, each.split())) for each in re.findall(r"/C0 \[([^\]]*)\]", body)]
        lasts = [tuple(map(float, each.split())) for each in re.findall(r"/C1 \[([^\]]*)\]", body)]
        bounds = re.search(r"/Bounds \[([^\]]*)\]", body)
        assert bounds is not None
        found.append(
            {
                "kind": int(kind),
                "space": space,
                "place": [float(each) for each in coords.split()],
                "positions": [0.0, *map(float, bounds.group(1).split()), 1.0],
                "values": [*firsts, lasts[-1]],
            }
        )
    return found


def eight_bit(values: Sequence[float]) -> str:
    return "#" + "".join(f"{int(each * 255 + 0.5):02x}" for each in values)


def test_each_renderer_draws_a_fills_gradient_alike_its_see_through_stops_among_them() -> None:
    """Across a frame 100 px wide at 20 px in, a gradient at 90 degrees runs from its left edge
    to its right. Each file holds the same stops at the same positions, and each colour lies
    on the run in Oklab, premultiplied."""
    drawn = scene(box("figure/a", "fading", at=(20, 10, 100, 40)))
    vector, _ = as_svg(drawn)
    page, _ = as_html(drawn)
    written, _ = as_pdf(drawn)

    in_svg = shows(vector, painted(vector, "figure/a").get("fill"))
    in_html = shows(page, painted(page, "figure/a").get("fill"))
    assert len(shadings(written)) == 2
    mask, colour = sorted(shadings(written), key=lambda each: each["space"])

    assert in_svg == in_html
    assert in_svg["kind"] == "linearGradient"
    assert in_svg["place"] == {"x1": 20, "y1": 30, "x2": 120, "y2": 30}
    assert colour["place"] == mask["place"] == [20, 30, 120, 30]
    assert (colour["space"], mask["space"]) == ("DeviceRGB", "DeviceGray")
    assert [at for at, _, _ in in_svg["stops"]] == colour["positions"]
    assert [each for _, each, _ in in_svg["stops"]] == [eight_bit(v) for v in colour["values"]]
    assert [alpha for _, _, alpha in in_svg["stops"]] == [v for (v,) in mask["values"]]
    # The first stop shows a fifth of itself, and the run rises to whole at the second.
    assert in_svg["stops"][0][2] == 0.2
    for position, _, alpha in in_svg["stops"]:
        true = gradients.colour_at(FADING["gradient"], position)
        assert alpha == pytest.approx(true["alpha"], abs=0.001)


def test_a_pdfs_soft_mask_lies_in_the_pages_own_units_wherever_its_part_lies() -> None:
    """macOS's reader cuts a form's box to the page's box in the form's units, so the form is
    written in the page's points, and its matrix undoes the page's and the group's moves."""
    group = element("group", "figure/g", x=30, y=20, width=100, height=40)
    written, _ = as_pdf(scene({**group, "children": [box("figure/g/a", "fading")]}))

    form = re.search(
        r"(?s)/Subtype /Form.*?/BBox \[(.*?)\] /Matrix \[(.*?)\].*?stream\n(.*?) cm", written
    )
    assert form is not None
    bounds, off, onto = ([float(each) for each in part.split()] for part in form.groups())
    assert bounds == [0, 0, 150, 75]  # 200 by 100 px at 0.75 pt
    assert onto == [0.75, 0, 0, -0.75, 22.5, 60]
    # `off` after `onto` moves nothing.
    x, y = onto[0] * 40 + onto[4], onto[3] * 10 + onto[5]
    assert (off[0] * x + off[4], off[3] * y + off[5]) == pytest.approx((40, 10), abs=1e-3)


def test_each_renderer_draws_a_round_gradient_about_its_centre() -> None:
    drawn = scene(
        element("ellipse", "figure/a", x=0, y=0, width=60, height=80, fill="glow"),
    )
    vector, _ = as_svg(drawn)
    page, _ = as_html(drawn)
    in_svg = shows(vector, painted(vector, "figure/a").get("fill"))
    assert in_svg.get("kind") == "radialGradient"
    [shading] = shadings(as_pdf(drawn)[0])
    assert in_svg == shows(page, painted(page, "figure/a").get("fill"))
    assert in_svg["place"] == {"cx": 30, "cy": 40, "r": 50}
    assert (shading["kind"], shading["place"]) == (3, [30, 40, 0, 30, 40, 50])


def test_an_edge_takes_the_gradient_of_a_fill_of_its_own_colour_and_no_other() -> None:
    shared = scene(box("figure/a", "fading", stroke="fading", stroke_width=2))
    other = scene(box("figure/a", "fading", stroke="glow", stroke_width=2))

    for read, _ in (as_svg(shared), as_html(shared)):
        drawn = painted(read, "figure/a")
        assert shows(read, drawn.get("stroke")) == shows(read, drawn.get("fill"))
    assert "/Pattern CS /P0 SCN" in as_pdf(shared)[0]
    for read, _ in (as_svg(other), as_html(other)):
        assert shows(read, painted(read, "figure/a").get("stroke")) == {
            "colour": eight_bit(PALE["components"])
        }
    assert "1 0.75 0.5 RG" in as_pdf(other)[0]


def test_an_arrow_fades_from_its_tail_and_its_head_takes_the_colour_at_its_end() -> None:
    """A bent connector takes one straight gradient, from its start to its end. Its head is the
    gradient's last colour, not the plain one."""
    drawn = scene(line("figure/l", (10, 10), (50, 10), (50, 60), (90, 60), marker_end="arrow"))
    vector, losses = as_svg(drawn)
    page, more = as_html(drawn)
    written, further = as_pdf(drawn)

    assert (losses, more, further) == ([], [], [])
    along = {"x1": 10, "y1": 10, "x2": 90, "y2": 60}
    for read in (vector, page):
        drawn_line = painted(read, "figure/l")
        held_ = shows(read, drawn_line.get("stroke"))
        assert held_.get("place") == along
        assert (held_["stops"][0][2], held_["stops"][-1][2]) == (0, 1)
        marker = drawn_line.get("marker-end").removeprefix("url(#").removesuffix(")")
        [head] = [each for each in read.iter() if each.get("id") == marker]
        assert shows(read, head[0].get("fill")) == {"colour": eight_bit(PALE["components"])}
    assert [each["place"] for each in shadings(written)] == [[10, 10, 90, 60]] * 2
    assert "q 1 0.75 0.5 rg\n" in written


def test_what_takes_no_gradient_draws_its_plain_colour_and_loses_nothing() -> None:
    """A line in a colour with a fill's gradient alone, and a box in one with a line's."""
    drawn = scene(box("figure/b", "arrow"), line("figure/l", (0, 0), (90, 0), stroke="fading"))
    vector, losses = as_svg(drawn)

    assert losses == []
    assert painted(vector, "figure/b").get("fill") == eight_bit(DEEP["components"])
    assert painted(vector, "figure/l").get("stroke") == eight_bit(DEEP["components"])
    assert shadings(as_pdf(drawn)[0]) == []


def test_a_marked_line_draws_plain_and_each_renderer_reports_what_was_known_before_it_ran() -> None:
    drawn = scene(line("figure/l", (0, 0), (90, 0), marker_end="arrow", no_gradient="shares-trunk"))
    known = gradient_losses.of(
        drawn, svg_declaration.DECLARATION, {name: {"default": c} for name, c in COLOURS.items()}
    )

    vector, losses = as_svg(drawn)
    assert painted(vector, "figure/l").get("stroke") == eight_bit(DEEP["components"])
    assert losses == known
    [loss] = losses
    assert (loss.what, loss.did, loss.key) == ("figure/l", seam.APPROXIMATED, None)
    assert "the line shares a trunk with others" in loss.why
    for _, others in (as_html(drawn), as_pdf(drawn)):
        assert [(each.what, each.did, each.why) for each in others] == [
            (loss.what, loss.did, loss.why)
        ]
    # A line in a colour with no gradient for lines loses nothing by the mark.
    flat = scene(line("figure/l", (0, 0), (90, 0), stroke="flat", no_gradient="shares-trunk"))
    assert as_svg(flat)[1] == []


def test_a_renderer_whose_medium_has_no_gradient_is_known_to_draw_each_plain() -> None:
    flat = {**svg_declaration.DECLARATION, "name": "slides", "gradients": False}
    drawn = scene(
        box("figure/a", "fading"), box("figure/b", "flat"), line("figure/l", (0, 0), (9, 0))
    )
    colours = {name: {"default": colour} for name, colour in COLOURS.items()}

    lost = checks.losses(drawn, flat, colours)

    assert [(each.what, each.did) for each in lost] == [
        ("figure/a", seam.APPROXIMATED),
        ("figure/l", seam.APPROXIMATED),
    ]
    for declared in (svg_declaration, html_declaration, pdf_declaration):
        assert checks.losses(drawn, declared.DECLARATION, colours) == []


def test_a_file_that_switches_modes_holds_each_modes_gradient() -> None:
    """Dark gives the fading fill another gradient, the glow a plain colour, and the line's a
    gradient of its own. The switching file read in each mode paints as that mode's file."""
    dark = {
        **COLOURS,
        "fading": {**PALE, "gradient": running((0, PALE), (1, WHITE), angle=0)},
        "glow": FLAT,
        "arrow": {**PALE, "line-gradient": running((0, PALE), (1, {**WHITE, "alpha": 0.5}))},
        "flat": {**FLAT, "gradient": running((0, FLAT), (1, WHITE), angle=0)},
    }
    drawn = scene(
        box("figure/a", "fading", stroke="fading", stroke_width=2),
        element("ellipse", "figure/b", x=0, y=50, width=60, height=40, fill="glow"),
        box("figure/c", "flat", at=(100, 50, 50, 40)),
        line("figure/l", (10, 10), (90, 60), marker_end="arrow"),
    )

    made = by_key(svg.render, "svg-modes", drawn, COLOURS, dark)
    [page] = made.pages
    # Light's fading, glow and line, and dark's fading, flat and line.
    kinds = [each.tag.removeprefix(SVG) for each in ElementTree.fromstring(page.svg).iter()]
    assert (kinds.count("linearGradient"), kinds.count("radialGradient")) == (5, 1)
    for colours, signal in ((COLOURS, "light"), (dark, "dark")):
        [one] = svg.render(
            drawn, key="default", colours=handed(colours), font_file=lambda _: FONT, pictures={}
        ).pages
        assert switching.differences(page.svg, one.svg, {"prefers-color-scheme": signal}) == []
    [light] = svg.render(
        drawn, key="default", colours=handed(COLOURS), font_file=lambda _: FONT, pictures={}
    ).pages
    assert switching.differences(page.svg, light.svg, {"prefers-color-scheme": "dark"})


# --- forced colours ---------------------------------------------------------------------------


def forced(root: Any) -> dict[str, dict[str, str]]:
    """The declarations of a page file under forced colours, by each selector."""
    sheet = "".join(each.text or "" for each in root.iter() if each.tag.endswith("style"))
    body = sheet[sheet.index("@media (forced-colors:active){") + 30 :]
    found: dict[str, dict[str, str]] = {}
    for selectors, held_ in re.findall(r"([^{}]+)\{([^{}]*)\}", body):
        for selector in selectors.split(","):
            pairs = (each.split(":", 1) for each in held_.split(";") if each)
            found.setdefault(selector, {}).update(dict(pairs))
    return found


def fill_under_forced(root: Any, trace: str) -> str | None:
    """What the forced rules paint the fill of a shape with, the last that names it."""
    drawn = painted(root, trace)
    kind = drawn.tag.split("}")[-1]
    paint = f'[fill="{drawn.get("fill")}"]'
    rules = forced(root)
    found = None
    for selector in (f"[data-layer] {paint}", f"[data-layer] {kind}{paint}"):
        found = rules.get(selector, {}).get("fill", found)
    return found


def test_a_see_through_box_keeps_no_colour_of_the_brands_under_forced_colours() -> None:
    """Flat or gradient, and see-through in the dark scheme alone: each draws nothing there, and
    a stroke of its own still takes the reader's text colour. An opaque one takes the reader's
    background colour, a gradient's too."""
    veil = {**FLAT, "alpha": 0.4}
    colours = {**COLOURS, "veil": veil, "night": FLAT}
    dark = {**colours, "night": veil}
    drawn = scene(
        box("figure/gradient", "fading"),
        box("figure/flat", "veil", stroke="flat", stroke_width=1),
        element("ellipse", "figure/night", x=0, y=0, width=50, height=50, fill="night"),
        box("figure/opaque", "glow", stroke="flat", stroke_width=1),
        box("figure/plain", "flat", stroke="flat", stroke_width=1),
    )
    page, _ = as_html(drawn, colours, dark)

    assert fill_under_forced(page, "figure/gradient") == "none"
    assert fill_under_forced(page, "figure/flat") == "none"
    assert fill_under_forced(page, "figure/night") == "none"
    assert fill_under_forced(page, "figure/opaque") == "Canvas"
    assert fill_under_forced(page, "figure/plain") == "Canvas"
    assert forced(page)["[data-layer] [stroke]"] == {"stroke": "CanvasText"}


def test_an_opaque_gradient_with_no_stroke_takes_an_edge_under_forced_colours() -> None:
    page, _ = as_html(scene(box("figure/a", "glow")))

    fill = painted(page, "figure/a").get("fill")
    assert shows(page, fill).get("kind") == "radialGradient"
    assert forced(page)[f'[data-layer] rect[fill="{fill}"]:not([stroke])'] == {"fill": "CanvasText"}
    assert len([each for each in page.iter() if each.get("data-inset") is not None]) == 1


def test_a_see_through_sign_takes_what_an_opaque_one_does_under_forced_colours() -> None:
    sign = element("path", "figure/s", x=0, y=0, width=20, height=20, d="M 0 0 L 20 0 L 20 20 Z")
    colours = {"veil": {**FLAT, "alpha": 0.4}, "flat": FLAT}
    clear, _ = as_html(scene({**sign, "fill": "veil"}), colours)
    solid, _ = as_html(scene({**sign, "fill": "flat"}), colours)

    for page in (clear, solid):
        assert painted(page, "figure/s").get("data-clip") == "1"
        assert fill_under_forced(page, "figure/s") == "Canvas"


# --- the starter's layers, by a brand's values alone ------------------------------------------


def lit_project(tmp_path: Path, body: Mapping[str, Any]) -> Any:
    """The starter and the foundations being built, whole, and the neutral brand being built, made
    flat, with gradients on its order's ends, light and dark, and a fading one for lines on
    its neutral family's text, which a connector is drawn in: a piece that shows `body`."""
    root = project(tmp_path)
    held_ = {name: hold_shipped(root, name) for name in ("foundations", "starter", "neutral")}
    neutral = made_flat(version_folder(root, "neutral", held_["neutral"].version))

    def ends(first: Any, last: Any) -> Callable[[dict[str, Any]], None]:
        def edit(given: dict[str, Any]) -> None:
            scheme = given["scheme"]
            for name, colours in (("first", first), ("last", last)):
                token = scheme["order"][name]
                stops = [stop(0, "{scheme.order." + name + "}"), stop(1, colours)]
                with_gradients(token, fill={"angle": 100, "stops": stops})

        return edit

    def fading(given: dict[str, Any]) -> None:
        stops = [stop(0, {**FLAT, "alpha": 0}), stop(1, "{accent}")]
        with_gradients(given["family"]["neutral"]["text"], line={"stops": stops})

    folder = neutral / "tokens"
    edited(folder / "base.tokens.json", ends("{palette.grey.200}", "{palette.white}"))
    edited(folder / "base.tokens.json", fading)
    edited(folder / "dark.tokens.json", ends("{palette.grey.800}", "{palette.grey.900}"))
    write_piece(
        root,
        "lit",
        brand="neutral",
        modes={"colour-scheme": ["light", "dark"]},
        lock={name: each.version for name, each in held_.items()},
        exports=["svg", "svg-modes", "html", "pdf"],
    )
    pieces = root / "visual" / "pieces" / "lit"
    content = bound("content", body=dict(body), caption="Lit.")
    write(pieces / "content.en.yaml", yaml_text(content))
    piece = pl.read_piece(root, "visual", "lit")
    return pl.Project(piece, piece.lock, pl.Held(root, "visual"))


LEVELS = [
    {"id": key, "head": key.title(), "text": f"What {key} hold, in a sentence."}
    for key in ("decisions", "rules", "commands", "work")
]


#: The starter's layers with a note that a tie joins to a level.
LAYERS = {
    "use": "starter/layers",
    "levels": LEVELS,
    "notes": [{"id": "note", "head": "Holds across", "text": "What every level keeps to."}],
    "ties": [{"id": "tie", "from": {"item": "notes[note]"}, "to": {"item": "levels[work]"}}],
}


def test_the_starters_layers_draws_in_gradients_by_a_brands_values_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each level's box, and its edge with it, runs in a gradient of its own step, in each
    renderer and each scheme, the tie to a note fades from its tail, and the check finds
    nothing wrong in it."""
    importable(monkeypatch, svg, html, pdf)
    lit = lit_project(tmp_path, LAYERS)
    results = lit.scenes(facts=lit.piece.stand_ins)
    boxes = [f"figure/body/levels[{level['id']}]/box" for level in LEVELS]

    seen: dict[str, set[str]] = {}
    for _, group, made in pl.drawn(lit, results, "svg"):
        assert made.losses == []
        root = ElementTree.fromstring(made.pages[0].svg)
        for trace in boxes:
            drawn = painted(root, trace)
            shown_ = shows(root, drawn.get("fill"))
            assert shown_.get("kind") == "linearGradient"
            assert shown_ == shows(root, drawn.get("stroke"))
            seen.setdefault(trace, set()).add(f"{group} {shown_['stops']}")
        fades = shows(root, painted(root, "figure/body/ties[tie]/line").get("stroke"))["stops"]
        assert (fades[0][2], fades[-1][2]) == (0, 1)
    assert {len(each) for each in seen.values()} == {2}  # one gradient for each scheme
    assert len(set.union(*seen.values())) == 2 * len(boxes)

    [(_, _, page_file)] = pl.drawn(lit, results, "html")
    page = ElementTree.fromstring(page_file.document.decode().split("\n", 1)[1])
    assert all(shows(page, painted(page, trace).get("fill"))["stops"] for trace in boxes)
    [(_, _, first), _] = pl.drawn(lit, results, "pdf")
    # Each level's, and the tie's with its soft mask.
    assert len(shadings(first.document.decode("latin-1"))) == len(boxes) + 2
    assert (page_file.losses, first.losses) == ([], [])
    found = [*lit.brand.findings, *checks.scene_findings(lit, results)]
    assert [each for each in found if each.level == findings.FAILS] == []


# --- a project whose own brand gives gradients, through its commands --------------------------


def own_project(tmp_path: Path) -> Path:
    """A project whose own brand, not yet released, gives the accent a gradient for fills and
    one for lines, and its dark accent the same: a draft that draws a box in the accent, and
    the brand's code declared for each writer."""
    root = project(tmp_path)
    copy_library(root, RELEASED_FOUNDATIONS, "foundations", "1.0.0")
    brand = copy_library(root, TEST_BRAND, "test-brand", "1.0.0")
    for name in ("base", "dark"):
        edited(
            brand / "tokens" / f"{name}.tokens.json",
            lambda given: with_gradients(given["scheme"]["accent"], fill=STRAIGHT, line=TAIL),
        )
    listed = {"foundations": "shipped", "test-brand": "project"}
    write_list(
        root,
        {
            name: {"source": {"kind": kind}, "versions": {"1.0.0": {"released": False}}}
            for name, kind in listed.items()
        },
    )
    lock = dict.fromkeys(listed, "1.0.0")
    write_piece(root, "lit", modes={"colour-scheme": ["light", "dark"]}, lock=lock)
    plate = {"box": {"fill": "accent"}, "width": "=:width", "height": "=@space.4"}
    component = bound(
        "component",
        status="experimental",
        about="A plate in the accent.",
        fields={"type": "object"},
        parts={"plate": plate},
        preferred={"height": "=plate.bottom"},
    )
    content = bound("content", body={"use": "piece/plate"}, caption="Lit.")
    piece = root / "visual" / "pieces" / "lit"
    write(piece / "components" / "plate.yaml", yaml_text(component))
    write(piece / "content.en.yaml", yaml_text(content))
    for writer, (out, form) in WRITERS.items():
        fields = {"writer": writer, "form": form, "brand": "test-brand", "lock": lock, "out": out}
        write(root / "visual" / "code" / f"{writer}.yaml", yaml_text(bound("code", **fields)))
    return root


def checked(root: Path) -> list[dict[str, Any]]:
    """What `pkit visual check` finds in the project."""
    shown = run_main(check, "--json", cwd=root, env={"PKIT_COMMAND_DEADLINE": None})
    assert shown.returncode == 0, shown.stderr
    return json.loads(shown.stdout)["findings"]


def test_a_project_whose_own_brand_gives_gradients_passes_its_check_and_its_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A brand is read whole by the check and by the release, each token's extension among
    what is read, so a gradient there is no fault of a font's."""
    importable(monkeypatch, svg)
    root = own_project(tmp_path)
    committed(root)  # a release takes a font only once it is committed

    def failing() -> list[Any]:
        return [found for found in checked(root) if found["severity"] == "error"]

    assert failing() == []
    drawn = run_main(render, "lit", cwd=root)
    assert drawn.returncode == 0, drawn.stderr
    assert failing() == []
    released = run_main(release, "test-brand", cwd=root)
    assert released.returncode == 0, released.stderr
    assert failing() == []


def test_the_check_reports_a_gradient_a_modes_file_gives_alone_and_says_what_to_write(
    tmp_path: Path,
) -> None:
    """The dark file changes the accent's gradient alone, in place of the token whole. Written
    as the fix says, it gives the gradient, and nothing is reported."""
    root = own_project(tmp_path)
    dark = version_folder(root, "test-brand", "1.0.0") / "tokens" / "dark.tokens.json"
    whole = json.loads(dark.read_text(encoding="utf-8"))["scheme"]["accent"]

    def reported() -> list[dict[str, Any]]:
        return [
            found
            for found in checked(root)
            if found["location"].endswith("tokens/dark.tokens.json#scheme.accent")
        ]

    edited(dark, lambda given: given["scheme"]["accent"].pop("$value"))
    found = next(iter(reported()), None)
    assert found is not None, "the check says nothing of the gradient"
    assert found["severity"] == "warning"
    assert "`scheme.accent` gives a `gradient` and a `line-gradient`" in found["message"]
    assert "`$value`" in json.dumps(found)

    edited(dark, lambda given: given["scheme"].update(accent=whole))
    assert reported() == []


def test_the_check_says_written_code_approximates_a_colour_with_a_gradient(tmp_path: Path) -> None:
    """The code holds the colour, plain: only its gradient is lost."""
    said = {
        found["location"].split("#")[0].rsplit("/", 1)[-1]: found["message"]
        for found in checked(own_project(tmp_path))
        if found["location"].startswith("visual/code/") and found["location"].endswith("#accent")
    }

    assert set(said) == {f"{writer}.yaml" for writer in WRITERS}
    assert all(findings.DID[seam.APPROXIMATED] in message for message in said.values())


# --- contrast on what lies under the letters --------------------------------------------------


def word(
    trace: str, ink: str, said: str = "Decisions", *, at: tuple[float, float] = (0, 0), **run: Any
) -> dict[str, Any]:
    """A text of one word at 20 px in the test brand's font, as wide as its letters."""
    looks = {"font-size": 20, "font-weight": 400, "font-family": ["Sans"], "style": "type.body"}
    held_ = {"text": said, "fill": ink, **looks, **{k.replace("_", "-"): v for k, v in run.items()}}
    width = FACES.face("Sans").advance(said) * 20
    spans = [{"run": 0, "text": said, "width": width}]
    set_ = {"text": said, "width": width, "baseline": 19, "paragraph": 0, "spans": spans}
    given = {"x": at[0], "y": at[1], "width": width, "height": 26, "line_height": 26}
    return element("text", trace, **given, paragraphs=[[held_]], lines=[set_])


FACES = text.Faces(lambda _: FONT)


def measured(
    *children: dict[str, Any], colours: Mapping[str, Any], dark: Mapping[str, Any] | None = None
) -> list[tuple[str, str, str]]:
    """What the check of contrast finds on a page of `children`: each finding's code, its place
    and the combination it holds in."""
    keys = ["default"] if dark is None else ["default", DARK]
    both = {
        name: {"default": value, **({} if dark is None else {DARK: dark.get(name, value)})}
        for name, value in colours.items()
    }
    found = checks.drawn_contrast(scene(*children), both, keys, FACES)
    return [(each.code, each.where, *each.extra["combinations"]) for each in found]


#: A red that white reads on at 5.9 to 1, with a gradient from a deeper one to a pale orange,
#: on which white falls to 1.6 to 1.
RED = srgb(0.75, 0.15, 0.15)
LIT_RED = {**RED, "gradient": running((0, DEEP), (1, PALE), angle=90)}


def test_a_text_that_passes_on_the_plain_colour_is_reported_on_its_gradients_pale_end() -> None:
    page = (box("figure/a", "accent", at=(0, 0, 200, 40)), word("figure/t", "paper", at=(100, 5)))

    assert measured(*page, colours={"accent": RED, "paper": WHITE}) == []
    found = measured(*page, colours={"accent": LIT_RED, "paper": WHITE})
    assert found == [(contrast.CONTRAST_DRAWN, "figure/t", "default")]
    # The same word on the gradient's deep end passes.
    deep = (page[0], word("figure/t", "paper", at=(5, 5)))
    assert measured(*deep, colours={"accent": LIT_RED, "paper": WHITE}) == []


def test_the_worst_point_decides_and_the_finding_names_the_letter_it_lies_under() -> None:
    """The word runs from the deep end over the middle: its last letter lies on the palest
    colour, below 4.5, and its middle passes."""
    accent = {name: {"default": value} for name, value in {"a": LIT_RED, "w": WHITE}.items()}
    page = scene(box("figure/a", "a", at=(0, 0, 150, 40)), word("figure/t", "w", at=(5, 5)))

    lost = checks.drawn_contrast(page, accent, ["default"], FACES)
    assert [each.code for each in lost] == [contrast.CONTRAST_DRAWN]
    [found] = lost
    assert "at its weakest point, under `s`, in the combination `default`" in found.message
    ratio = float(re.search(r"contrast (\S+) at", found.message).group(1))  # pyright: ignore[reportOptionalMemberAccess] the message holds one, or the test fails here
    middle = gradients.colour_at(
        LIT_RED["gradient"], (5 + page["children"][0]["children"][1]["width"] / 2) / 150
    )
    assert ratio < 4.5 < tokens.contrast_ratio(WHITE, middle)


def test_a_middle_stop_between_two_points_is_measured() -> None:
    """A pale band 1 px wide at the middle of the box lies under one letter, whose points lie up
    to 10 px apart."""
    band = running((0, DEEP), (0.4975, DEEP), (0.5, WHITE), (0.5025, DEEP), (1, DEEP), angle=90)
    page = (box("figure/a", "a", at=(0, 0, 200, 40)), word("figure/t", "w", "mmmmmm", at=(45, 5)))

    assert measured(*page, colours={"a": {**DEEP, "gradient": band}, "w": WHITE}) == [
        (contrast.CONTRAST_DRAWN, "figure/t", "default")
    ]


def test_a_see_through_fill_is_laid_over_what_lies_under_it() -> None:
    """Black on white passes, and on half-black over white, a mid grey, it still does; under
    three of them it falls to 2.0 to 1."""
    veils = [box(f"figure/v{n}", "veil") for n in range(3)]
    ground = box("figure/back", "paper")
    colours = {"paper": WHITE, "veil": {**BLACK, "alpha": 0.4}, "ink": BLACK}

    assert measured(ground, veils[0], word("figure/t", "ink"), colours=colours) == []
    assert measured(ground, *veils, word("figure/t", "ink"), colours=colours) == [
        (contrast.CONTRAST_DRAWN, "figure/t", "default")
    ]


def test_a_word_that_runs_off_a_lit_box_is_measured_on_what_lies_beside_it() -> None:
    lit = {
        "paper": WHITE,
        "w": WHITE,
        "a": {**DEEP, "gradient": running((0, DEEP), (1, BLACK), angle=0)},
    }
    width = word("figure/t", "w")["width"]
    whole = box("figure/a", "a", at=(-5, 0, width + 10, 40))
    short = box("figure/a", "a", at=(-5, 0, width, 40))  # the last letter ends 5 px past it
    ground = box("figure/back", "paper", at=(-10, -10, 300, 100))

    assert measured(ground, whole, word("figure/t", "w"), colours=lit) == []
    assert measured(ground, short, word("figure/t", "w"), colours=lit) != []


def test_a_fill_thinner_than_an_eighth_of_the_run_does_not_count() -> None:
    """Over a lit ground, a white rule under white letters, 2 px and 3 px thick: an eighth of 20
    px is 2.5."""
    lit = {"a": {**DEEP, "gradient": running((0, DEEP), (1, BLACK), angle=0)}, "w": WHITE}
    ground = box("figure/a", "a", at=(0, 0, 200, 40))
    word_ = word("figure/t", "w")

    def rule(thick: float) -> dict[str, Any]:
        return box("figure/rule", "w", at=(0, 12, 200, thick))

    assert measured(ground, rule(2), word_, colours=lit) == []
    assert measured(ground, rule(3), word_, colours=lit) != []


def test_each_mode_is_measured_in_its_own_colours() -> None:
    page = (box("figure/a", "a", at=(0, 0, 100, 40)), word("figure/t", "w"))
    light = {"a": LIT_RED, "w": WHITE}

    assert measured(*page, colours=light, dark={"a": RED}) == [
        (contrast.CONTRAST_DRAWN, "figure/t", "default")
    ]
    assert measured(*page, colours={**light, "a": RED}, dark={"a": LIT_RED}) == [
        (contrast.CONTRAST_DRAWN, "figure/t", DARK)
    ]


def test_a_text_or_a_sign_over_a_see_through_fill_alone_is_stated_as_unmeasured() -> None:
    veil = {"veil": {**BLACK, "alpha": 0.4}, "ink": BLACK}
    sign = element("path", "figure/s", x=0, y=0, width=20, height=20, d="M0 0H20V20H0Z")

    assert measured(box("figure/v", "veil"), word("figure/t", "ink"), colours=veil) == [
        (contrast.CONTRAST_UNMEASURED, "figure/t", "default")
    ]
    assert measured(box("figure/v", "veil"), {**sign, "fill": "ink"}, colours=veil) == [
        (contrast.CONTRAST_UNMEASURED, "figure/s", "default")
    ]


def test_letters_measured_from_no_font_file_are_stated_as_unmeasured_over_a_gradient() -> None:
    page = (box("figure/a", "a"), word("figure/t", "w", measured="estimate"))
    colours = {"a": LIT_RED, "w": WHITE}

    assert measured(*page, colours=colours) == [
        (contrast.CONTRAST_UNMEASURED, "figure/t", "default")
    ]
    # Over a flat fill it is measured at its middle, as before.
    assert measured(*page, colours={**colours, "a": RED}) == []
    assert measured(*page, colours={**colours, "a": PALE}) == [
        (contrast.CONTRAST_DRAWN, "figure/t", "default")
    ]


def test_what_lies_over_a_picture_or_over_nothing_is_passed_over_as_before() -> None:
    picture = element("image", "figure/p", x=0, y=0, width=200, height=100)
    lit = {"a": {**DEEP, "gradient": running((0, {**DEEP, "alpha": 0}), (1, DEEP), angle=0)}}
    colours = {**lit, "w": WHITE}

    assert measured(picture, box("figure/a", "a"), word("figure/t", "w"), colours=colours) == []
    assert measured(word("figure/t", "w"), colours=colours) == []


def test_a_sign_is_measured_on_its_own_outline() -> None:
    """A sign as wide as the box: white passes 3 to 1 at its middle, and falls below at its pale
    end."""
    sign = element("path", "figure/s", x=0, y=0, width=100, height=100, d="M0 0H100V40H0Z")
    page = (box("figure/a", "a", at=(0, 0, 100, 100)), {**sign, "fill": "w", "stroke-width": 0})

    assert tokens.contrast_ratio(WHITE, gradients.colour_at(LIT_RED["gradient"], 0.5)) > 3
    assert measured(*page, colours={"a": LIT_RED, "w": WHITE}) == [
        (contrast.CONTRAST_DRAWN, "figure/s", "default")
    ]


def test_an_opaque_card_over_a_gradient_hides_it_from_the_check() -> None:
    page = (
        box("figure/a", "a", at=(0, 0, 200, 100)),
        box("figure/card", "paper", at=(-20, -20, 200, 100)),
        word("figure/t", "ink"),
    )
    colours = {"a": LIT_RED, "paper": WHITE, "ink": BLACK}
    assert measured(*page, colours=colours) == []


# --- code gets the plain colour ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("writer", "out", "form"), [(writer, *given) for writer, given in WRITERS.items()]
)
def test_each_code_writer_writes_the_plain_colour_and_reports_each_role_with_a_gradient(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, writer: str, out: str, form: int
) -> None:
    importable(monkeypatch, css, json_writer, dtcg)

    def written(name: str, lit: bool) -> tuple[dict[str, bytes], dict[str, str]]:
        root = project(tmp_path / name)
        copy_library(root, RELEASED_FOUNDATIONS, "foundations", "1.0.0")
        brand = copy_library(root, TEST_BRAND, "test-brand", "1.0.0")
        if lit:
            edited(
                brand / "tokens" / "base.tokens.json",
                lambda given: with_gradients(given["scheme"]["accent"], fill=STRAIGHT),
            )
        lock = {"foundations": "1.0.0", "test-brand": "1.0.0"}
        fields = {"writer": writer, "form": form, "brand": "test-brand", "lock": lock, "out": out}
        write(root / "visual" / "code" / "brand.yaml", yaml_text(bound("code", **fields)))
        made = code.write(root, "visual", "brand")
        files = {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted((root / "web").rglob("*"))
            if path.is_file() and not path.name.endswith(".record.yaml")
        }
        lost = {loss.what: loss.why for loss in made.losses if loss.did == seam.APPROXIMATED}
        return files, lost

    plain, _ = written("plain", False)
    lit, lost = written("lit", True)

    assert lit == plain
    assert set(lost) == {"accent"}
    assert "gradient" in lost["accent"]
