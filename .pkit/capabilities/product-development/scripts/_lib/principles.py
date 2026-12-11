"""A principle's content as the commands take it from the person's words (DEC-002 point 5): its
fields, each a flag of its own, the words cleaned of the space around them, and the file's content
built in one shape, so the commands that start and edit a principle, and the view that shows it,
read one list."""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from typing import Any

from _lib import layout
from _lib.writes import Refused

#: Each field of a principle the person writes, with how a reader names it, in the file's order.
FIELDS = {
    "title": "title",
    "statement": "in one sentence",
    "field": "field",
    "in-full": "in full",
    "mechanism": "why it works",
    "where-it-holds": "where it holds",
}

#: The fields a principle may leave out until the person writes them.
OPTIONAL = ("in-full", "where-it-holds")

#: What each field's flag asks for.
_ASKS = {
    "title": "A short name for the principle.",
    "statement": "The principle in one sentence.",
    "field": "The field it belongs to, such as the psychology of habits.",
    "in-full": "The principle stated in full.",
    "mechanism": "Why it works: the mechanism through which it acts on people.",
    "where-it-holds": (
        "The people, settings and times it is known to hold for, and where it does not."
    ),
}


def add_flags(parser: argparse.ArgumentParser, *, required: bool) -> None:
    """Add a flag for each field, the fields no principle may leave out required where
    `required`."""
    for name, asks in _ASKS.items():
        parser.add_argument(
            f"--{name}",
            dest=name.replace("-", "_"),
            required=required and name not in OPTIONAL,
            help=asks,
        )


def given(args: argparse.Namespace) -> dict[str, str]:
    """The fields `args` gives, each its words cleaned of the space around them. Raises Refused for
    a field given with no words."""
    found: dict[str, str] = {}
    for name in FIELDS:
        value = getattr(args, name.replace("-", "_"), None)
        if value is None:
            continue
        words = str(value).strip()
        if not words:
            raise Refused(f"`--{name}` is given with no words: write some, or leave the flag out")
        found[name] = words
    return found


def content(principle_id: str, fields: Mapping[str, Any]) -> dict[str, Any]:
    """A principle's file: its binding, its id and its fields."""
    return {
        "pkit_schema": layout.PRINCIPLE,
        "schema_version": 1,
        "id": principle_id,
        **{name: fields[name] for name in FIELDS if fields.get(name)},
    }
