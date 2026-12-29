"""The folders of product-development's shared code (ADR-129 points 3, 6 and 7): the main folders
stand in one order, and each module uses only its own and those before it; in `pages/`, no page uses
another's folder, and none reads the person's files; and the program of the move, run on a copy of
the capability, lays each module and file in its folder and changes nothing of what the code does.

Until the move has landed, the folder of each module is the one the list gives it,
`scripts/product_development_folders.yaml`. After it, it is the folder it lies in."""

from __future__ import annotations

import ast
import hashlib
import shutil
from collections.abc import Mapping, Sequence
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from scripts import product_development_move as pdm

from tests import product_development_world as pd
from tests.in_process import REPO, load

LIB = pd.CAPABILITY / "scripts/_lib"
FOLDERS = pdm.read()

#: The one module of `pages/` that is of no page: it writes any page to the computer and opens it.
WRITES = "person_page"

#: What reads the person's files, and what knows where they lie. No page may use either.
FILES = ("model", "acting")


def faults(
    order: Sequence[str], placed: Sequence[tuple[str, str]], code: Mapping[str, str]
) -> list[str]:
    """What breaks the main folders' `order`, where `placed` gives each module with its folder, and
    `code` the text of each module there is, by its name."""
    at = dict(placed)
    names = [name for name, _ in placed]
    found = [f"`{name}` lies in no folder" for name in code.keys() - at.keys()]
    found += [f"`{name}` is on the list, and is no module" for name in at.keys() - code.keys()]
    found += [f"two modules are named `{name}`" for name in at if names.count(name) > 1]
    for name in at.keys() & code.keys():
        said = f"`{name}` in `{at[name]}/`"
        for used in uses(code[name], at):
            if why := _not_allowed(order, at[name], at[used]):
                found.append(f"{said} uses `{used}` in `{at[used]}/`, {why}")
            elif at[name].startswith("pages") and name != WRITES and used in FILES:
                found.append(f"{said} reads the person's files, through `{used}`")
    return sorted(found)


def _not_allowed(order: Sequence[str], own: str, other: str) -> str:
    """Why a module in the folder `own` may not use one in `other`; empty where it may."""

    def rank(folder: str) -> tuple[int, int]:
        """Its place in the order: in `pages/`, the base, the blocks, and then every page alike."""
        main = folder.split("/")[0]
        within = {"pages/base": 0, "pages/blocks": 1}.get(folder, 2) if main == "pages" else 0
        return order.index(main), within

    if rank(other) > rank(own):
        return "a later folder"
    another = rank(other) == rank(own) and other != own and own.startswith("pages")
    return "which is another page's" if another else ""


