"""The keys a mapping has that this capability's schema for it does not name.

`pkit schemas validate` refuses such a key, and the commands that read the file pass
over it. So a misspelt key, such as `focusses`, would do nothing without a word
([project-management:DEC-108-project-sets-the-focuses]). This names it, by the one
list of keys, the schema's.
"""

from __future__ import annotations

import functools
import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"

#: A step of `place` into the items of a list.
ITEMS = "[]"


def unknown(given: Iterable[Any], schema: str, *place: str) -> tuple[str, ...]:
    """The keys in `given` that the mapping at `place` in the schema file `schema` does
    not name. Each step of `place` is a property, or `ITEMS`."""
    known = _properties(schema, *place)
    return tuple(str(key) for key in given if key not in known)


@functools.cache
def _properties(schema: str, *place: str) -> frozenset[str]:
    found = json.loads((SCHEMAS / schema).read_text(encoding="utf-8"))
    for step in place:
        found = found["items"] if step == ITEMS else found["properties"][step]
    return frozenset(found["properties"])
