"""What the research model says of a real thing that an element of a sketch shows, as plain data
(product-development DEC-020 point 5; DEC-021 point 4): a line of it, in the words the sketch has,
which say of which level, of which piece and for which limit they hold; what may be brought of a
thing, and why some may not; and what a request brings for one element, with what the person
dropped. `real_word_offers` works the first out, `real_word_settling` the last, `real_word_lines`
tells both, and `real_word_file` keeps what is brought beside the request."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

from _lib.common.plain_text import capital, one_line
from _lib.real_use.models.field_models import Mention, Of
from _lib.real_use.places import field_places
from _lib.real_use.takes_after import field_said
from _lib.real_use.takes_after.field_said import Said
from _lib.research import sentences

#: The parts of a used thing a line may be of, in the order a sketch tells them: that there was none
#: stands first, and hides nothing (DEC-021 point 2).
PARTS = (field_places.HAD_NONE, *field_said.PARTS)

#: How a line stands for the models meant: it is their own; it is what the thing was for, come down
#: from a more general level; it is said of a more general level, and nobody knows whether it holds
#: for them; its source names no model; or it is of another model, where nobody said which is meant.
OWN = "own"
COMES_DOWN = "comes-down"
IN_GENERAL = "in-general"
UNSAID = "unsaid"
ANOTHER = "another"

#: And it is said of a more general level where the models meant, or a nearer one, say their own in
#: its place, or had none. It is never brought.
ASIDE = "aside"


@dataclass(frozen=True)
class Line:
    """A line of the research model on a used thing, or on a `piece` of it: its name, where it lies,
    `at`, by its place's id and its JSON Pointer there, more than one where several statements say
    the same, the `part` that holds it, what it `said`, and how it `stands`. `whose` names, in its
    words, the level or the model it is of, None where that is plain. `level` is the name of the
    more general level it is of, and `known` what that leaves open; both empty for any other. `on`
    are the used things it says so of, but those its review goes against, which are `contested_on`.
    `against` is where each statement lies that a review names against it, and `also_contested` that
    another statement which says the same is contested, while this one is not. An `other_side` is of
    a thing that is neither the one shown nor a piece of it, and may come since it stands against a
    line that is."""

    name: str
    at: frozenset[tuple[str, str]]
    thing: Mention
    piece: bool
    part: str
    said: Said
    stands: str
    whose: str | None = None
    level: str = ""
    known: str = ""
    on: frozenset[str] = frozenset()
    contested_on: frozenset[str] = frozenset()
    against: frozenset[tuple[str, str]] = frozenset()
    also_contested: bool = False
    other_side: bool = False

    @property
    def of_another(self) -> bool:
        """Whether it is said of another thing than the one shown, and so names that one."""
        return self.piece or self.other_side

    @property
    def words(self) -> str:
        """The line as a sketch says it, each sentence of it after whose it is, of which other
        thing and for which limit, so that none reads as known of the thing where it is not."""
        of_thing = one_line(self.thing.name or self.thing.id) if self.of_another else None
        limit = f"only for {self.said.holds_for}" if self.said.holds_for else None
        opens = capital(", ".join(each for each in (self.whose, of_thing, limit) if each))
        if not opens:
            return self.said.words
        return " ".join(f"{opens}: {each}" for each in sentences.split(self.said.words))

    @property
    def contested(self) -> bool:
        return self.said.contested


@dataclass(frozen=True)
class Offers:
    """What the research model says of the used `thing` for the models meant: the `lines` that may
    be brought; those `barred`, each with why; the names of those `held_back`, since a passage they
    rest on addresses an AI, though another that says the same may be brought; each part with
    nothing that counts, with why, `missing`; and the `other_sides`, of things that are no piece of
    it, of those that are disagreed with."""

    thing: Mention
    lines: tuple[Line, ...]
    barred: tuple[tuple[Line, str], ...] = ()
    held_back: tuple[str, ...] = ()
    missing: Mapping[str, str] = field(default_factory=dict)
    other_sides: tuple[Line, ...] = ()

    @property
    def every(self) -> tuple[Line, ...]:
        """Each line that may be brought, the other sides last."""
        return (*self.lines, *self.other_sides)

    def named(self, name: str) -> Line | None:
        return next((each for each in self.every if each.name == name), None)

    def against(self, line: Line) -> tuple[Line, ...]:
        """Those of these that a review names against the `line`, or the other way round; none that
        is itself contested, which comes only where it is named."""
        return tuple(
            each
            for each in self.every
            if not each.contested and not each.at.isdisjoint(line.against)
        )

    def by_itself(self, drawn: Iterable[str]) -> tuple[Line, ...]:
        """The lines that come with nobody naming them, where the used things `drawn` are drawn as
        real too: that there was none; what it was for and how it was worked; and what it acted on
        and what showed its effect, each that says so of one of those. None that is contested, of a
        more general level save what it was for, or of a piece."""
        others = frozenset(drawn) - {self.thing.id}
        return tuple(each for each in self.lines if self._comes(each, others))

    def _comes(self, line: Line, others: frozenset[str]) -> bool:
        if line.piece or line.contested or line.stands not in (OWN, COMES_DOWN, UNSAID):
            return False
        if line.part in field_places.NAMING_PARTS:
            return bool(line.on & others)
        if line.part == field_places.HAD_NONE:
            return True
        if line.part not in (field_places.PURPOSE, field_places.HOW_WORKED):
            return False
        nearer = any(
            each.part == line.part
            and not each.piece
            and not each.contested
            and each.stands in (OWN, COMES_DOWN)
            for each in self.lines
        )
        return line.stands != UNSAID or not nearer


@dataclass(frozen=True)
class OfElement:
    """What a request brings for one real element, by its `number`: of its used thing, and the
    models meant, `of`, the `lines` the sketcher is given, those the person `dropped`, and what the
    request before this one brought that this one does not, since it is given `no_longer`, each with
    why; and of each line dropped before, whose drop holds no longer since it is not offered as it
    was, why, `undropped`; beside all that is offered."""

    number: int
    element_id: str
    of: Of | None
    offers: Offers
    lines: tuple[Line, ...]
    dropped: tuple[Line, ...] = ()
    no_longer: tuple[str, ...] = ()
    undropped: tuple[str, ...] = ()

    @property
    def thing(self) -> Mention:
        return self.offers.thing

    @property
    def not_given(self) -> tuple[Line, ...]:
        """What may be brought, and neither is nor was dropped."""
        named = {each.name for each in (*self.lines, *self.dropped)}
        return tuple(each for each in self.offers.lines if each.name not in named)
