"""A brand's one glass: what it may write beside the plain colour of the role `family.glass`, and
how the code holds it (visual-communication DEC-100 points 1 and 2).

- **As a brand writes it,** under the key `glass` beside the plain colour: a `blur`, a length, and
  a `tint`, a see-through colour. Either may alias another token. No other token holds the key.
- **As the code holds it** (`Glass`): the `blur` in px, and the `tint` in canonical form. A colour
  in canonical form holds it under its key, beside its components, so what reads the plain colour
  alone reads every colour alike.

Which output draws it, and what each that does not reports, is `glass_losses`'. Standard library
only.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

#: The one role a brand may give as glass.
ROLE = "family.glass"

#: The key a brand writes its glass under, and a colour in canonical form holds it under.
KEY = "glass"

#: What the key holds, each with its type.
_MEMBERS = {"blur": "dimension", "tint": "color"}

#: A glass as the code holds it: `blur`, in px, and `tint`, a colour in canonical form.
Glass = Mapping[str, Any]


def resolved(given: Any, value_of: Callable[[str, Any, str], Any]) -> Glass:
    """The glass a brand writes as `given`, `value_of` giving each member's value from its type,
    what is written and the member's name. Raises ValueError, saying what is wrong, but of a
    member's value, which `value_of` judges."""
    if not isinstance(given, Mapping) or set(given) != set(_MEMBERS):
        members = " and ".join(f"`{member}`" for member in _MEMBERS)
        raise ValueError(f"does not hold exactly {members}")
    held = {name: value_of(type_, given[name], name) for name, type_ in _MEMBERS.items()}
    blur = float(held["blur"]["value"])
    if blur < 0:
        raise ValueError("has a `blur` below 0")
    if float(held["tint"].get("alpha", 1)) >= 1:
        raise ValueError("has an opaque `tint`, which would hide all that lies behind it")
    return {"blur": blur, "tint": held["tint"]}


def of(colour: Mapping[str, Any] | None) -> Glass | None:
    """The glass `colour` holds; None where it holds none, or is no colour."""
    return None if colour is None else colour.get(KEY)
