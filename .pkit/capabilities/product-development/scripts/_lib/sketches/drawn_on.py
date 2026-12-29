"""What a drawing, a sketch's latest version or a kept view, rests on, worked out from its parts and
from the views its product keeps each time it is asked (product-development DEC-008 point 7), here
alone:

- **which elements' words** it is asked about: each it shows other than through a kept view inside
  it, so in plain parts, in a view nobody kept or one retired since, in marks beside a view, or in a
  part that only groups others; and, for a kept view, its own element;
- **which kept views** it rests on: each it shows, at any depth, and, through each view it shows
  that nobody kept or that was retired since, each that one followed, and so on back, until a kept
  view not retired ends the line. A kept view rests on those it followed itself in the same way. No
  drawing rests on a view that one was changed from.

A kept view is read as a sketch is whose one part holds it, as a view that nobody kept."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.reading import as_text
from _lib.sketches import sketches
from _lib.sketches.kept_views import kept_views
from _lib.sketches.kept_views.kept_views import CameFrom, View
from _lib.sketches.sketches import Part


@dataclass(frozen=True)
class Drawing:
    """A sketch's latest version, or a kept view: the `parts` it draws, and, for a kept view, its
    own code, `own`."""

    parts: tuple[Part, ...]
    own: str | None = None

    @property
    def views(self) -> list[str]:
        """The codes of the views it shows, at any depth, a kept view's own among them."""
        return list(dict.fromkeys(part.view for part in self.parts if part.view is not None))


def drawing(data: Mapping[str, Any]) -> Drawing:
    """The drawing whose data file holds `data`, a sketch's or a kept view's."""
    if sketches.VERSIONS in data:
        return Drawing(tuple(sketches.parts(sketches.latest(data))))
    return Drawing(tuple(sketches.parts(data)), as_text(data.get(sketches.VIEW)))


@dataclass(frozen=True)
class Known:
    """The views of a product: those `kept`, retired ones among them, and what each was drawn from,
    its `line`, each by its code."""

    kept: Mapping[str, View] = field(default_factory=dict)
    line: Mapping[str, CameFrom] = field(default_factory=dict)

    def stands(self, code: str | None) -> bool:
        """Whether the view `code` is kept and not retired."""
        view = self.kept.get(code or "")
        return view is not None and not view.retired

    def asked_of_words(self, drawn: Drawing) -> set[int]:
        """The numbers of the elements whose words `drawn` is asked about."""

        def by_a_kept_view(code: str | None) -> bool:
            return code != drawn.own and self.stands(code)

        return {
            part.element
            for part, around in zip(drawn.parts, sketches.views_around(drawn.parts), strict=True)
            if part.element is not None
            and not any(map(by_a_kept_view, around))
            and (part.beside or not by_a_kept_view(part.view))
        }

    def rested_on(self, drawn: Drawing) -> list[View]:
        """The kept views `drawn` rests on, retired ones among them, those it shows first."""
        return self._back_from(drawn.views, drawn.own, whole=False)

    def may_rest_on(self, drawn: Drawing) -> list[View]:
        """The kept views `drawn` rests on, and each it would come to rest on were others retired:
        those a fingerprint is kept of, so that a view retired before is not asked about later."""
        return self._back_from(drawn.views, drawn.own, whole=True)

    def leading_to(self, drawn: Drawing, code: str) -> list[str]:
        """The codes of the views `drawn` shows through which it rests on the kept view `code`."""
        return [
            each
            for each in drawn.views
            if code in (view.code for view in self._back_from([each], drawn.own, whole=False))
        ]

    def _back_from(self, shown: Iterable[str], own: str | None, *, whole: bool) -> list[View]:
        found: dict[str, View] = {}
        left, seen = list(shown), set[str]()
        while left:
            code = left.pop(0)
            if code in seen:
                continue
            seen.add(code)
            if code != own and code in self.kept:
                found[code] = self.kept[code]
            if whole or code == own or not self.stands(code):
                left += self.line.get(code, CameFrom()).follows
        return list(found.values())


def known(held: Holdings, product: str) -> Known:
    """The views of `product`, as its files say them."""
    return Known(kept_views.of_product(held, product), kept_views.line(held, product))


def product_of(data: Mapping[str, Any]) -> str:
    """The product of the drawing `data`, empty where its id names none."""
    named = ids.named(data.get("id"))
    return named.product if named is not None and named.product else ""


def in_order(found: Mapping[str, Mapping[str, Any]], views: Known) -> list[str]:
    """The ids of the kept views `found`, by their data, in the order to draw them again: each after
    those it holds or followed."""
    by_code = {str(data.get(sketches.VIEW)): data for data in found.values()}
    placed: dict[str, str] = {}

    def place(code: str, through: frozenset[str]) -> None:
        if code in placed or code in through or code not in by_code:
            return
        data = by_code[code]
        for each in views.may_rest_on(drawing(data)):
            place(each.code, through | {code})
        placed[code] = str(data["id"])

    for code in by_code:
        place(code, frozenset())
    return list(placed.values())
