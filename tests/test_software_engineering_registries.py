"""What the check of libraries asks through software-engineering's slots (#4137;
software-engineering DEC-016 point 3): the slot of readers of registries,
`pkit::code-checks:registries`, which accepts commands that read over the network and admits
no project's own file, Python's entry of it, and the request a bundle's command may answer
for the packages the project's files name.

An adopter with the capabilities installed asks each through the backbone's means, as the
check does. No test reaches the network: the reader's sources are behind a proxy nobody
answers at.
"""

from __future__ import annotations

import json
import socket
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner
from jsonschema import Draft202012Validator
from ruamel.yaml import YAML

from project_kit.cli import main
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.software_engineering_floor_support import python_environment

REPO_ROOT = Path(__file__).resolve().parent.parent
SE = REPO_ROOT / ".pkit" / "capabilities" / "software-engineering"
PY = REPO_ROOT / ".pkit" / "capabilities" / "software-engineering-python"
BUNDLES = "pkit::code-checks:bundles"
REGISTRIES = "pkit::code-checks:registries"
FILLER = "docs/pkit/fillers/pkit/code-checks/registries.yaml"
CAPABILITIES = ("project-management", "software-engineering", "software-engineering-python")
MEANS = "the means starts the entry's command with the input on its standard input"


def _schema(name: str) -> dict[str, Any]:
    return json.loads((SE / "schemas" / name).read_text(encoding="utf-8"))


def _python_entry() -> dict[str, Any]:
    package = YAML(typ="safe").load((PY / "package.yaml").read_text(encoding="utf-8"))
    contributed = package["connections"]["extensions"]["contributes"]
    ((entry,),) = [c["value"] for c in contributed if c["point"] == REGISTRIES]
    return entry


def _resolve(point: str) -> dict[str, Any]:
    result = CliRunner().invoke(main, ["connections", "resolve", point, "--json"])
    return json.loads(result.stdout)


def _run(point: str, entry: str, data: dict[str, Any]) -> dict[str, Any]:
    result = CliRunner().invoke(main, ["connections", "run", point, entry], input=json.dumps(data))
    return json.loads(result.stdout)


@pytest.fixture
def adopter(make_adopter_repo: MakeAdopterRepo, monkeypatch: pytest.MonkeyPatch) -> AdopterRepo:
    monkeypatch.delenv("PKIT_OFFLINE", raising=False)
    return make_adopter_repo(capabilities=CAPABILITIES)


# --- the slot -------------------------------------------------------------------------------


@pytest.mark.usefixtures("adopter")
def test_the_slot_accepts_pythons_reader_which_reads_over_the_network() -> None:
    point = _resolve(REGISTRIES)
    assert point["resolved"] is True
    assert point["networked"] == {"person_decision": True}
    (entry,) = point["entries"]
    assert (entry["id"], entry["networked"]) == ("python", True)
    # The entry's id is the bundle's whose command names the project's packages.
    assert "python" in [bundle["id"] for bundle in _resolve(BUNDLES)["entries"]]


def test_an_entry_naming_a_projects_own_file_is_refused(adopter: AdopterRepo) -> None:
    script = adopter.root / "checks" / "own.py"
    script.parent.mkdir()
    script.write_text("#!/usr/bin/env python3\nprint('{\"packages\": []}')\n", encoding="utf-8")
    script.chmod(0o755)
    named = {k: v for k, v in _python_entry().items() if k != "command"}
    own = {**named, "id": "own", "file": "checks/own.py", "query-contract": "networked"}
    adopter.write({FILLER: json.dumps({"schema_version": 1, "value": [own]})})
    adopter.git("add", "--", "checks/own.py", FILLER)
    envelope = _run(REGISTRIES, "own", {"packages": [], "downloads": False})
    assert (envelope["ending"], envelope["refusal"]) == ("refused", "entry-set-aside")
    assert "own" not in [entry["id"] for entry in _resolve(REGISTRIES)["entries"]]


