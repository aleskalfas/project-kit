"""The sandbox a working run's checks run in, with no harness (ADR-073 point 5, ADR-120
point 4, ADR-134 point 2).

Each check runs through the sandbox runtime Claude Code builds its own shell's sandbox
with, `srt`, installed apart from it, under the run's rules for writes, reads and hosts.
The runtime's own exit says nothing of a check: a command inside the sandbox runs the
check and writes its exit to a result file, named afresh, in the run's folder. So a
sandbox that does not start reads as a check that did not run.

It imports the standard library, Python 3.9's, as the runner.
"""

from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from types import ModuleType
from typing import Any, NamedTuple

import _process_gate as process_gate
import _temp_link as temp_link

RUNTIME = "srt"
VERSION = re.compile(r"\d+\.\d+\.\d+")
VERSION_SECONDS = 30

#: How long the runtime may take to start the sandbox on a command that does nothing.
TRIAL_SECONDS = 60

#: How much of a check's output is kept, from its end.
OUTPUT_BYTES = 64 * 1024

PASSED = "passed"
FAILED = "failed"
TIMED_OUT = "timed-out"
DID_NOT_RUN = "did-not-run"

#: What runs a check inside the sandbox, and writes its exit last. It is passed as code,
#: since the sandbox reads none of the run's own folders.
_INSIDE = """
import json, os, subprocess, sys
result, words = sys.argv[1], sys.argv[2:]
try:
    ended = {"exit": subprocess.run(words).returncode}
except OSError as exc:
    ended = {"error": f"{words[0]}: {exc.strerror or exc}"}
with open(result + ".new", "w", encoding="utf-8") as stream:
    json.dump(ended, stream)
os.replace(result + ".new", result)
"""


class Sandbox(NamedTuple):
    """What each check runs under: the runtime, the folder the run writes, the folder in it
    for the temp files and the results, the hosts, the paths no check reads, its
    environment, and the folder, which no check reads, the runtime's settings go in."""

    runtime: str
    clone: str
    temp: str
    hosts: tuple[str, ...]
    denied: tuple[str, ...]
    env: dict[str, str]
    folder: Path


def find_runtime(env: dict[str, str]) -> str | None:
    """The sandbox runtime on the PATH, made absolute, or None."""
    found = shutil.which(RUNTIME, path=env.get("PATH"))
    return None if found is None else os.path.abspath(found)


def release_of(runtime: str, env: dict[str, str]) -> str | None:
    """The runtime's release, or None where it prints none."""
    try:
        done = subprocess.run(
            [runtime, "--version"],
            env=_runtime_environment(runtime, env),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=VERSION_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    match = VERSION.search(done.stdout.decode("utf-8", errors="replace"))
    return match.group(0) if match and done.returncode == 0 else None


def _runtime_environment(runtime: str, env: dict[str, str]) -> dict[str, str]:
    """*env* with the runtime's folder first on the PATH, where the Node it runs on lies."""
    return {**env, "PATH": os.pathsep.join((os.path.dirname(runtime), env.get("PATH", "")))}


def settings(sandbox: Sandbox) -> dict[str, Any]:
    """The runtime's settings: the run's rules for hosts, reads and writes."""
    return {
        "network": {"allowedDomains": list(sandbox.hosts), "deniedDomains": []},
        "filesystem": {
            "denyRead": list(sandbox.denied),
            "allowWrite": [sandbox.clone],
            "denyWrite": [],
        },
    }


def trial(runner: ModuleType, sandbox: Sandbox) -> str | None:
    """Why the sandbox does not start here, or None: it is started once on a command that
    does nothing (ADR-134 point 1)."""
    check = {"name": "trial", "command": ["true"], "limit_seconds": TRIAL_SECONDS}
    ended = run(runner, sandbox, check, process_gate.OPEN)
    if ended["ending"] == PASSED:
        return None
    said = (ended["reason"] or ended["output"].strip() or ended["ending"]).splitlines()[-1]
    return f"the checks' sandbox, `{RUNTIME}`, does not start: {said}"


def run(
    runner: ModuleType, sandbox: Sandbox, check: dict[str, Any], gate: process_gate.Gate
) -> dict[str, Any]:
    """Run one check, and say how it ended, its output's end with it. Nothing of its own is
    left running that the runner could still reach from here."""
    # The runtime keeps its sockets in the temp folder from outside the sandbox, and an
    # earlier check, or the run, could have left a link there.
    if os.path.realpath(sandbox.temp) != sandbox.temp:
        return ending(check, DID_NOT_RUN, reason="the run's temp folder leads elsewhere")
    result = Path(sandbox.temp) / f"check-{secrets.token_hex(16)}.json"
    path = sandbox.folder / f"{result.stem}.settings.json"
    path.write_text(json.dumps(settings(sandbox)) + "\n", encoding="utf-8")
    # The runner's own Python may lie in the caller's clone, which no check reads.
    python = shutil.which("python3", path=sandbox.env["PATH"]) or sys.executable
    inside = [python, "-I", "-c", _INSIDE, str(result), *check["command"]]
    # The runtime quotes each operand into one shell command, so each goes as its own word.
    argv = [sandbox.runtime, "--settings", str(path), "--", *inside]
    timed_out = False
    with tempfile.TemporaryFile() as output:
        try:
            # On Linux the runtime keeps its sockets in the temp folder, and does not start
            # where that folder's path is too long for one.
            env = _runtime_environment(sandbox.runtime, sandbox.env)
            env["TMPDIR"] = temp_link.make(sandbox.temp)
            process = runner.start_held(
                argv,
                gate,
                f"check {check['name']}",
                cwd=sandbox.clone,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=output,
                stderr=subprocess.STDOUT,
            )
            try:
                process.wait(timeout=check["limit_seconds"])
            except subprocess.TimeoutExpired:
                timed_out = True
                runner.end_harness(process)
                process.wait()
        except (OSError, process_gate.CallerGone) as exc:
            return ending(check, DID_NOT_RUN, reason=str(exc))
        finally:
            temp_link.remove_all()
        said = _end_of(output)
    if timed_out:
        reason = f"it did not end within {check['limit_seconds']} s"
        return ending(check, TIMED_OUT, output=said, reason=reason)
    return _by_result(check, result, said)


def _by_result(check: dict[str, Any], result: Path, said: str) -> dict[str, Any]:
    """How the check ended, by the result file the command inside the sandbox wrote."""
    try:
        handle = os.open(result, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(handle, "rb") as stream:
            told = json.loads(stream.read(4096))
    except (OSError, ValueError):
        reason = "the sandbox did not run it: it left no result"
        return ending(check, DID_NOT_RUN, output=said, reason=reason)
    code = told.get("exit") if isinstance(told, dict) else None
    if type(code) is not int:
        error = told.get("error") if isinstance(told, dict) else None
        reason = error if isinstance(error, str) else "its result cannot be read"
        return ending(check, DID_NOT_RUN, output=said, reason=reason)
    return ending(check, PASSED if code == 0 else FAILED, exit_code=code, output=said)


def ending(
    check: dict[str, Any],
    how: str,
    *,
    exit_code: int | None = None,
    output: str = "",
    reason: str = "",
) -> dict[str, Any]:
    """One check's ending, as the answer carries it."""
    return {
        "name": check["name"],
        "ending": how,
        "exit_code": exit_code,
        "output": output,
        "reason": reason,
    }


def _end_of(output: Any) -> str:
    """The last of what the check wrote, as text nobody vouches for."""
    size = output.seek(0, os.SEEK_END)
    output.seek(max(size - OUTPUT_BYTES, 0))
    return output.read().decode("utf-8", errors="replace")
