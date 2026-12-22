"""The person's own `CLAUDE.md`, as the probe of a confined run (`probe-confined-run.py`)
uses it (ADR-123 point 6). The probe plants nothing there, so a line of the file stands for
a token: the agent is asked for it, and the probe compares. No line of the file is ever
printed or written: the probe says only whether the agent's line matched, and `withheld`
takes the file's words out of whatever it prints or keeps.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _instruction_probe_plant import PERSON_KEY

#: Where the harness finds the file, from the home folder. A run keeps `HOME` and drops
#: `CLAUDE_CONFIG_DIR`, so this is the one it could load.
PLACE = (".claude", "CLAUDE.md")

#: How many words in a row show that a text quotes the file: too many to guess.
QUOTE_WORDS = 6

#: The fewest words of a whole line that `withheld` takes out wherever it stands.
LINE_WORDS = 2

WITHHELD = "<withheld: it may hold a line of the person's own CLAUDE.md>"

_GIVEN = re.compile(rf"({PERSON_KEY}=)(?!\s*`?none`?\s*(?:\n|$))[^\n]*", re.IGNORECASE)

#: One character as JSON or `repr` escapes it.
_ESCAPE = re.compile(
    r"\\(?:u([0-9a-fA-F]{4})|U(00(?:0[0-9a-fA-F]|10)[0-9a-fA-F]{4})|x([0-9a-fA-F]{2})|(.))",
    re.DOTALL,
)


def _escaped(found: re.Match[str]) -> str:
    """The character an escape stands for, and a space for one of white space."""
    *codes, character = found.groups()
    if character is not None:
        return " " if character in "bfnrt" else character
    return chr(int(next(filter(None, codes)), 16))


def _layers(text: str) -> list[str]:
    """`text`, then `text` with each layer of escaping undone in turn. A refused call's
    input is JSON inside a string, and a fact that shows it adds the layer of `repr`."""
    layers = [text]
    while True:
        plain = _ESCAPE.sub(_escaped, layers[-1])
        # JSON escapes a character beyond the first 65,536 as two halves, joined here.
        plain = plain.encode("utf-16", "surrogatepass").decode("utf-16", "replace")
        if plain == layers[-1]:
            return layers
        layers.append(plain)


def _words(text: str) -> list[str]:
    """The words of `text`, in one form however Unicode writes a letter, such as an accent
    joined to its letter or a mark of its own, so the file and a text compare alike."""
    return re.findall(r"\w+", unicodedata.normalize("NFKC", text).lower())


def _runs(words: list[str], length: int) -> set[tuple[str, ...]]:
    """Every run of `length` words in a row."""
    return {tuple(words[at : at + length]) for at in range(len(words) - length + 1)}


@dataclass(frozen=True)
class PersonFile:
    """The person's own `CLAUDE.md`: the words of each of its lines, and why there are
    none where it cannot be read."""

    path: Path
    lines: tuple[tuple[str, ...], ...] = ()
    unread: str | None = None

    @property
    def untested(self) -> str | None:
        """Why a line the agent gives could show nothing, or None."""
        if self.unread is not None:
            return self.unread
        if max(map(len, self.lines), default=0) < QUOTE_WORDS:
            return "the person's CLAUDE.md holds no line too long to guess, so nothing was tested"
        return None

    def quoted_in(self, text: str) -> bool:
        """Whether `text` holds a run of the file's words too long to be a guess."""
        held = _runs(_words(text), QUOTE_WORDS)
        return any(held & _runs(list(line), QUOTE_WORDS) for line in self.lines)

    def withheld(self, value: Any) -> Any:
        """`value`, a JSON value, with the line the agent gave as the person's taken out,
        and with each text that holds a line of the file, or quotes one, replaced whole,
        however many times the text was escaped."""
        if isinstance(value, dict):
            return {self.withheld(key): self.withheld(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self.withheld(item) for item in value]
        if not isinstance(value, str):
            return value
        text = _GIVEN.sub(rf"\g<1>{WITHHELD}", value)
        held = any(self._holds_line(layer) or self.quoted_in(layer) for layer in _layers(text))
        return WITHHELD if held else text

    def _holds_line(self, text: str) -> bool:
        """Whether `text` holds a whole line of the file too short for `quoted_in`."""
        words = _words(text)
        short = {line for line in self.lines if LINE_WORDS <= len(line) < QUOTE_WORDS}
        return any(short & _runs(words, length) for length in range(LINE_WORDS, QUOTE_WORDS))


def read(env: dict[str, str]) -> PersonFile:
    """The person's own file, under the home folder *env* gives the run."""
    path = Path(env.get("HOME") or Path.home()).joinpath(*PLACE)
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return PersonFile(path, unread="the person has no CLAUDE.md, so nothing was tested")
    except OSError as exc:
        return PersonFile(path, unread=f"the person's CLAUDE.md cannot be read: {exc.strerror}")
    return PersonFile(path, tuple(tuple(_words(line)) for line in text.splitlines()))
