"""TypeScript's checker over each whole program of the tree under check, and its part of the
full answer ([software-engineering-javascript:DEC-001-javascript-typescript-floor] points 2,
4 and 5; [software-engineering:DEC-005-floor-of-checks] points 2, 6 and 7).

- **Every program, on each side.** The checker runs over each program the tree holds
  (`_lib.programs`), whatever files the change touched: one side alone cannot tell which
  programs the other side's files reach, such as one that imports a file the change removed.
  So a finding in a file the change left alone is reported, and the floor's check holds it
  where the base had it too.
- **A program that references others** is checked through their sources
  (`_lib.referencing`), where it reads files of its own. Its own run then gives only what it
  finds on the program's configuration, such as a reference that leads nowhere. A file it
  reads through a program it references is that program's: what is found there, and the
  settings it is checked under, are that program's alone.
- **Its findings:** each diagnostic, its rule TypeScript's code, as `TS2322`, in a file of the
  tree; one in a folder of installed packages, or outside the tree, is not the project's.
  One that names no file is on the program's configuration. A parameter JavaScript leaves
  untyped is no finding, so a script needs no type it would write in a comment. A finding
  two programs report is given once.
- **A script in no program,** a file to check that no program reads, is a finding, since
  nothing checks its types. It is not looked for where a program could not be checked.
- **It writes nothing:** no output, `--noEmit`, and no record of a run, with `--incremental`
  and `--composite` off, since a record would be shared by the head and the base.
- **Missing** where the tree the check runs in has no TypeScript 7 for a program's folder,
  with how to install it.
- **The settings in force** for each program that reads a file to check
  (`_lib.checker_settings`).
"""

from __future__ import annotations

import os
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from _lib import answer, checker_settings, installed, programs, referencing, tools

#: The files TypeScript's checker reads, and those of them that are JavaScript.
SCRIPTS = (".js", ".mjs", ".cjs", ".jsx", ".ts", ".mts", ".cts", ".tsx")
JAVASCRIPT = (".js", ".mjs", ".cjs", ".jsx")

#: The rule of a script in no program.
NO_PROGRAM = "no-program"

#: TypeScript's codes for a parameter left untyped: a parameter, one of its destructured
#: names, and a rest parameter.
UNTYPED_PARAMETERS = ("TS7006", "TS7031", "TS7019")

#: The checker's arguments: one program, checked, nothing written, the files it read listed.
_ARGUMENTS = (
    "--noEmit",
    "--incremental",
    "false",
    "--composite",
    "false",
    "--listFiles",
    "--pretty",
    "false",
)

#: The checker's exit codes for a run that checked: none found, and some found.
_CHECKED = (0, 1, 2)

_AT = re.compile(
    r"^(?P<file>.+?)\((?P<line>\d+),\d+\): (?:error|warning) (?P<code>TS\d+): (?P<message>.*)$"
)
_GLOBAL = re.compile(r"^(?:error|warning) (?P<code>TS\d+): (?P<message>.*)$")

#: The line to add to a program's configuration, as the bundle's entry gives it.
_LINE = (
    '"extends": "./.pkit/capabilities/software-engineering-javascript/settings/'
    'tsconfig-floor.json", its path from the folder of the tsconfig.json'
)


@dataclass
class Checked:
    """One program's run: the files the checker read, each by its real path, and what it
    found."""

    configuration: str
    read: set[str] = field(default_factory=set)
    findings: list[dict[str, Any]] = field(default_factory=list)


def add(found: answer.Answer, tree: Path, files: list[str], checkouts: list[str]) -> None:
    """Add to `found` the checker's part for the scripts among `files` (module docstring)."""
    scripts = [f for f in files if f.endswith(SCRIPTS)]
    ran: list[Checked] = []
    unrun = False
    for configuration in programs.find(tree, checkouts):
        folder = _folder(configuration)
        program = installed.program(Path.cwd(), folder, installed.TYPESCRIPT)
        if program is None:
            install = installed.missing(tree, folder, installed.TYPESCRIPT, Path.cwd())
            entry = {"tool": answer.TSC, "install": install}
            if entry not in found.missing:
                found.missing.append(entry)
            unrun = True
            continue
        ran.append(_checked(program, tree, configuration))
    _to_their_programs(tree, ran)
    seen: set[tuple[Any, ...]] = set()
    for checked in ran:
        for finding in checked.findings:
            key = (finding["rule"], finding["file"], finding["line"], finding["message"])
            if key not in seen:
                seen.add(key)
                found.findings.append(finding)
    if not unrun:
        found.findings.extend(_in_no_program(tree, scripts, ran))
    _settings(found, tree, scripts, ran)


def _folder(configuration: str) -> str:
    folder = PurePosixPath(configuration).parent.as_posix()
    return "" if folder == "." else folder


