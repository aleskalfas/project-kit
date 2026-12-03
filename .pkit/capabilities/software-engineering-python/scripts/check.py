#!/usr/bin/env python3
"""software-engineering-python capability — check: Python's bundle of the floor of checks
([software-engineering-python:DEC-001-python-floor]; [software-engineering:DEC-005-floor-of-checks]
points 4 to 8, 9 and 10).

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
  check, so the configuration that reaches each file there applies; a path the project's
  settings leave out is checked all the same (`--no-force-exclude`), since the floor's
  exclusions are the floor's project file's. Each finding is ruff's rule and message at its
  line. A file that does not parse gives one finding, ruff's first, and no other tool
  reports on it (DEC-001 point 1).
- **ruff's formatter** reports each file it would change, as one finding of the rule
  `format`, which the bundle's entry names as the rule the floor's check judges whole.
- **The counter** (`counter.py`), run by the environment's interpreter, measures each
  file's lines and each function's statements, complexity and parameters, and reads the
  forms of suppression the files hold (DEC-001 points 4, 5 and 7). Each measure goes out
  with its limit in force: the bundle's `settings/limits.toml`, with the numbers the
  project sets in the `[tool.software-engineering-python]` table of its `pyproject.toml`
  over them. A key of that table that names no measure is a finding of the rule
  `unknown-number`. pytest's settings say what the counter takes for a test.
- **The settings in force** (DEC-001 point 8). For each folder of the files to check, ruff
  shows the settings it applies; the command gives the rules enabled there, less those the
  configuration's `per-file-ignores` turn off for a file, and whether that configuration,
  or one it extends, extends the bundle's `settings/ruff.toml`. Each call the banned-api
  table bans goes with the rules, as `TID251[<call>]`, since a project's table replaces the
  bundle's rather than adding to it, so a ban it leaves out is a loosening as a rule turned
  off is. Beside them it gives the rules and bans the bundle's own settings hold alone, and
  each number in force beside the bundle's, which the floor's check compares.

The project's `pyproject.toml` and pytest's settings are read in a plain form: a table's
header and its `name = value` lines, each value a number, a string or a list of strings on
one line, so the command runs on Python 3.9, which reads no TOML. pyright comes with
project-kit#3636. ruff's cache is not written (`--no-cache`), so the command writes nothing.
Standard library only, on Python 3.9.

Exit codes:
  0  answered
  1  a tool ran and failed, such as on a configuration it cannot read: no answer
  2  the input is not the document the schema gives
"""

from __future__ import annotations

import configparser
import fnmatch
import json
import os
import re
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

#: The capability's own folder, and its settings for ruff and its numbers.
CAPABILITY = Path(__file__).resolve().parents[1]
RUFF_SETTINGS = CAPABILITY / "settings" / "ruff.toml"
LIMITS = CAPABILITY / "settings" / "limits.toml"
COUNTER_SCRIPT = CAPABILITY / "scripts" / "counter.py"

#: The tools, as the bundle's entry and its findings name them.
RUFF = "ruff"
COUNTER = "counter"
PYTHON = "python"

#: The table of the project's `pyproject.toml` that holds its numbers (DEC-001 point 9).
NUMBERS_TABLE = "tool.software-engineering-python"
MEASURES = ("file-lines", "function-statements", "complexity", "parameters")

#: The name of the environment at the repository's root.
DEFAULT_ENVIRONMENT = ".venv"

#: The rule ruff gives a file that does not parse.
INVALID_SYNTAX = "invalid-syntax"

#: The rule of a file the formatter would change.
FORMAT = "format"

#: The rule of a key of the project's table of numbers that names no measure.
UNKNOWN_NUMBER = "unknown-number"

#: How to install a missing tool, in the form of the most common manager.
INSTALL = (
    "add {tool} to the project's development packages, such as with `uv add --dev {tool}`, "
    "and commit the lock"
)
NO_INTERPRETER = (
    "the counter runs on the project's own interpreter: create the project's environment, "
    "such as with `uv sync`"
)

#: Where pytest reads its settings, in the order it looks for them: the file and its table.
PYTEST_SETTINGS = (
    ("pytest.ini", "pytest"),
    ("pyproject.toml", "tool.pytest.ini_options"),
    ("tox.ini", "pytest"),
    ("setup.cfg", "tool:pytest"),
)

#: ruff's rule that refuses a banned call; each call banned is the setting `TID251[<call>]`.
BANNED_API = "TID251"

