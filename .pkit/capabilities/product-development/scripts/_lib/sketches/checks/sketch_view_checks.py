"""What is wrong with a view on a sketch's page, and with what stands in it (DEC-008 points 1, 2, 5
and 8): a view that is not right inside its part, or not of its part's element; a code that is not
made of the request's number and its own element's; one code on two drawings; what is the page's and
stands in a view; a part in it that shows an element neither its own, nor contained
nor taken over by it (DEC-021 point 3); and a view
that is not flat inside one that says it is. A view that is kept, or carried from the version
redrawn, keeps its code, and `sketch_carried_checks` holds it to its drawing there. How a view names
its classes and animations is `sketch_view_names`'."""

from __future__ import annotations

from collections.abc import Iterator

from _lib.common import ids
from _lib.common.markup import Tag
from _lib.sketches import sketch_marks as marks
from _lib.sketches.checks.sketch_faults import INSIDE, VIEW, Fault
from _lib.sketches.requests.sketch_asked import Asked
from _lib.sketches.sketch_marks import Marks, called, view_called

#: What only the page draws, so no view may hold it, by the attribute that marks it.
_NOT_IN_A_VIEW = {
    marks.LABEL: "a label",
    marks.ANNOTATION: "an annotation",
    marks.NOTE: "a behaviour note",
    marks.FRAME: "a frame",
    marks.FRAME_EDGE: "a frame's edge",
    marks.CAPTION: "a frame's caption",
}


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
    if code.request != asked.number and not asked.carries(given):
        right = ids.ViewCode(asked.number, code.element, code.letter)
        nor = f", not in version {asked.redraw.version}" if asked.redraw is not None else ""
        why = f"the view in `{name}` has the code `{given}`, of another request{nor} and not kept"
        yield Fault(view, f"{why}: name it `{right}`", VIEW)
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
        if marks.drawing_of(marked.page, view) != marks.drawing_of(marked.page, earlier):
            why = (
                f"the views in `{view_called(earlier)}` and `{view_called(view)}` have one code, "
                f"`{code}`, and differ: a drawing of its own takes a letter of its own"
            )
            yield Fault(view, why, VIEW)


def _contained(part: Tag, asked: Asked) -> Iterator[Fault]:
    """Where `part` stands in a view and shows an element neither the view's own, nor contained nor
    taken over by it; or is drawn, at any depth, as a part of an element that is a kind of another,
    or holds one, and does not have it."""
    element = asked.held.get(marks.shown(part) or 0)
    if element is None:
        return
    drawn_here = (asked.held.get(number) for number in _drawn_as_a_part_of(part, asked))
    given_up = next((each for each in drawn_here if each and element.number in each.without), None)
    if given_up is not None:
        yield Fault(
            part,
            f"the part `{called(part)}` shows `{element}`, which `{given_up}`, which it is "
            f"drawn in, does not take over: draw what that has in place of it, or leave it out",
            INSIDE,
        )
        return
    view = part.around(marks.VIEW)
    if view is None or asked.carries(view.get(marks.VIEW)):
        return
    holder = asked.held.get(marks.element_of(view) or 0)
    if holder is None or element.number in holder.may_show:
        return
    yield Fault(
        part,
        f"the part `{called(part)}` shows `{element}`, which `{holder}`, whose view it stands in, "
        f"does not contain: draw it as a view of its own, on the page",
        INSIDE,
    )


def _drawn_as_a_part_of(part: Tag, asked: Asked) -> Iterator[int]:
    """The number of each element `part` is drawn as a part of, the nearest first: by a view around
    it, or by a part that only groups it, save in a view that is carried."""
    inside: Tag | None = None
    for holder in part.holders():
        if holder.has(marks.VIEW):
            inside = holder
            number = marks.element_of(holder)
            view = holder
        elif holder.has(marks.PART) and (inside is None or marks.view_in(holder) is not inside):
            number = marks.shown(holder)
            view = holder.around(marks.VIEW)
        else:
            continue
        if number is not None and (view is None or not asked.carries(view.get(marks.VIEW))):
            yield number
