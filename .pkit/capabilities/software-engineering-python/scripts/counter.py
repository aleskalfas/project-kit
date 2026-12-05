#!/usr/bin/env python3
"""software-engineering-python capability — the counter: the bundle's measures of size and
complexity, and the forms of suppression its files hold
([software-engineering-python:DEC-001-python-floor] points 4, 5 and 7).

The bundle's command runs it with the project's own interpreter, so it reads the syntax of
the Python the project writes (DEC-001 point 3). It takes one JSON document on standard
input, `{"tree", "files", "tests"}`, and prints one: the files' measures, the forms of
suppression they hold, its own findings, and the files it could not parse. It parses only
code: the command reads the numbers and the project's settings, and hands it what it needs.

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

A stub file (`.pyi`) is not measured. A function is named by its qualified name (DEC-001
point 5): a setter or deleter after its property, as `Account.balance.setter`; a
declaration under `typing.overload` not at all; other definitions of one name in one scope
as one item at the largest of their values.

**The forms of suppression** (DEC-001 point 7), read from the file's comments, each with
the reason after it on its line, or for a form read only alone on its line, the comment on
the line directly above:

- exceptions: ruff's `# noqa: <rules>`, and the counter's `# floor: allow[<measures>]` on a
  function's `def` line, or on a line of its own before a file's first statement;
- loosenings: ruff's `# ruff: noqa: <rules>`, and `# flake8: noqa: <rules>`, which ruff
  reads as it, the formatter's `# fmt: skip`, and its `# fmt: off` and `# yapf: disable`,
  read alone on their line.

A `noqa` is read as ruff reads it: in any case, and with any text after its rules, of which
only the text after a second `#` is its reason. Each form is reported. One with no reason
is a finding of the rule `reason-missing`, and a `# floor: allow[...]` that names no
measure one of `exception-names-nothing`. A `noqa` that names no rule is ruff's own
finding, PGH004, so it is reported with no finding here. An item a `# floor: allow[...]`
excepts from a measure is not measured under it.

Standard library only, on every Python from 3.9.
"""

from __future__ import annotations

import ast
import fnmatch
import io
import json
import re
import sys
import tokenize
from dataclasses import dataclass, field
from typing import Any

FILE_LINES = "file-lines"
STATEMENTS = "function-statements"
COMPLEXITY = "complexity"
PARAMETERS = "parameters"
MEASURES = (FILE_LINES, STATEMENTS, COMPLEXITY, PARAMETERS)

RUFF = "ruff"
COUNTER = "counter"

REASON_MISSING = "reason-missing"
NAMES_NOTHING = "exception-names-nothing"

EXCEPTION = "exception"
LOOSENING = "loosening"

#: ruff's default `dummy-variable-rgx`: a parameter it matches is not counted by PLR0913.
DUMMY = re.compile(r"^(_+|(_+[a-zA-Z0-9_]*[a-zA-Z0-9]+?))$")

#: pytest's defaults, where the project's settings give none.
DEFAULT_TEST_FILES = ("test_*.py", "*_test.py")
DEFAULT_TEST_FUNCTIONS = ("test",)

_REASON = r"(?:\s*#\s*(?P<reason>\S.*?))?\s*$"
_FLOOR_ALLOW = re.compile(r"#\s*floor:\s*allow\[(?P<names>[^\]]*)\]" + _REASON)
# ruff obeys a `noqa` in any case, with any text after its rules; only text after a second
# `#` is its reason. The rules' codes stay upper case, as ruff reads none other.
_NOQA_RULES = r"(?i:noqa)\b(?:\s*:\s*(?P<names>[A-Z]+[0-9]+(?:[\s,]+[A-Z]+[0-9]+)*))?(?P<rest>.*)$"
_RUFF_NOQA = re.compile(r"#\s*(?P<tool>ruff|flake8)\s*:\s*" + _NOQA_RULES)
_NOQA = re.compile(r"#\s*" + _NOQA_RULES)
#: The forms whose blanket use, naming no rule, is ruff's own finding, PGH004.
_BLANKET = ("noqa", "ruff: noqa", "flake8: noqa")
_FMT_SKIP = re.compile(r"#\s*fmt:\s*skip\b" + _REASON)
_ALONE = re.compile(r"#\s*(?:fmt:\s*off|yapf:\s*disable)\s*$")


