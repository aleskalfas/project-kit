"""A brand's one glass (visual-communication DEC-100): what a brand writes, how an alias carries it,
how the HTML page draws it and where its plain colour stands, which losses every other output
reports, and the two options of the starter's that name it.

- **The brand** is a copy of the neutral brand being built, made flat, whose token files a test
  edits, over the foundations being built, which declare the role.
- **The renderers** draw one scene, handed colours as the pipeline hands them. An HTML page is read
  back as XML, with the rules of its sheet.
- **A piece of the starter's components** is drawn whole, in a brand that gives a glass.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import pytest

from tests.in_process import load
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

checks, code, css, dtcg, findings, html, json_writer, pdf, pl, seam, svg, tokens = load(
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
    "plugins.seam",
    "plugins.svg",
    "tokens",
)

NEUTRAL = CAPABILITY / "libraries" / "neutral"
STARTER = CAPABILITY / "libraries" / "starter"
FONT = TEST_BRAND / "fonts" / "SourceSansPro-Regular.otf"
EXTENSION = "pkit.visual-communication"
GLASS = "family.glass"
DARK = "colour-scheme.dark"

Edit = Callable[[dict[str, Any]], None]


def srgb(red: float, green: float, blue: float, alpha: float = 1) -> dict[str, Any]:
    return {"colorSpace": "srgb", "components": [red, green, blue], "alpha": alpha}


def px(value: float) -> dict[str, Any]:
    return {"value": value, "unit": "px"}


VIOLET, TINT = srgb(0.9, 0.85, 1), srgb(1, 1, 1, 0.4)
RUN = {
    "angle": 90,
    "stops": [{"color": VIOLET, "position": 0}, {"color": srgb(1, 1, 1), "position": 1}],
}


def token(value: Any, **beside: Any) -> dict[str, Any]:
    """A colour's token, with what lies beside its plain colour."""
    held = {"$type": "color", "$value": value}
    return {**held, "$extensions": {EXTENSION: beside}} if beside else held


def given(path: str, token_: dict[str, Any]) -> Edit:
    """Gives the token at `path` in a token file."""

    def edit(file: dict[str, Any]) -> None:
        *groups, name = path.split(".")
        for group in groups:
            file = file.setdefault(group, {})
        file[name] = token_

    return edit


def pane(blur: Any = None, tint: Any = TINT) -> dict[str, Any]:
    return {"blur": px(12) if blur is None else blur, "tint": tint}


def edited(file: Path, *edits: Edit) -> None:
    held = json.loads(file.read_text(encoding="utf-8"))
    for edit in edits:
        edit(held)
    file.write_text(json.dumps(held), encoding="utf-8")


def read_brand(tmp_path: Path, **files: list[Edit]) -> Any:
    """The neutral brand being built, made flat, each of its token files `files` names edited, read
    as a piece's brand is."""
    root = project(tmp_path)
    scope = {
        "foundations": copy_library(root, FOUNDATIONS, "foundations", "1.2.0"),
        "starter": copy_library(root, STARTER, "starter", "1.1.0"),
    }
    brand = made_flat(copy_library(root, NEUTRAL, "neutral", "1.1.0"))
    for name, edits in files.items():
        edited(brand / "tokens" / f"{name}.tokens.json", *edits)
    return tokens.read_brand(brand, tokens.read_scope(scope))


def refused(tmp_path: Path, **files: list[Edit]) -> list[tuple[str, str]]:
    """The code and the message of each finding that stops the brand."""
    with pytest.raises(tokens.TokenError) as stopped:
        read_brand(tmp_path, **files)
    return [(each.code, each.message) for each in stopped.value.findings]


# --- what a brand writes ----------------------------------------------------------------------


def test_a_brand_that_gives_no_glass_takes_its_surface_plain(tmp_path: Path) -> None:
    brand = read_brand(tmp_path)

    for combination in ({}, {"colour-scheme": "dark"}, {"contrast": "high"}):
        assert brand.resolve(GLASS, combination) == brand.resolve("surface", combination)
        assert brand.glass_of(GLASS, combination) is None


