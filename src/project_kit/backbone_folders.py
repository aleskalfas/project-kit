"""The folders a confined run's `pkit` reads the backbone's code from (ADR-118 point 2).

The run command names them in a confined request, so the adapter's runner lets the
run's shell read them through the harness's block on reads outside the working
folder. They are this interpreter's prefixes, the folder the backbone is imported
from, and the methodology tree the backbone reads, resolved (`named`). None of them
may open the person's files to the shell, so the run command refuses the run where one
would (`problem`).
"""

from __future__ import annotations

import sys
from pathlib import Path

from project_kit.install import find_source_kit


def named() -> tuple[Path, ...]:
    """The folders the run's `pkit` reads the backbone's code from, resolved: those
    this interpreter runs from, its prefixes, the one it imports the backbone from,
    and the methodology tree the backbone reads, as `find_source_kit` finds it. From a
    source checkout that tree is the checkout's `.pkit/`, beside the code; an
    installed backbone bundles it inside the folder it is imported from (ADR-033). A
    folder inside another of them is left out."""
    imported_from = Path(__file__).resolve().parent.parent
    prefixes = (sys.prefix, sys.exec_prefix, sys.base_prefix, sys.base_exec_prefix)
    read = (*prefixes, imported_from, find_source_kit())
    resolved = list(dict.fromkeys(Path(folder).resolve() for folder in read))
    return tuple(
        folder
        for folder in resolved
        if not any(other != folder and folder.is_relative_to(other) for other in resolved)
    )


def problem(folders: tuple[Path, ...], project_root: Path) -> str | None:
    """Why the run's shell reading *folders* would open the person's files, or None:
    one is the root of the file system, holds the person's home folder, or holds, is
    or lies in the person's checkout at *project_root*."""
    try:
        home = Path.home().resolve()
    except RuntimeError as exc:  # no home folder can be found
        return f"the backbone's folders cannot be judged: {exc}"
    checkout = project_root.resolve()
    for folder in folders:
        opens = _opens(folder, home, checkout)
        if opens is not None:
            return (
                f"the backbone's code lies in {folder}, which {opens}, and a confined run's "
                "shell reads the backbone's folders, so it could read the person's files "
                "there (ADR-118 point 2). Run the backbone from an install outside the "
                "checkout, such as the one `uv tool install` makes"
            )
    return None


def _opens(folder: Path, home: Path, checkout: Path) -> str | None:
    """What makes *folder*, resolved, one whose reading opens the person's files, or
    None."""
    if folder == Path(folder.anchor):
        return "is the root of the file system"
    if home.is_relative_to(folder):
        return f"holds the person's home folder {home}"
    if checkout.is_relative_to(folder) or folder.is_relative_to(checkout):
        return f"holds, is or lies in the person's checkout {checkout}"
    return None
