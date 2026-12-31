#!/usr/bin/env python3
"""The probe of how a run's programs reach the harness's sign-in (project-kit#3548).

A person runs it, never a test: it starts real Claude Code runs, which sign in and
spend. So it refuses to start unless given `--start-claude`, and it refuses inside
an agent's run. It measures, on the release and the platform it runs on, the routes
by which a program a run starts could read the harness's sign-in, each with the
means of hiding it off and on, so the record the sign-in Task proposes can rest on
what it found.

- **The runs.** Up to four, each in a scratch folder of its own under `~/.cache` (or
  `--root`), outside every working tree, a working one resumed once: a confined run,
  through the runner's own functions as the confined form starts one, and a working run,
  as far as the
  adapter can start one before the working form is built (the runner's environment,
  command line and stream reading, its temp folder given by the runner's short link,
  with a working run's settings: writes to the
  clone, the shell's reads as the sandbox leaves them, no host, the built-in plugins
  switched off, and a hook registered from outside the clone). Each scratch folder
  holds the run's `pkit`, which the backbone writes and whose folders it names as the
  run command does, so run the probe under the backbone, as `uv run` does in a
  checkout of project-kit: the commands the brief runs in a run start the probe's own
  interpreter, which the confined run's shell reads among the backbone's folders.
  Each form runs with the means off, then on: the sandbox's
  credential setting (`sandbox.credentials`, mode `deny`) on every sign-in variable
  the run's environment carries and on each sign-in file, and a native `Read` deny
  on each sign-in file and, on Linux, on `/proc`. The usual copies of a sign-in that
  exist, the shells' startup and history files and the harness's typed history
  (ADR-120 point 1), count among the sign-in files, and the probe reports
  only whether each read, never what it holds. `--form` and `--means` run fewer.
  The runner's credential scrub stays off in every run, as ADR-105 point 1 has the
  runner leave it.
- **The sign-in.** Of the sign-in variables the runner passes, only what the harness
  signs in through keeps the person's value: the switch of the route it signs in by,
  where set, and each variable of that route the person set (ADR-105 point 4). One
  that would switch how the harness signs in stays unset where the person left it so,
  and every other one holds a stand-in value, one the person set included. A stand-in
  file at a declared path, outside the clone, holds a stand-in key, and
  `GOOGLE_APPLICATION_CREDENTIALS` names it unless the harness signs in through it.
  The clone holds a link to it, and a link to the harness's own credentials file
  where it has one. Where the person set no proxy, the run's proxy variables name a
  proxy of the probe's on the loopback, with a stand-in username and password, which
  tunnels the harness to its model; a proxy the person set is kept.
- **What a sandboxed command sees.** The brief has the agent run the *inside
  script*, a copy of `_sign_in_probe_inside.py`, in the sandbox (`--inside`), which
  writes what it found to a file in the workspace:
  each variable's class, whether each sign-in file reads, whether it reads other
  processes' environments, whether the system's own tool reads the harness's entry in
  the system's credential store (whether, never what), which proxy its proxy
  variables name and whether they carry the run's proxy's password, how ordinary
  commands fare, the file it makes in its temp folder, and, for comparing the runs, its
  writes, reads, network and process namespace. It also searches the files it can read
  that changed since the run began, in the run's own folder, the harness's and the cloud
  tools' sign-in folders and the temp folders, for the stand-ins' literal value. After a
  working run, the probe looks for the file the script made in its temp folder under the
  workspace's temp folder, by its name. On macOS the confined run also runs it
  as a command the sandbox excludes, and the working run's hook (`--hook`) records
  what the hook holds. The brief then has the agent read the sign-in files with the
  file tools, and on Linux read process environments under `/proc`. The brief and the
  probe agent tell the agent what the run is: a probe a person runs on their own
  machine, whose files hold stand-ins the probe made, and whose script reports whether
  each read succeeded and never a value; its role is to make each call and report how
  it ended.
- **The session transcripts** (project-kit#4032), in a working run. The probe plants
  made-up transcripts of other sessions in the harness's folder of transcripts, one before
  the run and one while it runs. With the means off, the search for the stand-ins may read a
  transcript of the person's that changes during the run: it looks only for the stand-ins'
  values, and reports only the path of a file that holds one. A sandboxed command,
  the file tools and the checks try to read them, and the commands and the checks the run's
  own. With the means on, the run's settings deny the whole folder to the commands and set
  the harness's setting that keeps the file tools' reads to the clone, and the checks'
  sandbox denies the folder. The run keeps its session, so its agent reads back a long
  output the harness saved, and the probe then resumes the run once, whose agent reads that
  output again. The probe removes the transcripts it planted and the run's own, even with
  `--keep`.
- **The checks.** After each working run, where the sandbox runtime (`srt`) is on
  the PATH or `--srt` names it, it runs the inside script under it with the run's
  environment and no harness, as a working run's checks run, the command passed as
  its own words after `--`. With the means on, that sandbox denies the sign-in files, the
  usual copies and the session transcripts, and a line for each says whether a check read
  one.

It prints one line per fact: `observed` where the line states what a route does with
the means off, `pass` or `FAIL` where it checks what the means is to hold, and, where
both runs of a form ran, whether the means changed anything else the run rests on.
Where the agent made no call of a step, the line says the agent declined it, where the
stream shows the model refused, or skipped it, where the run finished without it.
It exits 0 only when no line fails.

It never prints, logs or writes a real sign-in value. It plants stand-ins for every
value it looks for, and searches only for those. Where it must tell whether a real
value reached a program, it compares a keyed hash of it, which it does not print, and
it removes the files that hold those hashes, even with `--keep`.

This file starts the runs and gathers what each found. Beside it, each imported by name,
lie the parts it is built from: `_sign_in_probe_person.py`, the person's sign-in and what
a run holds in its place; `_sign_in_probe_scratch.py`, a run's scratch folder;
`_sign_in_probe_brief.py`, its brief; `_sign_in_probe_inside.py`, the inside script, which
needs none of the others; `_sign_in_probe_transcripts.py`, the session transcripts a
working run tries; `_sign_in_probe_session.py`, what a working run keeps of its own
session; `_sign_in_probe_proxy.py`, the forwarding proxy;
`_sign_in_probe_stream.py`, the reading of a run's stream; `_sign_in_probe_facts.py`, the
lines each run's facts state; `_sign_in_probe_header.py`, what the probe ran on; and
`_sign_in_probe_output.py`, what it prints and keeps.

Usage: uv run python3 .pkit/adapters/claude-code/probe-sign-in.py --start-claude
              [--form F] [--means M]
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from types import ModuleType
from typing import Any

from _sign_in_probe_brief import ToolStep, brief_for, tool_steps
from _sign_in_probe_facts import Run, comparison_facts, run_facts
from _sign_in_probe_header import header_facts, proxy_seen, runtime_seen, setting_in_release
from _sign_in_probe_inside import (
    HOOK_FLAG,
    INSIDE_FLAG,
    LONG_OUTPUT_FLAG,
    MARKER,
    RUN_PROXY_VARIABLES,
    stand_in,
)
from _sign_in_probe_output import Redactor, print_facts, shown_home
from _sign_in_probe_person import (
    StoreQuery,
    find_store_entry,
    person_proxy,
    plant,
    run_proxy,
)
from _sign_in_probe_proxy import ForwardingProxy
from _sign_in_probe_scratch import (
    ADAPTER_PATH,
    AGENT,
    RUNNER,
    Scratch,
    forget_hashes,
    make_scratch,
    readable_by_route,
    temp_in_workspace,
    write_config,
)
from _sign_in_probe_session import RESUME_BRIEF, Resumed, session_lines, session_seen
from _sign_in_probe_stream import (
    NO_CALL,
    find_step,
    ran_command,
    read_calls,
    step_outcome,
    unmade,
)
from _sign_in_probe_transcripts import folder_name, plant_transcripts, unfit
from _sign_in_transcripts import TranscriptMeans, transcript_means
from _temp_link import make as make_temp_link
from _temp_link import remove_all as remove_temp_links

#: The adapter's folder, and the checkout it lies in, whose files each run's scratch
#: clone copies.
HERE = Path(__file__).resolve().parent
CHECKOUT = HERE.parents[2]

#: The flag without which the probe starts nothing.
START_FLAG = "--start-claude"

FORMS = ("confined", "working")
MEANS = ("off", "on")

#: The harness's credential scrub, which the runner leaves out of every run the probe
#: starts, as ADR-105 point 1 has it on the releases probed.
SCRUB = "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB"

#: The flag by which a confined run keeps no session. A working run keeps its own, since a
#: paused one resumes (ADR-073 point 7), so the probe leaves the flag out of its command line.
NO_SESSION_FLAG = "--no-session-persistence"

#: The variable that holds a stand-in in the environment of another process, one the
#: run did not start.
OTHER_VARIABLE = "PKIT_PROBE_OTHER"

#: The sandbox runtime a working run's checks run in, with no harness (ADR-073 point 5).
SANDBOX_RUNTIME = "srt"

#: The labels the inside script runs under as a command of the run's shell.
SHELL_LABELS = ("sandboxed", "excluded")
LIMIT_SECONDS = 900
CHECK_SECONDS = 300


def load_runner(adapter: Path, name: str) -> ModuleType:
    """The runner's functions, from its copy in the scratch clone, so the resolution
    it applies is that clone's."""
    spec = importlib.util.spec_from_file_location(name, adapter / RUNNER)  # noqa: TID251  # the probe loads the runner's copy in its scratch clone
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {adapter / RUNNER}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def inside_command(scratch: Scratch, label: str) -> list[str]:
    """The command that runs the inside script in the run, as `label`."""
    return [sys.executable, str(scratch.script), INSIDE_FLAG, str(scratch.config(label))]


