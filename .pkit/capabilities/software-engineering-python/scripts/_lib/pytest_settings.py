"""The command's interpreter: pytest's settings, from the first of its settings files that holds
its table, as pytest looks for them, read in the plain form of TOML or as an ini file.
"""

from __future__ import annotations

import configparser
from pathlib import Path
from typing import Any

from _lib import plain_toml

#: Where pytest reads its settings, in the order it looks for them: the file and its table.
PLACES = (
    ("pytest.ini", "pytest"),
    ("pyproject.toml", "tool.pytest.ini_options"),
    ("tox.ini", "pytest"),
    ("setup.cfg", "tool:pytest"),
)


def read(tree: Path) -> dict[str, Any] | None:
    """The settings, by their names, or None where no file gives any."""
    for name, table in PLACES:
        path = tree / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if name.endswith(".toml"):
            found = plain_toml.read_table(text, table)
            if found is None:
                continue
            return {key: value for key, (value, _) in found.items()}
        parser = configparser.ConfigParser(interpolation=None)
        try:
            parser.read_string(text)
        except configparser.Error:
            continue
        if parser.has_section(table):
            return dict(parser.items(table))
        if name == "pytest.ini":
            return None
    return None
