"""A slot may give a width that the component placed in it gets only where that component asks
for none, by `fallback-width` (visual-communication DEC-094; #4038).

Each point is drawn from components written as mappings in memory and read through an
in-memory `Env` (`tests/visual_engine.py`): a *card* asks for no width, a *button* for one.

- a slot takes the key, or `width`, or neither, and no other kind of part takes it (point 1);
- under a component that asks for no width the part draws as though it gave `width` with the
  same formula, and under one that asks for one as though it gave neither (point 2);
- the formula is checked when the component is read, whatever the slot holds, and computed
  only in use, and a finding that names what gave the width names it (point 3).
"""

from __future__ import annotations

from typing import Any

import pytest

from tests.test_visual_communication_ties import LISTED, lab, link
from tests.visual_engine import block, codes, draw, frame, layout, top

#: The fallback a slot gives here: 96 px.
FALLBACK = "=@space.4 * 3"

FILLING = {"box": {"fill": "surface"}, "width": "=:width", "height": "=:height"}
SHOWN = {"shown": {"type": "object"}}

#: A component that fills what it gets, and asks for a height of 16 px and no width.
CARD = block({"b": FILLING}, preferred={"height": "=@space.3"})
#: One that asks for a width of 48 px too, as a button as wide as its label does.
BUTTON = block({"b": FILLING}, preferred={"width": "=@space.4 + @space.3", "height": "=@space.3"})


def slotted(part: dict[str, Any], **keys: Any) -> dict[str, dict[str, Any]]:
    """A top, 640 px wide, that places what the content gives in `shown` by its slot `s`, with
    the keys of `part`; `keys` add to the top's."""
    parts = {"s": {"slot": "shown", **part}, **keys.pop("parts", {})}
    return lab(top=top(parts, fields=SHOWN, **keys), card=CARD, button=BUTTON)


def shown(name: str) -> dict[str, Any]:
    return {"shown": {"use": f"lab/{name}"}}


def cell(part: dict[str, Any], **preferred: str) -> dict[str, Any]:
    """A component that frames what the content gives in `shown` by its slot `s`, with the keys
    of `part`, and asks for the slot's size, as a catalogue's case does, or for `preferred`."""
    asked = {"width": "=s.width", "height": "=s.height", **preferred}
    return block({"s": {"slot": "shown", **part}}, fields=SHOWN, preferred=asked)


def cells(part: dict[str, Any], operator: str, settings: dict[str, Any], **keys: Any) -> Any:
    """A top that lays a list of cells by `operator`, 320 px across it or along it."""
    listed = {"repeat": "items", "draw": "lab/cell", "width": "=@space.4 * 10"}
    return lab(
        top=top({"items": {**listed, operator: settings}}, fields={"items": LISTED}),
        cell=cell(part, **keys),
        card=CARD,
        button=BUTTON,
    )


def listed(**names: str) -> dict[str, Any]:
    return {"items": [{"id": key, **shown(name)} for key, name in names.items()]}


def found(result: Any, code: str) -> list[Any]:
    return [finding for finding in result.findings if finding.code == code]


def one(items: list[Any]) -> Any:
    """The one item of `items`, which must hold one alone."""
    assert len(items) == 1, items
    return items[0]


# --- point 2: the part's width where the component asks for none, else nothing -----------------


def test_a_component_that_asks_for_no_width_gets_the_fallback_and_another_keeps_its_own() -> None:
    components = slotted({"fallback-width": FALLBACK})

    card = draw(shown("card"), components=components)
    button = draw(shown("button"), components=components)

    assert card.findings == button.findings == []
    assert frame(card, "top/s") == (0.0, 0.0, 96.0, 16.0)
    assert frame(button, "top/s") == (0.0, 0.0, 48.0, 16.0)


