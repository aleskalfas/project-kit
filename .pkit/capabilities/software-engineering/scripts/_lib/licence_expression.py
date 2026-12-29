"""Whether a licence, given as an SPDX expression, is allowed: every licence joined by `AND`
must be, and one of those joined by `OR` (https://spdx.github.io/spdx-spec/, "SPDX license
expressions"). A licence `WITH` an exception is one licence, allowed only by both names."""

from __future__ import annotations

import re
from collections.abc import Collection

_WORDS = re.compile(r"[()]|[^\s()]+")
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9.:+-]*")
_OPERATORS = ("AND", "OR", "WITH")

#: How deep an expression's brackets may lie. No licence's come near it.
_DEPTH = 20


class Unreadable(ValueError):
    """The text is no expression this reading understands."""


def is_allowed(expression: str, licences: Collection[str]) -> bool:
    """Whether `licences` allow `expression`, letter case set aside. Raises `Unreadable`."""
    reading = _Reading(_WORDS.findall(expression), {" ".join(n.upper().split()) for n in licences})
    allowed = reading.any_of(_DEPTH)
    if reading.words:
        raise Unreadable(f"{reading.words[0]!r} stands where nothing may follow")
    return allowed


class _Reading:
    """The words of an expression still to read, against the names allowed."""

    def __init__(self, words: list[str], names: set[str]) -> None:
        self.words = words
        self.names = names

    def any_of(self, depth: int) -> bool:
        allowed = self._all_of(depth)
        while self._takes("OR"):
            allowed = self._all_of(depth) or allowed
        return allowed

    def _all_of(self, depth: int) -> bool:
        allowed = self._one(depth)
        while self._takes("AND"):
            allowed = self._one(depth) and allowed
        return allowed

    def _one(self, depth: int) -> bool:
        if self._takes("("):
            if not depth:
                raise Unreadable("its brackets lie too deep")
            allowed = self.any_of(depth - 1)
            if not self._takes(")"):
                raise Unreadable("a bracket is not closed")
            return allowed
        name = self._name()
        if self._takes("WITH"):
            name = f"{name} WITH {self._name()}"
        return name in self.names

    def _name(self) -> str:
        word = self.words.pop(0).upper() if self.words else ""
        if word in _OPERATORS or _NAME.fullmatch(word) is None:
            raise Unreadable("a licence's name is missing")
        return word

    def _takes(self, word: str) -> bool:
        taken = bool(self.words) and self.words[0].upper() == word
        if taken:
            self.words.pop(0)
        return taken
