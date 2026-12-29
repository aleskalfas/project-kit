"""The sketch explorer's page, the one page that works on the base every page stands on (ADR-128
points 2 and 3): the document it shows, with the look and the scripts of the capability's
`explorer/` folder, which work nothing out that the document could say, and write no block of the
base's themselves. It is held to the policy of a saved sketch's page (product-development DEC-007
point 1), and each sketch and view on it to that and a frame of its own. Every word of the product's
reaches the page as data, which its script writes as text and never as markup."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from _lib.pages.base import page_base
from _lib.pages.explorer import explorer_parts


def of(document: Mapping[str, Any]) -> str:
    """The page that shows `document`."""
    # No tag can open or close inside the page's own script element.
    held = json.dumps(document, ensure_ascii=False).replace("<", "\\u003c")
    data = f'<script type="application/json" data-document>{held}</script>'
    return page_base.works(
        "Sketch explorer",
        explorer_parts.text("body.html") + data,
        explorer_parts.scripts(),
        explorer_parts.text("page.css"),
    )
