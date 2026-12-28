"""The command's interpreter: the counter's side of the command, its run and its part of the
full answer ([software-engineering-python:DEC-001-python-floor] points 4, 5, 7, 9 and 12).

The counter (`counter.py`), run by the project's interpreter, measures each file's lines and
each function's statements, complexity and parameters, holds comment blocks and docstrings to
their caps, and reads the forms of suppression the files hold. Each measure goes out with its
limit in force, and the counter is handed the caps' numbers in force. pytest's settings say
what the counter takes for a test (`_lib.pytest_settings`).
"""

from __future__ import annotations

from pathlib import Path

from _lib import answer, plain_toml, pytest_settings, tools

#: The bundle's entry that runs the counter on the project's interpreter.
ENTRY = "count"


def part(
    python: Path | None,
    environment: Path | None,
    tree: Path,
    files: list[str],
    values: dict[str, int],
) -> tuple[answer.Part, list[str]]:
    """The counter's part of the full answer on `files`, `values` the numbers in force, and
    the files whose forms it reported: none where it did not run."""
    if python is None:
        install = tools.NO_INTERPRETER.format(tool=answer.COUNTER)
        return answer.Part(missing=[tools.missing(environment, answer.COUNTER, install)]), []
    if not files:
        return answer.Part(), []
    document = {
        "tree": str(tree),
        "files": files,
        "tests": read_tests(tree),
        "caps": {name: values[name] for name in answer.CAPS},
    }
    counted = {
        "measures": [],
        "exceptions": [],
        "findings": [],
        "unparsed": {},
        **tools.run_python(python, tree, ENTRY, document),
    }
    measures = [
        {**m, "tool": answer.COUNTER, "limit": values[m["measure"]]} for m in counted["measures"]
    ]
    findings = list(counted["findings"])
    for path, why in sorted(counted["unparsed"].items()):
        findings.append(
            answer.finding(
                answer.COUNTER, answer.INVALID_SYNTAX, path, None, f"cannot parse: {why}"
            )
        )
    read = [f for f in files if f not in counted["unparsed"]]
    exceptions = list(counted["exceptions"])
    return answer.Part(findings, exceptions, fields={"measures": measures}), read


def read_tests(tree: Path) -> dict[str, list[str]]:
    """pytest's `python_files` and `python_functions`; empty where it has no settings."""
    values = pytest_settings.read(tree)
    if values is None:
        return {}
    return {
        "files": plain_toml.split(values.get("python_files")),
        "functions": plain_toml.split(values.get("python_functions")),
    }
