"""How the probe of a confined run clears up as it ends (`probe-confined-run.py`).

A signal that asks a Python program to stop ends it at once, past every `finally`,
save `SIGINT`. The probe holds a file that may carry the harness's sign-in, so it
turns each such signal into an exit that clears up first.
"""

from __future__ import annotations

import contextlib
import signal
from collections.abc import Iterator
from typing import Any

#: The signals that ask the probe to stop: Ctrl-C, a plain `kill`, a closed
#: terminal, and Ctrl-\\.
STOPS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGQUIT)


@contextlib.contextmanager
def cleared_up() -> Iterator[contextlib.ExitStack]:
    """Run what the body registers on the stack given, the last registered first,
    however the body ends, a signal of `STOPS` included, which exits with 128 and
    its number. Once the body has ended, a further one is ignored, so none cuts the
    clearing up short. One ignored from the start stays ignored, as `nohup` has it."""
    taken: dict[signal.Signals, Any] = {}

    def ignore_stops() -> None:
        for signum in taken:
            signal.signal(signum, signal.SIG_IGN)

    def asked_to_stop(signum: int, _frame: object) -> None:
        ignore_stops()
        raise SystemExit(128 + signum)

    try:
        with contextlib.ExitStack() as clearing:
            try:
                for signum in STOPS:
                    handler = signal.getsignal(signum)
                    if handler is not signal.SIG_IGN:
                        taken[signum] = handler
                        signal.signal(signum, asked_to_stop)
                yield clearing
            finally:
                ignore_stops()
    finally:
        for signum, handler in taken.items():
            signal.signal(signum, handler)
