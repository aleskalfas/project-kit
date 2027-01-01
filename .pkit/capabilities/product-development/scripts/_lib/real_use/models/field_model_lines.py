"""How `show` and `status` tell of the models of a product's field (product-development DEC-014;
DEC-002 point 11): the list, each model with its kind and its ties; one model with the passages its
ties rest on, all that is known of it, control by control, and what is still missing; how much is
known of a control in each compared model; each statement with how sure it is, and what was left out
of a part beside it (DEC-017 point 5); and, for the status, what waits for the person to say
which model it is of. What is said of another model is always told with whose it is, and with what
nobody knows of it (DEC-021 points 1 and 2). A product with no models has no line here."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from _lib.common.levels import Stands
from _lib.common.phrasing import count
from _lib.common.plain_text import one_line
from _lib.real_use.models import field_level_words, field_models, tie_lines
from _lib.real_use.models.field_comparison import Comparison, Control, Missing, ThingCompared
from _lib.real_use.models.field_models import FieldModels, Model, Tie
from _lib.real_use.models.thing_at_level import PARTS, PartAt
from _lib.real_use.places import field_place_lines, field_places
from _lib.real_use.places.field_place_lines import aside, called, cited_line, given
from _lib.real_use.places.field_place_review_lines import Beside
from _lib.real_use.places.field_places import FieldPlace, Shown, Statement


def product_lines(models: FieldModels, indent: str) -> list[str]:
    """The lines `show` gives the models of a product, each with its ties; none where it has
    none."""
    if not models.models:
        return []
    lines = [f"{indent}models of its field:"]
    for each in models.models:
        lines.append(f"{indent}  {listed(each)}")
        lines += [
            f"{indent}    {tie_said(models, tie)}{tie_lines.beside(tie)}"
            for tie in each.ties
            if tie.set_aside is None
        ]
    return lines


def listed(each: Model) -> str:
    """The line a model takes in a list: its id, its name, what it is, and whether it is compared,
    or that it is set aside."""
    head = f"{each.id}  {one_line(each.name)}"
    if each.set_aside is not None:
        return f"{head}  ({aside(each.set_aside).removeprefix(', ')})"
    kind = field_models.KINDS.get(each.kind, each.kind)
    return f"{head}  ({kind}; {'compared' if each.chosen else 'not compared'})"


def model_lines(each: Model, comparison: Comparison) -> list[str]:
    """The lines `show` gives the model `each` of a product whose controls are compared in
    `comparison`."""
    lines = [
        f"{each.id}  a model of the field{aside(each.set_aside)}",
        f"  name: {one_line(each.name)}",
        f"  what it is: {field_models.KINDS.get(each.kind, each.kind)}",
    ]
    if each.ties:
        lines += ["  its ties:", f"    {field_place_lines.DATA}"]
        lines += [line for tie in each.ties for line in _tie_whole(comparison.models, each, tie)]
    lines += _known(each, comparison)
    return [*lines, *given(each.given, "  ")]


def control_lines(comparison: Comparison, thing_id: str, indent: str) -> list[str]:
    """The lines that say how much of the control `thing_id` is known of each compared model, and
    what its explanation no longer rests on; none for a thing of no pieces that is a piece of
    another, or where no model is compared."""
    control = next((each for each in comparison.controls if each.whole.thing.id == thing_id), None)
    if control is None:
        return []
    lines = [
        f"{indent}written anew since its pieces' work together was explained: "
        f"{', '.join(field_places.SAID[key] for key in each.parts)}, of {called(each.of)}"
        for each in control.written_since
    ]
    if comparison.models.compared:
        lines.append(f"{indent}known of each compared model:")
    for each in comparison.models.compared:
        lines.append(f"{indent}  {one_line(each.name)}: {control.counted(each.id)}")
        lines += _missing(control, each, f"{indent}    ")
    return lines


def status_lines(
    comparison: Comparison,
    places: Sequence[FieldPlace],
    unasked_pictures: Mapping[str, Sequence[str]],
    indent: str,
) -> list[str]:
    """The lines `status` gives the models of a product: how many there are, with their ties, how
    much is known of each compared one, and the statements, the marks and the field pictures nobody
    was asked about. None where the product has no model in use."""
    models = comparison.models
    if not models.in_use:
        return []
    ties = sum(tie.set_aside is None for each in models.in_use for tie in each.ties)
    many = count(len(models.in_use), "model", "models")
    lines = [
        f"{indent}{many} of its field, {len(models.compared)} compared, with "
        f"{count(ties, 'tie', 'ties')}"
    ]
    if waiting := tie_lines.waiting(models):
        lines.append(f"{indent}  {waiting}")
    lines += [
        f"{indent}  known of {one_line(each.name)}, over all used things: "
        f"{comparison.counted(each.id)}"
        for each in models.compared
    ]
    for place in places:
        statements, marks = place.unasked
        if place.set_aside is None and (statements or marks):
            waits = [
                *([count(statements, "statement", "statements")] if statements else []),
                *([count(marks, "mark", "marks")] if marks else []),
            ]
            lines.append(f"{indent}  {_UNASKED}, of {' and '.join(waits)} at {place.id}")
    return [
        *lines,
        *(
            f"{indent}  {_UNASKED}, of the pictures {report_id} keeps: {', '.join(codes)}"
            for report_id, codes in unasked_pictures.items()
        ),
    ]


#: What waits for the person to say which model it is of.
_UNASKED = "nobody was asked which model"


def tie_said(models: FieldModels, tie: Tie) -> str:
    """How prose says the tie `tie` of a model of `models`."""
    said = field_models.SAID_TIES.get(tie.tie, tie.tie)
    return f"{said} {called(models.mention(tie.to))}"


def _tie_whole(models: FieldModels, each: Model, tie: Tie) -> list[str]:
    return [
        f"    {tie.number}. {tie_said(models, tie)} ({tie.to}){_tie_aside(tie)}",
        *(f"         {cited_line(source)}" for source in tie.sources),
        *tie_lines.whole(models, each, tie, "       "),
        *given(tie.given, "       "),
    ]


def _tie_aside(tie: Tie) -> str:
    """That the tie is set aside, for which other of its model's, by its number."""
    said = aside(tie.set_aside)
    return said.replace(", replaced by ", ", replaced by the tie ", 1)


