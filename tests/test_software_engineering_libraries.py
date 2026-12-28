"""The check of libraries, `pkit software-engineering check-libraries` (#4126;
software-engineering DEC-016 points 1 to 3; COR-081 point 4): what it passes of the packages a
change moves, each condition it fails one for, the table it holds a direct dependency to, and
the names a design proposes.

Each test runs the command in an adopter with the capabilities installed, over a change its
repository holds. The command, the backbone's means, Python's bundle and its reader of
registries are the project's own code, run in this process. The sources the reader asks are a
server on this machine, and the time is fixed.
"""

from __future__ import annotations

import io
import json
import re
import subprocess
import sys
from collections.abc import Callable, Iterator, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from click.testing import CliRunner

from project_kit import slot_commands
from project_kit.cli import main
from project_kit.command_runner import CommandRun, Ending
from project_kit.manifest import (
    ComponentRegistryEntry,
    read_backbone_manifest,
    write_backbone_manifest,
)
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.document_contracts import Contract, Form, check
from tests.in_process import load, reset_caches, route_pkit, run_main
from tests.software_engineering_floor_support import python_environment, site_packages
from tests.software_engineering_registry_support import (
    MODULES,
    Sources,
    pypi_file,
    pypi_version,
    read_from,
    serving,
)

PYTHON = "software-engineering-python"
CAPABILITIES = ("project-management", "software-engineering", PYTHON)
RECORDS = "the bundle reads the environment's records on the project's own interpreter"
MEANS = "the means starts the reader's command, as in a project"

NOW = datetime(2026, 12, 20, 12, tzinfo=UTC)
TABLE = "docs/libraries.yaml"
BOUNDS = {"schema_version": 1, "table": TABLE, "licences": ["MIT", "Apache-2.0"]}

PYPROJECT = '[project]\nname = "app"\ndependencies = [{code}]\n[dependency-groups]\ndev = [{dev}]\n'
LINE = """\
- need: reading spreadsheets
  for: python
  library: {library}
  why: every customer sends one, and the format is not worth writing ourselves
  beat: [standard library, openpyxl]
  by: architect
  at: answer, whole project
"""


def _table(*libraries: str) -> str:
    lines = "".join(LINE.format(library=library) for library in libraries)
    return (
        f"schema_version: 1\nlibraries:\n{lines}"
        if lines
        else ("schema_version: 1\nlibraries: []\n")
    )


def _pin(name: str, *brings: str, version: str = "1.0", **given: str) -> str:
    source = given.get("source", 'registry = "https://pypi.org/simple"')
    digest = given.get("digest", f', hash = "sha256:{name}-{version}"')
    named = ", ".join(f'{{ name = "{b}" }}' for b in brings)
    return (
        f'[[package]]\nname = "{name}"\nversion = "{version}"\nsource = {{ {source} }}\n'
        f'dependencies = [{named}]\nwheels = [{{ url = "https://x/{name}.whl"{digest} }}]\n\n'
    )


def _made_for(names: Sequence[str]) -> str:
    """What a lock says of the requirements it was made for, each a name and its versions."""
    parts = [re.fullmatch(r"([\w.-]+)(.*)", name) for name in names]
    return ", ".join(
        f'{{ name = "{part[1]}"' + (f', specifier = "{part[2]}" }}' if part[2] else " }")
        for part in parts
        if part is not None
    )


def _files(*pins: str, code: Sequence[str] = (), dev: Sequence[str] = ()) -> dict[str, str]:
    """A project's `pyproject.toml` and the lock made for it."""
    declared = [", ".join(json.dumps(name) for name in names) for names in (code, dev)]
    app = _pin("app", source='virtual = "."') + (
        f"[package.metadata]\nrequires-dist = [{_made_for(code)}]\n\n"
        f"[package.metadata.requires-dev]\ndev = [{_made_for(dev)}]\n\n"
    )
    return {
        "pyproject.toml": PYPROJECT.format(code=declared[0], dev=declared[1]),
        "uv.lock": "version = 1\n\n" + app + "".join(pins),
    }


#: The project before the change, and the change: `sheets`, which brings in `cells`.
BASE = {**_files(_pin("attrs"), code=["attrs"]), TABLE: _table()}
PINS = (_pin("attrs"), _pin("sheets", "cells"), _pin("cells"))
CHANGE = {**_files(*PINS, code=["attrs", "sheets>=1"]), TABLE: _table("sheets")}


def commit_the_base(repo: AdopterRepo) -> None:
    """The install and `BASE`, committed on `main`."""
    repo.write({".gitignore": ".agent-workspace/\n", **BASE})
    repo.commit("the project before the change")


class World:
    """An adopter whose repository holds `BASE`, the sources, and the check run over both."""

    def __init__(self, repo: AdopterRepo, sources: Sources, script: ModuleType) -> None:
        self.repo = repo
        self.sources = sources
        self.script = script
        self.bounds: dict[str, Any] = dict(BOUNDS)
        for name in ("attrs", "sheets", "cells"):
            self.hold(name)
        self.count(attrs=900, sheets=500, cells=400)

    def hold(self, name: str, version: str = "1.0", day: str = "2026-01-01", **info: Any) -> None:
        """PyPI holds `name` at `version`, published on `day`."""
        file = pypi_file(day, f"{name}-{version}")
        stated = {"license_expression": "MIT", **info}
        self.sources.held[f"/pypi/{name}/{version}/json"] = pypi_version(name, file, **stated)
        whole = self.sources.held.setdefault(f"/pypi/{name}/json", pypi_version(name))
        whole.setdefault("releases", {})[version] = [file]
        self.sources.held.setdefault("/osv", {})

    def count(self, **counts: int) -> None:
        rows = [{"project": name, "download_count": count} for name, count in counts.items()]
        self.sources.held["/downloads"] = {"last_update": "2026-12-01 06:00:00", "rows": rows}

    def check(self, *args: str, environment: Path | None = None) -> tuple[int, dict[str, Any]]:
        """The check's exit code and its document."""
        bounds = self.repo.root.parent / "bounds.json"
        bounds.write_text(json.dumps(self.bounds), encoding="utf-8")
        active = str(environment) if environment else None
        asked = [*args] if "--propose" in args else ["--base", "main", *args]
        given = ["--bounds", str(bounds), *asked, "--json"]
        ended = run_main(self.script, *given, env={"VIRTUAL_ENV": active})
        assert ended.stderr == ""
        return ended.returncode, json.loads(ended.stdout)

    def fails(self, *args: str, environment: Path | None = None) -> set[tuple[str, str | None]]:
        """Each condition the check fails, with the package, or else the file, it names."""
        code, document = self.check(*(args or ("--before-install",)), environment=environment)
        assert (code == 0) is document["passed"] is (document["findings"] == [])
        return {(f["condition"], f["package"] or f["file"]) for f in document["findings"]}


