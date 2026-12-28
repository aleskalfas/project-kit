"""The packages a Python project's files name and lock, as software-engineering-python's bundle
answers for them (#4137; software-engineering DEC-016 point 3): what `pyproject.toml` and a
script's own block declare and what for, what the locks of uv, Poetry and PDM pin and from
where, the packages the check tools and tests run, the plugins those tools would load, and
what the answer could not read, which it names.

Each test asks the request's own answer, in this process, of a tree it lays out. An
environment is a folder of records, read by this interpreter as the project's.
"""

from __future__ import annotations

from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.adopter_repo import GitRepo
from tests.in_process import load
from tests.software_engineering_floor_support import python_environment, site_packages

RECORDS = "the bundle reads the environment's records on the project's own interpreter"
PYPI = {"kind": "registry", "address": "https://pypi.org/simple"}


def _modules() -> tuple[ModuleType, ...]:
    return load("software-engineering-python", "dependencies", "tools", "toml_texts")


def _ask(tree: Path, files: dict[str, str], environment: Path | None = None) -> dict[str, Any]:
    dependencies, tools, _ = _modules()
    for name, text in files.items():
        (tree / name).parent.mkdir(parents=True, exist_ok=True)
        (tree / name).write_text(text, encoding="utf-8")
    data = {"tree": str(tree), "checkouts": [], "environment": None}
    if environment is not None:
        data["environment"] = str(environment)
    return dependencies.answer(data, tools.located(data, tree))["dependencies"]


def _direct(found: dict[str, Any]) -> set[tuple[str, str, str | None]]:
    return {(d["name"], d["purpose"], d["lock"]) for d in found["direct"]}


def _of_checks(found: dict[str, Any]) -> set[str]:
    return {p["package"] for p in found["locked"] if p["checks"]}


def _package(found: dict[str, Any], name: str) -> dict[str, Any]:
    (package,) = [p for p in found["locked"] if p["package"] == name]
    return package


def _uv(name: str, *brings: str, source: str = 'registry = "https://pypi.org/simple"') -> str:
    named = ", ".join(f'{{ name = "{b}" }}' for b in brings)
    return (
        f'[[package]]\nname = "{name}"\nversion = "1.0"\nsource = {{ {source} }}\n'
        f'dependencies = [{named}]\nwheels = [{{ url = "https://x/{name}.whl", '
        f'hash = "sha256:{name}" }}]\n\n'
    )


# --- what the files declare -----------------------------------------------------------------


def test_each_package_a_project_declares_is_given_with_what_it_is_for(tmp_path: Path) -> None:
    pyproject = """
[build-system]
requires = ["hatchling>=1"]
[project]
name = "App"
dependencies = ["PyYAML>=6; python_version > '3.9'", "httpx[http2] @ https://x/httpx.whl"]
[project.optional-dependencies]
excel = ["openpyxl"]
test = ["respx"]
[dependency-groups]
dev = ["pytest>=8", {include-group = "docs"}]
docs = ["mkdocs", "app[excel]"]
[tool.uv]
dev-dependencies = ["ipdb"]
[tool.pdm.dev-dependencies]
lint = ["ruff"]
"""
    found = _ask(tmp_path, {"pyproject.toml": pyproject})
    assert {(d["name"], d["purpose"]) for d in found["direct"]} == {
        ("hatchling", "build"),
        ("PyYAML", "code"),
        ("httpx", "code"),
        ("openpyxl", "code"),
        ("respx", "checks"),
        ("pytest", "checks"),
        ("mkdocs", "checks"),
        ("ipdb", "checks"),
        ("ruff", "checks"),
    }
    # The registry's one form of the name, beside the name as the file writes it.
    assert {d["package"] for d in found["direct"] if d["name"] == "PyYAML"} == {"pyyaml"}
    assert {d["lock"] for d in found["direct"]} == {None}


