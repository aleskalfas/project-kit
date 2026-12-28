"""What the probes that read from several places share (`probe-run-lock.py` and
`probe-session.py`): the files their commands pass each other, their calls of `pkit`, where a
command runs, and the table of what they found.
"""

from __future__ import annotations

import ctypes
import json
import os
import platform
import shlex
import subprocess
import sys
import time
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

CHECKOUT = Path(__file__).resolve().parents[3]

#: How long a `pkit` call may take, the first building the checkout's environment.
PKIT_SECONDS = 180
POLL_SECONDS = 0.2

#: Set in every command a Claude Code session's shell runs, and what names its release there.
SESSION_ENV = "CLAUDECODE"
RELEASE_ENV = "AI_AGENT"

#: A fact's verdict, what it says and what was seen.
Fact = tuple[str, str, str]
PASS, FAIL, NOT_READ = "pass", "FAIL", "not read"


# ---- files the commands share --------------------------------------------------------------


def write_json(path: Path, value: object) -> None:
    """Write `value` whole: a reader finds the file as it was or as it is now."""
    part = path.with_name(path.name + ".part")
    part.write_text(json.dumps(value, sort_keys=True), encoding="utf-8")
    os.replace(part, path)


def read_json(path: Path) -> Any | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def wait_for(ready: Callable[[], Any], seconds: float) -> Any:
    """What `ready` gives once it is true, or its last answer after `seconds`."""
    end = time.monotonic() + seconds
    while True:
        answer = ready()
        if answer or time.monotonic() > end:
            return answer
        time.sleep(POLL_SECONDS)


# ---- calls of pkit -------------------------------------------------------------------------


def default_pkit() -> str:
    """This checkout's own `pkit` where it is the methodology's source, else the installed one."""
    if (CHECKOUT / "pyproject.toml").is_file() and (CHECKOUT / "src" / "project_kit").is_dir():
        return shlex.quote(str(CHECKOUT / ".pkit" / "cli" / "pkit"))
    return "pkit"


def call_pkit(
    pkit: list[str], *args: str, given: str = "", env: Mapping[str, str] | None = None
) -> tuple[str | None, str]:
    """What `pkit` printed, given `given` on its standard input, or None with why."""
    try:
        done = subprocess.run(
            [*pkit, *args],
            cwd=CHECKOUT,
            env=env,
            input=given,
            capture_output=True,
            text=True,
            timeout=PKIT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, str(exc)
    if done.returncode != 0:
        said = done.stderr.strip().splitlines()
        return None, f"exit {done.returncode}: {said[-1] if said else 'no reason given'}"
    return done.stdout.strip(), ""


# ---- where a command runs ------------------------------------------------------------------


def confinement() -> str:
    """Whether the operating system holds this command in a sandbox, as far as it shows."""
    if sys.platform == "darwin":
        try:
            held = ctypes.CDLL(None).sandbox_check(os.getpid(), None, 0)
        except (OSError, AttributeError):
            return "not known"
        return "inside a sandbox" if held else "outside any sandbox"
    try:
        return f"process namespace {os.readlink('/proc/self/ns/pid')}"
    except OSError:
        return "not known"


# ---- the results ---------------------------------------------------------------------------


def machine_line(probe: str, pkit: list[str]) -> str:
    version = call_pkit(pkit, "version")[0] or "pkit of a version not known"
    return (
        f"**{probe}** on {platform.platform()}, {platform.machine()}, "
        f"{time.strftime('%Y-%m-%d')}, with `{version}`"
    )


def table(facts: Iterable[Fact]) -> list[str]:
    return [
        "| Verdict | Fact | Seen |",
        "|---|---|---|",
        *(f"| {verdict} | {fact} | {seen} |" for verdict, fact, seen in facts),
    ]
