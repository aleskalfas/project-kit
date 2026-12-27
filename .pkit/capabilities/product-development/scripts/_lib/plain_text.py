"""Text that a page, a browser or an agent wrote, made fit to print: data, which may hold signs a
terminal acts on."""

from __future__ import annotations


def plain(text: str) -> str:
    """`text` with no sign a terminal acts on."""
    return "".join(each if each.isprintable() else " " for each in text)


def one_line(text: str) -> str:
    """`text` with no sign a terminal acts on, each run of space in it as one."""
    return " ".join(plain(text).split())
