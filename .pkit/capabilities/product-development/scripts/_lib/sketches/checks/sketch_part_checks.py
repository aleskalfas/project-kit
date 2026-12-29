"""What is wrong in how a sketch's page draws the elements its request asks for (DEC-007 points 2
and 8; DEC-008 points 2 and 8): a thing drawn outside every part, annotation and ground; a part or a
label that shows no element it may; a part on the page itself that draws its element in no view; a
part's name that is not its element's; a label that does not read as its element; and an element the
request names that no part, or no view, shows. An element is told by its number, and its present
name must go with it. A view carried unchanged, a kept one or one of the version redrawn, keeps the
names it was drawn with, and a part keeps the name its element was first drawn under in the sketch
(DEC-007 points 2 and 8). On a saved page, what concerns views is left out, and what the request
asked is read as it stood then (DEC-002 point 11)."""

from __future__ import annotations

from collections.abc import Collection, Iterator

from _lib.common import ids
from _lib.common.markup import Tag
from _lib.records.elements import elements
from _lib.records.elements.element_values import Element
from _lib.sketches import sketch_marks as marks
from _lib.sketches.checks.sketch_faults import LABEL, MISSING, NAME, PART, UNMARKED, Fault
from _lib.sketches.requests.sketch_asked import Asked
from _lib.sketches.sketch_marks import Marks, called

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

#: What a part may hold beside its element's drawing, and so says nothing of what it draws.
_BESIDE_ITS_DRAWING = (
    *(marks.LABEL, marks.ANNOTATION, marks.NOTE, marks.TITLE),
    *(marks.GROUND, marks.FRAME_EDGE, marks.CAPTION),
)


def faults(marked: Marks, asked: Asked) -> Iterator[Fault]:
    """Each fault in how the page draws and names what is asked."""
    yield from in_a_saved(marked, asked)
    yield from _without_a_view(marked, asked)
    yield from _shown_by_no_view(marked, asked)


def in_a_saved(marked: Marks, asked: Asked) -> Iterator[Fault]:
    """Those of `faults` that a saved page is held to again."""
    yield from _unmarked(marked)
    yield from _parts(marked, asked)
    yield from _names(marked, asked)
    yield from _labels(marked, asked)
    yield from _missing(marked, asked)


def not_yet_brought(marked: Marks, asked: Asked, brought: Collection[int]) -> Iterator[Fault]:
    """Each part that shows an element the request brings now and did not when the sketcher was
    started, whose numbers are `brought`: the start kept neither its words, which the page's outline
    shows, nor its fingerprints, which the sketch would rest on (DEC-008 point 7)."""
    for part in marked.parts:
        number = marks.shown(part)
        if number in asked.brought and number not in brought:
            yield Fault(
                part,
                f"the part `{called(part)}` shows `{asked.held[number]}`, which the request brings "
                f"only since the sketcher was started: record a start again, `pkit product sketch "
                f"request record-start`, so that what it was drawn from is kept",
                PART,
            )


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
    if _carried(tag, asked):
        if name != element.name and name not in element.former:
            yield Fault(tag, f"{what} shows `{given}`, and `{element}` was never so named", label)
        return
    if name != element.name:
        yield Fault(tag, f"{what} shows `{given}`, and that element is named `{element}`", label)
    if element.retired:
        yield Fault(tag, f"{what} shows `{element}`, which is retired", label)
    if number not in asked.brought:
        yield Fault(tag, f"{what} shows `{element}`, which the request does not bring", label)


def _carried(tag: Tag, asked: Asked) -> bool:
    """Whether `tag` stands in a view that is kept or of the version redrawn, which
    `sketch_carried_checks` holds to its drawing there."""
    return any(asked.carries(each.get(marks.VIEW)) for each in tag.holders())


# --- what a part on the page itself holds ---------------------------------------------------------


def _without_a_view(marked: Marks, asked: Asked) -> Iterator[Fault]:
    """Each part that stands on the page itself and neither holds a view nor only groups other parts
    (DEC-008 point 2). One whose element it may not show is found as that alone, since which view it
    needs is open until it shows another; what is wrong with a view it holds, `sketch_view_checks`
    finds."""
    for part in marked.parts:
        element = asked.held.get(marks.shown(part) or 0)
        if element is None or element.retired or element.number not in asked.brought:
            continue
        if _in_a_view(part) or _holds_a_view(part) or _only_groups(part):
            continue
        held = list(_drawn_in(part))
        own = next((each for each in held if not _is_a_part(each)), None)
        may_group = any(map(_is_a_part, held)) and element.number not in asked.named
        draws = f"draws a `{own.name}` of its own" if own is not None else "holds nothing drawn"
        or_else = ", or leave only the parts in it" if may_group else ""
        yield Fault(
            part,
            f"the part `{called(part)}` {draws}, and no view of `{element}`: draw `{element}` as a "
            f"view, one `svg` with `{marks.VIEW}`, right inside the part{or_else}",
            PART,
        )


