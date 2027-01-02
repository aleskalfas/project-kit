"""What a sketch's page marks, read from its markup (DEC-007 point 9, "Out"; DEC-008 point 2): its
drawing, its frames, its parts and what each shows, its views, labels, annotations and behaviour
notes. The attributes are those the capability's README lists under "The markup". What is marked
wrongly is read as it stands, and the check says what is wrong with it."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from _lib.common import ids, markup
from _lib.common.markup import Tag

DRAWING = "data-drawing"
TITLE = "data-title"
GROUND = "data-ground"
FRAME = "data-frame"
FRAME_EDGE = "data-frame-edge"
CAPTION = "data-caption"
PART = "data-part"
ELEMENT = "data-element"
VIEW = "data-view"
FLAT = "data-flat"
STATES = "data-states"
FAR = "data-far"
LABEL = "data-label"
ANNOTATION = "data-annotation"
NOTE = "data-note"
NOTE_ELEMENTS = "data-elements"

#: What of a view's own tag says how large it stands, which its placing is held to, and is none of
#: its drawing.
_SIZES = frozenset(("width", "height"))


@dataclass(frozen=True, eq=False)
class Marks:
    """What the page's drawing marks, each in the page's order. Of its frames, labels, annotations
    and notes, one that a view wrongly holds is left out, as the outline passes over it."""

    page: markup.Page
    drawing: Tag
    frames: tuple[Tag, ...]
    parts: tuple[Tag, ...]
    views: tuple[Tag, ...]
    labels: tuple[Tag, ...]
    annotations: tuple[Tag, ...]
    notes: tuple[Tag, ...]


def drawings(page: markup.Page) -> list[Tag]:
    """Each tag of the page marked as its drawing."""
    return [each for each in page.root.all() if each.has(DRAWING)]


def read(page: markup.Page, drawing: Tag) -> Marks:
    """What `drawing`, the drawing of `page`, marks."""
    inside = list(drawing.all())

    def marked(attribute: str) -> tuple[Tag, ...]:
        return tuple(each for each in inside if each.has(attribute))

    def by_the_page(attribute: str) -> tuple[Tag, ...]:
        return tuple(each for each in marked(attribute) if each.around(VIEW) is None)

    return Marks(
        page,
        drawing,
        frames=by_the_page(FRAME),
        parts=marked(PART),
        views=marked(VIEW),
        labels=by_the_page(LABEL),
        annotations=by_the_page(ANNOTATION),
        notes=by_the_page(NOTE),
    )


def number(text: str | None) -> int | None:
    """The number an attribute gives, from 1, or None where it gives none."""
    given = text or ""
    plain = given.isascii() and given.isdigit() and not given.startswith("0")
    return int(given) if plain else None


def shown(part: Tag) -> int | None:
    """The number of the element `part` is marked to show, whatever name goes with it, or None
    where it names none."""
    found = ids.read_drawn(part.get(ELEMENT) or "")
    return found[0] if found is not None else None


def view_in(part: Tag) -> Tag | None:
    """The view `part` holds, or None where it holds none."""
    return next((each for each in part.tags if each.has(VIEW)), None)


def drawing_of(page: markup.Page, view: Tag) -> tuple[dict[str, str], str]:
    """What `view`, a view on `page`, draws, whatever size it stands at: two that are equal are one
    drawing."""
    own = {name: value for name, value in view.attributes.items() if name not in _SIZES}
    return own, page.text[view.opened : view.end]


def drawn_by(view: Tag) -> list[Tag]:
    """`view` and every tag inside it that no view inside it holds, or is."""
    return [
        view,
        *(each for each in view.all() if not each.has(VIEW) and each.around(VIEW) is view),
    ]


def element_of(view: Tag) -> int | None:
    """The number of the element `view` draws, as its code gives it (DEC-008 point 1), or None where
    it has no code."""
    code = ids.read_view_code(view.get(VIEW) or "")
    return code.element if code is not None else None


def view_called(view: Tag) -> str:
    """How a finding names `view`: by the part that holds it, as `called` names that."""
    holder = view.around(PART)
    return called(holder) if holder is not None else view.get(VIEW) or "(no part)"


def frame_of(tag: Tag) -> Tag | None:
    """The page's own frame that holds `tag`, or None where none does."""
    return next(
        (each for each in tag.holders() if each.has(FRAME) and each.around(VIEW) is None), None
    )


def called(part: Tag) -> str:
    """How a finding names `part`: as it is cited, after its frame and each part whose view holds
    it, such as `f1--repair-van--spares-drawer` (DEC-007 point 2; DEC-008 point 8)."""
    frame = frame_of(part)
    return cited(names(part), frame.get(FRAME) if frame is not None else None)


def names(part: Tag) -> list[str]:
    """The name of each part whose view holds `part`, the outermost first, then its own."""
    found = [part.get(PART) or "(no name)"]
    view = part.around(VIEW)
    while view is not None:
        holder = view.around(PART)
        found.append((holder.get(PART) if holder is not None else None) or "(no name)")
        view = view.around(VIEW)
    return found[::-1]


def grouped_in(part: Tag) -> list[str]:
    """The name of each part around `part` that only groups it, in the same view or on the page, the
    outermost first."""
    found: list[str] = []
    for holder in part.holders():
        if holder.has(VIEW):
            break
        if holder.has(PART):
            found.append(holder.get(PART) or "(no name)")
    return found[::-1]


def cited(names: Sequence[str], frame: str | None) -> str:
    """How a part is cited by its name, the last of `names`, after that of each part whose view
    holds it, and by the number of its frame, None where it stands in none."""
    return "--".join((*((f"f{frame}",) if frame is not None else ()), *names))
