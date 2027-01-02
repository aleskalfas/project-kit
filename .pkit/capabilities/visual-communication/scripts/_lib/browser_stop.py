"""What a command that runs the browser says where it stopped, and how to go on
(visual-communication DEC-024 points 6 and 8): a person runs the command, and an agent never takes
it out of a sandbox itself."""

from __future__ import annotations

import sys

from _lib import chromium


def say(stop: chromium.Stopped, left: str) -> None:
    """Say what stopped the browser and how to go on; `left` names what a run leaves."""
    print(f"stopped: {stop}", file=sys.stderr)
    if stop.as_root:
        print(
            "stopped: the browser runs as root, where it refuses to start with its own sandbox "
            "on, and no command turns that sandbox off",
            file=sys.stderr,
        )
    elif stop.sandbox:
        print("stopped: a sandbox stopped the browser", file=sys.stderr)
    print(
        "go on: for a person: run the same command once on a machine with Chrome, outside any "
        "sandbox, such as in your own terminal. It runs the clone's scripts as they stand, with "
        "your rights",
        file=sys.stderr,
    )
    print(
        f"for an agent: ask a person to run it, then read {left} that run leaves. Never take "
        "this command out of the sandbox yourself",
        file=sys.stderr,
    )
