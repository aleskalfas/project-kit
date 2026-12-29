"""A YAML document an agent wrote in product-development's folder of the agent workspace, read as
the mapping, the lists and the words a command takes, each refused in words that name the file and
the key. Which keys a document holds is its own module's: `note_document` for the research save, and
`look_document` for the look at pictures."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.common.reading import ReadError, load_yaml
from _lib.common.writes import Refused


def mapping(text: str, where: str, keys: tuple[str, ...]) -> Mapping[str, Any]:
    """The mapping the document `text`, the file `where`, holds. Raises Refused where it is none,
    or holds a key that is none of `keys`."""
    try:
        data = load_yaml(text, where)
    except ReadError as exc:
        raise Refused(f"`{where}` cannot be read: {exc}") from exc
    if not isinstance(data, Mapping):
        raise Refused(f"`{where}` is no mapping of {', '.join(keys)}")
    unknown = sorted(str(key) for key in data if key not in keys)
    if unknown:
        raise Refused(
            f"`{where}` holds {', '.join(f'`{key}`' for key in unknown)}, and a document holds "
            f"only {', '.join(f'`{key}`' for key in keys)}"
        )
    return data


def entries(value: object, key: str, keys: tuple[str, ...], where: str) -> list[Mapping[str, Any]]:
    """`value`, the document's `key`, as a list of mappings holding only `keys`. Raises Refused
    where it is none."""
    if not isinstance(value, list) or not all(isinstance(each, Mapping) for each in value):
        raise Refused(f"`{where}`: its `{key}` is no list of mappings")
    for index, entry in enumerate(value, start=1):
        unknown = sorted(str(name) for name in entry if name not in keys)
        if unknown:
            named = ", ".join(f"`{name}`" for name in unknown)
            allowed = ", ".join(f"`{name}`" for name in keys)
            raise Refused(
                f"`{where}`: its `{key}` entry {index} holds {named}, and one holds only {allowed}"
            )
    return value


def words(entry: Mapping[str, Any], name: str, key: str, index: int, where: str) -> str:
    """The words `entry`, the `index`th of the document's `key`, gives as `name`. Raises Refused
    where it gives none."""
    value = entry.get(name)
    if not isinstance(value, str) or not value.strip():
        raise Refused(f"`{where}`: its `{key}` entry {index} gives no words as `{name}`")
    return value
