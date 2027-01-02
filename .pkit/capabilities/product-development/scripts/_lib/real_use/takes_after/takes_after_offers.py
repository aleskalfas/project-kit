"""What of the field a sketch request may bring for a link that says what an element takes after
(product-development DEC-016 point 2): each statement of the thing and of its pieces, but one that
rests on a passage a reading named as addressing an AI, and one of models set aside with none in
their stead. Those the link means may come as they are, and one of another model only for a question
the models meant leave open. Nothing else of a field place is ever offered: no source, no passage,
no guess and nothing a finding claims. A question kept there is told beside them, and never brought.

Each is told by a name taken from what it says, and those that say the same are one (`said_alike`).
One of them that is held back takes no other with it. So a name given once the field changed leads
to nothing, and never to words the person was not shown."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, replace

from _lib.real_use.models.field_models import Mention
from _lib.real_use.takes_after import field_open, field_said, said_alike
from _lib.real_use.takes_after.field_open import OpenQuestion
from _lib.real_use.takes_after.field_said import Field, Said
from _lib.real_use.takes_after.takes_after import Link

#: How many characters of its digest a statement's name ends in.
_TOLD = 6


@dataclass(frozen=True)
class Offered:
    """A statement a request may bring: its name; the `part` of the used thing `thing`, the one
    taken after or a piece of it, that holds it; what it said, as a person is shown it; and whether
    the link `meant` it, and not another model; and whether another that says the same is
    `also_contested`, while this one is not. Of one of a more general level that may be brought
    with no question, `known` says what that leaves open; it is empty for any other."""

    name: str
    thing: Mention
    part: str
    said: Said
    meant: bool
    known: str = ""
    also_contested: bool = False


@dataclass(frozen=True)
class Offers:
    """What a request may bring for `link`: the statements, those of the thing first, then each
    piece's; those `held_back`, since a passage they rest on addresses an AI; and the questions the
    person's notes keep `open` there, which none brings."""

    link: Link
    statements: tuple[Offered, ...]
    held_back: tuple[Offered, ...]
    open: tuple[OpenQuestion, ...]

    @property
    def meant(self) -> tuple[Offered, ...]:
        """Those of the models the link means, or that name none."""
        return tuple(each for each in self.statements if each.meant)

    @property
    def of_others(self) -> tuple[Offered, ...]:
        """Those of other models, but those of a more general level that may be brought."""
        return tuple(each for each in self.statements if not each.meant and not each.known)

    @property
    def in_general(self) -> tuple[Offered, ...]:
        """Those of a more general level that may be brought with no question."""
        return tuple(each for each in self.statements if each.known)

    def named(self, name: str) -> Offered | None:
        return next((each for each in self.statements if each.name == name), None)

    def leaves_open(self, part: str) -> bool:
        """Whether nothing the link means is said in the part `part` of the thing or of a piece."""
        return not any(each.part == part for each in self.meant)


def of(link: Link, field: Field, addressing: frozenset[str]) -> Offers:
    """What a request may bring for `link`, by what its product now keeps of its `field`, where the
    passages `addressing` address an AI, each by its slug."""
    may: list[Offered] = []
    held_back: list[Offered] = []
    for each in _statements(link, field):
        (may if addressing.isdisjoint(each.said.sources) else held_back).append(each)
    return Offers(
        link=link,
        statements=_each_once(may),
        held_back=_each_once(held_back),
        open=field_open.questions(field, link.thing.id),
    )


def _each_once(statements: Iterable[Offered]) -> tuple[Offered, ...]:
    """`statements`, each name once, where its first stood."""
    by_name: dict[str, list[Offered]] = {}
    for each in statements:
        by_name.setdefault(each.name, []).append(each)
    return tuple(map(_one, by_name.values()))


def _one(every: list[Offered]) -> Offered:
    said = [each.said for each in every]
    return replace(
        every[0],
        said=said_alike.as_one(said),
        also_contested=said_alike.also_contested(said),
    )


def _statements(link: Link, field: Field) -> Iterator[Offered]:
    for of_a_thing in field.says(link.thing.id):
        for part, held in of_a_thing.parts.items():
            for said in held:
                meant = link.means(part, said)
                if _set_aside(said, field) or (part == field_said.WORKED_TOGETHER and not meant):
                    continue
                shown = field_said.shown(said)
                name = name_of(of_a_thing.thing, part, shown)
                yield Offered(name, of_a_thing.thing, part, shown, meant)


def _set_aside(said: Said, field: Field) -> bool:
    """Whether every model of the statement `said` is set aside with none in its stead."""
    return bool(said.models) and all(field.models.gone(each) for each in said.models)


def name_of(thing: Mention, part: str, said: Said) -> str:
    """The name of what is `said` in the `part` of `thing`, taken from all a person is shown of
    it."""
    whole = json.dumps([thing.id, part, said.words, said.holds_for, sorted(said.models)])
    return f"{part}-{hashlib.sha256(whole.encode('utf-8')).hexdigest()[:_TOLD]}"
