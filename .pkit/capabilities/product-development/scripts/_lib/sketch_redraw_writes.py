"""What a request that draws a sketch again holds, worked out from the version it redraws and from
what the person gives (product-development DEC-007 point 5; DEC-008 point 4): the annotations of the
request that version fulfilled, but those dropped, each with its number, and those added; the notes
it adds, the sketch's others being brought unasked; the elements to be changed, each from views of
that version, and those to be drawn afresh; and an answer to each reason the sketch needs a look,
whether the drawing changes for it or still holds. Each refusal is made here, when it is written."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import Any

from _lib import (
    elements,
    ids,
    kinds,
    look,
    sketch_drawable,
    sketch_looks,
    sketch_request_writes,
    sketch_versions,
    sketches,
)
from _lib import sketch_requests as requests
from _lib.model import Holdings
from _lib.shaping_writes import quoted
from _lib.sketch_looks import Reason
from _lib.writes import Refused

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


def changed(
    held: Holdings,
    product: str,
    version: Mapping[str, Any],
    given: Sequence[Sequence[str]],
    brought: Collection[str],
) -> list[dict[str, Any]]:
    """The elements to be changed that `given` names, each its id, then words for what changes, then
    the codes of the views of `version` to start from. Raises Refused for one given twice, with no
    words, no view, or a view that does not show it, and one not among `brought`."""
    found: list[dict[str, Any]] = []
    for element_id, *more in given:
        named = sketch_request_writes.in_tree(held, product, requests.CHANGES_ONE, [element_id])
        _is_brought(held, element_id, brought, "--change")
        if requests.CHANGES_ONE.ids(named)[0] in requests.drawn_anew({requests.CHANGED: found}):
            raise Refused(f"`{element_id}` is given twice to `--change`")
        said, *views = more or [""]
        words = sketch_request_writes.words_of("--change", said)
        numbered = ids.read_numbered(element_id)
        showing = sketches.showing_views(version, numbered.number if numbered is not None else 0)
        which = f"version {version.get(requests.NUMBER)}"
        if not showing:
            raise Refused(
                f"{which} shows no `{element_id}` to change: have it drawn, `--elements`, or, for "
                f"new ideas for it, `--afresh`"
            )
        wrong = [each for each in views if each not in showing]
        if wrong or not views:
            why = f"`{wrong[0]}` is none of them" if wrong else "give one at least"
            listed = ", ".join(f"`{each}`" for each in showing)
            raise Refused(
                f"the views of {which} to start `{element_id}` from are {listed}, and {why}, after "
                f"its words"
            )
        found.append({**named, requests.WORDS: words, requests.FROM: list(dict.fromkeys(views))})
    return found


def afresh(
    held: Holdings,
    product: str,
    given: Iterable[str],
    changes: Sequence[Mapping[str, Any]],
    brought: Collection[str],
) -> dict[str, Any]:
    """The elements to be drawn afresh that `given` names. Raises Refused for one not among
    `brought`, and one of `changes`, which are to be changed."""
    named = sketch_request_writes.in_tree(held, product, kinds.AFRESH, given)
    too = {each for one in changes for each in requests.CHANGES_ONE.ids(one)}
    for element_id in kinds.AFRESH.ids(named):
        _is_brought(held, element_id, brought, "--afresh")
        if element_id in too:
            raise Refused(f"`{element_id}` is both to be changed and to be drawn afresh: do one")
    return named


def _is_brought(held: Holdings, element_id: str, brought: Collection[str], flag: str) -> None:
    gone = sketch_drawable.not_brought(held, element_id, brought)
    if gone is not None:
        raise Refused(f"`{flag}` names `{element_id}`, which {gone}: have it drawn, `--elements`")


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
            _may_hold(held, product, sketches.latest(sketch), found[name])
        else:
            _is_asked_for(held, product, found[name], content)
    return [each.as_answered(answers[name]) for name, each in found.items()]


def _may_hold(held: Holdings, product: str, version: Mapping[str, Any], reason: Reason) -> None:
    """Refuse to say that the drawing still holds for `reason` where no new version may show the
    element so: it is retired, or stands in a view of an element that contains it no longer
    (DEC-008 point 7)."""
    if reason.of != requests.PLACE or reason.number is None:
        return
    record = elements.by_number(held, product).get(reason.number)
    if record is not None and reason.look.why == look.MOVED:
        within = {
            numbered.number
            for each in (str(record.data["id"]), *elements.containers(held, str(record.data["id"])))
            if (numbered := ids.read_numbered(each)) is not None
        }
        if sketches.holders(version, reason.number) <= within:
            return
    raise Refused(
        f"no new version may show it as it stands, so the drawing changes for {reason.said()}: "
        f"`--{ANSWERS[requests.CHANGES]} {reason.name}`"
    )


def _is_asked_for(held: Holdings, product: str, reason: Reason, content: Mapping[str, Any]) -> None:
    """Refuse to say that the drawing changes for an element's words where the request asks for no
    change of the element it brings, since its views would then stand unchanged."""
    if reason.of != requests.WORDS:
        return
    record = elements.by_number(held, product)[reason.number or 0]
    element_id = str(record.data["id"])
    if element_id in requests.drawn_anew(content):
        return
    if sketch_drawable.not_brought(held, element_id, requests.brought(held, product, content)):
        return
    raise Refused(
        f"the drawing is said to change for `{reason.name}`, and the request asks for no change of "
        f"`{element_id}`: say what changes, `--change`, or have it drawn anew, `--afresh`"
    )