def test_a_package_of_the_projects_own_repository_is_no_dependency(tmp_path: Path) -> None:
    lock = (
        "version = 1\n\n"
        + _uv("app", "lib", "httpx", source='virtual = "."')
        + _uv("lib", "attrs", source='editable = "packages/lib"')
        + _uv("vendored", source='path = "vendor/vendored.whl"')
        + _uv("outside", source='directory = "../outside"')
        + _uv("httpx")
        + _uv("attrs")
    )
    member = '[project]\nname = "lib"\ndependencies = ["attrs"]\n'
    app = (
        '[project]\nname = "app"\ndependencies = ["lib", "httpx"]\n'
        "[tool.uv.sources]\nlib = { workspace = true }\n"
    )
    files = {"uv.lock": lock, "pyproject.toml": app, "packages/lib/pyproject.toml": member}
    found = _ask(tmp_path, files)
    # The workspace's lock pins what its member declares.
    assert _direct(found) == {("httpx", "code", "uv.lock"), ("attrs", "code", "uv.lock")}
    assert {p["package"]: p["source"]["kind"] for p in found["locked"]} == {
        "vendored": "path",
        "outside": "path",
        "httpx": "registry",
        "attrs": "registry",
    }


OWN_LIB = (
    "version = 1\n\n"
    + _uv("app", source='virtual = "."')
    + _uv("lib", source='editable = "libs/lib"')
)
BY_PATH = '[tool.uv.sources]\nlib = { path = "libs/lib" }\n'
BY_TWO_SOURCES = """[tool.uv.sources]
lib = [
  { path = "libs/lib", marker = "os_name == 'nt'" },
  { git = "https://example.org/lib", marker = "os_name != 'nt'" },
]
"""

#: What a project asks of `lib`, what its file says beside that, and whether each source the file
#: gives is then the folder the lock holds `lib` in.
TAKEN = {
    "path": ("lib", BY_PATH, True),
    "path-as-written": ("lib", BY_PATH.replace("libs/lib", "./libs/lib/"), True),
    "workspace": (
        "lib",
        '[tool.uv.workspace]\nmembers = ["libs/*"]\n'
        "[tool.uv.sources]\nLib = { workspace = true }\n",
        True,
    ),
    "overridden-by-name": (
        "lib",
        BY_PATH + '[tool.uv]\noverride-dependencies = ["lib>=1"]\n',
        True,
    ),
    "another-overridden": (
        "lib",
        BY_PATH + '[tool.uv]\noverride-dependencies = ["httpx>=1"]\n',
        True,
    ),
    "name-alone": ("lib", "", False),
    "address": ("lib @ https://example.org/lib.whl", "", False),
    "address-on-disk": ("lib @ file:///${PROJECT_ROOT}/libs/lib", BY_PATH, False),
    # uv takes the index over the address.
    "address-on-disk-beside-an-index": (
        "lib @ file:///${PROJECT_ROOT}/libs/lib",
        '[tool.uv.sources]\nlib = { index = "other" }\n'
        '[[tool.uv.index]]\nname = "other"\nurl = "https://index.example/simple"\n',
        False,
    ),
    "wheel": ("lib", BY_PATH.replace("libs/lib", "wheels/lib.whl"), False),
    "outside": ("lib", BY_PATH.replace("libs/lib", "../libs/lib"), False),
    "whole-path": ("lib", BY_PATH.replace("libs/lib", "/elsewhere/lib"), False),
    "marker": ("lib", BY_PATH.replace(" }", ", marker = \"os_name == 'nt'\" }"), False),
    "malformed-address": ("lib", '[tool.uv.sources]\nlib = { git = "https://[x/lib" }\n', False),
    "two-sources": ("lib", BY_TWO_SOURCES, False),
    "no-sources": ("lib", BY_PATH + "[tool.uv]\nno-sources = true\n", False),
    "no-source-of-it": ("lib", BY_PATH + '[tool.uv]\nno-sources-package = ["Lib"]\n', False),
    "overridden": (
        "lib",
        BY_PATH + '[tool.uv]\noverride-dependencies = ["lib @ https://x/lib.whl"]\n',
        False,
    ),
    "unreadable": ("lib @", BY_PATH, False),
}


@pytest.mark.parametrize(("asked", "beside", "own"), TAKEN.values(), ids=TAKEN)
def test_a_package_is_the_projects_own_only_where_its_file_takes_it_from_there(
    tmp_path: Path, asked: str, beside: str, own: bool
) -> None:
    files = {
        "pyproject.toml": f'[project]\nname = "app"\ndependencies = ["{asked}"]\n{beside}',
        "libs/lib/pyproject.toml": '[project]\nname = "lib"\n',
        "uv.lock": OWN_LIB,
    }
    found = _ask(tmp_path, files)
    assert _direct(found) == (set() if own else {("lib", "code", None)})


