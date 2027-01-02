"""A working run through the command line: an agent that edits and commits in a clone the
backbone keeps for its caller (ADR-073 points 1 to 5, ADR-100 point 2, ADR-134).

Each test runs the shipped command line, runner, settings and hook registration, with stub
programs for the harness and the sandbox (`working_run_scene.py`), and a made-up home.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from itertools import pairwise
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from project_kit import agent_confinement, kept_runs, working_commands
from tests.adapter_modules import adapter_module
from tests.adopter_repo import MakeAdopterRepo
from tests.working_run_scene import (
    BRANCH,
    TASK,
    Scene,
    environment,
    git,
    prepare,
    stubs,
)

COMMITS = """
import subprocess
pathlib.Path("made.txt").write_text("made\\n")
subprocess.run(["git", "add", "made.txt"], check=True)
subprocess.run(["git", "commit", "--quiet", "-m", "feat: a thing"], check=True)
"""


@pytest.fixture(name="scene")
def _scene(
    make_adopter_repo: MakeAdopterRepo,
    tmp_path_factory: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> Scene:
    adopter = make_adopter_repo(capabilities=("project-management",), prepare=prepare)
    home = tmp_path_factory.mktemp("home")
    bin_folder = tmp_path_factory.mktemp("bin")
    stubs(bin_folder)
    for name, value in environment(home, bin_folder).items():
        monkeypatch.setenv(name, value)
    for name in ("CLAUDE_CONFIG_DIR", "ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("SSH_AUTH_SOCK", str(home / "agent.sock"))
    sign_in = home / ".claude" / ".credentials.json"
    sign_in.parent.mkdir()
    sign_in.write_text('{"made": "up"}', encoding="utf-8")
    # A test's state folder lies in the system's temp folder, where a real one never does.
    monkeypatch.setattr(agent_confinement, "temp_folders", list)
    return Scene(adopter.root, home, bin_folder, git(adopter.root, "rev-parse", "HEAD"))


def _given(started: dict[str, Any]) -> dict[str, str]:
    """Each flag of the harness's command line with the word after it."""
    return dict(pairwise(started["argv"]))


# --- the run ----------------------------------------------------------------------------


def test_a_run_commits_in_a_clone_kept_for_its_caller(scene: Scene) -> None:
    scene.act(COMMITS)
    ran = scene.run()
    assert (ran["ending"], ran["output"], ran["causes"]) == ("finished", "done", []), ran
    clone = Path(ran["clone"])
    assert ran["check"]["verdict"] == "clean", ran["check"]
    assert ran["check"]["head"] == git(clone, "rev-parse", BRANCH) != scene.head
    assert git(clone, "log", "-1", "--format=%s %G?") == "feat: a thing N"
    assert BRANCH not in git(scene.root, "branch", "--format=%(refname:short)")
    assert scene.harness()["cwd"] == str(clone)
    assert scene.harness()["brief"] == "Build it."
    record = scene.kept()["run"]
    assert record["run_id"] == ran["run_id"]
    assert record["session_id"] == ran["session_id"]
    assert (record["verdict"], record["head"]) == ("clean", ran["check"]["head"])


def test_a_run_that_leaves_a_change_uncommitted_is_a_breach(scene: Scene) -> None:
    scene.act('pathlib.Path("left.txt").write_text("x")\n')
    ran = scene.run()
    assert ran["check"]["verdict"] == "breach"
    assert ran["check"]["changes"] == ["not committed: left.txt"]
    assert Path(ran["clone"]).is_dir()