@dataclass
class Item:
    """One function's measures, under its qualified name."""

    name: str
    start: int
    end: int
    values: dict[str, int] = field(default_factory=dict)


# --- the measures, as ruff's rules count them --------------------------------------------


def statements(body: list[ast.stmt]) -> int:
    """The statements of `body` as ruff's PLR0915 counts them (pylint's convention)."""
    count = 0
    for stmt in body:
        node: Any = stmt
        if isinstance(node, ast.If):
            count += 1 + statements(node.body)
            branch = node
            while branch.orelse:
                count += 1
                if _elif(branch):
                    branch = branch.orelse[0]
                    count += statements(branch.body)
                else:
                    count += statements(branch.orelse)
                    break
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            count += statements(node.body) + statements(node.orelse)
        elif isinstance(node, ast.While):
            count += 1 + statements(node.body) + statements(node.orelse)
        elif _is(node, "Match"):
            count += 1 + sum(1 + statements(case.body) for case in node.cases)
        elif isinstance(node, ast.Try) or _is(node, "TryStar"):
            count += 1 + statements(node.body)
            if node.orelse:
                count += 1 + statements(node.orelse)
            if node.finalbody:
                count += 2 + statements(node.finalbody)
            if len(node.handlers) > 1:
                count += 1
            count += sum(1 + statements(handler.body) for handler in node.handlers)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.With, ast.AsyncWith)):
            count += 1 + statements(node.body)
        elif not isinstance(node, ast.Return):
            count += 1
    return count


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
        elif _is(node, "Match"):
            total += sum(1 + complexity(case.body) for case in node.cases)
            if node.cases and _irrefutable(node.cases[-1]):
                total -= 1
        elif isinstance(node, ast.Try) or _is(node, "TryStar"):
            total += complexity(node.body) + (1 if node.orelse else 0)
            total += complexity(node.orelse) + complexity(node.finalbody)
            total += sum(1 + complexity(handler.body) for handler in node.handlers)
    return total


def _elif(node: ast.If) -> bool:
    """Whether the `if` statement `node` goes on with an `elif`, rather than an `else`
    that holds an `if`: the AST tells them apart only by where the inner `if` starts."""
    inner = node.orelse[0] if len(node.orelse) == 1 else None
    return isinstance(inner, ast.If) and inner.col_offset == node.col_offset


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


def _is(node: ast.AST, name: str) -> bool:
    """Whether `node` is of the class `name`, which an older interpreter may not have."""
    kind = getattr(ast, name, None)
    return kind is not None and isinstance(node, kind)


def parameters(node: ast.FunctionDef | ast.AsyncFunctionDef, method: bool) -> int:
    """The parameters PLR0913 counts (module docstring)."""
    args = node.args
    positional = [*args.posonlyargs, *args.args]
    if method and positional and not _decorated(node, "staticmethod"):
        positional = positional[1:]
    return sum(1 for arg in [*positional, *args.kwonlyargs] if not DUMMY.match(arg.arg))


# --- the items of a file -----------------------------------------------------------------


def _decorator_name(decorator: ast.expr) -> str:
    target = decorator.func if isinstance(decorator, ast.Call) else decorator
    if isinstance(target, ast.Name):
        return target.id
    if isinstance(target, ast.Attribute):
        return target.attr
    return ""


def _decorated(node: ast.AST, name: str) -> bool:
    return any(_decorator_name(d) == name for d in getattr(node, "decorator_list", []))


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


