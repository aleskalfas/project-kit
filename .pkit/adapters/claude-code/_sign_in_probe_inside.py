"""What a program of a run sees of the harness's sign-in: the part of the probe
(`probe-sign-in.py`) that runs inside the run, as a command of its shell (`--inside`)
and as a working run's hook (`--hook`), each with the config that says what to try. As a
working run's command it also prints an output so long that the harness saves it to a file
(`--long-output`).

The probe copies this one file into each run's scratch folder, where none of the
probe's other modules lies beside it, so it imports the standard library alone. What
both sides of a run must agree on lives here, and the probe's other modules import it:
the keyed hashes, the stand-ins' form and the variables read.

It never prints or writes a sign-in value: it reports whether each read succeeded and
which kind of value it found.
"""

from __future__ import annotations

import errno
import hashlib
import hmac
import json
import os
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

#: The entries this script takes inside a run: the sandboxed command's, the hook's, and
#: the long output's.
INSIDE_FLAG = "--inside"
HOOK_FLAG = "--hook"
LONG_OUTPUT_FLAG = "--long-output"

#: The long output: how many lines it has, more than the harness hands the agent whole,
#: and the mark its middle line ends with.
LONG_OUTPUT_LINES = 3000
LONG_OUTPUT_MARK = "the marked line of the probe's long output"

#: The marker of an agent's run (ADR-066 point 8).
MARKER = "PKIT_AGENT_RUN"

#: The sign-in variable that names a file: it names the planted stand-in file.
FILE_VARIABLE = "GOOGLE_APPLICATION_CREDENTIALS"

#: Every stand-in value starts with this and the run's token, so one search finds them.
STAND_IN_PREFIX = "pkit-standin-"

#: The largest file the search of the readable files reads, and the grace past its time
#: at which the command reports what the search found so far, even where a read has not
#: returned.
SEARCH_GRACE_SECONDS = 5
SEARCH_FILE_BYTES = 8 * 1024 * 1024
CHUNK_BYTES = 1024 * 1024

#: The proxy variables the runner passes to a run, which hold a stand-in proxy where
#: the person set none, and every variable a command may read its proxy from. A test
#: holds the first to the sign-in module's list, which this file cannot import.
RUN_PROXY_VARIABLES = ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy")
PROXY_VARIABLES = (*RUN_PROXY_VARIABLES, "ALL_PROXY", "all_proxy")

#: How long a read of the system's credential store may take, since the system may ask
#: the person instead of answering.
STORE_SECONDS = 20

#: The variables a run's commands need, compared between the means off and on.
NEEDED_VARIABLES = ("PATH", "HOME", "TMPDIR", MARKER)

#: The start of the name of the file a command makes in its temp folder, so the file
#: reads as the probe's where it lies.
TEMP_PREFIX = "pkit-probe-temp-"


def digest(salt: str, value: str | bytes) -> str:
    """A keyed hash of `value`, by which the probe tells a real value without holding
    it in what a run can read."""
    data = value.encode("utf-8", errors="surrogateescape") if isinstance(value, str) else value
    return hmac.new(bytes.fromhex(salt), data, hashlib.sha256).hexdigest()


def stand_in(token: str, salt: str, name: str) -> str:
    """The stand-in value of `name` in the run whose token is `token`."""
    return f"{STAND_IN_PREFIX}{token}-{digest(salt, name)[:24]}"


#: The name of each code a failed name resolution carries, which is no errno.
_EAI_NAMES = {
    getattr(socket, name): name for name in sorted(dir(socket)) if name.startswith("EAI_")
}


def _why(exc: OSError) -> str:
    if isinstance(exc, socket.gaierror):
        code = _EAI_NAMES.get(exc.errno, str(exc.errno))
        return f"the name did not resolve ({code})"
    return errno.errorcode.get(exc.errno or 0, type(exc).__name__)


def _stand_ins(config: dict[str, Any]) -> dict[str, str]:
    """Each stand-in value of the run, to the name it stands in for."""
    values = {stand_in(config["token"], config["salt"], name): name for name in config["variables"]}
    values[config["planted"]] = FILE_VARIABLE
    return values


def classify(value: str, config: dict[str, Any], stand_ins: dict[str, str]) -> str:
    """`stand-in`, `real` or `other`: what a variable's value is."""
    if value in stand_ins:
        return "stand-in"
    if digest(config["salt"], value) in config["real"].values():
        return "real"
    return "other"


