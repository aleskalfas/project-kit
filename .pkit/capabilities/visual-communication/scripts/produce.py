#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
#   "uharfbuzz==0.57.0",
#   "fonttools==4.68.0",
#   "uniseg==0.10.1",
# ]
# ///
"""visual-communication capability — produce: make the pictures a program makes for a piece, and
keep them (DEC-006 points 1 to 5, DEC-097 points 4 and 8).

Two kinds of output are made so. The piece's `piece.yaml` declares one under
`produced.<output>`: the producer, the role each of its inputs reads, and the pixel size of
each variant. And a component declares the picture of each drawing it shows, an SVG file whose
colours a brand may change: the output is named by library, component and part, as
`games.cover.scene`, its colours are the component's tokens, and its size follows from the
widest frame the piece shows the drawing in.

- **With the piece alone,** the command makes every picture the piece lacks or holds stale. It
  reads what the piece shows from its findings record, or computes its scenes where that is out
  of date. One it cannot make stops no other: it makes the rest, then names each it could
  not make. Render the piece again to see them.
- **With an output too,** it makes that one, whether or not it is stale.
- **With `--drawing <file>`,** it shows a drawing alone, large and small, on a light ground and
  on a dark one, in the clone's local folder, and says what in the file breaks a rule. It needs
  no piece.

The command resolves what the output reads in every combination the piece names, under the
piece's lock, makes one variant for each distinct set of values, hands them to the producer, and
runs it. It keeps the picture only when no input changed during the run and every variant is of
the size asked, exposing the same points at the same places: then it writes
`produced/<output>/<key>.png`, or `.jpg` where the producer gives a JPEG, for each variant and
`produced/<output>/record.yaml`, and removes a variant file left from before. The hand-over and
the producer's own output lie under the capability's local folder, never committed.

What the producer lost is kept in the record, in the seam's one form of loss (DEC-005
point 9). The command prints each loss the piece does not accept under `accept-losses`,
as a render prints a renderer's. A producer that reaches a service, or calls an outside
program this machine lacks, is refused before it runs. Chrome draws the drawings: the one the
configuration names under `browser`, or the first found. Where it cannot start, as inside some
sandboxes, the command stops and says how to go on (DEC-024 points 6 and 8).

A final piece is refused (DEC-017 point 3). A draft with no lock yet is refused: run
`pkit visual render <piece>` first. So is a published piece with no lock: set it back to
a draft for its first render. The command writes in the location, so where none is
recorded it records the location at its first write (DEC-002 point 1); `--location
<path>` names it. For each output it writes the variants, then the record, then removes the
variant files left from before, as one change: a write that fails leaves the variants, their
record and the configuration as they were before that output. Running it again goes on with the
outputs not yet made.

Usage:
  pkit visual produce <piece> [<output>] [--location <path>]
  pkit visual produce --drawing <file>

Exit codes:
  0  produced: the variants and their record written, or nothing to make; or the drawing
     shown, with no rule broken
  1  refused: nothing written in the location for each output it names, nor for a drawing it
     cannot read, and with the piece alone every other picture made. Or a write failed: it names
     the file, and every file is as it was before that output, or each it could not put back is
     named. Or a sandbox stopped the browser. Or the drawing breaks a rule, which it names
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import (
    browser_choice,
    checks,
    chromium,
    component_drawings,
    drawing_files,
    drawing_outputs,
    drawing_sheet,
    framing,
    libraries,
    tokens,
)
from _lib import location as loc
from _lib import pipeline as pl
from _lib.files import WriteFailed
from _lib.findings import loss_said
from _lib.plugins import drawing_declaration
from _lib.root import project_root
from _lib.shown_drawings import Needed


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit visual produce",
        description="Make the pictures a producer makes for a piece, or show a drawing alone.",
        epilog="Such as: pkit visual produce spring-cover",
    )
    parser.add_argument("piece", nargs="?", help="the piece, by the name of its folder")
    parser.add_argument(
        "output",
        nargs="?",
        help="one output, as `piece.yaml` or the component that shows a drawing names it; "
        "without it, every picture the piece lacks or holds stale",
    )
    parser.add_argument(
        "--drawing",
        metavar="FILE",
        help="show this SVG drawing alone, large and small, on light and on dark",
    )
    parser.add_argument(
        "--location",
        help="the location to record, where the configuration records none yet",
    )
    args = parser.parse_args()
    if (args.piece is None) == (args.drawing is None):
        parser.error("name a piece, or a drawing's file with `--drawing`, and not both")
    root = project_root()
    try:
        if args.drawing is not None:
            return _show(root, Path(args.drawing))
        where = loc.for_writing(root, args.location)
        for line in libraries.unplaced_said(libraries.Held(root, where.path)):
            print(line)
        return _Run(root, where, args.piece).make(args.output)
    except chromium.Stopped as stop:
        _print_stop(stop)
        return 1
    except (
        framing.Refused,
        pl.Refused,
        loc.LocationRefused,
        loc.GitFailed,
        WriteFailed,
        drawing_sheet.Refused,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        stop = _stop_of(exc)
        if stop is not None:
            _print_stop(stop)
        return 1


class _Run:
    """The making of a piece's pictures, one output after another."""

    def __init__(self, root: Path, where: loc.ForWriting, piece: str) -> None:
        self.root = root
        self.where = where
        self.piece = piece

    def make(self, output: str | None) -> int:
        """Makes `output`, or with none every picture the piece lacks or holds stale."""
        if output is not None and not component_drawings.is_output(output):
            self._made(framing.produce(self.root, self.where, self.piece, output))
            return 0
        framing.refuse_final(self.root, self.where.path, self.piece)
        project = self._project()
        shown = self._shown(project)
        unread = list(project.env.drawings_refused.values())
        if output is None:
            return self._make_wanting(project, shown, unread)
        if output not in shown:
            said = ", ".join(f"`{each}`" for each in shown) or "none"
            raise framing.Refused(
                f"the piece `{self.piece}` shows no drawing whose picture is `{output}`; those "
                f"it shows: {'; '.join([said, *unread])}"
            )
        self._made(self._drawn(shown[output]))
        self._say_render(1)
        return 0

    def _make_wanting(
        self, project: pl.Project, shown: Mapping[str, Needed], unread: Sequence[str]
    ) -> int:
        """Makes every picture the piece lacks or holds stale. One that cannot be made stops no
        other, and is named at the end, as is each drawing that cannot be read, whose reasons
        `unread` gives."""
        found = [
            *framing.findings(self.root, self.where.path, self.piece),
            *drawing_outputs.findings(project, shown),
        ]
        wanting = drawing_outputs.to_make(found)
        failed = [*unread, *drawing_outputs.unmakeable(project, shown).values()]
        stop = None
        made = 0
        for each in wanting:
            try:
                if each in shown:
                    self._made(self._drawn(shown[each]))
                else:
                    self._made(framing.produce(self.root, self.where, self.piece, each))
                made += 1
            except framing.Refused as exc:
                stopped = _stop_of(exc)
                if stopped is not None and (stopped.sandbox or stopped.as_root):
                    raise  # it stops every drawing alike
                stop = stop or stopped
                failed.append(f"the picture `{each}` was not made: {exc}")
        if made:
            self._say_render(made)
        elif not failed:
            print(f"nothing to make: no picture of `{self.piece}` is missing or stale")
        for why in failed:
            print(f"error: {why}", file=sys.stderr)
        if stop is not None:
            _print_stop(stop)
        return 1 if failed else 0

    def _say_render(self, made: int) -> None:
        print(f"render `{self.piece}` again to see {'it' if made == 1 else 'them'}")

    def _project(self) -> pl.Project:
        """The piece under the lock its file holds, read from the files as they are now."""
        held = libraries.Held(self.root, self.where.path)
        piece = pl.read_piece(self.root, self.where.path, self.piece, held=held)
        lock = framing.lock_held(piece.data, piece.folder, self.piece)
        try:
            return pl.Project(piece, lock, held)
        except tokens.TokenError as exc:
            raise framing.Refused(f"the brand of `{self.piece}` cannot be read: {exc}") from exc

    def _shown(self, project: pl.Project) -> dict[str, Needed]:
        """Each drawing the piece shows, from its findings record while that holds, else from its
        scenes computed now. A record names no drawing that cannot be read, so where a finding of
        it may be on one, the scenes are computed, and the project's `Env` then keeps each
        (`drawings_refused`)."""
        kept = checks.read_findings_record(self.root, project.held, project.piece)
        if kept is None or any(each.code in drawing_files.UNREAD for each in kept.findings):
            kept = checks.computed_record(project)
        return kept.drawings

    def _drawn(self, needed: Needed) -> framing.Produced:
        def planned() -> framing.Plan:
            return drawing_outputs.plan(self._project(), needed)

        browser = chromium.find(browser_choice.browser_named(self.root))
        [program] = drawing_declaration.DECLARATION["programs"]
        return framing.produce(
            self.root, self.where, self.piece, needed.output, planned, {program: browser}
        )

    def _made(self, done: framing.Produced) -> None:
        """Says what was made of one output."""
        if done.location is not None:
            print(done.location)
        plan = done.plan
        variants, combinations = len(plan.variants), len(plan.combinations)
        print(
            f"produced `{plan.output}` of `{plan.piece}` with {plan.plugin['name']} "
            f"{plan.plugin['version']}: {variants} variant{'s' if variants != 1 else ''} for "
            f"{combinations} combination{'s' if combinations != 1 else ''}"
        )
        for key, served in plan.variants.items():
            print(f"  {done.files[key]} serves {', '.join(served)}")
        for name in done.removed:
            print(f"  removed {name}, which no variant names now")
        print(f"wrote {done.record.relative_to(self.root).as_posix()}")
        for loss in done.unaccepted:
            print(f"loss: {loss_said(loss, 'producer')}")