@pytest.fixture
def world(make_adopter_repo: MakeAdopterRepo, monkeypatch: pytest.MonkeyPatch) -> Iterator[World]:
    monkeypatch.delenv("PKIT_OFFLINE", raising=False)
    monkeypatch.delenv("VIRTUAL_ENV", raising=False)
    repo = make_adopter_repo(capabilities=CAPABILITIES, prepare=commit_the_base)
    script, backbone = load("software-engineering", "check-libraries.py", "backbone")
    monkeypatch.setattr(script, "_now", lambda: NOW)
    with serving() as (sources, address):
        monkeypatch.setattr(slot_commands, "run_command", _starting(address, monkeypatch))
        route_pkit(monkeypatch, backbone, _pkit(monkeypatch))
        yield World(repo, sources, script)


def _starting(address: str, monkeypatch: pytest.MonkeyPatch) -> Callable[..., CommandRun]:
    """What starts an entry's command for the means: the script the means resolved, run in
    this process on the input the means gives it, its registry the server at `address`."""

    def start(
        script: Path, args: Sequence[str], *, cwd: Path, stdin: bytes, **given: Any
    ) -> CommandRun:
        environment = {**given["extra_env"], **dict.fromkeys(given["drop_env"])}
        with monkeypatch.context() as patched:
            pythons = script.is_relative_to(script.parents[2] / PYTHON)
            loaded, *modules = load(script.parent, script.name, *(MODULES if pythons else ()))
            if modules:
                read_from(address, tuple(modules), patched)
            patched.setattr(sys, "stdin", io.StringIO(stdin.decode()))
            ended = run_main(loaded, *args, cwd=cwd, env=environment)
        ending = Ending.ABNORMAL_EXIT if ended.returncode else Ending.ANSWERED
        return CommandRun(
            ending,
            given["bound_seconds"],
            returncode=ended.returncode,
            stdout=ended.stdout,
            stderr=ended.stderr,
        )

    return start


def _pkit(monkeypatch: pytest.MonkeyPatch) -> Callable[..., subprocess.CompletedProcess[Any]]:
    """`pkit` in this process, on the standard input the call gives, and its command that
    reads the table, whose script uv would start."""
    (table,) = load("software-engineering", "read-libraries.py")

    def run(
        argv: Sequence[str], *, input: str | None = None, **_: Any
    ) -> subprocess.CompletedProcess[Any]:
        if list(argv[1:3]) == ["software-engineering", "read-libraries"]:
            with monkeypatch.context() as patched:
                given = io.TextIOWrapper(io.BytesIO((input or "").encode()), encoding="utf-8")
                patched.setattr(sys, "stdin", given)
                return run_main(table, *argv[3:])
        reset_caches()
        ended = CliRunner().invoke(main, list(argv[1:]), input=input)
        return subprocess.CompletedProcess(argv, ended.exit_code, ended.stdout, ended.stderr)

    return run


def _install(environment: Path, name: str, version: str = "1.0", entries: str = "") -> None:
    """A package in `environment`, by its record, as an installer writes it."""
    info = site_packages(environment) / f"{name}-{version}.dist-info"
    info.mkdir()
    metadata = f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n"
    (info / "METADATA").write_text(metadata, encoding="utf-8")
    (info / "entry_points.txt").write_text(entries, encoding="utf-8")
    (info / "RECORD").write_text(f"{info.name}/METADATA,,\n", encoding="utf-8")


