"""The scene: every element's final frame, values and source (visual-communication DEC-005
point 5), and `compute_scene`, which computes it from a piece's content and libraries.

- **A tree of groups.** Each element has a frame, `x y width height`, relative to its
  parent, in px, rounded to 1/100 px half away from zero (`formula.rounded`). A group
  says which component drew it, with its library's version and its options; a page's
  group says it is a page. Draw order is the tree's order.
- **Primitives at the leaves:** `box`, `ellipse`, `text`, `line`, `image` and `path`,
  their properties under SVG's names. Colours stay role names; a renderer takes their values
  from the document of resolved values, so one scene serves every mode of the value axes. A
  paint may name an order's step instead, by its two roles and its share of the way between
  them, `step(<first>,<last>,<share>)`, the same in every mode; its value in each mode comes
  with the scene, among the colours, never from that document (`colour_steps`, DEC-032
  point 5).
- **A text** holds its text, its line height, the greatest among the typography roles
  its runs take, its paragraphs of runs, its lines and its measured height. Each run
  holds its text, its typography role and font properties, its paint, the font files
  that measured it (file name and sha256), how it was measured, and the source of each.
  Each line holds its text, its width, its baseline below its top, its paragraph, and
  its spans: each the part of one run of its paragraph that lies on it, with its width
  (DEC-012 points 4 and 7). Its anchor, its count of lines, whether its component gave it
  its width, where it stands each line in that width and whether it fills it are read here
  alone (`anchor`, `line_count`, `given_width`, `stands`, `line_left`, `fills_width`), which
  the checks and the viewing step's frames read (DEC-077 point 2): a text's start lies at
  its left.
- **A run's sign and ground** (DEC-036 point 3). A run whose text part chooses them holds
  `sign: true` and its `ground`, a role, each with its source. A span holds the sign
  before its text, `sign`: its run's concept's outline, `d` and `fill-rule`, mapped into a
  square as wide as the run's font size, `size`, the square's top below the line's top,
  `top`, and the gap after it, `gap`. It holds the ground behind it, `ground`: the top and
  the height of the ground's piece on the line, the radius of the ground's corners, `rx`,
  and the room before the span where the ground starts at it, `start`, and after it where
  the ground ends there, `end`. A span moves the pen by its room, its sign and gap, and
  its width, and a line's width counts them all.
- **An image** is drawn whole, centred, as large as its frame allows (`FIT`). One of a
  produced output holds the output, its variants by key and its exposed points, mapped into
  the image's frame. One of a picture file holds the file's bare name, `file`, and where it
  lies, `library`: `piece` for the piece's own `pictures/`, else `<library>@<version>`. Its
  name's source is the content's field that names it, or the component's default, and it
  holds no variants and no points (DEC-025 point 7). One of a picture role holds the role,
  `role`, as a paint holds its colour's, so one scene serves every value mode; its source is
  the brand's value, `role:<token path>`. A renderer is handed the file each image shows in each
  combination, whatever its source, never the scene's names. One of a picture role the brand
  gives no file at the scene's key is not drawn, and the result names it by its trace id
  (`SceneResult.unvalued`), so a move onto that brand can name it (DEC-025 point 8).
- **A path** is what a sign part draws (DEC-036 points 1 and 2): its concept's sign, an
  outline the engine mapped into the path's frame, `d`, in SVG's path data, and the rule
  that fills it, `fill-rule`. Its outline is fitted by its square, whole, centred and as
  large as the frame allows, and its numbers lie in its parent's frame, as a line's ends
  do, rounded as every length is, as absolute moves, lines, cubic curves and closes
  (`outlines`). Both name the concept as their source, the field that names it. It is
  painted as a box is, with `fill`, `stroke` and `stroke-width`. A renderer knows no sign
  by name, and a path holds no text, so it takes no place in what a reader's tools read.
- **A line** holds its two ends, `x1 y1 x2 y2`, and an arrowhead at either, `marker-start`
  and `marker-end`, where it draws one. A tie's connector also holds, where its route
  turns, every point of it, `points`, its ends first and last, and `attached`: for each
  end, the trace id of the element it meets with the side it meets, or the image part
  and the point it ends at (DEC-011 point 1). Its ends' sources are the end fields that
  name them. Where its part gives one, it holds the radius its turns are drawn round at,
  `rx`, as the part gives it: a renderer fits each turn to its legs. A line that can carry
  no gradient holds why, `no-gradient`, by its geometry alone, so one mark serves every mode
  (`gradient_laying.plain_word`, DEC-095 point 3): it shares a trunk, a stretch of it runs
  back against a gradient from its start to its end, or its two ends meet. A connector whose
  route cannot be computed, such as one through a loop, is left out, its finding recorded.
- **A 3D scene** (DEC-099 points 3 and 4): an image may hold an `overhang`, how far its picture
  runs past each side of its frame, in px, and a text may say by `drawn-by` which image's picture
  draws it, by its trace id. A renderer paints such a text only where that picture is not shown.
- **Traces.** Each element's id is its trace: the path of instances, parts and items
  from the top, joined by `/`; an item is `<list>[<id>]`, or `<list>#<place>` (from 1)
  where it has no id. A page of a top whose layouts are its pages' forms is traced as an
  item of the field that holds the pages, `<field>[<id>]`, and lies at the top's origin,
  as large as the top. Each drawn property names its source: `content:<field path>`, a
  run of a list of runs by its place, `<field path>#<place>`, as an item with no id,
  `fact:<word>`, `option:<name>`, `size:<axis>`, a size axis a switch chose by,
  `default:<library>/<component>`, `role:<token path>` or `engine`. A value the
  component leaves to the engine, such as a text's `text-anchor` where it gives none, is
  the engine's.
- **The root** holds the piece, its lock, the language, the key over its size axes, the
  seam's version, the trace ids of its pages in order, and whether they are fixed pages
  (DEC-031 point 2): the pages of a top whose layouts are its pages' forms, where that top
  asks for a height, by a formula or through its physical size, so each page gets it, as a
  deck's slides do. A site's pages, a page alone and the pages a top's slot declares are
  none, so a scene's pages are all fixed pages or none is. The top's name decides nothing.
  A renderer that does not read the fact draws every page as before. The root also holds
  the physical size of the piece's top, `{width, height}` in millimetres as the top declares
  it, or null where it declares none (DEC-034 point 3). Every page of the scene takes it. A
  renderer that did not read it would draw a printed page at a wrong size with no error, so
  the seam's version rose with it.
- **Heights a physical size sets.** A top with a physical size asks for its height through
  it, wherever it lies, so the height it asks for names the engine as its source, as does
  each page of its forms that gets it, and the height of a part that places it and gives
  none.

Computed, never committed: `Scene.to_dict()` gives one ordered value, so under one
release the same files and facts give the same scene on every machine, and two such
scenes compare. Two scenes with one root differ only in the text of an export's facts
(DEC-016 point 5). A renderer still gets plain text, so the seam's version stands.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from _lib import catalogue, gradient_laying, made_scene_parts, made_scenes, names, signs
from _lib import formula as fm
from _lib.env import Env, PictureInfo
from _lib.findings import ATTENTION, FACT, FAILS, Finding
from _lib.layout import (
    CROSS_SIZE,
    DRAWING_MISFIT,
    ENDS,
    ENDS_OF_LINE,
    GROUND_CORNER,
    TOLERANCE,
    Choice,
    Component,
    Context,
    Facts,
    Instance,
    Node,
    PageHeight,
    Part,
    Shortfall,
    Sizes,
    SmallestText,
    TextRun,
    page_heights,
    place_top,
    smallest_text,
    source_of_choice,
)
from _lib.scene_walk import route
from _lib.svg_drawings import Drawing
from _lib.text import MEASURED, Broken, Span, paragraphs
from _lib.title_letters import Title, title_of

#: Lengths are rounded to this many decimal places of a px.
PLACES = 2

#: How an image is fitted into its frame: whole, centred, as large as it allows.
FIT = "xMidYMid meet"

ENGINE = "engine"

#: A line's arrowheads, each drawn where it is not `none`.
MARKERS = ("marker-start", "marker-end")

#: The type of element each kind of part draws, where it is not the kind's own name.
DRAWN_AS = {"repeat": "group", "sign": "path"}

#: The key of an element whose part names the parts drawn before it that it lies over on
#: purpose: the trace ids of what they draw (`IDS`), and the library version that holds the
#: part (`LIBRARY`), where one does (DEC-066 points 1 and 2).
LIES_OVER = "lies-over"
IDS = "ids"
LIBRARY = "library"


def length(value: float) -> float:
    """A length as the scene holds it."""
    return fm.rounded(value, PLACES) + 0.0  # no negative zero


#: Where a text stands each of its lines in its width, by its `text-anchor`: the share of
#: the room a line leaves in that width that lies before the line. A text's start lies at
#: its left, so it stands its lines at its left edge, its centre or its right edge. These
#: are the anchors the scene knows (`anchor`).
STANDS = {"start": 0.0, "middle": 0.5, "end": 1.0}


def anchor(text: Mapping[str, Any]) -> str:
    """Where `text` stands each of its lines in its width, its `text-anchor`, as one of the
    anchors `STANDS` knows. An anchor the scene does not hold, or one it does not know, is
    the engine's default, the start."""
    held = str(text.get("text-anchor", "start"))
    return held if held in STANDS else "start"


