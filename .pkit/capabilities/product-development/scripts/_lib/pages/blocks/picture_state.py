"""How a field picture shows what was looked for, in the few words that stand on it wherever a page
shows it with its card: small, and on the card. Their look is `picture_state.css`."""

from __future__ import annotations

from _lib.pages.base import page_base
from _lib.real_use import kept_pictures
from _lib.real_use.kept_pictures import Kept


def _state(words: str, look: str) -> str:
    """The `words` in the `look` for them."""
    return f'<span class="picture-state picture-state-{look}">{words}</span>'


#: How a picture is said to show what was looked for, or that nobody looked.
_STATES = {
    "clearly": _state("Shows it clearly", "full"),
    "in-part": _state("Shows part of it", "part"),
    kept_pictures.UNSEEN: page_base.warning("Nobody looked at it", "span"),
    "not": page_base.note("Does not show it", "span"),
    kept_pictures.REMOVED: page_base.note("Removed", "span"),
}

#: That what is told of a picture is by a new description, which waits.
_AWAITS = _state("New description, waiting for your yes", "new")


def of(picture: Kept) -> str:
    """How the picture shows what was looked for, or why nothing says so."""
    return _STATES[picture.shown]


def awaits(picture: Kept) -> str:
    """That a new description tells of it, which waits for the person's yes, where one does."""
    return _AWAITS if picture.awaits_yes else ""
