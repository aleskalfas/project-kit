"""Each project-management script's header declares every library it may import (#3668).

A script runs as `uv run --script`, where only the libraries its PEP 723 header
lists are installed (DEC-017). The suite runs it where everything is installed, so
a script that reaches a shared module needing a library its header does not list
passes every other test, and stops at start on a real run with "No module named".

The reach is read from the source, module by module: what a script imports, from
`_lib` or by name of a sibling script it loads by file, and what each of those
imports in turn. An import inside a function counts as well as one at the top, so
the reach errs toward more: a function that may run needs what it imports.

A sibling script a script starts in a child under its own interpreter,
`sys.executable`, is in the reach too: the child runs where only the starting
script's header was installed, so that header lists what the child imports (#3794).
"""

from __future__ import annotations

import ast
import functools
import importlib.metadata
import os
import re
import subprocess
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
    """A scripts folder: its scripts by file name, and its library's modules by name, each
    with its files: one, or for a package every file it holds, which import each other."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.scripts = {path.name: path for path in root.glob("*.py")}
        self.library: dict[str, tuple[Path, ...]] = {
            path.stem: (path,) for path in (root / LIBRARY).glob("*.py") if path.stem != "__init__"
        }
        for package in (root / LIBRARY).glob("*/__init__.py"):
            self.library[package.parent.name] = tuple(sorted(package.parent.rglob("*.py")))

    def library_module(self, dotted: str) -> tuple[Path, ...] | None:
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

    def run_scripts(self, path: Path) -> Iterator[Path]:
        """Each sibling script `path` runs under its own interpreter, naming the script's
        file name as a string: loaded by file into its own process, by
        `spec_from_file_location`, or started in a child by `sys.executable`."""
        tree = _tree(path)
        loads = any(
            isinstance(node, ast.Attribute) and node.attr == "spec_from_file_location"
            for node in ast.walk(tree)
        )
        starts = any(
            isinstance(node, ast.Attribute)
            and node.attr == "executable"
            and isinstance(node.value, ast.Name)
            and node.value.id == "sys"
            for node in ast.walk(tree)
        )
        if not (loads or starts):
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
            todo.extend(self.run_scripts(path))
            for dotted in self.imports(path):
                module = self.library_module(dotted)
                top = dotted.partition(".")[0]
                if module is not None:
                    todo.extend(module)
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


def test_a_library_package_is_in_the_reach_with_every_file_it_holds(tmp_path: Path) -> None:
    """Reached as `_lib.notes` or, where `_lib` itself is on the path, as `notes`, and a
    file only the package's own relative import reaches counts too."""
    user = (
        "try:\n    from _lib.notes import read\nexcept ImportError:\n    from notes import read\n"
    )
    _write(tmp_path / LIBRARY / "__init__.py", "")
    _write(tmp_path / LIBRARY / "notes" / "__init__.py", "from .reader import read\n")
    _write(tmp_path / LIBRARY / "notes" / "reader.py", "import pathspec\n")
    _write(tmp_path / LIBRARY / "uses.py", user)
    _write(tmp_path / "reads.py", _header("ruamel.yaml>=0.18") + "from _lib import uses\n")
    _write(tmp_path / "declares.py", _header("pathspec>=0.12") + "from _lib import uses\n")
    folder = Folder(tmp_path)

    missing = undeclared(folder, folder.scripts["reads.py"])
    assert missing == {"pathspec": {"_lib/notes/reader.py"}}
    assert undeclared(folder, folder.scripts["declares.py"]) == {}


def test_a_script_started_in_a_child_under_the_same_interpreter_is_in_the_reach(
    tmp_path: Path,
) -> None:
    """A sibling started by `sys.executable`, from the script itself or from a library
    module it imports, needs its libraries from the starting script's header (#3794)."""
    start = "import subprocess, sys\nsubprocess.run([sys.executable, 'moves.py'])\n"
    _write(tmp_path / LIBRARY / "__init__.py", "")
    _write(tmp_path / LIBRARY / "composed.py", "def move():\n    " + start.replace("\n", "\n    "))
    _write(tmp_path / "moves.py", _header("pathspec>=0.12") + "import pathspec\n")
    _write(tmp_path / "starts.py", _header("ruamel.yaml>=0.18") + start)
    _write(tmp_path / "composes.py", _header("ruamel.yaml>=0.18") + "from _lib import composed\n")
    _write(tmp_path / "covers.py", _header("ruamel.yaml>=0.18", "pathspec>=0.12") + start)
    folder = Folder(tmp_path)

    assert undeclared(folder, folder.scripts["starts.py"]) == {"pathspec": {"moves.py"}}
    assert undeclared(folder, folder.scripts["composes.py"]) == {"pathspec": {"moves.py"}}
    assert undeclared(folder, folder.scripts["covers.py"]) == {}


