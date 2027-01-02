"""The settings, the environment and the command line of a working run (ADR-073 points 2 to 4).

Everything here comes from the default branch's head, the request and the machine, and
nothing from the run's clone:

- **allowed** is what the project's own settings file allows at that head, and a permission
  given once; refused, what its asks and denies catch;
- **denied** on top are the build's own denies, every deny of the settings files the run
  leaves out, and reads of what the run may not see: the sign-in, the caller's clone, the
  files the project's sandbox names, the signing key and the signing agents' sockets, and
  the backbone's records of runs;
- **the sandbox** is on and fails closed, writes the clone alone, and reaches the listed
  hosts alone. The harness's own tools that fetch from the network are denied, since the
  sandbox does not hold them;
- **the hook** is the head's own, told by its command line to judge by the head's model and
  for the run's agent, and to take the clone for the project.

It imports the standard library, Python 3.9's, as the runner.
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, NamedTuple

import _sign_in as sign_in
from _sign_in_transcripts import FILE_TOOL_READS_BLOCK
from _sign_in_working import WorkingMeans

HOOK = "permission-hook.py"
HOOK_EVENT = "PreToolUse"

#: The harness's tools that reach the network outside the sandbox.
NETWORK_TOOLS = ("WebFetch", "WebSearch")

#: What a working run's settings always hold, over a confined run's.
FIXED: dict[tuple[str, ...], Any] = {
    ("permissions", "defaultMode"): "dontAsk",
    ("permissions", "disableBypassPermissionsMode"): "disable",
    ("permissions", FILE_TOOL_READS_BLOCK): True,
    ("sandbox", "enabled"): True,
    ("sandbox", "failIfUnavailable"): True,
    ("sandbox", "autoAllowBashIfSandboxed"): False,
    ("sandbox", "allowUnsandboxedCommands"): False,
    ("sandbox", "excludedCommands"): [],
    ("autoMemoryEnabled",): False,
}

#: The closed set of flags of the working form, and the values that never differ. None
#: approves a call or loads a settings file. It keeps the session, which a question's
#: answer resumes.
FLAGS = {
    "-p": False,
    "--setting-sources": True,
    "--settings": True,
    "--agents": True,
    "--agent": True,
    "--permission-mode": True,
    "--permission-prompts": True,
    "--tools": True,
    "--strict-mcp-config": False,
    "--disable-slash-commands": False,
    "--session-id": True,
    "--resume": True,
    "--output-format": True,
    "--verbose": False,
    "--include-hook-events": False,
    "--effort": True,
}
VALUES = {
    "--setting-sources": "",
    "--permission-mode": "dontAsk",
    "--permission-prompts": "none",
    "--output-format": "stream-json",
}

#: The folder in the run's own for the toolchain's caches, and the variable each tool
#: takes its cache's place from.
CACHES = ".caches"
CACHE_VARIABLES = {
    "XDG_CACHE_HOME": "xdg",
    "UV_CACHE_DIR": "uv",
    "PIP_CACHE_DIR": "pip",
    "NPM_CONFIG_CACHE": "npm",
    "GOCACHE": "go-build",
    "GOMODCACHE": "go-mod",
    "CARGO_HOME": "cargo",
}

_GIT_SECONDS = 30


class Places(NamedTuple):
    """The run's folders: the caller's clone, the default branch's head, the clone, the
    run's own folder in it, the folder that holds its settings, and the folder of every
    run's record."""

    project_root: str
    head: str
    clone: str
    workspace: str
    temp: str
    folder: str
    records: str


def head_settings(head: str) -> dict[str, Any]:
    """The project's settings file at the default branch's head, or an empty one where it
    has none. Raises `ValueError` or `OSError` where it cannot be read."""
    path = Path(head) / ".claude" / "settings.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} is no JSON object")
    return data


def project_rules(settings: dict[str, Any]) -> dict[str, list[str]]:
    """The allows, the asks and the denies of the project's settings. Raises `ValueError`."""
    permissions = settings.get("permissions") or {}
    if not isinstance(permissions, dict):
        raise ValueError("the project's permissions are no object")
    rules: dict[str, list[str]] = {}
    for side in ("allow", "ask", "deny"):
        listed = permissions.get(side) or []
        if not isinstance(listed, list) or not all(isinstance(rule, str) for rule in listed):
            raise ValueError(f"the project's {side} rules are not a list of rules")
        rules[side] = listed
    return rules


