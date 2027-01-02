"""A box's shadow (visual-communication DEC-098): what a brand writes, what a mode may change of
it, how each renderer draws it before its box, what forced colours do with it, and what the
checks and the code writers say of it.

- **The brand** is a copy of the neutral brand being built, with the gradients and the shadow of
  its own taken out, whose token files a test edits, over the foundations being built, which
  declare the role. So a brand that gives no shadow is that copy unedited.
- **The renderers** draw one scene, handed layers as the pipeline hands them. Each file is read
  back: the SVG and the HTML as XML, and the PDF by its operators. One drawing is read as pixels,
  against the blur worked out here from the normal distribution.
- **A piece of the starter's components** is drawn whole, with a brand that gives a shadow and
  with the same brand without it, and no other file edited.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path
from statistics import NormalDist
from typing import Any
from xml.etree import ElementTree

import pytest
import resvg_py

from tests.in_process import load
from tests.test_visual_communication_comparison import compared, said
from tests.visual_communication_project import (
    CAPABILITY,
    FOUNDATIONS,
    TEST_BRAND,
    bound,
    copy_library,
    hold_shipped,
    importable,
    made_flat,
    project,
    version_folder,
    write,
    write_piece,
    yaml_text,
)

(
    checks,
    code,
    css,
    dtcg,
    findings,
    html,
    json_writer,
    pdf,
    pl,
    png,
    seam,
    shadow_laying,
    svg,
    switching,
    tokens,
) = load(
    "visual-communication",
    "checks",
    "code",
    "plugins.css",
    "plugins.dtcg",
    "findings",
    "plugins.html",
    "plugins.json",
    "plugins.pdf",
    "pipeline",
    "png",
    "plugins.seam",
    "shadow_laying",
    "plugins.svg",
    "switching",
    "tokens",
)

NEUTRAL = CAPABILITY / "libraries" / "neutral"
FONT = TEST_BRAND / "fonts" / "SourceSansPro-Regular.otf"
SHADOW = "stroke.shadow"
DARK = "colour-scheme.dark"

Edit = Callable[[dict[str, Any]], None]


def srgb(red: float, green: float, blue: float, alpha: float = 1) -> dict[str, Any]:
    return {"colorSpace": "srgb", "components": [red, green, blue], "alpha": alpha}


INK, BLACK = srgb(0.07, 0.08, 0.11, 0.2), srgb(0, 0, 0, 0.5)


def written(
    colour: Any = INK, *, down: Any = 4, blur: Any = 10, spread: Any = -2, **more: Any
) -> Any:
    """A layer as a brand writes it, its lengths in px or as given."""

    def px(value: Any) -> Any:
        return value if isinstance(value, str) else {"value": value, "unit": "px"}

    lengths = {"offsetX": px(0), "offsetY": px(down), "blur": px(blur), "spread": px(spread)}
    return {"color": colour, **lengths, **more}


def given(value: Any) -> Edit:
    """Gives `stroke.shadow` the value `value` in a token file."""
    return lambda file: file.setdefault("stroke", {}).update(
        shadow={"$type": "shadow", "$value": value}
    )


def edited(file: Path, *edits: Edit) -> None:
    held = json.loads(file.read_text(encoding="utf-8"))
    for edit in edits:
        edit(held)
    file.write_text(json.dumps(held), encoding="utf-8")


def read_brand(tmp_path: Path, **files: Edit) -> Any:
    """The neutral brand being built, made flat, each of its token files `files` names edited, read
    as a piece's brand is."""
    root = project(tmp_path)
    scope = {"foundations": copy_library(root, FOUNDATIONS, "foundations", "1.2.0")}
    scope["starter"] = copy_library(root, CAPABILITY / "libraries" / "starter", "starter", "1.1.0")
    brand = made_flat(copy_library(root, NEUTRAL, "neutral", "1.1.0"))
    for name, edit in files.items():
        edited(brand / "tokens" / f"{name}.tokens.json", edit)
    return tokens.read_brand(brand, tokens.read_scope(scope))


