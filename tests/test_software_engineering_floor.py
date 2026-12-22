"""The floor of checks, run with ruff end to end (#3631; software-engineering DEC-005,
software-engineering-python DEC-001).

software-engineering provides the `pkit::code-checks` role and defines the floor's slot,
`pkit::code-checks:bundles`: additive, inert `fail`, no default, its entries naming the
command a bundle runs. Its command `check` reads the slot, runs each bundle through the
backbone's means on the files a change touches, and fails on a finding that fails. Its
validator warns where the project's configuration does not extend a bundle's settings.
software-engineering-python contributes the bundle `python`, ruff's lint and format.

Three layers:

- the pieces: the declarations, the companion schema and what the backbone reads of it,
  the patterns, and the reading of a bundle's answer;
- the check in this process where it runs no bundle: no bundle installed, so every
  touched file is reported as covered by none;
- the check as a process over an adopter with the Python capability installed, its
  bundle's command run by the backbone's means: a change that passes, one that fails on a
  finding, a file that does not parse, a file to format, a missing tool, settings in force
  that fall short of the bundle's with the line that extends them, a project's own bundle,
  one that gives no answer, a head that is a commit, and the validator.

ruff runs from an environment the test lays out, whose `bin/ruff` is the ruff installed
beside this interpreter, named to the check as the active environment.
"""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from ruamel.yaml import YAML

