"""Each project-management script's header declares every library it may import (#3668).

A script runs as `uv run --script`, where only the libraries its PEP 723 header
lists are installed (DEC-017). The suite runs it where everything is installed, so
a script that reaches a shared module needing a library its header does not list
passes every other test, and stops at start on a real run with "No module named".

The reach is read from the source, module by module: what a script imports, from
`_lib` or by name of a sibling script it loads by file, and what each of those
imports in turn. An import inside a function counts as well as one at the top, so
the reach errs toward more: a function that may run needs what it imports.
"""

from __future__ import annotations

import ast
import functools
import importlib.metadata
import re
import sys
import tomllib
from collections.abc import Iterator
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts"
LIBRARY = "_lib"

#: A PEP 723 metadata block, as the specification's reference regular expression reads it.
_BLOCK = re.compile(r"(?m)^# /// (?P<type>[a-zA-Z0-9-]+)$\s(?P<content>(^#(| .*)$\s)+)^# ///$")
#: The distribution a dependency names, ahead of its version and markers.
_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*")


def _normalised(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


@functools.cache
def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


@functools.cache
def _providers() -> dict[str, list[str]]:
    """The distributions that provide each importable top-level name here."""
    return dict(importlib.metadata.packages_distributions())


def declared(script: Path) -> set[str]:
    """The distributions `script`'s header lists, by their normalised names."""
    text = script.read_text(encoding="utf-8")
    blocks = [m for m in _BLOCK.finditer(text) if m["type"] == "script"]
    assert len(blocks) == 1, f"{script.name} has {len(blocks)} `script` metadata blocks"
    content = "".join(
        line[2:] if line.startswith("# ") else line[1:]
        for line in blocks[0]["content"].splitlines(keepends=True)
    )
    dependencies = tomllib.loads(content).get("dependencies", [])
    assert isinstance(dependencies, list)
    names = (_NAME.match(str(each)) for each in dependencies)
    return {_normalised(name[0]) for name in names if name}


class Folder:
    """A scripts folder: its scripts by file name, and its library's modules by name."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.scripts = {path.name: path for path in root.glob("*.py")}
        self.library = {
            path.stem: path for path in (root / LIBRARY).glob("*.py") if path.stem != "__init__"
        }

    def library_module(self, dotted: str) -> Path | None:
        """The library module a dotted import names: `_lib.x` as a script imports it, or `x`
        as a library module imports it where `_lib` itself is on the path."""
        parts = dotted.split(".")
        if parts[0] == LIBRARY:
            return self.library.get(parts[1]) if len(parts) > 1 else None
        return self.library.get(parts[0])

    def imports(self, path: Path) -> Iterator[str]:
        """Each module `path` imports, anywhere in it, as dotted names. `from _lib import x`
        names `_lib.x`, which is the module it may well be."""
        for node in ast.walk(_tree(path)):
            if isinstance(node, ast.Import):
                yield from (alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
                yield node.module
                yield from (f"{node.module}.{alias.name}" for alias in node.names)

    def loaded_scripts(self, path: Path) -> Iterator[Path]:
        """Each sibling script `path` loads by file into its own process, which it does by
        `spec_from_file_location` with the script's file name as a string."""
        tree = _tree(path)
        names = {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
        if "spec_from_file_location" not in names:
            return
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if node.value in self.scripts and self.scripts[node.value] != path:
                    yield self.scripts[node.value]

    def third_party(self, script: Path) -> dict[str, set[str]]:
        """Each module outside the standard library and the folder that a run of `script`
        may import, by its top-level name, with the files that import it."""
        found: dict[str, set[str]] = {}
        todo, seen = [script], set[Path]()
        while todo:
            path = todo.pop()
            if path in seen:
                continue
            seen.add(path)
            todo.extend(self.loaded_scripts(path))
            for dotted in self.imports(path):
                module = self.library_module(dotted)
                top = dotted.partition(".")[0]
                if module is not None:
                    todo.append(module)
                elif top not in sys.stdlib_module_names and top != LIBRARY:
                    found.setdefault(top, set()).add(str(path.relative_to(self.root)))
        return found


def undeclared(folder: Folder, script: Path) -> dict[str, set[str]]:
    """What a run of `script` may import that no distribution its header lists provides."""
    providers = _providers()
    listed = declared(script)
    return {
        name: where
        for name, where in folder.third_party(script).items()
        if not {_normalised(each) for each in providers.get(name, [])} & listed
    }


PM = Folder(SCRIPTS_DIR)


@pytest.mark.parametrize("script", sorted(PM.scripts.values()), ids=lambda path: path.name)
def test_each_script_declares_every_library_it_may_import(script: Path) -> None:
    missing = undeclared(PM, script)
    assert missing == {}, f"{script.name}'s header does not declare what it imports: " + "; ".join(
        f"`{name}`, imported in {', '.join(sorted(where))}"
        for name, where in sorted(missing.items())
    )


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _header(*dependencies: str) -> str:
    listed = "".join(f'#   "{each}",\n' for each in dependencies)
    return f'# /// script\n# requires-python = ">=3.10"\n# dependencies = [\n{listed}# ]\n# ///\n'


def test_a_library_a_shared_module_needs_is_found_through_each_way_it_is_reached(
    tmp_path: Path,
) -> None:
    """Reached from a script through `from _lib import`, through the name a library module
    gives its sibling where `_lib` itself is on the path, inside a function, and through a
    script loaded by file. A header that lists the library answers it."""
    gate = "try:\n    from _lib import check\nexcept ImportError:\n    import check\n"
    loads = "import importlib.util\nimportlib.util.spec_from_file_location('m', 'direct.py')\n"
    _write(tmp_path / LIBRARY / "__init__.py", "")
    _write(tmp_path / LIBRARY / "gate.py", gate)
    _write(tmp_path / LIBRARY / "check.py", "def match():\n    import pathspec\n")
    _write(tmp_path / "direct.py", _header("ruamel.yaml>=0.18") + "from _lib import gate\n")
    _write(tmp_path / "lands.py", _header("ruamel.yaml>=0.18") + loads)
    _write(tmp_path / "declares.py", _header("pathspec>=0.12") + "from _lib import gate\n")
    folder = Folder(tmp_path)

    assert undeclared(folder, folder.scripts["direct.py"]) == {"pathspec": {"_lib/check.py"}}
    assert undeclared(folder, folder.scripts["lands.py"]) == {"pathspec": {"_lib/check.py"}}
    assert undeclared(folder, folder.scripts["declares.py"]) == {}
