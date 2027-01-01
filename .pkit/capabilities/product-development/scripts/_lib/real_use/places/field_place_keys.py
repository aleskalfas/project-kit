"""What of a field place a fact review judges, one by one, and the key of each, by which a verdict
counts (product-development DEC-017 points 2, 3 and 5): a fingerprint of the thing's number and
name, the part, the words, the limit, the models, the used things a statement names and each passage
cited, by its slug and its words.
Whatever of that changes, the key does, and the verdict counts no more. The account's key holds no
name, since a new name for the place writes no statement anew.

How the pieces of a used thing worked together cites no passage. Its key covers the whole
explanation, each piece that is not set aside, by its name and in the order they worked, and the key
of every statement it rests on, at the thing, at its pieces and at theirs, at another place too. So
a statement changed there has it judged again.

Marks on pictures are not judged, and neither is a question."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from _lib.real_use.cited import Cited
from _lib.real_use.models.field_models import NOT_SAID, Mention, Of
from _lib.real_use.places import field_place_pieces, field_places
from _lib.real_use.places.field_places import FieldPlace, Part, UsedThing
from _lib.records import fingerprint
from _lib.records.fingerprint import Fingerprint
from _lib.research.facts.fact_passages import Passage

#: What may be judged.
STATEMENT = "statement"
OTHER_NAME = "other-name"
WORKED_TOGETHER = "worked-together"
MARK = "mark"


@dataclass(frozen=True)
class Judgeable:
    """Something a review judges: its `place`, by its id, and the JSON Pointer it lies `at` in that
    place's file, a mark that stands for a whole part where the part does; the number of its used
    thing, None in the account; the name of that thing, or of the place; its part; its `kind`, one
    of the four above; its words, the other name, or the mark as a file writes it; its limit; its
    models, by their ids as the file gives them, none where it names none; the passages it cites;
    the used things it `named`; its key; the statements it rests on, for how pieces worked together;
    and whether it is `in_use`, which nothing of a used thing set aside is."""

    place: str
    at: str
    thing: int | None
    name: str
    part: str
    kind: str
    words: str
    holds_for: str | None
    models: tuple[str, ...]
    sources: tuple[Cited, ...]
    key: Fingerprint
    named: tuple[Mention, ...] = ()
    rests_on: tuple[Judgeable, ...] = ()
    in_use: bool = True

    @property
    def used_things(self) -> tuple[str, ...]:
        """The used things it names, by their ids."""
        return tuple(each.id for each in self.named)

    @property
    def has_level(self) -> bool:
        """Whether it is said of a level, which its source may speak of or not: a statement that
        names its models is (DEC-021 point 2)."""
        return self.kind == STATEMENT and bool(self.models)


def judgeable(
    place: FieldPlace, places: Iterable[FieldPlace], passages: Mapping[str, Passage]
) -> tuple[Judgeable, ...]:
    """All a review of `place` judges, in the order `show` tells it, what is said of a used thing
    set aside among it. `places` are the product's, which hold the pieces that stand at another one:
    where `place` is a draft, it counts in place of the one among them that has its id. `passages`
    are the product's."""
    standing = {**{each.id: each for each in places}, place.id: place}
    things = {
        thing.id: _Told(each, thing, passages)
        for each in standing.values()
        for thing in each.used_things
    }
    in_use = field_place_pieces.standing(standing.values())
    account = _Told(place, None, passages)
    found = [*account.parts(place.account.parts)]
    for thing in place.used_things:
        told = things[thing.id]
        beneath = [things[each.id] for each in field_place_pieces.beneath(thing, in_use)]
        found += told.parts([thing.had_none])
        found += told.other_names(thing)
        found += told.worked_together(thing, beneath)
        found += told.parts(thing.parts.values())
    return tuple(found)


