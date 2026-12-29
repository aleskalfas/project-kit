"""The folders of product-development's shared code (ADR-129 points 3 and 6): the main folders stand
in one order, and each module uses only its own and those before it; in `pages/`, no page uses
another's folder, and none reads the person's files."""

from __future__ import annotations

import ast
from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest

from tests.product_development_library import LIB

#: What lies in no folder: `backbone`, which the tests of every capability find by its exact name.
STAY = ("__init__", "backbone")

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
    found += [f"two modules are named `{name}`" for name in at if names.count(name) > 1]
    strays = {name for name, folder in at.items() if folder.split("/")[0] not in order}
    found += [f"`{name}` lies in `{at[name]}/`, which has no place in the order" for name in strays]
    at = {name: folder for name, folder in at.items() if name not in strays}
    for name in at:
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
    names from."""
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


def as_they_lie(lib: Path) -> list[str]:
    """What breaks the order in the shared code `lib`, by the folders themselves."""
    stay = [lib / f"{name}.py" for name in STAY]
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
    assert as_they_lie(LIB) == []


#: A small library that keeps the order: for each module, its folder and its code.
SOUND = {
    "model": ("common", ""),
    "acting": ("records", "from _lib.common import model"),
    "looks": ("application/status", "from _lib.records.acting import Context"),
    "page_base": ("pages/base", "from _lib.common import model_names"),
    "model_names": ("common", ""),
    "card_frame": ("pages/blocks", "from _lib.pages.base import page_base"),
    "cards": (
        "pages/cards",
        "from _lib.application.status import looks\nfrom _lib.pages.blocks import card_frame",
    ),
    "maps": ("pages/maps", "from _lib.pages.blocks.card_frame import of"),
    "person_page": ("pages", "from _lib.records import acting"),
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
            {
                "acting": (
                    "records",
                    "def late():\n    from _lib.application.status.looks import of",
                )
            },
            "`acting` in `records/` uses `looks` in `application/status/`, a later folder",
        ),
        (
            {"acting": ("records", "from _lib.application.status import looks")},
            "`acting` in `records/` uses `looks` in `application/status/`, a later folder",
        ),
        (
            {"page_base": ("pages/base", "from _lib.pages.blocks import card_frame")},
            "`page_base` in `pages/base/` uses `card_frame` in `pages/blocks/`, a later folder",
        ),
        (
            {"card_frame": ("pages/blocks", "from _lib.pages.cards import cards")},
            "`card_frame` in `pages/blocks/` uses `cards` in `pages/cards/`, a later folder",
        ),
        (
            {"maps": ("pages/maps", "from _lib.pages.cards.cards import small")},
            "`maps` in `pages/maps/` uses `cards` in `pages/cards/`, which is another page's",
        ),
        ({"new_part": ("", "")}, "`new_part` lies in no folder"),
        ({"new_part": ("misc", "")}, "`new_part` lies in `misc/`, which has no place in the order"),
        (
            {"cards": ("pages/cards", "from _lib.common import model")},
            "`cards` in `pages/cards/` reads the person's files, through `model`",
        ),
        (
            {"card_frame": ("pages/blocks", "from _lib.records.acting import Context")},
            "`card_frame` in `pages/blocks/` reads the person's files, through `acting`",
        ),
    ],
    ids=[
        "a-later-folder-by-its-module",
        "a-later-folder",
        "the-base-uses-a-block",
        "a-block-uses-a-page",
        "another-page",
        "no-folder",
        "no-main-folder",
        "a-page-reads-the-files",
        "a-block-knows-where-they-lie",
    ],
)
def test_what_breaks_the_order_is_named(changed: dict[str, tuple[str, str]], said: str) -> None:
    assert broken(**changed) == [said]


def test_a_name_two_modules_share_is_named() -> None:
    placed = [("words", "common"), ("words", "records")]
    assert faults(("common", "records"), placed, {"words": ""}) == ["two modules are named `words`"]
