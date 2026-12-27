"""Whether a lock file fits what a Python project's files ask for now, as
software-engineering-python's bundle answers under `stale` (#4177; software-engineering
DEC-016 point 3): a lock of uv's by the requirements it was made for, and one of Poetry's or
PDM's by the hash of them it holds.

Each lock here was written by the tool itself, less the packages it pins, for the files beside
it. Each change after which a lock is named is one after which its tool makes the lock again.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.in_process import load


def _stale(tree: Path, files: dict[str, str]) -> dict[str, str]:
    """Each lock of the tree that does not fit, with why."""
    dependencies, tools = load("software-engineering-python", "dependencies", "tools")
    for name, text in files.items():
        (tree / name).parent.mkdir(parents=True, exist_ok=True)
        (tree / name).write_text(text, encoding="utf-8")
    data = {"tree": str(tree), "checkouts": [], "environment": None}
    found = dependencies.answer(data, tools.located(data, tree))["dependencies"]
    return {entry["file"]: entry["why"] for entry in found["stale"]}


# --- uv -------------------------------------------------------------------------------------

SIX = "github.com/benjaminp/six"

ROOT = """\
[project]
name = "App_One"
version = "1"
requires-python = ">=3.10,<4"
dependencies = [
  "Attrs >= 23.0.0, <27 ; python_version > '3.9'",
  "iniconfig @ git+https://github.com/pytest-dev/iniconfig@v2.0.0",
  "m1",
  "six>=1.0-beta1",
]
[project.optional-dependencies]
excel = ["et-xmlfile>=1", "toml"]
[dependency-groups]
dev = ["pluggy", { include-group = "docs" }]
docs = ["mistune==3.0.2", "app-one[excel]"]
[tool.uv]
dev-dependencies = ["sniffio"]
constraint-dependencies = ["certifi<2030"]
override-dependencies = ["zipp >= 3"]
prerelease = "allow"
[tool.uv.workspace]
members = ["m1"]
[tool.uv.sources]
m1 = { workspace = true }
sniffio = { index = "own" }
toml = [{ index = "own", extra = "excel" }]
six = [{ git = "https://me:secret@SIX", tag = "1.16.0", marker = "os_name == 'nt'" }]
[[tool.uv.index]]
name = "own"
url = "https://pypi.org/simple/"
explicit = true
""".replace("SIX", SIX)

MEMBER = """\
[project]
name = "m1"
version = "1"
requires-python = "~=3.11"
dependencies = ["idna[all]>=3", "six"]
"""

UV_LOCK = """\
version = 1
revision = 3
requires-python = ">=3.11, <4"

[options]
prerelease-mode = "allow"

[manifest]
members = ["app-one", "m1"]
constraints = [{ name = "certifi", specifier = "<2030" }]
overrides = [{ name = "zipp", specifier = ">=3" }]

[[package]]
name = "app-one"
version = "1"
source = { virtual = "." }

[package.metadata]
requires-dist = [
    { name = "attrs", marker = "python_full_version >= '3.10'", specifier = ">=23.0.0,<27" },
    { name = "et-xmlfile", marker = "extra == 'excel'", specifier = ">=1" },
    { name = "iniconfig", git = "https://github.com/pytest-dev/iniconfig?rev=v2.0.0" },
    { name = "m1", editable = "m1" },
    { name = "six", marker = "os_name != 'nt'", specifier = ">=1.0b1" },
    { name = "six", marker = "os_name == 'nt'", git = "https://SIX?tag=1.16.0" },
    { name = "toml", index = "https://pypi.org/simple/", conflict = { extra = "excel" } },
]
provides-extras = ["excel"]

[package.metadata.requires-dev]
dev = [
    { name = "app-one", extras = ["excel"] },
    { name = "mistune", specifier = "==3.0.2" },
    { name = "pluggy" },
    { name = "sniffio", index = "https://pypi.org/simple/" },
]
docs = [
    { name = "app-one", extras = ["excel"] },
    { name = "mistune", specifier = "==3.0.2" },
]

[[package]]
name = "attrs"
version = "26.1.0"
source = { registry = "https://pypi.org/simple" }

