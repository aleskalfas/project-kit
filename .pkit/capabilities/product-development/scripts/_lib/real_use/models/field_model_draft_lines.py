"""How a draft of a product's models is put before the person (product-development DEC-014 points 1
and 5): each model with what it is and whether it is compared, each tie with the passage its sources
quote, and, for a change, what stood there before; and each model or tie set aside, with why, what
takes its place, and all that still names it. A new list is told whole, and a changed one by what
differs. It says nothing of who or when, so the same draft over the same files reads the same each
time, and the yes to it can be held to it."""

from __future__ import annotations

from collections.abc import Sequence

from _lib.common.phrasing import count
from _lib.common.plain_text import one_line
from _lib.real_use.models import field_model_lines, field_models
from _lib.real_use.models.field_model_names import AtPlace, NamedBy
from _lib.real_use.models.field_model_writes import Planned
from _lib.real_use.models.field_models import FieldModels, Model, Tie
from _lib.real_use.places.field_place_lines import DATA, cited_line
from _lib.real_use.takes_after import takes_after_lines

#: What the person's yes says, and what it does not (DEC-012 point 3).
YES_SAYS = (
    "Your yes says that each model is one thing, that each tie follows from its passage, and which "
    "models are compared, never that a source is right."
)


def lines(planned: Planned) -> list[str]:
    """The lines that tell the person all that `planned` would write."""
    before, after = planned.before, planned.after
    stood = before.by_id
    what = "a change to the models" if before.models else "the first models"
    told = [f"A draft of {what} of the field of {planned.product}", f"  {DATA}"]
    for each in after.models:
        if each == stood.get(each.id):
            continue
        if each.id in planned.named_by:
            told += _aside(after, each, planned.named_by[each.id])
        else:
            told += _model(before, after, each, stood.get(each.id))
    if [each.id for each in after.compared] != [each.id for each in before.compared]:
        told.append(f"  {compared(after)}")
    return told


def compared(models: FieldModels) -> str:
    """Which models of `models` are compared, each by its name."""
    named = "; ".join(one_line(each.name) for each in models.compared)
    return f"compared then: {named or 'none, so no page and no count compares any'}"


def _model(before: FieldModels, after: FieldModels, each: Model, stood: Model | None) -> list[str]:
    """The lines of a model: whole where it is new, and else what differs from how it `stood`."""
    head = f"  {each.id}  {one_line(each.name)}"
    if stood is None:
        return [
            f"{head}{', new' if before.models else ''}",
            f"    what it is: {_kind(each)}",
            f"    compared: {_yes(each)}",
            *(line for tie in each.ties for line in _tie(after, each, tie, None)),
        ]
    told = [head if each.name == stood.name else f"{head}, where it read {one_line(stood.name)}"]
    if each.kind != stood.kind:
        told.append(f"    what it is: {_kind(each)}, where it was {_kind(stood)}")
    if each.chosen != stood.chosen:
        told.append(f"    compared: {_yes(each)}, where it was {_yes(stood)}")
    ties = {tie.number: tie for tie in stood.ties}
    for tie in each.ties:
        if tie != ties.get(tie.number):
            told += _tie(after, each, tie, stood)
    return told


def _kind(each: Model) -> str:
    return field_models.KINDS.get(each.kind, each.kind)


def _yes(each: Model) -> str:
    return "yes" if each.chosen else "no"


def _tie(models: FieldModels, each: Model, tie: Tie, stood: Model | None) -> list[str]:
    """The lines of the tie `tie` of `each`, new, or set aside, in a model that `stood` or is
    new."""
    head = f"    {tie.number}. {field_model_lines.tie_said(models, tie)} ({tie.to})"
    passages = [f"         {cited_line(source)}" for source in tie.sources]
    if tie.set_aside is None:
        return [f"{head}{', new' if stood is not None else ''}", *passages]
    instead = tie.set_aside.replaced_by
    by = f", replaced by the tie {instead}" if instead else ", with nothing in its place"
    earlier = [
        str(other.number)
        for other in each.ties
        if other.set_aside is not None and other.set_aside.replaced_by == str(tie.number)
    ]
    still = (
        [f"       still names it: the tie {', '.join(earlier)}, set aside for it"]
        if earlier
        else []
    )
    return [
        f"{head}, set aside{by}, because {one_line(tie.set_aside.why)}",
        *passages,
        "       nothing is shown across it any more",
        *still,
    ]


def _aside(models: FieldModels, each: Model, named_by: NamedBy) -> list[str]:
    """The lines of a model the draft sets aside."""
    assert each.set_aside is not None
    head = f"  {each.id}  {one_line(each.name)}, set aside"
    why = f"because {one_line(each.set_aside.why)}"
    instead = models.read_as(each.id)
    if instead is None:
        told = [
            f"{head}, with nothing in its place, {why}",
            "    what names it then stands with what is of models not compared",
        ]
    else:
        told = [
            f"{head}, replaced by {one_line(instead.name)} ({instead.id}), {why}",
            f"    what names it is then read as of {one_line(instead.name)}",
        ]
    own = [tie for tie in each.ties if tie.set_aside is None]
    if own:
        become = "become that one's" if instead is not None else "join nothing any more"
        said = "; ".join(field_model_lines.tie_said(models, tie) for tie in own)
        told.append(f"    its own ties {become}: {said}")
    return [*told, *_still_named(models, named_by)]


def _still_named(models: FieldModels, named_by: NamedBy) -> list[str]:
    told = [
        *(
            f"{each.place.id}  {one_line(each.place.name)}: {_often(each)}"
            for each in named_by.places
        ),
        *(
            f"{report}: {count(len(codes), 'picture', 'pictures')}, {', '.join(codes)}"
            for report, codes in named_by.pictures.items()
        ),
        *(
            f"the tie {tie.number} of {holder.id}  {one_line(holder.name)}: "
            f"{field_models.SAID_TIES.get(tie.tie, tie.tie)} it"
            for holder, tie in named_by.ties
        ),
        *(f"{each.id}  {one_line(each.name)}, set aside for it" for each in named_by.took_place_of),
        *(
            f"{takes_after_lines.element_said(each)}, which takes after "
            f"{takes_after_lines.thing_said(each)}"
            for each in named_by.links
        ),
    ]
    if not told:
        return ["    nothing else names it"]
    return ["    still named by:", *(f"      {each}" for each in told)]


def _often(each: AtPlace) -> str:
    """How often a field place names a model."""
    many: Sequence[tuple[int, str, str]] = (
        (each.statements, "statement", "statements"),
        (each.marks, "mark", "marks"),
        (each.other_names, "other name", "other names"),
    )
    return ", ".join(count(number, one, more) for number, one, more in many if number)
