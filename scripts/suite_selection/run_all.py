"""The files whose change runs the whole suite, whatever the map says (ADR-114 point 4).

The selector keeps here the paths of each role the record names, so this module is
where the tests README sends a reader who asks which files run everything:

- **what sets up or runs the tests:** each `conftest.py`, with the modules it imports;
  every Python file under `tests/` that is no test module, so the helpers, the
  package files, the runner's plugins and the recorder; the table the slices are cut
  by; the runner's configuration, the dependency manifest and lock; the aggregator,
  its parts and the short check's decider; the two workflows; and this selector;
- **an added file at a path of such a role:** a configuration file the runner reads,
  a `conftest.py` in the suite or at the root, a file the interpreter loads as it
  starts, a file that pins the interpreter's or the tools' version;
- **the backbone's code:** the package under `src/`, and the Python under `.pkit/`
  outside the capabilities and the project's own trees;
- **a file of a kind only programs the trace does not follow read:** a shell script,
  any other executable but Python, code node runs, compiled code, git's own settings,
  a database.

The map never needs to hold such a file, so `tests/reach/build.py` leaves them out of
it (`runs_all`).
"""

from __future__ import annotations

import ast
import posixpath
from collections.abc import Iterable, Sequence
from pathlib import Path, PurePosixPath

from scripts.suite_selection.change import ADDED, Changed

#: Files that set up or run the tests, by their paths from the root.
SETUP_FILES = frozenset(
    {
        "pyproject.toml",
        "uv.lock",
        "tests/test_times.json",
        "scripts/check.sh",
        "scripts/ci_parts.py",
        "scripts/short_check.py",
        ".github/workflows/checks.yml",
        ".github/workflows/test-reach.yml",
    }
)

#: Folders every file of which sets up or runs the tests: the selector itself.
SETUP_FOLDERS = ("scripts/suite_selection",)

#: The folder of the suite.
SUITE = "tests"

#: Files at the root the test runner reads its configuration from.
RUNNER_CONFIGURATION = frozenset({"pytest.ini", "tox.ini", "setup.cfg", "conftest.py"})

#: Files the interpreter loads as it starts, wherever they lie on its path: by name,
#: and a path configuration file by its suffix.
INTERPRETER_START = frozenset({"sitecustomize.py", "usercustomize.py"})
PATH_CONFIGURATION = ".pth"

#: Files that pin the interpreter's or the tools' version.
VERSION_PINS = frozenset({".python-version", ".tool-versions", "uv.toml"})

#: The backbone's code.
BACKBONE_PACKAGE = "src"
BACKBONE_TREE = ".pkit"
NOT_BACKBONE = (".pkit/capabilities", ".pkit/project")

#: Kinds of file only programs the trace does not follow read, by suffix and by name.
UNTRACED_SUFFIXES = frozenset(
    {
        ".sh",
        ".bash",
        ".zsh",
        ".js",
        ".mjs",
        ".cjs",
        ".jsx",
        ".ts",
        ".tsx",
        ".so",
        ".dylib",
        ".dll",
        ".wasm",
        ".db",
        ".sqlite",
        ".sqlite3",
    }
)
UNTRACED_NAMES = frozenset(
    {
        ".gitattributes",
        ".gitignore",
        ".gitmodules",
        ".gitconfig",
        ".mailmap",
        ".git-blame-ignore-revs",
        "package.json",
        "package-lock.json",
    }
)


def runs_all(path: str) -> str | None:
    """Why a change to the file at `path` runs the whole suite, whatever the change, or
    None. It reads the path alone: the modules a `conftest.py` imports, an added file's
    role and an executable's mode are `reasons`'."""
    name = posixpath.basename(path)
    suffix = PurePosixPath(name).suffix
    if path in SETUP_FILES or _under(path, SETUP_FOLDERS):
        return "it sets up or runs the tests"
    if name == "conftest.py":
        return "it is a `conftest.py`"
    if _under(path, (SUITE,)) and suffix == ".py" and not _test_module(name):
        return "it is a helper of the suite"
    if path in RUNNER_CONFIGURATION:
        return "the test runner reads its configuration from it"
    if name in INTERPRETER_START or suffix == PATH_CONFIGURATION:
        return "the interpreter loads it as it starts"
    if path in VERSION_PINS:
        return "it pins the interpreter's or the tools' version"
    if _backbone_code(path):
        return "it is the backbone's code"
    if suffix in UNTRACED_SUFFIXES or name in UNTRACED_NAMES:
        return "programs the trace does not follow read it"
    return None