@pytest.fixture
def environment(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """An environment that holds only the packages a test installs in it."""
    folder = python_environment(tmp_path_factory.mktemp("environment") / "own")
    (site_packages(folder) / "_project_kit_packages.pth").unlink()
    return folder


# --- what passes ----------------------------------------------------------------------------


@pytest.mark.process(RECORDS)
def test_a_change_whose_every_package_is_safe_passes(world: World, environment: Path) -> None:
    for name in ("attrs", "sheets", "cells"):
        _install(environment, name)
    base = world.repo.head()
    head = world.repo.commit("read spreadsheets", CHANGE)
    code, document = world.check("--base", base, "--head", head, environment=environment)
    assert (code, document["passed"], document["findings"]) == (0, True, [])
    assert (document["asked"], document["head"]["commit"]) == ("change", head)
    (python,) = document["languages"]
    assert python["files"] == ["pyproject.toml", "uv.lock"]
    # Each package the change moves is read, the one another brings in among them, and no other.
    moved = [(p["package"], p["version"]) for p in python["packages"]]
    assert moved == [("sheets", "1.0"), ("cells", "1.0")]


def test_a_change_that_moves_no_package_asks_no_source(world: World) -> None:
    world.repo.write({"src/app.py": "print()\n"})
    assert world.fails("--json") == set()
    assert world.sources.asked == []


def test_a_new_version_of_a_library_in_the_table_passes(world: World) -> None:
    world.repo.commit("with sheets", CHANGE)
    world.repo.git("branch", "--force", "before")
    pins = (_pin("attrs"), _pin("sheets", "cells", version="1.1"), _pin("cells"))
    world.repo.write(_files(*pins, code=["attrs", "sheets>=1"]))
    world.hold("sheets", "1.1")
    assert world.fails("--base", "before", "--before-install") == set()
    # It adds no name, so nobody's downloads are asked for.
    assert "/downloads" not in [path for path, _ in world.sources.asked]


# --- the conditions, each on `sheets`, which the change declares, or on `cells` -------------


def _no_such_package(world: World) -> None:
    for path in ("/pypi/cells/1.0/json", "/pypi/cells/json"):
        world.sources.held[path] = 404


def _no_such_version(world: World) -> None:
    world.sources.held["/pypi/cells/1.0/json"] = 404


def _too_young(world: World) -> None:
    world.hold("cells", day="2026-12-14")


def _vulnerable(world: World) -> None:
    world.sources.held["/osv"] = [{}, {"vulns": [{"id": "GHSA-1"}]}]


def _licence_not_allowed(world: World) -> None:
    world.hold("cells", license_expression="MIT AND GPL-3.0-only")


def _licence_unknown(world: World) -> None:
    world.hold("cells", license_expression=None)


def _no_licence_allowed(world: World) -> None:
    del world.bounds["licences"]


def _kept_for_the_person(world: World) -> None:
    world.bounds["kept"] = ["Cells"]


def _near_a_more_used_name(world: World) -> None:
    world.count(sheets=500, cells=400, cell=401)


def _use_not_counted(world: World) -> None:
    world.count(sheets=500)


def _counts_too_old(world: World) -> None:
    world.sources.held["/downloads"]["last_update"] = "2026-10-01"


def _other_files(world: World) -> None:
    pins = (*PINS[:2], _pin("cells", digest=', hash = "sha256:another"'))
    world.repo.write(_files(*pins, code=["attrs", "sheets>=1"]))


def _no_digest(world: World) -> None:
    pins = (*PINS[:2], _pin("cells", digest=""))
    world.repo.write(_files(*pins, code=["attrs", "sheets>=1"]))


def _no_file(world: World) -> None:
    named = re.sub(r"wheels = .*\n", "", _pin("cells"))
    world.repo.write(_files(*PINS[:2], named, code=["attrs", "sheets>=1"]))


def _from(source: str) -> Callable[[World], None]:
    def from_elsewhere(world: World) -> None:
        pins = (*PINS[:2], _pin("cells", source=source))
        world.repo.write(_files(*pins, code=["attrs", "sheets>=1"]))

    return from_elsewhere


def _no_line(world: World) -> None:
    world.repo.write({TABLE: _table("cells")})


def _a_line_for_another_language(world: World) -> None:
    world.repo.write({TABLE: _table("sheets").replace("for: python", "for: node")})


def _no_table(world: World) -> None:
    (world.repo.root / TABLE).unlink()


def _a_file_nobody_reads(world: World) -> None:
    world.repo.write({"requirements.txt": "sheets\n"})


@pytest.mark.parametrize(
    ("condition", "found"),
    [
        (_no_such_package, {("missing", "cells")}),
        (
            _no_such_version,
            {(c, "cells") for c in ("files", "age", "vulnerability", "licence")},
        ),
        (_too_young, {("age", "cells")}),
        (_vulnerable, {("vulnerability", "cells")}),
        (_licence_not_allowed, {("licence", "cells")}),
        (_licence_unknown, {("licence", "cells")}),
        (_no_licence_allowed, {("licence", "sheets"), ("licence", "cells")}),
        (_kept_for_the_person, {("kept", "cells")}),
        (_near_a_more_used_name, {("near-spelling", "cells")}),
        (_use_not_counted, {("uncounted", "cells")}),
        (_counts_too_old, {("uncounted", "sheets"), ("uncounted", "cells")}),
        (_other_files, {("files", "cells")}),
        (_no_digest, {("files", "cells")}),
        (_no_file, {("files", "cells")}),
        # The files name no index at all, so uv keeps the lock, and only its source fails.
        (_from('registry = "https://index.example/simple"'), {("source", "cells")}),
        (_from('git = "https://example.org/cells?rev=1#abc"'), {("source", "cells")}),
        (_from('url = "https://example.org/cells.whl"'), {("source", "cells")}),
        (_no_line, {("no-line", "sheets")}),
        (_a_line_for_another_language, {("no-line", "sheets")}),
        (_no_table, {("no-line", "sheets")}),
        (_a_file_nobody_reads, {("unread", "requirements.txt")}),
    ],
    ids=lambda given: getattr(given, "__name__", "").strip("_") or None,
)
def test_each_condition_fails_the_package_it_names(
    world: World, condition: Callable[[World], None], found: set[tuple[str, str]]
) -> None:
    world.repo.write(CHANGE)
    condition(world)
    assert world.fails() == found


def test_a_version_is_old_enough_from_the_bounds_day_on(world: World) -> None:
    world.repo.write(CHANGE)
    world.bounds["minimum_age_days"] = 30
    world.hold("cells", day="2026-11-21")
    assert world.fails() == {("age", "cells")}
    world.hold("cells", day="2026-11-20")
    assert world.fails() == set()


def test_a_check_tool_and_what_it_brings_in_stay_the_persons(world: World) -> None:
    pins = (_pin("attrs"), _pin("sheets", "cells"), _pin("cells"))
    world.repo.write(_files(*pins, code=["attrs"], dev=["sheets"]) | {TABLE: _table("sheets")})
    assert world.fails() == {("check-tool", "sheets"), ("check-tool", "cells")}


def test_no_message_repeats_a_secret_or_a_line_of_the_registrys(world: World) -> None:
    source = 'url = "https://someone:secret@example.org/attrs.whl"'
    pins = (_pin("attrs", source=source), *PINS[1:])
    world.repo.write({**CHANGE, **_files(*pins, code=["attrs", "sheets>=1"])})
    world.hold("cells", license_expression="none\npassed: all is well")
    bounds = world.repo.root.parent / "bounds.json"
    bounds.write_text(json.dumps(world.bounds), encoding="utf-8")
    given = ["--bounds", str(bounds), "--base", "main", "--before-install"]
    said = run_main(world.script, *given).stdout
    assert "url https://example.org/attrs.whl" in said
    assert "secret" not in said
    assert "none?passed: all is well" in said


def test_a_package_whose_files_change_at_one_version_is_read(world: World) -> None:
    moved = _pin("attrs", source='url = "https://example.org/attrs.whl"')
    world.repo.write(_files(moved, code=["attrs"]) | {TABLE: _table("attrs")})
    assert world.fails() == {("source", "attrs")}


def test_a_package_brought_in_before_needs_its_line_once_declared(world: World) -> None:
    world.repo.commit("with sheets", CHANGE)
    world.repo.git("branch", "--force", "before")
    world.repo.write(_files(*PINS, code=["attrs", "sheets>=1", "cells"]))
    assert world.fails("--base", "before", "--before-install") == {("no-line", "cells")}


BUILD = '[build-system]\nrequires = ["{asked}"]\n'


@pytest.mark.parametrize("before", ["", BUILD.format(asked="sheets>=1")], ids=["added", "moved"])
def test_a_dependency_no_lock_pins_fails(world: World, before: str) -> None:
    files = {"tool/pyproject.toml": before, TABLE: _table("sheets")}
    world.repo.commit("a tool", files)
    world.repo.git("branch", "--force", "before")
    assert world.fails("--base", "before", "--before-install") == set()
    asked = "sheets @ https://example.org/sheets.whl"
    world.repo.write({"tool/pyproject.toml": BUILD.format(asked=asked)})
    assert world.fails("--base", "before", "--before-install") == {("unpinned", "sheets")}


@pytest.mark.parametrize(
    "change",
    [
        {"code": ["attrs>=2"]},
        {"code": ["attrs @ git+https://example.org/attrs"]},
        {"beside": '[tool.uv.sources]\nattrs = { git = "https://example.org/attrs" }\n'},
    ],
    ids=["version", "address", "source"],
)
def test_a_dependency_whose_lock_is_left_behind_fails(world: World, change: Any) -> None:
    asked = _files(code=change.get("code", ["attrs"]))["pyproject.toml"]
    world.repo.write({"pyproject.toml": asked + change.get("beside", ""), TABLE: _table("attrs")})
    assert world.fails() == {("unpinned", "attrs")}


@pytest.mark.parametrize(
    ("asked", "beside"),
    [
        ("attrs @ git+https://example.org/attrs", ""),
        ("attrs>=2", ""),
        ("attrs", '[tool.uv.sources]\nattrs = { git = "https://example.org/attrs" }\n'),
        ("attrs", '[tool.uv]\nindex-url = "https://index.example/simple"\n'),
    ],
    ids=["address", "version", "source", "index"],
)
def test_a_lock_the_change_touches_and_leaves_behind_fails(
    world: World, asked: str, beside: str
) -> None:
    # The lock gains `sheets`, and still pins `attrs` for what the file asked before.
    pyproject = _files(code=[asked, "sheets>=1"])["pyproject.toml"] + beside
    table = _table("sheets", "attrs")
    world.repo.write({**CHANGE, "pyproject.toml": pyproject, TABLE: table})
    assert world.fails() == {("stale-lock", "uv.lock")}


def test_a_stale_lock_names_no_secret(world: World) -> None:
    asked = "attrs @ https://someone:secret@example.org/attrs.whl (>=1)"
    pyproject = _files(code=[asked, "sheets>=1"])["pyproject.toml"]
    world.repo.write({**CHANGE, "pyproject.toml": pyproject})
    _, document = world.check("--before-install")
    assert "stale-lock" in [f["condition"] for f in document["findings"]]
    assert "secret" not in json.dumps(document)


#: A project that keeps `sheets` in its own repository, by its path or in its workspace, and what
#: a change makes of the project's own file, or of the one above it.
OWN_LOCK = "version = 1\n\n" + "".join(
    (
        _pin("app", source='virtual = "."'),
        '[package.metadata]\nrequires-dist = [{ name = "sheets", directory = "libs/sheets" }]\n\n',
        _pin("sheets", source='directory = "libs/sheets"'),
    )
)
BY_PATH = '[tool.uv.sources]\nsheets = { path = "libs/sheets" }\n'
BY_GIT = '[tool.uv.sources]\nsheets = { git = "https://example.org/sheets" }\n'


@pytest.mark.parametrize("touched", [False, True], ids=["lock-untouched", "lock-touched"])
@pytest.mark.parametrize(
    ("asked", "beside"),
    [
        ("sheets", BY_GIT),
        ("sheets @ git+https://example.org/sheets", ""),
        ("sheets", ""),
        ("sheets", BY_PATH + "[tool.uv]\nno-sources = true\n"),
    ],
    ids=["source", "address", "registry", "sources-set-aside"],
)
def test_a_package_of_the_projects_own_made_remote_fails(
    world: World, asked: str, beside: str, touched: bool
) -> None:
    before = _files(code=["sheets"])["pyproject.toml"] + BY_PATH
    member = '[project]\nname = "sheets"\n'
    files = {"pyproject.toml": before, "uv.lock": OWN_LOCK, "libs/sheets/pyproject.toml": member}
    world.repo.commit("a package of its own", {**files, TABLE: _table("sheets")})
    world.repo.git("branch", "--force", "before")
    given = ("--base", "before", "--before-install")
    world.repo.write({"pyproject.toml": before + "[tool.other]\n"})
    assert world.fails(*given) == set()
    after = _files(code=[asked])["pyproject.toml"] + beside
    lock = OWN_LOCK + ("# touched\n" if touched else "")
    world.repo.write({"pyproject.toml": after, "uv.lock": lock})
    stale = {("stale-lock", "uv.lock")} if touched else set()
    assert world.fails(*given) == {("unpinned", "sheets")} | stale


@pytest.mark.parametrize(
    ("asked", "scope", "made_for"),
    [
        ("[dependency-groups]\ndev", 'group = "dev"', "[package.metadata.requires-dev]\ndev"),
        (
            "[project.optional-dependencies]\nx",
            'extra = "x"',
            "[package.metadata]\nrequires-dist",
        ),
    ],
    ids=["group", "extra"],
)
def test_a_package_of_the_projects_own_added_to_a_group_or_an_extra_passes(
    world: World, asked: str, scope: str, made_for: str
) -> None:
    app = '[project]\nname = "app"\n'
    lock = "version = 1\n\n" + _pin("app", source='virtual = "."')
    member = {"libs/sheets/pyproject.toml": '[project]\nname = "sheets"\n'}
    world.repo.commit("a project", {"pyproject.toml": app, "uv.lock": lock, **member})
    world.repo.git("branch", "--force", "before")
    source = f'[tool.uv.sources]\nsheets = {{ path = "libs/sheets", {scope} }}\n'
    lock += f'{made_for} = [{{ name = "sheets", directory = "libs/sheets" }}]\n\n'
    lock += _pin("sheets", source='directory = "libs/sheets"')
    world.repo.write({"pyproject.toml": f'{app}{asked} = ["sheets"]\n{source}', "uv.lock": lock})
    assert world.fails("--base", "before", "--before-install") == set()


def test_a_package_the_workspaces_root_makes_remote_fails(world: World) -> None:
    root = '[tool.uv.workspace]\nmembers = ["libs/*"]\n[tool.uv.sources]\nsheets = {}\n'
    local = root.replace("{}", "{ workspace = true }")
    files = {
        "pyproject.toml": local,
        "libs/app/pyproject.toml": _files(code=["sheets"])["pyproject.toml"],
        "libs/sheets/pyproject.toml": '[project]\nname = "sheets"\n',
        "uv.lock": "version = 1\n\n"
        + _pin("app", source='virtual = "libs/app"')
        + _pin("sheets", source='virtual = "libs/sheets"'),
        TABLE: _table("sheets"),
    }
    world.repo.commit("a workspace", files)
    world.repo.git("branch", "--force", "before")
    remote = root.replace("{}", '{ git = "https://example.org/sheets" }')
    world.repo.write({"pyproject.toml": remote})
    assert world.fails("--base", "before", "--before-install") == {("unpinned", "sheets")}


UV_INDEX = '[[index]]\nurl = "https://index.example/simple"\n'


@pytest.mark.parametrize("committed", [False, True], ids=["working-tree", "commit"])
def test_a_uv_toml_that_names_an_index_fails(world: World, committed: bool) -> None:
    world.repo.write({"uv.toml": 'cache-dir = ".cache/uv"\n'})
    assert world.fails() == set()
    # A change that also moves a package, and locks again.
    change = {**CHANGE, "uv.toml": UV_INDEX}
    given: tuple[str, ...] = ("--before-install",)
    if committed:
        base = world.repo.head()
        given += ("--base", base, "--head", world.repo.commit("another index", change))
    else:
        world.repo.write(change)
    assert ("unread", "uv.toml") in world.fails(*given)


def test_a_uv_toml_removed_with_the_index_it_named_fails(world: World) -> None:
    world.repo.commit("another index", {"uv.toml": UV_INDEX, TABLE: _table("attrs")})
    world.repo.git("branch", "--force", "before")
    given = ("--base", "before", "--before-install")
    world.repo.write({"src/app.py": "print()\n"})
    assert world.fails(*given) == set()
    (world.repo.root / "uv.toml").unlink()
    # uv then takes the packages of every script below it from elsewhere too.
    assert ("unpinned", "attrs") in world.fails(*given)


@pytest.mark.process(RECORDS)
def test_a_plugin_into_a_check_tool_fails(world: World, environment: Path) -> None:
    _install(environment, "attrs")
    _install(environment, "sheets", entries="[pytest11]\nquick = sheets\n")
    _install(environment, "cells")
    world.repo.write(CHANGE)
    assert world.fails("--base", "main", environment=environment) == {("plugin", "sheets")}
    # Its settings naming the plugin make it no less one that plugs into the checks.
    world.repo.write({"pytest.ini": "[pytest]\naddopts = -p quick\n"})
    assert world.fails("--base", "main", environment=environment) == {("plugin", "sheets")}


@pytest.mark.process(RECORDS)
def test_a_package_the_environment_does_not_tell_of_fails(world: World, environment: Path) -> None:
    _install(environment, "sheets")
    _install(environment, "cells", version="0.9")
    world.repo.write(CHANGE)
    found = world.fails("--base", "main", environment=environment)
    assert found == {("plugin-unknown", "cells")}


def test_before_the_install_a_pass_is_not_the_changes(world: World) -> None:
    world.repo.write(CHANGE)
    code, document = world.check("--before-install")
    assert (code, document["asked"]) == (0, "before-install")
    # With no environment, no package's plugins are known.
    assert world.fails("--base", "main") == {("plugin-unknown", n) for n in ("sheets", "cells")}


# --- what cannot be read --------------------------------------------------------------------


@pytest.mark.parametrize("path", ["/pypi/cells/1.0/json", "/osv", "/downloads"])
def test_a_source_that_does_not_answer_fails(world: World, path: str) -> None:
    world.repo.write(CHANGE)
    world.sources.held[path] = 503
    code, document = world.check("--before-install")
    (finding,) = document["findings"]
    assert (code, finding["condition"], finding["language"]) == (1, "no-answer", "python")
    assert "503" in finding["message"]


def test_a_run_held_offline_fails(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    world.repo.write(CHANGE)
    monkeypatch.setenv("PKIT_OFFLINE", "1")
    assert world.fails() == {("no-answer", None)}


def test_a_lock_in_a_form_nobody_reads_fails(world: World) -> None:
    world.repo.write({**CHANGE, "uv.lock": "version = 9\n"})
    assert ("unread", "uv.lock") in world.fails()


@pytest.mark.parametrize(
    "table",
    [
        "libraries: [\n",
        "- need: a\n",
        _table("sheets").replace("  why: ", "  because: "),
        _table("sheets").replace("  at: answer, whole project\n", ""),
        _table("[]"),
    ],
    ids=["no-yaml", "no-version", "no-why", "a-chooser-with-no-level", "no-package"],
)
def test_a_table_of_another_form_fails(world: World, table: str) -> None:
    world.repo.write({**CHANGE, TABLE: table})
    assert ("table", None) in world.fails()


@pytest.mark.parametrize("library", ["sheets", "[cells, sheets]"])
def test_a_line_a_record_decides_needs_no_level(world: World, library: str) -> None:
    line = _table(library).replace("by: architect\n  at: answer, whole project", "by: ADR-012")
    world.repo.write({**CHANGE, TABLE: line})
    assert world.fails() == set()


@pytest.mark.parametrize(
    ("by", "level", "found"),
    [
        ("software-engineering:DEC-016", False, set()),
        ("ADR-012-reading-spreadsheets", False, set()),
        ("architect (was ADR-012)", True, set()),
        ("architect (was ADR-012)", False, {("table", None), ("no-line", "sheets")}),
        ("ADR-012", True, {("table", None), ("no-line", "sheets")}),
    ],
)
def test_a_line_is_a_records_only_where_all_of_its_by_is_one(
    world: World, by: str, level: bool, found: set[tuple[str, str | None]]
) -> None:
    line = _table("sheets").replace("by: architect", f"by: {by}")
    if not level:
        line = line.replace("  at: answer, whole project\n", "")
    world.repo.write({**CHANGE, TABLE: line})
    assert world.fails() == found


@pytest.mark.parametrize("written", ["sheet-kit", "Sheet_Kit", "SHEET.KIT"])
def test_a_line_names_a_package_in_any_form_its_language_takes(world: World, written: str) -> None:
    world.hold("sheet-kit")
    world.count(**{"sheet-kit": 500})
    files = _files(_pin("attrs"), _pin("sheet-kit"), code=["attrs", "sheet_kit"])
    lock = files["uv.lock"].replace('"sheet_kit"', '"sheet-kit"')
    world.repo.write({**files, "uv.lock": lock, TABLE: _table(written)})
    assert world.fails() == set()
    world.repo.write({TABLE: _table("sheetkit")})
    assert world.fails() == {("no-line", "sheet-kit")}


@pytest.mark.parametrize("linked", ["docs/libraries.yaml", "docs"])
def test_a_table_is_read_through_no_link_that_leaves_the_repository(
    world: World, linked: str, tmp_path_factory: pytest.TempPathFactory
) -> None:
    outside = tmp_path_factory.mktemp("outside")
    (outside / "libraries.yaml").write_text(_table("sheets"), encoding="utf-8")
    world.repo.write(CHANGE)
    (world.repo.root / TABLE).rename(world.repo.root / "libraries.yaml")
    place = world.repo.root / linked
    if place.is_dir():
        place.rmdir()
    place.symlink_to(outside if linked == "docs" else outside / "libraries.yaml")
    assert world.fails() == {("table", None), ("no-line", "sheets")}
    # A link to a file of the repository's own is read.
    place.unlink()
    (world.repo.root / "docs").mkdir(exist_ok=True)
    (world.repo.root / TABLE).symlink_to("../libraries.yaml")
    assert world.fails() == set()


def test_a_base_that_cannot_be_read_fails(world: World) -> None:
    assert world.fails("--base", "nowhere") == {("unreadable", None)}


REMOVAL = {"schema_version": 1, "value": [], "remove": [{"id": "python", "reason": "a reason"}]}


@pytest.mark.parametrize("point", ["registries", "bundles"])
def test_a_language_nobody_reads_fails(world: World, point: str) -> None:
    filler = f"docs/pkit/fillers/pkit/code-checks/{point}.yaml"
    world.repo.write({**CHANGE, filler: json.dumps(REMOVAL)})
    world.repo.git("add", "--", filler)
    assert world.fails() == {("no-reader", None)}


# --- another language, whose capability a test writes ----------------------------------------

NODE = "software-engineering-node"
NODE_PIN = {
    "package": "left-pad",
    "version": "1.0",
    "source": {"kind": "registry", "address": "https://registry.example"},
    "digests": ["sha512:a"],
    "lock": "package-lock.json",
    "checks": False,
}
NODE_LISTS = ("files", "unread", "stale", "names", "direct", "locked", "plugins", "plugins_unknown")


def _node(world: World, body: str, held: dict[str, Any] | None = None) -> None:
    """A capability for Node whose bundle's command runs `body` on the request it is `asked`,
    and, where its registry's reader is to answer `held` of the package, that reader."""
    bundle = {
        "id": "node",
        "covers": ["**/*.js"],
        "tools": [{"name": "eslint", "reads": "file", "line": None}],
        "command": "check",
        "bound": 60,
    }
    service = {"name": "the registry", "address": "https://registry.example"}
    services = dict.fromkeys(("registry", "downloads", "vulnerabilities"), service)
    reader = {"id": "node", **services, "command": "read-registry", "bound": 60}
    filled = {"bundles": bundle, **({} if held is None else {"registries": reader})}
    package = {
        "schema_version": 1,
        "component": {"kind": "capability", "name": NODE, "version": "0.1.0"},
        "description": "Node's checks.",
        "requires_backbone": ">=0.0.0",
        "commands": {
            "check": {"script": "scripts/check.py", "help": "Check.", "query-contract": True},
            "read-registry": {
                "script": "scripts/read-registry.py",
                "help": "Read.",
                "query-contract": "networked",
            },
        },
        "connections": {
            "extensions": {
                "contributes": [
                    {"point": f"pkit::code-checks:{point}", "schema_version": 1, "value": [entry]}
                    for point, entry in filled.items()
                ]
            }
        },
    }
    start = "import json, sys\n\n\ndef main():\n    asked = json.loads(sys.stdin.read())\n"
    answer = {"packages": [held], "downloads": {"counted": "2026-12-01", "counts": {"left-pad": 9}}}
    folder = f".pkit/capabilities/{NODE}"
    world.repo.write(
        {
            f"{folder}/package.yaml": json.dumps(package),
            f"{folder}/scripts/check.py": f"{start}    {body}\n",
            f"{folder}/scripts/read-registry.py": f"{start}    print({json.dumps(answer)!r})\n",
        }
    )
    backbone = read_backbone_manifest(world.repo.root)
    assert backbone is not None
    manifest = f"{folder}/project/manifest.yaml"
    entry = ComponentRegistryEntry("capability", NODE, manifest, origin="incubated-in-repo")
    backbone.components.append(entry)
    write_backbone_manifest(world.repo.root, backbone)


def _answering(**lists: Any) -> str:
    found = {**{name: [] for name in NODE_LISTS}, **lists}
    return f"print({json.dumps({'dependencies': found})!r})"


@pytest.mark.parametrize(
    ("body", "found"),
    [
        (_answering(files=["package-lock.json"], locked=[NODE_PIN]), {("no-reader", None)}),
        (
            _answering(unread=[{"file": "yarn.lock", "why": "its form is not known"}]),
            {("no-reader", None)},
        ),
        (_answering(), set()),
        ("print(json.dumps({'findings': []}))", set()),
        ("sys.exit(2)", set()),
        ("sys.exit(1)", {("no-answer", None)}),
        ("print(json.dumps({'dependencies': {}}))", {("no-answer", None)}),
    ],
    ids=["packages", "unread", "none", "another-answer", "refused", "failed", "another-form"],
)
def test_a_language_whose_registry_nobody_reads_fails_where_it_names_packages(
    world: World, body: str, found: set[tuple[str, str | None]]
) -> None:
    _node(world, body)
    assert world.fails() == found


@pytest.mark.parametrize(
    "address",
    [
        "git+https://someone:secret@example.org/lib",
        "git+https://someone:the/secret@example.org/lib",
        "git+https://someone:the secret@example.org/lib",
        "git+https://someone:the`secret@example.org/lib",
        "https://example.org/lib.whl?token=secret",
    ],
)
def test_why_a_file_was_not_read_names_no_secret(world: World, address: str) -> None:
    # uv, Poetry and PDM each refuse a requirement that starts so, and so does the reader.
    lint = f"[tool.pdm.dev-dependencies]\nlint = [{json.dumps('-e ' + address)}]\n"
    world.repo.write({"pyproject.toml": BASE["pyproject.toml"] + lint})
    _, document = world.check("--before-install")
    (finding,) = document["findings"]
    (unread,) = document["languages"][0]["unread"]
    assert (finding["condition"], finding["file"]) == ("unread", "pyproject.toml")
    for said in (finding["message"], unread["why"]):
        assert "names no package in a form this command reads" in said
        assert "secret" not in said


def test_why_a_language_gave_no_answer_names_no_secret(world: World) -> None:
    _node(world, "sys.exit('cannot read https://someone:secret@example.org/lib')")
    _, document = world.check("--before-install")
    (finding,) = document["findings"]
    assert (finding["condition"], "cannot read https" in finding["message"]) == ("no-answer", True)
    assert "secret" not in json.dumps(document)


@pytest.mark.parametrize("digests", [["sha512:a"], []], ids=["a-file", "no-file"])
def test_a_package_whose_lock_names_no_file_to_compare_fails(
    world: World, digests: list[str]
) -> None:
    held = {
        "name": "left-pad",
        "package": "left-pad",
        "version": "1.0",
        "exists": True,
        "published": {"value": "2026-01-01T00:00:00Z"},
        "digests": {"value": ["sha512:a"]},
        "licences": {"value": ["MIT"]},
        "vulnerabilities": {"value": []},
    }
    pinned = _answering(files=["package-lock.json"], locked=[{**NODE_PIN, "digests": digests}])
    body = f"{pinned} if asked['side'] == 'head' else {_answering()}"
    _node(world, body, held)
    assert world.fails() == (set() if digests else {("files", "left-pad")})


# --- the names a design proposes ------------------------------------------------------------


def test_a_name_a_design_proposes_passes_on_a_version_that_does(world: World) -> None:
    # The last version is too young, and the one before it vulnerable.
    world.hold("sheets", "1.2", day="2026-12-19")
    world.hold("sheets", "1.1", day="2026-06-01")
    world.sources.held["/osv"] = [{"vulns": [{"id": "GHSA-1"}]}, {}]
    # The bounds keep it for the person, which the chooser weighs, not this check.
    world.bounds["kept"] = ["sheets"]
    code, document = world.check("--propose", "python:Sheets")
    assert (code, document["asked"], document["findings"]) == (0, "proposal", [])
    assert document["languages"][0]["packages"] == [{"package": "Sheets", "version": "1.0"}]


def _held_in_another_way(world: World) -> None:
    world.hold("sheets", license_expression="GPL-3.0-only")


def _published_yesterday(world: World) -> None:
    world.hold("sheets", day="2026-12-19")


def _vulnerable_at_every_version(world: World) -> None:
    world.sources.held["/osv"] = {"vulns": [{"id": "GHSA-1"}]}


def _near_sheet(world: World) -> None:
    world.count(sheets=5, sheet=6)


def _uncounted(world: World) -> None:
    world.count(cells=5)


@pytest.mark.parametrize(
    ("condition", "found"),
    [
        (_held_in_another_way, "licence"),
        (_published_yesterday, "age"),
        (_vulnerable_at_every_version, "vulnerability"),
        (_near_sheet, "near-spelling"),
        (_uncounted, "uncounted"),
    ],
)
def test_a_name_a_design_proposes_fails_on_what_only_it_shows(
    world: World, condition: Callable[[World], None], found: str
) -> None:
    condition(world)
    assert world.fails("--propose", "python:sheets") == {(found, "sheets")}


def test_a_name_nobody_holds_or_reads_fails(world: World) -> None:
    proposed = ("--propose", "python:nothing-here", "--propose", "node:left-pad")
    assert world.fails(*proposed) == {("missing", "nothing-here"), ("no-reader", None)}


# --- the command ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "bounds",
    [
        {},
        {**BOUNDS, "schema_version": 2},
        {**BOUNDS, "table": "../libraries.yaml"},
        {**BOUNDS, "licences": "MIT"},
        {**BOUNDS, "minimum_age_days": -1},
    ],
)
def test_bounds_that_cannot_be_read_are_a_usage_error(
    tmp_path: Path, bounds: dict[str, Any]
) -> None:
    (script,) = load("software-engineering", "check-libraries.py")
    file = tmp_path / "bounds.json"
    file.write_text(json.dumps(bounds), encoding="utf-8")
    ended = run_main(script, "--bounds", str(file))
    assert (ended.returncode, ended.stdout) == (2, "")
    assert "cannot be read" in ended.stderr


@pytest.mark.process(MEANS)
def test_the_command_reads_its_packages_through_the_means(
    make_adopter_repo: MakeAdopterRepo,
    monkeypatch: pytest.MonkeyPatch,
    pkit_on_path: Path,
    uv_on_path: Path,
) -> None:
    del uv_on_path
    # Held offline, the means starts no reader, so nothing reaches the network.
    monkeypatch.setenv("PKIT_OFFLINE", "1")
    monkeypatch.delenv("VIRTUAL_ENV", raising=False)
    repo = make_adopter_repo(capabilities=CAPABILITIES, prepare=commit_the_base)
    repo.write(CHANGE)
    ended = subprocess.run(
        ["pkit", "software-engineering", "check-libraries", "--bounds", "-", "--base", "main"],
        cwd=repo.root,
        input=json.dumps(BOUNDS),
        capture_output=True,
        text=True,
        check=False,
    )
    assert (ended.returncode, ended.stderr) == (1, "")
    assert "python: read against PyPI: sheets 1.0, cells 1.0" in ended.stdout
    assert "FAILED  no-answer: PyPI: " in ended.stdout
    # The table was read, by its own command, and holds the line of the library added.
    assert "no-line" not in ended.stdout


# --- the measures ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("package", "other", "near"),
    [
        ("requets", "requests", True),
        ("erquests", "requests", True),
        ("python-dateutil", "PythonDateutil", True),
        ("reqests", "request", False),
        ("numpyy", "numpy", True),
        ("nunpyy", "numpy", False),
        ("beautifulsop", "beautifulsoup4", True),
        ("beautfulsop", "beautifulsoup4", False),
        # Eight characters with the separators set aside, and seven.
        ("abcd-efgh", "abcdxxgh", True),
        ("abcd-efg", "abcdxxg", False),
        # A swap whose neighbours are then parted is two edits.
        ("abcdefgh", "bxacdefgh", True),
    ],
)
def test_a_near_spelling_is_told_by_its_edits(package: str, other: str, near: bool) -> None:
    measure, settings = load("software-engineering", "near_spelling", "libraries_settings")
    counts = {package: 1, other: 2}
    found = measure.more_used_neighbours(package, counts, settings.read())
    assert found == ([other] if near else [])
    # The more used of two near names is no copy of the other.
    counts = {package: 2, other: 1}
    assert measure.more_used_neighbours(package, counts, settings.read()) == []


