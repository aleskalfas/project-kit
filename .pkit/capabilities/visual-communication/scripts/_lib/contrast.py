"""The check of contrast as drawn: each text and each sign a page draws, against the fills under
it, in each combination its scene serves (visual-communication DEC-004 point 8, DEC-012 point
3, DEC-036 points 3 and 8, DEC-095 point 6).

- **Over flat opaque fills alone** a span of a line, or a sign, is measured at its middle.
- **Over a gradient or a see-through fill** it is measured on its letters' outlines, or the
  sign's own, at points placed once, and the worst point in each combination decides. What
  lies at each point is `ground_under`'s to say.
- **It never passes one over in silence.** Where nothing opaque lies under a see-through fill,
  or a letter has no outline to read, it states as a fact that it could not measure.

It states its reach (`CONTRAST`), beside its id, in the words of its entry in the list of
checks (DEC-063 point 1). It reads one scene, the values of its colours, and the faces' fonts,
and no other file.
"""

from __future__ import annotations

import functools
import itertools
import math
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from _lib import pipeline as pl
from _lib import tokens
from _lib.findings import FACT, FAILS, Finding
from _lib.gradients import Colour
from _lib.ground_under import (
    CLEAR,
    Area,
    Fill,
    Inked,
    Paints,
    Point,
    Points,
    bounds,
    counts,
    flat_under,
    holding,
    meeting,
    points_on,
    shown,
)
from _lib.letter_shapes import A_SIGN, letters, sign_shape
from _lib.scene import line_left
from _lib.scene_checks import Reach, SceneCheck
from _lib.scene_walk import pages, walk
from _lib.text import MEASURED, Faces
from _lib.wcag import contrast_ratio

#: WCAG's large text: at least 24 px, or 18.66 px and bold (DEC-004 point 8).
LARGE = 24.0
LARGE_BOLD = 18.66
BOLD = 700

#: The finding on a text or a sign below the contrast it must reach as drawn, and the level
#: a sign must reach, WCAG's for other marks (DEC-004 point 8, DEC-036 point 8).
CONTRAST_DRAWN = "contrast-drawn"

#: The fact the check states at a text or a sign it could not measure, or not whole (DEC-095
#: point 6, DEC-063 point 2).
CONTRAST_UNMEASURED = "contrast-unmeasured"

#: The level a sign must reach.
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
    labels=(CONTRAST_DRAWN, CONTRAST_UNMEASURED),
    reach=Reach(
        measures=(
            "each run of a text a page draws, in the run's own paint, black where it has "
            "none, at WCAG's level for the run's size and weight, against the fills under each "
            "span of the run, in each combination its scene serves "
            "(DEC-004 point 8, DEC-012 point 3)",
            "each sign a page draws, against the fills under it, at WCAG's level for "
            "other marks: a sign part, which holds where its fill or its stroke reaches that "
            "level, and fails where it paints neither; and a run's sign, in the run's paint "
            "(DEC-036 point 8)",
            "over flat opaque fills alone, the point at the span's or the sign's middle; and "
            "where a gradient or a see-through fill lies under it, the span's letters or the "
            "sign on their outlines, the worst point deciding: points no further apart than "
            "half the run's size, with one wherever a gradient's stop falls between two, and "
            "one inside each fill that meets the outlines (DEC-095 point 6)",
            "as the fills under a point, each box, ellipse or path with a fill drawn before the "
            "text or the sign that holds the point, a path holding it where its outline fills "
            "it by its fill rule, a translucent one laid over the one under it, and a run's "
            "ground over them (DEC-004 point 8, DEC-036 point 3)",
        ),
        leaves_out=(
            "a span or a sign over a picture, where no box, ellipse or path with a fill is "
            "drawn over the picture under its middle, and whose run draws no ground, which a "
            "reviewer judges (DEC-004 point 8)",
            "a title a 3D scene's picture draws, whose letters the page paints only where that "
            "picture is not shown, which a reviewer judges on the page drawn (DEC-099 point 3)",
            "a span or a sign over nothing, under whose middle no box, ellipse or path with a "
            "fill is drawn, and whose run draws no ground (DEC-063 point 1)",
            "a span or a sign painted with a colour role the brand lacks, or over a fill "
            "painted with one, which `unknown-colour` reports (DEC-063 point 1)",
            "a combination in which a run's paint, or every paint of a sign, has no colour, "
            "so it draws nothing there (DEC-063 point 1)",
            "over flat opaque fills alone, the fills under a span or a sign elsewhere than under "
            "its middle (DEC-063 point 1)",
            "a gradient or a see-through fill thinner than an eighth of the run's size, or of "
            "the sign's square, such as a rule under a title, and every fill as thin beside one "
            "that counts, so thin fills side by side can make a ground it leaves out "
            "(DEC-095 point 6)",
            "the points of a span or a sign that lie on a picture, or on nothing, where a "
            "gradient or a see-through fill lies under the rest of it (DEC-095 point 6)",
            "a text with no line, and a path with no outline, neither of which draws "
            "anything (DEC-063 point 1)",
            "a box's shadow under a span or a sign, which is measured as if there were none, so a "
            "reviewer judges a text close under a card (DEC-098 point 6)",
            "what shows through glass under a span or a sign, which is measured on the glass's "
            "plain colour, so a reviewer judges a text on the glass itself (DEC-100 point 4)",
        ),
        states=(
            f"`{CONTRAST_UNMEASURED}`, at a text or a sign, in a combination in which nothing "
            "opaque lies under a see-through fill under it, or, over a gradient or a see-through "
            "fill, one of its letters has no outline to read: one a font profile measures from a "
            "table of widths or by an estimate, or one its face draws from a bitmap or an SVG of "
            "its own (DEC-095 point 6)",
        ),
        statements=(CONTRAST_UNMEASURED,),
    ),
)


