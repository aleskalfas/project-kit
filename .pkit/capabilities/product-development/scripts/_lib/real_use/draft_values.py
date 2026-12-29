"""The values of a draft of what is known of a field, read from the YAML document a person's command
takes (product-development DEC-012 points 1 to 3; DEC-014 point 5), each refused in words that say
where it stands and what may stand there. Words are taken as they are shown, on one line and with no
sign a terminal acts on, so that what is written is what the person saw. Which keys a draft holds is
its own module's: `field_place_document` for a field place, `field_model_document` for a product's
list of models."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any, TypeVar

from _lib.common import ids
from _lib.common.plain_text import one_line
from _lib.common.writes import Refused
from _lib.real_use import cited

T = TypeVar("T")


def mapping(value: object, keys: tuple[str, ...], at: str) -> Mapping[str, Any]:
    """`value`, which stands at `at`, as a mapping that holds only `keys`."""
    named = ", ".join(f"`{key}`" for key in keys)
    if not isinstance(value, Mapping):
        raise Refused(f"{at} is no mapping of {named}")
    unknown = [str(key) for key in value if key not in keys]
    if unknown:
        raise Refused(f"{at} holds `{unknown[0]}`, and only these may stand there: {named}")
    return value


def optional_list(
    data: Mapping[str, Any], key: str, read_one: Callable[[object, str], T], at: str = ""
) -> tuple[T, ...]:
    """Each entry of the list `data` holds under `key`, none where it leaves the key out."""
    where = f"{at}, `{key}`" if at else f"`{key}`"
    entries = data.get(key, [])
    if not isinstance(entries, list) or (key in data and not entries):
        raise Refused(f"{where} is no list of one or more entries")
    return tuple(read_one(each, f"{where}, entry {index}") for index, each in enumerate(entries, 1))


def words(entry: Mapping[str, Any], key: str, at: str) -> str:
    """The words `entry` gives as `key`, on one line."""
    value = entry.get(key)
    given = one_line(value) if isinstance(value, str) else ""
    if not given:
        raise Refused(f"{at} gives no words as `{key}`")
    return given


def number(value: object, at: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise Refused(f"{at}: `{value}` is no number, a whole one from 1")
    return value


def each_once(named: Sequence[object], what: str) -> None:
    """Refuse a draft that writes twice one of what it names by `named`, its number or its id."""
    twice = [each for index, each in enumerate(named) if each in named[:index]]
    if twice:
        raise Refused(f"the draft writes the {what} {twice[0]} twice: write it once")


def sources(entry: Mapping[str, Any], at: str, without: str) -> list[str]:
    """The slugs of the evidence records `entry` lists under `sources`, each once. Raises Refused
    where it lists none, saying what is to be done `without` one."""
    given = entry.get(cited.SOURCES)
    if not isinstance(given, list) or not given:
        raise Refused(f"{at} names no source: {without}")
    wrong = [str(each) for each in given if not isinstance(each, str) or not ids.is_slug(each)]
    if wrong:
        raise Refused(f"{at}: `{wrong[0]}` is no slug of an evidence record")
    return list(dict.fromkeys(given))
