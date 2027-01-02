"""A colour's gradients: what a brand may write beside a plain colour, and which colours each
runs through (visual-communication DEC-095 points 1, 2 and 4 to 7).

- **Two keys** beside the plain colour: `gradient`, which a fill takes, and `line-gradient`,
  which a line takes. A `gradient` gives its direction, `angle` or `center`, and its stops; a
  `line-gradient` its stops alone. How each lies on a part is `gradient_laying`'s.
- **As a brand writes them** (`read`). Each stop is a colour, or an alias of one, at a position
  from 0 to 1, each greater than the one before. What is wrong is raised in words, and the
  brand's reader names the file and the token.
- **As the code holds them.** A colour in canonical form holds each gradient under its key:
  `{"angle": <degrees>}` or `{"center": [<across>, <down>]}`, and `stops`, each
  `{position, components, alpha}`. A colour with no gradient holds no key, so what reads the
  plain colour alone reads every colour alike.
- **Between two stops** the colour runs evenly in Oklab, as an order's steps do
  (`colour_mixing.spread`). Before the first and after the last it stays theirs (`colour_at`).
- **A step of an order** mixes the two ends' `gradient` (`mixed`): at each position a stop of
  either holds, the mix of the two ends' colours there.
- **Handed to a renderer** (`cut`), a gradient holds plain sRGB stops so near each other that
  a renderer that mixes two in sRGB strays from the run by less than `STRAY`. So no renderer
  mixes colours of its own, and all draw it alike.

Standard library, `_lib.colour_mixing` and `_lib.formula` only.
"""

from __future__ import annotations

import functools
import itertools
import math
from bisect import bisect_right
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from _lib import formula as fm
from _lib.colour_mixing import average, spread

#: The keys a brand writes a colour's gradients under, beside its plain colour: the one a
#: fill takes, and the one a line takes.
FILL = "gradient"
LINE = "line-gradient"
KEYS = (FILL, LINE)

#: The two directions a fill's gradient may give, one of them: straight, by its angle, or
#: round, about its centre.
ANGLE = "angle"
CENTER = "center"

#: How far a component, or the alpha, of a gradient cut for a renderer may stray from the run
#: in Oklab: half a step of the 8 bits a screen shows it in.
STRAY = 0.5 / 255

#: How often the way between two stops may be halved: a gamut mapped colour may bend at one
#: point, which no number of cuts smooths.
HALVINGS = 7

#: The decimal places a cut stop's position is rounded to.
PLACES = 5

#: A colour in canonical form, with or without its gradients; and a gradient as the code
#: holds it.
Colour = Mapping[str, Any]
Gradient = Mapping[str, Any]


# --- as a brand writes them ---------------------------------------------------------------------


@dataclass(frozen=True)
class Written:
    """A gradient as a brand writes it, its shape checked: its direction, none for a line's,
    and each stop's position with its colour as written, an alias kept."""

    direction: Mapping[str, Any]
    stops: tuple[tuple[float, Any], ...]

    def resolved(self, colour_of: Callable[[Any], Colour]) -> dict[str, Any]:
        """The gradient as the code holds it, `colour_of` giving each stop's plain colour."""
        stops = []
        for position, written in self.stops:
            colour = colour_of(written)
            stops.append(
                {
                    "position": position,
                    "components": list(colour["components"]),
                    "alpha": colour.get("alpha", 1),
                }
            )
        return {**self.direction, "stops": stops}


def read(key: str, given: Any) -> Written:
    """The gradient a brand writes under `key`, one of `KEYS`. Raises ValueError, saying what
    is wrong, but of a stop's colour, which its reader judges."""
    if not isinstance(given, Mapping):
        raise ValueError("is no object")
    if key == LINE:
        if set(given) != {"stops"}:
            raise ValueError("holds `stops` alone, since a line gives its own direction")
        return Written({}, _stops(given["stops"]))
    if "stops" not in given or len(set(given)) != 2 or not {ANGLE, CENTER} & set(given):
        raise ValueError(f"holds `stops` and one of `{ANGLE}` and `{CENTER}`, and nothing more")
    direction: dict[str, Any]
    if ANGLE in given:
        if not _number(given[ANGLE]):
            raise ValueError(f"has an `{ANGLE}` that is no number of degrees")
        direction = {ANGLE: given[ANGLE]}
    else:
        center = given[CENTER]
        if not isinstance(center, list) or len(center) != 2 or not all(map(_number, center)):
            raise ValueError(
                f"has a `{CENTER}` that is no two numbers, shares of a part's width and height"
            )
        direction = {CENTER: list(center)}
    return Written(direction, _stops(given["stops"]))


