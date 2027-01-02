"""The document `pkit software-engineering look` prints for programs, held to its contract
(ADR-097), which software-engineering's README states under "`pkit software-engineering look`".

A real browser looks at a page made to fill every key, and a stand-in that stops at once gives
the document of a page not looked at. The first skips where no browser is found, or where a
sandbox stops it, as the command's own tests do.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

import pytest

from tests.document_contracts import Contract, Form, check
from tests.in_process import load
from tests.test_software_engineering_look import copy_of, found_browser, look, stand_in

(look_report,) = load("software-engineering", "look_report")

LOOK = Contract(
    name="pkit software-engineering look --json",
    version=1,
    forms={
        "report": Form(
            keys={
                "schema_version": "int",
                "page": "str",
                "outcome": "str",
                "seconds": "float",
                "browser": "str",
                "pictures_folder": "str",
                "pictures": "list",
                "pictures[]": "str",
                "faults": "list",
                "faults[]": "object",
                "faults[].kind": "str",
                "faults[].size": "str|null",
                "faults[].text": "str",
                "presses": "list",
                "presses[]": "object",
                "presses[].size": "str",
                "presses[].name": "str",
                "presses[].outcome": "str",
                "presses[].picture": "str|null",
                "not_pressed": "list",
                "not_pressed[]": "object",
                "not_pressed[].size": "str",
                "not_pressed[].name": "str",
                "not_pressed[].reason": "str",
                "not_pressed[].text": "str",
                "left_out": "list",
                "left_out[]": "object",
                "left_out[].name": "str",
                "left_out[].reason": "str",
                "untried": "list",
                "untried[]": "object",
                "untried[].size": "str",
                "untried[].links": "int",
                "untried[].fields": "int",
                "untried[].frames": "int",
                "elsewhere": "list",
                "elsewhere[]": "str",
                "dialogs": "list",
                "dialogs[]": "str",
                "notes": "list",
                "notes[]": "str",
                "stopped": "object|null",
                "stopped.text": "str",
                "stopped.sandboxed": "bool",
                "stopped.as_root": "bool",
            }
        )
    },
    sets={
        "outcome": frozenset({"passed", "failed", "not-looked-at"}),
        "faults[].kind": frozenset(
            {"text-off-side", "shrunk-to-fit", "script-error", "covered", "missing-file"}
        ),
        "presses[].outcome": frozenset({"changed", "scrolled", "nothing"}),
        "not_pressed[].reason": frozenset(
            {
                "hidden",
                "outside-window",
                "clipped",
                "disabled",
                "left-out",
                "same-address",
                "gone",
                "unreadable",
                "unsure",
                "moving",
            }
        ),
    },
)

#: Every value the code gives each set, from the module that writes the report.
ENUMERATIONS: Mapping[str, tuple[str, ...]] = {
    "outcome": look_report.OUTCOMES,
    "faults[].kind": (
        look_report.TEXT_OFF_SIDE,
        look_report.SHRUNK_TO_FIT,
        look_report.SCRIPT_ERROR,
        look_report.COVERED,
        look_report.MISSING_FILE,
    ),
    "presses[].outcome": (look_report.CHANGED, look_report.SCROLLED, look_report.NOTHING),
    "not_pressed[].reason": (
        look_report.HIDDEN,
        look_report.OUTSIDE_WINDOW,
        look_report.CLIPPED,
        look_report.DISABLED,
        look_report.LEFT_OUT,
        look_report.SAME_ADDRESS,
        look_report.GONE,
        look_report.UNREADABLE,
        look_report.UNSURE,
        look_report.MOVING,
    ),
}


def test_the_looks_document_holds_its_contract(tmp_path: Path) -> None:
    """A page that fills every key, looked at, and a page no browser could look at."""
    if found_browser() is None:
        pytest.skip("no browser on this machine")
    looked = tmp_path / "looked"
    page = copy_of("every-key", looked) / "index.html"
    code, filled = look(page, looked, "--leave-out", "Leave me out", "it is left out by name")
    assert (code, filled["outcome"]) == (1, "failed")
    stopped = tmp_path / "stopped"
    stopped.mkdir()
    program = stand_in(stopped, "it stopped before it began")
    code, not_looked_at = look(
        copy_of("every-key", stopped) / "index.html", stopped, "--browser", str(program)
    )
    assert (code, not_looked_at["outcome"]) == (3, "not-looked-at")
    check(LOOK, {"report": [filled, not_looked_at]}, enumerations=ENUMERATIONS)


CONTRACTS: Mapping[str, tuple[Contract, ...]] = {"software-engineering look": (LOOK,)}
