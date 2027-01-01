"""A saved sketch read for the page that shows it with its layers (product-development DEC-018):
what its layers show, and its drawing in the closed frame it plays in. The saved page is read and
stays as it is."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from _lib.application.sketch_layers import layer_document, layer_frame
from _lib.application.sketch_layers.layer_document import Document
from _lib.application.sketch_layers.layer_frame import Framed
from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.writes import Refused
from _lib.sketches import sketches
from _lib.sketches.saving import sketch_page, sketch_saved


@dataclass(frozen=True)
class Layered:
    """What the page of a sketch with its layers is drawn from."""

    document: Document
    framed: Framed


def of(root: Path, held: Holdings, sketch: Record) -> Layered:
    """The latest version of `sketch`, in the project at `root`. Raises Refused where its page
    cannot be read as it was saved."""
    rel = sketch_saved.page_of(root, sketch, sketches.latest(sketch.data))
    try:
        saved = sketch_saved.text(root, rel)
        marked = sketch_saved.read(saved).marked
        framed = layer_frame.of(saved)
    except (OSError, UnicodeDecodeError, sketch_page.Unfit) as exc:
        raise Refused(f"the page `{rel}` cannot be read as it was saved: {exc}") from exc
    named = ids.named(sketch.data.get("id"))
    assert named is not None and named.product is not None  # The location holds it by its id.
    product = named.product
    return Layered(layer_document.of(root, held, product, sketch, marked), framed)