def test_a_glass_is_a_blur_and_a_tint_beside_a_plain_colour_and_either_may_alias(
    tmp_path: Path,
) -> None:
    brand = read_brand(
        tmp_path,
        base=[
            given("pane.tint", token(TINT)),
            given(GLASS, token(VIOLET, glass=pane("{space.2}", "{pane.tint}"))),
        ],
    )

    assert brand.findings == ()
    assert brand.resolve(GLASS, {}) == VIOLET
    assert brand.glass_of(GLASS, {}) == {
        "blur": brand.resolve("space.2", {})["value"],
        "tint": TINT,
    }


def test_a_mode_that_gives_the_role_a_value_replaces_it_whole(tmp_path: Path) -> None:
    brand = read_brand(
        tmp_path,
        base=[given(GLASS, token(VIOLET, glass=pane()))],
        dark=[given(GLASS, token(srgb(0.1, 0, 0.2), glass=pane(px(30))))],
        **{"high-contrast": [given(GLASS, token(srgb(1, 1, 1)))]},
    )

    assert brand.glass_of(GLASS, {"colour-scheme": "dark"})["blur"] == 30
    assert brand.glass_of(GLASS, {"contrast": "high"}) is None


@pytest.mark.parametrize(
    ("path", "token_", "why"),
    [
        ("accent", token(VIOLET, glass=pane()), "the role `family.glass` alone may hold"),
        ("pane.own", token(VIOLET, glass=pane()), "the role `family.glass` alone may hold"),
        (GLASS, token(VIOLET, glass=pane(), gradient=RUN), "`gradient` beside `glass`"),
        (GLASS, token(VIOLET, glass={"blur": px(2)}), "exactly `blur` and `tint`"),
        (GLASS, token(VIOLET, glass={**pane(), "noise": 1}), "exactly `blur` and `tint`"),
        (GLASS, token(VIOLET, glass=pane(px(-1))), "`blur` below 0"),
        (GLASS, token(VIOLET, glass=pane("{accent}")), "must be a `dimension`"),
        (GLASS, token(VIOLET, glass=pane(tint=VIOLET)), "opaque `tint`"),
        (GLASS, token(TINT, glass=pane()), "its plain colour is opaque"),
    ],
    ids=[
        "a-shared-role",
        "a-private-token",
        "with-a-gradient",
        "no-tint",
        "another-key",
        "below-none",
        "no-length",
        "opaque-tint",
        "see-through-plain",
    ],
)
def test_a_glass_elsewhere_or_of_another_shape_is_refused_naming_what_is_wrong(
    tmp_path: Path, path: str, token_: dict[str, Any], why: str
) -> None:
    assert any(why in message for _, message in refused(tmp_path, base=[given(path, token_)]))


def test_a_glass_with_no_plain_colour_beside_it_asks_the_releaser_for_attention(
    tmp_path: Path,
) -> None:
    alone = {"$extensions": {EXTENSION: {"glass": pane()}}}
    brand = read_brand(
        tmp_path, base=[given(GLASS, token(VIOLET))], dark=[given("family.glass", alone)]
    )

    [found] = brand.findings
    assert (found.code, found.level, found.where) == ("glass-alone", findings.ATTENTION, GLASS)
    assert brand.glass_of(GLASS, {"colour-scheme": "dark"}) is None


# --- an alias carries it ----------------------------------------------------------------------


def test_an_alias_carries_the_glass_unless_it_holds_a_gradient_of_its_own(tmp_path: Path) -> None:
    brand = read_brand(
        tmp_path,
        base=[
            given(GLASS, token(VIOLET, glass=pane())),
            given("family.blue.fill", token("{family.glass}")),
            given("surface", token("{family.blue.fill}")),
            given("family.red.fill", token("{family.glass}", gradient=RUN)),
        ],
    )

    for role in ("family.blue.fill", "surface"):
        assert brand.glass_of(role, {}) == brand.glass_of(GLASS, {}), role
    assert brand.glass_of("family.red.fill", {}) is None
    assert set(brand.beside("family.red.fill", {})) == {"gradient"}


def test_glass_over_a_colour_with_a_gradient_holds_none(tmp_path: Path) -> None:
    brand = read_brand(
        tmp_path,
        base=[
            given("surface", token(VIOLET, gradient=RUN)),
            given(GLASS, token("{surface}", glass=pane())),
        ],
    )

    assert set(brand.beside(GLASS, {})) == {"glass"}
    assert set(brand.beside("surface", {})) == {"gradient"}


