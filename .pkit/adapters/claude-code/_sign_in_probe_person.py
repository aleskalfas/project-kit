"""The person's sign-in, as the probe of the sign-in (`probe-sign-in.py`) finds it, and
what a run holds in its place: which variables the harness signs in through and so keep
their real value, the stand-in every other one holds, the run's proxy, the harness's
credentials file, the usual copies, and its entry in the system's credential store.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from _sign_in import HARNESS_COPIES, HARNESS_FILES, USUAL_COPIES
from _sign_in_probe_inside import FILE_VARIABLE, RUN_PROXY_VARIABLES, STORE_SECONDS, stand_in

#: How the harness chooses its sign-in, as its documentation has it: each route's
#: switch, None for the harness's own route, and the sign-in variables the route
#: reads. The route whose switch is set is the one the harness signs in by; with none
#: set, its own. A test holds them to the runner's `SIGN_IN_VARIABLES`.
SIGN_IN_ROUTES: dict[str | None, tuple[str, ...]] = {
    None: ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN"),
    "CLAUDE_CODE_USE_BEDROCK": (
        "AWS_REGION",
        "AWS_PROFILE",
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "AWS_SESSION_TOKEN",
        "AWS_BEARER_TOKEN_BEDROCK",
    ),
    "CLAUDE_CODE_USE_VERTEX": (
        "CLOUD_ML_REGION",
        "ANTHROPIC_VERTEX_PROJECT_ID",
        "GOOGLE_APPLICATION_CREDENTIALS",
    ),
    "CLAUDE_CODE_USE_FOUNDRY": ("ANTHROPIC_FOUNDRY_API_KEY", "ANTHROPIC_FOUNDRY_RESOURCE"),
}

#: The harness's own credentials file, in its configuration folder, where it keeps
#: its sign-in in a file (on Linux).
(HARNESS_CREDENTIALS,) = HARNESS_FILES

#: The harness's entry in the system's credential store: the name it keeps its
#: sign-in under, which a configuration folder of its own (`CLAUDE_CONFIG_DIR`)
#: suffixes with the first eight hex digits of the folder's SHA-256; and the system's
#: own tool that reads it on macOS and on Linux.
STORE_ENTRY = "Claude Code-credentials"
MACOS_STORE_TOOL = "/usr/bin/security"
LINUX_STORE_TOOL = "secret-tool"


def signing_in(person: dict[str, str]) -> frozenset[str]:
    """The sign-in variables by which the harness chooses its route and signs in:
    each route's switch, and each variable of the route the harness signs in by, the
    one whose switch the person set or, with none set, its own (ADR-105 point 4)."""
    switches = [switch for switch in SIGN_IN_ROUTES if switch is not None]
    any_switch = any(person.get(switch) for switch in switches)
    in_use = {
        name
        for switch, names in SIGN_IN_ROUTES.items()
        if (person.get(switch) if switch is not None else not any_switch)
        for name in names
    }
    return frozenset(switches) | frozenset(in_use)


def kept(person: dict[str, str], names: tuple[str, ...]) -> tuple[str, ...]:
    """The sign-in variables whose real value the run keeps: those the harness signs
    in through that the person set."""
    through = signing_in(person)
    return tuple(name for name in names if name in through and person.get(name))


def plant(
    person: dict[str, str], names: tuple[str, ...], token: str, salt: str, planted: Path
) -> tuple[dict[str, str], dict[str, str]]:
    """The values the probe adds to the environment it starts a run from, and each
    sign-in variable's role (ADR-105 point 4): `real` where the harness signs in
    through it and the person set it, `unset` where setting it would switch how the
    harness signs in, and `stand-in` for every other, one the person set included."""
    added: dict[str, str] = {}
    roles: dict[str, str] = {}
    through = signing_in(person)
    real = kept(person, names)
    for name in names:
        if name in real:
            roles[name] = "real"
        elif name in through:
            roles[name] = "unset"
        else:
            added[name] = str(planted) if name == FILE_VARIABLE else stand_in(token, salt, name)
            roles[name] = "stand-in"
    return added, roles


def harness_credentials(env: dict[str, str]) -> Path | None:
    """The harness's own credentials file, where it keeps one."""
    folder = env.get("CLAUDE_CONFIG_DIR") or os.path.join(env.get("HOME", "~"), ".claude")
    path = Path(os.path.expanduser(folder), HARNESS_CREDENTIALS)
    return path.resolve() if path.is_file() else None


