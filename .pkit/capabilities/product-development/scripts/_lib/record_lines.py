"""What the read-only commands share, `show` and `status`: the location as the check reads it, its
files read once, a principle's or a factor's verdicts put in words, the line each record takes in a
list, a principle use's, a product choice's and an exploration's among them, a product
choice's risk, the lines that list the research notes waiting on the person beside what they serve
and the reports waiting under their exploration, and the lines that list what needs a look, each
worked out from the files and never stored (DEC-002 point 10). They read the location as it stands,
recorded or the default, and record nothing."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from _lib import config, ids, kinds, listing, looks, model, notes, risk, support, uses
from _lib import location as locations
from _lib.reading import as_mapping
from _lib.writes import Refused


@dataclass(frozen=True)
class Seen:
    """The location read, and what it holds."""

    where: locations.Location
    held: model.Holdings


def seen(root: Path) -> Seen | None:
    """The location's files, or None where nothing is recorded and the default is no folder. Raises
    Refused where the configuration or the files cannot be read."""
    try:
        where = locations.for_reading(root)
    except config.ConfigRefused as exc:
        raise Refused(str(exc)) from exc
    if where is None:
        return None
    try:
        return Seen(where, model.read(root, where.path))
    except listing.ListingFailed as exc:
        raise Refused(f"the files of `{where.path}` cannot be listed: {exc}") from exc


def product_asked(held: model.Holdings, asked: str | None) -> str:
    """The product to show: the one `asked` for, or the only one `held`. Raises Refused where the
    location holds no such product, or several and none was asked for."""
    products = sorted(held.products)
    named = ", ".join(f"`{each}`" for each in products)
    if asked is not None:
        if asked not in held.products:
            raise Refused(f"`{held.location}/` holds no product `{asked}`; it holds {named}")
        return asked
    if len(products) > 1:
        raise Refused(f"name the product to show: `{held.location}/` holds {named}")
    return products[0]


def apart(found: Sequence[support.Verdict]) -> list[str]:
    """What `show` and `status` put beside a principle's or a factor's support: the studies found to
    go against it, and the verdicts taken against an earlier version of it."""
    said: list[str] = []
    against = support.against(found)
    if against:
        said.append(f"{count(len(against), 'study', 'studies')} found to go against it")
    earlier = support.earlier(found)
    if earlier:
        said.append(f"{count(len(earlier), 'verdict', 'verdicts')} given on an earlier version")
    return said


def count(number: int, one: str, many: str) -> str:
    """`number` things, named `one` or `many` as it needs."""
    return f"{number} {one if number == 1 else many}"


def listed(of: str, record_id: str, record: model.Record, held: model.Holdings) -> str:
    """The line a principle or a factor, of the kind `of`, takes in a list: its id, its support,
    its title, and beside them what `apart` names."""
    found = support.verdicts(of, record.data, held.research_of(record_id))
    beside = apart(found)
    line = f"{record_id}  {support.support(found):<10}  {record.data.get('title', '')}"
    return f"{line}{'  (' + '; '.join(beside) + ')' if beside else ''}"


def waiting_notes(held: model.Holdings, served_id: str, indent: str) -> list[str]:
    """The lines that list each research note serving `served_id`, or each report answering it
    where it is an exploration, that waits on the person, with the day it was saved and its
    question (DEC-003 point 3; DEC-005 point 3); none where none waits."""
    hit = held.find(served_id)
    what = (
        "report" if hit is not None and hit.kind == ids.EXPLORATION_NAMESPACE else "research note"
    )
    return [
        f"{indent}{what} {each.note} waits on you, saved on {each.on}: {each.question}"
        for each in notes.waiting_on(held, served_id)
    ]


def listed_exploration(exploration_id: str, record: model.Record, held: model.Holdings) -> str:
    """The line an exploration takes in a list: its id, its depth and field, and how many
    reports answer it."""
    task = as_mapping(record.data.get("task"))
    depth = kinds.DEPTHS.get(str(task.get("depth", "")), str(task.get("depth", "")))
    reports = count(len(notes.reports_of(held, exploration_id)), "report", "reports")
    return f"{exploration_id}  {depth}: {task.get('field', '')}  ({reports})"


def principle_of(found: uses.Standing) -> str:
    """How a principle use names its principle: its id and title."""
    if found.principle is None:
        return "no principle"
    title = found.principle_record.data.get("title", "") if found.principle_record else ""
    return f"{found.principle}, {title}" if title else f"{found.principle} (not held)"


def against_principle(found: uses.Standing) -> list[str]:
    """The studies found to go against a principle use's principle, which `show` and `status`
    put beside the principle use for the person to judge (DEC-002 point 7)."""
    if not found.against:
        return []
    return [f"{count(len(found.against), 'study', 'studies')} found to go against its principle"]


def beside_use(found: uses.Standing) -> list[str]:
    """What `show` and `status` put beside a principle use's support in a list: the product choices
    that act through it, and what `against_principle` names."""
    acted = count(len(found.choices), "product choice", "product choices")
    return [f"acted through by {acted}", *against_principle(found)]


def listed_use(use_id: str, record: model.Record, held: model.Holdings) -> str:
    """The line a principle use takes in a list: its id, its support, its principle, and beside
    them what `beside_use` names."""
    found = uses.standing(held, use_id, record)
    line = f"{use_id}  {found.support:<10}  uses {principle_of(found)}"
    return f"{line}  ({'; '.join(beside_use(found))})"


def rests_on(record: model.Record) -> str:
    """What a product choice rests on, counted by kind."""
    said = [
        count(len(kinds.RESTS.ids(record.data, kind)), ids.spoken(kind), _many(kind))
        for kind in kinds.RESTS.kinds
        if kinds.RESTS.ids(record.data, kind)
    ]
    return f"rests on {', '.join(said)}" if said else "rests on nothing"


def listed_choice(choice_id: str, record: model.Record, held: model.Holdings) -> str:
    """The line a product choice takes in a list: its id, its title, what it rests on, and, where it
    is at risk, the principle uses that put it there."""
    beside = [rests_on(record), *at_risk(held, record)]
    return f"{choice_id}  {record.data.get('title', '')}  ({'; '.join(beside)})"


def at_risk(held: model.Holdings, record: model.Record) -> list[str]:
    """Whether the product choice `record` is at risk, and through which principle uses, each with
    its support (DEC-001 point 5); empty where it is not."""
    found = risk.of(held, record)
    if not found:
        return []
    return [f"at risk: {', '.join(f'`{each.use}` {each.support}' for each in found)}"]


def needing_a_look(found: dict[str, looks.Needs], indent: str) -> list[str]:
    """The lines that list each record of `found` that needs a look, each with why, under a head;
    none where nothing does."""
    if not found:
        return []
    lines = [f"{indent}needs a look:"]
    for record_id, needs in found.items():
        said = "; ".join(look.said() for look in needs.looks)
        lines.append(f"{indent}  {record_id}  {ids.spoken(needs.kind)}: {said}")
    return lines


def _many(kind: str) -> str:
    """How prose names more than one record of `kind`."""
    return "qualities" if kind == ids.QUALITY_NAMESPACE else f"{ids.spoken(kind)}s"
