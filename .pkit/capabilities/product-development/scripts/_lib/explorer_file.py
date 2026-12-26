"""Where the sketch explorer's page lies: a file for each product, in product-development's folder
of the agent workspace, apart from the product's own files. Building it again takes the earlier
one's place."""

from __future__ import annotations

from pathlib import Path

from _lib import writes
from _lib.writes import Refused

#: The folder of the pages, relative to the project root.
WORKSPACE = ".agent-workspace/product-development/explorer"


def write(root: Path, product: str, page: str) -> str:
    """Write `page`, the one that shows `product`, whole, in the project at `root`, and give its
    path relative to it. Raises Refused where it cannot be written, or where a link leads out of
    the folder."""
    folder = root.resolve() / WORKSPACE
    rel = f"{WORKSPACE}/{product}.html"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        if folder.resolve() != folder:
            raise Refused(f"`{WORKSPACE}` is reached through a link: remove the link")
        writes.write_whole(root / rel, page.encode("utf-8"))
    except OSError as exc:
        raise Refused(f"`{rel}` cannot be written: {exc.strerror or exc}") from exc
    return rel