[[package]]
name = "m1"
version = "1"
source = { editable = "m1" }

[package.metadata]
requires-dist = [
    { name = "idna", extras = ["all"], specifier = ">=3" },
    { name = "six", marker = "os_name != 'nt'" },
    { name = "six", marker = "os_name == 'nt'", git = "https://SIX?tag=1.16.0" },
]

[[package]]
name = "sniffio"
version = "1.3.1"
source = { registry = "https://pypi.org/simple/" }
""".replace("SIX", SIX)

UV = {"pyproject.toml": ROOT, "m1/pyproject.toml": MEMBER, "uv.lock": UV_LOCK}


def _changed(files: dict[str, str], file: str, was: str, now: str) -> dict[str, str]:
    assert was in files[file]
    return {**files, file: files[file].replace(was, now, 1)}


@pytest.mark.parametrize(
    ("file", "was", "now"),
    [
        ("pyproject.toml", "", ""),
        ("pyproject.toml", "Attrs >= 23.0.0, <27", "attrs<27,>=23.0.0"),
        ("pyproject.toml", "me:secret@", ""),
        ("pyproject.toml", "/simple/", "/simple"),
        # An index beside PyPI takes nothing from it, so uv keeps the lock.
        ("pyproject.toml", "[tool.uv.w", '[[tool.uv.index]]\nurl = "https://x/s"\n[tool.uv.w'),
        # The file's other tables ask for no package.
        ("m1/pyproject.toml", 'version = "1"', 'version = "2"\ndescription = "a member"'),
    ],
    ids=["as-made", "reordered", "user", "slash", "index", "version"],
)
def test_a_lock_made_for_what_the_files_still_ask_for_fits(
    tmp_path: Path, file: str, was: str, now: str
) -> None:
    assert _stale(tmp_path, _changed(UV, file, was, now)) == {}


@pytest.mark.parametrize(
    ("file", "was", "now", "named"),
    [
        ("pyproject.toml", "<27", "<28", "attrs"),
        ("pyproject.toml", '"m1",', '"m1", "pendulum",', "pendulum"),
        ("pyproject.toml", '"et-xmlfile>=1", ', "", "et-xmlfile"),
        ("pyproject.toml", "@v2.0.0", "@v2.0.1", "iniconfig"),
        ("pyproject.toml", "pytest-dev/iniconfig", "another/iniconfig", "iniconfig"),
        ("pyproject.toml", 'tag = "1.16.0"', 'tag = "1.15.0"', "six"),
        ("pyproject.toml", "m1 = { workspace = true }", 'm1 = { path = "../m1" }', "m1"),
        ("pyproject.toml", 'sniffio = { index = "own" }', "", "sniffio"),
        ("pyproject.toml", "sniffio =", 'attrs = { url = "https://x/a.whl" }\nsniffio =', "attrs"),
        (
            "pyproject.toml",
            "sniffio =",
            'attrs = [{ url = "https://x/a.whl", marker = "os_name == \'nt\'" }]\nsniffio =',
            "attrs",
        ),
        ("pyproject.toml", "mistune==3.0.2", "mistune==3.0.3", "mistune"),
        ("pyproject.toml", "<2030", "<2031", "certifi"),
        ("pyproject.toml", "zipp >= 3", "zipp >= 4", "zipp"),
        ("pyproject.toml", 'prerelease = "allow"', "", "prerelease"),
        ("pyproject.toml", "prerelease", 'exclude-newer = "2026-01-01"\nprerelease', "newer"),
        ("pyproject.toml", "prerelease", 'index-url = "https://x/s"\nprerelease', "attrs"),
        ("pyproject.toml", '"App_One"', '"app-two"', "app-two"),
        ("pyproject.toml", '"own", extra', '"other", extra', "other"),
        ("m1/pyproject.toml", "[all]", "", "idna"),
        ("m1/pyproject.toml", "~=3.11", ">=3.12", "3.11"),
        ("uv.lock", 'name = "attrs", marker', 'name = "attr", marker', "attrs"),
        ("uv.lock", "[package.metadata]", "[package.other]", "attrs"),
    ],
)
def test_a_lock_uv_would_make_again_is_named(
    tmp_path: Path, file: str, was: str, now: str, named: str
) -> None:
    found = _stale(tmp_path, _changed(UV, file, was, now))
    assert list(found) == ["uv.lock"]
    assert named in found["uv.lock"]


def test_a_lock_of_a_workspace_with_no_project_at_its_root_is_held_to_its_groups(
    tmp_path: Path,
) -> None:
    pyproject = '[dependency-groups]\ndev = ["attrs>=23"]\n[tool.uv.workspace]\nmembers = []\n'
    groups = '[manifest.dependency-groups]\ndev = [{ name = "attrs", specifier = ">=23" }]\n'
    files = {"pyproject.toml": pyproject, "uv.lock": f"version = 1\n\n{groups}"}
    assert _stale(tmp_path, files) == {}
    assert list(_stale(tmp_path, _changed(files, "pyproject.toml", ">=23", ">=24"))) == ["uv.lock"]


def test_a_build_that_gives_the_requirements_leaves_only_the_files_own_to_compare(
    tmp_path: Path,
) -> None:
    pyproject = (
        '[project]\nname = "app"\ndynamic = ["dependencies"]\n'
        '[dependency-groups]\ndev = ["attrs"]\n'
    )
    lock = (
        'version = 1\n\n[[package]]\nname = "app"\nsource = { virtual = "." }\n'
        '[package.metadata]\nrequires-dist = [{ name = "idna" }]\n'
        '[package.metadata.requires-dev]\ndev = [{ name = "attrs" }]\n'
    )
    files = {"pyproject.toml": pyproject, "uv.lock": lock}
    assert _stale(tmp_path, files) == {}
    assert list(_stale(tmp_path, _changed(files, "pyproject.toml", "attrs", "attrs>1"))) == [
        "uv.lock"
    ]


def test_a_lock_beside_no_projects_file_is_held_to_none(tmp_path: Path) -> None:
    assert _stale(tmp_path, {"uv.lock": UV_LOCK}) == {}


def _small(
    python: str = ">=3.11", six: str = "six", settings: str = "", tables: str = ""
) -> dict[str, str]:
    """A project of one requirement, with what `[tool.uv]` gives and the tables beside it."""
    return {
        "pyproject.toml": f'[project]\nname = "app"\nrequires-python = "{python}"\n'
        f'dependencies = ["{six}"]\n[tool.uv]\n{settings}\n{tables}\n'
    }


def _small_lock(
    python: str = ">=3.11", six: str = "", beside: str = "", manifest: str = ""
) -> dict[str, str]:
    """The lock uv makes for `_small`, with the keys and the tables a setting adds to it."""
    asked = f'{{ name = "six", specifier = "{six}" }}' if six else '{ name = "six" }'
    return {
        "uv.lock": f'version = 1\nrequires-python = "{python}"\n{beside}\n'
        f"[manifest]\n{manifest}\n"
        '[[package]]\nname = "app"\nsource = { virtual = "." }\n'
        f"[package.metadata]\nrequires-dist = [{asked}]\n"
        '[[package]]\nname = "six"\nversion = "1.17.0"\n'
        'source = { registry = "https://pypi.org/simple" }\n'
    }


@pytest.mark.parametrize(
    ("python", "held"),
    [
        (">=3.11,<3.12", "==3.11.*"),
        ("~=3.11.0", "==3.11.*"),
        (">=3.11,<3.12.0a1", "==3.11.*"),
        (">=3.11,!=3.11.*", ">=3.12"),
        (">=3.11,!=3.11.0", ">3.11.0"),
        (">=3.11,<3.14,!=3.13.*", ">=3.11, <3.13"),
        (">=3.11,!=3.12.1", ">=3.11"),
        (">=3.11.0", ">=3.11"),
        (">=3.11rc1", ">=3.11"),
        ("===3.12.4", "==3.12.4"),
    ],
)
def test_a_lock_fits_the_versions_of_python_however_uv_writes_them(
    tmp_path: Path, python: str, held: str
) -> None:
    assert _stale(tmp_path, {**_small(python), **_small_lock(held)}) == {}


@pytest.mark.parametrize(
    ("python", "held"),
    [
        (">=3.11,<3.13", "==3.11.*"),
        ("~=3.11", "==3.11.*"),
        ("==3.12.*", "==3.11.*"),
        (">3.11", ">=3.11"),
        (">=3.11.1", ">=3.11"),
        (">=3.11,!=3.11.0", ">=3.11"),
        (">=3.11,<=3.13", ">=3.11, <3.13"),
    ],
)
def test_a_lock_made_for_other_versions_of_python_is_named(
    tmp_path: Path, python: str, held: str
) -> None:
    found = _stale(tmp_path, {**_small(python), **_small_lock(held)})
    assert found == {"uv.lock": f"it was made for Python {held}"}


@pytest.mark.parametrize(
    ("asked", "held"),
    [
        (">=1.0-post1", ">=1.0.post1"),
        (">=1.0-1", ">=1.0.post1"),
        (">=v1.0", ">=1.0"),
        (">=1.16.0", ">=1.16"),
        (">=01.016", ">=1.16"),
        (">=0!1.0", ">=1.0"),
        (">=1.0.dev", ">=1.0.dev0"),
        (">=1.0_Alpha_2.rev3.dev4", ">=1.0a2.post3.dev4"),
        ("==1.16.0.*", "==1.16.*"),
        ("<2,>=1", ">=1,<2"),
    ],
)
def test_a_lock_fits_a_requirement_whatever_the_spelling_of_its_versions(
    tmp_path: Path, asked: str, held: str
) -> None:
    assert _stale(tmp_path, {**_small(six=f"six{asked}"), **_small_lock(six=held)}) == {}


@pytest.mark.parametrize(
    ("asked", "held"),
    [
        (">=1.16.1", ">=1.16"),
        (">1.16", ">=1.16"),
        (">=1.0rc1", ">=1.0b1"),
        (">=1.0.post1", ">=1.0"),
        ("==1.16", "==1.16.*"),
        # `~=1.16` takes 1.17, and `~=1.16.0` does not.
        ("~=1.16.0", "~=1.16"),
        # A version of no known form, which uv refuses too.
        (">=one", ">=1"),
    ],
)
def test_a_lock_made_for_other_versions_of_a_requirement_is_named(
    tmp_path: Path, asked: str, held: str
) -> None:
    assert _stale(tmp_path, {**_small(six=f"six{asked}"), **_small_lock(six=held)})


LINUX = "sys_platform == 'linux'"
GROUPS = """\
[dependency-groups]
a = []
b = []
c = [{ include-group = "a" }]
d = [{ include-group = "C" }]
"""
METADATA = 'name = "{}"\nversion = "{}"\nrequires-dist = ["toml>=0.10"]\n'


def _conflicts(*sets: str) -> str:
    """The lock's conflicts, each set the names of two groups of the project."""
    sides = [", ".join(f'{{ package = "app", group = "{g}" }}' for g in two) for two in sets]
    return f"conflicts = [{', '.join(f'[{each}]' for each in sides)}]"


