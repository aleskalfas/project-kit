"""Move product-development's shared code into its folders (ADR-129 point 7).

The list beside this program, `product_development_folders.yaml`, says which folder each module of
the capability's `scripts/_lib/` goes to, and each style, script or list of limits one module alone
reads. The program moves them, and changes only the lines that name a module or a file:

- each import from `_lib`, in the shared code and in the commands;
- each line that finds a file by its place, `Path(__file__).resolve().parents[2] / ...`, which then
  finds it beside the module;
- each path in the documents the list names.

It gives each folder an `__init__.py` that says what the folder holds, and has `_lib/__init__.py`
name the folders in their order. Then ruff sorts and lays out the imports.

A branch still open at the move takes in the list and this program, adds its own new modules to the
list, runs the program on itself, and then takes in the move. Everything is read and checked before
anything is written, and what was moved already stays as it is, so running it again does nothing, or
completes a run that was cut short.

From the repository root:

    uv run python scripts/product_development_move.py

Exit 0 when all lies in its folder, moved now or before. Exit 1, with nothing changed, on a module
or a file that is on no list, or that lies nowhere, and on a line the program cannot write anew.
"""

from __future__ import annotations

import argparse
import ast
import re
import subprocess
import sys
import textwrap
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ruamel.yaml import YAML

REPO = Path(__file__).resolve().parents[1]
LIST = Path(__file__).with_name("product_development_folders.yaml")
CAPABILITY = ".pkit/capabilities/product-development"
LIB = f"{CAPABILITY}/scripts/_lib"

#: The capability's folders whose files move, and the one program that stays there.
FILE_FOLDERS = ("explorer", "pages", "pictures", "sketching")
STAYS = "pictures/redraw.py"

#: How a module finds a file by its place in the capability.
_PLACE = re.compile(r'Path\(__file__\)\.resolve\(\)\.parents\[2\]((?: / "[^"]+")+)')


class Unfit(Exception):
    """What the program cannot move, and why. Nothing was changed."""


@dataclass(frozen=True)
class Folders:
    """The list: what each folder holds, in order; the folder of each module, as listed, one listed
    twice standing twice; the folder of each file, by its place today in the capability; what stays
    directly in `_lib/`; and the documents that name a module or a file."""

    holds: Mapping[str, str]
    listed: Sequence[tuple[str, str]]
    files: Mapping[str, str]
    stay: Sequence[str]
    documents: Sequence[str]

    @property
    def modules(self) -> dict[str, str]:
        """The folder of each module."""
        return dict(self.listed)

    @property
    def order(self) -> list[str]:
        """The main folders, each of which uses only itself and those before it."""
        return list(dict.fromkeys(folder.split("/")[0] for folder in self.holds))


def read(path: Path = LIST) -> Folders:
    """The list at `path`."""
    data = YAML(typ="safe").load(path.read_text(encoding="utf-8"))
    folders = data["folders"]
    return Folders(
        holds={folder: each["holds"] for folder, each in folders.items()},
        listed=[(name, folder) for folder, each in folders.items() for name in each["modules"]],
        files={file: folder for folder, each in folders.items() for file in each.get("files", ())},
        stay=data["stay"],
        documents=data["name-files"],
    )


def move(root: Path, folders: Folders) -> list[str]:
    """Move the shared code of the capability in the repository at `root` as `folders` says, and
    give what was moved, each by its place before, relative to the capability. Raises Unfit, with
    nothing changed, where something cannot be moved."""
    capability, lib = root / CAPABILITY, root / LIB
    going = _going(capability, folders)
    written = dict(_code(capability, folders))
    written |= dict(_documents(root, folders))
    written[lib / "__init__.py"] = _library(lib / "__init__.py", folders)
    for folder, holds in folders.holds.items():
        written[lib / folder / "__init__.py"] = _docstring(holds)
    for before, after in going.items():
        (capability / after).parent.mkdir(parents=True, exist_ok=True)
        (capability / before).rename(capability / after)
    for path, text in written.items():
        after = going.get(_within(capability, path))
        place = path if after is None else capability / after
        if not place.is_file() or place.read_text(encoding="utf-8") != text:
            place.write_text(text, encoding="utf-8")
    for folder in ("pages/blocks", *FILE_FOLDERS):
        if (capability / folder).is_dir() and not any((capability / folder).iterdir()):
            (capability / folder).rmdir()
    return list(going)


