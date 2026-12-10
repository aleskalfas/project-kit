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
"""visual-communication capability — stage-font: stage an openly licensed font into a brand
of the project's own, not yet released, for the person to commit (DEC-088 points 1 to 4).

It takes the font from one of two sources, and from no other:

- **The Google Fonts repository,** `--google <licence folder>/<family>`, such as `ofl/inter`,
  at its default branch's head, read through GitHub's API alone, with each face to stage
  named by its file, `--face <file>` (`_lib/google_fonts.py`). The folder the repository files
  the family in, the `license:` field of its metadata file and what each face says of itself
  in its name table must name one licence: the SIL Open Font License 1.1, the Apache License
  2.0 or the Ubuntu Font Licence 1.0 (`_lib/font_licences.py`). Its licence file comes with
  it, and an Apache family's `NOTICE` too, where one lies there.
- **A font the project already commits,** `--copy <font file> --licence <licence file>`: a
  font file and its licence file in one folder of a library's version that HEAD holds as they
  lie, a copy of a library the capability ships or a released version, in the location, or a
  library in the capability's own folder. The font says of itself that it is under one of the
  same licences (`_lib/font_sources.py`).

Each face is static: a variable font is refused. The files are written unchanged, each under
its source's name, into `fonts/<family>/` in the newest version of the brand, which must be
the project's own, not released, and one no final piece's lock names and no kept export was
made under (`_lib/staging.py`). The family's folder is named after the family's folder in the
repository, or, for a copy, after the font file's name without its extension. A file already
there with the same bytes is left; one of other bytes refuses the run. It commits nothing. For
each file it prints a block, its path, its sha256, its licence and the address it came from,
which the designer hands the person: only the person's word commits a staged font, and the
release refuses a version that holds a font not committed.

Usage:
  pkit visual stage-font <brand> --google <licence folder>/<family> --face <file>...
  pkit visual stage-font <brand> --copy <font file> --licence <licence file>

Exit codes:
  0  staged, or every file was staged already
  1  refused: nothing is written. Or GitHub's API gave no answer, or a write failed: it names
     the file, and every file is as it was before the run, or each it could not put back is
     named
  2  a usage error
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import files, font_sources, google_fonts, libraries, location, staging
from _lib.root import CONFIG, project_root


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit visual stage-font",
        description=(
            "Stage an openly licensed font into a brand of the project's own, not yet released, "
            "for the person to commit."
        ),
    )
    parser.add_argument(
        "brand", metavar="<brand>", help="the brand, by its name or its place, such as `acme/brand`"
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--google",
        metavar="<licence folder>/<family>",
        help="a family of the Google Fonts repository by its folder, such as `ofl/inter`",
    )
    source.add_argument(
        "--copy", metavar="<font file>", help="a font file the project commits in a library"
    )
    parser.add_argument(
        "--face",
        action="append",
        default=[],
        metavar="<file>",
        help="a static face of the Google Fonts family to stage, by its file; repeat for each",
    )
    parser.add_argument(
        "--licence", metavar="<licence file>", help="the licence file beside `--copy`'s font"
    )
    args = parser.parse_args()
    if args.copy is not None and (args.licence is None or args.face):
        parser.error("`--copy` takes its licence file with `--licence`, and no `--face`")
    if args.google is not None and args.licence is not None:
        parser.error("`--licence` goes with `--copy`: a Google Fonts family brings its own")
    try:
        return _stage(project_root(), args)
    except (
        staging.StageRefused,
        font_sources.SourceRefused,
        google_fonts.Unreachable,
        location.LocationRefused,
        location.GitFailed,
        files.WriteFailed,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _stage(root: Path, args: argparse.Namespace) -> int:
    where = location.for_reading(root)
    if where is None:
        raise staging.StageRefused(
            f"the project has no visual work: {CONFIG} records no location, and "
            f"`{location.DEFAULT}/` holds none"
        )
    held = libraries.Held(root, where.path)
    into = staging.target(root, held, args.brand)
    if args.google is not None:
        family = font_sources.from_google(args.google, args.face)
    else:
        family = font_sources.from_copy(root, held, args.copy, args.licence)
    planned = staging.plan(root, into, family)
    change = files.Change(root)
    staging.write(root, planned, change)
    change.commit()
    for line in staging.provenance(planned):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
