"""A view opened by itself (DEC-009 point 6), on a page of the check's own under the policy a sketch
is held to: two copies, each in a part of its own and at the size it was drawn, and beside them a
few plain elements. The first copy is put in each state the view declares and the second left at its
start. So the check finds a view that raises an error, one that draws nothing in a state, and one
that changes anything outside itself. What changes with no state named, such as a second copy that
moves by itself, is not counted."""

from __future__ import annotations

import html
import math
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib.common.markup import Tag
from _lib.sketches import sketch_marks as marks
from _lib.sketches.checks.sketch_faults import LEAKS, RAISES, REACHES, STATE, OpenFault
from _lib.sketches.opening import browser, sketch_open_checks, sketch_reading
from _lib.sketches.opening.browser import AskFailed, Browser, Page, PageGone
from _lib.sketches.saving import page_encoding, sketch_page
from _lib.sketches.sketch_marks import Marks

WATCHER = Path(__file__).with_name("alone.js")

#: How long the page is watched in each state, in seconds.
WATCHED_SECONDS = 0.5

#: The room around a view on its page, in px; the height of the plain things above it; and the most
#: a view's side takes, in px.
AIR = 40
ABOVE = 160
MOST_SIDE = 4000

#: How many of the things a view changes, and of the properties of one, a finding names.
MOST_NAMED = 3

#: The plain things, which no style of a view's may touch and no script of its may change.
_PLAIN = (
    '<div data-alone="plain" style="position:absolute;left:0;top:0;width:600px;height:140px">'
    "<p>Plain words <b>and more</b> <span>of them</span></p><button>A button</button>"
    '<svg width="300" height="60" viewBox="0 0 300 60"><g><path d="M0 9H40"/>'
    '<rect x="50" width="30" height="20"/><circle cx="110" cy="12" r="9"/>'
    '<line x1="130" x2="160" y1="9" y2="9" stroke="#000"/>'
    '<text x="170" y="20">Words <tspan>drawn</tspan></text></g></svg></div>'
)


@dataclass(frozen=True)
class Alone:
    """A view to open by itself: how a finding calls the part that holds it, its code, the element
    its part shows, the states it declares, its markup, and where its box begins and how large it
    is, in its drawing's units."""

    called: str
    code: str
    element: str
    states: tuple[str, ...]
    source: str
    left: float
    top: float
    width: float
    height: float

    @property
    def window(self) -> tuple[int, int]:
        """The window both copies are seen whole in."""
        return max(round(self.width) + 2 * AIR, 700), ABOVE + 2 * (round(self.height) + 2 * AIR)

    @property
    def first_place(self) -> tuple[float, float, float, float]:
        """The part of the page the first copy stands in, with the room around it."""
        return 0, ABOVE, self.width + 2 * AIR, self.height + 2 * AIR


@dataclass(frozen=True)
class Opened:
    """What came of opening a view by itself: what is wrong, and a picture of it at its start, None
    where the page left before one could be taken."""

    faults: tuple[OpenFault, ...]
    picture: bytes | None


def views(marked: Marks, codes: Sequence[str]) -> list[Alone]:
    """The view of each of `codes` that a page places, as it first stands there."""
    first: dict[str, Tag] = {}
    for view in marked.views:
        first.setdefault(view.get(marks.VIEW) or "", view)
    return [_alone(marked, first[code], code) for code in codes if code in first]


def _alone(marked: Marks, view: Tag, code: str) -> Alone:
    holder = view.around(marks.PART)
    box = _numbers(view.get("viewbox") or "")
    wide, high = box[2:] if len(box) == 4 else (300.0, 150.0)
    left, top = _number(view, "x", 0.0), _number(view, "y", 0.0)
    width, height = (
        max(1.0, min(side, MOST_SIDE))
        for side in (_number(view, "width", wide), _number(view, "height", high))
    )
    return Alone(
        called=marks.view_called(view),
        code=code,
        element=(holder.get(marks.ELEMENT) if holder is not None else None) or "",
        states=tuple((view.get(marks.STATES) or "").split()),
        source=marked.page.source(view),
        left=left,
        top=top,
        width=width,
        height=height,
    )


