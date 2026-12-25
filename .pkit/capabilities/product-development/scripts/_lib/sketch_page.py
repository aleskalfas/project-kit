"""A sketch's page as its save writes it, put together from the page a sketcher drew (DEC-007 points
1, 2 and 8): the policy first in its head, before any script, which has the browser load nothing
from outside the page, connect nowhere, send nothing and submit no form; and, last in its body, the
elements' words the outline shows, then the style and the script the capability ships. The check
and the save put a page together here, so what is checked is what is saved."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from _lib import ids, kinds, markup
from _lib import sketch_requests as requests
from _lib.reading import as_list, as_mapping

_SHIPPED = Path(__file__).resolve().parents[2] / "sketching"
STYLE = _SHIPPED / "page.css"
SCRIPT = _SHIPPED / "page.js"

#: What the browser holds the page to. A picture or a font may come as data within the page.
POLICY = (
    "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; "
    "font-src data:; form-action 'none'; base-uri 'none'"
)

#: What marks the elements' words, and what the names of the shipped script's classes begin with.
WORDS = "data-outline-words"
SHIPPED_CLASSES = ("sketch-outline", "sketch-steps", "sketch-high")

#: How a page must begin and end. Nothing but space stands before or between these tags, since what
#: does may close the head, or run, before the policy holds.
_BEGINS = re.compile(
    r"\s*<!doctype html>\s*<html(?:\s[^<>]*)?>\s*<head(?:\s[^<>]*)?>", re.IGNORECASE
)
_ENDS = re.compile(r"</body\s*>\s*</html\s*>\s*\Z", re.IGNORECASE)


class Unfit(Exception):
    """A page that cannot take what the save puts in, with why."""


def put_together(text: str, words: Mapping[str, Mapping[str, str]]) -> str:
    """The page `text` as the save writes it, with `words`, each element's by its number as the page
    writes it, such as `el-004`. Raises Unfit where it has no place for them."""
    begins = _BEGINS.match(text)
    if begins is None:
        raise Unfit(
            "it does not begin with `<!DOCTYPE html>`, `<html>` and `<head>`, with nothing between"
        )
    ends = markup.read(text).body_ends
    if ends is None or _ENDS.match(text, ends) is None:
        raise Unfit("it does not end with `</body>` and `</html>`, with nothing between")
    policy = f'<meta http-equiv="Content-Security-Policy" content="{POLICY}">'
    held = json.dumps(words, ensure_ascii=False).replace("<", "\\u003c")
    put = (
        f'<script type="application/json" {WORDS}>{held}</script>\n'
        f"<style>\n{STYLE.read_text(encoding='utf-8')}</style>\n"
        f"<script>\n{SCRIPT.read_text(encoding='utf-8')}</script>\n"
    )
    return f"{text[: begins.end()]}\n{policy}{text[begins.end() : ends]}{put}{text[ends:]}"


def outline_words(start: Mapping[str, Any]) -> dict[str, dict[str, str]]:
    """The words of each element that the start of a sketcher `start` brought, as they stood then,
    by its number as the page writes it (DEC-007 point 2)."""
    return {
        ids.drawn_number(element[requests.NUMBER]): {
            key: str(element[key]) for key in kinds.ELEMENT.fields if element.get(key)
        }
        for element in map(as_mapping, as_list(start.get(requests.BROUGHT)))
        if isinstance(element.get(requests.NUMBER), int)
    }
