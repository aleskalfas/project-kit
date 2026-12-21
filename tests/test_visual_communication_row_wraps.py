"""A row that wraps its items onto further lines where the next does not fit, by
`flex-wrap: wrap` (visual-communication DEC-093 points 1 to 7 and 9; #4038).

Each point is drawn from components written as mappings in memory and read through an
in-memory `Env` (`tests/visual_engine.py`):

- a row wraps where it says `flex-wrap: wrap`, against the width its part gives it (point 1);
- each item keeps the width it asks for, and one that asks for none takes the row's length
  under `sizes` (point 2);
- items fill each line in the content's order, an item wider than the row alone on its line
  (point 3);
- `justify-content` places each line's items on its own, a line is as tall as its tallest
  item, and the lines share the height the row is given past what they take (point 4);
- a row that wraps asks for its widest item and for its lines (point 5);
- a row that does not wrap lays out as before (point 7);
- what the check finds when it reads the component, for each set of options that hold
  together, and when it computes the scene (point 9).
"""

from __future__ import annotations

from typing import Any

from tests.visual_engine import block, codes, draw, frame, top

LISTED = {"type": "array", "items": {"type": "object"}}

#: The row's width in `wrapping`: 320 px.
WIDTH = "=@space.4 * 10"

#: The gap between two items, and between two lines: 8 px.
GAP = "=@space.2"

#: The width an item that asks for none takes: 96 px. Three such items and their gaps take
#: 304 px, so a fourth, which would need 408, starts a new line.
LENGTH = "=@space.4 * 3"

#: The settings of a row that wraps, by `LENGTH`, with `GAP`.
WRAPS = {"gap": GAP, "sizes": LENGTH, "flex-wrap": "wrap"}


