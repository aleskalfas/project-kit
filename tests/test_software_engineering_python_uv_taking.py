"""Whether uv takes a package from the project's own folder, for sources that name a group, an
extra or a marker, for several sources of one name, and for requirements that several tables or
projects hold (#4183; software-engineering DEC-016 point 3).

uv 0.6.17, 0.9.8 and 0.14.0 each gave the answers here, for `lib` in a folder and another `lib`
in an index: their lock held the package from its folder alone where a case says so, and
otherwise from the index too. For a build, it is the package uv installed for it. Only the first
leaves aside the versions of Python a group is for.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.in_process import load
from tests.software_engineering_python_support import stale

LINUX, ELSEWHERE = "sys_platform == 'linux'", "sys_platform != 'linux'"
WINDOWS = "sys_platform == 'win32'"
HERE = 'path = "libs/lib"'
OTHER = 'index = "other"'
DEPENDENCIES = 'dependencies = ["lib"]\n'
EXTRA = '[project.optional-dependencies]\nx = ["lib"]\n'
EXTRAS = EXTRA + 'y = ["lib"]\n'
GROUP = '[dependency-groups]\ndev = ["lib"]\n'
GROUPS = GROUP + 'docs = ["lib"]\n'
INCLUDED = '[dependency-groups]\ndev = [{ include-group = "base" }]\nbase = ["lib"]\n'
INDEX = '[[tool.uv.index]]\nname = "other"\nurl = "https://index.example/simple"\n'
WORKSPACE = '[tool.uv.workspace]\nmembers = ["libs/*"]\n'

#: A lock left as it was when every requirement took `lib` from its folder.
LOCK = "version = 1\n" + "".join(
    f'[[package]]\nname = "{name}"\nversion = "1.0"\nsource = {{ editable = "{folder}" }}\n'
    for name, folder in (("app", "."), ("lib", "libs/lib"), ("a", "libs/a"))
)


def _sources(*given: str) -> str:
    return f"[tool.uv.sources]\nlib = [{', '.join(f'{{ {source} }}' for source in given)}]\n"


def _under(source: str, marker: str) -> str:
    return f'{source}, marker = "{marker}"'


def _settings(text: str) -> str:
    return f"[tool.uv]\n{text}\n"


def _project(name: str, tables: str) -> str:
    return f'[project]\nname = "{name}"\nrequires-python = ">=3.12"\n{tables}'


def _reported(tree: Path, files: dict[str, str]) -> set[tuple[str, str]]:
    """Each file that declares `lib` as a dependency from outside, with what for."""
    dependencies, tools = load("software-engineering-python", "dependencies", "tools")
    lib = {"libs/lib/pyproject.toml": _project("lib", "")}
    for name, text in {"uv.lock": LOCK, **lib, **files}.items():
        (tree / name).parent.mkdir(parents=True, exist_ok=True)
        (tree / name).write_text(text, encoding="utf-8")
    data = {"tree": str(tree), "checkouts": [], "environment": None}
    direct = dependencies.answer(data, tools.located(data, tree))["dependencies"]["direct"]
    return {(d["file"], d["purpose"]) for d in direct if d["package"] == "lib"}


FROM_ITS_FOLDER = {
    "group": GROUP + _sources(f'{HERE}, group = "dev"'),
    "group-spelled-otherwise": GROUP + _sources(f'{HERE}, group = "Dev"'),
    "extra": EXTRA + _sources(f'{HERE}, extra = "x"'),
    "uv-dev": _settings('dev-dependencies = ["lib"]') + _sources(f'{HERE}, group = "dev"'),
    "included-group": INCLUDED + _sources(f'{HERE}, group = "base"'),
    "including-group": INCLUDED + _sources(f'{HERE}, group = "dev"'),
    "each-extra-its-source": EXTRAS + _sources(f'{HERE}, extra = "x"', f'{HERE}, extra = "y"'),
    "both-sides-of-a-marker": DEPENDENCIES + _sources(_under(HERE, LINUX), _under(HERE, ELSEWHERE)),
    "where-the-requirement-applies": f'dependencies = ["lib; {LINUX}"]\n'
    + _sources(_under(HERE, LINUX), _under(OTHER, ELSEWHERE))
    + INDEX,
    "both-sides-of-python": DEPENDENCIES
    + _sources(
        _under(HERE, "python_version < '3.13'"), _under(HERE, "'3.13' <= python_full_version")
    ),
    "one-of-several-systems": f"dependencies = [\"lib; platform_system == 'Linux' or {WINDOWS}\"]\n"
    + _sources(_under(HERE, f"({LINUX} or {WINDOWS}) and python_version not in '2.7'")),
    # uv knows that no Linux is `nt`.
    "machine-there-is-none-of": f'dependencies = ["lib; {LINUX}"]\n'
    + _sources(_under(HERE, "os_name != 'nt'")),
    "every-python-of-the-project": DEPENDENCIES
    + _sources(_under(HERE, "python_version >= '3.12'")),
    "every-environment-of-the-lock": DEPENDENCIES
    + _settings(f'environments = ["{LINUX}"]')
    + _sources(_under(HERE, LINUX)),
    # uv installs all of these together, so the folder one gives stands for each.
    "beside-a-name-alone": DEPENDENCIES + GROUP + _sources(f'{HERE}, group = "dev"'),
    "beside-an-index": EXTRA
    + GROUP
    + _sources(f'{HERE}, group = "dev"', f'{OTHER}, extra = "x"')
    + INDEX,
    "member-under-a-marker": DEPENDENCIES + WORKSPACE + _sources(_under("workspace = true", LINUX)),
    "member-without-sources": DEPENDENCIES
    + _settings("no-sources = true")
    + WORKSPACE
    + _sources("workspace = true"),
    "conflict-of-others": DEPENDENCIES
    + EXTRAS.replace("lib", "attrs")
    + GROUP
    + _settings('conflicts = [[{ extra = "x" }, { extra = "y" }]]')
    + _sources(f'{HERE}, group = "dev"'),
}


@pytest.mark.parametrize("tables", FROM_ITS_FOLDER.values(), ids=FROM_ITS_FOLDER)
def test_a_package_uv_takes_from_its_folder_alone_is_the_projects_own(
    tmp_path: Path, tables: str
) -> None:
    assert _reported(tmp_path, {"pyproject.toml": _project("app", tables)}) == set()


FROM_ELSEWHERE_TOO = {
    "marker": DEPENDENCIES + _sources(_under(HERE, LINUX)),
    "other-side-of-a-marker": DEPENDENCIES
    + _sources(_under(HERE, LINUX), _under(OTHER, ELSEWHERE))
    + INDEX,
    "group-under-a-marker": GROUP + _sources(_under(f'{HERE}, group = "dev"', LINUX)),
    "gap-between-markers": DEPENDENCIES
    + _sources(_under(HERE, "python_version < '3.13'"), _under(HERE, "python_version > '3.13'")),
    "requirement-wider-than-its-source": f"dependencies = [\"lib; {LINUX} or os_name == 'nt'\"]\n"
    + _sources(_under(HERE, LINUX)),
    "conflicting-extras": EXTRAS
    + _settings('conflicts = [[{ extra = "x" }, { extra = "y" }]]')
    + _sources(f'{HERE}, extra = "x"'),
    "conflicting-groups": GROUPS
    + _settings('conflicts = [[{ group = "dev" }, { group = "docs" }]]')
    + _sources(f'{HERE}, group = "dev"'),
    "group-of-a-later-python": DEPENDENCIES
    + GROUP
    + '[tool.uv.dependency-groups]\ndev = { requires-python = ">=3.13" }\n'
    + _sources(f'{HERE}, group = "dev"'),
    "override-with-an-address": GROUP
    + _settings(
        'override-dependencies = ["lib @ file:///${PROJECT_ROOT}/idx/lib-7-py3-none-any.whl"]'
    )
    + _sources(f'{HERE}, group = "dev"'),
    "override": DEPENDENCIES
    + GROUP
    + _settings('override-dependencies = ["lib"]')
    + _sources(f'{HERE}, group = "dev"'),
    "address-its-source-goes-before": 'dependencies = ["lib @ file:///${PROJECT_ROOT}/libs/lib"]\n'
    + _sources(OTHER)
    + INDEX,
}


@pytest.mark.parametrize("tables", FROM_ELSEWHERE_TOO.values(), ids=FROM_ELSEWHERE_TOO)
def test_a_package_uv_also_takes_from_elsewhere_is_reported(tmp_path: Path, tables: str) -> None:
    found = _reported(tmp_path, {"pyproject.toml": _project("app", tables)})
    assert {file for file, _ in found} == {"pyproject.toml"}


def test_a_marker_in_a_form_this_command_does_not_read_leaves_the_package_reported(
    tmp_path: Path,
) -> None:
    pyproject = _project("app", DEPENDENCIES + _sources(_under(HERE, "sys_platform is 'linux'")))
    assert _reported(tmp_path, {"pyproject.toml": pyproject}) == {("pyproject.toml", "code")}


A = 'a = { path = "libs/a" }\n'
APP_AND_A = 'dependencies = ["lib", "a"]\n'
BY_A = '[tool.uv.sources]\nlib = { path = "../lib"BESIDE }\n'


@pytest.mark.parametrize(
    ("app", "a", "reported"),
    [
        (APP_AND_A + _sources(HERE) + A, DEPENDENCIES, set()),
        (APP_AND_A + f"[tool.uv.sources]\n{A}", DEPENDENCIES + BY_A.replace("BESIDE", ""), set()),
        (
            APP_AND_A.replace('"a"', '"a[x]"') + f"[tool.uv.sources]\n{A}",
            DEPENDENCIES + EXTRA + BY_A.replace("BESIDE", ', extra = "x"'),
            set(),
        ),
        (
            APP_AND_A + _sources(_under(HERE, LINUX)) + A,
            DEPENDENCIES,
            {("pyproject.toml", "code"), ("libs/a/pyproject.toml", "code")},
        ),
        # uv installs no group, and no extra unasked for, of a package that is no member.
        (
            f'dependencies = ["a"]\n[tool.uv.sources]\n{A}',
            DEPENDENCIES + EXTRA + BY_A.replace("BESIDE", ', extra = "x"'),
            {("libs/a/pyproject.toml", "code")},
        ),
        (
            f'dependencies = ["a"]\n[tool.uv.sources]\n{A}',
            DEPENDENCIES + GROUP + BY_A.replace("BESIDE", ', group = "dev"'),
            {("libs/a/pyproject.toml", "code"), ("libs/a/pyproject.toml", "checks")},
        ),
    ],
    ids=["from-the-root", "from-the-other", "its-extra", "marker", "extra-unasked", "group"],
)
def test_a_name_alone_is_answered_by_what_another_project_gives(
    tmp_path: Path, app: str, a: str, reported: set[tuple[str, str]]
) -> None:
    files = {
        "pyproject.toml": _project("app", app),
        "libs/a/pyproject.toml": _project("a", a),
    }
    assert _reported(tmp_path, files) == reported


def test_a_build_takes_a_package_by_no_group_and_beside_nothing_of_the_lock(
    tmp_path: Path,
) -> None:
    build = '[build-system]\nrequires = ["lib"]\n'
    in_group = _project("app", GROUP + _sources(f'{HERE}, group = "dev"') + build)
    assert _reported(tmp_path, {"pyproject.toml": in_group}) == {("pyproject.toml", "build")}
    everywhere = _project("app", GROUP + _sources(HERE) + build)
    assert _reported(tmp_path, {"pyproject.toml": everywhere}) == set()


def test_a_script_is_held_to_its_own_versions_of_python(tmp_path: Path) -> None:
    script = (
        '# /// script\n# requires-python = "{}"\n# dependencies = ["lib"]\n# [tool.uv.sources]\n'
        '# lib = { path = "libs/lib", marker = "python_version >= \'3.12\'" }\n# ///\n'
    )
    files = {
        "pyproject.toml": _project("app", ""),
        "later.py": script.replace("{}", ">=3.12"),
        "earlier.py": script.replace("{}", ">=3.10"),
    }
    assert _reported(tmp_path, files) == {("earlier.py", "script")}


def _made_for(kind: str, *asks: str) -> str:
    held = {
        "project": f"[package.metadata]\nrequires-dist = [{', '.join(asks)}]\n",
        "groups": f"[package.metadata.requires-dev]\n{', '.join(asks)}\n",
    }
    return (
        'version = 1\nrequires-python = ">=3.12"\n'
        f'[[package]]\nname = "app"\nsource = {{ virtual = "." }}\n{held[kind]}'
        '[[package]]\nname = "lib"\nsource = { directory = "libs/lib" }\n'
    )


IN_ITS_FOLDER = '{ name = "lib", directory = "libs/lib" }'


@pytest.mark.parametrize(
    ("tables", "lock"),
    [
        (
            f'dependencies = ["lib; {LINUX}"]\n'
            + _sources(_under(HERE, LINUX), _under('git = "https://x/lib"', ELSEWHERE)),
            _made_for("project", IN_ITS_FOLDER),
        ),
        (
            'dependencies = ["lib @ https://x/lib.whl"]\n' + _sources(HERE),
            _made_for("project", IN_ITS_FOLDER),
        ),
        (
            INCLUDED + _sources(f'{HERE}, group = "dev"'),
            _made_for("groups", f'base = [{{ name = "lib" }}]\ndev = [{IN_ITS_FOLDER}]'),
        ),
    ],
    ids=["source-that-never-applies", "address-beside-a-source", "included-group"],
)
def test_a_lock_uv_made_for_scoped_sources_fits(tmp_path: Path, tables: str, lock: str) -> None:
    files = {"pyproject.toml": _project("app", tables), "uv.lock": lock}
    assert stale(tmp_path, files) == {}


def test_a_root_with_no_project_takes_no_source_that_names_a_group(tmp_path: Path) -> None:
    pyproject = GROUP + WORKSPACE + _sources('workspace = true, group = "dev"')
    lock = (
        'version = 1\nrequires-python = ">=3.12"\n[manifest]\nmembers = ["lib"]\n'
        '[manifest.dependency-groups]\ndev = [{ name = "lib" }]\n'
        '[[package]]\nname = "lib"\nsource = { editable = "libs/lib" }\n'
    )
    files = {
        "pyproject.toml": pyproject,
        "libs/lib/pyproject.toml": _project("lib", ""),
        "uv.lock": lock,
    }
    assert stale(tmp_path, files) == {}
    assert _reported(tmp_path, files) == set()
