#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — check, the `product-development:check` member of `pkit validate`
(DEC-002 point 11; COR-055): what the files of the location show broken, read as they stand and
never with today's date, only what the core's data validation cannot see; `pkit product check`
prints the summary and the findings and exits 1 on an error, and `--json` prints the findings
document validation reads and exits 0."""

from __future__ import annotations

import argparse
import json
import sys

from _lib.application import checks
from _lib.common.findings import ERROR, document
from _lib.common.root import project_root


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit product check",
        description="Check the files of the product-development location, as the "
        "product-development:check member of pkit validate. Read-only and offline.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the findings document {summary, findings}, as `pkit validate` reads it.",
    )
    args = parser.parse_args()
    report = checks.check(project_root())
    if args.json:
        print(json.dumps(document(report.summary, report.findings), indent=2, ensure_ascii=False))
        return 0
    for line in report.summary:
        print(line)
    for finding in report.findings:
        print(finding.text())
    return 1 if any(f.severity == ERROR for f in report.findings) else 0


if __name__ == "__main__":
    sys.exit(main())
