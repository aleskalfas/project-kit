"""The passages in one box of the section under a sketch's drawing (product-development DEC-018
point 5), as the lines there rest on them: each with its page's title, its site to tap and the model
it is of, and with its words whole where it comes first. Where a later line of the same box rests on
it, the sentences quoted stand alone, with a way up to the whole, so that one source never looks
like more. Every word is written as text, and only an address of the web can be tapped."""

from __future__ import annotations

from html import escape
from urllib.parse import urlsplit

from _lib.pages.base.page_text import text
from _lib.pages.blocks import passage_markup
from _lib.pages.sketch_layers import layer_words
from _lib.research.facts import fact_sites
from _lib.research.facts.fact_quoted import Quoted

_NOT_AS_KEPT = (
    "Only the quote stands here: the passage, as research keeps it now, does not hold these words."
)


class BoxOfPassages:
    """The passages told so far in the box whose address is `anchor`. Ask for them in the order the
    page tells them."""

    def __init__(self, anchor: str) -> None:
        self._anchor = anchor
        self._whole: dict[tuple[str, str], str] = {}

    def told(self, passage: Quoted) -> str:
        """The `passage`: whole where it first comes in the box, then by the sentences quoted."""
        if not passage.as_kept:
            words = passage_markup.of(passage.pieces)
            return _passage(passage, f"{words}{layer_words.quiet(_NOT_AS_KEPT)}")
        of = (passage.source, "".join(each.words for each in passage.pieces))
        if of in self._whole:
            way = (
                f'<a class="sketch-layers-way" href="#{self._whole[of]}">'
                "The same passage as above</a>"
            )
            return _passage(passage, f"{passage_markup.quoted_alone(passage.pieces)}{way}")
        self._whole[of] = f"{self._anchor}-passage-{len(self._whole) + 1}"
        return _passage(passage, passage_markup.of(passage.pieces), self._whole[of])


def _passage(passage: Quoted, words: str, address: str = "") -> str:
    """What the `passage` is from and of, over its `words`, at the `address` a later line leads
    to."""
    title = layer_words.said(passage.title) if passage.title else ""
    of = layer_words.quiet(f"Of {passage.model}") if passage.model else ""
    at = f' id="{address}"' if address else ""
    return (
        f'<div class="sketch-layers-passage"{at}><div class="sketch-layers-of">{title}'
        f"{_site(passage.source)}{of}</div>"
        f"{words}</div>"
    )


def _site(address: str) -> str:
    """The site of `address`, to tap where that is one of the web, and `address` as words where it
    is not."""
    try:
        parts = urlsplit(address)
        leads = parts.scheme in ("https", "http") and bool(parts.hostname)
    except ValueError:
        leads = False
    if not leads:
        return layer_words.quiet(address) if address else ""
    return (
        f'<a class="sketch-layers-way sketch-layers-site" href="{escape(address)}" '
        f'target="_blank" rel="noopener noreferrer">{text(fact_sites.site_of(address))}</a>'
    )