def refused(tmp_path: Path, **files: Edit) -> list[tuple[str, str]]:
    """The code and the message of each finding that stops the brand."""
    with pytest.raises(tokens.TokenError) as stopped:
        read_brand(tmp_path, **files)
    return [(each.code, each.message) for each in stopped.value.findings]


# --- what a brand writes ----------------------------------------------------------------------


def test_a_shadow_is_one_layer_or_a_list_whose_members_may_alias(tmp_path: Path) -> None:
    """The colour's gradient is left, and the layer takes its plain colour."""
    lit = {"stops": [{"color": INK, "position": 0}, {"color": BLACK, "position": 1}], "angle": 90}

    def private(file: dict[str, Any]) -> None:
        file["shade"] = {
            "ink": {
                "$type": "color",
                "$value": INK,
                "$extensions": {"pkit.visual-communication": {"gradient": lit}},
            },
            "blur": {"$type": "dimension", "$value": {"value": 6, "unit": "px"}},
        }
        given([written("{shade.ink}", blur="{shade.blur}"), written(BLACK, down=1)])(file)

    [first, second] = read_brand(tmp_path / "list", base=private).shadows_at({})[SHADOW]
    [alone] = read_brand(tmp_path / "one", base=given(written())).shadows_at({})[SHADOW]

    assert (first["color"], first["blur"], first["spread"]) == (INK, 6, -2)
    assert (second["color"], second["offsetY"]) == (BLACK, 1)
    assert alone == {**first, "blur": 10}


@pytest.mark.parametrize(
    ("value", "why"),
    [
        ([], "lists no layer"),
        ("none", "layer 1 that does not hold exactly"),
        ([written(), {"color": INK}], "layer 2 that does not hold exactly"),
        (written(inset=True), "no inner shadow is drawn"),
        (written(blur=-1), "`blur` is below 0"),
        (written("red"), "`stroke.shadow.layer 1.color` is no sRGB colour"),
        (written(blur="{accent}"), "must be a `dimension`, but aliases a `color`"),
    ],
)
def test_a_shadow_of_another_shape_is_refused_naming_what_is_wrong(
    tmp_path: Path, value: Any, why: str
) -> None:
    assert any(why in message for _, message in refused(tmp_path, base=given(value)))


def test_no_brand_owes_a_shadow_and_a_brand_exports_only_one_it_gives(tmp_path: Path) -> None:
    flat = read_brand(tmp_path / "flat")
    cast = read_brand(tmp_path / "cast", base=given(written()))

    assert flat.shadows_at({}) == {}
    assert set(cast.roles) - set(flat.roles) == {SHADOW}
    assert (flat.findings, cast.findings) == ((), ())
    assert [each.where for each in flat.facts] == ["picture.logo"]
    with pytest.raises(tokens.UnknownRole):  # no paint or formula reads one
        cast.resolve(SHADOW, {})


def test_a_brand_comes_to_give_a_shadow_as_an_addition_and_ceases_to_as_a_break(
    tmp_path: Path,
) -> None:
    def changed(tmp: Path, earlier: bool, later: bool) -> Any:
        root = project(tmp)
        copy_library(root, FOUNDATIONS, "foundations", "1.2.0")
        for version, gives in (("1.0.0", earlier), ("1.1.0", later)):
            brand = copy_library(root, TEST_BRAND, "test-brand", version)
            library = (brand / "library.yaml").read_text(encoding="utf-8")
            (brand / "library.yaml").write_text(
                library.replace("version: 1.0.0", f"version: {version}"), encoding="utf-8"
            )
            if gives:
                edited(brand / "tokens" / "base.tokens.json", given(written()))
        return compared(root, "test-brand", "1.0.0", "1.1.0")

    came, ceased = changed(tmp_path / "came", False, True), changed(tmp_path / "gone", True, False)

    assert (said(came.breaks), len(said(came.additions))) == ([], 1)
    assert said(ceased.breaks) == [f"exported token `{SHADOW}`: is removed (DEC-004 point 5)"]


