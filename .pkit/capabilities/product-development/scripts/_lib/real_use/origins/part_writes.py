"""A whole part of the product model, written on one yes (product-development DEC-020 point 4): new
elements, what each acts on, what each is a kind of (DEC-021 point 3), and where each comes from,
what it takes after and what is invented, with what the product leaves out on purpose, all or none.
Each is written and refused as the command for it alone does."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from _lib.common import ids, numbering, writes
from _lib.common.model import Holdings
from _lib.common.phrasing import line
from _lib.common.writes import Files, Refused
from _lib.real_use.origins import invented_writes, left_out_writes, origin_lines, origins
from _lib.real_use.takes_after import takes_after_commits, takes_after_lines, takes_after_writes
from _lib.records import acting, recording
from _lib.records.acting import Context
from _lib.records.elements import acts_on_writes, element_writes, kind_of_writes
from _lib.records.elements.acts_on_writes import Pair
from _lib.records.elements.kind_of_writes import Given
from _lib.records.recording import Acted


@dataclass(frozen=True)
class After:
    """That an element takes after a used thing, as a command gives it: the element by its name in
    the call, or by its id, the thing by its id, what to take from it, and the models meant."""

    element: str
    thing: str
    take: str
    models: tuple[str, ...] = ()


@dataclass(frozen=True)
class Part:
    """What one call says beside its new elements' own words: what acts on what; which are a kind of
    which, with what differs; what takes after what; what is invented, by the element, with what is
    new in it; and what is left out, by the used thing, with why."""

    acts_on: tuple[Pair, ...] = ()
    kinds: Given = field(default_factory=Given)
    takes_after: tuple[After, ...] = ()
    invented: Mapping[str, str | None] = field(default_factory=dict)
    left_out: Mapping[str, str | None] = field(default_factory=dict)

    @property
    def says_origins(self) -> bool:
        """Whether it says anything the file of links keeps."""
        return bool(self.takes_after or self.invented or self.left_out)


def after(
    given: Iterable[Sequence[str]], models: Iterable[Sequence[str]], flags: tuple[str, str]
) -> tuple[After, ...]:
    """Each of `given`, an element, a used thing and what to take, with the `models` meant, each
    given by the element, the used thing and the model. `flags` are the names of the two. Raises
    Refused for no words, and for a model of a pair not given."""
    takes_flag, models_flag = flags
    found: dict[tuple[str, str], str] = {}
    for element, thing, take in given:
        if (element, thing) in found:
            raise Refused(f"`{takes_flag}` is given twice for `{element}` and `{thing}`")
        if not take.strip():
            raise Refused(f"`{takes_flag}` is given with no words on what `{element}` takes")
        found[element, thing] = take.strip()
    meant: dict[tuple[str, str], list[str]] = {pair: [] for pair in found}
    for element, thing, model in models:
        if (element, thing) not in meant:
            raise Refused(
                f"`{models_flag}` names `{element}` and `{thing}`, which no `{takes_flag}` gives"
            )
        meant[element, thing].append(model)
    return tuple(
        After(element, thing, take, tuple(meant[element, thing]))
        for (element, thing), take in found.items()
    )


def worded(flag: str, given: Iterable[Sequence[str]]) -> dict[str, str | None]:
    """Each of `given`, what `flag` names, with the words after it, or None where there are none.
    Raises Refused for one named twice, for words of nothing, and for more than two values."""
    found: dict[str, str | None] = {}
    for named, *rest in given:
        if len(rest) > 1:
            raise Refused(f"`{flag}` takes one name and one text, in quotes: `{named}` has more")
        if named in found:
            raise Refused(f"`{flag}` is given twice for `{named}`: say it in one")
        if rest and not rest[0].strip():
            raise Refused(f"`{flag}` is given with no words for `{named}`: write some, or none")
        found[named] = line(rest[0]) if rest else None
    return found


def write(
    ctx: Context,
    product: str,
    drafts: Callable[[Holdings], Mapping[str, Mapping[str, Any]]],
    part: Part,
    *,
    within: Mapping[str, str],
    decided: bool,
) -> None:
    """Write the new elements of `product` that `drafts` names, as `element_writes.put_new` does,
    and what `part` says with them, on one word of the person's to all of it."""
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        recording.product_held(held, product)
        new = element_writes.put_new(
            ctx,
            files,
            held,
            product,
            drafts(held),
            within=within,
            joined=lambda given: _joined(held, product, part, given),
        )
        before = held
        for record in new.records:
            held = held.with_record(ids.ELEMENT_NAMESPACE, record)
        kind_of_writes.holds(before, held, product)
        if not part.says_origins:
            acting.act(ctx, files, new.done, question=new.asks, decided=decided)
            return
        said = _origins(ctx, files, held, product, part, new.ids)
        rel = said.held.of_kind(ids.TAKES_AFTER_NAMESPACE)[ids.takes_after_id(product)].rel
        waits = said.waits(ctx)
        acting.act(
            ctx,
            files,
            f"{new.done} Wrote where they come from, and what is left out: `{rel}`.",
            question="\n".join([new.asks, "With:", *said.asked, "", "Write all of this?"]),
            decided=decided,
        )
        for each in waits:
            ctx.say(each)