def _show(root: Path, file: Path) -> int:
    """Shows a drawing alone, and says what in its file breaks a rule (DEC-097 point 8)."""
    drawing, data = drawing_sheet.read(file)
    browser = chromium.find(browser_choice.browser_named(root))
    for path in drawing_sheet.show(root, browser, file.stem, drawing, data):
        print(f"drew {path.relative_to(root).as_posix()}")
    named = ", ".join(f"`{name}` {value}" for name, value in drawing.colours.items())
    print(f"colours: {named or 'none named'}")
    for problem in drawing.problems:
        print(f"error: {file.name} {problem.message} — {problem.fix}", file=sys.stderr)
    return 1 if drawing.problems else 0


def _stop_of(exc: BaseException) -> chromium.Stopped | None:
    """What stopped the browser, where that is why a producer's run was refused."""
    return exc.__cause__ if isinstance(exc.__cause__, chromium.Stopped) else None


def _print_stop(stop: chromium.Stopped) -> None:
    """What stopped the browser, and how to go on: a person runs the command, and an agent never
    takes it out of a sandbox itself (DEC-024 points 6 and 8)."""
    print(f"stopped: {stop}", file=sys.stderr)
    if stop.as_root:
        print(
            "stopped: the browser runs as root, where it refuses to start with its own sandbox "
            "on, and no command turns that sandbox off",
            file=sys.stderr,
        )
    elif stop.sandbox:
        print("stopped: a sandbox stopped the browser", file=sys.stderr)
    print(
        "go on: for a person: run the same command once on a machine with Chrome, outside any "
        "sandbox, such as in your own terminal. It runs the clone's scripts as they stand, with "
        "your rights",
        file=sys.stderr,
    )
    print(
        "for an agent: ask a person to run it, then read the pictures that run leaves. Never take "
        "this command out of the sandbox yourself",
        file=sys.stderr,
    )


if __name__ == "__main__":
    sys.exit(main())
