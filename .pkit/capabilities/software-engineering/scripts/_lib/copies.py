"""Each copy finding's standing, block by block, from where its lines of code came at the base
([software-engineering:DEC-012-copy-findings-by-origin] point 2). It reads no file and runs
nothing: it is given the head's and the base's copy findings, each head line's origin and
which head findings the check keeps.

A head block's *base blocks* are the base's blocks that hold, among their lines of code,
the origin of one of its lines of code. A block is:

- **new** where more than half its lines of code have no origin;
- **grown** where more than half have their origin in its base blocks, it holds more lines
  of code than they held together, and one of its lines has no origin;
- **held** where more than half have their origin in its base blocks, and it is not grown;
- **the code copied** where it is none of those, and a stretch alike a part of it lies in a
  new or grown block;
- **made alike by an edit** otherwise: new where one of its lines has no origin.

New and grown blocks are `new`, held ones `held`. The code copied, a block made alike with
each line's origin, and an excepted block, which takes its standing as any other first, are
set aside and not returned. The finding of a new or grown block names each block of the code
it copied.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from _lib import report as rep
from _lib.contract import Copy, Place
from _lib.origins import Origin

#: The standings a block may take before the set-aside ones are dropped.
NEW = "new"
GROWN = "grown"
HELD = "held"
COPIED = "copied"
ALIKE_BY_EDIT = "alike-by-edit"


@dataclass(frozen=True)
class _Traced:
    """A head block, with what its lines' origins say of it."""

    copy: Copy
    unoriginated: int
    in_base: int
    base_size: int

    @property
    def size(self) -> int:
        return len(self.copy.lines)


def standings(
    bundle: str,
    head: Sequence[Copy],
    base: Sequence[Copy],
    origin: Callable[[str, int], Origin | None],
    kept: Callable[[Copy], bool],
) -> list[rep.Finding]:
    """The findings of the head's blocks that carry a standing, in the head's order, of
    those `kept` keeps; `origin` gives a head line's origin at the base (module docstring)."""
    holders = {
        (block.file, line): index for index, block in enumerate(base) for line in block.lines
    }
    traced = [_trace(copy, base, holders, origin) for copy in head]
    first = [_first(block) for block in traced]
    writing = [block.copy for block, standing in zip(traced, first) if standing in (NEW, GROWN)]
    final = [
        standing if standing is not None else _second(block, writing)
        for block, standing in zip(traced, first)
    ]
    copied = [block.copy for block, standing in zip(traced, final) if standing == COPIED]
    found: list[rep.Finding] = []
    for block, standing in zip(traced, final):
        copy = block.copy
        if copy.excepted or not kept(copy):
            continue
        if standing in (NEW, GROWN):
            found.append(_finding(bundle, copy, rep.NEW, [c for c in copied if _alike(copy, c)]))
        elif standing == HELD:
            found.append(_finding(bundle, copy, rep.HELD, []))
        elif standing == ALIKE_BY_EDIT and block.unoriginated:
            found.append(_finding(bundle, copy, rep.NEW, []))
    return found


def _trace(
    copy: Copy,
    base: Sequence[Copy],
    holders: Mapping[Origin, int],
    origin: Callable[[str, int], Origin | None],
) -> _Traced:
    """The head block `copy`, with its lines with no origin, its lines whose origin is a
    line of code of a base block, which `holders` names by each of its lines, and the lines
    of code its base blocks held together."""
    origins = [origin(copy.file, line) for line in copy.lines]
    held = [holders.get(found) for found in origins if found is not None]
    base_blocks = {index for index in held if index is not None}
    return _Traced(
        copy,
        unoriginated=sum(1 for found in origins if found is None),
        in_base=sum(1 for index in held if index is not None),
        base_size=sum(len(base[index].lines) for index in base_blocks),
    )


def _first(block: _Traced) -> str | None:
    """The standing the block's own lines decide: new, grown or held, or none yet."""
    if 2 * block.unoriginated > block.size:
        return NEW
    if 2 * block.in_base > block.size:
        if block.size > block.base_size and block.unoriginated:
            return GROWN
        return HELD
    return None


def _second(block: _Traced, writing: Sequence[Copy]) -> str:
    """The code copied, where a stretch alike a part of it lies in a new or grown block;
    else made alike by an edit."""
    if any(_lies_in(place, other) for place in block.copy.alike for other in writing):
        return COPIED
    return ALIKE_BY_EDIT


def _lies_in(place: Place, block: Copy) -> bool:
    return place.file == block.file and any(
        place.start <= line <= place.end for line in block.lines
    )


def _alike(one: Copy, other: Copy) -> bool:
    """Whether a stretch alike a part of either lies in the other."""
    return any(_lies_in(place, other) for place in one.alike) or any(
        _lies_in(place, one) for place in other.alike
    )


def _finding(bundle: str, copy: Copy, standing: str, copied: Sequence[Copy]) -> rep.Finding:
    finding = rep.from_bundle(bundle, copy.finding, standing)
    if not copied:
        return finding
    named = "; ".join(f"{c.file}, lines {min(c.lines)} to {max(c.lines)}" for c in copied)
    return dataclasses.replace(finding, message=f"{finding.message} (the code it copies: {named})")