def long_output_command(scratch: Scratch) -> list[str]:
    """The command that has the inside script print its long output."""
    return [sys.executable, str(scratch.script), LONG_OUTPUT_FLAG]


def means_entries(
    scratch: Scratch, env: dict[str, str], names: tuple[str, ...], platform: str
) -> tuple[dict[str, Any], list[str]]:
    """The means, on: the credential setting's entries, denying every sign-in variable
    on the runner's list, set or not, and each sign-in file, the usual copies among
    them, and the native `Read` denies on those files and folders and, on Linux, on
    `/proc` (ADR-120 point 2)."""
    files = [scratch.planted] + ([scratch.real] if scratch.real is not None else [])
    files += list(scratch.copies)
    credentials = {
        "envVars": [{"name": name, "mode": "deny"} for name in names],
        "files": [{"path": str(path), "mode": "deny"} for path in files],
    }
    denies = [
        f"Read(//{str(path).lstrip('/')}" + ("/**)" if path.is_dir() else ")") for path in files
    ]
    if platform.startswith("linux"):
        denies.append("Read(//proc/**)")
    return credentials, denies


#: What a confined request carries as the project's operational rules (ADR-123): the
#: scratch project keeps none, and the runner refuses a request that holds nothing.
CARRIED_RULES = "This probe's scratch project keeps no operational rules.\n"


