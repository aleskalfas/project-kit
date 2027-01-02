"""What a sketch request asks a sketcher to draw, as plain values the check of a page reads: the
request's number and kind, the elements it names and those they bring, as the element tree now
stands or as it stood when a page was saved, those to be changed or drawn afresh, its annotations
and behaviour notes by their numbers, and the numbers of the frames it tells of; the views a page
may carry unchanged, the kept ones and those of a version it redraws, each with why it may not where
so; and, where it draws a sketch again, the names its parts keep and the sketch's notes (DEC-007
points 2 and 5; DEC-008 points 4 and 7). An element is told by its number throughout (point 3)."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.reading import as_text
from _lib.records import kinds
from _lib.records.elements import element_values, elements
from _lib.records.elements.element_values import Element
from _lib.sketches import drawn_on, sketch_versions, sketches
from _lib.sketches.drawn_on import Known
from _lib.sketches.kept_views import may_stand
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.sketches import Part


@dataclass(frozen=True)
class Note:
    """A behaviour note: its number, its words, and the numbers of the elements it names."""

    number: int
    words: str
    elements: tuple[int, ...]


@dataclass(frozen=True)
class Redraw:
    """What a request that draws a sketch again asks of the `version` it redraws: the codes of the
    `views` that version places, whether the drawing is in the new style, and the name each
    element's parts were first drawn under in the sketch, by its number."""

    version: int
    views: frozenset[str]
    new_style: bool
    names: Mapping[int, str]


@dataclass(frozen=True)
class Asked:
    """What a request asks: its number, whether for a storyboard, the numbers of the elements it
    names and of all those bring, the numbers of its annotations, the notes to draw, the numbers of
    the `frames` of a storyboard it says what happens in, every element
    the product holds, by its number, the numbers of those to be drawn `anew`, changed or afresh,
    what it asks of the version it redraws, None for a new sketch, the numbers of the sketch's notes
    that are set aside, and each view a page may carry, by its code, those of the version redrawn
    and those kept, retired ones among them, with why this one may not carry it, None where it
    may."""

    number: int
    storyboard: bool
    named: tuple[int, ...]
    brought: frozenset[int]
    annotations: tuple[int, ...]
    notes: tuple[Note, ...]
    held: Mapping[int, Element]
    anew: frozenset[int] = frozenset()
    redraw: Redraw | None = None
    aside: frozenset[int] = frozenset()
    frames: tuple[int, ...] = ()
    views: Mapping[str, str | None] = field(default_factory=dict)

    def carries(self, code: str | None) -> bool:
        """Whether the view whose code is `code` is a kept one or stands in the version redrawn, and
        so is carried as it was drawn there."""
        return code in self.views

    def redraws(self, code: str | None) -> bool:
        """Whether the view whose code is `code` stands in the version redrawn."""
        return self.redraw is not None and code in self.redraw.views

    def part_name(self, element: Element) -> str:
        """The name the parts showing `element` take, but for what a further showing adds: the one
        they were first drawn under in the sketch, or its present one."""
        first = self.redraw.names.get(element.number) if self.redraw is not None else None
        return first or element.name


def read(held: Holdings, product: str, data: Mapping[str, Any]) -> Asked:
    """What the request `data` of `product` asks, as the files `held` stand."""
    sketch = sketch_versions.redrawn(held, data)
    earlier = sketches.versions(sketch.data) if sketch is not None else []
    gone = frozenset(sketch_versions.aside(sketch.data)) if sketch is not None else frozenset()
    return _asked(held, product, data, earlier, gone)


