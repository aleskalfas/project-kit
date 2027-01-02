"""A page's number, a fact a text shows (visual-communication DEC-006 point 7, #3677).

- **The fact.** A text part shows the number of the page it lies on by `fact: page`: the
  page's place among the pages the scene lists, from 1, its first page included. The engine
  fills it from the order of the pages, so it takes no stand-in, and the facts an export
  fills leave it as it is. Its source is `fact:page`.
- **Where a text lies.** A text in a component placed inside a page shows that page's
  number, a top that is a page alone is page 1, and a text that lies on no page, as a part
  of a top whose slot holds its pages, is not drawn.
- **The deck's slide** shows its number at the right end of its foot's last line, the
  cover first in the count; the cover shows none. A reordered deck shows each slide's new
  place.
- **The checks** measure it as any text: one wider than its width overflows, at the
  component that gives it its width.
- **The renderers** draw it as any text: SVG, HTML and PDF.
"""

from __future__ import annotations

import re
from typing import Any

from tests.in_process import load
from tests.test_visual_communication_pdf import read as read_pdf
from tests.visual_engine import FONT, ROLES, block, codes, draw, frame, layout, top

svg, html, pdf, exports = load(
    "visual-communication", "plugins.svg", "plugins.html", "plugins.pdf", "exports"
)

#: The roles of a deck, whose slides set their documents in the type of code.
DECK_ROLES = {**ROLES, "type.code": ROLES["type.body"]}

#: A picture of one step, which takes the height its slot gives it.
STEPS = {"use": "tests/steps", "steps": [{"id": "a", "head": "Ask"}]}

#: A deck of a cover and three slides: one with a footer, one with its documents, and one
#: with a picture and no foot of its own.
DECK = {
    "slides": [
        {"id": "cover", "layout": "cover", "title": "A talk", "link": "example.org"},
        {"id": "claim", "layout": "slide", "title": "A claim", "footer": "Where it holds."},
        {"id": "sources", "layout": "slide", "title": "Its sources", "documents": ["a.md"]},
        {"id": "bare", "layout": "slide", "title": "A bare claim", "visual": STEPS},
    ]
}

#: The value of each colour role the deck and its picture paint, in canonical form.
COLOURS = {
    role: {"components": components, "alpha": 1}
    for role, components in {
        "surface": [1, 1, 1],
        "background": [1, 1, 1],
        "accent": [0.25, 0.5, 0.75],
        "line": [0.5, 0.5, 0.5],
        "text-primary": [0, 0, 0],
        "text-secondary": [0.3, 0.3, 0.3],
    }.items()
}


def drawn_deck(content: dict[str, Any] | None = None, facts: Any = None) -> Any:
    return draw(content or DECK, use="foundations/deck", roles=DECK_ROLES, facts=facts)


def numbers(result: Any) -> dict[str, str]:
    """The number each page of a deck shows, by its page's trace id."""
    found = {}
    for page in result.scene.pages:
        number = result.scene.find(f"{page}/number")
        if number is not None:
            found[page] = number.properties["text"]
    return found


