#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — pictures, `pkit product pictures <id>... [--frames | --layers]`:
write a picture of each sketch or kept view named, in each state, for whoever looks at it before
asking what still holds (DEC-008 point 8). With --frames, for whoever reads on a phone (DEC-011
point 1), it writes a picture of each frame of a storyboard by itself, once, as the page first shows
it, wide enough to stay sharp there, and one picture of any other sketch or view, whole. It names
each whose lettering is too small to read there unless zoomed. With --layers, for the person, it
writes the same pictures of a sketch with what each thing rests on, its evidence or its origin,
beside it, and the key (DEC-018 point 6); whoever judges the drawing itself leaves that out. It
opens the saved page of a sketch's latest version, and a kept view on a page of its own at the size
it was drawn, as the sketch check opens a page, in a browser the person already has (DEC-009). The
pictures go into `.agent-workspace/product-development/pictures/<id>/`, in place of those it wrote
before of the same drawing, and any words in them are data. It changes nothing of the product.
Refused for an id that names no sketch and no kept view, for a kept view with --layers, and where no
browser works here, with why.

Exit codes:
  0  a picture of each, in each state, or with --frames or --layers of each frame
  1  refused, or one of them could not be pictured whole
  2  usage
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterable, Iterator
from datetime import date
from pathlib import Path

from _lib.application import running
from _lib.application.sketch_layers import sketch_layered
from _lib.application.status import record_lines
from _lib.common import ids, layout, model, workspace
from _lib.common.phrasing import count
from _lib.common.writes import Refused
from _lib.pages.sketch_layers import sketch_layers_page
from _lib.records import acting, recording
from _lib.records.acting import Context
from _lib.sketches import drawing_decided, sketches
from _lib.sketches.checks import sketch_limits
from _lib.sketches.checks.sketch_faults import STOPS
from _lib.sketches.kept_views import kept_view_page
from _lib.sketches.opening import (
    sketch_framed,
    sketch_layer_pictures,
    sketch_opened_lines,
    sketch_opening,
    sketch_pictures,
)
from _lib.sketches.opening.sketch_framed import Framed
from _lib.sketches.opening.sketch_opening import Opened
from _lib.sketches.saving import sketch_page, sketch_saved

