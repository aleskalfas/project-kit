"""The glass a renderer draws plain, known before it runs (visual-communication DEC-005 point 9,
DEC-100 point 3): each box whose fill is glass in some combination, where the renderer's
declaration does not say its medium draws glass (`glass: True`). Each is a loss reported as
approximated. The renderer reports the same loss in the same words when it runs (`why`)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from _lib import glass
from _lib.plugins import seam
from _lib.scene_walk import walk


def why(
    element: Mapping[str, Any],
    every: Iterable[Mapping[str, Any]],
    declaration: Mapping[str, Any],
) -> str | None:
    """Why the renderer `declaration` declares draws the fill of `element` plain, in words, where
    one of `every`, the colours of a combination by the name a paint takes, gives it glass. None
    where the renderer draws it as it is. Glass is a box's alone."""
    fill = element.get("fill")
    if declaration.get("glass") is True or element.get("type") != "box" or fill is None:
        return None
    if all(glass.of(colours.get(fill)) is None for colours in every):
        return None
    return (
        f"the {declaration['name']} renderer draws no glass, so the fill `{fill}` is drawn in "
        f"its plain colour"
    )


def of(
    scene: Mapping[str, Any],
    declaration: Mapping[str, Any],
    colours: Mapping[str, Mapping[str, Any]],
) -> list[seam.Loss]:
    """The glass of `scene` the renderer `declaration` declares draws plain, each box's once.
    `colours` holds each colour's value in each combination the scene serves, by the name a paint
    takes, then by the key."""
    held = [
        {name: colour}
        for name, by_key in colours.items()
        for colour in by_key.values()
        if glass.of(colour) is not None
    ]
    plugin = str(declaration["name"])
    return [
        seam.Loss(plugin, str(element.get("id")), seam.APPROXIMATED, said)
        for element, _, _ in (walk(scene.get("children", [])) if held else ())
        if "box" in declaration.get("draws", {})
        and (said := why(element, held, declaration)) is not None
    ]
