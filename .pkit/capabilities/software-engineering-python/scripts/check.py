#!/usr/bin/env python3
"""software-engineering-python capability — check: Python's bundle of the floor of checks
([software-engineering-python:DEC-001-python-floor]; [software-engineering:DEC-005-floor-of-checks]
points 4 to 6, 9 and 10).

The command the bundle's entry names in `pkit::code-checks:bundles`. The floor's check runs
it through the backbone's means, one call for one side of the comparison, with the input
document of the point's companion schema on standard input, and reads one JSON document
from its standard output, the schema's `answer`.

- **The environment** (DEC-001 point 3). The tools run from the project's Python
  environment: the one the floor's check names as active, else the one at the
  repository's root under `.venv`. The command says which it used. Where it finds neither,
  or a tool is not in it, the tool is missing, with how to install it. It installs
  nothing, never runs a tool through `uv run`, and reaches no network.
- **ruff's lint** runs on the files to check, named to it one by one, from the tree under
  check, so the configuration that reaches each file there applies. Each finding is ruff's
  rule and message at its line. A file that does not parse gives one finding, ruff's
  first, and no other tool reports on it (DEC-001 point 1).
- **ruff's formatter** reports each file it would change, as one finding of the rule
  `format`: a touched file is formatted, whatever it was at the base.
- **The settings in force** (DEC-001 point 8). For each folder of the files to check, ruff
  shows the settings it applies, and the command gives the rules enabled there, with the
  rules the bundle's own `settings/ruff.toml` enables alone, which the floor's check
  compares with them.

This build runs ruff alone: the counter of sizes comes with project-kit#3634, and pyright
with project-kit#3636. ruff's cache is not written (`--no-cache`), so the command writes
nothing. Standard library only, on Python 3.9.

Exit codes:
  0  answered
  1  a tool ran and failed, such as on a configuration it cannot read: no answer
  2  the input is not the document the schema gives
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

#: The bundle's own settings for ruff, in the capability's subtree.
RUFF_SETTINGS = Path(__file__).resolve().parents[1] / "settings" / "ruff.toml"

#: The tool, as the bundle's entry and its findings name it.
RUFF = "ruff"

#: The name of the environment at the repository's root.
DEFAULT_ENVIRONMENT = ".venv"

#: The rule ruff gives a file that does not parse.
INVALID_SYNTAX = "invalid-syntax"

#: The rule of a file the formatter would change.
FORMAT = "format"

#: How to install a missing tool, in the form of the most common manager.
INSTALL = (
    "add {tool} to the project's development packages, such as with `uv add --dev {tool}`, "
    "and commit the lock"
)

_ENABLED_START = "linter.rules.enabled = ["
_RULE_CODE = re.compile(r"\(([A-Z]+[0-9]+)\),?\s*$")
_SETTINGS_PATH = re.compile(r'^Settings path: "?(.*?)"?\s*$', re.MULTILINE)
_WOULD_REFORMAT = "Would reformat: "


class NoAnswer(Exception):
    """A tool ran and failed: the command gives no answer."""


def main() -> int:
    try:
        data = json.loads(sys.stdin.read())
    except ValueError as exc:
        print(f"error: the input is not one JSON document: {exc}", file=sys.stderr)
        return 2
    problem = _input_problem(data)
    if problem is not None:
        print(f"error: the input {problem}", file=sys.stderr)
        return 2
    try:
        answer = check(data)
    except NoAnswer as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(answer, indent=2))
    return 0


def _input_problem(data: Any) -> str | None:
    if not isinstance(data, Mapping):
        return "is not an object"
    if not isinstance(data.get("tree"), str) or not data["tree"]:
        return "names no tree under check"
    files = data.get("files")
    if not isinstance(files, list) or not all(isinstance(f, str) for f in files):
        return "names no list of files"
    return None


def environment_of(data: Mapping[str, Any], root: Path) -> Path | None:
    """The project's environment: the one the input names as active, else `.venv` at the
    repository's root. Where the input says nothing of it, the variable that names an
    active environment is read in its place."""
    active = data.get("environment") if "environment" in data else os.environ.get("VIRTUAL_ENV")
    if isinstance(active, str) and active and Path(active).is_dir():
        return Path(active)
    default = root / DEFAULT_ENVIRONMENT
    return default if default.is_dir() else None


def tool_path(environment: Path, tool: str) -> Path | None:
    """The tool's executable in the environment, or None."""
    folder = "Scripts" if os.name == "nt" else "bin"
    name = f"{tool}.exe" if os.name == "nt" else tool
    path = environment / folder / name
    return path if path.is_file() and os.access(path, os.X_OK) else None


