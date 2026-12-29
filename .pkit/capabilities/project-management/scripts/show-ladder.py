#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
#   "pathspec>=0.12",
# ]
# ///
"""Project-management capability — show-ladder (verb-subject per DEC-020).

Shows a person the ladder of the project's work (#1548): for each open EPIC, or
for each EPIC named, its work in groups, each a Feature or an Umbrella, and each
group a sequence of steps, from what is done, through what runs now and what can
start now, to what comes after and what waits on a person's decision:

    pkit pm show-ladder [EPIC ...] [--numbers]

Everything is read from the tracker, with no list kept by hand
(``_lib/ladder``): the groups from the EPICs and their children, through the
containment seam; the order and what each step waits on from the waits seam's one
reader, by the key that turns on the checks of waits as the copy at hand holds it
([project-management:DEC-085-issue-waits] points 3 and 11, [pkit:ADR-109] point
10); each step's state from its issue and its lifecycle state, the open pull
requests that close it, and the status of the records it cites. A step whose
waits cannot be told is shown as unknown, never as ready. A step ready now that
touches no file another open step touches is marked side by side.

A running step whose change is held behind a change ahead of it in line, which it
clashes with, is marked held, and by which change, from the test the commands that
start the reviewers or merge make, made as the view renders
([project-management:DEC-090-clashes-caught-before-review] point 6, ``_lib/clashes``).
A running step whose change is idle and holds another is marked idle, since the next
test of the change it holds returns it to draft, and a change held only by idle
changes is not marked held ([project-management:DEC-092-idle-changes-leave-line]
point 2); the view returns nothing to draft. It fetches the base and each change's
head it lacks for that, and reads nothing of it where `clash_checks: false` turns the
checks off.

After the steps, and before the legend, it lists the project's deferred builds
(``_lib/build_listing``, [project-management:DEC-087-deferred-builds-claimed] point
6): each owed and claimed by no open issue, each closed as completed and not shown
built, each claim that names no deferred build, and each open watch issue. It reads
which builds the default branch owes, and which an artefact marks, through the
backbone, and lists none as built where the backbone gives no answer.

Each step reads in plain words, its Task's title without its prefix. `--numbers`
adds each issue's number.

Read-only: writes nothing. Membership gate per DEC-021.

Self-contained via PEP 723; runs via
  uv run --script .pkit/capabilities/project-management/scripts/show-ladder.py

Or via the dispatcher (per COR-021):
  pkit project-management show-ladder

Exit codes:
  0  the ladder was shown; where a read was not whole, it says so above the ladder
  1  membership refusal
  2  usage error: the capability is not found or not bootstrapped, an issue named
     is no EPIC or cannot be found, or the listing of issues could not be read
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import (
    axis_carriage,
    axis_labels,
    backbone,
    board_status,
    bootstrap_gate,
    build_claims,
    build_listing,
    change_waits,
    claim_filing,
    clashes,
    containment,
    decision_ids,
    ladder,
    lifecycle_inference,
    sync_switch,
    task_pool,
    wait_filing,
    wait_gates,
    waits,
    waits_key,
)
from _lib.escaped_output import escaping
from _lib.gh import load_adopter_config
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)

#: The fields each issue is listed with; its links come in the listing too.
FIELDS = "number,title,body,state,stateReason,labels,url,milestone,id"
_EPIC = "epic"


@escaping
def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Show the ladder of the work: for each open EPIC, or each EPIC named, its "
            "steps in groups, from what is done, through what runs now and what can "
            "start now, to what comes after and what waits on a person's decision."
        ),
    )
    parser.add_argument(
        "epics",
        nargs="*",
        type=int,
        metavar="EPIC",
        help="An EPIC to show, by number. Default: every open EPIC.",
    )
    parser.add_argument(
        "--numbers", action="store_true", help="Show each issue's number beside its words."
    )
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=f"Default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/.",
    )
    args = parser.parse_args()

    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(f"error: {CAPABILITY_NAME} capability not found.", file=sys.stderr)
        return 2
    if not bootstrap_gate.enforce("show-ladder", capability_root=capability_root):
        return 2

    yaml_loader = YAML(typ="safe")
    config = load_adopter_config(capability_root)
    members = _read_yaml(capability_root / "project" / "members.yaml", yaml_loader).get("members")
    membership = check_membership(
        members if isinstance(members, list) else [], resolve_invoker_identity(config=config)
    )
    if not membership.allowed:
        print(membership.refusal_message, file=sys.stderr)
        return 1

    # The key, as the copy at hand holds the default branch: a view reads no
    # fetch, and where the key cannot be read, a step is ready only where both
    # readings would take it (ADR-109 point 10).
    key = waits_key.read(capability_root)
    if key.unread:
        print(
            f"[warn] show-ladder: {key.said}; a step is shown ready only where it is ready "
            "both with the checks of waits on and with them off.",
            file=sys.stderr,
        )

    # Every issue, open and closed, with each issue's links, handed to the reader
    # of waits as its listing of every issue, as the graph of waits hands it.
    listing = waits.list_issues(
        config, state="all", limit=containment.CORPUS_CEILING, fields=FIELDS
    )
    corpus = containment.corpus_of(listing.listing, limit=containment.CORPUS_CEILING)
    if corpus is None:
        why = listing.listing.why or listing.listing.stderr.strip()
        print(f"error: the issues could not be read{f': {why}' if why else ''}.", file=sys.stderr)
        return 2
    reader = wait_gates.reader(capability_root, config)
    reader.prime(listing)
    reader.use_corpus(corpus)
    rows: dict[int, dict[str, Any]] = {
        row["number"]: row for row in corpus.rows if isinstance(row.get("number"), int)
    }
    notes: list[str] = []
    if not corpus.complete:
        notes.append(
            f"the listing of issues reached the containment seam's ceiling of "
            f"{containment.CORPUS_CEILING}, so the issues past it were not read"
        )

    epics = _epics(args.epics, rows, reader.kind)
    if isinstance(epics, str):
        print(f"error: {epics}", file=sys.stderr)
        return 2

    substrate_map = axis_labels.load_substrate_map(capability_root)
    statuses = None
    if axis_carriage.is_board_carried("state", config, substrate_map):
        workflow = _read_yaml(capability_root / "schemas" / "workflow.yaml", yaml_loader)
        statuses, failure = board_status.read_listed(
            config, workflow, task_pool.node_ids(rows.values())
        )
        if statuses is None:
            notes.append(
                f"the board's Status could not be read ({failure}), so where each open step "
                "stands cannot be told"
            )
    readers = task_pool.Readers(
        issue_types=_read_yaml(capability_root / "schemas" / "issue-types.yaml", yaml_loader),
        classification=_read_yaml(capability_root / "schemas" / "classification.yaml", yaml_loader),
        substrate_map=substrate_map,
        statuses=statuses,
    )

    def state_of(number: int) -> str:
        row = rows.get(number)
        if row is None:
            return lifecycle_inference.UNDETERMINED
        return readers.state(row, task_pool.label_names(row))[0]

    still_open = {
        number for number, row in rows.items() if str(row.get("state") or "").upper() == "OPEN"
    } | set(corpus.state_issues)
    root = sync_switch.repo_root(capability_root)
    prs = change_waits.open_prs_of(config)()
    held = _held(capability_root, config, prs)
    notes.extend(held.reasons)
    view = ladder.build(
        epics,
        ladder.Facts(
            source=reader,
            key=key.state,
            state_of=state_of,
            still_open=still_open,
            prs=prs,
            records=_records_for(root),
            held=_held_steps(held, prs),
            idle=_idle_steps(held, prs),
        ),
    )
    builds = _deferred_builds(rows, root, reader)
    view = replace(view, reasons=(*notes, *view.reasons, *builds.reasons))
    print(
        ladder.render(
            view,
            numbers=args.numbers,
            before_legend=build_listing.render(builds, numbers=args.numbers),
        )
    )
    return 0


def _held(
    capability_root: Path, config: dict[str, Any], prs: Sequence[Mapping[str, Any]] | str
) -> clashes.Holds:
    """Each change held behind a change ahead of it in line, made by the commands'
    own test (DEC-090 point 6); none where the checks are off, or no pull request is
    open."""
    if not prs or clashes.read_key(capability_root).state == waits_key.OFF:
        return clashes.Holds()
    return clashes.holds(config, capability_root)


def _held_steps(held: clashes.Holds, prs: Sequence[Mapping[str, Any]] | str) -> dict[int, str]:
    """For each issue a held pull request closes, what holds it, in words."""
    steps: dict[int, str] = {}
    for pr in prs if not isinstance(prs, str) else ():
        number = pr.get("number")
        clash = held.held.get(number) if isinstance(number, int) else None
        if clash is None or clash.ahead is None:
            continue
        ahead = clash.ahead
        named = f"“{ahead.title}” (PR #{ahead.number})" if ahead.title else f"PR #{ahead.number}"
        files = ", ".join(f"`{path}`" for path in clash.files)
        words = (
            f"its change waits behind {named}, ahead of it in line, which it clashes "
            f"with in {files}"
        )
        for ref in pr.get("closingIssuesReferences") or ():
            if isinstance(ref, dict) and isinstance(ref.get("number"), int):
                steps[ref["number"]] = words
    return steps


def _idle_steps(held: clashes.Holds, prs: Sequence[Mapping[str, Any]] | str) -> dict[int, str]:
    """For each issue an idle pull request that holds another closes, what the next
    test of the change it holds does with it, in words (DEC-092 point 2)."""
    steps: dict[int, str] = {}
    for pr in prs if not isinstance(prs, str) else ():
        number = pr.get("number")
        idle = held.idle.get(number) if isinstance(number, int) else None
        if idle is None:
            continue
        holding = ", ".join(f"PR #{n}" for n in idle.holds)
        words = (
            f"its change has had no commit, review or mark as ready for review since "
            f"{idle.since} and holds {holding}, so the next test before the review or merge "
            "of a change it holds returns it to draft"
        )
        for ref in pr.get("closingIssuesReferences") or ():
            if isinstance(ref, dict) and isinstance(ref.get("number"), int):
                steps[ref["number"]] = words
    return steps


def _deferred_builds(
    rows: Mapping[int, Mapping[str, Any]],
    root: Path,
    reader: waits.Reader,
    *,
    run: build_claims.Runner = backbone.run,
) -> build_listing.Listing:
    """The deferred builds the view lists, read from the default branch through the
    backbone and from every issue the listing holds ([project-management:DEC-087-
    deferred-builds-claimed] point 6). An open claim's waits are read as filing reads
    them, each waited issue from the listing where it holds it."""
    branch = build_claims.on_default_branch(root, run=run)

    def marks(points: Sequence[str]) -> Mapping[str, build_claims.Shown]:
        return build_claims.marks(points, branch.commit, cwd=root, run=run)

    def waits_of(number: int, body: str) -> claim_filing.ClaimWaits:
        given = wait_filing.Body(body=body, before=None, issue=number, task=False)
        return claim_filing.claim_waits(given, reader, issue_of=reader.issue)

    return build_listing.read(
        rows, owed=branch.owed, marks=marks, waits_of=waits_of, words=ladder.words_of
    )


def _epics(
    named: list[int],
    rows: dict[int, dict[str, Any]],
    kind: Callable[[dict[str, Any]], str | None],
) -> list[int] | str:
    """The EPICs to show: those named, each checked to be an EPIC, or every open
    EPIC, the lowest number first; or why one named cannot be shown. ``kind`` tells
    an issue's structural type, as the reader of waits tells it."""
    if not named:
        return sorted(
            number
            for number, row in rows.items()
            if str(row.get("state") or "").upper() == "OPEN" and kind(row) == _EPIC
        )
    for number in named:
        row = rows.get(number)
        if row is None:
            return f"#{number} is no issue the listing holds."
        if kind(row) != _EPIC:
            return f"#{number} is no EPIC; name an EPIC, or none to show every open EPIC."
    return list(dict.fromkeys(named))


