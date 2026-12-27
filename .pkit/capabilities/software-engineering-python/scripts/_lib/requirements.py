"""The command's interpreter: a requirement as a file writes it, such as
`httpx[http2]>=0.27; python_version > "3.9"`, read into its parts
(https://packaging.python.org/en/latest/specifications/dependency-specifiers/). Its marker,
which says where it applies, is set aside.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from _lib.names import NAME, FormError, normal

_PARTS = re.compile(
    rf"\s*(?P<name>{NAME.pattern})\s*(?:\[(?P<extras>[^\]]*)\]\s*)?"
    r"(?:@\s*(?P<address>\S+)|\(?(?P<versions>[^;()@]*)\)?)\s*(?:;.*)?",
    re.DOTALL,
)

#: The part of a version that says it comes before a final one, in every spelling of it.
_BEFORE_FINAL = re.compile(r"[-_.]?(alpha|beta|preview|pre|rc|a|b|c)[-_.]?(\d*)")
_SPELT = {"alpha": "a", "beta": "b", "preview": "rc", "pre": "rc", "c": "rc"}


@dataclass(frozen=True)
class Requirement:
    """The package in the one form of its name, the extras and the versions asked of it, and
    the address it is taken from, where the requirement gives one."""

    package: str
    extras: frozenset[str]
    versions: frozenset[str]
    address: str | None


def clauses(versions: str) -> frozenset[str]:
    """Each clause of a list of versions, such as `>=3` of `>=3, <5`, whatever their order,
    `1.0-beta1` spelt `1.0b1`."""

    def spelt(found: re.Match[str]) -> str:
        return f"{_SPELT.get(found[1], found[1])}{found[2] or 0}"

    found = ("".join(clause.split()).lower() for clause in versions.split(","))
    return frozenset(_BEFORE_FINAL.sub(spelt, clause) for clause in found if clause)


def read(text: object) -> Requirement:
    parts = _PARTS.fullmatch(text) if isinstance(text, str) else None
    if parts is None:
        raise FormError(f"`{text}` is a requirement in a form this command does not read")
    extras = (extra.strip() for extra in (parts["extras"] or "").split(","))
    return Requirement(
        normal(parts["name"]),
        frozenset(normal(extra) for extra in extras if extra),
        clauses(parts["versions"] or ""),
        parts["address"],
    )
