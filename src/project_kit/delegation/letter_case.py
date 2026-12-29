"""Paths with letter case set aside, since a file system may set it aside too: there,
`.Tool/Settings.json` opens the file `.tool/settings.json` names."""

from __future__ import annotations

import posixpath
import re
import unicodedata
from collections.abc import Callable
from contextlib import suppress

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
    as_written, *others = _spellings(normal)
    globs = [_any_case_glob(as_written)]
    for spelling in others:
        with suppress(re.error):  # taken apart, `[à-ü]` is no range; as written, it is one
            globs.append(_any_case_glob(spelling))
    return lambda path: any(glob.fullmatch(each) for each in _spellings(path) for glob in globs)


def _any_case_glob(pattern: str) -> re.Pattern[str]:
    # The flag, rather than a folded pattern, since folding `[Z-a]` leaves no range.
    return re.compile(compile_glob(pattern).pattern, re.DOTALL | re.IGNORECASE)


def _spellings(text: str) -> tuple[str, ...]:
    """The ways to write one name, letter case aside, the text's own first: each accent
    joined to its letter or apart, and a letter that folds to several, such as `ß`, as it
    is or as those."""
    if text.isascii():
        return (text,)
    folded = [(char, char.casefold()) for char in text]
    apart = "".join(several if len(several) > 1 else char for char, several in folded)
    forms = (unicodedata.normalize(form, each) for each in (text, apart) for form in ("NFC", "NFD"))
    return tuple(dict.fromkeys(forms))