# --- what a mode changes ----------------------------------------------------------------------


def test_a_value_mode_changes_a_shadows_colours_and_a_size_all_of_it(tmp_path: Path) -> None:
    brand = read_brand(
        tmp_path,
        base=given(written()),
        dark=given(written(BLACK)),
        phone=given([written(blur=4), written(blur=2)]),
    )

    [dark] = brand.shadows_at({"colour-scheme": "dark"})[SHADOW]
    assert (dark["color"], dark["blur"]) == (BLACK, 10)
    assert len(brand.shadows_at({"device": "phone"})[SHADOW]) == 2


@pytest.mark.parametrize(
    ("base", "dark", "code", "why"),
    [
        (
            written(),
            [written(BLACK), written(BLACK)],
            "value-axis-changes-size",
            "its number of layers, from 1 to 2",
        ),
        (
            [written(), written()],
            [written(BLACK), written(BLACK, blur=12)],
            "value-axis-changes-size",
            "the `blur` of layer 2, from 10 to 12 px",
        ),
        (None, written(BLACK), "shadow-role-modes", "in one of the two modes alone"),
    ],
)
def test_a_value_mode_that_changes_more_of_a_shadow_fails(
    tmp_path: Path, base: Any, dark: Any, code: str, why: str
) -> None:
    """A private token of the type, which the role aliases, is judged alike."""

    def private(value: Any) -> Edit:
        def edit(file: dict[str, Any]) -> None:
            file["cast"] = {"card": {"$type": "shadow", "$value": value}}

        return edit

    plain = {} if base is None else {"base": given(base)}
    found = refused(tmp_path / "role", dark=given(dark), **plain)
    assert {each for each, _ in found} == {code}
    assert all(why in message and f"`{SHADOW}`" in message for _, message in found)
    if base is not None:

        def aliased(file: dict[str, Any]) -> None:
            private(base)(file)
            given("{cast.card}")(file)

        found = refused(tmp_path / "private", base=aliased, dark=private(dark))
        assert any(why in message and "`cast.card`" in message for _, message in found)


def test_only_the_foundations_declare_a_shadow_role_and_with_no_default(tmp_path: Path) -> None:
    root = project(tmp_path)
    foundations = copy_library(root, FOUNDATIONS, "foundations", "1.2.0")
    starter = copy_library(root, CAPABILITY / "libraries" / "starter", "starter", "1.1.0")

    def rewrite(file: Path, old: str, new: str) -> None:
        text = file.read_text(encoding="utf-8")
        assert old in text
        file.write_text(text.replace(old, new, 1), encoding="utf-8")

    rewrite(starter / "roles.yaml", "\nroles:\n", "\nroles:\n  starter.lift: {type: shadow}\n")
    rewrite(
        starter / "components" / "card.yaml",
        "\nparts:\n",
        "\ntokens:\n  lift: {type: shadow, default: '{stroke.shadow}'}\n\nparts:\n",
    )
    scope = tokens.read_scope({"foundations": foundations, "starter": starter})
    assert {"role-shadow", "component-token-shape"} <= {each.code for each in scope.findings}

    rewrite(
        foundations / "roles.yaml",
        "stroke.shadow: {type: shadow}",
        "stroke.shadow: {type: shadow, default: '{stroke.thin}'}",
    )
    with pytest.raises(tokens.TokenError, match="a shadow role carries none"):
        tokens.read_scope({"foundations": foundations})


# --- how it lies ------------------------------------------------------------------------------


def layer(colour: Any = INK, **lengths: float) -> dict[str, Any]:
    """A layer as the code holds it."""
    held = {"offsetX": 0.0, "offsetY": 4.0, "blur": 10.0, "spread": -2.0}
    return {"color": colour, **held, **lengths}


def box(**more: Any) -> dict[str, Any]:
    held = {"type": "box", "id": "figure/card", "x": 40, "y": 40, "width": 120, "height": 60}
    return {**held, "rx": 8, **more}


