"""The project's interpreter: what makes two pieces of Python alike
([software-engineering-python:DEC-002-duplicate-code-check] point 2).

Two pieces of code are alike where their syntax trees are the same once layout, comments,
docstrings and local names are set aside. A statement's form is written by a serializer of
this module's own over its syntax tree, which leaves out positions and docstrings; the tree
holds no comments. `forms_of` writes each statement's form once, and the form of the
statement holding it takes it whole. Each name the form could rename is erased from its
*shape* and kept, in order, beside it:

- **The coarse form** (`Form.shape`) is the shape alone, every such name erased. Two pieces
  alike always have equal coarse forms, so it finds candidates, and decides nothing.
- **Consecutive statements** (`Pairing`) are alike where their shapes are equal and their
  names correspond one to one: each name the holding function binds, its parameters among
  them (`locals_of`), and each name the statements themselves bind, nested scopes among
  them, by the order it first appears, every other name by its spelling. At a module's or a
  class's top level nothing holds the code, so only the names it binds are renamed. A name
  declared `global` or `nonlocal` is never renamed.
- **A function compared whole** (`function_form`) is its parameters, defaults, annotations,
  return annotation, `async` and body, its parameters and locals renamed so, with its own
  name, its decorators and its docstring set aside.

It reads no file and runs nothing.
"""

from __future__ import annotations

import ast
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from _lib import syntax

#: The fields that hold a name the code could bind, by the class of the node that holds it.
_NAMES = {
    ("Name", "id"),
    ("arg", "arg"),
    ("FunctionDef", "name"),
    ("AsyncFunctionDef", "name"),
    ("ClassDef", "name"),
    ("ExceptHandler", "name"),
    ("MatchAs", "name"),
    ("MatchStar", "name"),
    ("MatchMapping", "rest"),
    ("TypeVar", "name"),
    ("ParamSpec", "name"),
    ("TypeVarTuple", "name"),
}

#: The fields that say nothing of what code does: its place, a comment's text, a string's
#: prefix, and whether a name is read or written, which the node's place already says.
_SET_ASIDE = {"lineno", "col_offset", "end_lineno", "end_col_offset", "ctx", "type_comment", "kind"}

#: The nodes whose body may open with a docstring.
_SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)

#: The fields of a node that lie in a scope of their own, by the node's class.
_INNER = {
    "FunctionDef": ("args", "body"),
    "AsyncFunctionDef": ("args", "body"),
    "Lambda": ("args", "body"),
    "ClassDef": ("body",),
    "ListComp": ("elt", "generators"),
    "SetComp": ("elt", "generators"),
    "GeneratorExp": ("elt", "generators"),
    "DictComp": ("key", "value", "generators"),
}

#: Where a name a form may rename stands in its shape.
_ERASED = "_"


@dataclass(frozen=True)
class Form:
    """One statement's form: its shape, every name it could rename erased; those names, in
    the order the shape erased them; the names it binds and those it declares `global` or
    `nonlocal`, nested scopes among them; and the same two, of the scope it lies in alone."""

    shape: str
    names: tuple[str, ...]
    binds: frozenset[str]
    declared: frozenset[str]
    scope_binds: frozenset[str]
    scope_declared: frozenset[str]


def forms_of(tree: ast.Module) -> dict[ast.stmt, Form]:
    """The form of every statement of `tree`, a docstring's aside, each written once and
    taken whole into the form of the statement that holds it."""
    found: dict[ast.stmt, Form] = {}
    _Writer(found).write(tree.body)
    return found


def locals_of(
    fn: ast.FunctionDef | ast.AsyncFunctionDef, forms: Mapping[ast.stmt, Form]
) -> frozenset[str]:
    """The names `fn` binds in its own scope, its parameters among them, less those it
    declares `global` or `nonlocal`, `forms` the form of each of its statements. A nested
    function's or class's name is among them, and the names bound inside it, or inside a
    lambda or a comprehension, are not."""
    body = [forms[stmt] for stmt in _without_docstring(fn.body)]
    bound = {arg.arg for arg in _arguments(fn.args)}.union(*(f.scope_binds for f in body))
    return frozenset(bound.difference(*(f.scope_declared for f in body)))


