"""The gate each process of a working run passes before it runs anything (ADR-100 point 2).

The runner starts a command held (`_held_process.py`), tells the backbone its id over the
exchange the request names, and lets it go once the backbone answers that the run's caller
wrote its name down. Where the exchange closes first, the process is never let go, and
exits. A confined run has no such caller: its gate is `OPEN`, and holds nothing.

It imports the standard library, Python 3.9's, as the runner.
"""

from __future__ import annotations

import contextlib
import json
import os
import socket
import sys
from collections.abc import Iterator
from pathlib import Path

HELD_PROCESS = Path(__file__).resolve().parent / "_held_process.py"

#: The longest answer the backbone gives.
_LINE_LIMIT = 64 * 1024


class CallerGone(Exception):
    """Nobody names the process: the exchange closed, or answered something else."""


class Held:
    """One command as it is started: its words, the descriptors it inherits, and what lets
    it go."""

    def __init__(self, argv: list[str], descriptors: tuple[int, ...] = ()) -> None:
        self.argv = argv
        self.descriptors = descriptors

    def let_go(self, what: str, pid: int) -> None:
        """Let the process *pid*, the run's *what*, run. Raises `CallerGone`."""


class _Waiting(Held):
    """A command held on a pipe until the backbone answers."""

    def __init__(self, argv: list[str], reading: int, writing: int, exchange: socket.socket):
        words = [sys.executable, "-I", str(HELD_PROCESS), str(reading), *argv]
        super().__init__(words, (reading,))
        self._writing = writing
        self._exchange = exchange

    def let_go(self, what: str, pid: int) -> None:
        try:
            told = json.dumps({"what": what, "pid": pid}).encode("utf-8") + b"\n"
            self._exchange.sendall(told)
            answered = json.loads(_line(self._exchange))
        except (OSError, ValueError) as exc:
            raise CallerGone(f"the run's caller did not name it: {exc}") from None
        if not isinstance(answered, dict) or answered.get("go") is not True:
            raise CallerGone("the run's caller did not let it go")
        os.write(self._writing, b"g")


def _line(exchange: socket.socket) -> bytes:
    """One line the backbone answers with, or what came of it before the exchange closed."""
    line = b""
    while not line.endswith(b"\n") and len(line) < _LINE_LIMIT:
        part = exchange.recv(1)
        if not part:
            break
        line += part
    return line


class Gate:
    """The gate over the exchange *descriptor* names, or one that holds nothing."""

    def __init__(self, descriptor: int | None = None) -> None:
        self._exchange = None if descriptor is None else socket.socket(fileno=descriptor)
        if self._exchange is not None:
            self._exchange.set_inheritable(False)

    @contextlib.contextmanager
    def held(self, argv: list[str]) -> Iterator[Held]:
        """*argv* as it is started. The pipe that holds it closes with the block, so a
        process not let go by then exits."""
        if self._exchange is None:
            yield Held(argv)
            return
        reading, writing = os.pipe()
        try:
            yield _Waiting(argv, reading, writing, self._exchange)
        finally:
            os.close(reading)
            os.close(writing)


#: The gate of a run whose processes nobody names.
OPEN = Gate()
