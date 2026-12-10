"""software-engineering-python's checks on comments (#3716; software-engineering-python
DEC-001 points 6 and 12).

- **The caps, in the counter,** in this process: one finding for each line a comment block
  counts past its cap and each paragraph of a docstring past its cap, the comments that
  open a file, and the lines of a form of suppression and its reason, which count toward no
  block.
- **The check as a process** over an adopter with the Python capability installed: a block
  or a docstring the change adds over its cap, or grows past it or further past it, fails,
  and one the base already had over it is held while it does not grow; code left commented
  out and a TODO with no issue fail, and the bundle's own form alone on its line is no code.
"""

from __future__ import annotations

import textwrap
from pathlib import Path
from typing import Any

import pytest

from project_kit import default_branch as db
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.in_process import load
from tests.software_engineering_floor_support import EXTENDS, python_environment, run_check

CAPABILITIES = ("project-management", "software-engineering", "software-engineering-python")
PROCESS = (
    "the floor's check runs its bundles through `pkit connections run`, which starts the "
    "bundle's command with the input on its standard input, which the in-process start "
    "does not model"
)
CAPS = {"comment-lines": 3, "docstring-paragraphs": 1}


@pytest.fixture(autouse=True)
def no_check_base_or_head(monkeypatch: pytest.MonkeyPatch) -> None:
    """A base or head a pipeline names must not decide what these repositories answer."""
    monkeypatch.delenv(db.CHECK_BASE_ENV, raising=False)
    monkeypatch.delenv(db.CHECK_HEAD_ENV, raising=False)


# --- the caps, in the counter ------------------------------------------------------------------


def _capped(source: str, path: str = "m.py", caps: dict[str, int] | None = None) -> list[Any]:
    """The counter's findings on the caps for `source`, each as (rule, line, value, item)."""
    (counter,) = load("software-engineering-python", "counter.py")
    counted = counter.count_file(
        path, textwrap.dedent(source), [], [], CAPS if caps is None else caps
    )
    return [
        (f["rule"], f["line"], f["value"], f.get("item"))
        for f in counted["findings"]
        if f["rule"] in CAPS
    ]


def test_each_line_past_a_blocks_cap_is_a_finding_and_a_files_opening_comments_none() -> None:
    source = """\
        #!/usr/bin/env python3
        # Copyright 2026 Someone
        # Licensed under the terms the LICENSE file gives,
        # with no warranty of any kind.
        import os

        # one
        # two
        # three
        x = os.sep

        # one
        # two

        # three
        y = 1  # a comment after code is in no block

        # one
        # two
        # three
        # four
        z = 2
    """
    assert _capped(source) == [("comment-lines", 21, 4, None)]
    (counter,) = load("software-engineering-python", "counter.py")
    counted = counter.count_file("m.py", textwrap.dedent(source), [], [], CAPS)["findings"]
    assert [
        (f["tool"], f["measure"], f["limit"], f["value"])
        for f in counted
        if f["rule"] == "comment-lines"
    ] == [("counter", "comment-lines", 3, 4)]


def test_a_suppressions_form_and_its_reason_count_toward_no_block() -> None:
    held = """\
        x = 1
        # Why the table below is laid out by hand: each row is a column of the report,
        # and the columns line up with the report's header,
        # so a reader checks a row against the header at a glance.
        # floor: allow[file-lines]  # the parser is one table
        # The formatter would fold the rows into one line.
        # fmt: off
        # The generated rows defeat pyright's inference.
        # pyright: basic
        y = 2
    """
    assert _capped(held) == []
    as_prose = held.replace("# floor: allow[file-lines]  # the parser is one table", "# more")
    assert _capped(as_prose) == [("comment-lines", 5, 4, None)]


def test_each_paragraph_of_a_docstring_past_its_cap_is_a_finding_of_its_owner() -> None:
    source = '''\
        """The module.

        It says more.
        """


        def short():
            """One paragraph, however many lines it runs to,
            since no blank line splits it."""


        class Holder:
            """The holder.

            Two paragraphs.

            Three.
            """

            def method(self):
                """One."""

                def inner():
                    """First.

                    Second.
                    """
    '''
    assert sorted(_capped(source)) == [
        ("docstring-paragraphs", 3, 2, "m.py"),
        ("docstring-paragraphs", 15, 3, "Holder"),
        ("docstring-paragraphs", 17, 3, "Holder"),
        ("docstring-paragraphs", 26, 2, "Holder.method.inner"),
    ]


