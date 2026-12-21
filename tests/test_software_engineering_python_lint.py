"""The rule families software-engineering-python's settings select for ruff's lint (#3987;
software-engineering-python DEC-001 point 6).

ruff reads the bundle's `settings/ruff.toml` as a project's configuration that extends it
does, and lints code written to break one rule of each family the settings select: the
security rules (`S`), an error caught whole (`BLE`), a time with no zone (`DTZ`), a
blocking call in async code (`ASYNC`), a test that can pass without its behaviour (`PT`),
and the rules of `SIM` selected by name. Code written in each form a rule turned off finds
raises no finding of those families, and a handler that only passes is found once. The
rules on docstrings (`D`) and on the case of names (`N`), not selected, find nothing.

ruff is the one installed beside this interpreter.
"""

from __future__ import annotations

import json
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from tests.software_engineering_floor_support import RUFF_SETTINGS

REPO_ROOT = Path(__file__).resolve().parent.parent

#: The families and rules the settings add to ruff's defaults and to `B`.
ADDED = ("S", "BLE", "DTZ", "ASYNC", "PT", "SIM")


#: The families weighed and not selected for what they would find in written code.
LEFT_OUT = ("D", "N")


def _linted(
    tmp_path: Path, source: str, name: str = "m.py", families: tuple[str, ...] = ADDED
) -> list[tuple[str, int]]:
    """ruff's findings of `families` on `source` under the bundle's settings, each as
    (rule, line), in order."""
    (tmp_path / name).write_text(textwrap.dedent(source), encoding="utf-8")
    ruff = Path(sys.executable).parent / "ruff"
    settings = str(REPO_ROOT / RUFF_SETTINGS)
    proc = subprocess.run(
        [str(ruff), "check", "--no-cache", "--output-format", "json", "--config", settings, name],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode in (0, 1), proc.stderr
    return sorted(
        (f["code"], f["location"]["row"])
        for f in json.loads(proc.stdout)
        if f["code"] and f["code"].rstrip("0123456789") in families
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(
            """\
            import pickle
            import subprocess
            import urllib.request


            def run(command):
                return subprocess.run(command, shell=True)


            def load(data):
                return pickle.loads(data)


            def fetch(url):
                return urllib.request.urlopen(url)
            """,
            [("S301", 11), ("S310", 15), ("S602", 7)],
            id="security",
        ),
        pytest.param(
            """\
            def read(source):
                try:
                    return source.read()
                except Exception:
                    return None
            """,
            [("BLE001", 4)],
            id="an-error-caught-whole",
        ),
        pytest.param(
            """\
            import datetime


            def stamp():
                return datetime.datetime.now()
            """,
            [("DTZ005", 5)],
            id="a-time-with-no-zone",
        ),
        pytest.param(
            """\
            import time


            async def wait():
                time.sleep(1)
            """,
            [("ASYNC251", 5)],
            id="a-blocking-call-in-async-code",
        ),
        pytest.param(
            """\
            import pytest


            def test_parse():
                try:
                    int("x")
                except ValueError as error:
                    assert "invalid" in str(error)


            def test_raises():
                with pytest.raises(ValueError):
                    int("1")
                    int("x")
            """,
            [("PT011", 12), ("PT012", 12), ("PT017", 8)],
            id="a-test-that-can-pass-without-its-behaviour",
        ),
        pytest.param(
            """\
            def first(path):
                source = open(path)
                return source.readline()


            def enabled(flag):
                if flag or True:
                    return 1
                return 2
            """,
            [("SIM115", 2), ("SIM222", 7)],
            id="a-file-left-open-and-a-condition-always-true",
        ),
    ],
)
def test_the_settings_find_a_fault_of_each_family_they_select(
    tmp_path: Path, source: str, expected: list[tuple[str, int]]
) -> None:
    assert _linted(tmp_path, source) == expected


def test_the_forms_a_rule_turned_off_finds_raise_no_finding(tmp_path: Path) -> None:
    """S101, S105, S108, S311, S314, S603, S607, DTZ011, ASYNC109, PT001, PT006, PT009 and
    PT018, each turned off with its reason, find nothing; nor does SIM's taste."""
    source = """\
        import datetime
        import random
        import subprocess
        import unittest
        import xml.etree.ElementTree as ET

        import pytest

        token = "word"
        SCRATCH = "/tmp/scratch"


        def today():
            return datetime.date.today()


        def roll():
            return random.random()


        def head():
            return subprocess.run(["git", "rev-parse", "HEAD"], check=True)


        def parse(text):
            return ET.fromstring(text)


        def sign(x):
            if x > 0:
                return True
            else:
                return False


        async def wait(timeout):
            return timeout


        @pytest.fixture()
        def number():
            return 1


        @pytest.mark.parametrize("a,b", [(1, 2)])
        def test_sum(a, b):
            assert a < b and b > a


        class Case(unittest.TestCase):
            def test_equal(self):
                self.assertEqual(1, 1)
        """
    assert _linted(tmp_path, source, name="test_m.py") == []


def test_a_handler_that_only_passes_is_found_once(tmp_path: Path) -> None:
    """S110 and S112 are turned off, so the handler is BLE001's finding alone."""
    source = """\
        def drain(items):
            for item in items:
                try:
                    item.close()
                except Exception:
                    continue
            try:
                items.clear()
            except Exception:
                pass
        """
    assert _linted(tmp_path, source) == [("BLE001", 5), ("BLE001", 9)]


def test_docstrings_and_the_case_of_names_raise_no_finding(tmp_path: Path) -> None:
    """D and N are not selected: a docstring of one paragraph wrapped over two lines, as the
    counter's cap allows, a function with none, a method whose name its library dictates,
    a constant inside a function and an exception named without `Error` find nothing."""
    source = """\
        class Unreadable(Exception):
            pass


        class Pen:
            def _moveTo(self, point):
                return point


        def total(items):
            \"\"\"The sum of `items`, in a docstring of one paragraph that wraps onto a
            second line.\"\"\"
            return sum(items)


        def limit():
            LIMIT = 3
            return LIMIT
        """
    assert _linted(tmp_path, source, families=LEFT_OUT) == []
