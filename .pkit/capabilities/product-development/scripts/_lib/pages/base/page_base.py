"""The base each page a command builds for a person stands on (ADR-128): the outer page, in three
kinds, and the plain blocks, such as a list or a fold, whose look is `base.css`. It knows no
product.

Each page is one file that loads nothing, and the policy here holds it to that. Every shared look is
in each page, used or not, so that no page can forget one: the base's first, then that of each
subject block, which is a file in `blocks/` named as the module that writes the block.

What a block is given to hold is markup, every word of it already written as text (`page_text`), and
an address is given as it is. A block sets no space around itself: what holds it does. Words may be
of any language, so each block that holds some lets them run their own way.

A page that works fills its blocks in the browser. So it holds each block its scripts ask for once
more, empty and unseen, as a template the same function here writes: a script copies it and never
writes a block itself.

Every page for a person, a saved sketch's too, supports Chrome, Edge and others on Chrome's engine
from version 105, Firefox from 121 and Safari from 15.5. By MDN's compatibility data, read in
December 2026, those are the first with both `:has()` and `inert`, which came last of what the pages
cannot do without. What a later version brought, such as `checkVisibility`, is checked for where it
is used, never by the browser's name. A page that needs more raises the versions here and in the
capability's README."""

from __future__ import annotations

import base64
import hashlib
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from html import escape
from pathlib import Path

_STYLE = Path(__file__).with_name("base.css")

#: The subject blocks' styles, each read though no block is named here, so that no page forgets one
#: (ADR-129 point 4). The test of the folders' order sees only what a module uses, and so not this.
_BLOCKS = Path(__file__).parent.with_name("blocks")

#: What the browser holds a page that only shows to: it runs no script, and a picture on it is there
#: as data (DEC-010 point 6; DEC-012 point 6).
SHOWS = (
    "default-src 'none'; style-src 'unsafe-inline'; img-src data:; form-action 'none'; "
    "base-uri 'none'"
)

#: What a page that finds is held to beside that: it runs the one script the base put there, whose
#: digest this names, and no other (DEC-010 point 10).
_FINDS = "{shows}; script-src {digest}"

#: What it holds a page that works to, by the scripts it may run.
_WORKS = (
    "default-src 'none'; style-src 'unsafe-inline'; script-src {scripts}; img-src data:; "
    "font-src data:; form-action 'none'; base-uri 'none'"
)

#: The same where it may run any script written in it, which are the capability's own. A sketch
#: plays inside such a page, so this is the policy of a saved sketch's page (`sketch_page`).
WORKS = _WORKS.format(scripts="'unsafe-inline'")

#: Where a page is told which scripts its frame holds, only those whose digests are named may run.
#: One in an attribute needs more than its digest, which is asked for only where there is one.
_IN_ATTRIBUTES = "'unsafe-hashes'"

#: The looks of a list: a dot before each entry, a line between two, room alone, or a line between
#: two that bring their own room, as those that answer a finger as a whole do.
DOTS, LINES, ROOM, CLOSE = "base-list-dots", "base-list-lines", "base-list-room", "base-list-close"

#: The looks of a notice, by how much it matters: something to know, a doubt, or a warning.
KNOW, DOUBT, WARN = "base-notice-know", "base-notice-doubt", "base-notice-warn"


# --- the outer page ---------------------------------------------------------------------------


def shows(title: str, header: Sequence[str], main: Sequence[str], style: str) -> str:
    """The page named `title` that only shows, with the markup of its `header` and of its `main`
    part, and the `style` that is its own."""
    return _page(title, SHOWS, _laid_out(header, main), style, ' class="base-shows"')


def finds(title: str, header: Sequence[str], main: Sequence[str], script: str, style: str) -> str:
    """The page named `title` that finds: laid out as one that only shows, and whole without its
    `script`, the capability's own, which its policy admits by its digest and no other."""
    ran = _alone(script)
    policy = _FINDS.format(shows=SHOWS, digest=_digest(ran))
    body = f"{_laid_out(header, main)}\n<script>{ran}</script>"
    return _page(title, policy, body, style, ' class="base-shows base-finds"')


@dataclass(frozen=True)
class FramedScripts:
    """What a page's closed frame runs: the text of each script, and of each that stands in an
    attribute."""

    scripts: tuple[str, ...]
    in_attributes: tuple[str, ...]


def works(
    title: str, body: str, script: str, style: str, framed: FramedScripts | None = None
) -> str:
    """The page named `title` that works: the markup of its `body`, the `script` of the capability's
    own that runs over it and finds the templates there, and the `style` that is its own. Given what
    its closed frame runs, `framed`, its policy admits that, its own script, and no other. The frame
    is held to it too."""
    own = _alone(script)
    policy = WORKS
    if framed is not None:
        in_attributes = [*map(_digest, framed.in_attributes)]
        digests = dict.fromkeys([_digest(own), *map(_digest, framed.scripts), *in_attributes])
        admitted = " ".join([*([_IN_ATTRIBUTES] if in_attributes else []), *digests])
        policy = _WORKS.format(scripts=admitted)
    return _page(title, policy, f"{body}\n{_templates()}\n<script>{own}</script>", style)


def _digest(script: str) -> str:
    """How a policy names the text `script`."""
    digest = hashlib.sha256(script.encode("utf-8")).digest()
    return f"'sha256-{base64.b64encode(digest).decode('ascii')}'"


