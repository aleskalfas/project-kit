"""A storyboard as product-development's tests have it drawn: a café where a guest picks a drink
with a wheel at the table. Six frames each place the same four things, the wheel, a lamp, a bell and
the guest's thumb, each a view with three states, so a page asks as much of the check as a
storyboard that explains a control does. Each frame names the state each thing is in. It loads
nothing."""

from __future__ import annotations

import re
from collections.abc import Sequence

from tests import product_development_world as pd
from tests.product_development_world import DECIDED, World, ok, set_up_once

PRODUCT = "cafe"
FOLDER = ".agent-workspace/product-development/sketches/order-wheel"

#: The elements, numbered in their order, each with its mark and what it is for.
ELEMENTS = (
    ("order-wheel", "product", "Picks the drink"),
    ("ready-lamp", "product", "Says that the counter took the order"),
    ("table-bell", "product", "Says that the drink stands ready"),
    ("guest-thumb", "scene", "Turns the wheel"),
)
WHEEL, LAMP, BELL, THUMB = (
    f"{PRODUCT}--el-{number:03d}-{name}" for number, (name, _, _) in enumerate(ELEMENTS, 1)
)

#: The states of each thing, the one it starts in first.
STATES = {
    "order-wheel": ("resting", "turning", "chosen"),
    "ready-lamp": ("dark", "blinking", "lit"),
    "table-bell": ("silent", "ringing", "rung"),
    "guest-thumb": ("away", "pressing", "lifted"),
}

#: Each frame's caption, then the state of each thing in it, in the elements' order.
FRAMES = (
    ("The wheel waits for a thumb", ("resting", "dark", "silent", "away")),
    ("The thumb rests on the wheel", ("resting", "dark", "silent", "pressing")),
    ("The thumb turns it to mocha", ("turning", "blinking", "silent", "pressing")),
    ("It lifts, and the lamp lights", ("chosen", "lit", "silent", "lifted")),
    ("The bell rings at the table", ("chosen", "lit", "ringing", "away")),
    ("The guest fetches the mocha", ("resting", "dark", "rung", "away")),
)

#: What each thing draws, 200 units wide and high, `{v}` its view's code. What a class
#: `{v}-in-<state>` marks is seen in that state alone.
_DRAWN = {
    "order-wheel": (
        '<circle class="{v}-line" cx="100" cy="104" r="88"/>'
        '<path class="{v}-ink" d="M92 2H108L100 16Z"/>'
        '<g class="{v}-dial"><circle class="{v}-thin" cx="100" cy="104" r="34"/>'
        '<text class="{v}-words" x="100" y="46">latte</text>'
        '<text class="{v}-words" x="100" y="46" transform="rotate(90 100 104)">tea</text>'
        '<text class="{v}-words" x="100" y="46" transform="rotate(180 100 104)">cocoa</text>'
        '<text class="{v}-words" x="100" y="46" transform="rotate(270 100 104)">mocha</text></g>'
        '<path class="{v}-thin {v}-in-turning" '
        'd="M166 24Q196 52 197 92M197 92l-8 -10M197 92l5 -11"/>'
    ),
    "ready-lamp": (
        '<path class="{v}-line" d="M70 150H130V176H70Z"/>'
        '<path class="{v}-line" d="M76 150Q74 128 62 116A48 48 0 1 1 138 116Q126 128 124 150Z"/>'
        '<path class="{v}-thin {v}-in-blinking" d="M100 24V8M40 50L28 40M160 50L172 40"/>'
        '<path class="{v}-bold {v}-in-lit" '
        'd="M100 22V2M42 48L26 34M158 48L174 34M36 90H14M164 90H186"/>'
    ),
    "table-bell": (
        '<path class="{v}-line" d="M30 150H170V166H30Z"/>'
        '<path class="{v}-line" d="M42 150A58 62 0 0 1 158 150Z"/>'
        '<path class="{v}-line" d="M92 88V74H108V88Z"/>'
        '<path class="{v}-bold {v}-in-ringing" d="M28 104Q16 78 34 56M172 104Q184 78 166 56"/>'
        '<path class="{v}-thin {v}-in-rung" d="M62 184H138"/>'
    ),
    "guest-thumb": (
        '<path class="{v}-line {v}-hand" d="M60 196V84Q60 40 96 40T132 84V196Z"/>'
        '<path class="{v}-thin {v}-hand" d="M74 76Q74 54 96 54T118 76Q96 88 74 76Z"/>'
        '<path class="{v}-thin {v}-in-pressing" d="M46 34Q96 0 146 34"/>'
    ),
}

#: What more of a thing's look its state sets.
_SET_BY_STATE = {
    "order-wheel": (
        '[data-state="turning"]>.{v} .{v}-dial{{transform:rotate(45deg)}}'
        '[data-state="chosen"]>.{v} .{v}-dial{{transform:rotate(90deg)}}'
        ".{v}-dial{{transform-origin:100px 104px}}"
    ),
    "guest-thumb": (
        '[data-state="away"]>.{v} .{v}-hand{{opacity:.35}}'
        '[data-state="lifted"]>.{v} .{v}-hand{{transform:translate(96px,18px)}}'
    ),
}

#: Where each thing stands in a frame, from the frame's corner, and at what scale.
_PLACES = {
    "order-wheel": "translate(28 76) scale(1.2)",
    "ready-lamp": "translate(300 14) scale(.8)",
    "table-bell": "translate(300 206) scale(.8)",
    "guest-thumb": "translate(70 214) scale(.95)",
}