def _within(capability: Path, path: Path) -> str:
    return path.relative_to(capability).as_posix() if path.is_relative_to(capability) else ""


def _going(capability: Path, folders: Folders) -> dict[str, str]:
    """What is still to move, each by its place before with its place after, both relative to the
    capability. Raises Unfit for what is on no list, or lies in neither place."""
    lib = capability / "scripts/_lib"
    listed = {
        f"scripts/_lib/{name}.py": f"scripts/_lib/{folder}/{name}.py"
        for name, folder in folders.listed
    } | {
        file: f"scripts/_lib/{folder}/{PurePosixPath(file).name}"
        for file, folder in folders.files.items()
    }
    stay = {
        STAYS,
        "scripts/_lib/__init__.py",
        *(f"scripts/_lib/{each}.py" for each in folders.stay),
    }
    lying = [
        *lib.glob("*.py"),
        *(
            path
            for folder in FILE_FOLDERS
            for path in (capability / folder).rglob("*")
            if path.is_file() and "__pycache__" not in path.parts
        ),
    ]
    here = {path.relative_to(capability).as_posix() for path in lying}
    if unlisted := sorted(here - listed.keys() - stay):
        raise Unfit(f"on no list in `{LIST.name}`: {', '.join(unlisted)}")
    going = {before: after for before, after in listed.items() if before in here}
    for before, after in listed.items():
        if before not in going and not (capability / after).is_file():
            raise Unfit(f"`{before}` is on the list, and lies neither there nor at `{after}`")
        if before in going and (capability / after).exists():
            raise Unfit(f"`{before}` cannot move: `{after}` is there already")
    return going


# --- the lines that name a module or a file ---------------------------------------------------


def _code(capability: Path, folders: Folders) -> Iterator[tuple[Path, str]]:
    """Each module and each command whose lines change, by where it lies now, as it reads after."""
    scripts = capability / "scripts"
    for path in sorted([*scripts.glob("*.py"), *scripts.glob("_lib/**/*.py")]):
        before = path.read_text(encoding="utf-8")
        after = _imports(path, before, folders)
        if "_lib" in path.parts and path.stem in folders.modules:
            after = _places(path, after, folders)
        if after != before:
            yield path, after


def _imports(path: Path, text: str, folders: Folders) -> str:
    """`text`, the code of `path`, with each import from `_lib` naming the module's folder."""
    lines = text.splitlines(keepends=True)
    found = [
        node
        for node in ast.walk(ast.parse(text))
        if (isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "_lib")
        or (
            isinstance(node, ast.Import)
            and any(each.name.split(".")[0] == "_lib" for each in node.names)
        )
    ]
    for node in sorted(found, key=lambda each: each.lineno, reverse=True):
        first, last = node.lineno - 1, node.end_lineno or node.lineno
        written = "".join(lines[first:last])
        if isinstance(node, ast.Import) or "#" in written or ";" in written:
            raise Unfit(
                f"`{path.name}`, line {node.lineno}: write it as `from _lib import <module>`"
            )
        lines[first:last] = [" " * node.col_offset + each for each in _anew(node, folders)]
    return "".join(lines)


def _anew(node: ast.ImportFrom, folders: Folders) -> list[str]:
    """The import `node` from `_lib`, as one line for each folder its names now lie in."""
    modules = folders.modules
    package, _, inside = (node.module or "").partition(".")
    by: dict[str, list[ast.alias]] = {}
    for each in node.names:
        if not inside:
            folder = modules.get(each.name, "")
        elif inside in modules and modules.get(each.name) != inside:
            folder = f"{modules[inside]}/{inside}"
        else:  # it names a folder already
            folder = inside.replace(".", "/")
        by.setdefault(folder, []).append(each)
    return [
        f"from {'.'.join([package, *folder.split('/')]).rstrip('.')} import "
        f"{', '.join(ast.unparse(each) for each in names)}\n"
        for folder, names in by.items()
    ]