_ENABLED_START = "linter.rules.enabled = ["
_IGNORES_START = "linter.per_file_ignores = {"
_BANNED_START = "linter.flake8_tidy_imports.banned_api = {"
_BANNED_CALL = re.compile(r"^\s+(\S+) = ")
_RULE_CODE = re.compile(r"\(([A-Z]+[0-9]+)\),?\s*$")
_SETTINGS_PATH = re.compile(r'^Settings path: "?(.*?)"?\s*$', re.MULTILINE)
_IGNORE_ENTRY = re.compile(
    r'absolute_matcher = "(?P<absolute>.*?)"\s*\nbasename_matcher = "(?P<basename>.*?)"\s*\n'
    r"negated = (?P<negated>true|false)\s*\ndata = \[(?P<data>.*?)\]",
    re.DOTALL,
)
_WOULD_REFORMAT = "Would reformat: "
_HEADER = re.compile(r"^\s*\[\s*([^\[\]]+?)\s*\]\s*(?:#.*)?$")
_KEY_VALUE = re.compile(
    r'^\s*(?:"(?P<quoted>[^"]+)"|(?P<bare>[A-Za-z0-9_.-]+))\s*=\s*(?P<value>.*)$'
)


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


def _missing(environment: Path | None, tool: str, install: str) -> dict[str, str]:
    where = (
        f"it is not in the environment {environment}"
        if environment is not None
        else f"no Python environment is active, and none is at {DEFAULT_ENVIRONMENT}"
    )
    return {"tool": tool, "install": f"{where}: {install}"}


def check(data: Mapping[str, Any]) -> dict[str, Any]:
    """The answer for one side (module docstring)."""
    root = Path.cwd()
    tree = Path(str(data["tree"]))
    files = [str(f) for f in data["files"]]
    environment = environment_of(data, root)
    findings: list[dict[str, Any]] = []
    answer: dict[str, Any] = {
        "findings": findings,
        "environment": str(environment) if environment else None,
    }
    ruff = tool_path(environment, RUFF) if environment is not None else None
    python = tool_path(environment, PYTHON) if environment is not None else None
    missing = []
    if ruff is None:
        missing.append(_missing(environment, RUFF, INSTALL.format(tool=RUFF)))
    if python is None:
        missing.append(_missing(environment, COUNTER, NO_INTERPRETER))
    if missing:
        answer["missing"] = missing
    numbers, unknown = read_numbers(tree)
    findings.extend(unknown)
    answer["numbers"] = [
        {"tool": COUNTER, "measure": m, "value": v, "bundle": b, "configuration": c}
        for m, (v, b, c) in sorted(numbers.items())
    ]
    if not files:
        return answer
    unparsed: set[str] = set()
    if ruff is not None:
        lint, unparsed = ruff_lint(ruff, tree, files)
        findings.extend(lint)
        parsed = [f for f in files if f not in unparsed]
        findings.extend(ruff_format(ruff, tree, parsed))
        answer["settings"] = ruff_settings(ruff, tree, parsed, root)
        answer["bundle_settings"] = (
            [
                {
                    "tool": RUFF,
                    "rules": sorted(_in_force(_show_settings(ruff, tree, parsed[0], own=True))),
                }
            ]
            if parsed
            else []
        )
    if python is not None:
        counted = run_counter(python, tree, [f for f in files if f not in unparsed])
        limits = {measure: value for measure, (value, _, _) in numbers.items()}
        answer["measures"] = [
            {**m, "tool": COUNTER, "limit": limits[m["measure"]]} for m in counted["measures"]
        ]
        answer["exceptions"] = counted["exceptions"]
        findings.extend(counted["findings"])
        for path, why in sorted(counted["unparsed"].items()):
            findings.append(_finding(COUNTER, INVALID_SYNTAX, path, None, f"cannot parse: {why}"))
    return answer


def _finding(tool: str, rule: str, file: str, line: int | None, message: str) -> dict[str, Any]:
    return {"tool": tool, "rule": rule, "file": file, "line": line, "message": message}


def _run(
    argv: Sequence[str], cwd: Path, stdin: str | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(argv), cwd=cwd, input=stdin, capture_output=True, text=True, check=False
    )


def _failed(what: str, proc: subprocess.CompletedProcess[str]) -> NoAnswer:
    said = proc.stderr.strip().splitlines()
    return NoAnswer(f"{what} exited {proc.returncode}" + (f": {said[-1]}" if said else ""))


def _relative(path: str, tree: Path) -> str:
    resolved = Path(path).resolve()
    try:
        return resolved.relative_to(tree.resolve()).as_posix()
    except ValueError:
        return path