def line_count(text: Mapping[str, Any]) -> int:
    """How many lines the scene holds for `text`: none for a text of no lines."""
    return len(text.get("lines") or [])


def given_width(text: Mapping[str, Any]) -> bool:
    """Whether `text`'s component gave it its width: false only where the scene names the
    engine as its width's source, as where the engine made the text as wide as its widest
    line ("Sources", `components.md`)."""
    return (text.get("sources") or {}).get("width") != ENGINE


def stands(text: Mapping[str, Any]) -> float:
    """The share of `text`'s width at which it stands each of its lines, by its `anchor`
    (`STANDS`): 0 at its left edge, 0.5 at its centre, 1 at its right edge."""
    return STANDS[anchor(text)]


def line_left(text: Mapping[str, Any], line: Mapping[str, Any]) -> float:
    """How far right of `text`'s left edge its line `line` starts: the share of the room the
    line leaves in the text's width at which the text stands it (`stands`). A line wider
    than its text starts left of it where the text stands its lines past the start."""
    return stands(text) * (float(text.get("width", 0)) - float(line.get("width", 0)))


def fills_width(text: Mapping[str, Any]) -> bool:
    """Whether `text` draws to both edges of its width: only a text of one line
    (`line_count`) whose component gave it no width (`given_width`), which the engine makes
    as wide as that line. A text given a width breaks its lines short of it, and the lines of
    a text of more than one end where their words do ("Breaking lines", `components.md`)."""
    return line_count(text) == 1 and not given_width(text)


