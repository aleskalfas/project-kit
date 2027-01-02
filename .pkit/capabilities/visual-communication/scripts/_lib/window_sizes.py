"""Which of the sizes a page file holds a window shows (visual-communication DEC-102 point 2).

A size shows from a share of its own width up, which the renderer declares, and the next smaller
size below that. Where that share would reach the next size's own width, the larger shows only in
windows wider than that width, so a size's own window is its own. The smallest has no lower end.
In print the sheet's area is the window, so the same widths pick there.

Plain numbers in, plain numbers out: the renderer writes each range as a media query, and the
viewing step asks which size a window shows.
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping
from dataclasses import dataclass

from _lib.svg_text import number


@dataclass(frozen=True)
class Switch:
    """The window's width two sizes switch at: the larger shows from `width` up, or, where it is
    `past`, only in a window wider than it."""

    width: float
    past: bool = False

    def reached(self, window: float) -> bool:
        """Whether a window `window` px wide shows the larger of the two."""
        return window > self.width if self.past else window >= self.width


@dataclass(frozen=True)
class Range:
    """The windows that show a size: from the switch `low` up, and short of the switch `high`.
    None is no end."""

    low: Switch | None = None
    high: Switch | None = None

    def holds(self, window: float) -> bool:
        """Whether a window `window` px wide shows the size."""
        return (self.low is None or self.low.reached(window)) and not (
            self.high is not None and self.high.reached(window)
        )

    def media(self) -> str:
        """The range as a CSS media query, empty for every window. It is written with `>` alone,
        since a page file is well-formed XML too, where a `<` starts an element."""
        low = high = ""
        if self.low is not None:
            low = f"{'>' if self.low.past else '>='}{number(self.low.width)}px"
        if self.high is not None:
            high = f"{number(self.high.width)}px{'>=' if self.high.past else '>'}"
        return f"({high}width{low})" if low or high else ""


def ranges(widths: Mapping[str, float], share: float) -> dict[str, Range]:
    """The windows that show each size of `widths`, its own width by its name, in the order given,
    `share` the share of its width a size shows from. No two sizes are equally wide."""
    wide_first = sorted(widths, key=lambda size: -widths[size])
    switches: list[Switch | None] = [None]
    for larger, smaller in itertools.pairwise(wide_first):
        reaches, next_width = share * widths[larger], widths[smaller]
        past = reaches <= next_width
        switches.append(Switch(next_width if past else reaches, past))
    lows = [*switches[1:], None]
    found = {
        size: Range(low, high) for size, low, high in zip(wide_first, lows, switches, strict=True)
    }
    return {size: found[size] for size in widths}


def shown_at(shown: Mapping[str, Range], window: float) -> str:
    """The size a window `window` px wide shows, of `shown`, the windows that show each."""
    return next(size for size, windows in shown.items() if windows.holds(window))
