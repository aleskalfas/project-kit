"""The check's own page, which a browser must read rightly before it is handed a sketch (DEC-009
point 7). Its faults are planted and known: lettering too small, in SVG and in HTML inside the
drawing; a view squeezed on one side; a part of no size; a movement without end, whose start alone
breaks a limit; and a request to refuse. A browser whose reading differs, as one might after an
update, tells nothing of a sketch."""

from __future__ import annotations

from collections import Counter

from _lib.sketches.checks.sketch_faults import LETTERING, PLACED, REACHES, UNSEEN
from _lib.sketches.checks.sketch_limits import Limit, Limits
from _lib.sketches.opening import sketch_open_checks, sketch_states
from _lib.sketches.opening.browser import Browser
from _lib.sketches.opening.sketch_open_checks import Expected
from _lib.sketches.opening.sketch_states import Visits
from _lib.sketches.saving import page_encoding

WINDOW = (1600, 400)

#: The limits the page is held to: its own, since the sketch's may move and these faults not.
_LIMITS = Limits(1600.0, Limit(13.0, None, 0.1), Limit(0.7, 1.35, 0.005), 0.01)


def _part(name: str, moved: str, inside: str) -> str:
    return (
        f'<g data-part="{name}" class="{name}" transform="{moved}"><svg data-view="{name}" '
        f'width="200" height="100" viewBox="0 0 200 100">{inside}</svg></g>'
    )


_BOX = '<rect width="80" height="60"/>'

#: The page carries no policy, so that it is the browser's own holding that must refuse its request.
PAGE = (
    f"<!DOCTYPE html><html><head>{page_encoding.TAG}<title>The check's own page</title><style>"
    "@keyframes grows{from{transform:scale(.5)}to{transform:scale(1)}}"
    ".moving>svg{animation:grows .3s linear infinite}</style></head>"
    '<body style="margin:0"><svg data-drawing viewBox="0 0 1600 400" width="1600" height="400">'
    + _part("small", "translate(0 0)", '<text y="40" style="font-size:7px">seven units</text>')
    + _part(
        "boxed",
        "translate(200 0) rotate(30)",
        '<foreignObject width="200" height="100"><div style="transform:scale(1,.5);width:150px;'
        'height:50px;font-size:20px">ten units</div></foreignObject>',
    )
    + _part("squeezed", "translate(600 0) scale(1 .8)", _BOX)
    + '<g data-part="empty"><path d="M9 9"/></g>'
    + _part("moving", "translate(900 0)", _BOX)
    + '<image href="planted.png" width="9" height="9"/></svg></body></html>'
)

#: What must be found in it, by its label and what its words name, and nothing else.
_FAULTS = (
    (LETTERING, ("`small`", "stands 7 units")),
    (LETTERING, ("`boxed`", "stands 10 units")),
    (PLACED, ("`squeezed`", "0.8 of its size one way and 1 another")),
    (UNSEEN, ("`empty`",)),
    (PLACED, ("`moving`", "stands at 0.5 of")),
    (REACHES, ("`planted.png`",)),
)


def misread(browser: Browser) -> str | None:
    """What `browser` gets wrong of the check's own page, or None where it reads it rightly."""
    visits = Visits(PAGE, WINDOW)
    sketch_states.go_through(browser, visits)
    found = sketch_open_checks.faults(visits.done, Expected(None, (), _LIMITS))
    if not all(visit.still for visit in visits.done):
        return "it did not hold a movement without end on the check's own page"
    for label, named in _FAULTS:
        if not any(
            each.label == label and all(one in each.message for one in named) for each in found
        ):
            return f"it did not find what is wrong with {named[0]} on the check's own page"
    if Counter(each.label for each in found) != Counter(label for label, _ in _FAULTS):
        return "it found on the check's own page what is not there"
    return None
