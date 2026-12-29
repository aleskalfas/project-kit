"""software-engineering-python's command answers with copy findings, and the floor's two
requests (#3790; software-engineering-python DEC-002 points 1, 4 and 5; software-engineering
DEC-012 points 1 and 3).

Each test runs the bundle's command, `scripts/check.py`, as the backbone's means runs it:
a process with the input document on its standard input, which prints one document. Its
environment's `bin/ruff` and `bin/python` are this interpreter's. Every answer is checked
against the floor's companion schema.

- **The full run** reports each block of code alike other code from the whole program,
  whatever files the input names, with the finder's numbers beside the counter's.
- **`ask: "formatted"`** prints the files asked as ruff's formatter writes them.
- **`ask: "copies"`** runs the finder alone.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from ruamel.yaml import YAML

from tests.adopter_repo import GitRepo
from tests.in_process import CAPABILITIES
from tests.software_engineering_floor_support import python_environment

PY = CAPABILITIES / "software-engineering-python"
SCHEMA = CAPABILITIES / "software-engineering" / "schemas" / "code-checks-bundles.schema.json"
PROCESS = (
    "the bundle's command is run as the backbone runs it, a process with the input on its "
    "standard input, and it starts ruff, the counter and the finder as processes of their own"
)
#: The finder's numbers as the bundle ships them.
FINDER_NUMBERS = [
    {"tool": "finder", "measure": "duplicate-function", "value": 2, "bundle": 2},
    {"tool": "finder", "measure": "duplicate-run", "value": 8, "bundle": 8},
]


def _statements(prefix: str, count: int) -> str:
    return "".join(f"{prefix}_{n} = compute({n})\n" for n in range(count))


def _run(
    tree: Path,
    environment: Path,
    files: list[str],
    *,
    checkouts: Sequence[Path] = (),
    **more: Any,
) -> tuple[int, dict[str, Any], str]:
    """The command's exit, its document and its standard error, run from `tree` on `files`
    of `tree`, `environment` named as the active one."""
    document = {
        "side": "head",
        "tree": str(tree),
        "checkouts": [str(c) for c in checkouts],
        "files": files,
        "environment": str(environment),
        **more,
    }
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    proc = subprocess.run(
        [sys.executable, str(PY / "scripts" / "check.py")],
        input=json.dumps(document),
        cwd=tree,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    printed = json.loads(proc.stdout) if proc.returncode == 0 else {}
    return proc.returncode, printed, proc.stderr


def _valid(document: dict[str, Any], form: str = "answer") -> None:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    validator = Draft202012Validator({"$ref": f"#/$defs/{form}", "$defs": schema["$defs"]})
    assert list(validator.iter_errors(document)) == []


def _copies(document: dict[str, Any]) -> dict[tuple[str, int], list[tuple[str, int, int]]]:
    return {
        (f["file"], f["line"]): [(p["file"], p["start"], p["end"]) for p in f["copy"]["alike"]]
        for f in document["findings"]
        if "copy" in f
    }


def _checkout(root: Path, files: dict[str, str]) -> GitRepo:
    repo = GitRepo.init(root)
    repo.commit("base", files)
    return repo


@pytest.fixture
def environment(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return python_environment(tmp_path_factory.mktemp("environment"))


# --- 1. the full run ---------------------------------------------------------------------------


@pytest.mark.process(PROCESS)
def test_the_full_answer_reports_each_block_alike_other_code_from_the_whole_program(
    tmp_path: Path, environment: Path
) -> None:
    tree = tmp_path / "tree"
    _checkout(tree, {"pkg/a.py": _statements("a", 8)})
    (tree / "b.py").write_text("x = 0\n" + _statements("a", 8), encoding="utf-8")
    code, document, stderr = _run(tree, environment, ["b.py"], checkouts=[tree])
    assert code == 0, stderr
    _valid(document)
    assert _copies(document) == {
        ("pkg/a.py", 1): [("b.py", 2, 9)],
        ("b.py", 2): [("pkg/a.py", 1, 8)],
    }
    (copy,) = [f for f in document["findings"] if f["file"] == "b.py" and "copy" in f]
    assert (copy["tool"], copy["rule"], copy["copy"]["lines"]) == (
        "finder",
        "duplicate-code",
        list(range(2, 10)),
    )
    numbers = [
        {k: n[k] for k in ("tool", "measure", "value", "bundle")} for n in document["numbers"]
    ]
    assert all(n in numbers for n in FINDER_NUMBERS)


@pytest.mark.process(PROCESS)
def test_the_finder_runs_on_the_project_interpreter_and_is_missing_without_one(
    tmp_path: Path,
) -> None:
    only_ruff = tmp_path / "environment"
    (only_ruff / "bin").mkdir(parents=True)
    (only_ruff / "bin" / "ruff").symlink_to(Path(sys.executable).parent / "ruff")
    tree = tmp_path / "tree"
    _checkout(tree, {"a.py": _statements("a", 8), "b.py": _statements("a", 8)})
    code, document, stderr = _run(tree, only_ruff, ["a.py"], checkouts=[tree])
    assert code == 0, stderr
    _valid(document)
    assert [m["tool"] for m in document["missing"]] == ["pyright", "counter", "finder"]
    assert "finder runs on the project's own interpreter" in document["missing"][2]["install"]
    assert _copies(document) == {}


@pytest.mark.process(PROCESS)
def test_the_program_in_a_checkout_leaves_out_what_git_ignores(
    tmp_path: Path, environment: Path
) -> None:
    tree = tmp_path / "tree"
    _checkout(tree, {".gitignore": "ignored/\n", "a.py": _statements("a", 8)})
    (tree / "ignored").mkdir()
    (tree / "ignored" / "copy.py").write_text(_statements("a", 8), encoding="utf-8")
    code, document, _ = _run(tree, environment, ["a.py"], checkouts=[tree])
    assert code == 0
    assert _copies(document) == {}
    (tree / "untracked.py").write_text(_statements("a", 8), encoding="utf-8")
    _, document, _ = _run(tree, environment, ["a.py"], checkouts=[tree])
    assert sorted(_copies(document)) == [("a.py", 1), ("untracked.py", 1)]
    _, document, _ = _run(tree, environment, ["a.py"])
    assert sorted(_copies(document)) == [("a.py", 1), ("ignored/copy.py", 1), ("untracked.py", 1)]


@pytest.mark.process(PROCESS)
def test_the_program_leaves_out_what_an_untracked_environment_installs_and_nothing_else(
    tmp_path: Path, environment: Path
) -> None:
    tree = tmp_path / "tree"
    _checkout(tree, {"a.py": _statements("a", 8), "src/tracked.py": _statements("a", 8)})
    untracked = {
        "src/pyvenv.cfg": "home = /usr/bin\n",
        "src/new.py": _statements("a", 8),
        "src/lib/python3.13/site-packages/x.py": _statements("a", 8),
        "site-packages/own.py": _statements("a", 8),
    }
    for name, text in untracked.items():
        (tree / name).parent.mkdir(parents=True, exist_ok=True)
        (tree / name).write_text(text, encoding="utf-8")
    code, document, stderr = _run(tree, environment, ["a.py"], checkouts=[tree])
    assert code == 0, stderr
    program = {"a.py", "src/tracked.py", "src/new.py", "site-packages/own.py"}
    assert {file for file, _ in _copies(document)} == program


@pytest.mark.process(PROCESS)
def test_the_finder_runs_where_no_file_is_to_check(tmp_path: Path, environment: Path) -> None:
    tree = tmp_path / "base"
    tree.mkdir()
    for name in ("a.py", "b.py"):
        (tree / name).write_text(_statements("a", 8), encoding="utf-8")
    code, document, _ = _run(tree, environment, [], side="base")
    assert code == 0
    _valid(document)
    assert sorted(_copies(document)) == [("a.py", 1), ("b.py", 1)]
    assert document["exceptions"] == []


@pytest.mark.process(PROCESS)
def test_the_full_answer_is_unchanged_for_a_program_with_no_copies(
    tmp_path: Path, environment: Path
) -> None:
    """With a file to check, the answer holds the keys it held before the finder. Where no
    file is to check, it now holds `exceptions` too, the finder's, a known difference that
    `test_the_finder_runs_where_no_file_is_to_check` asserts."""
    tree = tmp_path / "tree"
    _checkout(tree, {"pyproject.toml": "[tool.ruff]\n", "a.py": "import os\n\nx = 1\n"})
    code, document, _ = _run(tree, environment, ["a.py"], checkouts=[tree])
    assert code == 0
    _valid(document)
    assert set(document) == {
        "findings",
        "environment",
        "numbers",
        "settings",
        "bundle_settings",
        "measures",
        "exceptions",
    }
    assert [(f["tool"], f["rule"], f["line"]) for f in document["findings"]] == [
        ("ruff", "F401", 1)
    ]
    assert {m["measure"] for m in document["measures"]} == {"file-lines"}
    assert document["exceptions"] == []
    counted = [n for n in document["numbers"] if n["tool"] == "counter"]
    assert [n["measure"] for n in counted] == [
        "comment-lines",
        "complexity",
        "docstring-paragraphs",
        "file-lines",
        "function-statements",
        "parameters",
    ]
    numbers = [
        {k: n[k] for k in ("tool", "measure", "value", "bundle")} for n in document["numbers"]
    ]
    assert [n for n in numbers if n["tool"] == "finder"] == FINDER_NUMBERS


def test_the_entry_declares_the_finder_a_tool_that_reads_the_program() -> None:
    package = YAML(typ="safe").load((PY / "package.yaml").read_text(encoding="utf-8"))
    (contribution,) = [
        c
        for c in package["connections"]["extensions"]["contributes"]
        if c["point"] == "pkit::code-checks:bundles"
    ]
    (bundle,) = contribution["value"]
    assert [(t["name"], t["reads"], t["line"]) for t in bundle["tools"][2:]] == [
        ("counter", "file", None),
        ("finder", "program", None),
    ]


# --- 2. the finder's numbers -------------------------------------------------------------------


@pytest.mark.process(PROCESS)
def test_the_projects_table_sets_the_finders_numbers(tmp_path: Path, environment: Path) -> None:
    tree = tmp_path / "tree"
    table = "[tool.software-engineering-python]\nduplicate-run = 10\nduplicate-runs = 4\n"
    _checkout(
        tree,
        {"pyproject.toml": table, "a.py": _statements("a", 9), "b.py": _statements("a", 9)},
    )
    code, document, _ = _run(tree, environment, ["a.py"], checkouts=[tree])
    assert code == 0
    _valid(document)
    assert _copies(document) == {}
    assert {
        "tool": "finder",
        "measure": "duplicate-run",
        "value": 10,
        "bundle": 8,
        "configuration": "pyproject.toml",
    } in document["numbers"]
    (unknown,) = [f for f in document["findings"] if f["rule"] == "unknown-number"]
    assert (unknown["tool"], unknown["line"]) == ("counter", 3)
    assert "duplicate-run" in unknown["message"]


# --- 3. the floor's two requests ---------------------------------------------------------------


@pytest.mark.process(PROCESS)
def test_asked_for_the_base_formatted_it_prints_each_file_asked_as_ruff_writes_it(
    tmp_path: Path, environment: Path
) -> None:
    tree = tmp_path / "base"
    tree.mkdir()
    texts = {
        "loose.py": "x=[1,\n2]\n",
        "broken.py": "def f(:\n",
        "notes.txt": "a=1\n",
    }
    for name, text in texts.items():
        (tree / name).write_text(text, encoding="utf-8")
    (tree / "latin.py").write_bytes("s = 'caf\xe9'\n".encode("latin-1"))
    asked = ["notes.txt", "loose.py", "latin.py", "broken.py"]
    code, document, stderr = _run(tree, environment, asked, ask="formatted")
    assert code == 0, stderr
    _valid(document, "formatted-answer")
    assert document == {
        "formatted": [
            {"file": "notes.txt", "text": "a=1\n"},
            {"file": "loose.py", "text": "x = [1, 2]\n"},
            {"file": "latin.py", "text": ""},
            {"file": "broken.py", "text": "def f(:\n"},
        ]
    }


@pytest.mark.process(PROCESS)
def test_asked_for_the_base_formatted_with_no_ruff_it_gives_no_answer(tmp_path: Path) -> None:
    only_python = tmp_path / "environment"
    (only_python / "bin").mkdir(parents=True)
    (only_python / "bin" / "python").symlink_to(sys.executable)
    (tmp_path / "a.py").write_text("x=1\n", encoding="utf-8")
    code, _, stderr = _run(tmp_path, only_python, ["a.py"], ask="formatted")
    assert code == 1
    assert "ruff" in stderr


def _logging(environment: Path, log: Path) -> None:
    """`environment`'s `bin/ruff` and `bin/python` replaced by wrappers that log their
    arguments to `log`, then run the real tools."""
    for tool, real in (
        ("ruff", Path(sys.executable).parent / "ruff"),
        ("python", Path(sys.executable)),
    ):
        wrapper = environment / "bin" / tool
        wrapper.unlink()
        wrapper.write_text(
            f'#!/bin/sh\necho "{tool} $*" >> "{log}"\nexec "{real}" "$@"\n', encoding="utf-8"
        )
        wrapper.chmod(0o755)


@pytest.mark.process(PROCESS)
def test_asked_for_copies_alone_it_runs_only_the_finder(tmp_path: Path, environment: Path) -> None:
    log = tmp_path / "calls.log"
    _logging(environment, log)
    tree = tmp_path / "base-formatted"
    tree.mkdir()
    allowed = _statements("a", 8).replace(
        "a_0 = compute(0)", "a_0 = compute(0)  # floor: allow[duplicate-code]  # kept apart"
    )
    (tree / "a.py").write_text(allowed, encoding="utf-8")
    (tree / "b.py").write_text(_statements("a", 8), encoding="utf-8")
    code, document, stderr = _run(tree, environment, ["a.py"], ask="copies")
    assert code == 0, stderr
    _valid(document)
    assert set(document) == {"findings"}
    assert [(f["file"], f["copy"]["excepted"]) for f in document["findings"]] == [
        ("a.py", True),
        ("b.py", False),
    ]
    calls = log.read_text(encoding="utf-8").splitlines()
    assert calls and all(c.startswith("python ") and c.endswith(" find") for c in calls)


@pytest.mark.process(PROCESS)
def test_asked_for_copies_alone_with_no_interpreter_it_gives_no_answer(tmp_path: Path) -> None:
    only_ruff = tmp_path / "environment"
    (only_ruff / "bin").mkdir(parents=True)
    (only_ruff / "bin" / "ruff").symlink_to(Path(sys.executable).parent / "ruff")
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    code, _, stderr = _run(tmp_path, only_ruff, ["a.py"], ask="copies")
    assert code == 1
    assert "interpreter" in stderr


# --- 4. the exception, reported once -----------------------------------------------------------


@pytest.mark.process(PROCESS)
def test_a_duplicate_code_form_in_a_touched_file_is_reported_once_and_names_something(
    tmp_path: Path, environment: Path
) -> None:
    tree = tmp_path / "tree"
    allowed = _statements("a", 8).replace(
        "a_0 = compute(0)", "a_0 = compute(0)  # floor: allow[duplicate-code]  # kept apart"
    )
    _checkout(tree, {"a.py": allowed, "b.py": _statements("a", 8), "c.py": allowed})
    code, document, _ = _run(tree, environment, ["a.py"], checkouts=[tree])
    assert code == 0
    _valid(document)
    assert [(e["tool"], e["file"], e["names"]) for e in document["exceptions"]] == [
        ("finder", "a.py", ["duplicate-code"]),
        ("finder", "c.py", ["duplicate-code"]),
    ]
    ours = [f for f in document["findings"] if f["tool"] != "ruff" and "copy" not in f]
    assert ours == []
