"""The pages of a product's kept views, each read only once something asks for it, since a sketch
places few of them (product-development DEC-008 point 3). A page is data, read from its text."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from _lib.common import layout
from _lib.common.writes import Refused
from _lib.sketches.kept_views import kept_view_page
from _lib.sketches.kept_views.kept_views import View
from _lib.sketches.saving import sketch_page, sketch_saved
from _lib.sketches.sketch_marks import Marks


@dataclass(frozen=True)
class KeptPages:
    """The pages of the kept `views`, by their codes, in the project at `root`."""

    root: Path
    views: Mapping[str, View] = field(default_factory=dict)

    def marked(self, code: str) -> Marks | None:
        """What the page of the kept view `code` marks, or None where no such view is kept. Raises
        Refused where the page cannot be read, or is not as `pkit product view keep` wrote it."""
        view = self.views.get(code)
        if view is None:
            return None
        rel = layout.view_page_path(view.record.rel)
        try:
            return kept_view_page.read(sketch_saved.text(self.root, rel))
        except (OSError, UnicodeDecodeError, sketch_page.Unfit) as exc:
            raise Refused(
                f"the page of the kept view `{view.id}`, `{rel}`, cannot be read as it was kept: "
                f"{exc}"
            ) from exc