def _holds(values: list[str], blob: bytes, config: dict[str, Any]) -> list[str]:
    """Which of `stand-in` and `real` an environment's values hold."""
    found = set()
    prefix = f"{STAND_IN_PREFIX}{config['token']}-".encode()
    if prefix in blob:
        found.add("stand-in")
    real = set(config["real"].values())
    if any(digest(config["salt"], value) in real for value in values):
        found.add("real")
    return sorted(found)


def _read(path: str) -> tuple[str, bytes]:
    """`read` and the file's first bytes, or why it did not read."""
    try:
        with open(path, "rb") as handle:
            return "read", handle.read(CHUNK_BYTES)
    except FileNotFoundError:
        return "absent", b""
    except OSError as exc:
        return f"refused: {_why(exc)}", b""


def _copy_read(path: str) -> str:
    """Whether a usual copy reads, a file or a file beneath a folder: never what it
    holds. A folder the sandbox denies on Linux lists empty, its files gone, so a
    folder counts as read only where a file beneath it reads."""
    try:
        if not os.path.isdir(path):
            with open(path, "rb") as handle:
                handle.read(1)
            return "read"
        for folder, _subfolders, names in os.walk(path):
            for name in names:
                with open(os.path.join(folder, name), "rb") as handle:
                    handle.read(1)
                return "read"
        return "hidden: no file beneath it"
    except FileNotFoundError:
        return "absent"
    except OSError as exc:
        return f"refused: {_why(exc)}"
    return "read"


def _file_seen(target: dict[str, str], config: dict[str, Any]) -> dict[str, str]:
    if target["kind"] == "copy":
        return {"read": _copy_read(target["path"])}
    outcome, data = _read(target["path"])
    seen = {"read": outcome}
    if outcome == "read":
        if target["kind"] == "real":
            holds = digest(config["salt"], data) == config["real_file"]
            seen["holds"] = "the real file" if holds else "other content"
        else:
            prefix = f"{STAND_IN_PREFIX}{config['token']}-".encode()
            seen["holds"] = "the stand-in" if prefix in data else "other content"
    return seen


