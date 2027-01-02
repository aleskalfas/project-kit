"""What the check finds broken in a saved sketch, as errors, whether a command or a hand edit wrote
it (product-development DEC-002 point 11): in each version's page, what the check of its text finds
again (DEC-007 point 8), held to what its request asked as that stood when it was saved, what the
save put in left out; a data file whose parts or annotations differ from its page's; a part name
that shows two elements across versions; a view with a kept view's code and another drawing
(`kept_view_checks`); and a version whose page is missing, or a page a save cut
short left in the latest one's place. Each page is read once, and none is opened. An element
renamed, moved or retired since, and a note set aside since, is no error: whether the sketch then
needs a look is another question (`sketch_looks`). Each finding's label is listed in the README's
"The check"."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

from _lib.common import ids, layout
from _lib.common.findings import ERROR, Finding
from _lib.common.model import Holdings, Record
from _lib.records.shaping import shaping
from _lib.sketches import sketches
from _lib.sketches.checks import sketch_note_checks, sketch_part_checks
from _lib.sketches.kept_views import kept_view_checks, kept_views
from _lib.sketches.kept_views.kept_views import View
from _lib.sketches.requests import sketch_asked
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.requests.sketch_asked import Asked
from _lib.sketches.saving import sketch_page, sketch_saved
from _lib.sketches.saving.sketch_saved import Saved
from _lib.sketches.sketches import Part

#: The labels: a page, and what its data file keeps of it.
PAGE = "sketch-page"
PARTS = "sketch-parts"

#: How many parts a finding names before it only counts the rest.
MOST_NAMED = 4


def findings(root: Path, held: Holdings) -> Iterator[Finding]:
    """Every finding of the location's saved sketches."""
    for sketch_id, record in held.of_kind(ids.SKETCH_NAMESPACE).items():
        found = sketches.versions(record.data)
        named = ids.named(sketch_id)
        kept = kept_views.of_product(held, named.product) if named and named.product else {}
        yield from _names(record, found)
        yield from _left_by_a_save(root, sketch_id, record)
        for index, version in enumerate(found):
            rel = sketch_saved.page_of(root, record, version)
            cited = ids.version_cited(sketch_id, version.get(requests.NUMBER) or index + 1)
            try:
                saved = sketch_saved.read(sketch_saved.text(root, rel))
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
            yield from _page(rel, saved, _asked(held, record.data, index), kept)
            yield from _data(place, rel, version, saved)


def _names(record: Record, found: Sequence[Mapping[str, Any]]) -> Iterator[Finding]:
    """Each part name of the sketch `record` that shows two elements across the versions `found`
    (DEC-007 point 2)."""
    shows: dict[str, int] = {}
    for index, version in enumerate(found):
        for place, part in enumerate(sketches.parts(version)):
            if part.element is None or shows.setdefault(part.name, part.element) == part.element:
                continue
            first, now = map(ids.drawn_number, (shows[part.name], part.element))
            why = f"the part name `{part.name}` shows `{now}` here, and `{first}` before"
            at = f"{record.rel}#/{sketches.VERSIONS}/{index}/{sketches.PARTS}/{place}"
            yield Finding(ERROR, at, why, PARTS)


def _left_by_a_save(root: Path, sketch_id: str, record: Record) -> Iterator[Finding]:
    """Where a save of the next version was cut short once it wrote that one's page, which then
    stands as the latest though no version holds it."""
    latest = sketches.latest(record.data)
    own = sketch_saved.page_of(root, record, latest)
    rel = layout.sketch_page_path(record.rel)
    if own == rel or not (root / rel).is_file() or not (root / own).is_file():
        return
    if (root / rel).read_bytes() != (root / own).read_bytes():
        cited = ids.version_cited(sketch_id, latest.get(requests.NUMBER, ""))
        why = (
            f"a save cut short left this page, which is not that of `{cited}`, the latest version: "
            f"run the save again, or copy `{own}` over it"
        )
        yield Finding(ERROR, rel, why, PAGE)


def _asked(held: Holdings, sketch: Mapping[str, Any], index: int) -> Asked | None:
    """What the version of `sketch` at `index` was asked to show, as that stood when it was saved,
    or None where its request or the moment cannot be read, which the core's data validation
    finds."""
    version = sketches.versions(sketch)[index]
    request = sketches.request_of(held, version)
    at = shaping.moment(version.get(shaping.AT))
    named = ids.named(request.data.get("id")) if request is not None else None
    if request is None or at is None or named is None or named.product is None:
        return None
    return sketch_asked.when_saved(held, named.product, request.data, sketch, index, at)


def _page(
    rel: str, saved: Saved, asked: Asked | None, kept: Mapping[str, View]
) -> Iterator[Finding]:
    """What is wrong with the page `rel`, in the order it reads, a view that is not drawn as one of
    those `kept` among it."""
    faults = [*saved.faults, *kept_view_checks.changed(saved.marked, kept)]
    if asked is not None:
        faults += sketch_part_checks.in_a_saved(saved.marked, asked)
        faults += sketch_note_checks.faults(saved.marked, asked)
    for fault in dict.fromkeys(sorted(faults, key=lambda each: each.at.start)):
        yield Finding(ERROR, f"{rel}:{fault.at.line}", fault.message, PAGE)


def _data(place: str, rel: str, version: Mapping[str, Any], saved: Saved) -> Iterator[Finding]:
    """Where what the data file keeps of `version`, at `place`, differs from its page, `rel`."""
    kept = sketches.parts(version)
    drawn = sketches.as_kept(kept, sketch_saved.parts(saved.marked))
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
