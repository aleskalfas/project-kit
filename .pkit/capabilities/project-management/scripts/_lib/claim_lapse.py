"""What a caller of the ownership fold reads, in one run, to judge a claim's lapse
([pkit:ADR-041] point 7, [project-management:DEC-059-topology-of-seats] point 9).

In a project with a topology, a claim on a Task In Progress that its work has not
renewed within the topology's limit lapses, so the Task returns to the pool. The
ownership fold judges it from inputs its caller passes, as an
``instance_ownership.Lapse``, and reads no other seam and no clock. This module is
the caller's side: :class:`Reading` reads those inputs for one run, and
:meth:`Reading.of` gives them for one issue the run folds.

- **The time of reading** is GitHub's, never a clock of the clone's, so the clocks
  of the sandboxes decide nothing (DEC-059 point 9). It is the ``Date`` GitHub
  gives in its answer to ``gh api --include rate_limit``, a call no rate limit
  counts, read the first time a fold of the run needs it and kept for the rest of
  the run, so one run judges every claim at one instant. A run that cannot read it
  passes none, and the fold leaves such a claim unjudged.
- **Whether the issue is a Task In Progress,** from the read of the issue the
  fold folds: its title and labels give its structural type, as the pool reads a
  Task's, and its state is read as ``start-work`` reads it
  (``_lib/issue_position``): from its labels and milestone, or, where the
  substrate map binds the state to the board, from its card's Status. A state the
  card does not give is unread. Only the claim on a Task In Progress lapses, so
  the time is read only for such an issue, or one whose state is unread.
- **The limit** is the topology's (``_lib/topology``, ``claim_lapse_hours``).

The fold also takes the claim that started each build on the Task that waits on a
question or on its hand-back, which does not lapse (ADR-041 point 7). The build
command's events, which name it, are not built yet (#2287), so no build waits, and
:meth:`Reading.of` names none.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

from _lib import axis_labels, issue_position
from _lib import instance_ownership as ownership
from _lib import lifecycle_inference as infer
from _lib.structural_type import infer_structural_type

#: A ``gh`` runner: takes the argv, returns what ``subprocess.run`` returns.
Gh = Callable[[list[str]], Any]

#: The call whose answer's ``Date`` is GitHub's time of reading. GitHub counts it
#: against no rate limit.
TIME_ARGS = ["gh", "api", "--include", "rate_limit"]

#: The state whose claims lapse.
IN_PROGRESS = "in-progress"


def github_time(gh: Gh) -> datetime | None:
    """GitHub's time, from the ``Date`` of its answer to :data:`TIME_ARGS`, or
    None where the call fails or its answer carries no time that can be read."""
    try:
        proc = gh(list(TIME_ARGS))
    except FileNotFoundError:
        return None
    if getattr(proc, "returncode", 1) != 0:
        return None
    lines = str(getattr(proc, "stdout", "") or "").splitlines()
    if not lines or not lines[0].startswith("HTTP/"):
        return None  # an answer that starts with no status line carries no headers
    for line in lines[1:]:
        if not line.strip():
            break  # the headers end at the first blank line
        name, _, value = line.partition(":")
        if name.strip().lower() != "date":
            continue
        try:
            when = parsedate_to_datetime(value.strip())
        except (TypeError, ValueError, IndexError):
            return None
        return when if when.tzinfo is not None else when.replace(tzinfo=timezone.utc)
    return None


class Reading:
    """One run's reading of what decides a claim's lapse: the topology's
    ``limit``, GitHub's time of reading, read once, and each issue's state.
    ``config`` is the adopter's, with which a card's Status is read."""

    def __init__(
        self, capability_root: Path, config: dict[str, Any], limit: timedelta, gh: Gh
    ) -> None:
        self.capability_root = capability_root
        self.config = config
        self.limit = limit
        self._gh = gh
        self._now: datetime | None = None
        self._now_read = False
        self._schemas: dict[str, dict[str, Any]] = {}
        self._substrate_map: axis_labels.SubstrateMap | None = None
        self._map_read = False

    def now(self) -> datetime | None:
        """GitHub's time of reading, read the first time it is asked for."""
        if not self._now_read:
            self._now = github_time(self._gh)
            self._now_read = True
        return self._now

    def of(self, issue: Mapping[str, Any]) -> ownership.Lapse:
        """What decides whether a claim on ``issue`` lapsed, ``issue`` as the
        fold's read gave it, with its number."""
        in_progress = self.in_progress(issue)
        now = self.now() if in_progress is not False else None
        return ownership.Lapse(in_progress, self.limit, now)

    def in_progress(self, issue: Mapping[str, Any]) -> bool | None:
        """Whether ``issue`` is a Task In Progress, or None where its state could
        not be read."""
        labels = _label_names(issue)
        structural = infer_structural_type(
            str(issue.get("title") or ""),
            self._schema("issue-types.yaml"),
            classification=self._schema("classification.yaml"),
            labels=labels,
        )
        if structural != "task":
            return False
        substrate_map = self._map()
        status = None
        if infer.state_is_board_carried(substrate_map):
            number = issue.get("number")
            if not isinstance(number, int):
                return None
            status = issue_position.read_status(
                number, dict(issue), self.config, substrate_map, self._schema("workflow.yaml")
            )
        state = issue_position.current_state(dict(issue), labels, substrate_map, status)
        if state == infer.UNDETERMINED:
            return None
        return state == IN_PROGRESS

    def _map(self) -> axis_labels.SubstrateMap | None:
        if not self._map_read:
            self._substrate_map = axis_labels.load_substrate_map(self.capability_root)
            self._map_read = True
        return self._substrate_map

    def _schema(self, name: str) -> dict[str, Any]:
        if name not in self._schemas:
            self._schemas[name] = _read_schema(self.capability_root, name)
        return self._schemas[name]


def _read_schema(capability_root: Path, name: str) -> dict[str, Any]:
    """The capability's schema ``name``, or an empty mapping where it cannot be read."""
    try:
        data = YAML(typ="safe").load((capability_root / "schemas" / name).read_text("utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _label_names(issue: Mapping[str, Any]) -> list[str]:
    return [
        str(label.get("name", "")) if isinstance(label, dict) else str(label)
        for label in (issue.get("labels") or [])
    ]