GROUP = '[dependency-groups]\ndev = ["lib"]\n'
EXTRA = '[project.optional-dependencies]\nx = ["lib"]\n'
APP = '[project]\nname = "app"\n'


def _limited_to(limit: str) -> str:
    return BY_PATH.replace(" }", f", {limit} }}")


#: What a file holds beside a source limited to a group or an extra, and whether `lib` is then the
#: project's own: only where each requirement for it stands in that group or extra alone.
LIMITED = {
    "its-group": (APP + GROUP, 'group = "dev"', True),
    "its-group-spelled-otherwise": (APP + GROUP, 'group = "Dev"', True),
    "its-extra": (APP + EXTRA, 'extra = "x"', True),
    "uvs-own-group": (APP + '[tool.uv]\ndev-dependencies = ["lib"]\n', 'group = "dev"', True),
    "another-group": (APP + GROUP, 'group = "docs"', False),
    "an-extra-of-its-groups-name": (APP + GROUP, 'extra = "dev"', False),
    "beside-no-group": (APP + 'dependencies = ["lib"]\n' + GROUP, 'group = "dev"', False),
    "beside-a-build": (
        APP + GROUP + '[build-system]\nrequires = ["lib"]\n',
        'group = "dev"',
        False,
    ),
    # Where the two groups conflict, uv takes what the including one asks for from an index.
    "group-another-includes": (
        APP + GROUP + 'all = [{ include-group = "dev" }]\n',
        'group = "dev"',
        False,
    ),
    "overridden": (
        APP + GROUP + '[tool.uv]\noverride-dependencies = ["lib>=1"]\n',
        'group = "dev"',
        False,
    ),
    # uv tells no groups apart in a workspace's root that is no project.
    "no-project": (GROUP + "[tool.uv.workspace]\nmembers = []\n", 'group = "dev"', False),
}


@pytest.mark.parametrize(("tables", "limit", "own"), LIMITED.values(), ids=LIMITED)
def test_a_source_limited_to_a_group_or_an_extra_counts_for_that_one_alone(
    tmp_path: Path, tables: str, limit: str, own: bool
) -> None:
    files = {"pyproject.toml": tables + _limited_to(limit), "uv.lock": OWN_LIB}
    assert {name for name, _, _ in _direct(_ask(tmp_path, files))} == (set() if own else {"lib"})


def test_a_marker_in_a_package_a_build_or_a_script_takes_leaves_both_the_projects_own(
    tmp_path: Path,
) -> None:
    script = '# /// script\n# dependencies = ["lib"]\n# [tool.uv.sources]\n'
    files = {
        "pyproject.toml": f'{APP}[build-system]\nrequires = ["lib"]\n{BY_PATH}',
        "tool.py": script + '# lib = { path = "libs/lib" }\n# ///\n',
        "libs/lib/pyproject.toml": '[project]\nname = "lib"\n'
        "dependencies = [\"other; sys_platform == 'linux'\"]\n"
        '[tool.uv.sources]\nother = { path = "../other" }\n',
        "uv.lock": OWN_LIB + _uv("other", source='directory = "libs/other"'),
    }
    assert _ask(tmp_path, files)["direct"] == []


def _with_lib_in(file: str) -> str:
    """What `file`, a lock of Poetry's or PDM's, holds of a `lib` of the project's own."""
    if file == "pdm.lock":
        held = 'path = "./libs/lib"\n[metadata]\nlock_version = "4.5.0"\n'
    else:
        held = (
            '[package.source]\ntype = "directory"\nurl = "libs/lib"\n'
            '[metadata]\nlock-version = "2.1"\n'
        )
    return f'[[package]]\nname = "lib"\nversion = "1.0"\n{held}'