#: Each setting that decides what uv takes: its key, what the file and the lock then hold.
SETTINGS = [
    pytest.param(
        "environments",
        _small(settings=f'environments = ["{LINUX}"]'),
        _small_lock(beside=f'supported-markers = ["{LINUX}"]'),
        id="environments",
    ),
    pytest.param(
        "required-environments",
        _small(settings=f'required-environments = "{LINUX}"'),
        _small_lock(beside=f'required-markers = ["{LINUX}"]'),
        id="required-environments",
    ),
    pytest.param(
        "conflicts",
        _small(
            settings='conflicts = [[{ group = "A" }, { package = "App", group = "b" }]]',
            tables=GROUPS,
        ),
        _small_lock(beside=_conflicts("ab", "bd", "bc")),
        id="conflicts",
    ),
    pytest.param(
        "exclude-dependencies",
        _small(settings='exclude-dependencies = ["Foo_Bar"]'),
        _small_lock(manifest='excludes = ["foo-bar"]'),
        id="exclude-dependencies",
    ),
    pytest.param(
        "dependency-metadata",
        _small(tables="[[tool.uv.dependency-metadata]]\n" + METADATA.format("Six", "1.17")),
        _small_lock(
            manifest="[[manifest.dependency-metadata]]\n" + METADATA.format("six", "1.17.0")
        ),
        id="dependency-metadata",
    ),
    pytest.param(
        "exclude-newer",
        _small(settings='exclude-newer = "2026-01-01"'),
        _small_lock(beside='[options]\nexclude-newer = "2026-01-02T00:00:00Z"'),
        id="exclude-newer",
    ),
    pytest.param(
        "exclude-newer-package",
        _small(settings='exclude-newer-package = { six = "2026-01-01" }'),
        _small_lock(beside='[options.exclude-newer-package]\nsix = "2026-01-02T00:00:00Z"'),
        id="exclude-newer-package",
    ),
]


