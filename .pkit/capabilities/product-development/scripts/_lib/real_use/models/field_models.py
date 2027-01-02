"""The models of the field a product draws on, read from the product's one list of them for all that
tells of one or names one (product-development DEC-014 points 1 and 2): each with its kind, its ties
to others, each tie with its sources, whether it is compared, and whether it is set aside; which
model an id is read as, since one set aside is read as the one that takes its place; and at which
models what is known of one is shown: down *is one of* through any number of ties, and up, or from a
device, across one (DEC-021 point 1). Each *is one of* tie has what the fact
review beside the list says of it, while it stands as it was judged. A model that something names is
told by its name here, for all that names one. A file edited by hand to another shape reads as
holding nothing there, and the backbone's data validation says so."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from functools import cached_property
from pathlib import Path
from typing import Any

from _lib.common import ids, layout, levels, model, walks
from _lib.common.levels import Related
from _lib.common.model import Holdings
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use import cited, persons_yes
from _lib.real_use.cited import Cited, Evidence
from _lib.real_use.models import tie_reviews
from _lib.real_use.models.tie_reviews import Claim, End, TieReviewed
from _lib.real_use.persons_yes import SetAside, Yes
from _lib.research.facts import fact_verdicts

#: The keys of the list, of a model and of a tie. What names its models keeps them under `MODELS`
#: too.
MODELS = model.MODELS
ID = "id"
NAME = "name"
KIND = "kind"
COMPARED = "compared"
TIES = "ties"
NUMBER = model.NUMBER
TIE = "tie"
MODEL = "model"
SOURCES = cited.SOURCES
REPLACED_BY = persons_yes.REPLACED_BY

#: What a model is, as the file writes each, and how prose says it.
KINDS = {
    "type": "a type",
    "group": "a group of types",
    "single": "one single thing",
    "device": "a device built into others",
}

#: The ties, as the file writes each, and how prose says it.
IS_ONE_OF = "is-one-of"
WAS_BUILT_INTO = "was-built-into"
SAID_TIES = {IS_ONE_OF: "is one of", WAS_BUILT_INTO: "was built into"}

#: What stands in place of models where a source names none, and how prose says that, and that the
#: person was not asked yet.
NOT_SAID = "not-said"
SAID_NONE = "model not said"
NOT_ASKED = "not asked yet"


@dataclass(frozen=True)
class Mention:
    """An id a file names, with the name of what it is read as now, None where the product holds
    nothing by that id; and whether that is a used thing set aside, or at a place set aside. Two
    that name one id are the same, whatever that is called by now."""

    id: str
    name: str | None = field(compare=False)
    set_aside: bool = field(default=False, compare=False)


@dataclass(frozen=True)
class Of:
    """Which models something is of, as the file says it: the models; none, where its source names
    none; or, where nobody asked the person yet, neither."""

    models: tuple[Mention, ...]
    asked: bool

    @property
    def names(self) -> tuple[str, ...]:
        """How prose names the models, each once, one the product does not hold by its id."""
        return tuple(dict.fromkeys(each.name or each.id for each in self.models))

    @property
    def missing(self) -> str | None:
        """How prose says that it names no model, or None where it names one."""
        if self.models:
            return None
        return SAID_NONE if self.asked else NOT_ASKED


@dataclass(frozen=True)
class Tie:
    """A tie of a model to another: its number among the model's ties, which of the two it is, the
    other's id, its sources, each yes to it, and whether it is set aside, for which other of the
    model's ties, by its number. `review` is what the fact reviewer found of it, which only *is one
    of* takes, None where that says nothing of it as it stands (DEC-021 point 2)."""

    at: str
    number: int
    tie: str
    to: str
    sources: tuple[Cited, ...]
    given: tuple[Yes, ...]
    set_aside: SetAside | None
    review: TieReviewed | None = None

    @property
    def judged(self) -> str:
        """The verdict on it, *not judged* where none counts."""
        found = self.review.found if self.review is not None else None
        return found.verdict if found is not None else fact_verdicts.NOT_JUDGED


@dataclass(frozen=True)
class Model:
    """A model: its id, its name, its kind, whether the person chose it to be compared, its ties to
    others, each yes to it, in order, and whether it is set aside."""

    at: str
    id: str
    name: str
    kind: str
    chosen: bool
    ties: tuple[Tie, ...]
    given: tuple[Yes, ...]
    set_aside: SetAside | None


@dataclass(frozen=True)
class FieldModels:
    """A product's list of its field's models, as its file `rel` holds it; none, and no file, for a
    product that keeps no list."""

    rel: str | None
    models: tuple[Model, ...]

    @cached_property
    def by_id(self) -> Mapping[str, Model]:
        return {each.id: each for each in self.models}

    @property
    def in_use(self) -> tuple[Model, ...]:
        """Its models but those set aside. Where there is none, nothing is asked of models (DEC-014
        point 5)."""
        return tuple(each for each in self.models if each.set_aside is None)

    @property
    def compared(self) -> tuple[Model, ...]:
        """The models the person chose to be compared, in the list's order."""
        return tuple(each for each in self.in_use if each.chosen)

    def read_as(self, model_id: str | None) -> Model | None:
        """The model `model_id` is read as: itself, or the one that takes its place where it is set
        aside. None where nothing takes its place, or the list holds no such model."""
        found = self._last(model_id)
        return found if found is not None and found.set_aside is None else None

    def gone(self, model_id: str) -> SetAside | None:
        """That the model `model_id`, or the last to take its place, is set aside with none in its
        stead; None where it is read as one, or the list holds no such model."""
        found = self._last(model_id)
        return found.set_aside if found is not None else None

    def _last(self, model_id: str | None) -> Model | None:
        """The last model `model_id` leads to, from each set aside to the one that takes its
        place."""
        last: Model | None = None
        passed: set[str] = set()
        while (found := self.by_id.get(model_id or "")) is not None and found.id not in passed:
            last = found
            if found.set_aside is None:
                break
            passed.add(found.id)
            model_id = found.set_aside.replaced_by
        return last

    @cached_property
    def standing_ties(self) -> tuple[tuple[Model, Tie, Model], ...]:
        """Each tie not set aside, in the list's order, between the two models in use that its ends
        are read as. One whose ends are read as one model ties nothing, and is none of them."""
        read = (
            (self.read_as(each.id), tie, self.read_as(tie.to))
            for each in self.models
            for tie in each.ties
            if tie.set_aside is None
        )
        return tuple(
            (one, tie, other)
            for one, tie, other in read
            if one is not None and other is not None and one.id != other.id
        )

    @cached_property
    def more_general(self) -> Mapping[str, Mapping[str, str]]:
        """For each model in use, by its id, those it is itself one of, by theirs, each with the
        verdict on that tie, the best where several say the same of two models."""
        found: dict[str, dict[str, str]] = {each.id: {} for each in self.in_use}
        for here, tie, there in self.standing_ties:
            if tie.tie == IS_ONE_OF:
                verdicts = (tie.judged, found[here.id].get(there.id, tie.judged))
                found[here.id][there.id] = max(verdicts, key=fact_verdicts.WORST_FIRST.index)
        return found

    @cached_property
    def shown_at(self) -> Mapping[str, Mapping[str, Related]]:
        """For each model in use, by its id, the other models whose facts are shown at it, by theirs
        (DEC-014 point 1): each more general one, over any number of ties; and, across one, each
        device built into it, and each that is one of it, as an example."""
        shown = {each.id: self._more_general_than(each.id) for each in self.in_use}
        for here, tie, there in self.standing_ties:
            one_of = tie.tie == IS_ONE_OF
            relation = levels.EXAMPLE if one_of else levels.DEVICE
            judged = self.more_general[here.id][there.id] if one_of else None
            shown[there.id].setdefault(here.id, Related(here.id, here.name, relation, 1, judged))
        return shown

    def _more_general_than(self, model_id: str) -> dict[str, Related]:
        """Each model that `model_id` is one of, over any number of ties, the nearest first, each
        with the worst verdict on the ties of the shortest way there, the best of these where
        several ways are as short."""
        badness = fact_verdicts.WORST_FIRST.index
        found: dict[str, Related] = {}
        # How far each model passed is, and the verdict on the way there; none on no way at all.
        passed = {model_id: (0, fact_verdicts.HOLDS)}
        for each, way in walks.ways(model_id, lambda one: self.more_general[one]).items():
            judged = max(
                (
                    min(verdict, self.more_general[one][each], key=badness)
                    for one, (away, verdict) in passed.items()
                    if away == len(way) - 1 and each in self.more_general[one]
                ),
                key=badness,
            )
            passed[each] = (len(way), judged)
            found[each] = Related(each, self.by_id[each].name, levels.GENERAL, len(way), judged)
        return found

    @cached_property
    def claims(self) -> tuple[Claim, ...]:
        """What each *is one of* tie not set aside claims, in the list's order, its ends as they are
        read. One that ties nothing claims nothing."""
        read = (
            (each, tie, self.read_as(each.id), self.read_as(tie.to))
            for each in self.models
            for tie in each.ties
            if tie.set_aside is None and tie.tie == IS_ONE_OF
        )
        return tuple(
            Claim(
                model=each.id,
                number=tie.number,
                one=End(one.id, one.name, one.kind),
                other=End(other.id, other.name, other.kind),
                passages=tuple((source.slug, source.passage) for source in tie.sources),
            )
            for each, tie, one, other in read
            if one is not None and other is not None and one.id != other.id
        )

    def reviewed(self, review: Iterable[TieReviewed]) -> FieldModels:
        """This list, each tie with what `review` holds of it as it stands."""
        keys = {(each.model, each.number): each.key for each in self.claims}
        found = {
            (each.model, each.number): each
            for each in review
            if each.judged is not None and each.judged == keys.get((each.model, each.number))
        }
        models = (
            replace(
                each,
                ties=tuple(
                    replace(tie, review=found.get((each.id, tie.number))) for tie in each.ties
                ),
            )
            for each in self.models
        )
        return replace(self, models=tuple(models))

    def read(self, of_models: Of | None) -> dict[str, Model]:
        """The models something is of, as they are read, by their ids, once each: one set aside as
        the one that takes its place, and none where nothing does."""
        named = of_models.models if of_models is not None else ()
        found = (self.read_as(each.id) for each in named)
        return {each.id: each for each in found if each is not None}

    def mention(self, model_id: str) -> Mention:
        """The model `model_id` as something names it: by the name of the one it is read as, or by
        its own where it is set aside and nothing takes its place."""
        found = self.read_as(model_id) or self.by_id.get(model_id)
        return Mention(model_id, found.name if found is not None else None)

    def of(self, value: object) -> Of | None:
        """Which models something is of, by the `value` it keeps for them. None where it keeps none
        and the product has no models, so there is nothing to ask."""
        if value == NOT_SAID:
            return Of((), asked=True)
        named = tuple(self.mention(str(each)) for each in as_list(value))
        return Of(named, asked=bool(named)) if named or self.in_use else None


