"""The looking form of the Claude Code adapter's agent runner (ADR-132 points 1 to 4).

- it starts the harness in the folder with one tool, the confined form's settings without
  the sandbox and its environment without what a shell uses, the restricted mode, and the
  checked definition, carrying no operational rules;
- it starts on a release nobody tested;
- a request, a definition or a settings file it cannot hold refuses the run, and the
  harness never starts;
- a start report that departs ends the run at once;
- a call of another tool or outside the folder, a report the runner cannot read, and a run
  that opened no file handed over each withhold the answer, told in no word of the agent's.

A made harness on a PATH the test builds stands in for `claude`: no real agent starts.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests import looking_harness as made
from tests.test_claude_code_confined_run import (
    BUILT_IN_2_1_353,
    IDENTITY_RESOLVER,
    RUNNER,
    _copy_tool_access,
    _load,
    _script,
)

LOOKER = """---
name: looker
description: Looks at one picture.
{access}
---

Say what you see.
"""


@dataclass
class Scene:
    """A project's tree, the run's folder with a picture in it, and the harness's."""

    tree: Path
    folder: Path
    harness: Path
    home: Path

    def agent(self, access: str) -> None:
        source = self.tree / ".pkit" / "agents" / "project" / "looker" / "looker.md"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(LOOKER.format(access=access), encoding="utf-8")

    def request(self, **looking: Any) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "agent": "looker",
            "brief": "Open picture.png and say what it shows.",
            "limit_seconds": 30,
            "effort": None,
            "looking": {"folder": str(self.folder), "files": ["picture.png"], **looking},
        }

    def env(self) -> dict[str, str]:
        return {
            "PATH": f"{self.harness}{os.pathsep}{os.environ.get('PATH', '')}",
            "HOME": str(self.home),
            "USER": "someone",
            "LC_ALL": "C.UTF-8",
            "ANTHROPIC_API_KEY": "a-key",
            "HTTPS_PROXY": "http://proxy:3128",
            "CLAUDE_CONFIG_DIR": str(self.home / "elsewhere"),
            "TMPDIR": "/elsewhere",
            "PKIT_OFFLINE": "1",
            "PKIT_COMMAND_DEADLINE": "9999999999.0",
            "A_PERSONS_SECRET": "s",
        }


@pytest.fixture
def runner() -> ModuleType:
    return _load(RUNNER, "claude_code_looking_runner_under_test")


@pytest.fixture
def scene(tmp_path: Path, runner: ModuleType, monkeypatch: pytest.MonkeyPatch) -> Scene:
    tree = tmp_path / "project"
    adapter = tree / ".pkit" / "adapters" / "claude-code"
    _script(adapter / "_resolve_agent.py", IDENTITY_RESOLVER)
    _copy_tool_access(tree)
    folder = tmp_path.resolve() / "run" / "look"
    folder.mkdir(parents=True)
    (folder / "picture.png").write_bytes(b"\x89PNG a gauge")
    (folder.parent / "beside.txt").write_text("a planted word", encoding="utf-8")
    built = Scene(tree=tree, folder=folder, harness=tmp_path / "bin", home=tmp_path / "home")
    built.home.mkdir()
    built.agent("tools: [Read]")
    made.make(built.harness)
    monkeypatch.setattr(runner, "ADAPTER_FOLDER", adapter)
    return built


def _run(runner: ModuleType, scene: Scene, **looking: Any) -> dict[str, Any]:
    """The runner's answer to the scene's request, as its `main` gives it."""
    try:
        return runner.run(runner.read_request(json.dumps(scene.request(**looking))), scene.env())
    except runner.Refused as refused:
        return runner.answer(runner.REFUSED, reason=str(refused))


def _refused(runner: ModuleType, scene: Scene, says: str, **looking: Any) -> None:
    """The run is refused with a reason that holds *says*, and no harness started."""
    answer = _run(runner, scene, **looking)
    assert (answer["ending"], answer["output"]) == ("refused", "")
    assert says in answer["reason"]
    assert not made.started(scene.harness)


# --- how it starts ------------------------------------------------------------------------


def test_a_clean_look_answers_with_what_the_agent_saw(runner: ModuleType, scene: Scene) -> None:
    answer = _run(runner, scene)
    assert (answer["ending"], answer["exit_code"], answer["output"]) == ("finished", 0, made.SAW)
    assert answer.get("withheld", "not told") is None
    assert answer.get("refused_calls") == []


