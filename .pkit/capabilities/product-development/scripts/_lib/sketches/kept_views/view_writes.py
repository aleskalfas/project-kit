"""What the commands write of a product's kept views (product-development DEC-008 points 3 and 7):
a view kept from a sketch's latest version, copied from its saved page exactly as it stands there
into a page and a data file of its own; its states, retired and taken up again; its words and its
short name corrected; its two files under another name, once it or its element is renamed; and its
copy in a product split off (DEC-006 point 6). Its drawing is never changed. Each refusal is made
here."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from _lib.common import ids, layout
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.common.writes import Files, Refused
from _lib.records import fingerprint
from _lib.records.acting import Context
from _lib.records.elements import elements
from _lib.records.shaping import shaping, shaping_writes
from _lib.sketches import drawn_on, sketches
from _lib.sketches.drawn_on import Known
from _lib.sketches.kept_views import kept_view_page, kept_views
from _lib.sketches.kept_views.kept_views import View
from _lib.sketches.opening import sketch_alone
from _lib.sketches.requests import sketch_element_words
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.saving import sketch_folder, sketch_saved
from _lib.sketches.sketch_marks import Marks
from _lib.sketches.sketches import Part


@dataclass(frozen=True)
class Asked:
    """A view the person keeps: its code, the short name for its file, and their words for what it
    shows, None for the sketcher's."""

    code: str
    short: str
    words: str | None = None


@dataclass(frozen=True)
class Made:
    """A kept view as it would stand: its data file, its page's text, and whether no browser opened
    the page of the version that first drew it."""

    record: Record
    page: str
    unopened: bool


# --- kept from a sketch ---------------------------------------------------------------------------


def kept(
    ctx: Context, files: Files, held: Holdings, sketch: Record, given: Sequence[Asked]
) -> list[Made]:
    """The views `given` as kept from the latest version of `sketch`. Raises Refused for one that
    version does not place, one kept already, one given twice, a short name of another form, and one
    that holds a view neither kept nor given, since keeping a view keeps what is in it."""
    named = ids.named(sketch.data.get("id"))
    assert named is not None and named.product is not None
    known = drawn_on.known(held, named.product)
    drawn = sketches.parts(sketches.latest(sketch.data))
    _may_be_kept(str(sketch.data["id"]), drawn, known, given)
    text = sketch_saved.text(
        files.root, sketch_saved.page_of(files.root, sketch, sketches.latest(sketch.data))
    )
    marked = sketch_saved.read(text).marked
    return [_kept(ctx, files, held, sketch, marked, known, each) for each in given]


def _may_be_kept(
    sketch_id: str, drawn: Sequence[Part], known: Known, given: Sequence[Asked]
) -> None:
    placed = list(dict.fromkeys(part.view for part in drawn if part.view is not None))
    asked = [each.code for each in given]
    for each in given:
        if each.code not in placed:
            listed = ", ".join(f"`{code}`" for code in placed)
            raise Refused(
                f"the latest version of `{sketch_id}` places no view `{each.code}`: it places "
                f"{listed}"
            )
        if asked.count(each.code) > 1:
            raise Refused(f"the view `{each.code}` is given twice")
        if each.code in known.kept:
            view = known.kept[each.code]
            how = (
                f"retired: take it up again, `pkit product view take-up {view.id}`"
                if view.retired
                else "already"
            )
            raise Refused(f"the view `{each.code}` is kept as `{view.id}`, {how}")
        _short_name(each.short)
    for each in given:
        inside = [part.view for _, part in sketches.held_in(drawn, each.code) if part.view]
        for code in inside:
            if code not in known.kept and code not in asked:
                raise Refused(
                    f"the view `{each.code}` holds the view `{code}`, which is not kept, and "
                    f"keeping a view keeps what is in it: give that one too, with its own "
                    f"`--view {code} <name>`"
                )