def reasons(change: Iterable[Changed], tree: Path) -> list[str]:
    """Why `change` runs the whole suite, one reason for each file that does, or none.
    `tree` is the merge the run tests, whose `conftest.py` files' imports are read."""
    changed = list(change)
    setup = conftest_closure(tree)
    found: list[str] = []
    for entry in changed:
        why = runs_all(entry.path)
        if why is None and entry.path in setup:
            why = "a `conftest.py` imports it"
        if why is None and entry.how == ADDED and _added_role(entry.path):
            why = "it is added where a file sets up the tests"
        if why is None and entry.executable and not entry.path.endswith(".py"):
            why = "it is an executable the trace does not follow"
        if why is not None:
            found.append(f"`{entry.path}`: {why}")
    return found


def _added_role(path: str) -> bool:
    """An added file at a path the test runner or the interpreter would read as it sets
    up, a `conftest.py` in the suite or at the root among them."""
    name = posixpath.basename(path)
    if name == "conftest.py":
        return path == name or _under(path, (SUITE,))
    return path in RUNNER_CONFIGURATION or path in VERSION_PINS or name in INTERPRETER_START


def _backbone_code(path: str) -> bool:
    if _under(path, (BACKBONE_PACKAGE,)):
        return True
    return (
        _under(path, (BACKBONE_TREE,)) and path.endswith(".py") and not _under(path, NOT_BACKBONE)
    )


def _test_module(name: str) -> bool:
    return name.endswith(".py") and (name.startswith("test_") or name.endswith("_test.py"))


def _under(path: str, folders: Sequence[str]) -> bool:
    return any(path.startswith(f"{folder}/") for folder in folders)


# --- what the conftest files import -----------------------------------------------------


def conftest_closure(tree: Path) -> set[str]:
    """Each `conftest.py` of the suite and at the root, and the modules of `tree` they
    import, read from their text, and the modules those import in turn."""
    roots = [tree / "conftest.py", *sorted((tree / SUITE).rglob("conftest.py"))]
    pending = [p.relative_to(tree).as_posix() for p in roots if p.is_file()]
    seen: set[str] = set()
    while pending:
        path = pending.pop()
        if path in seen:
            continue
        seen.add(path)
        pending += [m for m in _imports(tree, path) if m not in seen]
    return seen


def _imports(tree: Path, path: str) -> list[str]:
    """The modules of `tree` the module at `path` imports, by their paths."""
    try:
        module = ast.parse((tree / path).read_text(encoding="utf-8"))
    except (OSError, ValueError, SyntaxError):
        return []
    package = _package(path)
    names: list[str] = []
    for node in ast.walk(module):
        if isinstance(node, ast.Import):
            names += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parts = package.split(".")[: len(package.split(".")) - node.level + 1]
                base = ".".join([p for p in parts if p] + ([base] if base else []))
            names += [base, *(f"{base}.{alias.name}" for alias in node.names)]
    return [found for name in names if name for found in _module_files(tree, name)]


def _package(path: str) -> str:
    folder = posixpath.dirname(path)
    if folder.startswith(f"{BACKBONE_PACKAGE}/"):
        folder = folder[len(BACKBONE_PACKAGE) + 1 :]
    return folder.replace("/", ".")


def _module_files(tree: Path, name: str) -> list[str]:
    stem = name.replace(".", "/")
    found: list[str] = []
    for base in ("", f"{BACKBONE_PACKAGE}/"):
        for candidate in (f"{base}{stem}.py", f"{base}{stem}/__init__.py"):
            if (tree / candidate).is_file():
                found.append(candidate)
    return found
