"""Where the project's folder lies, and whether a checkout is inside it (COR-084, "Terms"
and point 2)."""

from __future__ import annotations

import os
from collections.abc import Iterable
from pathlib import Path

from project_kit import workspace_usage as usage


def of_clone(common: Path, main: Path) -> tuple[Path, ...]:
    """The folders that make up the project's folder: the main checkout `main` with the
    clone's common git directory, which may lie apart from it, or that directory alone in a
    clone without a main checkout."""
    bare = usage.git(common, "rev-parse", "--is-bare-repository").stdout.strip()
    return (main, common) if bare == "false" else (common,)


def holds(folders: Iterable[Path], checkout: Path) -> bool:
    """Whether `checkout` lies inside one of the project's `folders`, links followed."""
    real = Path(os.path.realpath(checkout))
    return any(real.is_relative_to(os.path.realpath(folder)) for folder in folders)
