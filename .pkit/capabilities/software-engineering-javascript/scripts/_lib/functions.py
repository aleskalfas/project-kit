"""A function's name and its lines, from the syntax tree Biome prints
([software-engineering-javascript:DEC-001-javascript-typescript-floor] point 3).

A name holds the names around it, as `Board.draw`: those of the classes, namespaces and
functions it lies in, and of the variables and properties a value is given to. A function
given straight to a variable or a property goes by that name, and one with no name at all is
`<anonymous>` under the names around it. Two functions of one scope may so share a name.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from _lib.syntax import Node, Tree

ANONYMOUS = "<anonymous>"

#: The nodes that are functions: those with a body, and the types and signatures Biome counts
#: the parameters of.
_FUNCTIONS = frozenset(
    {
        "JS_ARROW_FUNCTION_EXPRESSION",
        "JS_CONSTRUCTOR_CLASS_MEMBER",
        "JS_FUNCTION_DECLARATION",
        "JS_FUNCTION_EXPORT_DEFAULT_DECLARATION",
        "JS_FUNCTION_EXPRESSION",
        "JS_GETTER_CLASS_MEMBER",
        "JS_GETTER_OBJECT_MEMBER",
        "JS_METHOD_CLASS_MEMBER",
        "JS_METHOD_OBJECT_MEMBER",
        "JS_SETTER_CLASS_MEMBER",
        "JS_SETTER_OBJECT_MEMBER",
        "TS_CALL_SIGNATURE_TYPE_MEMBER",
        "TS_CONSTRUCTOR_SIGNATURE_CLASS_MEMBER",
        "TS_CONSTRUCTOR_TYPE",
        "TS_CONSTRUCT_SIGNATURE_TYPE_MEMBER",
        "TS_DECLARE_FUNCTION_DECLARATION",
        "TS_DECLARE_FUNCTION_EXPORT_DEFAULT_DECLARATION",
        "TS_FUNCTION_TYPE",
        "TS_METHOD_SIGNATURE_CLASS_MEMBER",
        "TS_METHOD_SIGNATURE_TYPE_MEMBER",
    }
)

#: The nodes that name what lies in them, beside the functions.
_HOLDERS = frozenset(
    {
        "JS_ASSIGNMENT_EXPRESSION",
        "JS_CLASS_DECLARATION",
        "JS_CLASS_EXPORT_DEFAULT_DECLARATION",
        "JS_CLASS_EXPRESSION",
        "JS_PROPERTY_CLASS_MEMBER",
        "JS_PROPERTY_OBJECT_MEMBER",
        "JS_VARIABLE_DECLARATOR",
        "TS_INTERFACE_DECLARATION",
        "TS_MODULE_DECLARATION",
        "TS_PROPERTY_SIGNATURE_CLASS_MEMBER",
        "TS_PROPERTY_SIGNATURE_TYPE_MEMBER",
        "TS_TYPE_ALIAS_DECLARATION",
    }
)

#: The nodes that hold a name, and those of an assignment's target.
_NAMES = (
    "JS_IDENTIFIER_BINDING",
    "TS_IDENTIFIER_BINDING",
    "TS_MODULE_NAME",
    "TS_QUALIFIED_MODULE_NAME",
    "JS_LITERAL_MEMBER_NAME",
    "JS_PRIVATE_CLASS_MEMBER_NAME",
    "JS_COMPUTED_MEMBER_NAME",
    "JS_IDENTIFIER_ASSIGNMENT",
    "JS_STATIC_MEMBER_ASSIGNMENT",
    "JS_COMPUTED_MEMBER_ASSIGNMENT",
)

#: The nodes that may stand between a value and the name it is given to.
_STRAIGHT = ("JS_INITIALIZER_CLAUSE", "JS_PARENTHESIZED_EXPRESSION")

_BODY = "JS_FUNCTION_BODY"


@dataclass(frozen=True)
class Function:
    """A function: its name, its first and last lines, and the lines of its head, from what
    names it to where its body starts."""

    name: str
    first: int
    last: int
    head: range


def at(tree: Tree, byte: int) -> Function | None:
    """The innermost function whose code holds `byte`, or None."""
    held = [n for n in tree.nodes() if n.kind in _FUNCTIONS and n.start <= byte < n.end]
    if not held:
        return None
    node = min(held, key=lambda n: n.end - n.start)
    named = _named_by(node) or node
    body = node.child(_BODY)
    first = tree.line_of(node.start)
    ends = tree.line_of(body.start if body is not None else node.end)
    return Function(
        ".".join(reversed([_own(node), *_around(named)])),
        first,
        tree.line_of(max(node.start, node.end - 1)),
        range(min(first, tree.line_of(named.start)), ends + 1),
    )


def _own(function: Node) -> str:
    return _name(function) or _name(_named_by(function)) or ANONYMOUS


def _named_by(function: Node) -> Node | None:
    """The variable, the property or the like that `function` is the whole value of."""
    for node in function.around():
        if node.kind not in _STRAIGHT:
            return node if node.kind in _HOLDERS and _name(node) else None
    return None


def _around(node: Node) -> Iterator[str]:
    """The names around `node`, the innermost first."""
    passed: Node | None = None
    for outer in node.around():
        if outer is passed or outer.kind not in _HOLDERS | _FUNCTIONS:
            continue
        if outer.kind in _FUNCTIONS:
            passed = _named_by(outer)
            yield _own(outer)
        elif name := _name(outer):
            yield name


def _name(node: Node | None) -> str | None:
    """The name `node` itself holds, as it is written."""
    held = node.child(*_NAMES) if node is not None else None
    text = "".join(token.text or "" for token in held.tokens()) if held is not None else ""
    return text.strip("\"'") or None
