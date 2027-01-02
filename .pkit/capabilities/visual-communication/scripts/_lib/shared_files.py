"""Which combinations of modes share one file of a format that holds several, and under which key
(visual-communication DEC-023 points 1 and 2, DEC-102 point 1).

A renderer's declaration says what a format tells apart, as plain data: under `holds-modes`, the
reader's signals that name a value axis's modes, and under `holds-sizes`, the modes of a size
axis a window's width tells apart. This module groups a piece's combinations by them, and holds
none of its own.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from _lib import keys, tokens
from _lib.scene_walk import pages

#: The modes of each size axis a format tells apart by the window's width.
Sizes = Mapping[str, Sequence[str]]


def page_width(scene: Mapping[str, Any]) -> float | None:
    """The width of the size `scene` is drawn at, its widest page's (DEC-102 point 2). None where
    its size takes a file of its own whatever its name: its pages are fixed pages, or it has
    none."""
    if scene.get("fixed-pages") is True:
        return None
    return max((float(page["width"]) for page in pages(scene)), default=None)


def files_of(
    combinations: Sequence[Mapping[str, str]],
    axes: Mapping[str, tokens.Axis],
    pairs: Mapping[str, Mapping[str, Any]],
    sizes: Sizes | None = None,
    widths: Mapping[str, float | None] | None = None,
) -> list[tuple[str, ...]]:
    """The keys of `combinations`, grouped by the file of a format that reads the signal pairs
    `pairs` and tells `sizes` apart, as a renderer's declaration names them, `widths` the width
    each key's scene gives it (`page_width`), by the key.

    Combinations share a file where they differ only in modes that `pairs` pairs with a reader's
    signal, on axes of kind `value`, and in modes that `sizes` names, on axes of kind `size`. Any
    other mode takes a file of its own, and so does a size with no width, and the later of two
    equally wide, in the axis's order. Each file's keys come in key order, the first naming it,
    and the files in the order of their first keys."""
    told = sizes or {}
    one_size: dict[tuple[tuple[str, str | None], ...], list[Mapping[str, str]]] = {}
    for combination in combinations:
        mark = tuple(
            (axis, None if _paired(axis, mode, axes, pairs) else mode)
            for axis, mode in sorted(combination.items())
        )
        one_size.setdefault(mark, []).append(combination)
    files: list[list[str]] = []
    sharing: dict[tuple[tuple[str, str | None], ...], dict[float, list[str]]] = {}
    for mark, held in sorted(one_size.items(), key=lambda each: _place(each[1][0], axes)):
        named = [keys.key_of(combination, axes) for combination in held]
        width = (widths or {}).get(named[0])
        kept = tuple((axis, mode) for axis, mode in mark if not _told_apart(axis, mode, axes, told))
        beside = sharing.setdefault(kept, {})
        if width is None or kept == mark or round(width, 2) in beside:
            files.append(named)
        else:
            beside[round(width, 2)] = named
    files += [[key for named in each.values() for key in named] for each in sharing.values()]
    found = [tuple(sorted(group, key=keys.key_order)) for group in files if group]
    return sorted(found, key=lambda group: keys.key_order(group[0]))


def _place(combination: Mapping[str, str], axes: Mapping[str, tokens.Axis]) -> tuple[int, ...]:
    """Where a combination's sizes stand in their axes' own orders."""
    return tuple(
        axes[axis].modes.index(mode)
        for axis, mode in sorted(combination.items())
        if axes[axis].kind == "size"
    )


def _paired(
    axis: str, mode: str, axes: Mapping[str, tokens.Axis], pairs: Mapping[str, Mapping[str, Any]]
) -> bool:
    """Whether `mode` of `axis` pairs with a reader's signal. A size axis is the whole page's, so
    no signal switches its values alone."""
    return axes[axis].kind != "size" and mode in pairs.get(axis, {}).get("pairs", {})


def _told_apart(axis: str, mode: str | None, axes: Mapping[str, tokens.Axis], sizes: Sizes) -> bool:
    """Whether a window's width tells `mode` of the size axis `axis` apart."""
    return axes[axis].kind == "size" and mode in sizes.get(axis, ())
