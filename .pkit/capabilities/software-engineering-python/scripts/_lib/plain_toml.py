"""The command's interpreter: the plain form of TOML the command reads, so it runs on Python
3.9, which reads no TOML: a table's header and its `name = value` lines, each value a
number, a boolean, a string, or a list of strings on one line.
"""

from __future__ import annotations

import re
from typing import Any

_HEADER = re.compile(r"^\s*\[\s*([^\[\]]+?)\s*\]\s*(?:#.*)?$")
_KEY_VALUE = re.compile(
    r'^\s*(?:"(?P<quoted>[^"]+)"|(?P<bare>[A-Za-z0-9_.-]+))\s*=\s*(?P<value>.*)$'
)


def value(text: str) -> Any:
    """A value in the plain form: a number, a boolean, a string, or a list of strings on one
    line; `None` for any other."""
    text = re.sub(r"\s+#.*$", "", text.strip())
    if text in ("true", "false"):
        return text == "true"
    if re.fullmatch(r"[+-]?[0-9][0-9_]*", text):
        return int(text.replace("_", ""))
    if re.fullmatch(r'"[^"]*"|\'[^\']*\'', text):
        return text[1:-1]
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip().rstrip(",")
        parts = [p.strip() for p in inner.split(",")] if inner else []
        if all(re.fullmatch(r'"[^"]*"|\'[^\']*\'', p) for p in parts):
            return [p[1:-1] for p in parts]
    return None


def read_table(text: str, table: str | None) -> dict[str, tuple[Any, int]] | None:
    """The `name = value` lines of `table` in a TOML file's text, each with its line, or of
    the lines before the first header where `table` is None; None where the file has no
    such table."""
    found: dict[str, tuple[Any, int]] = {}
    inside = table is None
    seen = table is None
    for number, line in enumerate(text.splitlines(), start=1):
        header = _HEADER.match(line)
        if header:
            inside = header.group(1).replace('"', "") == table
            seen = seen or inside
            continue
        if not inside or not line.strip() or line.lstrip().startswith("#"):
            continue
        pair = _KEY_VALUE.match(line)
        if pair:
            found[pair.group("quoted") or pair.group("bare")] = (
                value(pair.group("value")),
                number,
            )
    return found if seen else None


def split(read: Any) -> list[str]:
    """A setting that lists names, given as a list of strings or as one string they are
    separated in by spaces."""
    if isinstance(read, list):
        return [str(v) for v in read]
    return str(read).split() if isinstance(read, str) else []
