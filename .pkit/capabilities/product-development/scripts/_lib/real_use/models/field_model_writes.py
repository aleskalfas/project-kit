"""What a person's word makes of a product's list of models (product-development DEC-014 points 1
and 5): the list as it would stand, new or changed, with a number for each new model that was never
given before, and who says yes and when kept with each model and each tie it writes. It decides over
the files read, and leaves the asking and the writing to the commands."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib.common import ids, layout, model, numbering
from _lib.common.model import Holdings, Record
from _lib.common.plain_text import one_line
from _lib.common.reading import as_list, as_mapping
from _lib.common.writes import Files, Refused
from _lib.real_use import persons_yes
from _lib.real_use.models import field_model_names, field_models
from _lib.real_use.models.field_model_document import Document, EndedTie, NewTie
from _lib.real_use.models.field_model_names import NamedBy
from _lib.real_use.models.field_models import FieldModels, Model
from _lib.real_use.places import field_places
from _lib.real_use.takes_after import takes_after
from _lib.records import recording
from _lib.records.acting import Context
from _lib.records.shaping import shaping, shaping_writes

#: The state a model and a tie start in.
ACTIVE = "active"


@dataclass(frozen=True)
class Planned:
    """A product's list as a draft would leave it: its product, its file, the list read before,
    empty for a new one, and after, and, for each model the draft sets aside, by its id, all that
    still names it."""

    product: str
    record: Record
    before: FieldModels
    after: FieldModels
    named_by: Mapping[str, NamedBy]


def planned(
    ctx: Context, files: Files, held: Holdings, product: str, document: Document
) -> Planned | None:
    """The list of `product` with all `document` writes, put into `files`, or None where nothing in
    it would change. Call under the capability's lock."""
    recording.product_held(held, product)
    before = field_models.of_product(files.root, held, product)
    list_id = ids.field_models_id(product)
    record = held.of_kind(ids.FIELD_MODELS_NAMESPACE).get(list_id)
    data: Mapping[str, Any] = (
        record.data
        if record is not None
        else {"pkit_schema": layout.FIELD_MODELS, "schema_version": 1, "id": list_id}
    )
    rel = record.rel if record else layout.product_record_path(files.location, product, list_id)
    entries = [dict(as_mapping(each)) for each in as_list(data.get(field_models.MODELS))]
    entries = _with_words(ctx, files, held, product, entries, document)
    listed = _listed(ctx, entries, document)
    _refuse_a_name_twice(document, listed)
    entries = _with_ties(ctx, product, listed, entries, document)
    if data.get(field_models.MODELS) == entries:
        return None
    after_data = {**data, field_models.MODELS: entries}
    evidence = model.evidence_records(files.root, layout.evidence_of(held.location, product))
    after = field_models.of_data(rel, after_data, evidence or {})
    _refuse_new_faults(before, after)
    if record is None:
        files.put_new(rel, after_data)
    else:
        files.put(rel, after_data)
    places = field_places.of_product(files.root, held, product)
    links = takes_after.of_product(files.root, held, product)
    named_by = {
        each.id: field_model_names.of(held, places, links, after, each.id)
        for each in document.changed
        if each.aside is not None
    }
    return Planned(product, Record(rel, after_data), before, after, named_by)


def in_use(models: FieldModels, product: str, named: str, where: str) -> Model:
    """The model of `models`, the list of `product`, that `named` gives by its id or its name.
    Raises Refused, saying `where` it is named, where none in use is it, or several have the
    name."""
    read = ids.read_model(named)
    if read is not None and read.product != product:
        raise Refused(
            f"{where} names `{named}`, a model of the product `{read.product}`, and a product's "
            f"records name only its own"
        )
    found = [
        each
        for each in models.models
        if (each.id if read is not None else one_line(each.name)) == named
    ]
    standing = [each for each in found if each.set_aside is None]
    if len(standing) == 1:
        return standing[0]
    if standing:
        several = ", ".join(f"`{each.id}`" for each in standing)
        raise Refused(f"{where} names the model `{named}`, and {several} have that name")
    if not found:
        raise Refused(f"{where} names the model `{named}`, which the product's list lacks")
    aside = found[-1].set_aside
    instead = aside.replaced_by if aside is not None else None
    raise Refused(
        f"{where} names the model `{named}`, which is set aside"
        f"{f': name `{instead}`, which takes its place' if instead else ''}"
    )


def written_anew(
    ctx: Context, entry: Mapping[str, Any], written: Mapping[str, Any]
) -> dict[str, Any]:
    """The model `entry` with what `written` changes in it, its history keeping who said yes and the
    moment, where anything differs."""
    differs = [key for key, value in written.items() if entry.get(key) != value]
    if not differs:
        return dict(entry)
    changed = {persons_yes.CHANGED: differs}
    return shaping_writes.with_entry(ctx, {**entry, **written}, persons_yes.HISTORY, changed)


