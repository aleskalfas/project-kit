"""The hosts where the credentials of a project's remote or work tracker reach, which no
host a working run may reach covers (ADR-073 point 3).

A platform may give every process its credentials for the code host. So a program the
builder runs, were the host listed, could push or write to the tracker with them. The
adapter declares those hosts for the code hosts it knows, and a list that is not empty is
refused for any other, since what its credentials reach is not known.

It imports the standard library, Python 3.9's, as the runner.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from urllib.parse import urlsplit

#: GitHub's own hosts: its site and API, its uploads, its raw files, its packages and its
#: registry of containers, where the account's tokens sign in.
GITHUB = (
    "github.com",
    "*.github.com",
    "*.githubusercontent.com",
    "ghcr.io",
    "*.ghcr.io",
    "*.githubapp.com",
)

#: The domain of an enterprise's own GitHub in the cloud: `<name>.ghe.com`.
GITHUB_ENTERPRISE = ".ghe.com"

#: A remote written as the `ssh` command takes it: `[user@]host:path`.
_SCP_LIKE = re.compile(r"(?:[^@/:]+@)?(\[[^\]]+\]|[^/:]+):(?!//)")
_LABEL = re.compile(r"[a-z0-9_](?:[a-z0-9_-]*[a-z0-9_])?")


def host_of(remote: str) -> str | None:
    """The host a remote's address reaches, in lower case, or None for a folder of this
    machine."""
    if "://" in remote:
        parts = urlsplit(remote)
        return None if parts.scheme == "file" else (parts.hostname or "").lower()
    match = _SCP_LIKE.match(remote)
    return match.group(1).lower() if match else None


def credential_hosts(host: str) -> tuple[str, ...] | None:
    """The hosts where the credentials of the code host *host* reach, or None where the
    adapter declares none."""
    host = host.lower().rstrip(".")
    if host == "github.com" or host.endswith(".github.com"):
        return GITHUB
    if host.endswith(GITHUB_ENTERPRISE):
        name = host[: -len(GITHUB_ENTERPRISE)].rpartition(".")[2]
        return (f"{name}{GITHUB_ENTERPRISE}", f"*.{name}{GITHUB_ENTERPRISE}")
    return None


def problems(listed: Iterable[str], remotes: Iterable[str], tracker: str) -> list[str]:
    """Why the hosts *listed* for a run are refused, each reason on its own: one that is no
    plain name, one that covers a host where the credentials of a remote or of the
    *tracker* reach, and, for a list that is not empty, a remote or a tracker the adapter
    knows no such hosts of."""
    listed = list(listed)
    found = [
        f"the host {entry!r} is not a host's name, with at most one wildcard, `*.`, before it"
        for entry in listed
        if not _is_name(entry)
    ]
    protected = {host: credential_hosts(host) for host in dict.fromkeys((*remotes, tracker))}
    for host, reached in protected.items():
        if reached is None:
            if listed:
                found.append(
                    f"the adapter does not know where the credentials of {host or 'a remote'} "
                    "reach, so a run there may reach no host"
                )
            continue
        found += [
            f"the host {entry!r} reaches {own!r}, where the credentials of {host} reach"
            for entry in listed
            for own in reached
            if _meet(entry, own)
        ]
    return list(dict.fromkeys(found))


def _is_name(entry: str) -> bool:
    """Whether *entry* is a host's name with no address among it: a number in its last
    label makes it one of an address's spellings, which names no host the list can
    compare."""
    name = entry.lower().rstrip(".")
    name = name[2:] if name.startswith("*.") else name
    labels = name.split(".")
    return all(_LABEL.fullmatch(label) for label in labels) and not labels[-1][0].isdigit()


def _meet(one: str, other: str) -> bool:
    """Whether two entries cover a common host, a wildcard covering its own domain too."""
    first, second = (entry.lower().rstrip(".") for entry in (one, other))
    wide_first, wide_second = first.startswith("*"), second.startswith("*")
    first, second = first.lstrip("*").lstrip("."), second.lstrip("*").lstrip(".")
    return (
        first == second
        or (wide_first and ("." + second).endswith("." + first))
        or (wide_second and ("." + first).endswith("." + second))
    )