def test_the_part_draws_as_though_it_gave_the_width_or_neither() -> None:
    beside = {"box": {"fill": "surface"}, "x": "=s.right + @space.2", "width": "=s.width"}
    parts = {"beside": {**beside, "height": "=@space.2"}}

    def drawn(name: str, **part: str) -> Any:
        result = draw(shown(name), components=slotted(part, parts=parts))
        assert result.findings == []
        return result.scene.to_dict()

    # What other formulas read of the part and its source included.
    assert drawn("card", **{"fallback-width": FALLBACK}) == drawn("card", width=FALLBACK)
    assert drawn("button", **{"fallback-width": FALLBACK}) == drawn("button")


def test_cells_in_a_row_that_wraps_keep_a_buttons_width_and_give_a_card_the_fallback() -> None:
    settings = {"gap": "=@space.2", "flex-wrap": "wrap"}
    components = cells({"fallback-width": FALLBACK}, "row", settings)

    result = draw(listed(a="card", b="button", c="card", d="card"), components=components)

    assert result.findings == []
    assert [frame(result, f"top/items[{key}]/s")[2] for key in "abcd"] == [96.0, 48.0, 96.0, 96.0]
    # 96 + 8 + 48 + 8 + 96 = 256 px fit in 320; the fourth starts a new line.
    assert [frame(result, f"top/items[{key}]")[:2] for key in "abcd"] == [
        (0.0, 0.0),
        (104.0, 0.0),
        (160.0, 0.0),
        (0.0, 24.0),
    ]


def test_a_stretch_reaches_the_component_that_asks_for_a_width_and_not_the_other() -> None:
    components = cells({"fallback-width": FALLBACK}, "column", {"align-items": "stretch"})

    result = draw(listed(a="card", b="button"), components=components)

    # Each cell is stretched to the column's 320 px. The button takes the rest as the last
    # part its cell draws; the card's part gives its width, so nothing passes on.
    assert result.findings == []
    assert [frame(result, f"top/items[{key}]")[2] for key in "ab"] == [320.0, 320.0]
    assert [frame(result, f"top/items[{key}]/s")[2] for key in "ab"] == [96.0, 320.0]
    assert result.scene.find("top/items[b]/s").sources["width"] == "engine"


def test_a_brands_drawing_decides_whether_its_top_asks_for_a_width() -> None:
    """The component that draws what the slot holds is asked, never the one its `use` names:
    a page alone that asks for a width, drawn by a brand's drawing that asks for none."""
    page = top({"b": FILLING}, preferred={"width": "=@space.4", "height": "=@space.3"})
    look = {
        "about": "A drawing a test draws.",
        "draws": {"top": "lab/page", "layout": "frame"},
        "parts": {"b": FILLING},
        "preferred": {"height": "=@space.3"},
    }
    components = {**slotted({"fallback-width": FALLBACK}), "lab/page": page, "brand/look": look}
    choice = layout.Choice({("lab/page", "frame"): "brand/look"})

    own = draw(shown("page"), components=components)
    replaced = draw(shown("page"), components=components, choice=choice)

    assert frame(own, "top/s")[2] == 32.0
    assert replaced.scene.find("top/s").properties["component"] == "brand/look"
    assert frame(replaced, "top/s")[2] == 96.0


# --- point 1: it reads and switches as the part's width does ------------------------------------


def test_a_fallback_switches_and_names_its_source_as_a_width_does() -> None:
    switch = {"by": "room", "narrow": "=@space.4", "wide": FALLBACK}
    switched = slotted({"fallback-width": switch}, options={"room": ["narrow", "wide"]})

    narrow = draw(shown("card"), components=switched)
    wide = draw({**shown("card"), "room": "wide"}, components=switched)
    by_role = draw(shown("card"), components=slotted({"fallback-width": "=@space.4"}))
    asked = draw({**shown("button"), "room": "wide"}, components=switched)

    def width(result: Any) -> tuple[float, str]:
        assert result.findings == []
        return frame(result, "top/s")[2], result.scene.find("top/s").sources["width"]

    assert width(narrow) == (32.0, "option:room")
    assert width(wide) == (96.0, "option:room")
    assert width(by_role) == (32.0, "role:space.4")
    assert width(asked) == (48.0, "default:lab/button")


