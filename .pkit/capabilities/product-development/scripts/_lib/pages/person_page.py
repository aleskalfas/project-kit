"""A page a command builds for the person to open: one file in product-development's folder of the
agent workspace, apart from the product's own files, opened in the browser they use for pages.
Building it again takes the earlier one's place."""

from __future__ import annotations

import os
import sys
import webbrowser
from pathlib import Path

from _lib.common import writes
from _lib.common.writes import Refused
from _lib.records.acting import Context


def lies_at(folder_rel: str, name: str) -> str:
    """Where the page `name` of the folder `folder_rel` lies, both relative to the project."""
    return f"{folder_rel}/{name}.html"


def write(root: Path, folder_rel: str, name: str, page: str) -> str:
    """Write `page`, whole, as the page `name` of the folder `folder_rel` of the project at `root`,
    and give its path relative to the project. Raises Refused where it cannot be written, or where
    a link leads out of the folder."""
    folder = root.resolve() / folder_rel
    rel = lies_at(folder_rel, name)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        if folder.resolve() != folder:
            raise Refused(f"`{folder_rel}` is reached through a link: remove the link")
        writes.write_whole(root / rel, page.encode("utf-8"))
    except OSError as exc:
        raise Refused(f"`{rel}` cannot be written: {exc.strerror or exc}") from exc
    return rel


def hand_over(ctx: Context, rel: str, *, opens: bool) -> None:
    """Open the page `rel` in the person's browser where `opens`, or say where it lies where that
    is not asked for or no browser takes it."""
    page = ctx.root / rel
    if not opens or not _opened(page):
        ctx.say(f"Open it in your browser: {page.resolve().as_uri()}")


def _opened(page: Path) -> bool:
    """Whether the browser the person uses for pages took `page`. With no screen to open a window
    on, the standard library would start a browser of the terminal's, which would hold the command
    and could not run the page, so none is started there."""
    screen = any(os.environ.get(name) for name in ("DISPLAY", "WAYLAND_DISPLAY", "BROWSER"))
    if sys.platform.startswith("linux") and not screen:
        return False
    try:
        return webbrowser.open(page.resolve().as_uri())
    except (webbrowser.Error, OSError):
        return False