def check(data: Mapping[str, Any]) -> dict[str, Any]:
    """The answer for one side (module docstring)."""
    root = Path.cwd()
    tree = Path(str(data["tree"]))
    files = [str(f) for f in data["files"]]
    environment = environment_of(data, root)
    answer: dict[str, Any] = {
        "findings": [],
        "environment": str(environment) if environment else None,
    }
    ruff = tool_path(environment, RUFF) if environment is not None else None
    if ruff is None:
        where = (
            f"it is not in the environment {environment}"
            if environment is not None
            else f"no Python environment is active, and none is at {DEFAULT_ENVIRONMENT}"
        )
        answer["missing"] = [{"tool": RUFF, "install": f"{where}: {INSTALL.format(tool=RUFF)}"}]
        return answer
    if not files:
        return answer
    lint, unparsed = ruff_lint(ruff, tree, files)
    answer["findings"].extend(lint)
    parsed = [f for f in files if f not in unparsed]
    answer["findings"].extend(ruff_format(ruff, tree, parsed))
    answer["settings"] = ruff_settings(ruff, tree, parsed)
    answer["bundle_settings"] = (
        [{"tool": RUFF, "rules": sorted(_enabled(_show_settings(ruff, tree, parsed[0], own=True)))}]
        if parsed
        else []
    )
    return answer


def _run(argv: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(list(argv), cwd=cwd, capture_output=True, text=True, check=False)


def _failed(what: str, proc: subprocess.CompletedProcess[str]) -> NoAnswer:
    said = proc.stderr.strip().splitlines()
    return NoAnswer(f"{what} exited {proc.returncode}" + (f": {said[-1]}" if said else ""))


def _relative(path: str, tree: Path) -> str:
    resolved = Path(path).resolve()
    try:
        return resolved.relative_to(tree.resolve()).as_posix()
    except ValueError:
        return path


def ruff_lint(ruff: Path, tree: Path, files: list[str]) -> tuple[list[dict[str, Any]], set[str]]:
    """ruff's lint findings on `files`, and the files that do not parse."""
    proc = _run(
        [
            str(ruff),
            "check",
            "--no-cache",
            "--no-fix",
            "--exit-zero",
            "--output-format",
            "json",
            "--",
            *files,
        ],
        tree,
    )
    if proc.returncode != 0:
        raise _failed("ruff check", proc)
    try:
        reported = json.loads(proc.stdout or "[]")
    except ValueError as exc:
        raise NoAnswer(f"ruff check printed something other than its JSON: {exc}") from exc
    findings: list[dict[str, Any]] = []
    unparsed: set[str] = set()
    for item in reported:
        file = _relative(str(item.get("filename", "")), tree)
        rule = item.get("code") or INVALID_SYNTAX
        if rule == INVALID_SYNTAX:
            if file in unparsed:
                continue
            unparsed.add(file)
        location = item.get("location") or {}
        row = location.get("row")
        findings.append(
            {
                "tool": RUFF,
                "rule": str(rule),
                "file": file,
                "line": row if isinstance(row, int) and row >= 1 else None,
                "message": str(item.get("message") or rule),
            }
        )
    return findings, unparsed


def ruff_format(ruff: Path, tree: Path, files: list[str]) -> list[dict[str, Any]]:
    """A finding for each file ruff's formatter would change."""
    if not files:
        return []
    proc = _run([str(ruff), "format", "--check", "--no-cache", "--", *files], tree)
    if proc.returncode not in (0, 1):
        raise _failed("ruff format --check", proc)
    findings: list[dict[str, Any]] = []
    for line in proc.stdout.splitlines():
        if line.startswith(_WOULD_REFORMAT):
            file = _relative(str(tree / line[len(_WOULD_REFORMAT) :].strip()), tree)
            findings.append(
                {
                    "tool": RUFF,
                    "rule": FORMAT,
                    "file": file,
                    "line": None,
                    "message": f"ruff's formatter would change this file: run `ruff format {file}`",
                }
            )
    return findings


def _show_settings(ruff: Path, tree: Path, file: str, *, own: bool = False) -> str:
    argv = [str(ruff), "check", "--no-cache", "--show-settings"]
    if own:
        argv.extend(["--config", str(RUFF_SETTINGS)])
    proc = _run([*argv, "--", file], tree)
    if proc.returncode != 0:
        raise _failed("ruff check --show-settings", proc)
    return proc.stdout


def _enabled(shown: str) -> set[str]:
    """The codes of the rules ruff's settings dump lists as enabled."""
    rules: set[str] = set()
    inside = False
    for line in shown.splitlines():
        if line.startswith(_ENABLED_START):
            inside = True
            continue
        if inside:
            if line.startswith("]"):
                break
            found = _RULE_CODE.search(line)
            if found:
                rules.add(found.group(1))
    return rules


def ruff_settings(ruff: Path, tree: Path, files: list[str]) -> list[dict[str, Any]]:
    """ruff's settings in force for `files`: asked once for each folder, since ruff takes
    the configuration nearest a file, and files in one folder share it."""
    by_folder: dict[str, list[str]] = {}
    for file in files:
        by_folder.setdefault(Path(file).parent.as_posix(), []).append(file)
    settings: list[dict[str, Any]] = []
    for folder in sorted(by_folder):
        group = by_folder[folder]
        shown = _show_settings(ruff, tree, group[0])
        found = _SETTINGS_PATH.search(shown)
        configuration = _relative(found.group(1), tree) if found else None
        settings.append(
            {
                "tool": RUFF,
                "files": group,
                "configuration": configuration,
                "rules": sorted(_enabled(shown)),
            }
        )
    return settings


if __name__ == "__main__":
    sys.exit(main())
