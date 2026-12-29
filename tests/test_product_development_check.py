"""`pkit product check` (DEC-002 point 11), the `product-development:check` member of `pkit
validate`: it answers cleanly where no location exists, reports only what the core's data validation
cannot see, each as an error, and a write that would add such an error is refused."""

from __future__ import annotations

import io
import json
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from project_kit.cli import main
from tests.adopter_repo import MakeAdopterRepo
from tests.in_process import run_main
from tests.product_development_library import load_named
from tests.product_development_world import (
    CONFIG,
    DAY,
    LIB,
    PRINCIPLES,
    SCRIPT,
    WORDS,
    World,
    read,
    study,
    world,
    write,
)

(check_script,) = load_named("check.py")

FIRST = "habits-lab--pri-001"
FIRST_FILE = f"{PRINCIPLES}/{FIRST}.yaml"
FIRST_RESEARCH = f"{PRINCIPLES}/{FIRST}.research.yaml"


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return world(tmp_path, monkeypatch)


def checked(here: World) -> tuple[int, dict[str, object]]:
    """The check's exit without `--json`, and its findings document."""
    plain = run_main(check_script, cwd=here.root)
    document = json.loads(run_main(check_script, "--json", cwd=here.root).stdout)
    return plain.returncode, document


def labels(document: dict[str, object]) -> list[tuple[str, str]]:
    found = document["findings"]
    assert isinstance(found, list)
    return [(str(f["label"]), str(f["location"])) for f in found]


def judged(here: World) -> None:
    here.first_principle()
    study(here.root, "streak-study")
    done = here.run("judge_study", FIRST, "streak-study", "applies", "--person-decided")
    assert done.code == 0, done.err


def test_with_no_location_the_check_answers_with_no_finding(here: World) -> None:
    code, document = checked(here)
    assert code == 0
    assert document["findings"] == []
    assert "0 principles in `product-development`" in str(document["summary"])


def test_files_the_commands_wrote_break_nothing(here: World) -> None:
    judged(here)
    code, document = checked(here)
    assert code == 0
    assert document["findings"] == []
    assert "1 principle in `product-development` (recorded)" in str(document["summary"])


def test_a_principle_whose_file_is_named_other_than_its_id_is_an_error(here: World) -> None:
    here.first_principle()
    (here.root / FIRST_FILE).rename(here.root / f"{PRINCIPLES}/streaks.yaml")
    code, document = checked(here)
    assert code == 1
    assert labels(document) == [("name", f"{PRINCIPLES}/streaks.yaml")]


def test_a_research_file_named_other_than_its_principle_is_an_error(here: World) -> None:
    judged(here)
    (here.root / FIRST_RESEARCH).rename(here.root / f"{PRINCIPLES}/other.research.yaml")
    code, document = checked(here)
    assert code == 1
    assert labels(document) == [("name", f"{PRINCIPLES}/other.research.yaml")]


def test_a_study_the_folders_evidence_file_does_not_hold_is_an_error(here: World) -> None:
    judged(here)
    research = read(here.root, FIRST_RESEARCH)
    research["studies"][0]["study"] = "gone-study"
    write(here.root, FIRST_RESEARCH, research)
    code, document = checked(here)
    assert code == 1
    assert labels(document) == [("study", f"{FIRST_RESEARCH}#/studies/0/study")]


def test_a_file_of_the_capabilitys_data_outside_the_location_is_an_error(here: World) -> None:
    here.first_principle()
    shutil.copy(here.root / FIRST_FILE, here.root / "elsewhere.yaml")
    code, document = checked(here)
    assert code == 1
    assert labels(document) == [("outside", "elsewhere.yaml")]


def test_a_research_file_where_the_location_holds_no_principle_is_an_error(here: World) -> None:
    judged(here)
    (here.root / FIRST_FILE).unlink()
    code, document = checked(here)
    assert code == 1
    assert labels(document) == [("serves", f"{FIRST_RESEARCH}#/principle")]


def test_a_configuration_that_cannot_be_read_is_an_error(here: World) -> None:
    write(
        here.root, CONFIG, {"pkit_schema": "product-development:config", "origin": "Not An Origin"}
    )
    code, document = checked(here)
    assert code == 1
    assert labels(document) == [("config", CONFIG)]


def test_a_write_that_would_add_an_error_is_refused_and_one_already_there_is_left(
    here: World,
) -> None:
    here.first_principle()
    (here.root / FIRST_FILE).rename(here.root / f"{PRINCIPLES}/streaks.yaml")
    done = here.run("new_principle", *WORDS)
    assert done.code == 0, done.err
    assert "Already in the files, and left as they were: 1 error" in done.out
    assert "[name]" in done.out


