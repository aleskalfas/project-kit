"""product-development's reading of the pictures a page shows, from its markup alone
(`_lib/page_pictures.py`, DEC-010 point 3): the addresses of each, the largest first, the words that
stand with it, and which of them fit a caption or an address."""

from __future__ import annotations

from typing import Any

import pytest

from tests.product_development_library import load_named

page_pictures, web_address = load_named("page_pictures", "web_address")

PAGE = "https://cafe.example/machines/old.html"


def read(markup: str | bytes, kind: str = "text/html; charset=utf-8", page: str = PAGE) -> Any:
    body = markup.encode() if isinstance(markup, str) else markup
    return page_pictures.read(body, kind, page)


def only(markup: str) -> Any:
    """The one picture `markup` shows."""
    pictures = read(markup).pictures
    assert len(pictures) == 1
    return pictures[0]


def addresses(markup: str) -> list[str]:
    """The addresses of the one picture `markup` shows, short of the folder its page lies in."""
    return [each.removeprefix("https://cafe.example/machines/") for each in only(markup).addresses]


# --- its addresses ----------------------------------------------------------------------------


def test_the_sizes_a_page_offers_are_given_the_largest_first() -> None:
    sizes = "bar-300.jpg 300w,\n bar-1200.jpg 1200w, bar-800.jpg 800w"
    given = addresses(f'<img src="bar.jpg" srcset="{sizes}">')
    assert given == ["bar-1200.jpg", "bar-800.jpg", "bar-300.jpg", "bar.jpg"]


def test_sizes_told_by_how_dense_they_are_are_ordered_too() -> None:
    assert addresses('<img src="bar.jpg" srcset="bar-2.jpg 2x, bar-3.jpg 3x, bar-1.jpg">') == [
        *("bar-3.jpg", "bar-2.jpg", "bar-1.jpg", "bar.jpg")
    ]


def test_an_address_that_holds_a_comma_is_read_whole() -> None:
    assert addresses('<img srcset="w_300,c_fit/bar.jpg 300w,w_900,c_fit/bar.jpg 900w">') == [
        *("w_900,c_fit/bar.jpg", "w_300,c_fit/bar.jpg")
    ]


def test_a_picture_file_it_links_to_comes_before_what_the_page_shows() -> None:
    assert addresses('<a href="full/bar.jpg?dl=1"><img src="bar.jpg"></a>') == [
        *("full/bar.jpg?dl=1", "bar.jpg")
    ]
    assert addresses('<a href="story.html"><img src="bar.jpg"></a>') == ["bar.jpg"]


def test_the_sources_of_a_picture_are_its_own_and_a_kind_not_taken_comes_last() -> None:
    markup = (
        '<picture><source srcset="bar.avif 2000w"><source srcset="bar-900.webp 900w">'
        '<img src="bar.jpg"></picture>'
    )
    assert addresses(markup) == ["bar-900.webp", "bar.jpg", "bar.avif"]


@pytest.mark.parametrize("late", ["data-src", "data-lazy-src", "data-original"])
def test_a_picture_loaded_late_leaves_out_what_stands_in_its_place(late: str) -> None:
    assert addresses(f'<img src="blank.gif" {late}="bar.jpg">') == ["bar.jpg"]


def test_a_picture_given_again_for_a_browser_without_scripts_is_one() -> None:
    markup = (
        '<p><img src="data:image/gif;base64,R0" data-src="bar.jpg">'
        '<noscript><img src="bar.jpg" alt="A bar"></noscript></p><p>The bar at night.</p>'
    )
    picture = only(markup)
    assert (picture.alternative, picture.beside) == ("A bar", "The bar at night.")


def test_addresses_are_completed_from_the_page_or_the_base_it_names() -> None:
    assert only('<img src="/bar.jpg">').addresses == ("https://cafe.example/bar.jpg",)
    assert only('<img src="//files.example/bar.jpg">').addresses == (
        "https://files.example/bar.jpg",
    )
    based = '<base href="https://files.example/old/"><img src="bar.jpg">'
    assert only(based).addresses == ("https://files.example/old/bar.jpg",)


@pytest.mark.parametrize(
    "markup",
    [
        '<img src="data:image/png;base64,iVBORw0KGgo=">',
        "<img alt='A bar'>",
        "<script>show('<img src=bar.jpg>')</script>",
        "<template><img src=bar.jpg></template>",
        "<!-- <img src=bar.jpg> -->",
        '<a href="bar.jpg">The bar</a>',
        '<img src="https://[">',
    ],
)
def test_what_the_page_does_not_show_is_no_picture_of_it(markup: str) -> None:
    assert read(markup).pictures == ()


# --- its words --------------------------------------------------------------------------------


def test_a_pictures_words_are_told_apart() -> None:
    picture = only(
        '<figure><img src="lever.jpg" alt="A long\n lever" title="Lever">'
        "<figcaption>The lever of a <b>1956</b>&nbsp;machine.</figcaption></figure>"
    )
    assert picture.alternative == "A long lever"
    assert picture.title == "Lever"
    assert picture.caption == picture.words == "The lever of a 1956 machine."


