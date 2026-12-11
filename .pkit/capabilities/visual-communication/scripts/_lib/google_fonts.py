"""The Google Fonts repository on GitHub, read through GitHub's API alone (visual-communication
DEC-088 point 1).

- **One host.** Every request goes to `api.github.com` (`API`), which a sandbox can allow
  alone: the repository and its default branch, the branch's head, a folder's listing and
  each file's bytes as a git blob. No file is fetched from another host, such as the raw
  files' host.
- **Pinned to the default branch's head** when it fetches (`Pinned`). The commit is read
  from the branch, never taken from the caller, since GitHub serves a fork's commit under the
  parent repository's address. Every listing and file is read at that commit.
- **Each blob checked** against the hash its listing gives, so the bytes are those the
  commit holds.
- **The seam** is `get`: one request, its JSON answer's bytes. A test replaces it, and
  everything past it runs as it does against GitHub.
"""

from __future__ import annotations

import base64
import hashlib
import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

#: The one host the command reads, and the repository it reads there.
API = "https://api.github.com"
REPOSITORY = "google/fonts"

#: The repository's address on GitHub, which a staged file's provenance names.
WEB = f"https://github.com/{REPOSITORY}"

#: The status GitHub's API answers a path the commit does not hold with.
NOT_FOUND = 404

#: How long one request may take, in seconds, before the command gives up.
TIMEOUT = 60


class Unreachable(Exception):
    """GitHub's API gave no answer the command can read: the message says why, and `status`
    the HTTP status it answered with, where it answered."""

    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


def get(path: str) -> bytes:
    """The body of GitHub's answer to a GET of `path`, under `API`. Raises Unreachable."""
    request = urllib.request.Request(
        f"{API}{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "pkit-visual-stage-font",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as answer:
            return answer.read()
    except urllib.error.HTTPError as exc:
        raise Unreachable(
            f"GitHub's API answered {exc.code} to {path}: {exc.reason}", exc.code
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise Unreachable(f"GitHub's API could not be reached for {path}: {exc}") from exc


@dataclass(frozen=True)
class Entry:
    """A file of a folder at the pinned commit: its name, its path in the repository and
    its blob's hash."""

    name: str
    path: str
    sha: str


@dataclass(frozen=True)
class Pinned:
    """The repository at its default branch's head, read when the command fetched."""

    commit: str

    def listing(self, folder: str) -> dict[str, Entry] | None:
        """Each file directly in `folder` at the commit, by name; None where the commit holds
        no such folder. Raises Unreachable."""
        quoted = urllib.parse.quote(folder)
        try:
            found = _json(get(f"/repos/{REPOSITORY}/contents/{quoted}?ref={self.commit}"))
        except Unreachable as exc:
            if exc.status == NOT_FOUND:
                return None
            raise
        if not isinstance(found, list):
            return None
        entries = {}
        for each in found:
            if not isinstance(each, Mapping) or each.get("type") != "file":
                continue
            name, path, sha = each.get("name"), each.get("path"), each.get("sha")
            if isinstance(name, str) and isinstance(path, str) and isinstance(sha, str):
                entries[name] = Entry(name, path, sha)
        return entries

    def blob(self, entry: Entry) -> bytes:
        """The bytes of `entry`, checked against its blob's hash. Raises Unreachable."""
        found = _json(get(f"/repos/{REPOSITORY}/git/blobs/{entry.sha}"))
        content = found.get("content") if isinstance(found, Mapping) else None
        if not isinstance(content, str) or found.get("encoding") != "base64":
            raise Unreachable(f"GitHub's API gave no bytes of {entry.path}")
        try:
            data = base64.b64decode(content)
        except ValueError as exc:
            raise Unreachable(f"GitHub's API gave bytes of {entry.path} it cannot decode") from exc
        if _blob_sha(data) != entry.sha:
            raise Unreachable(
                f"the bytes GitHub's API gave of {entry.path} do not match its hash, {entry.sha}"
            )
        return data

    def address(self, path: str) -> str:
        """The address of the file at `path` in the repository, pinned to the commit."""
        return f"{WEB}/blob/{self.commit}/{path}"


def pinned() -> Pinned:
    """The repository at its default branch's head, as GitHub's API gives it now. Raises
    Unreachable."""
    repository = _json(get(f"/repos/{REPOSITORY}"))
    branch = repository.get("default_branch") if isinstance(repository, Mapping) else None
    if not isinstance(branch, str) or not branch:
        raise Unreachable(f"GitHub's API named no default branch of {REPOSITORY}")
    head = _json(get(f"/repos/{REPOSITORY}/branches/{urllib.parse.quote(branch, safe='')}"))
    commit = head.get("commit") if isinstance(head, Mapping) else None
    sha = commit.get("sha") if isinstance(commit, Mapping) else None
    if not isinstance(sha, str) or len(sha) != 40:
        raise Unreachable(f"GitHub's API gave no head of the branch `{branch}` of {REPOSITORY}")
    return Pinned(sha)


def _json(body: bytes) -> Any:
    try:
        return json.loads(body)
    except (ValueError, UnicodeDecodeError) as exc:
        raise Unreachable(f"GitHub's API gave an answer that is no JSON: {exc}") from exc


def _blob_sha(data: bytes) -> str:
    """The hash git gives the blob of `data`."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
