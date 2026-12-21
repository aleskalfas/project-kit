"""A row that wraps its items at one instance (visual-communication DEC-093 points 1 to 5):
what each item gets, and what the row asks for. The engine (`layout.Instance.wrapped_row`)
says which lists wrap, and hands in the services of the instance that draws the row; `wrapping`
lays the lines."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from _lib import formula as fm
from _lib import wrapping
from _lib.arrangement import Arrangement, held_at_zero


class _Asking(Protocol):
    def asks_for(self, size: str) -> bool: ...


class Item(Protocol):
    """What a row reads of an item it draws: whether its component asks for a size, and what
    it asks for."""

    @property
    def component(self) -> _Asking: ...

    def get(self, *cell: str) -> Any: ...


class Drawer(Protocol):
    """What a row reads of the instance that draws it: its trace; its cells, such as the size
    its part gives the row; a value through its switches, and a formula's value, each at its
    key path; and a list's setting and gap."""

    @property
    def trace(self) -> str: ...

    def get(self, *cell: str) -> Any: ...

    def pick(self, where: str, value: Any) -> tuple[str, Any, str | None]: ...

    def number(self, where: str, raw: Any) -> float: ...

    def setting(self, name: str, key: str) -> str: ...

    def gap(self, name: str) -> float: ...


@dataclass(frozen=True)
class Row:
    """The row `name`, which wraps its `items`: its part's `spec` and its operator's
    `settings`, drawn by `drawer`. `fail` gives the fault, with its finding, for a code, a
    message and a trace."""

    name: str
    spec: Mapping[str, Any]
    settings: Mapping[str, Any]
    items: Sequence[Item]
    drawer: Drawer
    fail: Callable[[str, str, str], Exception]

    def length_of(self, item: Item) -> tuple[str, Any] | None:
        """The key path and the value of the length under `sizes`, by which the row gives
        `item` its width where it asks for none (point 2); None where it asks for one, or the
        row gives none."""
        where, raw = f"parts.{self.name}.row.sizes", self.settings.get("sizes")
        _, value, _ = self.drawer.pick(where, raw)
        if item.component.asks_for("width") or not fm.is_formula(value):
            return None
        return where, raw

    def stretched_to(self, item: Item) -> float:
        """The height a `stretch` gives `item`: its own line's, never the row's (point 4)."""
        return item.get("size", "height")

    def keeps_heights(self) -> bool:
        """Whether each item gets the height it asks for, whatever line it lies on: where the
        row does not stretch its items (point 4). So an item whose width reads its own height
        breaks no line by it."""
        return self.drawer.setting(self.name, "align-items") != "stretch"

    def along(self) -> Arrangement:
        """The items along the row (points 1 to 5), laid on lines against the width its part
        gives it (`wrapping.lay_along`). The row asks for the width of its widest item, and is
        given no size where its part gives no width."""
        if "width" not in self.spec:
            at = f"{self.drawer.trace}/{self.name}"
            raise self.fail("no-size", f"{at}: the row wraps its items, and is given no width", at)
        given = self.drawer.get("part", self.name, "width")
        sizes = [self._width(item) for item in self.items]
        justify = self.drawer.setting(self.name, "justify-content")
        offsets, lines = wrapping.lay_along(sizes, self.drawer.gap(self.name), given, justify)
        return Arrangement(offsets, tuple(sizes), max(sizes, default=0.0), lines=lines)

    def _width(self, item: Item) -> float:
        """The width `item` gets: what it asks for, else the row's length, held at zero. Where
        the row gives no length, an item that asks for none is given none, as under `sizes:
        own` (point 2)."""
        length = self.length_of(item)
        if length is None:
            return held_at_zero(item.get("preferred", "width"))
        return held_at_zero(self.drawer.number(*length))

    def across(self) -> Arrangement:
        """The items across the row's lines (points 4 and 5), as `wrapping.lay_across` lays
        them: each asks for its held height, and under `stretch` one that asks for none asks
        nothing of its line. The row asks for its lines and their gaps."""
        align = self.drawer.setting(self.name, "align-items")
        asked = [
            held_at_zero(item.get("preferred", "height"))
            if item.component.asks_for("height") or align != "stretch"
            else 0.0
            for item in self.items
        ]
        given = self.drawer.get("part", self.name, "height") if "height" in self.spec else None
        lines = self.drawer.get("main", self.name).lines
        gap = self.drawer.gap(self.name)
        return Arrangement(*wrapping.lay_across(lines, asked, gap, given, align))