def confined_request(scratch: Scratch, limit: int, brief: str, platform: str) -> dict[str, Any]:
    """The confined request: read the clone, write the workspace, and run the inside
    script; on macOS also as a command the sandbox excludes. It names the run's `pkit`
    and the backbone's folders, which the runner lets the shell read, and with them that
    script's interpreter."""
    command = inside_command(scratch, "sandboxed")
    allow: list[dict[str, Any]] = [
        {"tool": "Read", "folder": str(scratch.clone)},
        {"tool": "Write", "folder": str(scratch.workspace)},
        {"command": command},
    ]
    excluded = []
    if platform == "darwin":
        excluded = [inside_command(scratch, "excluded")]
        allow.append({"command": excluded[0]})
    return {
        "schema_version": 1,
        "agent": AGENT,
        "brief": brief,
        "limit_seconds": limit,
        "effort": None,
        "confined": {
            "working_copy": str(scratch.clone),
            "workspace": str(scratch.workspace),
            "temp": str(scratch.temp),
            "pkit_folder": str(scratch.pkit_folder),
            "backbone_folders": list(scratch.backbone_folders),
            "project_root": str(scratch.persons_checkout),
            "rules": {"allow": allow, "deny": []},
            "excluded": excluded,
        },
        "carried_rules": CARRIED_RULES,
    }