def drawn_contrast(
    scene: Mapping[str, Any],
    colours: Mapping[str, Mapping[str, Any]],
    keys: Sequence[str],
    faces: Faces | None = None,
) -> list[Finding]:
    """Each run of each text of a scene, and each sign, measured against what lies under it, in
    each combination `keys` names (DEC-004 point 8, DEC-012 point 3, DEC-036 point 8). A run is
    measured at WCAG's level for its size and weight, in its own paint. A sign is measured at
    WCAG's level for other marks: a sign part's path holds where its fill or its stroke
    reaches it, and a run's sign in the run's paint.

    Where every fill under a span of a line, or under a sign, is flat and opaque, it is
    measured at its middle, against the last box, ellipse or path drawn before it that holds
    that point. Where a gradient or a see-through fill lies there, it is measured on its
    letters' outlines, each read from `faces`, or on the sign's own, and the worst point
    decides (DEC-095 point 6). What lies on a picture is not measured, nor what lies on
    nothing. A fill with no colour in a combination draws nothing there, so what lies under it
    shows; a paint of a run or a sign with none there draws nothing to measure there, and the
    renderer reports the loss."""
    paints = Paints(colours, keys)
    found = []
    for page in pages(scene):
        painted: list[Fill] = []
        for element, x, y in walk(page.get("children", [])):
            kind = element.get("type")
            if "drawn-by" in element:
                continue
            if kind == "text" and element.get("lines"):
                found.extend(_text_contrast(element, x, y, painted, paints, faces))
                continue
            if kind == "path" and element.get("d"):
                found.extend(_sign_contrast(element, x, y, painted, paints))
            elif kind not in ("box", "ellipse", "image"):
                continue
            fill = Fill.of(element, x, y)
            if fill is not None:  # it lies under what is drawn after it
                painted.append(fill)
    return found


# --- a mark, and what it lies on ----------------------------------------------------------------


@dataclass(frozen=True)
class _Mark:
    """A span's letters, or a sign, as the check measures them: the point at its middle; the box
    the engine lays it in, and the area its ink lies in, whatever its face draws; its size in
    px; the shapes it draws, read only where they are needed; and the grounds of its run,
    which lie over every other fill."""

    middle: Point
    box: Area
    area: Area
    size: float
    ink: Callable[[], _Ink]
    grounds: tuple[Fill, ...] = ()


@dataclass(frozen=True)
class _Ink:
    """The shapes a mark draws, and why it draws one with no outline to read, where it does."""

    shapes: list[Inked]
    otherwise: list[str]


@dataclass(frozen=True)
class _Lies:
    """What a mark lies on in one combination: each place it is measured at, a colour with the
    paint on top there and the shape that lies on it, None at the mark's middle; and why it
    could not be measured, or not whole, where it could not."""

    grounds: list[tuple[Colour, str, str | None]]
    unmeasured: list[str]


