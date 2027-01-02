"""The denies a build's run takes, and the mark each refused call gets (ADR-134 point 3).

project-management's `permissions/runs.yaml` declares them for its `build-task` run, and
`project_kit.build_denies` reads them and judges a call through the permission core's
`refused_calls`. The calls here are ones a builder makes, and nothing runs any of them.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from project_kit import build_denies, run_rules
from project_kit.cli import main
from project_kit.command_runner import registered_commands

REPO = Path(__file__).resolve().parents[1]
BUILD_TASK = "project-management:build-task"

#: The capability's commands that only read. A command in neither this list nor the
#: denies is one nobody judged.
READING_COMMANDS = frozenset(
    {
        "cascade-members",
        "cascade-membership",
        "check-doc-mapping",
        "check-fixers",
        "check-mesh",
        "check-message",
        "check-topology",
        "check-waits",
        "context-workstream",
        "detect-backlog",
        "detect-done",
        "detect-in-progress",
        "detect-review",
        "detect-state",
        "detect-todo",
        "fill-doc-check",
        "gate-checkboxes-ticked",
        "gate-pr-merged",
        "history",
        "list-fixers",
        "list-issues",
        "list-workstreams",
        "parent-active-descendant",
        "pre-check",
        "seats",
        "show-issue",
        "show-ladder",
        "show-members",
        "show-pr",
        "show-tree",
        "show-workstream",
        "validate-issue",
        "validate-pr",
    }
)


@pytest.fixture(name="denies", scope="module")
def _denies() -> build_denies.BuildDenies:
    found = build_denies.read(REPO, BUILD_TASK)
    assert isinstance(found, build_denies.BuildDenies), found
    return found


def _marked(denies: build_denies.BuildDenies, command: str) -> str:
    return build_denies.mark(REPO, denies, "Bash", json.dumps({"command": command}))


@pytest.mark.parametrize(
    "command",
    [
        "git push",
        "git -C . push origin HEAD",
        "uv run pytest && git push",
        "bash -c 'git push'",
        "echo $(git push)",
        "gh issue create --title x",
        "gh -R a/b pr merge 3",
        "gh api repos/a/b/issues",
        "pkit pm move-issue 3 --to done",
        "uv run pkit project-management land-work 3",
        "/usr/local/bin/claude -p hello",
        "uv run pkit agents run critic",
    ],
)
def test_a_call_the_builds_denies_refuse_is_marked_so(
    denies: build_denies.BuildDenies, command: str
) -> None:
    assert _marked(denies, command) == build_denies.REFUSED


@pytest.mark.parametrize(
    "command",
    [
        "git status",
        "git commit -m 'git push comes later'",
        "git stash push",
        "gh pr view 3",
        "pkit pm show-issue 3",
        "pkit agents candidates",
        'git commit -m "$MESSAGE push"',
        "echo 'unterminated",
    ],
)
def test_a_call_none_of_them_refuses_is_marked_so(
    denies: build_denies.BuildDenies, command: str
) -> None:
    assert _marked(denies, command) == build_denies.NOT_REFUSED


@pytest.mark.parametrize(
    "command",
    [
        "git $WHAT push",
        "git push 'unterminated",
        'bash -c "$X; git push"',
        'eval "git push $X"',
        "echo git push | sh",
        "$(echo git) push",
    ],
)
def test_a_call_that_cannot_be_read_and_holds_a_denys_words_cannot_be_told(
    denies: build_denies.BuildDenies, command: str
) -> None:
    assert _marked(denies, command) == build_denies.CANNOT_TELL


@pytest.mark.parametrize("given", ["", "null", "{}", "not json"])
def test_a_shell_call_with_no_input_cannot_be_told(
    denies: build_denies.BuildDenies, given: str
) -> None:
    assert build_denies.mark(REPO, denies, "Bash", given) == build_denies.CANNOT_TELL


def test_a_tool_they_refuse_whole_is_marked_by_its_name(denies: build_denies.BuildDenies) -> None:
    for tool in ("Agent", "Task", "SendMessage"):
        assert build_denies.mark(REPO, denies, tool, "{}") == build_denies.REFUSED
    assert build_denies.mark(REPO, denies, "Write", '{"file_path": "a"}') == (
        build_denies.NOT_REFUSED
    )


def test_judging_that_fails_cannot_be_told(
    denies: build_denies.BuildDenies, tmp_path: Path
) -> None:
    # A head whose permission core holds no such reading, as one before this change.
    assert build_denies.mark(tmp_path, denies, "Bash", '{"command": "ls"}') == (
        build_denies.CANNOT_TELL
    )


def test_a_confined_runs_rules_are_no_working_runs_denies() -> None:
    found = build_denies.read(REPO, "project-management:fix-drift")
    assert isinstance(found, str) and "no exception" in found


def test_a_model_deny_for_every_agent_is_native_too() -> None:
    assert {"command": ["sudo"]} in build_denies.model_denies(REPO, "software-engineer")


def test_every_command_that_writes_is_denied(denies: build_denies.BuildDenies) -> None:
    commands = registered_commands(REPO / ".pkit" / "capabilities" / "project-management")
    writers = {tokens[0] for tokens in commands} - READING_COMMANDS
    native = {tuple(rule["command"]) for rule in denies.native() if "command" in rule}
    for alias in ("pm", "project-management"):
        denied = {words[2] for words in native if words[:2] == ("pkit", alias)}
        assert denied == writers


def test_agents_rules_shows_a_working_runs_denies(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(REPO)
    shown = CliRunner().invoke(main, ["agents", "rules", BUILD_TASK, "--json"])
    assert shown.exit_code == 0, shown.output
    document = json.loads(shown.output)
    assert document["form"] == "working"
    assert {"command": ["git", "push"]} in document["deny"]
    assert document["allow"] == []
    human = CliRunner().invoke(main, ["agents", "rules", BUILD_TASK])
    assert "what the project's own permission rules allow" in human.output
    assert [run for run in run_rules.declared_runs(REPO) if run.command == "build-task"]
