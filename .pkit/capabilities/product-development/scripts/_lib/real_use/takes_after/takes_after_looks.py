"""Whether a link that says what an element takes after needs a look, and why, worked out each time
it is asked and in this one place (product-development DEC-016 point 4):

- a statement it is compared by is changed or gone, or another joined a part that held one;
- a statement written where it kept nothing is one the guide said to ask the person about;
- the used thing, its place, a piece, or a model meant with none in its stead was set aside.

Each is told against what the link keeps, which the person last answered on. So what was set aside
by then asks for nothing more: what the link keeps of the field leaves out each thing that was, and
names each model. A name, a source and a picture are no part of what is compared. A statement moved
unchanged to a piece, one that filled a gap and a model set aside for another ask for nothing, nor
does a link that is dropped, or whose element is retired."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from _lib.real_use.models.field_models import Mention
from _lib.real_use.persons_yes import SetAside
from _lib.real_use.takes_after import field_said, takes_after
from _lib.real_use.takes_after.field_said import Field, OfAThing, Said
from _lib.real_use.takes_after.takes_after import Differs, Link
from _lib.records import look


@dataclass(frozen=True)
class Reason:
    """One reason a link needs a look: `why`, as `look` names it; what it is `about`, a used thing,
    or a field place or a model set aside; and where the file of links keeps what it is told
    against, `at`. Of a `part` of the thing, what the field said `before`, what it says `now`, by
    the statements the link is compared by, and whether the thing is a piece `no_longer`. Of what
    was set `aside`, that, and the thing the link keeps, `of`."""

    why: str
    about: Mention
    at: str
    part: str | None = None
    before: tuple[Said, ...] = ()
    now: tuple[Said, ...] = ()
    no_longer: bool = False
    aside: SetAside | None = None
    of: Mention | None = None


def reasons(link: Link, field: Field) -> tuple[Reason, ...]:
    """Each reason `link` needs a look, by what its product now keeps of its `field`; none where it
    needs none: what was set aside first, then what the field says otherwise, by thing and part."""
    if link.dropped is not None or link.element_id is None or link.retired:
        return ()
    if link.set_aside is not None:
        return (*_things_set_aside(link, field), *_models_set_aside(link, field))
    now = field.says(link.thing.id)
    return (
        *_things_set_aside(link, field),
        *_models_set_aside(link, field),
        *_says_otherwise(link, field, now),
        *_gaps(link, now),
    )


# --- what was set aside ---------------------------------------------------------------------------


def _things_set_aside(link: Link, field: Field) -> Iterator[Reason]:
    """The thing, where it, or its place, was set aside, or else each piece of it that was. One that
    was set aside when the person last answered is none the link keeps."""
    kept = [each.thing for each in link.said]
    if link.set_aside is not None:
        kept = [each for each in kept if each.id == link.thing.id]
    for each in kept:
        aside = field.set_aside(each.id)
        if aside is None:
            continue
        place, thing = field.things[each.id]
        gone = each if thing.set_aside is not None else Mention(place.id, place.name)
        at = f"{link.at}/{takes_after.SAID}"
        yield Reason(look.SET_ASIDE, gone, at, aside=aside, of=each)


def _models_set_aside(link: Link, field: Field) -> Iterator[Reason]:
    for index, each in enumerate(link.models):
        aside = field.models.gone(each.id)
        if aside is not None and each.id not in link.models_set_aside:
            at = f"{link.at}/{takes_after.MODELS}/{index}"
            yield Reason(look.MODEL_SET_ASIDE, each, at, aside=aside)


# --- what the field says --------------------------------------------------------------------------


def _says_otherwise(link: Link, field: Field, now: tuple[OfAThing, ...]) -> Iterator[Reason]:
    found = link.differing(now)
    stands = {each.thing.id: link.compared(each) for each in now}
    whole = takes_after.by_thing(now)
    for each in found:
        if field.set_aside(each.thing.id) is None and _asks(link, each, found, stands):
            yield Reason(
                look.SAYS_OTHERWISE,
                each.thing,
                f"{link.at}/{takes_after.SAID}",
                each.part,
                each.before,
                (*each.now, *_instead(link, each, whole.get(each.thing.id))),
                no_longer=each.thing.id not in stands,
            )


def _instead(link: Link, one: Differs, now: OfAThing | None) -> tuple[Said, ...]:
    """What the field says now of another model in the part `one`, where a statement of that model
    which a sketch request brought is gone: the link is not compared by it, and the person reads it
    beside what was brought."""
    gone = {
        model
        for said in set(one.before) - set(one.now)
        if not link.means(one.part, said)
        for model in said.models
    }
    kept = takes_after.by_thing(link.said).get(one.thing.id)
    before = kept.parts.get(one.part, ()) if kept is not None else ()
    says = now.parts.get(one.part, ()) if now is not None else ()
    return tuple(
        each for each in says if each.models & gone and each not in before and each not in one.now
    )


def _asks(
    link: Link,
    one: Differs,
    found: Iterable[Differs],
    stands: dict[str, dict[str, tuple[Said, ...]]],
) -> bool:
    """Whether the part `one`, one of those `found` to read otherwise, asks for a look: where it
    held a statement, and one of those is gone, or another joined them. One that a piece now says in
    the same part, by what `stands`, was moved there, and is neither gone nor one that joined."""
    if not one.before:
        return False
    if one.part == field_said.WORKED_TOGETHER:
        return True
    of_pieces = {
        said
        for thing_id, parts in stands.items()
        if thing_id not in (link.thing.id, one.thing.id)
        for said in parts.get(one.part, ())
    }
    if set(one.before) - set(one.now) - of_pieces:
        return True
    joined = set(one.now) - set(one.before)
    if one.thing.id != link.thing.id:
        joined -= {
            said
            for each in found
            if each.part == one.part and each.thing.id != one.thing.id
            for said in set(each.before) - set(each.now)
        }
    return bool(joined)


def _gaps(link: Link, now: tuple[OfAThing, ...]) -> Iterator[Reason]:
    """Each gap filled that the person is to be asked about, listed until they answer, whatever
    became of what filled it."""
    stands = {each.thing.id: link.compared(each) for each in now}
    for each in link.gaps:
        says = stands.get(each.thing.id, {}).get(each.part, ())
        yield Reason(each.why, each.thing, each.at, each.part, now=says)
