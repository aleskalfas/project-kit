"""A colour family for each place of a list (visual-communication DEC-010 point 6): a `repeat`
part's `colour` may name a list of families, of which place k takes the k-th, and may switch
those lists on an option of words.

- **The engine** gives place k of the places a list draws the k-th family, counting each item
  drawn, and none from the pattern to a place past the last, whose item goes on to its
  component's family, else its container's: the list never starts again. An item's concept
  comes before its place's family, and a state with a `colour` changes either. An outer item
  passes its place's family to what sits in it. Under a word whose branch is null, or with no
  word given, the places take nothing from the pattern, as before.
- **The findings:** `:steps` among a list's families, which gives every place a step and so
  lies in a branch alone (DEC-032 point 3); an order named among them (point 6); and a list of
  families beside the steps under one word (point 7).
"""

from __future__ import annotations

from typing import Any

import pytest

from tests.visual_engine import FakeEnv, Order, block, codes, draw, layout, top

#: The colour families the foundations declare in these tests.
FAMILIES = {
    name: {member: f"family.{name}.{member}" for member in ("fill", "line", "text")}
    for name in ("blue", "green", "purple", "red", "grey", "orange")
}
#: The concept that maps to one of them.
CONCEPTS = {"sys/store": "red"}

ITEMS = {"items": {"type": "array", "items": {"type": "object"}}}

#: The pattern's switch of its places' families: none from the pattern under `plain`, and
#: three families, one for each of the first three places, under `places`.
BY_PLACE = {"by": "hue", "plain": None, "places": ["blue", "green", "purple"]}


def card(**keys: Any) -> dict[str, Any]:
    """An item component that paints its box and its label from its family."""
    return block(
        {
            "b": {
                "box": {"fill": ":colour.fill", "stroke": ":colour.line"},
                "width": "=@space.1",
                "height": "=@space.1",
            },
            "t": {"text": {"content": "label", "style": "type.body", "fill": ":colour.text"}},
        },
        **{"fields": {"label": {"type": "string"}}, "states": {"marked": {"colour": "red"}}} | keys,
    )


def pattern(colour: Any = BY_PLACE, **keys: Any) -> dict[str, Any]:
    """A top that draws its items in a row, by `lab/card`, their places coloured by `colour`,
    in the family `orange` itself, which an item whose component has none takes."""
    parts = {"items": {"repeat": "items", "draw": "lab/card", "colour": colour, "row": {}}}
    return top(parts, fields=ITEMS, options={"hue": ["plain", "places"]}, colour="orange", **keys)


def components(**more: Any) -> dict[str, Any]:
    found = {"lab/top": pattern(), "lab/card": card(colour="grey"), "lab/bare": card()}
    return {**found, **{f"lab/{name}": each for name, each in more.items()}}


def placed(*items: Any, hue: str | None = "places", **more: Any) -> Any:
    """The scene of the pattern over `items`, under the word `hue`, or with none given."""
    content: dict[str, Any] = {"items": list(items)}
    if hue is not None:
        content["hue"] = hue
    return draw(
        content,
        components=components(**more),
        families=FAMILIES,
        concepts=CONCEPTS,
        order=Order(),
    )


def painted(result: Any, item: str, part: str = "b") -> tuple[Any, Any]:
    found = result.scene.find(f"top/items[{item}]/{part}")
    assert found is not None, f"no element top/items[{item}]/{part}"
    return found.properties.get("fill"), found.sources.get("fill")


# --- the engine gives each place its family ---------------------------------------------------


def test_each_place_takes_its_family_in_the_order_of_dec_010_point_6() -> None:
    """Six places are drawn, the item that is no mapping left out, so it takes no place. The
    first takes its place's family; the second names a concept, which comes before its
    place's; the third is in a state, which changes its place's family; the fourth and the
    fifth lie past the three the pattern names, so the fourth takes its component's family,
    and the fifth, whose component has none, its container's. The sixth, past them too, is in
    a state, which changes the family it would take."""
    result = placed(
        {"id": "a", "label": "A"},
        "no item",
        {"id": "b", "label": "B", "concept": "sys/store"},
        {"id": "c", "label": "C", "state": "marked"},
        {"id": "d", "label": "D"},
        {"id": "e", "label": "E", "use": "lab/bare"},
        {"id": "f", "label": "F", "state": "marked"},
    )

    assert codes(result) == ["content-shape"]
    assert painted(result, "a") == ("family.blue.fill", "option:hue")
    assert painted(result, "b") == ("family.red.fill", "content:items[b].concept")
    assert painted(result, "c") == ("family.red.fill", "content:items[c].state")
    assert painted(result, "d") == ("family.grey.fill", "default:lab/card")
    assert painted(result, "e") == ("family.orange.fill", "default:lab/top")
    assert painted(result, "f") == ("family.red.fill", "content:items[f].state")


def test_a_place_takes_the_family_named_for_it_and_paints_each_member_from_it() -> None:
    result = placed({"id": "a", "label": "A"}, {"id": "b", "label": "B"}, {"id": "c", "label": "C"})

    assert result.findings == []
    assert [painted(result, item)[0] for item in "abc"] == [
        "family.blue.fill",
        "family.green.fill",
        "family.purple.fill",
    ]
    stroke = result.scene.find("top/items[b]/b")
    label = result.scene.find("top/items[c]/t")
    assert stroke is not None and label is not None
    assert stroke.properties["stroke"] == "family.green.line"
    [[run]] = label.properties["paragraphs"]
    assert run["fill"] == "family.purple.text"


