"""WCAG's contrast of one colour drawn on another, both in canonical form (visual-communication
DEC-004 point 8): the ratio (`contrast_ratio`), and which of the two is the lighter (`side`). A
translucent colour is laid over the opaque one under it first (`laid_over`).

Standard library only.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


def contrast_ratio(text: Mapping[str, Any], under: Mapping[str, Any]) -> float:
    """The WCAG contrast of the colour `text` drawn on the opaque colour `under`, both in
    canonical form: a translucent text is laid over `under` first."""
    drawn = laid_over(text, under)["components"]
    lighter, darker = sorted((_luminance(drawn), _luminance(under["components"])), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def side(text: Mapping[str, Any], under: Mapping[str, Any]) -> float:
    """How much lighter the colour `text` is, drawn on the opaque colour `under`, than `under`
    itself, by WCAG's relative luminance: below zero where it is darker."""
    drawn = laid_over(text, under)
    return _luminance(drawn["components"]) - _luminance(under["components"])


def laid_over(top: Mapping[str, Any], under: Mapping[str, Any]) -> dict[str, Any]:
    """The colour `top` laid over the opaque colour `under`, both in canonical form, as the
    opaque colour drawn, in canonical form."""
    alpha = top["alpha"]
    components = [
        t * alpha + u * (1 - alpha)
        for t, u in zip(top["components"], under["components"], strict=True)
    ]
    return {"colorSpace": "srgb", "components": components, "alpha": 1}


def _luminance(components: Iterable[float]) -> float:
    def linear(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (linear(c) for c in components)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b
