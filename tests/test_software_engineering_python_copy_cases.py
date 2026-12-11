"""The floor's standings for copies with software-engineering-python's real bundle (#3790;
software-engineering DEC-012 point 5; software-engineering-python DEC-002).

Each test runs the floor's check over an adopter with software-engineering-python
installed, its environment's `ruff` and `python` this interpreter's, and asserts the
standing of each copy finding, `new` or `held`, or that a block carries none, and the
check's exit. DEC-012 point 5's cases are kept here in Python, as DEC-002 asks, beside the
cases that need the real bundle: a function copied whole, a run inside a branch, an old
copy the change reformats, and an exception whose block's first line moves.

Each file starts by importing what its statements call, so the only findings a change
fails on are its copies.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from project_kit import default_branch as db
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.software_engineering_floor_support import EXTENDS, python_environment, run_check

FLOOR = ".pkit/capabilities/software-engineering/project/floor.yaml"
CAPABILITIES = ("project-management", "software-engineering", "software-engineering-python")
PROCESS = (
    "the floor's check is run as a process over an adopter, and it starts the bundle's "
    "command on two or three sides, each starting ruff, the counter and the finder, which "
    "reads the whole program"
)
#: The import each file opens with, two lines; its first statement is on line 3.
HEADER = "import common\n\n"
#: The module each file imports, so the type checker finds what the files call.
COMMON = "def compute(n: int) -> int:\n    return n\n\n\ndef other(n: int) -> int:\n    return -n\n"
ALLOW = "# floor: allow[duplicate-code]  # the parsers stay apart"


@pytest.fixture(autouse=True)
def no_check_base_or_head(monkeypatch: pytest.MonkeyPatch) -> None:
    """A base or head a pipeline names must not decide what these repositories answer."""
    monkeypatch.delenv(db.CHECK_BASE_ENV, raising=False)
    monkeypatch.delenv(db.CHECK_HEAD_ENV, raising=False)


@pytest.fixture(scope="module")
def environment(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return python_environment(tmp_path_factory.mktemp("environment"))


def _lines(prefix: str, count: int, call: str = "compute", indent: str = "") -> str:
    """`count` statements, each binding a name of its own to a call of `call`. The finder
    renames a name a module-level run binds, so two runs alike but for their names are
    alike, and only another call or constant tells them apart."""
    return "".join(f"{indent}{prefix}_{n} = common.{call}({n})\n" for n in range(count))


def _calls(count: int) -> str:
    """`count` statements of a function's body, each a call, so no local goes unused."""
    return "".join(f"    common.compute({n})\n" for n in range(count))


S12 = _lines("s", 12)


def _project(make_adopter_repo: MakeAdopterRepo, files: dict[str, str]) -> AdopterRepo:
    """The install, the project's settings and `files`, committed as the base."""
    repo = make_adopter_repo(capabilities=CAPABILITIES)
    repo.write({"pyproject.toml": EXTENDS, "common.py": COMMON, **files})
    repo.commit("base", files=None)
    return repo


def _checked(repo: AdopterRepo, environment: Path) -> tuple[int, dict[str, Any]]:
    code, document, stderr = run_check(repo, environment=environment)
    no_answers = [f["message"] for f in document["findings"] if f["rule"] == "no-answer"]
    assert no_answers == [], stderr
    return code, document


def _copies(document: dict[str, Any]) -> dict[tuple[str, int], str]:
    """Each copy finding reported, by its file and line, with its standing."""
    return {
        (f["file"], f["line"]): f["standing"]
        for f in document["findings"]
        if f["rule"] == "duplicate-code"
    }


def _others(document: dict[str, Any]) -> list[tuple[Any, ...]]:
    """Each finding that fails the check other than a copy's."""
    return [
        (f["tool"], f["rule"], f["file"], f["line"])
        for f in document["findings"]
        if f["standing"] == "new" and f["rule"] != "duplicate-code"
    ]