# --- the models themselves -----------------------------------------------------------------------


def _with_words(
    ctx: Context,
    files: Files,
    held: Holdings,
    product: str,
    entries: Sequence[Mapping[str, Any]],
    document: Document,
) -> list[dict[str, Any]]:
    """The models `entries` with what the draft writes anew of them, and those it adds, each with a
    new number. Raises Refused for a model it changes that the list lacks or that is set aside."""
    changed = {each.id: each for each in document.changed}
    after: list[dict[str, Any]] = []
    for entry in entries:
        change = changed.pop(str(entry.get(field_models.ID)), None)
        if change is None:
            after.append(dict(entry))
            continue
        if _is_aside(entry):
            raise Refused(f"the model `{change.id}` is set aside, so nothing more is written of it")
        after.append(written_anew(ctx, entry, change.written))
    if changed:
        raise Refused(f"the product's list holds no model `{next(iter(changed))}`")
    if document.new:
        own = ids.numbering_of(product, ids.MODEL_KIND)
        first = numbering.give(files, held, own, len(document.new))
        after += [
            {
                field_models.ID: ids.slugged_id(product, ids.MODEL_KIND, number, each.slug),
                **each.written,
                shaping.STATES: [shaping_writes.stamped(ctx, {shaping.STATE: ACTIVE})],
            }
            for number, each in enumerate(document.new, first)
        ]
    return after


def _listed(ctx: Context, entries: Sequence[Mapping[str, Any]], document: Document) -> FieldModels:
    """The models `entries` as the draft may name them, those it sets aside being so already."""
    going = {each.id: each.aside for each in document.changed if each.aside is not None}
    standing = [
        _set_aside(ctx, entry, going[model_id].why, None)
        if (model_id := str(entry.get(field_models.ID))) in going
        else entry
        for entry in entries
    ]
    return field_models.of_data("", {field_models.MODELS: standing}, {})


def _refuse_a_name_twice(document: Document, listed: FieldModels) -> None:
    """Refuse a name the draft gives where two models in use would then have it: nobody could tell
    them apart where they are compared."""
    given = {
        str(each.written[field_models.NAME]).casefold()
        for each in (*document.new, *document.changed)
        if field_models.NAME in each.written
    }
    having: dict[str, str] = {}
    for each in listed.in_use:
        name = one_line(each.name).casefold()
        first = having.setdefault(name, each.id)
        if name in given and first != each.id:
            raise Refused(
                f"`{first}` and `{each.id}` would both be called {one_line(each.name)}: where they "
                f"are one, set one aside for the other, and else name each so that it is told from "
                f"the other"
            )


# --- their ties, and what takes the place of what is set aside -----------------------------------


def _with_ties(
    ctx: Context,
    product: str,
    listed: FieldModels,
    entries: Sequence[dict[str, Any]],
    document: Document,
) -> list[dict[str, Any]]:
    """The models `entries` with the ties the draft adds and sets aside, and those models it sets
    aside, each model it names being one in use of `listed`."""
    changes = {each.id: each for each in document.changed}
    of_new = [each.ties for each in document.new]
    standing = len(entries) - len(of_new)
    after: list[dict[str, Any]] = []
    for index, entry in enumerate(entries):
        model_id = str(entry.get(field_models.ID))
        change = changes.get(model_id)
        added = of_new[index - standing] if index >= standing else change.ties if change else ()
        ended = change.ended if change is not None else ()
        if added or ended:
            entry = _tied(ctx, product, listed, entry, added, ended)
        if change is not None and change.aside is not None:
            named, instead = change.aside.replaced_by, None
            if named is not None:
                where = f"what takes the place of `{model_id}`"
                instead = in_use(listed, product, str(named), where).id
            entry = _set_aside(ctx, entry, change.aside.why, instead)
        after.append(entry)
    return after


def _tied(
    ctx: Context,
    product: str,
    listed: FieldModels,
    entry: Mapping[str, Any],
    added: Sequence[NewTie],
    ended: Sequence[EndedTie],
) -> dict[str, Any]:
    """The model `entry` with the ties `added`, numbered after those it has, and those `ended` set
    aside."""
    model_id = str(entry.get(field_models.ID))
    ties = [dict(as_mapping(each)) for each in as_list(entry.get(field_models.TIES))]
    following = max((_number(each) for each in ties), default=0) + 1
    for number, tie in enumerate(added, following):
        where = f"the tie {number} of `{model_id}`"
        ties.append(
            {
                field_models.NUMBER: number,
                field_models.TIE: tie.tie,
                field_models.MODEL: in_use(listed, product, tie.to, where).id,
                field_models.SOURCES: list(tie.sources),
                shaping.STATES: [shaping_writes.stamped(ctx, {shaping.STATE: ACTIVE})],
            }
        )
    for each in ended:
        at = next((i for i, tie in enumerate(ties) if _number(tie) == each.number), None)
        if at is None or each.number >= following:
            raise Refused(f"the model `{model_id}` holds no tie {each.number}")
        if _is_aside(ties[at]):
            raise Refused(f"the tie {each.number} of `{model_id}` is set aside already")
        ties[at] = _set_aside(ctx, ties[at], each.aside.why, each.aside.replaced_by)
    _refuse_ties(model_id, ties, ended)
    return {**entry, field_models.TIES: ties}


