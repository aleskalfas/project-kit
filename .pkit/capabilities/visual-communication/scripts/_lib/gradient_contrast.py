"""How a colour stands to every colour a gradient runs through, where a brand's own values are
judged and nothing is drawn yet (visual-communication DEC-095 point 6).

- **A declared pair over a gradient** (`pair_shortfall`) fails where no colour the gradient runs
  through passes. Where only some fall short, the version states the weakest ratio as a fact,
  since the check of contrast as drawn (`contrast`) decides there.
- **What is see-through under a declared pair** (`see_through`), its plain colour or some
  stops of its gradient, which leaves the pair to the check as drawn.
- **An order's text against one of its ends** (`sides`, `compared`): lighter or darker than the
  end's plain colour, and than each colour its gradient runs through.

`tokens` calls each as it judges a brand. Standard library, `_lib.findings`, `_lib.gradients`
and `_lib.wcag` only.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from _lib import gradients, wcag
from _lib.findings import FACT, FAILS, Finding

#: The fact a brand's version states of a declared pair whose text falls short on some of the
#: colours a gradient runs through, and not on all (DEC-095 point 6).
PAIR_GRADIENT = "pair-gradient"


class DeclaredPair(Protocol):
    """A declared pair, as this module reads one: the role of its text, the role under it, its
    level's name and the least contrast that level needs."""

    @property
    def text(self) -> str: ...
    @property
    def under(self) -> str: ...
    @property
    def level(self) -> str: ...
    @property
    def minimum(self) -> float: ...


def pair_shortfall(
    pair: DeclaredPair, key: str, text: gradients.Colour, under: gradients.Gradient
) -> Finding | None:
    """What a brand's version says of `pair` in the combination `key`, its plain colours
    passing, with its text in the colour `text` over the opaque gradient `under`: a failure, a
    fact, or None where every colour passes. The caller names the version it lies in."""
    weakest, strongest = contrast_over(text, under)
    if strongest < pair.minimum:
        return Finding(
            "pair-contrast",
            FAILS,
            f"`{pair.text}` on the gradient of `{pair.under}` has at most the contrast "
            f"{strongest:.2f} in the combination `{key}`, below the {pair.minimum} its level "
            f"`{pair.level}` needs at every colour the gradient runs through",
            where=pair.text,
        )
    if weakest < pair.minimum:
        return Finding(
            PAIR_GRADIENT,
            FACT,
            f"`{pair.text}` on the gradient of `{pair.under}` falls to the contrast "
            f"{weakest:.2f} in the combination `{key}`, below the {pair.minimum} its level "
            f"`{pair.level}` needs, on some of the colours the gradient runs through: the check "
            f"of contrast as drawn measures each text where it lies",
            where=pair.under,
        )
    return None


def see_through(role: str, under: gradients.Colour) -> tuple[str, str] | None:
    """What of the colour `under` of `role` is see-through, in words, and what to give an opaque
    colour in its place: its plain colour, or where that is opaque, each see-through stop of its
    gradient. None where neither is."""
    if float(under.get("alpha", 1)) < 1:
        return f"`{role}` is translucent", f"`{role}`"
    held = gradients.of(under)
    stops = gradients.see_through_stops(held) if held is not None else {}
    if not stops:
        return None
    named = " and ".join(f"stop {place} (at {position:g})" for place, position in stops.items())
    return (
        f"`{role}` is opaque in its plain colour, but its `{gradients.FILL}` is see-through at "
        f"{named}",
        "that stop" if len(stops) == 1 else "those stops",
    )


def contrast_over(text: gradients.Colour, under: gradients.Gradient) -> tuple[float, float]:
    """The least and the greatest WCAG contrast of the colour `text` on the colours the opaque
    gradient `under` runs through: the least is 1 where the gradient passes the text's own
    luminance."""
    run = _run_through(under)
    ratios = [wcag.contrast_ratio(text, colour) for colour in run]
    found = [wcag.side(text, colour) for colour in run]
    passes = min(found) <= 0 <= max(found)
    return 1.0 if passes else min(ratios), max(ratios)


def sides(text: gradients.Colour, end: gradients.Colour, ground: gradients.Colour) -> list[float]:
    """How much lighter the colour `text` is than the colour `end`, laid over the opaque
    `ground`: than its plain colour, then than each colour its gradient runs through."""
    held = gradients.of(end)
    run = (end, *(_run_through(held) if held is not None else ()))
    return [wcag.side(text, wcag.laid_over(colour, ground)) for colour in run]


def compared(found: Sequence[float]) -> str:
    """How a colour's relative luminance stands to an end's, in words, `found` its `sides`."""
    if min(found) < 0 < max(found):
        return "lighter than some colours and darker than others of"
    side = next((side for side in found if side), 0.0)
    if side > 0:
        return "lighter than"
    return "darker than" if side < 0 else "as light as"


def _run_through(gradient: gradients.Gradient) -> list[gradients.Colour]:
    """The colours `gradient` runs through, as near each other as a renderer is handed them,
    each in canonical form."""
    return [
        {"colorSpace": "srgb", "components": list(components), "alpha": alpha}
        for components, alpha in gradients.Ramp(gradient).colours
    ]