def _stops(given: Any) -> tuple[tuple[float, Any], ...]:
    if not isinstance(given, list) or len(given) < 2:
        raise ValueError("lists fewer than two `stops`")
    found: list[tuple[float, Any]] = []
    for place, stop in enumerate(given, start=1):
        if not isinstance(stop, Mapping) or set(stop) != {"color", "position"}:
            raise ValueError(f"has a stop {place} that is not `{{color, position}}`")
        position = stop["position"]
        if not _number(position) or not 0 <= position <= 1:
            raise ValueError(f"has a stop {place} whose `position` is no number from 0 to 1")
        if found and position <= found[-1][0]:
            raise ValueError(
                f"has a stop {place} at {position:g}, not past the {found[-1][0]:g} of the one "
                f"before it"
            )
        found.append((position, stop["color"]))
    return tuple(found)


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


# --- the colours a gradient runs through --------------------------------------------------------


def of(colour: Colour | None, key: str = FILL) -> Gradient | None:
    """The gradient `colour` holds under `key`; None where it holds none, or is no colour."""
    return None if colour is None else colour.get(key)


def beside(colour: Any, held: Mapping[str, Any]) -> Any:
    """`colour`, a plain colour or None for none, with what lies beside it, `held`, by its key: its
    gradients, or its glass."""
    return {**colour, **held} if colour is not None and held else colour


def plain(colour: Colour) -> Colour:
    """`colour` without its gradients."""
    return {name: value for name, value in colour.items() if name not in KEYS}


def colour_at(gradient: Gradient, position: float) -> Colour:
    """The colour `gradient` shows at `position`: evenly in Oklab between the two stops around
    it, and the first or the last stop's outside them."""
    stops: Sequence[Mapping[str, Any]] = gradient["stops"]
    if position <= stops[0]["position"]:
        return _plain(stops[0])
    for before, after in itertools.pairwise(stops):
        if position <= after["position"]:
            run = after["position"] - before["position"]
            return spread(before, after, (position - before["position"]) / run)
    return _plain(stops[-1])


def end_colour(gradient: Gradient, *, start: bool) -> Colour:
    """The colour of a line's gradient at the line's start, or at its end."""
    return _plain(gradient["stops"][0 if start else -1])


def _plain(stop: Mapping[str, Any]) -> dict[str, Any]:
    return {"colorSpace": "srgb", "components": list(stop["components"]), "alpha": stop["alpha"]}


def opaque(colour: Colour) -> bool:
    """Whether a fill in `colour` covers what lies under it: at every stop of its gradient, or
    in its plain colour where it has none."""
    held = of(colour)
    if held is None:
        return float(colour.get("alpha", 1)) >= 1
    return not see_through_stops(held)


def see_through_stops(gradient: Gradient) -> dict[int, float]:
    """The position of each stop of `gradient` that is see-through, by its place among the
    stops, counted from 1 as a brand's reader counts them."""
    return {
        place: stop["position"]
        for place, stop in enumerate(gradient["stops"], start=1)
        if float(stop["alpha"]) < 1
    }


def alike(first: Colour | None, second: Colour | None) -> bool:
    """Whether two colours are one, with one `gradient`, as an edge's and its fill's may be."""
    return (
        first is not None
        and second is not None
        and list(first["components"]) == list(second["components"])
        and first.get("alpha", 1) == second.get("alpha", 1)
        and of(first) == of(second)
    )


def average_of(colour: Colour) -> Colour:
    """The average colour, in Oklab, of the `gradient` of `colour` from position 0 to 1; its
    plain colour where it has none (DEC-095 point 6)."""
    held = of(colour)
    if held is None:
        return colour
    stops = held["stops"]
    run = [(b["position"] - a["position"], a, b) for a, b in itertools.pairwise(stops)]
    first, last = stops[0], stops[-1]
    run += [(first["position"], first, first), (1 - last["position"], last, last)]
    return average(run)


def mixed(first: Colour, last: Colour, share: Fraction) -> dict[str, Any] | None:
    """The `gradient` of the step `share` of the way from the end `first` to the end `last`
    (DEC-095 point 4): at each position a stop of either holds, the mix of the two ends'
    colours there, an end with no gradient counting as its plain colour throughout, in the
    first end's direction, or the last's where the first has no gradient. None where neither
    has one, and at an end that has none, which is its plain colour."""
    one, two = of(first), of(last)
    if share <= 0 or share >= 1:
        kept = one if share <= 0 else two
        return None if kept is None else dict(kept)
    directed = one or two
    if directed is None:
        return None
    positions = sorted({stop["position"] for held in (one, two) if held for stop in held["stops"]})
    stops = []
    for position in positions:
        colours = [
            end if held is None else colour_at(held, position)
            for end, held in ((first, one), (last, two))
        ]
        mix = spread(*colours, share)
        stops.append({"position": position, "components": mix["components"], "alpha": mix["alpha"]})
    direction = {key: directed[key] for key in (ANGLE, CENTER) if key in directed}
    return {**direction, "stops": stops}