def _alone(script: str) -> str:
    """The `script`, strict, with every name it gives its own."""
    return f"\n(() => {{\n'use strict';\n{script}}})();\n"


def _laid_out(header: Sequence[str], main: Sequence[str]) -> str:
    """The body of a page a person reads from its top: its `header`, then its `main` part."""
    body = [
        '<header class="base-page base-page-head">',
        *header,
        "</header>",
        '<main class="base-page base-page-main">',
        *main,
        "</main>",
    ]
    return "\n".join(body)


def _page(title: str, policy: str, body: str, style: str, kind: str = "") -> str:
    return (
        f'<!DOCTYPE html>\n<html lang="en"{kind}>\n<head>\n'
        f'<meta http-equiv="Content-Security-Policy" content="{policy}">\n'
        '<meta charset="utf-8">\n<meta name="referrer" content="no-referrer">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        f"<title>{title}</title>\n<style>\n{_shared_looks()}{style}</style>\n</head>\n"
        f"<body>\n{body}\n</body>\n</html>\n"
    )


def _shared_looks() -> str:
    looks = [_STYLE, *sorted(_BLOCKS.glob("*.css"))]
    return "".join(each.read_text(encoding="utf-8") for each in looks)


# --- the plain blocks -------------------------------------------------------------------------


def note(words: str, tag: str = "p") -> str:
    """Quiet words beside what matters more, as a line of their own or, by the `tag` `span`, in
    one."""
    return f'<{tag} class="base-note" dir="auto">{words}</{tag}>'


def warning(words: str, tag: str = "p") -> str:
    """Words that warn, as a line of their own or, by the `tag` `span`, in one."""
    return f'<{tag} class="base-warning" dir="auto">{words}</{tag}>'


def notice(words: str, look: str) -> str:
    """Words that stand apart, by one of the looks of a notice."""
    return f'<p class="base-notice {look}" dir="auto">{words}</p>'


def way(address: str, words: str, *, as_held: bool = False) -> str:
    """A link alone on its line. Where it is `as_held`, as in a heading, what holds it gives its
    letters their size and colour."""
    look = "base-way base-way-as-held" if as_held else "base-way"
    return f'<a class="{look}" href="{escape(address)}" dir="auto">{words}</a>'


def listed(entries: Iterable[str], look: str) -> str:
    """The `entries` one under another, by one of the looks of a list."""
    return _list("".join(map(_entry, entries)), look)


def _list(entries: str, look: str) -> str:
    return f'<ul class="base-list {look}">{entries}</ul>'


def _entry(held: str) -> str:
    return f'<li class="base-list-entry" dir="auto">{held}</li>'


def fold(says: str, held: str, *, quiet: bool = False, wide: bool = False) -> str:
    """What is `held` folded away under the line that `says` what it is, until the person opens
    it. A `quiet` one draws less notice, and a `wide` one gives what it holds all the width there
    is, where that is more than words to read."""
    look = "base-fold" + " base-fold-quiet" * quiet + " base-fold-wide" * wide
    return (
        f'<details class="{look}"><summary class="base-fold-says">{says}</summary>'
        f'<div class="base-fold-held">{held}</div></details>'
    )


def box(held: str, tag: str = "div", anchor: str = "", *, marked: bool = False) -> str:
    """What is `held` in a box of its own, which a link to `anchor` leads to and lights. One that
    is `marked` by its edge asks for notice."""
    named = f' id="{escape(anchor)}"' if anchor else ""
    look = "base-box base-box-marked" if marked else "base-box"
    return f'<{tag} class="{look}"{named}>{held}</{tag}>'


def facts(rows: Iterable[str], *, beside: bool = False) -> str:
    """The `rows` that `fact` gives, one under another with, in a wide window, each name `beside`
    what it names, where that is asked. Many stand on a page, so only the list is named for the
    style."""
    look = "base-facts base-facts-beside" if beside else "base-facts"
    return f'<dl class="{look}">{"".join(rows)}</dl>'


def fact(name: str, held: str, *, short: bool = False) -> str:
    """One fact, what is `held` under its name or, where that is `short`, beside it."""
    look = ' class="base-fact-short"' if short else ""
    return f'<div{look}><dt>{name}</dt><dd dir="auto">{held}</dd></div>'


# --- the blocks a script fills ----------------------------------------------------------------


def _templates() -> str:
    """Each block a script may ask for, by the name it asks with: empty, with a place in curly
    brackets, such as `{words}`, for all that goes in. What repeats in a block, such as a row, is a
    template of its own."""
    empty = {
        "note": note("{words}"),
        "warning-in-line": warning("{words}", "span"),
        "way": way("{address}", "{words}"),
        "way-as-held": way("{address}", "{words}", as_held=True),
        "list-lines": _list("{entries}", LINES),
        "list-close": _list("{entries}", CLOSE),
        "list-entry": _entry("{held}"),
        "fold-wide": fold("{says}", "{held}", wide=True),
        "box": box("{held}"),
        "box-marked": box("{held}", marked=True),
        "facts-beside": facts(["{rows}"], beside=True),
        "fact": fact("{name}", "{held}"),
    }
    return "\n".join(
        f'<template data-block="{name}">{markup}</template>' for name, markup in empty.items()
    )
