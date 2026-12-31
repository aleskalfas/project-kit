"""How a number and an element's attributes are written in an SVG file, or in the SVG of a page
(visual-communication DEC-005 point 5). Standard library only."""

from __future__ import annotations

from collections.abc import Sequence
from html import escape
from typing import Any


def number(value: Any, places: int = 2) -> str:
    """A number as SVG holds it: to `places` decimals, 1/100 where none are given, with no
    trailing zero and no negative zero."""
    rounded = round(float(value), places) + 0.0
    if rounded == int(rounded):
        return str(int(rounded))
    return f"{rounded:.{places}f}".rstrip("0")


def attribute_text(pairs: Sequence[tuple[str, Any]]) -> str:
    return " ".join(f'{name}="{_attribute(value)}"' for name, value in pairs if value is not None)


def _attribute(value: Any) -> str:
    """A value as the text of an attribute between double quotes."""
    return escape(str(value), quote=False).replace('"', "&quot;")
