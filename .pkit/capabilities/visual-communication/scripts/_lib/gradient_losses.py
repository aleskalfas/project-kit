"""The gradients a renderer will draw plain, known before it runs (visual-communication DEC-005
point 9, DEC-095 points 3 and 7), each a loss reported as approximated:

- **a line the engine marks** as one that can carry none, whose colour gives it one in some
  combination, whatever the renderer. The renderer reports the same loss in the same words
  when it runs (`gradient_laying.loss_of`);
- **every gradient of a part,** where the renderer's declaration does not say its medium draws
  them (`gradients: True`).
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any

from _lib import gradient_laying, gradients
from _lib.plugins import seam
from _lib.scene_walk import walk

#: Each paint that may take a gradient, by the type of the element it paints.
_PAINTS = {
    "box": {"fill": gradient_laying.fill_of, "stroke": gradient_laying.edge_of},
    "ellipse": {"fill": gradient_laying.fill_of, "stroke": gradient_laying.edge_of},
    "line": {"stroke": gradient_laying.stroke_of},
}


def of(
    scene: Mapping[str, Any],
    declaration: Mapping[str, Any],
    colours: Mapping[str, Mapping[str, Any]],
) -> list[seam.Loss]:
    """The gradients of `scene` the renderer `declaration` declares draws plain, each element's
    once. `colours` holds each colour's value in each combination the scene serves, by the name
    a paint takes, then by the key."""
    if not any(_lit(by_key) for by_key in colours.values()):
        return []
    plugin = str(declaration["name"])
    draws = declaration.get("gradients") is True
    keys = {key for by_key in colours.values() for key in by_key}
    at = {key: {name: by_key.get(key) for name, by_key in colours.items()} for key in sorted(keys)}
    found = []
    for element, _, _ in walk(scene.get("children", [])):
        if element.get("type") not in declaration.get("draws", {}):
            continue  # it refuses the element whole
        whys = _whys(element, at, plugin, draws=draws)
        found.extend(
            seam.Loss(plugin, str(element.get("id")), seam.APPROXIMATED, why)
            for why in dict.fromkeys(whys)
        )
    return found


def _lit(by_key: Mapping[str, Any]) -> bool:
    return any(
        colour is not None and any(key in colour for key in gradients.KEYS)
        for colour in by_key.values()
    )


def _whys(
    element: Mapping[str, Any],
    at: Mapping[str, Mapping[str, Any]],
    plugin: str,
    *,
    draws: bool,
) -> Iterator[str]:
    """Why each gradient of `element` is drawn plain, in words."""
    if element.get("type") == "line":
        yield from (why for held in at.values() if (why := gradient_laying.loss_of(element, held)))
    if draws:
        return
    for prop, laid_of in _PAINTS.get(str(element.get("type")), {}).items():
        if any(laid_of(element, held) is not None for held in at.values()):
            yield (
                f"the {plugin} renderer draws no gradient, so the {prop} `{element[prop]}` is "
                f"drawn in its plain colour"
            )
