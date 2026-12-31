"""What the first page of product-development's sketch explorer says of the pictures the product's
reports keep (DEC-010 point 10): how many there are, and the way to the page of them all where that
is built, or the command that builds it; that an explorer with no sketch says so first; and that one
of a product with no picture says nothing of pictures.

One test has the page's own command build it, and follows the link to it. The others lay a file down
in its place, since only that it lies there matters to them. Each page is read in a real browser,
where `test_product_development_browser` has one."""

from __future__ import annotations

import posixpath
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests import test_product_development_explore as cart
from tests.in_process import route_pkit
from tests.product_development_field_place import with_a_report
from tests.product_development_pages import WINDOWS, amiss
from tests.product_development_site import imaging_library
from tests.product_development_viewer import PRODUCT, REPORT, Viewer
from tests.product_development_world import DECIDED, World, ok
from tests.test_product_development_all_pictures import report_like
from tests.test_product_development_browser import shared_browser_in

__all__ = ["imaging_library"]

FOLDER = ".agent-workspace/product-development"
COMMAND = "pkit product research show-pictures --product {}"

#: What the first page says of the product, above all that has a heading of its own.
SAID_FIRST = "() => document.querySelector('.explorer-heading').innerText"
WORDS = "() => document.querySelector('main').innerText"
#: Where each link of the first page that leads out of the explorer goes.
LEAD_OUT = """() => [...document.querySelectorAll("main a:not([href^='#'])")]
  .map(each => each.getAttribute('href'))"""


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module, since its start is slow."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as started:
        yield started


@pytest.fixture
def bare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    return World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))


@pytest.fixture
def cafe(bare: World) -> World:
    """A café with two pictures in its report, and no sketch."""
    with_a_report(bare)
    return bare


def explorer(here: World, product: str = PRODUCT) -> str:
    """The explorer of `product`, as the command builds it."""
    ok(here, "explore", product, "--no-open")
    return (here.root / f"{FOLDER}/explorer/{product}.html").read_text(encoding="utf-8")


def with_the_page_of_all(here: World, product: str = PRODUCT) -> str:
    """Lay down the page of all the pictures of `product`; its path relative to the project."""
    rel = f"{FOLDER}/all-pictures/{product}.html"
    (here.root / rel).parent.mkdir(parents=True, exist_ok=True)
    (here.root / rel).write_text("<!DOCTYPE html><title>All pictures</title>", encoding="utf-8")
    return rel


def remove(here: World, *codes: str) -> None:
    named = [word for code in codes for word in ("--picture", code)]
    ok(here, "research_remove_pictures", REPORT, *named, DECIDED)


def test_an_explorer_with_no_sketch_says_so_first_and_then_where_the_pictures_are(
    cafe: World, shared: Any
) -> None:
    page = shared.open(explorer(cafe))
    assert "no sketch" in page.ask(SAID_FIRST)
    words = page.ask(WORDS)
    assert "2 pictures" in words and COMMAND.format(PRODUCT) in words
    assert page.ask(LEAD_OUT) == [] and page.messages == []


@pytest.mark.process("the page's copies are made by the library's one process, whole path held")
@pytest.mark.usefixtures("imaging_library")
def test_it_leads_to_the_page_of_all_pictures_that_the_command_built(
    cafe: World, shared: Any
) -> None:
    ok(cafe, "research_show_pictures", "--product", PRODUCT, "--no-open")
    text = explorer(cafe)
    page = shared.open(text)
    [address] = page.ask(LEAD_OUT)
    assert str(cafe.root) not in text  # A page sent on tells nobody where the project lies.
    words = page.ask(WORDS)
    assert "on the computer" in words and "On a phone" in words and COMMAND[:20] not in words
    built = cafe.root / posixpath.normpath(f"{FOLDER}/explorer/{address}")
    led_to = shared.open(built.read_text(encoding="utf-8"))
    assert led_to.ask("() => document.title") == f"All pictures: {PRODUCT}"


def test_the_pictures_are_told_beside_the_sketches_too_each_products_own(
    bare: World, shared: Any
) -> None:
    cart.with_a_street_sketched(bare)
    with_a_report(bare)
    report_like(bare, f"{cart.CART}--ex-001-street-carts--01-hatches", "How did the hatch open?")
    remove(bare, "pic-001")
    page = shared.open(explorer(bare, cart.CART))
    words = page.ask(WORDS)
    assert "2 pictures" in words and COMMAND.format(cart.CART) in words
    assert "no sketch" not in page.ask(SAID_FIRST)
    assert page.ask("() => document.querySelectorAll('main .explorer-card').length") == 1
    of_the_cafe = shared.open(explorer(bare)).ask(WORDS)
    assert "1 picture." in of_the_cafe


def test_a_product_with_no_picture_or_with_each_removed_says_nothing_of_them(
    cafe: World, shared: Any
) -> None:
    ok(cafe, "new_product", "tea-house")
    remove(cafe, "pic-001", "pic-002")
    for product in ("tea-house", PRODUCT):
        with_the_page_of_all(cafe, product)
        page = shared.open(explorer(cafe, product))
        assert "no sketch" in page.ask(SAID_FIRST)
        assert "picture" not in page.ask(WORDS).lower() and page.ask(LEAD_OUT) == []


@pytest.mark.parametrize("built", [True, False], ids=["with-the-page", "with-the-command"])
@pytest.mark.parametrize("window", WINDOWS.values(), ids=WINDOWS)
def test_the_way_to_the_pictures_works_on_a_phone_and_a_computer(
    cafe: World, shared: Any, window: Any, built: bool
) -> None:
    if built:
        with_the_page_of_all(cafe)
    text = explorer(cafe)
    page = shared.open(text)
    assert page.ask(LEAD_OUT) if built else COMMAND.format(PRODUCT) in page.ask(WORDS)
    assert amiss(shared, text, window) == []
