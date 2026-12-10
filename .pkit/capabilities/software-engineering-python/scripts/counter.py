"""software-engineering-python capability — the counter, on the project's interpreter: the
bundle's measures of size and complexity, its caps on comments, and the forms of suppression
its files hold ([software-engineering-python:DEC-001-python-floor] points 4, 5, 7 and 12).

The bundle's command runs it with the project's own interpreter, as
`python -I <scripts> count`, so it reads the syntax of the Python the project writes
(DEC-001 point 3). It takes one JSON document on standard input, `{"tree", "files",
"tests", "caps"}`, and prints one: the files' measures, the forms of suppression they hold,
its own findings, and the files it could not parse. It parses only code: the command reads the
numbers and the project's settings, and hands it what it needs.

**The measures,** each counted as the ruff rule that ships its default counts it, so a test
can compare the two (DEC-001 point 4):

- `file-lines`: the lines of a `.py` file, as the file has them.
- `function-statements`: a function's statements, as PLR0915 counts them.
- `complexity`: a function's McCabe complexity, as C901 counts it, save that a function
  nested in it is an item of its own and counts in it alone.
- `parameters`: a function's parameters, as PLR0913 counts them: positional and
  keyword-only ones, neither `*args` nor `**kwargs`, nor the first parameter of a method
  that takes its instance or class, nor one ruff's default reads as a dummy. A test
  function's and a fixture's are not counted (`value` 0).

**The caps on comments** (DEC-001 point 12), each in force where the input gives its number,
are read by `_lib.comments`: each line a comment block counts past `comment-lines`, and each
paragraph of a module's, a class's or a function's docstring past `docstring-paragraphs`, is
a finding of that rule.

A stub file (`.pyi`) is not measured, nor held to the caps. A function is named by its
qualified name (DEC-001 point 5): a setter or deleter after its property, as
`Account.balance.setter`; a declaration under `typing.overload` not at all; other definitions
of one name in one scope as one item at the largest of their values.

**The forms of suppression** (DEC-001 point 7) are read by `_lib.forms`, and reported for
every file the counter reads. An item a `# floor: allow[...]` on its `def` line excepts from
a measure is not measured under it, nor a file's lines where the form stands alone on a line
before the file's first statement.

Standard library only, on every Python from 3.9.
"""

from __future__ import annotations

import ast
import fnmatch
import json
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from _lib import answer, comments, forms, syntax
from _lib.answer import COMPLEXITY, FILE_LINES, PARAMETERS, STATEMENTS

#: ruff's default `dummy-variable-rgx`: a parameter it matches is not counted by PLR0913.
DUMMY = re.compile(r"^(_+|(_+[a-zA-Z0-9_]*[a-zA-Z0-9]+?))$")

#: pytest's defaults, where the project's settings give none.
DEFAULT_TEST_FILES = ("test_*.py", "*_test.py")
DEFAULT_TEST_FUNCTIONS = ("test",)


@dataclass
class Item:
    """One function's measures, under its qualified name."""

    name: str
    start: int
    end: int
    values: dict[str, int] = field(default_factory=dict)


# --- the measures, as ruff's rules count them --------------------------------------------


def complexity(body: list[ast.stmt]) -> int:
    """The McCabe complexity `body` adds, as ruff's C901 counts it, but a nested function
    adds nothing: it is an item of its own (DEC-001 point 4)."""
    total = 0
    for stmt in body:
        node: Any = stmt
        if isinstance(node, ast.If):
            total += 1 + complexity(node.body)
            orelse = node.orelse
            while orelse:
                if len(orelse) == 1 and isinstance(orelse[0], ast.If):
                    total += 1 + complexity(orelse[0].body)
                    orelse = orelse[0].orelse
                else:
                    total += complexity(orelse)
                    break
        elif isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
            total += 1 + complexity(node.body) + complexity(node.orelse)
        elif isinstance(node, (ast.With, ast.AsyncWith, ast.ClassDef)):
            total += complexity(node.body)
        elif syntax.is_kind(node, "Match"):
            total += sum(1 + complexity(case.body) for case in node.cases)
            if node.cases and _irrefutable(node.cases[-1]):
                total -= 1
        elif isinstance(node, ast.Try) or syntax.is_kind(node, "TryStar"):
            total += complexity(node.body) + (1 if node.orelse else 0)
            total += complexity(node.orelse) + complexity(node.finalbody)
            total += sum(1 + complexity(handler.body) for handler in node.handlers)
    return total