# --- handed to a renderer -----------------------------------------------------------------------


def handed(colours: Mapping[str, Colour | None]) -> dict[str, Any]:
    """`colours`, by the name a paint takes, as a renderer is handed them: each gradient cut
    into plain sRGB stops (`cut`). A colour with none is as it stands."""
    return {
        name: colour
        if colour is None or not any(key in colour for key in KEYS)
        else {**colour, **{key: cut(colour[key]) for key in KEYS if key in colour}}
        for name, colour in colours.items()
    }


def cut(gradient: Gradient) -> dict[str, Any]:
    """`gradient` with its stops cut so near each other that mixing any two in sRGB, their
    colours and their alpha apart, strays from the run in Oklab by less than `STRAY`. A stop
    that shows nothing takes the colour of the stops beside it, as the run comes to it, so it
    is held twice where they differ."""
    marks = tuple(
        (stop["position"], tuple(stop["components"]), stop["alpha"]) for stop in gradient["stops"]
    )
    stops = [
        {"position": position, "components": list(components), "alpha": alpha}
        for position, components, alpha in _cut(marks)
    ]
    return {**gradient, "stops": stops}


#: A stop as `_cut` reads it: its position, its components and its alpha.
_Mark = tuple[float, tuple[float, ...], float]


@functools.lru_cache(maxsize=1024)
def _cut(marks: tuple[_Mark, ...]) -> tuple[_Mark, ...]:
    out: list[_Mark] = []
    for first, last in itertools.pairwise(marks):
        # Towards a stop that shows nothing, the run keeps the other's hue: the components are
        # premultiplied.
        start = first if first[2] > 0 or last[2] <= 0 else (first[0], last[1], first[2])
        end = last if last[2] > 0 or first[2] <= 0 else (last[0], first[1], last[2])
        for mark in (start, *_halved(start, end, _run(first, last), 0.0, 1.0, HALVINGS), end):
            placed = (fm.rounded(mark[0], PLACES), mark[1], mark[2])
            if not out or out[-1] != placed:
                out.append(placed)
    return tuple(out)


def _run(first: _Mark, last: _Mark) -> Callable[[float], _Mark]:
    """The run between two stops, by the share of the way."""
    one, two = ({"components": mark[1], "alpha": mark[2]} for mark in (first, last))

    def at(share: float) -> _Mark:
        colour = spread(one, two, share)
        position = first[0] + (last[0] - first[0]) * share
        return position, tuple(colour["components"]), colour["alpha"]

    return at


def _halved(
    start: _Mark, end: _Mark, run: Callable[[float], _Mark], low: float, high: float, left: int
) -> list[_Mark]:
    """The stops to hold between `start`, at the share `low` of `run`, and `end`, at `high`, so
    that mixing in sRGB keeps to it: none where it does."""
    if left == 0 or (start[1:] == end[1:]):
        return []
    span = high - low
    if all(
        _strays(start, end, share, run(low + span * share)) < STRAY for share in (0.25, 0.5, 0.75)
    ):
        return []
    middle = low + span / 2
    held = run(middle)
    return [
        *_halved(start, held, run, low, middle, left - 1),
        held,
        *_halved(held, end, run, middle, high, left - 1),
    ]


def _strays(start: _Mark, end: _Mark, share: float, true: _Mark) -> float:
    """How far mixing `start` and `end` in sRGB at `share` lies from `true`: its alpha, and
    its components as strongly as they show."""
    apart = max(
        abs(a + (b - a) * share - c) for a, b, c in zip(start[1], end[1], true[1], strict=True)
    )
    return max(apart * true[2], abs(start[2] + (end[2] - start[2]) * share - true[2]))


class Ramp:
    """The colours a gradient runs through, looked up by position as a renderer draws it, for
    the check that reads many points of one: `turns`, the positions its brand gives a stop
    at, and `at`, the components and the alpha at a position."""

    def __init__(self, gradient: Gradient) -> None:
        self.turns = tuple(float(stop["position"]) for stop in gradient["stops"])
        stops = cut(gradient)["stops"]
        self.colours: list[tuple[tuple[float, float, float], float]] = []
        for stop in stops:
            r, g, b = (float(component) for component in stop["components"])
            self.colours.append(((r, g, b), float(stop["alpha"])))
        self._places = [float(stop["position"]) for stop in stops]

    def at(self, position: float) -> tuple[tuple[float, float, float], float]:
        places, colours = self._places, self.colours
        after = bisect_right(places, position)
        if after == 0:
            return colours[0]
        if after == len(places):
            return colours[-1]
        (one, alpha), (two, other) = colours[after - 1], colours[after]
        share = (position - places[after - 1]) / (places[after] - places[after - 1])
        r, g, b = (x + (y - x) * share for x, y in zip(one, two, strict=True))
        return (r, g, b), alpha + (other - alpha) * share
