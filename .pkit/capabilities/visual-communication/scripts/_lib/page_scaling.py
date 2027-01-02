"""How a page of a page file is laid out at its own size and scaled whole on a screen
(visual-communication DEC-102 point 3).

Each page holds one element that holds all the rest. On a screen it is laid out at the page's own
size, and scaled as one to the width the page gets. So a browser that draws no text under a
smallest size meets each text at the size it was designed at, and a text and its box shrink
together. In print the element makes no box, so each length is a share of the printed page's
width, as the renderer writes it, and a page taller than a sheet keeps its text on its shapes. A
browser that cannot divide a length by a length shows it so on a screen too.

The renderer writes its files by this, and the viewing step the file it plants.
"""

from __future__ import annotations

from _lib.plugins.html_declaration import MARKS

#: The custom properties that hold a page's own width and height on the element it scales. No
#: role's spelling holds `_`, so neither takes a role's name.
WIDTH = "--_width"
HEIGHT = "--_height"

#: The most a browser's layout takes off a page's width, in px. Chrome lays lengths out in 64ths
#: of a device pixel, and the page's width and its container's are each rounded down.
_ROUNDED_OFF = "0.1px"

#: How much of its own width a page gets, and 1 where it gets all of it but what the browser
#: rounded off. Under a scale a hair below 1, Chrome on Linux smooths text in greys alone, not in
#: the screen's colours, and so draws small text fainter. The quotient of two lengths is a number
#: only through their angle, until every browser the capability supports divides them.
_SCALE = f"min(1,tan(atan2(100cqw + {_ROUNDED_OFF},var({WIDTH}))))"

#: The rules of the scaled element, and the one that asks a phone's browser to enlarge no text.
SCALED_SHEET = "".join(
    (
        "html{text-size-adjust:100%}",
        f"[{MARKS['scaled']}]{{display:contents}}",
        "@media screen{@supports (scale:tan(atan2(1px,1px))){",
        f"[{MARKS['scaled']}]{{display:block;position:absolute;left:0;top:0;"
        f"width:var({WIDTH});height:var({HEIGHT});container-type:inline-size;"
        f"transform-origin:0 0;scale:{_SCALE}}}",
        "}}",
    )
)


def scaled(width: str, height: str, held: str) -> str:
    """What a page `width` by `height` px holds, `held`, in the one element a screen scales."""
    size = f"{WIDTH}:{width}px;{HEIGHT}:{height}px"
    return f'<div {MARKS["scaled"]}="" style="{size}">{held}</div>'
