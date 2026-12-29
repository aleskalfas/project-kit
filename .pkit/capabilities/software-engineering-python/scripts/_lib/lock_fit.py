"""The command's interpreter: the lock files that no longer fit what the project's files ask for
([software-engineering:DEC-016-technology-choices] point 3). An install that finds such a lock
makes it again, so it takes versions, or addresses, that the lock does not show. Each lock says
what it was made for, and nothing here runs its tool, which could run a project's own build.
"""

from __future__ import annotations

import posixpath
from collections.abc import Mapping
from typing import Any

from _lib import lock_hashes, uv_fit
from _lib.declared import PROJECT
from _lib.locks import Lock

_HASHED = {"poetry.lock": lock_hashes.poetry_fits, "pdm.lock": lock_hashes.pdm_fits}


def why_stale(lock: Lock, documents: Mapping[str, Mapping[str, Any]]) -> str | None:
    """Why `lock` does not fit the files, or None where it does. `documents` holds the
    document of each file by its path, the lock's own among them. A lock with no project's
    file beside it is made for none that could tell."""
    beside = posixpath.join(lock.folder, PROJECT)
    if beside not in documents:
        return None
    made = documents[lock.path]
    fits = _HASHED.get(posixpath.basename(lock.path))
    try:
        if fits is None:
            return "; ".join(uv_fit.differences(lock, made, documents)) or None
        if fits(made, documents[beside]):
            return None
    except ValueError as exc:
        return f"whether it does cannot be told: {exc}"
    return f"its hash is not that of what {beside} asks for"