def _asked(
    held: Holdings,
    product: str,
    data: Mapping[str, Any],
    earlier: Sequence[Mapping[str, Any]],
    gone: frozenset[int],
) -> Asked:
    """What the request `data` of `product` asks, where its sketch has the versions `earlier`, and
    the notes whose numbers are `gone` are set aside."""
    noted = [note for _, note in sketch_versions.notes(held, earlier)] + requests.notes(data)
    tree = element_values.of_product(held, product)
    named = _numbers(kinds.DRAWS.ids(data))
    number = element_values.number(str(data["id"]))
    anew = frozenset(_numbers(requests.drawn_anew(data)))
    return Asked(
        number=number,
        storyboard=sketch_versions.purpose(held, data).get(requests.KIND) == requests.STORYBOARD,
        named=named,
        brought=frozenset().union(*(tree[each].may_show for each in named if each in tree)),
        annotations=tuple(_given(each) for each in requests.annotations(data)),
        notes=tuple(
            Note(
                _given(note),
                as_text(note.get(requests.WORDS)) or "",
                _numbers(kinds.INVOLVES.ids(note)),
            )
            for note in noted
            if _given(note) not in gone
        ),
        held=tree,
        anew=anew,
        redraw=_redraw(data, earlier),
        aside=gone,
        frames=tuple(_given(each) for each in requests.frames(data)),
        views=carried(drawn_on.known(held, product), tree, anew, number, earlier),
    )


def carried(
    views: Known,
    tree: Mapping[int, Element],
    anew: Collection[int],
    request: int,
    earlier: Sequence[Mapping[str, Any]],
) -> dict[str, str | None]:
    """Each view a page drawn for the request numbered `request` may carry, by its code, those the
    last of the versions `earlier` places and those kept, with why it may not where that is so: one
    that shows an element to be drawn `anew`, or that may stand in no new version. One drawn for
    this very request, and kept since, is none it carried."""
    last = sketches.parts(earlier[-1]) if earlier else []
    placed = {part.view: last for part in last if part.view is not None}
    for code, view in views.kept.items():
        drawn_for = ids.read_view_code(code)
        if drawn_for is not None and drawn_for.request != request:
            placed.setdefault(code, sketches.parts(view.data))

    def why_not(code: str, drawn: Sequence[Part]) -> str | None:
        for number in sorted(anew):
            if code in sketches.showing_views(drawn, number):
                named = tree.get(number) or ids.drawn_number(number)
                return f"it shows `{named}`, which the request asks to be drawn anew"
        return may_stand.why_not(code, drawn, tree, views)

    return {code: why_not(code, drawn) for code, drawn in placed.items()}


def _redraw(data: Mapping[str, Any], earlier: Sequence[Mapping[str, Any]]) -> Redraw | None:
    """What the request `data` asks of the last of the versions `earlier`, None where there is
    none."""
    if not earlier:
        return None
    last = earlier[-1]
    number = last.get(requests.NUMBER)
    return Redraw(
        version=number if isinstance(number, int) else len(earlier),
        views=frozenset(part.view for part in sketches.parts(last) if part.view is not None),
        new_style=data.get(requests.NEW_STYLE) is True,
        names=sketch_versions.first_names(earlier),
    )


def when_saved(
    held: Holdings,
    product: str,
    data: Mapping[str, Any],
    sketch: Mapping[str, Any],
    index: int,
    at: datetime,
) -> Asked:
    """What the request `data` of `product` asked when the version of `sketch` at `index` was saved
    from it, at the moment `at`: each element with the name it had then, retired only where it was
    then, and brought where the start the page was drawn from brought it; and the sketch's notes
    set aside only where they were by then. So a rename, a retirement, a move, a note set aside or a
    later version changes nothing a saved page is held to (DEC-002 point 11)."""
    then = {
        element_values.number(element_id): (
            elements.name_at(record.data, at),
            elements.retired_before(record.data, at),
        )
        for element_id, record in elements.of_product(held, product).items()
    }
    gone = frozenset(sketch_versions.aside(sketch, before=at))
    now = _asked(held, product, data, sketches.versions(sketch)[:index], gone)
    return replace(
        now,
        brought=requests.numbers_brought(requests.start_before(data, at)),
        held={
            number: replace(
                element,
                name=then[number][0],
                retired=then[number][1],
                former=element.former | {element.name},
            )
            for number, element in now.held.items()
        },
    )


def _given(entry: Mapping[str, Any]) -> int:
    """The number the annotation or the note `entry` keeps, none being 0, which no page gives."""
    number = entry.get(requests.NUMBER)
    return number if isinstance(number, int) else 0


def _numbers(element_ids: list[str]) -> tuple[int, ...]:
    return tuple(element_values.number(each) for each in element_ids)