@dataclass
class Element:
    """One element of the scene: a group or a primitive."""

    type: str
    id: str
    properties: dict[str, Any] = field(default_factory=dict)
    sources: dict[str, str] = field(default_factory=dict)
    children: list[Element] = field(default_factory=list)

    def set(self, name: str, value: Any, source: str = "") -> None:
        self.properties[name] = value
        if source:
            self.sources[name] = source

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"type": self.type, "id": self.id, **self.properties}
        out["sources"] = dict(sorted(self.sources.items()))
        if self.type == "group":
            out["children"] = [child.to_dict() for child in self.children]
        return out


@dataclass
class Scene:
    """One scene: one language and one combination of size-axis modes of a piece."""

    piece: str
    lock: Mapping[str, str]
    language: str
    size_key: str
    seam_version: int
    pages: list[str]
    children: list[Element]
    #: Whether the scene's pages are fixed pages (DEC-031 point 2).
    fixed_pages: bool = False
    #: The physical size of the piece's top, in millimetres, which each page takes; None
    #: where the top declares none (DEC-034 point 3).
    physical_size: tuple[float, float] | None = None

    def to_dict(self) -> dict[str, Any]:
        physical = self.physical_size
        return {
            "piece": self.piece,
            "lock": dict(sorted(self.lock.items())),
            "language": self.language,
            "size-key": self.size_key,
            "seam": self.seam_version,
            "pages": list(self.pages),
            "fixed-pages": self.fixed_pages,
            "physical-size": (
                None if physical is None else {"width": physical[0], "height": physical[1]}
            ),
            "children": [child.to_dict() for child in self.children],
        }

    def find(self, trace: str) -> Element | None:
        """The element with a trace id."""
        stack = list(self.children)
        while stack:
            element = stack.pop()
            if element.id == trace:
                return element
            stack.extend(element.children)
        return None


@dataclass(frozen=True)
class DrawingShown:
    """A drawing an image of the scene shows: the output its picture is kept as, its file's bare
    name, its proportions, as its width and its height, and the width of the image's frame, in
    px (DEC-097 point 4)."""

    output: str
    file: str
    proportions: tuple[float, float]
    frame: float


@dataclass
class SceneResult:
    """A scene, what computing it found, and which facts of its export it shows: each fact's
    word with the trace of every element that shows it. `unvalued` names each image of a
    picture role the brand gives no file at the scene's key, by its trace id, with the role:
    the scene does not draw it, and a move onto that brand names it (DEC-025 point 8).
    `shared` holds, for each page of a top whose layouts are its pages' forms, the trace of
    each of its parts that draws a field of the top, which every such page draws alike
    (`Instance.from_the_top`). `shown` holds each concept with a sign that an instance or a
    run names, and whether only its colour tells it apart, which the checks of signs read
    (`signs.shown`, DEC-036 point 8). `smallest` holds what the piece's top declares of the
    smallest text size of each medium, and `heights`, for each page by its trace, whether it
    asks for a height and whether the top's own drawing draws it, which the check of a
    text's size reads (`text_size`, DEC-055 points 2, 3 and 7). `added` holds, for each text
    that holds a line feed the engine added, by its trace, the place among its paragraphs,
    from 0, of each paragraph such a line feed ends, one after each path of a list of paths
    but the last, which the check of a paragraph that ends on a kept word does not read
    (`paragraph_ends`, DEC-056 point 1, DEC-075 point 1). `drawings` holds each drawing an
    image shows, from which the size of its picture follows (`shown_drawings`, DEC-097 point
    4). `made_scenes` holds each 3D scene an image shows, with what its picture is made for
    (`made_scenes`, DEC-099 points 3 and 4). None of the five is in the scene, so no renderer
    reads any."""

    scene: Scene
    findings: list[Finding]
    facts: dict[str, list[str]]
    unvalued: dict[str, str] = field(default_factory=dict)
    shared: dict[str, list[str]] = field(default_factory=dict)
    shown: list[signs.Shown] = field(default_factory=list)
    smallest: SmallestText | None = None
    heights: dict[str, PageHeight] = field(default_factory=dict)
    added: dict[str, frozenset[int]] = field(default_factory=dict)
    drawings: list[DrawingShown] = field(default_factory=list)
    made_scenes: list[made_scenes.Shown] = field(default_factory=list)


def compute_scene(
    *,
    piece: str,
    top: str,
    content: dict,
    language: str,
    lock: dict[str, str],
    size_key: str,
    seam_version: int,
    env: Env,
    facts: Facts,
    sizes: Sizes | None = None,
    choice: Choice | None = None,
    cases: catalogue.Settings | None = None,
) -> SceneResult:
    """The scene of a piece in one language and size combination, with what computing it
    found. `facts` fills the facts of its export, and no caller takes one by default (DEC-016
    point 5). `sizes` gives the size axes a piece can name, each at its mode at `size_key`
    (DEC-021 point 3); none where it is not given. `choice` says which drawing draws each
    instance of a layout, the piece's for every scene, and the scene states, at the piece,
    each instance it leaves to its top's own drawing (DEC-034 point 6); with none, every
    top draws its own layouts. `cases` are the piece's settings of the cases its catalogue
    draws, each listed component's normal case alone where it is not given (DEC-092 point
    2). Raises `MissingFont`, or `MissingGlyph`, before anything is laid out."""
    ctx = Context(env, language, facts, sizes, choice, cases)
    for trace, why in sorted(ctx.choice.refused.items()):
        message = (
            f"{trace} is drawn by its top's own drawing, in every language and at every size: "
            f"the brand's drawing {why}"
        )
        ctx.add(Finding(DRAWING_MISFIT, FACT, message, where=trace, extra={"piece": True}))
    root = place_top(ctx, top, content)
    pages: list[str] = []
    children = []
    fixed = root is not None and fixed_pages(root)
    emitter = _Emitter(ctx, pages, fixed)
    if root is not None:
        for trace, node in root.texts():
            for run in node.runs:
                run.style.check(run.text, trace)
        children.append(emitter.root(root))
    physical = root.component.physical_size if root is not None else None
    scene = Scene(
        piece, dict(lock), language, size_key, seam_version, pages, children, fixed, physical
    )
    shared = {page.trace: page.from_the_top() for page in (root.pages if root else [])}
    return SceneResult(
        scene,
        list(ctx.findings),
        emitter.facts,
        unvalued=emitter.unvalued,
        shared=shared,
        shown=signs.shown(root) if root is not None else [],
        smallest=smallest_text(ctx, top) if root is not None else None,
        heights=page_heights(root) if root is not None else {},
        added=emitter.added,
        drawings=emitter.drawings,
        made_scenes=emitter.made_scenes,
    )