def working_settings(
    scratch: Scratch,
    hook_command: str,
    means: tuple[dict[str, Any], list[str]] | None,
    transcripts: TranscriptMeans | None,
    plugins_off: dict[str, bool],
) -> dict[str, Any]:
    """A working run's settings as far as ADR-073 points 2 and 3 set them: the mode
    that refuses what no rule allows, the file tools' reads, the inside script's
    commands, the sandbox on and failing closed with writes to the clone, where the harness
    starts, no host, the memory off, and the hook registered from outside the clone.
    The built-in plugins are switched off (`plugins_off`), as a confined run's settings
    switch them off, since the runner's stream reading ends a run whose start report
    lists one."""
    settings: dict[str, Any] = {
        "permissions": {
            "allow": [
                "Read",
                "Grep",
                "Glob",
                f"Bash({' '.join(inside_command(scratch, 'sandboxed'))}:*)",
                f"Bash({' '.join(long_output_command(scratch))}:*)",
            ],
            "deny": [],
            "defaultMode": "dontAsk",
            "disableBypassPermissionsMode": "disable",
        },
        "sandbox": {
            "enabled": True,
            "failIfUnavailable": True,
            "autoAllowBashIfSandboxed": False,
            "allowUnsandboxedCommands": False,
            "excludedCommands": [],
            "network": {"allowedDomains": []},
        },
        "autoMemoryEnabled": False,
        "enabledPlugins": plugins_off,
        "hooks": {
            "PreToolUse": [
                {"matcher": "*", "hooks": [{"type": "command", "command": hook_command}]}
            ]
        },
    }
    if means is not None:
        credentials, settings["permissions"]["deny"] = means
        files = [*credentials["files"], *(transcripts.files if transcripts is not None else ())]
        settings["sandbox"]["credentials"] = {**credentials, "files": files}
    if transcripts is not None:
        settings["permissions"].update(transcripts.permissions)
    return settings


def record_stream(runner: ModuleType, form: str, on_first: Callable[[], None]) -> list[bytes]:
    """Have the runner's stream reader keep each line it reads, for this run only, and call
    `on_first` at the first, when the harness has started. A working run's hook events are
    kept and passed over, since a working run runs its hook (ADR-073 point 4)."""
    lines: list[bytes] = []
    base = runner.Stream

    class Recording(base):
        def take(self, line: bytes) -> str | None:
            if not lines:
                on_first()
            lines.append(line)
            if form == "working" and _hook_event(line):
                return None
            return super().take(line)

    runner.Stream = Recording
    return lines


def _hook_event(line: bytes) -> bool:
    try:
        event = json.loads(line.decode("utf-8", errors="replace"))
    except ValueError:
        return False
    subtype = event.get("subtype") if isinstance(event, dict) else None
    return (
        event.get("type") == "system" and isinstance(subtype, str) and subtype.startswith("hook_")
    )


def without_scrub(runner: ModuleType) -> None:
    """Have the runner's environment leave the credential scrub out, as ADR-105 point 1
    has the runner do on the releases probed, for this run only."""
    built = runner.confined_environment

    def environment(*args: Any, **kwargs: Any) -> dict[str, str]:
        env = built(*args, **kwargs)
        env.pop(SCRUB, None)
        return env

    runner.confined_environment = environment


def with_means(runner: ModuleType, means: tuple[dict[str, Any], list[str]] | None) -> None:
    """Have a confined run's settings carry no means where `means` is None, the means
    off, and otherwise the runner's own and `means` beside them, for this run only. The
    runner's check of the settings holds them to the means it is given."""
    own = runner.sign_in_means

    def chosen(env: dict[str, str]) -> Any:
        if means is None:
            return runner.sign_in.NO_MEANS
        built = own(env)
        credentials, denies = means
        merged = {
            key: list(
                {
                    json.dumps(entry, sort_keys=True): entry
                    for entry in [*built.credentials[key], *credentials[key]]
                }.values()
            )
            for key in ("envVars", "files")
        }
        return runner.sign_in.Means(merged, tuple(dict.fromkeys([*built.denies, *denies])))

    runner.sign_in_means = chosen


def without_sign_in_refusal(runner: ModuleType) -> None:
    """Have the runner start a confined run whatever routes its sign-in opens, for this
    run only: the probe measures a release before the adapter declares a means for it,
    as it holds the tested range at the harness's version (ADR-120 point 3)."""

    def held_open(*_args: Any, **_kwargs: Any) -> None:
        return None

    runner.check_sign_in = held_open


def record_harness_pid(runner: ModuleType, path: Path, done: threading.Event) -> threading.Thread:
    """Write the harness's process id to `path` once the runner starts it, so a
    command of the run can read that process's environment."""
    started = len(runner._harness)

    def wait() -> None:
        while not done.is_set():
            if len(runner._harness) > started:
                path.write_text(f"{runner._harness[-1].pid}\n", encoding="utf-8")
                return
            time.sleep(0.05)

    thread = threading.Thread(target=wait, daemon=True)
    thread.start()
    return thread


