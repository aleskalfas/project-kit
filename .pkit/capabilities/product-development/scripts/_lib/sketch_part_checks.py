"""What is wrong in how a sketch's page draws the elements its request asks for (DEC-007 points 2
and 8; DEC-008 point 8): a thing drawn outside every part, annotation and ground; a part or a label
that shows no element it may; a part's name that is not its element's; a label that does not read as
its element; and an element the request names that no part, or no view, shows. An element is told by
its number, and its present name must go with it."""

from __future__ import annotations

from collections.abc import Iterator

from _lib import elements, ids
from _lib import sketch_marks as marks
from _lib.markup import Tag
from _lib.sketch_asked import Asked, Element
from _lib.sketch_faults import LABEL, MISSING, NAME, PART, UNMARKED, Fault
from _lib.sketch_marks import Marks, called

#: The tags that draw nothing where they stand.
_DRAWS_NOTHING = frozenset(
    ("head", "script", "style", "template", "meta", "link", "base", "title", "desc", "metadata")
) | {
    *("defs", "symbol", "clippath", "mask", "pattern", "marker", "filter"),
    *("lineargradient", "radialgradient"),
    *("animate", "animatetransform", "animatemotion", "set"),
}

#: The tags that only hold others in the drawing.
_HOLDS = frozenset(("g", "a", "switch"))

#: What marks a thing that may be drawn on the page itself, whatever it holds. A part with no name
#: is still one, and is found as that.
_MARKS = (
    *(marks.PART, marks.ELEMENT, marks.VIEW, marks.LABEL, marks.ANNOTATION, marks.NOTE),
    marks.TITLE,
)


def faults(marked: Marks, asked: Asked) -> Iterator[Fault]:
    """Each fault in how the page draws and names what is asked."""
    yield from _unmarked(marked)
    yield from _parts(marked, asked)
    yield from _names(marked, asked)
    yield from _labels(marked, asked)
    yield from _missing(marked, asked)


# --- drawn outside the parts ------------------------------------------------------------------


def _unmarked(marked: Marks) -> Iterator[Fault]:
    """Each thing drawn outside a part, an annotation, a note, a label, the title, a frame's edge or
    caption and the one ground of its scene."""
    holds_the_drawing = set(marked.drawing.holders())
    grounded: set[Tag | None] = set()

    def beside(tag: Tag) -> Iterator[Fault]:
        if tag.name != "html" and any(isinstance(each, str) and each.strip() for each in tag.held):
            yield Fault(tag, "words stand on the page beside its drawing", UNMARKED)
        for each in tag.tags:
            if each is marked.drawing:
                yield from within(each)
            elif each in holds_the_drawing:
                yield from beside(each)
            elif each.name not in _DRAWS_NOTHING:
                yield Fault(
                    each, f"a `{each.name}` stands on the page beside its drawing", UNMARKED
                )

    def within(tag: Tag) -> Iterator[Fault]:
        for each in tag.tags:
            if each.name in _DRAWS_NOTHING or any(each.has(mark) for mark in _MARKS):
                continue
            frame = marks.frame_of(each)
            if each.has(marks.GROUND):
                if frame in grounded:
                    where = "its frame" if frame is not None else "the sketch"
                    yield Fault(each, f"{where} has one ground already", UNMARKED)
                grounded.add(frame)
            elif frame is not None and (each.has(marks.FRAME_EDGE) or each.has(marks.CAPTION)):
                continue
            elif each.name in _HOLDS:
                yield from within(each)
            else:
                yield Fault(
                    each,
                    f"a `{each.name}` is drawn outside every part, annotation and ground: draw it "
                    f"in the part it belongs to",
                    UNMARKED,
                )

    for whole in marked.page.root.tags:
        if whole.name == "html":
            yield from beside(whole)


# --- the element a part or a label shows --------------------------------------------------------


def _parts(marked: Marks, asked: Asked) -> Iterator[Fault]:
    for tag in marked.drawing.all():
        if tag.has(marks.PART):
            if not tag.get(marks.PART):
                yield Fault(tag, f"a part has no name, `{marks.PART}`", PART)
            yield from _shows(tag, f"the part `{called(tag)}`", asked, PART)
        elif tag.has(marks.ELEMENT) and not tag.has(marks.LABEL):
            shows = tag.get(marks.ELEMENT)
            yield Fault(tag, f"what shows `{shows}` has no name, `{marks.PART}`", PART)