def test_nothing_that_shapes_the_run_comes_from_its_clone(scene: Scene) -> None:
    """The branch's own commit changes the settings, the hook, the model, the runner, the
    definition and the rules: the run takes each from the default branch's head."""
    git(scene.root, "checkout", "--quiet", "-b", "theirs")
    for name in (
        ".claude/settings.json",
        ".pkit/adapters/claude-code/run-agent.py",
        ".pkit/adapters/claude-code/permission-hook.py",
        ".pkit/permissions/decide.py",
        ".pkit/agents/project/builder/builder.md",
        ".pkit/rules/core.md",
    ):
        (scene.root / name).write_text("the branch's own\n", encoding="utf-8")
    git(scene.root, "commit", "--quiet", "-a", "-m", "feat: change what judges")
    theirs = git(scene.root, "rev-parse", "HEAD")
    git(scene.root, "checkout", "--quiet", "main")

    ran = scene.run("--commit", theirs)
    assert ran["ending"] == "finished", ran
    started = scene.harness()
    given = _given(started)
    definition = json.loads(given["--agents"])[given["--agent"]]
    assert definition["prompt"].lstrip().startswith("You build.")
    assert "the branch's own" not in json.dumps(started)
    assert "### 1. The no-shared-files invariant" in definition["prompt"]
    [registered] = started["settings"]["hooks"]["PreToolUse"]
    hook = registered["hooks"][0]["command"]
    head = str(Path(given["--settings"]).parent.parent / "head")
    assert f"{head}/.pkit/adapters/claude-code/permission-hook.py --model-root {head}" in hook
    assert hook.endswith("--subject agent:builder")
    assert ran["clone"] not in hook


def test_the_harness_starts_closed(scene: Scene) -> None:
    """No settings source, the definition passed, the mode that refuses what no rule allows,
    the sandbox on and failing closed, memory off, and every deny of the build."""
    scene.run("--allow-once", "Bash(make docs:*)")
    started = scene.harness()
    argv, settings, env = started["argv"], started["settings"], started["env"]
    given = _given(started)
    assert given["--setting-sources"] == ""
    assert given["--permission-mode"] == "dontAsk"
    assert given["--tools"] == "Read,Glob,Grep,Edit,Write,Bash"
    assert "--strict-mcp-config" in argv and "--add-dir" not in argv
    assert settings["autoMemoryEnabled"] is False
    sandbox = settings["sandbox"]
    assert (sandbox["enabled"], sandbox["failIfUnavailable"]) == (True, True)
    assert sandbox["allowUnsandboxedCommands"] is False
    assert (sandbox["excludedCommands"], sandbox["network"]["allowedDomains"]) == ([], [])
    permissions = settings["permissions"]
    assert permissions["allow"] == ["Bash(git:*)", "Bash(make docs:*)"]
    assert permissions["ask"] == ["Bash(rm:*)"]
    for deny in ("Bash(dd:*)", "Bash(git push:*)", "Agent", "SendMessage", "WebFetch"):
        assert deny in permissions["deny"]
    reads = sandbox["filesystem"]["denyRead"]
    assert str(scene.root) in reads
    assert str(scene.home / ".aws" / "credentials") in reads
    hidden = [entry["path"] for entry in sandbox["credentials"]["files"]]
    assert str(scene.home / ".claude" / ".credentials.json") in hidden
    assert str(scene.home / ".claude" / "projects") in hidden
    assert f"Read(//{str(scene.root).lstrip('/')}/**)" in permissions["deny"]
    assert "SSH_AUTH_SOCK" not in env
    assert env["UV_CACHE_DIR"].startswith(started["cwd"])


def test_the_builder_is_told_to_read_the_projects_instructions(scene: Scene) -> None:
    scene.run()
    started = scene.harness()
    given = _given(started)
    prompt = json.loads(given["--agents"])[given["--agent"]]["prompt"]
    assert "read `CLAUDE.md` at the root of the folder you work in" in prompt
    assert "your file tools reach only the folder you work in" in prompt


def test_each_refused_call_says_whether_the_builds_own_denies_refuse_it(scene: Scene) -> None:
    scene.act(
        "RESULT['permission_denials'] = [\n"
        "  {'tool_name': 'Bash', 'tool_input': {'command': 'git push origin main'}},\n"
        "  {'tool_name': 'Bash', 'tool_input': {'command': 'dd if=a of=b'}},\n"
        "  {'tool_name': 'Bash', 'tool_input': {'command': 'eval \"git push $x\"'}}]\n"
    )
    ran = scene.run()
    marks = [call["build_denies"] for call in ran["refused_calls"]]
    assert marks == ["refused", "not-refused", "cannot-tell"]
    assert ran["refused_calls_unread"] is None


def test_a_missing_report_of_the_refused_calls_is_no_report_of_none(scene: Scene) -> None:
    scene.act("del RESULT['permission_denials']\n")
    assert "lists no refused calls" in scene.run()["refused_calls_unread"]