IN_POETRY = "[tool.poetry.dependencies]\nlib = {given}\n"
STANDARD = '[project]\ndependencies = ["{asked}"]\n'
ON_DISK = STANDARD.format(asked="lib @ file:///${PROJECT_ROOT}/libs/lib")
ELSEWHERE = {
    "poetry-path": ("poetry.lock", IN_POETRY.format(given='{ path = "libs/lib" }'), True),
    "poetry-git": ("poetry.lock", IN_POETRY.format(given='{ git = "https://x/lib" }'), False),
    "poetry-version": ("poetry.lock", IN_POETRY.format(given='"^1.0"'), False),
    "poetry-two": (
        "poetry.lock",
        IN_POETRY.format(given='[{ path = "libs/lib" }, { git = "https://x/lib" }]'),
        False,
    ),
    "poetry-standard": (
        "poetry.lock",
        STANDARD.format(asked="lib") + IN_POETRY.format(given='{ path = "libs/lib" }'),
        True,
    ),
    "poetry-standard-address": (
        "poetry.lock",
        STANDARD.format(asked="lib @ git+https://x/lib"),
        False,
    ),
    "pdm-path": ("pdm.lock", ON_DISK, True),
    "pdm-name": ("pdm.lock", STANDARD.format(asked="lib"), False),
    "pdm-address": ("pdm.lock", STANDARD.format(asked="lib @ git+https://x/lib"), False),
    "pdm-whole-path": (
        "pdm.lock",
        STANDARD.format(asked="lib @ file:///elsewhere/lib"),
        False,
    ),
    "pdm-overridden": (
        "pdm.lock",
        ON_DISK + '[tool.pdm.resolution.overrides]\nLib = "https://x/lib.whl"\n',
        False,
    ),
}


@pytest.mark.parametrize(("lock", "pyproject", "own"), ELSEWHERE.values(), ids=ELSEWHERE)
def test_poetrys_and_pdms_files_say_whether_a_package_is_the_projects_own(
    tmp_path: Path, lock: str, pyproject: str, own: bool
) -> None:
    found = _ask(tmp_path, {"pyproject.toml": pyproject, lock: _with_lib_in(lock)})
    assert {name for name, _, _ in _direct(found)} == (set() if own else {"lib"})


def test_a_script_takes_a_package_from_where_its_own_block_says(tmp_path: Path) -> None:
    script = '# /// script\n# dependencies = ["lib"]\n{source}# ///\n'
    source = '# [tool.uv.sources]\n# lib = {{ path = "{path}" }}\n'
    app = '[project]\nname = "app"\ndependencies = ["lib"]\n' + BY_PATH
    files = {
        "pyproject.toml": app,
        "uv.lock": OWN_LIB,
        "own.py": script.format(source=source.format(path="libs/lib")),
        "other.py": script.format(source=""),
    }
    direct = _ask(tmp_path, files)["direct"]
    assert [(d["file"], d["package"]) for d in direct] == [("other.py", "lib")]


def test_each_declaration_gives_what_the_files_above_it_say(tmp_path: Path) -> None:
    index = 'index-url = "https://{}/simple"\n'
    member = '[project]\nname = "lib"\ndependencies = ["attrs"]\n'
    root = f'[tool.uv]\n{index.format("root")}[tool.uv.workspace]\nmembers = ["libs/*"]\n'
    files = {
        "pyproject.toml": root,
        "uv.toml": index.format("settings"),
        "libs/lib/pyproject.toml": member,
        "other/uv.toml": index.format("other"),
    }
    (direct,) = _ask(tmp_path, files)["direct"]
    named = '{{"index-url": "https://{}/simple"}}'
    said = [
        f'"{at}": {named.format(host)}'
        for at, host in (("pyproject.toml", "root"), ("uv.toml", "settings"))
    ]
    assert direct["requirement"] == f"attrs, under {{{', '.join(said)}}}"


def test_each_declaration_gives_what_its_file_asks_for_and_from_where(tmp_path: Path) -> None:
    pyproject = """
[build-system]
requires = ["hatchling>=1"]
[project]
dependencies = ["httpx >=0.27 ; python_version > '3.9'"]
[tool.uv]
extra-index-url = ["https://index.example/simple"]
[tool.uv.sources]
Hatchling = { git = "https://example.org/h" }
"""
    poetry = '[tool.poetry.dependencies]\nrich = { version = "^13", source = "own" }\n'
    found = _ask(tmp_path, {"pyproject.toml": pyproject, "app/pyproject.toml": poetry})
    asked = {d["package"]: d.get("requirement") for d in found["direct"]}
    index = '"extra-index-url": ["https://index.example/simple"]'
    own = '"sources.Hatchling": {"git": "https://example.org/h"}'
    assert asked == {
        "hatchling": f"hatchling>=1, under {{{index}, {own}}}",
        "httpx": f"httpx >=0.27 ; python_version > '3.9', under {{{index}}}",
        "rich": 'rich = {"source": "own", "version": "^13"}',
    }


