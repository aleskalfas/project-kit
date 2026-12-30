"""Which agents may be chosen for an agent category, as the deploy's resolver asks it.

Only the `pkit` command knows which agents a connection point offers, so the resolver runs
`pkit agents candidates` and hands its document to the agents area's check
(`.pkit/agents/agent_categories.py`; ADR-124 points 1 and 2). It runs the bare `pkit` on
its path: the backbone that starts a deploy or a run puts its own there first.

A category that gets no answer is left out, and the check then says that it could not be
told. So no failure here stops a deploy or a run; it only leaves the agent out of the
grant until a deploy whose read answers.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import time
from collections.abc import Iterator, Mapping
from contextlib import suppress
from pathlib import Path

#: Set, whatever its value, it tells the resolver to ask no `pkit`. The backbone sets it
#: where it could make no `pkit` of its own, since the one on the path may be another
#: release's (ADR-124 point 1).
NO_CANDIDATES_ENV = "PKIT_NO_CANDIDATES"

#: How long the reads of one resolution may take together. It lies well inside the
#: runner's limit on the resolver, `RESOLVE_SECONDS` in `run-agent.py`, so a slow read
#: leaves an agent out and never refuses a run.
READ_SECONDS = 30


class Candidates(Mapping[str, object]):
    """The document of each category, read when it is first asked for, in the project at
    *tree* with the environment *env*. A category with no answer is not in it."""

    def __init__(self, tree: Path, env: Mapping[str, str]) -> None:
        self._tree = tree
        self._env = env
        self._left = 0.0 if NO_CANDIDATES_ENV in env else float(READ_SECONDS)
        self._read: dict[str, object] = {}

    def __getitem__(self, category: str) -> object:
        if category not in self._read:
            started = time.monotonic()
            self._read[category] = (
                _document(self._tree, category, self._env, self._left) if self._left > 0 else None
            )
            self._left -= time.monotonic() - started
        document = self._read[category]
        if document is None:
            raise KeyError(category)
        return document

    def __iter__(self) -> Iterator[str]:
        return (category for category, document in self._read.items() if document is not None)

    def __len__(self) -> int:
        return sum(1 for _ in self)


def _document(tree: Path, category: str, env: Mapping[str, str], seconds: float) -> object:
    """What `pkit agents candidates` prints for *category* within *seconds*, or None where
    it cannot run, fails, runs out of time or prints no JSON."""
    try:
        with subprocess.Popen(
            ["pkit", "agents", "candidates", "--json", "--", category],
            cwd=tree,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        ) as process:
            try:
                printed, _ = process.communicate(timeout=seconds)
            except BaseException:
                # The whole session: a `pkit` that routes to another release may have
                # started it as a child, which would hold the pipe open past the budget.
                with suppress(OSError):
                    os.killpg(process.pid, signal.SIGKILL)
                raise
        return json.loads(printed) if process.returncode == 0 else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