_FACE = '-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif'


def code(name: str) -> str:
    """The code of the one view of the element `name`, drawn for the product's first request."""
    number = [each for each, _, _ in ELEMENTS].index(name) + 1
    return f"vw-001-el-{number:03d}-a"


def _view(name: str) -> str:
    """The view of `name`, in each frame the same drawing."""
    its = code(name)
    shown = "".join(
        f".{its}-in-{state}{{opacity:0}}"
        f'[data-state="{state}"]>.{its} .{its}-in-{state}{{opacity:1}}'
        for state in STATES[name]
    )
    style = (
        f".{its}{{fill:none;stroke:none;stroke-width:1;stroke-linecap:round;stroke-linejoin:round;"
        f"letter-spacing:0;text-anchor:start;font:22px {_FACE};cursor:auto;overflow:visible}}"
        f".{its}-line{{fill:#fafafa;stroke:#3b3b3b;stroke-width:2.4}}"
        f".{its}-thin{{stroke:#3b3b3b;stroke-width:1.6}}.{its}-bold{{stroke:#3b3b3b;stroke-width:4}}"
        f".{its}-ink{{fill:#3b3b3b}}.{its}-words{{fill:#1f2937;text-anchor:middle}}"
        f"{shown}{_SET_BY_STATE.get(name, '').format(v=its)}"
    )
    return (
        f'<svg class="{its}" data-view="{its}" data-states="{" ".join(STATES[name])}" width="200" '
        f'height="200" viewBox="0 0 200 200"><style>{style}</style>'
        f"{_DRAWN[name].format(v=its)}</svg>"
    )


def _frame(number: int, caption: str, states: Sequence[str], left: int, top: int) -> str:
    parts = "".join(
        f'<g data-part="{name}" data-element="el-{at:03d}-{name}" data-state="{state}" '
        f'transform="translate({left} {top}) {_PLACES[name]}">{_view(name)}</g>'
        for at, ((name, _, _), state) in enumerate(zip(ELEMENTS, states, strict=True), 1)
    )
    return (
        f'<g data-frame="{number}">\n<rect class="edge" data-frame-edge x="{left}" y="{top}" '
        f'width="480" height="420" rx="4"/>\n<text class="caption" data-caption x="{left}" '
        f'y="{top - 16}">{number}. {caption}</text>\n{parts}\n</g>\n'
    )


def page(frames: int = len(FRAMES)) -> str:
    """The page of the storyboard's first `frames` frames, three side by side."""
    drawn = "".join(
        _frame(at + 1, caption, states, 40 + at % 3 * 520, 150 + at // 3 * 500)
        for at, (caption, states) in enumerate(FRAMES[:frames])
    )
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        "<title>Sketch - ordering with a wheel (idea)</title>\n"
        f"<style>.paper{{background:#fafafa}}.title{{font:24px {_FACE};fill:#1f2937}}"
        f".caption{{font:24px {_FACE};fill:#1f2937}}"
        ".edge{fill:none;stroke:#3b3b3b;stroke-width:1.2;opacity:.55}</style>\n"
        '</head>\n<body class="paper">\n<svg data-drawing viewBox="0 0 1600 1100">\n'
        '<g data-title><text class="title" x="40" y="60">Ordering with a wheel (idea)</text></g>\n'
        f"{drawn}</svg>\n</body>\n</html>\n"
    )


def hand_back(request: str) -> str:
    """The hand-back for `request`, which tells what each view shows."""
    told = "".join(f"  {code(name)}: {{shows: From the front}}\n" for name, _, _ in ELEMENTS)
    return (
        "pkit_schema: product-development:sketch-hand-back\nschema_version: 1\n"
        f"request: {request}\nviews:\n{told}"
    )


@set_up_once
def with_the_cafe(here: World) -> None:
    """The café and its elements."""
    pd.started(here, PRODUCT)
    for name, mark, purpose in ELEMENTS:
        words = ("--name", name, "--mark", mark, "--purpose", purpose, DECIDED)
        ok(here, "element_new", PRODUCT, *words)


@set_up_once
def asked(here: World, *more: str, slug: str = "order-wheel") -> str:
    """Ask for the storyboard, with `more` words, and record a sketcher's start; the request's
    id."""
    words = ("--slug", slug, "--kind", "storyboard", "--serves", PRODUCT)
    question = ("--question", "How does a guest order with the wheel?")
    drawing = ("--elements", WHEEL, LAMP, BELL, THUMB)
    done = ok(
        here,
        "sketch_request_new",
        PRODUCT,
        *words,
        *pd.AN_IDEA,
        *question,
        *drawing,
        *more,
        DECIDED,
    )
    request = str(re.findall(rf"{PRODUCT}--rq-\d+-{slug}", done)[0])
    ok(here, "sketch_request_record_start", request, "--sketcher", "product-sketcher", DECIDED)
    return request


def drawn(here: World, request: str, text: str | None = None, folder: str = FOLDER) -> None:
    """The sketcher's `folder`, with the storyboard's page, or `text`, and its hand-back."""
    into = here.root / folder
    into.mkdir(parents=True, exist_ok=True)
    (into / "page.html").write_text(text or page(), encoding="utf-8")
    (into / "hand-back.yaml").write_text(hand_back(request), encoding="utf-8")
