#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — judge-study, `pkit product judge-study <id> <study>
applies|does-not-apply|goes-against [--person-decided]`: record the person's verdict on a study
cited for a principle or a factor of a product, with who gave it, the day and the fingerprint of the
record it judged, in the record's research file, which the first verdict starts (DEC-002 points 5,
7 and 8; DEC-003 point 3); a verdict given again replaces the study's earlier one, the study must be
a record of the evidence file beside the principle or factor, and the person's word is asked at a
terminal and needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from typing import Any

from _lib import acting, fingerprint, ids, layout, model, recording, support, writes
from _lib.acting import Context
from _lib.reading import as_list, as_mapping
from _lib.writes import Refused

#: Each verdict in the words a question uses.
_SAID = {
    support.APPLIES: "applies to",
    support.DOES_NOT_APPLY: "does not apply to",
    support.GOES_AGAINST: "goes against",
}


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product judge-study",
        description="Record your verdict on a study cited for a principle or a factor. The "
        "person's judgement: asked at a terminal, needed off one.",
    )
    made.add_argument(
        "id",
        help="The principle's or the factor's id, such as `habits-lab--pri-007` or "
        "`habit-app--fa-001`.",
    )
    made.add_argument(
        "study", help="The study's slug in the evidence file beside the principle or factor."
    )
    made.add_argument("verdict", choices=support.VERDICTS, help="Your verdict on the study.")
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    held = recording.held(files)
    hit = recording.found(held, args.id, model.SERVED)
    record = hit.record
    _held_as_study(ctx, record, args.study)
    research = held.research_of(args.id)
    entry = {
        "study": args.study,
        "verdict": args.verdict,
        "by": ctx.who,
        "on": ctx.on.isoformat(),
        "judged": fingerprint.of_record(hit.kind, record.data).as_data(),
    }
    studies, earlier = _with(research, entry)
    if earlier is not None and _same_standing(earlier, entry):
        ctx.say(f"Your verdict on `{args.study}` for `{args.id}` stands already; nothing changed.")
        return
    rel = research.rel if research is not None else layout.research_path(record.rel)
    files.put(rel, _research_content(hit.kind, args.id, studies))
    title = record.data.get("title", "")
    acting.act(
        ctx,
        files,
        f"Recorded that `{args.study}` {_SAID[args.verdict]} `{args.id}`: `{rel}`.",
        question=f"Record that the study `{args.study}` {_SAID[args.verdict]} the {hit.kind} "
        f"`{args.id}`, {title}?",
        decided=args.person_decided,
    )


def _held_as_study(ctx: Context, record: model.Record, slug: str) -> None:
    """Refuse a study the evidence file beside the principle or factor does not hold."""
    evidence = layout.evidence_beside(record.rel)
    if not ids.is_slug(slug):
        raise Refused(f"`{slug}` is no study's slug: lower-case letters, digits and hyphens")
    slugs = model.evidence_slugs(ctx.root, evidence)
    if slugs is None or slug not in slugs:
        folder = evidence.rsplit("/", 1)[0]
        raise Refused(
            f"`{evidence}` holds no study `{slug}`: add it first, `pkit evidence add {folder} "
            f"--id {slug} --source-url <url> --fetched-at <day>` with its excerpt on standard input"
        )


def _with(
    research: model.Record | None, entry: dict[str, Any]
) -> tuple[list[Any], dict[str, Any] | None]:
    """The research file's studies with `entry` in the place of the same study's earlier verdict, or
    after the others; and that earlier verdict, or None."""
    studies = list(as_list(research.data.get("studies"))) if research is not None else []
    for index, kept in enumerate(studies):
        if as_mapping(kept).get("study") == entry["study"]:
            studies[index] = entry
            return studies, dict(as_mapping(kept))
    return [*studies, entry], None


def _same_standing(earlier: dict[str, Any], entry: dict[str, Any]) -> bool:
    """Whether the earlier verdict is the same one, on the record as it now stands."""
    return earlier.get("verdict") == entry["verdict"] and earlier.get("judged") == entry["judged"]


def _research_content(kind: str, served_id: str, studies: list[Any]) -> dict[str, Any]:
    return {
        "pkit_schema": layout.RESEARCH,
        "schema_version": 1,
        kind: ids.reference(kind, served_id),
        "studies": studies,
    }


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
