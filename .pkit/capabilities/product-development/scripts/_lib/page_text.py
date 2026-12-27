"""Words that a page, a file or an agent wrote, as a page built for the person shows them: always as
text, and leading only to an address of the web."""

from __future__ import annotations

from html import escape
from urllib.parse import urlsplit

from _lib.plain_text import one_line


def text(value: object) -> str:
    """`value` as text of the page, on one line."""
    return escape(one_line(str(value if value is not None else "")))


def link(address: str, words: str) -> str:
    """`words`, leading to `address` with its site named, or `words` alone where it is no address
    of the web."""
    try:
        parts = urlsplit(address)
        site = parts.hostname if parts.scheme in ("https", "http") else None
    except ValueError:
        site = None
    if site is None:
        return text(words)
    return f'<a href="{escape(address)}" rel="noreferrer">{text(words)}</a> on {escape(site)}'
