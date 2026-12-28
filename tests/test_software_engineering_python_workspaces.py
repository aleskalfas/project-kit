"""Whether a `uv.lock` fits, by where the projects of the repository lie: which of them are in
the lock's workspace, whose sources each takes, and how a place on the disk is given (#4177;
software-engineering DEC-016 point 3).

Each lock here is what uv itself writes for the files beside it, less the packages it pins, and
`uv lock --check` keeps it. Each change after which one is named is one after which uv makes the
lock again.
"""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from tests.software_engineering_python_support import stale

GIT = "https://github.com/benjaminp/six"
#: `six` from git, as a file's source, and as a lock then holds it.
SIX = f'[tool.uv.sources]\nsix = {{ git = "{GIT}", tag = "1.16.0" }}\n'
PLAIN_SIX = '{ name = "six" }'
GIT_SIX = f'{{ name = "six", git = "{GIT}?tag=1.16.0" }}'


def _project(name: str, *asks: str, uv: str = "") -> str:
    asked = ", ".join(f'"{ask}"' for ask in asks)
    return f'[project]\nname = "{name}"\ndependencies = [{asked}]\n{uv}'


def _workspace(members: str, exclude: str = "") -> str:
    left = f'exclude = ["{exclude}"]\n' if exclude else ""
    return f'[tool.uv.workspace]\nmembers = ["{members}"]\n{left}'


def _path(package: str, path: str) -> str:
    return f'[tool.uv.sources]\n{package} = {{ path = "{path}" }}\n'


def _package(name: str, folder: str, *asks: str) -> str:
    return (
        f'[[package]]\nname = "{name}"\nsource = {{ directory = "{folder}" }}\n'
        f"[package.metadata]\nrequires-dist = [{', '.join(asks)}]\n"
    )


def _lock(*packages: str, members: tuple[str, ...] = ()) -> str:
    listed = ", ".join(f'"{member}"' for member in members)
    manifest = f"[manifest]\nmembers = [{listed}]\n" if members else ""
    return f"version = 1\n{manifest}{''.join(packages)}"


#: A workspace in `app`, with the project `lib` in it.
APP_AND_LIB = _lock(_package("app", "."), _package("lib", "lib"), members=("app", "lib"))


@pytest.mark.parametrize("pattern", ["*", "**", "./*", "lib/"])
@pytest.mark.parametrize("others", [["."], ["other"], ["x/lib"], [".", "other", "x/lib"]])
def test_a_project_above_or_beside_the_locks_folder_is_no_member(
    tmp_path: Path, pattern: str, others: list[str]
) -> None:
    files = {
        "app/pyproject.toml": _project("app", uv=_workspace(pattern)),
        "app/lib/pyproject.toml": _project("lib"),
        "app/uv.lock": APP_AND_LIB,
        **{f"{folder}/pyproject.toml": _project("outside") for folder in others},
    }
    assert stale(tmp_path, files) == {}


def test_a_new_member_below_the_locks_folder_is_named(tmp_path: Path) -> None:
    files = {
        "pyproject.toml": _project("outer"),
        "app/pyproject.toml": _project("app", uv=_workspace("*")),
        "app/lib/pyproject.toml": _project("lib"),
        "app/new/pyproject.toml": _project("new"),
        "app/uv.lock": APP_AND_LIB,
    }
    why = "it was not made for the workspace's members now: new"
    assert stale(tmp_path, files) == {"app/uv.lock": why}


def test_a_member_may_lie_beside_the_locks_folder_where_a_pattern_names_it(tmp_path: Path) -> None:
    lib = _package("lib", "../lib", PLAIN_SIX)
    files = {
        "app/pyproject.toml": _project("app", uv=_workspace("../lib") + SIX),
        # uv looks for a workspace only above a project, so `lib` takes no source of `app`.
        "lib/pyproject.toml": _project("lib", "six"),
        "other/pyproject.toml": _project("other"),
        "app/uv.lock": _lock(_package("app", "."), lib, members=("app", "lib")),
    }
    assert stale(tmp_path, files) == {}
    (tmp_path / "lib/pyproject.toml").unlink()
    assert list(stale(tmp_path, {})) == ["app/uv.lock"]


