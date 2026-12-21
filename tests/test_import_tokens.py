"""A harness's import token in the text of a rules file (ADR-076 points 1 and 5;
ADR-123 point 5; #2352).

- in a loaded set's body it is an error, outside code and comments, by the prefixes the
  registered adapters declare;
- in the project's plain rules file it is a warning, which names the line and what the
  import costs an unattended run.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner

from project_kit import rule_sets as rs
from project_kit.cli import main
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.test_loaded_rules import incubated, kinds, loaded_set

REPO = Path(__file__).resolve().parents[1]
Kind = rs.RuleSetFindingKind
PROJECT = ".pkit/rules/project.md"


@pytest.fixture
def adopter(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    return make_adopter_repo()


# --- an import token in a loaded set (ADR-076 point 1) -----------------------------------


def test_an_import_token_outside_code_is_refused(adopter: AdopterRepo) -> None:
    text = loaded_set("alpha", "ALPHA").replace("The statement.", "Ask @someone first.")
    incubated(adopter, "alpha", text)
    (finding,) = kinds(adopter, Kind.LOADED_IMPORT_TOKEN)
    assert "'@someone'" in finding.message


@pytest.mark.parametrize(
    "written",
    ["Read `@.pkit/rules/core.md` first.", "Write to name@example.com.", "<!-- @hidden -->"],
)
def test_code_an_address_and_a_comment_are_no_import_token(
    adopter: AdopterRepo, written: str
) -> None:
    incubated(adopter, "alpha", loaded_set("alpha", "ALPHA").replace("The statement.", written))
    assert kinds(adopter, Kind.LOADED_IMPORT_TOKEN) == []


def test_with_no_declared_prefix_nothing_is_refused(adopter: AdopterRepo) -> None:
    text = loaded_set("alpha", "ALPHA").replace("The statement.", "Ask @someone first.")
    incubated(adopter, "alpha", text)
    package = adopter.root / ".pkit/adapters/claude-code/package.yaml"
    package.write_text(
        package.read_text(encoding="utf-8").replace("loaded_rules:", "unrelated_rules:"),
        encoding="utf-8",
    )
    assert kinds(adopter, Kind.LOADED_IMPORT_TOKEN) == []


def test_core_s_set_holds_no_import_token() -> None:
    assert [
        f for f in rs.validate_rule_sets(REPO).findings if f.kind is Kind.LOADED_IMPORT_TOKEN
    ] == []


# --- one in the project's plain rules file (ADR-123 point 5) -----------------------------


def test_an_import_in_the_plain_file_is_a_warning_naming_its_line(adopter: AdopterRepo) -> None:
    adopter.write({PROJECT: "Rules.\n\nSee @.pkit/rules/more.md too.\n"})
    (finding,) = kinds(adopter, Kind.PLAIN_FILE_IMPORT)
    assert (finding.location, finding.severity) == (PROJECT, rs.Severity.WARNING)
    assert finding.message.startswith("line 3 holds '@.pkit/rules/more.md' outside code")
    assert "Put it in backticks" in finding.message


@pytest.mark.parametrize("written", ["Read `@.pkit/rules/more.md`.", "", None])
def test_a_plain_file_with_no_import_outside_code_gives_none(
    adopter: AdopterRepo, written: str | None
) -> None:
    adopter.write({PROJECT: written})
    assert kinds(adopter, Kind.PLAIN_FILE_IMPORT) == []


def test_a_plain_file_that_is_not_utf_8_gives_none(adopter: AdopterRepo) -> None:
    (adopter.root / PROJECT).write_bytes(b"\xff @.pkit/rules/more.md\n")
    assert kinds(adopter, Kind.PLAIN_FILE_IMPORT) == []


def test_pkit_validate_prints_the_warning(
    adopter: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    adopter.write({PROJECT: "@.pkit/rules/more.md\n"})
    monkeypatch.chdir(adopter.root)
    printed = CliRunner().invoke(main, ["validate"]).output
    assert "holds '@.pkit/rules/more.md' outside code" in printed
