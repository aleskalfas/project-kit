"""TypeScript's checker over each whole program of the tree under check, and its part of the
full answer ([software-engineering-javascript:DEC-001-javascript-typescript-floor] points 2,
4 and 5; [software-engineering:DEC-005-floor-of-checks] points 2, 6 and 7).

- **Every program, on each side.** The checker runs over each program the tree holds
  (`_lib.programs`), whatever files the change touched: one side alone cannot tell which
  programs the other side's files reach, such as one that imports a file the change removed.
  So a finding in a file the change left alone is reported, and the floor's check holds it
  where the base had it too.
- **A program the check cannot answer for** gives no answer, so the check fails on it at
  either side and never holds what it hides:
  - one that references others and reads files of its own, since the check does not yet
    check types across references: TypeScript reads what it imports from them through the
    declarations they build, which the check never builds. One that reads no file of its
    own, as one that only gathers others, is checked as it is.
  - one with an error outside its scripts, such as an option of its configuration. Where
    such an error stops TypeScript's type check, no type error is reported at all, and the
    checker's output does not say which of them stop it. One that says the program reads
    no file, as the base's copy of a program the change adds says, hides nothing, and is a
    finding on the program's configuration.
- **Its findings:** each diagnostic, its rule TypeScript's code, as `TS2322`, in a file of the
  tree; one in a folder of installed packages, or outside the tree, is not the project's.
  A parameter JavaScript leaves untyped is no finding, so a script needs no type it would
  write in a comment. A finding two programs report is given once.
- **A script in no program,** a file to check that no program reads, is a finding, since
  nothing checks its types. It is not looked for where a program could not be checked.
- **It writes nothing:** no output, `--noEmit`, and no record of a run, with `--incremental`
  and `--composite` off, since a record would be shared by the head and the base. Where the
  program is composite, declarations stay on, as `composite` keeps them, so an option that
  needs them, such as `declarationMap`, stays valid.
- **Missing** where the tree the check runs in has no TypeScript 7 for a program's folder,
  with how to install it.
- **The settings in force** for each program that reads a file to check
  (`_lib.checker_settings`).
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from _lib import answer, checker_settings, installed, programs, tools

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

#: The arguments that keep a composite program's declarations on, with `--composite` off.
_DECLARATIONS = ("--declaration", "true")

#: TypeScript's code for a program that reads no file, as the base's copy of a program the
#: change adds with its files does.
_NO_INPUTS = "TS18003"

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
    """One program's run: the files the checker read, each by its real path, what it found,
    and, in words, each error it gave that may have stopped its type check."""

    configuration: str
    read: set[str] = field(default_factory=set)
    findings: list[dict[str, Any]] = field(default_factory=list)
    hiding: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class _Said:
    """One diagnostic the checker printed: the real path of the file it lies in, None where it
    names none, and the finding it states."""

    path: str | None
    finding: dict[str, Any]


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
    """The checker's run over the program `configuration` of `tree`, or no answer where the
    check cannot answer for it (module docstring)."""
    where = Path(os.path.abspath(tree / configuration))
    arguments = list(_ARGUMENTS)
    if checker_settings.options(programs.chain(where)).get("composite") is True:
        arguments.extend(_DECLARATIONS)
    proc = tools.run([str(program), "-p", str(where), *arguments], where.parent)
    if proc.returncode not in _CHECKED:
        said = (proc.stderr or proc.stdout).strip()[:300]
        raise tools.NoAnswer(
            f"TypeScript's checker gave no answer on {configuration}, with exit code "
            f"{proc.returncode}: {said}"
        )
    root = os.path.realpath(tree)
    checked = _read(proc.stdout, where.parent, configuration, root)
    if programs.names_references(where) and any(_own(path, root) for path in checked.read):
        raise tools.NoAnswer(
            f"the types of {configuration} are not checked: it references other programs, "
            "and the check does not check types across references yet"
        )
    if checked.hiding:
        raise tools.NoAnswer(
            f"TypeScript's checker could not check the types of {configuration}: it gave "
            "errors outside its scripts, such as in its configuration, and one that stops "
            "its type check hides every type error, so mend them first: "
            + "; ".join(checked.hiding)
        )
    return checked


def _read(printed: str, cwd: Path, configuration: str, root: str) -> Checked:
    """What the checker's output `printed`, from a run in `cwd`, says of the program
    `configuration` of the tree whose real root is `root`."""
    checked = Checked(configuration)
    said: list[_Said] = []
    for line in printed.splitlines():
        if said and line[:1].isspace() and line.strip():
            said[-1].finding["message"] += " " + line.strip()
        elif (diagnostic := _diagnostic(line, cwd, configuration, root)) is not None:
            said.append(diagnostic)
        elif os.path.isabs(line.strip()):
            checked.read.add(os.path.realpath(line.strip()))
    for diagnostic in said:
        finding = diagnostic.finding
        if _may_hide_types(diagnostic):
            where = finding["file"] or diagnostic.path
            checked.hiding.append(f"{where}: {finding['rule']} {finding['message']}")
        elif _kept(finding):
            checked.findings.append(finding)
    return checked


def _may_hide_types(diagnostic: _Said) -> bool:
    """Whether a diagnostic lies outside the program's scripts, where it may stop the type
    check; one that says the program reads no file hides no type."""
    if diagnostic.finding["rule"] == _NO_INPUTS:
        return False
    return diagnostic.path is None or not diagnostic.path.endswith(SCRIPTS)


def _diagnostic(line: str, cwd: Path, configuration: str, root: str) -> _Said | None:
    """The diagnostic one line of the checker's output states, or None where it states none.
    Its finding's file is the project's own path, None where it lies elsewhere, and the
    program's configuration where it names no file."""
    if at := _AT.match(line):
        path: str | None = os.path.realpath(cwd / at["file"])
        file = _own(str(path), root)
        number: int | None = int(at["line"])
    elif at := _GLOBAL.match(line):
        path, file, number = None, configuration, None
    else:
        return None
    finding = {
        "tool": answer.TSC,
        "rule": at["code"],
        "file": file,
        "line": number,
        "message": at["message"],
    }
    return _Said(path, finding)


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
