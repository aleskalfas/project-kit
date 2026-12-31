"""The text encoding a page declares. Every page of the capability's is written as UTF-8. A browser
that is told nothing guesses, sometimes from the page's first letters alone, and then shows a dash
or a letter with an accent as two or three wrong ones. So a page declares UTF-8 at its head's
start."""

from __future__ import annotations

import re
from collections.abc import Iterator

from _lib.common import markup
from _lib.common.markup import Tag

#: How a page declares it.
TAG = '<meta charset="utf-8">'

#: What a page may call it.
_NAMES = frozenset(("utf-8", "utf8"))

#: The encoding an older declaration names, `<meta http-equiv="Content-Type" content="...">`.
_IN_CONTENT = re.compile(r"charset\s*=\s*[\"']?\s*([^\s\"';]+)", re.IGNORECASE)


def is_declared(page: markup.Page) -> bool:
    """Whether the head of `page` declares UTF-8. Elsewhere a browser may not look for it."""
    return any(
        name.lower() in _NAMES and tag.holder is not None and tag.holder.name == "head"
        for tag, name in _declared(page)
    )


def others(page: markup.Page) -> list[tuple[Tag, str]]:
    """Each tag of `page` that declares another encoding, with the name it gives."""
    return [(tag, name) for tag, name in _declared(page) if name.lower() not in _NAMES]


def _declared(page: markup.Page) -> Iterator[tuple[Tag, str]]:
    for tag in page.root.all():
        if tag.name != "meta" or tag.foreign:
            continue
        name = (tag.get("charset") or "").strip()
        if not name and (tag.get("http-equiv") or "").strip().lower() == "content-type":
            found = _IN_CONTENT.search(tag.get("content") or "")
            name = found[1] if found is not None else ""
        if name:
            yield tag, name