def _joined(
    held: Holdings, product: str, part: Part, given: Mapping[str, str]
) -> dict[str, dict[str, Any]]:
    """What the new elements, whose ids are `given` by their names, name of each other and of those
    `product` holds, by their names: what each acts on, and what it is a kind of."""
    acts = acts_on_writes.started(held, product, part.acts_on, given)
    kinds = kind_of_writes.started(held, product, part.kinds, given)
    return {name: {**acts.get(name, {}), **kinds.get(name, {})} for name in given}


def write_origins(ctx: Context, product: str, part: Part, *, decided: bool) -> None:
    """Write what `part` says of where elements the `product` holds come from, and of what it
    leaves out, on one word of the person's to all of it."""
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        recording.product_held(held, product)
        said = _origins(ctx, files, held, product, part, {})
        rel = said.held.of_kind(ids.TAKES_AFTER_NAMESPACE)[ids.takes_after_id(product)].rel
        waits = said.waits(ctx)
        acting.act(
            ctx,
            files,
            f"Wrote, in `{rel}`:\n" + "\n".join(said.asked),
            question="\n".join([*said.asked, "", "Write this?"]),
            decided=decided,
        )
        for each in waits:
            ctx.say(each)


@dataclass(frozen=True)
class _Said:
    """The location's files as a write leaves them, with what the question says of each entry it
    adds to the file of links of `product`."""

    held: Holdings
    product: str
    asked: list[str]

    def waits(self, ctx: Context) -> list[str]:
        """What to say of the files the file of links goes into one commit with."""
        record = self.held.of_kind(ids.TAKES_AFTER_NAMESPACE)[ids.takes_after_id(self.product)]
        return takes_after_commits.of_file(ctx.root, self.held, self.product, record)


def _origins(
    ctx: Context,
    files: Files,
    held: Holdings,
    product: str,
    part: Part,
    given: Mapping[str, str],
) -> _Said:
    """Put into `files` what `part` says of origins, each entry over those before it, each element
    by its id, or by its name in the call, whose ids are `given`."""
    asked: list[str] = []
    for each in part.takes_after:
        element_id = given.get(each.element, each.element)
        record = element_writes.in_use(held, product, element_id)
        acted = Acted(files, held, record, str(record.data["id"]), product)
        planned = takes_after_writes.new(ctx, acted, each.thing, each.models, each.take)
        held = held.with_record(ids.TAKES_AFTER_NAMESPACE, planned.record)
        asked += [f"  {each}" for each in takes_after_lines.new_link(planned)]
    for named, words in part.invented.items():
        element_id = str(element_writes.in_use(held, product, given.get(named, named)).data["id"])
        record = invented_writes.new(ctx, files, held, product, element_id, words)
        held = held.with_record(ids.TAKES_AFTER_NAMESPACE, record)
        asked.append(f"  {origin_lines.invented_said(element_id, words)}")
    for thing, because in part.left_out.items():
        record = left_out_writes.new(ctx, files, held, product, thing, because)
        held = held.with_record(ids.TAKES_AFTER_NAMESPACE, record)
        keeps = origins.kept(ctx.root, held, product)
        asked.append(f"  left out on purpose: {origin_lines.left_out_said(keeps, thing)}")
    return _Said(held, product, asked)
