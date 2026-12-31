"""What the person chooses on the page of all pictures without a script: which topic or used thing
stands open, and which picture. Each is one of a set of fields of which one is ticked, unseen beside
the label that ticks it, and the style shows what the ticked one opens. A link within the page would
not do, since a viewer that shows a page in a frame may not follow one.

The script reads these fields too, by the names they carry here."""

from __future__ import annotations

from html import escape

#: The set of what stands open on the page, and that of the picture that stands large.
_VIEWS, _PICTURES = "all-pictures-view", "all-pictures-picture"

#: The view the page opens with, and the choice of no picture.
MENU, NO_PICTURE = "all-pictures-menu", "all-pictures-none"


def view(name: str, *, first: bool = False) -> str:
    """The field that opens the view `name`, ticked where the page opens with it `first`."""
    return _field(_VIEWS, name, first=first)


def picture(label: str) -> str:
    """The field that opens the picture `label`."""
    return _field(_PICTURES, opens(label))


def no_picture() -> str:
    """The field that closes whichever picture is open. It is not ticked from the start, since the
    keyboard's Tab stops at the ticked one of a set alone, and at the first in sight where none
    is."""
    return _field(_PICTURES, NO_PICTURE)


def opens(label: str) -> str:
    """The name of the field that opens the picture `label`, by which the script finds the picture
    a link names."""
    return f"open-{label}"


def back(name: str, words: str) -> str:
    """The way back to the view `name`, in `words`."""
    return f'<label class="all-pictures-press all-pictures-back" for="{name}">{words}</label>'


def entry(name: str, title: str, sentence: str, many: str) -> str:
    """The entry of a menu that opens the view `name`: its `title`, a `sentence` on it, and how
    `many` pictures or things it holds, all as markup."""
    said = f'<span dir="auto">{sentence}</span>' if sentence else ""
    return (
        f'<label class="all-pictures-entry" for="{name}">'
        f'<b class="all-pictures-entry-title" dir="auto">{title}</b>{said}{many}</label>'
    )


def _field(among: str, name: str, *, first: bool = False) -> str:
    ticked = " checked" if first else ""
    return (
        f'<input class="all-pictures-choice" type="radio" name="{among}" id="{escape(name)}" '
        f'autocomplete="off"{ticked}>'
    )