def _known(each: Model, comparison: Comparison) -> list[str]:
    """All that is known of the model `each`, control by control, where it is compared."""
    if each.set_aside is not None:
        return []
    if not each.chosen:
        return ["  not compared: what is known is counted for the compared models alone"]
    lines = ["  known of it, each with its passages under `pkit product show <used thing>`:"]
    for control in comparison.controls:
        whole = control.whole
        lines.append(f"    {_named(whole)}: {control.counted(each.id)}")
        lines += _thing(whole, each, "      ")
        for piece in control.pieces:
            if piece.found is None or piece.gone is not None:
                continue
            if piece.found.thing.pieces:
                lines.append(
                    f"      its piece {_named(piece.found)}: told by itself, as it has pieces"
                )
                continue
            said = _thing(piece.found, each, "        ")
            lines += [f"      its piece {_named(piece.found)}:", *said] if said else []
        lines += _missing(control, each, "      ")
    return lines if comparison.controls else ["  known of it: nothing, since no used thing is kept"]


def _named(compared: ThingCompared) -> str:
    return f"{compared.thing.id} {one_line(compared.thing.name)}"


def _thing(compared: ThingCompared, each: Model, indent: str) -> list[str]:
    """What is said of the model `each` at a used thing, part by part, then its pictures."""
    lines: list[str] = []
    beside = field_place_lines.beside_of(compared.place, compared.thing.kept, compared.sureness)
    for part in compared.parts_at(each.id, PARTS):
        said = _said(part, f"{indent}  ", beside)
        lines += [f"{indent}{field_places.SAID[part.key]}:", *said] if said else []
    if shown := compared.pictures.at[each.id].stands:
        lines.append(f"{indent}{field_places.SAID[field_places.FIELD_PICTURES]}:")
        lines += [f"{indent}  {one.what.picture}{_whose(one)}" for one in shown]
    return lines


def _said(part: PartAt, indent: str, beside: Beside) -> list[str]:
    """What the part says of the model, and what was left out of it; none where it says nothing."""
    said = [
        line
        for one in part.said.stands
        for line in _statement(one.what, _whose(one), part.key, indent, beside)
    ]
    return [*said, *beside.left_out(part.key, indent)] if said else []


def _statement(
    statement: Statement, whose: str, part: str, indent: str, beside: Beside
) -> list[str]:
    only = f"  (holds for: {one_line(statement.holds_for)})" if statement.holds_for else ""
    return [
        f"{indent}- {one_line(statement.words)}{only}{whose}{beside.told(statement.at)}",
        *beside.why(part, statement, f"{indent}    "),
    ]


def _whose(stands: Stands[Statement] | Stands[Shown]) -> str:
    """Whose it is that stands, after two spaces and in brackets; empty for the model's own."""
    limited = isinstance(stands.what, Statement) and stands.what.holds_for is not None
    said = field_level_words.whose(stands, lambda each: one_line(each.name), limited=limited)
    return f"  ({said})" if said else ""


def _missing(control: Control, each: Model, indent: str) -> list[str]:
    """What is still missing of the model `each`, a line for each piece, then one for the control
    itself."""
    by_piece: dict[str, list[str]] = {}
    for one in control.missing(each.id):
        whose = f"{called(one.piece)}: " if one.piece is not None else ""
        by_piece.setdefault(whose, []).append(_missed(one))
    if not by_piece:
        return []
    lines = [f"{indent}  {whose}{'; '.join(said)}" for whose, said in by_piece.items()]
    return [f"{indent}still missing:", *lines]


def _missed(missing: Missing) -> str:
    if missing.part is None:
        return f"the whole piece ({missing.why})"
    related = ", known only of related models" if missing.through else ""
    return f"{field_places.SAID[missing.part]} ({missing.why}{related})"