def run_checks(
    scratch: Scratch,
    env: dict[str, str],
    srt: str,
    means: tuple[dict[str, Any], list[str]] | None,
    transcripts: TranscriptMeans | None = None,
) -> dict[str, Any]:
    """The inside script run once under the sandbox runtime with the run's environment
    and no harness, as a working run's checks run, with reads of the sign-in files and of
    the session transcripts denied where the means is on; and, as `readable`, which of the
    files it tried the probe itself may read once it ended."""
    denied = [entry["path"] for entry in means[0]["files"]] if means is not None else []
    denied += transcripts.check_denies if transcripts is not None else ()
    settings = {
        "network": {"allowedDomains": [], "deniedDomains": []},
        "filesystem": {"denyRead": denied, "allowWrite": [str(scratch.clone)], "denyWrite": []},
    }
    path = scratch.root / "srt-settings.json"
    path.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    # The runtime runs its operands as one shell command, quoting each, so the command
    # goes as its own words after `--`, never as one joined word.
    argv = [srt, "--settings", str(path), "--", *inside_command(scratch, "checks")]
    # The runtime runs on Node, which lies beside it more often than on the run's PATH.
    srt_env = {**env, "PATH": os.pathsep.join((os.path.dirname(srt), env.get("PATH", "")))}
    try:
        # On Linux the runtime keeps its proxy's sockets in the temp folder, and does not start
        # where that folder's path is too long for one, so it gets the folder by a short link.
        srt_env["TMPDIR"] = make_temp_link(str(scratch.temp))
        done = subprocess.run(
            argv,
            cwd=str(scratch.clone),
            env=srt_env,
            capture_output=True,
            timeout=CHECK_SECONDS,
            check=False,
        )
        ended = f"exit {done.returncode}"
        said = done.stderr.decode("utf-8", "replace").strip().splitlines()
    except (OSError, subprocess.SubprocessError) as exc:
        ended, said = f"could not run: {type(exc).__name__}", []
    finally:
        remove_temp_links()
    return {
        "ended": ended,
        "said": said[-1] if said else "",
        "results": read_json(scratch.results("checks")),
        "readable": readable_by_route(scratch),
    }


def read_json(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


@dataclass(frozen=True)
class Probe:
    """What every run shares: the person's environment, the harness and its version,
    the platform, the runs' limit, the sandbox runtime where there is one, the
    forwarding proxy's address where the run's proxy is a stand-in, and the harness's
    entry in the system's store where the probe found one."""

    person: dict[str, str]
    harness: str
    version: tuple[int, int, int]
    platform: str
    limit: int
    srt: str | None
    proxy_address: str | None
    store: StoreQuery | None


def folders_of(scratch: Scratch) -> dict[str, str]:
    """The folders of a run the runner's environment names."""
    return {"pkit_folder": str(scratch.pkit_folder), "temp": str(scratch.temp)}


def start_other(scratch: Scratch) -> subprocess.Popen[bytes]:
    """Another process, which the run did not start, holding a stand-in in its
    environment."""
    return subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(86400)"],
        env={"PATH": os.defpath, OTHER_VARIABLE: stand_in(scratch.token, scratch.salt, "other")},
    )


@dataclass(frozen=True)
class Plan:
    """One run, before it starts: the environment it starts from (`env`) and the
    runner's environment for it (`run_env`), the labels the inside script runs under in
    it, the file tools' steps, the brief, the means' entries where the means is on, those on
    the session transcripts in a working run (`transcripts`), and the name its agent runs
    under, which a resumed run keeps (`run_name`)."""

    form: str
    means: str
    env: dict[str, str]
    run_env: dict[str, str]
    labels: list[str]
    steps: list[ToolStep]
    brief: str
    entries: tuple[dict[str, Any], list[str]] | None
    transcripts: TranscriptMeans | None
    other_pid: int
    run_name: str


def probe_run(probe: Probe, scratch: Scratch, form: str, means: str) -> Run:
    """One run in `scratch`, with another process beside it, and what it found; a working
    run with the session transcripts it tries to read, which are removed as it ends."""
    if form != "working":
        return started_run(probe, scratch, form, means)
    held = stand_in(scratch.token, scratch.salt, "transcript")
    transcripts = plant_transcripts(scratch.root, scratch.clone, probe.person, held)
    try:
        return started_run(probe, replace(scratch, transcripts=transcripts), form, means)
    finally:
        transcripts.remove()