def test_each_lock_of_a_repository_is_held_to_its_own_workspace(tmp_path: Path) -> None:
    files = {
        "pyproject.toml": _project("outer", "six", uv=_workspace("*", exclude="app") + SIX),
        "x/pyproject.toml": _project("x", "six"),
        "uv.lock": _lock(
            _package("outer", ".", GIT_SIX), _package("x", "x", GIT_SIX), members=("outer", "x")
        ),
        "app/pyproject.toml": _project("app", "six", uv=_workspace("*")),
        "app/lib/pyproject.toml": _project("lib", "six"),
        "app/uv.lock": _lock(
            _package("app", ".", PLAIN_SIX),
            _package("lib", "lib", PLAIN_SIX),
            members=("app", "lib"),
        ),
    }
    assert stale(tmp_path, files) == {}
    more = {"app/lib/pyproject.toml": _project("lib", "six", "toml")}
    assert list(stale(tmp_path, more)) == ["app/uv.lock"]


#: A package that `app` takes from the folder `o/g/m`: the files above it, its own settings, and
#: whether uv then takes `six` from where the root of a workspace in `o` says.
PLACES = [
    pytest.param({"o": _workspace("g/m") + SIX}, "", True, id="member"),
    pytest.param({"o": _workspace("**/m") + SIX}, "", True, id="member-any"),
    pytest.param({"o": SIX}, "", False, id="no-workspace"),
    pytest.param({"o": _workspace("g/x") + SIX}, "", False, id="unlisted"),
    pytest.param({"o": _workspace("g/m", exclude="g/*") + SIX}, "", False, id="excluded"),
    pytest.param({"o": _workspace("g/m") + SIX, "o/g": ""}, "", False, id="nearer-file"),
    pytest.param(
        {"o": _workspace("g/m") + SIX}, "[tool.uv]\nmanaged = false\n", False, id="unmanaged"
    ),
    pytest.param({}, "[tool.uv]\nmanaged = false\n" + SIX, False, id="unmanaged-own"),
    pytest.param({}, SIX, True, id="own"),
]


@pytest.mark.parametrize(("above", "own", "from_git"), PLACES)
def test_a_package_by_its_path_takes_the_sources_of_the_workspace_it_is_in(
    tmp_path: Path, above: dict[str, str], own: str, from_git: bool
) -> None:
    files = {
        "app/pyproject.toml": _project("app", "m", uv=_path("m", "../o/g/m")),
        "o/g/m/pyproject.toml": _project("m", "six", uv=own),
        **{f"{at}/pyproject.toml": _project("above", uv=uv) for at, uv in above.items()},
    }

    def held(six: str) -> dict[str, str]:
        app = _package("app", ".", '{ name = "m", directory = "../o/g/m" }')
        return {"app/uv.lock": _lock(app, _package("m", "../o/g/m", six))}

    fits, other = (GIT_SIX, PLAIN_SIX) if from_git else (PLAIN_SIX, GIT_SIX)
    assert stale(tmp_path, {**files, **held(fits)}) == {}
    why = "it was not made for what o/g/m/pyproject.toml asks of six"
    assert stale(tmp_path, held(other)) == {"app/uv.lock": why}


def test_a_package_by_its_path_may_take_an_index_its_own_workspace_names(tmp_path: Path) -> None:
    named = '[[tool.uv.index]]\nname = "{0}"\nurl = "https://{0}/simple"\nexplicit = {1}\n'
    source = '[tool.uv.sources]\nsix = { index = "theirs" }\n'
    six = '{ name = "six", index = "https://theirs/simple" }'
    pinned = '[[package]]\nname = "six"\nsource = { registry = "https://theirs/simple" }\n'
    app = _package("app", ".", '{ name = "m", directory = "../o/m" }')
    files = {
        "app/pyproject.toml": _project(
            "app", "m", uv=_path("m", "../o/m") + named.format("ours", "false")
        ),
        "o/pyproject.toml": _project(
            "o", uv=_workspace("*") + source + named.format("theirs", "true")
        ),
        "o/m/pyproject.toml": _project("m", "six"),
        "app/uv.lock": _lock(app, _package("m", "../o/m", six), pinned),
    }
    assert stale(tmp_path, files) == {}