def lab(**components: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {f"lab/{name}": component for name, component in components.items()}


#: A text that shows its page's number.
PAGE_TEXT = {"text": {"fact": "page", "style": "type.body", "fill": "text-primary"}}


# --- the deck's slides ------------------------------------------------------------------------


def test_each_slide_shows_its_place_among_the_pages_the_cover_counted_first() -> None:
    result = drawn_deck()

    assert result.findings == []
    assert numbers(result) == {
        "deck/slides[claim]": "2",
        "deck/slides[sources]": "3",
        "deck/slides[bare]": "4",
    }
    number = result.scene.find("deck/slides[claim]/number")
    assert number is not None
    assert number.sources["text"] == "fact:page"
    [[shown]] = number.properties["paragraphs"]
    assert (shown["style"], shown["fill"]) == ("type.body", "text-secondary")
    assert result.facts["page"] == [f"{page}/number" for page in numbers(result)]


def test_the_cover_shows_no_number() -> None:
    result = drawn_deck()

    cover = result.scene.find("deck/slides[cover]")
    assert cover is not None
    assert result.scene.find("deck/slides[cover]/number") is None
    texts = [child.properties.get("text") for child in cover.children]
    assert "1" not in texts


def test_the_number_closes_the_foot_at_its_right_end_and_the_foot_stops_before_it() -> None:
    result = drawn_deck()
    margin = 2 * 32

    for page in ("claim", "sources", "bare"):
        x, y, width, height = frame(result, f"deck/slides[{page}]/number")
        assert round(x + width, 6) == 1280 - margin, page
        assert round(y + height, 6) == 720 - margin, page
    # The footer and the documents stand a large space short of the number.
    for page, part in (("claim", "footer"), ("sources", "documents")):
        x, _, width, _ = frame(result, f"deck/slides[{page}]/{part}")
        number_x = frame(result, f"deck/slides[{page}]/number")[0]
        assert round(x + width + 32, 2) == round(number_x, 2), page
    # On a slide with no foot of its own, the number is the foot: the picture's room ends a
    # large space above it.
    _, number_y, _, _ = frame(result, "deck/slides[bare]/number")
    _, visual_y, _, visual_height = frame(result, "deck/slides[bare]/visual")
    assert round(visual_y + visual_height + 32, 6) == round(number_y, 6)


def test_a_reordered_deck_shows_each_slides_new_place() -> None:
    cover, claim, sources, bare = DECK["slides"]

    result = drawn_deck({"slides": [cover, bare, claim, sources]})

    assert result.scene.pages == [
        "deck/slides[cover]",
        "deck/slides[bare]",
        "deck/slides[claim]",
        "deck/slides[sources]",
    ]
    assert numbers(result) == {
        "deck/slides[bare]": "2",
        "deck/slides[claim]": "3",
        "deck/slides[sources]": "4",
    }


def test_a_page_counts_whatever_draws_it() -> None:
    """A page drawn by the component it names counts, and shows no number where that
    component draws none."""
    cover, claim, _, _ = DECK["slides"]
    figure = {"id": "flow", "use": "foundations/figure", "body": {"use": "tests/steps"}}

    result = drawn_deck({"slides": [cover, figure, claim]})

    assert numbers(result) == {"deck/slides[claim]": "3"}


def test_the_number_takes_no_stand_in_and_no_fact_an_export_fills() -> None:
    stand_ins = drawn_deck()
    filled = drawn_deck(facts=layout.Facts("v3", "2026-12-02", "draft"))

    assert numbers(filled) == numbers(stand_ins)
    assert exports.shown_stand_ins([("en", stand_ins)]) == []


# --- where a text lies ---------------------------------------------------------------------------


def test_a_text_in_a_component_placed_inside_a_page_shows_that_pages_number() -> None:
    preferred = {"width": "=@space.4", "height": "=number.height"}
    stamp = block({"number": {**PAGE_TEXT}}, preferred=preferred)
    cover, claim, _, _ = DECK["slides"]
    stamped = {**claim, "id": "stamped", "visual": {"use": "lab/stamp"}}

    result = draw(
        {"slides": [cover, claim, stamped]},
        use="foundations/deck",
        roles=DECK_ROLES,
        components=lab(stamp=stamp),
    )

    shown = result.scene.find("deck/slides[stamped]/visual/number")
    assert shown is not None and shown.properties["text"] == "3"


def test_a_top_that_is_a_page_alone_is_page_one() -> None:
    result = draw(components=lab(top=top({"number": {**PAGE_TEXT}})))

    shown = result.scene.find("top/number")
    assert shown is not None and shown.properties["text"] == "1"
    assert result.findings == []


def test_the_pages_of_a_slot_count_in_order_and_a_text_on_no_page_is_not_drawn() -> None:
    page = top({"number": {**PAGE_TEXT}})
    deck = top(
        {
            "number": {**PAGE_TEXT},
            "slides": {"repeat": "slides", "draw": "lab/page", "width": "=:width", "column": {}},
        },
        fields={"slides": {"type": "array", "items": {"type": "object"}}},
        layouts={"slide": {"slots": {"slides": {"pages": True}}}},
    )
    content = {"slides": [{"id": "one"}, {"id": "two"}]}

    result = draw(content, components=lab(page=page, deck=deck), use="lab/deck")

    assert result.scene.pages == ["deck/slides[one]", "deck/slides[two]"]
    shown = [result.scene.find(f"{each}/number") for each in result.scene.pages]
    assert [each.properties["text"] for each in shown if each is not None] == ["1", "2"]
    assert result.scene.find("deck/number") is None


# --- the format, and the checks --------------------------------------------------------------


def test_fact_takes_page_and_names_it_among_its_words() -> None:
    assert "page" in layout.FACT_WORDS
    misnamed = {"number": {"text": {"fact": "pages", "style": "type.body"}}}
    result = draw(components=lab(top=top(misnamed)))

    [message] = [f.message for f in result.findings if f.code == "component-shape"]
    assert "`fact` takes version, date, language, state, page, and no `pages`" in message


def test_a_number_wider_than_its_text_overflows_at_its_component() -> None:
    narrow = top({"number": {**PAGE_TEXT, "width": "=@space.2 * 1.5"}})
    pages = top(
        {"slides": {"repeat": "slides", "draw": "lab/narrow", "width": "=:width", "column": {}}},
        fields={"slides": {"type": "array", "items": {"type": "object"}}},
        layouts={"slide": {"slots": {"slides": {"pages": True}}}},
    )
    content = {"slides": [{"id": f"p{place}"} for place in range(1, 11)]}

    result = draw(content, components=lab(narrow=narrow, deck=pages), use="lab/deck")

    # One digit fits a width of 12 px; the tenth page's two do not.
    overflows = [f for f in result.findings if f.code == "text-overflow"]
    assert [(f.where, f.library) for f in overflows] == [("deck/slides[p10]/number", "lab@1.0.0")]
    assert "fact:page in `lab/narrow`" in overflows[0].message
    assert codes(result) == ["text-overflow"]


# --- the renderers ---------------------------------------------------------------------------


def test_the_svg_html_and_pdf_renderers_draw_each_slides_number() -> None:
    scene = drawn_deck().scene.to_dict()

    drawn_svg = svg.render(
        scene, key="default", colours=COLOURS, font_file=lambda _: FONT, pictures={}
    )
    drawn_html = html.render(
        scenes={"default": scene},
        form="html",
        keys={"default": {}},
        colours={"default": COLOURS},
        font_file=lambda _: FONT,
        pictures={"default": {}},
    )
    drawn_pdf = pdf.render(
        scene, key="default", colours=COLOURS, font_file=lambda _: FONT, pictures={}
    )

    for drawn in (drawn_svg, drawn_html, drawn_pdf):
        assert drawn.losses == []
    # SVG: each slide's page holds its number as a text of its own, the cover none.
    shown = {
        page.id: re.findall(r'data-id="[^"]*/number"[^>]*><tspan[^>]*>(\d+)</tspan>', page.svg)
        for page in drawn_svg.pages
    }
    assert shown == {
        "deck/slides[cover]": [],
        "deck/slides[claim]": ["2"],
        "deck/slides[sources]": ["3"],
        "deck/slides[bare]": ["4"],
    }
    # HTML: the page file holds every page, and with them each slide's number.
    document = drawn_html.document.decode("utf-8")
    shown_text = r'data-text="([^"]*/number)".*?<span data-span="[^>]*>(\d+)</span>'
    texts = re.findall(shown_text, document)
    assert texts == [
        ("deck/slides[claim]/number", "2"),
        ("deck/slides[sources]/number", "3"),
        ("deck/slides[bare]/number", "4"),
    ]
    # PDF: each page's text, read back through its font, a line to each baseline. The
    # number shares the baseline of the foot's last line, and is drawn before it, so that
    # line starts with it; the cover's ends with its link.
    file = read_pdf(drawn_pdf.document)
    assert [file.lines(page)[-1] for page in file.pages()] == [
        "example.org",
        "2Where it holds.",
        "3a.md",
        "4",
    ]