def test_an_error_of_the_data_validation_already_in_the_files_is_named_and_left(
    here: World,
) -> None:
    judged(here)
    research = read(here.root, FIRST_RESEARCH)
    research["principle"] = "[principle:habits-lab--pri-009]"
    write(here.root, FIRST_RESEARCH, research)
    done = here.run("new_principle", *WORDS)
    assert done.code == 0, done.err
    assert "Already in the files, and left as they were: 2 errors" in done.out
    assert "[data]" in done.out


def test_a_write_the_data_validation_would_fail_is_refused_and_writes_nothing(here: World) -> None:
    here.first_principle()
    acting, writes = LIB["acting"], LIB["writes"]
    files = writes.Files(here.root, writes.for_writing(here.root))
    files.put(
        f"{PRINCIPLES}/habits-lab--pri-002.yaml",
        {
            "pkit_schema": "product-development:principle",
            "schema_version": 1,
            "id": "habits-lab--pri-002",
        },
    )
    ctx = acting.Context(
        root=here.root,
        on=None,
        terminal=False,
        ask=lambda _: False,
        out=None,
        err=None,
        whom=lambda: None,
        check=LIB["running"].whole_check,
    )
    with pytest.raises(writes.Refused, match="the write would add 4 errors"):
        acting.content(ctx, files, "never said")
    assert not (here.root / f"{PRINCIPLES}/habits-lab--pri-002.yaml").exists()


def test_a_write_without_the_check_is_refused(here: World) -> None:
    """What a command runs with holds the check, and no default stands in for it, so one that lacks
    it stops before anything is written, though the write is sound."""
    here.first_principle()
    acting, writes = LIB["acting"], LIB["writes"]
    second = f"{PRINCIPLES}/habits-lab--pri-002.yaml"
    files = writes.Files(here.root, writes.for_writing(here.root))
    files.put(second, {**read(here.root, FIRST_FILE), "id": "habits-lab--pri-002"})
    runs_with = {
        "root": here.root,
        "on": DAY,
        "terminal": False,
        "ask": lambda _: False,
        "out": io.StringIO(),
        "err": io.StringIO(),
        "whom": lambda: None,
    }
    with pytest.raises(TypeError, match="check"):
        acting.content(acting.Context(**runs_with), files, "never said")
    assert not (here.root / second).exists()
    whole = acting.Context(**runs_with, check=LIB["running"].whole_check)
    acting.content(whole, files, "said")
    assert (here.root / second).is_file()


def test_a_command_holds_its_write_to_the_whole_check_from_its_start(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    here.first_principle()
    checks, finding = LIB["checks"], LIB["findings"].Finding
    second = f"{PRINCIPLES}/habits-lab--pri-002.yaml"
    whole = checks.check

    def finds_the_second_broken(root: Path) -> Any:
        report = whole(root)
        if (root / second).is_file():
            report.findings.append(finding("error", second, "a second principle", "second"))
        return report

    monkeypatch.setattr(checks, "check", finds_the_second_broken)
    done = run_main(SCRIPT["new_principle"], *WORDS, cwd=here.root)
    assert done.returncode == 1, done.stderr
    assert "the write would add 1 error" in done.stderr
    assert "a second principle" in done.stderr
    assert not (here.root / second).exists()


@pytest.mark.process(
    "the validator's end-to-end test: `pkit validate` finds the `product-development:check` "
    "member, starts its script as a process of its own and reads its document and its exit"
)
def test_it_is_the_check_member_of_pkit_validate(
    make_adopter_repo: MakeAdopterRepo, pkit_on_path: Path
) -> None:
    repo = make_adopter_repo(capabilities=("evidence", "product-development"))
    script = repo.root / ".pkit/capabilities/product-development/scripts/check.py"
    body = script.read_text(encoding="utf-8").split("\n", 1)[1]
    script.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    only = ["--color", "never", "validate", "--only", "product-development:check"]
    result = CliRunner().invoke(main, only)
    assert result.exit_code == 0, result.output
    assert "product-development:check" in result.output
    principle = repo.root / "product-development/principles/streaks.yaml"
    principle.parent.mkdir(parents=True)
    principle.write_text(
        "pkit_schema: product-development:principle\nschema_version: 1\nid: habits-lab--pri-001\n"
        "title: t\nstatement: s\nfield: f\nmechanism: m\n",
        encoding="utf-8",
    )
    result = CliRunner().invoke(main, only)
    assert result.exit_code == 1, result.output
    assert "name" in result.output