def test_no_lock_pins_what_a_build_or_a_script_installs(tmp_path: Path) -> None:
    script = '# /// script\n# requires-python = ">=3.11"\n# dependencies = ["rich"]\n# ///\n'
    files = {
        "pyproject.toml": '[build-system]\nrequires = ["rich"]\n',
        "uv.lock": "version = 1\n\n" + _uv("rich"),
        "tools/show.py": script,
    }
    assert _direct(_ask(tmp_path, files)) == {("rich", "build", None), ("rich", "script", None)}


# --- what the locks pin ---------------------------------------------------------------------


def test_uvs_lock_gives_where_each_package_comes_from_and_its_digests(tmp_path: Path) -> None:
    lock = (
        "version = 1\n\n"
        + _uv("a", source='registry = "https://pypi.org/simple/"')
        + _uv("b", source='registry = "https://index.example/simple"')
        + _uv("c", source='git = "https://example.org/c?rev=1#abc"')
        + '[[package]]\nname = "d"\nversion = "1.0"\n'
        'source = { registry = "https://pypi.org/simple" }\n'
        'sdist = { url = "https://x/d.tar.gz", hash = "sha256:d" }\n'
        'wheels = [{ url = "https://x/d.whl" }]\n'
    )
    found = _ask(tmp_path, {"uv.lock": lock})
    assert _package(found, "a")["source"] == PYPI
    assert _package(found, "a")["digests"] == ["sha256:a"]
    assert _package(found, "b")["source"]["address"] == "https://index.example/simple"
    assert _package(found, "c")["source"]["kind"] == "git"
    # One file with no digest leaves the package's files unproved, so none is given.
    assert _package(found, "d")["digests"] is None


def test_the_packages_a_check_tool_brings_in_are_the_checks(tmp_path: Path) -> None:
    lock = "version = 1\n\n" + "".join(
        [
            _uv("httpx", "idna"),
            _uv("idna"),
            _uv("inline-snapshot", "rich"),
            _uv("rich", "pygments"),
            _uv("pygments"),
            _uv("mypy", "typing-extensions"),
            _uv("typing-extensions"),
        ]
    )
    # A check tool declared for the project's code is one all the same, by its name.
    pyproject = (
        '[project]\nname = "app"\ndependencies = ["httpx", "rich", "mypy"]\n'
        '[dependency-groups]\ndev = ["inline-snapshot"]\n'
    )
    found = _ask(tmp_path, {"uv.lock": lock, "pyproject.toml": pyproject})
    assert _of_checks(found) == {
        "inline-snapshot",
        "rich",
        "pygments",
        "mypy",
        "typing-extensions",
    }


@pytest.mark.parametrize(
    "files",
    [
        {},
        {"pyproject.toml": "[project\n"},
        {
            "pyproject.toml": '[project]\nname = "app"\n',
            "lib/pyproject.toml": "[dependency-groups]\ndev = [1]\n",
        },
    ],
    ids=["no-project", "unread-project", "unread-member"],
)
def test_every_locked_package_is_the_checks_where_nothing_says_otherwise(
    tmp_path: Path, files: dict[str, str]
) -> None:
    lock = "version = 1\n\n" + _uv("lib", source='editable = "lib"') + _uv("inline-snapshot")
    assert _of_checks(_ask(tmp_path, {"uv.lock": lock, **files})) == {"inline-snapshot"}


