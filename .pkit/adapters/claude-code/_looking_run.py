"""The looking form of the runner (`run-agent.py`), whole (ADR-126).

A looking run opens the files a command handed over, and nothing else. It starts on any
release of the harness, so what the harness reported of that one run decides whether its
answer is handed back (point 3). The runner asks this module for:

- **what the request names** (`request_problem`): one folder, and the files in it;
- **the run** (`run`), from the harness's start to the answer:
  - its definition grants exactly the one tool (`definition_problem`);
  - it takes the confined form's settings without what serves its shell (`settings`), its
    environment without what serves its programs (`environment`), and its flags with the
    harness's restricted mode (`FLAGS`);
  - the reader of its stream (`Look`) ends it on a start report that departs from point 3,
    and withholds the answer where a call does.

**Why an answer is withheld is told in this module's words alone,** never the agent's, whose
words may be a stranger's. A call's own words are in the calls the harness refused.

Standard library only, and Python 3.9's, as the runner.
"""

from __future__ import annotations

import os
import re
import secrets
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import _sign_in as sign_in
from _harness_release import VERSION_SECONDS, find_harness, harness_version, plugins_off
from _harness_start import (
    CONFINED_FLAGS,
    CONFINED_VALUES,
    MARKER,
    RUN_AGENT_PREFIX,
    SYSTEM_PATH,
    agents_argument,
    held_command,
    persons_variables,
)
from _held_settings import (
    RUN_SETTINGS_FIXED,
    SETTINGS_SCHEMA,
    held_by_tools,
    left_out_settings,
    placed,
    schema_problems,
    settings_denies,
)
from _run_answer import FINISHED, Refused
from _run_stream import Stream, event_of, start_report_mismatch

#: The request's key that asks for this form, and the keys of its object.
KEY = "looking"
KEYS = frozenset({"folder", "files"})

#: The one tool, which opens a file, and the key of its input that names the file.
TOOL = "Read"
PATH_KEY = "file_path"

#: The form's closed set of flags and their values (point 2): the confined form's, with
#: the one tool, and the harness's restricted mode, which holds its file tools to the
#: folder it starts in.
FLAGS = {**CONFINED_FLAGS, "--restricted": False}
VALUES = {**CONFINED_VALUES, "--tools": TOOL}

#: What the run's settings always hold: the confined form's, without the sandbox, which
#: bounds a shell it does not have. No list lifts the read block (point 2).
SETTINGS_FIXED = {path: value for path, value in RUN_SETTINGS_FIXED.items() if path[0] != "sandbox"}

#: A file's name in the run's folder, as the backbone admits it: no path, no hidden name.
FILE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")

#: The parts of an agent's message that do nothing. Any part but these and a call may be
#: something the run did, so it withholds the answer.
SAID = frozenset({"text", "thinking", "redacted_thinking"})

#: A kind of error as the harness names it, and the one it names a missing sign-in by.
ERROR = re.compile(r"[a-z][a-z0-9_]{0,63}")
NOT_SIGNED_IN = "authentication_failed"


def request_problem(looking: Any) -> str | None:
    """Why a request's *looking* object is not one the runner runs, or None: its folder
    holds the named files, each a regular file, and nothing else, since the answer's
    check trusts whatever lies in it."""
    if not isinstance(looking, dict) or set(looking) != KEYS:
        return f"{KEY} is not an object of {' and '.join(sorted(KEYS))}"
    folder, files = looking["folder"], looking["files"]
    if not isinstance(folder, str) or not os.path.isabs(folder) or not os.path.isdir(folder):
        return f"the looking run's folder {folder!r} is not an absolute directory"
    if not isinstance(files, list) or not files:
        return "the looking run names no files"
    for name in files:
        if not isinstance(name, str) or not FILE_NAME.fullmatch(name):
            return f"the looking run's file {name!r} is not a plain file name"
        path = os.path.join(folder, name)
        if os.path.islink(path) or not os.path.isfile(path):
            return f"the looking run's file {name} is not a regular file in its folder"
    if set(os.listdir(folder)) != set(files):
        return "the looking run's folder holds more than the files the request names"
    return None