def function_form(fn: ast.FunctionDef | ast.AsyncFunctionDef, forms: dict[ast.stmt, Form]) -> str:
    """The form of `fn` compared whole, `forms` the form of each of its statements, as
    `forms_of` gives them (module docstring)."""
    writer = _Writer(forms)
    writer.shape.append(type(fn).__name__)
    for name in ("args", "returns", "type_params"):
        writer.shape.append(name)
        writer.write(getattr(fn, name, None))
    writer.shape.append("body")
    writer.write(_without_docstring(fn.body))
    written = writer.form()
    renamed = (locals_of(fn, forms) | written.binds) - written.declared
    return written.shape + "\x1f" + "\x1f".join(_numbered(written.names, renamed))


class Pairing:
    """Two ranges of consecutive statements, compared as they grow one pair of statements at
    a time, at either end: alike while their shapes are equal and their names correspond one
    to one, as the module docstring says. `left_holding` and `right_holding` are the names the
    function holding each range binds, empty at a module's or a class's top level."""

    def __init__(self, left_holding: frozenset[str], right_holding: frozenset[str]) -> None:
        self._sides = (_Side(left_holding), _Side(right_holding))
        self._to_right: dict[str, str] = {}
        self._to_left: dict[str, str] = {}

    def extend(self, left: Form, right: Form, *, front: bool = False) -> bool:
        """Whether the ranges stay alike with `left` and `right` added, at their start where
        `front` is set, else at their end; they are added only where they do."""
        if left.shape != right.shape:
            return False
        one, other = self._sides
        renamed = (one.renamed_with(left), other.renamed_with(right))
        if one.shifts(renamed[0]) or other.shifts(renamed[1]):
            forms = (one.forms_with(left, front), other.forms_with(right, front))
            maps = _correspond(*forms, *renamed)
            if maps is None:
                return False
            self._to_right, self._to_left = maps
        elif not _pair(left.names, right.names, *renamed, self._to_right, self._to_left):
            return False
        one.add(left, renamed[0], front)
        other.add(right, renamed[1], front)
        return True


class _Side:
    """One range of a `Pairing`: the names its holding function binds, its statements'
    forms, the names they bind and declare, those it renames, and every name in it."""

    def __init__(self, holding: frozenset[str]) -> None:
        self.holding = holding
        self.forms: list[Form] = []
        self.binds: set[str] = set()
        self.declared: set[str] = set()
        self.renamed = frozenset(holding)
        self.seen: set[str] = set()

    def renamed_with(self, added: Form) -> frozenset[str]:
        """The names the range would rename with `added` in it."""
        if added.binds <= self.binds and added.declared <= self.declared:
            return self.renamed
        return frozenset((self.holding | self.binds | added.binds) - self.declared - added.declared)

    def shifts(self, renamed: frozenset[str]) -> bool:
        """Whether a name already in the range would be renamed otherwise under `renamed`."""
        return renamed is not self.renamed and bool((self.renamed ^ renamed) & self.seen)

    def forms_with(self, added: Form, front: bool) -> list[Form]:
        return [added, *self.forms] if front else [*self.forms, added]

    def add(self, added: Form, renamed: frozenset[str], front: bool) -> None:
        if front:
            self.forms.insert(0, added)
        else:
            self.forms.append(added)
        self.binds |= added.binds
        self.declared |= added.declared
        self.renamed = renamed
        self.seen.update(added.names)


def _correspond(
    left: Sequence[Form],
    right: Sequence[Form],
    left_renamed: frozenset[str],
    right_renamed: frozenset[str],
) -> tuple[dict[str, str], dict[str, str]] | None:
    """The names of `left` and `right` matched one to one, where the ranges are alike."""
    to_right: dict[str, str] = {}
    to_left: dict[str, str] = {}
    for one, other in zip(left, right):
        if one.shape != other.shape:
            return None
        if not _pair(one.names, other.names, left_renamed, right_renamed, to_right, to_left):
            return None
    return to_right, to_left