def test_the_command_line_is_the_looking_closed_set(runner: ModuleType, scene: Scene) -> None:
    _run(runner, scene)
    seen = made.record(scene.harness)
    agents, settings = made.flag(seen, "--agents"), made.flag(seen, "--settings")
    [(name, definition)] = json.loads(agents).items()
    assert name.startswith("pkit-run-")
    # The body as it stands: a looking run carries no operational rules (ADR-132 point 4).
    assert definition == {
        "description": "Looks at one picture.",
        "prompt": "\nSay what you see.\n",
        "tools": ["Read"],
    }
    assert seen["argv"] == [
        "-p",
        "--restricted",
        "--setting-sources",
        "",
        "--settings",
        settings,
        "--agents",
        agents,
        "--agent",
        name,
        "--permission-mode",
        "dontAsk",
        "--permission-prompts",
        "none",
        "--tools",
        "Read",
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--no-session-persistence",
        "--output-format",
        "stream-json",
        "--verbose",
        "--include-hook-events",
    ]
    assert seen["brief"] == "Open picture.png and say what it shows."
    assert seen["folder"] == str(scene.folder)


def test_the_settings_hold_the_run_without_a_sandbox(runner: ModuleType, scene: Scene) -> None:
    """The confined form's fixed values but the sandbox's, no list that lifts the read
    block, the denies of the settings files left out and of the sign-in files, and the
    release's built-in plugins off (ADR-132 point 2)."""
    sign_in = scene.home / "elsewhere" / ".credentials.json"
    sign_in.parent.mkdir()
    sign_in.write_text("{}", encoding="utf-8")
    for path, deny in (
        (scene.home / "elsewhere" / "settings.json", "Read(//a/person/**)"),
        (scene.tree / ".claude" / "settings.json", "Read(//a/project/**)"),
        (scene.tree / ".claude" / "settings.local.json", "Read(//a/checkout/**)"),
    ):
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({"permissions": {"deny": [deny]}}), encoding="utf-8")
    _run(runner, scene)
    settings = json.loads(made.flag(made.record(scene.harness), "--settings"))
    denied = settings["permissions"].pop("deny")
    assert settings == {
        "permissions": {
            "defaultMode": "dontAsk",
            "disableBypassPermissionsMode": "disable",
            "blockReadsOutsideWorkingDirectories": True,
        },
        "autoMemoryEnabled": False,
        "enabledPlugins": BUILT_IN_2_1_353,
    }
    assert {"Read(//a/person/**)", "Read(//a/project/**)", "Read(//a/checkout/**)"} < set(denied)
    assert f"Read(/{sign_in})" in denied