def test_the_hook_runs_and_any_other_ends_the_run(scene: Scene) -> None:
    event = "{'type': 'system', 'subtype': 'hook_started', 'hook_event': '%s', 'hook_name': 'x'}"
    scene.act(f"EVENTS.insert(1, {event % 'PreToolUse'})\n")
    assert scene.run()["ending"] == "finished"
    scene.kept("last-word")
    scene.act(f"EVENTS.insert(1, {event % 'SessionStart'})\n")
    ended = scene.run()
    assert ended["ending"] == "refused"
    assert "ran a hook ('SessionStart'" in ended["reason"]
    # It did run, so its clone is kept for the caller, and checked.
    assert Path(ended["clone"]).is_dir()
    assert ended["check"]["verdict"] == "clean"


def test_a_silent_harness_is_ended_at_the_idle_limit(scene: Scene) -> None:
    scene.act("print(json.dumps(START), flush=True)\ntime.sleep(60)\n")
    ran = scene.run("--idle", "1")
    assert ran["ending"] == "timed-out"
    assert "no event for 1 s" in ran["reason"]
    assert ran["refused_calls_unread"] == "the harness ended before it reported the refused calls"


# --- the record, and what the caller names ------------------------------------------------


def test_the_harness_runs_nothing_until_its_caller_named_it(scene: Scene) -> None:
    ran = scene.run()
    first, second = scene.caller.told
    assert (first["event"], first["clone"]) == ("run", ran["clone"])
    events = [json.loads(line) for line in Path(first["progress"]).read_text("utf-8").splitlines()]
    assert [event["event"]["type"] for event in events] == ["system", "result"]
    assert (second["event"], second["what"]) == ("process", "harness")
    assert second["name"] or second["why"]


def test_a_harness_nobody_named_never_runs(scene: Scene) -> None:
    scene.caller.lets_go = False
    ran = scene.run()
    assert (ran["ending"], ran["clone"]) == ("not-started", None)
    assert not scene.started()
    assert scene.state() == []


def test_the_clone_goes_only_on_the_callers_word(scene: Scene) -> None:
    scene.act(COMMITS)
    ran = scene.run()
    clone = Path(ran["clone"])
    # The caller is this process, which lives: nothing of its run is ended or removed.
    assert scene.kept()["ending"] == "caller-lives"
    assert clone.is_dir()
    assert scene.kept("built")["ending"] == "done"
    assert clone.is_dir()
    assert scene.kept("brought-back")["ending"] == "done"
    assert scene.state() == []
    assert scene.kept()["ending"] == "none-found"


def test_a_resumed_run_goes_on_in_the_same_clone_and_session(scene: Scene) -> None:
    scene.act(COMMITS)
    ran = scene.run()
    scene.act(COMMITS.replace("made", "more"))
    scene.kept("last-word")
    resumed = scene.run(first=False, brief="The answer.")
    assert resumed["ending"] == "finished", resumed
    assert resumed["clone"] == ran["clone"]
    assert resumed["run_id"] != ran["run_id"]
    argv = scene.harness()["argv"]
    assert argv[argv.index("--resume") + 1] == ran["session_id"]
    assert "--session-id" not in argv
    assert resumed["check"]["verdict"] == "clean"


# --- whether it can start -------------------------------------------------------------------


def test_a_run_that_can_start_leaves_nothing_behind(scene: Scene) -> None:
    before = sorted((scene.home / "state").rglob("*"))
    assert scene.can_start() == []
    assert not scene.started()
    after = [path for path in (scene.home / "state").rglob("*") if path.is_file()]
    assert before == [] and not [path for path in after if "run" in path.name], after
    assert scene.state() == []


def test_every_cause_is_named_and_the_run_refuses_for_the_same_ones(scene: Scene) -> None:
    (scene.bin / "claude").unlink()
    (scene.bin / "srt").unlink()
    _only_these_programs(scene)
    causes = scene.can_start("--host", "*.github.com")
    assert any("`claude` command line is not on PATH" in cause for cause in causes), causes
    assert any("`srt`, is not on PATH" in cause for cause in causes)
    assert any("reaches 'github.com', where the credentials" in cause for cause in causes)
    ran = scene.run("--host", "*.github.com")
    assert (ran["ending"], ran["causes"], ran["clone"]) == ("refused", causes, None)
    assert scene.state() == []
    assert scene.caller.told[1:] == []