#: The folder of the agent workspace that holds the pictures, relative to the project root.
WORKSPACE = ".agent-workspace/product-development/pictures"


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product pictures",
        description="Write a picture of each sketch or kept view named, in each state, into "
        f"{WORKSPACE}/, in place of the earlier ones. It changes nothing of the product.",
        epilog="Example: pkit product pictures bike-repair--sk-001-booking-screen "
        "bike-repair--el-004-repair-van--vw-001-a-by-day",
    )
    made.add_argument(
        "ids",
        nargs="+",
        metavar="id",
        help="The id of a sketch, whose latest version is pictured, or of a kept view.",
    )
    how = made.add_mutually_exclusive_group()
    how.add_argument(
        "--frames",
        action="store_true",
        help="For a phone: each frame of a storyboard by itself, once, as the page first shows it, "
        "in place of every state. A sketch without frames, or a kept view, gives one picture, "
        "whole, to zoom into.",
    )
    how.add_argument(
        "--layers",
        action="store_true",
        help="To send to the person: as --frames, with a box at each thing that says what it does "
        "and what that rests on, the evidence or the origin, and the key. Of sketches only. To "
        "judge a drawing, leave it out.",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> int:
    seen = record_lines.seen(ctx.root)
    if seen is None:
        raise Refused("the location holds no sketch and no kept view")
    named = [recording.found(seen.held, each, drawing_decided.KINDS) for each in args.ids]
    if args.layers:
        _only_sketches(named)
    whole = True
    for hit in {str(each.record.data["id"]): each for each in named}.values():
        whole = _picture(ctx, seen.held, hit, args) and whole
    return acting.DONE if whole else acting.REFUSED


def _picture(
    ctx: Context, held: model.Holdings, hit: model.Found, args: argparse.Namespace
) -> bool:
    """Write the pictures of the drawing `hit`, in each of its states or as `args` asks; whether all
    of them are there. Raises Refused where no browser opened it."""
    drawing_id = str(hit.record.data["id"])
    folder = _folder(ctx.root, drawing_id)
    framed = None
    if args.layers:
        opened = _with_layers(ctx.root, held, hit)
    elif args.frames:
        framed = sketch_framed.framed(ctx.root, _page(ctx.root, hit))
        opened = framed.opened
    else:
        opened = sketch_opening.opened(ctx.root, _page(ctx.root, hit))
    if opened.by is None:
        raise Refused(f"no picture of `{drawing_id}` could be made: {opened.why_not}")
    sketch_pictures.write_into(folder, opened.pictures)
    for line in _said(drawing_id, folder.relative_to(ctx.root).as_posix(), opened, framed, args):
        ctx.say(line)
    stopped = [each.message for each in opened.faults if each.label == STOPS]
    for each in stopped:
        ctx.say(each)
    return len(opened.pictures) == opened.states > 0 and not stopped


def _only_sketches(named: Iterable[model.Found]) -> None:
    """Raises Refused where one of `named` is a kept view, which has no layers."""
    for hit in named:
        if hit.kind != ids.SKETCH_NAMESPACE:
            raise Refused(f"`{hit.record.data['id']}` is a kept view, and only a sketch has layers")


def _with_layers(root: Path, held: model.Holdings, hit: model.Found) -> Opened:
    """The sketch `hit` pictured with its layers."""
    layered = sketch_layered.of(root, held, hit.record)
    page = sketch_layers_page.of(layered.document, layered.framed)
    return sketch_layer_pictures.pictured(root, page, len(layered.document.frames))


def _folder(root: Path, drawing_id: str) -> Path:
    """The folder the pictures of the drawing `drawing_id` go into. Raises Refused where it is
    reached through a link, or is none."""
    folder = workspace.inside(root, WORKSPACE, root / WORKSPACE / drawing_id, "a picture")
    if folder.exists() and not folder.is_dir():
        raise Refused(f"`{WORKSPACE}/{drawing_id}` is no folder: remove it")
    return folder


def _page(root: Path, hit: model.Found) -> str:
    """The page that shows the drawing `hit`, as a save writes one. Raises Refused where its own
    cannot be read."""
    if hit.kind == ids.SKETCH_NAMESPACE:
        rel = sketch_saved.page_of(root, hit.record, sketches.latest(hit.record.data))
    else:
        rel = layout.view_page_path(hit.record.rel)
    try:
        text = sketch_saved.text(root, rel)
        if hit.kind == ids.SKETCH_NAMESPACE:
            sketch_saved.read(text)
            return text
        kept = kept_view_page.alone(kept_view_page.read(text))
    except (OSError, UnicodeDecodeError, sketch_page.Unfit) as exc:
        raise Refused(f"the page `{rel}` cannot be read as it was saved: {exc}") from exc
    return kept_view_page.on_a_sketch(kept, sketch_limits.read().drawing_width)


def _said(
    drawing_id: str, folder: str, opened: Opened, framed: Framed | None, args: argparse.Namespace
) -> Iterator[str]:
    many = count(len(opened.pictures), "picture", "pictures")
    yield f"{many} of `{drawing_id}` in `{folder}/`:"
    yield from (f"  {folder}/{each.name}" for each in opened.pictures)
    if framed is None and not args.layers:
        yield from sketch_opened_lines.lines(opened)
        return
    yield from sketch_opened_lines.framed(opened)
    if framed is None:
        return
    for name, high in framed.too_small.items():
        yield (
            f"On a phone the smallest lettering of `{name}` stands about {high:.0f} pixels high, "
            f"too small to read without zooming in."
        )


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