def test_a_stub_and_a_cap_the_command_gives_no_number_hold_nothing() -> None:
    source = '''\
        def f():
            """One.

            Two.
            """
            # one
            # two
            # three
            # four
    '''
    assert _capped(source, path="m.pyi") == []
    assert _capped(source, caps={}) == []
    assert _capped(source, caps={"comment-lines": 3}) == [("comment-lines", 9, 4, None)]


# --- the check as a process --------------------------------------------------------------------


@pytest.fixture
def environment(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return python_environment(tmp_path_factory.mktemp("environment"))


def _project(make_adopter_repo: MakeAdopterRepo, files: dict[str, str]) -> AdopterRepo:
    """An adopter with the Python capability, its base committed with `files` and a
    `pyproject.toml` that extends the bundle's settings for ruff and pyright."""
    repo = make_adopter_repo(capabilities=CAPABILITIES)
    repo.write({"pyproject.toml": EXTENDS, **files})
    repo.commit("base", files=None)
    return repo


def _judged(document: dict[str, Any], *rules: str) -> list[tuple[Any, ...]]:
    """The findings of `rules`, each as (rule, file, line, standing), in order."""
    return sorted(
        (f["rule"], f["file"], f["line"], f["standing"])
        for f in document["findings"]
        if f["rule"] in rules
    )


def _comment(word: str, lines: int) -> str:
    return "".join(f"# a {word}, line {n}\n" for n in range(lines))


def _docstring(paragraphs: int) -> str:
    body = "\n\n    ".join(f"Paragraph {n}." for n in range(paragraphs))
    return f'    """{body}\n    """\n'


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_block_or_docstring_the_change_adds_or_grows_past_its_cap_fails_and_the_bases_is_held(
    make_adopter_repo: MakeAdopterRepo, environment: Path
) -> None:
    old = "x = 1\n\n" + _comment("note", 5) + "y = 2\n\n" + _comment("remark", 2) + "z = 3\n"
    old += "\n\ndef f():\n" + _docstring(2) + "    return 1\n"
    repo = _project(make_adopter_repo, {"src/a.py": old})
    grown = old.replace(_comment("remark", 2), _comment("remark", 3))
    repo.write({"src/a.py": grown})
    code, document, _ = run_check(repo, environment=environment)
    assert code == 0, [f for f in document["findings"] if f["standing"] == "new"]
    assert _judged(document, *CAPS) == [
        ("comment-lines", "src/a.py", 6, "held"),
        ("comment-lines", "src/a.py", 7, "held"),
        ("docstring-paragraphs", "src/a.py", 19, "held"),
    ]
    repo.write({"src/a.py": old.replace(_comment("remark", 2), _comment("remark", 4))})
    code, document, _ = run_check(repo, environment=environment)
    assert code == 1
    assert _judged(document, "comment-lines") == [
        ("comment-lines", "src/a.py", 6, "held"),
        ("comment-lines", "src/a.py", 7, "held"),
        ("comment-lines", "src/a.py", 13, "new"),
    ]
    repo.write({"src/a.py": old.replace(_comment("note", 5), _comment("note", 6))})
    code, document, _ = run_check(repo, environment=environment)
    assert code == 1
    assert [s for *_, s in _judged(document, "comment-lines")].count("new") == 1
    repo.write({"src/a.py": old.replace(_docstring(2), _docstring(3))})
    code, document, _ = run_check(repo, environment=environment)
    assert code == 1
    assert [s for *_, s in _judged(document, "docstring-paragraphs")].count("new") == 1
    added = old + "\n\ndef g():\n" + _docstring(2) + "    return 2\n"
    repo.write({"src/a.py": added})
    code, document, _ = run_check(repo, environment=environment)
    assert code == 1
    assert [s for *_, s in _judged(document, "docstring-paragraphs")] == ["held", "new"]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_code_left_commented_out_and_a_todo_with_no_issue_fail_and_a_form_is_no_code(
    make_adopter_repo: MakeAdopterRepo, environment: Path
) -> None:
    repo = _project(make_adopter_repo, {"src/a.py": "x = 1\n"})
    repo.write(
        {
            "src/a.py": (
                "# floor: allow[file-lines]  # the table of codes is one list\n"
                "x = 1\n"
                "# y = compute(x)\n"
                "# TODO: handle an empty table\n"
                "# TODO: handle a missing table (#12)\n"
            )
        }
    )
    code, document, _ = run_check(repo, environment=environment)
    assert code == 1
    assert _judged(document, "ERA001", "TD003") == [
        ("ERA001", "src/a.py", 3, "new"),
        ("TD003", "src/a.py", 4, "new"),
    ]
