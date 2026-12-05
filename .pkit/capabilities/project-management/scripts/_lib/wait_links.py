"""The waits seam's link writer ([pkit:ADR-109] point 8).

The one place a blocked-by link between two issues is made or removed, the
tracker's own record that one issue waits on another
([project-management:DEC-085-issue-waits] point 1). It writes through GitHub's REST
interface: a ``POST`` that adds the issue whose integer id it names to an issue's
blocked-by list, and a ``DELETE`` that takes it out. The id comes from the awaited
issue's record, which the writer reads before it writes (ADR-109 point 5).

A write that fails is attributed in the one place the reader attributes a failed
read (``waits.tracker_has_links``): where the tracker's schema shows no blocked-by
links, the result says so, and its caller's report names the ``waits: textual``
selection (ADR-109 point 2). A refusal is reported with GitHub's own words.

Each result records what happened, and its caller decides what that means
(ADR-109 point 6). No other script builds a write of the relation, in any of
GitHub's forms: a guard test fails one that does (ADR-109 point 8).
"""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from _lib import axis_labels, containment, waits
from _lib.gh import gh_run

GhCall = Callable[..., "subprocess.CompletedProcess[str]"]

#: What a write did.
ADDED = "added"
REMOVED = "removed"
FAILED = "failed"


@dataclass(frozen=True)
class LinkWrite:
    """One write of a link: :data:`ADDED`, :data:`REMOVED` or :data:`FAILED`, a
    sentence saying so, GitHub's words where it refused, and whether the tracker
    was established to have no blocked-by links."""

    outcome: str
    detail: str
    said: containment.Said | None = None
    no_links: bool = False

    @property
    def ok(self) -> bool:
        return self.outcome != FAILED


def _gh_call(argv: list[str], config: dict[str, Any]) -> subprocess.CompletedProcess[str]:
    return gh_run(argv, config, check=False)


def _path(waiting: int) -> str:
    return f"repos/{{owner}}/{{repo}}/issues/{waiting}/dependencies/blocked_by"


def add(
    config: dict[str, Any],
    *,
    waiting: int,
    awaited: int,
    awaited_id: int,
    gh_call: GhCall | None = None,
) -> LinkWrite:
    """Link issue ``waiting`` as blocked by issue ``awaited``, whose integer id is
    ``awaited_id``."""
    argv = ["gh", "api", "--method", "POST", _path(waiting), "-F", f"issue_id={awaited_id}"]
    return _write(config, argv, ADDED, f"#{waiting} linked as blocked by #{awaited}", gh_call)


def remove(
    config: dict[str, Any],
    *,
    waiting: int,
    awaited: int,
    awaited_id: int,
    gh_call: GhCall | None = None,
) -> LinkWrite:
    """Remove the link that has issue ``waiting`` blocked by issue ``awaited``, whose
    integer id is ``awaited_id``."""
    argv = ["gh", "api", "--method", "DELETE", f"{_path(waiting)}/{awaited_id}"]
    return _write(
        config, argv, REMOVED, f"#{waiting}'s link as blocked by #{awaited} removed", gh_call
    )


def _write(
    config: dict[str, Any], argv: list[str], done: str, detail: str, gh_call: GhCall | None
) -> LinkWrite:
    try:
        proc = (gh_call or _gh_call)(argv, config)
    except FileNotFoundError:
        return LinkWrite(FAILED, "the link could not be written: `gh` is not on PATH")
    if proc.returncode == 0:
        return LinkWrite(done, detail)
    said = containment.refusal_said(proc.stdout or "", proc.stderr or "")
    words = f" ({said.quoted()})" if said is not None else ""
    if waits.tracker_has_links(config, gh_call=gh_call) is False:
        return LinkWrite(
            FAILED,
            f"the link could not be written{words}: the tracker's schema shows that its "
            "issues have no blocked-by links, so select "
            f"`{axis_labels.WAITS_KEY}: {axis_labels.WAITS_TEXTUAL}` in the substrate map "
            "to record waits as typed lines",
            said,
            no_links=True,
        )
    return LinkWrite(
        FAILED, f"the link could not be written: gh exited {proc.returncode}{words}", said
    )