def test_a_sandbox_that_does_not_start_refuses_the_run(scene: Scene) -> None:
    (scene.bin / "broken").touch()
    [cause] = scene.can_start()
    assert "`srt`, does not start" in cause


def test_a_release_outside_the_working_forms_range_is_refused(scene: Scene) -> None:
    harness = scene.bin / "claude"
    harness.write_text(harness.read_text("utf-8").replace("2.1.302 (", "2.1.500 ("), "utf-8")
    causes = scene.can_start()
    assert any("2.1.500 lies outside the range a working run was tested" in one for one in causes)
    assert any("sign-in" in one for one in causes), "no means is confirmed on that release"


def test_as_shipped_no_release_is_tested_and_no_other_platform_starts_a_run(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The range opens only once a person ran the probe (ADR-134 point 5)."""
    shipped = adapter_module("_working_run")
    assert shipped.TESTED_RANGES == {"linux": ()}
    monkeypatch.setattr(sys, "platform", "linux")
    with pytest.raises(ValueError, match="the range is empty until"):
        shipped._check_range(None, (2, 1, 358))
    monkeypatch.setattr(sys, "platform", "darwin")
    causes = shipped._Causes(SimpleNamespace(Refused=ValueError))
    shipped._check_platform(SimpleNamespace(), causes, {})
    assert ["not tested on darwin" in cause for cause in causes.found] == [True]


def _looks_of(clone: Path) -> dict[str, int]:
    """Everything in the clone, with when it last changed."""
    return {str(path): os.lstat(path).st_mtime_ns for path in (clone, *clone.rglob("*"))}


def test_asking_to_resume_writes_nothing_in_the_kept_clone(scene: Scene) -> None:
    clone = Path(scene.run()["clone"])
    resume = ("--resume", "--task", TASK)
    before = _looks_of(clone)
    [cause] = scene.can_start(*resume)
    assert "the caller of the latest run" in cause
    assert _looks_of(clone) == before
    scene.kept("last-word")
    assert scene.can_start(*resume) == []
    assert _looks_of(clone) == before


def test_a_deleted_clone_is_never_made_again(scene: Scene) -> None:
    """Neither by the question, asked twice, nor by a check, nor by the run."""
    ran = scene.run()
    scene.kept("last-word")
    clone = Path(ran["clone"])
    shutil.rmtree(clone)
    gone = [f"the clone kept for the Task {TASK} is gone"]
    for _ in range(2):
        assert scene.can_start("--resume", "--task", TASK) == gone
        assert not clone.exists()
    done = scene.check(ran["run_id"], ("any", ["true"]))
    assert (done["ending"], done["checks"]) == ("refused", [])
    assert "is gone" in done["reason"]
    assert not clone.exists()
    resumed = scene.run(first=False)
    assert (resumed["ending"], resumed["clone"]) == ("refused", None)
    assert resumed["causes"] == gone
    assert not clone.exists()


def test_a_question_names_a_folder_of_the_run_that_leads_elsewhere(scene: Scene) -> None:
    clone = Path(scene.run()["clone"])
    scene.kept("last-word")
    shutil.rmtree(clone / ".agent-workspace")
    (clone / ".agent-workspace").symlink_to(scene.home)
    [cause] = scene.can_start("--resume", "--task", TASK)
    assert "leads elsewhere" in cause
    assert scene.run(first=False)["causes"] == [cause]


def _only_these_programs(scene: Scene) -> None:
    """Leave out of PATH every folder but the stubs', with the programs a run needs."""
    for name in ("git", "python3", "uv", "env", "sh"):
        found = shutil.which(name)
        if found is not None and not (scene.bin / name).exists():
            (scene.bin / name).symlink_to(found)
    os.environ["PATH"] = str(scene.bin)


# --- the checks -----------------------------------------------------------------------------


def test_the_checks_run_in_the_kept_clone_with_no_sign_in(
    scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "made-up")
    scene.act(COMMITS)
    ran = scene.run()
    names = "import os; print(sorted(os.environ), os.getcwd())"
    done = scene.check(
        ran["run_id"],
        ("fails", ["git", "cat-file", "-e", "nothing"]),
        ("shows", ["python3", "-c", names]),
        ("absent", ["no-such-program"]),
    )
    assert done["ending"] == "finished", done
    fails, shows, absent = done["checks"]
    assert fails["ending"] == "failed" and fails["exit_code"] == 128
    assert (shows["ending"], shows["exit_code"]) == ("passed", 0)
    assert "ANTHROPIC_API_KEY" not in shows["output"] and "PKIT_AGENT_RUN" in shows["output"]
    assert ran["clone"] in shows["output"]
    assert absent["ending"] == "did-not-run"
    assert done["check"]["verdict"] == "clean", done["check"]
    settings = json.loads((scene.bin / "runtime-settings.json").read_text("utf-8"))
    assert settings["network"]["allowedDomains"] == []
    assert settings["filesystem"]["allowWrite"] == [ran["clone"]]
    assert str(scene.home / ".claude" / ".credentials.json") in settings["filesystem"]["denyRead"]
    assert [event["what"] for event in scene.caller.told if event["event"] == "process"] == [
        "harness",
        "check fails",
        "check shows",
        "check absent",
    ]


def test_a_sandbox_gone_since_the_run_refuses_the_checks_with_a_cause(scene: Scene) -> None:
    ran = scene.run()
    (scene.bin / "broken").touch()
    done = scene.check(ran["run_id"], ("any", ["true"]))
    assert done["ending"] == "cannot-run"
    assert "does not start" in done["causes"][0]


def test_a_check_that_commits_makes_the_clone_a_breach(scene: Scene) -> None:
    ran = scene.run()
    adds = ["git", "commit", "--quiet", "--allow-empty", "-m", "feat: more"]
    done = scene.check(ran["run_id"], ("adds", adds))
    assert done["checks"][0]["ending"] == "passed"
    assert done["check"]["verdict"] == "breach"


def test_no_check_starts_once_the_temp_folder_leads_elsewhere(scene: Scene) -> None:
    """The sandbox runtime writes there from outside the sandbox."""
    ran = scene.run()
    outside = scene.home / "outside"
    outside.mkdir()
    swaps = (
        "import os, pathlib; temp = pathlib.Path('.agent-workspace/.tmp');"
        f"temp.rename('.agent-workspace/old'); temp.symlink_to({str(outside)!r})"
    )
    done = scene.check(
        ran["run_id"], ("swaps", ["python3", "-c", swaps]), ("next", ["touch", "ran"])
    )
    _, after = done["checks"]
    assert (after["ending"], after["reason"]) == (
        "did-not-run",
        "the run's temp folder leads elsewhere",
    )
    assert not (Path(ran["clone"]) / "ran").exists()


def test_checks_are_refused_for_a_run_that_is_not_the_latest_or_not_clean(scene: Scene) -> None:
    scene.act('pathlib.Path("left.txt").write_text("x")\n')
    ran = scene.run()
    other = scene.check("another", ("any", ["true"]))
    assert other["ending"] == "refused" and "is not the latest" in other["reason"]
    breached = scene.check(ran["run_id"], ("any", ["true"]))
    assert "did not find it clean" in breached["reason"]


def test_with_no_checks_only_the_clone_is_checked_again(scene: Scene) -> None:
    ran = scene.run()
    assert scene.check(ran["run_id"])["check"]["verdict"] == "clean"
    (Path(ran["clone"]) / "later.txt").write_text("x", encoding="utf-8")
    assert scene.check(ran["run_id"])["check"]["changes"] == ["not committed: later.txt"]


# --- the calls' own shape ------------------------------------------------------------------


def test_the_commands_words_are_the_ones_the_records_take() -> None:
    assert set(working_commands._WORDS) == set(kept_runs.WORDS)  # pyright: ignore[reportPrivateUsage]  # spelled twice so no start of the command line imports it


def test_a_run_inside_a_run_is_refused(scene: Scene, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PKIT_AGENT_RUN", "1")
    assert scene.run()["ending"] == "refused"
    assert scene.can_start() != []
    assert scene.check("any", ("any", ["true"]))["ending"] == "refused"
    assert scene.invoke("kept-run", TASK).exit_code == 1
    assert not scene.started()