@dataclass(frozen=True)
class _Told:
    """What a place tells of one of its used things, or, where `thing` is None, its account, read
    with the product's passages."""

    place: FieldPlace
    thing: UsedThing | None
    passages: Mapping[str, Passage] = field(repr=False)

    @property
    def _in_use(self) -> bool:
        return self.thing is None or self.thing.set_aside is None

    def parts(self, parts: Iterable[Part[Any]]) -> Iterator[Judgeable]:
        """Each statement and each mark of `parts`."""
        for part in parts:
            yield from self.statements(part)
            if part.mark is not None:
                yield self._one(part.at, part.key, MARK, part.mark)
            for each in part.marked:
                yield self._one(each.at, part.key, MARK, each.mark, of=each.of)

    def statements(self, part: Part[Any]) -> Iterator[Judgeable]:
        for each in field_places.statements_of(part):
            yield self._one(
                *(each.at, part.key, STATEMENT, each.words),
                holds_for=each.holds_for,
                of=each.of,
                sources=each.sources,
                named=each.used_things,
            )

    def other_names(self, thing: UsedThing) -> Iterator[Judgeable]:
        for each in thing.other_names:
            at, key = each.at, field_places.OTHER_NAMES
            yield self._one(at, key, OTHER_NAME, each.name, of=each.of, sources=each.sources)

    def worked_together(self, thing: UsedThing, beneath: Sequence[_Told]) -> Iterator[Judgeable]:
        """Each step of how the pieces of `thing` worked together, with every statement the
        explanation rests on: at the thing, and at all `beneath` it, its pieces and theirs."""
        if not thing.worked_together:
            return
        said = [tuple(each.all_statements()) for each in (self, *beneath)]
        direct = {each.id for each in thing.pieces}
        rests_on = tuple(one for each in said for one in each)
        covers = {
            "explanation": list(thing.worked_together),
            "pieces": [
                each.thing.name
                for each in beneath
                if each.thing is not None and each.thing.id in direct
            ],
            # The order of the pieces tells something, and that of a part's statements nothing.
            "rests-on": [sorted(one.key.sha256 for one in each) for each in said],
        }
        key = field_places.WORKED_TOGETHER
        for index, words in enumerate(thing.worked_together):
            at = f"{thing.at}/{key}/{index}"
            yield self._one(at, key, WORKED_TOGETHER, words, covers=covers, rests_on=rests_on)

    def all_statements(self) -> Iterator[Judgeable]:
        """Each statement of the thing."""
        for part in self.thing.all_said if self.thing is not None else ():
            yield from self.statements(part)

    def _one(
        self,
        at: str,
        part: str,
        kind: str,
        words: str,
        *,
        holds_for: str | None = None,
        of: Of | None = None,
        sources: tuple[Cited, ...] = (),
        named: tuple[Mention, ...] = (),
        covers: Mapping[str, Any] | None = None,
        rests_on: tuple[Judgeable, ...] = (),
    ) -> Judgeable:
        thing = self.thing
        models = tuple(each.id for each in of.models) if of is not None else ()
        # Nobody asked yet reads as no model to ask about: a product's first changes no statement.
        none_named = of is not None and of.asked and not models
        content = {
            "used-thing": thing.number if thing is not None else None,
            "name": thing.name if thing is not None else None,
            "part": part,
            "words": words,
            "holds-for": holds_for,
            "models": NOT_SAID if none_named else sorted(models),
            "passages": [self._cited(each.slug) for each in sorted(sources, key=_by_slug)],
            # Left out where none is named, so that a verdict from before there were any counts on.
            **({"used-things": sorted(each.id for each in named)} if named else {}),
            **(covers or {}),
        }
        return Judgeable(
            place=self.place.id,
            at=at,
            thing=thing.number if thing is not None else None,
            name=thing.name if thing is not None else self.place.name,
            part=part,
            kind=kind,
            words=words,
            holds_for=holds_for,
            models=models,
            sources=sources,
            key=fingerprint.take({"of": f"field-place:{kind}", "content": content}),
            named=named,
            rests_on=rests_on,
            in_use=self._in_use,
        )

    def _cited(self, slug: str) -> dict[str, str | None]:
        """A passage as a key covers it: by its slug, and by what tells whether its words changed,
        None where research keeps no such passage."""
        passage = self.passages.get(slug)
        return {"passage": slug, "words": passage.fingerprint if passage is not None else None}


def _by_slug(source: Cited) -> str:
    return source.slug
