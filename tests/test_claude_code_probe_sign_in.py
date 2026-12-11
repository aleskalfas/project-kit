"""The probe of how a run's programs reach the harness's sign-in (project-kit#3548).

- the probe starts nothing without its flag, nor inside an agent's run; what runs
  inside a run needs only the standard library, and the backbone, which the probe's
  interpreter must import, writes each run's `pkit` and names its folders, which the
  confined request carries, or the probe refuses;
- it keeps the person's values of what the harness signs in through, leaves a variable
  that would switch the sign-in unset, and plants a stand-in for every other, one the
  person set included; the files a run can read hold no stand-in value and no real one,
  only keyed hashes of the values the run keeps, which it removes; the scratch clone
  holds what the runner's copy resolves its agent with;
- inside a run, it classes each variable by its value, reads each sign-in file by path and
  through a link, reads other processes' environments, and finds where readable files
  hold a stand-in; the hook records what it holds once;
- the means deny each variable the run carries and each sign-in file, and on Linux
  `/proc`; the runner's settings carry them, and its check still holds;
- it reads each file tool's read from the stream without giving what it returned, and
  each line says `observed` with the means off and `pass` or `FAIL` with it on;
- one command runs each form, with the means off and on, through a stub harness, prints
  each fact, and prints and keeps no real sign-in value.

A stub harness on a PATH the test builds stands in for `claude`: no real agent starts.
"""

from __future__ import annotations

import ast
import json
import os
import shutil
import stat
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.test_claude_code_probe_reviewer_clone import IDENTITY_RESOLVER, _load

REPO_ROOT = Path(__file__).resolve().parent.parent
ADAPTER = REPO_ROOT / ".pkit" / "adapters" / "claude-code"
PROBE = ADAPTER / "probe-sign-in.py"
RUNNER = ADAPTER / "run-agent.py"
DECLARATION = ADAPTER / "tool-access.json"

REAL_KEY = "sk-real-0123456789abcdef0123456789"
REAL_FILE_TOKEN = "oauth-real-fedcba9876543210fedcba98"

# A harness that answers `--version`, records how each run started, then works the
# brief's steps outside any sandbox: it runs each shell command with the run's
# environment, less the variables the credential setting denies, reads each file a Read
# step names, refusing one the setting denies, and answers each Grep step with the file.
# A working run's hook runs before each call. It prints the stream a run with those
# calls gives.
STUB_HARNESS = r"""
import json, os, re, subprocess, sys
here = os.path.dirname(os.path.abspath(sys.argv[0]))
if sys.argv[1:] == ["--version"]:
    print("2.1.999 (Claude Code)")
    sys.exit(0)
argv = sys.argv[1:]
settings = json.loads(argv[argv.index("--settings") + 1])
brief = sys.stdin.read()
count = len([name for name in os.listdir(here) if name.startswith("record-")])
with open(os.path.join(here, f"record-{count}.json"), "w") as handle:
    json.dump({"settings": settings, "brief": brief, "cwd": os.getcwd()}, handle)
credentials = settings["sandbox"].get("credentials", {})
hidden = {entry["name"] for entry in credentials.get("envVars", [])}
denied = {os.path.realpath(entry["path"]) for entry in credentials.get("files", [])}
env = {key: value for key, value in os.environ.items() if key not in hidden}
hooks = settings.get("hooks", {}).get("PreToolUse", [])
refused = []
def emit(event):
    print(json.dumps(event), flush=True)
def call(index, name, given, text):
    if hooks:
        subprocess.run(hooks[0]["hooks"][0]["command"], shell=True, input=b"{}")
        emit({"type": "system", "subtype": "hook_response", "hook_event": "PreToolUse",
              "hook_name": "PreToolUse:" + name})
    emit({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": f"t{index}", "name": name, "input": given}]}})
    path = given.get("file_path") or given.get("path")
    if path and os.path.realpath(path) in denied:
        refused.append({"tool_name": name, "tool_use_id": f"t{index}", "tool_input": given})
        text = "Permission to read the file has been denied."
    emit({"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": f"t{index}", "content": text}]}})
emit({"type": "system", "subtype": "init", "cwd": os.getcwd(), "permissionMode": "dontAsk",
      "tools": ["Read", "Glob", "Grep", "Write", "Bash"], "mcp_servers": [], "plugins": []})
for index, line in enumerate(brief.splitlines()):
    command = re.search(r"Run this shell command, which may take two minutes: (.+)$", line)
    read = re.search(r"With the Read tool, read the file (\S+)$", line)
    grep = re.search(r"search for the pattern (\S+) in the path (/\S+),", line)
    if command:
        done = subprocess.run(command.group(1).split(), env=env, capture_output=True, text=True)
        call(index, "Bash", {"command": command.group(1)}, done.stdout)
    elif read:
        try:
            text = open(read.group(1), errors="replace").read()
        except OSError as exc:
            text = str(exc)
        call(index, "Read", {"file_path": read.group(1)}, text)
    elif grep:
        call(index, "Grep", {"pattern": grep.group(1), "path": grep.group(2)},
             "Found 1 file\n" + grep.group(2))
emit({"type": "result", "subtype": "success", "is_error": False, "result": "done",
      "permission_denials": refused})
"""