def _refuse_ties(
    model_id: str, ties: Sequence[Mapping[str, Any]], ended: Sequence[EndedTie]
) -> None:
    """Refuse a tie set aside for one that is not in use, and two ties in use that say the same."""
    in_use_by_number = {_number(each): each for each in ties if not _is_aside(each)}
    for each in ended:
        instead = each.aside.replaced_by
        if instead is not None and instead not in in_use_by_number:
            raise Refused(
                f"the tie {each.number} of `{model_id}` is set aside for the tie {instead}, and "
                f"the model holds none of that number in use: a new one is numbered after those "
                f"it has, in the draft's order"
            )
    said: dict[tuple[object, object], int] = {}
    for number, tie in in_use_by_number.items():
        same = said.setdefault((tie.get(field_models.TIE), tie.get(field_models.MODEL)), number)
        if same != number:
            raise Refused(
                f"the ties {same} and {number} of `{model_id}` say the same: where the new one has "
                f"better sources, set the earlier aside for it"
            )


# --- what a list may not come to say --------------------------------------------------------------


def _refuse_new_faults(before: FieldModels, after: FieldModels) -> None:
    """Refuse a list in which a tie comes to say what cannot be, by what its two models are. What
    was so before is not this draft's."""
    stood = set(_faults(before))
    new = [each for each in _faults(after) if each not in stood]
    if new:
        raise Refused(new[0])


def _faults(models: FieldModels) -> list[str]:
    """Each tie in use that says what cannot be: of a model to itself, that something but a device
    was built into others, that anything is one of one single thing, that a group is one of a type,
    or that a model is one of what is itself one of it."""
    found: list[str] = []
    for each in models.models:
        here = models.read_as(each.id)
        for tie in each.ties:
            there = models.read_as(tie.to)
            if tie.set_aside is not None or here is None or there is None:
                continue
            said = f"the tie {tie.number} of `{each.id}`"
            if here.id == there.id:
                if each.set_aside is None:
                    found.append(f"{said} would join it to itself: set the tie aside too")
            elif tie.tie == field_models.WAS_BUILT_INTO and here.kind != "device":
                found.append(
                    f"{said} says that it was built into another, and `{here.id}` is "
                    f"{field_models.KINDS.get(here.kind, here.kind)}: only a `device` is"
                )
            elif tie.tie == field_models.IS_ONE_OF and there.kind == "single":
                found.append(
                    f"{said} says that it is one of `{there.id}`, which is one single thing: the "
                    f"single thing holds the tie, and names what it is one of"
                )
            elif tie.tie == field_models.IS_ONE_OF:
                if here.kind == "group" and there.kind == "type":
                    found.append(
                        f"{said} says that `{here.id}`, a group of types, is one of `{there.id}`, "
                        f"which is one type: the type holds the tie, and names the group"
                    )
                elif here.id in _is_one_of(models, there):
                    found.append(
                        f"{said} says that it is one of `{there.id}`, which is itself one of "
                        f"`{here.id}`: only one of them can be, so leave out a tie or set it aside"
                    )
    return found


def _is_one_of(models: FieldModels, model: Model) -> set[str]:
    """The ids of all that `model` is one of, over however many ties, each read as what takes its
    place."""
    larger: dict[str, set[str]] = {}
    for each in models.models:
        here = models.read_as(each.id)
        if here is None:
            continue
        for tie in each.ties:
            there = models.read_as(tie.to)
            if tie.tie == field_models.IS_ONE_OF and tie.set_aside is None and there is not None:
                larger.setdefault(here.id, set()).add(there.id)
    found: set[str] = set()
    following = [model.id]
    while following:
        more = larger.get(following.pop(), set()) - found
        found |= more
        following += more
    return found


# --- an entry, a model or a tie, set aside -------------------------------------------------------


def _is_aside(entry: Mapping[str, Any]) -> bool:
    return shaping_writes.latest_name(entry) == persons_yes.SET_ASIDE


def _set_aside(
    ctx: Context, entry: Mapping[str, Any], why: str, instead: str | int | None
) -> dict[str, Any]:
    by = {} if instead is None else {field_models.REPLACED_BY: instead}
    state = {shaping.STATE: persons_yes.SET_ASIDE, **by, persons_yes.WHY: why}
    return shaping_writes.with_entry(ctx, entry, persons_yes.STATES, state)


def _number(entry: Mapping[str, Any]) -> int:
    number = entry.get(field_models.NUMBER)
    return number if isinstance(number, int) else 0
