"""How the capability's scripts reach the backbone: `pkit`, run through one function, `_run`, looked
up when called, so a test answers every call in its own process by replacing it alone (ADR-057 point
1). Standard library only."""

from __future__ import annotations

import subprocess
from collections.abc import Sequence
from typing import Any


def run(argv: Sequence[str], **options: Any) -> subprocess.CompletedProcess[Any]:
    """Run `pkit` with `argv`, its first word `pkit`, and `subprocess.run`'s `options`."""
    return _run(argv, **options)


def _run(argv: Sequence[str], **options: Any) -> subprocess.CompletedProcess[Any]:
    """The one start of a `pkit` process."""
    return subprocess.run(argv, **options)
