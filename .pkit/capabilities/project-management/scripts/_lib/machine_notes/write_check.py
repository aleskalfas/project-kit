"""The write check: whether an account may write in the repository
([project-management:DEC-058-state-issues]).

The one place that asks GitHub for an account's permission on the repository
([pkit:ADR-119] point 6). GitHub's association of a comment's author does not prove
write access, since a member or a collaborator may hold read access alone.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

# Both forms, since a test may put `_lib` itself on the import path.
try:
    from _lib import comment_log
except ImportError:  # pragma: no cover
    import comment_log  # type: ignore[no-redef]

#: Access levels GitHub records that count as write access or more.
WRITE_LEVELS = frozenset({"admin", "maintain", "write"})

#: A ``gh`` runner: takes the argv, returns what ``subprocess.run`` returns.
Gh = Callable[[list[str]], Any]


@dataclass(frozen=True)
class Writers:
    """Who may write, as the caller passes it (ADR-071 point 3).

    Where the membership gate is closed, the members' logins; where it is open,
    anyone GitHub records as having write access or more. The caller says which,
    so the check never infers the gate's mode.
    """

    gate_open: bool
    logins: frozenset[str] = frozenset()

    @classmethod
    def closed(cls, logins: Iterable[str]) -> Writers:
        return cls(gate_open=False, logins=frozenset(str(x) for x in logins if x))

    @classmethod
    def open(cls) -> Writers:
        return cls(gate_open=True)


class WriteCheck:
    """The write check of one run, which keeps each author's judged access."""

    def __init__(self, gh: Gh, writers: Writers) -> None:
        self.gh = gh
        self.writers = writers
        self._judged: dict[str, bool] = {}

    def may_write(self, login: str | None) -> tuple[bool | None, str | None]:
        """Whether ``login`` may write: ``(answer, None)``, or ``(None, cause)``
        when the call that would tell failed."""
        if not login:
            return False, None
        if not self.writers.gate_open:
            return login in self.writers.logins, None
        if login in self._judged:
            return self._judged[login], None
        try:
            proc = self.gh(permission_args(login))
        except FileNotFoundError:
            return None, "`gh` is not on PATH"
        if getattr(proc, "returncode", 1) != 0:
            if "HTTP 404" in str(getattr(proc, "stderr", "") or ""):
                self._judged[login] = False
                return False, None
            return None, f"the access of {login} could not be read: {comment_log.said(proc)}"
        try:
            data = json.loads(getattr(proc, "stdout", "") or "")
        except (TypeError, ValueError):
            data = None
        if not isinstance(data, dict) or not (data.get("permission") or data.get("role_name")):
            return None, f"GitHub gave no access level for {login}"
        answer = data.get("permission") in WRITE_LEVELS or data.get("role_name") in WRITE_LEVELS
        self._judged[login] = answer
        return answer, None


def permission_args(login: str) -> list[str]:
    """The ``gh api`` call that reads ``login``'s access to the repository."""
    return ["gh", "api", f"repos/{{owner}}/{{repo}}/collaborators/{login}/permission"]
