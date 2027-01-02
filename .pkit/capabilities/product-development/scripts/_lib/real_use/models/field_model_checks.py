"""What the check finds broken in a product's list of its field's models, and in which models a
field picture shows, as errors, whether a command or a hand edit wrote it (product-development
DEC-002 point 11; DEC-014 points 1 and 2): a source of a tie the product's evidence file does not
hold; a model a tie, a picture or what is set aside names that the product's list lacks; a tie set
aside for one its model lacks; a model whose id is another product's; and a number two models, or
two ties of one model, share, so neither can be told by it; and ties by which a model would be one
of itself (DEC-021 point 1). A tie with no source is no shape of the list, and the backbone's data
validation says so. Each finding's label is listed in the README's "The check"."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

from _lib.common import ids, layout, model, walks
from _lib.common.findings import ERROR, Finding
from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.pictures import field_pictures
from _lib.real_use.models import field_models, picture_models
from _lib.real_use.models.field_models import FieldModels, Model, Tie
from _lib.research import notes


@dataclass(frozen=True)
class Wrong:
    """Why a model named is none its product's list holds, in words that name it, with the label of
    the finding."""

    said: str
    label: str


def wrong(models: FieldModels, product: str, model_id: str) -> Wrong | None:
    """What is wrong with naming the model `model_id` in what belongs to `product`, whose list is
    `models`; None where nothing is, and for an id of another form, which its schema refuses."""
    read = ids.read_model(model_id)
    if read is None or model_id in models.by_id:
        return None
    if read.product != product:
        said = f"the model `{model_id}`, of the product `{read.product}`: name one of its own"
        return Wrong(said, "product")
    return Wrong(f"the model `{model_id}`, which the product's list of models lacks", "refers")


def findings(root: Path, held: Holdings) -> list[Finding]:
    """Every finding of the location's lists of models, and of the models its pictures show."""
    found: list[Finding] = []
    for list_id in held.of_kind(ids.FIELD_MODELS_NAMESPACE):
        named = ids.named(list_id)
        if named is None or named.product is None:
            continue
        evidence = layout.evidence_of(held.location, named.product)
        unread = model.evidence_slugs(root, evidence) is None
        models = field_models.of_product(root, held, named.product)
        found += _Checking(list_id, named.product, models, evidence, unread).findings()
    return [*found, *_pictures(root, held)]


