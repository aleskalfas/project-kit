"""What the library reads from the registry of kinds when it runs: the lines a kind's
released writers wrote after it, and the kinds some reader counts.

The registry, `schemas/machine-notes.yaml`, is the one home of both, so the library
reads them there and keeps no copy ([pkit:ADR-119] point 3). It is read once in a
process, on the first question, and a registry that cannot be read raises.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from functools import cache, lru_cache
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

REGISTRY = Path(__file__).resolve().parents[3] / "schemas/machine-notes.yaml"

#: A value an act fills in, as the registry spells one.
_VALUE = re.compile(r"<[a-z_]+>")

#: One released tail: a pattern for each of its lines, in order.
Tail = tuple[re.Pattern[str], ...]


@lru_cache(maxsize=1)
def _kinds() -> Mapping[str, Any]:
    return YAML(typ="safe").load(REGISTRY.read_text(encoding="utf-8"))["kinds"]


@cache
def released_tails(kind: str) -> tuple[Tail, ...] | None:
    """Each tail a released writer of ``kind`` wrote, or None for a kind no reader
    grants by, which the registry lists none for."""
    tails = _kinds()[kind].get("released_tails")
    return None if tails is None else tuple(tuple(map(_pattern, tail)) for tail in tails)


@lru_cache(maxsize=1)
def counted_kinds() -> frozenset[str]:
    """The kinds some reader counts in a comment, a review or a body. A label's mark is
    read in a label's description alone."""
    return frozenset(
        name
        for name, kind in _kinds().items()
        if kind.get("readers") and kind["stands_in"] != ["label"]
    )


def _pattern(spelled: str) -> re.Pattern[str]:
    """What matches a line spelled as the registry has it, whatever its values."""
    return re.compile(r"[^\s>]*".join(map(re.escape, _VALUE.split(spelled))))
