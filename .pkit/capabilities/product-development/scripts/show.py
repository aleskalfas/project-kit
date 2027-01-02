#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — show, `pkit product show <id>`: what the id names, as its files
say it (DEC-001 point 5; DEC-002 points 7 to 10): a principle or a factor with its support worked
out from the verdicts in its research file, and each study cited for it with the person's verdict,
who gave it and when, a verdict given on an earlier version shown apart since it counts for nothing;
a product, with its intended experience, its qualities, its factors, its principle uses and its
product choices; the intended experience, with what it answers; a quality; a principle use, with its
argument, its support from its principle's and the product choices that act through it, worked out
from the choices that name it; a product choice, with what it rests on and whether it is at risk; an
exploration, with its task, its purpose, what it follows from and its reports, each waiting or not;
a field place, with its account, its used things and its questions, each statement with how sure it
is, worked out from the place's fact review (DEC-017 point 5), and the passages it rests on, or one
used thing of it (DEC-012 points 1 and 2), with what it is a piece of, what acted on it and whether
the product leaves it out on purpose (DEC-020 points 1 to 3); the list of a field's models, or one
of them, with its ties, all that is known of it, control by control, what is known of other models
and whose it is, and what is missing (DEC-014 points 1 to 4; DEC-021 points 1 and 2); what the
elements of a product take after, each link with what it keeps of the field, an element listing its
own and a used thing those that take after it (DEC-016 point 1), and what is invented, left out on
purpose, or kept by name since a split (DEC-020 point 3); or a research note or a report, with
its findings, and a report's leads and pictures, each it keeps with all that is said of it, whose
word that is, its file, whether opening it waits for the person's word, and whether it is in the
project (DEC-005 points 1 to 3; DEC-010 points 6 and 8); a shaping point, with its question,
options, states and what informs it; a variation, with its states and its whole skeleton, each
shaping point marked shared, replaced or its own; the record of where a product split off from a
variation came from (DEC-006 points 2 to 6); an element, with its former names, its mark and what it
stands for, its purpose, how it works, what it acts on and what acts on it, where it comes from
(DEC-020 point 3), its container and what it contains, what it is a kind of, whose each of its words
and parts is, and its own kinds (DEC-021 point 3), its history, the shaping points and product
choices that name it, and the sketch requests that do, each with its behaviour
notes naming it, found by its number whatever name the id gives, and each sketch and part that shows
it (DEC-007 points 3 and 4), a product showing its element tree, what
acts on what, each kind with what differs, where each element comes from and what it leaves out on
purpose; a sketch request, with what it asks
for, the version it redraws among it, whether it shows how it was, with each real thing, or an
idea (DEC-015 point 1), what it brings of the real things its elements take after (DEC-016 point
2), its states and each start of a sketcher on it (DEC-007 point 5), a product showing its open
ones; or a sketch, with what it serves, its question, its behaviour
notes, those set aside among them, its parts, what its views show and its versions, each reason it
needs a look by the name a request that redraws it answers it by (DEC-007 point 6), a product
listing its own; or a kept view, with its words, what it was drawn from, what shows it, whether a
new sketch may place it and what the person decided of it, an element listing its own, kept and
retired (DEC-008 point 7); or, for a field picture's label, such as `pic-1-2-14`, which picture that
is, by its id, and its report (DEC-010 point 10); with who judged a record and when, where it is a
judgement, whether it needs a look, and the person's confirmation that it still holds, or that a
verdict does, where they gave one; read-only."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from _lib.application import running
from _lib.application.second_look import waiting_descriptions
from _lib.application.status import looks, record_lines
from _lib.common import ids, layout, model
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.common.writes import Refused
from _lib.pictures import labelled_picture, project_picture_lines
from _lib.real_use import field_picture_lines, kept_pictures
from _lib.real_use.models import field_comparison, field_model_lines, field_models
from _lib.real_use.origins import origin_lines, origins
from _lib.real_use.places import (
    field_place_lines,
    field_place_sureness,
    field_places,
    used_thing_ends,
)
from _lib.real_use.takes_after import takes_after_lines, takes_after_look_lines
from _lib.records import confirmation, fingerprint, kinds, support, uses
from _lib.records.acting import Context
from _lib.records.elements import element_lines
from _lib.records.shaping import shaping_lines
from _lib.records.words import Words
from _lib.research import notes
from _lib.sketches import sketch_lines, sketches
from _lib.sketches.brings import sketch_brings_shown
from _lib.sketches.kept_views import kept_view_lines
from _lib.sketches.real_words import real_word_file, real_word_offers, real_word_since
from _lib.sketches.requests import sketch_request_lines
from _lib.sketches.reviews import sketch_picture_lines, sketch_review_lines

