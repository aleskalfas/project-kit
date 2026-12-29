"""Where a product-development command runs: the project the capability is installed in, and the
capability's own paths there. Standard library only, so every command can import it."""

from __future__ import annotations

from pathlib import Path

#: This capability's name, as installed under `.pkit/capabilities/`, and as each of its files
#: names it in its binding (DEC-002 point 2).
CAPABILITY = "product-development"

#: The capability's own folder, relative to the project root.
CAPABILITY_DIR = f".pkit/capabilities/{CAPABILITY}"

#: The capability's own configuration, which records the location and the origin (DEC-002
#: points 1 and 6), relative to the project root.
CONFIG = f"{CAPABILITY_DIR}/project/config.yaml"


def project_root() -> Path:
    """The nearest folder, from the working directory up, where the capability is installed, else
    the working directory."""
    start = Path.cwd()
    for folder in (start, *start.parents):
        if (folder / CAPABILITY_DIR).is_dir():
            return folder
    return start
