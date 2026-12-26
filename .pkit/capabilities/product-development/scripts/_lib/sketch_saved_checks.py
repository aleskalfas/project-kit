"""What the check finds broken in a saved sketch, as errors, whether a command or a hand edit wrote
it (product-development DEC-002 point 11): in each version's page, what the check of its text finds
again (DEC-007 point 8), held to what its request asked as that stood when it was saved, what the
save put in left out; a data file whose parts or annotations differ from its page's; and a version
whose page is missing. Each page is read once, and none is opened. An element renamed, moved or
retired since, and a note set aside since, is no error: whether the sketch then needs a look is
another question. Each finding's label is listed in the README's "The check"."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

from _lib import (
    ids,
    layout,
    shaping,
    sketch_asked,
    sketch_note_checks,
    sketch_page,
    sketch_part_checks,
    sketch_saved,
    sketches,
)
from _lib import sketch_requests as requests
from _lib.findings import ERROR, Finding
from _lib.model import Holdings
from _lib.sketch_asked import Asked
from _lib.sketch_saved import Saved
from _lib.sketches import Part

#: The labels: a page, and what its data file keeps of it.
PAGE = "sketch-page"
PARTS = "sketch-parts"

#: How many parts a finding names before it only counts the rest.
MOST_NAMED = 4


def findings(root: Path, held: Holdings) -> Iterator[Finding]:
    """Every finding of the location's saved sketches."""
    for sketch_id, record in held.of_kind(ids.SKETCH_NAMESPACE).items():
        found = sketches.versions(record.data)
        for index, version in enumerate(found):
            earlier = version.get(requests.NUMBER) if index < len(found) - 1 else None
            rel = layout.sketch_page_path(record.rel, earlier)
            cited = ids.version_cited(sketch_id, version.get(requests.NUMBER) or index + 1)
            try:
                saved = sketch_saved.read(_text(root, rel))
            except (OSError, UnicodeDecodeError) as exc:
                why = (
                    "is missing" if isinstance(exc, FileNotFoundError) else f"cannot be read: {exc}"
                )
                yield Finding(ERROR, rel, f"the page of `{cited}` {why}", PAGE)
                continue
            except sketch_page.Unfit as exc:
                yield Finding(
                    ERROR, rel, f"the page of `{cited}` is not as a save wrote it: {exc}", PAGE
                )
                continue
            place = f"{record.rel}#/{sketches.VERSIONS}/{index}"
            yield from _page(rel, saved, _asked(held, version))
            yield from _data(place, rel, version, saved)


def _text(root: Path, rel: str) -> str:
    """The text of the page `rel`, each line's end read alike."""
    return (root / rel).read_bytes().decode("utf-8").replace("\r\n", "\n")


def _asked(held: Holdings, version: Mapping[str, Any]) -> Asked | None:
    """What `version` was asked to show, as that stood when it was saved, or None where its request
    or the moment cannot be read, which the core's data validation finds."""
    request = sketches.request_of(held, version)
    at = shaping.moment(version.get(shaping.AT))
    named = ids.named(request.data.get("id")) if request is not None else None
    if request is None or at is None or named is None or named.product is None:
        return None
    starts = requests.starts(request.data)
    start = starts[-1] if starts else {}
    return sketch_asked.when_saved(held, named.product, request.data, start, at)


def _page(rel: str, saved: Saved, asked: Asked | None) -> Iterator[Finding]:
    """What is wrong with the page `rel`, in the order it reads."""
    faults = list(saved.faults)
    if asked is not None:
        faults += sketch_part_checks.in_a_saved(saved.marked, asked)
        faults += sketch_note_checks.faults(saved.marked, asked)
    for fault in dict.fromkeys(sorted(faults, key=lambda each: each.at.start)):
        yield Finding(ERROR, f"{rel}:{fault.at.line}", fault.message, PAGE)


def _data(place: str, rel: str, version: Mapping[str, Any], saved: Saved) -> Iterator[Finding]:
    """Where what the data file keeps of `version`, at `place`, differs from its page, `rel`."""
    kept, drawn = sketches.parts(version), sketch_saved.parts(saved.marked)
    if kept != drawn:
        named = _differing(kept, drawn)
        why = f"the parts of `{rel}` are kept otherwise than the page draws them: {named}"
        yield Finding(ERROR, f"{place}/{sketches.PARTS}", why, PARTS)
    asked, there = sketches.annotations(version), sketch_saved.annotations(saved.marked)
    if asked != there:
        why = (
            f"the annotations of `{rel}` are kept as {_listed(asked)}, and the page draws "
            f"{_listed(there)}"
        )
        yield Finding(ERROR, f"{place}/{requests.ANNOTATIONS}", why, PARTS)


def _differing(kept: Sequence[Part], drawn: Sequence[Part]) -> str:
    """The parts that differ between those `kept` and those `drawn`, in words."""
    cited = [each.cited for each in (*kept, *drawn) if each not in kept or each not in drawn]
    names = [f"`{each}`" for each in dict.fromkeys(cited)]
    if not names:
        return "in another order, or more than once"
    more = f" and {len(names) - MOST_NAMED} more" if len(names) > MOST_NAMED else ""
    return ", ".join(names[:MOST_NAMED]) + more


def _listed(numbers: Sequence[int]) -> str:
    return ", ".join(map(str, numbers)) or "none"