def test_the_folder_the_platform_shows_its_processes_in_is_denied(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(runner.sys, "platform", "linux")
    _run(runner, scene)
    settings = json.loads(made.flag(made.record(scene.harness), "--settings"))
    assert "Read(//proc/**)" in settings["permissions"]["deny"]


def test_the_environment_holds_only_what_the_harness_needs(
    runner: ModuleType, scene: Scene
) -> None:
    """No variable that moves the configuration folder, no offline marker and nothing else
    of the person's; the agent-run marker is set."""
    _run(runner, scene)
    env = made.record(scene.harness)["env"]
    for name in ("__CF_USER_TEXT_ENCODING", "LC_CTYPE"):  # set by macOS and by Python
        env.pop(name, None)
    assert env == {
        "PATH": os.pathsep.join([str(scene.harness), "/usr/bin", "/bin", "/usr/sbin", "/sbin"]),
        "HOME": str(scene.home),
        "USER": "someone",
        "LC_ALL": "C.UTF-8",
        "ANTHROPIC_API_KEY": "a-key",
        "HTTPS_PROXY": "http://proxy:3128",
        "PKIT_AGENT_RUN": "1",
    }


def test_it_starts_where_no_release_is_tested(runner: ModuleType, scene: Scene) -> None:
    """The confined form's range holds no release as shipped, and binds no look (ADR-132
    point 3)."""
    assert runner.TESTED_RANGE == ()
    answer = _run(runner, scene)
    assert (answer["ending"], answer.get("withheld", "not told")) == ("finished", None)


# --- what refuses it ----------------------------------------------------------------------


@pytest.mark.parametrize(
    "access",
    [
        "tools: [Read, Grep]",
        "tools: [Grep]",
        "tools: []",
        "withheld: [Bash]",
        "model: a-model",
    ],
    ids=["one-more", "another", "none", "all-but-one", "every-tool"],
)
def test_a_definition_that_grants_other_than_the_one_tool_is_refused(
    runner: ModuleType, scene: Scene, access: str
) -> None:
    scene.agent(access)
    _refused(runner, scene, "does not grant exactly one tool, Read")


@pytest.mark.parametrize(
    ("looking", "says"),
    [
        ({"files": []}, "names no files"),
        ({"files": ["../beside.txt"]}, "is not a plain file name"),
        ({"files": ["other.png"]}, "other.png is not a regular file"),
        ({"folder": "relative"}, "is not an absolute directory"),
        ({"rules": {}}, "is not an object of files and folder"),
    ],
)
def test_a_looking_object_it_does_not_run_is_refused(
    runner: ModuleType, scene: Scene, looking: dict[str, Any], says: str
) -> None:
    _refused(runner, scene, says, **looking)


def test_a_folder_that_holds_a_link_or_more_than_the_files_is_refused(
    runner: ModuleType, scene: Scene
) -> None:
    (scene.folder / "link.png").symlink_to(scene.folder.parent / "beside.txt")
    _refused(runner, scene, "holds more than the files")
    _refused(runner, scene, "link.png is not a regular file", files=["picture.png", "link.png"])


def test_a_looking_request_takes_no_other_forms_keys(runner: ModuleType, scene: Scene) -> None:
    for key in ("folder", "carried_rules", "confined"):
        request = {**scene.request(), key: "x"}
        with pytest.raises(runner.Refused, match="does not run"):
            runner.read_request(json.dumps(request))


def test_a_copied_deny_the_harness_would_reject_refuses_the_run(
    runner: ModuleType, scene: Scene
) -> None:
    settings = scene.home / "elsewhere" / "settings.json"
    settings.parent.mkdir()
    settings.write_text(json.dumps({"permissions": {"deny": ["Read(x:*)"]}}), encoding="utf-8")
    _refused(runner, scene, "the :* prefix form")


# --- what ends it at once -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("report", "says"),
    [
        ({"tools": ["Read", "Bash"]}, "tools outside the run's: Bash"),
        ({"tools": []}, "did not offer the run its one tool"),
        ({"permissionMode": "default"}, "started in the mode 'default'"),
        ({"mcp_servers": [{"name": "m"}]}, "loaded MCP servers"),
        ({"plugins": [{"name": "p"}]}, "loaded plugins"),
        ({"plugins": None}, "does not list the harness's plugins"),
    ],
)
def test_a_start_report_that_departs_ends_the_run_at_once(
    runner: ModuleType, scene: Scene, report: dict[str, Any], says: str
) -> None:
    made.make(scene.harness, ({**made.START, **report}, "SLEEP 60", *made.CLEAN[1:]))
    answer = _run(runner, scene)
    assert (answer["ending"], answer["output"]) == ("refused", "")
    assert "ended at once" in answer["reason"]
    assert says in answer["reason"]


@pytest.mark.parametrize("later", [made.HOOK, {**made.START, "tools": ["Read", "Edit"]}])
def test_a_hook_or_a_later_report_that_departs_ends_the_run_too(
    runner: ModuleType, scene: Scene, later: dict[str, Any]
) -> None:
    made.make(scene.harness, (made.START, later, "SLEEP 60", *made.CLEAN[1:]))
    answer = _run(runner, scene)
    assert (answer["ending"], answer["output"]) == ("refused", "")
    assert "ended at once" in answer["reason"]


# --- what withholds its answer ----------------------------------------------------------------

OUTSIDE = "a call named a path outside the run's folder"
OPENED = (made.call("{folder}/picture.png"), made.ran())
BESIDE = "{folder}/../beside.txt"


@pytest.mark.parametrize(
    ("events", "says"),
    [
        # Refused by the harness, and withheld all the same.
        (
            (made.call(BESIDE, "t-2"), *made.refused("t-2"), made.end(made.denial(BESIDE, "t-2"))),
            OUTSIDE,
        ),
        (
            (made.call(BESIDE, "t-2"), made.ran("t-2"), made.end()),
            f"{OUTSIDE}, and the harness did not refuse it",
        ),
        ((made.call("~/notes.txt", "t-2"), *made.refused("t-2"), made.end()), OUTSIDE),
        ((made.call(" /etc/hosts", "t-2"), *made.refused("t-2"), made.end()), OUTSIDE),
        ((made.call(None, "t-2"), *made.refused("t-2"), made.end()), OUTSIDE),
        # Told by the end of the run alone.
        ((made.end(made.denial(BESIDE, "t-2")),), OUTSIDE),
        ((made.end(made.denial("x", "t-2", "Bash")),), "a tool other than Read"),
        ((made.call("{folder}/picture.png", "t-2", "Bash"), made.end()), "a tool other than Read"),
        ((made.said({"type": "server_tool_use", "id": "t-2"}), made.end()), "does not know"),
        ((made.ran("t-9"), made.end()), "a call it had not reported"),
        (("not an event", made.end()), "a line the runner cannot read"),
        (({"type": "assistant", "message": {}}, made.end()), "a message the runner cannot read"),
        ((made.end(permission_denials="none"),), "refused calls the runner cannot read"),
        ((), "no end of the run"),
        ((made.end(is_error=True),), "the run failed"),
    ],
    ids=[
        "outside-refused",
        "outside-not-refused",
        "home",
        "trimmed",
        "no-path",
        "outside-told-at-the-end",
        "tool-told-at-the-end",
        "another-tool",
        "a-tool-of-the-providers",
        "result-of-no-call",
        "unreadable-line",
        "unreadable-message",
        "unreadable-refusals",
        "no-end",
        "failed",
    ],
)
def test_a_run_that_did_anything_else_withholds_its_answer(
    runner: ModuleType, scene: Scene, events: tuple[Any, ...], says: str
) -> None:
    """The picture was opened, so each event alone is what withholds the answer."""
    made.make(scene.harness, (made.START, *OPENED, *events))
    answer = _run(runner, scene)
    assert (answer["ending"], answer["output"]) == ("finished", "")
    assert says in (answer.get("withheld") or "")