# --- the html page ----------------------------------------------------------------------------

HELD = {"default": {"colour-scheme": "light"}, DARK: {"colour-scheme": "dark"}}
PAPER = {"type": "box", "id": "figure/paper", "x": 0, "y": 0, "width": 200, "height": 100}
BOX = {"type": "box", "id": "figure/card", "x": 40, "y": 20, "width": 100, "height": 50}
CARD = {**BOX, "fill": "pane", "stroke": "line", "stroke-width": 2, "rx": 8}
PLAIN = {
    "paper": srgb(1, 1, 1),
    "pane": VIOLET,
    "line": srgb(0, 0, 0),
    "other": srgb(0, 0.5, 0),
}
GLAZED = {**PLAIN, "pane": {**VIOLET, "glass": {"blur": 4.0, "tint": TINT}}}


def scene(*children: dict[str, Any]) -> dict[str, Any]:
    page = {"type": "group", "id": "figure", "x": 0, "y": 0, "width": 200, "height": 100}
    held = [{**PAPER, "fill": "paper"}, *children]
    return {
        "piece": "pane",
        "language": "en",
        "pages": ["figure"],
        "children": [{**page, "page": True, "children": held}],
    }


def as_html(drawn: dict[str, Any], light: Any = GLAZED, dark: Any = GLAZED) -> str:
    made = html.render(
        scenes=dict.fromkeys(HELD, drawn),
        form="html",
        keys=HELD,
        colours={"default": light, DARK: dark},
        font_file=lambda _: FONT,
        pictures={"default": {}, DARK: {}},
    )
    assert made.losses == []
    return made.document.decode()


def page_of(text: str) -> Any:
    root = ElementTree.fromstring(text.split("\n", 1)[1])
    [page] = [each for each in root.iter() if each.get("data-page") is not None]
    [scaled] = page  # the one element a screen scales, which holds all the page holds
    return scaled


def sheet_of(text: str) -> str:
    [sheet] = re.findall(r"<style>(.*?)</style>", text, re.DOTALL)
    return sheet


def held_in(sheet: str, paint: str) -> list[str]:
    """What the custom property `paint` reads, `var(<name>)`, holds in each key."""
    name = paint.removeprefix("var(").removesuffix(")")
    return re.findall(rf"[{{;]{name}:([^;}}]+)", sheet)


def rects(layer: Any) -> list[Any]:
    return [each for each in layer.iter() if each.tag == "rect" and each.get("data-id")]


def style_of(element: Any) -> dict[str, str]:
    return dict(pair.split(":", 1) for pair in element.get("style").split(";"))


def test_a_box_of_glass_is_a_layer_of_its_own_over_its_pane() -> None:
    """What lies before it stands in a layer behind the pane, and what comes after it in one over
    it. The pane lies where the box's fill does."""
    after = {**BOX, "id": "figure/dot", "fill": "other", "x": 50, "width": 10}
    before, glazed, over, last = page_of(as_html(scene(CARD, after)))

    assert [each.get("data-id") for each in rects(before)] == ["figure/paper"]
    assert glazed.get("data-glass") == "figure/card"
    assert [each.get("data-id") for each in rects(over)] == ["figure/card"]
    assert [each.get("data-id") for each in rects(last)] == ["figure/dot"]
    laid = style_of(glazed)
    place = [laid[each] for each in ("left", "margin-top", "width", "padding-top")]
    assert place == ["20.5%", "10.5%", "49%", "24%"]  # inset by half the edge, of 200 px
    assert laid["border-radius"] == f"{800 / 98:.5f}%/{800 / 48:.5f}%"


