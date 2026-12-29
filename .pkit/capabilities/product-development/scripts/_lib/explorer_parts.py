"""The files the sketch explorer's page is made of, which the capability ships in its `explorer/`
folder: read here alone, by their names, but the script that stands beside a view, which
`explorer_frames` reads."""

from __future__ import annotations

from pathlib import Path

_FOLDER = Path(__file__).resolve().parents[2] / "explorer"


def text(name: str) -> str:
    """The text of the file `name`."""
    return (_FOLDER / name).read_text(encoding="utf-8")


def scripts() -> str:
    """The page's own scripts as one, in the order their names number them."""
    return "\n".join(text(each.name) for each in sorted(_FOLDER.glob("[0-9]-*.js")))
