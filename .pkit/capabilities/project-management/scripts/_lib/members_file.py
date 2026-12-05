"""The member list as a script reads it for the membership gate (DEC-021).

``_lib/membership`` takes the parsed list and imports no YAML reader, so each
command reads ``members.yaml`` itself. :func:`read_members` is that read, for a
command to import rather than keep a copy of its own.
"""

from __future__ import annotations

from pathlib import Path

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from _lib.membership import members_path


def read_members(capability_root: Path) -> list[dict]:
    """The members the working tree holds, or none where the file is absent or
    cannot be read, which the gate reads as open mode."""
    file = members_path(capability_root)
    try:
        data = YAML(typ="safe").load(file.read_text(encoding="utf-8")) if file.is_file() else None
    except (OSError, YAMLError):
        data = None
    members = data.get("members") if isinstance(data, dict) else None
    return members if isinstance(members, list) else []
