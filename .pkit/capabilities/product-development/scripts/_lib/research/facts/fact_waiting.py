"""What an agent's review came to, as it waits in the agent workspace until it is written beside
what it judged (DEC-015 point 7): one file of JSON for each, written whole, with the version of its
form. What the review holds is the caller's."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from _lib.common import writes
from _lib.common.writes import Refused

_VERSION = 1
_REVIEW = "review"


def keep(root: Path, rel: str, review: Mapping[str, Any]) -> None:
    """Have `review` wait in the file `rel`, in the place of an earlier one."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps({"version": _VERSION, _REVIEW: review}, ensure_ascii=False, indent=1)
    writes.write_whole(path, text.encode("utf-8"))


def read(root: Path, rel: str, of: str) -> Mapping[str, Any] | None:
    """The review that waits in the file `rel`, None where there is none. Raises Refused, saying
    what it is the review `of`, for one that cannot be read."""
    try:
        data = json.loads((root / rel).read_text(encoding="utf-8"))
        if data["version"] != _VERSION or not isinstance(data[_REVIEW], dict):
            raise ValueError("a version this command does not know")
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise Refused(
            f"`{rel}`, which holds the review of {of}, cannot be read: {exc}. Have them judged "
            f"again"
        ) from exc
    return data[_REVIEW]