def _records_for(root: Path, read: decision_ids.Reader | None = None) -> ladder.RecordsFor:
    """For a step's issue, the reader of the statuses of the records it cites, as
    filing reads them for that issue: it gives none for a record the issue's own
    branch changes (DEC-085 point 7). The readers share one lookup of the records'
    paths for each list of ids, through ``read``, by default ``decision_ids.lookup``.

    Filing leaves a lookup that could not be made to its check of the cited ids, so
    its reader gives no status then. The ladder reads that as could not tell: why
    the lookup failed, for every record; and, for a record the lookup did not
    answer, or holds but names no one file for, that its status cannot be told."""
    lookup = decision_ids.once(read)

    def reader(number: int) -> ladder.RecordStates:
        filed = wait_filing.record_states(root, issue=number, lookup=lookup)

        def states(
            ids: Sequence[str], slug: str | None
        ) -> Mapping[str, str | None | ladder.Untold] | str:
            reading = lookup(ids)
            if isinstance(reading, decision_ids.NotChecked):
                return f"the records could not be looked up: {reading.why}"
            given = filed(ids, slug)
            if isinstance(given, str):
                return given
            untold = {
                record: ladder.Untold(_untold(reading, record))
                for record in ids
                if record not in reading.held
                or (reading.held[record] and record not in reading.paths)
            }
            return {**given, **untold}

        return states

    return reader


def _untold(reading: decision_ids.Answered, record: str) -> str:
    if record not in reading.held:
        return "`pkit refs lookup` gave no answer for it"
    return "`pkit refs lookup` names no one file for it"


def _read_yaml(path: Path, yaml_loader: YAML) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = yaml_loader.load(path.read_text(encoding="utf-8"))
    except (OSError, YAMLError):
        return {}
    return data if isinstance(data, dict) else {}


if __name__ == "__main__":
    sys.exit(main())
