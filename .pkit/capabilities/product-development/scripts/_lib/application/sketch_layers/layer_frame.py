"""The closed frame a sketch's drawing plays in, on the page that shows it with its layers
(product-development DEC-018 point 1): the saved page as its file holds it, but with its outline and
the bar that steps through its frames out of sight, since the page around it has both, and with
`layer_relay.js` last, which tells that page where each thing stands. The page around the frame
admits a script only by its digest, so the text of each that the frame runs is given too, as the
browser reads it."""

from __future__ import annotations

import html
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from _lib.common import markup
from _lib.common.markup import Tag
from _lib.sketches.saving import sketch_page

#: The script that tells where each thing stands.
RELAY = Path(__file__).with_name("layer_relay.js")

#: How the page in the frame differs from the saved one. What the page around it says over the
#: drawing, its title and its captions, is not said twice, but where no script runs it stays.
_LOOK = """<style>
.sketch-outline-button,.sketch-outline,.sketch-outline-over,.sketch-steps{display:none!important}
:root{--sketch-top:0px!important;--sketch-bar:0px!important;--sketch-side:0px!important;background:#fafafa}
:root body{overflow:hidden!important;width:100%!important;height:100%!important}
:root [data-drawing]{height:100%!important}
.sketch-layers-around :is([data-title],[data-caption]){display:none}
</style>
"""

_CDATA = re.compile(r"<!\[CDATA\[(.*?)\]\]>", re.DOTALL)


@dataclass(frozen=True)
class Framed:
    """A drawing in its frame: the `page` the frame holds; the drawing's width and height, in its
    own units; the text of each of the `scripts` it runs; and that of each of its `handlers`, the
    scripts that stand in an attribute."""

    page: str
    width: float
    height: float
    scripts: tuple[str, ...]
    handlers: tuple[str, ...]


def of(saved: str) -> Framed:
    """The drawing of the saved page `saved` in its frame. Raises `sketch_page.Unfit` where the page
    is not as a save wrote it."""
    drawn = sketch_page.apart(saved)
    ends = markup.read(saved).body_ends
    relay = f"<script>\n{RELAY.read_text(encoding='utf-8')}</script>\n"
    page = f"{saved[:ends]}{_LOOK}{relay}{saved[ends:]}"
    width, height = _size(drawn)
    tags = list(markup.read(page).root.all())
    return Framed(
        page=page,
        width=width,
        height=height,
        scripts=tuple(dict.fromkeys(_scripts(page, tags))),
        handlers=tuple(
            dict.fromkeys(
                value
                for tag in tags
                for name, value in tag.attributes.items()
                if name.startswith("on") and value
            )
        ),
    )


def _size(drawn: str) -> tuple[float, float]:
    """How wide and high the drawing of the page `drawn` is, in its own units."""
    for tag in markup.read(drawn).root.all():
        if tag.has("data-drawing"):
            numbers = re.findall(r"-?[0-9.]+", tag.get("viewbox") or "")
            if len(numbers) == 4 and float(numbers[2]) > 0 and float(numbers[3]) > 0:
                return float(numbers[2]), float(numbers[3])
    raise sketch_page.Unfit("its drawing does not say how large it is")


def _scripts(page: str, tags: list[Tag]) -> Iterator[str]:
    """The text of each script of `page`, one of data left out, as a browser reads it: inside an
    `svg`, a CDATA section without its marks, and each entity as the sign it stands for."""
    for tag in tags:
        if tag.name != "script" or "json" in (tag.get("type") or ""):
            continue
        inner = page[tag.opened : tag.end]
        text = re.sub(r"</script[^>]*>\Z", "", inner, flags=re.IGNORECASE)
        yield _in_svg(text) if tag.foreign else text


def _in_svg(text: str) -> str:
    sections = _CDATA.split(text)
    return "".join(each if at % 2 else html.unescape(each) for at, each in enumerate(sections))