def test_glass_shows_on_a_screen_that_blurs_alone_and_the_plain_colour_everywhere_else() -> None:
    """One rule shows the pane and takes the box's fill, under three conditions: a screen, no
    forced colours and a browser that can blur. So print, forced colours and any other browser
    draw the box as they draw it where the brand gives no glass."""
    text = as_html(scene(CARD))
    sheet = sheet_of(text)
    _, glazed, over = page_of(text)
    [box] = rects(over)

    assert "[data-glass]{position:absolute;top:0;display:none;pointer-events:none}" in sheet
    shown = "[data-glass]{display:block}[data-cleared]{fill:var(--_clear)}"
    within = "@media screen and (forced-colors:none){@supports (backdrop-filter:blur(1px)){"
    assert (sheet.count(shown), f"{within}{shown}}}}}" in sheet) == (1, True)
    laid = style_of(glazed)
    assert held_in(sheet, laid["background"]) == ["#ffffff66"] * 2
    assert held_in(sheet, laid["backdrop-filter"][5:-1]) == ["2cqw"] * 2  # 4 of 200 px
    assert held_in(sheet, style_of(box)["--_clear"]) == ["transparent"] * 2
    [[plain]] = [rects(page_of(as_html(scene(CARD), PLAIN, PLAIN)))[1:]]
    kept = {name: value for name, value in box.items() if name not in ("style", "data-cleared")}
    assert kept == dict(plain.items())
    forced = sheet[sheet.index("@media (forced-colors:active){") :]
    assert f'[data-layer] [fill="{box.get("fill")}"]' in forced


def test_a_mode_that_gives_the_box_no_glass_keeps_its_fill_under_a_clear_pane() -> None:
    text = as_html(scene(CARD), GLAZED, PLAIN)
    sheet = sheet_of(text)
    _, glazed, over = page_of(text)
    [box] = rects(over)

    assert held_in(sheet, style_of(box)["--_clear"]) == ["transparent", box.get("fill")]
    assert held_in(sheet, style_of(glazed)["background"]) == ["#ffffff66", "transparent"]
    assert held_in(sheet, style_of(glazed)["backdrop-filter"][5:-1]) == ["2cqw", "0px"]


def test_glass_lies_over_the_texts_before_it_and_casts_its_shadow_behind_it() -> None:
    text = {
        "type": "text",
        "id": "figure/word",
        "x": 0,
        "y": 0,
        "width": 50,
        "height": 20,
        "line-height": 20,
        "lines": [],
    }
    cast = {"offsetX": 0.0, "offsetY": 4.0, "blur": 10.0, "spread": 0.0, "color": srgb(0, 0, 0)}
    made = html.render(
        scenes={"default": scene(text, {**CARD, "shadow": "stroke.shadow"})},
        form="html",
        keys={"default": {}},
        colours={"default": GLAZED},
        font_file=lambda _: FONT,
        pictures={"default": {}},
        shadows={"default": {"stroke.shadow": (cast,)}},
    )
    _, word, shadow, glazed, over = page_of(made.document.decode())

    assert word.get("data-text") == "figure/word"
    assert [each for each in shadow.iter() if each.get("data-shadow")]
    assert glazed.get("data-glass") == "figure/card"
    assert not [each for each in over.iter() if each.get("data-shadow")]


def test_anything_but_a_boxs_fill_takes_the_plain_colour() -> None:
    edged = {**BOX, "fill": "other", "stroke": "pane", "stroke-width": 2}
    round_ = {**BOX, "type": "ellipse", "id": "figure/round", "fill": "pane"}

    assert as_html(scene(edged, round_)) == as_html(scene(edged, round_), PLAIN, PLAIN)
    assert "data-glass" not in as_html(scene(edged, round_))


# --- every other output -----------------------------------------------------------------------


@pytest.mark.parametrize("renderer", [svg, pdf], ids=["svg", "pdf"])
def test_svg_and_pdf_draw_the_plain_colour_and_report_what_the_check_foresees(
    renderer: Any,
) -> None:
    def drawn(colours: Any) -> Any:
        return renderer.render(
            scene(CARD), key="default", colours=colours, font_file=lambda _: FONT, pictures={}
        )

    def written(made: Any) -> Any:
        return made.document if renderer is pdf else made.pages[0].svg

    glazed, plain = drawn(GLAZED), drawn(PLAIN)
    assert written(glazed) == written(plain)
    [loss] = glazed.losses
    assert (loss.what, loss.did, plain.losses) == ("figure/card", seam.APPROXIMATED, [])
    by_key = {role: {"default": colour} for role, colour in GLAZED.items()}
    assert checks.losses(scene(CARD), renderer.DECLARATION, by_key) == [loss]
    assert checks.losses(scene(CARD), html.DECLARATION, by_key) == []