@pytest.mark.parametrize(
    "lengths",
    [{}, {"blur": 0.0}, {"spread": 6.0, "offsetX": -9.3}, {"blur": 90.0}],
    ids=["soft", "hard", "pushed-aside", "wider-than-its-box"],
)
def test_the_pieces_of_a_layer_meet_and_fall_off_to_none_at_its_reach(
    lengths: dict[str, float],
) -> None:
    given_ = layer(**lengths)
    [cast] = shadow_laying.casts(box(), [given_])
    x, y, width, height = cast.frame

    area = sum(piece.frame[2] * piece.frame[3] for piece in cast.pieces)
    assert area == pytest.approx(width * height, rel=1e-3)
    reach = 1.25 * max(given_["blur"], 0.1) + given_["spread"]
    assert x == pytest.approx(40 + given_["offsetX"] - reach, abs=2)
    assert y + height == pytest.approx(100 + given_["offsetY"] + reach, abs=2)
    strengths = [strength for _, strength in cast.stops]
    assert strengths == sorted(strengths, reverse=True)
    assert (strengths[0], strengths[-1]) == (cast.middle, 0)


def test_a_box_of_no_size_and_a_spread_that_leaves_none_cast_nothing() -> None:
    assert shadow_laying.casts(box(width=0), [layer()]) == []
    assert shadow_laying.casts(box(), [layer(spread=-30.0)]) == []


# --- how each renderer draws it ---------------------------------------------------------------

COLOURS = {"paper": srgb(1, 1, 1), "card": srgb(1, 1, 1), "clear": srgb(1, 1, 1, 0)}
PAPER = {"type": "box", "id": "figure/paper", "x": 0, "y": 0, "width": 200, "height": 140}
CARD = box(fill="card", shadow=SHADOW)
LIGHT = {SHADOW: (layer(offsetY=1.0, blur=2.0, spread=0.0), layer())}
NIGHT = {SHADOW: tuple({**each, "color": BLACK} for each in LIGHT[SHADOW])}

#: The combinations a file that switches modes holds here.
HELD = {"default": {"colour-scheme": "light"}, DARK: {"colour-scheme": "dark"}}


def scene(*children: dict[str, Any]) -> dict[str, Any]:
    page = {"type": "group", "id": "figure", "x": 0, "y": 0, "width": 200, "height": 140}
    held = [{**PAPER, "fill": "paper"}, *children]
    return {
        "piece": "cast",
        "language": "en",
        "pages": ["figure"],
        "children": [{**page, "page": True, "children": held}],
    }


def one(renderer: Any, drawn: dict[str, Any], shadows: Any) -> Any:
    """A file of one combination."""
    return renderer.render(
        drawn,
        key="default",
        colours=COLOURS,
        font_file=lambda _: FONT,
        pictures={},
        shadows=shadows,
    )


def both(renderer: Any, form: str, drawn: dict[str, Any], light: Any, dark: Any) -> Any:
    """A file that holds both schemes, each with its own shadow."""
    return renderer.render(
        scenes=dict.fromkeys(HELD, drawn),
        form=form,
        keys=HELD,
        colours={"default": COLOURS, DARK: COLOURS},
        font_file=lambda _: FONT,
        pictures={"default": {}, DARK: {}},
        shadows={"default": light, DARK: dark},
    )


def as_svg(drawn: dict[str, Any], shadows: Any = LIGHT) -> str:
    made = one(svg, drawn, shadows)
    assert made.losses == []
    return made.pages[0].svg


def as_html(drawn: dict[str, Any], light: Any = LIGHT, dark: Any = NIGHT) -> str:
    made = both(html, "html", drawn, light, dark)
    assert made.losses == []
    return made.document.decode()


def as_pdf(drawn: dict[str, Any], shadows: Any = LIGHT) -> str:
    made = one(pdf, drawn, shadows)
    assert made.losses == []
    return made.document.decode("latin-1")


def root_of(text: str) -> Any:
    return ElementTree.fromstring(text.split("\n", 1)[1] if text.startswith("<!") else text)