def _pair(
    left: Sequence[str],
    right: Sequence[str],
    left_renamed: frozenset[str],
    right_renamed: frozenset[str],
    to_right: dict[str, str],
    to_left: dict[str, str],
) -> bool:
    """Whether the names `left` and `right`, at the same places of one shape, correspond:
    a renamed name to one renamed name alone, any other to itself. `to_right` and `to_left`
    hold the names matched so far, and gain those matched here only where all correspond."""
    added: list[str] = []
    for one, other in zip(left, right):
        renamed = (one in left_renamed, other in right_renamed)
        if renamed == (False, False) and one == other:
            continue
        if renamed == (True, True):
            known = to_right.get(one)
            if known == other:
                continue
            if known is None and other not in to_left:
                to_right[one] = other
                to_left[other] = one
                added.append(one)
                continue
        for name in added:
            del to_left[to_right.pop(name)]
        return False
    return True


def _numbered(names: Iterable[str], renamed: frozenset[str]) -> list[str]:
    """Each name, a renamed one as the order in which it first appears."""
    order: dict[str, str] = {}
    return [order.setdefault(n, f"#{len(order)}") if n in renamed else n for n in names]


def _arguments(args: ast.arguments) -> list[ast.arg]:
    found = [*args.posonlyargs, *args.args, *args.kwonlyargs]
    return found + [a for a in (args.vararg, args.kwarg) if a is not None]


def _without_docstring(body: list[ast.stmt]) -> list[ast.stmt]:
    return body[1:] if syntax.docstring(body) is not None else body


class _Writer:
    """The serializer: a node's shape, the names it erased from it, in order, and the names
    it binds and declares, of every scope and of the scope it lies in. A statement's form is
    written once into `found`, and taken whole from there into its holder's."""

    def __init__(self, found: dict[ast.stmt, Form]) -> None:
        self.found = found
        self.shape: list[str] = []
        self.names: list[str] = []
        self.binds: set[str] = set()
        self.declared: set[str] = set()
        self.scope_binds: set[str] = set()
        self.scope_declared: set[str] = set()
        self.nested = 0

    def form(self) -> Form:
        return Form(
            "\x1e".join(self.shape),
            tuple(self.names),
            frozenset(self.binds),
            frozenset(self.declared),
            frozenset(self.scope_binds),
            frozenset(self.scope_declared),
        )

    def write(self, value: object) -> None:
        if isinstance(value, ast.stmt):
            self._statement(value)
        elif isinstance(value, ast.AST):
            self._node(value)
        elif isinstance(value, list):
            self.shape.append("[")
            for item in value:
                self.write(item)
            self.shape.append("]")
        else:
            self.shape.append(repr(value))

    def _statement(self, stmt: ast.stmt) -> None:
        known = self.found.get(stmt)
        if known is None:
            inner = _Writer(self.found)
            inner._node(stmt)
            known = self.found[stmt] = inner.form()
        self.shape.append(known.shape)
        self.names.extend(known.names)
        self.binds.update(known.binds)
        self.declared.update(known.declared)
        if not self.nested:
            self.scope_binds.update(known.scope_binds)
            self.scope_declared.update(known.scope_declared)

    def _node(self, node: ast.AST) -> None:
        kind = type(node).__name__
        self.shape.append(kind)
        if isinstance(node, (ast.Global, ast.Nonlocal)):
            self._declare(node.names)
        inner = _INNER.get(kind, ())
        for name, value in ast.iter_fields(node):
            if name in _SET_ASIDE:
                continue
            if (kind, name) in _NAMES and isinstance(value, str):
                self.shape.append(_ERASED)
                self.names.append(value)
                if not (isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)):
                    self._bind(value, nested=name in inner)
                continue
            if name == "body" and isinstance(node, _SCOPES):
                value = _without_docstring(value)
            self.shape.append(name)
            self.nested += name in inner
            self.write(value)
            self.nested -= name in inner
        self.shape.append(")")

    def _bind(self, name: str, nested: bool) -> None:
        self.binds.add(name)
        if not (self.nested or nested):
            self.scope_binds.add(name)

    def _declare(self, names: list[str]) -> None:
        self.declared.update(names)
        if not self.nested:
            self.scope_declared.update(names)
