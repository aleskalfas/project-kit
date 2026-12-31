"""The looking run as the capability's commands start it ([pkit:ADR-132]; the CLI reference, "Agent
runs"): an agent of the capability that can open the files it is handed and nothing else, started
through the backbone, whose answer comes back as text, or as why there is none. What the answer
says is a stranger's, so each caller holds it to a form of its own. Several runs of one call go at
once, each answer kept as soon as it is there."""

from __future__ import annotations

import json
import subprocess
import time
from collections.abc import Callable, Hashable, Mapping
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, ClassVar, Protocol, TypeVar

from _lib import backbone
from _lib.common.reading import as_mapping, as_text

#: The version of the backbone's answer read here (the CLI reference, "Agent runs").
_VERSION = 1

# --- why a run gave no answer ---------------------------------------------------------------------

#: No run could start: there is no harness, or none that runs an agent from here.
NO_RUN = "no-run"
#: The backbone could not make the run's folder, as from inside a sandbox.
NO_FOLDER = "no-folder"
#: Too little of the call's time was left to start one, or the run took longer than it had.
NO_TIME = "no-time"
TIMED_OUT = "timed-out"
#: The run ended with no answer to hand on, or the backbone held the answer back.
FAILED = "failed"
WITHHELD = "withheld"

#: How the backbone names a run whose folder it could not make.
_RUN_FOLDER = "run-folder"


class NoAnswer(Exception):
    """Why a run gave no answer: one of the names above, or of a caller's own, in the words its
    class has for it, none of them the agent's; and what the program behind it `told`, which may
    name this computer's paths, and so stays on this computer."""

    WORDS: ClassVar[Mapping[str, str]] = {
        NO_RUN: "no run could start",
        NO_FOLDER: "no run can start from here, as inside a sandbox",
        NO_TIME: "too little of the call's time was left",
        TIMED_OUT: "the run did not end in its time",
        FAILED: "the run ended without an answer",
        WITHHELD: "the answer was held back, since the run did not keep to opening its files",
    }

    def __init__(self, why: str, told: str = "") -> None:
        super().__init__(self.WORDS[why])
        self.why = why
        self.told = told


class RunTime(Protocol):
    """How long a run has, in seconds, the least it is started with, how much of the call's time is
    kept for its ending, and how long past the call's time it is still waited for."""

    @property
    def seconds(self) -> int: ...
    @property
    def least_seconds(self) -> int: ...
    @property
    def ending(self) -> int: ...
    @property
    def late(self) -> int: ...


def seconds_left(by: float, limits: RunTime) -> int:
    """How long a run started now has, in a call that ends at the moment `by` of the monotonic
    clock. Raises NoAnswer where that is too little for one."""
    seconds = min(limits.seconds, int(by - time.monotonic()) - limits.ending)
    if seconds < limits.least_seconds:
        raise NoAnswer(NO_TIME)
    return seconds


def has_whole_time(by: float, limits: RunTime) -> bool:
    """Whether a run started now would have its whole time. A caller that starts one only then pays
    for none that is cut short."""
    return by - time.monotonic() >= limits.seconds + limits.ending


def answer(
    root: Path, agent: str, files: Mapping[str, Path], brief: str, by: float, limits: RunTime
) -> str:
    """What `agent` answers on `brief`, handed `files`, each by the name it takes in the run's
    folder, in the project at `root`, by the moment `by`. Raises NoAnswer."""
    argv = ["pkit", "agents", "run"]
    for name, path in files.items():
        argv += ["--look", f"{name}={path}"]
    argv += ["--limit", str(seconds_left(by, limits)), "--json", "--", agent]
    try:
        done = backbone.run(
            argv,
            cwd=root,
            input=brief,
            capture_output=True,
            text=True,
            check=False,
            timeout=by + limits.late - time.monotonic(),
        )
    except subprocess.TimeoutExpired as exc:
        raise NoAnswer(TIMED_OUT, "`pkit agents run` gave no answer, and was stopped") from exc
    except OSError as exc:
        raise NoAnswer(NO_RUN, f"`pkit` could not be started: {exc}") from exc
    return _handed_on(_document(done))


def _document(done: subprocess.CompletedProcess[Any]) -> Mapping[str, Any]:
    """The backbone's answer. Raises NoAnswer where it is none this module reads, as from a
    backbone that takes no look and says so as an error of usage."""
    try:
        document = as_mapping(json.loads(str(done.stdout or "")))
    except ValueError:
        document = {}
    if document.get("schema_version") != _VERSION:
        last = "".join(f": {line}" for line in str(done.stderr or "").strip().splitlines()[-1:])
        raise NoAnswer(
            NO_RUN, f"`pkit agents run` exited {done.returncode} with no answer read here{last}"
        )
    return document


def _handed_on(document: Mapping[str, Any]) -> str:
    """The agent's answer in the backbone's `document`. Raises NoAnswer where the document does not
    say that the run finished with nothing held against it."""
    ending, reason = document.get("ending"), as_text(document.get("reason")) or ""
    if ending == "timed-out":
        raise NoAnswer(TIMED_OUT, reason)
    if ending in ("not-started", "refused"):
        no_folder = document.get("refusal_cause") == _RUN_FOLDER
        raise NoAnswer(NO_FOLDER if no_folder else NO_RUN, reason)
    if ending != "finished" or "withheld" not in document:
        raise NoAnswer(FAILED, reason)
    if document["withheld"] is not None:
        raise NoAnswer(WITHHELD, str(document["withheld"]))
    output = as_text(document.get("output"))
    if document.get("exit_code") != 0 or not output:
        raise NoAnswer(FAILED, reason)
    return output


Key = TypeVar("Key", bound=Hashable)
Asked = TypeVar("Asked")
Came = TypeVar("Came")
Why = TypeVar("Why", bound=NoAnswer)


def at_once(
    asked: Mapping[Key, Asked],
    run: Callable[[Asked], Came],
    most: int,
    keep: Callable[[Key, Came], None],
    without: type[Why],
) -> dict[Key, Why]:
    """Do `run` on each of `asked`, `most` at once and the next as soon as one ends, and hand what
    came of each to `keep` as soon as it is there, so that a call cut short loses none that ended.
    Returns why each of the others has none, as `run` raises it, `without` an answer."""
    missing: dict[Key, Why] = {}
    with ThreadPoolExecutor(max_workers=most) as runs:
        started = {runs.submit(run, each): key for key, each in asked.items()}
        try:
            for ended in as_completed(started):
                try:
                    came = ended.result()
                except without as exc:
                    missing[started[ended]] = exc
                else:
                    keep(started[ended], came)
        except BaseException:
            runs.shutdown(wait=False, cancel_futures=True)
            raise
    return missing