def _lies_over(instance: Instance, parts: Mapping[str, Element]) -> None:
    """On each element of `instance` whose part names parts under `lies-over`, what it lies
    over on purpose (DEC-066 point 2): the trace ids of the elements those parts draw here,
    and the library version that holds the part, `<library>@<version>`, where one does. A
    named part that draws nothing here adds none, and an element whose named parts draw
    nothing holds none. It is no property the element draws, so it names no source."""
    for name, named in instance.component.lies_over.items():
        drawn = parts.get(name)
        ids = [parts[each].id for each in named if each in parts]
        if drawn is None or not ids:
            continue
        said: dict[str, Any] = {IDS: ids}
        if "@" in instance.library:
            said[LIBRARY] = instance.library
        drawn.set(LIES_OVER, said)


def fixed_pages(top: Instance) -> bool:
    """Whether the pages of the top `top` are fixed pages (DEC-031 point 2): its layouts are
    its pages' forms, and it asks for a height, by a formula or through its physical size,
    which each page then gets (DEC-022 point 3, DEC-034 point 3). A top that asks for none,
    as a site does, lets each page take its own. A top that is a page alone, or whose slot
    declares its pages, has no pages' forms."""
    return top.component.forms and top.component.asks_for("height")


def _proportioned(component: Component, size: str) -> bool:
    """Whether the engine sets the `size` the component asks for: its height, from the width
    it asks for in its physical size's proportion (DEC-034 point 3)."""
    return size == "height" and component.physical_size is not None