#: DEC-012 point 5's cases in Python: the base's files, the head's (None removes one), and
#: each copy finding's standing by its file and line, none where a block carries none.
CASES: dict[str, tuple[dict[str, str], dict[str, str | None], dict[tuple[str, int], str]]] = {
    "a block copied into another file": (
        {"a.py": HEADER + S12},
        {"c.py": HEADER + S12},
        {("c.py", 3): "new"},
    ),
    "a whole copy of code already copied": (
        {"a.py": HEADER + S12, "b.py": HEADER + S12},
        {"c.py": HEADER + S12},
        {("a.py", 3): "held", ("b.py", 3): "held", ("c.py", 3): "new"},
    ),
    "a part of code already copied": (
        {"a.py": HEADER + S12, "b.py": HEADER + S12},
        {"c.py": HEADER + _lines("s", 9)},
        {("a.py", 3): "held", ("b.py", 3): "held", ("c.py", 3): "new"},
    ),
    "a copy longer than the code already copied": (
        {"a.py": HEADER + S12 + _lines("t", 4, "other"), "b.py": HEADER + S12},
        {"c.py": HEADER + S12 + _lines("t", 4, "other")},
        {("a.py", 3): "held", ("b.py", 3): "held", ("c.py", 3): "new"},
    ),
    "a copy longer than a shorter copy already there": (
        {
            "a.py": HEADER + _lines("s", 8) + _lines("t", 10, "other"),
            "b.py": HEADER + _lines("s", 8),
        },
        {"c.py": HEADER + _lines("s", 8) + _lines("t", 10, "other")},
        {("b.py", 3): "held", ("c.py", 3): "new"},
    ),
    "code written into code already copied": (
        {"a.py": HEADER + S12 + "rest = 0\n", "b.py": HEADER + S12 + _lines("e", 8, "other")},
        {"a.py": HEADER + S12 + _lines("e", 8, "other") + "rest = 0\n"},
        {("a.py", 3): "new", ("b.py", 3): "held"},
    ),
    "the same lines added to both copies": (
        {"a.py": HEADER + S12, "b.py": HEADER + S12},
        {"a.py": HEADER + S12 + "common.other(1)\n", "b.py": HEADER + S12 + "common.other(1)\n"},
        {("a.py", 3): "new", ("b.py", 3): "new"},
    ),
    "a whole function whose body is also a run": (
        {"a.py": HEADER + "\ndef f():\n" + _calls(10)},
        {"c.py": HEADER + "\ndef g():\n" + _calls(10)},
        {("c.py", 4): "new"},
    ),
    "two blocks written alike": (
        {"a.py": HEADER},
        {"c.py": HEADER + _lines("n", 10), "d.py": HEADER + _lines("n", 10)},
        {("c.py", 3): "new", ("d.py", 3): "new"},
    ),
    "code already copied, moved and lightly edited": (
        {"a.py": HEADER + S12, "b.py": HEADER + S12},
        {"a.py": None, "e.py": HEADER + S12.replace("s_5 =", "q_5 =")},
        {("e.py", 3): "held", ("b.py", 3): "held"},
    ),
    "code already copied, rewritten in most of its lines": (
        {"a.py": HEADER + S12, "b.py": HEADER + S12},
        {
            "a.py": HEADER
            + _lines("r", 10)
            + "s_10 = common.compute(10)\ns_11 = common.compute(11)\n"
        },
        {("a.py", 3): "new", ("b.py", 3): "held"},
    ),
    "a near copy made exact": (
        {
            "a.py": HEADER + _lines("s", 10),
            "b.py": HEADER
            + _lines("s", 7)
            + "s_7 = common.other(7)\ns_8 = common.compute(8)\ns_9 = common.compute(9)\n",
        },
        {"b.py": HEADER + _lines("s", 10)},
        {("b.py", 3): "new"},
    ),
    "a near copy made exact by lengthening a copy already there": (
        {
            "a.py": HEADER + _lines("s", 10),
            "b.py": HEADER + _lines("s", 8) + "s_8 = common.other(8)\n",
        },
        {"b.py": HEADER + _lines("s", 9)},
        {("a.py", 3): "held", ("b.py", 3): "new"},
    ),
    # The cases that need the real bundle.
    "a function copied whole with a long body": (
        {"a.py": HEADER + "\ndef f(x):\n" + _calls(20) + "    return x\n"},
        {"c.py": HEADER + "\ndef g(y):\n" + _calls(20) + "    return y\n"},
        {("c.py", 4): "new"},
    ),
    "a run copied from inside a branch": (
        {"a.py": HEADER + "if common.other(0):\n" + _lines("s", 9, indent="    ")},
        {"c.py": HEADER + _lines("s", 9)},
        {("c.py", 3): "new"},
    ),
}


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
@pytest.mark.parametrize("case", sorted(CASES))
def test_each_copy_takes_its_standing(
    make_adopter_repo: MakeAdopterRepo, environment: Path, case: str
) -> None:
    base, head, standings = CASES[case]
    repo = _project(make_adopter_repo, base)
    repo.write(head)
    code, document = _checked(repo, environment)
    assert _others(document) == []
    assert _copies(document) == standings
    assert code == (1 if "new" in standings.values() else 0)


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_copy_the_change_excepts_carries_no_finding_and_its_exception_is_reported(
    make_adopter_repo: MakeAdopterRepo, environment: Path
) -> None:
    repo = _project(make_adopter_repo, {"a.py": HEADER + S12})
    excepted = S12.replace("s_0 = common.compute(0)\n", f"s_0 = common.compute(0)  {ALLOW}\n")
    repo.write({"c.py": HEADER + excepted})
    code, document = _checked(repo, environment)
    assert (code, _copies(document), _others(document)) == (0, {}, [])
    reported = [(f["file"], f["message"]) for f in document["findings"] if f["rule"] == "exception"]
    assert reported == [("c.py", "`# floor: allow: duplicate-code`: the parsers stay apart")]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path", "uv_on_path")
