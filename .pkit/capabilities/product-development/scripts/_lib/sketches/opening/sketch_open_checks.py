"""What is wrong with a sketch as its states showed it in the browser (DEC-007 point 8; DEC-008
point 8, "in the open page"; DEC-009 points 3 to 5): an error a script raises, a part or a requested
annotation seen in no state, lettering too small to read, a view placed outside the limits once its
style and script have run, a view that draws nothing in a state it declares, a part that names a
state its view does not declare, and what the page tried to reach. One thing found in several states
is said once, with each. It asks the browser nothing."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator, Sequence
from dataclasses import dataclass

from _lib.common.markup import Tag
from _lib.sketches import sketch_marks as marks
from _lib.sketches.checks import sketch_placing
from _lib.sketches.checks.sketch_faults import (
    LETTERING,
    PLACED,
    RAISES,
    REACHES,
    STATE,
    UNSEEN,
    OpenFault,
)
from _lib.sketches.checks.sketch_limits import Limits
from _lib.sketches.opening import browser
from _lib.sketches.opening.browser import Message, Tried
from _lib.sketches.opening.sketch_reading import Lettering, Reading, State
from _lib.sketches.opening.sketch_states import Visit
from _lib.sketches.saving import sketch_folder
from _lib.sketches.sketch_marks import Marks

#: How many states a finding names before it only counts the rest.
MOST_NAMED = 4

#: What a page tried, in words, by its kind.
_TRIED = {
    browser.REQUEST: "asks for {}, and a sketch loads and sends nothing",
    browser.WINDOW_OPENED: "opens a window{}, and a sketch opens none",
    browser.DOWNLOAD: "downloads {}, and a sketch hands out no file",
    browser.RELOAD: "loads itself again, and a sketch stays as it is opened",
    browser.MOVE: "moves to {}, and a sketch stays where it is",
}

#: All that a browser tells of the address of a file the page's policy stopped.
_A_FILE = "file"

#: The words of a script's use of what a page tried, as the check of the text names it.
_USES = {
    browser.WINDOW_OPENED: ("open",),
    browser.RELOAD: ("location", "history", "navigation"),
    browser.MOVE: ("location", "history", "navigation"),
}


@dataclass(frozen=True)
class Expected:
    """What the states are held to: what the page marks, `marked`, the numbers of the `annotations`
    asked for, the `limits`, and the words the check of its text has `said` already."""

    marked: Marks | None
    annotations: Collection[int]
    limits: Limits
    said: Collection[str] = ()


def faults(visits: Sequence[Visit], expected: Expected, *, whole: bool = True) -> list[OpenFault]:
    """Everything wrong in what `visits` showed, `whole` where they are every state the page has. A
    thing the text's check said already is not said again."""
    found = [
        *_in_states(visits, expected),
        *(_unseen(visits, expected) if whole else ()),
    ]
    return list(dict.fromkeys(found))


def raises(message: Message) -> str:
    """The words that say that something raises the error `message`."""
    return f"raises an error, `{_first_line(message.text)}`"


def tried(each: Tried) -> str:
    """The words that say what something tried to reach, or where it tried to go."""
    if each.address == _A_FILE:
        named = "a file beside it"
    elif each.kind == browser.WINDOW_OPENED:
        named = f" at `{each.address}`" if each.address else ""
    else:
        named = f"`{each.address}`"
    return _TRIED[each.kind].format(named)


def _in_states(visits: Sequence[Visit], expected: Expected) -> Iterator[OpenFault]:
    """Each thing wrong in a state, with every state it is wrong in."""
    where: dict[OpenFault, list[State]] = {}
    for visit in visits:
        for fault in dict.fromkeys(_in_one(visit, expected)):
            where.setdefault(fault, []).append(visit.state)
    for fault, states in where.items():
        if fault.message not in expected.said:
            yield OpenFault(f"{fault.message}, {_when(states, len(visits))}", fault.label)


def _in_one(visit: Visit, expected: Expected) -> Iterator[OpenFault]:
    for message in dict.fromkeys(visit.messages):
        if message.kind == browser.ERROR:
            view = _view_at(message.at, expected.marked) if expected.marked is not None else None
            whose = f"the view in `{marks.view_called(view)}`" if view is not None else "the page"
            yield OpenFault(f"a script of {whose} {raises(message)}", RAISES)
    for each in visit.tried:
        if not _said_of(each, expected.said):
            yield OpenFault(f"the page {tried(each)}", REACHES)
    if visit.reading is None and any(each.kind == browser.MOVE for each in visit.tried):
        return  # The page left, which is said.
    if visit.reading is None:
        yield OpenFault(f"a state cannot be shown, since {visit.unread}", STATE)
        return
    yield from _lettering(visit.reading, expected.limits)
    yield from _placed(visit.reading, expected.limits)
    yield from _states(visit.reading, visit.state)


