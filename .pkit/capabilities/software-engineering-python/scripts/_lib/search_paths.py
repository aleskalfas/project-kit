"""The command's interpreter: the paths pyright searches for imports, from the project's
environment, each editable entry pointed at the tree under check
([software-engineering-python:DEC-001-python-floor] point 3;
[software-engineering:DEC-005-floor-of-checks] point 7).

The project's interpreter is asked once, isolated (`-I`), for its import path, the editable
entries on it, and whether it holds the Node runtime of pyright's `nodejs` extra. An editable
entry is a folder named by a `.pth` file of a distribution installed in place, as an install
of the project's own package in place adds; it points at the checkout the environment was
made in. Each that lies
in a checkout of the repository is answered with the same path in the tree under check,
taken from the deepest checkout that holds it, since a linked checkout may lie inside the
main one. One that lies in none, such as one made in another clone, is *foreign*: it is left
out, and pyright's part fails on it rather than read that code in silence. Every other entry,
the environment's own among them, stays as it is.

The bundle's `interpreter.py`, which pyright runs as its interpreter, answers pyright's
question for the import path with these paths (`for_pyright`).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from _lib import tools

#: The variables through which pyright's interpreter, `interpreter.py`, learns the
#: environment's interpreter and the paths to answer with.
INTERPRETER = "SOFTWARE_ENGINEERING_PYTHON_INTERPRETER"
PATHS = "SOFTWARE_ENGINEERING_PYTHON_SEARCH_PATHS"

#: What the project's interpreter is asked: its path, its editable entries and its runtime.
#: An editable entry is a folder named by a `.pth` file that a distribution installed in
#: place lists among its files, as its `direct_url.json` says (PEP 610).
_QUERY = """
import importlib.metadata, importlib.util, json, os, sys
editable = []
for dist in importlib.metadata.distributions():
    try:
        direct = json.loads(dist.read_text("direct_url.json") or "{}")
    except ValueError:
        continue
    if not isinstance(direct, dict) or not (direct.get("dir_info") or {}).get("editable"):
        continue
    for file in dist.files or []:
        if not str(file).endswith(".pth"):
            continue
        located = str(dist.locate_file(file))
        try:
            with open(located, encoding="utf-8") as handle:
                lines = handle.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for line in lines:
            line = line.strip()
            if line and not line.startswith(("#", "import ", "import\\t")):
                editable.append(os.path.abspath(os.path.join(os.path.dirname(located), line)))
path = [p for p in sys.path if p]
json.dump({
    "path": path,
    "editable": [e for e in editable if e in path],
    "node": importlib.util.find_spec("nodejs_wheel") is not None,
}, sys.stdout)
"""


@dataclass(frozen=True)
class SearchPaths:
    """The paths pyright searches, the foreign editable entries left out of them, and
    whether the environment holds pyright's Node runtime."""

    paths: list[str]
    foreign: list[str]
    node: bool


def read(python: Path, tree: Path, checkouts: list[str]) -> SearchPaths:
    """The paths pyright searches for the tree under check (module docstring)."""
    proc = tools.run([str(python), "-I", "-c", _QUERY], tree)
    if proc.returncode != 0:
        raise tools.failed("the project's interpreter, asked for its import path,", proc)
    try:
        found = json.loads(proc.stdout)
    except ValueError as exc:
        raise tools.NoAnswer(f"the project's interpreter printed no import path: {exc}") from exc
    editable = {str(e) for e in found.get("editable") or []}
    roots = sorted((Path(c).resolve() for c in checkouts), key=lambda c: len(c.parts))
    paths: list[str] = []
    foreign: list[str] = []
    for entry in (str(p) for p in found.get("path") or []):
        if entry not in editable:
            paths.append(entry)
            continue
        mapped = _in_tree(Path(entry).resolve(), roots, tree)
        if mapped is None:
            foreign.append(entry)
        else:
            paths.append(mapped)
    return SearchPaths(paths, foreign, bool(found.get("node")))


def _in_tree(entry: Path, roots: list[Path], tree: Path) -> str | None:
    """`entry` at the same path in `tree`, from the deepest checkout holding it; or None."""
    holding = [root for root in roots if entry == root or root in entry.parents]
    if not holding:
        return None
    return str(tree.resolve() / entry.relative_to(holding[-1]))


def for_pyright(python: Path, paths: SearchPaths) -> dict[str, str]:
    """The variables `interpreter.py` reads, for pyright's environment."""
    return {INTERPRETER: str(python), PATHS: json.dumps(paths.paths)}
