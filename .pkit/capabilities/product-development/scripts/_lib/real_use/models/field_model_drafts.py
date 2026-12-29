"""Where the draft of a product's models lies between being shown and the person's yes
(product-development DEC-014 point 5): one for each product, since it keeps one list. How a draft is
kept and held to what was shown is `drafts`'."""

from __future__ import annotations

from _lib.common import ids

#: The command that shows a draft of a product's models.
COMMAND = "pkit product models draft"

#: The folder of the agent workspace the drafts lie in, on this computer alone.
WORKSPACE = ".agent-workspace/product-development/models"


def lies_at(product: str) -> str:
    """Where the draft of the models of `product`, a product the location holds, lies, relative to
    the project."""
    return f"{WORKSPACE}/{ids.field_models_id(product)}.json"
