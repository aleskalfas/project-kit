"""The browsers product-development's pages support, as its README names them (#4236): what one of
them lacks is checked for where it is used, and no page asks for a browser's name."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from tests.product_development_library import LIB, load_named
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_sketch_page import REFERENCE, put_together
from tests.test_product_development_sketch_page_sizes import BUTTON, COMPUTER, Shown

(browser,) = load_named("browser")

#: What a script could tell a browser's name by.
BY_NAME = re.compile(
    r"\b(?:userAgent\w*|appName|appVersion|appCodeName|navigator\.(?:vendor|platform))\b"
)

#: Leaves a page without `checkVisibility`, as Safari is before 17.4.
LACKS = "delete Element.prototype.checkVisibility;"

#: The parts a sketch's outline lists.
ROWS = "() => [...document.querySelectorAll('.sketch-outline-row b')].map(e => e.textContent)"


def test_no_script_a_page_holds_asks_for_the_browsers_name() -> None:
    scripts = {file.name: file.read_text(encoding="utf-8") for file in LIB.rglob("*.js")}
    assert {"page.js", "relay.js", "7-explorer.js"} <= scripts.keys()
    assert {
        name: BY_NAME.findall(text) for name, text in scripts.items() if BY_NAME.search(text)
    } == {}


def test_a_sketchs_outline_names_each_part_where_the_browser_cannot_say_what_is_seen(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with shared_browser_in(tmp_path, browser) as started:
        assert outlined(started)[0] == "function"
        lacking = ("Page.addScriptToEvaluateOnNewDocument", {"source": LACKS})
        monkeypatch.setattr(browser, "HOLDS", (*browser.HOLDS, lacking))
        kind, names, rows, messages = outlined(started)
    assert kind == "undefined"
    assert rows and sorted(names) == sorted(rows)
    assert messages == []


def outlined(started: Any) -> tuple[str, list[str], list[str], list[Any]]:
    """The reference sketch as the save writes it, its outline shown: what `checkVisibility` is to
    the page's own scripts, the parts named on the drawing, those in the list, and what the page
    wrote to its console."""
    asks = "return typeof Element.prototype.checkVisibility;"
    page = started.open(put_together(REFERENCE, {}, asks))
    shown = Shown(page, COMPUTER)
    shown.press(BUTTON)
    kind = shown.ask("() => JSON.parse(document.querySelector('#seen').textContent)")
    return kind, shown.look()["names"], shown.ask(ROWS), page.messages