def test_poetrys_files_are_read(tmp_path: Path) -> None:
    pyproject = """
[tool.poetry]
name = "app"
[tool.poetry.dependencies]
python = "^3.11"
httpx = "^0.27"
lib = { path = "lib", develop = true }
[tool.poetry.group.test.dependencies]
pytest = "*"
"""
    lock = """
[[package]]
name = "httpx"
version = "0.27.0"
files = [{ file = "httpx.whl", hash = "sha256:h" }]

[[package]]
name = "pytest"
version = "8.0"
files = [{ file = "pytest.whl", hash = "sha256:p" }]
[package.dependencies]
pluggy = ">=1"

[[package]]
name = "pluggy"
version = "1.5"
files = [{ file = "pluggy.whl", hash = "sha256:g" }]
[package.source]
type = "legacy"
url = "https://index.example/simple/"
reference = "own"

[[package]]
name = "lib"
version = "0.1"
files = []
[package.source]
type = "directory"
url = "lib"

[metadata]
lock-version = "2.1"
"""
    found = _ask(tmp_path, {"pyproject.toml": pyproject, "poetry.lock": lock})
    assert _direct(found) == {
        ("httpx", "code", "poetry.lock"),
        ("pytest", "checks", "poetry.lock"),
    }
    assert _package(found, "httpx")["source"] == PYPI
    assert _package(found, "pluggy")["source"]["address"] == "https://index.example/simple"
    assert _of_checks(found) == {"pytest", "pluggy"}
    assert "lib" not in {p["package"] for p in found["locked"]}


PDM_LOCK = """
[metadata]
lock_version = "4.5.0"

[[package]]
name = "httpx"
version = "0.27.0"
dependencies = ["idna"]
files = [{ file = "httpx.whl", hash = "sha256:h" }]

[[package]]
name = "httpx"
version = "0.27.0"
extras = ["http2"]
dependencies = ["h2<5,>=3", "httpx==0.27.0"]
files = [{ file = "httpx.whl", hash = "sha256:h" }]
"""


def test_pdms_lock_is_read_and_a_package_asked_for_with_extras_is_one(tmp_path: Path) -> None:
    files = {"pdm.lock": PDM_LOCK, "pyproject.toml": '[project]\ndependencies = ["httpx[http2]"]\n'}
    found = _ask(tmp_path, files)
    assert _package(found, "httpx")["source"] == PYPI
    assert _direct(found) == {("httpx", "code", "pdm.lock")}


def test_a_source_pdms_lock_does_not_name_is_unknown(tmp_path: Path) -> None:
    source = '[[tool.pdm.source]]\nname = "own"\nurl = "https://index.example/simple"\n'
    found = _ask(tmp_path, {"pdm.lock": PDM_LOCK, "pyproject.toml": source})
    assert _package(found, "httpx")["source"] == {"kind": "unknown", "address": None}


# --- what could not be read -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("file", "text"),
    [
        ("requirements-dev.txt", "pendulum==3.0.0\n"),
        ("Pipfile.lock", "{}"),
        ("setup.py", "setup(install_requires=['pendulum'])\n"),
        ("tox.ini", "[testenv]\ndeps =\n  pytest\n"),
        ("pyproject.toml", "[project\n"),
        ("pyproject.toml", '[project]\ndynamic = ["dependencies"]\n'),
        ("pyproject.toml", '[tool.hatch.envs.test]\ndependencies = ["pytest"]\n'),
        ("pyproject.toml", '[tool.pdm.dev-dependencies]\nd = ["-e file:///x#egg=own"]\n'),
        ("pyproject.toml", '[tool.uv.workspace]\nmembers = "libs/*"\n'),
        ("app/uv.toml", 'index-url = "https://index.example/simple"\n'),
        ("uv.toml", '[[index]]\nurl = "https://index.example/simple"\n'),
        ("uv.toml", 'find-links = ["wheels"]\n'),
        ("uv.toml", 'override-dependencies = ["six @ https://x/six.whl"]\n'),
        ("uv.toml", '[pip]\nextra-index-url = ["https://index.example/simple"]\n'),
        ("uv.toml", "no-sources = true\n"),
        ("uv.toml", "index-url = \n"),
        ("uv.toml", 'pip = "x"\n'),
        ("uv.lock", "version = 2\n"),
        ("uv.lock", 'version = 1\n[[package]]\nversion = "1"\n'),
        ("poetry.lock", '[metadata]\nlock-version = "3.0"\n'),
        ("pdm.lock", '[metadata]\nlock_version = "5.0"\n'),
    ],
)
def test_a_file_the_answer_does_not_hold_is_named_with_why(
    tmp_path: Path, file: str, text: str
) -> None:
    unread = _ask(tmp_path, {file: text})["unread"]
    assert [entry["file"] for entry in unread] == [file]
    assert all(entry["why"] for entry in unread)


