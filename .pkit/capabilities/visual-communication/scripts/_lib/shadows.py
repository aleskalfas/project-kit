"""A box's shadow as a brand writes it, and as the code holds it (visual-communication DEC-098
points 1 and 2).

- **As a brand writes it,** a token of DTCG's type `shadow`: one layer or a list, the first on
  top, each with exactly a colour, two offsets, a blur and a spread. A colour or a length may
  alias another token. `inset: true`, an inner shadow, is refused.
- **As the code holds it** (`Layers`): each layer's plain colour in canonical form, `color`, and
  its lengths in px, under DTCG's names (`LENGTHS`).
- **Over a value axis** a shadow changes its colours alone. `moved` says what else it changes.

How a shadow lies about a box is `shadow_laying`'s. Standard library only.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

#: The type of a shadow role, as DTCG names it.
SHADOW = "shadow"

#: The lengths of a layer, by DTCG's names.
LENGTHS = ("offsetX", "offsetY", "blur", "spread")

#: What each layer holds, each with its type; and the key of an inner shadow.
_MEMBERS = {"color": "color", **dict.fromkeys(LENGTHS, "dimension")}
_INSET = "inset"

#: A layer as the code holds it, and a shadow, its first layer on top.
Layer = Mapping[str, Any]
Layers = tuple[Layer, ...]


def resolved(given: Any, value_of: Callable[[str, Any, str], Any]) -> Layers:
    """The shadow a brand writes as `given`, `value_of` giving each member's value from its type,
    what is written and where it lies. Raises ValueError, saying what is wrong, but of a
    member's value, which `value_of` judges."""
    written = given if isinstance(given, list) else [given]
    if not written:
        raise ValueError("lists no layer of a shadow")
    found = []
    for place, layer in enumerate(written, start=1):
        if not isinstance(layer, Mapping) or set(layer) - {_INSET} != set(_MEMBERS):
            members = ", ".join(f"`{member}`" for member in _MEMBERS)
            raise ValueError(f"has a layer {place} that does not hold exactly {members}")
        if layer.get(_INSET, False) is not False:
            raise ValueError(f"has a layer {place} with `{_INSET}`, and no inner shadow is drawn")
        held = {
            member: value_of(type_, layer[member], f"layer {place}.{member}")
            for member, type_ in _MEMBERS.items()
        }
        lengths = {name: float(held[name]["value"]) for name in LENGTHS}
        if lengths["blur"] < 0:
            raise ValueError(f"has a layer {place} whose `blur` is below 0")
        found.append({"color": held["color"], **lengths})
    return tuple(found)


def moved(before: Layers | None, now: Layers | None) -> str | None:
    """What a value mode changes of a shadow beside its colours, in words: from `before`, at the
    axis's default, to `now`, each None where the brand gives none. None where it changes
    nothing else."""
    if before is None or now is None:
        return None if before is now else "given in one of the two modes alone"
    if len(before) != len(now):
        return f"its number of layers, from {len(before)} to {len(now)}"
    for place, (one, other) in enumerate(zip(before, now, strict=True), start=1):
        for name in LENGTHS:
            if one[name] != other[name]:
                return f"the `{name}` of layer {place}, from {one[name]:g} to {other[name]:g} px"
    return None