def lab(**components: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {f"lab/{name}": component for name, component in components.items()}


def card(**preferred: str) -> dict[str, Any]:
    """A component that fills what it gets, as a card does, and asks for the sizes
    `preferred` gives: by default a height of 16 px and no width."""
    return block(
        {"b": {"box": {"fill": "surface"}, "width": "=:width", "height": "=:height"}},
        preferred={"height": "=@space.3", **preferred},
    )


#: A component that asks for a width of 48 px, as a tag as wide as its label does.
TAG = card(width="=@space.4 + @space.3")


def wrapping(settings: dict[str, Any], *, item: dict[str, Any] | None = None, **keys: Any) -> Any:
    """A top that lays its `items` in a row 320 px wide by `settings`, each drawn by a `card`
    or by `item`, or by the `lab/tag` an item names; `keys` add to or replace the top's, the
    part's `width` and `height` under those names."""
    part: dict[str, Any] = {"repeat": "items", "draw": "lab/card", "row": settings}
    for size, default in (("width", WIDTH), ("height", None)):
        given = keys.pop(size, default)
        if given is not None:
            part[size] = given
    parts = {"items": part, **keys.pop("parts", {})}
    return lab(
        top=top(parts, fields={"items": LISTED, **keys.pop("fields", {})}, **keys),
        card=item if item is not None else card(),
        tag=TAG,
    )


def items(count: int, **uses: str) -> dict[str, Any]:
    """`count` items, `a` on, each drawn by the component `uses` names for its id, else by
    the list's own."""
    ids = "abcdefghij"[:count]
    return {"items": [{"id": key, **({"use": uses[key]} if key in uses else {})} for key in ids]}


def frames(result: Any, keys: str) -> list[tuple[float, float, float, float]]:
    return [frame(result, f"top/items[{key}]") for key in keys]


def found(result: Any, code: str) -> list[Any]:
    return [finding for finding in result.findings if finding.code == code]


# --- points 1 to 3: a row wraps its items, each keeping its width ------------------------------


def test_a_row_whose_items_fit_lays_them_on_one_line() -> None:
    result = draw(items(3), components=wrapping(WRAPS))

    assert result.findings == []
    assert frames(result, "abc") == [
        (0.0, 0.0, 96.0, 16.0),
        (104.0, 0.0, 96.0, 16.0),
        (208.0, 0.0, 96.0, 16.0),
    ]
    assert frame(result, "top/items")[2:] == (320.0, 16.0)


def test_a_row_lays_its_items_on_as_many_lines_as_they_need() -> None:
    # The record's own example: a row 1,500 px wide, a gap of 16 px and cards of 470 px.
    roles = {"size.row": {"value": 1500, "unit": "px"}, "size.cell": {"value": 470, "unit": "px"}}
    settings = {"gap": "=@space.3", "sizes": "=@size.cell", "flex-wrap": "wrap"}

    result = draw(items(6), components=wrapping(settings, width="=@size.row"), roles=roles)

    assert result.findings == []
    xs = [x for x, _, _, _ in frames(result, "abcdef")]
    ys = [y for _, y, _, _ in frames(result, "abcdef")]
    assert xs == [0.0, 486.0, 972.0] * 2
    assert ys == [0.0] * 3 + [32.0] * 3
    # Its height covers both lines and the gap between them.
    assert frame(result, "top/items")[3] == 48.0


def test_an_item_that_ends_exactly_at_the_rows_width_joins_the_line() -> None:
    result = draw(items(4), components=wrapping(WRAPS, width="=@space.4 * 9.5"))

    assert result.findings == []
    assert [(x, y) for x, y, _, _ in frames(result, "abcd")] == [
        (0.0, 0.0),
        (104.0, 0.0),
        (208.0, 0.0),
        (0.0, 24.0),
    ]


def test_items_that_ask_for_a_width_keep_it_beside_items_that_take_the_length() -> None:
    content = items(5, b="lab/tag", c="lab/tag")

    result = draw(content, components=wrapping(WRAPS))

    assert result.findings == []
    # 96 + 8 + 48 + 8 + 48 + 8 + 96 = 312 px fit in 320; the fifth starts a new line.
    assert frames(result, "abcde") == [
        (0.0, 0.0, 96.0, 16.0),
        (104.0, 0.0, 48.0, 16.0),
        (160.0, 0.0, 48.0, 16.0),
        (216.0, 0.0, 96.0, 16.0),
        (0.0, 24.0, 96.0, 16.0),
    ]
    # The width the length gives names what a part's formula names; one asked for, the engine.
    assert result.scene.find("top/items[a]").sources["width"] == "default:lab/top"
    assert result.scene.find("top/items[b]").sources["width"] == "engine"


def test_the_length_switches_as_any_formula_and_names_the_option_that_chose_it() -> None:
    settings = {**WRAPS, "sizes": {"by": "cell", "small": "=@space.4", "large": LENGTH}}
    components = wrapping(settings, options={"cell": ["small", "large"]})

    small = draw(items(2), components=components)
    large = draw({**items(2), "cell": "large"}, components=components)

    assert small.findings == large.findings == []
    assert [width for _, _, width, _ in frames(small, "ab")] == [32.0, 32.0]
    assert [width for _, _, width, _ in frames(large, "ab")] == [96.0, 96.0]
    assert large.scene.find("top/items[a]").sources["width"] == "option:cell"


def test_an_item_wider_than_the_row_lies_alone_on_its_line_and_the_row_gets_less() -> None:
    wide = card(width="=@space.4 * 12.5")  # 400 px, in a row of 320
    components = wrapping(WRAPS)
    components["lab/wide"] = wide

    result = draw(items(3, b="lab/wide"), components=components)

    assert [(x, y, width) for x, y, width, _ in frames(result, "abc")] == [
        (0.0, 0.0, 96.0),
        (0.0, 24.0, 400.0),
        (0.0, 48.0, 96.0),
    ]
    short = found(result, "gets-less")
    assert [(f.where, f.library) for f in short] == [("top/items", "")]
    assert "gets 320.0 px of width and asks for 400.0" in short[0].message


def test_a_place_stays_the_items_place_in_its_list_on_whatever_line() -> None:
    placed = block(
        {"b": {"box": {"fill": "surface"}, "width": "=:width", "height": "=@space.1 * :index"}},
        preferred={"height": "=@space.3"},
    )

    result = draw(items(5), components=wrapping(WRAPS, item=placed))

    assert result.findings == []
    assert frame(result, "top/items[e]/b")[3] == 20.0


# --- point 4: each line is placed on its own ---------------------------------------------------


def test_justify_content_places_each_lines_items_in_what_that_line_leaves_free() -> None:
    def xs(justify: str, count: int) -> list[float]:
        result = draw(items(count), components=wrapping({**WRAPS, "justify-content": justify}))
        assert result.findings == []
        return [x for x, _, _, _ in frames(result, "abcde"[:count])]

    # A full line leaves 16 px free; the short last line, 320 - 96 or 320 - 200.
    assert xs("center", 4) == [8.0, 112.0, 216.0, 112.0]
    assert xs("end", 4) == [16.0, 120.0, 224.0, 224.0]
    assert xs("space-between", 5) == [0.0, 112.0, 224.0, 0.0, 224.0]
    # A short last line under `space-between` holds one item at the start.
    assert xs("space-between", 4)[3] == 0.0


def test_a_line_is_as_tall_as_its_tallest_item_and_align_items_places_within_it() -> None:
    tall = {"lab/tall": card(height="=@space.4")}

    result = draw(
        items(5, b="lab/tall"), components=wrapping({**WRAPS, "align-items": "center"}) | tall
    )
    stretched = draw(items(5, b="lab/tall"), components=wrapping(WRAPS) | tall)

    assert result.findings == []
    # The first line is 32 px tall, the second 16 px, 8 px below it.
    assert [(y, height) for _, y, _, height in frames(result, "abcde")] == [
        (8.0, 16.0),
        (0.0, 32.0),
        (8.0, 16.0),
        (40.0, 16.0),
        (40.0, 16.0),
    ]
    assert frame(result, "top/items")[3] == 56.0
    # Stretched, each item is as tall as its line.
    assert [height for _, _, _, height in frames(stretched, "abcde")] == [
        32.0,
        32.0,
        32.0,
        16.0,
        16.0,
    ]


def test_a_row_given_more_height_than_its_lines_take_shares_the_rest_among_them() -> None:
    # Two lines of 16 px and a gap take 40 px of the 96 given: each line grows by 28 px.
    stretched = draw(items(6), components=wrapping(WRAPS, height="=@space.4 * 3"))
    centred = draw(
        items(6), components=wrapping({**WRAPS, "align-items": "center"}, height="=@space.4 * 3")
    )

    assert stretched.findings == centred.findings == []
    assert [(y, height) for _, y, _, height in frames(stretched, "ad")] == [
        (0.0, 44.0),
        (52.0, 44.0),
    ]
    assert [(y, height) for _, y, _, height in frames(centred, "ad")] == [
        (14.0, 16.0),
        (66.0, 16.0),
    ]


def test_a_row_whose_items_fit_on_one_line_draws_as_it_would_without_wrapping() -> None:
    def drawn(wrap: str) -> Any:
        settings = {"gap": GAP, "align-items": "center", "flex-wrap": wrap}
        return draw(items(3), components=wrapping(settings, item=TAG, height="=@space.4"))

    wrapped, unwrapped = drawn("wrap"), drawn("nowrap")

    assert wrapped.findings == unwrapped.findings == []
    assert frames(wrapped, "abc") == frames(unwrapped, "abc")
    assert frames(wrapped, "abc")[2] == (112.0, 8.0, 48.0, 16.0)


def test_an_items_width_that_reads_the_height_a_stretch_gives_it_is_a_loop() -> None:
    square = card(width="=:height")

    stretched = draw(items(3), components=wrapping(WRAPS, item=square))
    started = draw(items(3), components=wrapping({**WRAPS, "align-items": "start"}, item=square))

    loops = found(stretched, "loop")
    assert loops and loops[0].where == "top"
    assert "top/items[a] :height" in loops[0].message
    # It names the item and its line's row.
    assert "top/items cross" in loops[0].message
    # Not stretched, each item is as tall as it asks, and as wide.
    assert started.findings == []
    assert [width for _, _, width, _ in frames(started, "abc")] == [16.0, 16.0, 16.0]


# --- point 5: what a row that wraps asks for ---------------------------------------------------


def test_a_row_given_less_height_than_its_lines_gets_less() -> None:
    result = draw(items(6), components=wrapping(WRAPS, height="=@space.4"))

    short = found(result, "gets-less")
    assert [(f.where, f.library) for f in short] == [("top/items", "")]
    assert "gets 32.0 px of height and asks for 40.0" in short[0].message
    # Its lines keep their heights, and run past it.
    assert frame(result, "top/items[d]")[1:4:2] == (24.0, 16.0)


def test_a_row_that_draws_no_item_asks_for_zero() -> None:
    result = draw({"items": []}, components=wrapping(WRAPS))

    assert result.findings == []
    assert frame(result, "top/items")[3] == 0.0


# --- point 7: a row that does not wrap is unchanged --------------------------------------------


def test_a_row_that_says_nowrap_lays_out_as_one_that_says_nothing() -> None:
    settings = {"gap": GAP, "sizes": "equal"}
    said = draw(items(6), components=wrapping({**settings, "flex-wrap": "nowrap"}))
    unsaid = draw(items(6), components=wrapping(settings))

    assert said.findings == unsaid.findings == []
    assert said.scene.to_dict() == unsaid.scene.to_dict()
    assert {y for _, y, _, _ in frames(said, "abcdef")} == {0.0}


# --- point 9: what the checks report ----------------------------------------------------------


def test_what_the_check_refuses_when_it_reads_the_component() -> None:
    cases = [
        ({**WRAPS, "sizes": "equal"}, {}, "parts.items.row.sizes", "component-shape"),
        (
            {**WRAPS, "sizes": "own", "cross-size": "=@space.3"},
            {},
            "parts.items.row.cross-size",
            "component-shape",
        ),
        ({"gap": GAP, "sizes": LENGTH}, {}, "parts.items.row.sizes", "component-shape"),
        ({**WRAPS, "sizes": "=items.height / 2"}, {}, "parts.items.row.sizes", "formula-reach"),
        (
            {**WRAPS, "sizes": "=cell"},
            {"values": {"cell": "=items.bottom"}},
            "parts.items.row.sizes",
            "formula-reach",
        ),
    ]
    for settings, keys, where, code in cases:
        result = draw(items(3), components=wrapping(settings, **keys))
        assert [(f.code, f.where) for f in found(result, code)] == [(code, where)], settings


def test_shares_beside_wrapping_is_refused() -> None:
    weight = {"words": ["one", "two"], "shares": {"one": 1, "two": 2}}
    lists = {"items": {"arrangement": {"size": weight}}}
    result = draw(items(3), components=wrapping({**WRAPS, "sizes": "shares"}, lists=lists))

    shape = found(result, "component-shape")
    assert [f.where for f in shape] == ["parts.items.row.sizes"]
    assert "takes `own` or a length" in shape[0].message


def test_a_column_and_a_list_of_pages_take_no_flex_wrap() -> None:
    column = wrapping({})
    column["lab/top"]["parts"]["items"] = {
        "repeat": "items",
        "draw": "lab/card",
        "column": {"flex-wrap": "wrap"},
    }
    paged = lab(
        top=top(
            {"pages": {"repeat": "pages", "draw": "lab/card", "row": {"flex-wrap": "wrap"}}},
            fields={"pages": LISTED},
            layouts={"frame": {"slots": {"pages": {"pages": True}}}},
        ),
        card=card(),
    )

    in_a_column = found(draw(items(2), components=column), "component-shape")
    over_pages = found(draw({"pages": [{"id": "a"}]}, components=paged), "component-shape")

    assert [f.where for f in in_a_column] == ["parts.items.column.flex-wrap"]
    assert [f.where for f in over_pages if "pages" in f.message] == ["parts.pages.row.flex-wrap"]


def test_the_refusals_are_judged_for_the_options_that_hold_together() -> None:
    options = {"shape": ["line", "wrap"]}
    apart = {
        "gap": GAP,
        "flex-wrap": {"by": "shape", "line": "nowrap", "wrap": "wrap"},
        "sizes": {"by": "shape", "line": "equal", "wrap": LENGTH},
    }
    together = {**apart, "sizes": {"by": "shape", "line": LENGTH, "wrap": "equal"}}

    kept = [
        draw({**items(4), "shape": shape}, components=wrapping(apart, options=options))
        for shape in options["shape"]
    ]
    broken = draw(items(4), components=wrapping(together, options=options))

    assert [result.findings for result in kept] == [[], []]
    assert [y for _, y, _, _ in frames(kept[0], "abcd")] == [0.0] * 4
    assert [y for _, y, _, _ in frames(kept[1], "abcd")] == [0.0, 0.0, 0.0, 24.0]
    shape = found(broken, "component-shape")
    assert sorted(f.where for f in shape) == [
        "parts.items.row.sizes.line",
        "parts.items.row.sizes.wrap",
    ]
    assert any("where `shape` is `wrap`" in f.message for f in shape)


def test_a_row_that_wraps_and_is_given_no_width_is_given_no_size() -> None:
    result = draw(items(3), components=wrapping(WRAPS, width=None))

    no_size = found(result, "no-size")
    assert [f.where for f in no_size] == ["top/items"]
    assert "the row wraps its items, and is given no width" in no_size[0].message


def test_under_own_an_item_that_asks_for_no_width_is_given_none() -> None:
    result = draw(items(2), components=wrapping({**WRAPS, "sizes": "own"}))

    assert "no-size" in codes(result)
    assert any("asks for no width" in f.message for f in found(result, "no-size"))


def test_an_item_the_length_gives_no_room_gets_less_naming_the_length() -> None:
    result = draw(items(2), components=wrapping({**WRAPS, "sizes": "=@space.4 - @space.4"}))

    short = found(result, "gets-less")
    assert [(f.where, f.library) for f in short] == [
        ("top/items[a]", "lab@1.0.0"),
        ("top/items[b]", "lab@1.0.0"),
    ]
    assert "by the length of its row `items`, `=@space.4 - @space.4`" in short[0].message


def test_an_item_a_stretch_gives_no_height_names_its_own_lines_height() -> None:
    # `c` asks for no height and lies alone on the second line, so that line has none. The
    # row is as high as its first line and the gap below it, 24 px.
    bare = block(
        {"b": {"box": {"fill": "surface"}, "width": "=:width", "height": "=:height"}},
        preferred={"width": "=@space.4 * 8"},
    )
    settings = {"gap": GAP, "flex-wrap": "wrap", "align-items": "stretch"}

    result = draw(items(3, a="lab/tag"), components=wrapping(settings, item=bare))

    assert frame(result, "top/items")[3] == 24.0
    assert frame(result, "top/items[c]") == (0.0, 24.0, 256.0, 0.0)
    short = found(result, "gets-less")
    assert [f.where for f in short] == ["top/items[c]"]
    assert "stretches it across its line of 0 px" in short[0].message
