"""What a change added, judged against its base ([software-engineering:DEC-005-floor-of-checks]
point 7). Nothing is stored: the head's findings and sizes are compared with the base's,
measured under one environment, through each head line's origin (`_lib.origins`).

- **Findings: a count per bundle, tool, rule and file** (`findings`). Each finding at the
  head counts under a file of the base: its line's origin's, else its file's origin's, else
  its own. A finding is new where its key counts more at the head than at the base. Of a
  key's findings, those on lines the change added are taken as new first. A finding of a
  rule the bundle names as its formatter's is new whatever the base held: a touched file is
  formatted.
- **Sizes: a measured value per item** (`sizes`). An item at the head over its limit is
  matched to the base's item of the same measure, file at its origin, and name; where there
  is none, to the base item of that measure that held more than half its lines. The items
  matched to one base item are new where the sum by which they exceed their limit is more
  than that base item exceeded its own by. An item over its limit that matches nothing is
  new. So an item over its limit may not grow, and a split passes while its parts exceed
  their limit by no more than the whole did.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib import report as rep
from _lib.origins import Origins


def findings(
    head: Sequence[rep.Finding],
    base: Iterable[rep.Finding],
    origins: Origins,
    whole_file_rules: set[tuple[str, str]],
) -> list[rep.Finding]:
    """The head's bundle findings, each with its standing, `new` or `held`; `whole_file_rules`
    holds the (tool, rule) of each formatter's finding, which is always new."""
    at_base = Counter((f.bundle, f.tool, f.rule, f.file) for f in base)
    keyed: dict[tuple[Any, ...], list[rep.Finding]] = {}
    judged: dict[int, str] = {}
    for index, finding in enumerate(head):
        if (finding.tool, finding.rule) in whole_file_rules:
            judged[index] = rep.NEW
            continue
        key = (
            finding.bundle,
            finding.tool,
            finding.rule,
            origins.key_file(str(finding.file), finding.line),
        )
        keyed.setdefault(key, []).append(finding)
    standing_of: dict[int, str] = {}
    for key, group in keyed.items():
        extra = len(group) - at_base[key]
        ordered = sorted(
            group,
            key=lambda f: (origins.of_line(str(f.file), f.line) is not None, -(f.line or 0)),
        )
        for position, finding in enumerate(ordered):
            standing_of[id(finding)] = rep.NEW if position < extra else rep.HELD
    result: list[rep.Finding] = []
    for index, finding in enumerate(head):
        standing = judged.get(index) or standing_of[id(finding)]
        result.append(rep.restand(finding, standing))
    return result


@dataclass(frozen=True)
class Measured:
    """One item measured by one measure, on one side."""

    bundle: str
    tool: str
    measure: str
    file: str
    item: str | None
    value: float
    limit: float
    start: int
    end: int

    @property
    def excess(self) -> float:
        return max(0, self.value - self.limit)

    @property
    def name(self) -> str:
        return self.item if self.item is not None else self.file


def measured(bundle: str, entries: Iterable[Mapping[str, Any]]) -> list[Measured]:
    """A bundle's measures, as its answer gives them."""
    return [
        Measured(
            bundle,
            str(entry["tool"]),
            str(entry["measure"]),
            str(entry["file"]),
            entry["item"] if isinstance(entry.get("item"), str) else None,
            entry["value"],
            entry["limit"],
            int(entry["start"]),
            int(entry["end"]),
        )
        for entry in entries
    ]


def _majority(item: Measured, origins: Origins, base: Sequence[Measured]) -> Measured | None:
    """The base item of the same measure that held more than half the item's lines: the one
    holding most, and of those the smallest, so a nested function is matched to itself."""
    lines = range(item.start, item.end + 1)
    came = [origins.of_line(item.file, line) for line in lines]
    best: tuple[int, int] | None = None
    chosen: Measured | None = None
    for candidate in base:
        if candidate.measure != item.measure:
            continue
        held = sum(
            1
            for origin in came
            if origin is not None
            and origin[0] == candidate.file
            and candidate.start <= origin[1] <= candidate.end
        )
        if 2 * held <= len(lines):
            continue
        rank = (held, -(candidate.end - candidate.start))
        if best is None or rank > best:
            best, chosen = rank, candidate
    return chosen


def sizes(
    head: Sequence[Measured], base: Sequence[Measured], origins: Origins
) -> list[rep.Finding]:
    """A finding for each head item over its limit, `new` or `held` (module docstring)."""
    by_key = {(m.measure, m.file, m.item): m for m in base}
    groups: dict[int, list[Measured]] = {}
    matched: dict[int, Measured] = {}
    unmatched: list[Measured] = []
    for item in head:
        if item.excess <= 0:
            continue
        origin = origins.of_file(item.file)
        source = by_key.get((item.measure, origin, item.item)) if origin is not None else None
        if source is None:
            source = _majority(item, origins, base)
        if source is None:
            unmatched.append(item)
            continue
        groups.setdefault(id(source), []).append(item)
        matched[id(source)] = source
    result: list[rep.Finding] = [_size_finding(item, None, rep.NEW) for item in unmatched]
    for key, group in groups.items():
        source = matched[key]
        grew = sum(item.excess for item in group) > source.excess
        for item in group:
            result.append(_size_finding(item, source, rep.NEW if grew else rep.HELD))
    return sorted(result, key=lambda f: (f.file or "", f.line or 0, f.rule))


def _number(value: float) -> str:
    return f"{value:g}"


def _size_finding(item: Measured, source: Measured | None, standing: str) -> rep.Finding:
    over = (
        f"`{item.name}`: {item.measure} {_number(item.value)}, "
        f"over its limit of {_number(item.limit)}"
    )
    if source is None:
        why = "; it matches no item of the base, so it is new"
    elif source.excess <= 0:
        why = f"; it was {_number(source.value)} at the base, as `{source.name}`, within its limit"
    else:
        why = f"; it was {_number(source.value)} at the base, as `{source.name}`"
    return rep.Finding(
        standing,
        item.measure,
        over + why,
        bundle=item.bundle,
        tool=item.tool,
        file=item.file,
        line=item.start,
        limit={
            "measure": item.measure,
            "limit": item.limit,
            "value": item.value,
            "item": item.name,
        },
    )