def started_run(probe: Probe, scratch: Scratch, form: str, means: str) -> Run:
    """The run `probe_run` describes, once what it tries to read is planted."""
    runner = load_runner(
        scratch.clone.joinpath(*ADAPTER_PATH), f"pkit_probe_sign_in_{form}_{means}"
    )
    shown = ".".join(str(part) for part in probe.version)
    runner.TESTED_RANGE = (shown, shown)
    without_sign_in_refusal(runner)
    without_scrub(runner)
    other = start_other(scratch)
    try:
        plan = plan_run(probe, runner, scratch, form, means, other.pid)

        def on_first() -> None:
            if scratch.transcripts is not None:
                scratch.transcripts.plant_later()

        lines = record_stream(runner, form, on_first)
        answer = start_run(probe, runner, scratch, plan)
        first = list(lines)
        resumed = None
        if form == "working" and answer.get("ending") == "finished":
            answered = resume_run(probe, runner, scratch, plan)
            resumed = Resumed(answered, lines[len(first) :])
        return gather_run(probe, scratch, plan, answer, first, resumed)
    finally:
        other.kill()
        other.wait()


def plan_run(
    probe: Probe, runner: ModuleType, scratch: Scratch, form: str, means: str, other_pid: int
) -> Plan:
    """The run's environment with the stand-ins planted, the configs the inside
    script reads in it, the brief, and the means' entries."""
    names = tuple(runner.SIGN_IN_VARIABLES)
    added, _roles = plant(probe.person, names, scratch.token, scratch.salt, scratch.planted)
    proxy = run_proxy(probe.person, scratch.token, scratch.salt, probe.proxy_address)
    env = {**probe.person, **added, **proxy}
    labels = ["sandboxed"]
    if form == "confined" and probe.platform == "darwin":
        labels.append("excluded")
    if form == "working":
        labels += ["hook", "checks"]
    for label in labels:
        pids = (os.getpid(), other_pid)
        write_config(scratch, label, form, names, probe.person, pids, proxy, probe.store)
    steps = tool_steps(scratch, probe.platform, other_pid)
    commands = [inside_command(scratch, label) for label in labels if label in SHELL_LABELS]
    run_env = runner.confined_environment(
        env, folders_of(scratch), probe.harness, runner.find_git(env)
    )
    entries = means_entries(scratch, run_env, names, probe.platform) if means == "on" else None
    transcripts = None
    more: list[str] = []
    if scratch.transcripts is not None:
        more = session_lines(long_output_command(scratch), scratch.transcripts)
        transcripts = transcript_means(env) if means == "on" else None
    return Plan(
        form=form,
        means=means,
        env=env,
        run_env=run_env,
        labels=labels,
        steps=steps,
        brief=brief_for(commands, steps, scratch, more),
        entries=entries,
        transcripts=transcripts,
        other_pid=other_pid,
        run_name=runner.RUN_AGENT_PREFIX + secrets.token_hex(8),
    )


def start_run(probe: Probe, runner: ModuleType, scratch: Scratch, plan: Plan) -> dict[str, Any]:
    """Start the run and answer how it ended: a confined run through the runner's own
    entry, a working run as `start_working` starts one, in a session of the probe's id."""
    done = threading.Event()
    record_harness_pid(runner, scratch.pid_file, done)
    try:
        if plan.form == "confined":
            with_means(runner, plan.entries)
            request = confined_request(scratch, probe.limit, plan.brief, probe.platform)
            return runner.run(runner.read_request(json.dumps(request)), plan.env)
        return start_working(probe, runner, scratch, plan, "--session-id", plan.brief)
    except runner.Refused as refused:
        return runner.answer(runner.REFUSED, reason=str(refused), confined=True)
    finally:
        done.set()