@pytest.mark.parametrize(("key", "pyproject", "lock"), SETTINGS)
def test_a_lock_fits_only_the_setting_it_was_made_under(
    tmp_path: Path, key: str, pyproject: dict[str, str], lock: dict[str, str]
) -> None:
    assert _stale(tmp_path, {**pyproject, **lock}) == {}
    why = {"uv.lock": f"it was not made under the `{key}` of [tool.uv]"}
    grouped = GROUPS if key == "conflicts" else ""
    assert _stale(tmp_path, {**_small(tables=grouped), **lock}) == why
    assert _stale(tmp_path, {**pyproject, **_small_lock()}) == why


def test_a_group_that_no_longer_includes_a_side_of_a_conflict_is_named(tmp_path: Path) -> None:
    settings = 'conflicts = [[{ group = "a" }, { group = "b" }]]'
    without = GROUPS.replace('{ include-group = "a" }', "")
    files = {
        **_small(settings=settings, tables=without),
        **_small_lock(beside=_conflicts("ab", "bc", "bd")),
    }
    assert "conflicts" in _stale(tmp_path, files)["uv.lock"]


def test_an_environment_every_version_of_python_meets_is_held_as_an_empty_list(
    tmp_path: Path,
) -> None:
    pyproject = _small(settings="environments = [\"python_version >= '3.8'\"]")
    assert _stale(tmp_path, {**pyproject, **_small_lock(beside="supported-markers = []")}) == {}


