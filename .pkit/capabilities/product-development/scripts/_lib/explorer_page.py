"""The sketch explorer's page, one HTML file that loads nothing: the document it shows, with the
look and the scripts of the capability's `explorer/` folder, which work nothing out that the
document could say. It is held to the policy of a saved sketch's page (product-development DEC-007
point 1), and each sketch and view on it to that and a frame of its own. Every word of the product's
reaches the page as data, which its script writes as text and never as markup."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from _lib import sketch_page

_PARTS = Path(__file__).resolve().parents[2] / "explorer"


def of(document: Mapping[str, Any]) -> str:
    """The page that shows `document`."""
    # No tag can open or close inside the page's own script element.
    held = json.dumps(document, ensure_ascii=False).replace("<", "\\u003c")
    script = "\n".join(_part(each.name) for each in sorted(_PARTS.glob("[0-9]-*.js")))
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n'
        f'<meta http-equiv="Content-Security-Policy" content="{sketch_page.POLICY}">\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        f"<title>Sketch explorer</title>\n<style>\n{_part('page.css')}</style>\n</head>\n"
        f"<body>\n{_part('body.html')}"
        f'<script type="application/json" data-document>{held}</script>\n'
        f"<script>\n(() => {{\n'use strict';\n{script}}})();\n</script>\n</body>\n</html>\n"
    )


def _part(name: str) -> str:
    return (_PARTS / name).read_text(encoding="utf-8")
