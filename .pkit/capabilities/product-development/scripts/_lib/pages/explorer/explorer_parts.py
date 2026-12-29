"""The files the sketch explorer's page is made of, which lie beside this module: read here alone,
by their names. The script that stands beside a view, `relay.js`, lies beside `explorer_frames`,
which reads it."""

from __future__ import annotations

from pathlib import Path

_FOLDER = Path(__file__).parent


def text(name: str) -> str:
    """The text of the file `name`."""
    return (_FOLDER / name).read_text(encoding="utf-8")


def scripts() -> str:
    """The page's own scripts as one, in the order their names number them."""
    return "\n".join(text(each.name) for each in sorted(_FOLDER.glob("[0-9]-*.js")))
