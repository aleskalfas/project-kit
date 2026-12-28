"""The header of the probe of the sign-in (`probe-sign-in.py`): the release, the platform
and the sandbox runtime it runs on, and how the harness signs in there.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from _sign_in_probe_inside import CHUNK_BYTES, RUN_PROXY_VARIABLES
from _sign_in_probe_output import Fact, shown_home
from _sign_in_probe_person import person_proxy

#: What the harness's executable holds where its release has the credential setting:
#: the setting's keys, as its settings schema names them.
SETTING_KEYS = ("sandbox.credentials.envVars", "sandbox.credentials.files")


def setting_in_release(harness: str) -> list[str] | None:
    """Which of the credential setting's keys the harness's executable names; None
    where it cannot be read."""
    needles = {key: key.encode() for key in SETTING_KEYS}
    found: set[str] = set()
    overlap = max(len(needle) for needle in needles.values())
    try:
        with open(os.path.realpath(harness), "rb") as handle:
            tail = b""
            while len(found) < len(needles):
                chunk = handle.read(8 * CHUNK_BYTES)
                if not chunk:
                    break
                window = tail + chunk
                found.update(key for key, needle in needles.items() if needle in window)
                tail = window[-overlap:]
    except OSError:
        return None
    return [key for key in SETTING_KEYS if key in found]


def header_facts(
    version: str,
    roles: dict[str, str],
    real: Path | None,
    setting: list[str] | None,
    scrub: bool,
    store: str,
    proxy: str,
) -> list[Fact]:
    """What the probe ran on, how the harness signs in there, what the probe found of
    its entry in the system's store (`store`), and what the run's proxy is (`proxy`)."""
    machine = os.uname()
    real_names = [name for name, role in roles.items() if role == "real"]
    planted = [name for name, role in roles.items() if role == "stand-in"]
    return [
        (
            "observed",
            "the release and the platform",
            f"Claude Code {version} on {sys.platform} {machine.release} {machine.machine}, "
            + ("as root" if os.geteuid() == 0 else "not as root"),
        ),
        (
            "observed",
            "the release has the credential setting",
            "cannot read the harness's executable"
            if setting is None
            else (
                f"yes: it names {', '.join(setting)}"
                if setting
                else "no: its executable names none of its keys"
            ),
        ),
        (
            "observed",
            "the harness signs in through",
            f"the variables {', '.join(real_names)}, with their real values"
            if real_names
            else "no variable: a file or the system's store",
        ),
        (
            "observed",
            "the harness's credentials file",
            shown_home(str(real)) if real is not None else "none",
        ),
        ("observed", "the harness's entry in the system's store", store),
        ("observed", "the variables holding stand-ins", ", ".join(planted) or "none"),
        ("observed", "the run's proxy", proxy),
        (
            "observed",
            "the runner's credential scrub",
            "the runner sets it, and the probe leaves it out of every run (ADR-105 point 1)"
            if scrub
            else "the runner leaves it out",
        ),
    ]


def runtime_release(srt: str) -> str | None:
    """The sandbox runtime's release, read from the package beside its executable, since
    the routes to a check are declared by it (ADR-120 point 3); None where none is found."""
    for folder in Path(srt).resolve().parents:
        package = folder / "package.json"
        if not package.is_file():
            continue
        try:
            data = json.loads(package.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return str(data["version"]) if data.get("version") else None
    return None


def runtime_seen(srt: str | None) -> str:
    """The sandbox runtime the checks run under, for the probe's header."""
    if srt is None:
        return "none: the checks are not run"
    release = runtime_release(srt)
    return (
        f"{shown_home(srt)}, release {release}"
        if release
        else f"{shown_home(srt)}, release unknown"
    )


def proxy_seen(person: dict[str, str], address: str | None) -> str:
    """What the run's proxy is, for the probe's header."""
    own = person_proxy(person)
    if own:
        return f"the person's own, kept in {', '.join(own)}"
    return (
        f"a stand-in in {', '.join(RUN_PROXY_VARIABLES)}: the probe's forwarding proxy at "
        f"{address}, with a stand-in username and password"
    )
