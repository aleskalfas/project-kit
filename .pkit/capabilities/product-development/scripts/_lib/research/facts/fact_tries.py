"""What earlier runs came to on the passages a reading has left (DEC-015 points 3 and 8), so that no
later call reads one again as it was, and none for ever: how large a file may still be that holds
it, once one was too much for its run; how often a run on it alone was cut off by its time; and how
often an answer from it was dropped for its quote. It is kept in the agent workspace, for each real
thing and kind of questions, and holds only while the passage's words and the questions stay the
same. Each change is made to what the file holds then, under a lock, since two calls may run at
once."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from _lib.common import writes
from _lib.common.writes import Refused
from _lib.research.facts import fact_left
from _lib.research.facts.fact_passages import Passage
from _lib.research.facts.fact_questions import Thing
from _lib.research.facts.fact_readings import Reading

_FILE = "tries.json"

#: How often a run on a passage alone may be cut off by its time before the passage is given up on.
_CUTS = 2
#: How often a passage is read again for the quote of an answer.
_QUOTES = 1


@dataclass(frozen=True)
class Try:
    """What earlier runs came to on one passage: `of`, the words and the questions it is of; the
    most bytes the next file that holds it may have, None where no file was too much; how often a
    run on it alone was `cut` off; and how often it was left to read again for a quote."""

    of: str
    most: int | None = None
    cut: int = 0
    quotes: int = 0


_Key = tuple[str, str, str]


class Tries:
    """What earlier runs came to on the passages of `product`, kept with each change. Raises Refused
    where the file that says so cannot be read, since what it kept from being read again would be
    paid for again."""

    def __init__(self, root: Path, product: str) -> None:
        self._root = root
        self._product = product
        self._held = self._read()

    def most(self, thing: Thing, kind: str, passage: Passage) -> int | None:
        """The most bytes the next file with `passage` may have, None where no file was too much."""
        return self._of(thing.key, kind, thing.asked[kind], passage).most

    def given_up(self, thing: Thing, kind: str, passage: Passage) -> bool:
        """Whether no run is asked for `passage` under the yes that stands, since one on it alone
        never ended."""
        return self._of(thing.key, kind, thing.asked[kind], passage).cut >= _CUTS

    def quote_left(self, thing: Thing, kind: str, passage: Passage) -> bool:
        """Whether `passage` may still be read again for the quote of an answer."""
        return self._of(thing.key, kind, thing.asked[kind], passage).quotes < _QUOTES

    def cut_off(self, things: Iterable[Thing], passages: tuple[Passage, ...], most: int) -> None:
        """Keep that a run for `things` on a file of `passages` was cut off by its time, so that the
        next that holds one of them has `most` bytes at the most."""
        alone = len(passages) == 1
        with self._changing():
            for thing in things:
                for kind, questions in thing.asked.items():
                    for each in passages:
                        before = self._of(thing.key, kind, questions, each)
                        self._held[thing.key, kind, each.slug] = replace(
                            before, most=most, cut=before.cut + alone
                        )

    def came(
        self, parts: Iterable[Reading], passages: tuple[Passage, ...], most: int | None
    ) -> None:
        """Keep what a run on a file of `passages` left to read again, by the `parts` of the
        readings it came to: in files of `most` bytes at the most where this one was too much for
        it, and else, None, for the quote of an answer."""
        with self._changing():
            for part in parts:
                for kind, questions in part.asked.items():
                    for each in passages:
                        before = self._of(part.key, kind, questions, each)
                        self._held.pop((part.key, kind, each.slug), None)
                        if each.slug in part.again.get(kind, ()):
                            self._held[part.key, kind, each.slug] = (
                                replace(before, quotes=before.quotes + 1)
                                if most is None
                                else replace(before, most=most)
                            )

    def try_again(self, things: Iterable[Thing], passages: Iterable[Passage]) -> None:
        """Have each of `passages` that was given up on be read for `things` again, as often as at
        first, since the person gave a new yes: what cut its runs off may have been the network."""
        held = tuple(passages)
        with self._changing():
            for thing in things:
                for kind in thing.asked:
                    for each in held:
                        if self.given_up(thing, kind, each):
                            key = (thing.key, kind, each.slug)
                            self._held[key] = replace(self._held[key], cut=0)

    def _of(self, key: str, kind: str, questions: Iterable[str], passage: Passage) -> Try:
        asked = "\n".join((passage.fingerprint, *questions))
        of = hashlib.sha256(asked.encode("utf-8")).hexdigest()[:16]
        found = self._held.get((key, kind, passage.slug))
        return found if found is not None and found.of == of else Try(of)

    @contextmanager
    def _changing(self) -> Iterator[None]:
        """Have the block change what the file holds now, and keep it, while no other call can."""
        with fact_left.locked(self._root, self._product):
            self._held = self._read()
            yield
            self._write()

    @property
    def _path(self) -> Path:
        return fact_left.folder(self._root, self._product) / _FILE

    def _read(self) -> dict[_Key, Try]:
        try:
            entries = json.loads(self._path.read_text(encoding="utf-8"))
            return {
                (str(key), str(kind), str(slug)): Try(**each) for key, kind, slug, each in entries
            }
        except FileNotFoundError:
            return {}
        except (OSError, ValueError, TypeError) as exc:
            rel = self._path.relative_to(self._root).as_posix()
            raise Refused(
                f"`{rel}`, which says what earlier runs came to, cannot be read: {exc}. Once it is "
                f"removed, a passage no run could read is tried again"
            ) from exc

    def _write(self) -> None:
        if not self._held:
            self._path.unlink(missing_ok=True)
            return
        entries = [[*key, asdict(each)] for key, each in self._held.items()]
        text = json.dumps(entries, ensure_ascii=False, indent=1)
        writes.write_whole(self._path, text.encode("utf-8"))
