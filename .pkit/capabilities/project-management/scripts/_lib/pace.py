"""A pace: its values, and the settings a seat's state issue holds of one (DEC-082
points 1 and 6, DEC-083).

A pace is the most slots the agent's runs hold at once in one clone: ``off``, which
holds one, a whole number of at least one, or ``max``, which sets no bound.

A seat's pace is a part of the seat's state, folded apart from its holder. Two
setters write it on the seat's state issue: a person, and the seat that directs a
worker. :meth:`Settings.after` is the fold's one step:

- a person's setting stands until a person clears it or sets another, and ends every
  directing seat's setting written before it, for good
- a directing seat's last setting stands until that seat clears it, or a person clears
  it or sets a pace
- an act as a person's from an account that is no user's counts for nothing (DEC-083
  point 1), and a setting whose value does not read counts for nothing and is kept
  apart, for the reader to say so

The settings are kept by the seat that set each, since the state issue does not say
which seat directs this one. :meth:`Settings.counting` takes that seat from the
caller, which reads the topology, and gives the settings that count.

Pure: no GitHub, no file, no configuration.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from dataclasses import dataclass, field, replace

OFF = "off"
MAX = "max"

#: The two setters of a seat's pace. An event's clear names whose setting it ends by
#: the same words.
PERSON = "person"
DIRECTING_SEAT = "directing-seat"
SETTERS = (PERSON, DIRECTING_SEAT)

#: The values, as a refusal names them.
VALUES = f"`{OFF}`, a whole number of at least 1, or `{MAX}`"

# ASCII digits of bounded length, so no value a comment carries can make a reader fail.
_NUMBER = re.compile(r"[1-9][0-9]{0,8}")


@dataclass(frozen=True)
class Pace:
    """One pace: as it is ``written``, and the ``slots`` it allows, None for no bound."""

    written: str
    slots: int | None

    def past(self, other: Pace) -> bool:
        """Whether this pace allows more slots than ``other``."""
        return _bound(self) > _bound(other)


def _bound(pace: Pace) -> float:
    return math.inf if pace.slots is None else pace.slots


def of_text(text: str) -> Pace | None:
    """The pace ``text`` writes, as an event's stamp or a command's argument gives it,
    or None where it does not read."""
    if text == OFF:
        return Pace(OFF, 1)
    if text == MAX:
        return Pace(MAX, None)
    return Pace(text, int(text)) if _NUMBER.fullmatch(text) else None


def of_key(value: object) -> Pace | None:
    """The pace a configuration's ``value`` gives, or None where it does not read: a
    number is written as one, never as text, as the configuration's schema asks."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return Pace(str(value), value) if value >= 1 else None
    return of_text(value) if value in (OFF, MAX) else None


# ---- the settings on a seat's state issue ------------------------------------------


@dataclass(frozen=True)
class Act:
    """One setting or clear, as its event records it. ``value`` is what it sets, as
    written, and None for a clear, whose ``whose`` names the setter whose setting it
    ends. ``seat`` and ``clone`` are the directing seat's, and ``by_user`` whether a
    user's account posted it, which only a person's act needs."""

    setter: str
    value: str | None = None
    whose: str | None = None
    seat: str | None = None
    clone: str | None = None
    by_user: bool = True


@dataclass(frozen=True)
class Setting:
    """A pace a setter set, which stands. ``seat`` is the directing seat that set it,
    None for a person's. ``clone`` is the key of the clone it was written from."""

    pace: Pace
    setter: str
    seat: str | None = None
    clone: str | None = field(default=None, compare=False)


@dataclass(frozen=True)
class Unread:
    """A setting whose value does not read, which counts for nothing."""

    value: str
    setter: str
    seat: str | None = None


@dataclass(frozen=True)
class Counting:
    """The settings of a seat that count, the person's and its directing seat's, and
    those of either that do not read."""

    person: Setting | None = None
    directing: Setting | None = None
    unread: tuple[Unread, ...] = ()


@dataclass(frozen=True)
class Settings:
    """The settings that stand on a seat's state issue: the person's, and the last of
    each seat that set one since a person last did."""

    person: Setting | None = None
    seats: tuple[Setting, ...] = ()
    unread: tuple[Unread, ...] = ()

    def after(self, act: Act) -> Settings:
        """The settings once ``act`` landed: these where it changes nothing."""
        if act.setter == PERSON and act.by_user:
            return self._after_person(act)
        if act.setter == DIRECTING_SEAT and act.seat and act.clone:
            return self._after_seat(act)
        return self

    def _after_person(self, act: Act) -> Settings:
        if act.value is not None:
            pace = of_text(act.value)
            if pace is None:
                return self._with_unread(Unread(act.value, PERSON))
            return Settings(person=Setting(pace, PERSON, clone=act.clone))
        if act.whose == PERSON:
            return replace(self, person=None, unread=self._unread_but(PERSON))
        if act.whose == DIRECTING_SEAT:
            return replace(self, seats=(), unread=self._unread_but(DIRECTING_SEAT))
        return self

    def _after_seat(self, act: Act) -> Settings:
        others = tuple(s for s in self.seats if s.seat != act.seat)
        unread = self._unread_but(DIRECTING_SEAT, act.seat)
        if act.value is None:
            return replace(self, seats=others, unread=unread)
        pace = of_text(act.value)
        if pace is None:
            return self._with_unread(Unread(act.value, DIRECTING_SEAT, act.seat))
        mine = Setting(pace, DIRECTING_SEAT, act.seat, act.clone)
        return replace(self, seats=(*others, mine), unread=unread)

    def _with_unread(self, found: Unread) -> Settings:
        return replace(self, unread=(*self._unread_but(found.setter, found.seat), found))

    def _unread_but(self, setter: str, seat: str | None = None) -> tuple[Unread, ...]:
        """The settings that do not read, but those of ``setter``, of its seat ``seat``
        alone where one is named."""
        return tuple(
            u for u in self.unread if u.setter != setter or (seat is not None and u.seat != seat)
        )

    def counting(self, directing: str | None) -> Counting:
        """The settings that count where ``directing`` names the seat's directing seat,
        and None says that no seat directs it. A setting from any other seat counts for
        nothing."""
        return Counting(
            person=self.person,
            directing=next((s for s in self.seats if s.seat == directing), None),
            unread=tuple(u for u in self.unread if u.setter == PERSON or u.seat == directing),
        )


def fold(acts: Iterable[Act]) -> Settings:
    """The settings that stand once each of ``acts`` landed, in their order."""
    settings = Settings()
    for act in acts:
        settings = settings.after(act)
    return settings


def lowest(ceiling: Pace, counting: Counting) -> tuple[Pace, Setting | None]:
    """The pace that binds, the lowest of ``ceiling`` and the settings that count, and
    the setting it comes from, None for the ceiling. Of two alike, a setting is named
    before the ceiling, and the person's before the directing seat's."""
    binding: Setting | None = None
    for setting in (counting.person, counting.directing):
        if setting is not None and (binding is None or binding.pace.past(setting.pace)):
            binding = setting
    if binding is None or binding.pace.past(ceiling):
        return ceiling, None
    return binding.pace, binding