@dataclass(frozen=True)
class _Checking:
    """A list of models under the check: its id, its product, and that product's evidence file and
    whether it cannot be read."""

    id: str
    product: str
    models: FieldModels
    evidence: str
    unread: bool

    def findings(self) -> Iterator[Finding]:
        yield from self._numbers()
        for each in self.models.models:
            yield from self._model(each)
            for tie in each.ties:
                yield from self._tie(each, tie)
        yield from self._circles()

    def _found(self, at: str, message: str, label: str) -> Finding:
        return Finding(ERROR, f"{self.models.rel}#{at}", f"`{self.id}` {message}", label)

    def _numbers(self) -> Iterator[Finding]:
        """Each model whose number stands before it in the list already, and each whose id is
        another product's."""
        seen: set[int] = set()
        for each in self.models.models:
            read, at = ids.read_model(each.id), f"{each.at}/{field_models.ID}"
            if read is None:
                continue
            if read.product != self.product:
                message = f"holds the model `{each.id}`, of the product `{read.product}`"
                yield self._found(at, message, "product")
            elif read.number in seen:
                message = f"holds two models numbered {read.number}: give the later a new number"
                yield self._found(at, message, "number")
            seen.add(read.number)

    def _model(self, each: Model) -> Iterator[Finding]:
        aside = each.set_aside
        if aside is not None and aside.replaced_by is not None:
            says = f"sets aside `{each.id}` for"
            at = f"{aside.at}/{field_models.REPLACED_BY}"
            yield from self._named(aside.replaced_by, at, says)

    def _tie(self, each: Model, tie: Tie) -> Iterator[Finding]:
        says = f"in the tie {tie.number} of `{each.id}`,"
        yield from self._named(tie.to, f"{tie.at}/{field_models.MODEL}", f"{says} names")
        for index, source in enumerate(tie.sources):
            if source.passage is None:
                why = "cannot be read" if self.unread else "holds no such record"
                message = (
                    f"{says} cites `{source.slug}`, and `{self.evidence}` {why}: add the source "
                    f"with `pkit evidence add`, or take it out"
                )
                yield self._found(f"{tie.at}/{field_models.SOURCES}/{index}", message, "study")
        numbers = Counter(str(other.number) for other in each.ties)
        if numbers[str(tie.number)] > 1 and tie is not self._first(each, tie.number):
            message = f"holds two ties numbered {tie.number} of `{each.id}`: number the later anew"
            yield self._found(f"{tie.at}/{field_models.NUMBER}", message, "number")
        aside = tie.set_aside
        if aside is not None and aside.replaced_by is not None and not numbers[aside.replaced_by]:
            message = f"{says} is set aside for the tie {aside.replaced_by}, which the model lacks"
            yield self._found(f"{aside.at}/{field_models.REPLACED_BY}", message, "refers")

    def _circles(self) -> Iterator[Finding]:
        """Each circle of *is one of* ties, once, at the first of its ties in the list."""
        told: set[str] = set()
        for each in self.models.in_use:
            circle = self._circle(each)
            if circle is None or told & {*circle}:
                continue
            told |= {*circle}
            links = zip((each.id, *circle), circle, strict=False)
            ties = [self._first_tie(one, other) for one, other in links]
            holder, tie = ties[0]
            passed = ", which is one of ".join(
                [self._as_named(tie.to), *(self._as_named(one) for one in circle[1:])]
            )
            message = (
                f"has {self._as_named(holder.id)} be one of {passed}, so each would be more "
                f"general than itself: {self._mend(ties)}"
            )
            yield self._found(f"{tie.at}/{field_models.MODEL}", message, "one-of")

    def _circle(self, each: Model) -> tuple[str, ...] | None:
        """The shortest way from `each` by what it is one of back to itself, by the ids of the
        models passed and its own; None where there is none."""
        if any(self._is_read_as(tie.to, each.id) for tie in self._is_one_of(each)):
            return (each.id,)
        return walks.circle(each.id, lambda one: self.models.more_general[one])

    def _first_tie(self, one: str, other: str) -> tuple[Model, Tie]:
        """The first tie in use, with the model that holds it, by which the model in use `one` is
        one of `other`: one that `one` holds itself before one of a model it took the place of."""
        found = [
            (holder, tie)
            for holder in self.models.models
            for tie in self._is_one_of(holder)
            if self._is_read_as(holder.id, one) and self._is_read_as(tie.to, other)
        ]
        return min(found, key=lambda each: each[0].id != one)

    def _mend(self, ties: Sequence[tuple[Model, Tie]]) -> str:
        """How one of `ties`, a circle's, is set aside: by a draft, which writes to no model set
        aside, and so by hand where only such models hold them."""
        drafted = [(holder, tie) for holder, tie in ties if holder.set_aside is None]
        holder, tie = (drafted or ties)[0]
        such_as = f"such as the tie {tie.number} of `{holder.id}`"
        if drafted:
            command = f"`pkit product models draft {self.product}`"
            return f"set one of these ties aside with {command}, {such_as}"
        return f"only models set aside hold these ties, so take one out of the file, {such_as}"

    def _is_read_as(self, named: str, model_id: str) -> bool:
        read = self.models.read_as(named)
        return read is not None and read.id == model_id

    def _as_named(self, model_id: str) -> str:
        """The name of the model a tie names, and, where that is set aside, of the one it is read
        as."""
        named, read = self.models.by_id[model_id], self.models.read_as(model_id)
        if read is None or read.id == model_id:
            return one_line(named.name)
        return f"{one_line(named.name)} (set aside, read as {one_line(read.name)})"

    def _is_one_of(self, each: Model) -> Iterator[Tie]:
        """The ties in use that say what `each` is one of."""
        for tie in each.ties:
            if tie.set_aside is None and tie.tie == field_models.IS_ONE_OF:
                yield tie

    def _first(self, each: Model, number: int) -> Tie:
        return next(tie for tie in each.ties if tie.number == number)

    def _named(self, model_id: str, at: str, says: str) -> Iterator[Finding]:
        found = wrong(self.models, self.product, model_id)
        if found is not None:
            yield self._found(at, f"{says} {found.said}", found.label)


def _pictures(root: Path, held: Holdings) -> Iterator[Finding]:
    """Each model a field picture is said to show that its product's list lacks."""
    lists: dict[str, FieldModels] = {}
    for record in held.pictures.values():
        for index, picture in enumerate(notes.picture_entries(record.data)):
            read = ids.read_picture(picture.get(field_pictures.ID))
            if read is None:
                continue
            for order, model_id in enumerate(picture_models.named(picture)):
                if read.product not in lists:
                    lists[read.product] = field_models.of_product(root, held, read.product)
                found = wrong(lists[read.product], read.product, model_id)
                if found is not None:
                    at = (
                        f"{record.rel}#/{notes.PICTURES}/{index}/{picture_models.MODELS}/"
                        f"{picture_models.SHOWS}/{order}/{picture_models.MODEL}"
                    )
                    said = f"the picture `{picture[field_pictures.ID]}` shows {found.said}"
                    yield Finding(ERROR, at, said, found.label)
