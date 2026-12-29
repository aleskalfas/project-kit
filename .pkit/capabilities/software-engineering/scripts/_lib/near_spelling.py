"""The near-spelling measure ([software-engineering:DEC-016-technology-choices] point 3): two
names are near where few enough edits turn one into the other, case and the separators `-`,
`_` and `.` set aside. An edit is a character added, dropped or changed, or two neighbours
swapped."""

from __future__ import annotations

from collections.abc import Mapping

from _lib.libraries_settings import Settings

_SEPARATORS = str.maketrans("", "", "-_.")


def folded(name: str) -> str:
    """The name with its case and separators set aside."""
    return name.casefold().translate(_SEPARATORS)


def more_used_neighbours(package: str, counts: Mapping[str, int], settings: Settings) -> list[str]:
    """Each package of `counts` whose name `package`'s is a near-spelling of and which has more
    downloads, the most used first. `package` is counted itself."""
    own, used = folded(package), counts[package]
    letters = frozenset(own)
    found: list[str] = []
    for other, count in counts.items():
        if count <= used or other == package:
            continue
        name = folded(other)
        long = min(len(own), len(name)) >= settings.long_name
        edits = settings.long_edits if long else settings.edits
        # Each edit brings in at most one character, and takes out at most one, so most names
        # are told apart without counting their edits.
        if abs(len(own) - len(name)) > edits or len(letters.symmetric_difference(name)) > 2 * edits:
            continue
        if _edits(own, name) <= edits:
            found.append(other)
    return sorted(found, key=lambda other: (-counts[other], other))


def _edits(one: str, other: str) -> int:
    """The least number of edits that turn `one` into `other`: the Damerau-Levenshtein
    distance, where swapped neighbours may be edited again."""
    far = len(one) + len(other)
    table = [[far] * (len(other) + 2) for _ in range(len(one) + 2)]
    for i in range(len(one) + 1):
        table[i + 1][1] = i
    for j in range(len(other) + 1):
        table[1][j + 1] = j
    last_row: dict[str, int] = {}
    for i, a in enumerate(one, 1):
        last_column = 0
        for j, b in enumerate(other, 1):
            row, column = last_row.get(b, 0), last_column
            if a == b:
                last_column = j
            table[i + 1][j + 1] = min(
                table[i][j] + (a != b),
                table[i + 1][j] + 1,
                table[i][j + 1] + 1,
                table[row][column] + (i - row - 1) + 1 + (j - column - 1),
            )
        last_row[a] = i
    return table[-1][-1]