def test_metadata_of_a_package_the_lock_does_not_hold_changes_nothing(tmp_path: Path) -> None:
    pyproject = _small(tables="[[tool.uv.dependency-metadata]]\n" + METADATA.format("idna", "3"))
    assert _stale(tmp_path, {**pyproject, **_small_lock()}) == {}


@pytest.mark.parametrize(
    ("settings", "fits"),
    [
        ("", True),
        ('index-url = "https://mirror.example/simple"', True),
        ('index-url = "https://pypi.org/simple"', False),
        ('find-links = ["https://files.example/"]', False),
    ],
)
def test_a_lock_from_an_index_is_named_only_where_the_files_give_others(
    tmp_path: Path, settings: str, fits: bool
) -> None:
    lock = _changed(_small_lock(), "uv.lock", "pypi.org", "mirror.example")
    assert (_stale(tmp_path, {**_small(settings=settings), **lock}) == {}) is fits


@pytest.mark.parametrize(
    ("workspace", "held"),
    [
        ('members = ["p/*"]', ["app", "one", "two"]),
        ('members = ["./p/o*"]', ["app", "one"]),
        ('members = ["p/*"]\nexclude = ["p/t*"]', ["app", "one"]),
        ('members = ["p/**"]', ["app", "deep", "one", "two"]),
        ('members = ["p/**/inner"]', ["app", "deep"]),
        ('members = ["p/one/**"]', ["app", "deep"]),
        ("members = []", []),
    ],
)
def test_a_lock_fits_only_the_members_the_workspace_has(
    tmp_path: Path, workspace: str, held: list[str]
) -> None:
    folders = {"p/one": "one", "p/two": "two", "p/one/inner": "deep"}
    projects = {f"{at}/pyproject.toml": f'[project]\nname = "{n}"\n' for at, n in folders.items()}
    projects["p/not/pyproject.toml"] = '[project]\nname = "un"\n[tool.uv]\nmanaged = false\n'
    root = _small(tables=f"[tool.uv.workspace]\n{workspace}")
    lock = _small_lock(manifest=f"members = {held}".replace("'", '"') if held else "")
    assert _stale(tmp_path, {**root, **projects, **lock}) == {}
    fewer = _small_lock(manifest=f"members = {[*held, 'gone']}".replace("'", '"'))
    assert "gone" in _stale(tmp_path, {**root, **projects, **fewer})["uv.lock"]


