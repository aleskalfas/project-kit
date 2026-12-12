#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — show, `pkit product show <id>`: what the id names, as its files
say it (DEC-001 point 5; DEC-002 points 7, 8 and 10): a principle or a factor with its support
worked out from the verdicts in its research file, and each study cited for it with the person's
verdict, who gave it and when, a verdict given on an earlier version shown apart since it counts for
nothing; a product, with its intended experience, its qualities and its factors; the intended
experience, with what it answers; or a quality; with who judged a factor or the experience and when;
read-only."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib import acting, fingerprint, ids, kinds, recording, support, views
from _lib.acting import Context
from _lib.model import Holdings, Record
from _lib.words import Words
from _lib.writes import Refused

#: How a verdict that does not count reads, by how its fingerprint stands.
_NOT_COUNTING = {
    fingerprint.DIFFERS: (
        "given on an earlier version of the {}: counts for nothing until given again"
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
}


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product show",
        description="Show a principle, a product, its intended experience, a quality or a "
        "factor, with its support where it has one. Read-only.",
    )
    made.add_argument(
        "id",
        help="The id, such as `habits-lab--pri-007`, `habit-app`, `habit-app--experience`, "
        "`habit-app--qu-001` or `habit-app--fa-001`.",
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
    else:
        ctx.say(f"{record_id}  {hit.record.data.get('title', '')}")
        _fields(ctx, _WORDS[hit.kind], hit.record, "  ")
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


def _experience(ctx: Context, held: Holdings, record: Record, indent: str = "") -> None:
    """An intended experience: its words, and each factor and principle it answers."""
    ctx.say(f"{indent}{record.data.get('id', '')}  the intended experience")
    _fields(ctx, kinds.EXPERIENCE, record, f"{indent}  ")
    _who(ctx, record, f"{indent}  ")
    answers = recording.answers(dict(record.data))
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
        _experience(ctx, held, experience, "  ")
    qualities = held.of_product(product, ids.QUALITY_NAMESPACE)
    ctx.say("  qualities:" if qualities else "  qualities: none yet")
    for quality_id, record in qualities.items():
        ctx.say(f"    {quality_id}  {record.data.get('title', '')}")
    factors = held.of_product(product, ids.FACTOR_NAMESPACE)
    ctx.say("  factors:" if factors else "  factors: none yet")
    for factor_id, record in factors.items():
        ctx.say(f"    {views.listed(ids.FACTOR_NAMESPACE, factor_id, record, held)}")
    ctx.say(f"  folder: {held.products[product]}")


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


def _indented(text: str, indent: str) -> str:
    """`text` with each line after its first indented under the field it belongs to."""
    return text.strip().replace("\n", f"\n{indent}  ")


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