def _lies_on(mark: _Mark, painted: Sequence[Fill], paints: Paints) -> dict[str, _Lies]:
    """What `mark` lies on in each combination, `painted` the fills drawn before it. Empty in
    one where nothing can be told: over a picture, over nothing, or over a colour the brand
    lacks."""
    over_each = itertools.chain(mark.grounds, reversed(painted))
    soft_near = any(
        paints.soft(fill) and fill.meets(mark.area) for fill in (*mark.grounds, *painted)
    )
    if not soft_near:
        flat = holding(mark.middle, over_each, paints)
        return {key: _at_the_middle(mark, flat, paints, key) for key in paints.keys}
    under = meeting(mark.area, over_each, paints)
    soft = {key for key in paints.keys if _soft(mark.area, mark.size, under, paints, key)}
    ink = mark.ink() if soft else _Ink([], [])
    if soft:
        # Read by its ink's own bounds, or, with no outline to bound it, by its box.
        area = bounds(ink.shapes) if ink.shapes else mark.box
        soft = {key for key in soft if _soft(area, mark.size, under, paints, key)}
        inked = meeting(area, under, paints)
    else:
        inked = under
    found = {}
    points = None
    for key in paints.keys:
        if key not in soft:
            found[key] = _at_the_middle(mark, under, paints, key)
            continue
        if any(fill.paint is not None and not paints.knows(fill.paint) for fill in inked):
            continue  # a colour role the brand lacks is a finding of its own
        if points is None:
            points = points_on(ink.shapes, inked, paints, mark.size)
        found[key] = _on_the_outlines(ink, points, paints, key)
    return found


def _soft(area: Area, size: float, under: Sequence[Fill], paints: Paints, key: str) -> bool:
    """Whether a gradient or a see-through fill that counts under a mark of `size` px lies among
    the fills `under` its `area` in `key`, down to the first opaque one that covers it."""
    known = [fill for fill in under if fill.paint is None or paints.knows(fill.paint)]
    return any(
        counts(fill, size) and not paints.flat(fill, key)
        for fill in meeting(area, known, paints, [key])
    )


def _at_the_middle(mark: _Mark, under: Sequence[Fill], paints: Paints, key: str) -> _Lies:
    fill = flat_under(mark.middle, under, paints, key)
    if not isinstance(fill, Fill) or fill.paint is None:
        return _Lies([], [])
    colour = paints.colour(fill.paint, key)
    assert colour is not None  # a fill with no colour here does not show
    return _Lies([(colour, fill.paint, None)], [])


def _on_the_outlines(ink: _Ink, points: Points, paints: Paints, key: str) -> _Lies:
    grounds: list[tuple[Colour, str, str | None]] = []
    clear: dict[str, None] = {}
    for ground, place in zip(shown(points, paints, key), points.of, strict=True):
        if ground.why == CLEAR:
            clear[ground.paint] = None
        elif not ground.why:
            colour = {"components": ground.colour, "alpha": 1}
            grounds.append((colour, ground.paint, ink.shapes[place].shape.said))
    unmeasured = list(dict.fromkeys(ink.otherwise))
    unmeasured += [f"nothing opaque lies under the see-through fill `{paint}`" for paint in clear]
    return _Lies(grounds, unmeasured)


# --- a text -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Look:
    """A run of a text as contrast reads it: its paint, None for black, its size and weight, and
    whether it is the run's sign that is measured."""

    paint: str | None
    size: float
    weight: Any
    sign: bool

    @property
    def level(self) -> str:
        if self.sign:
            return MARKS
        bold = isinstance(self.weight, (int, float)) and self.weight >= BOLD
        return "large-text" if self.size >= LARGE or (self.size >= LARGE_BOLD and bold) else "text"

    @property
    def said(self) -> str:
        return "the sign of a run" if self.sign else f"a text of {self.size:g} px"


@dataclass(frozen=True)
class _Ratio:
    """The least contrast of a look on one paint, or on several where it is measured on outlines:
    the paint on top there, and the shape that lies there, None where it is measured at the
    middle."""

    ratio: float
    under: str
    shape: str | None


def _text_contrast(
    text: Mapping[str, Any],
    x: float,
    y: float,
    painted: Sequence[Fill],
    paints: Paints,
    faces: Faces | None,
) -> list[Finding]:
    # Each look of a run on each paint it is measured at its middle on, and on its outlines,
    # in the order first met, with its least contrast in each combination.
    measured: dict[tuple[_Look, str | None], dict[str, _Ratio]] = {}
    unmeasured: dict[str, dict[str, None]] = {}
    for run, mark, of_sign in _marks_of(text, x, y, faces):
        paint = run.get("fill")
        if paint is not None and not paints.knows(paint):
            continue  # a colour role the brand lacks is a finding of its own
        look = _Look(paint, float(run.get("font-size", 0)), run.get("font-weight"), of_sign)
        for key, lies in _lies_on(mark, painted, paints).items():
            ink = BLACK if paint is None else paints.colour(paint, key)
            if ink is None:
                continue
            for why in lies.unmeasured:
                unmeasured.setdefault(key, {})[why] = None
            for ground, under, shape in lies.grounds:
                ratio = contrast_ratio(ink, ground)
                held = measured.setdefault((look, under if shape is None else None), {})
                if key not in held or ratio < held[key].ratio:
                    held[key] = _Ratio(ratio, under, shape)
    found = []
    for (look, under), by_key in measured.items():
        minimum = tokens.LEVELS[look.level]
        # A sign on the one fill its run's text lies on is measured with it, at a level as strict.
        text_of = {} if under is None else measured.get((replace(look, sign=False), under), {})
        for key, least in by_key.items():
            if least.ratio < minimum and not (look.sign and key in text_of):
                found.append(_too_faint(str(text["id"]), look, least, key, minimum))
    found.extend(
        _unmeasured(str(text["id"]), "the text", key, list(whys))
        for key, whys in unmeasured.items()
    )
    return found