def named(root: Any, tag: str) -> list[Any]:
    """The elements of a file by their name, in SVG's namespace or, in a page, in none."""
    return [each for each in root.iter() if each.tag.split("}")[-1] == tag]


def pieces(root: Any) -> list[Any]:
    return [each for each in named(root, "rect") if each.get("data-shadow") is not None]


@pytest.mark.parametrize("draw", [as_svg, as_html], ids=["svg", "html"])
def test_svg_and_html_draw_a_shadow_just_before_its_box_and_cut_to_its_outside(
    draw: Callable[..., str],
) -> None:
    """Nine pieces for each layer, the lowest first, each a shape of its own under no group."""
    root = root_of(draw(scene(CARD)))
    drawn = [each for each in named(root, "rect") if each.get("data-inset") is None]
    names = [each.get("data-id") or each.get("data-shadow") for each in drawn]

    assert names == ["figure/paper", *["figure/card"] * 19]
    assert drawn[-1].get("data-id") == "figure/card"
    lowest, top = drawn[1], drawn[10]
    assert float(lowest.get("y")) > float(top.get("y")) + 5  # the middle of each layer
    cut_by = {each.get("clip-path") for each in pieces(root)}
    [cut] = [each for each in named(root, "clipPath") if f"url(#{each.get('id')})" in cut_by]
    assert (len(cut_by), cut[0].get("clip-rule")) == (1, "evenodd")
    assert " M 48 40.5 " in f" {cut[0].get('d')} "  # the box's own outline, half a px inside
    assert "filter" not in draw(scene(CARD))


def test_a_pdf_draws_a_shadow_just_before_its_box_through_a_soft_mask_for_each_layer() -> None:
    text = as_pdf(scene(CARD))
    content = text[text.index("4 M\n") :].split("endstream")[0]
    clip, first, second, card = (
        content.index(each) for each in ("W* n", "/C0 gs", "/C1 gs", "1 1 1 rg\n48 40 m")
    )

    assert clip < first < second < card
    assert text.count("/S /Luminosity") == 2
    # Four straight shadings and four round ones for each layer, in grey.
    assert (text.count("/ShadingType 2 "), text.count("/ShadingType 3 ")) == (8, 8)
    assert text.count("/ca 0.2 /SMask") == 2


@pytest.mark.parametrize("draw", [as_svg, as_html, as_pdf], ids=["svg", "html", "pdf"])
def test_a_brand_that_gives_no_shadow_draws_as_before(draw: Callable[..., str]) -> None:
    """A box that names one draws as a box that names none, and a box that holds nothing else
    leaves the file as if it were not there."""
    none = {"light": {}, "dark": {}} if draw is as_html else {"shadows": {}}
    plain = {key: value for key, value in CARD.items() if key != "shadow"}
    outline = box(id="figure/outline", shadow=SHADOW)

    assert draw(scene(outline, CARD), **none) == draw(scene(plain), **none)


@pytest.mark.parametrize("draw", [as_svg, as_html], ids=["svg", "html"])
def test_a_box_with_neither_fill_nor_stroke_casts_and_draws_nothing_else(
    draw: Callable[..., str],
) -> None:
    root = root_of(draw(scene(box(shadow=SHADOW))))
    assert len(pieces(root)) == 18
    assert not [each for each in root.iter() if each.get("data-id") == "figure/card"]


def test_a_shadow_looks_as_a_blurred_box_does_and_shows_through_no_see_through_fill() -> None:
    """Read as pixels, in black on white. Far from the corners, a shadow's strength is the normal
    distribution's, of half the blur, across its edge."""
    cast = layer(srgb(0, 0, 0), offsetY=10.0, blur=20.0, spread=0.0)
    drawn = as_svg(scene({**CARD, "fill": "clear"}), {SHADOW: (cast,)})
    picture = png.read(bytes(resvg_py.svg_to_bytes(svg_string=drawn)))
    samples = png.samples(picture)

    def grey(y: int) -> int:
        """The red of the pixel in the middle of the page, `y` down it."""
        return samples[y * picture.row + 100 * picture.channels]

    assert grey(70) == 255  # inside the box
    assert grey(10) == 255  # past its reach
    for y in (102, 108, 115, 122):
        blurred = 1 - NormalDist(110, 10).cdf(y + 0.5)
        assert grey(y) == pytest.approx(255 * (1 - blurred), abs=8)


