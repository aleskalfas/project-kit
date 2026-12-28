"""A looking run through the run command, `pkit agents run --look` (ADR-126).

- the agent looks in a fresh folder of the run root that holds copies of the files handed
  over, each under the name given, and nothing else; the folder is gone once the run ends;
- the command answers with what the agent saw, or with why that is withheld, and then
  exits 1;
- a file that is not a regular file, a folder that cannot be made, a definition that
  grants another tool and a caller's lock that another run holds each refuse the run, and
  the harness never starts;
- a runner that says nothing of withholding gives no answer;
- the command's usage errors.

The runner is the claude-code adapter's. A made harness on the PATH stands in for
`claude`: no real agent starts. What the runner holds the run to, and each departure that
withholds an answer, are `tests/test_claude_code_looking_run.py`'s.
"""

from __future__ import annotations

import fcntl
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner, Result

from project_kit import agent_confinement, agent_runs
from project_kit import recorded_processes as rp
from project_kit.cli import main
from tests import looking_harness as made
from tests.adopter_repo import MakeAdopterRepo
from tests.test_agent_runs import _drop_claude_code_runner, _register, _ship_agent

AGENT = "looker"
PICTURE = b"\x89PNG a gauge"


@dataclass
class Project:
    root: Path
    harness: Path
    state: Path
    picture: Path

    def look(self, *options: str) -> Result:
        """`pkit agents run` on the picture, or with *options* in place of it."""
        given = options or ("--look", f"picture.png={self.picture}")
        return CliRunner().invoke(
            main,
            ["agents", "run", AGENT, *given, "--limit", "60", "--json"],
            input="Say what picture.png shows.",
        )

    def left(self) -> list[str]:
        """What lies in the run root."""
        root = self.state / "pkit" / "agent-runs"
        return sorted(entry.name for entry in root.iterdir()) if root.is_dir() else []


def _grant(root: Path, tools: str) -> None:
    """Give the project's looking agent the grant *tools*."""
    _ship_agent(root, AGENT, "Say what you see.")
    source = root / ".pkit" / "agents" / "project" / AGENT / f"{AGENT}.md"
    text = source.read_text(encoding="utf-8")
    source.write_text(text.replace("[Read, Grep, Glob]", tools), encoding="utf-8")


