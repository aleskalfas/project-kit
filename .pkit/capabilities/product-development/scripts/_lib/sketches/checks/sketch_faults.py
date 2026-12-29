"""What the check of a sketch's page finds wrong, each with where it stands in the page's markup and
its label, a short stable name of its kind that the capability's README lists under "Checking a
page"; and the same of an open page (DEC-007 point 8)."""

from __future__ import annotations

from dataclasses import dataclass

from _lib.common.markup import Tag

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
#: What a page that draws a sketch again does with the views of the version it redraws: one changed,
#: left out or drawn anew though nobody asked, one that may stand in no new version, and an element
#: asked to be drawn anew that is not.
REDRAWN = "redrawn"
#: A kept view on a page that is changed, shows an element asked to be drawn anew, or may stand in
#: no new version.
KEPT = "kept"
#: A class, an animation or a style rule of a view's that is not its own.
OWN_NAMES = "own-names"
#: A field picture the page holds itself.
FIELD_PICTURE = "field-picture"
#: The sketcher's hand-back document.
HAND_BACK = "hand-back"

# What only an open page shows.

#: An error a script raises.
RAISES = "raises"
#: A part, or an annotation the request asks for, that is seen in no state.
UNSEEN = "unseen"
#: Lettering too small to read.
LETTERING = "lettering"
#: A state a view declares and draws nothing in, one a part names and its view does not declare, and
#: one that cannot be shown, such as where the page shows no drawing.
STATE = "state"
#: What the page tried to reach, or where it tried to go.
REACHES = "reaches"
#: What a view changes outside itself.
LEAKS = "leaks"
#: The page stops the browser, or outlasts the check.
STOPS = "stops"


@dataclass(frozen=True)
class Fault:
    """One thing found wrong in a page: the tag it is found at, what is wrong in plain words, and
    its label."""

    at: Tag
    message: str
    label: str


@dataclass(frozen=True)
class OpenFault:
    """One thing found wrong in an open page, in plain words, and its label. It stands on no line of
    the page's text, so its words name the part and the state."""

    message: str
    label: str
