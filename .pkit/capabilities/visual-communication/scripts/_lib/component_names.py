"""What a component's file names by a word YAML reads as true, false or null, so by no name
(visual-communication DEC-002 point 4), found when the component is read. The engine
(`layout.Component`) judges the names of parts, of what `lists` declares and of run styles
where it reads each; here, the names it would else read as any other, and an option's words.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any

from _lib.names import quoted, yaml_value

#: What each key of a component whose mapping declares names declares, in words. A top's
#: layouts are apart, since each declares its slots too.
DECLARED = {"options": "an option", "states": "a state", "values": "a value"}


def problems(data: Mapping[str, Any]) -> list[tuple[str, str]]:
    """Each option, state, value, field, layout and slot the component `data` declares under a
    word YAML reads as another value than text, as `(key path, message)`: a field or a slot
    at any depth of its schema."""
    return [
        (where, f"names {what} {quoted(name)}: a name is a word YAML reads as text")
        for where, what, name in _declared(data)
        if yaml_value(name) is not None
    ]


def words_problem(option: str, words: Any) -> str | None:
    """Why the list `words` gives the option `option` no words, where YAML reads one of them
    as another value than text, naming each such word; None where it reads none so, or where
    `words` is no list."""
    if not isinstance(words, list):
        return None
    read = [word for word in words if yaml_value(word) is not None]
    if not read:
        return None
    return (
        f"the option `{option}` lists {' and '.join(quoted(word) for word in read)}: "
        "an option's word is one YAML reads as text"
    )


def no_use(use: Any) -> str:
    """Why `use`, which names no library and component by the shape of names, is no use."""
    return f"`{use}` is not `<library>/<component>`{_read_in(use)}"


def no_component(use: Any) -> str:
    """Why `use`, which leads to no component, leads to none."""
    return f"no component `{use}`{_read_in(use)}"


def _read_in(use: Any) -> str:
    """What a refusal of `use` adds where YAML reads a name in it as another value than text,
    so no library and no component takes that name; else nothing."""
    read = [name for name in str(use).split("/") if yaml_value(name) is not None]
    return f": {quoted(read[0])} is no name" if read else ""


def _declared(data: Mapping[str, Any]) -> Iterator[tuple[str, str, str]]:
    """Each name the component declares, as `(key path, what it names, name)`."""
    for key, what in DECLARED.items():
        for name in _mapping(data.get(key)):
            yield f"{key}.{name}", what, name
    yield from _fields("fields", data.get("fields"))
    for layout, declared in _mapping(data.get("layouts")).items():
        yield f"layouts.{layout}", "a layout", layout
        for slot, schema in _mapping(_mapping(declared).get("slots")).items():
            where = f"layouts.{layout}.slots.{slot}"
            yield where, "a slot", slot
            yield from _fields(where, schema)


def _fields(where: str, schema: Any) -> Iterator[tuple[str, str, str]]:
    """Each field the schema at `where` declares, in its properties or its items', at any
    depth."""
    schema = _mapping(schema)
    for name, each in _mapping(schema.get("properties")).items():
        at = f"{where}.properties.{name}"
        yield at, "a field", name
        yield from _fields(at, each)
    if "items" in schema:
        yield from _fields(f"{where}.items", schema["items"])


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}