def test_a_slot_that_gives_both_widths_is_refused_and_draws_at_its_width() -> None:
    components = slotted({"width": "=@space.4 * 2", "fallback-width": FALLBACK})

    for name in ("card", "button"):
        result = draw(shown(name), components=components)
        refused = one(result.findings)
        assert (refused.code, refused.where) == ("component-shape", "parts.s.fallback-width")
        assert "`width` holds whatever its component asks for" in refused.message
        assert frame(result, "top/s")[2] == 64.0


@pytest.mark.parametrize(
    "part",
    [
        {"use": "lab/card", "width": "=@space.4"},
        {"box": {"fill": "surface"}, "width": "=@space.4", "height": "=@space.4"},
        {"repeat": "items", "draw": "lab/card", "width": "=@space.4", "row": {"sizes": "equal"}},
    ],
    ids=["use", "box", "repeat"],
)
def test_no_other_kind_of_part_takes_a_fallback_width(part: dict[str, Any]) -> None:
    holder = top({"p": {**part, "fallback-width": FALLBACK}}, fields={"items": LISTED})

    result = draw(listed(a="card"), components=lab(top=holder, card=CARD))

    refused = found(result, "component-shape")
    assert [f.where for f in refused] == ["parts.p.fallback-width"]
    assert frame(result, "top/p")[2] == 32.0


# --- point 3: checked when read, computed in use, and named by the findings --------------------


@pytest.mark.parametrize(
    "content", [shown("card"), shown("button"), {}], ids=["card", "button", "empty"]
)
def test_the_formula_is_checked_whatever_the_slot_holds(content: dict[str, Any]) -> None:
    result = draw(content, components=slotted({"fallback-width": "=@space.4 / @space.2"}))

    wrong = one(found(result, "formula-dimension"))
    assert wrong.where == "parts.s.fallback-width"


def test_the_formula_is_computed_only_in_use() -> None:
    components = slotted({"fallback-width": "=@space.4 / (:width / :width - 1)"})

    assert codes(draw(shown("card"), components=components)) == ["division-by-zero"]
    assert draw(shown("button"), components=components).findings == []
    assert draw({}, components=components).findings == []


def test_a_fallback_that_reads_the_width_its_component_gives_loops_only_in_use() -> None:
    # The cell asks for its slot's width, and the slot's fallback reads the cell's.
    components = cells({"fallback-width": "=:width"}, "row", {})

    card = draw(listed(a="card"), components=components)
    button = draw(listed(a="button"), components=components)

    loop = one(found(card, "loop"))
    assert "top/items[a]/s.width" in loop.message
    assert button.findings == []


def test_a_fallback_of_no_room_gets_less_naming_its_formula_in_the_component() -> None:
    # The cell asks for a width of its own, so it has room to give (DEC-073 point 2).
    components = cells({"fallback-width": "=@space.4 - @space.4"}, "row", {}, width="=@space.4 * 2")

    short = one(draw(listed(a="card"), components=components).findings)
    assert (short.code, short.where) == ("gets-less", "top/items[a]/s")
    assert short.message.endswith("by the part `s` of `lab/cell`, `=@space.4 - @space.4`")
    assert short.extra["component"] == "lab/cell"
    assert draw(listed(a="button"), components=components).findings == []


def test_a_fallback_that_rests_on_where_its_component_lies_gets_less_at_the_content() -> None:
    # The cell takes its width from the top's part, so the fallback rests on it.
    components = {
        **lab(
            top=top({"c": {"use": "lab/cell", "width": "=@space.4", "fields": {"shown": "shown"}}}),
            card=CARD,
        ),
        "lab/cell": block(
            {"s": {"slot": "shown", "fallback-width": "=:width - @space.4"}},
            fields=SHOWN,
            preferred={"height": "=@space.3"},
        ),
    }
    components["lab/top"]["fields"] = {"type": "object", "properties": SHOWN}

    short = one(draw(shown("card"), components=components).findings)
    assert (short.code, short.where) == ("gets-less", "top/c/s")
    assert "component" not in short.extra