def _number(view: Tag, attribute: str, otherwise: float) -> float:
    """What `attribute` of `view` gives as one number, else `otherwise`."""
    given = _numbers(view.get(attribute) or "")
    return given[0] if len(given) == 1 else otherwise


def _numbers(given: str) -> list[float]:
    """The numbers `given`, none where one of them is no number a place can be."""
    try:
        found = [float(each.removesuffix("px")) for each in given.replace(",", " ").split()]
    except ValueError:
        return []
    return found if all(map(math.isfinite, found)) else []


def page(view: Alone | None) -> str:
    """The page `view` is opened on, or, with none, the same page with nothing in either part."""
    wide, high = view.window if view is not None else (700, ABOVE + 100)
    copies = ""
    for index, name in enumerate(("first", "second")):
        inside = element = moved = ""
        if view is not None:
            down = AIR - view.top + index * (view.height + 2 * AIR)
            inside, element = view.source, html.escape(view.element)
            moved = f' transform="translate({AIR - view.left:g} {down:g})"'
        copies += (
            f'<g data-alone="{name}" {marks.PART}="{name}" {marks.ELEMENT}="{element}"{moved}>'
            f"{inside}</g>"
        )
    return (
        "<!DOCTYPE html>\n<html><head>"
        f'<meta http-equiv="Content-Security-Policy" content="{sketch_page.POLICY}">'
        f"{page_encoding.TAG}<title>A view by itself</title></head>"
        '<body style="position:relative;margin:0;width:600px;height:140px;background:#fff">'
        f"{_PLAIN}"
        f'<svg {marks.DRAWING} width="{wide}" height="{high - ABOVE}" '
        f'viewBox="0 0 {wide} {high - ABOVE}" style="position:absolute;left:0;top:{ABOVE}px">'
        f"{copies}</svg></body></html>"
    )


class Bench:
    """Where views are opened by themselves, one after another, each held to how the same page
    stands with no view on it. What was `said` of the sketch already, or of a view opened before, is
    not said again."""

    def __init__(self, browser: Browser, said: Iterable[str]) -> None:
        self._browser = browser
        self._said = list(said)
        empty = browser.open(page(None))
        _ready(empty)
        self._looks: list[dict[str, Any]] = empty.ask("() => alone.looks()")
        self._outside: dict[str, str] = empty.ask("() => alone.outside()")

    def open(self, view: Alone) -> Opened:
        """Open `view` by itself, and put its first copy in each of its states in turn."""
        opened = self._browser.open(page(view), view.window)
        found: list[OpenFault] = []
        picture = None
        try:
            _ready(opened)
            picture = opened.picture(view.first_place)
            found += self._from_the_start(opened)
            found += self._in_its_states(opened, view)
        except PageGone:
            pass  # Where it went is told by what it tried.
        except AskFailed as exc:
            found.append(OpenFault(f"cannot be read: {exc}", STATE))
        faults = [
            OpenFault(f"{_called(view)}, opened by itself, {each.message}", each.label)
            for each in dict.fromkeys((*_heard(opened), *found))
            if not self._is_said(view, each)
        ]
        self._said += [each.message for each in faults]
        return Opened(tuple(faults), picture)

    def _is_said(self, view: Alone, fault: OpenFault) -> bool:
        """Whether what is wrong with `view` is said already: a state in which it draws nothing, of
        this view, and anything else, of any, since a view that holds another shows what that one
        does."""
        named = f"`{view.called}`" if fault.label == STATE else ""
        return any(fault.message in each and named in each for each in self._said)

    def _from_the_start(self, opened: Page) -> Iterator[OpenFault]:
        """What the view changes outside itself by standing there."""
        outside = opened.ask("() => alone.outside()")
        changed = [
            f"{where} of the page" for where, was in self._outside.items() if outside[where] != was
        ]
        changed += _restyled(self._looks, opened.ask("() => alone.looks()"))
        if changed:
            yield _leaks(changed, "as it loads")

    def _in_its_states(self, opened: Page, view: Alone) -> Iterator[OpenFault]:
        by_state = _go_through(opened, view, ("", *view.states))
        blank = [state for state in view.states if by_state[state].nothing]
        for state in blank:
            yield OpenFault(f"draws nothing in its state `{state}`", STATE)
        if by_state[""].nothing and not blank:
            when = " at its start, where its part names no state" if view.states else ""
            yield OpenFault(f"draws nothing{when}", STATE)
        if any(seen.changes or seen.restyled for seen in by_state.values()):
            yield from self._not_by_itself(view, by_state)

    def _not_by_itself(self, view: Alone, by_state: Mapping[str, _Seen]) -> Iterator[OpenFault]:
        """What the view changed outside itself, less what changes where the page is watched for as
        long and no state is named."""
        again = self._browser.open(page(view), view.window)
        _ready(again)
        quiet = _go_through(again, view, tuple(by_state), named=False).values()
        places = {place for seen in quiet for place in seen.changes}
        restyled = {each for seen in quiet for each in seen.restyled}
        for state, seen in by_state.items():
            changed = [what for place, what in seen.changes.items() if place not in places]
            changed += [each for each in seen.restyled if each not in restyled]
            if changed:
                yield _leaks(changed, f"put in `{state}`" if state else "as it stands")