class _Emitter:
    """Turns placed instances into the scene's elements, computing each value as it goes, and
    names each image of a picture role it leaves out, since the brand gives it no file. It
    keeps, for each text that holds a line feed the engine added, the paragraphs such a line
    feed ends (`SceneResult.added`)."""

    def __init__(self, ctx: Context, pages: list[str], fixed: bool) -> None:
        self.ctx = ctx
        self.pages = pages
        self.fixed = fixed
        self.facts: dict[str, list[str]] = {}
        self.unvalued: dict[str, str] = {}
        self.added: dict[str, frozenset[int]] = {}
        self.drawings: list[DrawingShown] = []
        self.made_scenes: list[made_scenes.Shown] = []

    def root(self, top: Instance) -> Element:
        """The top's group. A top whose layouts are its pages' forms and asks for no height
        is as tall as its tallest page, which the engine sets (DEC-022 point 3), as it sets
        the height of a top with a physical size (DEC-034 point 3)."""
        component = top.component
        sizes = tuple(
            ENGINE
            if _proportioned(component, s) or (component.forms and s not in component.preferred)
            else top.source(f"preferred.{s}", component.preferred.get(s))
            for s in ("width", "height")
        )
        return self.group(top, (0.0, 0.0), (ENGINE, ENGINE), sizes)

    def group(
        self,
        instance: Instance,
        place: tuple[float, float],
        place_sources: tuple[str, str],
        size_sources: tuple[str, str],
    ) -> Element:
        attempt = self.ctx.attempt
        element = Element("group", instance.trace)
        element.set("x", length(place[0]), place_sources[0])
        element.set("y", length(place[1]), place_sources[1])
        for size, source in zip(("width", "height"), size_sources, strict=True):
            element.set(size, length(attempt(lambda s=size: instance.get("size", s), 0.0)), source)
        element.set("component", instance.component.use)
        _, _, version = instance.library.partition("@")
        if version:
            element.set("version", version)
        if instance.options:
            element.set(
                "options", {name: instance.options[name] for name in sorted(instance.options)}
            )
            for name in sorted(instance.options):
                element.sources[f"options.{name}"] = instance.option_sources[name]
        if instance.is_page:
            element.set("page", True)
            self.pages.append(instance.trace)
        parts: dict[str, Element] = {}
        for name, node in instance.nodes.items():
            drawn = self.part(instance, name, node) if node.present else None
            if drawn is not None:
                element.children.append(drawn)
                parts[name] = drawn
            elif node.unvalued:
                self.unvalued[f"{instance.trace}/{name}"] = node.unvalued
        _lies_over(instance, parts)
        for name, node in instance.nodes.items():
            if node.made_scene and name in parts:
                self._made_scene(instance, node, parts)
        if instance.tie is not None:
            instance.report_shared_parts()
        # The pages of a top whose layouts are its pages' forms, each at the top's origin. A
        # page that takes its own height names where that height comes from (DEC-022 point 3).
        for page in instance.pages:
            sizes = tuple(
                page.source(f"preferred.{s}", page.component.preferred.get(s))
                if page.takes_own(s)
                else ENGINE
                for s in ("width", "height")
            )
            element.children.append(self.group(page, (0.0, 0.0), (ENGINE, ENGINE), sizes))
        for short in attempt(instance.shortfalls, []):
            self._short(instance.trace, short)
        return element

    def _short(self, trace: str, short: Shortfall) -> None:
        """A component, or a list, that gets less than it asks for. One that asks for more
        than zero, `asks` None, says why: its list sizes it by place, or it takes the size it
        is given, and what gave it; one that asks for less than zero names its formula
        (DEC-038 point 5, DEC-073 points 1 and 4). The finding lies at the content, or in the
        component `use` names."""
        asked = f"{length(short.asks)}" if short.asks is not None else "more than 0"
        said = ", ".join(each for each in (asked, short.why, short.by) if each)
        self.ctx.report(
            "gets-less",
            f"{trace} gets {length(short.gets)} px of {short.size} and asks for {said}",
            where=trace,
            use=short.use,
        )

    def _source(self, instance: Instance, node: Node, key: str) -> str:
        given = node.gives(key)
        if given is not None and not (node.part.kind == "text" and key == "height"):
            return instance.source(*given)
        if node.child is not None and key in ("width", "height"):
            # A stretch its instance passes on sets the size, beside what the child asks, and
            # the engine sets the height a child asks for through its physical size.
            passed = self.ctx.attempt(lambda: instance.passed_on(node.part.name, key), 0.0)
            if passed > TOLERANCE or _proportioned(node.child.component, key):
                return ENGINE
            return f"default:{node.child.component.use}"
        return ENGINE

    def _frame(self, element: Element, instance: Instance, node: Node) -> None:
        for key in ("x", "y", "width", "height"):
            value = self.ctx.attempt(lambda k=key: instance.get("part", node.part.name, k), 0.0)
            element.set(key, length(value), self._source(instance, node, key))

    def part(self, instance: Instance, name: str, node: Node) -> Element | None:
        """The element a part draws. None for a tie's connector whose route cannot be
        computed, such as one through a loop: it is left out, so no line is drawn to a
        guessed place, and its finding was recorded where its ends were computed."""
        kind = node.part.kind
        if kind == "line" and "connect" in node.part.spec:
            if not self.ctx.attempt(lambda: instance.get("route", name), []):
                return None
        if node.child is not None:
            attempt = self.ctx.attempt
            place = tuple(
                attempt(lambda k=k: instance.get("part", name, k), 0.0) for k in ("x", "y")
            )
            places = (self._source(instance, node, "x"), self._source(instance, node, "y"))
            sizes = (self._source(instance, node, "width"), self._source(instance, node, "height"))
            return self.group(node.child, (place[0], place[1]), places, sizes)
        element = Element(DRAWN_AS.get(kind, kind), f"{instance.trace}/{name}")
        self._frame(element, instance, node)
        if kind == "repeat":
            self._items(element, instance, node)
        elif kind == "line":
            self._line(element, instance, node)
        elif kind == "text":
            self._text(element, instance, node)
        elif kind == "image":
            self._image(element, instance, node)
        elif kind == "sign":
            self._path(element, instance, node)
        else:
            self._shape(element, instance, node)
        return element

    def _paints(
        self, element: Element, instance: Instance, node: Node, paints: tuple[str, ...]
    ) -> None:
        for prop in paints:
            role, source = self.ctx.attempt(
                lambda p=prop: instance.paint(node.part.name, p), (None, "")
            )
            if role is not None:
                element.set(prop, role, source)

    def _lengths(
        self, element: Element, instance: Instance, node: Node, props: tuple[str, ...]
    ) -> None:
        name = node.part.name
        for prop in props:
            if prop in node.part.props:
                raw = node.part.props[prop]
                where = f"parts.{name}.{node.part.kind}.{prop}"
                value = self.ctx.attempt(lambda w=where, r=raw: instance.number(w, r), 0.0)
                element.set(prop, length(value), instance.source(where, raw))

    def _shape(self, element: Element, instance: Instance, node: Node) -> None:
        self._paints(element, instance, node, ("fill", "stroke"))
        self._lengths(element, instance, node, ("stroke-width", "rx"))
        shadow = node.part.props.get("shadow")
        if isinstance(shadow, str):  # a value of another shape was recorded as the part was read
            element.set("shadow", shadow, f"role:{shadow}")

    def _path(self, element: Element, instance: Instance, node: Node) -> None:
        """A sign's path (DEC-036 points 1 and 2): its outline mapped into the frame the
        scene holds, with the rule that fills it, each from the concept that names it, and
        painted as a box is. It is drawn only where it has an outline."""
        outline = node.outline
        if outline is None:
            return
        x, y, width, height = (float(element.properties[k]) for k in ("x", "y", "width", "height"))
        element.set("d", outline.mapped(x, y, width, height), instance.concept_source)
        element.set("fill-rule", outline.fill_rule, instance.concept_source)
        self._paints(element, instance, node, ("fill", "stroke"))
        self._lengths(element, instance, node, ("stroke-width",))

    def _line(self, element: Element, instance: Instance, node: Node) -> None:
        name, spec = node.part.name, node.part.spec
        connects = "connect" in spec
        if connects:
            self._connector(element, instance, node)
        else:
            for end in ENDS_OF_LINE:
                value = self.ctx.attempt(lambda e=end: instance.get("part", name, e), 0.0)
                element.set(
                    end, length(value), instance.source(f"parts.{name}.{end}", spec.get(end))
                )
        self._paints(element, instance, node, ("stroke",))
        # Only a connector turns, so only a connector holds the radius of its turns.
        self._lengths(
            element, instance, node, ("stroke-width", "rx") if connects else ("stroke-width",)
        )
        for prop in MARKERS:
            if prop in node.part.props:
                where, raw = f"parts.{name}.line.{prop}", node.part.props[prop]
                word = instance.word(where, raw, "none")
                if word != "none":
                    element.set(prop, word, instance.source(where, raw))
        plain = gradient_laying.plain_word(
            route(element.properties), shares_trunk=connects and instance.shares_trunk()
        )
        if plain is not None:
            element.set(gradient_laying.PLAIN, plain, ENGINE)

    def _connector(self, element: Element, instance: Instance, node: Node) -> None:
        """A tie's connector (DEC-011 point 1): its ends, each from the end field that names
        it, every point of its route where it turns, and which element each end meets,
        and where (DEC-005 points 2 and 5). Its route is computed: `part` leaves out a
        connector whose route is not."""
        name = node.part.name
        through = instance.get("route", name)
        sources = {which: instance.ends[which].source for which in ENDS}
        for end, (x, y) in (("1", through[0]), ("2", through[-1])):
            which = "start" if end == "1" else "end"
            element.set(f"x{end}", length(x), sources[which])
            element.set(f"y{end}", length(y), sources[which])
        if len(through) > 2:
            element.set("points", [{"x": length(x), "y": length(y)} for x, y in through], ENGINE)
        attached = self.ctx.attempt(lambda: instance.attached(name), {})
        if attached:
            element.set("attached", attached)
            for which in attached:
                element.sources[f"attached.{which}"] = sources[which]

    def _text(self, element: Element, instance: Instance, node: Node) -> None:
        name, props = node.part.name, node.part.props
        empty = Broken((), (), False)
        broken = self.ctx.attempt(lambda: instance.get("lines", name), empty)
        where = f"parts.{name}.text"
        # Where the component gives no anchor, the engine's default, `start`, is the engine's.
        anchor_raw = props.get("text-anchor")
        _, _, chosen = instance.pick(f"{where}.text-anchor", anchor_raw)
        anchor = instance.word(f"{where}.text-anchor", anchor_raw, "start")
        given = f"default:{instance.component.use}" if anchor_raw is not None else ENGINE
        element.set("text-anchor", anchor, source_of_choice(chosen) if chosen else given)
        tallest = max(node.runs, key=lambda run: run.style.line_height).style
        element.set("line-height", length(node.line_height), f"role:{tallest.role}")
        element.set("text", node.text, instance.source_of_text(node.part))
        if "fact" in props:
            self.facts.setdefault(props["fact"], []).append(element.id)
        if node.added:
            self.added[element.id] = frozenset(node.text.count("\n", 0, at) for at in node.added)
        split = broken.paragraphs or paragraphs([run.text for run in node.runs])
        element.set(
            "paragraphs",
            [
                [self._run(instance, node, node.runs[index], text) for index, text in parts]
                for parts in split
            ],
            ENGINE,
        )
        corner = None
        if any(span.ground is not None for line in broken.placed for span in line.spans):
            corner = self.ctx.attempt(lambda: self.ctx.role_number(GROUND_CORNER), 0.0)
        lines = [
            {
                "text": line.text,
                "width": length(line.width),
                "baseline": length(line.baseline),
                "paragraph": line.paragraph,
                "spans": [
                    self._span(span, node.runs[split[line.paragraph][span.run][0]], corner)
                    for span in line.spans
                ],
            }
            for line in broken.placed
        ]
        element.set("lines", lines, ENGINE)
        element.set("measured-height", length(len(broken.lines) * node.line_height), ENGINE)
        for run in node.runs:
            why = instance.unpainted(name, run)
            if why is not None:
                self.ctx.add(
                    Finding(
                        "concept-uncoloured",
                        ATTENTION,
                        f"{element.id}: the run {run.place} names the concept `{run.concept}`, "
                        f"which shows in no colour: {why} paints it with a role",
                        where=element.id,
                        fix="give the run a style its component paints from its colour family, "
                        "or drop the override; or ask the releaser of what paints the style to "
                        "paint it from a colour family",
                        who="the piece's author",
                    )
                )
        if broken.overflow:
            element.set("overflow", True, ENGINE)
            self._overflow(element, instance, node, broken)

    @staticmethod
    def _span(span: Span, run: TextRun, corner: float | None) -> dict[str, Any]:
        """A span of a line as the scene holds it: its run's place among its paragraph's
        runs, its text and its width; with the sign before its text, its run's concept's
        outline mapped into a square as wide as the run's font size, and the ground behind
        it, each where it has one, with the room the engine gave them (DEC-036 point 3)."""
        held: dict[str, Any] = {"run": span.run, "text": span.text, "width": length(span.width)}
        sign, ground = span.sign, span.ground
        if sign is not None and run.outline is not None:
            held["sign"] = {
                "d": run.outline.mapped(0.0, 0.0, sign.size, sign.size),
                "fill-rule": run.outline.fill_rule,
                "size": length(sign.size),
                "top": length(sign.top),
                "gap": length(sign.gap),
            }
        if ground is not None:
            held["ground"] = {
                "top": length(ground.top),
                "height": length(ground.height),
                "rx": length(corner or 0.0),
            }
            if ground.start is not None:
                held["ground"]["start"] = length(ground.start)
            if ground.end is not None:
                held["ground"]["end"] = length(ground.end)
        return held

    @staticmethod
    def _chosen(instance: Instance, part: Part, run: TextRun, prop: str) -> str:
        """Where the text `part`'s choice of `prop` for `run` comes from: the run's word,
        where it chooses by the run styles, else the option or the size that chose it, else
        its component."""
        raw = part.props.get(prop)
        _, _, chosen = instance.pick(f"parts.{part.name}.text.{prop}", raw, run.word)
        if chosen and chosen in instance.component.runs:
            return run.word_source
        return source_of_choice(chosen) if chosen else f"default:{instance.component.use}"

    def _run(self, instance: Instance, node: Node, run: TextRun, text: str) -> dict[str, Any]:
        """A run of a text as the scene holds it, within one paragraph: its part of the
        run's text, its typography role and font properties, its paint, the font files
        that measured its text, how it was measured, and the source of each (DEC-012
        points 3, 4 and 7); and, where its part chooses them for it, that it draws its
        concept's sign, and its ground, a role (DEC-036 point 3)."""
        style, part = run.style, node.part
        role = f"role:{style.role}"
        held: dict[str, Any] = {"text": text}
        sources = {"text": run.source, "style": self._chosen(instance, part, run, "style")}
        fill, fill_source = self.ctx.attempt(
            lambda: instance.paint(part.name, "fill", run), (None, "")
        )
        if fill is not None:
            held["fill"], sources["fill"] = fill, fill_source
        if instance.run_sign(part.name, run) is not None:
            held["sign"], sources["sign"] = True, self._chosen(instance, part, run, "sign")
        ground, ground_source = instance.run_ground(part.name, run)
        if ground is not None:
            held["ground"], sources["ground"] = ground, ground_source
        held["style"] = style.role
        held["font-family"], sources["font-family"] = list(style.families), role
        held["font-size"], sources["font-size"] = length(style.size), role
        if style.weight is not None:
            held["font-weight"], sources["font-weight"] = style.weight, role
        faces = style.faces_used(run.text)
        held["fonts"] = [
            {"family": f.family, "file": f.path.name, "sha256": f.sha256} for f in faces
        ]
        held["measured"] = style.measured
        held["sources"] = dict(sorted(sources.items()))
        return held

    def _overflow(self, element: Element, instance: Instance, node: Node, broken: Broken) -> None:
        """A text that overflows its width: it fails where each of its runs is measured from
        a font file, and asks for attention where some run is measured from a table or by an
        estimate, which may be wider than it is drawn (DEC-005 point 14). A fact's text lies
        in no content file, so its overflow lies in the component that gives it its width,
        which it names (DEC-016 point 5)."""
        width = element.properties["width"]
        use = instance.component.use if "fact" in node.part.props else ""
        source = instance.source_of_text(node.part)
        shown = f"{source} in `{use}`" if use else source
        found = self.ctx.finding(
            "text-overflow",
            f"{element.id}: a word of {shown} is wider than the text's width {width} px: "
            f"{length(broken.natural)} px",
            where=element.id,
            use=use,
        )
        if use:
            found = replace(found, fix=f"give the text `{node.part.name}` of `{use}` more width")
        estimated = sorted({run.style.measured for run in node.runs} - {MEASURED})
        if estimated:
            found = replace(
                found,
                level=ATTENTION,
                message=f"{found.message}, measured in part {', '.join(estimated)}, "
                "not from a font file",
                who="the piece's author",
            )
        self.ctx.add(found)

    def _image(self, element: Element, instance: Instance, node: Node) -> None:
        if node.role:
            self._picture_role(element, instance, node)
            return
        if node.read is not None:
            self._picture_file(element, instance, node)
            return
        picture = node.picture
        source = f"default:{instance.component.use}"
        if node.drawing is not None:
            self._drawing_shown(element, node.drawing, node)
        elif not node.made_scene:
            source = instance.source_of_field(node.part.props["produced"])
        element.set("output", node.output, source)
        element.set("preserveAspectRatio", FIT, ENGINE)
        if picture is None:  # a drawing or a 3D scene whose picture is not made yet
            picture = PictureInfo({}, {})
        variants = {
            key: {
                "file": picture.variants[key]["file"],
                "pixels": {
                    "width": picture.variants[key]["pixels"]["width"],
                    "height": picture.variants[key]["pixels"]["height"],
                },
            }
            for key in sorted(picture.variants)
        }
        element.set("variants", variants, ENGINE)
        points = self.ctx.attempt(lambda: instance.get("points", node.part.name), {})
        element.set(
            "points",
            {p: {"x": length(x), "y": length(y)} for p, (x, y) in sorted(points.items())},
            ENGINE,
        )

    def _made_scene(self, instance: Instance, node: Node, parts: Mapping[str, Element]) -> None:
        """The 3D scene an image shows, once the parts of its instance are drawn: how far its
        picture runs past each side of its frame, the title it draws, which then names the image,
        and what its picture is made for (DEC-099 points 3 and 4). A picture that draws other
        words than the title says now is none of this title's, so the image shows none, and the
        title is painted."""
        name = node.part.name
        element, overhang = parts[name], self._overhang(instance, node)
        if overhang:
            element.set(made_scenes.OVERHANG, overhang, f"default:{instance.component.use}")
        held = element.properties
        title: Title | None = None
        text = parts.get(made_scene_parts.drawn_by(instance.component.parts, name) or "")
        if text is not None and text.properties.get("lines"):
            title = self._title(instance, text, element)
            text.set(made_scenes.DRAWN_BY, element.id, f"default:{instance.component.use}")
        words = title.words if title is not None else None
        drawn = node.picture.words if node.picture is not None else {}
        held["variants"] = {
            key: variant for key, variant in held["variants"].items() if drawn.get(key) == words
        }
        at = made_scenes.At(
            (held["width"], held["height"]),
            overhang,
            words,
            title.hash if title is not None else None,
            title,
        )
        if at.problem is not None:
            self._unfilled(
                instance, name, f"its picture cannot be made: {at.problem[0]}", at.problem[1]
            )
        roles, models = (
            made_scene_parts.listed(node.part, key)
            for key in (made_scenes.ROLES, made_scenes.MODELS)
        )
        self.made_scenes.append(made_scenes.Shown(node.output, node.file, roles, models, at))

    def _overhang(self, instance: Instance, node: Node) -> float:
        """How far the picture runs past each side of its frame, as its part gives it: nothing on
        a fixed page, which takes none (DEC-099 point 4)."""
        name, props = node.part.name, node.part.props
        if made_scenes.OVERHANG not in props:
            return 0.0
        where, raw = f"parts.{name}.image.{made_scenes.OVERHANG}", props[made_scenes.OVERHANG]
        given = length(self.ctx.attempt(lambda: instance.number(where, raw), 0.0))
        if given < 0:
            self._unfilled(instance, name, f"its overhang is {given} px", "give it 0 px or more")
        elif given and self.fixed:
            why = "a page of a fixed height, such as a slide, takes no overhang"
            self._unfilled(instance, name, why, f"take `{made_scenes.OVERHANG}` out")
        else:
            return given
        return 0.0

    def _unfilled(self, instance: Instance, name: str, why: str, fix: str) -> None:
        trace = f"{instance.trace}/{name}"
        found = Finding(
            made_scenes.TOO_WIDE,
            FAILS,
            f"{trace}: {why}",
            where=f"parts.{name}.image",
            fix=fix,
            extra={"component": instance.component.use},
        )
        self.ctx.add(found)

    def _title(self, instance: Instance, text: Element, image: Element) -> Title:
        """The title the scene's text `text` holds, its letters laid in the frame of `image`. A
        letter with no outline to hand over fails, since the picture would leave it out."""
        held = text.properties
        starts = [line_left(held, line) for line in held["lines"]]
        frame = (image.properties["x"], image.properties["y"])
        title, otherwise = title_of(held, starts, frame, self.ctx.faces)
        for why in dict.fromkeys(otherwise):
            self.ctx.report(
                "scene-title-undrawn",
                f"{text.id}: a 3D scene cannot draw it: {why}",
                where=f"parts.{text.id.rpartition('/')[2]}",
                use=instance.component.use,
            )
        return title

    def _drawing_shown(self, element: Element, drawing: Drawing, node: Node) -> None:
        """Keeps the drawing the image `element` shows, with its frame's width (DEC-097 point
        4). The scene holds it as any produced output's image, so a renderer draws it alike."""
        proportions = (drawing.width, drawing.height)
        frame = float(element.properties["width"])
        self.drawings.append(DrawingShown(node.output, node.file, proportions, frame))

    def _picture_file(self, element: Element, instance: Instance, node: Node) -> None:
        """An image of a picture file (DEC-025 point 7): its bare name, from the content's
        field or the component's default, and where it lies, the piece or the library
        version of the component that names it. It holds no variants and no points."""
        props = node.part.props
        if "content" in props:
            source = instance.source_of_field(props["content"])
            lies = names.PIECE
        else:
            source = f"default:{instance.component.use}"
            lies = instance.library or names.PIECE
        element.set("file", node.file, source)
        element.set("library", lies, ENGINE)
        element.set("preserveAspectRatio", FIT, ENGINE)

    def _picture_role(self, element: Element, instance: Instance, node: Node) -> None:
        """An image of a picture role (DEC-025 point 7): the role, which stays a role, as a
        paint's colour does, since its file may follow a value axis, its source the brand's
        value. It holds no file, no variants and no points: the engine hands each renderer
        the file the brand gives the role in each combination."""
        element.set("role", node.role, f"role:{node.role}")
        element.set("preserveAspectRatio", FIT, ENGINE)

    def _items(self, element: Element, instance: Instance, node: Node) -> None:
        """A list's items, each a group in its frame. An item's size across its line that a
        `cross-size` gives names what a part's formula names as its source (DEC-038 point
        6), and so does the width a row that wraps gives by its length an item that asks
        for none (DEC-093 point 2); the engine sets the rest."""
        name, part = node.part.name, node.part
        sizes = {"width": ENGINE, "height": ENGINE}
        if instance.sized_by_place(name) is not None:
            where = f"parts.{name}.{part.operator}.{CROSS_SIZE}"
            sizes[part.cross] = instance.source(where, part.settings[CROSS_SIZE])
        row = instance.wrapped_row(name)
        for item in node.items:
            frame = self.ctx.attempt(
                lambda i=item: instance.item_frame(name, i.position), (0.0, 0.0, 0.0, 0.0)
            )
            length = row.length_of(item) if row is not None else None
            width = instance.source(*length) if length is not None else sizes["width"]
            group = self.group(
                item, (frame[0], frame[1]), (ENGINE, ENGINE), (width, sizes["height"])
            )
            element.children.append(group)
        if instance.component.ties(part) is not None:
            return  # each tie lies in the part's whole frame, asking for none
        for axis, size in (("main", part.main), ("cross", part.cross)):
            if size in part.spec:
                gets = self.ctx.attempt(lambda s=size: instance.get("part", name, s), 0.0)
                asks = self.ctx.attempt(lambda a=axis: instance.get(a, name).asked, 0.0)
                if asks - gets > TOLERANCE:
                    self._short(element.id, Shortfall(size, gets, asks))
