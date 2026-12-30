"""The syntax tree Biome prints, `biome inspect file`: one node or one token a line, indented by
its depth, with its range in bytes.

    1: JS_VARIABLE_DECLARATOR@45..1367
      0: IDENT@45..51 "arrow" [Comments("// a long comme ...")] [Whitespace(" ")]

A token's range holds the blanks and the comments before and after its text. Biome shortens a
comment there, so its text is read from the file, at the token's own range. The form is Biome's
to change with its version, so a line read as neither is no answer.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field

from _lib import tools

_LINE = re.compile(
    r"^(?P<indent> *)\d+: (?:\(empty\)|(?P<kind>[A-Z0-9_]+)@(?P<start>\d+)\.\.(?P<end>\d+)"
    r'(?: "(?P<text>(?:[^"\\]|\\.)*)" \[(?P<before>.*)\] \[(?P<after>.*)\])?)$'
)
_ESCAPE = re.compile(r"\\(?:u\{(?P<code>[0-9a-fA-F]+)\}|(?P<one>.))")
_ESCAPED = {"n": "\n", "t": "\t", "r": "\r", "0": "\0"}
_COMMENTS = "Comments("
_BLANK_OR_COMMENT = re.compile(rb"\s+|\xef\xbb\xbf|(?P<comment>//[^\n]*|/\*.*?\*/)", re.DOTALL)


@dataclass
class Node:
    """A node of the tree, or a token where it has a `text`. `start` and `end` are the bytes
    of its code, without the blanks and the comments around it."""

    kind: str
    start: int
    end: int
    text: str | None = None
    parent: Node | None = None
    children: list[Node] = field(default_factory=list)

    def tokens(self) -> Iterator[Node]:
        """Its tokens, in order."""
        if self.text is not None:
            yield self
        for child in self.children:
            yield from child.tokens()

    def around(self) -> Iterator[Node]:
        """The nodes around it, the innermost first."""
        node = self.parent
        while node is not None:
            yield node
            node = node.parent

    def child(self, *kinds: str) -> Node | None:
        """Its first child of one of `kinds`."""
        return next((c for c in self.children if c.kind in kinds), None)


@dataclass(frozen=True)
class Comment:
    """A comment: its first line, and its text with its marks."""

    line: int
    text: str
    start: int

    @property
    def last(self) -> int:
        return self.line + self.text.count("\n")


@dataclass
class Tree:
    """A file's tree, and its comments in order."""

    file: str
    data: bytes
    root: Node
    comments: list[Comment]

    def line_of(self, byte: int) -> int:
        return self.data.count(b"\n", 0, byte) + 1

    def nodes(self) -> Iterator[Node]:
        waiting = [self.root]
        while waiting:
            node = waiting.pop()
            yield node
            waiting.extend(reversed(node.children))


def read(file: str, data: bytes, printed: str) -> Tree:
    """The tree of `file`, whose bytes are `data`, from what Biome printed."""
    _, found, body = printed.partition("CST\n")
    if not found:
        raise _unread(file, "it prints no tree")
    path: list[tuple[int, Node]] = []
    comments: list[tuple[int, str]] = []
    root: Node | None = None
    for line in body.splitlines():
        if not line.strip():
            continue
        shown = _LINE.match(line)
        if shown is None:
            raise _unread(file, f"a line of its tree reads {line.strip()[:80]!r}")
        if shown["kind"] is None:
            continue
        depth = len(shown["indent"])
        while path and path[-1][0] >= depth:
            path.pop()
        node = Node(shown["kind"], int(shown["start"]), int(shown["end"]))
        if shown["text"] is not None:
            _token(file, data, node, shown, comments)
        if path:
            node.parent = path[-1][1]
            node.parent.children.append(node)
        elif root is None:
            root = node
        path.append((depth, node))
    if root is None:
        raise _unread(file, "it prints an empty tree")
    _narrow(root)
    lines = _Lines(data)
    return Tree(file, data, root, [Comment(lines.of(at), text, at) for at, text in comments])


class _Lines:
    """The line of a byte, asked in rising order."""

    def __init__(self, data: bytes) -> None:
        self._data = data
        self._at = 0
        self._line = 1

    def of(self, byte: int) -> int:
        self._line += self._data.count(b"\n", self._at, byte)
        self._at = byte
        return self._line


def _token(
    file: str, data: bytes, node: Node, shown: re.Match[str], comments: list[tuple[int, str]]
) -> None:
    """Narrow a token to its text, and add the comments before and after it."""
    text = _unescaped(shown["text"])
    size = len(text.encode("utf-8"))
    start = _past(data, node.start, node.end, comments) if shown["before"] else node.start
    if data[start : start + size] != text.encode("utf-8"):
        raise _unread(file, f"the token at byte {node.start} is not the file's text there")
    if _COMMENTS in shown["after"]:
        _past(data, start + size, node.end, comments)
    node.start, node.end, node.text = start, start + size, text


def _past(data: bytes, start: int, end: int, comments: list[tuple[int, str]]) -> int:
    """The first byte from `start` that is neither blank nor comment, the comments passed on
    the way added to `comments`."""
    while start < end:
        passed = _BLANK_OR_COMMENT.match(data, start, end)
        if passed is None:
            break
        if passed["comment"]:
            comments.append((start, passed["comment"].decode("utf-8", errors="replace")))
        start = passed.end()
    return start


def _unescaped(text: str) -> str:
    return _ESCAPE.sub(
        lambda m: chr(int(m["code"], 16)) if m["code"] else _ESCAPED.get(m["one"], m["one"]), text
    )


def _narrow(node: Node) -> None:
    """Narrow each node to its first and last tokens' code."""
    order = [node]
    for held in order:
        order.extend(held.children)
    for held in reversed(order):
        if held.text is None and held.children:
            filled = [c for c in held.children if c.end > c.start] or held.children
            held.start, held.end = filled[0].start, filled[-1].end


def _unread(file: str, why: str) -> tools.NoAnswer:
    return tools.NoAnswer(f"Biome's syntax tree of {file} is in no form this command reads: {why}")