def _bodies(node: ast.stmt) -> list[list[ast.stmt]]:
    """The blocks of statements a compound statement holds, such as an `if`'s branches."""
    found: list[list[ast.stmt]] = []
    for name in ("body", "orelse", "finalbody"):
        block = getattr(node, name, None)
        if isinstance(block, list):
            found.append(block)
    for name in ("handlers", "cases"):
        for part in getattr(node, name, None) or []:
            found.append(part.body)
    return found


class _Walker:
    def __init__(self, tree: ast.Module, test_file: bool, test_functions: list[str]) -> None:
        self.items: dict[str, Item] = {}
        self.def_lines: dict[int, str] = {}
        self.fixtures = _fixture_names(tree)
        self.test_file = test_file
        self.test_functions = test_functions
        self._scope(tree.body, [], in_class=False)

    def _scope(self, body: list[ast.stmt], prefix: list[str], in_class: bool) -> None:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self._function(node, prefix, in_class)
            elif isinstance(node, ast.ClassDef):
                self._scope(node.body, [*prefix, node.name], in_class=True)
            else:
                for inner in _bodies(node):
                    self._scope(inner, prefix, in_class)

    def _function(
        self, node: ast.FunctionDef | ast.AsyncFunctionDef, prefix: list[str], in_class: bool
    ) -> None:
        name = ".".join([*prefix, node.name])
        accessor = _accessor(node)
        if accessor is not None:
            name = f"{name}.{accessor}"
        self._scope(node.body, [*prefix, node.name], in_class=False)
        if _decorated(node, "overload"):
            return
        uncounted = _is_fixture(node, self.fixtures) or (
            self.test_file and _is_test(node.name, self.test_functions)
        )
        values = {
            STATEMENTS: statements(node.body),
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


# --- the forms of suppression ------------------------------------------------------------


def _comments(source: str) -> list[tuple[int, str, bool]]:
    """Each comment: its line, its text, and whether it stands alone on its line."""
    found: list[tuple[int, str, bool]] = []
    lines = source.splitlines()
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type == tokenize.COMMENT:
                row, col = token.start
                alone = not lines[row - 1][:col].strip()
                found.append((row, token.string, alone))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return found


def _names(text: str | None) -> list[str]:
    return [n for n in re.split(r"[\s,]+", text or "") if n]


def _after_hash(rest: str) -> str | None:
    """The reason in what follows a `noqa`'s rules: the text after a second `#`, or none."""
    _, hashed, reason = rest.partition("#")
    return (reason.strip() or None) if hashed else None


class _Forms:
    def __init__(self, path: str) -> None:
        self.path = path
        self.reported: list[dict[str, Any]] = []
        self.findings: list[dict[str, Any]] = []

    def add(
        self, tool: str, kind: str, form: str, line: int, names: list[str], reason: str | None
    ) -> None:
        self.reported.append(
            {
                "tool": tool,
                "file": self.path,
                "line": line,
                "kind": kind,
                "form": form,
                "names": names,
                "reason": reason,
            }
        )
        if reason is None and (names or form not in _BLANKET):
            self.findings.append(
                _finding(
                    tool,
                    REASON_MISSING,
                    self.path,
                    line,
                    f"the {kind} `# {form}` gives no reason: write it after the form, "
                    f"as `# {form}{_listed(names)}  # <reason>`",
                )
            )


def _listed(names: list[str]) -> str:
    return f": {', '.join(names)}" if names else ""


def read_forms(
    path: str, source: str, def_lines: dict[int, str], first_statement: int | None
) -> tuple[_Forms, dict[str, set[str]]]:
    """The forms of suppression in one file, and the measures each item is excepted from:
    by its qualified name, or `""` for the file."""
    forms = _Forms(path)
    allowed: dict[str, set[str]] = {}
    comments = _comments(source)
    previous: dict[int, tuple[str, bool]] = {row: (text, alone) for row, text, alone in comments}
    for row, text, alone in comments:
        allow = _FLOOR_ALLOW.search(text)
        if allow:
            names = _names(allow.group("names"))
            known = [n for n in names if n in MEASURES]
            forms.add(COUNTER, EXCEPTION, "floor: allow", row, names, allow.group("reason"))
            if not known:
                forms.findings.append(
                    _finding(
                        COUNTER,
                        NAMES_NOTHING,
                        path,
                        row,
                        f"`# floor: allow[...]` names no measure; name one or more of "
                        f"{', '.join(MEASURES)}",
                    )
                )
            if row in def_lines:
                allowed.setdefault(def_lines[row], set()).update(known)
            elif alone and (first_statement is None or row < first_statement):
                allowed.setdefault("", set()).update(known)
            continue
        file_wide = _RUFF_NOQA.search(text)
        if file_wide:
            names = _names(file_wide.group("names"))
            form = f"{file_wide.group('tool')}: noqa"
            forms.add(RUFF, LOOSENING, form, row, names, _after_hash(file_wide.group("rest")))
        else:
            noqa = _NOQA.search(text)
            if noqa:
                names = _names(noqa.group("names"))
                forms.add(RUFF, EXCEPTION, "noqa", row, names, _after_hash(noqa.group("rest")))
        skip = _FMT_SKIP.search(text)
        if skip:
            forms.add(RUFF, LOOSENING, "fmt: skip", row, [], skip.group("reason"))
        if alone and _ALONE.match(text.strip()):
            above = previous.get(row - 1)
            reason = above[0].lstrip("#").strip() if above is not None and above[1] else None
            forms.add(RUFF, LOOSENING, text.lstrip("#").strip(), row, [], reason or None)
    return forms, allowed


# --- one file, and the run ---------------------------------------------------------------


def _finding(tool: str, rule: str, path: str, line: int | None, message: str) -> dict[str, Any]:
    return {"tool": tool, "rule": rule, "file": path, "line": line, "message": message}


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


def count_file(
    path: str, source: str, test_files: list[str], test_functions: list[str]
) -> dict[str, Any]:
    """The measures, forms and findings of one file; `unparsed` where it does not parse."""
    try:
        tree = ast.parse(source, filename=path)
    except (SyntaxError, ValueError) as exc:
        return {"unparsed": f"{type(exc).__name__}: {exc}"}
    stub = path.endswith(".pyi")
    base = path.rsplit("/", 1)[-1]
    test_file = any(fnmatch.fnmatchcase(base, p) for p in test_files)
    walker = _Walker(tree, test_file, test_functions)
    first = tree.body[0].lineno if tree.body else None
    head: Any = tree.body[0] if tree.body else None
    if isinstance(head, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        first = min([head.lineno, *(d.lineno for d in head.decorator_list)])
    forms, allowed = read_forms(path, source, walker.def_lines, first)
    measures: list[dict[str, Any]] = []
    if not stub:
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
    return {"measures": measures, "exceptions": forms.reported, "findings": forms.findings}


def main() -> int:
    data = json.loads(sys.stdin.read())
    tree = str(data["tree"])
    tests = data.get("tests") or {}
    test_files = list(tests.get("files") or DEFAULT_TEST_FILES)
    test_functions = list(tests.get("functions") or DEFAULT_TEST_FUNCTIONS)
    answer: dict[str, Any] = {"measures": [], "exceptions": [], "findings": [], "unparsed": {}}
    for path in data["files"]:
        try:
            with open(f"{tree}/{path}", encoding="utf-8") as handle:
                source = handle.read()
        except (OSError, UnicodeDecodeError) as exc:
            answer["unparsed"][path] = f"{type(exc).__name__}: {exc}"
            continue
        counted = count_file(path, source, test_files, test_functions)
        if "unparsed" in counted:
            answer["unparsed"][path] = counted["unparsed"]
            continue
        for key in ("measures", "exceptions", "findings"):
            answer[key].extend(counted[key])
    print(json.dumps(answer))
    return 0


if __name__ == "__main__":
    sys.exit(main())
