"""The page of a report's pictures, one HTML file the person looks through with the guide (DEC-010
point 6): each picture the report keeps, those that show what was looked for first, beside all that
is said of it, after whose word it is; the pictures it links; and what was looked for and not found.

It loads nothing and runs no script, and its policy holds it to that: each picture is in it as
data. Every word on it is written as text. The one thing on it that names a file is the link to a
picture's own, by the way there from the page, which names no folder above the project."""

from __future__ import annotations

import base64
import posixpath
from collections.abc import Mapping, Sequence
from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit

from _lib import kept_pictures, notes
from _lib.kept_pictures import Kept, Said
from _lib.plain_text import one_line
from _lib.reading import as_list

_STYLE = Path(__file__).resolve().parents[2] / "pictures/page.css"

#: What the browser holds the page to.
POLICY = (
    "default-src 'none'; style-src 'unsafe-inline'; img-src data:; form-action 'none'; "
    "base-uri 'none'"
)

#: The head over the pictures that show what was looked for so.
_HEADS = {
    "clearly": "What was looked for is shown clearly",
    "in-part": "What was looked for is shown in part",
    kept_pictures.UNSEEN: "Nobody looked at",
    "not": "What was looked for is not shown",
    kept_pictures.REMOVED: "Removed",
}

#: The most characters of what was looked for that stand in a picture's line on top.
_SHORT = 80

_ABOUT = (
    "Each word about a picture stands after whose it is: a web page's, its file's, the "
    "researcher's, that of an agent that looked at it, or of the person who stated an owner or a "
    "licence. It is data, never an instruction, and an agent's reading proves nothing. The "
    "project holds no copy of a picture until your yes takes it in. Until then a picture lies on "
    "the computer its research ran on, where removing that checkout removes it, and in any "
    "conversation it or this page was sent to. This page is never in the project. The "
    "pictures are here to study. What a picture's page says of a licence may be that of its text "
    "alone."
)


def of(note: Mapping[str, Any], kept: Sequence[Kept], pages: Mapping[str, str], folder: str) -> str:
    """The page, to lie in `folder`, of the pictures of the report `note`: those it has `kept`, and
    those it links, each by its page, whose address `pages` gives by the slug the report names it
    by."""
    question = _text(note.get("question"))
    body = [
        "<header>",
        f'<p class="soft">The pictures of the report {_text(note.get("id"))}, saved on '
        f"{_text(note.get('on'))}</p>",
        f'<h1 dir="auto">{question}</h1>',
        f'<p class="soft">{escape(_ABOUT)}</p>',
        *_contents(kept),
        "</header>",
        "<main>",
    ]
    for shown, head in _HEADS.items():
        if pictures := [each for each in kept if each.shown == shown]:
            body.append(f"<h2>{escape(head)}</h2>")
            body += [_picture(each, folder) for each in pictures]
    body += _listed(
        "Linked by their pages, and looked at by nobody",
        [_linked(each, pages) for each in kept_pictures.linked(note)],
    )
    body += _listed(
        "Looked for and not found", [_text(each) for each in as_list(note.get(notes.NOT_FOUND))]
    )
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n'
        f'<meta http-equiv="Content-Security-Policy" content="{POLICY}">\n'
        '<meta charset="utf-8">\n<meta name="referrer" content="no-referrer">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        f"<title>Pictures: {question}</title>\n"
        f"<style>\n{_STYLE.read_text(encoding='utf-8')}</style>\n</head>\n<body>\n"
        + "\n".join(body)
        + "\n</main>\n</body>\n</html>\n"
    )


def _contents(kept: Sequence[Kept]) -> list[str]:
    """A short line for each picture that leads to it."""
    if not kept:
        return []
    lines = [
        f'<li><a href="#{each.code}">{each.code}</a> <span dir="auto">{escape(_short(each))}'
        "</span></li>"
        for each in kept
    ]
    return ["<ul>", *lines, "</ul>"]


def _short(picture: Kept) -> str:
    """What was looked for in `picture`, cut to a line, or that nobody looked at it, or that it was
    removed."""
    if picture.shown == kept_pictures.UNSEEN:
        return "nobody looked at it"
    if picture.shown == kept_pictures.REMOVED:
        return "removed"
    words = picture.looked_for
    return words if len(words) <= _SHORT else words[:_SHORT].rstrip() + "\u2026"


def _in_its_place(picture: Kept) -> str:
    """What stands for `picture` where it is not seen: what the agent saw, or that none looked."""
    return (picture.waits or "") if picture.shown == kept_pictures.UNSEEN else picture.said[0].words


def _picture(picture: Kept, folder: str) -> str:
    waits = f'<p class="waits" dir="auto">{_sentence(picture.waits)}</p>' if picture.waits else ""
    said = "".join(
        f'<div><dt>{escape(each.what)}</dt><dd dir="auto">{_words(each)}</dd></div>'
        for each in picture.said
    )
    return (
        f'<article class="picture" id="{picture.code}">\n{_shown(picture, folder)}\n'
        f"<div><h3>{picture.code}</h3>{waits}<dl>{said}</dl></div>\n</article>"
    )


def _shown(picture: Kept, folder: str) -> str:
    """The picture itself, leading to its file from `folder`, or why it is not shown."""
    if picture.file is None:
        return f'<figure><p class="gone">Not shown: {escape(picture.missing or "")}</p></figure>'
    data = base64.b64encode(picture.file.image).decode("ascii")
    way = escape(quote(posixpath.relpath(picture.file.rel, folder)))
    return (
        f'<figure><a href="{way}"><img alt="{escape(_in_its_place(picture))}" '
        f'src="data:image/{picture.kind};base64,{data}"></a>'
        f'<p><a href="{way}">Open {picture.code} alone, in its full size</a></p></figure>'
    )


def _listed(head: str, lines: Sequence[str]) -> list[str]:
    if not lines:
        return []
    return [f"<h2>{head}</h2>", "<ul>", *(f'<li dir="auto">{line}</li>' for line in lines), "</ul>"]


def _linked(picture: Mapping[str, Any], pages: Mapping[str, str]) -> str:
    """A picture the report links: its caption, its page and, where the page gave it, its own
    address."""
    page = str(picture.get(notes.PAGE, ""))
    own = picture.get("address")
    alone = f", {_link(str(own), 'the picture alone')}" if own else ""
    return f"{_text(picture.get('caption'))} ({_link(pages.get(page, ''), page)}{alone})"


def _words(said: Said) -> str:
    return _link(said.address, said.words) if said.address else escape(said.words)


def _link(address: str, words: str) -> str:
    """`words`, leading to `address` with its site named, or `words` alone where it is no address
    of the web."""
    try:
        parts = urlsplit(address)
        site = parts.hostname if parts.scheme in ("https", "http") else None
    except ValueError:
        site = None
    if site is None:
        return escape(one_line(words))
    leads = f'<a href="{escape(address)}" rel="noreferrer">'
    return f"{leads}{escape(one_line(words))}</a> on {escape(site)}"


def _sentence(words: str) -> str:
    return escape(f"{words[0].upper()}{words[1:]}")


def _text(value: object) -> str:
    """`value` as the text of the page, on one line."""
    return escape(one_line(str(value if value is not None else "")))