def _when(states: Sequence[State], visited: int) -> str:
    if len(states) == visited > 1:
        return "in every state"
    named = [str(each) for each in states[:MOST_NAMED]]
    more = len(states) - len(named)
    return ", ".join([*named, *([f"and in {more} more"] if more else [])])


# --- lettering ------------------------------------------------------------------------------------


def _lettering(reading: Reading, limits: Limits) -> Iterator[OpenFault]:
    """The smallest lettering of each part that is too small, however much of it is, and what cannot
    be measured."""
    smallest: dict[str, tuple[float, Lettering]] = {}
    for each in reading.lettering:
        if each.size is None:
            why = "cannot be measured, since what holds it has no width or no height of its own"
            yield OpenFault(f'the lettering "{each.words}" in {each.where} {why}', LETTERING)
        elif (
            limits.lettering.too_small(each.size)
            and each.size < smallest.get(each.where, (each.size + 1, each))[0]
        ):
            smallest[each.where] = each.size, each
    for size, each in smallest.values():
        yield OpenFault(
            f'the lettering "{each.words}" in {each.where} stands {size:.3g} units high, and at '
            f"least {limits.lettering.at_least:g} is asked: draw it larger, or with fewer words",
            LETTERING,
        )


# --- views ----------------------------------------------------------------------------------------


def _placed(reading: Reading, limits: Limits) -> Iterator[OpenFault]:
    for view in reading.views:
        if not view.seen or view.stands is None:
            continue
        holder = reading.views[view.within].stands if view.within is not None else None
        placed = sketch_placing.Placed(
            view.called, view.stands, holder, view.flat, view.far, view.lettered
        )
        yield from (OpenFault(why, PLACED) for why in sketch_placing.wrong(placed, limits))


def _states(reading: Reading, state: State) -> Iterator[OpenFault]:
    """The view that was put in `state`, or, as the page loads, each that stands in a state it
    declares, drawing nothing, though what holds it shows; and each part that names a state its view
    does not declare."""
    for at, view in enumerate(reading.views):
        stands = view.state if state.name is None else state.name if at == state.view else None
        if stands in view.states and view.shown and not view.seen:
            why = f"the view in `{view.called}` draws nothing in its state `{stands}`"
            yield OpenFault(why, STATE)
    for view in reading.views:
        if view.state is not None and view.state not in view.states:
            declares = " or ".join(f"`{each}`" for each in view.states) or "none"
            why = f"the part `{view.called}` names the state `{view.state}`, and its view declares"
            yield OpenFault(f"{why} {declares}", STATE)


# --- what no state shows --------------------------------------------------------------------------


def _unseen(visits: Sequence[Visit], expected: Expected) -> Iterator[OpenFault]:
    """Each part, and each annotation asked for, that is seen in no state, where every state was
    read. What an unseen part's view holds is said with it."""
    readings = [visit.reading for visit in visits if visit.reading is not None]
    if len(readings) != len(visits):
        return
    in_no_state = "is seen in no state: it, or what holds it, is hidden, transparent or of no size"
    unseen = _never(each.parts for each in readings)
    for part in unseen:
        if not any(part.startswith(f"{other}--") for other in unseen):
            yield OpenFault(f"the part `{part}` {in_no_state}", UNSEEN)
    for number in _never(each.annotations for each in readings):
        if marks.number(number) in expected.annotations:
            yield OpenFault(f"annotation {number}, which is asked for, {in_no_state}", UNSEEN)


def _never(found: Iterable[tuple[tuple[str, bool], ...]]) -> list[str]:
    """Each thing named in `found`, in its order, that is seen nowhere in it."""
    seen: dict[str, bool] = {}
    for each in found:
        for name, is_seen in each:
            seen[name] = seen.get(name, False) or is_seen
    return [name for name, is_seen in seen.items() if not is_seen]


# --- what a page tried, and an error's place ------------------------------------------------------


def _said_of(each: Tried, said: Collection[str]) -> bool:
    """Whether the check of the text said already what the page tried: it named the address, or,
    where that tells no more than the page's own, the script's use."""
    if each.address == _A_FILE:
        return any("outside the page" in one for one in said)
    address = each.address.rstrip("/")
    if address and any(f"`{address}`" in one or f"`{address}/`" in one for one in said):
        return True
    says_no_more = address in ("", "about:blank") or address.startswith(sketch_folder.PAGE)
    uses = [one for one in said if " uses `" in one]
    return says_no_more and any(word in one for word in _USES.get(each.kind, ()) for one in uses)


def _view_at(at: tuple[int, int] | None, marked: Marks) -> Tag | None:
    """The innermost view that holds the place `at`, a line and a column of the page's text."""
    if at is None:
        return None
    line, column = at
    text = marked.page.text
    apart = text.split("\n", line)
    if len(apart) <= line:
        return None
    place = len(text) - len(apart[-1]) + column
    holding = [view for view in marked.views if view.start <= place < view.end]
    return max(holding, key=lambda view: view.start, default=None)


def _first_line(text: str) -> str:
    return text.strip().split("\n", 1)[0]
