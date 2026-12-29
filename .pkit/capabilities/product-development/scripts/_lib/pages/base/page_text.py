"""Words that a page, a file or an agent wrote, as a page built for the person shows them: always as
text, and leading only to an address of the web; and the bytes of a picture, as an address that
loads nothing."""

from __future__ import annotations

import base64
from html import escape
from urllib.parse import urlsplit

from _lib.common.plain_text import capital, one_line


def text(value: object) -> str:
    """`value` as text of the page, on one line."""
    return escape(one_line(str(value if value is not None else "")))


def line(value: object) -> str:
    """`value` as `text` gives it, opening with a capital letter, for a line of its own."""
    return escape(capital(one_line(str(value if value is not None else ""))))


def picture_address(kind: str, image: bytes) -> str:
    """The bytes `image` of a picture of the kind `kind`, as an address that loads nothing."""
    return f"data:image/{kind};base64,{base64.b64encode(image).decode('ascii')}"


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
