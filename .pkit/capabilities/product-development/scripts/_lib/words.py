"""A kind of record whose fields the person writes in words (DEC-002 points 5 and 8): each field a
flag of its own, the words cleaned of the space around them, a field with a set of answers held to
it, and the file's content built in one shape; and how a command that changes such a record takes
the change, each field given replacing its words whole and each optional one cleared taken out. The
commands that start, change and show a record read one list of its fields."""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.writes import Refused


@dataclass(frozen=True)
class Field:
    """One field: how a reader names it, what its flag asks for, whether a record may leave it out,
    and the answers it takes, where it takes one of a set."""

    label: str
    asks: str
    optional: bool = False
    choices: tuple[str, ...] = ()


@dataclass(frozen=True)
class Words:
    """A kind of record: the schema its file is bound to, and its fields, in the file's order."""

    schema: str
    fields: Mapping[str, Field]

    @property
    def optional(self) -> tuple[str, ...]:
        """The fields a record may leave out until the person writes them."""
        return tuple(name for name, each in self.fields.items() if each.optional)

    def add_flags(self, parser: argparse.ArgumentParser, *, required: bool) -> None:
        """Add a flag for each field, the fields no record may leave out required where `required`,
        and, where not, `--clear` for the optional ones."""
        for name, each in self.fields.items():
            parser.add_argument(
                f"--{name}",
                dest=_dest(name),
                required=required and not each.optional,
                choices=each.choices or None,
                help=each.asks,
            )
        if not required and self.optional:
            parser.add_argument(
                "--clear",
                action="append",
                choices=self.optional,
                default=[],
                help="Take out a field a record may leave out.",
            )

    def given(self, args: argparse.Namespace) -> dict[str, str]:
        """The fields `args` gives, each its words cleaned of the space around them. Raises Refused
        for a field given with no words."""
        found: dict[str, str] = {}
        for name in self.fields:
            value = getattr(args, _dest(name), None)
            if value is None:
                continue
            words = str(value).strip()
            if not words:
                raise Refused(
                    f"`--{name}` is given with no words: write some, or leave the flag out"
                )
            found[name] = words
        return found

    def content(self, record_id: str, fields: Mapping[str, Any]) -> dict[str, Any]:
        """A record's file: its binding, its id and its fields."""
        return {
            "pkit_schema": self.schema,
            "schema_version": 1,
            "id": record_id,
            **{name: fields[name] for name in self.fields if fields.get(name)},
        }

    def changed(
        self, data: Mapping[str, Any], args: argparse.Namespace, *, more: bool = False
    ) -> dict[str, Any]:
        """The record `data` with the change `args` asks: each field given replacing its words, each
        cleared taken out. Raises Refused where `args` asks no change, `more` saying that it asks
        one of its own beside the fields, or gives and clears one field."""
        fields = self.given(args)
        cleared = list(dict.fromkeys(getattr(args, "clear", [])))
        if not fields and not cleared and not more:
            flags = ", ".join(f"`--{name}`" for name in self.fields)
            raise Refused(f"give a field to change, any of {flags}")
        both = [name for name in cleared if name in fields]
        if both:
            raise Refused(f"`{both[0]}` is both given and cleared: do one")
        kept = {key: value for key, value in data.items() if key not in cleared}
        return {**kept, **fields}


def _dest(name: str) -> str:
    return name.replace("-", "_")
