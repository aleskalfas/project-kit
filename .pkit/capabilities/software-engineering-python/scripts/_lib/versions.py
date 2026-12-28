"""The command's interpreter: versions, and the clauses that bound them, compared by value and
not by their spelling, so `>=1.0-post1` is `>=1.post1`
(https://packaging.python.org/en/latest/specifications/version-specifiers/).
"""

from __future__ import annotations

import math
import re
from collections.abc import Collection
from dataclasses import dataclass, field
from typing import TypeVar

from _lib.names import FormError

_VERSION = re.compile(
    r"v?(?:(?P<epoch>\d+)!)?(?P<release>\d+(?:\.\d+)*)"
    r"(?:[-_.]?(?P<pre>alpha|a|beta|b|preview|pre|rc|c)[-_.]?(?P<pre_number>\d*))?"
    r"(?P<post>-(?P<post_alone>\d+)|[-_.]?(?:post|rev|r)[-_.]?(?P<post_number>\d*))?"
    r"(?P<dev>[-_.]?dev[-_.]?(?P<dev_number>\d*))?"
    r"(?:\+(?P<local>[a-z0-9]+(?:[-_.][a-z0-9]+)*))?",
    re.ASCII,
)
_CLAUSE = re.compile(r"(?P<operator>~=|===|==|!=|<=|>=|<|>)(?P<version>.+?)(?P<star>\.\*)?")

#: Each spelling of a pre-release's kind, by the one form of it.
_PRE = {"alpha": "a", "beta": "b", "preview": "rc", "pre": "rc", "c": "rc"}

_Part = TypeVar("_Part", int, float)

#: A place between final versions, just before one, `(release, 0)`, or just after, `(release, 1)`.
_Place = tuple[tuple[float, ...], int]
_FIRST: _Place = ((), 0)
_LAST: _Place = ((math.inf,), 0)


@dataclass(frozen=True)
class Version:
    """A version by its value: `written`, its release with the zeros at its end, counts in no
    comparison, since `1.0` is `1`."""

    release: tuple[int, ...]
    written: tuple[int, ...] = field(compare=False)
    epoch: int = 0
    pre: tuple[str, int] | None = None
    post: int | None = None
    dev: int | None = None
    local: tuple[str, ...] = ()


@dataclass(frozen=True)
class Clause:
    """One bound on a version, such as `>=3`, or `==3.11.*`, which has a `star`. `parts` is how
    many numbers the release of a `~=` gives, since `~=1.0` takes `1.5` and `~=1.0.0` does not."""

    operator: str
    version: Version
    star: bool = False
    parts: int = 0


def _trimmed(release: tuple[_Part, ...]) -> tuple[_Part, ...]:
    end = len(release)
    while end and release[end - 1] == 0:
        end -= 1
    return release[:end]


def read(text: str) -> Version:
    found = _VERSION.fullmatch(text.strip().lower())
    if found is None:
        raise FormError(f"`{text}` is a version in a form this command does not read")
    written = tuple(int(part) for part in found["release"].split("."))
    pre = found["pre"]
    return Version(
        release=_trimmed(written),
        written=written,
        epoch=int(found["epoch"] or 0),
        pre=(_PRE.get(pre, pre), int(found["pre_number"] or 0)) if pre else None,
        post=int(found["post_alone"] or found["post_number"] or 0) if found["post"] else None,
        dev=int(found["dev_number"] or 0) if found["dev"] else None,
        local=tuple(re.split(r"[-_.]", found["local"])) if found["local"] else (),
    )


def clauses(text: str) -> frozenset[Clause]:
    """Each clause of a list of them, such as `>=3` of `>=3, <5`, whatever their order."""
    return frozenset(_clause(part) for part in text.split(",") if part.strip())


def _clause(text: str) -> Clause:
    found = _CLAUSE.fullmatch("".join(text.split()))
    if found is None:
        raise FormError(f"`{text.strip()}` bounds a version in a form this command does not read")
    operator, version, star = found["operator"], read(found["version"]), bool(found["star"])
    parts = len(version.written) if operator == "~=" else 0
    if parts == 1 or (star and operator not in ("==", "!=")):
        raise FormError(f"`{text.strip()}` bounds no version")
    return Clause(operator, version, star, parts)


def reach(bounds: Collection[Clause]) -> tuple[_Place, _Place]:
    """From where to where the final versions that every one of `bounds` takes reach, so
    `>=3.11, <3.12` reaches as `==3.11.*` does. What is left out between counts for nothing."""
    first, last = _FIRST, _LAST
    left_out: list[tuple[_Place, _Place]] = []
    for clause in bounds:
        start, end = _span(clause)
        if clause.operator == "!=":
            left_out.append((start, end))
        else:
            first, last = max(first, start), min(last, end)
    for start, end in sorted(left_out):
        if start <= first:
            first = max(first, end)
    for start, end in sorted(left_out, key=lambda gap: gap[1], reverse=True):
        if end >= last:
            last = min(last, start)
    return first, last


def takes(clause: Clause, release: tuple[float, ...]) -> bool:
    """Whether the clause takes the final version of that release."""
    start, end = _span(clause)
    trimmed = _trimmed(release)
    return (start <= (trimmed, 0) and (trimmed, 1) <= end) is not (clause.operator == "!=")


def _span(clause: Clause) -> tuple[_Place, _Place]:
    """The final versions the clause names: those it takes or, of `!=`, those it leaves out."""
    release, written = clause.version.release, clause.version.written
    before, after = (release, 0), (release, 1)
    if clause.star:
        return before, _following(written)
    if clause.operator == "~=":
        return before, _following(written[:-1])
    ordered = {
        ">=": (before, _LAST),
        ">": (after, _LAST),
        "<": (_FIRST, before),
        "<=": (_FIRST, after),
    }
    return ordered.get(clause.operator, (before, after))


def _following(release: tuple[int, ...]) -> _Place:
    """Just before the release that follows every one that starts as `release` does."""
    return (*release[:-1], release[-1] + 1), 0