def test_with_no_language_installed_nobody_reads_a_registry(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    make_adopter_repo(capabilities=CAPABILITIES[:2])
    point = _resolve(REGISTRIES)
    assert (point["resolved"], point["outcome"]) == (False, "unfilled")


# --- Python's reader, through the means -----------------------------------------------------


@pytest.mark.process(MEANS)
@pytest.mark.usefixtures("adopter")
def test_the_means_runs_pythons_reader_and_its_answer_is_the_schemas() -> None:
    envelope = _run(REGISTRIES, "python", {"packages": [], "downloads": False})
    assert (envelope["ending"], envelope["read"]["networked"]) == ("answered", True)
    assert json.loads(envelope["output"]) == {"packages": []}


@pytest.mark.process(MEANS)
@pytest.mark.usefixtures("adopter")
def test_a_source_that_cannot_be_reached_is_no_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    with socket.socket() as unheard:
        # A port bound and never listened on: a proxy nobody answers at.
        unheard.bind(("127.0.0.1", 0))
        proxy = f"http://127.0.0.1:{unheard.getsockname()[1]}"
        for name in ("https_proxy", "HTTPS_PROXY"):
            monkeypatch.setenv(name, proxy)
        for name in ("no_proxy", "NO_PROXY"):
            monkeypatch.delenv(name, raising=False)
        asked = {"packages": [{"name": "pendulum", "version": "3.0.0"}], "downloads": False}
        envelope = _run(REGISTRIES, "python", asked)
    assert (envelope["ending"], envelope["output"]) == ("exited", None)
    assert "pypi.org" in envelope["stderr_tail"]
    assert "cannot be reached" in envelope["stderr_tail"]


# --- the bundle's request, through the means ------------------------------------------------

PYPROJECT = """\
[project]
name = "calendar-app"
version = "1.0"
dependencies = ["pendulum>=3"]
"""

UV_LOCK = """\
version = 1

[[package]]
name = "calendar-app"
version = "1.0"
source = { editable = "." }
dependencies = [{ name = "pendulum" }]

[[package]]
name = "pendulum"
version = "3.0.0"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/p.tar.gz", hash = "sha256:aa", size = 1 }
"""


@pytest.mark.process(MEANS)
def test_pythons_bundle_answers_for_the_dependencies_with_no_network(
    adopter: AdopterRepo, tmp_path: Path
) -> None:
    adopter.write({"pyproject.toml": PYPROJECT, "uv.lock": UV_LOCK})
    asked = {
        "side": "head",
        "tree": str(adopter.root),
        "checkouts": [str(adopter.root)],
        "files": [],
        "environment": str(python_environment(tmp_path / "environment")),
        "ask": "dependencies",
    }
    schema = _schema("code-checks-bundles.schema.json")
    Draft202012Validator({**schema, "$ref": "#/$defs/input", "type": "object"}).validate(asked)
    envelope = _run(BUNDLES, "python", asked)
    # The command declares the offline contract, so the means marks its run offline.
    assert (envelope["ending"], envelope["read"]["networked"]) == ("answered", False)
    printed = json.loads(envelope["output"])
    form = {"$schema": schema["$schema"], "$defs": schema["$defs"]}
    Draft202012Validator({**form, "$ref": "#/$defs/dependencies-answer"}).validate(printed)
    found = printed["dependencies"]
    project = [d for d in found["direct"] if d["file"] == "pyproject.toml"]
    assert [(d["package"], d["purpose"], d["lock"]) for d in project] == [
        ("pendulum", "code", "uv.lock")
    ]
    assert [(p["package"], p["version"]) for p in found["locked"]] == [("pendulum", "3.0.0")]
    # The environment does not hold it, so its plugins are not known, and the answer says so.
    assert [p["package"] for p in found["plugins_unknown"]] == ["pendulum"]
