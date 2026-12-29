"""Where the project's folder lies, and whether a checkout is inside it (COR-084, "Terms"
and point 2)."""

from __future__ import annotations

import os
from pathlib import Path

from project_kit import workspace_usage as usage


def of_clone(common: Path) -> Path:
    """The project's folder, from the clone's common git directory: the main checkout with
    its git folder, or the git folder alone in a clone without one."""
    bare = usage.git(common, "rev-parse", "--is-bare-repository").stdout.strip()
    return common.parent if common.name == ".git" and bare == "false" else common


def holds(folder: Path, checkout: Path) -> bool:
    """Whether `checkout` lies inside the project's folder `folder`, links followed."""
    return Path(os.path.realpath(checkout)).is_relative_to(os.path.realpath(folder))
