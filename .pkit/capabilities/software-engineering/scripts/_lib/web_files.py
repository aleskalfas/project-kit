"""Which files are a web page's: a page, a style, or a script that runs in a browser.

A page and a style are told by the file's name, a template's among them, such as
`show.html.j2`. A script's name does not say where it runs, so a script is a browser's
where its code uses `document` or `window`. No scope is worked out, so a server's script
with a variable of that name is told too: a warning too many can be seen to be wrong, and a
missing one cannot. A page that a program writes, and a browser script that uses neither
word, or only as a part of something else, such as `top.document`, are not told.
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

#: Looked for in the whole text, so nothing taken for a string or a comment by mistake, such
#: as the rest of a line after a quote in a regular expression, can hide it.
_USES_A_MEMBER = re.compile(r"\b(?:document|window)\s*\??\.[A-Za-z_$]")

#: Where either word is no use of the browser's: a comment, a quoted string, an object's key.
_NO_USE = re.compile(
    r"""//[^\n]* | /\*.*?\*/ | "(?:\\.|[^"\\\n])*" | '(?:\\.|[^'\\\n])*'
    | [{,;]\s*(?:document|window)\??\s*:""",
    re.DOTALL | re.VERBOSE,
)
_USES_THE_NAME = re.compile(
    r"(?:(?<![\w$.])|(?<=\bself\.)|(?<=\bglobalThis\.))(?:document|window)(?![\w$])"
)


def told(path: str, read: Callable[[], str | None]) -> str | None:
    """What the file at `path` is of a web page, or None where it is none of the three.
    `read` gives the file's text, and is called for a script alone."""
    suffixes = [suffix.lower() for suffix in PurePosixPath(path).suffixes]
    if suffixes and suffixes[-1] in _TEMPLATES:
        suffixes.pop()
    if not suffixes:
        return None
    if suffixes[-1] in _SCRIPTS:
        return BROWSER_SCRIPT if _uses_the_browser(read() or "") else None
    return _BY_NAME.get(suffixes[-1])


def _uses_the_browser(script: str) -> bool:
    if _USES_A_MEMBER.search(script):
        return True
    return _USES_THE_NAME.search(_NO_USE.sub(" ", script)) is not None
