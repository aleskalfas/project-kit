"""The values of a command's answer, each checked for its type as it is taken, so the code
past this point trusts it. A value of another type raises `TypeError`."""

from __future__ import annotations


def text(value: object) -> str:
    if not isinstance(value, str) or not value:
        raise TypeError(f"{value!r} is no text")
    return value


def optional_text(value: object) -> str | None:
    return None if value is None else text(value)


def texts(value: object) -> tuple[str, ...]:
    """A list of texts, never an empty one."""
    if not isinstance(value, list) or not value:
        raise TypeError(f"{value!r} is no list of texts")
    return tuple(text(v) for v in value)


def flag(value: object) -> bool:
    if not isinstance(value, bool):
        raise TypeError(f"{value!r} is neither true nor false")
    return value
