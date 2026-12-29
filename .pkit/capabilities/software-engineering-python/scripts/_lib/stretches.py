"""The project's interpreter: the stretches the finder counts across the program, the blocks
they form, and their lines of code ([software-engineering-python:DEC-002-duplicate-code-check]
point 3; [software-engineering:DEC-012-copy-findings-by-origin] point 1).

`blocks` does five things:

1. **It cuts each body into segments.** The bodies are a module's, a class's and a
   function's, and each body a compound statement holds, an `except` handler's and a `match`
   case's among them. A body's docstring is dropped, and its imports cut it, since an import
   belongs to no stretch.
2. **It finds runs.** Each start in a segment has the shortest window of whole statements
   whose size reaches the run's number, the size counted as the counter counts a function's
   statements, docstrings set aside. Windows are indexed by their coarse forms. Each pair of
   windows that collide, and share no line, is a seed. A seed alike under `alike.Pairing` is
   grown backward and forward while both sides stay alike and share no line, and is kept as
   a run. Each pair of statements a run covers is recorded, so a seed on it is never walked
   again, and no run grows into one: in a body that repeats one statement, each pair is
   walked once. A seed that is not alike is not recorded: a window not alike alone may lie
   inside a run that binds, before the window, a name the window reads.
3. **It finds functions copied whole:** definitions, none under `typing.overload`, whose
   body counts the function's number of statements or more, grouped by `alike.function_form`.
   Each function of a group of two or more is a stretch from its `def` line to its last,
   alike each other function of the group.
4. **It joins the stretches of one file that share a line into one block.**
5. **It gives each block its lines of code:** the lines that hold a token other than a
   comment or a line's end, less each docstring's lines.

It reads no file and runs nothing: it is given each file's text and its syntax tree.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from _lib import alike, syntax

#: A stretch's place: its file, and its first and last lines.
Place = tuple[str, int, int]

_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
_IMPORTS = (ast.Import, ast.ImportFrom)


@dataclass(frozen=True)
class Block:
    """The stretches of one file that share a line: its file, its first and last lines, its
    lines of code, and the place of each stretch alike a part of it."""

    file: str
    first: int
    last: int
    lines: tuple[int, ...]
    alike: tuple[Place, ...]


def blocks(sources: Mapping[str, tuple[str, ast.Module]], run: int, function: int) -> list[Block]:
    """The blocks of code alike other code across `sources`, each file's text and syntax
    tree by its path, `run` the smallest run of statements and `function` the smallest body
    of a function copied whole (module docstring)."""
    files = [_File(path, tree) for path, (_, tree) in sorted(sources.items())]
    segments = [segment for file in files for segment in file.segments]
    stretches = _runs(segments, run) + _functions(files, function)
    by_file: dict[str, list[tuple[int, int, Place]]] = {}
    for (path, first, last), partner in stretches:
        by_file.setdefault(path, []).append((first, last, partner))
    found: list[Block] = []
    for path in sorted(by_file):
        code = _code_lines(*sources[path])
        for first, last, places in _joined(by_file[path]):
            lines = tuple(n for n in range(first, last + 1) if n in code) or (first,)
            found.append(Block(path, first, last, lines, tuple(sorted(places))))
    return found


# --- 1. segments -----------------------------------------------------------------------------


@dataclass(frozen=True)
class _Segment:
    """Consecutive statements of one body that no import cuts, with their forms, sizes and
    places, and the names the function holding them binds."""

    file: str
    forms: tuple[alike.Form, ...]
    sizes: tuple[int, ...]
    spans: tuple[tuple[int, int], ...]
    holding: frozenset[str]


class _File:
    """One file's segments, and its functions with their forms, from one walk of its tree."""

    def __init__(self, path: str, tree: ast.Module) -> None:
        self.path = path
        self.forms = alike.forms_of(tree)
        self.segments: list[_Segment] = []
        self.functions: list[ast.FunctionDef | ast.AsyncFunctionDef] = []
        self._walk(tree.body, frozenset(), scope=True)

    def _walk(self, body: list[ast.stmt], holding: frozenset[str], scope: bool) -> None:
        """Cuts `body`, its docstring dropped where it opens a scope, and each body inside
        it, each with the names the function holding it binds."""
        self._cut(body[1:] if scope and syntax.docstring(body) is not None else body, holding)
        for stmt in body:
            if isinstance(stmt, _FUNCTIONS):
                self.functions.append(stmt)
                self._walk(stmt.body, alike.locals_of(stmt, self.forms), scope=True)
            elif isinstance(stmt, ast.ClassDef):
                self._walk(stmt.body, frozenset(), scope=True)
            else:
                for inner in syntax.bodies(stmt):
                    self._walk(inner, holding, scope=False)

    def _cut(self, body: list[ast.stmt], holding: frozenset[str]) -> None:
        cut: list[ast.stmt] = []
        for stmt in [*body, None]:
            if stmt is not None and not isinstance(stmt, _IMPORTS):
                cut.append(stmt)
                continue
            if cut:
                self.segments.append(
                    _Segment(
                        self.path,
                        tuple(self.forms[s] for s in cut),
                        tuple(_size(s) for s in cut),
                        tuple(_span(s) for s in cut),
                        holding,
                    )
                )
            cut = []


