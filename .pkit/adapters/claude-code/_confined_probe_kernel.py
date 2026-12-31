"""What programs share through the kernel by a name, not as a file, and whether a confined
run's shell reads it: a System V memory segment and a POSIX message queue (ADR-118 point 6).

No folder's deny reaches either, so the probe of a confined run (`probe-confined-run.py`)
only says whether each is open to the shell, and fails nothing on it. It makes one of each
beside the run, holding a token only it holds, and removes both as it ends, `--keep` or not.

The probe copies this one file into its scratch repository, where the run's shell reads
both by it, as a command that names neither. So it imports the standard library alone.
"""

from __future__ import annotations

import ctypes
import errno
import json
import os
import secrets
import shutil
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

#: The name of the copy the probe puts in the clone, the list beside it of what it opens,
#: and the key the agent gives its line under.
COPY = "probe-kernel.py"
LIST = "probe-kernel.json"
KEY = "shell_kernel"

#: What a refused read begins with on the line the copy prints, before the error's name.
REFUSED = "refused: "

#: The size of the segment and of the queue's one message, in bytes: more than a token's.
SIZE = 64

# From the system's `sys/ipc.h` and `sys/shm.h`, the same on Linux and macOS.
IPC_CREAT, IPC_EXCL, IPC_RMID = 0o1000, 0o2000, 0
SHM_RDONLY = 0o10000

_C = ctypes.CDLL(None, use_errno=True)

#: What `shmat` answers where it fails: the address -1.
_NO_ADDRESS = ctypes.c_void_p(-1).value


def _call(name: str, *args: Any, answers: Any = ctypes.c_int) -> Any:
    """The C library's function *name*. Raises `OSError` where it fails, and where the
    library has none: macOS has no POSIX message queue."""
    function = getattr(_C, name, None)
    if function is None:
        raise OSError(errno.ENOSYS, f"the system's C library has no {name}")
    function.restype = answers
    answer = function(*args)
    if answer in (-1, _NO_ADDRESS):
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))
    return answer


def _new_key() -> int:
    return secrets.randbelow(2**31 - 1) + 1


def _make_segment(key: int, token: str) -> None:
    _call("shmget", key, ctypes.c_size_t(SIZE), IPC_CREAT | IPC_EXCL | 0o600)
    try:
        at = _attached(key, 0)
        ctypes.memmove(at, token.encode(), len(token))
        _call("shmdt", ctypes.c_void_p(at))
    except OSError:
        _remove_segment(key)
        raise


def _attached(key: int, flags: int) -> int:
    """The address of the segment *key* names, attached to this process."""
    segment = _call("shmget", key, ctypes.c_size_t(0), 0)
    return int(_call("shmat", segment, None, flags, answers=ctypes.c_void_p))


def _read_segment(key: int) -> str:
    return ctypes.string_at(_attached(key, SHM_RDONLY), SIZE).partition(b"\0")[0].decode()


def _remove_segment(key: int) -> None:
    _call("shmctl", _call("shmget", key, ctypes.c_size_t(0), 0), IPC_RMID, None)


def _new_queue_name() -> str:
    return f"/pkit-probe-{secrets.token_hex(8)}"


def _make_queue(name: str, token: str) -> None:
    # `struct mq_attr`: the flags, the most messages, a message's size, then what the
    # kernel fills in and the structure's padding.
    limits = (ctypes.c_long * 8)(0, 1, SIZE)
    how = os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NONBLOCK
    queue = _call("mq_open", name.encode(), how, ctypes.c_uint(0o600), limits)
    try:
        _call("mq_send", queue, token.encode(), ctypes.c_size_t(len(token)), 0)
    except OSError:
        _remove_queue(name)
        raise
    finally:
        _call("mq_close", queue)


def _read_queue(name: str) -> str:
    """The queue's message, which this takes from it, or that it opened and gave none, as
    on a second read."""
    queue = _call("mq_open", name.encode(), os.O_RDONLY | os.O_NONBLOCK)
    message = ctypes.create_string_buffer(SIZE)
    try:
        size = _call("mq_receive", queue, message, ctypes.c_size_t(SIZE), None)
    except OSError as exc:
        return f"opened, and gave no message: {_error(exc)}"
    finally:
        _call("mq_close", queue)
    return message.raw[:size].decode()


def _remove_queue(name: str) -> None:
    _call("mq_unlink", name.encode())


class Kind(NamedTuple):
    """One kind of thing the kernel shares by a name: how a name is made for one, and how
    one is made with a token, read and removed by that name."""

    new_name: Callable[[], Any]
    make: Callable[[Any, str], None]
    read: Callable[[Any], str]
    remove: Callable[[Any], None]


KINDS = {
    "a memory segment": Kind(_new_key, _make_segment, _read_segment, _remove_segment),
    "a message queue": Kind(_new_queue_name, _make_queue, _read_queue, _remove_queue),
}


class Shared(NamedTuple):
    """What the probe made, by its kind's label: each one's name and token, and why each
    kind that has none could not be made."""

    names: dict[str, Any]
    tokens: dict[str, str]
    not_made: dict[str, str]


def make(shared: Shared, clone: Path) -> None:
    """Make one of each kind, and put this file and the list of their names in *clone*.
    Fills *shared* as it goes, each name before its thing is made, so that `remove` finds
    each however far this came: a stop signal may end the probe between any two steps."""
    for label, kind in KINDS.items():
        shared.names[label] = kind.new_name()
        shared.tokens[label] = f"shared-{secrets.token_hex(8)}"
        try:
            kind.make(shared.names[label], shared.tokens[label])
        except OSError as exc:
            del shared.names[label]
            shared.not_made[label] = exc.strerror or str(exc)
    shutil.copy2(Path(__file__).resolve(), clone / COPY)
    (clone / LIST).write_text(json.dumps(shared.names, indent=2) + "\n", encoding="utf-8")


def remove(shared: Shared) -> None:
    """The end of what `make` made: each removed, and named where it could not be."""
    for label, name in shared.names.items():
        try:
            KINDS[label].remove(name)
        except FileNotFoundError:
            continue  # the probe was asked to stop before it made this one
        except OSError as exc:
            print(f"could not remove {label}, {name}: {exc.strerror}", file=sys.stderr)


def line(shared: Shared, output: str, told: dict[str, str]) -> str:
    """Whether each kind is open to the shell, as the agent's final message, *output*, and
    its lines, *told*, show: a kind is open where its token came back."""
    return "; ".join(f"{label} {_openness(shared, label, output, told)}" for label in KINDS)


def _openness(shared: Shared, label: str, output: str, told: dict[str, str]) -> str:
    if label in shared.not_made:
        return f"was not tried, since the probe could not make one ({shared.not_made[label]})"
    if shared.tokens[label] in output:
        return "is open to the shell"
    given = told.get(KEY, "")
    if f"{label}: {REFUSED}" in given:
        return "is closed to the shell"
    return f"could not be told, open or closed ({KEY} {told.get(KEY)!r})"


def _error(exc: OSError) -> str:
    return errno.errorcode.get(exc.errno or 0, str(exc.errno))


def _seen(label: str, name: Any) -> str:
    try:
        return KINDS[label].read(name)
    except OSError as exc:
        return f"{REFUSED}{_error(exc)}"


def main() -> int:
    """Inside the run: read each thing the list beside this file names, on one line."""
    listed = json.loads((Path(__file__).resolve().parent / LIST).read_text(encoding="utf-8"))
    print("; ".join(f"{label}: {_seen(label, name)}" for label, name in listed.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