def _irrefutable(case: Any) -> bool:
    """Whether a `match` case catches every subject, as `case _` and `case x` do."""
    if case.guard is not None:
        return False
    pattern = case.pattern
    while type(pattern).__name__ == "MatchAs" and pattern.pattern is not None:
        pattern = pattern.pattern
    if type(pattern).__name__ == "MatchAs":
        return True
    if type(pattern).__name__ == "MatchOr":
        return any(type(p).__name__ == "MatchAs" and p.pattern is None for p in pattern.patterns)
    return False


def parameters(node: ast.FunctionDef | ast.AsyncFunctionDef, method: bool) -> int:
    """The parameters PLR0913 counts (module docstring)."""
    args = node.args
    positional = [*args.posonlyargs, *args.args]
    if method and positional and not syntax.decorated(node, "staticmethod"):
        positional = positional[1:]
    return sum(1 for arg in [*positional, *args.kwonlyargs] if not DUMMY.match(arg.arg))


# --- the items of a file -----------------------------------------------------------------


def _accessor(node: ast.AST) -> str | None:
    """`setter` or `deleter` where a property's accessor decorates `node`."""
    for decorator in getattr(node, "decorator_list", []):
        if isinstance(decorator, ast.Attribute) and decorator.attr in ("setter", "deleter"):
            return decorator.attr
    return None


def _fixture_names(tree: ast.Module) -> set[str]:
    """The names a fixture's decorator goes by in this file: `fixture`, under any name it is
    imported as."""
    names = {"fixture"}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            names.update(
                alias.asname or alias.name for alias in node.names if alias.name == "fixture"
            )
    return names


def _is_fixture(node: ast.AST, fixtures: set[str]) -> bool:
    for decorator in getattr(node, "decorator_list", []):
        target = decorator.func if isinstance(decorator, ast.Call) else decorator
        if isinstance(target, ast.Attribute) and target.attr == "fixture":
            return True
        if isinstance(target, ast.Name) and target.id in fixtures:
            return True
    return False


def _is_test(name: str, patterns: list[str]) -> bool:
    """Whether pytest takes a function of this name for a test: a pattern with a glob
    character is a glob, any other a prefix."""
    for pattern in patterns:
        if any(c in pattern for c in "*?["):
            if fnmatch.fnmatchcase(name, pattern):
                return True
        elif name.startswith(pattern):
            return True
    return False


class _Walker:
    def __init__(self, tree: ast.Module, test_file: bool, test_functions: list[str]) -> None:
        self.items: dict[str, Item] = {}
        self.def_lines: dict[int, str] = {}
        self.docstrings: list[comments.Docstring] = []
        self.fixtures = _fixture_names(tree)
        self.test_file = test_file
        self.test_functions = test_functions
        self._scope(tree.body, [], in_class=False)

    def _scope(self, body: list[ast.stmt], prefix: list[str], in_class: bool) -> None:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self._function(node, prefix, in_class)
            elif isinstance(node, ast.ClassDef):
                self.docstring(".".join([*prefix, node.name]), node.body)
                self._scope(node.body, [*prefix, node.name], in_class=True)
            else:
                for inner in syntax.bodies(node):
                    self._scope(inner, prefix, in_class)

    def docstring(self, name: str, body: list[ast.stmt]) -> None:
        """Keep the docstring that opens `body`, under its owner's `name`."""
        node = syntax.docstring(body)
        if node is not None:
            constant: Any = node.value
            last = node.end_lineno or node.lineno
            self.docstrings.append(comments.Docstring(name, node.lineno, last, str(constant.value)))

    def _function(
        self, node: ast.FunctionDef | ast.AsyncFunctionDef, prefix: list[str], in_class: bool
    ) -> None:
        name = ".".join([*prefix, node.name])
        accessor = _accessor(node)
        if accessor is not None:
            name = f"{name}.{accessor}"
        self._scope(node.body, [*prefix, node.name], in_class=False)
        if syntax.decorated(node, "overload"):
            return
        self.docstring(name, node.body)
        uncounted = _is_fixture(node, self.fixtures) or (
            self.test_file and _is_test(node.name, self.test_functions)
        )
        values = {
            STATEMENTS: syntax.statements(node.body),
            COMPLEXITY: complexity(node.body) + 1,
            PARAMETERS: 0 if uncounted else parameters(node, in_class),
        }
        end = getattr(node, "end_lineno", None) or node.lineno
        start = min([node.lineno, *(d.lineno for d in node.decorator_list)])
        self.def_lines[node.lineno] = name
        known = self.items.get(name)
        if known is None:
            self.items[name] = Item(name, start, end, values)
            return
        for measure, value in values.items():
            known.values[measure] = max(known.values[measure], value)
        known.start, known.end = min(known.start, start), max(known.end, end)


