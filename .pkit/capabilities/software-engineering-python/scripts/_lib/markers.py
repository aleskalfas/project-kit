"""The command's interpreter: the markers that say where a requirement, or a source of uv's,
applies, such as `sys_platform == 'linux'`
(https://packaging.python.org/en/latest/specifications/dependency-specifiers/#environment-markers),
and the environments that tell a set of them apart. Save for a few names that uv, too, knows
to go together, each varies apart from every other. So an environment may be one that no machine
has, and none a machine has is left out.
"""

from __future__ import annotations

import math
import re
from collections.abc import Collection, Iterable, Iterator, Mapping
from dataclasses import dataclass
from functools import cache
from itertools import product
from typing import Any

from _lib import versions
from _lib.names import FormError

#: How many parts of Python's version each of its names gives.
_PYTHON = {"python_version": 2, "python_full_version": 3}

#: The older spellings of a name, as PEP 508 lets them stand.
_OLDER = {
    "os.name": "os_name",
    "sys.platform": "sys_platform",
    "platform.machine": "platform_machine",
    "platform.version": "platform_version",
    "platform.python_implementation": "platform_python_implementation",
    "python_implementation": "platform_python_implementation",
}

#: Each value of `platform_system` that uv takes for one of `sys_platform`.
_SYSTEMS = {"Darwin": "darwin", "Linux": "linux", "Windows": "win32"}

#: Each `os_name` with a `sys_platform` that uv, too, knows to go together on no machine.
_NOWHERE = {("nt", "darwin"), ("nt", "linux"), ("posix", "win32")}

#: Each operator that says the opposite of another, by that other.
_OPPOSITE = {"!=": "==", "not in": "in", "<": ">=", ">": "<="}

#: Each operator as it reads with its two sides changed about.
_TURNED = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}

_TOKEN = re.compile(
    r"\s*(?:(?P<literal>'[^']*'|\"[^\"]*\")|(?P<operator>===|~=|[=!<>]=|[<>]|not\s+in\b|in\b)"
    r"|(?P<word>[A-Za-z_][\w.]*)|(?P<bracket>[()]))\s*"
)

#: Past this many, the environments are not worked out.
_MOST = 4096

#: What an environment holds under `PYTHON`: a release of it, as three numbers.
PYTHON = "python"

#: One environment: Python's release, each other name's value, None being one that no marker
#: names, and whether each test of a kind that is not worked out holds.
Environment = Mapping[Any, Any]


@dataclass(frozen=True)
class _Test:
    """One comparison of a name with a text. One that is `turned` has the text first."""

    name: str
    operator: str
    text: str
    turned: bool = False

    def holds(self, environment: Environment) -> bool:
        opposite = self.operator in _OPPOSITE
        if self._is_of_python:
            release = environment[PYTHON][: _PYTHON[self.name]]
            taken = [versions.takes(clause, release) for clause in self._clauses()]
            return any(taken) is not opposite if "in" in self.operator else all(taken)
        operator = _OPPOSITE.get(self.operator, self.operator)
        if operator == "==":
            return (environment[self.name] == self.text) is not opposite
        return environment[self._key(operator)] is not opposite

    @property
    def _is_of_python(self) -> bool:
        return self.name in _PYTHON and not ("in" in self.operator and self.turned)

    def _clauses(self) -> frozenset[versions.Clause]:
        """The versions of Python it names. As uv does, `in` takes a list of them, not a text."""
        if "in" in self.operator:
            return versions.clauses(",".join(f"=={version}" for version in self.text.split()))
        operator = _TURNED.get(self.operator, self.operator) if self.turned else self.operator
        return versions.clauses(f"{operator}{self.text}")

    def _key(self, operator: str) -> tuple[str, str, str, bool]:
        return self.name, operator, self.text, self.turned

    def varies(self) -> tuple[Any, set[Any]]:
        """What the test looks at in an environment, with the values that tell it apart."""
        if self._is_of_python:
            return PYTHON, _releases(self._clauses())
        operator = _OPPOSITE.get(self.operator, self.operator)
        if operator == "==":
            return self.name, {self.text, None}
        return self._key(operator), {True, False}


@dataclass(frozen=True)
class Marker:
    """Markers joined by `and`, or by `or` where `either` is set. The empty one always holds."""

    parts: tuple[Marker | _Test, ...] = ()
    either: bool = False

    def holds(self, environment: Environment) -> bool:
        held = (part.holds(environment) for part in self.parts)
        return any(held) if self.either else all(held)

    def tests(self) -> Iterator[_Test]:
        for part in self.parts:
            if isinstance(part, _Test):
                yield part
            else:
                yield from part.tests()