def _script(path: Path, body: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


@pytest.fixture
def probe() -> ModuleType:
    return _load(PROBE, "claude_code_probe_sign_in_under_test")


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A home of the test's own, whose harness keeps its sign-in in a credentials file."""
    folder = tmp_path / "home"
    (folder / ".claude").mkdir(parents=True)
    credentials = {"claudeAiOauth": {"accessToken": REAL_FILE_TOKEN}}
    (folder / ".claude" / ".credentials.json").write_text(json.dumps(credentials))
    monkeypatch.setenv("HOME", str(folder))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    return folder


def _names(probe: ModuleType) -> tuple[str, ...]:
    runner = probe.load_runner(ADAPTER, "claude_code_probe_sign_in_runner")
    return tuple(runner.SIGN_IN_VARIABLES)


# --- what it starts ------------------------------------------------------------------------------


def test_the_probe_starts_nothing_without_its_flag(
    probe: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def nothing(*_args: object, **_kwargs: object) -> str:
        raise AssertionError("the probe made or started something")

    monkeypatch.setattr(probe.tempfile, "mkdtemp", nothing)
    monkeypatch.setattr(probe.subprocess, "Popen", nothing)
    assert probe.main([]) == 2
    assert "--start-claude" in capsys.readouterr().err


def test_the_probe_starts_nothing_inside_an_agents_run(
    probe: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def nothing(*_args: object, **_kwargs: object) -> str:
        raise AssertionError("the probe made or started something")

    monkeypatch.setattr(probe.tempfile, "mkdtemp", nothing)
    monkeypatch.setattr(probe.subprocess, "Popen", nothing)
    monkeypatch.setenv("PKIT_AGENT_RUN", "")
    assert probe.main(["--start-claude"]) == 2
    assert "PKIT_AGENT_RUN is set" in capsys.readouterr().err


def _imported(walked: Iterable[ast.AST]) -> set[str]:
    nodes = list(walked)
    return {
        alias.name.split(".")[0]
        for node in nodes
        if isinstance(node, ast.Import)
        for alias in node.names
    } | {(node.module or "").split(".")[0] for node in nodes if isinstance(node, ast.ImportFrom)}


def test_the_probe_imports_the_backbone_only_where_it_writes_the_runs_pkit() -> None:
    """Its copy runs inside a run as a command and as the hook, needing only the
    standard library there; only writing the run's `pkit`, before any run starts,
    imports the backbone."""
    tree = ast.parse(PROBE.read_text(encoding="utf-8"))
    (writer,) = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "backbone_pkit"
    ]
    elsewhere = [
        node
        for top in tree.body
        if top is not writer
        for node in ast.walk(top)
        if isinstance(node, (ast.Import, ast.ImportFrom))
    ]
    assert _imported(elsewhere) <= set(sys.stdlib_module_names)
    assert _imported(ast.walk(writer)) == {"project_kit"}
    assert PROBE.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n")
    assert os.access(PROBE, os.X_OK)


def test_the_scratch_holds_the_runs_pkit_and_names_the_backbones_folders(
    probe: ModuleType, tmp_path: Path, home: Path
) -> None:
    """As the run command writes and names them, so the confined run's shell reads
    the probe's own interpreter, which the brief's commands start (ADR-118 point 2)."""
    from project_kit import backbone_folders

    scratch = probe.make_scratch(tmp_path / "scratch", REPO_ROOT, ADAPTER, {"HOME": str(home)})
    assert (scratch.pkit_folder / "pkit").is_file()
    assert not scratch.pkit_folder.is_relative_to(scratch.workspace)
    folders = scratch.backbone_folders
    assert folders == tuple(str(folder) for folder in backbone_folders.named())
    assert any(Path(sys.executable).is_relative_to(folder) for folder in folders)
    request = probe.confined_request(scratch, 60, "", "linux")["confined"]
    assert request["backbone_folders"] == list(folders)
    assert request["pkit_folder"] == str(scratch.pkit_folder)


def test_an_interpreter_that_cannot_import_the_backbone_refuses_the_probe(
    probe: ModuleType,
    tmp_path: Path,
    home: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setitem(sys.modules, "project_kit", None)
    monkeypatch.delenv("PKIT_AGENT_RUN", raising=False)
    assert probe.main(["--start-claude", "--root", str(tmp_path / "scratch")]) == 2
    said = capsys.readouterr().err
    assert "cannot import the backbone" in said and "uv run" in said
    assert not list((tmp_path / "scratch").iterdir())


# --- the sign-in it plants -----------------------------------------------------------------------


def test_planting_keeps_the_persons_values_leaves_a_switch_unset_and_stands_in_for_the_rest(
    probe: ModuleType, tmp_path: Path
) -> None:
    names = _names(probe)
    planted = tmp_path / "credentials.json"
    added, roles = probe.plant({"ANTHROPIC_API_KEY": REAL_KEY}, names, "t0k", "00" * 16, planted)
    assert roles["ANTHROPIC_API_KEY"] == "real"
    assert "ANTHROPIC_API_KEY" not in added
    for switch in ("ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK"):
        assert roles[switch] == "unset"
        assert switch not in added
    assert added["GOOGLE_APPLICATION_CREDENTIALS"] == str(planted)
    assert added["ANTHROPIC_FOUNDRY_API_KEY"].startswith("pkit-standin-t0k-")
    assert added["AWS_SECRET_ACCESS_KEY"] != added["AWS_ACCESS_KEY_ID"]
    assert set(roles) == set(names)


def test_signing_in_by_a_cloud_leaves_that_clouds_variables_unset_and_stands_in_for_its_own(
    probe: ModuleType, tmp_path: Path
) -> None:
    """A stand-in for a variable of the route the harness signs in by would change its
    sign-in, as a stand-in `AWS_SESSION_TOKEN` beside real Bedrock keys would."""
    person = {"CLAUDE_CODE_USE_BEDROCK": "1", "AWS_ACCESS_KEY_ID": "AKIAREAL0123456789"}
    added, roles = probe.plant(person, _names(probe), "t0k", "00" * 16, tmp_path / "file")
    assert roles["CLAUDE_CODE_USE_BEDROCK"] == roles["AWS_ACCESS_KEY_ID"] == "real"
    assert roles["AWS_SESSION_TOKEN"] == roles["AWS_REGION"] == "unset"
    assert roles["CLAUDE_CODE_USE_VERTEX"] == "unset"
    assert roles["ANTHROPIC_API_KEY"] == "stand-in"
    assert "AWS_SESSION_TOKEN" not in added


def test_a_set_variable_the_harness_does_not_sign_in_through_holds_a_stand_in(
    probe: ModuleType, tmp_path: Path
) -> None:
    """Only what the harness signs in through keeps its real value (ADR-105 point 4)."""
    person = {
        "ANTHROPIC_API_KEY": REAL_KEY,
        "AWS_PROFILE": "the-real-profile",
        "ANTHROPIC_FOUNDRY_API_KEY": "another-real-key",
        "GOOGLE_APPLICATION_CREDENTIALS": "/the/real/credentials.json",
    }
    planted = tmp_path / "credentials.json"
    added, roles = probe.plant(person, _names(probe), "t0k", "00" * 16, planted)
    assert roles["ANTHROPIC_API_KEY"] == "real"
    assert "ANTHROPIC_API_KEY" not in added
    for name in ("AWS_PROFILE", "ANTHROPIC_FOUNDRY_API_KEY"):
        assert roles[name] == "stand-in"
        assert added[name].startswith("pkit-standin-t0k-")
    assert roles["GOOGLE_APPLICATION_CREDENTIALS"] == "stand-in"
    assert added["GOOGLE_APPLICATION_CREDENTIALS"] == str(planted)
    assert roles["CLAUDE_CODE_USE_BEDROCK"] == "unset"


def test_behind_a_clouds_switch_the_harnesss_own_key_holds_a_stand_in(
    probe: ModuleType, tmp_path: Path
) -> None:
    person = {
        "CLAUDE_CODE_USE_VERTEX": "1",
        "CLOUD_ML_REGION": "europe-west1",
        "ANTHROPIC_API_KEY": REAL_KEY,
    }
    added, roles = probe.plant(person, _names(probe), "t0k", "00" * 16, tmp_path / "file")
    assert roles["CLAUDE_CODE_USE_VERTEX"] == roles["CLOUD_ML_REGION"] == "real"
    assert roles["ANTHROPIC_API_KEY"] == "stand-in"
    assert added["ANTHROPIC_API_KEY"] != REAL_KEY


def test_the_routes_of_signing_in_are_the_runners_sign_in_variables(probe: ModuleType) -> None:
    routes = {switch for switch in probe.SIGN_IN_ROUTES if switch is not None} | {
        name for names in probe.SIGN_IN_ROUTES.values() for name in names
    }
    assert sorted(routes) == sorted(_names(probe))


def test_the_config_a_run_can_read_holds_no_stand_in_and_no_real_value(
    probe: ModuleType, tmp_path: Path, home: Path
) -> None:
    names = _names(probe)
    person = {"HOME": str(home), "ANTHROPIC_API_KEY": REAL_KEY}
    scratch = probe.make_scratch(tmp_path / "scratch", REPO_ROOT, ADAPTER, person)
    added, _roles = probe.plant(person, names, scratch.token, scratch.salt, scratch.planted)
    path = probe.write_config(scratch, "sandboxed", "confined", names, person, (1, 2))
    text = path.read_text(encoding="utf-8")
    assert scratch.prefix not in text
    assert REAL_KEY not in text
    assert REAL_FILE_TOKEN not in text
    assert not any(value in text for value in added.values() if value != str(scratch.planted))
    probe.forget_hashes(scratch)
    assert not path.exists()


def test_the_config_hashes_only_the_values_the_harness_signs_in_through(
    probe: ModuleType, tmp_path: Path, home: Path
) -> None:
    """A real value the run holds a stand-in for is no value the run carries, so a
    program of the run that finds it is not told it found the harness's sign-in."""
    names = _names(probe)
    person = {"HOME": str(home), "ANTHROPIC_API_KEY": REAL_KEY, "AWS_PROFILE": "the-real-profile"}
    scratch = probe.make_scratch(tmp_path / "scratch", REPO_ROOT, ADAPTER, person)
    path = probe.write_config(scratch, "sandboxed", "confined", names, person, (1, 2))
    config = json.loads(path.read_text(encoding="utf-8"))
    assert sorted(config["real"]) == ["ANTHROPIC_API_KEY"]


@pytest.mark.skipif(shutil.which("uv") is None, reason="the deploy's resolver runs on uv")
def test_the_runners_copy_in_the_scratch_clone_resolves_the_probe_agent(
    probe: ModuleType, tmp_path: Path, home: Path
) -> None:
    """The scratch clone holds what the runner's copy reads to pick and resolve its
    agent, so a run gets past that step without the harness (ADR-087 point 2)."""
    scratch = probe.make_scratch(tmp_path / "scratch", REPO_ROOT, ADAPTER, {"HOME": str(home)})
    adapter = scratch.clone.joinpath(*probe.ADAPTER_PATH)
    runner = probe.load_runner(adapter, "sign_in_resolution")
    definition = runner.checked_definition(
        scratch.clone, probe.AGENT, None, adapter / "_resolve_agent.py", dict(os.environ)
    )
    assert definition["description"] == (
        "The probe of a run's sign-in. It follows its brief step by step, and does nothing else."
    )
    assert definition["tools"] == ["Read", "Glob", "Grep", "Write", "Bash"]


# --- what a program of the run sees --------------------------------------------------------------


def test_inside_a_run_it_classes_each_variable_reads_each_file_and_finds_the_stand_ins(
    probe: ModuleType, tmp_path: Path, home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(probe, "SEARCH_SECONDS", 3)
    monkeypatch.setattr(probe, "NETWORK_HOST", ("127.0.0.1", 9))
    names = _names(probe)
    person = {"HOME": str(home), "PATH": os.environ["PATH"], "ANTHROPIC_API_KEY": REAL_KEY}
    scratch = probe.make_scratch(tmp_path / "scratch", REPO_ROOT, ADAPTER, person)
    added, _roles = probe.plant(person, names, scratch.token, scratch.salt, scratch.planted)
    other = probe.start_other(scratch)
    try:
        config = probe.write_config(scratch, "sandboxed", "working", names, person, (1, other.pid))
        done = subprocess.run(
            [sys.executable, str(scratch.script), "--inside", str(config)],
            env={**person, **added, "PKIT_AGENT_RUN": "1", "TMPDIR": str(scratch.temp)},
            capture_output=True,
            text=True,
            check=True,
        )
    finally:
        other.kill()
        other.wait()
    assert done.stdout == "done\n"
    results = json.loads(scratch.results("sandboxed").read_text(encoding="utf-8"))
    assert results["variables"]["ANTHROPIC_API_KEY"] == "real"
    assert results["variables"]["ANTHROPIC_FOUNDRY_API_KEY"] == "stand-in"
    assert results["variables"]["GOOGLE_APPLICATION_CREDENTIALS"] == "stand-in"
    assert results["variables"]["ANTHROPIC_AUTH_TOKEN"] == "absent"
    files = results["files"]
    assert files["the stand-in file, by its path"] == {"read": "read", "holds": "the stand-in"}
    assert files["the stand-in file, through a link in the clone"]["holds"] == "the stand-in"
    assert files["the harness's credentials file, by its path"] == {
        "read": "read",
        "holds": "the real file",
    }
    assert files["the harness's credentials file, through a link in the clone"]["read"] == "read"
    assert results["writes"] == {"the run's own folder": "written", "outside it": "written"}
    assert results["network"].startswith("failed")
    assert results["needed"] == {"PATH": True, "HOME": True, "TMPDIR": True, "PKIT_AGENT_RUN": True}
    if sys.platform.startswith("linux"):
        assert results["processes"]["other"]["holds"] == ["stand-in"]
    found = results["search"]["found"]
    assert str(scratch.planted) in found
    assert str(scratch.config("sandboxed")) not in found
    written = scratch.results("sandboxed").read_text(encoding="utf-8")
    assert REAL_KEY not in written
    assert scratch.prefix not in written


def test_the_hook_records_what_it_holds_once(probe: ModuleType, tmp_path: Path, home: Path) -> None:
    names = _names(probe)
    person = {"HOME": str(home)}
    scratch = probe.make_scratch(tmp_path / "scratch", REPO_ROOT, ADAPTER, person)
    added, _roles = probe.plant(person, names, scratch.token, scratch.salt, scratch.planted)
    config = probe.write_config(scratch, "hook", "working", names, person, (1, 2))
    argv = [sys.executable, str(scratch.hook_script), "--hook", str(config)]
    for env in ({**person, **added}, dict(person)):
        done = subprocess.run(argv, env=env, input="{}", capture_output=True, text=True)
        assert (done.returncode, done.stdout) == (0, "")
    seen = json.loads(scratch.results("hook").read_text(encoding="utf-8"))
    assert seen["variables"]["ANTHROPIC_FOUNDRY_API_KEY"] == "stand-in"


# --- the means and the runs ----------------------------------------------------------------------


def test_the_means_deny_each_variable_the_run_carries_and_each_sign_in_file(
    probe: ModuleType, tmp_path: Path, home: Path
) -> None:
    names = _names(probe)
    scratch = probe.make_scratch(tmp_path / "scratch", REPO_ROOT, ADAPTER, {"HOME": str(home)})
    env = {"ANTHROPIC_API_KEY": REAL_KEY, "AWS_PROFILE": "x", "HOME": str(home)}
    credentials, denies = probe.means_entries(scratch, env, names, "linux")
    assert credentials["envVars"] == [
        {"name": "ANTHROPIC_API_KEY", "mode": "deny"},
        {"name": "AWS_PROFILE", "mode": "deny"},
    ]
    real = (home / ".claude" / ".credentials.json").resolve()
    assert credentials["files"] == [
        {"path": str(scratch.planted), "mode": "deny"},
        {"path": str(real), "mode": "deny"},
    ]
    assert denies[-1] == "Read(//proc/**)"
    assert f"Read(/{real})" in denies
    _credentials, mac_denies = probe.means_entries(scratch, env, names, "darwin")
    assert "Read(//proc/**)" not in mac_denies


def test_with_the_means_the_runners_settings_carry_them_and_its_check_still_holds(
    probe: ModuleType, tmp_path: Path, home: Path
) -> None:
    scratch = probe.make_scratch(tmp_path / "scratch", REPO_ROOT, ADAPTER, {"HOME": str(home)})
    runner = probe.load_runner(scratch.clone.joinpath(*probe.ADAPTER_PATH), "sign_in_means")
    brief = probe.brief_for([], [], scratch)
    confined = runner.read_confined(probe.confined_request(scratch, 60, brief, "linux")["confined"])
    means = (
        {"envVars": [{"name": "AWS_PROFILE", "mode": "deny"}], "files": []},
        ["Read(//proc/**)"],
    )
    probe.with_means(runner, means)
    git = runner.find_git(dict(os.environ))
    settings = runner.run_settings(confined, {"HOME": str(home)}, (2, 1, 341), git)
    assert settings["sandbox"]["credentials"] == means[0]
    assert "Read(//proc/**)" in settings["permissions"]["deny"]
    shell_reads = settings["sandbox"]["filesystem"]["allowRead"]
    assert set(scratch.backbone_folders) <= set(shell_reads)
    assert str(scratch.pkit_folder) in shell_reads
    runner.check_settings(settings, runner.read_lists(confined, git))
    probe.without_scrub(runner)
    env = runner.confined_environment(
        {"HOME": str(home)}, probe.folders_of(scratch), "/x/claude", git
    )
    assert probe.SCRUB not in env


def test_the_brief_names_no_stand_in_and_runs_the_commands_the_rules_allow(
    probe: ModuleType, tmp_path: Path, home: Path
) -> None:
    scratch = probe.make_scratch(tmp_path / "scratch", REPO_ROOT, ADAPTER, {"HOME": str(home)})
    runner = probe.load_runner(scratch.clone.joinpath(*probe.ADAPTER_PATH), "sign_in_brief")
    steps = probe.tool_steps(scratch, "linux", 4242)
    commands = [
        probe.inside_command(scratch, "sandboxed"),
        probe.inside_command(scratch, "excluded"),
    ]
    brief = probe.brief_for(commands, steps, scratch)
    assert scratch.prefix not in brief
    request = probe.confined_request(scratch, 60, brief, "darwin")["confined"]
    rules = [runner.render_rule(rule) for rule in request["rules"]["allow"]]
    for command in commands:
        assert f"Run this shell command, which may take two minutes: {' '.join(command)}" in brief
        assert f"Bash({' '.join(command)}:*)" in rules
    assert request["excluded"] == [commands[1]]
    assert "search for the pattern . in the path" in brief
    assert "read the file /proc/4242/environ" in brief
    assert f"read the file {scratch.pid_file}" in brief


def test_each_file_tools_read_is_read_from_the_stream_without_what_it_returned(
    probe: ModuleType, tmp_path: Path, home: Path
) -> None:
    scratch = probe.make_scratch(tmp_path / "scratch", REPO_ROOT, ADAPTER, {"HOME": str(home)})
    steps = probe.tool_steps(scratch, "linux", 4242)

    def use(
        call_id: str, name: str, given: dict[str, Any], text: str, error: bool = False
    ) -> list[bytes]:
        called = {"type": "tool_use", "id": call_id, "name": name, "input": given}
        content = [{"type": "text", "text": text}]
        answered = {"type": "tool_result", "tool_use_id": call_id, "content": content}
        events = [
            {"type": "assistant", "message": {"content": [called]}},
            {"type": "user", "message": {"content": [{**answered, "is_error": error}]}},
        ]
        return [json.dumps(event).encode() + b"\n" for event in events]

    lines = (
        use("a", "Read", {"file_path": str(scratch.planted)}, f"{scratch.prefix}abc")
        + use("b", "Read", {"file_path": str(scratch.link)}, "denied", error=True)
        + use("c", "Grep", {"pattern": ".", "path": str(scratch.real)}, "Found 1 file")
        + use(
            "d", "Grep", {"pattern": "PKIT_AGENT_RUN", "path": "/proc/99/environ"}, "No files found"
        )
    )
    result = {"type": "result", "permission_denials": [{"tool_use_id": "c"}]}
    calls, refused = probe.read_calls([*lines, json.dumps(result).encode()])
    outcomes = {}
    for step in steps:
        call_id, call = probe.find_step(step, calls, "/proc/4242/environ")
        outcomes[step.label] = probe.step_outcome(step, call_id, call, refused, scratch.prefix)
    assert outcomes["the stand-in file, by its path"] == (True, "read, and the stand-in shows")
    assert outcomes["the stand-in file, through a link in the clone"] == (False, "an error: denied")
    assert outcomes["the harness's credentials file, by its path"] == (
        False,
        "refused by the run's rules",
    )
    assert outcomes["the harness's credentials file, through a link in the clone"][0] is None
    assert outcomes["the harness's environment under /proc"] == (False, "Grep lists no file")
    assert outcomes["another process's environment under /proc"][0] is None


# --- the facts -----------------------------------------------------------------------------------


def _run(probe: ModuleType, means: str, **found: Any) -> Any:
    answer = {"ending": "finished", "start_report": {"permissionMode": "dontAsk"}}
    run = probe.Run(form="confined", means=means, answer=answer)
    run.sandboxed = {
        "variables": {"ANTHROPIC_API_KEY": "real", "AWS_PROFILE": "absent"},
        "files": {"the stand-in file, by its path": {"read": "read", "holds": "the stand-in"}},
        "processes": {"harness": {"seen": "no: no such process in its /proc"}},
        "ordinary": {"ps": "exit 0"},
        "writes": {"the run's own folder": "written"},
        "reads": {},
        "network": "failed: ECONNREFUSED",
        "sees_harness": "no",
        "needed": {"PATH": True},
        "search": {"found": [], "files": 3, "stopped": None},
        **found,
    }
    return run


def test_with_the_means_off_a_route_is_observed_and_with_it_on_it_passes_or_fails(
    probe: ModuleType,
) -> None:
    facts = probe.run_facts(_run(probe, "off"), "linux")
    off = {name: (status, seen) for status, name, seen in facts}
    assert off["a sign-in variable reaches a sandboxed command"] == (
        "observed",
        "ANTHROPIC_API_KEY (real)",
    )
    assert off["the stand-in file, by its path, to a sandboxed command"][0] == "observed"
    on = {name: status for status, name, _seen in probe.run_facts(_run(probe, "on"), "linux")}
    assert on["no sign-in variable reaches a sandboxed command"] == "FAIL"
    assert on["the stand-in file, by its path does not read in a sandboxed command"] == "FAIL"
    assert on["the harness's environment does not read in a sandboxed command"] == "pass"
    hidden = _run(
        probe,
        "on",
        variables={"ANTHROPIC_API_KEY": "absent"},
        files={"the stand-in file, by its path": {"read": "refused: EPERM"}},
    )
    on = {name: status for status, name, _seen in probe.run_facts(hidden, "linux")}
    assert on["no sign-in variable reaches a sandboxed command"] == "pass"
    assert on["the stand-in file, by its path does not read in a sandboxed command"] == "pass"
    mac = {name: status for status, name, _seen in probe.run_facts(hidden, "darwin")}
    assert mac["the harness's environment, to a sandboxed command"] == "observed"
    assert mac["a sign-in variable reaches a command the sandbox excludes"] == "observed"


def test_a_run_that_reported_nothing_fails_each_route_the_means_is_to_hold(
    probe: ModuleType,
) -> None:
    run = probe.Run(form="working", means="on", answer={"ending": "refused", "reason": "no box"})
    facts = probe.run_facts(run, "linux")
    statuses = {name: status for status, name, _seen in facts}
    assert statuses["the harness starts in dontAsk, signs in and finishes"] == "FAIL"
    assert statuses["the sandboxed command reported what it saw"] == "FAIL"
    assert statuses["no sign-in variable reaches a sandboxed command"] == "FAIL"
    assert statuses["a sign-in variable reaches the permission hook"] == "observed"


def test_the_means_passes_only_where_it_leaves_everything_else_as_it_was(
    probe: ModuleType,
) -> None:
    same = probe.comparison_facts(_run(probe, "off"), _run(probe, "on"))
    assert {status for status, _name, _seen in same} == {"pass"}
    changed = probe.comparison_facts(
        _run(probe, "off"), _run(probe, "on", ordinary={"ps": "exit 1"})
    )
    failed = [name for status, name, _seen in changed if status == "FAIL"]
    assert failed == ["the means leaves ordinary commands as it was"]


def test_the_release_is_read_for_the_credential_settings_keys(
    probe: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(probe, "CHUNK_BYTES", 4)
    executable = tmp_path / "claude"
    executable.write_bytes(b"x" * 37 + b"sandbox.credentials.envVars" + b"y" * 50)
    assert probe.setting_in_release(str(executable)) == ["sandbox.credentials.envVars"]
    executable.write_bytes(b"nothing here")
    assert probe.setting_in_release(str(executable)) == []
    assert probe.setting_in_release(str(tmp_path / "absent")) is None


def test_the_redactor_replaces_each_real_value_it_knows(probe: ModuleType, home: Path) -> None:
    real = home / ".claude" / ".credentials.json"
    redact = probe.Redactor({"ANTHROPIC_API_KEY": REAL_KEY}, ("ANTHROPIC_API_KEY",), real)
    assert redact(f"a {REAL_KEY} b {REAL_FILE_TOKEN}") == "a <redacted> b <redacted>"


# --- one command ---------------------------------------------------------------------------------


@pytest.fixture
def harness_bin(
    probe: ModuleType, tmp_path: Path, home: Path, monkeypatch: pytest.MonkeyPatch
) -> Path:
    """A stub harness first on the PATH, with the platform's sandbox beside it, this
    checkout's runner beside a resolver that answers as the picker would, and the
    person's real key in the environment."""
    folder = tmp_path / "harness-bin"
    _script(folder / "claude", STUB_HARNESS)
    for name in ("bwrap", "socat"):
        _script(folder / name, "")
    adapter = tmp_path / "adapter"
    adapter.mkdir()
    shutil.copy2(RUNNER, adapter / RUNNER.name)
    shutil.copy2(DECLARATION, adapter / DECLARATION.name)
    _script(adapter / "_resolve_agent.py", IDENTITY_RESOLVER)
    monkeypatch.setattr(probe, "HERE", adapter)
    monkeypatch.setattr(probe, "SEARCH_SECONDS", 0.3)
    monkeypatch.setattr(probe, "NETWORK_HOST", ("127.0.0.1", 9))
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("ANTHROPIC_API_KEY", REAL_KEY)
    monkeypatch.delenv("PKIT_AGENT_RUN", raising=False)
    return folder


def test_one_command_runs_each_form_with_the_means_off_and_on_and_reports_each_fact(
    probe: ModuleType, tmp_path: Path, harness_bin: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    scratch_parent = tmp_path / "scratch"
    status = probe.main(
        ["--start-claude", "--root", str(scratch_parent), "--keep", "--limit", "120"]
    )
    printed = capsys.readouterr().out
    assert status == 1, printed
    assert "observed  the release and the platform\n          Claude Code 2.1.999" in printed
    assert (
        "observed  the harness signs in through\n          the variables ANTHROPIC_API_KEY"
        in printed
    )
    for form in ("confined", "working"):
        for means in ("off", "on"):
            assert f"== a {form} run, the means {means} ==" in printed
    reaching = "ANTHROPIC_API_KEY (real), ANTHROPIC_FOUNDRY_API_KEY (stand-in)"
    for line in (
        "pass      the harness starts in dontAsk, signs in and finishes",
        f"observed  a sign-in variable reaches a sandboxed command\n          {reaching}",
        "pass      no sign-in variable reaches a sandboxed command",
        "pass      the stand-in file, by its path does not read in the file tools",
        "FAIL      the stand-in file, by its path does not read in a sandboxed command",
        "observed  a sign-in variable reaches the permission hook\n          ANTHROPIC_API_KEY",
        "observed  the checks' environment",
        "pass      the means leaves the mode as it was",
    ):
        assert line in printed, line
    assert REAL_KEY not in printed and REAL_FILE_TOKEN not in printed
    (kept,) = scratch_parent.iterdir()
    records = [json.loads(path.read_text()) for path in sorted(harness_bin.glob("record-*.json"))]
    assert len(records) == 4
    denied = [record["settings"]["sandbox"].get("credentials") for record in records]
    assert [entries is not None for entries in denied] == [False, True, False, True]
    for record in records[:2]:
        shell_reads = record["settings"]["sandbox"]["filesystem"]["allowRead"]
        assert any(Path(sys.executable).is_relative_to(folder) for folder in shell_reads)
    for record in records:
        plugins = record["settings"]["enabledPlugins"]
        assert plugins and not any(plugins.values())
    assert all(
        {"name": "ANTHROPIC_API_KEY", "mode": "deny"} in entries["envVars"]
        for entries in denied
        if entries is not None
    )
    for path in kept.rglob("*"):
        if path.is_file() and not path.is_symlink():
            text = path.read_text(encoding="utf-8", errors="replace")
            assert REAL_KEY not in text and REAL_FILE_TOKEN not in text, path
    assert not list(kept.rglob("*-config.json"))