# --- the real path: a sibling started where only the caller's header is installed ---

#: Put first on a child's path, it lets the child import, of the distributions installed
#: here, only those named in `PM_TEST_DISTRIBUTIONS`, as `uv run --script` installs only
#: those the header lists and what they require. Every process started under it inherits it.
_ONLY_DECLARED = """\
import importlib.abc
import importlib.metadata
import os
import re
import sys


def _normalised(name):
    return re.sub(r"[-_.]+", "-", name).lower()


_ALLOWED = set(os.environ["PM_TEST_DISTRIBUTIONS"].split())
_PROVIDERS = importlib.metadata.packages_distributions()


class _OnlyDeclared(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if "." in name:
            return None
        providers = {_normalised(each) for each in _PROVIDERS.get(name, [])}
        if providers and not providers & _ALLOWED:
            raise ModuleNotFoundError(f"No module named {name!r}", name=name)
        return None


sys.meta_path.insert(0, _OnlyDeclared())
"""

#: Load the caller by file, as `uv run --script` runs it, and call the function that
#: starts its sibling, at a capability root that does not exist. The sibling, once it
#: has imported everything it needs, refuses the root and exits 2.
_CALL = """\
import importlib.util
import sys
from pathlib import Path

scripts, caller, absent = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
sys.path.insert(0, str(scripts))
spec = importlib.util.spec_from_file_location("caller", scripts / caller)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
sys.exit({call})
"""

_STARTS = {
    "promote-issue.py": "module._invoke_move_issue(42, 'backlog', 'a reason', absent, False)",
    "close-issue.py": (
        "module.composed_move.invoke_move_issue("
        "42, 'done', capability_root_arg=absent, allow_foreign_repo=False)"
    ),
    "close-milestone.py": (
        "module._run_edit_issue("
        "42, 8, 'a reason', capability_root=absent, allow_foreign_repo=False)"
    ),
}


def _with_requirements(distributions: set[str]) -> set[str]:
    """`distributions` and every distribution they require, as installed here; a
    requirement only an extra asks for is left out."""
    found, todo = set[str](), list(distributions)
    while todo:
        name = todo.pop()
        if name in found:
            continue
        found.add(name)
        try:
            requires = importlib.metadata.requires(name) or []
        except importlib.metadata.PackageNotFoundError:
            continue
        for requirement in requires:
            matched = _NAME.match(requirement)
            if matched and "extra" not in requirement.partition(";")[2]:
                todo.append(_normalised(matched[0]))
    return found


@pytest.mark.process(
    "the sibling is started in a child under the caller's interpreter, which sees only "
    "the distributions the caller's header lists"
)
@pytest.mark.parametrize("caller", sorted(_STARTS), ids=str)
def test_a_caller_starts_its_sibling_where_only_its_own_header_is_installed(
    caller: str, tmp_path: Path
) -> None:
    """promote-issue and close-issue start move-issue, and close-milestone starts
    edit-issue, under their own interpreter. The sibling gets past its imports and
    reaches its own first refusal, with no module missing (#3794)."""
    site = tmp_path / "site"
    _write(site / "sitecustomize.py", _ONLY_DECLARED)
    environment = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(filter(None, [str(site), os.environ.get("PYTHONPATH")])),
        "PM_TEST_DISTRIBUTIONS": " ".join(sorted(_with_requirements(declared(PM.scripts[caller])))),
    }
    code = _CALL.format(call=_STARTS[caller])

    run = subprocess.run(
        [sys.executable, "-c", code, str(SCRIPTS_DIR), caller, str(tmp_path / "absent")],
        capture_output=True,
        text=True,
        env=environment,
        cwd=tmp_path,
        check=False,
    )

    assert "No module named" not in run.stderr, run.stderr
    assert "error: project-management capability not found." in run.stderr, run.stderr
    assert run.returncode == 2, run.stderr
