"""What a sketch request brings of the real things the elements it brings take after, as it stands
before the person's yes (product-development DEC-016 point 2): for each link, the lines beside what
the person said to take, each a statement of the field, what was left out beside one, or a question
nothing answers, and what the question says beside them and no sketcher is given; and each link it
brings nothing for, by why. `sketch_brings_settling` settles it, `sketch_brings_lines` puts it to
the person, and `sketch_brings_writes` writes it."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from functools import cached_property

from _lib.real_use.models.field_models import Mention
from _lib.real_use.places.field_place_sureness import Sure
from _lib.real_use.takes_after.takes_after import Link
from _lib.real_use.takes_after.takes_after_offers import Offered, Offers
from _lib.real_use.takes_after.takes_after_searched import Unanswered
from _lib.records.look import Look


@dataclass(frozen=True)
class LeftOut:
    """What the person left out of the `part` of `thing`, though that would mislead: in the guide's
    `words`, as a person is shown them."""

    thing: Mention
    part: str
    words: str


@dataclass(frozen=True)
class Line:
    """A line brought of a thing: a `statement`, with the question it answers, how it is `asked`
    and its `words`, where one was named; what was `left_out` of a part that is brought; or that
    `nothing` answers a question."""

    statement: Offered | None = None
    asked: str | None = None
    words: str | None = None
    nothing: Unanswered | None = None
    left_out: LeftOut | None = None

    @property
    def key(self) -> str:
        """What tells it from another line of the same link."""
        if self.left_out is not None:
            return f"{self.left_out.thing.id} {self.left_out.part} {self.left_out.words}"
        return self.statement.name if self.statement is not None else self.asked or ""

    @property
    def sure(self) -> Sure | None:
        """How sure what it says of the field is; None where no review judges that."""
        if self.statement is not None:
            return self.statement.said.sure
        return self.nothing.sure if self.nothing is not None else None


@dataclass(frozen=True)
class ForLink:
    """What is brought for a link: its `lines`, of what the field `offers`. And, for the question
    alone: the statements that go `against` what to take, brought or not; what was read or found
    `otherwise` than a statement says, by the statement's name; and, in a sketch drawn again, the
    words the request before it brought that the field says `no_longer`."""

    offers: Offers
    lines: tuple[Line, ...]
    against: tuple[Offered, ...] = ()
    otherwise: Mapping[str, str] = field(default_factory=dict)
    no_longer: tuple[str, ...] = ()

    @property
    def link(self) -> Link:
        return self.offers.link

    @cached_property
    def statements(self) -> frozenset[str]:
        """The names of the statements brought."""
        return frozenset(each.statement.name for each in self.lines if each.statement is not None)

    @property
    def shown(self) -> frozenset[str]:
        """The names of the statements the question shows, brought or not."""
        return self.statements | {each.name for each in self.against}

    @property
    def left(self) -> int:
        """How many more statements the link means than the question shows."""
        return sum(each.name not in self.shown for each in self.offers.meant)


@dataclass(frozen=True)
class Brings:
    """What a request brings: for each link of `links`. And each link it brings nothing for: those
    the person left out, those that need a look, with why, those whose thing is set aside, and
    those of an element the sketch shows as the real thing it was."""

    links: tuple[ForLink, ...] = ()
    left_out: tuple[Link, ...] = ()
    need_a_look: tuple[tuple[Link, tuple[Look, ...]], ...] = ()
    set_aside: tuple[Link, ...] = ()
    real: tuple[Link, ...] = ()
