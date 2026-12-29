"""The command's interpreter: a requirement as a file writes it, such as
`httpx[http2]>=0.27; python_version > "3.9"`, read into its parts
(https://packaging.python.org/en/latest/specifications/dependency-specifiers/). Its marker,
which says where it applies, is set aside.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from _lib import versions
from _lib.names import NAME, FormError, normal

_PARTS = re.compile(
    rf"\s*(?P<name>{NAME.pattern})\s*(?:\[(?P<extras>[^\]]*)\]\s*)?"
    r"(?:@\s*(?P<address>\S+)|\(?(?P<versions>[^;()@]*)\)?)\s*(?:;.*)?",
    re.DOTALL,
)


@dataclass(frozen=True)
class Requirement:
    """The package in the one form of its name, the extras and the versions asked of it, and
    the address it is taken from, where the requirement gives one."""

    package: str
    extras: frozenset[str]
    versions: frozenset[versions.Clause]
    address: str | None


def read(text: object) -> Requirement:
    parts = _PARTS.fullmatch(text) if isinstance(text, str) else None
    if parts is None:
        raise FormError(f"`{text}` is a requirement in a form this command does not read")
    extras = (extra.strip() for extra in (parts["extras"] or "").split(","))
    return Requirement(
        normal(parts["name"]),
        frozenset(normal(extra) for extra in extras if extra),
        versions.clauses(parts["versions"] or ""),
        parts["address"],
    )
