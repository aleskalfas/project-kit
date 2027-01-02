"""The exchange that holds each process of a working run until its caller named it
(ADR-100 point 2, "Named before it runs").

The runner starts each process, the harness and each check, held: it runs nothing until it
is let go. The backbone names it, by the name `recorded_processes` gives, tells the run's
caller, and lets it go only once the caller answered that it wrote the name down. Where
the caller is gone first, nothing is let go, and the held process exits. So no process of a
run is ever left that its caller does not name.

Two connected stream sockets carry it, each line one JSON object:

- **caller and backbone.** The caller passes its end's descriptor number. It reads
  `{"event": "run", ...}` once, with the run's id, its clone and its progress file, and
  `{"event": "process", "what": "harness", "name": ...}` for each process, whose name is
  null, with `why`, where the backbone could give none. To each it answers
  `{"go": true}`.
- **backbone and runner.** The runner writes `{"what": "harness", "pid": 123}`, and reads
  `{"go": true}`, or the end of the stream.
"""

from __future__ import annotations

import contextlib
import json
import socket
import struct
import sys
import threading
from collections.abc import Callable, Generator, Mapping
from typing import Any, cast

from project_kit import recorded_processes as rp

#: The longest line either side writes.
LINE_LIMIT = 64 * 1024


#: What asks a socket for the process that made its other end: the level, the option and
#: where its id lies in the answer, on Linux (`SO_PEERCRED`) and on macOS
#: (`LOCAL_PEERPID`).
_PEER = {"linux": (1, 17, 12), "darwin": (0, 2, 4)}


class CallerGone(Exception):
    """The run's caller closed its end of the exchange, or answered nothing it means."""


class Exchange:
    """The caller's end, as the backbone uses it: one question at a time."""

    def __init__(self, descriptor: int) -> None:
        """Take the open socket `descriptor` names. Raises `OSError` where it names none."""
        self._socket = socket.socket(fileno=descriptor)
        if self._socket.type != socket.SOCK_STREAM:
            raise OSError("the exchange is no stream socket")
        self._socket.set_inheritable(False)
        self._reader = self._socket.makefile("rb")

    def tell(self, event: Mapping[str, Any]) -> None:
        """Tell the caller `event`, and wait until it lets the run go on. Raises
        `CallerGone`."""
        try:
            self._socket.sendall(json.dumps(event, sort_keys=True).encode("utf-8") + b"\n")
            answered = self._reader.readline(LINE_LIMIT)
        except OSError as exc:
            raise CallerGone(str(exc)) from exc
        if _line(answered).get("go") is not True:
            raise CallerGone("the run's caller closed its end, or did not let the run go on")

    def caller(self) -> int | None:
        """The id of the process that made the exchange, the run's caller, as the operating
        system gives it, or None where it gives none. A parent's id would not do: a project
        that starts `pkit` through a runner of its toolchain puts that runner between."""
        asked = _PEER.get(sys.platform)
        if asked is None:
            return None
        level, option, size = asked
        try:
            pid = struct.unpack_from("i", self._socket.getsockopt(level, option, size))[0]
        except (OSError, struct.error):
            return None
        return pid if pid > 0 else None

    def close(self) -> None:
        with contextlib.suppress(OSError):
            self._reader.close()
            self._socket.close()


@contextlib.contextmanager
def relayed(exchange: Exchange, name: Callable[[int], rp.Named]) -> Generator[int]:
    """While the block runs, relay each process the runner holds to the run's caller, named
    by `name`. Yields the descriptor the runner inherits as its end.

    Once the caller is gone the runner's end is closed, so what it holds exits, and it
    starts nothing more. The relay never outlives the block: both its ends are closed."""
    ours, runners = socket.socketpair()
    relay = threading.Thread(target=_relay, args=(ours, exchange, name), daemon=True)
    relay.start()
    try:
        yield runners.fileno()
    finally:
        runners.close()
        with contextlib.suppress(OSError):
            ours.shutdown(socket.SHUT_RDWR)
        relay.join(timeout=1)


def _relay(ours: socket.socket, exchange: Exchange, name: Callable[[int], rp.Named]) -> None:
    """Relay until the runner or the caller is gone."""
    with ours, ours.makefile("rb") as reader:
        while True:
            try:
                asked = _line(reader.readline(LINE_LIMIT))
                pid, what = asked.get("pid"), asked.get("what")
                if not isinstance(pid, int) or not isinstance(what, str):
                    return
                named = name(pid)
                exchange.tell(
                    {"event": "process", "what": what, "name": named.name, "why": named.why}
                )
                ours.sendall(b'{"go": true}\n')
            except (OSError, ValueError, CallerGone):
                return


def _line(raw: bytes) -> Mapping[str, Any]:
    """One line of an exchange, or an empty object for anything that is none."""
    try:
        document: Any = json.loads(raw)
    except ValueError:
        return {}
    return cast("Mapping[str, Any]", document) if isinstance(document, Mapping) else {}