from project_kit import default_branch as db
from project_kit import slot_commands as sc
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.document_contracts import ANY, Contract, Form, check
from tests.in_process import load, route_pkit, run_main
from tests.software_engineering_floor_support import (
    EXTENDS,
    PYRIGHT_SETTINGS,
    RUFF_SETTINGS,
    python_environment,
    run_check,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
SE = REPO_ROOT / ".pkit" / "capabilities" / "software-engineering"
PY = REPO_ROOT / ".pkit" / "capabilities" / "software-engineering-python"
SE_REL = Path(".pkit") / "capabilities" / "software-engineering"
POINT = "pkit::code-checks:bundles"
FILLER = "docs/pkit/fillers/pkit/code-checks/bundles.yaml"
LIMITS = ".pkit/capabilities/software-engineering-python/settings/limits.toml"
CAPABILITIES = ("project-management", "software-engineering", "software-engineering-python")
PROCESS = (
    "the floor's check runs its bundles through `pkit connections run`, which starts the "
    "bundle's command with the input on its standard input, which the in-process start "
    "does not model"
)

_yaml = YAML(typ="safe")


@pytest.fixture(autouse=True)
def no_check_base_or_head(monkeypatch: pytest.MonkeyPatch) -> None:
    """A base or head a pipeline names, as CI names its own, must not decide what these
    repositories answer: the check would compare against a commit they lack."""
    monkeypatch.delenv(db.CHECK_BASE_ENV, raising=False)
    monkeypatch.delenv(db.CHECK_HEAD_ENV, raising=False)


def _package(capability: Path) -> dict[str, Any]:
    return _yaml.load((capability / "package.yaml").read_text(encoding="utf-8"))


def _schema() -> dict[str, Any]:
    return json.loads(
        (SE / "schemas" / "code-checks-bundles.schema.json").read_text(encoding="utf-8")
    )


def _bundle_contribution(package: dict[str, Any]) -> dict[str, Any]:
    """The Python capability's contribution to the floor's slot, among its others."""
    (contribution,) = [
        c for c in package["connections"]["extensions"]["contributes"] if c["point"] == POINT
    ]
    return contribution


def _python_bundle() -> dict[str, Any]:
    (bundle,) = _bundle_contribution(_package(PY))["value"]
    return bundle


# --- the pieces -------------------------------------------------------------------------


def test_software_engineering_provides_the_role_and_defines_the_floors_slot() -> None:
    package = _package(SE)
    connections = package["connections"]
    assert connections["roles"] == ["pkit::code-checks", "pkit::good-practice"]
    point = connections["extension-points"]["accepts"][POINT]
    assert {k: point[k] for k in ("schema_version", "schema", "combination", "inert")} == {
        "schema_version": 1,
        "schema": "code-checks-bundles.schema.json",
        "combination": "additive",
        "inert": "fail",
    }
    assert "default" not in point
    assert package["commands"]["check"]["script"] == "scripts/check.py"
    assert "query-contract" not in package["commands"]["check"]
    assert package["commands"]["check-settings"]["query-contract"] is True
    assert package["validators"] == {"settings": {"command": "check-settings"}}


def test_the_backbone_reads_the_marks_of_a_command_an_entry_names() -> None:
    marks, problem = sc.read_marks(_schema())
    assert problem is None
    assert marks == sc.Marks(
        command="command",
        file="file",
        declaration="query-contract",
        bound="bound",
        project_files=True,
        project_prefix="project.",
    )


def test_the_python_capability_fills_the_slot_with_a_mandatory_mark() -> None:
    package = _package(PY)
    assert "requires_capabilities" not in package
    contribution = _bundle_contribution(package)
    assert contribution["schema_version"] == 1
    assert contribution["mandatory"]["reason"].strip()
    assert package["commands"]["check"]["query-contract"] is True
    bundle = _python_bundle()
    assert bundle["command"] == "check"
    assert bundle["bound"] == 300
    ruff, pyright, counter, _finder = bundle["tools"]
    assert (ruff["name"], ruff["reads"], ruff["format-rule"]) == ("ruff", "file", "format")
    assert ruff["line"]["settings"] == RUFF_SETTINGS
    assert (REPO_ROOT / RUFF_SETTINGS).is_file()
    # pyright reads the whole program, and takes the line that extends its settings.
    assert (pyright["name"], pyright["reads"]) == ("pyright", "program")
    assert pyright["line"]["settings"] == PYRIGHT_SETTINGS
    assert pyright["line"]["text"] == f'extends = "{PYRIGHT_SETTINGS}"'
    assert (REPO_ROOT / PYRIGHT_SETTINGS).is_file()
    # The counter takes no line: the command reads its numbers (DEC-001 point 9).
    assert (counter["name"], counter["reads"], counter["line"]) == ("counter", "file", None)
    assert {m["name"]: m["counts"] for m in bundle["measures"]} == {
        "file-lines": "file-lines",
        "function-statements": "function-lines",
        "complexity": "complexity",
        "parameters": "parameters",
    }
    assert bundle["settings"] == [RUFF_SETTINGS, PYRIGHT_SETTINGS, LIMITS]
    assert (REPO_ROOT / LIMITS).is_file()


def test_the_python_bundle_is_an_entry_the_schema_admits() -> None:
    validator = Draft202012Validator(_schema())
    assert list(validator.iter_errors([_python_bundle()])) == []


def test_a_projects_bundle_answers_with_its_findings_alone() -> None:
    """A project's bundle names a file, ships no settings, declares no environment and
    gives no tool a line (DEC-005 point 4)."""
    validator = Draft202012Validator(_schema())
    own = {
        "id": "project.unused-code",
        "covers": ["**/*.py"],
        "tools": [{"name": "vulture", "reads": "program", "line": None}],
        "file": "checks/unused.py",
        "query-contract": True,
        "bound": 60,
    }
    assert list(validator.iter_errors([own])) == []
    assert list(validator.iter_errors([{**own, "environment": ["**/pyproject.toml"]}]))
    assert list(validator.iter_errors([{**own, "settings": ["x.toml"]}]))
    with_line = {
        **own,
        "tools": [{**own["tools"][0], "line": _python_bundle()["tools"][0]["line"]}],
    }
    assert list(validator.iter_errors([with_line]))


def test_the_schema_settles_what_the_python_record_asks_of_it() -> None:
    """One call checks one side; the input names the tree under check and the checkouts;
    each tool says whether it takes a line; each measure names its kind of limit
    (software-engineering-python DEC-001, Implications)."""
    defs = _schema()["$defs"]
    assert defs["input"]["properties"]["side"]["enum"] == ["head", "base"]
    assert {"tree", "checkouts", "files"} <= set(defs["input"]["required"])
    assert "line" in defs["tool"]["required"]
    assert defs["measure"]["properties"]["counts"]["enum"] == [
        "file-lines",
        "function-lines",
        "complexity",
        "parameters",
    ]
    assert "copy of a commit" in defs["input"]["properties"]["tree"]["description"]


#: Each way the bundle's settings refuse to load a module by its file path, by the line ruff
#: reports it on, and a read of the import path, which they leave alone.
LOADED_BY_PATH = """\
import importlib.machinery
import importlib.util
import runpy
import sys
from importlib.util import spec_from_file_location as load_spec

spec = importlib.util.spec_from_file_location("m", "m.py")
loader = importlib.machinery.SourceFileLoader("m", "m.py")
compiled = importlib.machinery.SourcelessFileLoader("m", "m.pyc")
runpy.run_path("m.py")
sys.path.insert(0, "lib")
sys.path.append("lib")
sys.path.extend(["lib"])
found = "lib" in sys.path
"""


def test_the_bundles_settings_refuse_a_module_loaded_by_its_file_path(tmp_path: Path) -> None:
    """software-engineering-python DEC-001 point 6: ruff's banned-api rule refuses each call
    that loads or runs a module from a file's path or adds a folder to the import path,
    under another name too, and leaves a read of `sys.path` alone."""
    (tmp_path / "x.py").write_text(LOADED_BY_PATH, encoding="utf-8")
    ruff = Path(sys.executable).parent / "ruff"
    settings = str(REPO_ROOT / RUFF_SETTINGS)
    proc = subprocess.run(
        [str(ruff), "check", "--no-cache", "--output-format", "json", "--config", settings, "x.py"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    banned = [f for f in json.loads(proc.stdout) if f["code"] == "TID251"]
    assert [f["location"]["row"] for f in banned] == [5, 7, 8, 9, 10, 11, 12, 13]
    assert banned[0]["message"].startswith(
        "`importlib.util.spec_from_file_location` is banned: it loads a module by its file path."
    )
    assert banned[-1]["message"].startswith(
        "`sys.path.extend` is banned: it adds a folder to the import path."
    )


@pytest.mark.parametrize(
    ("path", "pattern", "expected"),
    [
        ("a.py", "**/*.py", True),
        ("src/pkg/a.py", "**/*.py", True),
        ("src/a.pyi", "**/*.py", False),
        ("pyproject.toml", "**/pyproject.toml", True),
        ("sub/pyproject.toml", "**/pyproject.toml", True),
        ("x/settings/ruff.toml", "x/settings/**", True),
        ("x/settingsruff.toml", "x/settings/**", False),
        ("src/a.py", "*.py", False),
    ],
)
def test_patterns(path: str, pattern: str, expected: bool) -> None:
    (patterns,) = load("software-engineering", "patterns")
    assert patterns.matches(path, pattern) is expected


def _envelope(output: Any) -> dict[str, Any]:
    return {"ending": "answered", "output": json.dumps(output)}


FINDING = {"tool": "ruff", "rule": "F401", "file": "a.py", "line": 1, "message": "unused"}


@pytest.mark.parametrize(
    ("output", "project", "why"),
    [
        ({"findings": [FINDING]}, False, None),
        ({"findings": [FINDING], "missing": [], "environment": None}, False, None),
        ({"findings": [FINDING], "settings": []}, True, "which its answer does not hold"),
        ({"findings": [{**FINDING, "line": 0}]}, False, "line is not a number from 1"),
        ({"findings": [{**FINDING, "rule": ""}]}, False, "without its rule"),
        ({"no": "findings"}, False, "which its answer does not hold"),
        ([FINDING], False, "other than one JSON document"),
    ],
)
def test_a_bundles_answer_is_read_against_its_form(
    output: Any, project: bool, why: str | None
) -> None:
    (contract,) = load("software-engineering", "contract")
    answer = contract.read_answer(_envelope(output), project=project)
    if why is None:
        assert not isinstance(answer, str), answer
        assert answer.findings == [FINDING]
    else:
        assert isinstance(answer, str) and why in answer, answer


def test_a_run_that_did_not_answer_is_no_answer() -> None:
    (contract,) = load("software-engineering", "contract")
    envelope = {"ending": "overran", "why": "it ran past 300 s", "stderr_tail": "x\nlast"}
    assert contract.read_answer(envelope, project=False) == "it ran past 300 s (it said: last)"


# --- the check in this process, with no bundle installed ------------------------------------


def _committed(repo: AdopterRepo, files: dict[str, str]) -> None:
    """The install and `files`, committed on the default branch as the base."""
    repo.write(files)
    repo.commit("base", files=None)


def _run_in_process(repo: AdopterRepo, *args: str) -> subprocess.CompletedProcess[str]:
    script, backbone = load(repo.root / SE_REL / "scripts", "check.py", "backbone")
    with pytest.MonkeyPatch.context() as patched:
        route_pkit(patched, backbone)
        return run_main(script, *args, cwd=repo.root, env={"PKIT_OFFLINE": None})


def test_with_no_bundle_installed_each_touched_file_is_reported_and_the_check_passes(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    repo = make_adopter_repo(capabilities=CAPABILITIES[:2])
    _committed(repo, {"README.md": "# R\n"})
    repo.write({"src/a.py": "import os\n", "README.md": "# R2\n"})
    result = _run_in_process(repo, "--json")
    assert result.returncode == 0, result.stdout + result.stderr
    document = json.loads(result.stdout)
    assert document["passed"] is True
    assert document["bundles"] == []
    assert [(f["file"], f["rule"], f["standing"]) for f in document["findings"]] == [
        ("README.md", "uncovered", "reported"),
        ("src/a.py", "uncovered", "reported"),
    ]


def test_a_base_that_cannot_be_read_fails_the_check(make_adopter_repo: MakeAdopterRepo) -> None:
    repo = make_adopter_repo(capabilities=CAPABILITIES[:2])
    _committed(repo, {"README.md": "# R\n"})
    result = _run_in_process(repo, "--base", "refs/heads/nowhere", "--json")
    assert result.returncode == 1
    (finding,) = json.loads(result.stdout)["findings"]
    assert (finding["rule"], finding["standing"]) == ("unreadable", "new")


# --- the check as a process, with the Python capability installed ----------------------------


@pytest.fixture
def ruff_environment(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return python_environment(tmp_path_factory.mktemp("environment"))


@pytest.fixture
def python_project(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    repo = make_adopter_repo(capabilities=CAPABILITIES)
    _committed(repo, {"pyproject.toml": EXTENDS, "src/__init__.py": ""})
    return repo


def _findings(document: dict[str, Any]) -> list[tuple[Any, ...]]:
    return [
        (f["bundle"], f["tool"], f["rule"], f["file"], f["line"], f["standing"])
        for f in document["findings"]
    ]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_change_that_passes(python_project: AdopterRepo, ruff_environment: Path) -> None:
    python_project.write({"src/ok.py": "def add(a, b):\n    return a + b\n", "notes.md": "x\n"})
    code, document, stderr = run_check(python_project, environment=ruff_environment)
    assert code == 0, (document, stderr)
    assert document["passed"] is True
    (run,) = document["bundles"]
    assert (run["id"], run["files"], run["ran"]) == ("python", ["src/ok.py"], True)
    assert run["environment"] == str(ruff_environment)
    assert _findings(document) == [(None, None, "uncovered", "notes.md", None, "reported")]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_change_that_fails_on_a_finding(
    python_project: AdopterRepo, ruff_environment: Path
) -> None:
    python_project.write(
        {
            "src/bad.py": "import os\n",
            "src/broken.py": "def f(:\n",
            "src/loose.py": "x=[1,\n2]\n",
        }
    )
    code, document, _ = run_check(python_project, environment=ruff_environment)
    assert code == 1
    assert document["passed"] is False
    assert _findings(document) == [
        ("python", "ruff", "F401", "src/bad.py", 1, "new"),
        # A file that does not parse gives one finding, and no other.
        ("python", "ruff", "invalid-syntax", "src/broken.py", 1, "new"),
        ("python", "ruff", "format", "src/loose.py", None, "new"),
    ]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_missing_tool_fails_and_says_how_to_install_it(
    python_project: AdopterRepo, tmp_path: Path
) -> None:
    empty = tmp_path / "empty-environment"
    (empty / "bin").mkdir(parents=True)
    python_project.write({"src/ok.py": "x = 1\n"})
    code, document, _ = run_check(python_project, environment=empty)
    assert code == 1
    ruff, pyright, counter, finder = document["findings"]
    assert [(f["tool"], f["rule"], f["standing"]) for f in (ruff, pyright, counter, finder)] == [
        ("ruff", "missing-tool", "new"),
        ("pyright", "missing-tool", "new"),
        ("counter", "missing-tool", "new"),
        ("finder", "missing-tool", "new"),
    ]
    assert "uv add --dev ruff" in ruff["message"]
    assert "uv add --dev 'pyright[nodejs]'" in pyright["message"]
    assert "project's own interpreter" in counter["message"]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_settings_that_do_not_extend_the_bundles_fail_and_print_the_line(
    make_adopter_repo: MakeAdopterRepo, ruff_environment: Path
) -> None:
    repo = make_adopter_repo(capabilities=CAPABILITIES)
    _committed(repo, {"pyproject.toml": "[tool.ruff.lint]\nselect = ['F']\n"})
    repo.write({"src/ok.py": "x = 1\n"})
    code, document, _ = run_check(repo, environment=ruff_environment)
    assert code == 1
    finding, typed = document["findings"]
    assert [(f["tool"], f["rule"], f["file"], f["standing"]) for f in (finding, typed)] == [
        ("ruff", "settings", "src/ok.py", "new"),
        ("pyright", "settings", "src/ok.py", "new"),
    ]
    assert "ASYNC100" in finding["message"]
    line, pyright_line = document["lines"]
    assert line["text"] == f'extend = "{RUFF_SETTINGS}"'
    assert "[tool.ruff]" in line["place"]
    assert pyright_line["text"] == f'extends = "{PYRIGHT_SETTINGS}"'
    # Adding the line mends it, and a change to the configuration touches every file.
    repo.write({"pyproject.toml": EXTENDS})
    code, document, _ = run_check(repo, environment=ruff_environment)
    assert code == 0, document
    assert document["bundles"][0]["files"] == ["src/ok.py"]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_head_that_is_a_commit_is_copied_and_checked(
    python_project: AdopterRepo, ruff_environment: Path
) -> None:
    head = python_project.commit("head", {"src/bad.py": "import os\n"})
    python_project.git("reset", "--hard", "HEAD~1")
    code, document, _ = run_check(python_project, "--head", head, environment=ruff_environment)
    assert code == 1
    assert document["head"]["commit"] == head
    assert _findings(document) == [("python", "ruff", "F401", "src/bad.py", 1, "new")]
    runs = python_project.root / ".agent-workspace" / "software-engineering" / "check-runs"
    assert not runs.exists() or list(runs.iterdir()) == []


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_file_the_project_leaves_out_of_its_archives_is_checked_at_a_head_that_is_a_commit(
    python_project: AdopterRepo, ruff_environment: Path
) -> None:
    """`export-ignore` shapes what a project ships, never what the copy of a commit holds."""
    python_project.commit("ship no tests", {".gitattributes": "tests export-ignore\n"})
    head = python_project.commit("head", {"tests/bad.py": "import os\n"})
    code, document, _ = run_check(
        python_project, "--base", "HEAD~1", "--head", head, environment=ruff_environment
    )
    assert _findings(document) == [("python", "ruff", "F401", "tests/bad.py", 1, "new")]
    assert code == 1


def _project_bundle(repo: AdopterRepo, body: str) -> None:
    """A project's bundle naming `checks/own.py`, tracked and executable."""
    script = repo.root / "checks" / "own.py"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text(f"#!{sys.executable}\nimport json, sys\nsys.stdin.read()\n{body}", "utf-8")
    script.chmod(0o755)
    entry = {
        "id": "project.own",
        "covers": ["**/*.py"],
        "tools": [{"name": "own", "reads": "file", "line": None}],
        "file": "checks/own.py",
        "query-contract": True,
        "bound": 60,
    }
    repo.write({FILLER: json.dumps({"schema_version": 1, "value": [entry]})})
    repo.git("add", "--", "checks/own.py", FILLER)


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_projects_own_bundle_runs_beside_the_languages(
    python_project: AdopterRepo, ruff_environment: Path
) -> None:
    finding = {"tool": "own", "rule": "unused", "file": "src/ok.py", "line": 2, "message": "m"}
    _project_bundle(python_project, f"print(json.dumps({{'findings': [{finding!r}]}}))\n")
    python_project.write({"src/ok.py": "x = 1\ny = 2\n"})
    code, document, _ = run_check(python_project, environment=ruff_environment)
    assert code == 1
    assert sorted(b["id"] for b in document["bundles"]) == ["project.own", "python"]
    assert ("project.own", "own", "unused", "src/ok.py", 2, "new") in _findings(document)


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_bundle_that_gives_no_answer_fails(
    python_project: AdopterRepo, ruff_environment: Path
) -> None:
    _project_bundle(python_project, "sys.exit(3)\n")
    python_project.write({"src/ok.py": "x = 1\n"})
    code, document, _ = run_check(python_project, environment=ruff_environment)
    assert code == 1
    (finding,) = [f for f in document["findings"] if f["bundle"] == "project.own"]
    assert (finding["rule"], finding["standing"]) == ("no-answer", "new")


def _validate(repo: AdopterRepo) -> subprocess.CompletedProcess[str]:
    env = {**os.environ}
    env.pop("PKIT_OFFLINE", None)
    return subprocess.run(
        ["pkit", "validate", "--only", "software-engineering:settings"],
        cwd=repo.root,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


@pytest.mark.process("the validator reads the point through `pkit`, run by `pkit validate`")
@pytest.mark.usefixtures("pkit_on_path", "uv_on_path")
def test_the_validator_warns_where_no_configuration_extends_and_never_fails(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    repo = make_adopter_repo(capabilities=CAPABILITIES)
    _committed(repo, {"pyproject.toml": "[project]\nname = 'x'\n"})
    warned = _validate(repo)
    assert warned.returncode == 0, warned.stdout + warned.stderr
    assert "warning" in warned.stdout and RUFF_SETTINGS in warned.stdout
    repo.commit("extend", {"pyproject.toml": EXTENDS})
    quiet = _validate(repo)
    assert quiet.returncode == 0, quiet.stdout + quiet.stderr
    assert RUFF_SETTINGS not in quiet.stdout


# --- `pkit software-engineering check --json` (ADR-097 point 7) ------------------------------

SOFTWARE_ENGINEERING_CHECK = Contract(
    name="pkit software-engineering check --json",
    version=1,
    forms={
        "answer": Form(
            keys={
                "schema_version": "int",
                "passed": "bool",
                "base": "object|null",
                "base.ref": "str",
                "base.tip": "str",
                "base.fork": "str|null",
                "head": "object|null",
                "head.commit": "str|null",
                "head.named": "str|null",
                "bundles": "list",
                "bundles[]": "object",
                "bundles[].id": "str",
                "bundles[].origin": "str",
                "bundles[].files": "list",
                "bundles[].files[]": "str",
                "bundles[].base_files": "list",
                "bundles[].base_files[]": "str",
                "bundles[].ran": "bool",
                "bundles[].environment": "str|null",
                "findings": "list",
                "findings[]": "object",
                "findings[].bundle": "str|null",
                "findings[].tool": "str|null",
                "findings[].rule": "str",
                "findings[].file": "str|null",
                "findings[].line": "int|null",
                "findings[].message": "str",
                "findings[].standing": "str",
                "findings[].measure": "str",
                "findings[].limit": "int|float",
                "findings[].value": "int|float",
                "findings[].item": "str",
                "lines": "list",
                "lines[]": "object",
                "lines[].bundle": "str",
                "lines[].tool": "str",
                "lines[].text": "str",
                "lines[].place": "str",
            }
        )
    },
    sets={"findings[].standing": frozenset({"new", "held", "reported"})},
)


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_the_checks_document_holds_its_contract(
    make_adopter_repo: MakeAdopterRepo, ruff_environment: Path
) -> None:
    """A run with a bundle's finding, a file no bundle covers and settings that fall short,
    a run with an item over its limit, and a run whose base cannot be read."""
    repo = make_adopter_repo(capabilities=CAPABILITIES)
    _committed(repo, {"pyproject.toml": "[tool.ruff.lint]\nselect = ['F']\n"})
    repo.write({"src/bad.py": "import os\n", "notes.md": "x\n"})
    _, ran, _ = run_check(repo, environment=ruff_environment)
    _, unread, _ = run_check(repo, "--base", "refs/heads/nowhere", environment=ruff_environment)
    limited = EXTENDS + "\n[tool.software-engineering-python]\nfile-lines = 1\n"
    repo.commit("limited", {"pyproject.toml": limited, "src/bad.py": "x = 1\n"})
    repo.write({"src/bad.py": "x = 1\ny = 2\n"})
    _, sized, _ = run_check(repo, environment=ruff_environment)
    assert any(f.get("measure") == "file-lines" for f in sized["findings"]), sized
    (report,) = load("software-engineering", "report")
    check(
        SOFTWARE_ENGINEERING_CHECK,
        {"answer": [ran, unread, sized]},
        enumerations={"findings[].standing": (report.NEW, report.HELD, report.REPORTED)},
    )


#: The contracts of each software-engineering command that prints a document for a
#: program, by the command's words.


# --- the floor at project-management's landing (DEC-005 point 2; pm DEC-089) ------------------

LANDING_POINT = "pkit::work-tracking:landing-checks"
PM = REPO_ROOT / ".pkit" / "capabilities" / "project-management"


def _landing_schema() -> dict[str, Any]:
    return json.loads((PM / "schemas" / "landing-checks.schema.json").read_text(encoding="utf-8"))


def _landing_answer_errors(answer: Any) -> list[Any]:
    schema = _landing_schema()
    validator = Draft202012Validator({"$defs": schema["$defs"], "$ref": "#/$defs/answer"})
    return list(validator.iter_errors(answer))


def test_software_engineering_fills_the_landing_point_with_the_floors_check() -> None:
    package = _package(SE)
    (contribution,) = package["connections"]["extensions"]["contributes"]
    assert (contribution["point"], contribution["schema_version"]) == (LANDING_POINT, 1)
    (entry,) = contribution["value"]
    assert (entry["id"], entry["command"]) == ("software-engineering.floor", "landing-check")
    assert entry["bound"] > 2 * _python_bundle()["bound"]
    assert list(Draft202012Validator(_landing_schema()).iter_errors([entry])) == []
    command = package["commands"]["landing-check"]
    assert (command["script"], command["query-contract"]) == ("scripts/landing-check.py", True)
    # software-engineering requires project-management, which defines the point.
    assert [c["name"] for c in package["requires_capabilities"]] == ["project-management"]


def _landing_in_process(repo: AdopterRepo, data: str) -> subprocess.CompletedProcess[str]:
    script, backbone = load(repo.root / SE_REL / "scripts", "landing-check.py", "backbone")
    with pytest.MonkeyPatch.context() as patched:
        route_pkit(patched, backbone)
        patched.setattr(sys, "stdin", io.StringIO(data))
        return run_main(script, "--json", cwd=repo.root, env={"PKIT_OFFLINE": None})


def test_the_landing_check_answers_in_the_points_form_on_two_commits(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    """With no bundle installed, the floor reports each file the head touches against the
    base's tip as covered by none, and the command answers with exit 0."""
    repo = make_adopter_repo(capabilities=CAPABILITIES[:2])
    _committed(repo, {"README.md": "# R\n"})
    base = repo.head()
    head = repo.commit("head", {"src/a.py": "import os\n", "README.md": "# R2\n"})
    repo.git("reset", "--hard", base)
    result = _landing_in_process(repo, json.dumps({"base": base, "head": head}))
    assert result.returncode == 0, result.stdout + result.stderr
    answer = json.loads(result.stdout)
    assert _landing_answer_errors(answer) == []
    assert [(f["part"], f["file"], f["rule"], f["standing"]) for f in answer["findings"]] == [
        (None, "README.md", "uncovered", "reported"),
        (None, "src/a.py", "uncovered", "reported"),
    ]


def test_a_base_the_landing_check_cannot_read_is_a_failing_finding_and_still_an_answer(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    repo = make_adopter_repo(capabilities=CAPABILITIES[:2])
    _committed(repo, {"README.md": "# R\n"})
    head = repo.head()
    result = _landing_in_process(repo, json.dumps({"base": "f" * 40, "head": head}))
    assert result.returncode == 0, result.stdout + result.stderr
    answer = json.loads(result.stdout)
    assert _landing_answer_errors(answer) == []
    (finding,) = answer["findings"]
    assert (finding["rule"], finding["standing"], finding["file"]) == ("unreadable", "new", None)


@pytest.mark.parametrize(
    "data",
    ["", "[]", json.dumps({"base": "abc", "head": "a" * 40}), json.dumps({"head": "a" * 40})],
)
def test_input_the_landing_check_cannot_read_is_no_answer(
    make_adopter_repo: MakeAdopterRepo, data: str
) -> None:
    repo = make_adopter_repo(capabilities=CAPABILITIES[:2])
    result = _landing_in_process(repo, data)
    assert result.returncode == 2
    assert result.stdout == ""


@pytest.mark.process(
    "the landing entry runs through `pkit connections run`, which starts its command, which "
    "runs each bundle through the means again: a nesting the in-process start does not model"
)
@pytest.mark.usefixtures("pkit_on_path")
def test_the_floors_landing_entry_runs_through_the_means_and_finds_what_the_head_added(
    python_project: AdopterRepo, ruff_environment: Path
) -> None:
    base = python_project.head()
    head = python_project.commit("head", {"src/bad.py": "import os\n"})
    python_project.git("reset", "--hard", base)
    env = {**os.environ, "VIRTUAL_ENV": str(ruff_environment)}
    env.pop("PKIT_OFFLINE", None)
    proc = subprocess.run(
        ["pkit", "connections", "run", LANDING_POINT, "software-engineering.floor"],
        cwd=python_project.root,
        input=json.dumps({"base": base, "head": head}),
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    envelope = json.loads(proc.stdout)
    assert envelope["ending"] == "answered", (envelope, proc.stderr)
    answer = json.loads(envelope["output"])
    assert _landing_answer_errors(answer) == []
    assert [
        (f["part"], f["tool"], f["rule"], f["file"], f["line"], f["standing"])
        for f in answer["findings"]
    ] == [("python", "ruff", "F401", "src/bad.py", 1, "new")]
    runs = python_project.root / ".agent-workspace" / "software-engineering" / "check-runs"
    assert not runs.exists() or list(runs.iterdir()) == []


# --- `pkit software-engineering landing-check` (ADR-097 point 7) -----------------------------

#: The answer of project-management's point for checks at the landing, as the floor's
#: entry prints it. It carries no `schema_version`: the point's version covers it.
LANDING_CHECK = Contract(
    name="pkit software-engineering landing-check",
    forms={
        "answer": Form(
            keys={
                "findings": "list",
                "findings[]": "object",
                "findings[].part": "str|null",
                "findings[].tool": "str|null",
                "findings[].rule": "str",
                "findings[].file": "str|null",
                "findings[].line": "int|null",
                "findings[].message": "str",
                "findings[].standing": "str",
            }
        )
    },
    sets={"findings[].standing": frozenset({"new", "held", "reported"})},
)


def test_the_landing_checks_answer_holds_its_contract(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    """An answer reporting the touched files, and one on a base it cannot read."""
    repo = make_adopter_repo(capabilities=CAPABILITIES[:2])
    _committed(repo, {"README.md": "# R\n"})
    base = repo.head()
    head = repo.commit("head", {"src/a.py": "import os\n"})
    reported = _landing_in_process(repo, json.dumps({"base": base, "head": head}))
    unread = _landing_in_process(repo, json.dumps({"base": "f" * 40, "head": head}))
    (report,) = load("software-engineering", "report")
    check(
        LANDING_CHECK,
        {"answer": [json.loads(reported.stdout), json.loads(unread.stdout)]},
        enumerations={"findings[].standing": (report.NEW, report.HELD, report.REPORTED)},
    )


# --- `pkit software-engineering read-floor` (ADR-097 point 7) --------------------------------

#: The floor's project file answered as JSON. It carries no `schema_version` of its own:
#: the file's content under `floor` is a payload that keeps the file's own contract, its
#: companion schema and the version it carries (ADR-097 point 2, "A payload keeps its
#: owner's contract").
READ_FLOOR = Contract(
    name="pkit software-engineering read-floor --json",
    forms={
        "floor": Form(keys={"floor": ANY}),
        "problem": Form(keys={"problem": "str"}),
    },
    payloads=frozenset({"floor"}),
)


def _read_floor_in_process(text: bytes) -> subprocess.CompletedProcess[str]:
    (script,) = load("software-engineering", "read-floor.py")
    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(text), encoding="utf-8"))
        return run_main(script, "--json")


def test_the_read_floors_answer_holds_its_contract() -> None:
    """A file that reads, an empty one, and one that cannot be read: not YAML, a value JSON
    does not hold, and text that is not UTF-8."""
    read = [
        b"schema_version: 1\nbounds:\n  - {bundle: python, seconds: 900, reason: slow}\n",
        b"",
    ]
    unread = [b"exclusions: [\n", b"schema_version: 1\nreason: 2026-12-02\n", b"\xff\xfe"]
    printed: dict[str, list[Any]] = {}
    for form, texts in (("floor", read), ("problem", unread)):
        for text in texts:
            result = _read_floor_in_process(text)
            assert result.returncode == 0, result.stdout + result.stderr
            printed.setdefault(form, []).append(json.loads(result.stdout))
    check(READ_FLOOR, printed)


CONTRACTS: Mapping[str, tuple[Contract, ...]] = {
    "software-engineering check": (SOFTWARE_ENGINEERING_CHECK,),
    "software-engineering landing-check": (LANDING_CHECK,),
    "software-engineering read-floor": (READ_FLOOR,),
}