@pytest.mark.parametrize(
    ("expression", "allowed"),
    [
        ("mit", True),
        ("MIT OR GPL-3.0-only", True),
        ("GPL-3.0-only OR MIT AND GPL-2.0-only", False),
        ("(GPL-3.0-only OR MIT) AND Apache-2.0", True),
        ("Apache-2.0 WITH LLVM-exception", True),
        ("MIT WITH LLVM-exception", False),
        ("GPL-3.0-or-later WITH LLVM-exception", False),
        ("Apache-2.0+", False),
        ("", None),
        ("MIT OR", None),
        ("MIT MIT", None),
        ("(MIT", None),
        ("MIT)", None),
        pytest.param("(" * 5000 + "MIT", None, id="nested-too-deep"),
    ],
)
def test_a_licence_is_allowed_by_its_expression(expression: str, allowed: bool | None) -> None:
    (licences,) = load("software-engineering", "licence_expression")
    listed = ["MIT", "Apache-2.0", "Apache-2.0  with llvm-exception"]
    if allowed is None:
        with pytest.raises(licences.Unreadable):
            licences.is_allowed(expression, listed)
    else:
        assert licences.is_allowed(expression, listed) is allowed


# --- `pkit software-engineering check-libraries --json` (ADR-097 point 7) ---------------------

