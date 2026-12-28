"""The command's interpreter: the values of a parsed TOML document, each checked for its type
as it is taken, so the code past this point trusts it.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.names import FormError


def table(holder: Mapping[str, Any], *keys: str) -> Mapping[str, Any]:
    """The table under `keys`, one inside the other, empty where the document has none."""
    found: Any = holder
    for key in keys:
        found = found.get(key, {})
        if not isinstance(found, Mapping):
            raise FormError(f"`{key}` is no table")
    return found


def tables(holder: Mapping[str, Any], key: str) -> list[Mapping[str, Any]]:
    """The list of tables under `key`, empty where the document has none."""
    found = items(holder, key)
    if not all(isinstance(item, Mapping) for item in found):
        raise FormError(f"`{key}` holds something other than tables")
    return found


def items(holder: Mapping[str, Any], key: str) -> list[Any]:
    """The list under `key`, empty where the document has none."""
    found = holder.get(key, [])
    if not isinstance(found, list):
        raise FormError(f"`{key}` is no list")
    return found


def text(holder: Mapping[str, Any], key: str) -> str:
    """The words under `key`, which must be there."""
    found = optional_text(holder, key)
    if not found:
        raise FormError(f"it gives no `{key}` where one is needed")
    return found


def optional_text(holder: Mapping[str, Any], key: str) -> str | None:
    """The words under `key`, or None where the document has none."""
    found = holder.get(key)
    if found is not None and not isinstance(found, str):
        raise FormError(f"`{key}` is not text")
    return found