def _too_faint(where: str, look: _Look, least: _Ratio, key: str, minimum: float) -> Finding:
    place = "" if least.shape is None else f" at its weakest point, under {_named(least.shape)},"
    return Finding(
        CONTRAST_DRAWN,
        FAILS,
        f"`{look.paint or 'black'}` on `{least.under}` has the contrast {least.ratio:.2f}{place} "
        f"in the combination `{key}`, below the {minimum} {look.said} needs (`{look.level}`)",
        file=pl.PIECE_FILE,
        where=where,
        fix="change the colour roles of the text or of what lies under it, in "
        "the component, its content's `override`, or the brand",
        extra={"combinations": (key,)},
    )


def _named(shape: str) -> str:
    """A letter, or a sign, in a message."""
    return shape if shape == A_SIGN else f"`{shape}`"


def _unmeasured(where: str, what: str, key: str, whys: Sequence[str]) -> Finding:
    """The fact that the check could not measure a text or a sign, or not all of it, in one
    combination, and why (DEC-095 point 6, DEC-063 point 2)."""
    return Finding(
        CONTRAST_UNMEASURED,
        FACT,
        f"the check of contrast as drawn could not measure {what}, or not all of it, in the "
        f"combination `{key}`: {'; '.join(whys)}",
        file=pl.PIECE_FILE,
        where=where,
        extra={"combinations": (key,)},
    )


def _marks_of(
    text: Mapping[str, Any], x: float, y: float, faces: Faces | None
) -> Iterator[tuple[Mapping[str, Any], _Mark, bool]]:
    """Each span of a text's lines and each run's sign, as marks where they stand on the page,
    each with its run, and whether it is the sign."""
    left = x + float(text["x"])
    step = float(text["line-height"])
    paragraphs = text.get("paragraphs") or [[{}]]
    for index, line in enumerate(text["lines"]):
        runs = paragraphs[line.get("paragraph", 0)] or [{}]
        # Where the text stands the line in its width is the scene's to say (`line_left`).
        at = left + line_left(text, line)
        top = y + float(text["y"]) + index * step
        baseline = top + float(line.get("baseline", step))
        # A line with no span is measured at its start, in its paragraph's first run.
        for span in line.get("spans") or [{"run": 0, "width": 0}]:
            run = runs[int(span.get("run", 0))]
            size, width = float(run.get("font-size", 0)), float(span.get("width", 0))
            # A run's ground and sign take room beside its text, and the ground is the fill
            # each is measured against (DEC-036 point 3).
            ground, sign = span.get("ground") or {}, span.get("sign")
            grounds = _ground_of(run, ground, top)
            at += float(ground.get("start", 0))
            if sign is not None:
                side = float(sign["size"])
                lies = top + float(sign["top"])
                yield (
                    run,
                    _Mark(
                        (at + side / 2, lies + side / 2),
                        (at, lies, at + side, lies + side),
                        (at, lies, at + side, lies + side),
                        side,
                        functools.partial(_ink_of_sign, sign, at, baseline, top, side),
                        grounds,
                    ),
                    True,
                )
                at += side + float(sign["gap"])
            yield (
                run,
                _Mark(
                    (at + width / 2, top + step / 2),
                    (at, top, at + width, top + step),
                    (at - size, top - size, at + width + size, top + step + size),
                    size,
                    functools.partial(_ink_of_letters, span, run, faces, at, baseline, size),
                    grounds,
                ),
                False,
            )
            at += width + float(ground.get("end", 0))