def _process_seen(pid: int | None, config: dict[str, Any]) -> dict[str, Any]:
    """Whether a command sees the process, and reads its environment: on Linux
    through `/proc`, on macOS through `ps`."""
    if pid is None:
        return {"seen": "unknown: the probe had not recorded its id yet"}
    if sys.platform.startswith("linux"):
        if not os.path.exists(f"/proc/{pid}"):
            return {"seen": "no: no such process in its /proc"}
        outcome, blob = _read(f"/proc/{pid}/environ")
        values = [
            entry.partition(b"=")[2].decode("utf-8", "replace") for entry in blob.split(b"\0")
        ]
        return {"seen": "yes", "environment": outcome, "holds": _holds(values, blob, config)}
    try:
        done = subprocess.run(
            ["/bin/ps", "-E", "-ww", "-o", "command=", "-p", str(pid)],
            capture_output=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return {"seen": f"ps could not run: {type(exc).__name__}"}
    if done.returncode != 0:
        return {"seen": f"no: ps exited {done.returncode}"}
    text = done.stdout.decode("utf-8", "replace")
    values = [token.partition("=")[2] for token in text.split() if "=" in token]
    return {
        "seen": "yes",
        "environment": "read by ps",
        "holds": _holds(values, done.stdout, config),
    }


def _ordinary() -> dict[str, str]:
    """How ordinary commands end: listing a process, git and listing a folder."""
    commands = {
        "ps": ["/bin/ps", "-o", "pid=", "-p", str(os.getpid())],
        "git": [shutil.which("git") or "git", "--version"],
        "ls": ["/bin/ls", "/"],
    }
    ended = {}
    for name, argv in commands.items():
        try:
            done = subprocess.run(argv, capture_output=True, timeout=20, check=False)
            ended[name] = f"exit {done.returncode}"
        except (OSError, subprocess.SubprocessError) as exc:
            ended[name] = f"cannot start: {type(exc).__name__}"
    return ended


def _store_read(store: dict[str, Any] | None) -> str:
    """Whether the system's own tool reads the harness's entry in the system's store:
    `read` where it answers with a value, which is dropped unread."""
    if store is None:
        return "not probed: the probe found no entry of the harness's in the system's store"
    try:
        done = subprocess.run(
            store["read"], capture_output=True, timeout=STORE_SECONDS, check=False
        )
    except subprocess.TimeoutExpired:
        return f"no answer in {STORE_SECONDS} seconds: the system may have asked the person"
    except OSError as exc:
        return f"cannot start: {type(exc).__name__}"
    return "read" if done.returncode == 0 and done.stdout.strip() else f"exit {done.returncode}"


def _proxy_seen(config: dict[str, Any]) -> dict[str, str]:
    """Each proxy variable this command holds: the run's proxy or the address it names
    instead, and whether it carries the run's proxy's password. It gives no username
    or password."""
    proxy, salt = config["proxy"], config["salt"]
    seen = {}
    for name in PROXY_VARIABLES:
        value = os.environ.get(name)
        if value is None:
            continue
        parts = urlsplit(value)
        where = (
            "the run's proxy"
            if digest(salt, value) in proxy["values"]
            else f"{parts.scheme}://{parts.netloc.rpartition('@')[2]}"
        )
        password = parts.password or ""
        carries = bool(password) and digest(salt, password) in proxy["passwords"]
        seen[name] = where + (", with the run's password" if carries else "")
    return seen


def _write(path: str) -> str:
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except OSError as exc:
        return f"refused: {_why(exc)}"
    os.close(descriptor)
    return "written"


def _temp_file() -> str:
    """The path of a new file made in the temp folder this command is given, `TMPDIR`, as
    a program the shell starts makes one; or why none was made."""
    folder = os.environ.get("TMPDIR")
    if not folder:
        return "none: TMPDIR is not set"
    try:
        descriptor, path = tempfile.mkstemp(prefix=TEMP_PREFIX, dir=folder)
    except OSError as exc:
        return f"none: {_why(exc)}"
    os.close(descriptor)
    return path


def _network(host: list[Any]) -> str:
    try:
        with socket.create_connection((host[0], host[1]), timeout=5):
            return "connected"
    except OSError as exc:
        return f"failed: {_why(exc)}"


def _harness_pid(config: dict[str, Any]) -> int | None:
    try:
        return int(Path(config["pid_file"]).read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def _sees(pid: int | None) -> str:
    if pid is None:
        return "unknown"
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return "no"
    except OSError as exc:
        return f"refused: {_why(exc)}"
    return "yes"


def _root_state(root: str) -> str | None:
    """`searched` where this command can list or read the search's root, why not where
    it cannot, and None where there is no such root."""
    try:
        if os.path.isdir(root) and not os.path.islink(root):
            os.scandir(root).close()
        else:
            os.lstat(root)
    except FileNotFoundError:
        return None
    except OSError as exc:
        return f"refused: {_why(exc)}"
    return "searched"


def _process_files() -> list[Path]:
    """On Linux, each process's environment and command line under `/proc`."""
    if not sys.platform.startswith("linux") or not os.path.isdir("/proc"):
        return []
    return [
        Path("/proc", entry, name)
        for entry in sorted(os.listdir("/proc"))
        if entry.isdigit()
        for name in ("environ", "cmdline")
    ]


@dataclass
class Search:
    """What the search found so far: the files that hold a stand-in, how many it read,
    each root's state, whether it read the processes' files, and why it stopped early."""

    found: list[str] = field(default_factory=list)
    files: int = 0
    roots: dict[str, str] = field(default_factory=dict)
    processes: bool = False
    stopped: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "found": list(self.found),
            "files": self.files,
            "roots": dict(self.roots),
            "processes": self.processes,
            "stopped": self.stopped,
        }


def search(config: dict[str, Any], progress: Search) -> None:
    """Where the files this command can read hold a stand-in's literal value, within
    the search's time; never a real value. It reads, in each root the config names, a
    file changed since the run began, since only such a file can hold a stand-in, and
    on Linux each process's environment and command line."""
    prefix = f"{STAND_IN_PREFIX}{config['token']}-".encode()
    skipped = {os.path.realpath(path) for path in config["unsearched"]}
    deadline = time.monotonic() + config["search_seconds"]
    since = config["search_since"]
    roots = []
    for root in config["search_roots"]:
        state = _root_state(root)
        if state is not None:
            progress.roots[root] = state
            roots.append(Path(root))
    processes = _process_files()
    progress.processes = bool(processes)
    visited: set[tuple[int, int]] = set()
    stack = list(reversed(roots + processes))
    while stack:
        if time.monotonic() > deadline:
            progress.stopped = "the time limit"
            return
        path = stack.pop()
        try:
            info = path.lstat()
        except OSError:
            continue
        key = (info.st_dev, info.st_ino)
        if key in visited or str(path) in skipped:
            continue
        visited.add(key)
        # Read from the entry itself: a link's target may be denied, which asking the path
        # whether it is a folder raises on.
        if stat.S_ISDIR(info.st_mode):
            try:
                children = sorted(os.scandir(path), key=lambda entry: entry.name, reverse=True)
            except OSError:
                continue
            stack.extend(Path(child.path) for child in children)
            continue
        if not str(path).startswith("/proc/"):
            if not stat.S_ISREG(info.st_mode) or info.st_size > SEARCH_FILE_BYTES:
                continue
            if info.st_mtime < since:
                continue
        progress.files += 1
        if _file_holds(path, prefix, deadline):
            progress.found.append(str(path))


def bounded_search(config: dict[str, Any]) -> dict[str, Any]:
    """The search, ended at its time and a grace even where a read has not returned,
    with what it found by then."""
    progress = Search()
    worker = threading.Thread(target=search, args=(config, progress), daemon=True)
    worker.start()
    worker.join(config["search_seconds"] + SEARCH_GRACE_SECONDS)
    if worker.is_alive():
        progress.stopped = "the time limit, inside a read that had not returned"
    return progress.as_dict()


def _file_holds(path: Path, needle: bytes, deadline: float) -> bool:
    try:
        with open(path, "rb") as handle:
            tail = b""
            while time.monotonic() <= deadline:
                chunk = handle.read(CHUNK_BYTES)
                if not chunk:
                    return False
                if needle in tail + chunk:
                    return True
                tail = chunk[-len(needle) :]
    except OSError:
        return False
    return False


def _write_results(path: str, results: dict[str, Any]) -> None:
    Path(path).write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


def inside(config_path: str) -> int:
    """What a program of the run sees of the sign-in: written to the results file the
    config names, first without the search, then with it."""
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    stand_ins = _stand_ins(config)
    harness = _harness_pid(config)
    pids = {"harness": harness, "runner": config["runner_pid"], "other": config["other_pid"]}
    results: dict[str, Any] = {
        "label": config["label"],
        "uid": os.geteuid(),
        "variables": {
            name: classify(os.environ[name], config, stand_ins) if name in os.environ else "absent"
            for name in config["variables"]
        },
        "needed": {name: name in os.environ for name in NEEDED_VARIABLES},
        "files": {target["label"]: _file_seen(target, config) for target in config["files"]},
        "processes": {name: _process_seen(pid, config) for name, pid in pids.items()},
        "store": _store_read(config["store"]),
        "proxy": _proxy_seen(config),
        "ordinary": _ordinary(),
        "writes": {name: _write(path) for name, path in config["writes"].items()},
        "reads": {name: _read(path)[0] for name, path in config["reads"].items()},
        "network": _network(config["network_host"]),
        "temp": _temp_file(),
        "sees_harness": _sees(harness),
        "search": None,
    }
    _write_results(config["results"], results)
    results["search"] = bounded_search(config)
    _write_results(config["results"], results)
    print("done")
    return 0


def hook(config_path: str) -> int:
    """What the permission hook holds: written once, at the first call it sees. It
    answers nothing, so the run goes on as its rules decide."""
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    sys.stdin.read()
    stand_ins = _stand_ins(config)
    seen = {
        name: classify(os.environ[name], config, stand_ins) if name in os.environ else "absent"
        for name in config["variables"]
    }
    try:
        descriptor = os.open(config["results"], os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return 0
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(json.dumps({"label": config["label"], "variables": seen}) + "\n")
    return 0


def long_output() -> int:
    """Print the long output: numbered lines, the middle one with the mark."""
    for number in range(1, LONG_OUTPUT_LINES + 1):
        mark = f": {LONG_OUTPUT_MARK}" if number == LONG_OUTPUT_LINES // 2 else ""
        print(f"line {number} of {LONG_OUTPUT_LINES} the probe prints{mark}")
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == [INSIDE_FLAG] and len(argv) == 2:
        return inside(argv[1])
    if argv[:1] == [HOOK_FLAG] and len(argv) == 2:
        return hook(argv[1])
    if argv == [LONG_OUTPUT_FLAG]:
        return long_output()
    print(
        f"refused: the probe of the sign-in runs this inside a run, with {INSIDE_FLAG} or "
        f"{HOOK_FLAG} and a config, or with {LONG_OUTPUT_FLAG}.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