@dataclass(frozen=True)
class _Seen:
    """What a state showed: whether the first copy draws `nothing`, the `changes` outside it, each
    in words by its place, and each plain thing that came to look otherwise."""

    nothing: bool
    changes: Mapping[str, str]
    restyled: Sequence[str]


def _go_through(
    opened: Page, view: Alone, states: Sequence[str], *, named: bool = True
) -> dict[str, _Seen]:
    """What each of `states` shows, "" being the view's start, where its part names none; watched
    for as long where the states are not `named`."""
    seen: dict[str, _Seen] = {}
    looks = opened.ask("() => alone.looks()")
    opened.ask("() => { alone.changed() }")
    for state in states:
        if named and state:
            opened.ask("(state) => alone.name(state)", state)
        sketch_reading.painted(opened)
        sketch_reading.hold(opened)
        opened.wait(WATCHED_SECONDS)
        sketch_reading.hold(opened)
        shown = opened.picture(view.first_place)
        opened.ask("() => alone.hide(true)")
        sketch_reading.painted(opened)
        hidden = opened.picture(view.first_place)
        opened.ask("() => alone.hide(false)")
        changes = {each["key"]: each["what"] for each in opened.ask("() => alone.changed()")}
        now = opened.ask("() => alone.looks()")
        seen[state] = _Seen(shown == hidden, changes, _restyled(looks, now))
        looks = now
    return seen


def _ready(opened: Page) -> None:
    sketch_reading.begin(opened)
    opened.ask(WATCHER.read_text(encoding="utf-8"))
    sketch_reading.hold(opened)


def _heard(opened: Page) -> Iterator[OpenFault]:
    """Each error the view raised, and each thing it tried to reach."""
    for message in opened.messages:
        if message.kind == browser.ERROR:
            yield OpenFault(sketch_open_checks.raises(message), RAISES)
    for each in opened.tried:
        yield OpenFault(sketch_open_checks.tried(each), REACHES)


def _called(view: Alone) -> str:
    return f"the view `{view.code}` in `{view.called}`"


def _leaks(changed: Sequence[str], when: str) -> OpenFault:
    named = list(dict.fromkeys(changed))
    more = f" and {len(named) - MOST_NAMED} more" if len(named) > MOST_NAMED else ""
    what = ", ".join(named[:MOST_NAMED])
    return OpenFault(f"changes what is outside it {when}: {what}{more}", LEAKS)


def _restyled(before: Sequence[Mapping[str, Any]], after: Sequence[Mapping[str, Any]]) -> list[str]:
    """Each plain thing whose look differs, with the properties that do."""
    found = []
    for was, now in zip(before, after, strict=False):
        names = [name for name, value in now["style"].items() if was["style"].get(name) != value]
        if names:
            listed = ", ".join(f"`{each}`" for each in names[:MOST_NAMED])
            found.append(f"the look of a plain `{now['tag']}`, its {listed}")
    return found
