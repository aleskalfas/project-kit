"""A project's ADR folder, as the agents overlay names it, and the ways which folder it
names cannot be told (COR-075 point 9; ADR-110 point 1).

Every part that finds the ADR folder through the overlay says it cannot tell where the
tree holds no reader of overlay values, or no rule for comparing a repository path, or
the overlay does not read, and reads no such tree as having no ADR folder. The tests of
each part set a tree up here, so they hold each part to the same three ways.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

#: The reader of overlay values, and the ownership module holding the rule the ADR
#: folder is compared by (ADR-110 point 1), relative to a project root.
READER = Path(".pkit/agents/overlay_values.py")
OWNERSHIP = Path(".pkit/lifecycle/ownership.py")
OVERLAY = Path(".pkit/agents/project/overlay.yaml")

#: The folder the overlays here name, relative to the root.
FOLDER = "docs/architecture/decisions"
NAMED = f"adr-records:\n  - {FOLDER}/\n"

#: An overlay that does not read, since it holds a key twice.
UNREAD = f"{NAMED}adr-records:\n  - docs/other/\n"

#: An overlay the reader reads, naming no ADR folder.
NAMES_NONE = "code-paths:\n  - src/\n"

#: Each way the folder cannot be told, with what could not be read, for
#: `pytest.mark.parametrize(("way", "location"), UNTOLD)`.
UNTOLD = [
    pytest.param("no-reader", READER.as_posix(), id="no-reader"),
    pytest.param("no-path-rule", OWNERSHIP.as_posix(), id="no-path-rule"),
    pytest.param("overlay-does-not-read", OVERLAY.as_posix(), id="overlay-does-not-read"),
]


def name_adr_folder(
    project: Path, *, overlay: str = NAMED, modules: tuple[Path, ...] = (READER, OWNERSHIP)
) -> Path:
    """Write *overlay* as the agents overlay, make the folder it names, stage *modules* as
    sync copies them, and return the folder. The tree is made the methodology's source,
    so the ownership module reads no record as a synced copy, as a tree without it
    reads none."""
    path = project / OVERLAY
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(overlay, encoding="utf-8")
    for module in modules:
        (project / module).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / module, project / module)
    package = project / "src" / "project_kit" / "__init__.py"
    package.parent.mkdir(parents=True, exist_ok=True)
    package.write_text("", encoding="utf-8")
    adr_dir = project / FOLDER
    adr_dir.mkdir(parents=True, exist_ok=True)
    return adr_dir


def leave_untold(project: Path, way: str) -> None:
    """Make which folder the overlay names for the ADR records one that cannot be told,
    in a tree that holds the reader, the ownership module and an overlay naming it: take
    the reader away, or the ownership module, or write an overlay that does not read."""
    if way == "no-reader":
        (project / READER).unlink()
    elif way == "no-path-rule":
        (project / OWNERSHIP).unlink()
    elif way == "overlay-does-not-read":
        (project / OVERLAY).write_text(UNREAD, encoding="utf-8")
    else:
        raise ValueError(f"no way {way!r} to leave the ADR folder untold")