# --- Poetry and PDM, by the hash each version of the tool wrote ------------------------------

POETRY = """\
[tool.poetry]
name="a"
version="1"
description=""
authors=[]
package-mode=false
[tool.poetry.dependencies]
python=">=3.11,<4"
idna="^3"
[tool.poetry.group.dev.dependencies]
six="*"
"""

POETRY_STANDARD = """\
[project]
name="a"
version="1"
requires-python=">=3.11,<4"
dependencies=["idna>=3"]
[dependency-groups]
dev=["six"]
[tool.poetry]
package-mode=false
[tool.poetry.dependencies]
idna={source="pypi2"}
[[tool.poetry.source]]
name="pypi2"
url="https://pypi.org/simple/"
priority="explicit"
"""

PDM = """\
[project]
name="a"
version="1"
requires-python=">=3.11"
dependencies=["idna>=3"]
[project.optional-dependencies]
x=["toml"]
[dependency-groups]
Dev_X=["six"]
[tool.pdm.dev-dependencies]
lint=["pluggy"]
[tool.pdm.resolution]
respect-source-order=true
[tool.pdm.resolution.overrides]
idna="3.7"
[tool.pdm]
distribution=false
"""


def _poetry_lock(digest: str) -> str:
    return f'[metadata]\nlock-version = "2.1"\ncontent-hash = "{digest}"\n'


def _pdm_lock(digest: str) -> str:
    return f'[metadata]\nlock_version = "4.5.0"\ncontent_hash = "sha256:{digest}"\n'


@pytest.mark.parametrize(
    ("lock", "pyproject", "text"),
    [
        pytest.param(
            "poetry.lock",
            POETRY,
            _poetry_lock("f09d48c00e91258e36ef1292569357ddc62cbcb4050bcd88893ffd51ab1a54d0"),
            id="poetry-1.8.2-and-2.5.3",
        ),
        pytest.param(
            "poetry.lock",
            POETRY_STANDARD,
            _poetry_lock("4e93b91560ea28f94aec0d8420837abc0fac3bfc1623b880a744fa32ddafbd51"),
            id="poetry-2.0.0-standard-tables",
        ),
        pytest.param(
            "poetry.lock",
            POETRY_STANDARD,
            _poetry_lock("a9bc533020638d86a904a4ab65e59cca1bdbecb232eeb630f30e176c746ffc25"),
            id="poetry-2.5.3-standard-tables",
        ),
        pytest.param(
            "pdm.lock",
            PDM,
            _pdm_lock("8da713eb6decf73dd818cbb94dd8654df83f23f33db86e891d268c26d2ce51d5"),
            id="pdm-2.7.4-and-2.12.4",
        ),
        pytest.param(
            "pdm.lock",
            PDM,
            _pdm_lock("eb088b782e8bd96b0753f1dd012b55f2cf968b726ebf7093ec36002f45e17832"),
            id="pdm-2.19.3",
        ),
        pytest.param(
            "pdm.lock",
            PDM,
            _pdm_lock("cd39dc359a4bd1e2a09824b67631923dd266858e49ede1ec8ec99537be88a580"),
            id="pdm-2.30.0",
        ),
    ],
)
def test_a_lock_fits_by_the_hash_of_what_it_was_made_for(
    tmp_path: Path, lock: str, pyproject: str, text: str
) -> None:
    files = {"pyproject.toml": pyproject, lock: text}
    assert _stale(tmp_path, files) == {}
    assert list(_stale(tmp_path, _changed(files, "pyproject.toml", "idna", "idnaa"))) == [lock]
    assert list(_stale(tmp_path, _changed(files, lock, "hash", "hash-of-none"))) == [lock]