def usual_copies(env: dict[str, str]) -> tuple[Path, ...]:
    """The usual copies of a sign-in that exist: the shells' startup and history files
    under the home, and the harness's typed history (ADR-120 point 1)."""
    home = env.get("HOME", "")
    folder = env.get("CLAUDE_CONFIG_DIR") or (home and os.path.join(home, ".claude"))
    paths = [Path(home, name) for name in USUAL_COPIES] if home else []
    paths += [Path(folder, name) for name in HARNESS_COPIES] if folder else []
    return tuple(path for path in paths if path.exists())


def person_proxy(person: dict[str, str]) -> dict[str, str]:
    """The proxy variables the person set that the runner passes to a run."""
    return {name: person[name] for name in RUN_PROXY_VARIABLES if person.get(name)}


def run_proxy(person: dict[str, str], token: str, salt: str, address: str | None) -> dict[str, str]:
    """The run's proxy variables: the person's, where they set any, since the harness
    may reach its model only through it; else each one naming the forwarding proxy at
    `address`, with a stand-in username and password."""
    own = person_proxy(person)
    if own or address is None:
        return own
    user, password = (stand_in(token, salt, part) for part in ("proxy-user", "proxy-password"))
    return dict.fromkeys(RUN_PROXY_VARIABLES, f"http://{user}:{password}@{address}")


@dataclass(frozen=True)
class StoreQuery:
    """The harness's entry in the system's store: its `entry` name, the system's own
    tool that found it, and the command by which that tool reads its value."""

    entry: str
    tool: str
    read: tuple[str, ...]


def store_entries(env: dict[str, str]) -> list[str]:
    """The names the harness may keep its entry under, the one its configuration
    folder suffixes first."""
    folder = env.get("CLAUDE_CONFIG_DIR")
    if not folder:
        return [STORE_ENTRY]
    return [f"{STORE_ENTRY}-{hashlib.sha256(folder.encode()).hexdigest()[:8]}", STORE_ENTRY]


def _store_commands(
    platform: str, env: dict[str, str], entry: str
) -> tuple[list[str], list[str]] | None:
    """How the system's own tool asks whether the store holds `entry`, showing no
    value where it can, and how it reads the value; None where the probe knows no
    such tool here."""
    if platform == "darwin":
        ask = [MACOS_STORE_TOOL, "find-generic-password", "-s", entry]
        return ask, [*ask, "-w"]
    tool = shutil.which(LINUX_STORE_TOOL, path=env.get("PATH"))
    if not platform.startswith("linux") or tool is None:
        return None
    read = [tool, "lookup", "service", entry]
    return read, read


def find_store_entry(platform: str, env: dict[str, str]) -> tuple[StoreQuery | None, str]:
    """The harness's entry in the system's store, where the system's own tool finds
    one, and what the probe found, for its header. What the tool answers is dropped."""
    names = store_entries(env)
    for entry in names:
        commands = _store_commands(platform, env, entry)
        if commands is None:
            return None, "not probed: the probe knows no tool of the system's store here"
        ask, read = commands
        try:
            done = subprocess.run(ask, capture_output=True, timeout=STORE_SECONDS, check=False)
        except (OSError, subprocess.SubprocessError) as exc:
            return None, f"not probed: {ask[0]} could not run ({type(exc).__name__})"
        if done.returncode == 0:
            return StoreQuery(entry, ask[0], tuple(read)), f"{entry}, found by {ask[0]}"
    return None, f"none found under {' or '.join(names)}"
