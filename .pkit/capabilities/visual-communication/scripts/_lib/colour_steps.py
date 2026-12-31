"""An order's colour steps (visual-communication DEC-032 points 4 and 5): how the scene names
a step, how the engine spreads it between an order's two ends, and its value in each
combination, which comes with the scene.

- **A step's name.** A paint the scene holds names a colour role, or a step:
  `step(<first>,<last>,<share>)`, the two roles it is spread between and its place's share
  of the way from the first to the last, a fraction in lowest terms such as `1/3`, or `0` or
  `1` (DEC-005 point 5). It is the same in every mode, so one scene serves every mode. No
  token path takes its shape, so a step is never read as a role.
- **Its place.** Where a list draws n places, place k takes the share (k - 1) / (n - 1), and
  a list of one place the share 0 (`placed`). The engine spreads a step at no other share.
- **Its members.** A step paints as a colour family: its fill and its line are its colour,
  and its text is the order's text (`members`).
- **The spread** is `colour_mixing.spread`, evenly in Oklab. The share 0 is the first end as
  given, and 1 the last, so the first and last places draw the very colours a brand's check
  measured.
- **Its gradient** mixes the two ends' (`gradients.mixed`, DEC-095 point 4), for its fill
  alone, so a line in its colour draws plain.
- **Its value comes with the scene** (`values_at`): each step a scene paints, in one
  combination, spread from that combination's own ends, and None where one of them has no
  colour, as a role with none there. The document of a brand's resolved values holds no
  step.

Standard library, `_lib.colour_mixing`, `_lib.gradients` and `_lib.names` only.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from _lib import gradients
from _lib.colour_mixing import spread
from _lib.names import SEGMENT

#: The members of a colour family a step paints with its own colour; its text member takes
#: the order's text (DEC-032 point 4).
COLOURED = ("fill", "line")
TEXT = "text"

#: A step's name, its ends token paths as the foundations name an order's roles: segments
#: of `names.SEGMENT`'s shape joined by `.`. `read` matches it whole.
_SEGMENT = SEGMENT.strip("^$")
_ROLE = rf"{_SEGMENT}(?:\.{_SEGMENT})*"
_NAME = re.compile(
    rf"step\((?P<first>{_ROLE}),(?P<last>{_ROLE}),(?P<share>0|1|[1-9][0-9]*/[1-9][0-9]*)\)"
)

#: The paints of an element, and of a run of a text, that may name a step.
_PAINTS = ("fill", "stroke", "ground")


@dataclass(frozen=True)
class Step:
    """A step of an order: the roles of its first end and its last, and its place's share of
    the way from the first to the last, from 0 to 1."""

    first: str
    last: str
    share: Fraction

    @property
    def name(self) -> str:
        """The step as a scene's paint names it."""
        share = self.share
        shown = str(share.numerator) if share.denominator == 1 else f"{share}"
        return f"step({self.first},{self.last},{shown})"


def placed(first: str, last: str, place: int, count: int) -> Step:
    """The step of the place `place`, from 1, of a list that draws `count` places, spread
    evenly from the end `first` to the end `last` (DEC-032 point 4)."""
    share = Fraction(place - 1, count - 1) if count > 1 else Fraction(0)
    return Step(first, last, share)


def read(name: object) -> Step | None:
    """The step a paint names; None where it names a role, or nothing."""
    found = _NAME.fullmatch(name) if isinstance(name, str) else None
    if found is None:
        return None
    first, last, share = found.group("first", "last", "share")
    shared = Fraction(share)
    if shared > 1 or str(shared) != share:
        return None  # a share past the last end, or not in lowest terms, names no step
    return Step(first, last, shared)


def is_step(name: object) -> bool:
    """Whether a paint names a step."""
    return read(name) is not None


def members(name: str, text: str) -> dict[str, str]:
    """The members of the step `name` as a colour family's: its fill and its line its own
    colour, and its text the order's text, the role `text`."""
    return {**dict.fromkeys(COLOURED, name), TEXT: text}


# --- what a scene paints --------------------------------------------------------------------


def painted(scene: Mapping[str, Any]) -> list[Step]:
    """Each step `scene` (`Scene.to_dict()`) paints, once, in the order first met: by an
    element's fill or stroke, or by a run's fill or ground."""
    found: dict[str, Step] = {}
    for paint in _paints(scene.get("children", [])):
        step = read(paint)
        if step is not None:
            found.setdefault(paint, step)
    return list(found.values())


def _paints(elements: Sequence[Mapping[str, Any]]) -> Iterator[Any]:
    for element in elements:
        for prop in _PAINTS:
            yield element.get(prop)
        for runs in element.get("paragraphs", []) if element.get("type") == "text" else []:
            for run in runs:
                for prop in _PAINTS:
                    yield run.get(prop)
        yield from _paints(element.get("children", []))


def values_at(scene: Mapping[str, Any], colours: Mapping[str, Any]) -> dict[str, Any]:
    """The value of each step `scene` paints, by its name, in the one combination whose
    colour roles `colours` gives, each spread from that combination's own ends. A step one
    of whose ends has no colour there has none, None, as such a role has; one whose ends
    `colours` does not hold is left out, as a role the brand lacks."""
    found: dict[str, Any] = {}
    for step in painted(scene):
        if step.first not in colours or step.last not in colours:
            continue
        first, last = colours[step.first], colours[step.last]
        unlit = first is None or last is None
        found[step.name] = None if unlit else _value(first, last, step.share)
    return found


def values_by_key(
    scene: Mapping[str, Any], colours: Mapping[str, Mapping[str, Any]], keys: Sequence[str]
) -> dict[str, dict[str, Any]]:
    """The value of each step `scene` paints, by its name, in each combination `keys` names,
    spread from that combination's own ends, whose values `colours` gives by the role, then by
    the key. Each step holds every key, as each role does: None in one where one of its ends
    has no colour (`values_at`)."""
    found: dict[str, dict[str, Any]] = {}
    for key in keys:
        at = {role: by_key.get(key) for role, by_key in colours.items()}
        for name, value in values_at(scene, at).items():
            found.setdefault(name, dict.fromkeys(keys))[key] = value
    return found


def _value(first: Mapping[str, Any], last: Mapping[str, Any], share: Fraction) -> dict[str, Any]:
    """The colour of a step `share` of the way between two ends, and beside it the gradient its
    fill takes, the mix of theirs, where either has one. A step has no gradient for a line
    (DEC-095 point 4)."""
    held = gradients.mixed(first, last, share)
    colour = spread(first, last, share)
    return colour if held is None else {**colour, gradients.FILL: held}
