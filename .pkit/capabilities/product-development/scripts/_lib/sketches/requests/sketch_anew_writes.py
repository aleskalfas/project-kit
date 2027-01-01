"""What a request says of how an element is drawn, a new sketch's and one's that draws a sketch
again alike (product-development DEC-008 point 4): that it is changed, with the person's words and
the views to start from, that it is drawn afresh, or, said by neither, that it is as its views show
it, which it cannot be where each view kept of it is retired. And the kept views a sketcher is
offered for it, once it is started (point 8). Each refusal is made here, when it is written."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.reading import as_list
from _lib.common.writes import Refused
from _lib.records import kinds
from _lib.records.elements import element_values
from _lib.records.words import words_of
from _lib.sketches import sketches
from _lib.sketches.kept_views import kept_views
from _lib.sketches.kept_views.kept_views import View
from _lib.sketches.requests import sketch_asked, sketch_drawable, sketch_request_writes
from _lib.sketches.requests import sketch_requests as requests


@dataclass(frozen=True)
class Known:
    """The views an element's drawing may start from: the views `kept`, retired ones among them,
    and those the version redrawn, if any, places."""

    kept: Mapping[str, View]
    version: Mapping[str, Any] | None = None

    def placed(self, element_id: str) -> list[str]:
        """The codes of the views of the version redrawn that show the element `element_id`."""
        drawn = sketches.parts(self.version) if self.version is not None else []
        return sketches.showing_views(drawn, _number(element_id))

    def showing(self, element_id: str) -> list[str]:
        """The codes of those that show the element `element_id`, the version's first."""
        kept = kept_views.showing(self.kept.values(), _number(element_id))
        return list(dict.fromkeys([*self.placed(element_id), *(view.code for view in kept)]))

    def none_shows(self, element_id: str) -> str:
        """How a refusal says that none of them shows the element `element_id`."""
        if self.version is None:
            return f"no kept view shows `{element_id}` to change"
        version = f"version {self.version.get(requests.NUMBER)}"
        return f"{version} shows no `{element_id}` to change, and no kept view does"


def how_drawn(
    held: Holdings,
    product: str,
    known: Known,
    changes: Sequence[Sequence[str]],
    given_afresh: Iterable[str],
    brought: Collection[str],
) -> dict[str, Any]:
    """What a request keeps of the elements `changes` and `given_afresh` name, each of `changes` its
    id, then words for what changes, then the codes of the views to start from. Raises Refused as
    `_changed` and `_afresh` do."""
    changed = _changed(held, product, known, changes, brought)
    return {
        **({requests.CHANGED: changed} if changed else {}),
        **_afresh(held, product, given_afresh, changed, brought),
    }


def _changed(
    held: Holdings,
    product: str,
    known: Known,
    given: Sequence[Sequence[str]],
    brought: Collection[str],
) -> list[dict[str, Any]]:
    """The elements to be changed that `given` names. Raises Refused for one given twice, with no
    words, no view, or a view that is not `known` to show it, and one not among `brought`."""
    found: list[dict[str, Any]] = []
    for element_id, *more in given:
        named = sketch_request_writes.in_tree(held, product, requests.CHANGES_ONE, [element_id])
        _is_brought(held, element_id, brought, "--change")
        if requests.CHANGES_ONE.ids(named)[0] in requests.drawn_anew({requests.CHANGED: found}):
            raise Refused(f"`{element_id}` is given twice to `--change`")
        words, *views = more or [""]
        words = words_of("--change", words)
        showing = known.showing(element_id)
        if not showing:
            raise Refused(
                f"{known.none_shows(element_id)}: have it drawn, `--elements`, or, for new ideas "
                f"for it, `--afresh`"
            )
        wrong = [each for each in views if each not in showing]
        if wrong or not views:
            why = f"`{wrong[0]}` is none of them" if wrong else "give one at least"
            listed = ", ".join(f"`{each}`" for each in showing)
            raise Refused(
                f"the views to start `{element_id}` from are {listed}, and {why}, after its words"
            )
        found.append({**named, requests.WORDS: words, requests.FROM: list(dict.fromkeys(views))})
    return found


def _afresh(
    held: Holdings,
    product: str,
    given: Iterable[str],
    changes: Sequence[Mapping[str, Any]],
    brought: Collection[str],
) -> dict[str, Any]:
    """The elements to be drawn afresh that `given` names. Raises Refused for one not among
    `brought`, and one of `changes`, which are to be changed."""
    named = sketch_request_writes.in_tree(held, product, kinds.AFRESH, given)
    too = {each for one in changes for each in requests.CHANGES_ONE.ids(one)}
    for element_id in kinds.AFRESH.ids(named):
        _is_brought(held, element_id, brought, "--afresh")
        if element_id in too:
            raise Refused(f"`{element_id}` is both to be changed and to be drawn afresh: do one")
    return named


def _number(element_id: str) -> int:
    """The number of the element whose id is `element_id`, 0, which none has, for any other text."""
    numbered = ids.read_numbered(element_id)
    return numbered.number if numbered is not None else 0


def _is_brought(held: Holdings, element_id: str, brought: Collection[str], flag: str) -> None:
    gone = sketch_drawable.not_brought(held, element_id, brought)
    if gone is not None:
        raise Refused(f"`{flag}` names `{element_id}`, which {gone}: have it drawn, `--elements`")


def has_a_view(
    held: Holdings, product: str, element_ids: Iterable[str], content: Mapping[str, Any]
) -> None:
    """Refuse a request that says nothing of how one of `element_ids` is drawn where each view kept
    of it is retired, since none of them shows it any more. `content` is the request so far."""
    kept = kept_views.of_product(held, product).values()
    anew = {ids.read_numbered(each) for each in requests.drawn_anew(content)}
    for element_id in element_ids:
        numbered = ids.read_numbered(element_id)
        own = [view for view in kept if numbered and view.id.code.element == numbered.number]
        if own and all(view.retired for view in own) and numbered not in anew:
            listed = ", ".join(f"`{view.code}`" for view in own)
            raise Refused(
                f"each view kept of `{element_id}` is retired, {listed}, so say how it is drawn: "
                f"changed, `--change`, naming the views to start from, or drawn afresh, `--afresh`"
            )


# --- what a sketcher is offered -------------------------------------------------------------------


def offered(held: Holdings, product: str, data: Mapping[str, Any]) -> list[dict[str, str]]:
    """The kept views a sketcher started on the request `data` may look at, each by its code with
    its use (DEC-008 point 8): the views of the elements it brings, but the own views of one asked
    for afresh; those that show one of them as a part; and those a change starts from, retired ones
    among them. One may be placed where its element is brought and nothing bars it; the others are
    only to draw from."""
    asked = sketch_asked.read(held, product, data)
    afresh = {element_values.number(each) for each in kinds.AFRESH.ids(data)}
    starts = {str(each) for one in requests.changed(data) for each in as_list(one[requests.FROM])}
    found = []
    brought = {number for number in asked.brought if not asked.held[number].retired}
    for code, view in kept_views.of_product(held, product).items():
        own = view.id.code.element
        shows = {part.element for part in sketches.parts(view.data)} & brought
        if code not in starts and (view.retired or own in afresh or not shows):
            continue
        may_be_placed = own in brought and asked.views.get(code, "") is None
        use = requests.TO_PLACE if may_be_placed else requests.TO_DRAW_FROM
        found.append({sketches.VIEW: code, requests.USE: use})
    return found