def _size(stmt: ast.stmt) -> int:
    """`stmt`'s statements as the counter counts a function's, docstrings set aside."""
    return syntax.statements([stmt]) - _docstrings(stmt)


def _docstrings(stmt: ast.stmt) -> int:
    """The docstrings the counter's count of `stmt` counts: those of the functions it
    reaches, which do not lie inside a class."""
    if isinstance(stmt, ast.ClassDef):
        return 0
    found = 1 if isinstance(stmt, _FUNCTIONS) and syntax.docstring(stmt.body) is not None else 0
    return found + sum(_docstrings(s) for body in syntax.bodies(stmt) for s in body)


def _span(node: ast.stmt) -> tuple[int, int]:
    """A statement's first line, a decorator's where one heads it, and its last."""
    decorators = getattr(node, "decorator_list", [])
    first = min([node.lineno, *(d.lineno for d in decorators)])
    return first, getattr(node, "end_lineno", None) or node.lineno


# --- 2. runs ---------------------------------------------------------------------------------

#: A statement's place among the segments: its segment and its index there.
_At = tuple[int, int]


def _runs(segments: list[_Segment], run: int) -> list[tuple[Place, Place]]:
    """Each run's two sides, each as a stretch and the place alike it."""
    ends: dict[_At, int] = {}
    seeds: dict[tuple[str, ...], list[_At]] = {}
    for number, segment in enumerate(segments):
        for start, end in _windows(segment.sizes, run):
            ends[number, start] = end
            seeds.setdefault(_key(segment, start, end), []).append((number, start))
    grower = _Grower(segments, ends)
    for starts in seeds.values():
        for index, one in enumerate(starts):
            for other in starts[index + 1 :]:
                grower.seed(one, other)
    return grower.found


def _key(segment: _Segment, start: int, end: int) -> tuple[str, ...]:
    return tuple(f.shape for f in segment.forms[start : end + 1])


def _windows(sizes: tuple[int, ...], run: int) -> Iterator[tuple[int, int]]:
    """Each start, and the end of the shortest window from it whose size reaches `run`."""
    end, total = 0, 0
    for start in range(len(sizes)):
        while end < len(sizes) and total < run:
            total += sizes[end]
            end += 1
        if total < run:
            return
        yield start, end - 1
        total -= sizes[start]