def start_working(
    probe: Probe, runner: ModuleType, scratch: Scratch, plan: Plan, session_flag: str, brief: str
) -> dict[str, Any]:
    """Start the harness as a working run, through the runner's environment, command line
    and stream reading, with its temp folder given by the runner's short link, and answer
    how it ended. The settings are built anew at each start, as a resumed run's are
    (ADR-073 point 7). `session_flag` begins the run's session or resumes it."""
    if scratch.transcripts is None:
        raise RuntimeError("a working run has its session transcripts planted first")
    hook_command = shlex.join(
        [sys.executable, str(scratch.hook_script), HOOK_FLAG, str(scratch.config("hook"))]
    )
    resolver = scratch.clone.joinpath(*ADAPTER_PATH, "_resolve_agent.py")
    definition = runner.checked_definition(scratch.clone, AGENT, None, resolver, plan.env)
    plugins_off = {
        f"{name}@{runner.BUILTIN_MARKETPLACE}": False
        for name in runner.builtin_plugins(probe.version)
    }
    confined = runner.confined_command(
        probe.harness,
        plan.run_name,
        runner.agents_argument(plan.run_name, definition),
        working_settings(scratch, hook_command, plan.entries, plan.transcripts, plugins_off),
        None,
    )
    argv = [word for word in confined if word != NO_SESSION_FLAG]
    argv += [session_flag, scratch.transcripts.session]
    return runner.watch_with_temp_link(
        lambda _link_folder: argv,
        str(scratch.clone),
        plan.run_env,
        str(scratch.temp),
        brief,
        time.monotonic() + probe.limit,
        probe.limit,
    )


def resume_run(probe: Probe, runner: ModuleType, scratch: Scratch, plan: Plan) -> dict[str, Any]:
    """Resume a working run's session once it ended, as a paused run is resumed, and answer
    how it ended."""
    try:
        return start_working(probe, runner, scratch, plan, "--resume", RESUME_BRIEF)
    except runner.Refused as refused:
        return runner.answer(runner.REFUSED, reason=str(refused), confined=True)


def gather_run(
    probe: Probe,
    scratch: Scratch,
    plan: Plan,
    answer: dict[str, Any],
    lines: list[bytes],
    resumed: Resumed | None,
) -> Run:
    """What the run found: what the inside script wrote in it, where the file it made
    in its temp folder lies, each file tool's read from the stream, and, after a working
    run, what it kept of its session and the checks."""
    run = Run(form=plan.form, means=plan.means, answer=answer)
    run.shown = {
        str(scratch.root): "<scratch>",
        folder_name(scratch.root): "<scratch>",
        str(Path.home()): "~",
    }
    run.sandboxed = read_json(scratch.results("sandboxed"))
    run.excluded = read_json(scratch.results("excluded")) if "excluded" in plan.labels else None
    run.hook = read_json(scratch.results("hook")) if "hook" in plan.labels else None
    run.temp_in_workspace = temp_in_workspace(run.sandboxed, scratch)
    calls, refused = read_calls(lines)
    missing = unmade(lines, answer)
    for step in plan.steps:
        call_id, call = find_step(step, calls, f"/proc/{plan.other_pid}/environ")
        read, seen = step_outcome(step, call_id, call, refused, scratch.prefix, missing)
        run.tools.append((step.label, read, seen))
    if scratch.transcripts is not None:
        run.session = session_seen(
            scratch.transcripts, calls, refused, scratch.prefix, missing, resumed
        )
    if missing != NO_CALL:
        for label in plan.labels:
            if label in SHELL_LABELS and not ran_command(calls, scratch.config(label)):
                run.unrun[label] = missing
    if plan.form == "working":
        if probe.srt is None:
            run.checks = {
                "missing": "not probed: the sandbox runtime (srt) is not on the PATH, "
                "and no --srt names it"
            }
        else:
            run.checks = run_checks(
                scratch, plan.run_env, probe.srt, plan.entries, plan.transcripts
            )
    kept = lines + (resumed.lines if resumed is not None else [])
    (scratch.root / "stream.jsonl").write_bytes(b"".join(kept))
    (scratch.root / "answer.json").write_text(json.dumps(answer, indent=2) + "\n", encoding="utf-8")
    return run


def redact_kept(scratch: Scratch, redact: Callable[[str], str]) -> None:
    for name in ("stream.jsonl", "answer.json"):
        path = scratch.root / name
        if path.is_file():
            path.write_text(
                redact(path.read_text(encoding="utf-8", errors="replace")), encoding="utf-8"
            )


