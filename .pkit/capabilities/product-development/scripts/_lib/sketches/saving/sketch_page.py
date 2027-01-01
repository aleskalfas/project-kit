"""A sketch's page as its save writes it, put together from the page a sketcher drew (DEC-007 points
1, 2 and 8): the policy first in its head, before any script, which has the browser load nothing
from outside the page, connect nowhere, send nothing and submit no form; beside it, that the page's
text is UTF-8, where the sketcher did not say so; and, last in its body, the elements' words the
outline shows, then the style and the script the capability ships. The check and the save put a page
together here, so what is checked is what is saved. And a saved page taken apart again, which leaves
what its sketcher drew. A kept view's page is put under the same policy here, and taken from under
it (DEC-008 point 3)."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from _lib.common import ids, markup
from _lib.common.reading import as_list, as_mapping
from _lib.records import kinds
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.saving import page_encoding

STYLE = Path(__file__).with_name("page.css")
SCRIPT = Path(__file__).with_name("page.js")

#: What the browser holds the page to. A picture or a font may come as data within the page.
POLICY = (
    "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; "
    "font-src data:; form-action 'none'; base-uri 'none'"
)

#: Each policy a save has put in, so that a page saved under an earlier one still reads as saved.
#: One that changes joins them here, and none leaves.
POLICIES = (POLICY,)

#: The SHA-256 of each style and script a save has put in, as they stand in the page, told by what
#: they are so that no other script passes for them. A change to either joins them here, and none
#: leaves.
SHIPPED = ("f8edd3e87a19b6533269bf173d2c67ab61b6159f663919dc6d41c8c1a8aa5765",)

#: What marks the elements' words, and what the names of the shipped script's classes begin with.
WORDS = "data-outline-words"
SHIPPED_CLASSES = ("sketch-outline", "sketch-steps", "sketch-high")

#: How a save writes the elements' words, which hold no `<`.
_WORDS_OPEN = f'<script type="application/json" {WORDS}>'
_WORDS_CLOSE = "</script>\n"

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
    _begun(text)
    ends = markup.read(text).body_ends
    if ends is None or _ENDS.match(text, ends) is None:
        raise Unfit("it does not end with `</body>` and `</html>`, with nothing between")
    held = json.dumps(words, ensure_ascii=False).replace("<", "\\u003c")
    put = f"{_WORDS_OPEN}{held}{_WORDS_CLOSE}{shipped()}"
    return under_policy(f"{text[:ends]}{put}{text[ends:]}")


def under_policy(text: str) -> str:
    """The page `text` with the policy first in its head and, where the head does not declare that
    the text is UTF-8, that beside it. Raises Unfit where the page has no place for them."""
    at = _begun(text).end()
    declares = "" if page_encoding.is_declared(markup.read(text)) else page_encoding.TAG
    return f"{text[:at]}{_as_a_tag(POLICY)}{declares}{text[at:]}"


def from_under_policy(text: str) -> str:
    """The page `text` without the policy first in its head, and without what declares UTF-8 right
    beside it, whoever put that there, every line of it where it stood. Raises Unfit where no policy
    that a save has put in stands there."""
    begins = _BEGINS.match(text)
    drawn = text[begins.end() :] if begins is not None else ""
    policy = next((tag for tag in map(_as_a_tag, POLICIES) if drawn.startswith(tag)), None)
    if begins is None or policy is None:
        raise Unfit("it does not begin with the policy a save puts first in its head")
    return f"{begins[0]}\n{drawn.removeprefix(policy).removeprefix(page_encoding.TAG)}"


def _begun(text: str) -> re.Match[str]:
    """How the page `text` begins. Raises Unfit where that is not as a page must."""
    begins = _BEGINS.match(text)
    if begins is None:
        raise Unfit(
            "it does not begin with `<!DOCTYPE html>`, `<html>` and `<head>`, with nothing between"
        )
    return begins


def shipped() -> str:
    """The style and the script the capability ships, as a save puts them in."""
    return (
        f"<style>\n{STYLE.read_text(encoding='utf-8')}</style>\n"
        f"<script>\n{SCRIPT.read_text(encoding='utf-8')}</script>\n"
    )


def apart(text: str) -> str:
    """The saved page `text` without what its save put in, every line of it where it stood. Raises
    Unfit where what stands in the place of that is nothing a save has put in."""
    drawn, _, put = from_under_policy(text).rpartition(_WORDS_OPEN)
    _, _, after = put.partition(_WORDS_CLOSE)
    ends = _ENDS.search(after)
    if ends is None or digest(after[: ends.start()]) not in SHIPPED:
        raise Unfit("it does not end with the style and the script a save puts last in its body")
    return f"{drawn}{ends[0]}"


def drawn_alike(drawn: str, saved: str) -> bool:
    """Whether the saved page `saved` is what a save made of the page `drawn`, whatever words of the
    elements it put in."""
    try:
        return apart(put_together(drawn, {})) == apart(saved)
    except Unfit:
        return False


def digest(put: str) -> str:
    """How `SHIPPED` tells the style and the script `put`."""
    return hashlib.sha256(put.encode("utf-8")).hexdigest()


def _as_a_tag(policy: str) -> str:
    """`policy` as a save writes it, on a line of its own."""
    return f'\n<meta http-equiv="Content-Security-Policy" content="{policy}">'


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
