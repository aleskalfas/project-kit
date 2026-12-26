"""What is wrong with a view on a sketch's page, and with what stands in it (DEC-008 points 1, 2, 5
and 8): a view that is not right inside its part, or not of its part's element; a code that is not
made of the request's number and its own element's; one code on two drawings; what is the page's and
stands in a view; a part in it that shows an element neither its own nor contained by it; and a view
that is not flat inside one that says it is. How a view names its classes and animations is
`sketch_view_names`'."""

from __future__ import annotations

from collections.abc import Iterator

from _lib import ids
from _lib import sketch_marks as marks
from _lib.markup import Tag
from _lib.sketch_asked import Asked
from _lib.sketch_faults import INSIDE, VIEW, Fault
from _lib.sketch_marks import Marks, called, view_called

#: What only the page draws, so no view may hold it, by the attribute that marks it.
_NOT_IN_A_VIEW = {
    marks.LABEL: "a label",
    marks.ANNOTATION: "an annotation",
    marks.NOTE: "a behaviour note",
    marks.FRAME: "a frame",
    marks.FRAME_EDGE: "a frame's edge",
    marks.CAPTION: "a frame's caption",
}

#: What of a view's own tag says how large it stands, which its placing is held to, and is none of
#: its drawing.
_SIZES = frozenset(("width", "height"))


def faults(marked: Marks, asked: Asked) -> Iterator[Fault]:
    """Each fault in the page's views and in what they hold."""
    for view in marked.views:
        yield from _where(view)
        yield from _code(view, asked)
        yield from _held(view)
    yield from _one_drawing_a_code(marked)
    for part in marked.parts:
        yield from _contained(part, asked)


def _where(view: Tag) -> Iterator[Fault]:
    holder = view.holder
    code = view.get(marks.VIEW)
    if view.name != "svg":
        yield Fault(view, f"the view `{code}` is a `{view.name}`, and a view is one `svg`", VIEW)
    if holder is None or not holder.has(marks.PART):
        why = f"the view `{code}` stands right inside no part, which alone may place it"
        yield Fault(view, why, VIEW)
    elif marks.view_in(holder) is not view:
        yield Fault(
            view, f"the part `{called(holder)}` holds two views, and a part holds one", VIEW
        )


def _code(view: Tag, asked: Asked) -> Iterator[Fault]:
    given, name = view.get(marks.VIEW), view_called(view)
    code = ids.read_view_code(given or "")
    if code is None:
        yield Fault(
            view,
            f"the view in `{name}` has the code `{given}`, and a code is made of the request's "
            f"number, its element's and a letter, such as `{ids.ViewCode(asked.number, 4, 'a')}`",
            VIEW,
        )
        return
    if code.request != asked.number:
        right = ids.ViewCode(asked.number, code.element, code.letter)
        why = f"the view in `{name}` has the code `{given}`, of another request: name it `{right}`"
        yield Fault(view, why, VIEW)
    holder = view.holder
    shows = marks.shown(holder) if holder is not None and holder.has(marks.PART) else None
    if shows is not None and shows != code.element:
        yield Fault(
            view,
            f"the part `{name}` shows `{ids.drawn_number(shows)}`, and the view in it, `{given}`, "
            f"is of `{ids.drawn_number(code.element)}`",
            VIEW,
        )


def _held(view: Tag) -> Iterator[Fault]:
    """What stands in `view` that is the page's, and a view inside it that is not flat where it
    says that it is."""
    name = view_called(view)
    for tag in marks.drawn_by(view):
        if tag.has("id"):
            why = f"the view in `{name}` holds an `id`, `{tag.get('id')}`, which two copies share"
            yield Fault(tag, why, INSIDE)
        for mark, said in _NOT_IN_A_VIEW.items():
            if tag.has(mark):
                why = (
                    f"the view in `{name}` holds {said}, which is the page's and stands outside it"
                )
                yield Fault(tag, why, INSIDE)
    if not view.has(marks.FLAT):
        around = [each for each in view.holders() if each.has(marks.VIEW) and each.has(marks.FLAT)]
        if around:
            why = (
                f"the view in `{name}` is not flat, `{marks.FLAT}`, and the one in "
                f"`{view_called(around[0])}`, which holds it, says that it is"
            )
            yield Fault(view, why, INSIDE)


def _one_drawing_a_code(marked: Marks) -> Iterator[Fault]:
    """Each view whose code an earlier one of the page has with another drawing (DEC-008 point
    1)."""
    first: dict[str, Tag] = {}
    for view in marked.views:
        code = view.get(marks.VIEW) or ""
        earlier = first.setdefault(code, view)
        if _drawing(marked, view) != _drawing(marked, earlier):
            why = (
                f"the views in `{view_called(earlier)}` and `{view_called(view)}` have one code, "
                f"`{code}`, and differ: a drawing of its own takes a letter of its own"
            )
            yield Fault(view, why, VIEW)


def _drawing(marked: Marks, view: Tag) -> tuple[dict[str, str], str]:
    """What `view` draws, whatever size it stands at."""
    own = {name: value for name, value in view.attributes.items() if name not in _SIZES}
    return own, marked.page.text[view.opened : view.end]


def _contained(part: Tag, asked: Asked) -> Iterator[Fault]:
    """Where `part` stands in a view and shows an element neither the view's own nor contained by
    it."""
    view = part.around(marks.VIEW)
    if view is None:
        return
    own, shows = marks.element_of(view), marks.shown(part)
    holder, element = asked.held.get(own or 0), asked.held.get(shows or 0)
    if holder is None or element is None or element.number in holder.branch:
        return
    yield Fault(
        part,
        f"the part `{called(part)}` shows `{element}`, which `{holder}`, whose view it stands in, "
        f"does not contain: draw it as a view of its own, on the page",
        INSIDE,
    )
