"""What a finding's message tells its reader to write instead, where Biome's words or a
pattern's cannot say it: they know neither the project's files nor what the line sets."""

from __future__ import annotations

import re

from _lib import answer
from _lib.lint import Diagnostic
from _lib.source import Source
from _lib.table import COLOURS, NAME, Table

_SETS = re.compile(
    r"(?P<on>.+?)[!?]?\s*(?:\.\s*|\[\s*[\"'`])(?P<name>innerHTML|outerHTML|srcdoc)"
    r"[\"'`\s\]]*(?:[+?|&]*=)(?!=)",
    re.DOTALL,
)
_MARKUP = re.compile(r"\b(?:innerHTML|outerHTML)\b")
_HANDLER = re.compile(r"\bon(?P<event>[a-z]+)\b", re.IGNORECASE)


_DANGER = "could run a script a value carries"
_MARKUP_CALL = f"It writes markup, which {_DANGER}: write `textContent`, or build the elements"


def message(found: Diagnostic, source: Source, table: Table) -> str:
    """The message of `found`, in `source`, a file of the project whose table is `table`."""
    if found.category in answer.COLOURS:
        return _colour(table)
    if found.category == answer.PAGE_WRITES and found.line is not None:
        return _page_write(source.code((found.line, found.column), found.until))
    if found.category == answer.MARKUP_CALLS:
        return f"{found.message} {_MARKUP_CALL}"
    return found.message


def _colour(table: Table) -> str:
    refused = "a colour is written in place, where a restyling would miss it: "
    if table.colours:
        files = " or ".join(table.colours)
        return f"{refused}use a named value of {files}, as `var(--<name>)`, or name this one there"
    named = f'"{NAME}": {{"{COLOURS}": ["src/tokens.css"]}}'
    return (
        f"{refused}use a named style value, as `var(--failed)`, and name the file that holds "
        f"the project's colours by its path in {table.path}, as `{named}`"
    )


def _page_write(code: str) -> str:
    """What to write in place of `code`, a write that could run a script."""
    sets = _SETS.match(code)
    if sets is not None:
        target, name = sets["on"], sets["name"]
        what = f"`{target}.{name}` is set to more than a written string, which {_DANGER}"
        if name == "innerHTML":
            return f"{what}: write `{target}.textContent`, or build the elements"
        return f"{what}: build the elements, and put text in with `textContent`"
    if _MARKUP.search(code):
        what = f"markup is set from an object, which {_DANGER}"
        return f"{what}: write `textContent`, or build the elements"
    if "javascript:" in code.lower():
        return "a `javascript:` address runs a script: give a page's, or listen for the click"
    if "srcdoc" in code.lower():
        return f"`srcdoc` is set, which {_DANGER}: give the frame an address, or build the elements"
    handler = _HANDLER.search(code)
    event = handler["event"].lower() if handler is not None else "click"
    what = f"a handler is set as a value, which {_DANGER}"
    return f'{what}: write `addEventListener("{event}", ...)`'
