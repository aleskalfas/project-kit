"""A style's text, read as its rules, the declarations of each and the names its `@keyframes` give,
those inside `@media` and the like, and rules inside rules, among them. It names nothing of a
sketch, and reads what it cannot make out as nothing."""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field

#: A piece of a style that is read whole: a comment, a string, an escaped sign, or a sign that opens
#: or ends something.
_PIECE = re.compile(
    r"/\*.*?(?:\*/|\Z)"
    r"|\"(?:\\.|[^\"\\])*(?:\"|\Z)"
    r"|'(?:\\.|[^'\\])*(?:'|\Z)"
    r"|\\."
    r"|[{};()\[\]]"
    r"|[^{};()\[\]\\\"'/]+"
    r"|/",
    re.DOTALL,
)

#: How deep a rule is read inside others.
_DEEPEST = 16

#: The at-rules whose block holds other than rules.
_NO_RULES = frozenset(
    (
        "@font-face",
        "@property",
        "@page",
        "@counter-style",
        "@font-feature-values",
        "@view-transition",
    )
)


@dataclass(frozen=True)
class Rule:
    """A rule: its selectors, and its declarations, each a property and its value."""

    selectors: tuple[str, ...]
    declarations: tuple[tuple[str, str], ...]


@dataclass
class Sheet:
    """A style's rules, and the names its `@keyframes` give, in their order."""

    rules: list[Rule] = field(default_factory=list)
    animations: list[str] = field(default_factory=list)


def read(text: str) -> Sheet:
    """The style `text`."""
    sheet = Sheet()
    _take(sheet, text)
    return sheet


def declared(text: str) -> tuple[tuple[str, str], ...]:
    """The declarations of `text`, a rule's block or a `style` attribute."""
    pairs = (head.partition(":") for head, block in _statements(text) if block is None)
    return tuple((name.strip().lower(), value.strip()) for name, colon, value in pairs if colon)


def without_comments(text: str) -> str:
    """The style `text` with each comment left out."""
    return "".join(_pieces(text))


def apart(text: str, at: str) -> list[str]:
    """`text` cut at each sign of `at` that stands outside brackets and strings."""
    cut: list[str] = [""]
    depth = 0
    for piece in _pieces(text):
        depth += (piece in ("(", "[")) - (piece in (")", "]"))
        if depth or piece[0] in "\"'\\([":
            cut[-1] += piece
            continue
        first, *rest = re.split(f"[{re.escape(at)}]", piece)
        cut[-1] += first
        cut.extend(rest)
    return cut


def _take(sheet: Sheet, text: str, deep: int = 0) -> None:
    if deep > _DEEPEST:
        return
    for head, block in _statements(text):
        if block is None:
            continue
        kind, *given = head.split(None, 1) or [""]
        if kind.lower().endswith("keyframes"):
            sheet.animations.append("".join(given).strip("\"'"))
        elif head.startswith("@"):
            if kind.lower() not in _NO_RULES:
                _take(sheet, block, deep + 1)
        else:
            selectors = tuple(each.strip() for each in apart(head, ","))
            sheet.rules.append(Rule(selectors, declared(block)))
            _take(sheet, block, deep + 1)


def _statements(text: str) -> Iterator[tuple[str, str | None]]:
    """Each statement of `text`: what comes before its block, and the block, None where `;` or the
    text's end closes it."""
    head: list[str] = []
    block: list[str] = []
    braces = brackets = 0
    for piece in _pieces(text):
        if braces:
            braces += (piece == "{") - (piece == "}")
            if braces:
                block.append(piece)
                continue
            yield "".join(head).strip(), "".join(block)
            head, block = [], []
        elif piece == "{":
            braces = 1
        elif piece == ";" and not brackets:
            yield "".join(head).strip(), None
            head = []
        elif piece != "}":
            brackets = max(0, brackets + (piece in ("(", "[")) - (piece in (")", "]")))
            head.append(piece)
    if "".join(head).strip():
        yield "".join(head).strip(), "".join(block) if braces else None


def _pieces(text: str) -> Iterator[str]:
    """The pieces of `text`, each comment as a space."""
    for found in _PIECE.finditer(text):
        yield " " if found[0].startswith("/*") else found[0]