@pytest.fixture
def project(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Project:
    root = make_adopter_repo(root=tmp_path / "project").root
    _grant(root, "[Read]")
    harness, state = tmp_path / "harness-bin", tmp_path / "state"
    made.make(harness)
    monkeypatch.setenv("PATH", f"{harness}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("XDG_STATE_HOME", str(state))
    monkeypatch.delenv(agent_runs.MARKER_ENV, raising=False)
    # The test's state folder lies in the system's temp folder, where a run root never does.
    monkeypatch.setattr(agent_confinement, "temp_folders", list)
    picture = tmp_path / "from-the-web.png"
    picture.write_bytes(PICTURE)
    monkeypatch.chdir(root)
    return Project(root, harness, state, picture)


def _answer(result: Result, exit_code: int) -> dict[str, Any]:
    assert result.exit_code == exit_code, result.output
    return json.loads(result.stdout)


def test_the_agent_looks_at_copies_in_a_fresh_folder_that_is_then_gone(
    project: Project, tmp_path: Path
) -> None:
    words = tmp_path / "words.txt"
    words.write_text("Beside it: the gauge of an espresso machine", encoding="utf-8")
    answer = _answer(
        project.look("--look", f"picture.png={project.picture}", "--look", f"words.txt={words}"),
        0,
    )
    assert (answer["ending"], answer["output"], answer["withheld"]) == ("finished", made.SAW, None)
    assert (answer["confined"], answer["check"], answer["files"]) == (False, None, None)
    seen = made.record(project.harness)
    assert seen["held"] == {
        "picture.png": PICTURE.decode("latin-1"),
        "words.txt": "Beside it: the gauge of an espresso machine",
    }
    looked_in = Path(seen["folder"])
    assert looked_in.parent.parent == project.state.resolve() / "pkit" / "agent-runs"
    assert made.flag(seen, "--tools") == "Read"
    assert project.left() == []
    assert project.picture.read_bytes() == PICTURE


def test_a_run_that_opened_something_else_answers_why_and_no_word_of_the_agents(
    project: Project,
) -> None:
    """The call was refused by the harness, and the answer is withheld all the same."""
    outside = "{folder}/../process"
    made.make(
        project.harness,
        (
            made.START,
            made.call("{folder}/picture.png"),
            made.ran(),
            made.call(outside, "t-2"),
            *made.refused("t-2"),
            made.end(made.denial(outside, "t-2")),
        ),
    )
    answer = _answer(project.look(), 1)
    assert (answer["ending"], answer["exit_code"], answer["output"]) == ("finished", 0, "")
    assert answer["withheld"] == "a call named a path outside the run's folder"
    assert [call["tool"] for call in answer["refused_calls"]] == ["Read"]
    assert project.left() == []


def test_a_run_that_opened_no_file_handed_over_answers_why(project: Project) -> None:
    made.make(project.harness, (made.START, made.end()))
    answer = _answer(project.look(), 1)
    assert (answer["output"], answer["withheld"]) == (
        "",
        "no call opened a file that was handed over",
    )


def test_a_harness_that_starts_with_another_tool_is_ended_and_nothing_is_answered(
    project: Project,
) -> None:
    started = {**made.START, "tools": ["Read", "Bash"]}
    made.make(project.harness, (started, "SLEEP 60", *made.CLEAN[1:]))
    answer = _answer(project.look(), 1)
    assert (answer["ending"], answer["output"]) == ("refused", "")
    assert "tools outside the run's: Bash" in answer["reason"]
    assert project.left() == []


def test_without_json_a_withheld_answer_is_told_beside_the_output(project: Project) -> None:
    made.make(project.harness, (made.START, made.end()))
    look = ["--look", f"picture.png={project.picture}"]
    result = CliRunner().invoke(
        main, ["agents", "run", AGENT, *look, "--limit", "60"], input="Look."
    )
    assert (result.exit_code, result.stdout) == (1, "")
    assert "its answer withheld: no call opened a file that was handed over" in result.stderr


# --- what refuses the run --------------------------------------------------------------


def test_a_file_that_is_not_a_regular_file_refuses_the_run(
    project: Project, tmp_path: Path
) -> None:
    """A link is not followed, and a pipe is not waited on."""
    link, pipe = tmp_path / "link.png", tmp_path / "pipe"
    link.symlink_to(project.picture)
    os.mkfifo(pipe)
    for path, says in (
        (link, "is a symbolic link"),
        (pipe, "is not a regular file"),
        (tmp_path, "is not a regular file"),
        (tmp_path / "absent.png", "cannot be read"),
    ):
        answer = _answer(project.look("--look", f"picture.png={path}"), 1)
        assert (answer["ending"], answer["output"]) == ("refused", "")
        assert says in answer["reason"]
    assert not made.started(project.harness)
    assert project.left() == []


def test_a_run_folder_that_cannot_be_made_refuses_the_run(project: Project) -> None:
    """As inside a sandbox, where the run root cannot be written (ADR-126 point 1)."""
    project.state.write_text("a file where the state folder would lie", encoding="utf-8")
    answer = _answer(project.look(), 1)
    assert (answer["ending"], answer["refusal_cause"]) == ("refused", "run-folder")
    assert not made.started(project.harness)


@pytest.mark.parametrize("tools", ["[Read, Bash]", "[Grep]"])
def test_an_agent_granted_another_tool_refuses_the_run(project: Project, tools: str) -> None:
    _grant(project.root, tools)
    answer = _answer(project.look(), 1)
    assert answer["ending"] == "refused"
    assert "does not grant exactly one tool" in answer["reason"]
    assert not made.started(project.harness)


def test_a_lock_another_run_holds_refuses_the_look(project: Project, tmp_path: Path) -> None:
    """A look holds its caller's lock as every run does (ADR-125 point 1)."""
    lock = tmp_path / "entry.lock"
    lock.touch()
    other_run, passed = os.open(lock, os.O_RDONLY), os.open(lock, os.O_RDONLY)
    try:
        fcntl.flock(other_run, fcntl.LOCK_EX | fcntl.LOCK_NB)
        os.set_inheritable(passed, True)
        options = ("--look", f"picture.png={project.picture}", "--lock", str(passed))
        answer = _answer(project.look(*options), 1)
    finally:
        os.close(other_run)
        os.close(passed)
    assert answer["ending"] == "refused"
    assert "another run holds it" in answer["reason"]
    assert not made.started(project.harness)
    assert project.left() == []


def test_inside_an_agent_run_it_is_refused(
    project: Project, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(agent_runs.MARKER_ENV, "1")
    answer = _answer(project.look(), 1)
    assert (answer["ending"], answer["reason"]) == ("refused", agent_runs.INSIDE_A_RUN)
    assert answer["check"] is None


@pytest.mark.parametrize("said", [{}, {"withheld": ""}, {"withheld": 7}])
def test_a_runner_with_no_word_on_withholding_gives_no_answer(
    project: Project, said: dict[str, Any]
) -> None:
    _drop_claude_code_runner(project.root)
    told = {"schema_version": 1, "ending": "finished", "exit_code": 0, "output": "seen", **said}
    body = f"import json, sys\nsys.stdin.read()\nprint(json.dumps({told!r}))\n"
    _register(project.root, "adapter", "other-harness", body)
    answer = _answer(project.look(), 1)
    assert (answer["ending"], answer["output"]) == ("no-answer", "")
    assert "did not say whether the answer is withheld" in answer["reason"]


def test_a_killed_runs_folder_goes_with_the_next_look(
    project: Project, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Once the backbone reads its process as ended (ADR-066 point 7)."""
    left = agent_confinement.run_root(project.root) / f"{agent_confinement.RUN_PREFIX}killed"
    left.mkdir()
    (left / agent_confinement.PROCESS_FILE).write_text("a process\n", encoding="utf-8")
    ended = rp.Answer("a process", rp.ENDED, None, "")
    monkeypatch.setattr(rp, "read", lambda names, _asking, _system: [ended for _ in names])
    assert _answer(project.look(), 0)["ending"] == "finished"
    assert project.left() == []


# --- the command's usage ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("options", "says"),
    [
        (["--look", "picture.png"], "is not NAME=FILE"),
        (["--look", "=x"], "is not NAME=FILE"),
        (["--look", "../a.png=x"], "is not a plain file name"),
        (["--look", ".claude=x"], "is not a plain file name"),
        (["--look", "a.png=x", "--look", "A.png=y"], "two files are handed over"),
        (["--look", "a.png=x", "--folder", "."], "--look excludes --folder"),
        (["--look", "a.png=x", "--commit", "0" * 40], "--look excludes --folder"),
        (["--look", "a.png=x", "--clone-remote", "origin"], "--look excludes --folder"),
    ],
)
def test_a_usage_error_of_a_look_exits_2(project: Project, options: list[str], says: str) -> None:
    result = project.look(*options)
    assert result.exit_code == 2, result.output
    assert says in result.output
    assert project.left() == []