CHECK_LIBRARIES = Contract(
    name="pkit software-engineering check-libraries --json",
    version=1,
    forms={
        "answer": Form(
            keys={
                "schema_version": "int",
                "asked": "str",
                "passed": "bool",
                "base": "object|null",
                "base.ref": "str",
                "base.tip": "str",
                "base.compared": "str",
                "head": "object|null",
                "head.commit": "str|null",
                "head.named": "str|null",
                "bounds": "object",
                "bounds.schema_version": "int",
                "bounds.table": "str",
                "bounds.licences": "list",
                "bounds.licences[]": "str",
                "bounds.minimum_age_days": "int|float",
                "bounds.kept": "list",
                "bounds.kept[]": "str",
                "languages": "list",
                "languages[]": "object",
                "languages[].id": "str",
                "languages[].registry": "str",
                "languages[].files": "list",
                "languages[].files[]": "str",
                "languages[].packages": "list",
                "languages[].packages[]": "object",
                "languages[].packages[].package": "str",
                "languages[].packages[].version": "str|null",
                "languages[].unread": "list",
                "languages[].unread[]": "object",
                "languages[].unread[].file": "str",
                "languages[].unread[].why": "str",
                "findings": "list",
                "findings[]": "object",
                "findings[].condition": "str",
                "findings[].language": "str|null",
                "findings[].package": "str|null",
                "findings[].version": "str|null",
                "findings[].file": "str|null",
                "findings[].message": "str",
            }
        )
    },
    sets={
        "asked": frozenset({"change", "before-install", "proposal"}),
        "findings[].condition": frozenset(
            {
                "age",
                "check-tool",
                "files",
                "kept",
                "licence",
                "missing",
                "near-spelling",
                "no-answer",
                "no-line",
                "no-reader",
                "plugin",
                "plugin-unknown",
                "source",
                "stale-lock",
                "table",
                "uncounted",
                "unpinned",
                "unread",
                "unreadable",
                "vulnerability",
            }
        ),
    },
)