def test_a_switching_file_draws_each_modes_shadow_as_that_modes_file_does() -> None:
    [page] = both(svg, "svg-modes", scene(CARD), LIGHT, NIGHT).pages
    for shadows, signal in ((LIGHT, "light"), (NIGHT, "dark")):
        alone = as_svg(scene(CARD), shadows)
        assert switching.differences(page.svg, alone, {"prefers-color-scheme": signal}) == []
    wrong = switching.differences(page.svg, alone, {"prefers-color-scheme": "light"})
    assert wrong != []
    moved = page.svg.replace("M 48 40.5", "M 48 41.5")
    assert switching.differences(moved, alone, {"prefers-color-scheme": "dark"}) != []


def test_a_page_file_draws_a_shadow_once_and_a_mode_swaps_its_colours_alone() -> None:
    root = root_of(as_html(scene(CARD)))
    assert len(pieces(root)) == 18
    [sheet] = [each.text for each in named(root, "style")]
    read = {each.get("stop-color") for each in named(root, "stop")}
    assert len(read) == 1  # both layers take one colour in each mode
    name = next(iter(read)).removeprefix("var(").removesuffix(")")
    assert re.findall(rf"{name}:([^;}}]+)", sheet) == ["#12141c33", "#00000080"]


@pytest.mark.parametrize("draw", [as_svg, as_html], ids=["svg", "html"])
def test_no_shadow_is_drawn_under_forced_colours(draw: Callable[..., str]) -> None:
    """The one rule that hides it lies under the reader's signal, and a file with none holds
    no such rule."""
    rule = "[data-shadow]{display:none}"
    text = draw(scene(CARD))
    assert text.count(rule) == 1
    assert "@media (forced-colors:active){" in text[: text.index(rule)]
    assert rule not in draw(scene(box(fill="card")))


# --- a piece of the starter's components ------------------------------------------------------

BODY = {
    "use": "starter/panels",
    "panels": [
        {"head": "Plan", "text": "Pick three things."},
        {"head": "Share", "text": "Send it early.", "bar": "left"},
    ],
    "under": {"use": "starter/aside", "head": "Start small", "text": "One habit first."},
}


def piece_of(tmp_path: Path, *, cast: bool) -> Any:
    """A piece of cards and an aside in the neutral brand made flat, given a shadow or none."""
    root = project(tmp_path)
    held = {name: hold_shipped(root, name) for name in ("foundations", "starter", "neutral")}
    folder = made_flat(version_folder(root, "neutral", held["neutral"].version)) / "tokens"
    if cast:
        edited(folder / "base.tokens.json", given([written(blur=2), written()]))
        edited(folder / "dark.tokens.json", given([written(BLACK, blur=2), written(BLACK)]))
    write_piece(
        root,
        "cast",
        brand="neutral",
        modes={"colour-scheme": ["light", "dark"]},
        lock={name: each.version for name, each in held.items()},
        exports=["svg", "svg-modes", "html", "pdf"],
    )
    content = bound("content", body=BODY, caption="Cards.")
    write(root / "visual" / "pieces" / "cast" / "content.en.yaml", yaml_text(content))
    piece = pl.read_piece(root, "visual", "cast")
    return pl.Project(piece, piece.lock, pl.Held(root, "visual"))