def test_a_change_to_the_environment_holds_what_it_newly_finds_in_old_code(
    make_adopter_repo: MakeAdopterRepo, environment: Path
) -> None:
    repo = _project(make_adopter_repo, {"a.py": HEADER + S12, "b.py": HEADER + _lines("s", 6)})
    repo.write(
        {"pyproject.toml": EXTENDS + "\n[tool.software-engineering-python]\nduplicate-run = 6\n"}
    )
    code, document = _checked(repo, environment)
    assert _copies(document) == {("a.py", 3): "held", ("b.py", 3): "held"}
    assert code == 0


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path", "uv_on_path")
def test_a_higher_number_is_a_loosening_that_needs_its_reason(
    make_adopter_repo: MakeAdopterRepo, environment: Path
) -> None:
    repo = _project(make_adopter_repo, {"a.py": HEADER + S12})
    raised = EXTENDS + "\n[tool.software-engineering-python]\nduplicate-run = 20\n"
    repo.write({"pyproject.toml": raised, "c.py": HEADER + S12})
    code, document = _checked(repo, environment)
    assert code == 1
    assert _copies(document) == {}
    assert [
        (f["rule"], f["standing"]) for f in document["findings"] if f["rule"] == "no-reason"
    ] == [("no-reason", "new")]
    reason = "bundle: python\n    tool: finder\n    setting: duplicate-run\n    reason: generated"
    repo.write({FLOOR: f"schema_version: 1\nloosenings:\n  - {reason}\n"})
    code, document = _checked(repo, environment)
    assert code == 0, _others(document)
    (reported,) = [f for f in document["findings"] if f["rule"] == "loosening"]
    assert reported["message"].endswith(": generated")


#: Nine statements, each spread over three lines, and as ruff's formatter writes them.
SPREAD = "".join(f"u_{n} = common.compute(\n    {n}\n)\n" for n in range(9))
JOINED = "".join(f"u_{n} = common.compute({n})\n" for n in range(9))


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_an_old_copy_the_change_reformats_stays_held(
    make_adopter_repo: MakeAdopterRepo, environment: Path
) -> None:
    """The base holds an old pair in a layout ruff writes otherwise; the change touches one
    file of it and formats it, which the floor demands. Its lines are new as text, and the
    real formatter, asked for the base, shows they are old."""
    repo = _project(
        make_adopter_repo, {"a.py": HEADER + "z = 0\n" + SPREAD, "b.py": HEADER + SPREAD}
    )
    repo.write({"a.py": HEADER + "z = 1\n" + JOINED})
    code, document = _checked(repo, environment)
    assert _copies(document) == {("a.py", 4): "held", ("b.py", 3): "held"}
    assert [f for f in _others(document) if f[2] == "a.py"] == []
    assert code == 0


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
@pytest.mark.parametrize("through", ["the same file", "another file"])
def test_an_exception_holds_where_another_stretch_moves_its_blocks_first_line(
    make_adopter_repo: MakeAdopterRepo, environment: Path, through: str
) -> None:
    """The excepted block's form sits on its first line. The change adds a stretch alike
    other code that overlaps the block and reaches before the form, so the block's first
    line moves above it: in the same file, by lines added above the block, alike old code
    elsewhere, which the exception takes in; through another file, by a new file whose
    copy starts before the block, which alone fails."""
    excepted = S12.replace("s_0 = common.compute(0)\n", f"s_0 = common.compute(0)  {ALLOW}\n")
    before = "".join(f"w_{n} = common.other({n})\n" for n in range(8))
    if through == "the same file":
        # d.py at the base holds the lines the change writes above the form, with the
        # first six statements of the excepted block after them: alike nothing yet.
        base = {
            "a.py": HEADER + excepted,
            "b.py": HEADER + S12,
            "d.py": HEADER + before + _lines("s", 6),
        }
        head: dict[str, str] = {"a.py": HEADER + before + excepted}
        standings = {("b.py", 3): "held"}
    else:
        base = {"a.py": HEADER + before + excepted, "b.py": HEADER + S12}
        tail = "".join(f"w_{n} = common.other({n})\n" for n in range(4, 8))
        head = {"c.py": HEADER + tail + _lines("s", 6)}
        standings = {("b.py", 3): "held", ("c.py", 3): "new"}
    repo = _project(make_adopter_repo, base)
    repo.write(head)
    code, document = _checked(repo, environment)
    assert _others(document) == []
    assert _copies(document) == standings
    reported = [f["file"] for f in document["findings"] if f["rule"] == "exception"]
    assert reported == ["a.py"]
    assert code == (1 if "new" in standings.values() else 0)