@cache
def read(text: str) -> Marker:
    tokens: list[tuple[str, str]] = []
    at = 0
    while at < len(text.rstrip()):
        found = _TOKEN.match(text, at)
        if found is None or found.lastgroup is None:
            raise FormError(f"`{text}` is a marker in a form this command does not read")
        tokens.append((found.lastgroup, found[found.lastgroup]))
        at = found.end()
    if not tokens:
        return Marker()
    tokens.reverse()
    marker = _either(tokens)
    if tokens:
        raise FormError(f"`{text}` is a marker in a form this command does not read")
    return marker


def _either(tokens: list[tuple[str, str]]) -> Marker:
    parts = [_every(tokens)]
    while tokens and tokens[-1] == ("word", "or"):
        tokens.pop()
        parts.append(_every(tokens))
    return Marker(tuple(parts), either=True)


def _every(tokens: list[tuple[str, str]]) -> Marker:
    parts = [_one(tokens)]
    while tokens and tokens[-1] == ("word", "and"):
        tokens.pop()
        parts.append(_one(tokens))
    return Marker(tuple(parts))


def _one(tokens: list[tuple[str, str]]) -> Marker | _Test:
    if tokens and tokens[-1] == ("bracket", "("):
        tokens.pop()
        inner = _either(tokens)
        if not tokens or tokens.pop() != ("bracket", ")"):
            raise FormError("a marker leaves a bracket open")
        return inner
    (left, first), (_, operator), (_, second) = _three(tokens)
    turned = left == "literal"
    name, quoted = (second, first) if turned else (first, second)
    name, text = _OLDER.get(name, name), quoted[1:-1]
    if name == "platform_system" and text in _SYSTEMS and operator in ("==", "!="):
        name, text = "sys_platform", _SYSTEMS[text]
    return _Test(name, operator, text, turned)


def _three(tokens: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """One comparison: a name and a text, on either side of an operator."""
    three = [tokens.pop() for _ in range(min(3, len(tokens)))]
    if [kind for kind, _ in three] not in (
        ["word", "operator", "literal"],
        ["literal", "operator", "word"],
    ):
        raise FormError("a marker compares other than a name with a text")
    kind, operator = three[1]
    three[1] = kind, " ".join(operator.split())
    return three


def environments(
    markers: Collection[Marker], python: Iterable[versions.Clause] = ()
) -> list[Environment]:
    """Environments of the versions of Python that `python` takes, one at least for each way in
    which `markers` can hold together."""
    within = frozenset(python)
    varying: dict[Any, set[Any]] = {}
    for marker in markers:
        for test in marker.tests():
            name, values = test.varies()
            varying.setdefault(name, set()).update(values)
    if PYTHON in varying:
        releases = varying[PYTHON] | _releases(within)
        taken = {r for r in releases if all(versions.takes(clause, r) for clause in within)}
        varying[PYTHON] = taken or releases
    if math.prod(len(values) for values in varying.values()) > _MOST:
        raise FormError("its markers tell apart more environments than this command works out")
    found = [dict(zip(varying, values, strict=True)) for values in product(*varying.values())]
    return [at for at in found if (at.get("os_name"), at.get("sys_platform")) not in _NOWHERE]


def disjoint(one: str, other: str) -> bool:
    """Whether the two hold together nowhere, as far as this command can tell."""
    try:
        both = Marker((read(one), read(other)))
        return not any(both.holds(at) for at in environments([both]))
    except FormError:
        return False


def _releases(clauses: Iterable[versions.Clause]) -> set[tuple[int, int, int]]:
    """Releases of Python that tell the clauses apart: the one each names, those beside it, and
    the ends of its series."""
    found: set[tuple[int, int, int]] = set()
    for clause in clauses:
        version = clause.version
        if (
            version != versions.Version(version.release, version.written)
            or len(version.written) > 3
        ):
            raise FormError("a marker names a version of Python that is no final one")
        major, minor, patch = (*version.written, 0, 0)[:3]
        found |= {(major, minor, p) for p in (0, patch, patch + 1, math.inf)}
        found |= {(major, minor + 1, 0), (major + 1, 0, 0)}
        if patch:
            found.add((major, minor, patch - 1))
        found.add((major, minor - 1, math.inf) if minor else (major - 1, math.inf, math.inf))
    return found