# --- the plain form of TOML and ini the command reads --------------------------------------


def _value(text: str) -> Any:
    """A value in the plain form: a number, a string, or a list of strings on one line;
    `None` for any other."""
    text = re.sub(r"\s+#.*$", "", text.strip())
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
                _value(pair.group("value")),
                number,
            )
    return found if seen else None


def read_numbers(
    tree: Path,
) -> tuple[dict[str, tuple[int, int, str | None]], list[dict[str, Any]]]:
    """Each measure's number in force, with the bundle's and the configuration that set it,
    and a finding for each key of the project's table that names no measure."""
    own = read_table(LIMITS.read_text(encoding="utf-8"), None) or {}
    numbers: dict[str, tuple[int, int, str | None]] = {}
    for measure in MEASURES:
        value = own[measure][0]
        numbers[measure] = (value, value, None)
    findings: list[dict[str, Any]] = []
    project = tree / "pyproject.toml"
    if not project.is_file():
        return numbers, findings
    table = read_table(project.read_text(encoding="utf-8"), NUMBERS_TABLE) or {}
    for key, (value, line) in sorted(table.items()):
        if key not in MEASURES:
            findings.append(
                _finding(
                    COUNTER,
                    UNKNOWN_NUMBER,
                    "pyproject.toml",
                    line,
                    f"`{key}` in [{NUMBERS_TABLE}] names no measure; the measures are "
                    f"{', '.join(MEASURES)}",
                )
            )
        elif type(value) is not int or value < 0:
            findings.append(
                _finding(
                    COUNTER,
                    UNKNOWN_NUMBER,
                    "pyproject.toml",
                    line,
                    f"`{key}` in [{NUMBERS_TABLE}] is not a whole number from 0",
                )
            )
        else:
            numbers[key] = (value, numbers[key][1], "pyproject.toml")
    return numbers, findings


def _split(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(v) for v in value]
    return str(value).split() if isinstance(value, str) else []


def read_tests(tree: Path) -> dict[str, list[str]]:
    """pytest's `python_files` and `python_functions`, from the first of its settings files
    that holds its table, as pytest looks for them; empty where none gives them."""
    for name, table in PYTEST_SETTINGS:
        path = tree / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if name.endswith(".toml"):
            found = read_table(text, table)
            if found is None:
                continue
            values = {key: value for key, (value, _) in found.items()}
        else:
            parser = configparser.ConfigParser(interpolation=None)
            try:
                parser.read_string(text)
            except configparser.Error:
                continue
            if not parser.has_section(table):
                if name == "pytest.ini":
                    return {}
                continue
            values = dict(parser.items(table))
        return {
            "files": _split(values.get("python_files")),
            "functions": _split(values.get("python_functions")),
        }
    return {}


# --- ruff ----------------------------------------------------------------------------------