def test_what_a_page_calls_a_caption_is_one_for_the_picture_it_holds_alone() -> None:
    markup = (
        '<div class="with-captions"><div class="wp-caption"><img src="a.jpg">'
        '<p class="wp-caption-text">The lever</p></div><img src="b.jpg"></div>'
    )
    assert [each.caption for each in read(markup).pictures] == ["The lever", ""]


def test_the_words_beside_a_picture_are_those_that_stand_with_it_alone() -> None:
    markup = (
        "<table><tr><td><img src=a.jpg><br>The lever</td><td><img src=b.jpg><br>The gauge</td>"
        "</tr></table><p>Of both, more another day.</p>"
    )
    assert [each.beside for each in read(markup).pictures] == ["The lever", "The gauge"]


def test_words_that_may_be_anothers_are_given_to_neither() -> None:
    markup = "<div><img src=a.jpg><img src=b.jpg><p>The lever</p><p>The gauge</p></div>"
    assert [each.beside for each in read(markup).pictures] == ["", ""]


def test_a_picture_in_a_long_text_has_the_words_that_follow_it() -> None:
    before, after = "Before it. " * 100, "And after it. " * 100
    picture = only(f"<p>{before}</p><p><img src=a.jpg></p><p>The lever. {after}</p>")
    assert picture.beside.startswith("The lever. And after it.")
    assert len(picture.beside) <= page_pictures.LONGEST


def test_the_pages_title_is_read_and_a_drawings_is_not() -> None:
    page = read("<svg><title>A star</title></svg><title>Old \n machines &amp; bars</title>")
    assert page.title == "Old machines & bars"


@pytest.mark.parametrize(
    ("body", "kind"),
    [
        ("Café".encode(), "text/html"),
        ("Café".encode("cp1252"), "text/html; charset=ISO-8859-1"),
        ('<meta charset="windows-1252">Café'.encode("cp1252"), "text/html"),
        ("﻿Café".encode("utf-16-le"), "text/html"),
        ("Café".encode(), "text/html; charset=punycode"),
        ("Café".encode(), "text/html; charset=no-such-one"),
    ],
)
def test_a_page_is_read_as_it_is_written(body: bytes, kind: str) -> None:
    image = "<img src=a.jpg>"
    encoded = image.encode("utf-16-le") if body.startswith(b"\xff\xfe") else image.encode()
    assert [each.beside for each in read(body + encoded, kind).pictures] == ["Café"]


# --- what is no page --------------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["application/pdf", "image/jpeg", "text/plain"])
def test_a_file_that_is_no_page_is_not_read_as_one(kind: str) -> None:
    with pytest.raises(page_pictures.NoPage):
        read(b"%PDF-1.7", kind)


def test_a_page_of_more_tags_than_are_read_is_refused() -> None:
    with pytest.raises(page_pictures.NoPage):
        read("<" * (page_pictures.MOST_TAGS + 1))


def test_more_pictures_than_are_read_are_told(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(page_pictures, "MOST", 2)
    page = read("".join(f"<img src={each}.jpg>" for each in range(3)))
    assert (len(page.pictures), page.more) == (2, True)


# --- which one is asked for -------------------------------------------------------------------

BOTH = (
    "<figure><img src=a.jpg><figcaption>The brewing lever of a 1956 machine</figcaption></figure>"
    "<figure><img src=b.jpg alt='The gauge above the lever'></figure>"
)


@pytest.mark.parametrize(
    ("caption", "fitting"),
    [
        ("The brewing lever of a 1956 machine", ["a.jpg"]),
        ("the BREWING lever, of a 1956 machine.", ["a.jpg"]),
        ("The brewing lever of a 1956 machine. Photograph: A. Baker", ["a.jpg"]),
        ("gauge above", ["b.jpg"]),
        ("lever", ["a.jpg", "b.jpg"]),
        ("The steam tap", []),
        ("brewing gauge", []),
        ("...", []),
    ],
)
def test_a_caption_fits_the_pictures_whose_words_hold_it(caption: str, fitting: list[str]) -> None:
    found = read(BOTH).captioned(caption)
    assert [each.addresses[0].rpartition("/")[2] for each in found] == fitting


def test_a_few_words_of_a_picture_make_it_fit_no_longer_caption() -> None:
    assert read("<img src=a.jpg alt=Lever>").captioned("The lever above the gauge") == ()


@pytest.mark.parametrize(
    "address",
    [
        "https://cafe.example/machines/a.jpg",
        "http://cafe.example/machines/a.jpg#top",
        "a.jpg",
        "/machines/a.jpg",
    ],
)
def test_an_address_fits_the_picture_that_has_it(address: str) -> None:
    found = [each.addresses for each in read(BOTH).addressed(address)]
    assert found == [("https://cafe.example/machines/a.jpg",)]


def test_an_address_that_may_not_be_asked_is_refused() -> None:
    with pytest.raises(web_address.Unfit):
        read(BOTH).addressed("file:///etc/hosts")
