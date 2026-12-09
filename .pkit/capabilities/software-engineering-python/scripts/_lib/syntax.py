"""The project's interpreter: helpers over Python's syntax tree that the counter and the
finder share ([software-engineering-python:DEC-001-python-floor] point 4;
[software-engineering-python:DEC-002-duplicate-code-check] point 3).

It reads no file and runs nothing: each helper is a question asked of a tree already parsed.
"""

from __future__ import annotations

import ast
from typing import Any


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
        elif is_kind(node, "Match"):
            count += 1 + sum(1 + statements(case.body) for case in node.cases)
        elif isinstance(node, ast.Try) or is_kind(node, "TryStar"):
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


def _elif(node: ast.If) -> bool:
    """Whether the `if` statement `node` goes on with an `elif`, rather than an `else`
    that holds an `if`: the AST tells them apart only by where the inner `if` starts."""
    inner = node.orelse[0] if len(node.orelse) == 1 else None
    return isinstance(inner, ast.If) and inner.col_offset == node.col_offset


def is_kind(node: ast.AST, name: str) -> bool:
    """Whether `node` is of the class `name`, which an older interpreter may not have."""
    kind = getattr(ast, name, None)
    return kind is not None and isinstance(node, kind)


def _decorator_name(decorator: ast.expr) -> str:
    target = decorator.func if isinstance(decorator, ast.Call) else decorator
    if isinstance(target, ast.Name):
        return target.id
    if isinstance(target, ast.Attribute):
        return target.attr
    return ""


def decorated(node: ast.AST, name: str) -> bool:
    """Whether a decorator of `node` is `name`, called or not, under a module or not."""
    return any(_decorator_name(d) == name for d in getattr(node, "decorator_list", []))


def bodies(node: ast.stmt) -> list[list[ast.stmt]]:
    """The blocks of statements a compound statement holds, such as an `if`'s branches, an
    `except` handler's or a `match` case's."""
    found: list[list[ast.stmt]] = []
    for name in ("body", "orelse", "finalbody"):
        block = getattr(node, name, None)
        if isinstance(block, list):
            found.append(block)
    for name in ("handlers", "cases"):
        for part in getattr(node, name, None) or []:
            found.append(part.body)
    return found


def first_statement(tree: ast.Module) -> int | None:
    """The line of a file's first statement, a decorator's where one heads it; None for a
    file that holds none."""
    if not tree.body:
        return None
    head: Any = tree.body[0]
    if isinstance(head, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return min([head.lineno, *(d.lineno for d in head.decorator_list)])
    return head.lineno


def docstring(body: list[ast.stmt]) -> ast.Expr | None:
    """The docstring that opens `body`, or None."""
    head = body[0] if body else None
    if (
        isinstance(head, ast.Expr)
        and isinstance(head.value, ast.Constant)
        and isinstance(head.value.value, str)
    ):
        return head
    return None