def test_what_rests_on_a_slots_width_rests_on_its_fallback_only_in_use() -> None:
    """A width that reads the slot's rests on roles alone where the slot's fallback gives it,
    and on what the content placed where the component asks for its own (DEC-073 point 4)."""
    short = {"use": "lab/card", "y": "=s.bottom", "width": "=s.width - @space.4 * 4"}
    components = slotted({"fallback-width": FALLBACK}, parts={"after": short})

    in_use = one(draw(shown("card"), components=components).findings)
    unused = one(draw(shown("button"), components=components).findings)

    assert in_use.where == unused.where == "top/after"
    assert in_use.extra.get("component") == "lab/top"
    assert "component" not in unused.extra


def test_a_component_inside_the_one_the_fallback_sizes_takes_its_width_from_where_it_lies() -> None:
    """A component given its width by a fallback takes it from where it is placed, so a width
    that rests on it lies at the content (DEC-073 point 4, `takes_placed`)."""
    inner = {"inner": {"use": "lab/card", "width": "=:width - @space.4 * 3"}}
    components = slotted({"fallback-width": FALLBACK})
    components["lab/panel"] = block(inner, preferred={"height": "=@space.3"})

    short = one(draw(shown("panel"), components=components).findings)

    assert (short.code, short.where) == ("gets-less", "top/s/inner")
    assert "component" not in short.extra


def test_an_empty_slot_draws_nothing_and_its_fallback_gives_no_room() -> None:
    beside = {
        "box": {"fill": "surface"},
        "x": "=s.right",
        "width": "=@space.2",
        "height": "=@space.2",
    }

    result = draw({}, components=slotted({"fallback-width": FALLBACK}, parts={"beside": beside}))

    assert result.findings == []
    assert result.scene.find("top/s") is None
    assert frame(result, "top/beside")[0] == 0.0


def test_a_connectors_radius_reads_a_line_through_a_fallback_only_in_use() -> None:
    """Ties whose radius reads a line's frame share no trunk (DEC-043 point 2): here it reads a
    slot's width, whose fallback reads the line's."""
    line = {"stroke": "line", "rx": "=s.width / 6", "marker-end": "arrow"}
    arrow = block(
        {
            "l": {"line": line, "connect": "corners"},
            "s": {"slot": "shown", "x": "=@space.4 * 20", "fallback-width": "=l.height"},
        },
        fields=SHOWN,
        ends=True,
    )
    lists = {"steps": LISTED, "slots": LISTED, "links": LISTED}
    steps = {"repeat": "steps", "draw": "lab/step", "column": {"gap": "=@space.4"}}
    far = {"repeat": "slots", "draw": "lab/step", "row": {}, "x": "=@space.4 * 8.5"}
    pattern = top(
        {
            "steps": steps,
            "slots": {**far, "y": "=@space.4"},
            "links": {"repeat": "links", "draw": "lab/arrow", "trunk": "to"},
        },
        fields=lists,
        lists={"links": {"ends": ["from", "to"]}},
        preferred={"width": "=@size.figure", "height": "=@space.4 * 7"},
    )
    step = block({"b": FILLING}, preferred={"width": "=@space.4", "height": "=@space.4"})
    components = lab(top=pattern, step=step, arrow=arrow, card=CARD, button=BUTTON)

    def ungrouped(name: str) -> list[str]:
        links = [link(f"{key}s", f"steps[{key}]", "slots[s]", **shown(name)) for key in "ab"]
        content = {"steps": [{"id": "a"}, {"id": "b"}], "slots": [{"id": "s"}], "links": links}
        result = draw(content, components=components)
        return [finding.message for finding in found(result, "trunk-ungrouped")]

    stated = one(ungrouped("card"))
    assert "by the formula `=l.height`" in stated
    assert ungrouped("button") == []
