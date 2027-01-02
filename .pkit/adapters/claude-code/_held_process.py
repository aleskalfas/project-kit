#!/usr/bin/env python3
"""A process that runs nothing until it is let go (ADR-100 point 2, "Named before it runs").

`_process_gate.py` starts it in place of a command: `_held_process.py <descriptor> <word>…`.
It waits on the descriptor, a pipe's reading end. Let go, by one byte, it becomes the
command, under the same process id and start time, so the name its caller wrote down is the
command's. Where the pipe closes first, it exits and never runs the command.
"""

from __future__ import annotations

import os
import sys

#: The exits for a pipe that closed first, and for a command that could not be run, as a
#: shell gives the second.
NOT_LET_GO = 125
NOT_FOUND = 127


def main() -> int:
    descriptor, command = int(sys.argv[1]), sys.argv[2:]
    let_go = os.read(descriptor, 1)
    os.close(descriptor)
    if not let_go:
        return NOT_LET_GO
    try:
        os.execvpe(command[0], command, os.environ)
    except OSError as exc:
        print(f"{command[0]}: {exc.strerror or exc}", file=sys.stderr)
    return NOT_FOUND


if __name__ == "__main__":
    sys.exit(main())
