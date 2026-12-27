"""How the capability's scripts reach the backbone: `pkit`, run through one function, `_run`, looked
up when called, so a test answers every call in its own process by replacing it alone (ADR-057 point
1). Standard library only."""

from __future__ import annotations

import contextlib
import subprocess
from collections.abc import Sequence
from typing import Any

#: Once asked to stop, how long `pkit` has to stop what it started before it is killed, in seconds.
STOPPING = 5.0


def run(argv: Sequence[str], **options: Any) -> subprocess.CompletedProcess[Any]:
    """Run `pkit` with `argv`, its first word `pkit`, and `subprocess.run`'s `options`. With a
    `timeout`, a `pkit` that has not ended by then is asked to stop, so that it stops what it
    started, such as an agent; the error raised is `subprocess.run`'s."""
    return _run(argv, **options)


def _run(
    argv: Sequence[str], *, timeout: float | None = None, **options: Any
) -> subprocess.CompletedProcess[Any]:
    """The one start of a `pkit` process."""
    if timeout is None:
        return subprocess.run(argv, **options)
    given = options.pop("input", None)
    if options.pop("capture_output", False):
        options.update(stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    check = options.pop("check", False)
    with subprocess.Popen(argv, stdin=subprocess.PIPE, **options) as process:
        try:
            out, err = process.communicate(given, timeout=timeout)
        except BaseException:
            _stop(process)
            raise
    done = subprocess.CompletedProcess(argv, process.returncode, out, err)
    if check:
        done.check_returncode()
    return done


def _stop(process: subprocess.Popen[Any]) -> None:
    with contextlib.suppress(ProcessLookupError):  # it ended meanwhile
        process.terminate()
    try:
        process.wait(STOPPING)
    except subprocess.TimeoutExpired:
        process.kill()