def test_a_settings_file_that_names_no_package_is_not_named(tmp_path: Path) -> None:
    files = {
        "tox.ini": "[pytest]\naddopts = -q\n",
        "setup.cfg": "[flake8]\n",
        "setup.py": "",
        "uv.toml": 'cache-dir = ".cache/uv"\n[pip]\nstrict = true\n',
    }
    assert _ask(tmp_path, files)["unread"] == []


@pytest.mark.process("the project's interpreter reads the TOML the command's cannot")
def test_the_projects_interpreter_reads_toml_where_the_commands_cannot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dependencies, tools, toml_texts = _modules()
    monkeypatch.setattr(toml_texts, "available", lambda: False)
    tree = tmp_path / "tree"
    tree.mkdir()
    pyproject = '[project]\ndependencies = ["rich"]\n[tool.x]\nsince = 2026-01-01\n'
    (tree / "pyproject.toml").write_text(pyproject, encoding="utf-8")
    data: dict[str, Any] = {"tree": str(tree), "checkouts": [], "environment": None}
    with pytest.raises(tools.NoAnswer, match=r"Python 3\.11"):
        dependencies.answer(data, tools.located(data, tree))
    data["environment"] = str(python_environment(tmp_path / "environment"))
    found = dependencies.answer(data, tools.located(data, tree))["dependencies"]
    assert _direct(found) == {("rich", "code", None)}


@pytest.mark.parametrize("checkout", [False, True], ids=["copy", "checkout"])
def test_an_environment_and_gits_own_folder_are_left_out(tmp_path: Path, checkout: bool) -> None:
    named = '[project]\ndependencies = ["rich"]\n'
    files = {
        "pyproject.toml": named,
        "held/pyvenv.cfg": "home = /usr/bin\n",
        "held/lib/python3.13/site-packages/x/pyproject.toml": named,
    }
    if checkout:
        GitRepo.init(tmp_path).commit("an environment", files)
    # Git neither tracks nor ignores this one, which the commit does not hold.
    files["env/pyvenv.cfg"] = "home = /usr/bin\n"
    files["env/lib/requirements.txt"] = "rich\n"
    files[".git/hooks/pyproject.toml"] = named
    dependencies, tools, _ = _modules()
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    data = {"tree": str(tmp_path), "checkouts": [str(tmp_path)] if checkout else []}
    located = tools.located({"environment": None}, tmp_path)
    found = dependencies.answer(data, located)["dependencies"]
    assert found["files"] == ["pyproject.toml"]
    # A commit's files left out on the word of one of them are never left out in silence.
    markers = ["held/pyvenv.cfg"] if checkout else ["env/pyvenv.cfg", "held/pyvenv.cfg"]
    assert [u["file"] for u in found["unread"]] == markers


def test_a_name_from_elsewhere_is_given_in_the_one_form_pypi_compares(tmp_path: Path) -> None:
    dependencies, tools, _ = _modules()
    names = ["Foo__Bar.baz", "rich"]
    data = {"tree": str(tmp_path), "checkouts": [], "environment": None, "names": names}
    found = dependencies.answer(data, tools.located(data, tmp_path))["dependencies"]
    assert found["names"] == [
        {"name": "Foo__Bar.baz", "package": "foo-bar-baz"},
        {"name": "rich", "package": "rich"},
    ]


# --- the plugins ----------------------------------------------------------------------------


@pytest.fixture
def environment(tmp_path: Path) -> Path:
    """An environment that holds only the packages a test installs in it."""
    folder = python_environment(tmp_path / "environment")
    (site_packages(folder) / "_project_kit_packages.pth").unlink()
    return folder


def _install(environment: Path, name: str, files: dict[str, str], entries: str = "") -> None:
    """A package `name` at version 1.0, by its record, as an installer writes it."""
    packages = site_packages(environment)
    info = f"{name}-1.0.dist-info"
    held = {
        **files,
        f"{info}/METADATA": f"Metadata-Version: 2.1\nName: {name}\nVersion: 1.0\n",
        f"{info}/entry_points.txt": entries,
    }
    for file, text in held.items():
        (packages / file).parent.mkdir(parents=True, exist_ok=True)
        (packages / file).write_text(text, encoding="utf-8")
    record = "".join(f"{file},,\n" for file in [*held, f"{info}/RECORD"])
    (packages / info / "RECORD").write_text(record, encoding="utf-8")


