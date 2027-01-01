"""The harness's sign-in in a working run: the routes its programs and its checks could reach
it by, and the means that close them (ADR-120 points 2 to 4).

It builds on the sign-in module (`_sign_in.py`), which holds the one declaration of confirmed
means, and on the transcripts' (`_sign_in_transcripts.py`). A working run opens more routes
than a confined one, whose reads hide the home folder: each sign-in file, each usual copy
that exists, the session transcripts always, and each of them to a check again.

A route to a check is confirmed by the release of the sandbox runtime the checks run in,
and every other by the harness's (ADR-120 point 3).

It imports the standard library, Python 3.9's, as the runner.
"""

from __future__ import annotations

import os
from typing import NamedTuple

import _sign_in as sign_in
import _sign_in_transcripts as transcripts
from _sign_in import OpenRoute


class WorkingMeans(NamedTuple):
    """What a working run carries to hide the sign-in: the credential setting, the native
    denies, the permission settings beside them, and the paths a check may not read."""

    credentials: dict[str, list[dict[str, str]]]
    denies: tuple[str, ...]
    permissions: dict[str, bool]
    check_denies: tuple[str, ...]


def usual_copies(env: dict[str, str]) -> list[str]:
    """Each usual copy of the sign-in that exists (ADR-120 point 1)."""
    home = env.get("HOME") or os.path.expanduser("~")
    candidates = [os.path.join(home, name) for name in sign_in.USUAL_COPIES]
    candidates += [
        os.path.join(folder, name)
        for folder in sign_in.configuration_folders(env)
        for name in sign_in.HARNESS_COPIES
    ]
    return [path for path in dict.fromkeys(candidates) if os.path.exists(path)]


def means(env: dict[str, str], platform: str) -> WorkingMeans:
    """The means the run's settings and its checks' sandbox carry. Raises `OSError` where a
    folder of the transcripts cannot be made or is missing, since a deny of it would then
    hide nothing."""
    transcripts.make_transcript_folders(env)
    session = transcripts.transcript_means(env)
    plain = sign_in.means(env, platform)
    assert plain.credentials is not None  # the sign-in module always gives the setting
    copies = [spelling for path in usual_copies(env) for spelling in sign_in.spellings(path)]
    copies = list(dict.fromkeys(copies))
    files = [*plain.credentials["files"], *({"path": path, "mode": "deny"} for path in copies)]
    denied = [entry["path"] for entry in files]
    return WorkingMeans(
        credentials={**plain.credentials, "files": [*files, *session.files]},
        denies=(*plain.denies, *(sign_in.read_deny(path) for path in copies)),
        permissions=session.permissions,
        check_denies=tuple(dict.fromkeys((*denied, *session.check_denies))),
    )


def routes(env: dict[str, str], platform: str) -> tuple[list[OpenRoute], list[str]]:
    """The routes the sign-in opens in a working run, and why no deny closes one."""
    found, problems = sign_in.environment_routes(env, platform)
    _, proxies = sign_in.carried(env)
    if proxies:
        what = ", ".join(proxies)
        found.append(OpenRoute("proxy-password-to-check", "checks-sandbox-proxy", what))
    for path in sign_in.sign_in_paths(env):
        kind = "credential-setting-folder" if os.path.isdir(path) else "credential-setting"
        found += [
            OpenRoute("file-to-shell", kind, path),
            OpenRoute("file-to-file-tools", "read-deny", path),
            OpenRoute("file-to-check", "checks-sandbox-deny", path),
        ]
        problems += _pattern_problems(path)
    for path in usual_copies(env):
        found += [
            OpenRoute("usual-copy-to-shell", "credential-setting", path),
            OpenRoute("usual-copy-to-file-tools", "read-deny", path),
            OpenRoute("usual-copy-to-check", "checks-sandbox-deny", path),
        ]
        problems += _pattern_problems(path)
    opened, unnamed = transcripts.transcript_routes(env)
    return [*found, *opened], [*problems, *unnamed]


def _pattern_problems(path: str) -> list[str]:
    if any(sign_in.PATTERN.search(spelling) for spelling in sign_in.spellings(path)):
        return [f"the sign-in file {path} holds a character a deny rule reads as a pattern"]
    return []


def refusals(
    env: dict[str, str], platform: str, harness: str | None, runtime: str | None
) -> list[str]:
    """Why a working run is refused for a route its sign-in opens: to its own programs on
    the *harness*'s release, and to a check on the sandbox *runtime*'s. A release that is
    not known is another cause's, and leaves its routes unread."""
    opened, problems = routes(env, platform)
    to_checks = [route for route in opened if route.route in sign_in.CHECK_ROUTES]
    to_run = [route for route in opened if route.route not in sign_in.CHECK_ROUTES]
    asked = ((to_run, problems, harness), (to_checks, [], runtime))
    root = sign_in.runs_as_root()
    found = [
        sign_in.refusal(some, why, release, platform, sign_in.WORKING, root)
        for some, why, release in asked
        if release is not None
    ]
    return [reason for reason in found if reason is not None]
