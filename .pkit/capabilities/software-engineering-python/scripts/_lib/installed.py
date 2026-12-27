"""The project's interpreter: the packages its environment holds, by their records alone, as
`python -I <scripts> installed`. It imports none of them, so it loads no plugin
([software-engineering:DEC-016-technology-choices] point 3).
"""

from __future__ import annotations

import json
from importlib import metadata
from typing import Any

#: The modules Python imports at every start, where a package installs one.
_CUSTOMIZE = ("sitecustomize.py", "usercustomize.py")


def packages() -> list[dict[str, Any]]:
    """Each package with a record: its `name` and `version`, the `entries` it declares, each
    by its `group` and `name`, and the `startup` files whose code Python runs at every start,
    or None where the record lists no files."""
    found: list[dict[str, Any]] = []
    for package in metadata.distributions():
        # A record with no name, such as a broken install's, names no package to report.
        name = package.metadata["Name"]
        if name:
            entries = [{"group": e.group, "name": e.name} for e in package.entry_points]
            found.append(
                {
                    "name": name,
                    "version": package.version,
                    "entries": entries,
                    "startup": _startup(package),
                }
            )
    return found


def _startup(package: metadata.Distribution) -> list[str] | None:
    if package.files is None:
        return None
    top = [file for file in package.files if len(file.parts) == 1]
    return [
        file.name
        for file in top
        if file.name in _CUSTOMIZE or (file.suffix == ".pth" and _runs_code(package, file))
    ]


def _runs_code(package: metadata.Distribution, file: metadata.PackagePath) -> bool:
    """Whether a `.pth` file holds a line Python runs, one that starts with `import`: any other
    line only adds a folder to the import path. One that cannot be read is taken to hold one."""
    try:
        with open(str(package.locate_file(file)), encoding="utf-8", errors="replace") as handle:
            return any(line.startswith(("import ", "import\t")) for line in handle)
    except OSError:
        return True


def main() -> int:
    print(json.dumps({"packages": packages()}))
    return 0