def _kept(
    ctx: Context,
    files: Files,
    held: Holdings,
    sketch: Record,
    marked: Marks,
    known: Known,
    asked: Asked,
) -> Made:
    """The view `asked` as kept from the saved page of `sketch` that marks `marked`."""
    code = ids.read_view_code(asked.code)
    assert code is not None  # As the save held the page's codes to their form.
    product = drawn_on.product_of(sketch.data)
    tree = {
        number: str(each.data["id"]) for number, each in elements.by_number(held, product).items()
    }
    view_id = str(ids.KeptId(product, tree[code.element], code, asked.short))
    page = kept_view_page.of(sketch_alone.views(marked, [asked.code])[0])
    own = kept_view_page.read(page)
    parts = sketch_saved.parts(own)
    latest = sketches.latest(sketch.data)
    words = as_mapping(as_mapping(latest.get(sketches.VIEWS)).get(asked.code))
    first = _first_drawn(sketch.data, asked.code)
    line = kept_views.line_of(asked.code, known.line)
    data = {
        "pkit_schema": layout.VIEW,
        "schema_version": 1,
        "id": view_id,
        **sketches.SHOWS.content({ids.ELEMENT_NAMESPACE: [tree[code.element]]}),
        sketches.VIEW: asked.code,
        sketch_folder.SHOWS: _words(asked, words),
        **_undescribed(words),
        kept_views.CAME_FROM: ids.version_cited(
            str(sketch.data["id"]), latest.get(requests.NUMBER, "")
        ),
        **kept_views.drawn_from(known.line.get(asked.code, kept_views.CameFrom())),
        **({kept_views.LINE: line} if line else {}),
        kept_views.DRAWING: kept_view_page.digest(own.page, kept_view_page.the_view(own)),
        requests.STYLE: first.get(requests.STYLE),
        sketches.PARTS: [each.as_data(tree[each.element or 0]) for each in parts],
        shaping.STATES: [shaping_writes.stamped(ctx, {shaping.STATE: kept_views.KEPT})],
    }
    data[fingerprint.RESTS_ON] = _rests_on(held, sketch.data, data, known)
    rel = layout.product_record_path(files.location, product, view_id)
    return Made(Record(rel, data), page, first.get(sketches.OPENED) is False)


def _first_drawn(sketch: Mapping[str, Any], code: str) -> Mapping[str, Any]:
    """The first version of `sketch` that places the view `code`, which it was drawn for: a view
    nobody kept stands in one sketch alone."""
    return next(
        version
        for version in sketches.versions(sketch)
        if any(part.view == code for part in sketches.parts(version))
    )


def _words(asked: Asked, told: Mapping[str, Any]) -> str:
    said = asked.words if asked.words is not None else as_text(told.get(sketch_folder.SHOWS))
    words = (said or "").strip()
    if not words:
        raise Refused(f"the view `{asked.code}` is given with no words: say what it shows")
    return words


def _undescribed(told: Mapping[str, Any]) -> dict[str, Any]:
    found = as_list(told.get(sketch_folder.UNDESCRIBED))
    return {sketch_folder.UNDESCRIBED: list(found)} if found else {}


def _rests_on(
    held: Holdings, sketch: Mapping[str, Any], data: Mapping[str, Any], known: Known
) -> dict[str, Any]:
    """The fingerprints the kept view `data` starts with, those `sketch` keeps of what it shows and
    followed, so that what changed since the sketch was drawn or confirmed asks for a look at once.
    Of a real element of a sketch of how something was, which keeps none of its words, one is taken
    of its own as they stand now, since a view may be placed in any sketch. A view kept later than
    the sketch has none there, and gets none here."""
    tree = elements.by_number(held, drawn_on.product_of(sketch))
    rests = as_mapping(sketch.get(fingerprint.RESTS_ON))
    drawn = drawn_on.drawing(data)
    shown = {part.element for part in drawn.parts}
    resting = {view.code for view in known.may_rest_on(drawn)}
    views = [
        dict(each)
        for each in map(as_mapping, as_list(rests.get(sketches.VIEWS)))
        if each.get(sketches.VIEW) in resting
    ]
    return {
        sketches.ELEMENTS: [
            _with_its_words(held, each, tree)
            for each in map(as_mapping, as_list(rests.get(sketches.ELEMENTS)))
            if each.get(requests.NUMBER) in shown
        ],
        **({sketches.VIEWS: views} if views else {}),
    }


def _with_its_words(
    held: Holdings, entry: Mapping[str, Any], tree: Mapping[int, Record]
) -> dict[str, Any]:
    """What a sketch keeps of one element, `entry`, with the fingerprint of the element's own words
    where it has none."""
    taken = as_mapping(entry.get(requests.FINGERPRINTS))
    element = tree.get(entry.get(requests.NUMBER, 0))
    if requests.WORDS in taken or element is None:
        return dict(entry)
    words = sketch_element_words.of(held, None, element.data).fingerprint().as_data()
    return {**entry, requests.FINGERPRINTS: {requests.WORDS: words, **taken}}


def put(files: Files, made: Made) -> None:
    """Put a view's data file and its page into `files`. Raises Refused where a file lies in the
    place of either."""
    files.put_new_text(layout.view_page_path(made.record.rel), made.page)
    files.put_new(made.record.rel, made.record.data)


