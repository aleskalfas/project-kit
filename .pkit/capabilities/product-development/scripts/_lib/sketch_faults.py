"""What the check of a sketch's page finds wrong, each with where it stands in the page's markup and
its label, a short stable name of its kind that the capability's README lists under "Checking a
page". An open page's findings carry the same (DEC-007 point 8)."""

from __future__ import annotations

from dataclasses import dataclass

from _lib.markup import Tag

#: The page cannot take what the save puts in, or its drawing is none a size can be read in.
PAGE = "page"
#: An address outside the page, or what loads from one.
OUTSIDE = "outside"
#: A script's plain use of what loads, connects, sends or moves the page away.
SCRIPT = "script"
#: A thing drawn outside every part, annotation and ground.
UNMARKED = "unmarked"
#: What the request asks for that the page does not show.
MISSING = "missing"
#: A part that shows no element it may show, or stands on the page itself and draws its element in
#: no view.
PART = "part"
#: A part's name that is not its element's, or not numbered as a further showing is.
NAME = "name"
LABEL = "label"
ANNOTATION = "annotation"
NOTE = "note"
FRAME = "frame"
#: A view that is not its part's, or whose code is not its own.
VIEW = "view"
#: A view placed outside the limits.
PLACED = "placed"
#: What a view holds that it must not.
INSIDE = "inside"
#: A class, an animation or a style rule of a view's that is not its own.
OWN_NAMES = "own-names"
#: The sketcher's hand-back document.
HAND_BACK = "hand-back"


@dataclass(frozen=True)
class Fault:
    """One thing found wrong in a page: the tag it is found at, what is wrong in plain words, and
    its label."""

    at: Tag
    message: str
    label: str
