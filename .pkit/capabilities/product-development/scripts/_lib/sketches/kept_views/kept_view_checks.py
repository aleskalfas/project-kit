"""What the check finds broken in a kept view, as errors, whether a command or a hand edit wrote it
(product-development DEC-002 point 11; DEC-008 point 8): an id that repeats neither its code nor its
element; a page that is missing, or is not as `pkit product view keep` wrote it; a drawing that no
longer matches its digest, since a kept drawing is never changed; parts kept otherwise than its page
draws them; and, on the page of a sketch or of another kept view, a view that carries a kept or a
retired view's code but not its drawing. A view retired since, or one that shows an element retired
or moved since, is no error: whether it needs a look is `sketch_looks`'. No page is opened. Each
finding's label is listed in the README's "The check"."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from pathlib import Path

from _lib.common import ids, layout
from _lib.common.findings import ERROR, Finding
from _lib.common.model import Holdings
from _lib.sketches import sketch_marks as marks
from _lib.sketches import sketches
from _lib.sketches.checks import sketch_outside_checks
from _lib.sketches.checks.sketch_faults import Fault
from _lib.sketches.kept_views import kept_view_page, kept_views
from _lib.sketches.kept_views.kept_views import View
from _lib.sketches.saving import sketch_page, sketch_saved
from _lib.sketches.sketch_marks import Marks

#: The label of every finding of a kept view.
VIEW = "kept-view"


def findings(root: Path, held: Holdings) -> Iterator[Finding]:
    """Every finding of the location's kept views."""
    for product in dict.fromkeys(_products(held)):
        kept = kept_views.of_product(held, product)
        # Two files of one code would hide one another in `kept`, so each file is gone through.
        for record in held.of_product(product, ids.VIEW_NAMESPACE).values():
            view = View.of(record)
            yield from _names(held, view, kept)
            yield from _page(root, view, kept)


def _products(held: Holdings) -> Iterator[str]:
    for view_id in sorted(held.of_kind(ids.VIEW_NAMESPACE)):
        read = ids.read_kept(view_id)
        if read is not None:
            yield read.product


def _names(held: Holdings, view: View, kept: Mapping[str, View]) -> Iterator[Finding]:
    """An id that says otherwise than the file, or whose numbers and letter another view has."""
    data, rel = view.data, view.record.rel
    if data.get(sketches.VIEW) != view.code:
        why = f"the id `{view.id}` is of the view `{view.code}`, not `{data.get(sketches.VIEW)}`"
        yield Finding(ERROR, f"{rel}#/{sketches.VIEW}", why, VIEW)
    named = next(iter(sketches.SHOWS.ids(data)), None)
    record = held.element(named) if named is not None else None
    if record is not None and str(record.data["id"]) != view.id.element:
        why = (
            f"the id `{view.id}` is of the element `{view.id.element}`, and the view draws "
            f"`{record.data['id']}`"
        )
        yield Finding(ERROR, f"{rel}#/element", why, VIEW)
    if kept[view.code].record.rel != rel:
        other = kept[view.code].id
        why = f"the views `{other}` and `{view.id}` have one code, `{view.code}`"
        yield Finding(ERROR, rel, why, VIEW)


def _page(root: Path, view: View, kept: Mapping[str, View]) -> Iterator[Finding]:
    """What is wrong with the page of `view`, and where its data file differs from it."""
    rel = layout.view_page_path(view.record.rel)
    try:
        marked = kept_view_page.read(sketch_saved.text(root, rel))
    except FileNotFoundError:
        yield Finding(ERROR, rel, f"the page of the kept view `{view.id}` is missing", VIEW)
        return
    except (OSError, UnicodeDecodeError, sketch_page.Unfit) as exc:
        why = f"the page of the kept view `{view.id}` is not as it was kept: {exc}"
        yield Finding(ERROR, rel, why, VIEW)
        return
    faults = [*changed(marked, kept), *sketch_outside_checks.faults(marked.page)]
    for fault in dict.fromkeys(faults):
        yield Finding(ERROR, f"{rel}:{fault.at.line}", fault.message, VIEW)
    own = kept_view_page.the_view(marked).get(marks.VIEW)
    if own != view.code:
        why = f"the page holds the view `{own}`, and its file is of `{view.code}`"
        yield Finding(ERROR, rel, why, VIEW)
    parts = sketches.parts(view.data)
    if parts != sketches.as_kept(parts, sketch_saved.parts(marked)):
        place = f"{view.record.rel}#/{sketches.PARTS}"
        why = f"the parts of `{rel}` are kept otherwise than the page draws them"
        yield Finding(ERROR, place, why, VIEW)


def changed(marked: Marks, kept: Mapping[str, View]) -> Iterator[Fault]:
    """Each view of the page that marks `marked`, of a sketch or of a kept view, that has the code
    of one `kept`, or retired since, and another drawing than was kept."""
    for view in marked.views:
        code = view.get(marks.VIEW) or ""
        its = kept.get(code)
        if its is None:
            continue
        if kept_view_page.digest(marked.page, view) != its.data.get(kept_views.DRAWING):
            why = (
                f"the view in `{marks.view_called(view)}`, `{code}`, is not drawn as it was kept, "
                f"`{its.id}`, and a kept view's drawing is never changed"
            )
            yield Fault(view, why, VIEW)
