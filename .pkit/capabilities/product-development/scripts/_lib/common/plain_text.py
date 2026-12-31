"""Text that a page, a browser or an agent wrote, made fit to print: data, which may hold signs a
terminal acts on."""

from __future__ import annotations


def plain(text: str) -> str:
    """`text` with no sign a terminal acts on."""
    return "".join(each if each.isprintable() else " " for each in text)


def one_line(text: str) -> str:
    """`text` with no sign a terminal acts on, each run of space in it as one."""
    return " ".join(plain(text).split())


def capital(text: str) -> str:
    """`text`, opening with a capital letter where its first sign has one of its own."""
    first = text[:1].upper()
    return f"{first}{text[1:]}" if len(first) == 1 else text


def cut(text: str, most: int) -> str:
    """`text` in `most` characters at the most, with the mark that some are left out where they
    are."""
    return text if len(text) <= most else f"{text[: most - 1].rstrip()}\u2026"


def first_words(text: str, most: int) -> str:
    """The first words of `text`, as many as `most`, without a stop or a dash at their end, and with
    the mark that some are left out where they are."""
    words = text.split()
    kept = " ".join(words[:most]).rstrip(" .,;:-\u2013\u2014")
    return f"{kept}\u2026" if kept and len(words) > most else kept