@pytest.mark.parametrize(
    ("members", "exclude", "b_is_a_member", "a_takes_the_roots"),
    [
        # As uv 0.14, 0.9 and 0.6 read each.
        ("libs/*", "libs/b/", False, True),
        ("libs/*", "libs/b/", True, True),
        ("libs/*", "./libs/b", True, True),
        ("libs/*/", "./libs/b/", False, True),
        ("libs/*/", "./libs/b/", False, False),
        ("./libs/*", "libs/b", False, False),
    ],
)
def test_a_lock_fits_as_any_release_of_uv_reads_a_pattern(
    tmp_path: Path, members: str, exclude: str, b_is_a_member: bool, a_takes_the_roots: bool
) -> None:
    packages = [
        _package("app", "."),
        _package("a", "libs/a", GIT_SIX if a_takes_the_roots else PLAIN_SIX),
    ]
    if b_is_a_member:
        packages.append(_package("b", "libs/b"))
    names = ("a", "app", "b")[: len(packages)]
    files = {
        "pyproject.toml": _project("app", uv=_workspace(members, exclude) + SIX),
        "libs/a/pyproject.toml": _project("a", "six"),
        "libs/b/pyproject.toml": _project("b"),
        "uv.lock": _lock(*packages, members=names),
    }
    assert stale(tmp_path, files) == {}


@pytest.mark.parametrize("pattern", ["**/b", "x/**/b", "x/*"])
def test_a_pattern_leaves_out_a_member_at_any_depth_it_names(tmp_path: Path, pattern: str) -> None:
    files = {
        "pyproject.toml": _project("app", uv=_workspace("x/*", exclude=pattern)),
        "x/b/pyproject.toml": _project("b"),
        "uv.lock": _lock(_package("app", ".")),
    }
    assert stale(tmp_path, files) == {}


@pytest.mark.parametrize(
    ("pattern", "is_a_member"),
    [("**/**/b", True), ("x/**/**", True), ("**/x/**/b/**/**", False), ("**/**/x", False)],
)
def test_a_pattern_may_hold_more_than_one_run_of_any_folders(
    tmp_path: Path, pattern: str, is_a_member: bool
) -> None:
    app, b = _package("app", "."), _package("b", "x/y/b")
    files = {
        "pyproject.toml": _project("app", uv=_workspace(pattern)),
        "x/y/b/pyproject.toml": _project("b"),
        "uv.lock": _lock(app, b, members=("app", "b")) if is_a_member else _lock(app),
    }
    assert stale(tmp_path, files) == {}


def test_a_pattern_with_many_runs_of_any_folders_is_read_at_once(tmp_path: Path) -> None:
    files = {
        "pyproject.toml": _project("app", uv=_workspace("**/" * 13 + "z")),
        "a/" * 13 + "pyproject.toml": _project("a"),
        "uv.lock": _lock(_package("app", ".")),
    }
    began = time.process_time()
    assert stale(tmp_path, files) == {}
    # Read one way after another, the runs can stand for these folders in 10,400,600 ways.
    assert time.process_time() - began < 2


# --- places on the disk ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("asked", "held"),
    [
        ("lib @ file:///${PROJECT_ROOT}/../lib", "../lib"),
        ("lib @ file://${PROJECT_ROOT}/../lib", "../lib"),
        # A release of uv writes a whole path as it is given, or from the lock's folder.
        ("lib @ file:///home/me/repo/lib", "/home/me/repo/lib"),
        ("lib @ file:///home/me/repo/lib", "../lib"),
        ("lib @ /home/me/repo/lib", "../lib"),
    ],
)
def test_a_requirement_may_give_its_folder_by_an_address(
    tmp_path: Path, asked: str, held: str
) -> None:
    lib = f'{{ name = "lib", directory = "{held}" }}'
    files = {
        "app/pyproject.toml": _project("app", asked),
        "lib/pyproject.toml": _project("lib"),
        "app/uv.lock": _lock(_package("app", ".", lib), _package("lib", held)),
    }
    assert stale(tmp_path, files) == {}
    moved = {"app/pyproject.toml": _project("app", asked.replace("/lib", "/new"))}
    why = "it was not made for what app/pyproject.toml asks of lib"
    assert stale(tmp_path, moved) == {"app/uv.lock": why}