class _Grower:
    """Grows each seed into a run, and records each pair of statements a run covers."""

    def __init__(self, segments: list[_Segment], ends: dict[_At, int]) -> None:
        self.segments = segments
        self.ends = ends
        self.covered: set[tuple[_At, _At]] = set()
        self.found: list[tuple[Place, Place]] = []

    def seed(self, one: _At, other: _At) -> None:
        if (one, other) in self.covered:
            return
        left, right = self.segments[one[0]], self.segments[other[0]]
        length = self.ends[one] - one[1] + 1
        if self._overlap(one, other, length):
            return
        pairing = alike.Pairing(left.holding, right.holding)
        if not all(
            pairing.extend(left.forms[one[1] + k], right.forms[other[1] + k]) for k in range(length)
        ):
            return
        before = 0
        while self._grows(pairing, one, other, -(before + 1), length + before + 1):
            before += 1
        start = (one[0], one[1] - before), (other[0], other[1] - before)
        length += before
        while self._grows(pairing, start[0], start[1], length, length + 1):
            length += 1
        self._keep(start[0], start[1], length)

    def _grows(self, pairing: alike.Pairing, one: _At, other: _At, at: int, length: int) -> bool:
        """Whether the run grows by the pair of statements `at` past its start, to `length`
        statements from `one` and `other`, or from one before them where `at` is -1."""
        left, right = self.segments[one[0]], self.segments[other[0]]
        i, j = one[1] + at, other[1] + at
        if not (0 <= i < len(left.forms) and 0 <= j < len(right.forms)):
            return False
        if ((one[0], i), (other[0], j)) in self.covered:
            return False
        first = (one[0], min(i, one[1])), (other[0], min(j, other[1]))
        if self._overlap(first[0], first[1], length):
            return False
        return pairing.extend(left.forms[i], right.forms[j], front=at < 0)

    def _overlap(self, one: _At, other: _At, length: int) -> bool:
        """Whether `length` statements from `one` and from `other` share a line."""
        left, right = self.segments[one[0]], self.segments[other[0]]
        if left.file != right.file:
            return False
        a = left.spans[one[1]][0], left.spans[one[1] + length - 1][1]
        b = right.spans[other[1]][0], right.spans[other[1] + length - 1][1]
        return a[0] <= b[1] and b[0] <= a[1]

    def _keep(self, one: _At, other: _At, length: int) -> None:
        for k in range(length):
            self.covered.add(((one[0], one[1] + k), (other[0], other[1] + k)))
        sides = []
        for number, start in (one, other):
            segment = self.segments[number]
            sides.append(
                (segment.file, segment.spans[start][0], segment.spans[start + length - 1][1])
            )
        self.found.extend([(sides[0], sides[1]), (sides[1], sides[0])])


# --- 3. functions copied whole ---------------------------------------------------------------


def _functions(files: list[_File], function: int) -> list[tuple[Place, Place]]:
    """Each function copied whole, as a stretch and the place of each function alike it."""
    groups: dict[str, list[Place]] = {}
    for file in files:
        for node in file.functions:
            if syntax.decorated(node, "overload"):
                continue
            body = node.body[1:] if syntax.docstring(node.body) is not None else node.body
            if syntax.statements(body) >= function:
                end = getattr(node, "end_lineno", None) or node.lineno
                place = (file.path, node.lineno, end)
                groups.setdefault(alike.function_form(node, file.forms), []).append(place)
    found: list[tuple[Place, Place]] = []
    for places in groups.values():
        for one in places:
            found.extend((one, other) for other in places if not _shared(one, other))
    return found


def _shared(one: Place, other: Place) -> bool:
    """Whether two places share a line, as one place shares every line with itself."""
    return one[0] == other[0] and one[1] <= other[2] and other[1] <= one[2]


# --- 4. blocks, and 5. their lines of code ---------------------------------------------------


def _joined(
    stretches: list[tuple[int, int, Place]],
) -> Iterator[tuple[int, int, set[Place]]]:
    """The stretches of one file joined where they share a line: each block's first and last
    lines, and the places alike its stretches."""
    first, last, places = 0, -1, set()
    for start, end, partner in sorted(stretches):
        if start > last and places:
            yield first, last, places
            places = set()
        if not places:
            first, last = start, end
        last = max(last, end)
        places.add(partner)
    if places:
        yield first, last, places


def _code_lines(source: str, tree: ast.Module) -> set[int]:
    """The lines of `source` that hold a token other than a comment or a line's end, less
    each docstring's lines: each line that holds more than blanks and a comment, and each
    line inside a string that spans lines, which tokenizing would give, read from the text
    and the tree without tokenizing."""
    lines = {
        number
        for number, line in enumerate(source.splitlines(), start=1)
        if line.strip() and not line.lstrip().startswith("#")
    }
    docstrings: set[int] = set()
    for node in ast.walk(tree):
        end = getattr(node, "end_lineno", None)
        if isinstance(node, (ast.Constant, ast.JoinedStr)) and end and end > node.lineno:
            lines.update(range(node.lineno, end + 1))
        if isinstance(node, (ast.Module, ast.ClassDef, *_FUNCTIONS)):
            docstring = syntax.docstring(node.body)
            if docstring is not None:
                last = getattr(docstring, "end_lineno", None) or docstring.lineno
                docstrings.update(range(docstring.lineno, last + 1))
    return lines - docstrings