# --- its states, its words and its name -----------------------------------------------------------


def retired(ctx: Context, view: View, why: str) -> dict[str, Any]:
    """The kept view `view` retired. Raises Refused for one that is."""
    if view.retired:
        raise Refused(f"the view `{view.id}` is retired already")
    return _in_state(ctx, view, kept_views.RETIRED, why)


def taken_up(ctx: Context, view: View, why: str) -> dict[str, Any]:
    """The kept view `view` taken up again. Raises Refused for one that is not retired."""
    if not view.retired:
        raise Refused(f"the view `{view.id}` is not retired, so there is nothing to take up")
    return _in_state(ctx, view, kept_views.TAKEN_UP, why)


def _in_state(ctx: Context, view: View, name: str, why: str) -> dict[str, Any]:
    entry = {shaping.STATE: name, shaping.WHY: why}
    return shaping_writes.with_entry(ctx, view.data, shaping.STATES, entry)


def changed_from(held: Holdings, product: str, code: str) -> list[str]:
    """How each drawing that was changed from the view `code` is named, the kept ones, and those a
    sketch's latest version places though nobody kept them. They rest on it no more than any other,
    and may carry the fault it was retired for (DEC-008 point 7)."""
    kept_ones = kept_views.of_product(held, product)
    found = [
        f"the kept view `{view.id}`"
        for view in kept_ones.values()
        if code in kept_views.came_from(view.data).changed_from
    ]
    for sketch_id, record in sketches.of_product(held, product).items():
        told = as_mapping(sketches.latest(record.data).get(sketches.VIEWS))
        found += [
            f"the view `{each}` of `{sketch_id}`"
            for each, words in told.items()
            if each not in kept_ones
            and code in kept_views.came_from(as_mapping(words)).changed_from
        ]
    return found


def corrected(
    ctx: Context, view: View, words: str | None, short: str | None
) -> tuple[str, dict[str, Any]]:
    """The id and the data of the kept view `view` with its `words`, its `short` name, or both
    corrected, what stood before kept. Raises Refused for no words, a short name of another form,
    and where neither differs."""
    before: dict[str, Any] = {}
    data = dict(view.data)
    view_id = view.id
    if words is not None and words.strip() != view.shows:
        if not words.strip():
            raise Refused("`--shows` is given with no words: write some")
        before[sketch_folder.SHOWS] = view.shows
        data[sketch_folder.SHOWS] = words.strip()
    if short is not None and _short_name(short) != view_id.short:
        before[kept_views.SHORT] = view_id.short
        view_id = ids.KeptId(view_id.product, view_id.element, view_id.code, short)
    if not before:
        raise Refused(f"the view `{view.id}` says that already: nothing is to be corrected")
    entry = {elements.BEFORE: before}
    noted = shaping_writes.with_entry(ctx, data, kept_views.CORRECTIONS, entry)
    return str(view_id), {**noted, "id": str(view_id)}


def _short_name(given: str) -> str:
    if not ids.is_segment(given):
        raise Refused(
            f"`{given}` is no short name: lower-case words of letters and digits, the first "
            f"beginning with a letter, joined by single hyphens, such as `by-day`"
        )
    return given


# --- its two files, moved and copied --------------------------------------------------------------


def moved(files: Files, view: View, view_id: str, data: Mapping[str, Any]) -> str:
    """Put the kept view `view` into `files` as `data`, its two files named by its new id,
    `view_id`, the page with not a byte changed. Returns where its data file goes."""
    rel = PurePosixPath(view.record.rel).with_name(f"{view_id}{layout.SUFFIX}").as_posix()
    files.move_text(layout.view_page_path(view.record.rel), layout.view_page_path(rel))
    files.move(view.record.rel, rel, data)
    return rel


def under_element(view: View, element_id: str) -> str:
    """The id of the kept view `view` once its element has the id `element_id`."""
    of = ids.named(element_id)
    assert of is not None and of.product is not None
    return str(ids.KeptId(of.product, element_id, view.id.code, view.id.short))


def copy_pages(files: Files, held: Holdings, product: str, copies: Mapping[str, str]) -> None:
    """Put into `files` the page of each kept view of `product` beside its copy, whose data file
    `copies` gives by the id of the one copied."""
    for view in kept_views.of_product(held, product).values():
        page = layout.view_page_path(view.record.rel)
        try:
            text = (files.root / page).read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise Refused(f"the page of the kept view `{view.id}` cannot be read: {exc}") from exc
        files.put_new_text(layout.view_page_path(copies[str(view.id)]), text)