@pytest.mark.parametrize(
    ("writer", "out", "form"),
    [
        ("css", "web/brand.css", 1),
        ("json", "web/brand.json", 2),
        ("dtcg", "web/dtcg/brand.resolver.json", 1),
    ],
)
def test_each_code_writer_writes_the_plain_colour_and_reports_the_glass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, writer: str, out: str, form: int
) -> None:
    importable(monkeypatch, css, json_writer, dtcg)

    def written_by(name: str, **beside: Any) -> tuple[dict[str, bytes], set[tuple[str, str]]]:
        root = project(tmp_path / name)
        copy_library(root, FOUNDATIONS, "foundations", "1.2.0")
        brand = copy_library(root, TEST_BRAND, "test-brand", "1.0.0")
        edited(brand / "tokens" / "base.tokens.json", given(GLASS, token(VIOLET, **beside)))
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

    plain, before = written_by("plain")
    glazed, lost = written_by("glazed", glass=pane())

    assert glazed == plain
    assert lost - before == {(GLASS, seam.APPROXIMATED)}


# --- the starter's button and card ------------------------------------------------------------

BODY = {
    "use": "starter/panels",
    "panels": [
        {"head": "Plan", "text": "Pick three things.", "fill": "glass"},
        {"head": "Share", "text": "Send it early."},
    ],
}
PRESSED = {"use": "starter/button", "label": "Join a table", "fill": "glass"}


def piece_of(tmp_path: Path, body: dict[str, Any], *, glazed: bool) -> Any:
    """A piece that shows `body`, in the neutral brand made flat, given a glass or none."""
    root = project(tmp_path)
    held = {name: hold_shipped(root, name) for name in ("foundations", "starter", "neutral")}
    folder = made_flat(version_folder(root, "neutral", held["neutral"].version)) / "tokens"
    if glazed:
        edited(folder / "base.tokens.json", given(GLASS, token(VIOLET, glass=pane())))
    write_piece(
        root,
        "pane",
        brand="neutral",
        modes={},
        lock={name: each.version for name, each in held.items()},
        exports=["svg", "html", "pdf"],
    )
    content = bound("content", body=body, caption="A pane.")
    write(root / "visual" / "pieces" / "pane" / "content.en.yaml", yaml_text(content))
    piece = pl.read_piece(root, "visual", "pane")
    return pl.Project(piece, piece.lock, pl.Held(root, "visual"))


def paints(element: dict[str, Any]) -> dict[str, str]:
    """The fill of each element under `element`, by the end of its trace."""
    found = {}
    for child in element.get("children", []):
        found.update(paints(child))
        fills = [run.get("fill") for runs in child.get("paragraphs", []) for run in runs]
        fill = child.get("fill") or next(iter(fills), None)
        if fill is not None:
            found[str(child["id"])] = fill
    return found


def test_the_starters_button_and_card_take_the_brands_glass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The box names the role, and a label on it the page's own text. In a brand that gives no
    glass the page holds no pane, and nothing is lost."""
    importable(monkeypatch, svg, html, pdf)
    for name, body, trace in (
        ("button", PRESSED, "figure/body/box"),
        ("card", BODY, "figure/body/panels#1/box"),
    ):
        for glazed in (True, False):
            each = piece_of(tmp_path / f"{name}-{glazed}", body, glazed=glazed)
            results = each.scenes(facts=each.piece.stand_ins)
            [(_, _, made)] = pl.drawn(each, results, "html")
            page = page_of(made.document.decode())
            panes = [found.get("data-glass") for found in page if found.get("data-glass")]
            assert panes == ([trace] if glazed else []), (name, glazed)
            [(_, result)] = results
            drawn = paints(result.scene.to_dict())
            assert drawn[trace] == GLASS
            label = "label" if name == "button" else "head"
            assert drawn[trace.replace("/box", f"/{label}")] == "text-primary"
            lost = {
                finding.where
                for finding in checks.scene_findings(each, results)
                if "glass" in finding.message
            }
            assert lost == ({trace} if glazed else set()), (name, glazed)
