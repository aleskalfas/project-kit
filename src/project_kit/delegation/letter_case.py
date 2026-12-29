"""Paths with letter case set aside, since a file system may set it aside too: there,
`.Tool/Settings.json` opens the file `.tool/settings.json` names."""

from __future__ import annotations

import posixpath
import re
import unicodedata
from collections.abc import Callable

from project_kit.friction_discovery import compile_glob

_GLOB_CHARS = frozenset("*?[")


def fold(path: str) -> str:
    """One text for every name a file system that sets case aside takes for the same: the
    ways to write an accent are set aside with it."""
    if path.isascii():
        return path.lower()
    return unicodedata.normalize("NFD", unicodedata.normalize("NFD", path).casefold())


def is_glob(text: str) -> bool:
    return not _GLOB_CHARS.isdisjoint(text)


def in_any_case(pattern: str) -> Callable[[str], bool]:
    """What `pattern_matcher` gives for the pattern, with letter case set aside."""
    normal = posixpath.normpath(pattern)
    if not is_glob(normal):
        literal = fold(normal)
        return lambda path: f"{fold(path)}/".startswith(f"{literal}/")
    # The flag, rather than a folded pattern, since folding `[Z-a]` leaves no range.
    glob = re.compile(compile_glob(normal).pattern, re.DOTALL | re.IGNORECASE)
    return lambda path: glob.fullmatch(fold(path)) is not None
