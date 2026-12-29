"""The references a kind of record keeps to other records of the location, given through one flag
(DEC-002 points 6, 8 and 9): an intended experience to the factors and principles it answers, a
principle use to its principle, and a product choice to the principle uses, qualities and factors it
rests on. Each is kept under the key of its kind as a reference token (COR-019), in a list or, where
the record names one, alone. Every command, the check among them, reads one description of each,
so they agree on where a record's references lie. And the rewriting of the references a file keeps,
wherever they lie in it, where the records they name take other ids."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any

from _lib.common import ids
from _lib.common.reading import as_list


@dataclass(frozen=True)
class Reference:
    """One reference a record keeps: where it lies, as a JSON Pointer, the namespace its key takes,
    and the token as the file holds it."""

    pointer: str
    kind: str
    token: object

    @property
    def id(self) -> str | None:
        """The id the token names, or None where it is no token of its kind."""
        return ids.referred(self.token, self.kind)


@dataclass(frozen=True)
class Refs:
    """What a kind of record names: the flag that gives it, each key it keeps references under with
    the namespace they name, what the flag asks for, whether the record names one record alone, and
    whether the flag may be given with no id, for none; and how a question says that the record
    names them."""

    flag: str
    keys: Mapping[str, str]
    asks: str
    single: bool = False
    empty: bool = False
    reads: str = "resting on"

    @property
    def kinds(self) -> tuple[str, ...]:
        """The kinds of record it names, as namespaces."""
        return tuple(self.keys.values())

    def add_flag(self, parser: argparse.ArgumentParser, *, required: bool) -> None:
        """Add the flag that gives the ids it names, required where `required`."""
        parser.add_argument(
            f"--{self.flag}",
            dest=self._dest,
            required=required,
            nargs=None if self.single else ("*" if self.empty else "+"),
            metavar="ID",
            help=self.asks,
        )

    def given(self, args: argparse.Namespace) -> list[str] | None:
        """The ids `args` gives through the flag, or None where it is not given."""
        value = getattr(args, self._dest, None)
        if value is None:
            return None
        return [str(value)] if self.single else [str(each) for each in value]

    @property
    def required(self) -> bool:
        """Whether a new record names one at least."""
        return not self.empty

    def references(self, data: Mapping[str, Any]) -> list[Reference]:
        """Each reference the record `data` keeps, in its keys' order."""
        found: list[Reference] = []
        for key, kind in self.keys.items():
            value = data.get(key)
            if self.single:
                if value is not None:
                    found.append(Reference(f"/{key}", kind, value))
                continue
            found.extend(
                Reference(f"/{key}/{index}", kind, token)
                for index, token in enumerate(as_list(value))
            )
        return found

    def ids(self, data: Mapping[str, Any], kind: str | None = None) -> list[str]:
        """The ids the record `data` names, those of `kind` alone where it is given."""
        return [
            named
            for each in self.references(data)
            if kind in (None, each.kind) and (named := each.id) is not None
        ]

    def content(self, chosen: Mapping[str, Iterable[str]]) -> dict[str, Any]:
        """The references a record keeps to the ids `chosen` holds by their kind, each once and in
        id order, a key with none left out."""
        kept: dict[str, Any] = {}
        for key, kind in self.keys.items():
            named = sorted(set(chosen.get(kind, ())))
            if not named:
                continue
            tokens = [ids.reference(kind, each) for each in named]
            kept[key] = tokens[0] if self.single else tokens
        return kept

    def replaced(self, data: Mapping[str, Any], content: Mapping[str, Any]) -> dict[str, Any]:
        """The record `data` naming what `content` keeps, in place of what it named."""
        return {**{key: value for key, value in data.items() if key not in self.keys}, **content}

    def said(self, data: Mapping[str, Any]) -> str:
        """The ids the record `data` names, as a question reads them."""
        named = self.ids(data)
        return ", ".join(f"`{each}`" for each in named) if named else "nothing"

    def clause(self, data: Mapping[str, Any]) -> str:
        """What a question adds for the records `data` names, such as `, concerning ...`; empty
        where it names none."""
        return f", {self.reads} {self.said(data)}" if self.ids(data) else ""

    @property
    def _dest(self) -> str:
        return self.flag.replace("-", "_")


def under(pointer: str, found: Iterable[Reference]) -> list[Reference]:
    """Each reference of `found`, read from a value that lies at `pointer` in its record, as it lies
    in the record."""
    return [replace(each, pointer=f"{pointer}{each.pointer}") for each in found]


def retargeted(value: Any, renamed: Callable[[str], str]) -> Any:
    """`value` with each reference token in it, at any depth, naming the id `renamed` gives for the
    id it names; any other text, a token inside a sentence among it, stands."""
    if isinstance(value, Mapping):
        return {key: retargeted(each, renamed) for key, each in value.items()}
    if isinstance(value, list):
        return [retargeted(each, renamed) for each in value]
    token = ids.read_reference(value)
    return ids.reference(token[0], renamed(token[1])) if token is not None else value