def _places(path: Path, text: str, folders: Folders) -> str:
    """`text`, the code of the module `path`, with each line that finds a file by its place in the
    capability finding it from the module."""
    own = PurePosixPath(folders.modules[path.stem])

    def beside(found: re.Match[str]) -> str:
        named = "/".join(re.findall(r'"([^"]+)"', found[1]))
        if folders.files.get(named) == str(own):
            return f'Path(__file__).with_name("{PurePosixPath(named).name}")'
        into = {folder for file, folder in folders.files.items() if file.startswith(f"{named}/")}
        if str(own) in into:
            return "Path(__file__).parent"
        if len(into) == 1 and (folder := PurePosixPath(*into)).parent == own.parent:
            return f'Path(__file__).parent.with_name("{folder.name}")'
        raise Unfit(f"`{path.name}` reads `{named}`, which the list lays elsewhere than beside it")

    return _PLACE.sub(beside, text)


def _documents(root: Path, folders: Folders) -> Iterator[tuple[Path, str]]:
    """Each document the list names, with every path of a module or a file written anew."""
    paths = {file: f"scripts/_lib/{folder}/" for file, folder in folders.files.items()} | {
        f"scripts/_lib/{name}.py": f"scripts/_lib/{folder}/" for name, folder in folders.listed
    }
    # A path that lies in a folder of `_lib/` already, such as `_lib/pictures/limits.yaml`, stays.
    named = re.compile(rf"([\w./-]*?)\b({'|'.join(map(re.escape, paths))})\b")

    def anew(found: re.Match[str]) -> str:
        before, path = found.groups()
        if "_lib/" in before:
            return found[0]
        return f"{before}{paths[path]}{PurePosixPath(path).name}"

    for rel in folders.documents:
        text = (root / rel).read_text(encoding="utf-8")
        yield root / rel, named.sub(anew, text)


# --- what each folder says of itself ----------------------------------------------------------


def _docstring(holds: str) -> str:
    return textwrap.fill(f'"""{holds}"""', 100) + "\n"


def _library(path: Path, folders: Folders) -> str:
    """The library's own `__init__.py`, opening with its folders in their order, and naming them in
    `FOLDERS`; as it is, where it does already."""
    text = path.read_text(encoding="utf-8")
    if "FOLDERS = " in text:
        return text
    opening = ast.parse(text).body[0]
    rest = "".join(text.splitlines(keepends=True)[opening.end_lineno or 0 :])
    said = textwrap.fill(
        '"""The product-development capability\'s library, which its commands share, in folders by '
        "what each is for (ADR-129). They stand in one order, and each uses only itself and those "
        "before it:",
        100,
    )
    told = [
        textwrap.fill(f"- `{folder}/`: {folders.holds[folder]}", 100, subsequent_indent="  ")
        for folder in folders.order
    ]
    names = ", ".join(f'"{folder}"' for folder in folders.order)
    return "\n".join([said, "", *told, '"""', f"{rest.rstrip()}", "", ""]) + (
        f"#: The folders, in their order. The test of the order reads it.\nFOLDERS = ({names})\n"
    )


def _laid_out(root: Path) -> None:
    """Have ruff sort the imports of the capability's code and lay them out, as the project does."""
    scripts, settings = root / CAPABILITY / "scripts", REPO / "pyproject.toml"
    for command in (["check", "--quiet", "--select", "I", "--fix"], ["format", "--quiet"]):
        argv = [sys.executable, "-m", "ruff", *command, "--config", str(settings), str(scripts)]
        subprocess.run(argv, check=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Move product-development's shared code into its folders, as "
        f"scripts/{LIST.name} says, and change the lines that name a module or a file.",
        epilog="Example: uv run python scripts/product_development_move.py",
    )
    parser.add_argument(
        "--root", type=Path, default=REPO, help="The repository to move it in, this one by default."
    )
    root = parser.parse_args(argv).root.resolve()
    try:
        moved = move(root, read())
    except Unfit as exc:
        print(f"nothing was moved: {exc}", file=sys.stderr)
        return 1
    _laid_out(root)
    if moved:
        print(f"Moved {len(moved)} modules and files into their folders in `{LIB}/`.")
    else:
        print("Nothing to move: all lies in its folder.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
