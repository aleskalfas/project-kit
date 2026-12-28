#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""lean-business capability — hand-off: hand a variant to the work that builds it, as a
numbered version of its specification exported into a folder (lean-business DEC-007).

It works the specification out from the idea's files (`specification`), and writes it as
three files of one content, a readable `.md` file, a `.json` file for commands and a page
that prints, `.html`, each named `<idea>--<variant>--v<NNN>` (`handoff_files`), into
`handoff/<idea>--<variant>/` at the repository's root, or the folder `--to` names
(`handoff_folder`). The folder holds the latest version only: the files the command wrote
for another version of the variant are removed, and every other file is left as it is.
Each specification lists what changed since the version the folder held (`handoff_changes`).

**Its purpose** (`handoff_purpose`; DEC-008 point 3). `--for product` hands the variant over
to build the product, and `--for experiment <experiment>` for one experiment, drafted or
declared, that tests an assumption of the variant, as the status places it; one running, due
or decided is refused, naming its state. With neither, it hands over as before. The purpose
is content: the specification holds it and its fingerprint covers it, and the record holds
it. A product hand-off refuses while an open assumption says nothing of what the first build
needs (`first_build`), naming each, the riskiest first, and writes nothing; it checks this
before it works out whether the latest version is current. Any other hand-off goes through,
and lists those assumptions.

**The person's act.** Each version is recorded beside the variant's canvas, with who handed
it over, when, the folder and the specification's fingerprint (`handoff_records`), and
counts as the person's last act. So it takes the person's word: at a terminal it asks, and
off one it acts only on `--person-decided` (DEC-003 point 5). It moves no subject. Any
variant may be handed over at any point; a shelved or split one draws a warning, and one
whose canvas or assumptions cannot be read as the data their schemas describe is refused.

**Nothing new, nothing written.** Where the specification worked out now matches the latest
version and the folder holds its files as the command writes them, it writes nothing and
says the version is current. Where only the folder's files differ, edited by hand or
removed, it writes them again under the same version, carrying the list of what changed
over from the folder's `.json` file, and records nothing, so it asks nothing.

Usage:
  pkit lean hand-off <variant> [--for product | --for experiment <experiment>]
                     [--to <folder>] [--person-decided]

