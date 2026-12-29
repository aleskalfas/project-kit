#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
# ]
# ///
"""Project-management capability — convert-waits (verb-subject per DEC-020).

Converts a project's existing ``## Dependencies`` sections into waits through a
proposal a person reviews ([project-management:DEC-085-issue-waits] point 10,
[pkit:ADR-109] points 3 and 5). It runs in two steps:

- **Propose** (the default). Reads each open issue's section, over the graph of
  every issue's waits, and proposes the waits it means: each issue the section
  names sorted as a proposed wait, no wait, or unclear, each proposed wait the
  writer would refuse flagged with why, and, for each open Task that records no
  wait and is proposed none, the declaration that it waits for nothing. It writes
  the proposal as a YAML file, ``--out <file>``, or prints it, nothing accepted. It
  writes nothing to the tracker. A wait an issue records already, and a
  declaration a Task makes already, are proposed no more, so it may run again.
- **Apply** (``--apply <file>``). Writes only the waits and the declarations the
  person accepted in the file, ``accept: true``, waits in the form the project
  selects, through the one writer of waits, which checks each against the graph
  with the waits it wrote before. The prose of each section stays as it stood. The
  writes are paced beneath GitHub's limits on requests that create content: the
  run waits out a minute's limit, and stops where the hour's is reached, exit 4,
  saying when to run it again, which writes the rest.

Either step also reports, as warnings, what the graph's checks find over the
project's waits, each loop and each wait the writer would refuse, as
``check-waits`` does (ADR-109 point 4). ``_lib/wait_conversion`` says how a
section's lines are sorted, the file's shape, and the pacing. Applying asks at a
terminal, and needs ``--yes`` off one; the person's acceptance is the file's
``accept: true``.

Membership gate per DEC-021; the foreign-repo guard (COR-039) before any write.

Self-contained via PEP 723; runs via
  uv run --script .pkit/capabilities/project-management/scripts/convert-waits.py --out waits.yaml

Or via the dispatcher (per COR-021):
  pkit project-management convert-waits --out waits.yaml
  pkit project-management convert-waits --apply waits.yaml

Exit codes:
  0  proposed, or applied (or nothing accepted, or a dry run)
  1  membership refusal, the foreign-repo guard, applying declined or off a terminal
     without --yes, or the writer refused a wait or a declaration
  2  usage error: the capability is not found or not bootstrapped, or the file
     does not read, which writes nothing of it
  3  a write failed or was cut short
  4  the run stopped at the hour's limit of writes; run it again to write the rest
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import (
    axis_labels,
    bootstrap_gate,
    session_guard,
    wait_conversion,
    wait_graph,
    wait_writes,
    waits,
    waits_key,
)
from _lib.gh import gh_run, load_adopter_config
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Propose the waits each open issue's `## Dependencies` section means, and "
            "write only those a person accepted."
        ),
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path, default=None, help="Write the proposal to this file.")
    mode.add_argument(
        "--apply",
        type=Path,
        default=None,
        metavar="FILE",
        help="Write the waits and declarations the proposal FILE accepts.",
    )
    parser.add_argument("--yes", action="store_true", help="Apply without asking.")
    parser.add_argument(
        "--dry-run", action="store_true", help="With --apply, say what would be written."
    )
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=(
            "Path to the installed capability's directory "
            f"(default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/)."
        ),
    )
    session_guard.add_override_argument(parser)
    args = parser.parse_args()

    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(f"error: {CAPABILITY_NAME} capability not found.", file=sys.stderr)
        return 2
    if not bootstrap_gate.enforce("convert-waits", capability_root=capability_root):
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

    if args.apply is not None:
        return _apply(args, capability_root=capability_root, config=config, yaml_loader=yaml_loader)
    return _propose(args, capability_root=capability_root, config=config, yaml_loader=yaml_loader)


# ---- propose ---------------------------------------------------------------------------


def _propose(
    args: argparse.Namespace, *, capability_root: Path, config: dict, yaml_loader: YAML
) -> int:
    reader, graph, writer = _run(capability_root, config, yaml_loader, key_on=False)
    proposals = wait_conversion.propose(graph, writer, reader)
    text = wait_conversion.dump(proposals, graph.reasons)
    if args.out is not None:
        args.out.write_text(text, encoding="utf-8")
        print(f"convert-waits: the proposal is in {args.out}")
    else:
        print(text, end="")
    out = sys.stderr if args.out is None else sys.stdout
    for line in _summary(proposals, graph):
        print(line, file=out)
    _report_found(graph)
    return 0


def _summary(proposals: list[wait_conversion.Proposal], graph: wait_graph.Graph) -> list[str]:
    named = [item for proposal in proposals for item in proposal.named]
    counts = {
        sort: sum(1 for item in named if item.sort == sort)
        for sort in (wait_conversion.PROPOSED, wait_conversion.UNCLEAR, wait_conversion.NO_WAIT)
    }
    refused = sum(1 for item in named if item.refused is not None)
    declared = sum(1 for proposal in proposals if proposal.declare)
    lines = [
        f"  {len(proposals)} open issue(s): {counts[wait_conversion.PROPOSED]} proposed wait(s), "
        f"{refused} of them the writer would refuse; {counts[wait_conversion.UNCLEAR]} unclear; "
        f"{counts[wait_conversion.NO_WAIT]} no wait; {declared} declaration(s) proposed.",
        "  Nothing is accepted yet: set `accept: true` on what you accept, then "
        "`convert-waits --apply <file>`.",
    ]
    if not graph.whole:
        lines.append("  [not whole] the proposal may miss waits, since:")
        lines += [f"    - {reason}" for reason in graph.reasons]
    return lines


# ---- apply ---------------------------------------------------------------------------------


def _apply(
    args: argparse.Namespace, *, capability_root: Path, config: dict, yaml_loader: YAML
) -> int:
    try:
        text = args.apply.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"error: {args.apply} could not be read: {exc}", file=sys.stderr)
        return 2
    accepted = wait_conversion.load(text)
    if isinstance(accepted, list):
        print(f"error: {args.apply} does not read, so nothing of it is written:", file=sys.stderr)
        for problem in accepted:
            print(f"  - {problem}", file=sys.stderr)
        return 2
    print(f"convert-waits: applying {args.apply}")
    for waiting, awaited in accepted.waits:
        print(f"  wait:    #{waiting} waits on #{awaited}")
    for number in accepted.declarations:
        print(f"  declare: #{number} waits for nothing")
    if accepted.empty:
        print("  nothing is accepted, so nothing is written.")
        return 0
    if args.dry_run:
        print("\n[dry-run] nothing written.")
        return 0
    if not session_guard.enforce(override=args.allow_foreign_repo):
        return 1
    if not args.yes:
        if not sys.stdin.isatty():
            print(
                "[refused] applying writes to the tracker: pass --yes off a terminal, on the "
                "person's word. Nothing was written.",
                file=sys.stderr,
            )
            return 1
        reply = input("Write these waits and declarations? [y/N] ").strip().lower()
        if reply not in ("y", "yes"):
            print("aborted.", file=sys.stderr)
            return 1
    key = waits_key.read(capability_root)
    if key.unread:
        print(
            f"[warning] {key.said}; the waits are written as with the checks off.", file=sys.stderr
        )
    pacer = wait_conversion.Pacer(lambda argv, config, **_: gh_run(argv, config, check=False))
    _reader, _graph, writer = _run(
        capability_root, config, yaml_loader, key_on=key.on, gh_call=pacer
    )
    applied = wait_conversion.apply(accepted, writer, pacer)
    code = 0
    for result in applied.results:
        if result.outcome == wait_writes.REFUSED:
            print(f"[refused] {result.detail}", file=sys.stderr)
            code = max(code, 1)
        elif not result.ok:
            print(f"[failed] {result.detail}", file=sys.stderr)
            code = 3
        else:
            print(f"[ok] {result.detail}")
    _report_found(writer.graph())
    if applied.paused is not None:
        print(f"[paused] {applied.paused}", file=sys.stderr)
        return 4 if code != 3 else 3
    return code


def _report_found(graph: wait_graph.Graph) -> None:
    """What the graph's checks find over the project's waits, which a command that
    reads the graph reports (ADR-109 point 4): each loop, and each wait the writer
    would refuse, as warnings that hold nothing."""
    report = graph.check()
    for loop in report.loops:
        tag = "a loop of waits" if loop.holds else "a loop of waits, if it holds"
        print(f"[warning] {tag}: {loop.says()}", file=sys.stderr)
    for item in report.refused:
        print(f"[warning] a wait the writer would refuse: {item.detail}", file=sys.stderr)
    if report.loops or report.refused:
        print("  `check-waits` reports them again; a person mends each.", file=sys.stderr)


# ---- the run's reader, graph and writer -----------------------------------------------------


def _run(
    capability_root: Path,
    config: dict,
    yaml_loader: YAML,
    *,
    key_on: bool,
    gh_call: wait_writes.GhCall | None = None,
) -> tuple[waits.Reader, wait_graph.Graph, wait_writes.Writer]:
    """The run's reader, its graph of every issue's waits, read once, and its writer,
    which checks each wait against that graph. ``key_on`` is what the key said, as
    the copy at hand holds it (ADR-109 point 10): a proposal writes nothing, so it
    reads no key."""
    issue_types = _read_yaml(capability_root / "schemas" / "issue-types.yaml", yaml_loader)
    substrate_map = axis_labels.load_substrate_map(capability_root)
    selection = axis_labels.waits_selection(substrate_map)
    reader = waits.Reader(
        config,
        selection=selection,
        issue_types=issue_types,
        classification=_read_yaml(capability_root / "schemas" / "classification.yaml", yaml_loader),
        substrate_map=substrate_map,
    )
    graph = wait_graph.Graph.read(config, reader, selection=selection)
    writer = wait_writes.Writer(
        config,
        reader=reader,
        selection=selection,
        key_on=key_on,
        issue_types=issue_types,
        capability_root=capability_root,
        gh_call=gh_call,
        graph=graph,
    )
    return reader, graph, writer


def _read_yaml(path: Path, yaml_loader: YAML) -> dict:
    if not path.is_file():
        return {}
    try:
        data = yaml_loader.load(path.read_text(encoding="utf-8"))
    except (OSError, YAMLError):
        return {}
    return data if isinstance(data, dict) else {}


if __name__ == "__main__":
    sys.exit(main())