@pytest.mark.process(RECORDS)
def test_the_plugins_are_read_from_the_records_and_none_is_loaded(
    tmp_path: Path, environment: Path
) -> None:
    loaded = tmp_path / "loaded"
    code = f"open({str(loaded)!r}, 'w').close()\n"
    _install(environment, "Pytest_Quick", {"quick.py": code}, "[pytest11]\nquick = quick\n")
    _install(environment, "pytest-slow", {"slow.py": code}, "[pytest11]\nslow = slow\n")
    _install(environment, "command", {"command.py": code}, "[console_scripts]\nc = command:c\n")
    # `python -I` runs a `.pth` file's lines at its start, as every start of Python does, so
    # this one's leaves no mark.
    _install(environment, "starter", {"starter.pth": "import sys\n"})
    _install(environment, "adder", {"adder.pth": "/some/folder\n"})
    tree = tmp_path / "tree"
    settings = '[tool.pytest.ini_options]\naddopts = "-q -p slow"\n'
    found = _ask(tree, {"pyproject.toml": settings}, environment)
    assert found["plugins"] == [
        {"tool": "pytest", "plugin": "quick", "package": "pytest-quick", "named": False},
        {"tool": "pytest", "plugin": "slow", "package": "pytest-slow", "named": True},
        {"tool": "python", "plugin": "starter.pth", "package": "starter", "named": False},
    ]
    assert not loaded.exists()


@pytest.mark.process(RECORDS)
def test_a_package_pytests_settings_require_is_named(tmp_path: Path, environment: Path) -> None:
    _install(environment, "pytest-quick", {}, "[pytest11]\nquick = quick\n")
    settings = "[pytest]\nrequired_plugins = pytest-quick>=1\n"
    found = _ask(tmp_path / "tree", {"pytest.ini": settings}, environment)
    assert [p["named"] for p in found["plugins"]] == [True]


@pytest.mark.process(RECORDS)
def test_a_locked_package_the_environment_does_not_tell_of_is_named(
    tmp_path: Path, environment: Path
) -> None:
    _install(environment, "held", {})
    _install(environment, "unlisted", {})
    (site_packages(environment) / "unlisted-1.0.dist-info" / "RECORD").unlink()
    lock = "version = 1\n\n" + _uv("held") + _uv("unlisted") + _uv("absent")
    found = _ask(tmp_path / "tree", {"uv.lock": lock}, environment)
    assert {p["package"] for p in found["plugins_unknown"]} == {"unlisted", "absent"}


def test_with_no_environment_every_packages_plugins_are_unknown(tmp_path: Path) -> None:
    found = _ask(tmp_path, {"uv.lock": "version = 1\n\n" + _uv("a") + _uv("b")})
    assert found["plugins"] == []
    assert [p["package"] for p in found["plugins_unknown"]] == ["a", "b"]


def test_with_neither_a_lock_nor_an_environment_the_plugins_are_unknown(tmp_path: Path) -> None:
    pyproject = (
        '[build-system]\nrequires = ["hatchling"]\n[project]\ndependencies = ["httpx"]\n'
        '[dependency-groups]\ndev = ["pytest", "pytest-quick>=1"]\n'
    )
    found = _ask(tmp_path, {"pyproject.toml": pyproject})
    assert (found["locked"], found["plugins"]) == ([], [])
    unknown = [(p["package"], p["version"]) for p in found["plugins_unknown"]]
    assert unknown == [("httpx", None), ("pytest", None), ("pytest-quick", None)]


@pytest.mark.process(RECORDS)
def test_a_package_no_lock_pins_is_known_by_the_one_installed(
    tmp_path: Path, environment: Path
) -> None:
    _install(environment, "held", {})
    pyproject = '[dependency-groups]\ndev = ["held", "absent"]\n'
    found = _ask(tmp_path / "tree", {"pyproject.toml": pyproject}, environment)
    assert [p["package"] for p in found["plugins_unknown"]] == ["absent"]
