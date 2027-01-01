"""The words the person gives against what a fact review found, by the names of its findings
(DEC-015 point 5; DEC-017 point 3). Which findings ask for some, and what becomes of them, is the
caller's."""

from __future__ import annotations

from collections.abc import Collection, Sequence

from _lib.common.writes import Refused
from _lib.records.words import words_of


def given(
    flag: str, pairs: Sequence[Sequence[str]], asking: Collection[str], asks: str = "no why against"
) -> dict[str, str]:
    """The words each of `pairs`, a finding's name and some words, gives through `flag`, by the
    finding. Raises Refused for one given twice, with no words, or for a finding that is none of
    those `asking`, of which the review `asks` nothing."""
    found: dict[str, str] = {}
    for name, words in pairs:
        if name in found:
            raise Refused(f"`{name}` is given twice to `{flag}`: say in one why")
        if name not in asking:
            listed = ", ".join(f"`{each}`" for each in sorted(asking)) or "none"
            raise Refused(f"the review asks for {asks} `{name}`: it does for {listed}")
        found[name] = words_of(flag, words)
    return found
