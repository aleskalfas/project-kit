"""A line of words on the page of a sketch with its layers, as the section and its passages write
it: plain, or quiet beside what matters more."""

from __future__ import annotations

from _lib.pages.base.page_text import text


def said(words: str) -> str:
    return f'<p class="sketch-layers-said" dir="auto">{text(words)}</p>'


def quiet(words: str) -> str:
    return f'<p class="sketch-layers-quiet" dir="auto">{text(words)}</p>'
