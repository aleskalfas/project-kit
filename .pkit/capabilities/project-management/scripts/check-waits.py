#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
# ]
# ///
"""Project-management capability — check-waits (verb-subject per DEC-020).

Checks the whole project's waits ([project-management:DEC-085-issue-waits] point 4,
[pkit:ADR-109] point 4), for a person or a schedule to run. It reads the graph of
every issue's waits (``_lib/wait_graph``): every issue, open and closed, under the
containment seam's ceiling, with each issue's links and typed lines, and the
children of each container the checks reach. It reports:

- **each loop of waits,** a chain of waits, none ended, that leads back to where it
  started, counting each issue's own waits, those it inherits from its ancestors,
  and each container as waiting on its children, whatever closed it: a wait written
  outside the capability, a change of parent, an issue reopened
- **each wait the writer would refuse,** wherever it was recorded: a wait on the
  issue itself, on what names no issue of this repository, on the issue's own
  ancestor, and a container's wait on an issue under it

A loop that passes a wait whose end cannot be told is reported as one whose closing
cannot be told. A graph, or a read the check needed, that is not whole is said, and
no loop is reported absent then. The check writes nothing, and sets no severity on
any issue: it only reports (ADR-109 point 6).

`--json` prints the report as a document (ADR-097), its contract in the
capability's README, "Checking the project's waits".

Membership gate per DEC-021.

Self-contained via PEP 723; runs via
  uv run --script .pkit/capabilities/project-management/scripts/check-waits.py

Or via the dispatcher (per COR-021):
  pkit project-management check-waits [--json]

Exit codes:
  0  no loop and no wait the writer would refuse, over a whole graph
  1  membership refusal, or a loop or a wait the writer would refuse found
  2  usage error: the capability is not found, or not bootstrapped
  3  nothing found, but the graph or a read the check needed was not whole, so
     nothing is reported absent
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import axis_labels, bootstrap_gate, wait_graph, waits
from _lib.gh import load_adopter_config
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)

#: The version of the document `--json` prints.
SCHEMA_VERSION = 1


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Check the whole project's waits: each loop of waits, and each wait the "
            "writer would refuse, over the graph of every issue's waits."
        ),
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
    parser.add_argument("--json", action="store_true", help="Print the report as JSON.")
    args = parser.parse_args()

    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(f"error: {CAPABILITY_NAME} capability not found.", file=sys.stderr)
        return 2
    if not bootstrap_gate.enforce("check-waits", capability_root=capability_root):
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

    substrate_map = axis_labels.load_substrate_map(capability_root)
    selection = axis_labels.waits_selection(substrate_map)
    reader = waits.Reader(
        config,
        selection=selection,
        issue_types=_read_yaml(capability_root / "schemas" / "issue-types.yaml", yaml_loader),
        classification=_read_yaml(capability_root / "schemas" / "classification.yaml", yaml_loader),
        substrate_map=substrate_map,
    )
    report = wait_graph.Graph.read(config, reader, selection=selection).check()
    if args.json:
        print(json.dumps(document(report), indent=2))
    else:
        print(render(report))
    if report.loops or report.refused:
        return 1
    return 0 if report.whole else 3


def document(report: wait_graph.Report) -> dict:
    """The report as the document `--json` prints."""
    return {
        "schema_version": SCHEMA_VERSION,
        "whole": report.whole,
        "reasons": list(report.reasons),
        "loops": [
            {
                "issues": list(loop.issues),
                "holds": loop.holds,
                "says": loop.says(),
                "edges": [
                    {
                        "source": edge.source,
                        "target": edge.target,
                        "kind": edge.kind,
                        "holder": edge.holder,
                        "awaited": edge.awaited,
                        "holds": edge.holds,
                        "why": edge.why,
                    }
                    for edge in loop.edges
                ],
            }
            for loop in report.loops
        ],
        "refused": [
            {
                "issue": item.issue,
                "reference": item.reference,
                "awaited": item.awaited,
                "kind": item.kind,
                "detail": item.detail,
            }
            for item in report.refused
        ],
    }


def render(report: wait_graph.Report) -> str:
    """The report for a person."""
    lines = ["check-waits: the project's waits"]
    if not report.whole:
        lines.append("[not whole] nothing below is reported absent, since:")
        lines += [f"  - {reason}" for reason in report.reasons]
    if report.loops:
        lines.append(f"Loops of waits ({len(report.loops)}):")
        for loop in report.loops:
            tag = "[loop]" if loop.holds else "[loop, if it holds]"
            lines.append(f"  {tag} {loop.says()}")
    if report.refused:
        lines.append(f"Waits the writer would refuse ({len(report.refused)}):")
        lines += [f"  [{item.kind}] {item.detail}" for item in report.refused]
    if not report.loops and not report.refused:
        lines.append(
            "No loop of waits, and no wait the writer would refuse."
            if report.whole
            else "No loop of waits, and no wait the writer would refuse, was found."
        )
    if report.loops or report.refused:
        lines.append(
            "A person mends each: remove or repoint the wait with `edit-issue <N> "
            "--remove-wait <M>`, or the link or line where it was recorded."
        )
    return "\n".join(lines)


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