def test_the_starters_cards_and_aside_cast_a_brands_shadow_with_no_piece_edited(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each casts one, of its whole outline, a left bar's with it, in each renderer, and no check
    finds more in the piece than with none."""
    importable(monkeypatch, svg, html, pdf)
    cast, flat = (piece_of(tmp_path / str(each), cast=each) for each in (True, False))
    owners = ["figure/body/panels#1", "figure/body/panels#2", "figure/body/under"]
    results = {id(each): each.scenes(facts=each.piece.stand_ins) for each in (cast, flat)}

    def files(of: Any, renderer: str, form: str | None = None) -> list[Any]:
        return [made for _, _, made in pl.drawn(of, results[id(of)], renderer, form=form)]

    for form in (None, "svg-modes"):
        for made in files(cast, "svg", form):
            root = root_of(made.pages[0].svg)
            drawn = dict.fromkeys(each.get("data-shadow") for each in pieces(root))
            assert list(drawn) == [f"{owner}/shadow" for owner in owners]
        assert all("data-shadow" not in made.pages[0].svg for made in files(flat, "svg", form))
    [page], [bare] = files(cast, "html"), files(flat, "html")
    assert len(pieces(root_of(page.document.decode()))) == 9 * 2 * len(owners)
    assert b"data-shadow" not in bare.document
    for made, plain in zip(files(cast, "pdf"), files(flat, "pdf"), strict=True):
        assert made.document.count(b"/S /Luminosity") == 2 * len(owners)
        assert b"/S /Luminosity" not in plain.document

    def found(of: Any) -> list[tuple[str, str]]:
        each = [*of.brand.findings, *checks.scene_findings(of, results[id(of)])]
        return [(finding.code, finding.where) for finding in each]

    assert found(cast) == found(flat)


def test_a_shadow_that_names_no_shadow_role_is_a_finding_and_one_unvalued_is_none(
    tmp_path: Path,
) -> None:
    flat = piece_of(tmp_path, cast=False)
    folder = version_folder(flat.root, "starter", flat.piece.lock["starter"])
    card = folder / "components" / "card.yaml"
    card.write_text(
        card.read_text(encoding="utf-8").replace("shadow: stroke.shadow", "shadow: line")
    )
    flat = pl.Project(flat.piece, flat.piece.lock, pl.Held(flat.root, "visual"))
    found = checks.scene_findings(flat, flat.scenes(facts=flat.piece.stand_ins))

    unknown = [each for each in found if each.code == "unknown-shadow"]
    assert [each.where for each in unknown] == [
        "figure/body/panels#1/shadow",
        "figure/body/panels#2/shadow",
    ]
    assert all(each.level == findings.FAILS and "`line`" in each.message for each in unknown)


# --- code gets no shadow ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("writer", "out", "form"),
    [
        ("css", "web/brand.css", 1),
        ("json", "web/brand.json", 1),
        ("json", "web/brand.json", 2),
        ("dtcg", "web/dtcg/brand.resolver.json", 1),
    ],
)
def test_each_code_writer_leaves_a_shadow_out_and_reports_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, writer: str, out: str, form: int
) -> None:
    importable(monkeypatch, css, json_writer, dtcg)

    def written_by(name: str, *, cast: bool) -> tuple[dict[str, bytes], set[tuple[str, str]]]:
        root = project(tmp_path / name)
        copy_library(root, FOUNDATIONS, "foundations", "1.2.0")
        brand = copy_library(root, TEST_BRAND, "test-brand", "1.0.0")
        if cast:
            edited(brand / "tokens" / "base.tokens.json", given(written()))
        lock = {"foundations": "1.2.0", "test-brand": "1.0.0"}
        fields = {"writer": writer, "form": form, "brand": "test-brand", "lock": lock, "out": out}
        write(root / "visual" / "code" / "brand.yaml", yaml_text(bound("code", **fields)))
        made = code.write(root, "visual", "brand")
        files = {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted((root / "web").rglob("*"))
            if path.is_file() and not path.name.endswith(".record.yaml")
        }
        return files, {(loss.what, loss.did) for loss in made.losses}

    flat, before = written_by("flat", cast=False)
    cast, lost = written_by("cast", cast=True)

    assert cast == flat
    assert lost - before == {(SHADOW, seam.LEFT_OUT)}
