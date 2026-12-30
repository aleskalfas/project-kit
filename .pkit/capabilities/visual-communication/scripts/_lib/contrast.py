"""The check of contrast as drawn: each text and each sign a page draws, against the fills under
it, in each combination its scene serves (visual-communication DEC-004 point 8, DEC-012 point
3, DEC-036 points 3 and 8).

It states its reach (`CONTRAST`), beside its id, in the words of its entry in the list of
checks (DEC-063 point 1). It reads one scene and the values of its colours, and no file.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from _lib import outlines, tokens
from _lib import pipeline as pl
from _lib.findings import FAILS, Finding
from _lib.scene import line_left
from _lib.scene_checks import Reach, SceneCheck
from _lib.scene_walk import pages, walk

#: WCAG's large text: at least 24 px, or 18.66 px and bold (DEC-004 point 8).
LARGE = 24.0
LARGE_BOLD = 18.66
BOLD = 700

#: The finding on a text or a sign below the contrast it must reach as drawn, and the level
#: a sign must reach, WCAG's for other marks (DEC-004 point 8, DEC-036 point 8).
CONTRAST_DRAWN = "contrast-drawn"
MARKS = "marks"

#: The colour a text with no fill is drawn in.
BLACK = {"colorSpace": "srgb", "components": [0, 0, 0], "alpha": 1}

#: The check of contrast as drawn, a check of colour, with its reach, since the reviewer
#: reads its silence (DEC-004 point 8, DEC-012 point 3, DEC-036 points 3 and 8, DEC-063 point
#: 1). Its findings each name the combination they hold for, but one on a sign that paints
#: nothing, which holds for every combination.
CONTRAST = SceneCheck(
    "contrast as drawn",
    colour=True,
    id="contrast-as-drawn",
    labels=(CONTRAST_DRAWN,),
    reach=Reach(
        measures=(
            "each run of a text a page draws, in the run's own paint, black where it has "
            "none, at WCAG's level for the run's size and weight, against the fills under the "
            "middle of each span of the run, in each combination its scene serves "
            "(DEC-004 point 8, DEC-012 point 3)",
            "each sign a page draws, against the fills under its middle, at WCAG's level for "
            "other marks: a sign part, which holds where its fill or its stroke reaches that "
            "level, and fails where it paints neither; and a run's sign, in the run's paint, "
            "with its span where the same fills lie under both (DEC-036 point 8)",
            "as the fills under a point, each box, ellipse or path with a fill drawn before the "
            "text or the sign that holds the point, a path holding it where its outline fills "
            "it by its fill rule, a translucent one laid over the one under it, and a run's "
            "ground over them (DEC-004 point 8, DEC-036 point 3)",
        ),
        leaves_out=(
            "a span or a sign over a picture, where no box, ellipse or path with a fill is "
            "drawn over the picture under its middle, and whose run draws no ground, which a "
            "reviewer judges (DEC-004 point 8)",
            "a span or a sign over nothing, under whose middle no box, ellipse or path with a "
            "fill is drawn, and whose run draws no ground (DEC-063 point 1)",
            "a span or a sign painted with a colour role the brand lacks, or over a fill "
            "painted with one, which `unknown-colour` reports (DEC-063 point 1)",
            "a combination in which a run's paint, or every paint of a sign, has no colour, "
            "so it draws nothing there (DEC-063 point 1)",
            "a combination in which none of the fills under the middle of a span or a sign "
            "that have a colour there is opaque, of the nine boxes, ellipses and paths with a "
            "fill drawn last before it under that middle, and the run's ground "
            "(DEC-063 point 1)",
            "the fills under a span or a sign elsewhere than under its middle (DEC-063 point 1)",
            "a text with no line, and a path with no outline, neither of which draws "
            "anything (DEC-063 point 1)",
        ),
    ),
)


def drawn_contrast(
    scene: Mapping[str, Any], colours: Mapping[str, Mapping[str, Any]], keys: Sequence[str]
) -> list[Finding]:
    """Each run of each text of a scene, and each sign, measured against the fill under it,
    in each combination `keys` names (DEC-004 point 8, DEC-012 point 3, DEC-036 point 8). A
    run is measured at WCAG's level for its size and weight, in its own paint. A sign is
    measured at WCAG's level for other marks: a sign part's path holds where its fill or its
    stroke reaches it, and a run's sign in the run's paint (`_sign_contrast`). The fill
    under a run's span of a line, or under a sign, is that of the last box, ellipse or path
    drawn before it that holds the span's or the sign's middle, a path where its outline
    fills it; a translucent one is laid over the one under it. A span or a sign over a
    picture is not measured, nor one with nothing under it, and a text's other spans are.
    A fill with no colour in a combination draws nothing there, so what lies under it
    shows; a paint of a run or a sign with none there draws nothing to measure there, and
    the renderer reports the loss."""
    found = []
    for page in pages(scene):
        painted: list[tuple[Mapping[str, Any], float, float]] = []
        for element, x, y in walk(page.get("children", [])):
            kind = element.get("type")
            if kind in ("box", "ellipse", "image"):
                painted.append((element, x, y))
            elif kind == "text" and element.get("lines"):
                found.extend(_text_contrast(element, x, y, painted, colours, keys))
            elif kind == "path" and element.get("d"):
                found.extend(_sign_contrast(element, x, y, painted, colours, keys))
                painted.append((element, x, y))  # its fill lies under what is drawn after it
    return found


def _text_contrast(
    text: Mapping[str, Any],
    x: float,
    y: float,
    painted: Sequence[tuple[Mapping[str, Any], float, float]],
    colours: Mapping[str, Mapping[str, Any]],
    keys: Sequence[str],
) -> list[Finding]:
    left = x + float(text["x"])
    step = float(text["line-height"])
    paragraphs = text.get("paragraphs") or [[{}]]
    # Each look of a run and the fills under its spans, in the order first met, and each
    # look of a run's sign where it lies on other fills than its span's text.
    measured: list[tuple[Mapping[str, Any], list[str], bool]] = []
    looks: list[tuple[Any, ...]] = []
    for index, line in enumerate(text["lines"]):
        runs = paragraphs[line.get("paragraph", 0)] or [{}]
        # Where the text stands the line in its width is the scene's to say (`line_left`).
        at = left + line_left(text, line)
        top = y + float(text["y"]) + index * step
        middle = top + step / 2
        # A line with no span is measured at its start, in its paragraph's first run.
        spans = line.get("spans") or [{"run": 0, "width": 0}]
        for span in spans:
            run = runs[int(span.get("run", 0))]
            span_width = float(span.get("width", 0))
            # A run's ground and sign take room beside its text, and the ground is the fill
            # each is measured against (DEC-036 point 3).
            ground, sign = span.get("ground") or {}, span.get("sign")
            at += float(ground.get("start", 0))
            marked: list[str] | None = None
            if sign is not None:
                size = float(sign["size"])
                marked = _under((at + size / 2, top + float(sign["top"]) + size / 2), painted)
                at += size + float(sign["gap"])
            stack = _under((at + span_width / 2, middle), painted)
            if ground and run.get("ground") is not None:
                stack = [*(stack or []), str(run["ground"])]
                if sign is not None:
                    marked = [*(marked or []), str(run["ground"])]
            at += span_width + float(ground.get("end", 0))
            look = (run.get("fill"), run.get("font-size"), run.get("font-weight"), stack)
            # A span over a picture, None, is a reviewer's to judge, and one over nothing is
            # not measured: either way the text's other spans are.
            if stack and look not in looks:
                looks.append(look)
                measured.append((run, stack, False))
            # A sign on the fills of its text is measured with it, at a level as strict.
            if marked and marked != stack and (run.get("fill"), marked) not in looks:
                looks.append((run.get("fill"), marked))
                measured.append((run, marked, True))
    found = []
    for run, stack, of_sign in measured:
        found.extend(_run_contrast(text, run, stack, colours, keys, sign=of_sign))
    return found


def _run_contrast(
    text: Mapping[str, Any],
    run: Mapping[str, Any],
    stack: Sequence[str],
    colours: Mapping[str, Mapping[str, Any]],
    keys: Sequence[str],
    *,
    sign: bool = False,
) -> list[Finding]:
    """A run of a text measured against one stack of fills under it, in its own paint, at
    WCAG's level for its size and weight; or, where `sign`, the run's sign, at the level
    for other marks (DEC-036 point 8)."""
    role = run.get("fill")
    if role is not None and role not in colours:
        return []  # a colour role the brand lacks is a finding of its own
    if any(fill not in colours for fill in stack):
        return []
    size, weight = float(run.get("font-size", 0)), run.get("font-weight")
    bold = isinstance(weight, (int, float)) and weight >= BOLD
    level = "large-text" if size >= LARGE or (size >= LARGE_BOLD and bold) else "text"
    what = f"a text of {size:g} px"
    if sign:
        level, what = MARKS, "the sign of a run"
    minimum = tokens.LEVELS[level]
    found = []
    for key in keys:
        shown = _drawn_fills(stack, colours, key)
        ground = _ground([colours[fill][key] for fill in shown])
        ink = colours[role][key] if role is not None else BLACK
        if ground is None or ink is None:
            continue
        ratio = tokens.contrast_ratio(ink, ground)
        if ratio < minimum:
            found.append(
                Finding(
                    CONTRAST_DRAWN,
                    FAILS,
                    f"`{role or 'black'}` on `{shown[-1]}` has the contrast {ratio:.2f} in "
                    f"the combination `{key}`, below the {minimum} {what} needs (`{level}`)",
                    file=pl.PIECE_FILE,
                    where=str(text["id"]),
                    fix="change the colour roles of the text or of what lies under it, in "
                    "the component, its content's `override`, or the brand",
                    extra={"combinations": (key,)},
                )
            )
    return found


def _sign_contrast(
    path: Mapping[str, Any],
    x: float,
    y: float,
    painted: Sequence[tuple[Mapping[str, Any], float, float]],
    colours: Mapping[str, Mapping[str, Any]],
    keys: Sequence[str],
) -> list[Finding]:
    """A sign part's path measured against the fills under its middle, in each combination
    `keys` names, at WCAG's level for other marks: it holds where its fill or its stroke
    reaches that level (DEC-036 point 8). One that paints neither shows nothing, which
    fails as well. One over a picture is not measured, nor one with nothing under it. The
    paths drawn before it are among those fills, and it among those of what follows."""
    width, height = float(path.get("width", 0)), float(path.get("height", 0))
    middle = (x + float(path.get("x", 0)) + width / 2, y + float(path.get("y", 0)) + height / 2)
    stack = _under(middle, painted)
    if not stack or any(fill not in colours for fill in stack):
        return []  # over a picture, over nothing, or over a colour the brand lacks
    paints = [path.get("fill")]
    if float(path.get("stroke-width", 1)) > 0:
        paints.append(path.get("stroke"))
    inks = [str(role) for role in paints if role is not None]
    fix = (
        "change the colour roles of the sign or of what lies under it, in the component, its "
        "content's `override`, or the brand"
    )
    where = str(path["id"])
    if not inks:
        message = "the sign paints neither a fill nor a stroke, so it shows nothing"
        return [Finding(CONTRAST_DRAWN, FAILS, message, file=pl.PIECE_FILE, where=where, fix=fix)]
    if any(role not in colours for role in inks):
        return []  # a colour role the brand lacks is a finding of its own
    minimum, found = tokens.LEVELS[MARKS], []
    for key in keys:
        shown = _drawn_fills(stack, colours, key)
        ground = _ground([colours[fill][key] for fill in shown])
        inked = [role for role in inks if colours[role][key] is not None]
        if ground is None or not inked:
            continue
        ratios = [tokens.contrast_ratio(colours[role][key], ground) for role in inked]
        if max(ratios) < minimum:
            measured = " and ".join(
                f"`{role}` ({ratio:.2f})" for role, ratio in zip(inked, ratios, strict=True)
            )
            message = (
                f"the sign paints {measured} on `{shown[-1]}` in the combination `{key}`, and "
                f"none reaches the {minimum} a sign needs (`{MARKS}`)"
            )
            found.append(
                Finding(
                    CONTRAST_DRAWN,
                    FAILS,
                    message,
                    file=pl.PIECE_FILE,
                    where=where,
                    fix=fix,
                    extra={"combinations": (key,)},
                )
            )
    return found


def _under(
    point: tuple[float, float], painted: Sequence[tuple[Mapping[str, Any], float, float]]
) -> list[str] | None:
    """The fills under a point, bottom first, down to the first opaque one; None when a
    picture lies over it. Translucent fills are judged in `_ground`."""
    stack: list[str] = []
    for element, x, y in reversed(painted):
        if not _holds(element, x, y, point):
            continue
        if element.get("type") == "image":
            return stack or None
        fill = element.get("fill")
        if fill is None:
            continue
        stack.insert(0, str(fill))
        if len(stack) > 8:
            break
    return stack


def _drawn_fills(
    stack: Sequence[str], colours: Mapping[str, Mapping[str, Any]], key: str
) -> list[str]:
    """The fills of `stack` that draw in the combination `key`, bottom first: one with no
    colour there draws nothing, so what lies under it shows."""
    return [fill for fill in stack if colours[fill][key] is not None]


def _ground(stack: Sequence[Mapping[str, Any]]) -> Mapping[str, Any] | None:
    """The colour a stack of fills shows, bottom first; None when nothing opaque lies under
    a translucent one."""
    ground: Mapping[str, Any] | None = None
    for fill in stack:
        alpha = float(fill.get("alpha", 1))
        if alpha >= 1:
            ground = fill
        elif ground is not None:
            ground = {
                "colorSpace": "srgb",
                "components": [
                    f * alpha + g * (1 - alpha)
                    for f, g in zip(fill["components"], ground["components"], strict=True)
                ],
                "alpha": 1,
            }
    return ground


def _holds(element: Mapping[str, Any], x: float, y: float, point: tuple[float, float]) -> bool:
    """Whether `element`, drawn in a parent whose origin lies at `x y`, covers `point`: a
    box or an image by its frame, an ellipse by the ellipse its frame bounds, and a path by
    its outline and the rule that fills it, whose numbers lie in its parent's frame."""
    left, top = x + float(element.get("x", 0)), y + float(element.get("y", 0))
    width, height = float(element.get("width", 0)), float(element.get("height", 0))
    px, py = point
    if element.get("type") == "path":
        rule = str(element.get("fill-rule") or "nonzero")
        return outlines.fills(str(element["d"]), rule, (px - x, py - y))
    if element.get("type") == "ellipse":
        if width <= 0 or height <= 0:
            return False
        dx = (px - left - width / 2) / (width / 2)
        dy = (py - top - height / 2) / (height / 2)
        return dx * dx + dy * dy <= 1
    return left <= px <= left + width and top <= py <= top + height
