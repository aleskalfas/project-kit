"""Which files are a web page's: a page, a style, or a script that runs in a browser.

A page and a style are told by the file's name, a template's among them, such as
`show.html.j2`. A script's name does not say where it runs, so a script is a browser's
where its text uses `document` or `window`. The text is searched as it stands: taking out
what looks like a comment or a string would take code with it wherever the look was wrong.
So a server's script with a variable of that name is told too, and so is a comment that
sets the word as code would, such as `// uses document, window`: a warning too many can be
seen to be wrong, and a missing one cannot. A page that a program writes is not told, nor a
browser script that uses neither word, or only as a part of something else, such as
`top.document`, or only where it reads as prose or as an object's key.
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

# Both patterns read whatever text a change adds, so each stays linear on any input: neither
# looks ahead for an end that may never come.

#: A member of either word, on its line or the next: `document.body`, `window['shop']`.
_USES_A_MEMBER = re.compile(
    r"""\b(?:document|window)
    (?: \s*\??\.(?:[ \t\r]*\n\s*)?[A-Za-z_$] | (?:\?\.)?\[ )""",
    re.VERBOSE,
)

#: Either word alone, as in `$(document)`, unless what stands right beside it says that it is
#: prose, part of a path or a longer name, a string or an object's key.
_USES_THE_NAME = re.compile(
    r"""
    (?:
        (?<![\w$.\#@*'"`\\-]) (?<![^*]/)     # joined to nothing: './document', 'window'
        (?<![\w*'"`-][ ]) (?<!//[ ])          # after no word, and opening no comment
      | (?<=\btypeof[ ]) | (?<=\bin[ ]) | (?<=\breturn[ ])
      | (?<=\bcase[ ]) | (?<=\bdefault[ ]) | (?<=\byield[ ])
      | (?<=\.\.\.) | (?<=\bself\.) | (?<=\bglobalThis\.)
    )
    (?! (?: (?<=[{,(;\s]) (?<![^{,(;\s][ ]) ) (?:document|window)\??: )     # an object's key
    (?:document|window) (?![\w$])
    (?! [ ] (?!(?:as|in|instanceof|satisfies)\b) \w )                       # before no word
    """,
    re.VERBOSE,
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
    return any(use.search(script) for use in (_USES_A_MEMBER, _USES_THE_NAME))