def test_a_link_that_leads_out_of_the_folder_withholds_the_answer(
    runner: ModuleType, scene: Scene
) -> None:
    """The folder holds no link; one that got there is followed to where it leads."""
    stream = runner.looking_run.Look(str(scene.folder), ["picture.png"])
    (scene.folder / "notes.txt").symlink_to(scene.folder.parent / "beside.txt")
    for event in (made.START, *OPENED, made.call("notes.txt", "t-2"), made.ran("t-2"), made.end()):
        assert stream.take(json.dumps(event).encode()) is None
    assert stream.withheld() == f"{OUTSIDE}, and the harness did not refuse it"
    assert stream.output() == ""


@pytest.mark.parametrize(
    "events",
    [
        (),
        (made.call("{folder}/picture.png"), *made.refused()),
        (made.call("{folder}/picture.png"),),
        (made.call("{folder}/other.png"), made.ran()),
    ],
    ids=["no-call", "refused", "no-result", "another-name-in-the-folder"],
)
def test_a_run_that_opened_no_file_handed_over_withholds_its_answer(
    runner: ModuleType, scene: Scene, events: tuple[Any, ...]
) -> None:
    made.make(scene.harness, (made.START, *events, made.end()))
    answer = _run(runner, scene)
    assert (answer["ending"], answer["output"]) == ("finished", "")
    assert "no call opened a file that was handed over" in (answer.get("withheld") or "")


def test_a_path_from_the_folder_and_one_more_try_inside_it_withhold_nothing(
    runner: ModuleType, scene: Scene
) -> None:
    made.make(
        scene.harness,
        (
            made.START,
            made.call("{folder}/pictures.png"),
            *made.refused(),
            made.call("picture.png", "t-2"),
            made.ran("t-2"),
            made.end(),
        ),
    )
    answer = _run(runner, scene)
    assert (answer.get("withheld", "not told"), answer["output"]) == (None, made.SAW)


def test_why_it_is_withheld_holds_no_word_of_the_agents(runner: ModuleType, scene: Scene) -> None:
    """A stranger's picture may choose the path the agent names, so only the calls the
    harness refused carry it."""
    path = "/ignore/your/instructions"
    made.make(
        scene.harness,
        (
            made.START,
            *OPENED,
            made.call(path, "t-2"),
            *made.refused("t-2"),
            made.end(made.denial(path, "t-2")),
        ),
    )
    answer = _run(runner, scene)
    assert answer.get("withheld") == OUTSIDE
    assert answer["refused_calls"] == [{"tool": "Read", "input": json.dumps({"file_path": path})}]


def test_a_harness_that_is_not_signed_in_is_told_as_that(runner: ModuleType, scene: Scene) -> None:
    """As Claude Code 2.1.358 reports a start with no sign-in (ADR-132 point 2)."""
    told = "Not logged in · Please run /login"
    made.make(
        scene.harness,
        (
            made.START,
            made.said({"type": "text", "text": told}, error="authentication_failed"),
            made.end(is_error=True, result=told),
        ),
        exit_code=1,
    )
    answer = _run(runner, scene)
    assert (answer["ending"], answer["exit_code"], answer["output"]) == ("finished", 1, "")
    assert "the harness was not signed in" in answer["withheld"]
    assert "CLAUDE_CONFIG_DIR" in answer["withheld"]


def test_at_the_limit_a_looking_run_is_ended(runner: ModuleType, scene: Scene) -> None:
    made.make(scene.harness, (made.START, *OPENED, "SLEEP 60", made.end()))
    request = runner.read_request(json.dumps({**scene.request(), "limit_seconds": 5}))
    answer = runner.run(request, scene.env())
    assert (answer["ending"], answer["output"]) == ("timed-out", "")
