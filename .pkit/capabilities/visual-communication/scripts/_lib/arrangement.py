"""A list's items along one axis, as the engine lays them (`layout.Instance._arrange`,
`wrapped_rows.Row`), and the size a frame is held at."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Arrangement:
    """A list's items along one axis: each item's offset and size, the size they ask for
    together, and, along the line, the length its gaps take and, in a row that wraps, the
    line each item lies on, from 0 (visual-communication DEC-093 point 3)."""

    offsets: tuple[float, ...]
    sizes: tuple[float, ...]
    asked: float
    gaps: float = 0.0
    lines: tuple[int, ...] = ()


def held_at_zero(size: float) -> float:
    """A size of a frame, held at zero where it comes out below (visual-communication DEC-073
    point 3)."""
    return max(size, 0.0)