def project_denied_reads(settings: dict[str, Any], home: str) -> list[str]:
    """The paths the project's sandbox settings keep its commands from reading, such as
    other tools' credential files (ADR-008), as absolute paths. Raises `ValueError`."""
    sandbox = settings.get("sandbox") or {}
    filesystem = (sandbox.get("filesystem") or {}) if isinstance(sandbox, dict) else None
    listed = (filesystem.get("denyRead") or []) if isinstance(filesystem, dict) else None
    if not isinstance(listed, list) or not all(isinstance(path, str) for path in listed):
        raise ValueError("the project's denied reads are not a list of paths")
    paths = [home + path[1:] if path.startswith("~/") else path for path in listed]
    # A `//` opens an absolute path in the harness's own rules.
    return [os.path.normpath("/" + path.lstrip("/")) for path in paths if path.startswith("/")]


def signing_paths(project_root: str, env: dict[str, str]) -> list[str]:
    """The person's signing key, its private counterpart, and the sockets of the signing
    agents, those that exist (ADR-073 point 2). Raises `OSError` or `ValueError` where git
    does not say which key signs."""
    home = env.get("HOME") or os.path.expanduser("~")
    runtime = env.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    try:
        asked = subprocess.run(
            ["git", "config", "--type=path", "--get", "user.signingKey"],
            cwd=project_root,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=_GIT_SECONDS,
            check=False,
        )
    except subprocess.SubprocessError as exc:
        raise OSError(f"git does not say which key signs: {exc}") from None
    if asked.returncode not in (0, 1):
        raise ValueError("git does not say which key signs in the caller's clone")
    key = os.fsdecode(asked.stdout).strip()
    candidates = [
        env.get("GNUPGHOME") or os.path.join(home, ".gnupg"),
        os.path.join(home, ".1password"),
        os.path.join(runtime, "gnupg"),
        os.path.join(runtime, "keyring"),
        env.get("SSH_AUTH_SOCK", ""),
        (env.get("GPG_AGENT_INFO") or "").split(":")[0],
    ]
    if os.path.isabs(key):
        candidates += [key, key[: -len(".pub")] if key.endswith(".pub") else key + ".pub"]
    return [path for path in candidates if os.path.isabs(path) and os.path.exists(path)]


def caller_paths(project_root: str, env: dict[str, str]) -> list[str]:
    """The caller's clone, and the folder that holds its history where that lies elsewhere,
    as for a linked working tree."""
    paths = [project_root]
    try:
        asked = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            cwd=project_root,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=_GIT_SECONDS,
            check=True,
        )
    except subprocess.SubprocessError as exc:
        raise OSError(
            f"git does not say where the caller's clone keeps its history: {exc}"
        ) from None
    common = os.fsdecode(asked.stdout).strip()
    if not any(sign_in.within(common, spelling) for spelling in sign_in.spellings(project_root)):
        paths.append(common)
    return paths


def denied_reads(places: Places, env: dict[str, str], settings: dict[str, Any]) -> list[str]:
    """Every path beside the sign-in's that no command of the run or of a check reads, in
    each spelling. Raises `OSError` or `ValueError`."""
    home = env.get("HOME") or os.path.expanduser("~")
    named = [
        *caller_paths(places.project_root, env),
        places.records,
        *signing_paths(places.project_root, env),
        *project_denied_reads(settings, home),
    ]
    return list(dict.fromkeys(spelling for path in named for spelling in sign_in.spellings(path)))


def hook_registration(head: str, agent: str) -> dict[str, Any]:
    """The head's permission hook, on every tool's call, judging by the head's model."""
    hook = Path(head, ".pkit", "adapters", "claude-code", HOOK)
    words = [sys.executable, str(hook), "--model-root", head, "--subject", f"agent:{agent}"]
    return {
        HOOK_EVENT: [{"matcher": "*", "hooks": [{"type": "command", "command": shlex.join(words)}]}]
    }


