"""On how many sites something stands that passages say (product-development DEC-017 point 5): one
site's pages count as one, whatever their subdomain or the archive they were read in, and so do
passages that largely share their words; and of several models, the fewest counts."""

from __future__ import annotations

from typing import Any

import pytest

from tests import product_development_world as pd

SITES = pd.LIB["fact_sites"]

CARD = "He slid a playing card between the rim and the brake until it just slipped through."


def backing(address: str, words: str = "", *models: str) -> Any:
    """A passage read at `address`, whose words, where none are given, are its own alone."""
    return SITES.Backing(address, words or f"Only {address} says so", frozenset(models))


@pytest.mark.parametrize(
    ("address", "site"),
    [
        ("https://example.org/wheels", "example.org"),
        ("https://www.Example.org:443/wheels?p=2", "example.org"),
        ("http://forum.bikes.example.org/t/1", "example.org"),
        ("https://shop.example.co.uk/", "example.co.uk"),
        ("https://www.com.de/lamps", "com.de"),
        ("https://web.archive.org/web/20190301120000/https://shop.example.org/a", "example.org"),
        ("https://web.archive.org/web/2019im_/http://example.org/a.png", "example.org"),
        ("https://archive.ph/2019.03.01-120000/https://example.org/a", "example.org"),
        ("https://archive.ph/Ab1cD", "archive.ph"),
        ("https://192.0.2.7/lamp", "192.0.2.7"),
        ("Talk with the miller's widow", "talk with the miller's widow"),
        ("https://[broken", "https://[broken"),
    ],
)
def test_a_site_is_a_domain_without_its_subdomains_and_the_one_an_archive_holds(
    address: str, site: str
) -> None:
    assert SITES.site_of(address) == site


@pytest.mark.parametrize(
    ("said_by", "sites"),
    [
        ([], 0),
        ([backing("https://a.example/1")], 1),
        ([backing("https://a.example/1"), backing("https://en.a.example/2")], 1),
        ([backing("https://a.example/1"), backing("https://b.example/1")], 2),
        # The same words on two sites, whole, with a few changed, or as a part of more.
        ([backing("https://a.example", CARD), backing("https://b.example", CARD.upper())], 1),
        (
            [
                backing("https://a.example", CARD),
                backing("https://b.example", CARD.replace("He slid", "My father slid")),
            ],
            1,
        ),
        (
            [
                backing("https://a.example", CARD),
                backing("https://b.example", f"The wheel stood in a vice. {CARD} Then he stopped."),
            ],
            1,
        ),
        # Half of it alike is not largely alike.
        (
            [
                backing("https://a.example", CARD),
                backing(
                    "https://b.example",
                    "He slid a playing card between the rim and a wooden block that he had cut.",
                ),
            ],
            2,
        ),
        # Scripts that put no space between words are compared by their characters.
        (
            [
                backing("https://a.example", "童子在村庄里跳舞"),
                backing("https://b.example", "童子在村庄里唱歌"),
            ],
            2,
        ),
        # One that is one with two others makes those one.
        (
            [
                backing("https://a.example/1"),
                backing("https://b.example", CARD),
                backing("https://a.example/2", CARD),
            ],
            1,
        ),
    ],
)
def test_passages_of_one_site_or_of_nearly_the_same_words_count_as_one(
    said_by: list[Any], sites: int
) -> None:
    assert SITES.counted(said_by) == sites
    assert SITES.counted(reversed(said_by)) == sites


def test_of_several_models_the_fewest_sites_count() -> None:
    said_by = [
        backing("https://a.example", "", "road", "track"),
        backing("https://b.example", "", "road"),
        backing("https://c.example"),
    ]
    assert SITES.counted(said_by) == 3
    assert SITES.counted(said_by, ["road"]) == 2
    assert SITES.counted(said_by, ["road", "track"]) == 1
    assert SITES.counted(said_by, ["road", "track", "folding"]) == 0
