"""How `pkit` starts each command: in the project it is installed in, by what its script read where
it started, and with the capability's whole check, which every write is held to (DEC-002 point 11).
The check reads all the capability keeps, so what saves a record (`acting`) is handed it from here,
and need not know it."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from datetime import date, datetime
from pathlib import Path

from _lib.application import checks
from _lib.common.findings import Finding
from _lib.records import acting
from _lib.records.acting import Run


def main(parser: argparse.ArgumentParser, run: Run, on: date, at: datetime | None = None) -> int:
    """The command `run`, acting on the day `on`, at the moment `at` where it sets a state; its exit
    code."""
    return acting.invoke(parser, run, sys.argv[1:], acting.real_context(on, at, whole_check))


def whole_check(root: Path) -> Sequence[Finding]:
    """Every finding of the capability's check on the project at `root`."""
    return checks.check(root).findings