def ruff_lint(ruff: Path, tree: Path, files: list[str]) -> tuple[list[dict[str, Any]], set[str]]:
    """ruff's lint findings on `files`, and the files that do not parse."""
    proc = _run(
        [
            str(ruff),
            "check",
            "--no-cache",
            "--no-fix",
            "--no-force-exclude",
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
            _finding(
                RUFF,
                str(rule),
                file,
                row if isinstance(row, int) and row >= 1 else None,
                str(item.get("message") or rule),
            )
        )
    return findings, unparsed


def ruff_format(ruff: Path, tree: Path, files: list[str]) -> list[dict[str, Any]]:
    """A finding for each file ruff's formatter would change."""
    if not files:
        return []
    proc = _run(
        [str(ruff), "format", "--check", "--no-cache", "--no-force-exclude", "--", *files], tree
    )
    if proc.returncode not in (0, 1):
        raise _failed("ruff format --check", proc)
    findings: list[dict[str, Any]] = []
    for line in proc.stdout.splitlines():
        if line.startswith(_WOULD_REFORMAT):
            file = _relative(str(tree / line[len(_WOULD_REFORMAT) :].strip()), tree)
            message = f"ruff's formatter would change this file: run `ruff format {file}`"
            findings.append(_finding(RUFF, FORMAT, file, None, message))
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


def _banned(shown: str) -> set[str]:
    """Each call the dump's banned-api table bans, as the setting `TID251[<call>]`."""
    calls: set[str] = set()
    inside = False
    for line in shown.splitlines():
        if line.startswith(_BANNED_START):
            inside = not line.rstrip().endswith("}")
            continue
        if inside:
            if line.startswith("}"):
                break
            found = _BANNED_CALL.match(line)
            if found:
                calls.add(f"{BANNED_API}[{found.group(1)}]")
    return calls


def _in_force(shown: str) -> set[str]:
    """The rules the dump lists as enabled, and the calls it bans."""
    return _enabled(shown) | _banned(shown)


def _ignored(shown: str, tree: Path, file: str) -> set[str]:
    """The rules the dump's `per-file-ignores` turn off for `file`. ruff matches each entry
    by a glob on the file's absolute path or on its name; `fnmatch` reads both, its `*`
    crossing folders where ruff's does not, so a file may read as reached where ruff would
    not reach it, never the other way."""
    start = shown.find(_IGNORES_START)
    if start < 0:
        return set()
    block = shown[start : shown.find("\n}\n", start) + 2]
    absolute = str((tree / file).resolve())
    name = Path(file).name
    rules: set[str] = set()
    for entry in _IGNORE_ENTRY.finditer(block):
        matched = fnmatch.fnmatchcase(absolute, entry.group("absolute")) or fnmatch.fnmatchcase(
            name, entry.group("basename")
        )
        if matched != (entry.group("negated") == "true"):
            rules.update(re.findall(r"\(([A-Z]+[0-9]+)\)", entry.group("data")))
    return rules


def extends_bundle(configuration: Path | None, tree: Path, root: Path) -> bool:
    """Whether the configuration ruff read, or one it extends, extends the bundle's settings:
    read from each file's `extend`, in `[tool.ruff]` of a `pyproject.toml` or at the top of
    a `ruff.toml`, as the tree under check holds it."""
    try:
        target = tree.resolve() / RUFF_SETTINGS.relative_to(root.resolve())
    except ValueError:  # the capability lies outside the repository, as registered in place
        target = RUFF_SETTINGS
    seen: set[Path] = set()
    current = configuration
    while current is not None and current not in seen and current.is_file():
        seen.add(current)
        table = "tool.ruff" if current.name == "pyproject.toml" else None
        found = read_table(current.read_text(encoding="utf-8"), table) or {}
        extend = found.get("extend", (None, 0))[0]
        if not isinstance(extend, str) or not extend:
            return False
        current = (current.parent / os.path.expanduser(extend)).resolve()
        if current == target:
            return True
    return False


def ruff_settings(ruff: Path, tree: Path, files: list[str], root: Path) -> list[dict[str, Any]]:
    """ruff's settings in force for `files`: asked once for each folder, since ruff takes
    the configuration nearest a file and files in one folder share it, then split by the
    rules `per-file-ignores` turn off for each file."""
    by_folder: dict[str, list[str]] = {}
    for file in files:
        by_folder.setdefault(Path(file).parent.as_posix(), []).append(file)
    settings: list[dict[str, Any]] = []
    for folder in sorted(by_folder):
        shown = _show_settings(ruff, tree, by_folder[folder][0])
        found = _SETTINGS_PATH.search(shown)
        configuration = _relative(found.group(1), tree) if found else None
        extends = extends_bundle(Path(found.group(1)) if found else None, tree, root)
        in_force = _in_force(shown)
        groups: dict[tuple[str, ...], list[str]] = {}
        for file in by_folder[folder]:
            rules = tuple(sorted(in_force - _ignored(shown, tree, file)))
            groups.setdefault(rules, []).append(file)
        for rules, group in groups.items():
            settings.append(
                {
                    "tool": RUFF,
                    "files": group,
                    "configuration": configuration,
                    "extends": extends,
                    "rules": list(rules),
                }
            )
    return settings


# --- the counter ---------------------------------------------------------------------------


def run_counter(python: Path, tree: Path, files: list[str]) -> dict[str, Any]:
    """The counter's answer on `files`, run by the project's interpreter."""
    empty: dict[str, Any] = {"measures": [], "exceptions": [], "findings": [], "unparsed": {}}
    if not files:
        return empty
    document = {"tree": str(tree), "files": files, "tests": read_tests(tree)}
    proc = _run([str(python), "-I", str(COUNTER_SCRIPT)], tree, json.dumps(document))
    if proc.returncode != 0:
        raise _failed("the counter", proc)
    try:
        counted = json.loads(proc.stdout)
    except ValueError as exc:
        raise NoAnswer(f"the counter printed something other than its JSON: {exc}") from exc
    return {**empty, **counted}


if __name__ == "__main__":
    sys.exit(main())
