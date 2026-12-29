"""The geometry of a row that wraps its items onto further lines (visual-communication DEC-093
points 3 and 4): on which line each item lies, where it lies along that line, and where each
line lies across the row; and the setting by which a row wraps. `wrapped_rows.Row` gives it the
items' sizes; it knows no item, no part and no scene, only lengths, each in px.

- **Along** (`lay_along`, point 3). The first item starts the first line. Each next item
  joins the line where the items on it, the gaps between them, one more gap and the item end
  within the row's width, compared as the scene holds a length (`trunks.held`); otherwise it
  starts a new line. So a line holds at least one item, and an item wider than the row lies
  alone on its line. `justify-content` places each line's items in what that line leaves free
  of the row's width, with CSS's meanings.
- **Across** (`lay_across`, point 4). A line is as tall as the tallest size its items ask
  for. The lines lie one below another from the row's top, `gap` between them, and where the
  row is given more height than they take, each grows by an equal share of the rest.
  `align-items` places each item within its line, and `stretch` makes it as tall as its line.
"""

from __future__ import annotations

from collections.abc import Sequence

from _lib import trunks

#: The operator's setting by which a row lays its items on as many lines as they need, and
#: the word that turns it on (DEC-093 point 1).
FLEX_WRAP = "flex-wrap"
WRAP = "wrap"

#: The share of the room a line leaves free that lies before its items, or before an item
#: across its line, by the word that places them; any other word places them at the start.
SHIFTS = {"center": 0.5, "end": 1.0}


def lay_along(
    sizes: Sequence[float], gap: float, width: float, justify: str
) -> tuple[tuple[float, ...], tuple[int, ...]]:
    """Each item's place along the row and the line it lies on, from 0, for items of `sizes`
    in the content's order, `gap` apart, in a row `width` wide, placed by `justify`, a word of
    `justify-content`."""
    runs: list[list[int]] = []
    for index, size in enumerate(sizes):
        run = runs[-1] if runs else []
        reach = sum(sizes[each] for each in run) + gap * len(run) + size
        if run and trunks.held(reach) <= trunks.held(width):
            run.append(index)
        else:
            runs.append([index])
    offsets = [0.0] * len(sizes)
    lines = [0] * len(sizes)
    for line, run in enumerate(runs):
        free = width - sum(sizes[each] for each in run) - gap * (len(run) - 1)
        step = gap
        if justify == "space-between" and len(run) > 1 and free > 0:
            step, free = gap + free / (len(run) - 1), 0.0
        at = free * SHIFTS.get(justify, 0.0)
        for each in run:
            offsets[each], lines[each] = at, line
            at += sizes[each] + step
    return tuple(offsets), tuple(lines)


def lay_across(
    lines: Sequence[int], asked: Sequence[float], gap: float, given: float | None, align: str
) -> tuple[tuple[float, ...], tuple[float, ...], float]:
    """Each item's place and size across the row, and the height its lines and their gaps
    take, zero where it lays no item: for items on `lines`, as `lay_along` gives them, each
    asking for its height in `asked`, the lines `gap` apart, in a row `given` high, or as high
    as its lines where None, each item placed by `align`, a word of `align-items`."""
    heights = [0.0] * (max(lines, default=-1) + 1)
    for line, each in zip(lines, asked, strict=True):
        heights[line] = max(heights[line], each)
    taken = sum(heights) + gap * max(len(heights) - 1, 0)
    if heights and given is not None and given > taken:
        heights = [each + (given - taken) / len(heights) for each in heights]
    tops, at = [], 0.0
    for each in heights:
        tops.append(at)
        at += each + gap
    stretched = align == "stretch"
    sizes = [heights[line] if stretched else each for line, each in zip(lines, asked, strict=True)]
    shift = SHIFTS.get(align, 0.0)
    offsets = [
        tops[line] + (heights[line] - size) * shift for line, size in zip(lines, sizes, strict=True)
    ]
    return tuple(offsets), tuple(sizes), taken