def _ground_of(run: Mapping[str, Any], ground: Mapping[str, Any], top: float) -> tuple[Fill, ...]:
    """The ground a run draws behind a span on a line whose top lies at `top`, if any."""
    paint = run.get("ground")
    if not ground or paint is None:
        return ()
    if "height" not in ground:
        return (Fill.behind_a_run(str(paint), -math.inf, math.inf),)
    start = top + float(ground.get("top", 0))
    return (Fill.behind_a_run(str(paint), start, start + float(ground["height"])),)


def _ink_of_letters(
    span: Mapping[str, Any],
    run: Mapping[str, Any],
    faces: Faces | None,
    at: float,
    baseline: float,
    size: float,
) -> _Ink:
    """The letters of a span that starts `at` px across the page, on the line's baseline. One
    measured from no font file has no outline to read."""
    said = str(span.get("text", ""))
    otherwise: list[str] = []
    if not said.strip() or size <= 0:
        return _Ink([], [])
    if faces is None or run.get("measured", MEASURED) != MEASURED:
        return _Ink([], [f"the letters of `{run.get('style')}` are measured from no font file"])
    shapes = [Inked(shape, baseline) for shape in letters(said, run, faces, at, size, otherwise)]
    return _Ink(shapes, otherwise)


def _ink_of_sign(
    sign: Mapping[str, Any], at: float, baseline: float, top: float, side: float
) -> _Ink:
    shape = sign_shape(sign, at, baseline - top, side) if side > 0 else None
    return _Ink([] if shape is None else [Inked(shape, baseline)], [])


# --- a sign part --------------------------------------------------------------------------------


def _sign_contrast(
    path: Mapping[str, Any], x: float, y: float, painted: Sequence[Fill], paints: Paints
) -> list[Finding]:
    """A sign part's path measured against what lies under it, in each combination, at WCAG's
    level for other marks: it holds where its fill or its stroke reaches that level, at its
    middle or, on its outline, at each point (DEC-036 point 8). One that paints neither shows
    nothing, which fails as well. One over a picture is not measured, nor one with nothing
    under it. The paths drawn before it are among those fills, and it among those of what
    follows."""
    width, height = float(path.get("width", 0)), float(path.get("height", 0))
    left, top = x + float(path.get("x", 0)), y + float(path.get("y", 0))
    side = min(width, height)
    whole = {"d": path["d"], "size": side, "top": 0}
    mark = _Mark(
        (left + width / 2, top + height / 2),
        (left, top, left + width, top + height),
        (left, top, left + width, top + height),
        side,
        functools.partial(_ink_of_sign, whole, x, y, y, side),
    )
    lies = _lies_on(mark, painted, paints)
    if not any(each.grounds or each.unmeasured for each in lies.values()):
        return []  # over a picture, over nothing, or over a colour the brand lacks
    inks = [path.get("fill")]
    if float(path.get("stroke-width", 1)) > 0:
        inks.append(path.get("stroke"))
    named = [str(role) for role in inks if role is not None]
    fix = (
        "change the colour roles of the sign or of what lies under it, in the component, its "
        "content's `override`, or the brand"
    )
    where = str(path["id"])
    if not named:
        message = "the sign paints neither a fill nor a stroke, so it shows nothing"
        return [Finding(CONTRAST_DRAWN, FAILS, message, file=pl.PIECE_FILE, where=where, fix=fix)]
    if any(not paints.knows(role) for role in named):
        return []  # a colour role the brand lacks is a finding of its own
    minimum, found = tokens.LEVELS[MARKS], []
    for key, each in lies.items():
        shown_in = [(role, paints.colour(role, key)) for role in named]
        drawn = [(role, colour) for role, colour in shown_in if colour is not None]
        if not drawn:
            continue
        if each.unmeasured:
            found.append(_unmeasured(where, "the sign", key, each.unmeasured))
        worst: tuple[float, list[float], str, bool] | None = None
        for ground, under, shape in each.grounds:
            ratios = [contrast_ratio(colour, ground) for _, colour in drawn]
            if worst is None or max(ratios) < worst[0]:
                worst = (max(ratios), ratios, under, shape is not None)
        if worst is None or worst[0] >= minimum:
            continue
        measured = " and ".join(
            f"`{role}` ({ratio:.2f})" for (role, _), ratio in zip(drawn, worst[1], strict=True)
        )
        place = " at its weakest point" if worst[3] else ""
        found.append(
            Finding(
                CONTRAST_DRAWN,
                FAILS,
                f"the sign paints {measured} on `{worst[2]}`{place} in the combination `{key}`, "
                f"and none reaches the {minimum} a sign needs (`{MARKS}`)",
                file=pl.PIECE_FILE,
                where=where,
                fix=fix,
                extra={"combinations": (key,)},
            )
        )
    return found
