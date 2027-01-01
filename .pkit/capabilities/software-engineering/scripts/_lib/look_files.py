"""The files a page is handed from, under an invented address
([software-engineering:DEC-022-page-looked-at-in-browser] point 1).

The browser is handed only what lies in one folder: the page's own, or a wider project folder
the caller names. Each file there answers at the invented address `ORIGIN`, followed by its
path in the folder, so a page's scripts in parts and the files it reads load as they would
from a server. Nothing else is served:

- **A path that leads out of the folder,** through a link or otherwise, is refused and named,
  even where the file it leads to exists.
- **A file the folder lacks** answers as missing, and is named, save the icon a browser asks
  for on its own, `/favicon.ico`, where the page names no icon there.
- **An address elsewhere** is refused and named, since the page reaches no network.
"""

from __future__ import annotations

import mimetypes
import os
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote, urlsplit

from _lib.browser import Request, Served

#: The invented address the folder answers at. It is secure, so a page's scripts may use what
#: a browser gives only to a secure page, as they may from a file opened by a double click.
ORIGIN = "https://look.invalid"

#: The icon a browser asks for on its own, where a page names none.
OWN_ICON = f"{ORIGIN}/favicon.ico"

#: Content types the platform's table may lack or name otherwise.
_TYPES = {
    ".js": "text/javascript",
    ".mjs": "text/javascript",
    ".css": "text/css",
    ".json": "application/json",
    ".svg": "image/svg+xml",
    ".wasm": "application/wasm",
    ".webmanifest": "application/manifest+json",
}

#: The methods a file answers. Any other asks the folder to change, which it cannot.
_READS = frozenset({"GET", "HEAD"})


class OutsideFolder(Exception):
    """The page named is not inside the folder it is handed from."""


@dataclass(frozen=True)
class Missing:
    """A file of the folder the page asked for and could not have, and why."""

    url: str
    why: str


@dataclass
class Folder:
    """The folder a page is handed from, and what the page asked of it and beyond it."""

    root: Path
    missing: list[Missing] = field(default_factory=lambda: [])
    elsewhere: list[str] = field(default_factory=lambda: [])

    def __post_init__(self) -> None:
        self.root = Path(os.path.realpath(self.root))

    def address_of(self, page: Path) -> str:
        """The invented address of `page`. Raises OutsideFolder where it lies outside."""
        real = Path(os.path.realpath(page))
        if not _within(real, self.root):
            raise OutsideFolder(f"{page} is not inside {self.root}")
        return f"{ORIGIN}/{real.relative_to(self.root).as_posix()}"

    def answer(self, request: Request) -> Served | None:
        """Serve a file of the folder, or refuse the request, naming what was asked."""
        if request.url != ORIGIN and not request.url.startswith(ORIGIN + "/"):
            if request.url not in self.elsewhere:
                self.elsewhere.append(request.url)
            return None
        if request.method not in _READS:
            self._miss(request.url, f"asked with {request.method}, which a file cannot answer")
            return _NOT_SERVED
        relative = unquote(urlsplit(request.url).path).lstrip("/")
        real = Path(os.path.realpath(self.root / relative))
        if real.is_dir():
            real = Path(os.path.realpath(real / "index.html"))
        if not _within(real, self.root):
            self._miss(request.url, "leads out of the folder the page is handed from")
            return _NOT_SERVED
        if not real.is_file():
            self._miss(request.url, "is not in the folder")
            return _NOT_SERVED
        return Served(200, _content_type(real), real.read_bytes())

    def faults(self, icons: set[str]) -> list[Missing]:
        """Each file missed, save the browser's own icon where the page named none there."""
        return [
            missed
            for missed in self.missing
            if not (missed.url == OWN_ICON and OWN_ICON not in icons)
        ]

    def _miss(self, url: str, why: str) -> None:
        if all(missed.url != url for missed in self.missing):
            self.missing.append(Missing(url, why))


_NOT_SERVED = Served(404, "text/plain", b"")


def _within(path: Path, folder: Path) -> bool:
    return path == folder or folder in path.parents


def _content_type(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in _TYPES:
        return _TYPES[suffix]
    guessed, _encoding = mimetypes.guess_type(path.name)
    return guessed or "application/octet-stream"