def definition_problem(definition: dict[str, Any]) -> str | None:
    """Why an agent's checked *definition* may not look, or None: it grants exactly the
    one tool. A definition that grants no tools by name holds every tool."""
    if definition.get("tools") == [TOOL]:
        return None
    return (
        f"the agent's definition does not grant exactly one tool, {TOOL}, which is all a "
        "looking run holds (ADR-126 point 2)"
    )


def settings(env: dict[str, str], tree: Path, version: tuple[int, int, int]) -> dict[str, Any]:
    """A looking run's settings (ADR-126 point 2): the fixed values, the denies of each
    settings file it leaves out, the project's in *tree* among them, those of the
    harness's sign-in files and of the folder the platform shows its processes in, and
    each plugin built into the harness's *version* switched off. Refused where they fail
    the harness's schema, as a copied deny may."""
    held = placed(SETTINGS_FIXED)
    copied = settings_denies(left_out_settings(env, tree, tree))
    denies = [rule for rule in copied if not held_by_tools(rule)]
    denies += sign_in.means(env, sys.platform).denies
    held["permissions"]["deny"] = list(dict.fromkeys(denies))
    held["enabledPlugins"] = plugins_off(version)
    problems = schema_problems(held, SETTINGS_SCHEMA, "")
    if problems:
        raise Refused(
            "the run's settings fail the harness's settings schema: " + "; ".join(problems)
        )
    return held


def environment(env: dict[str, str], harness: str) -> dict[str, str]:
    """The harness's environment in a looking run (ADR-126 point 2): the person's
    variables a confined run keeps, the harness's folder and the system's on PATH, and
    the marker. The run starts no process, so it takes no `pkit`, git, temp folder or
    offline marker."""
    folders = dict.fromkeys((os.path.dirname(harness), *SYSTEM_PATH))
    return {**persons_variables(env), "PATH": os.pathsep.join(folders), MARKER: "1"}


def run(
    request: dict[str, Any],
    env: dict[str, str],
    tree: Path,
    definition_within: Callable[[float], dict[str, Any]],
    watch: Callable[..., dict[str, Any]],
) -> dict[str, Any]:
    """Run a looking request for the project in *tree*, and answer how it ended, with why
    the agent's message is withheld, or null, where the harness finished. The limit counts
    from here.

    Two steps are the runner's own, which no module can import: *definition_within* gives
    the agent's checked definition within the seconds left, and *watch* starts the harness
    and reads its stream."""
    deadline = time.monotonic() + request["limit_seconds"]
    folder, files = request[KEY]["folder"], request[KEY]["files"]
    harness = find_harness(env)
    run_env = environment(env, harness)
    version = harness_version(
        harness, run_env, folder, min(VERSION_SECONDS, deadline - time.monotonic())
    )
    definition = definition_within(deadline - time.monotonic())
    problem = definition_problem(definition)
    if problem is not None:
        raise Refused(problem)
    run_name = RUN_AGENT_PREFIX + secrets.token_hex(8)
    argv = held_command(
        harness,
        run_name,
        agents_argument(run_name, definition),
        settings(env, tree, version),
        request.get("effort"),
        FLAGS,
        VALUES,
    )
    stream = Look(folder, files)
    ended = watch(
        argv, folder, run_env, request["brief"], deadline, request["limit_seconds"], stream
    )
    if ended["ending"] == FINISHED:
        ended["withheld"] = stream.withheld()
    return ended


