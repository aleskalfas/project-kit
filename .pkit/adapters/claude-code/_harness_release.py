"""The harness the runner (`run-agent.py`) starts: where it lies, which release it is, and
the plugins built into that release, which a run held by its own settings switches off.

Standard library only, and Python 3.9's, as the runner.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess

from _run_answer import Refused

#: The harness's command line.
HARNESS = "claude"

#: The longest the runner waits for the harness's version. It counts against the run's
#: limit.
VERSION_SECONDS = 30

#: How the harness prints its version: the first `X.Y.Z` of `claude --version`.
VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)")

#: The plugins built into Claude Code 2.1.337, on which later releases build.
_BUILTIN_PLUGINS_2_1_337 = (
    "cc-plugin-agents-md",
    "cc-plugin-diff",
    "cc-plugin-easel",
    "cc-plugin-plugin-authoring",
    "cc-plugin-privacy",
    "cc-plugin-telemetry",
    "cc-plugin-verbs",
    "cc-plugin-you-should-know",
)

#: The plugins built into the harness, by the release they are declared from: a
#: confined run's settings switch off those of the latest release at or below
#: the harness's, and none below the first. A release that adds one still ends
#: every run at its start report until it is declared here (ADR-066 point 9).
#: A built-in plugin may load only in some sessions, as `cc-plugin-easel` does
#: only under a claude.ai subscription sign-in, so one `claude plugin list`
#: omits it. So the list holds those the harness's documentation names as
#: switchable too, beside the ones a session lists, `cc-plugin-you-should-know`
#: off by its own default among them. Each release's list is whole, since the
#: latest one alone is switched off.
BUILTIN_PLUGINS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("2.1.337", _BUILTIN_PLUGINS_2_1_337),
    ("2.1.353", (*_BUILTIN_PLUGINS_2_1_337, "cc-plugin-flag", "cc-plugin-flag-gate")),
)

#: The marketplace a built-in plugin's id names: `<name>@builtin`.
BUILTIN_MARKETPLACE = "builtin"


def find_harness(env: dict[str, str]) -> str:
    """The harness on the runner's PATH, made absolute. A relative PATH entry
    gives a relative path, found from the runner's folder: keep that one, not
    one the run's folder holds."""
    harness = shutil.which(HARNESS, path=env.get("PATH"))
    if harness is None:
        raise Refused(f"the `{HARNESS}` command line is not on PATH")
    return os.path.abspath(harness)


def harness_version(
    harness: str, env: dict[str, str], cwd: str, timeout: float = VERSION_SECONDS
) -> tuple[int, int, int]:
    """The harness's version, as `claude --version` prints it."""
    try:
        done = subprocess.run(
            [harness, "--version"],
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=max(timeout, 1),
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise Refused(f"`{HARNESS} --version` could not be read: {exc}") from None
    version = version_of(done.stdout.decode("utf-8", errors="replace"))
    if done.returncode != 0 or version is None:
        raise Refused(f"`{HARNESS} --version` printed no version (exit {done.returncode})")
    return version


def version_of(text: str) -> tuple[int, int, int] | None:
    match = VERSION.search(text)
    if match is None:
        return None
    major, minor, patch = (int(part) for part in match.groups())
    return (major, minor, patch)


def builtin_plugins(version: tuple[int, int, int]) -> tuple[str, ...]:
    """The plugins built into the harness at *version*, as `BUILTIN_PLUGINS`
    declares them: those of the latest release at or below it, and none below
    the first."""
    reached = [
        (start, names)
        for release, names in BUILTIN_PLUGINS
        for start in [version_of(release)]
        if start is not None and start <= version
    ]
    return max(reached)[1] if reached else ()


def plugins_off(version: tuple[int, int, int]) -> dict[str, bool]:
    """Each plugin built into the harness's *version*, by its id, switched off."""
    return {f"{name}@{BUILTIN_MARKETPLACE}": False for name in builtin_plugins(version)}