def _in_a_view(part: Tag) -> bool:
    return part.around(marks.VIEW) is not None


def _holds_a_view(part: Tag) -> bool:
    """Whether `part` holds a view that no part inside it does, right inside it or not."""
    return any(each.has(marks.VIEW) and each.around(marks.PART) is part for each in part.all())


def marks_beside(part: Tag) -> bool:
    """Whether `part` holds a view and, beside it, marks of its element that only its scene has
    (DEC-008 point 2)."""
    return marks.view_in(part) is not None and any(
        not each.has(marks.VIEW) and not _is_a_part(each) for each in _drawn_in(part)
    )


def _only_groups(part: Tag) -> bool:
    """Whether `part` holds other parts, and nothing drawn beside them."""
    held = list(_drawn_in(part))
    return bool(held) and all(map(_is_a_part, held))


def _drawn_in(tag: Tag) -> Iterator[Tag]:
    """Each part and each other thing drawn that `tag` holds, right inside it or through tags that
    only hold others."""
    for each in tag.tags:
        if each.name in _DRAWS_NOTHING or any(each.has(mark) for mark in _BESIDE_ITS_DRAWING):
            continue
        if each.name in _HOLDS and not _is_a_part(each) and not each.has(marks.VIEW):
            yield from _drawn_in(each)
        else:
            yield each


def _is_a_part(tag: Tag) -> bool:
    """Whether `tag` is marked as a part, with a name or, wrongly, without one."""
    return tag.has(marks.PART) or tag.has(marks.ELEMENT)


# --- a part's name ------------------------------------------------------------------------------


def _names(marked: Marks, asked: Asked) -> Iterator[Fault]:
    """Each part whose name is not its element's, with its number where the element is shown more
    than once, or stands twice, in its scene: a view, else a frame, else the sketch."""
    scenes: dict[Tag | None, list[Tag]] = {}
    for part in marked.parts:
        if not _carried(part, asked):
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
        right = asked.part_name(element)
        showing = _which_showing(name, right)
        if showing is None:
            its = "its name" if right == element.name else "the name it was first drawn under"
            yield Fault(
                part,
                f"the part `{called(part)}` shows `{element}`, and takes {its}, `{right}`, with "
                f"`-2`, `-3` and so on for each further showing",
                NAME,
            )
            continue
        showings.setdefault(element, []).append((showing, part))
    for element, found in showings.items():
        for place, (showing, part) in enumerate(sorted(found, key=lambda each: each[0]), 1):
            if showing != place:
                name = asked.part_name(element)
                right = name if place == 1 else f"{name}-{place}"
                yield Fault(
                    part,
                    f"the part `{called(part)}` is showing {place} of `{element}` there, and is "
                    f"named `{right}`",
                    NAME,
                )


def _which_showing(name: str, element: str) -> int | None:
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
    """Each element the request names that no part shows."""
    for number in asked.named:
        if not _showing(marked, number):
            yield _asked_for(marked, asked, number, "no part shows it")


def _shown_by_no_view(marked: Marks, asked: Asked) -> Iterator[Fault]:
    """Each element the request names that is shown only by parts of the page itself that group
    others. A part that shows it and fails to in any other way is found itself."""
    for number in asked.named:
        shown = _showing(marked, number)
        if shown and all(_only_groups(part) and not _in_a_view(part) for part in shown):
            why = f"no view shows it: the part `{called(shown[0])}` only groups other parts"
            yield _asked_for(marked, asked, number, why)


def _showing(marked: Marks, number: int) -> list[Tag]:
    """The parts that show the element numbered `number`."""
    return [part for part in marked.parts if marks.shown(part) == number]


def _asked_for(marked: Marks, asked: Asked, number: int, why: str) -> Fault:
    named = asked.held.get(number) or ids.drawn_number(number)
    return Fault(marked.drawing, f"the request asks for `{named}`, and {why}", MISSING)