#: What a product that keeps no list reads as.
NONE = FieldModels(None, ())


def of_product(root: Path, held: Holdings, product: str) -> FieldModels:
    """The list of the field's models that `product` keeps, each tie with the passages its sources
    quote and with what its review found."""
    record = held.of_kind(ids.FIELD_MODELS_NAMESPACE).get(ids.field_models_id(product))
    if record is None:
        return NONE
    evidence = model.evidence_records(root, layout.evidence_of(held.location, product)) or {}
    review = tie_reviews.of(held, ids.field_models_id(product))
    return of_data(record.rel, record.data, evidence).reviewed(review)


def of_data(rel: str, data: Mapping[str, Any], evidence: Evidence) -> FieldModels:
    """The list `data`, the content of the file `rel`, whose ties cite the records of `evidence`."""
    entries = [as_mapping(each) for each in as_list(data.get(MODELS))]

    def tie(entry: Mapping[str, Any], at: str) -> Tie:
        number = entry.get(NUMBER)
        return Tie(
            at=at,
            number=number if isinstance(number, int) else 0,
            tie=as_text(entry.get(TIE)) or "",
            to=as_text(entry.get(MODEL)) or "",
            sources=cited.of(entry, evidence),
            given=persons_yes.given(entry),
            set_aside=persons_yes.set_aside(entry, at),
        )

    def one(entry: Mapping[str, Any], at: str) -> Model:
        return Model(
            at=at,
            id=as_text(entry.get(ID)) or "",
            name=as_text(entry.get(NAME)) or "",
            kind=as_text(entry.get(KIND)) or "",
            chosen=entry.get(COMPARED) is True,
            ties=tuple(
                tie(as_mapping(each), f"{at}/{TIES}/{index}")
                for index, each in enumerate(as_list(entry.get(TIES)))
            ),
            given=persons_yes.given(entry),
            set_aside=persons_yes.set_aside(entry, at),
        )

    return FieldModels(
        rel, tuple(one(entry, f"/{MODELS}/{index}") for index, entry in enumerate(entries))
    )