#: How a verdict that does not count reads, by how its fingerprint stands.
_NOT_COUNTING = {
    fingerprint.DIFFERS: (
        "given on an earlier version of the {}: counts for nothing until given again, or confirmed"
    ),
    fingerprint.UNKNOWN_FORM: (
        "its fingerprint is of a form this version does not know: counts for nothing"
    ),
    fingerprint.UNREADABLE: "its fingerprint cannot be checked: counts for nothing",
}

#: The fields of each kind `show` lists of a record, by its kind.
_WORDS = {
    ids.PRINCIPLE_NAMESPACE: kinds.PRINCIPLE,
    ids.FACTOR_NAMESPACE: kinds.FACTOR,
    ids.QUALITY_NAMESPACE: kinds.QUALITY,
    ids.EXPERIENCE_NAMESPACE: kinds.EXPERIENCE,
    ids.PRINCIPLE_USE_NAMESPACE: kinds.PRINCIPLE_USE,
    ids.CHOICE_NAMESPACE: kinds.CHOICE,
}


def _element_lines(root: Path, held: Holdings, element_id: str, record: Record) -> list[str]:
    """What is said about the element `record`, what it takes after, then the sketch requests that
    name it, its kept views and the sketches that show it."""
    current = str(record.data["id"])
    product, number = field_places.product_of(record), ids.read_numbered(current)
    keeps = origins.kept(root, held, product)
    asked = takes_after_look_lines.of_product(root, held, product)
    own = number.number if number is not None else 0
    return [
        *element_lines.element_lines(held, element_id, record),
        *origin_lines.of_element(held, keeps, record),
        *takes_after_lines.of_element(keeps.links, own, asked),
        *sketch_request_lines.naming_lines(held, current),
        *kept_view_lines.of_element(held, current, "  "),
        *sketch_lines.showing_lines(held, current, "  "),
    ]


#: How each kind of a product's shaping and a kept view show, by their kind (DEC-006 points 2 to 6;
#: DEC-008 point 3).
_LINES = {
    ids.SHAPING_POINT_NAMESPACE: shaping_lines.point_lines,
    ids.VARIATION_NAMESPACE: shaping_lines.variation_lines,
    ids.SPLIT_FROM_NAMESPACE: shaping_lines.split_from_lines,
    ids.VIEW_NAMESPACE: kept_view_lines.view_lines,
}

