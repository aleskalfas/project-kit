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
from the choices that name it; or a product choice, with what it rests on and whether it is at risk;
with who judged a record and when, where it is a judgement, whether it needs a look, and the
person's confirmation that it still holds, or that a verdict does, where they gave one; read-only.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib import acting, confirmation, fingerprint, ids, kinds, looks, support, uses, views
from _lib.acting import Context
from _lib.model import Holdings, Record
from _lib.words import Words
from _lib.writes import Refused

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

#: The fields of each kind a record's view lists, by its kind.
_WORDS = {
    ids.PRINCIPLE_NAMESPACE: kinds.PRINCIPLE,
    ids.FACTOR_NAMESPACE: kinds.FACTOR,
    ids.QUALITY_NAMESPACE: kinds.QUALITY,
    ids.EXPERIENCE_NAMESPACE: kinds.EXPERIENCE,
    ids.PRINCIPLE_USE_NAMESPACE: kinds.PRINCIPLE_USE,
    ids.CHOICE_NAMESPACE: kinds.CHOICE,
}


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product show",
        description="Show a principle, a product, its intended experience, a quality, a "
        "factor, a principle use or a product choice, with its support where it has one. "
        "Read-only.",
    )
    made.add_argument(
        "id",
        help="The id, such as `habits-lab--pri-007`, `habit-app`, `habit-app--experience`, "
        "`habit-app--qu-001`, `habit-app--fa-001`, `habit-app--pu-001` or `habit-app--ch-001`.",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    found = views.seen(ctx.root)
    record_id = str(args.id)
    if found is not None and record_id in found.held.products:
        _product(ctx, found.held, record_id)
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
    else:
        ctx.say(f"{record_id}  {hit.record.data.get('title', '')}")
        _fields(ctx, _WORDS[hit.kind], hit.record, "  ")
        _looked(ctx, found.held, hit.kind, hit.record, "  ")
    ctx.say(f"  file: {hit.record.rel}")


def _judged(ctx: Context, held: Holdings, of: str, record_id: str, record: Record) -> None:
    """A principle or a factor: its words, its support and each study with its verdict."""
    verdicts = support.verdicts(of, record.data, held.research_of(record_id))
    ctx.say(f"{record_id}  {record.data.get('title', '')}")
    beside = views.apart(verdicts)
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
    `alone` rather than within its product's view, which lists them, whether it needs a look."""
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
    """A product: its intended experience, its qualities and its factors with their support."""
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
        ctx.say(f"    {views.listed(ids.FACTOR_NAMESPACE, factor_id, record, held)}")
    principle_uses = held.of_product(product, ids.PRINCIPLE_USE_NAMESPACE)
    ctx.say("  principle uses:" if principle_uses else "  principle uses: none yet")
    for use_id, record in principle_uses.items():
        ctx.say(f"    {views.listed_use(use_id, record, held)}")
    choices = held.of_product(product, ids.CHOICE_NAMESPACE)
    ctx.say("  product choices:" if choices else "  product choices: none yet")
    for choice_id, record in choices.items():
        ctx.say(f"    {views.listed_choice(choice_id, record, held)}")
    for line in views.needing_a_look(looks.of_product(held, product), "  "):
        ctx.say(line)
    ctx.say(f"  folder: {held.products[product]}")


def _use(ctx: Context, held: Holdings, use_id: str, record: Record) -> None:
    """A principle use: its principle, its support, its argument and the product choices that act
    through it, worked out from the choices that name it."""
    found = uses.standing(held, use_id, record)
    ctx.say(f"{use_id}  a principle use of {views.principle_of(found)}")
    said = [f"{found.support}, its principle's, as nothing is tested here yet"]
    ctx.say(f"  support: {'; '.join([*said, *views.against_principle(found)])}")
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
    """A product choice: its words, whether it is at risk, and each principle use, quality and
    factor it rests on."""
    ctx.say(f"{choice_id}  {record.data.get('title', '')}")
    _fields(ctx, kinds.CHOICE, record, "  ")
    _who(ctx, record, "  ")
    for line in views.at_risk(held, record):
        ctx.say(f"  {line}")
    _looked(ctx, held, ids.CHOICE_NAMESPACE, record, "  ")
    ctx.say("  rests on:")
    for named_id in kinds.RESTS.ids(record.data):
        ctx.say(f"    {_rested_on(held, named_id)}")


def _rested_on(held: Holdings, record_id: str) -> str:
    """The line a record a product choice rests on takes: as a list gives it, with its kind."""
    hit = held.find(record_id)
    if hit is None:
        return f"{record_id}  (not held)"
    if hit.kind == ids.PRINCIPLE_USE_NAMESPACE:
        return views.listed_use(record_id, hit.record, held)
    if hit.kind == ids.FACTOR_NAMESPACE:
        return views.listed(ids.FACTOR_NAMESPACE, record_id, hit.record, held)
    return f"{record_id}  {hit.record.data.get('title', '')}"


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
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