def build(
    runner: ModuleType,
    request: dict[str, Any],
    places: Places,
    env: dict[str, str],
    version: tuple[int, int, int],
    means: WorkingMeans,
) -> dict[str, Any]:
    """The run's settings, checked against the part of the harness's schema they use, since
    a run that nobody watches skips a value the harness rejects. Raises the runner's
    `Refused`, `OSError` or `ValueError`."""
    working = request["working"]
    project = head_settings(places.head)
    rules = project_rules(project)
    reads = denied_reads(places, env, project)
    left_out = runner.left_out_settings(env, Path(places.head), Path(places.project_root))
    denies = [
        *(runner.render_rule(rule) for rule in working["denies"]),
        *NETWORK_TOOLS,
        *rules["deny"],
        *runner.settings_denies(left_out),
        *means.denies,
        *(sign_in.read_deny(path) for path in reads if not sign_in.PATTERN.search(path)),
    ]
    once = [] if working["allow_once"] is None else [working["allow_once"]]
    settings: dict[str, Any] = {}
    fixed = {
        **FIXED,
        ("sandbox", "network", "allowedDomains"): list(working["hosts"]),
        ("sandbox", "filesystem", "denyRead"): reads,
        ("sandbox", "credentials"): means.credentials,
        ("enabledPlugins",): {
            f"{name}@{runner.BUILTIN_MARKETPLACE}": False
            for name in runner.builtin_plugins(version)
        },
    }
    for path, value in {
        **fixed,
        ("permissions", "allow"): list(dict.fromkeys([*rules["allow"], *once])),
        ("permissions", "ask"): rules["ask"],
        ("permissions", "deny"): list(dict.fromkeys(denies)),
    }.items():
        place = settings
        for key in path[:-1]:
            place = place.setdefault(key, {})
        place[path[-1]] = value
    schema = {
        **runner.SETTINGS_SCHEMA,
        "permissions": {
            **runner.SETTINGS_SCHEMA["permissions"],
            "ask": runner.RULES,
            FILE_TOOL_READS_BLOCK: bool,
        },
    }
    problems = runner.settings_problems(settings, schema, fixed, denies)
    if problems:
        raise runner.Refused("the run's settings fail the working form: " + "; ".join(problems))
    return {**settings, "hooks": hook_registration(places.head, request["agent"])}


def environment(
    runner: ModuleType, env: dict[str, str], places: Places, harness: str, marker: str
) -> dict[str, str]:
    """The harness's environment (ADR-066 point 4, ADR-073 point 2): the variables a
    confined run keeps, the runner's PATH less what lies in the caller's clone or names no
    absolute folder, the tools' caches in the run's own folder, and the run's id as its
    marker. It names no signing agent, and never sets the harness's credential scrub."""
    own = sign_in.spellings(places.project_root)
    folders = [os.path.dirname(harness), *env.get("PATH", "").split(os.pathsep)]
    folders = [
        folder
        for folder in (*folders, *runner.SYSTEM_PATH)
        if os.path.isabs(folder)
        and not any(
            sign_in.within(each, root) for each in sign_in.spellings(folder) for root in own
        )
    ]
    kept = {
        key: value
        for key, value in env.items()
        if key in runner.KEPT_VARIABLES or key in runner.SIGN_IN_VARIABLES or key.startswith("LC_")
    }
    caches = os.path.join(places.workspace, CACHES)
    return {
        **kept,
        "PATH": os.pathsep.join(dict.fromkeys(folders)),
        **{name: os.path.join(caches, folder) for name, folder in CACHE_VARIABLES.items()},
        **dict.fromkeys(runner.TEMP_VARIABLES, places.temp),
        runner.MARKER: marker,
    }


def without_sign_in(runner: ModuleType, env: dict[str, str]) -> dict[str, str]:
    """A check's environment: the run's, less every sign-in variable (ADR-120 point 4)."""
    return {name: value for name, value in env.items() if name not in runner.SIGN_IN_VARIABLES}


def command(
    runner: ModuleType,
    harness: str,
    settings: Path,
    run_name: str,
    agents: str,
    tools: str,
    session: tuple[str, str],
    effort: str | None,
) -> list[str]:
    """The command line: the closed set's flags and nothing else. *session* is the flag that
    begins the run's session or resumes it, and the session's id."""
    argv = [
        harness,
        "-p",
        "--setting-sources",
        VALUES["--setting-sources"],
        "--settings",
        str(settings),
        "--agents",
        agents,
        "--agent",
        run_name,
        "--permission-mode",
        VALUES["--permission-mode"],
        "--permission-prompts",
        VALUES["--permission-prompts"],
        "--tools",
        tools,
        "--strict-mcp-config",
        "--disable-slash-commands",
        *session,
        "--output-format",
        VALUES["--output-format"],
        "--verbose",
        "--include-hook-events",
    ]
    if effort is not None:
        argv += ["--effort", effort]
    runner.check_flags(argv, FLAGS, VALUES)
    return argv
