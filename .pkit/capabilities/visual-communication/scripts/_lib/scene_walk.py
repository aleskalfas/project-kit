"""Walking a scene as it holds its elements (`Scene.to_dict()`): each element in draw order with
where its parent stands (visual-communication DEC-005 point 5), and each page.

Standard library only: any reader of a scene may import it.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from typing import Any


def walk(
    elements: Sequence[Mapping[str, Any]], x: float = 0.0, y: float = 0.0
) -> Iterator[tuple[Mapping[str, Any], float, float]]:
    """Each element in draw order, with the place of its parent's origin."""
    for element in elements:
        yield element, x, y
        if element.get("type") == "group":
            yield from walk(
                element.get("children", []),
                x + float(element.get("x", 0)),
                y + float(element.get("y", 0)),
            )


def pages(scene: Mapping[str, Any]) -> Iterator[Mapping[str, Any]]:
    """Each page of a scene, in draw order."""
    wanted = set(scene.get("pages", []))
    for element, _, _ in walk(scene.get("children", [])):
        if element.get("id") in wanted:
            yield element