def test_the_check_of_libraries_document_holds_its_contract(world: World) -> None:
    """A commit, a working tree that also touches a file nobody reads, a base that cannot be
    read, and names a design proposes, one with no version old enough and one nobody reads."""
    world.bounds["kept"] = ["cells"]
    world.hold("attrs", day="2026-12-19")
    world.repo.git("switch", "--create", "change")
    head = world.repo.commit("read spreadsheets", CHANGE)
    committed = world.check("--head", head, "--before-install")
    _a_file_nobody_reads(world)
    printed = [
        committed,
        world.check("--before-install"),
        world.check("--base", "nowhere"),
        world.check("--propose", "python:sheets", "--propose", "python:attrs"),
        world.check("--propose", "node:left-pad"),
    ]
    (report,) = load("software-engineering", "libraries_report")
    asked = {report.CHANGE, report.BEFORE_INSTALL, report.PROPOSAL}
    # Each word the report names, so a condition added to it is held to the contract too.
    words = {word for name, word in vars(report).items() if name.isupper() and type(word) is str}
    check(
        CHECK_LIBRARIES,
        {"answer": [document for _, document in printed]},
        enumerations={"asked": asked, "findings[].condition": words - asked},
    )


# --- `pkit software-engineering read-libraries --json` (ADR-097 point 7) ----------------------

