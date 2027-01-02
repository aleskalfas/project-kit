"""What a look found, for the builder and for a program to read
([software-engineering:DEC-022-page-looked-at-in-browser] points 2 and 6).

A report holds the faults the page fails on, what it lists without failing, the pictures it
saved and how long the run took. Its outcome is one of `OUTCOMES`: `passed` with no fault,
`failed` with one, and `not-looked-at` where no browser could run, or the look could not go
on, which never counts as passed. `document` gives it in the form the capability's README
states, version `SCHEMA_VERSION`.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

SCHEMA_VERSION = 1

PASSED = "passed"
FAILED = "failed"
NOT_LOOKED_AT = "not-looked-at"
OUTCOMES = (PASSED, FAILED, NOT_LOOKED_AT)

#: The kinds of fault a page fails on.
TEXT_OFF_SIDE = "text-off-side"
SHRUNK_TO_FIT = "shrunk-to-fit"
SCRIPT_ERROR = "script-error"
COVERED = "covered"
MISSING_FILE = "missing-file"

#: What a press did: changed the page, only scrolled it, or changed nothing.
CHANGED = "changed"
SCROLLED = "scrolled"
NOTHING = "nothing"

#: Why a button or a link was not pressed.
HIDDEN = "hidden"
OUTSIDE_WINDOW = "outside-window"
CLIPPED = "clipped"
DISABLED = "disabled"
LEFT_OUT = "left-out"
SAME_ADDRESS = "same-address"
GONE = "gone"
UNREADABLE = "unreadable"
UNSURE = "unsure"
MOVING = "moving"


@dataclass(frozen=True)
class Size:
    """A window a page is looked at in: `name`, its pixels, and whether a finger presses."""

    name: str
    width: int
    height: int
    phone: bool

    @property
    def label(self) -> str:
        return f"{self.name}, {self.width} by {self.height}"

    @property
    def slug(self) -> str:
        return f"{self.width}x{self.height}"


#: A narrow phone, a phone held sideways and a computer.
SIZES = (
    Size("phone", 360, 740, True),
    Size("phone held sideways", 780, 340, True),
    Size("computer", 1200, 800, False),
)


@dataclass(frozen=True)
class Fault:
    kind: str
    size: str | None
    text: str


@dataclass(frozen=True)
class Press:
    size: str
    name: str
    outcome: str
    picture: str | None


@dataclass(frozen=True)
class Unpressed:
    size: str
    name: str
    reason: str
    text: str


@dataclass(frozen=True)
class Untried:
    size: str
    links: int
    fields: int
    frames: int


@dataclass(frozen=True)
class Stop:
    """Why the page was not looked at: what stopped the browser and what it said, or what
    stopped the look in a browser that ran."""

    text: str
    sandboxed: bool
    as_root: bool


@dataclass
class Report:
    page: str
    pictures_folder: str
    browser: str = ""
    seconds: float = 0.0
    faults: list[Fault] = field(default_factory=lambda: [])
    presses: list[Press] = field(default_factory=lambda: [])
    unpressed: list[Unpressed] = field(default_factory=lambda: [])
    left_out: dict[str, str] = field(default_factory=lambda: {})
    untried: list[Untried] = field(default_factory=lambda: [])
    elsewhere: list[str] = field(default_factory=lambda: [])
    dialogs: list[str] = field(default_factory=lambda: [])
    notes: list[str] = field(default_factory=lambda: [])
    pictures: list[str] = field(default_factory=lambda: [])
    stop: Stop | None = None

    @property
    def outcome(self) -> str:
        if self.stop is not None:
            return NOT_LOOKED_AT
        return FAILED if self.faults else PASSED

    def document(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "page": self.page,
            "outcome": self.outcome,
            "seconds": round(self.seconds, 1),
            "browser": self.browser,
            "pictures_folder": self.pictures_folder,
            "pictures": list(self.pictures),
            "faults": [vars(fault) for fault in self.faults],
            "presses": [vars(press) for press in self.presses],
            "not_pressed": [vars(item) for item in self.unpressed],
            "left_out": [{"name": n, "reason": r} for n, r in self.left_out.items()],
            "untried": [vars(item) for item in self.untried],
            "elsewhere": list(self.elsewhere),
            "dialogs": list(self.dialogs),
            "notes": list(self.notes),
            "stopped": None if self.stop is None else vars(self.stop),
        }

    def text(self) -> str:
        lines = [f"{self.page}: {_OUTCOME_WORDS[self.outcome]}, in {duration(self.seconds)}"]
        if self.stop is not None:
            lines += _stopped_lines(self.stop)
            return "\n".join(lines)
        lines += _section("Faults, each of which fails the page", [_fault(f) for f in self.faults])
        lines += _section(
            "Presses that changed nothing, or only scrolled",
            [
                f"{p.size}: {p.name!r} {_PRESS_WORDS[p.outcome]}"
                for p in self.presses
                if p.outcome != CHANGED
            ],
        )
        lines += _section("Not pressed", [f"{u.size}: {u.name!r} {u.text}" for u in self.unpressed])
        lines += _section(
            "Left out by name", [f"{name!r}: {reason}" for name, reason in self.left_out.items()]
        )
        lines += _section(
            "Untried",
            [
                f"{u.size}: {u.links} other links and {u.fields} fields, untried;"
                f" {u.frames} frames, whose content was not looked at"
                for u in self.untried
            ],
        )
        lines += _section(
            "Outside addresses asked for, refused, without which the page was seen",
            self.elsewhere,
        )
        lines += _section("Dialogs the page opened, each accepted", self.dialogs)
        lines += _section("Notes", self.notes)
        lines += _section(
            f"Pictures, in {self.pictures_folder}, to open and look at", self.pictures
        )
        return "\n".join(lines)


def duration(seconds: float) -> str:
    """A run's length in words, such as `2 min 5 s`."""
    whole = round(seconds)
    minutes, rest = divmod(whole, 60)
    return f"{minutes} min {rest} s" if minutes else f"{rest} s"


_OUTCOME_WORDS = {
    PASSED: "passed",
    FAILED: "failed",
    NOT_LOOKED_AT: "not looked at",
}

_PRESS_WORDS = {SCROLLED: "only scrolled the page", NOTHING: "changed nothing"}


def _fault(fault: Fault) -> str:
    return f"{fault.size}: {fault.text}" if fault.size else fault.text


def _section(title: str, items: Sequence[str]) -> list[str]:
    if not items:
        return []
    return ["", f"{title}:", *(f"  - {item}" for item in items)]


def _stopped_lines(stop: Stop) -> list[str]:
    lines = ["", stop.text]
    if stop.as_root:
        lines.append(
            "The browser runs as root here, and so refuses to start with its own sandbox on,"
            " which the look never turns off."
        )
    elif stop.sandboxed:
        lines.append("A sandbox around this session stopped the browser.")
    lines.append(
        "Report the page as not looked at, and why. Ask whoever started you to look at it,"
        " or to tell the person before they open the page."
    )
    return lines
