"""Reading a configuration file: JSON, with the comments and the trailing commas Biome reads
in a `.jsonc` file."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

_STRING = r'"(?:[^"\\]|\\.)*"'
_COMMENT = re.compile(_STRING + r"|//[^\n]*|/\*.*?\*/", re.DOTALL)
_TRAILING_COMMA = re.compile(_STRING + r"|,(?=\s*[}\]])")


def read(path: Path) -> Mapping[str, Any]:
    """The object the file holds; raises `OSError` or `ValueError` where it holds none."""
    text = path.read_text(encoding="utf-8-sig")
    for beside in (_COMMENT, _TRAILING_COMMA):
        text = beside.sub(lambda m: m.group() if m.group().startswith('"') else "", text)
    data = json.loads(text)
    if not isinstance(data, Mapping):
        raise ValueError("it holds no JSON object")
    return data
