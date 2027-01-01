"""What a request that draws a sketch again holds, worked out from the version it redraws and from
what the person gives (product-development DEC-007 point 5; DEC-008 point 4): the annotations of the
request that version fulfilled, but those dropped, each with its number, and those added; the notes
it adds, the sketch's others being brought unasked; and an answer to each reason the sketch needs a
look, whether the drawing changes for it or still holds. Each refusal is made here, when it is
written. How each element is drawn is `sketch_anew_writes`'."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.writes import Refused
from _lib.records import kinds, look
from _lib.records.elements import element_values, elements
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches import drawn_on, sketch_looks, sketch_versions, sketches
from _lib.sketches.requests import sketch_anew_writes, sketch_drawable, sketch_request_writes
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.sketch_looks import Reason

#: The flags that answer a reason the sketch needs a look, by what they answer.
ANSWERS = {requests.CHANGES: "changes-for", requests.HOLDS: "still-holds"}


def version_to_redraw(sketch_id: str, sketch: Mapping[str, Any], given: int) -> Mapping[str, Any]:
    """The version `given` of the sketch `sketch`. Raises Refused where the sketch is set aside, or
    that is not its latest."""
    if sketches.is_set_aside(sketch):
        raise Refused(
            f"the sketch `{sketch_id}` is set aside, and takes no new version: take it up again "
            f"first, `pkit product sketch take-up {sketch_id}`"
        )
    latest = sketches.latest(sketch)
    number = latest.get(requests.NUMBER)
    if number != given:
        raise Refused(
            f"version {given} of `{sketch_id}` is not its latest, `"
            f"{ids.version_cited(sketch_id, number)}`: look at that one, and redraw it"
        )
    return latest


def annotations(
    held: Holdings,
    product: str,
    sketch: Mapping[str, Any],
    dropped: Collection[int],
    added: Sequence[str],
) -> list[dict[str, Any]]:
    """The annotations of the request the latest version of `sketch` fulfilled, but those whose
    numbers are `dropped`, then those `added`, each under a number no request of the sketch used.
    Raises Refused for one dropped that it does not hold."""
    request = sketches.request_of(held, sketches.latest(sketch))
    had = requests.annotations(request.data) if request is not None else []
    numbers = {each.get(requests.NUMBER) for each in had}
    for number in dropped:
        if number not in numbers:
            listed = ", ".join(str(each) for each in numbers) or "none"
            raise Refused(f"the sketch draws no annotation {number} to drop: it draws {listed}")
    first = sketch_versions.next_number(held, product, sketch, requests.ANNOTATIONS)
    return [
        *(dict(each) for each in had if each.get(requests.NUMBER) not in dropped),
        *sketch_request_writes.annotations(added, first),
    ]


def notes(
    held: Holdings,
    product: str,
    sketch: Mapping[str, Any],
    added: Sequence[Sequence[str]],
    brought: Collection[str],
) -> list[dict[str, Any]]:
    """The behaviour notes `added`, each under a number no request of `sketch` used. Raises Refused
    as `sketch_request_writes.notes` does, and where a note the sketch brings names an element that
    is not among `brought`, those the request brings."""
    sketch_id = str(sketch["id"])
    for note in sketch_versions.standing_notes(held, sketch):
        for element_id in kinds.INVOLVES.ids(note):
            gone = sketch_drawable.not_brought(held, element_id, brought)
            if gone is not None:
                cited = ids.sketch_note_cited(sketch_id, note[requests.NUMBER])
                raise Refused(
                    f"the sketch's note `{cited}`, {quoted(note.get(requests.WORDS, ''))}, names "
                    f"`{element_id}`, which {gone}: set the note aside first, `pkit product sketch "
                    f"note set-aside {cited}`, or have the element drawn, `--elements`"
                )
    first = sketch_versions.next_number(held, product, sketch, requests.NOTES)
    return sketch_request_writes.notes(held, product, added, brought, first)


# --- the person's answer to each reason the sketch needs a look ---------------------------------


def looks(
    held: Holdings,
    product: str,
    sketch: Mapping[str, Any],
    given: Mapping[str, Sequence[str]],
    content: Mapping[str, Any],
) -> list[dict[str, Any]]:
    """The answer to each reason `sketch` needs a look, from the names of the reasons `given` by
    their answer. Raises Refused where one is left unanswered, answered both ways or not there;
    where the drawing is said to hold though no new version may show it so; and where it is said to
    change for an element's words and `content`, the request so far, asks no change of it."""
    found = {each.name: each for each in sketch_looks.reasons(held, sketch)}
    answers: dict[str, str] = {}
    for answer, names in given.items():
        for name in names:
            if name not in found:
                listed = ", ".join(f"`{each}`" for each in found) or "none"
                raise Refused(
                    f"the sketch needs no look for `{name}`: the reasons it needs one are {listed}"
                )
            if answers.setdefault(name, answer) != answer:
                raise Refused(
                    f"`{name}` is said both to change the drawing and to leave it: do one"
                )
    left = [each for name, each in found.items() if name not in answers]
    if left:
        flags = " or ".join(f"`--{each}`" for each in ANSWERS.values())
        raise Refused(
            f"the sketch needs a look, so say of each reason, by its name, whether the drawing "
            f"changes for it or still holds, {flags}: {'; '.join(each.said() for each in left)}"
        )
    for name, answer in answers.items():
        if answer == requests.HOLDS:
            _may_hold(held, product, sketch, found[name])
        else:
            _is_asked_for(held, product, sketch, found[name], content)
    return [each.as_answered(answers[name]) for name, each in found.items()]


