"""What a list's `flex-wrap` and its `sizes` may not do together (visual-communication DEC-093
points 1, 2 and 9), found when the component is read. The engine
(`layout.Component._read_repeat`) reads each setting on its own, and hands in how it takes a
switch's branches."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

from _lib import formula as fm
from _lib.wrapping import FLEX_WRAP, WRAP

#: A set of branches that hold together, each by what its switch names in `by`.
Chosen = Mapping[str, str]


def on_a_column(part: str) -> str:
    """Why the column `part` takes no `flex-wrap` (point 1)."""
    return (
        f"the column `{part}` takes no `{FLEX_WRAP}`: only a row wraps its items onto further lines"
    )


def problems(
    part: str,
    operator: str,
    settings: Mapping[str, Any],
    *,
    cross_size: str,
    sets: Callable[[Sequence[Any]], Iterable[Chosen]],
    taken: Callable[[str, Any, Chosen], tuple[str, Any]],
    described: Callable[[Chosen], str],
    reads_height: Callable[[Any, Chosen], bool],
) -> list[tuple[str, str, str]]:
    """What the settings `settings` of the list `part`, laid by `operator`, break together, as
    `(code, key path, message)`: a length under `sizes` where the row does not wrap; `equal` or
    `shares` where it wraps, or a `cross_size` that gives a size, each a key its format does
    not allow; and a length that reads the row's height, itself or through a named value,
    which it may not reach (point 2). It is judged for each set of the options, the size axes
    and `:as` that hold together, and each is found once, at the branch that breaks it, for the
    first set that does.

    `cross_size` is the key of the setting that sizes each item across the line. `sets` gives
    each set of branches that values take together, `taken` the key path and the value a value
    takes under a set, `described` a set in words, and `reads_height` whether a formula reads
    the row's height under a set."""
    base = f"parts.{part}.{operator}"
    found: dict[tuple[str, str], str] = {}
    keys = (FLEX_WRAP, "sizes", cross_size)
    for chosen in sets([settings[key] for key in keys if key in settings]):
        at = described(chosen)
        wraps = False
        if FLEX_WRAP in settings and operator == "row":
            wraps = taken(f"{base}.{FLEX_WRAP}", settings[FLEX_WRAP], chosen)[1] == WRAP
        if "sizes" in settings:
            where, sizes = taken(f"{base}.sizes", settings["sizes"], chosen)
            if fm.is_formula(sizes) and not wraps:
                found.setdefault(
                    ("component-shape", where),
                    f"the list `{part}` gives a length under `sizes`{at}, and does not wrap: "
                    f"only a row that says `{FLEX_WRAP}: {WRAP}` takes one, the width of each "
                    "item that asks for none",
                )
            elif wraps and sizes in ("equal", "shares"):
                found.setdefault(
                    ("component-shape", where),
                    f"the row `{part}` wraps{at}, and shares its line by `sizes: {sizes}`, "
                    "which fits every item on one line, so none would wrap: it takes `own` or "
                    "a length",
                )
            elif wraps and fm.is_formula(sizes) and reads_height(sizes, chosen):
                found.setdefault(
                    ("formula-reach", where),
                    f"the length `{sizes}` under `sizes` of the row `{part}` reads the row's "
                    f"height{at}, which rests on its lines, and so on the widths the length "
                    "gives: it may read the row's width",
                )
        if wraps and cross_size in settings:
            where, value = taken(f"{base}.{cross_size}", settings[cross_size], chosen)
            if value is not None:
                found.setdefault(
                    ("component-shape", where),
                    f"the row `{part}` wraps{at}, and gives `{cross_size}`: each line of a row "
                    "that wraps is as tall as its items ask",
                )
    return [(code, where, message) for (code, where), message in found.items()]
