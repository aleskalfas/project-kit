"""Which files are a web page's: a page, a style, or a script that runs in a browser.

A page and a style are told by the file's name, a template's among them, such as
`show.html.j2`. A script's name does not say where it runs, so a script is a browser's
where its text uses the browser's `document` or `window`. A page that a program writes, and
a browser script that uses neither, are not told.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import PurePosixPath

PAGE, STYLE, BROWSER_SCRIPT = "page", "style", "browser script"

_BY_NAME = {
    **dict.fromkeys((".html", ".htm", ".xhtml"), PAGE),
    **dict.fromkeys((".vue", ".svelte", ".astro", ".jsx", ".tsx"), PAGE),
    **dict.fromkeys((".css", ".scss", ".sass", ".less"), STYLE),
}
_SCRIPTS = frozenset((".js", ".mjs", ".cjs", ".ts", ".mts", ".cts"))

#: What a template's name adds after the name of the file it writes.
_TEMPLATES = frozenset((".j2", ".jinja", ".jinja2", ".erb", ".tmpl"))

_USES_THE_BROWSER = re.compile(r"\b(?:document|window)\s*\??\.\s*[A-Za-z_$]")


def told(path: str, read: Callable[[], str | None]) -> str | None:
    """What the file at `path` is of a web page, or None where it is none of the three.
    `read` gives the file's text, and is called for a script alone."""
    suffixes = [suffix.lower() for suffix in PurePosixPath(path).suffixes]
    if suffixes and suffixes[-1] in _TEMPLATES:
        suffixes.pop()
    if not suffixes:
        return None
    if suffixes[-1] in _SCRIPTS:
        return BROWSER_SCRIPT if _USES_THE_BROWSER.search(read() or "") else None
    return _BY_NAME.get(suffixes[-1])
