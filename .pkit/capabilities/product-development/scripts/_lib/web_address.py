"""An address on the web, read from what a page, an agent or a site wrote: which ones may be asked
at all (DEC-010 point 3), and one spelling for each, so two that name one thing compare alike. It
asks nothing of the network."""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import quote, urljoin, urlsplit

#: The one port asked.
PORT = 443

#: Signs an address keeps as they are. Any other is written as its bytes, each `%` and two digits.
_KEPT = "%/:?@!$&'()*+,;=~-._"

_HOST = re.compile(r"[a-z0-9._:-]+")


class Unfit(ValueError):
    """An address that may not be asked, and why."""


@dataclass(frozen=True)
class WebAddress:
    """The site's name, in lower case, and what is asked of it, its path and query."""

    host: str
    target: str

    def __str__(self) -> str:
        host = f"[{self.host}]" if ":" in self.host else self.host
        return f"https://{host}{self.target}"


def read(text: str, base: str = "") -> WebAddress:
    """The address `text` gives, completed from `base` where it is written short, an `http` one as
    `https`, without what follows a `#`. Raises Unfit for one that is not `https` on its usual port,
    or that carries a name or a password."""
    try:
        parts = urlsplit(urljoin(base, text.strip()))
        port, named = parts.port, parts.hostname
        host = (named or "").encode("idna").decode("ascii")
    except ValueError as exc:
        raise Unfit("it is no address of a page or a file on the web") from exc
    if parts.scheme not in ("https", "http"):
        raise Unfit("it is not an `https` address")
    if "@" in parts.netloc:
        raise Unfit("it carries a name or a password")
    if port not in (None, PORT if parts.scheme == "https" else 80):
        raise Unfit("it names a port of its own")
    if not _HOST.fullmatch(host):
        raise Unfit("it names no site")
    target = quote(parts.path or "/", safe=_KEPT)
    if parts.query:
        target += "?" + quote(parts.query, safe=_KEPT)
    return WebAddress(host, target)
