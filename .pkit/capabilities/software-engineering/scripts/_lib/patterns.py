"""The path patterns a bundle's entry declares: the files it covers and the files of its
environment ([software-engineering:DEC-005-floor-of-checks] point 4). The exclusions of the
floor's project file name their paths in the same patterns (`_lib.floor_file`).

A pattern is relative to the repository's root, with forward slashes: `*` matches within
one folder, `**/` any number of folders, none among them, a trailing `/**` everything
under a folder, and `?` one character. The companion schema of the point states the same.
"""

from __future__ import annotations

import functools
import re
from collections.abc import Iterable


@functools.cache
def _compiled(pattern: str) -> re.Pattern[str]:
    parts: list[str] = []
    index = 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            parts.append("(?:.*/)?")
            index += 3
        elif pattern.startswith("**", index):
            parts.append(".*")
            index += 2
        elif pattern[index] == "*":
            parts.append("[^/]*")
            index += 1
        elif pattern[index] == "?":
            parts.append("[^/]")
            index += 1
        else:
            parts.append(re.escape(pattern[index]))
            index += 1
    return re.compile("".join(parts) + r"\Z")


def matches(path: str, pattern: str) -> bool:
    """Whether the repository path `path` matches `pattern`."""
    return _compiled(pattern).match(path) is not None


def matches_any(path: str, patterns: Iterable[str]) -> bool:
    """Whether `path` matches any of `patterns`."""
    return any(matches(path, pattern) for pattern in patterns)