Exit codes:
  0  handed over, written again, or current already
  1  refused, or answered no: nothing was written
  2  usage
  3  nobody could be asked: the question is printed, and nothing was written
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Mapping
from datetime import date
from pathlib import Path
from typing import Any

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import (
    acting,
    briefing,
    canvases,
    checks,
    fingerprint,
    handoff_changes,
    handoff_files,
    handoff_folder,
    handoff_purpose,
    handoff_records,
    ids,
    layout,
    listing,
    positions,
    specification,
    writes,
)
from _lib.acting import Context
from _lib.handoff_changes import Changes
from _lib.handoff_files import Handed
from _lib.handoff_purpose import Purpose
from _lib.model import IdeaModel, Pools
from _lib.writes import Refused


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit lean hand-off",
        description="Hand a variant to the work that builds it, as a versioned specification "
        "in a folder.",
    )
    made.add_argument("variant", help="The variant's id, `<idea>--<variant>`.")
    made.add_argument(
        "--for",
        dest="purpose",
        nargs="+",
        metavar=(f"{handoff_purpose.PRODUCT}|{handoff_purpose.EXPERIMENT}", "<experiment>"),
        help="What the hand-off serves: `product`, which refuses while an open assumption "
        "says nothing of what the first build needs, or `experiment <experiment>`, an "
        "experiment, drafted or declared, that tests one of the variant's assumptions, "
        "refused where it is running, due or decided. None where not given.",
    )
    made.add_argument(
        "--to",
        metavar="folder",
        help="The folder to write into, relative to the repository's root; "
        "`handoff/<idea>--<variant>/` where none is given.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    variant = canvases.variant_id(str(args.variant))
    idea_name, own = ids.idea_of(variant), ids.own(variant)
    location = canvases.reading_location(ctx.root)
    try:
        contents = layout.read(ctx.root, location, idea_name)
    except (listing.ListingFailed, layout.IdRefused) as exc:
        raise Refused(f"the idea's files cannot be read: {exc}") from exc
    held = contents.ideas.get(idea_name)
    files = held.variants.get(own) if held is not None else None
    if held is None or files is None or files.canvas is None:
        raise Refused(f"there is no variant `{variant}` in `{location}/`")
    _readable(ctx, location, files)
    folder = handoff_folder.chosen(ctx.root, args.to, variant, location)
    model = IdeaModel(held, Pools.of(contents))
    status = briefing.of_idea(ctx.engine, model, ctx.on)
    states = {each.at.id: each.at.state for each in status.experiments}
    purpose = handoff_purpose.given(args.purpose, model, variant, states)
    shown = next(v for v in status.variants if v.at.id == variant)
    unsaid = shown.unanswered or ()
    if purpose is not None and purpose.product and unsaid:
        raise Refused(
            f"a hand-off to build the product needs each open assumption of `{variant}` to say "
            f"what the first build needs, and {_say(unsaid)} nothing yet, the riskiest "
            f"first; `pkit lean set-first-build <assumption> --to-build <what> | "
            f"--tested-without-building <how> | --accepted-risk <why>` says it"
        )
    content = specification.of_variant(model, status, own, checks.IdeaCheck(model).run(), purpose)
    if content is None:
        raise Refused(f"the specification of `{variant}` cannot be worked out from its files")
    try:
        taken = specification.fingerprint_of(content)
    except fingerprint.FingerprintError as exc:
        raise Refused(f"the specification of `{variant}` has no canonical text: {exc}") from exc
    if shown.at.state in positions.FINAL:
        ctx.say(f"warning: `{variant}` is {shown.at.state}; it is handed over all the same.")
    if unsaid:
        ctx.say(
            f"note: {_say(unsaid)} nothing yet of what the first build needs, the "
            f"riskiest first, so the specification shows each as not yet said."
        )
    there = handoff_folder.read(ctx.root, folder, variant)
    recorded = handoff_records.of_variant(files)
    latest = recorded[-1] if recorded else None
    if latest is not None and latest.taken == taken:
        _current(ctx, latest, there, content, taken, idea_name, variant)
        return
    version = handoff_records.next_version(files)
    handed = Handed(
        idea_name,
        variant,
        version,
        ctx.on.isoformat(),
        ctx.who,
        taken,
        _since(there, content, version),
        content,
    )
    write = writes.Files(ctx.root, writes.for_writing(ctx.root))
    write.put(
        layout.hand_off_path(write.location, variant, version),
        handoff_records.record(ctx.who, ctx.on, folder, taken, purpose),
    )
    _lay(write.put_text, write.remove, folder, there, handed)
    acting.act(
        ctx,
        write,
        f"Handed `{variant}` over as version {version}, into `{folder}/`: "
        f"{', '.join(f'`{name}`' for name in handed.texts())}.",
        question=(
            f"Hand `{variant}` over as version {version} of its specification{_for(purpose)}, "
            f"written into `{folder}/` and recorded as your act?"
        ),
        decided=args.person_decided,
    )
    _said_after(ctx, folder)


def _say(assumptions: tuple[str, ...]) -> str:
    """The assumptions named, with the verb that says them."""
    named = ", ".join(f"`{each}`" for each in assumptions)
    return f"{named} {'says' if len(assumptions) == 1 else 'say'}"


def _for(purpose: Purpose | None) -> str:
    if purpose is None:
        return ""
    if purpose.product:
        return ", to build the product"
    return f", for the experiment `{purpose.experiment}`"


def _readable(ctx: Context, location: str, files: layout.Variant) -> None:
    """Refuse a variant whose canvas or assumptions cannot be read as the data their schemas
    describe, naming what cannot be read."""
    held = [file for file in (files.canvas, files.assumptions) if file is not None]
    for file in held:
        if file.problem is not None:
            raise Refused(f"`{file.rel}` cannot be read: it {file.problem}")
    rels = {file.rel for file in held}
    broken = [
        finding
        for finding in writes.data_validation(ctx.root, ctx.root, location)
        if finding.severity == "error" and finding.location.split("#", 1)[0] in rels
    ]
    if broken:
        named = "; ".join(f"{f.location}: {f.message}" for f in broken)
        raise Refused(f"the variant's files cannot be read as their schemas describe: {named}")


def _since(there: handoff_folder.Folder, content: Mapping[str, Any], version: int) -> Changes:
    """What changed since the version the folder held, or why that cannot be listed."""
    held = there.held
    if held is None:
        if version == 1:
            return handoff_changes.first()
        return handoff_changes.unlisted(
            "the folder held no specification of the variant to compare with"
        )
    if held.get("schema_version") != handoff_files.SCHEMA_VERSION:
        return handoff_changes.unlisted(
            f"the folder's specification has a `schema_version` this version cannot read, "
            f"`{held.get('schema_version')}`"
        )
    if there.held_unread is not None or there.held_version is None:
        return handoff_changes.unlisted(f"the folder's specification: {there.held_unread}")
    if there.held_version >= version:
        return handoff_changes.unlisted(
            f"the folder holds version {there.held_version}, no earlier than this one"
        )
    before = held.get("specification")
    if not isinstance(before, dict):
        return handoff_changes.unlisted("the folder's specification holds no content to compare")
    return handoff_changes.between(before, content, there.held_version)


def _current(
    ctx: Context,
    latest: handoff_records.Recorded,
    there: handoff_folder.Folder,
    content: Mapping[str, Any],
    taken: fingerprint.Fingerprint,
    idea: str,
    variant: str,
) -> None:
    """The latest version matches what would be handed over now: write nothing where the
    folder holds its files as the command writes them; else write them again under the same
    version, recording nothing."""
    carried = None
    if there.held is not None and there.held_version == latest.version:
        carried = handoff_changes.carried(there.held.get("changes"))
    handed = Handed(
        idea,
        variant,
        latest.version,
        latest.when or ctx.on.isoformat(),
        latest.by or ctx.who,
        taken,
        carried
        or handoff_changes.unlisted(
            f"the folder held no `.json` file of version {latest.version} to carry them over from"
        ),
        content,
    )
    folder = there.rel
    texts = handed.texts()
    if all(_holds(ctx.root / folder / name, text) for name, text in texts.items()) and not [
        name for name in there.versioned if name not in texts
    ]:
        ctx.say(
            f"Version {latest.version} of `{variant}` is current: what would be handed over "
            f"now matches it, and `{folder}/` holds its files. Nothing was written."
        )
        return
    written: dict[str, str | None] = {}
    _lay(written.__setitem__, lambda rel: written.__setitem__(rel, None), folder, there, handed)
    writes.commit(ctx.root, written)
    ctx.say(
        f"Version {latest.version} of `{variant}` is current, and the files of `{folder}/` "
        f"differed from it, so they were written again under the same version. Nothing was "
        f"recorded."
    )
    _said_after(ctx, folder)


def _holds(path: Path, text: str) -> bool:
    try:
        return path.is_file() and not path.is_symlink() and path.read_bytes() == text.encode()
    except OSError:
        return False


def _lay(
    put: Callable[[str, str], None],
    remove: Callable[[str], None],
    folder: str,
    there: handoff_folder.Folder,
    handed: Handed,
) -> None:
    """Lay `handed`'s files into `folder`, and remove each file the folder holds of another
    version of the variant's specification."""
    texts = handed.texts()
    for name, text in texts.items():
        put(f"{folder}/{name}", text)
    for name in there.versioned:
        if name not in texts:
            remove(f"{folder}/{name}")


def _said_after(ctx: Context, folder: str) -> None:
    ctx.say(
        f"`{folder}/` is as public as this repository, since the specification carries the "
        f"idea's content. Commit its files with the idea's, as the lean coach does on your "
        f"word, or leave them out of version control. To have it in another repository, copy "
        f"the folder there yourself."
    )


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
