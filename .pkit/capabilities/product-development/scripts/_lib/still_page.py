"""A page built for the person that only shows (DEC-010 point 6; DEC-012 point 6): the frame such
pages share, with their look. It loads nothing and runs no script, and its policy holds it to that:
a picture on it is there as data. What stands in the frame is its caller's, every word of it already
written as text (`page_text`)."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

_LOOK = Path(__file__).resolve().parents[2] / "pictures"

#: What the browser holds the page to.
POLICY = (
    "default-src 'none'; style-src 'unsafe-inline'; img-src data:; form-action 'none'; "
    "base-uri 'none'"
)


def of(title: str, header: Sequence[str], main: Sequence[str], style: str = "") -> str:
    """The page named `title`, with the markup of its `header` and of its `main` part, and `style`
    after the look all such pages share."""
    body = ["<header>", *header, "</header>", "<main>", *main]
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n'
        f'<meta http-equiv="Content-Security-Policy" content="{POLICY}">\n'
        '<meta charset="utf-8">\n<meta name="referrer" content="no-referrer">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        f"<title>{title}</title>\n"
        f"<style>\n{look('page.css')}{style}</style>\n</head>\n<body>\n"
        + "\n".join(body)
        + "\n</main>\n</body>\n</html>\n"
    )


def look(name: str) -> str:
    """The style the file `name` holds."""
    return (_LOOK / name).read_text(encoding="utf-8")