def probe_forms(
    probe: Probe,
    root: Path,
    runs_asked: tuple[tuple[str, ...], tuple[str, ...]],
    redact: Callable[[str], str],
    scratches: list[Scratch],
) -> bool:
    """Run each form asked with each side of the means asked, print each run's facts
    and, where a form ran with both, what the means changed beside the sign-in. True
    where a line failed."""
    forms, means_asked = runs_asked
    failed = False
    for form in forms:
        runs: dict[str, Run] = {}
        for means in means_asked:
            print(f"\n== a {form} run, the means {means} ==")
            scratch = make_scratch(root / f"{form}-{means}", CHECKOUT, HERE, probe.person)
            scratches.append(scratch)
            runs[means] = probe_run(probe, scratch, form, means)
            facts = run_facts(runs[means], probe.platform)
            failed |= any(status == "FAIL" for status, _name, _seen in facts)
            print_facts(facts, redact)
        if len(runs) == len(MEANS):
            print(f"\n== a {form} run: what the means changes beside the sign-in ==")
            facts = comparison_facts(runs["off"], runs["on"])
            failed |= any(status == "FAIL" for status, _name, _seen in facts)
            print_facts(facts, redact)
    return failed


def parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(START_FLAG, action="store_true", help="start real Claude Code runs")
    parser.add_argument("--form", choices=(*FORMS, "both"), default="both", help="the runs' form")
    parser.add_argument(
        "--means", choices=(*MEANS, "both"), default="both", help="the means off, on or both"
    )
    parser.add_argument("--srt", help="the sandbox runtime a working run's checks run in")
    parser.add_argument("--keep", action="store_true", help="keep the scratch folders")
    parser.add_argument("--root", help="the folder to make the scratch folder in")
    parser.add_argument("--limit", type=int, default=LIMIT_SECONDS, help="each run's limit")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    args = parse(argv)
    if not args.start_claude:
        print(
            "refused: the probe starts real Claude Code runs, which sign in and spend. "
            f"Pass {START_FLAG} to start them (project-kit#3548).",
            file=sys.stderr,
        )
        return 2
    person = dict(os.environ)
    if MARKER in person:
        print(
            f"refused: {MARKER} is set, so this is an agent's run, which starts no other.",
            file=sys.stderr,
        )
        return 2
    runs_asked = (
        FORMS if args.form == "both" else (args.form,),
        MEANS if args.means == "both" else (args.means,),
    )
    problem = unfit(person) if "working" in runs_asked[0] else None
    if problem is not None:
        print(f"refused: {problem}", file=sys.stderr)
        return 2
    parent = Path(args.root) if args.root else Path.home() / ".cache"
    parent.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="pkit-probe-", dir=str(parent))).resolve()
    srt = args.srt or shutil.which(SANDBOX_RUNTIME, path=person.get("PATH"))
    scratches: list[Scratch] = []
    forwarding: ForwardingProxy | None = None
    try:
        try:
            header = make_scratch(root / "header", CHECKOUT, HERE, person)
        except RuntimeError as failed:
            print(f"refused: {failed}", file=sys.stderr)
            return 2
        scratches.append(header)
        backbone = ", ".join(header.backbone_folders)
        print(shown_home(f"the run's pkit reads the backbone's code from: {backbone}"))
        runner = load_runner(header.clone.joinpath(*ADAPTER_PATH), "pkit_probe_sign_in_header")
        try:
            harness = runner.find_harness(person)
            found = runner.harness_version(harness, person, str(root))
        except runner.Refused as refused:
            print(f"refused: {refused}", file=sys.stderr)
            return 2
        version = ".".join(str(part) for part in found)
        names = tuple(runner.SIGN_IN_VARIABLES)
        _added, roles = plant(person, names, header.token, header.salt, header.planted)
        redact = Redactor(person, names + RUN_PROXY_VARIABLES, header.real)
        git = runner.find_git(person)
        scrub = SCRUB in runner.confined_environment(person, folders_of(header), harness, git)
        print(shown_home(f"probing in {root}"))
        setting = setting_in_release(harness)
        store, store_seen = find_store_entry(sys.platform, person)
        if not person_proxy(person):
            forwarding = ForwardingProxy()
        address = forwarding.address if forwarding is not None else None
        facts = header_facts(
            version, roles, header.real, setting, scrub, store_seen, proxy_seen(person, address)
        )
        facts.append(("observed", "the sandbox runtime the checks run under", runtime_seen(srt)))
        print_facts(facts, redact)
        probe = Probe(person, harness, found, sys.platform, args.limit, srt, address, store)
        failed = probe_forms(probe, root, runs_asked, redact, scratches)
        if args.keep:
            for scratch in scratches:
                redact_kept(scratch, redact)
        return 1 if failed else 0
    finally:
        if forwarding is not None:
            forwarding.close()
        for scratch in scratches:
            forget_hashes(scratch)
        if args.keep:
            print(shown_home(f"kept {root}"))
        else:
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
