"""The limits a view on a sketch is held to, read from `sketching/limits.yaml`, their one place
(DEC-008 point 4; DEC-009 point 5). What the check reads from a page's text and what it measures in
the open page are judged here, so the two agree at the edge: each limit gives way by its allowance,
since two machines measure a hair apart (DEC-009 point 1)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib.reading import as_mapping, read_yaml

LIMITS = Path(__file__).resolve().parents[2] / "sketching" / "limits.yaml"

#: How many decimals of a size are read, so that arithmetic alone puts none past an edge.
_DECIMALS = 6


@dataclass(frozen=True)
class Limit:
    """The least and the most a size may be, None for one that has none, and how far past either it
    may still lie."""

    at_least: float | None
    at_most: float | None
    allowance: float

    def too_small(self, size: float) -> bool:
        return self.at_least is not None and round(self.at_least - size, _DECIMALS) > self.allowance

    def too_large(self, size: float) -> bool:
        return self.at_most is not None and round(size - self.at_most, _DECIMALS) > self.allowance


@dataclass(frozen=True)
class Limits:
    """The drawing's width in its units, the limit on lettering in those units, that on a view's
    size beside the size it was drawn at, and how far apart, as a share of the larger, the two
    factors of a view may lie before it counts as tilted."""

    drawing_width: float
    lettering: Limit
    view_size: Limit
    tilt: float

    def tilted(self, smaller: float, larger: float) -> bool:
        """Whether a view stretched by `smaller` one way and by `larger` another is tilted."""
        return round(larger - smaller, _DECIMALS) > round(self.tilt * larger, _DECIMALS)


def read() -> Limits:
    """The limits as the capability ships them."""
    data = as_mapping(read_yaml(LIMITS))
    return Limits(
        float(data["drawing-width"]),
        _limit(data["lettering"]),
        _limit(data["view-size"]),
        float(as_mapping(data["tilt"])["at-most"]),
    )


def _limit(data: Mapping[str, Any]) -> Limit:
    least, most = data.get("at-least"), data.get("at-most")
    return Limit(
        float(least) if least is not None else None,
        float(most) if most is not None else None,
        float(data["allowance"]),
    )