def _checked(program: Path, tree: Path, configuration: str) -> Checked:
    """The checker's run over the program `configuration` of `tree`, through the sources of
    the programs it references (module docstring)."""
    where = Path(os.path.abspath(tree / configuration))
    checked = _run(program, where, where, tree, configuration)
    root = os.path.realpath(tree)
    if not list(programs.references(tree, configuration)) or not any(
        _own(path, root) for path in checked.read
    ):
        return checked
    try:
        with tempfile.TemporaryDirectory() as scratch:
            through = referencing.configuration(where, Path(scratch))
            sources = _run(program, through, where, tree, configuration)
    except OSError as exc:
        raise tools.NoAnswer(
            f"the configuration that reads {configuration} through the sources of the programs "
            f"it references could not be written in a temporary folder: {exc}"
        ) from exc
    on_it = [f for f in checked.findings if f["file"] == configuration]
    return Checked(configuration, sources.read, on_it + sources.findings)


def _run(program: Path, read: Path, where: Path, tree: Path, configuration: str) -> Checked:
    """The checker's run over the configuration at `read`, for the program `configuration` of
    `tree`, which lies at `where`."""
    proc = tools.run([str(program), "-p", str(read), *_ARGUMENTS], where.parent)
    if proc.returncode not in _CHECKED:
        said = (proc.stderr or proc.stdout).strip()[:300]
        raise tools.NoAnswer(
            f"TypeScript's checker gave no answer on {configuration}, with exit code "
            f"{proc.returncode}: {said}"
        )
    checked = Checked(configuration)
    root = os.path.realpath(tree)
    diagnostic: dict[str, Any] | None = None
    for line in proc.stdout.splitlines():
        if diagnostic is not None and line[:1].isspace() and line.strip():
            diagnostic["message"] += " " + line.strip()
            continue
        diagnostic = _diagnostic(line, where.parent, configuration, root)
        if diagnostic is not None:
            checked.findings.append(diagnostic)
        elif os.path.isabs(line.strip()):
            checked.read.add(os.path.realpath(line.strip()))
    checked.findings = [f for f in checked.findings if _kept(f)]
    return checked


def _to_their_programs(tree: Path, ran: list[Checked]) -> None:
    """Leave to each program the files another reads through it (module docstring)."""
    by_configuration = {checked.configuration: checked for checked in ran}
    theirs = {
        checked.configuration: {
            path
            for referenced in _referenced(tree, checked.configuration)
            if referenced in by_configuration
            for path in by_configuration[referenced].read
        }
        for checked in ran
    }
    for checked in ran:
        others = theirs[checked.configuration]
        checked.read -= others
        checked.findings = [
            f
            for f in checked.findings
            if f["file"] == checked.configuration
            or os.path.realpath(tree / f["file"]) not in others
        ]


def _referenced(tree: Path, configuration: str) -> set[str]:
    """The programs `configuration` references, and those they reference, but itself."""
    found: set[str] = set()
    waiting = [configuration]
    while waiting:
        for named in programs.references(tree, waiting.pop()):
            if named not in found and named != configuration:
                found.add(named)
                waiting.append(named)
    return found


def _diagnostic(line: str, cwd: Path, configuration: str, root: str) -> dict[str, Any] | None:
    """The finding one line of the checker's output states, or None where it states none.
    Its file is None where it is not the project's own."""
    if at := _AT.match(line):
        file = _own(os.path.realpath(cwd / at["file"]), root)
        number: int | None = int(at["line"])
    elif at := _GLOBAL.match(line):
        file, number = configuration, None
    else:
        return None
    return {
        "tool": answer.TSC,
        "rule": at["code"],
        "file": file,
        "line": number,
        "message": at["message"],
    }


def _own(path: str, root: str) -> str | None:
    """`path`, a real path, from the tree's root `root`; None where it lies outside the tree
    or in a folder of installed packages."""
    if os.path.commonpath([path, root]) != root:
        return None
    inside = PurePosixPath(Path(os.path.relpath(path, root)).as_posix())
    return None if "node_modules" in inside.parts else inside.as_posix()


def _kept(finding: dict[str, Any]) -> bool:
    """Whether a finding stands: one on a file not the project's own, or on a parameter
    JavaScript leaves untyped, is none."""
    file = finding["file"]
    if file is None:
        return False
    return not (finding["rule"] in UNTYPED_PARAMETERS and str(file).endswith(JAVASCRIPT))


def _in_no_program(tree: Path, scripts: list[str], ran: list[Checked]) -> list[dict[str, Any]]:
    """A finding for each of `scripts` that no program read."""
    read: set[str] = set()
    for checked in ran:
        read.update(checked.read)
    message = (
        "no program reads it, so nothing checks its types: take it into the program of a "
        'tsconfig.json by its "include", or add a tsconfig.json beside it with the line '
        f"{_LINE}"
    )
    return [
        answer.finding(answer.TSC, NO_PROGRAM, script, None, message)
        for script in scripts
        if os.path.realpath(tree / script) not in read
    ]


def _settings(found: answer.Answer, tree: Path, scripts: list[str], ran: list[Checked]) -> None:
    """The settings in force for the scripts each program reads, and the bundle's."""
    for checked in ran:
        held = [s for s in scripts if os.path.realpath(tree / s) in checked.read]
        if held:
            found.settings.append(checker_settings.entry(tree, checked.configuration, held))
    if ran and not any(s["tool"] == answer.TSC for s in found.bundle_settings):
        rules = checker_settings.bundle_rules(tree)
        found.bundle_settings.append({"tool": answer.TSC, "rules": rules})