def uses(text: str, at: Mapping[str, str]) -> set[str]:
    """Each module of `at`, which gives its folder, that the code `text` takes from `_lib`, or takes
    names from, whether `_lib` is one folder still or many."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Import):
            found |= {each.name.rpartition(".")[2] for each in node.names if "_lib." in each.name}
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "_lib":
            names = {each.name for each in node.names}
            inside = str(node.module).removeprefix("_lib").lstrip(".")
            # A folder may carry a module's name, so what is taken from it tells which is meant.
            folder = inside.replace(".", "/")
            is_folder = not inside or any(at.get(name) == folder for name in names)
            found |= names if is_folder else {inside.rpartition(".")[2]}
    return found & at.keys()


def by_the_list() -> list[str]:
    """What breaks the order today, each module in the folder the list gives it."""
    stay = ("__init__", *FOLDERS.stay)
    code = {path.stem: _text(path) for path in LIB.glob("*.py") if path.stem not in stay}
    return faults(FOLDERS.order, FOLDERS.listed, code)


def as_they_lie(lib: Path) -> list[str]:
    """What breaks the order in `lib` once it is laid in folders, by the folders themselves."""
    stay = [lib / f"{name}.py" for name in ("__init__", *FOLDERS.stay)]
    lying = [each for each in lib.rglob("*.py") if each.stem != "__init__" and each not in stay]
    # One that lies in no folder is placed in none.
    placed = [
        (each.stem, each.parent.relative_to(lib).as_posix()) for each in lying if each.parent != lib
    ]
    code = {each.stem: _text(each) for each in lying}
    return faults(_order(lib), placed, code)


def _order(lib: Path) -> list[str]:
    """The folders as `lib` names them, in their order."""
    [named] = [
        node.value
        for node in ast.parse(_text(lib / "__init__.py")).body
        if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == "FOLDERS"
    ]
    return list(ast.literal_eval(named))


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# --- the order --------------------------------------------------------------------------------


def test_each_module_uses_only_its_own_folder_and_those_before_it() -> None:
    assert by_the_list() == []


#: A small library that keeps the order: for each module, its folder and its code.
SOUND = {
    "model": ("common", ""),
    "acting": ("records", "from _lib import model"),
    "looks": ("application/status", "from _lib.acting import Context"),
    "page_base": ("pages/base", "from _lib import model_names"),
    "model_names": ("common", ""),
    "card_frame": ("pages/blocks", "from _lib import page_base"),
    "cards": ("pages/cards", "from _lib import card_frame, page_base, looks"),
    "maps": ("pages/maps", "from _lib.card_frame import of"),
    "person_page": ("pages", "from _lib import acting"),
}


def broken(**changed: tuple[str, str]) -> list[str]:
    """What breaks the order in `SOUND` with the modules `changed`."""
    library = SOUND | changed
    order = ("common", "records", "application", "pages")
    placed = [(name, folder) for name, (folder, _) in library.items() if folder]
    return faults(order, placed, {name: code for name, (_, code) in library.items()})


def test_the_order_is_kept_by_a_library_that_uses_only_what_stands_before() -> None:
    assert broken() == []


@pytest.mark.parametrize(
    ("changed", "said"),
    [
        (
            {"acting": ("records", "def late():\n    from _lib.looks import of")},
            "`acting` in `records/` uses `looks` in `application/status/`, a later folder",
        ),
        (
            {"acting": ("records", "from _lib.application.status import looks")},
            "`acting` in `records/` uses `looks` in `application/status/`, a later folder",
        ),
        (
            {"page_base": ("pages/base", "from _lib import card_frame")},
            "`page_base` in `pages/base/` uses `card_frame` in `pages/blocks/`, a later folder",
        ),
        (
            {"card_frame": ("pages/blocks", "from _lib import cards")},
            "`card_frame` in `pages/blocks/` uses `cards` in `pages/cards/`, a later folder",
        ),
        (
            {"maps": ("pages/maps", "from _lib.cards import small")},
            "`maps` in `pages/maps/` uses `cards` in `pages/cards/`, which is another page's",
        ),
        ({"new_part": ("", "")}, "`new_part` lies in no folder"),
        (
            {"cards": ("pages/cards", "from _lib import model")},
            "`cards` in `pages/cards/` reads the person's files, through `model`",
        ),
        (
            {"card_frame": ("pages/blocks", "from _lib.acting import Context")},
            "`card_frame` in `pages/blocks/` reads the person's files, through `acting`",
        ),
    ],
    ids=[
        "a-later-folder",
        "a-later-folder-once-moved",
        "the-base-uses-a-block",
        "a-block-uses-a-page",
        "another-page",
        "no-folder",
        "a-page-reads-the-files",
        "a-block-knows-where-they-lie",
    ],
)
def test_what_breaks_the_order_is_named(changed: dict[str, tuple[str, str]], said: str) -> None:
    assert broken(**changed) == [said]


def test_a_name_two_modules_share_is_named() -> None:
    placed = [("words", "common"), ("words", "records")]
    assert faults(("common", "records"), placed, {"words": ""}) == ["two modules are named `words`"]


def test_a_module_the_list_names_that_is_gone_is_named() -> None:
    said = "`words` is on the list, and is no module"
    assert faults(("common",), [("words", "common")], {}) == [said]


# --- the move ---------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def moved(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A copy of the capability, and of the documents that name its files, after the move."""
    root = tmp_path_factory.mktemp("moved")
    copy_into(root)
    assert pdm.main(["--root", str(root)]) == 0
    return root


def copy_into(root: Path) -> None:
    shutil.copytree(
        pd.CAPABILITY,
        root / pdm.CAPABILITY,
        ignore=shutil.ignore_patterns("__pycache__", "project"),
    )
    for rel in FOLDERS.documents:
        if not (root / rel).is_file():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / rel, root / rel)


