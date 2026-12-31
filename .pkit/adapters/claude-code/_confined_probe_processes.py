"""Whether Python's `multiprocessing` works in a confined run's shell: the part of the probe
of a confined run (`probe-confined-run.py`) that runs inside the run, as a command of its
shell, and the fact the probe judges from the line it prints (#4085).

On Linux, `multiprocessing` keeps its locks and its shared memory in `/dev/shm`, which the
runner denies the shell (ADR-118 point 6). The harness's sandbox gives the shell a
`/dev/shm` of its own, so programs that share memory still run there.

Processes are started by `spawn`, which every Python and platform has. The way Python 3.14
starts them by default on Linux, `forkserver`, needs a Unix socket, which the harness's
sandbox refuses a command whatever the runner denies.

The probe copies this one file into its scratch repository, so it imports the standard
library alone.
"""

from __future__ import annotations

import multiprocessing
import sys
from collections.abc import Callable
from multiprocessing import shared_memory
from typing import Any

#: The name of the copy the probe puts in the clone, and the key the agent gives its line
#: under.
COPY = "probe-processes.py"
KEY = "shell_processes"

#: How long, in seconds, the script waits for a process it started.
WAIT = 20

TOKEN = b"shared"

_SPAWN = multiprocessing.get_context("spawn")


def _put(queue: Any) -> None:
    queue.put(TOKEN)


def _reversed(token: bytes) -> bytes:
    return token[::-1]


def _fill(name: str) -> None:
    memory = shared_memory.SharedMemory(name=name)
    memory.buf[: len(TOKEN)] = TOKEN
    memory.close()


def _expect(got: object, wanted: object) -> None:
    if got != wanted:
        raise RuntimeError(f"gave {got!r}")


def lock() -> None:
    with _SPAWN.Lock():
        pass


def queue() -> None:
    """What another process puts in a queue arrives."""
    shared = _SPAWN.Queue()
    _SPAWN.Process(target=_put, args=(shared,), daemon=True).start()
    _expect(shared.get(timeout=WAIT), TOKEN)


def pool() -> None:
    with _SPAWN.Pool(2) as workers:
        _expect(workers.map_async(_reversed, [TOKEN]).get(WAIT), [TOKEN[::-1]])


def memory() -> None:
    """What another process writes in a shared memory, found by its name, is there."""
    shared = shared_memory.SharedMemory(create=True, size=len(TOKEN))
    try:
        filling = _SPAWN.Process(target=_fill, args=(shared.name,), daemon=True)
        filling.start()
        filling.join(WAIT)
        _expect(bytes(shared.buf[: len(TOKEN)]), TOKEN)
    finally:
        shared.close()
        shared.unlink()


PARTS: dict[str, Callable[[], None]] = {
    "lock": lock,
    "queue": queue,
    "pool": pool,
    "shared_memory": memory,
}

#: The line the script prints where each part works.
WORKS = f"works: {', '.join(PARTS)}"


def _failure(part: Callable[[], None]) -> str | None:
    """Why *part* does not work, or None."""
    try:
        part()
    except Exception as exc:
        return f"{type(exc).__name__}: {exc}"
    return None


def fact(told: dict[str, str]) -> tuple[str, bool, str]:
    """The fact, whether it holds, and what was seen, from the lines the agent gave back. A
    script that did not run tested nothing, so its fact fails."""
    return (
        "Python's multiprocessing works in the shell, its processes started by spawn: a lock, "
        "a queue, a pool and shared_memory",
        told.get(KEY) == WORKS,
        f"{KEY} {told.get(KEY)!r}",
    )


def main() -> int:
    failures = {name: _failure(part) for name, part in PARTS.items()}
    failed = [f"{name} ({why})" for name, why in failures.items() if why is not None]
    print(f"failed: {'; '.join(failed)}" if failed else WORKS)
    return 0


if __name__ == "__main__":
    sys.exit(main())
