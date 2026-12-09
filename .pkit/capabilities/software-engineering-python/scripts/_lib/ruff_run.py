"""The command's interpreter: ruff's lint, its format check and its settings in force, as
ruff's part of the full answer ([software-engineering-python:DEC-001-python-floor] points 1,
2, 6 and 8).

- **ruff's lint** runs on the files to check, named to it one by one, from the tree under
  check, so the configuration that reaches each file there applies; a path the project's
  settings leave out is checked all the same (`--no-force-exclude`), since the floor's
  exclusions are the floor's project file's. Each finding is ruff's rule and message at its
  line. A file that does not parse gives one finding, ruff's first, and no other tool
  reports on it (DEC-001 point 1).
- **A form of suppression is no code.** ruff's ERA001, which finds code left commented out,
  reads some forms alone on their line as code, such as `# floor: allow[file-lines]  # <reason>`
  and `# yapf: disable`; the part drops its findings on a line that holds a form the counter
  reports (DEC-001 point 6).
- **ruff's formatter** reports each file it would change, as one finding of the rule
  `format`, which the bundle's entry names as the rule the floor's check judges whole.
- **The settings in force** (DEC-001 point 8). For each folder of the files to check, ruff
  shows the settings it applies; the part gives the rules enabled there, less those the
  configuration's `per-file-ignores` turn off for a file, and whether that configuration,
  or one it extends, extends the bundle's `settings/ruff.toml`. Each call the banned-api
  table bans goes with the rules, as `TID251[<call>]`, since a project's table replaces the
  bundle's rather than adding to it, so a ban it leaves out is a loosening as a rule turned
  off is. Beside them it gives the rules and bans the bundle's own settings hold alone.

ruff's cache is not written (`--no-cache`).
"""

from __future__ import annotations

import dataclasses
import fnmatch
import json
import os
import re
from pathlib import Path
from typing import Any

from _lib import answer, plain_toml, tools

#: The bundle's settings for ruff.
RUFF_SETTINGS = Path(__file__).resolve().parents[2] / "settings" / "ruff.toml"

#: How to install a missing tool, in the form of the most common manager.
INSTALL = (
    "add {tool} to the project's development packages, such as with `uv add --dev {tool}`, "
    "and commit the lock"
)

#: The rule of a file the formatter would change.
FORMAT = "format"

#: ruff's rule that finds code left commented out.
COMMENTED_OUT = "ERA001"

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


def part(
    ruff: Path | None, environment: Path | None, tree: Path, files: list[str], root: Path
) -> tuple[answer.Part, list[str]]:
    """ruff's part of the full answer, and the files to check that parse, which the counter
    then reads: every file, where ruff is missing."""
    if ruff is None:
        install = INSTALL.format(tool=answer.RUFF)
        return answer.Part(missing=[tools.missing(environment, answer.RUFF, install)]), files
    if not files:
        return answer.Part(), []
    findings, unparsed = ruff_lint(ruff, tree, files)
    parsed = [f for f in files if f not in unparsed]
    findings.extend(ruff_format(ruff, tree, parsed))
    own = (
        [
            {
                "tool": answer.RUFF,
                "rules": sorted(_in_force(_show_settings(ruff, tree, parsed[0], own=True))),
            }
        ]
        if parsed
        else []
    )
    fields = {"settings": ruff_settings(ruff, tree, parsed, root), "bundle_settings": own}
    return answer.Part(findings=findings, fields=fields), parsed


def forms_are_no_code(ruff: answer.Part, exceptions: list[dict[str, Any]] | None) -> answer.Part:
    """ruff's part without its ERA001 findings on a line that holds one of the forms of
    suppression `exceptions` reports (module docstring)."""
    held = {(str(e["file"]), e["line"]) for e in exceptions or []}
    kept = [
        f
        for f in ruff.findings
        if f["rule"] != COMMENTED_OUT or (str(f["file"]), f["line"]) not in held
    ]
    return dataclasses.replace(ruff, findings=kept)


def relative(path: str, tree: Path) -> str:
    """`path` as ruff printed it, relative to the tree under check where it lies inside."""
    resolved = Path(path).resolve()
    try:
        return resolved.relative_to(tree.resolve()).as_posix()
    except ValueError:
        return path


def ruff_lint(ruff: Path, tree: Path, files: list[str]) -> tuple[list[dict[str, Any]], set[str]]:
    """ruff's lint findings on `files`, and the files that do not parse."""
    proc = tools.run(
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
        raise tools.failed("ruff check", proc)
    try:
        reported = json.loads(proc.stdout or "[]")
    except ValueError as exc:
        raise tools.NoAnswer(f"ruff check printed something other than its JSON: {exc}") from exc
    findings: list[dict[str, Any]] = []
    unparsed: set[str] = set()
    for item in reported:
        file = relative(str(item.get("filename", "")), tree)
        rule = item.get("code") or answer.INVALID_SYNTAX
        if rule == answer.INVALID_SYNTAX:
            if file in unparsed:
                continue
            unparsed.add(file)
        location = item.get("location") or {}
        row = location.get("row")
        findings.append(
            answer.finding(
                answer.RUFF,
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
    proc = tools.run(
        [str(ruff), "format", "--check", "--no-cache", "--no-force-exclude", "--", *files], tree
    )
    if proc.returncode not in (0, 1):
        raise tools.failed("ruff format --check", proc)
    findings: list[dict[str, Any]] = []
    for line in proc.stdout.splitlines():
        if line.startswith(_WOULD_REFORMAT):
            file = relative(str(tree / line[len(_WOULD_REFORMAT) :].strip()), tree)
            message = f"ruff's formatter would change this file: run `ruff format {file}`"
            findings.append(answer.finding(answer.RUFF, FORMAT, file, None, message))
    return findings


def _show_settings(ruff: Path, tree: Path, file: str, *, own: bool = False) -> str:
    argv = [str(ruff), "check", "--no-cache", "--show-settings"]
    if own:
        argv.extend(["--config", str(RUFF_SETTINGS)])
    proc = tools.run([*argv, "--", file], tree)
    if proc.returncode != 0:
        raise tools.failed("ruff check --show-settings", proc)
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
        found = plain_toml.read_table(current.read_text(encoding="utf-8"), table) or {}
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
        configuration = relative(found.group(1), tree) if found else None
        extends = extends_bundle(Path(found.group(1)) if found else None, tree, root)
        in_force = _in_force(shown)
        groups: dict[tuple[str, ...], list[str]] = {}
        for file in by_folder[folder]:
            rules = tuple(sorted(in_force - _ignored(shown, tree, file)))
            groups.setdefault(rules, []).append(file)
        for rules, group in groups.items():
            settings.append(
                {
                    "tool": answer.RUFF,
                    "files": group,
                    "configuration": configuration,
                    "extends": extends,
                    "rules": list(rules),
                }
            )
    return settings