def _may_hold(held: Holdings, product: str, sketch: Mapping[str, Any], reason: Reason) -> None:
    """Refuse to say that the drawing still holds for `reason` where no new version may show it so:
    a view it shows is retired, or an element it shows is, or stands in a view of an element that
    neither contains it nor takes it over any longer (DEC-008 point 7)."""
    if reason.of == requests.PLACE and isinstance(reason.about, int):
        may = _may_stay_in_place(held, product, sketch, reason, reason.about)
    elif reason.of == requests.RETIRED:
        may = reason.about not in drawn_on.drawing(sketch).views
    else:
        may = True
    if not may:
        raise Refused(
            f"no new version may show it as it stands, so the drawing changes for {reason.said()}: "
            f"`--{ANSWERS[requests.CHANGES]} {reason.name}`"
        )


def _may_stay_in_place(
    held: Holdings, product: str, sketch: Mapping[str, Any], reason: Reason, number: int
) -> bool:
    """Whether the element numbered `number`, whose place changed, still stands where the sketch
    shows it: it was moved, or whether it is taken over changed, and each element in whose view it
    stands contains it or takes it over."""
    tree = element_values.of_product(held, product)
    if number not in tree or reason.look.why not in (look.MOVED, look.TAKEN_OVER):
        return False
    drawn = sketches.parts(sketches.latest(sketch))
    return all(
        each in tree and number in tree[each].may_show for each in sketches.holders(drawn, number)
    ) and not any(
        number in tree[each].without
        for each in sketches.drawn_within(drawn, number)
        if each in tree
    )


def _is_asked_for(
    held: Holdings,
    product: str,
    sketch: Mapping[str, Any],
    reason: Reason,
    content: Mapping[str, Any],
) -> None:
    """Refuse to say that the drawing changes for `reason` where `content`, the request so far, asks
    for nothing that would change it, since the views it is about would then stand unchanged."""
    if reason.of == requests.WORDS and isinstance(reason.about, int):
        _element_is_asked_for(held, product, reason, reason.about, content)
    elif reason.of == requests.RETIRED:
        _view_is_asked_for(held, product, sketch, reason, content)


def _element_is_asked_for(
    held: Holdings, product: str, reason: Reason, number: int, content: Mapping[str, Any]
) -> None:
    """Refuse where the request asks no change of the element numbered `number`, which it brings."""
    record = elements.by_number(held, product)[number]
    element_id = str(record.data["id"])
    if element_id in requests.drawn_anew(content):
        return
    if sketch_drawable.not_brought(held, element_id, requests.brought(held, product, content)):
        return
    raise Refused(
        f"the drawing is said to change for `{reason.name}`, and the request asks for no change of "
        f"`{element_id}`: say what changes, `--change`, or have it drawn anew, `--afresh`"
    )


def _view_is_asked_for(
    held: Holdings,
    product: str,
    sketch: Mapping[str, Any],
    reason: Reason,
    content: Mapping[str, Any],
) -> None:
    """Refuse where the retired view `reason` is about stands in the sketch and the request says
    nothing of its element, though no other view of it is kept; and where the sketch only shows
    views that followed it, and the request asks no change of one of them."""
    code, drawn = str(reason.about), drawn_on.drawing(sketch)
    views = drawn_on.known(held, product)
    tree = elements.by_number(held, product)
    if code in drawn.views:
        record = tree.get(views.kept[code].id.code.element)
        if record is not None and not elements.is_retired(record.data):
            element_id = str(record.data["id"])
            if element_id in requests.brought(held, product, content):
                sketch_anew_writes.has_a_view(held, product, [element_id], content)
        return
    anew = [ids.read_numbered(each) for each in requests.drawn_anew(content)]
    for each in views.leading_to(drawn, code):
        shown = {part.element for _, part in sketches.held_in(drawn.parts, each)}
        own = ids.read_view_code(each)
        shown |= {own.element} if own is not None else set()
        if not any(numbered is not None and numbered.number in shown for numbered in anew):
            raise Refused(
                f"the drawing is said to change for `{reason.name}`, which the view `{each}` "
                f"followed, and the request asks for no change of what that shows: say what "
                f"changes, `--change`, or have it drawn anew, `--afresh`"
            )