def test_places_past_those_named_never_start_the_families_again() -> None:
    result = placed(*({"id": name, "label": name} for name in "abcdefg"))

    fills = [painted(result, name)[0] for name in "abcdefg"]
    assert fills[:3] == ["family.blue.fill", "family.green.fill", "family.purple.fill"]
    assert fills[3:] == ["family.grey.fill"] * 4


@pytest.mark.parametrize("hue", ["plain", None], ids=["plain", "no word"])
def test_under_a_null_branch_or_no_word_the_places_take_nothing_from_the_pattern(
    hue: str | None,
) -> None:
    """`plain` is the option's first word, so a piece that names none draws as under it."""
    result = placed(
        {"id": "a", "label": "A"}, {"id": "b", "label": "B", "use": "lab/bare"}, hue=hue
    )

    assert result.findings == []
    assert painted(result, "a") == ("family.grey.fill", "default:lab/card")
    assert painted(result, "b") == ("family.orange.fill", "default:lab/top")


def test_a_list_of_families_given_with_no_switch_colours_the_places_it_names() -> None:
    result = placed(
        {"id": "a", "label": "A"}, {"id": "b", "label": "B"}, top=pattern(colour=["green"])
    )

    assert result.findings == []
    assert painted(result, "a") == ("family.green.fill", "default:lab/top")
    assert painted(result, "b") == ("family.grey.fill", "default:lab/card")


def test_an_outer_item_passes_its_places_family_to_what_sits_in_it() -> None:
    holder = block(
        {"in": {"use": "lab/bare", "width": "=:width", "height": "=@space.4"}},
        fields={"label": {"type": "string"}},
    )
    result = placed(
        {"id": "a", "label": "A", "use": "lab/holder"},
        {"id": "b", "label": "B", "use": "lab/holder"},
        holder=holder,
    )

    for item, family in (("a", "blue"), ("b", "green")):
        found = result.scene.find(f"top/items[{item}]/in/b")
        assert found is not None
        assert found.properties["fill"] == f"family.{family}.fill"


# --- what the checks fail -------------------------------------------------------------------


def issues(colour: Any, **more: Any) -> list[tuple[str, str]]:
    """The code and the key path of each finding on the pattern whose places `colour`
    colours, read alone."""
    env = FakeEnv(
        components=components(top=pattern(colour=colour), **more),
        families=FAMILIES,
        order=Order(),
    )
    ctx = layout.Context(env, "en")
    ctx.component("lab/top")
    return [(f.code, f.where) for f in ctx.findings]


def test_steps_among_a_lists_families_are_refused_where_they_lie() -> None:
    listed = issues({"by": "hue", "plain": None, "places": ["blue", ":steps"]})
    bare = issues([":steps"])

    assert listed == [("component-shape", "parts.items.colour.places#2")]
    assert bare == [("component-shape", "parts.items.colour#1")]


def test_an_order_named_among_a_lists_families_is_a_finding_where_it_is_named() -> None:
    assert issues(["blue", "order"]) == [(layout.ORDER_NAMED, "parts.items.colour#2")]
    assert issues({"by": "hue", "plain": [Order().first], "places": ["blue"]}) == [
        (layout.ORDER_NAMED, "parts.items.colour.plain#1")
    ]


def test_a_word_that_gives_a_list_the_steps_names_no_list_of_families_for_it() -> None:
    def twice(other: Any) -> dict[str, Any]:
        stepped = {"by": "hue", "plain": None, "places": ":steps"}
        parts = {
            "first": {"repeat": "items", "draw": "lab/card", "colour": stepped, "row": {}},
            "second": {"repeat": "items", "draw": "lab/card", "row": {}, "colour": other},
        }
        return top(parts, fields=ITEMS, options={"hue": ["plain", "places"]})

    def found(other: Any) -> list[tuple[str, str]]:
        env = FakeEnv(components=components(top=twice(other)), families=FAMILIES, order=Order())
        ctx = layout.Context(env, "en")
        ctx.component("lab/top")
        return [(f.code, f.where) for f in ctx.findings]

    clash = (layout.ORDER_STEPS_FAMILY, "parts.first.colour.places")
    assert found(["blue"]) == [clash]
    assert found({"by": "hue", "plain": None, "places": ["blue"]}) == [clash]
    assert found({"by": "hue", "plain": ["blue"], "places": None}) == []


def test_a_mapping_in_a_branch_is_refused_naming_a_list_among_what_it_may_hold() -> None:
    env = FakeEnv(
        components=components(top=pattern(colour={"by": "hue", "plain": {}, "places": ["blue"]})),
        families=FAMILIES,
        order=Order(),
    )
    ctx = layout.Context(env, "en")
    ctx.component("lab/top")
    [finding] = ctx.findings
    assert (finding.code, finding.where) == ("component-shape", "parts.items.colour.plain")
    assert "a list of them" in finding.message