@pytest.mark.parametrize(
    ("given", "from_there"),
    [
        ("w", "w"),
        ("./w/", "w"),
        ("../w", "../w"),
        ("file:///home/me/repo/w", "/home/me/repo/w"),
        ("file:///home/me/repo/w", "../w"),
    ],
)
def test_an_index_may_be_a_folder(tmp_path: Path, given: str, from_there: str) -> None:
    # uv takes the folder from the lock's, also where a member's file gives it.
    index = f'[[tool.uv.index]]\nname = "flat"\nurl = "{given}"\nformat = "flat"\nexplicit = true\n'
    source = '[tool.uv.sources]\nown = { index = "flat" }\n'
    own = '{ name = "own", index = "file:///home/me/repo/w" }'
    pinned = f'[[package]]\nname = "own"\nsource = {{ registry = "{from_there}" }}\n'
    packages = [_package("app", ".", own), _package("m", "m", own), pinned]
    files = {
        "app/pyproject.toml": _project("app", "own", uv=_workspace("m") + source + index),
        "app/m/pyproject.toml": _project("m", "own", uv=source + index),
        "app/uv.lock": _lock(*packages, members=("app", "m")),
    }
    assert stale(tmp_path, files) == {}
    elsewhere = index.replace(f'"{given}"', '"https://x/w"')
    moved = {"app/m/pyproject.toml": _project("m", "own", uv=source + elsewhere)}
    why = "it was not made for what app/m/pyproject.toml asks of own"
    assert stale(tmp_path, moved) == {"app/uv.lock": why}


@pytest.mark.parametrize(
    ("given", "from_there"),
    [("./w/", "w"), ("/home/me/repo/w", "../w"), ("file:///home/me/repo/w", "/home/me/repo/w")],
)
def test_a_folder_of_files_is_one_however_it_is_given(
    tmp_path: Path, given: str, from_there: str
) -> None:
    pinned = f'[[package]]\nname = "own"\nsource = {{ registry = "{from_there}" }}\n'
    links = f'[tool.uv]\nfind-links = ["{given}"]\n'
    files = {
        "app/pyproject.toml": _project("app", "own", uv=links),
        "app/uv.lock": _lock(_package("app", ".", '{ name = "own" }'), pinned),
    }
    assert stale(tmp_path, files) == {}
    moved = {"app/pyproject.toml": files["app/pyproject.toml"].replace("/w", "/other")}
    assert list(stale(tmp_path, moved)) == ["app/uv.lock"]


def test_a_member_may_be_reached_through_a_link(tmp_path: Path) -> None:
    files = {
        "pyproject.toml": _project("app", uv=_workspace("libs/*")),
        "shared/a/pyproject.toml": _project("a", "six"),
        "uv.lock": _lock(
            _package("app", "."), _package("a", "libs/a", PLAIN_SIX), members=("a", "app")
        ),
    }
    (tmp_path / "shared").mkdir()
    (tmp_path / "libs").symlink_to("shared")
    assert stale(tmp_path, files) == {}
    more = {"shared/a/pyproject.toml": _project("a", "six", "toml")}
    why = "it was not made for what libs/a/pyproject.toml asks of toml"
    assert stale(tmp_path, more) == {"uv.lock": why}


# --- sources set aside ----------------------------------------------------------------------


def test_a_lock_fits_where_the_settings_set_the_files_sources_aside(tmp_path: Path) -> None:
    app = _project("app", "m", uv=_path("m", "m") + "[tool.uv]\nno-sources = true\n")
    pinned = '[[package]]\nname = "m"\nsource = { registry = "https://pypi.org/simple" }\n'
    files = {
        "pyproject.toml": app,
        "m/pyproject.toml": _project("m"),
        "uv.lock": _lock(_package("app", ".", '{ name = "m" }'), pinned),
    }
    assert stale(tmp_path, files) == {}
    by_path = {"pyproject.toml": app.replace("true", "false")}
    why = "it was not made for what pyproject.toml asks of m"
    assert stale(tmp_path, by_path) == {"uv.lock": why}