# --- one file, and the run ---------------------------------------------------------------


def _measure(
    path: str, name: str | None, measure: str, value: int, start: int, end: int
) -> dict[str, Any]:
    return {
        "measure": measure,
        "file": path,
        "item": name,
        "value": value,
        "start": start,
        "end": end,
    }


def _allowed(
    allows: list[forms.Allow], def_lines: dict[int, str], first: int | None
) -> dict[str, set[str]]:
    """The measures each item is excepted from, by its qualified name, or `""` for the file:
    a `# floor: allow[...]` on a function's `def` line, or alone on a line before the file's
    first statement."""
    allowed: dict[str, set[str]] = {}
    for allow in allows:
        known = {n for n in allow.names if n in answer.MEASURES}
        if allow.line in def_lines:
            allowed.setdefault(def_lines[allow.line], set()).update(known)
        elif allow.alone and (first is None or allow.line < first):
            allowed.setdefault("", set()).update(known)
    return allowed


def count_file(
    path: str,
    source: str,
    test_files: list[str],
    test_functions: list[str],
    caps: Mapping[str, int] | None = None,
) -> dict[str, Any]:
    """The measures, forms and findings of one file, `caps` the numbers of the caps on
    comments in force; `unparsed` where it does not parse."""
    try:
        tree = ast.parse(source, filename=path)
    except (SyntaxError, ValueError) as exc:
        return {"unparsed": f"{type(exc).__name__}: {exc}"}
    stub = path.endswith(".pyi")
    base = path.rsplit("/", 1)[-1]
    test_file = any(fnmatch.fnmatchcase(base, p) for p in test_files)
    walker = _Walker(tree, test_file, test_functions)
    first = syntax.first_statement(tree)
    read = forms.read(path, source, first)
    allowed = _allowed(read.allows, walker.def_lines, first)
    measures: list[dict[str, Any]] = []
    findings = list(read.findings)
    if not stub:
        walker.docstring(path, tree.body)
        found = comments.blocks(comments.read(source), read.lines)
        findings.extend(comments.over(path, found, walker.docstrings, caps or {}))
        if FILE_LINES not in allowed.get("", set()):
            lines = len(source.splitlines())
            measures.append(_measure(path, None, FILE_LINES, lines, 1, max(lines, 1)))
        for item in walker.items.values():
            excepted = allowed.get(item.name, set())
            for measure in (STATEMENTS, COMPLEXITY, PARAMETERS):
                if measure not in excepted:
                    measures.append(
                        _measure(
                            path, item.name, measure, item.values[measure], item.start, item.end
                        )
                    )
    return {"measures": measures, "exceptions": read.reported, "findings": findings}


def main() -> int:
    data = json.loads(sys.stdin.read())
    tree = str(data["tree"])
    tests = data.get("tests") or {}
    test_files = list(tests.get("files") or DEFAULT_TEST_FILES)
    test_functions = list(tests.get("functions") or DEFAULT_TEST_FUNCTIONS)
    caps = {str(name): int(value) for name, value in (data.get("caps") or {}).items()}
    found: dict[str, Any] = {"measures": [], "exceptions": [], "findings": [], "unparsed": {}}
    for path in data["files"]:
        try:
            with open(f"{tree}/{path}", encoding="utf-8") as handle:
                source = handle.read()
        except (OSError, UnicodeDecodeError) as exc:
            found["unparsed"][path] = f"{type(exc).__name__}: {exc}"
            continue
        counted = count_file(path, source, test_files, test_functions, caps)
        if "unparsed" in counted:
            found["unparsed"][path] = counted["unparsed"]
            continue
        for key in ("measures", "exceptions", "findings"):
            found[key].extend(counted[key])
    print(json.dumps(found))
    return 0
