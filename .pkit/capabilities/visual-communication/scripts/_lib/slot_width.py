"""The width a slot gives the component its content places (visual-communication DEC-094): the
part's `width`, whatever that component asks for, or its `fallback-width`, only where that
component asks for no width of its own. Where it asks for one, the part draws as though it
gave neither. So whoever asks what gives a part's size reads the key path and the formula
`given` finds, and every rule on a part's width holds of a fallback as it stands."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Protocol

#: The key under which a `slot` part gives its fallback width (point 1).
FALLBACK_WIDTH = "fallback-width"


class _Asking(Protocol):
    def asks_for(self, size: str) -> bool: ...


class Placed(Protocol):
    """What a slot's width reads of the component it places: whether it asks for a size, as
    the component that draws it does, a brand's drawing included."""

    @property
    def component(self) -> _Asking: ...


def two_widths(part: str) -> str:
    """Why the slot `part` may not give `fallback-width` beside `width` (point 1)."""
    return (
        f"the slot `{part}` gives `width` and `{FALLBACK_WIDTH}`: `width` holds whatever its "
        "component asks for, so the fallback would never be used; give one of them"
    )


def given(
    part: str, kind: str, spec: Mapping[str, Any], size: str, placed: Placed | None
) -> tuple[str, Any] | None:
    """The key path and the formula, or its switch, by which the part `part` of `kind` gives
    its `size`, a place too: the key of that name where `spec` writes it, so a slot refused
    for giving both widths draws at its `width`; else a slot's fallback, for the width of a
    component `placed` that asks for none (point 2). None where the part gives none."""
    if size in spec:
        return f"parts.{part}.{size}", spec[size]
    if kind != "slot" or size != "width" or FALLBACK_WIDTH not in spec:
        return None
    if placed is None or placed.component.asks_for("width"):
        return None
    return f"parts.{part}.{FALLBACK_WIDTH}", spec[FALLBACK_WIDTH]