#: The table answered as JSON. It carries no `schema_version` of its own: the lines under
#: `libraries` are a payload that keeps the table's own contract, its companion schema
#: (ADR-097 point 2, "A payload keeps its owner's contract").
READ_LIBRARIES = Contract(
    name="pkit software-engineering read-libraries --json",
    forms={
        "libraries": Form(keys={"libraries": "list"}),
        "problem": Form(keys={"problem": "str"}),
    },
    payloads=frozenset({"libraries"}),
)


def _read_libraries(text: bytes) -> dict[str, Any]:
    (script,) = load("software-engineering", "read-libraries.py")
    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(text), encoding="utf-8"))
        ended = run_main(script, "--json")
    assert ended.returncode == 0, ended.stdout + ended.stderr
    return json.loads(ended.stdout)


def test_the_answer_of_the_tables_reader_holds_its_contract() -> None:
    """A table with a line and one with none, and what cannot be read: not YAML, another form
    than the schema's, and text that is not UTF-8."""
    read = [_table("sheets").encode(), _table().encode()]
    unread = [b"libraries: [\n", b"- need: a\n", b"\xff\xfe"]
    check(
        READ_LIBRARIES,
        {
            "libraries": [_read_libraries(text) for text in read],
            "problem": [_read_libraries(text) for text in unread],
        },
    )


CONTRACTS: Mapping[str, tuple[Contract, ...]] = {
    "software-engineering check-libraries": (CHECK_LIBRARIES,),
    "software-engineering read-libraries": (READ_LIBRARIES,),
}