def _shows(tag: Tag, what: str, asked: Asked, label: str) -> Iterator[Fault]:
    """What is wrong with the element `tag`, a part or a label, says it shows."""
    given = tag.get(marks.ELEMENT)
    named = ids.read_drawn(given or "")
    if named is None:
        why = f"`{given}` is no element's number and name" if given else "it has none"
        yield Fault(
            tag,
            f"{what} names no element in `{marks.ELEMENT}`: {why}, such as `el-004-spares-drawer`",
            label,
        )
        return
    number, name = named
    element = asked.held.get(number)
    if element is None:
        yield Fault(tag, f"{what} shows `{given}`, and the product holds no such element", label)
        return
    if name != element.name:
        yield Fault(tag, f"{what} shows `{given}`, which is now named `{element}`", label)
    if element.retired:
        yield Fault(tag, f"{what} shows `{element}`, which is retired", label)
    if number not in asked.brought:
        yield Fault(tag, f"{what} shows `{element}`, which the request does not bring", label)


# --- a part's name ------------------------------------------------------------------------------


def _names(marked: Marks, asked: Asked) -> Iterator[Fault]:
    """Each part whose name is not its element's, with its number where the element is shown more
    than once, or stands twice, in its scene: a view, else a frame, else the sketch."""
    scenes: dict[Tag | None, list[Tag]] = {}
    for part in marked.parts:
        scenes.setdefault(part.around(marks.VIEW) or marks.frame_of(part), []).append(part)
    for parts in scenes.values():
        yield from _in_a_scene(parts, asked)


def _in_a_scene(parts: list[Tag], asked: Asked) -> Iterator[Fault]:
    taken: set[str] = set()
    showings: dict[Element, list[tuple[int, Tag]]] = {}
    for part in parts:
        name = part.get(marks.PART)
        element = asked.held.get(marks.shown(part) or 0)
        if not name or element is None:
            continue
        if name in taken:
            yield Fault(part, f"two parts are named `{called(part)}`", NAME)
            continue
        taken.add(name)
        showing = _showing(name, element.name)
        if showing is None:
            yield Fault(
                part,
                f"the part `{called(part)}` shows `{element}`, and takes its name, "
                f"`{element.name}`, with `-2`, `-3` and so on for each further showing",
                NAME,
            )
            continue
        showings.setdefault(element, []).append((showing, part))
    for element, found in showings.items():
        for place, (showing, part) in enumerate(sorted(found, key=lambda each: each[0]), 1):
            if showing != place:
                right = element.name if place == 1 else f"{element.name}-{place}"
                yield Fault(
                    part,
                    f"the part `{called(part)}` is showing {place} of `{element}` there, and is "
                    f"named `{right}`",
                    NAME,
                )


def _showing(name: str, element: str) -> int | None:
    """Which showing of the element named `element` a part named `name` is, from 1, or None where
    the name is not that element's."""
    if name == element:
        return 1
    if not name.startswith(f"{element}-"):
        return None
    showing = marks.number(name.removeprefix(f"{element}-"))
    return showing if showing != 1 else None


# --- labels -------------------------------------------------------------------------------------


def _labels(marked: Marks, asked: Asked) -> Iterator[Fault]:
    for label in marked.labels:
        what = f'the label "{label.words}"'
        yield from _shows(label, what, asked, LABEL)
        number = marks.shown(label)
        element = asked.held.get(number or 0)
        if element is None:
            continue
        if elements.alike(label.words) != elements.alike(element.name):
            reads = element.name.replace("-", " ")
            yield Fault(label, f'{what} names `{element}`, and reads "{reads}"', LABEL)
        frame = marks.frame_of(label)
        if not any(
            marks.shown(part) == number and marks.frame_of(part) is frame for part in marked.parts
        ):
            there = "no part of its frame shows it" if frame is not None else "no part shows it"
            yield Fault(label, f"{what} names `{element}`, and {there}", LABEL)


# --- what is asked for and not shown --------------------------------------------------------------


def _missing(marked: Marks, asked: Asked) -> Iterator[Fault]:
    """Each element the request names that no part shows, or that only parts holding no view of it,
    and standing in no other's, do."""
    for number in asked.named:
        shown = [part for part in marked.parts if marks.shown(part) == number]
        if not shown:
            why = "no part shows it"
        elif not any(_by_a_view(part, number) for part in shown):
            why = f"no view shows it: the part `{called(shown[0])}` holds none of it"
        else:
            continue
        yield Fault(
            marked.drawing, f"the request asks for `{asked.held[number]}`, and {why}", MISSING
        )


def _by_a_view(part: Tag, number: int) -> bool:
    view = marks.view_in(part)
    return part.around(marks.VIEW) is not None or (
        view is not None and marks.element_of(view) == number
    )
