"""The command's interpreter: pyright's run over the whole program, and its part of the full
answer ([software-engineering-python:DEC-001-python-floor] points 1 to 3, 6 and 8;
[software-engineering:DEC-005-floor-of-checks] points 2, 6 and 7).

- **Over the whole program.** pyright checks every `.py` and `.pyi` file of the program in
  the tree under check (`_lib.program`), named to it on its standard input, with the tree
  as its project, so it reads the configuration the tree holds and reports a finding in any
  file, a caller the change did not touch among them. Each diagnostic is one finding, at
  whatever severity, keyed by its rule, or by `unnamed` where pyright names none. What it
  reports of a file that does not parse is dropped, since ruff's finding counts that fault
  once (DEC-001 point 1).
- **From the project's environment, offline.** The environment's `pyright` runs with the
  bundle's `interpreter.py` as its interpreter, which answers with the paths
  `_lib.search_paths` composed, so the project's modules resolve to the tree under check.
  It runs with its check for a newer release switched off, and without the variables that
  tell pyright's package to fetch another version of pyright or of Node, so it fetches
  nothing. Its JSON output switches that check off too.
- **Missing.** pyright is missing where the environment has no `pyright`, no interpreter,
  or no Node runtime of pyright's `nodejs` extra, which pyright would fetch, and where an
  editable entry points into no checkout of the repository; each says how to mend it.
- **Not run** where the tree holds no configuration pyright reads, since pyright would read
  one from the folders above the tree. The settings then name none, so the floor's check
  fails with the line that extends the bundle's settings (DEC-005 point 6).
- **The settings in force** for the files to check, and the bundle's (`_lib.pyright_settings`).

pyright's command keeps no cache, and writes nothing.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from _lib import answer, program, pyright_config, pyright_settings, search_paths, tools

#: The interpreter pyright runs, which answers with the paths of the tree under check.
INTERPRETER = Path(__file__).resolve().parents[1] / "interpreter.py"

#: The files pyright checks.
SUFFIXES = (".py", ".pyi")

#: The rule of a diagnostic pyright names no rule for.
UNNAMED = "unnamed"

#: How to install pyright, with the Node runtime it runs on.
INSTALL = (
    "add pyright with its nodejs extra to the project's development packages, such as with "
    "`uv add --dev 'pyright[nodejs]'`, and commit the lock"
)

#: How to mend an editable entry that points into no checkout of the repository.
FOREIGN = (
    "the environment's editable entry {entry} points into no checkout of this repository, "
    "so pyright would read code from elsewhere: install the project in this repository's "
    "environment, such as with `uv sync`"
)

#: The variables that tell pyright's package to fetch a version of pyright or of Node other
#: than the ones it carries, left out of pyright's run.
_FETCHING = (
    "PYRIGHT_PYTHON_FORCE_VERSION",
    "PYRIGHT_PYTHON_PYLANCE_VERSION",
    "PYRIGHT_PYTHON_USE_BUNDLED_PYRIGHT",
    "PYRIGHT_PYTHON_NODEJS_WHEEL",
    "PYRIGHT_PYTHON_NODE_VERSION",
)

#: pyright's exit codes for a run that checked: none found, and some found.
_CHECKED = (0, 1)


def part(
    located: tools.Located,
    tree: Path,
    files: list[str],
    checkouts: list[str],
    root: Path,
    unparsed: set[str],
) -> answer.Part:
    """pyright's part of the full answer (module docstring); `files` are the files to check,
    and `unparsed` those of them that do not parse."""
    if located.pyright is None or located.python is None:
        return answer.Part(missing=[tools.missing(located.environment, answer.PYRIGHT, INSTALL)])
    settings = pyright_settings.part(tree, files, root)
    if pyright_config.configuration(tree) is None:
        return settings
    paths = search_paths.read(located.python, tree, checkouts)
    blocked = _blocked(located.environment, paths)
    if blocked:
        return answer.Part(
            missing=blocked, settings=settings.settings, bundle_settings=settings.bundle_settings
        )
    found = _checked(located.pyright, located.python, tree, checkouts, paths)
    findings = [f for f in found if f["file"] not in unparsed]
    return answer.Part(
        findings=findings, settings=settings.settings, bundle_settings=settings.bundle_settings
    )


def _blocked(environment: Path | None, paths: search_paths.SearchPaths) -> list[dict[str, str]]:
    """Why pyright cannot run offline on the tree under check: none where it can."""
    blocked = [tools.missing(environment, answer.PYRIGHT, INSTALL)] if not paths.node else []
    for entry in paths.foreign:
        blocked.append({"tool": answer.PYRIGHT, "install": FOREIGN.format(entry=entry)})
    return blocked


def _checked(
    pyright: Path,
    python: Path,
    tree: Path,
    checkouts: list[str],
    paths: search_paths.SearchPaths,
) -> list[dict[str, Any]]:
    """pyright's findings over the program in `tree`."""
    named = program.files(tree, checkouts, SUFFIXES)
    if not named:
        return []
    env = {k: v for k, v in os.environ.items() if k not in _FETCHING}
    env.update(search_paths.for_pyright(python, paths))
    env["PYRIGHT_PYTHON_IGNORE_WARNINGS"] = "1"
    argv = [str(pyright), "--outputjson", "--pythonpath", str(INTERPRETER), "-p", str(tree), "-"]
    proc = tools.run(argv, tree, "\n".join(named) + "\n", env)
    if proc.returncode not in _CHECKED:
        raise tools.failed("pyright", proc)
    try:
        reported = json.loads(proc.stdout)
    except ValueError as exc:
        raise tools.NoAnswer(f"pyright printed something other than its JSON: {exc}") from exc
    return [_finding(d, tree) for d in reported.get("generalDiagnostics") or []]


def _finding(diagnostic: dict[str, Any], tree: Path) -> dict[str, Any]:
    start = (diagnostic.get("range") or {}).get("start") or {}
    line = start.get("line")
    return answer.finding(
        answer.PYRIGHT,
        str(diagnostic.get("rule") or UNNAMED),
        tools.relative(str(diagnostic.get("file", "")), tree),
        line + 1 if isinstance(line, int) and line >= 0 else None,
        str(diagnostic.get("message") or diagnostic.get("rule") or UNNAMED),
    )