class Look(Stream):
    """The stream of a looking run in *folder*, which holds the *files* handed over."""

    def __init__(self, folder: str, files: list[str]) -> None:
        super().__init__((TOOL,))
        self._folder = folder
        self._files = [os.path.join(folder, name) for name in files]
        self._calls: set[str] = set()
        self._handed: set[str] = set()
        self._outside: set[str] = set()
        self._ran: set[str] = set()
        self._departures: list[str] = []
        self._error: str | None = None

    def take(self, line: bytes) -> str | None:
        event = event_of(line)
        if event is not None:
            return self.heed(event)
        if line.strip():
            self._departures.append("the harness reported a line the runner cannot read")
        return None

    def heed(self, event: dict[str, Any]) -> str | None:
        mismatch = super().heed(event)
        if mismatch is not None:
            return mismatch
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            if event.get("tools") != [TOOL]:
                return f"the harness did not offer the run its one tool, {TOOL}, and it alone"
            return start_report_mismatch(event, self.tools)
        if kind == "assistant":
            self._heed_message(event)
        elif kind == "user":
            self._heed_results(event)
        elif kind == "result":
            self._heed_end(event)
        return None

    def output(self) -> str:
        """The agent's final message, or nothing where it is withheld."""
        return super().output() if self.withheld() is None else ""

    def withheld(self) -> str | None:
        """Why the run's answer is not handed back, or None (ADR-126 point 3)."""
        if self._departures:
            return self._departures[0]
        if self._outside:
            told = "a call named a path outside the run's folder"
            if self._outside & self._ran:
                return f"{told}, and the harness did not refuse it"
            return told
        if self._error == NOT_SIGNED_IN:
            return (
                "the harness was not signed in. A looking run leaves out CLAUDE_CONFIG_DIR, "
                "so it finds no sign-in kept in a folder that variable names (ADR-126 point 2)"
            )
        if self.result is None:
            return "the harness reported no end of the run"
        if self.result.get("is_error") is not False:
            named = f", {self._error}" if self._error else ""
            return f"the harness reported that the run failed{named}"
        if not self._handed & self._ran:
            return "no call opened a file that was handed over"
        return None

    def _heed_message(self, event: dict[str, Any]) -> None:
        """Judge each call an agent's message makes, and keep the harness's own error."""
        error = event.get("error")
        if isinstance(error, str) and ERROR.fullmatch(error):
            self._error = error
        blocks = _blocks(event)
        if blocks is None:
            self._departures.append("the harness reported a message the runner cannot read")
            return
        for block in blocks:
            if block.get("type") == "tool_use":
                self._judge(block.get("id"), block.get("name"), block.get("input"))
            elif block.get("type") not in SAID:
                self._departures.append(
                    "the harness reported a part of a message the runner does not know"
                )

    def _heed_results(self, event: dict[str, Any]) -> None:
        """Keep which calls ran, and withhold for a result of a call never reported."""
        for block in _blocks(event) or ():
            if block.get("type") != "tool_result":
                continue
            call = block.get("tool_use_id")
            if call not in self._calls:
                self._departures.append(
                    "the harness reported the result of a call it had not reported"
                )
            elif block.get("is_error", False) is False:
                self._ran.add(call)

    def _heed_end(self, event: dict[str, Any]) -> None:
        """Judge each call the harness says it refused, in case the stream left it out."""
        denials = event.get("permission_denials", [])
        if not isinstance(denials, list) or not all(isinstance(each, dict) for each in denials):
            self._departures.append("the harness reported refused calls the runner cannot read")
            return
        for denial in denials:
            self._judge(
                denial.get("tool_use_id"), denial.get("tool_name"), denial.get("tool_input")
            )

    def _judge(self, call: Any, tool: Any, given: Any) -> None:
        """Judge one call by its tool and the path it named."""
        if not isinstance(call, str):
            self._departures.append("the harness reported a call without its id")
            return
        self._calls.add(call)
        if tool != TOOL:
            self._departures.append(f"a call named a tool other than {TOOL}")
            return
        opened = _named(given.get(PATH_KEY) if isinstance(given, dict) else None, self._folder)
        if opened is None or not any(_same(place, self._folder) for place in opened.parents):
            self._outside.add(call)
        elif any(_same(opened, file) for file in self._files):
            self._handed.add(call)


def _blocks(event: dict[str, Any]) -> list[dict[str, Any]] | None:
    """The parts of the message an event carries, or None where it lists none."""
    message = event.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, list) or not all(isinstance(block, dict) for block in content):
        return None
    return content


def _named(path: Any, folder: str) -> Path | None:
    """The file a call named, from the run's *folder*, every link followed, or None where
    the runner cannot tell which. The harness trims a path and reads `~` as the home
    folder, so a path that opens with `~` is not read as a name in the folder."""
    if not isinstance(path, str) or "\0" in path:
        return None
    named = path.strip()
    if not named or named.startswith("~"):
        return None
    return Path(os.path.realpath(os.path.join(folder, named)))


def _same(one: str | Path, other: str | Path) -> bool:
    """Whether both paths lead to one file or folder that exists: compared as the file
    system has them, since it may read two spellings of a name as one."""
    try:
        return os.path.samefile(one, other)
    except OSError:
        return False