def files_of(root: Path) -> dict[str, str]:
    """Every file under `root` but what Python keeps, with its digest."""
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in root.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    }


def test_the_move_lays_each_module_and_each_file_in_its_folder(moved: Path) -> None:
    before = {rel for rel in files_of(pd.CAPABILITY) if not rel.startswith("project/")}
    after = files_of(moved / pdm.CAPABILITY).keys()
    lib = "scripts/_lib"
    gone = {f"{lib}/{name}.py" for name in FOLDERS.modules} | FOLDERS.files.keys()
    come = {f"{lib}/{folder}/{name}.py" for name, folder in FOLDERS.modules.items()}
    come |= {f"{lib}/{folder}/{Path(file).name}" for file, folder in FOLDERS.files.items()}
    come |= {f"{lib}/{folder}/__init__.py" for folder in FOLDERS.holds}
    assert after == (before - gone) | come
    held = {path.name for path in (moved / pdm.CAPABILITY).iterdir() if path.is_dir()}
    assert held & set(pdm.FILE_FOLDERS) == {"pictures"}


def test_after_the_move_the_folders_themselves_keep_the_order(moved: Path) -> None:
    assert as_they_lie(moved / pdm.LIB) == []


def test_what_moved_runs_and_reads_each_file_as_before(moved: Path) -> None:
    """Every module and every command is loaded, so each import finds what it names, and each file
    a module reads by its place is the one it read before."""
    commands = [f"{name}.py" for name in ("check", *pd.COMMANDS)]
    names = list(FOLDERS.modules)
    dotted = [f"{folder.replace('/', '.')}.{name}" for name, folder in FOLDERS.modules.items()]
    before = load("product-development", *names, *commands)[: len(names)]
    after = load(moved / pdm.CAPABILITY / "scripts", *dotted, *commands)[: len(names)]
    assert read_by_place(names, after) == read_by_place(names, before) != {}


def read_by_place(names: Sequence[str], modules: Sequence[ModuleType]) -> dict[str, Any]:
    """What each module that finds a file by its place reads there: the files each path it holds
    names, the parts of the explorer's page and the shared looks of every page among them."""
    found: dict[str, Any] = {}
    for name, module in zip(names, modules, strict=True):
        for held, value in vars(module).items():
            if isinstance(value, Path) and value.is_file():
                found[f"{name}.{held}"] = _text(value)
    by_name = dict(zip(names, modules, strict=True))
    found["explorer"] = by_name["explorer_page"].of({})
    found["shows"] = by_name["page_base"].shows("A page", [], [], "")
    return found


def test_the_move_writes_each_path_anew_where_a_document_names_it(moved: Path) -> None:
    """Each document names every file of the shared code by where it now lies."""
    lib = f"{pdm.LIB}/"
    sketcher = _text(moved / pdm.CAPABILITY / "agents/product-sketcher.md")
    assert f"- {lib}sketches/checks/limits.yaml\n" in sketcher
    assert "sketching/" not in sketcher
    kinds = _text(moved / "tech-docs/pkit/fillers/pkit/good-practice/kinds.yaml")
    assert f"- {lib}pages/base/page_base.py\n" in kinds
    old = [f"{lib}{name}.py" for name in FOLDERS.modules]
    assert [path for path in old if path in kinds] == []
    package = _text(moved / pdm.CAPABILITY / "package.yaml")
    assert "`scripts/_lib/pictures/limits.yaml`" in package


@pytest.mark.process("the move has ruff lay the imports of the commands out")
def test_running_the_move_again_changes_nothing(
    moved: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = files_of(moved)
    assert pdm.main(["--root", str(moved)]) == 0
    assert "Nothing to move" in capsys.readouterr().out
    assert files_of(moved) == before


@pytest.mark.parametrize("new", ["scripts/_lib/new_part.py", "pages/new_part.css"])
def test_the_move_refuses_what_is_on_no_list_and_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], new: str
) -> None:
    copy_into(tmp_path)
    (tmp_path / pdm.CAPABILITY / new).write_text("", encoding="utf-8")
    before = files_of(tmp_path)
    assert pdm.main(["--root", str(tmp_path)]) == 1
    assert new in capsys.readouterr().err
    assert files_of(tmp_path) == before