#: How a sketch request and a sketch show, by their kind (DEC-007 points 5 and 6), each with what
#: its product keeps of its field, which names the real things it shows (DEC-015 point 1).
_WITH_THE_FIELD = {
    ids.SKETCH_REQUEST_NAMESPACE: sketch_request_lines.request_lines,
    ids.SKETCH_NAMESPACE: sketch_lines.sketch_lines,
}


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product show",
        description="Show a principle, a product, its intended experience, a quality, a "
        "factor, a principle use, a product choice, an exploration, a field place or a used thing "
        "of it, the models of a field or one of them, what a product's elements take after, a "
        "research note, a report, a shaping point, "
        "a variation, where a product was split from, an element, a sketch request, a sketch or a "
        "kept view, with its support where it has one, or which field picture a label names. "
        "Read-only.",
    )
    made.add_argument(
        "id",
        help="The id, such as `habits-lab--pri-007`, `habit-app`, `habit-app--experience`, "
        "`habit-app--qu-001`, `habit-app--fa-001`, `habit-app--pu-001`, `habit-app--ch-001`, "
        "`habit-app--rn-001`, `bike-repair--ex-002-battery-failures` or "
        "`bike-repair--ex-002-battery-failures--01-roadside-repairs`, "
        "`cafe--fp-001-baristas-side`, `cafe--fp-001-baristas-side--ut-003`, "
        "`cafe--field-models`, `cafe--mo-002-faema-e61`, `cafe--takes-after`, "
        "`bike-repair--sp-004-how-fast-we-arrive`, `bike-repair--va-002-cargo-bike-mechanic`, "
        "`bike-repair--el-004-spares-drawer`, an element's id read by its number, "
        "`bike-repair--rq-001-booking-screen`, `bike-repair--sk-001-booking-screen`, or "
        "`bike-repair--el-004-repair-van--vw-001-a-by-day`; or a field picture's label, such as "
        "`pic-1-2-14`.",
    )
    made.add_argument(
        "--task",
        action="store_true",
        help="For an exploration, print only what a researcher is given: its id and its "
        "task, never its purpose. Refused for any other id (DEC-005 point 4).",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    found = record_lines.seen(ctx.root)
    record_id = str(args.id)
    if args.task:
        _task(ctx, found, record_id)
        return
    if found is not None and record_id in found.held.products:
        _product(ctx, found.held, record_id)
        return
    if found is not None and record_id in found.held.notes:
        _note(ctx, found.held, found.held.notes[record_id])
        return
    used = ids.read_used_thing(record_id)
    if found is not None and used is not None:
        _used_thing(ctx, found, used)
        return
    field_model = ids.read_model(record_id)
    if found is not None and field_model is not None:
        _model(ctx, found, field_model.product, record_id)
        return
    label = ids.read_label(record_id)
    if found is not None and label is not None:
        for line in labelled_picture.lines(found.held, label):
            ctx.say(line)
        return
    hit = found.held.find(record_id) if found is not None else None
    if found is None or hit is None:
        where = f"`{found.where.path}/`" if found is not None else "the location"
        named = ids.named(record_id)
        what = named.kind if named is not None else "record or product"
        raise Refused(f"{where} holds no {what} `{record_id}`")
    if hit.kind in (ids.PRINCIPLE_NAMESPACE, ids.FACTOR_NAMESPACE):
        _judged(ctx, found.held, hit.kind, record_id, hit.record)
    elif hit.kind == ids.EXPERIENCE_NAMESPACE:
        _experience(ctx, found.held, hit.record)
    elif hit.kind == ids.PRINCIPLE_USE_NAMESPACE:
        _use(ctx, found.held, record_id, hit.record)
    elif hit.kind == ids.CHOICE_NAMESPACE:
        _choice(ctx, found.held, record_id, hit.record)
    elif hit.kind == ids.EXPLORATION_NAMESPACE:
        _exploration(ctx, found.held, record_id, hit.record)
    elif hit.kind == ids.FIELD_PLACE_NAMESPACE:
        place = field_places.read(ctx.root, found.held, hit.record)
        product = field_places.product_of(hit.record)
        sureness = field_place_sureness.of_product(ctx.root, found.held, product)
        for line in field_place_lines.place_lines(place, sureness):
            ctx.say(line)
    elif hit.kind == ids.FIELD_MODELS_NAMESPACE:
        _models(ctx, found.held, record_id)
    elif hit.kind == ids.ELEMENT_NAMESPACE:
        for line in _element_lines(ctx.root, found.held, record_id, hit.record):
            ctx.say(line)
    elif hit.kind == ids.TAKES_AFTER_NAMESPACE:
        product = field_places.product_of(hit.record)
        keeps = origins.kept(ctx.root, found.held, product)
        asked = takes_after_look_lines.of_product(ctx.root, found.held, product)
        for line in takes_after_lines.of_file(record_id, keeps.links, asked):
            ctx.say(line)
        for line in origin_lines.of_file(keeps):
            ctx.say(line)
    elif hit.kind in _WITH_THE_FIELD:
        read_by = field_places.around(ctx.root, found.held, field_places.product_of(hit.record))
        for line in _WITH_THE_FIELD[hit.kind](found.held, record_id, hit.record, read_by):
            ctx.say(line)
        request = _request_of(found.held, hit.kind, hit.record)
        if request is not None:
            _reviewed(ctx, found.held, request)
            for line in sketch_brings_shown.request_lines(found.held, request):
                ctx.say(line)
            _since(ctx, found.held, request)
    elif hit.kind in _LINES:
        for line in _LINES[hit.kind](found.held, record_id, hit.record):
            ctx.say(line)
    else:
        ctx.say(f"{record_id}  {hit.record.data.get('title', '')}")
        _fields(ctx, _WORDS[hit.kind], hit.record, "  ")
        _looked(ctx, found.held, hit.kind, hit.record, "  ")
    ctx.say(f"  file: {hit.record.rel}")


def _request_of(held: Holdings, kind: str, record: Record) -> Record | None:
    """The sketch request `record`, or the one the latest version of the sketch `record` was drawn
    for."""
    if kind == ids.SKETCH_NAMESPACE:
        return sketches.request_of(held, sketches.latest(record.data))
    return record


def _since(ctx: Context, held: Holdings, request: Record) -> None:
    """What the research model says since of each real thing the sketch request `request` brought
    words of (DEC-020 point 5)."""
    if not (kept := real_word_file.of_request(held, request.data)):
        return
    research = real_word_offers.of_product(ctx.root, held, field_places.product_of(request))
    for number, since in real_word_since.of_request(research, held, request.data).items():
        ctx.say(f"  research says otherwise since of {kept[number].name}: {since.said}")


def _reviewed(ctx: Context, held: Holdings, request: Record) -> None:
    """What the fact review found of the sketch request `request`, and of the pictures drawn for it
    (DEC-015 points 6 and 7)."""
    product = field_places.product_of(request)
    for lines in (sketch_review_lines.request_lines, sketch_picture_lines.request_lines):
        for line in lines(ctx.root, held, product, request.data):
            ctx.say(line)


def _judged(ctx: Context, held: Holdings, of: str, record_id: str, record: Record) -> None:
    """A principle or a factor: its words, its support and each study with its verdict."""
    verdicts = support.verdicts(of, record.data, held.research_of(record_id))
    ctx.say(f"{record_id}  {record.data.get('title', '')}")
    beside = record_lines.apart(verdicts)
    ctx.say(f"  support: {support.support(verdicts)}{'; ' if beside else ''}{'; '.join(beside)}")
    _fields(ctx, _WORDS[of], record, "  ")
    _who(ctx, record, "  ")
    ctx.say("  studies:" if verdicts else "  studies: none yet")
    for each in verdicts:
        ctx.say(f"    {each.study}  {each.verdict}  ({each.by}, {each.on})")
        if not each.current:
            ctx.say(f"      {_NOT_COUNTING.get(each.standing, 'counts for nothing').format(of)}")
        elif each.confirmed is not None:
            ctx.say(f"      still holds, {each.confirmed.said()}")


def _experience(
    ctx: Context, held: Holdings, record: Record, indent: str = "", *, alone: bool = True
) -> None:
    """An intended experience: its words, and each factor and principle it answers; and, shown
    `alone` rather than within its product, which lists them, whether it needs a look."""
    ctx.say(f"{indent}{record.data.get('id', '')}  the intended experience")
    _fields(ctx, kinds.EXPERIENCE, record, f"{indent}  ")
    _who(ctx, record, f"{indent}  ")
    if alone:
        _looked(ctx, held, ids.EXPERIENCE_NAMESPACE, record, f"{indent}  ")
    answers = kinds.ANSWERS.ids(record.data)
    ctx.say(f"{indent}  answers:" if answers else f"{indent}  answers: none yet")
    for answer_id in answers:
        hit = held.find(answer_id)
        title = hit.record.data.get("title", "") if hit is not None else "(not held)"
        ctx.say(f"{indent}    {answer_id}  {title}")


def _product(ctx: Context, held: Holdings, product: str) -> None:
    """A product: its intended experience, its qualities, its factors with their support, and the
    rest it holds, its field places, its element tree, its open sketch requests, its sketches and
    its shaping among them."""
    ctx.say(f"{product}  a product")
    experience = held.of_kind(ids.EXPERIENCE_NAMESPACE).get(ids.experience_id(product))
    if experience is None:
        ctx.say(f"  no intended experience yet: `pkit product state-experience {product}`")
    else:
        _experience(ctx, held, experience, "  ", alone=False)
    qualities = held.of_product(product, ids.QUALITY_NAMESPACE)
    ctx.say("  qualities:" if qualities else "  qualities: none yet")
    for quality_id, record in qualities.items():
        ctx.say(f"    {quality_id}  {record.data.get('title', '')}")
    factors = held.of_product(product, ids.FACTOR_NAMESPACE)
    ctx.say("  factors:" if factors else "  factors: none yet")
    for factor_id, record in factors.items():
        ctx.say(f"    {record_lines.listed(ids.FACTOR_NAMESPACE, factor_id, record, held)}")
    principle_uses = held.of_product(product, ids.PRINCIPLE_USE_NAMESPACE)
    ctx.say("  principle uses:" if principle_uses else "  principle uses: none yet")
    for use_id, record in principle_uses.items():
        ctx.say(f"    {record_lines.listed_use(use_id, record, held)}")
    choices = held.of_product(product, ids.CHOICE_NAMESPACE)
    ctx.say("  product choices:" if choices else "  product choices: none yet")
    for choice_id, record in choices.items():
        ctx.say(f"    {record_lines.listed_choice(choice_id, record, held)}")
    explorations = held.of_product(product, ids.EXPLORATION_NAMESPACE)
    ctx.say("  explorations:" if explorations else "  explorations: none yet")
    for exploration_id, record in explorations.items():
        ctx.say(f"    {record_lines.listed_exploration(exploration_id, record, held)}")
    for line in field_place_lines.product_lines(
        field_places.of_product(ctx.root, held, product), "  "
    ):
        ctx.say(line)
    models = field_models.of_product(ctx.root, held, product)
    for line in field_model_lines.product_lines(models, "  "):
        ctx.say(line)
    for line in element_lines.product_lines(held, product, "  "):
        ctx.say(line)
    keeps = origins.kept(ctx.root, held, product)
    for line in origin_lines.of_product(held, product, keeps, "  "):
        ctx.say(line)
    for line in sketch_request_lines.open_lines(held, product, "  "):
        ctx.say(line)
    for line in sketch_lines.product_lines(held, product, "  "):
        ctx.say(line)
    for line in shaping_lines.product_lines(held, product, "  "):
        ctx.say(line)
    for line in record_lines.needing_a_look(looks.of_product(ctx.root, held, product), "  "):
        ctx.say(line)
    ctx.say(f"  folder: {held.products[product]}")


def _use(ctx: Context, held: Holdings, use_id: str, record: Record) -> None:
    """A principle use: its principle, its support, its argument and the product choices that act
    through it, worked out from the choices that name it."""
    found = uses.standing(held, use_id, record)
    ctx.say(f"{use_id}  a principle use of {record_lines.principle_of(found)}")
    said = [f"{found.support}, its principle's, as nothing is tested here yet"]
    ctx.say(f"  support: {'; '.join([*said, *record_lines.against_principle(found)])}")
    _fields(ctx, kinds.PRINCIPLE_USE, record, "  ")
    _who(ctx, record, "  ")
    _looked(ctx, held, ids.PRINCIPLE_USE_NAMESPACE, record, "  ")
    ctx.say(
        "  product choices acting through it:"
        if found.choices
        else "  product choices acting through it: none yet"
    )
    for choice_id, choice in found.choices.items():
        ctx.say(f"    {choice_id}  {choice.data.get('title', '')}")


def _choice(ctx: Context, held: Holdings, choice_id: str, record: Record) -> None:
    """A product choice: its words, whether it is at risk, each principle use, quality and factor
    it rests on, and the elements it concerns."""
    ctx.say(f"{choice_id}  {record.data.get('title', '')}")
    _fields(ctx, kinds.CHOICE, record, "  ")
    _who(ctx, record, "  ")
    for line in record_lines.at_risk(held, record):
        ctx.say(f"  {line}")
    _looked(ctx, held, ids.CHOICE_NAMESPACE, record, "  ")
    ctx.say("  rests on:")
    for named_id in kinds.RESTS.ids(record.data):
        ctx.say(f"    {_rested_on(held, named_id)}")
    for line in element_lines.concerned(held, record.data, "  "):
        ctx.say(line)


def _rested_on(held: Holdings, record_id: str) -> str:
    """The line a record a product choice rests on takes: as a list gives it, with its kind."""
    hit = held.find(record_id)
    if hit is None:
        return f"{record_id}  (not held)"
    if hit.kind == ids.PRINCIPLE_USE_NAMESPACE:
        return record_lines.listed_use(record_id, hit.record, held)
    if hit.kind == ids.FACTOR_NAMESPACE:
        return record_lines.listed(ids.FACTOR_NAMESPACE, record_id, hit.record, held)
    return f"{record_id}  {hit.record.data.get('title', '')}"


def _task(ctx: Context, found: record_lines.Seen | None, exploration_id: str) -> None:
    """What a researcher is given of the exploration `exploration_id`: its id and its task,
    and nothing else of the product, its purpose least of all (DEC-005 point 4). Raises Refused
    for an id that names no exploration the location holds."""
    hit = found.held.find(exploration_id) if found is not None else None
    if hit is None or hit.kind != ids.EXPLORATION_NAMESPACE:
        where = f"`{found.where.path}/`" if found is not None else "the location"
        raise Refused(f"{where} holds no exploration `{exploration_id}`")
    task = as_mapping(hit.record.data.get("task"))
    ctx.say(f"exploration: {exploration_id}")
    for key in kinds.TASK:
        value = as_text(task.get(key))
        if value:
            ctx.say(f"{key}: {value}")


def _exploration(ctx: Context, held: Holdings, exploration_id: str, record: Record) -> None:
    """An exploration: its task, its purpose, what it follows from, who wrote it and when,
    and each report answering it, waiting or not."""
    ctx.say(f"{exploration_id}  an exploration")
    task = as_mapping(record.data.get("task"))
    ctx.say("  task, which researchers are given:")
    for key in kinds.TASK:
        value = as_text(task.get(key))
        if value:
            label = kinds.EXPLORATION.fields[key].label
            ctx.say(f"    {label}: {kinds.DEPTHS.get(value, value) if key == 'depth' else value}")
    purpose = as_text(record.data.get("purpose")) or ""
    ctx.say(f"  purpose, for you and the guide alone: {_indented(purpose, '  ')}")
    follows = as_mapping(record.data.get("follows"))
    if follows:
        report = ids.referred(follows.get("report"), ids.NOTE_NAMESPACE)
        ctx.say(f"  follows: lead {follows.get('lead')} of the report {report}")
    by, on = record.data.get(fingerprint.BY), record.data.get(fingerprint.ON)
    ctx.say(f"  written on the word of: {by}, {on}")
    reports = notes.reports_of(held, exploration_id)
    ctx.say("  reports:" if reports else "  reports: none yet")
    for report_id, report in reports.items():
        ctx.say(f"    {report_id}  {_standing(held, report)}: {report.data.get('question', '')}")
    ctx.say(f"  copy: {layout.copy_path(record.rel)}")


def _used_thing(ctx: Context, found: record_lines.Seen, used: ids.UsedThing) -> None:
    """The used thing `used` of a field place, with its place, what it is a piece of and what acted
    on it, how much of it is known of each compared model, and the elements that take after it.
    Raises Refused where the location holds no such thing."""
    places = field_places.of_product(ctx.root, found.held, used.product)
    place = next((each for each in places if each.id == used.place), None)
    sureness = field_place_sureness.of_product(ctx.root, found.held, used.product)
    lines = field_place_lines.thing_lines(place, used.number, sureness) if place is not None else []
    used_id = ids.used_thing_id(used.place, used.number)
    if place is None or not lines:
        raise Refused(f"`{found.where.path}/` holds no used thing `{used_id}`")
    comparison = field_comparison.of_product(ctx.root, found.held, used.product)
    keeps = origins.kept(ctx.root, found.held, used.product)
    lines += used_thing_ends.lines(places, sureness, used_id, "  ")
    lines += field_model_lines.control_lines(comparison, used_id, "  ")
    lines += takes_after_lines.of_used_thing(keeps.links, used_id, "  ")
    lines += origin_lines.of_used_thing(keeps, used_id, "  ")
    for line in lines:
        ctx.say(line)
    ctx.say(f"  file: {place.rel}")


def _models(ctx: Context, held: Holdings, list_id: str) -> None:
    """The list of field models `list_id`, each with its ties."""
    named = ids.named(list_id)
    product = named.product if named is not None and named.product else ""
    ctx.say(f"{list_id}  a list of field models")
    for line in field_model_lines.product_lines(
        field_models.of_product(ctx.root, held, product), "  "
    ):
        ctx.say(line)


def _model(ctx: Context, found: record_lines.Seen, product: str, model_id: str) -> None:
    """The model `model_id` of the list `product` keeps, with what is known of it. Raises Refused
    where the location holds no such model."""
    comparison = field_comparison.of_product(ctx.root, found.held, product)
    each = comparison.models.by_id.get(model_id)
    if each is None:
        raise Refused(f"`{found.where.path}/` holds no model `{model_id}`")
    for line in field_model_lines.model_lines(each, comparison):
        ctx.say(line)
    ctx.say(f"  file: {comparison.models.rel}")


def _note(ctx: Context, held: Holdings, note: Record) -> None:
    """A research note or a report: what it serves, its question, who wrote it and when, its
    findings, a report's leads and pictures, and whether it waits."""
    served = model.served_by(note)
    report = served is not None and served[0] == ids.EXPLORATION_NAMESPACE
    on = f" on the {ids.spoken(served[0])} {served[1]}" if served is not None else ""
    what = "a report" if report else "a research note"
    ctx.say(f"{note.data.get('id', '')}  {what}{on}, {_standing(held, note)}")
    ctx.say(f"  question: {_indented(as_text(note.data.get('question')) or '', '  ')}")
    ctx.say(f"  saved by: {note.data.get('researcher', '')}, {note.data.get('on', '')}")
    ctx.say(f"  findings: {_indented(as_text(note.data.get('findings')) or '', '  ')}")
    leads = as_list(note.data.get("leads"))
    if leads:
        ctx.say("  leads:")
    for lead in leads:
        entry = as_mapping(lead)
        ctx.say(
            f"    {entry.get('number', '')}. {entry.get('question', '')} {entry.get('why', '')}"
        )
    kept: Sequence[kept_pictures.Kept] = ()
    untold: str | None = None
    try:
        kept = waiting_descriptions.shown(ctx.root, held, str(note.data.get("id", "")))
    except Refused as exc:
        untold = str(exc)
    for line in field_picture_lines.of_report(note.data, kept, untold):
        ctx.say(f"  {line}")
    for line in project_picture_lines.of_report(held, str(note.data.get("id", ""))):
        ctx.say(f"  {line}")
    if report:
        ctx.say(f"  copy: {layout.copy_path(note.rel)}")
    ctx.say(f"  file: {note.rel}")


def _standing(held: Holdings, note: Record) -> str:
    """Whether the note `note` waits on the person."""
    return "waits on you" if notes.waits(held, note) else "waits no longer"


def _fields(ctx: Context, words: Words, record: Record, indent: str) -> None:
    """Each field of `record` but its title, as `words` names it."""
    for name, each in words.fields.items():
        if name != "title" and record.data.get(name):
            ctx.say(f"{indent}{each.label}: {_indented(str(record.data[name]), indent)}")


def _who(ctx: Context, record: Record, indent: str) -> None:
    """Who judged `record` as it now reads, and the day, where its file keeps them."""
    by, on = record.data.get(fingerprint.BY), record.data.get(fingerprint.ON)
    if by:
        ctx.say(f"{indent}judged by: {by}, {on}")


def _looked(ctx: Context, held: Holdings, kind: str, record: Record, indent: str) -> None:
    """Whether `record`, of the kind `kind`, needs a look, with why, and the person's confirmation
    that it still holds, where its file keeps one."""
    for look in looks.of(held, kind, record.data):
        ctx.say(f"{indent}needs a look: {look.said()}")
    confirmed = confirmation.of(record.data)
    if confirmed is not None:
        ctx.say(f"{indent}still holds, {confirmed.said()}")


def _indented(text: str, indent: str) -> str:
    """`text` with each line after its first indented under the field it belongs to."""
    return text.strip().replace("\n", f"\n{indent}  ")


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
