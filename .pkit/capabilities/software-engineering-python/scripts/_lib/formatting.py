"""The command's interpreter: the answer to the floor's request for the base's touched files
as ruff's formatter writes them ([software-engineering-python:DEC-002-duplicate-code-check]
point 4; [software-engineering:DEC-012-copy-findings-by-origin] point 3).

It gives exactly the files asked, in their order, and changes none:

- a `.py` or `.pyi` file as `ruff format` writes it from the tree under check, so the
  configuration that reaches it there applies, or as it stands where ruff ends otherwise
  than with 0, as on a file that does not parse;
- any other file, such as another bundle's, as it stands;
- a file that cannot be read as UTF-8 text as `""`, as the floor's check reads it.

Without ruff the command cannot say how ruff writes a file, so it gives no answer.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from _lib import tools

#: The files ruff's formatter writes.
FORMATTED = (".py", ".pyi")


def answer(data: Mapping[str, Any], located: tools.Located) -> dict[str, Any]:
    """`{"formatted": [{file, text}]}` for the files the input names (module docstring)."""
    if located.ruff is None:
        raise tools.NoAnswer("ruff is not in the project's environment, so no file is formatted")
    tree = Path(str(data["tree"]))
    return {
        "formatted": [
            {"file": file, "text": _formatted(located.ruff, tree, str(file))}
            for file in data["files"]
        ]
    }


def _formatted(ruff: Path, tree: Path, file: str) -> str:
    try:
        text = (tree / file).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""
    if not file.endswith(FORMATTED):
        return text
    proc = tools.run(
        [
            str(ruff),
            "format",
            "--no-cache",
            "--no-force-exclude",
            "--stdin-filename",
            file,
            "-",
        ],
        tree,
        text,
    )
    return proc.stdout if proc.returncode == 0 else text
