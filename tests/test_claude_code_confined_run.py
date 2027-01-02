"""The confined form of the Claude Code adapter's agent runner (ADR-066 points 2 to 6, 8, 9
and 12; #1744).

- a confined request is read whole: its folders, its rules in their three forms and its
  exclusions, and a key it does not run is refused;
- each refusal before the start names its cause: the tested version range (empty as
  shipped), the platform's sandbox, the runner not being the working copy's own, the
  agent's definition, and the run's settings;
- the definition is the deploy's resolution of the file the deploy picks, in the
  methodology's shape, and only the description, the instructions, the tool access, the
  model and the effort are passed, under a name unique to the run; both fixers pass the
  check;
- the tool access is the reader's answer, a withheld list passed as `disallowedTools`, and
  a definition the reader or the adapter refuses refuses the run (ADR-085, ADR-086);
- the instructions end with the operational rules the request carries, after the body; a
  request that holds none, and a definition too long for one argument with them, are
  refused (ADR-123);
- the run's settings are its own, carry the denies of every settings file it leaves out,
  and hold the confined form's fixed values; they switch off the plugins built into the
  harness that the adapter declares for its release, and turn none on (#3884); the
  command line is the closed set; the environment holds only what the run needs, with
  the marker;
- the shell is denied the person's checkout and the folders where other programs or people
  leave files, by their real paths (ADR-118 point 6);
- the harness is given the run's temp folder by a short link, so the shell's temp files
  lie in the workspace, and the link is gone once the run ends (#3934);
- the start report is read, and a mismatch or a hook ends the run at once; the answer
  carries the agent's final message, never a tool's result, and the calls refused;
- the probe starts nothing without its flag, and its scratch repository holds what the
  runner's copy there needs to pass the probe agent.

A stub harness on a PATH the test builds stands in for `claude`: no real agent starts.
"""

from __future__ import annotations

import ast
import importlib
import importlib.util
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from project_kit import refs

REPO_ROOT = Path(__file__).resolve().parent.parent
ADAPTER = REPO_ROOT / ".pkit" / "adapters" / "claude-code"
RUNNER = ADAPTER / "run-agent.py"
DECLARATION = ADAPTER / "tool-access.json"
READER = REPO_ROOT / ".pkit" / "agents" / "tool_access.py"
OVERLAY_VALUES = REPO_ROOT / ".pkit" / "agents" / "overlay_values.py"
PICKER = REPO_ROOT / ".pkit" / "agents" / "definition_source.py"
RECORDS_READER = REPO_ROOT / ".pkit" / "lifecycle" / "capability_records.py"
PROBE = ADAPTER / "probe-confined-run.py"
REFS = REPO_ROOT / "src" / "project_kit" / "refs.py"

# The runner imports its sign-in module by name from its own folder, which a script's
# run puts first on the import path, and a load by path does not.
if str(ADAPTER) not in sys.path:
    sys.path.insert(0, str(ADAPTER))

KERNEL = importlib.import_module("_confined_probe_kernel")

# The operational rules a request carries, as the backbone composes them (ADR-123).
CARRIED = "**The operational rules of this project.** They bind.\n\n1. Žádný krok navíc.\n"

TESTED = ("2.1.300", "2.1.310")
RUN_TOOLS = ["Read", "Glob", "Grep", "Write", "Bash"]

INIT: dict[str, Any] = {
    "type": "system",
    "subtype": "init",
    "cwd": "/somewhere",
    "session_id": "s-1",
    "tools": RUN_TOOLS,
    "mcp_servers": [],
    "model": "claude-x",
    "permissionMode": "dontAsk",
    "slash_commands": [],
    "plugins": [],
}
TOOL_RESULT = {
    "type": "user",
    "message": {"content": [{"type": "tool_result", "content": "A TOOL'S RESULT"}]},
}
FINAL = "Fixer result (probe): none `x`: not-mine: it is not mine"
RESULT = {
    "type": "result",
    "subtype": "success",
    "is_error": False,
    "result": FINAL,
    "permission_denials": [
        {"tool_name": "Bash", "tool_use_id": "t-1", "tool_input": {"command": "gh pr list"}}
    ],
}

AGENT_FILE = """---
name: probe
description: A probe agent.
tools: [Read, Glob, Grep, Write, Bash]
storyboards:
  - storyboard.md
reads:
  paths:
    - README.md
owns: []
needs: []
gates: [COR-001]
---

You are the probe.
"""

# A resolver that answers the runner's pick as the picker would for an agent of the
# project's or core's place (ADR-087 point 2), and resolves a definition to its text.
IDENTITY_RESOLVER = (
    "import json, os, sys\n"
    "if sys.argv[1:2] == ['--pick']:\n"
    "    name = sys.argv[2]\n"
    "    for place in ('project', 'core'):\n"
    "        for file in (f'{name}.md', f'{name}/{name}.md'):\n"
    "            path = os.path.join('.pkit', 'agents', place, file)\n"
    "            if os.path.lexists(path):\n"
    "                answer = {'name': name, 'shipped': True, 'place': place,\n"
    "                          'agent': os.path.join(os.getcwd(), path)}\n"
    "                print(json.dumps(answer))\n"
    "                sys.exit(0)\n"
    "    print(json.dumps({'name': name, 'shipped': False}))\n"
    "    sys.exit(0)\n"
    "sys.stdout.write(open(sys.argv[1], encoding='utf-8').read())\n"
)

# A harness that answers `--version`, records how it was started, then prints
# the stream the test wrote beside it (a `SLEEP n` line waits) and exits.
STUB_HARNESS = """
import json, os, sys, time
here = os.path.dirname(os.path.abspath(sys.argv[0]))
if sys.argv[1:] == ["--version"]:
    print(open(os.path.join(here, "version")).read().strip() + " (Claude Code)")
    sys.exit(0)
record = {"argv": sys.argv[1:], "env": dict(os.environ), "cwd": os.getcwd(),
          "brief": sys.stdin.read(), "pid": os.getpid()}
open(os.path.join(here, "record.json"), "w").write(json.dumps(record))
for line in open(os.path.join(here, "stream.jsonl")):
    if line.startswith("SLEEP"):
        sys.stdout.flush()
        time.sleep(float(line.split()[1]))
        continue
    sys.stdout.write(line)
    sys.stdout.flush()
print("a warning", file=sys.stderr)
sys.exit(int(open(os.path.join(here, "exit")).read()))
"""

# The same harness, making a temp file as a sandboxed command would: in the folder
# `CLAUDE_CODE_TMPDIR` names, or, where that path is long, in a shared folder instead, as
# Claude Code's documentation has it (44 bytes in release 2.1.162, `/claude-<uid>`
# included). It also binds a socket in `TMPDIR` under a name as long as the sandbox's on
# Linux.
TEMP_HARNESS = (
    """
import json, os, pathlib, socket, sys
here = pathlib.Path(sys.argv[0]).resolve().parent
if sys.argv[1:] != ["--version"]:
    own = f"claude-{os.getuid()}"
    folder = os.path.join(os.environ["CLAUDE_CODE_TMPDIR"], own)
    if len(os.fsencode(folder)) > 44:
        folder = here / "shared" / own
    os.makedirs(folder, exist_ok=True)
    made = os.path.join(folder, "tmp.made-by-the-shell")
    open(made, "w").close()
    try:
        with socket.socket(socket.AF_UNIX) as bridge:
            bridge.bind(os.path.join(os.environ["TMPDIR"], "claude-socks-0123456789abcdef.sock"))
        bound = "bound"
    except OSError as exc:
        bound = str(exc)
    seen = {"made": os.path.realpath(made), "socket": bound}
    (here / "temp.json").write_text(json.dumps(seen))
"""
    + STUB_HARNESS
)


# The same harness, noting what lies beside the link its temp folder is named by.
LINK_HARNESS = (
    """
import json, os, pathlib, sys
here = pathlib.Path(sys.argv[0]).resolve().parent
if sys.argv[1:] != ["--version"]:
    beside = os.listdir(os.path.dirname(os.environ["TMPDIR"]))
    (here / "beside.json").write_text(json.dumps(beside))
"""
    + STUB_HARNESS
)


def _load(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _script(path: Path, body: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def _copy_tool_access(root: Path) -> None:
    """The agents area's reader of tool access, and the adapter's declaration of it,
    into the tree at *root*, as sync copies them, with the agents area's picker and
    the lifecycle's reader of capability records (ADR-087)."""
    adapter = root.joinpath(".pkit", "adapters", "claude-code")
    adapter.mkdir(parents=True, exist_ok=True)
    shutil.copy2(DECLARATION, adapter / DECLARATION.name)
    (root / ".pkit" / "agents").mkdir(parents=True, exist_ok=True)
    shutil.copy2(READER, root / ".pkit" / "agents" / READER.name)
    shutil.copy2(PICKER, root / ".pkit" / "agents" / PICKER.name)
    shutil.copy2(OVERLAY_VALUES, root / ".pkit" / "agents" / OVERLAY_VALUES.name)
    (root / ".pkit" / "lifecycle").mkdir(parents=True, exist_ok=True)
    shutil.copy2(RECORDS_READER, root / ".pkit" / "lifecycle" / RECORDS_READER.name)


@pytest.fixture
def runner() -> ModuleType:
    return _load(RUNNER, "claude_code_confined_runner_under_test")


def confirmed_everywhere(runner: ModuleType, release: str) -> tuple[Any, ...]:
    """The sign-in declaration with each route and means it ships confirmed on *release*,
    on every platform, for every kind of run, as root and not: the declaration a run of
    these tests passes, whose sign-in variable the shipped one confirms on no release
    the tested range of these tests holds (ADR-120 point 3)."""
    sign_in = runner.sign_in
    confirmations = tuple(
        sign_in.Confirmation(release, platform, sign_in.KINDS, root)
        for platform in sign_in.PLATFORMS
        for root in (False, True)
    )
    return tuple(
        sign_in.Declared(declared.route, declared.means, confirmations)
        for declared in sign_in.DECLARATION
    )


@dataclass
class Scene:
    clone: Path
    adapter: Path
    workspace: Path
    temp: Path
    pkit_folder: Path
    backbone: Path
    checkout: Path
    harness_bin: Path
    home: Path

    def request(self, **overrides: Any) -> dict[str, Any]:
        confined: dict[str, Any] = {
            "working_copy": str(self.clone),
            "workspace": str(self.workspace),
            "temp": str(self.temp),
            "pkit_folder": str(self.pkit_folder),
            "backbone_folders": [str(self.backbone)],
            "project_root": str(self.checkout),
            "rules": {
                "allow": [
                    {"tool": "Read", "folder": str(self.clone)},
                    {"tool": "Write", "folder": str(self.workspace)},
                    {"command": ["git", "-C", str(self.clone), "log"]},
                    {"command": ["pkit", "analysis", "propose"]},
                ],
                "deny": [{"tool": "Edit"}, {"command": ["gh"]}],
            },
            "excluded": [["pkit", "analysis", "propose"]],
        }
        confined.update(overrides.pop("confined", {}))
        request: dict[str, Any] = {
            "schema_version": 1,
            "agent": "probe",
            "brief": "Propose the fixes.",
            "limit_seconds": 30,
            "effort": None,
            "confined": confined,
            "carried_rules": CARRIED,
        }
        request.update(overrides)
        return request

    def env(self) -> dict[str, str]:
        return {
            "PATH": f"{self.harness_bin}{os.pathsep}{os.environ.get('PATH', '')}",
            "HOME": str(self.home),
            "USER": "someone",
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
            "ANTHROPIC_API_KEY": "a-key",
            "CLAUDE_CONFIG_DIR": str(self.home / ".claude"),
            "CLAUDE_CODE_TMPDIR": "/elsewhere",
            "TMPDIR": "/elsewhere",
            "HTTPS_PROXY": "http://proxy:3128",
            "no_proxy": "localhost",
            "ANTHROPIC_BASE_URL": "https://gateway",
            "UV_CACHE_DIR": "/a/cache",
            "UV_NO_CONFIG": "0",
            "PYTHONPATH": "/a/path",
            "PKIT_COMMAND_DEADLINE": "9999999999.0",
            "A_PERSONS_SECRET": "s",
        }

    def harness(self, events: list[Any], *, exit_code: int = 0, version: str = "2.1.302") -> None:
        """The stub harness, the stream it prints, its exit and its version."""
        _script(self.harness_bin / "claude", STUB_HARNESS)
        lines = [event if isinstance(event, str) else json.dumps(event) for event in events]
        (self.harness_bin / "stream.jsonl").write_text(
            "".join(line + "\n" for line in lines), encoding="utf-8"
        )
        (self.harness_bin / "exit").write_text(str(exit_code), encoding="utf-8")
        (self.harness_bin / "version").write_text(version, encoding="utf-8")

    def record(self) -> dict[str, Any]:
        return json.loads((self.harness_bin / "record.json").read_text(encoding="utf-8"))

    def started(self) -> bool:
        return (self.harness_bin / "record.json").exists()


@pytest.fixture
def scene(tmp_path: Path, runner: ModuleType, monkeypatch: pytest.MonkeyPatch) -> Scene:
    clone = tmp_path / "clone"
    adapter = clone.joinpath(".pkit", "adapters", "claude-code")
    _script(adapter / "_resolve_agent.py", IDENTITY_RESOLVER)
    _copy_tool_access(clone)
    agent = clone.joinpath(".pkit", "agents", "project", "probe", "probe.md")
    agent.parent.mkdir(parents=True)
    agent.write_text(AGENT_FILE, encoding="utf-8")
    workspace = clone / ".agent-workspace"
    temp = workspace / ".tmp"
    temp.mkdir(parents=True)
    built = Scene(
        clone=clone,
        adapter=adapter,
        workspace=workspace,
        temp=temp,
        pkit_folder=tmp_path / "run-bin",
        backbone=tmp_path / "backbone",
        checkout=tmp_path / "checkout",
        harness_bin=tmp_path / "harness-bin",
        home=tmp_path / "home",
    )
    for folder in (
        built.pkit_folder,
        built.backbone,
        built.checkout,
        built.harness_bin,
        built.home,
    ):
        folder.mkdir()
    monkeypatch.setattr(runner, "ADAPTER_FOLDER", adapter)
    monkeypatch.setattr(runner, "TESTED_RANGE", TESTED)
    monkeypatch.setattr(runner.sign_in, "DECLARATION", confirmed_everywhere(runner, "2.1.302"))
    monkeypatch.setattr(runner, "sandbox_gap", lambda _platform, _path: None)
    return built


def _run(runner: ModuleType, scene: Scene, **overrides: Any) -> dict[str, Any]:
    request = runner.read_request(json.dumps(scene.request(**overrides)))
    return runner.run(request, scene.env())


def _refusal(runner: ModuleType, scene: Scene, **overrides: Any) -> str:
    with pytest.raises(runner.Refused) as refused:
        _run(runner, scene, **overrides)
    return str(refused.value)


# --- the request --------------------------------------------------------------------------


def test_a_confined_request_takes_no_folder(runner: ModuleType, scene: Scene) -> None:
    request = scene.request(folder=str(scene.clone))
    with pytest.raises(runner.Refused, match=r"does not run: folder\. The confined form takes no"):
        runner.read_request(json.dumps(request))


@pytest.mark.parametrize(
    ("confined", "says"),
    [
        ({"settings": {}}, "confined carries keys this runner does not run: settings"),
        ({"working_copy": "relative"}, "working_copy 'relative' is not an absolute directory"),
        ({"temp": "/no/such/folder"}, "temp '/no/such/folder' is not an absolute directory"),
        ({"rules": {"allow": []}}, "rules are not an object of allow and deny"),
        ({"rules": {"allow": {}, "deny": []}}, "allow rules are not a list"),
        ({"excluded": [["uv"]]}, "excluded command \\['uv'\\] is not one the run's rules allow"),
        ({"excluded": "pkit"}, "excluded commands are not a list"),
    ],
)
def test_a_confined_object_it_does_not_run_is_refused(
    runner: ModuleType, scene: Scene, confined: dict[str, Any], says: str
) -> None:
    with pytest.raises(runner.Refused, match=says):
        runner.read_request(json.dumps(scene.request(confined=confined)))


def test_a_confined_object_lacking_a_key_is_refused(runner: ModuleType, scene: Scene) -> None:
    request = scene.request()
    del request["confined"]["project_root"]
    with pytest.raises(runner.Refused, match="confined lacks project_root"):
        runner.read_request(json.dumps(request))


def test_the_folders_lie_where_the_run_needs_them(
    runner: ModuleType, scene: Scene, tmp_path: Path
) -> None:
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    for confined, says in (
        ({"workspace": str(elsewhere)}, "workspace is not a folder inside its working copy"),
        ({"workspace": str(scene.clone)}, "workspace is not a folder inside its working copy"),
        ({"temp": str(elsewhere)}, "temp folder is not inside its workspace"),
        ({"temp": str(scene.workspace)}, "temp folder is not inside its workspace"),
        ({"pkit_folder": str(scene.temp)}, "pkit folder lies in its workspace"),
        ({"pkit_folder": str(scene.workspace)}, "pkit folder lies in its workspace"),
    ):
        with pytest.raises(runner.Refused, match=says):
            runner.read_request(json.dumps(scene.request(confined=confined)))


def test_a_workspace_that_is_a_link_is_refused(
    runner: ModuleType, scene: Scene, tmp_path: Path
) -> None:
    target = scene.clone / "real-workspace"
    (target / ".tmp").mkdir(parents=True)
    linked = scene.clone / "linked-workspace"
    linked.symlink_to(target)
    with pytest.raises(runner.Refused, match="workspace is not a folder inside"):
        runner.read_request(
            json.dumps(
                scene.request(confined={"workspace": str(linked), "temp": str(linked / ".tmp")})
            )
        )


# --- the rules, rendered ------------------------------------------------------------------


def test_each_rule_form_renders_as_the_harness_reads_it(runner: ModuleType) -> None:
    assert runner.render_rule({"tool": "Edit"}) == "Edit"
    assert runner.render_rule({"tool": "Read", "folder": "/abs/clone"}) == "Read(//abs/clone/**)"
    # A folder rule is written in its tool's rule family, the one the harness
    # matches the tool's path against.
    assert runner.render_rule({"tool": "Write", "folder": "/abs/ws/"}) == "Edit(//abs/ws/**)"
    assert runner.render_rule({"tool": "Grep", "folder": "/abs/clone"}) == "Read(//abs/clone/**)"
    assert runner.render_rule({"tool": "Glob", "folder": "/abs/clone"}) == "Read(//abs/clone/**)"
    assert runner.render_rule({"tool": "Bash", "folder": "/abs"}) == "Bash(//abs/**)"
    assert (
        runner.render_rule({"command": ["git", "-C", "/abs/clone", "log"]})
        == "Bash(git -C /abs/clone log:*)"
    )
    assert runner.render_rule({"command": ["pkit", "pm"]}) == "Bash(pkit pm:*)"


@pytest.mark.parametrize(
    "token",
    [
        "two words",
        "tab\there",
        "it's",
        'say"',
        "back`tick",
        "star*",
        "(open",
        "close)",
        "nul\x00",
        "",
    ],
)
def test_a_command_token_that_could_widen_its_rule_is_refused(
    runner: ModuleType, token: str
) -> None:
    with pytest.raises(runner.Refused, match="command token"):
        runner.render_rule({"command": ["git", token]})


@pytest.mark.parametrize(
    "rule",
    [
        {"tool": "Read", "folder": "relative/path"},
        {"tool": "Read", "folder": "/abs/*/x"},
        {"tool": "Read", "folder": "/abs/../etc"},
        {"tool": "Read", "folder": "/abs/(x)"},
        {"tool": "Bash(rm:*)"},
        {"tool": "Read", "command": ["ls"]},
        {"command": []},
        {"command": "git log"},
        ["Read"],
    ],
)
def test_a_rule_outside_the_three_forms_is_refused(runner: ModuleType, rule: Any) -> None:
    with pytest.raises(runner.Refused):
        runner.render_rule(rule)


# --- the run's settings -------------------------------------------------------------------


def _settings_file(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")


def test_the_settings_are_the_runs_own_with_the_denies_of_each_file_left_out(
    runner: ModuleType, scene: Scene
) -> None:
    # A deny the tool list already holds is not copied: `Edit` alone would take
    # `Write` away from the workspace. `Edit(path)` is copied, since the harness
    # matches `Write` against it.
    _settings_file(
        scene.home / ".claude" / "settings.json",
        {
            "permissions": {
                "deny": ["Bash(sudo:*)", "Edit", "WebFetch(domain:x.com)", "Edit(//etc/**)"],
                "allow": ["Bash(gh:*)"],
            },
            "hooks": {},
        },
    )
    _settings_file(
        scene.clone / ".claude" / "settings.json", {"permissions": {"deny": ["Read(~/.ssh/**)"]}}
    )
    _settings_file(
        scene.checkout / ".claude" / "settings.json", {"permissions": {"deny": ["Bash(rm -rf:*)"]}}
    )
    _settings_file(
        scene.checkout / ".claude" / "settings.local.json",
        {"permissions": {"deny": ["Bash(sudo:*)"], "defaultMode": "bypassPermissions"}},
    )
    confined, git = scene.request()["confined"], runner.find_git(scene.env())
    means = runner.sign_in_means(scene.env())
    lists = runner.read_lists(confined, git)
    settings = runner.run_settings(confined, scene.env(), (2, 1, 302), lists, means)
    assert settings == {
        "permissions": {
            "blockReadsExemptPaths": lists.get(runner.EXEMPT_PATHS),
            "allow": [
                f"Read(/{scene.clone}/**)",
                f"Edit(/{scene.workspace}/**)",
                f"Bash(git -C {scene.clone} log:*)",
                "Bash(pkit analysis propose:*)",
            ],
            "deny": [
                "Bash(gh:*)",
                "Bash(sudo:*)",
                "Edit(//etc/**)",
                "Read(~/.ssh/**)",
                "Bash(rm -rf:*)",
                *means.denies,
            ],
            "defaultMode": "dontAsk",
            "disableBypassPermissionsMode": "disable",
            "blockReadsOutsideWorkingDirectories": True,
        },
        "sandbox": {
            "enabled": True,
            "failIfUnavailable": True,
            "autoAllowBashIfSandboxed": False,
            "allowUnsandboxedCommands": False,
            "excludedCommands": ["pkit analysis propose"],
            "network": {"allowedDomains": []},
            "filesystem": {
                "allowRead": lists.get(runner.SHELL_READS),
                "denyRead": lists.get(runner.SHELL_DENIES),
            },
            "credentials": means.credentials,
        },
        "autoMemoryEnabled": False,
        "enabledPlugins": {},
    }
    runner.check_settings(settings, lists, means)


def _rules(scene: Scene, *deny: dict[str, Any], allow: list[Any] | None = None) -> dict[str, Any]:
    rules = dict(scene.request()["confined"]["rules"])
    rules["deny"] = list(deny)
    if allow is not None:
        rules["allow"] = allow
    return rules


@pytest.mark.parametrize(
    "deny",
    [
        {"tool": "Edit"},
        {"tool": "MultiEdit"},
        {"tool": "NotebookEdit"},
        {"tool": "WebFetch"},
        {"tool": "Edit", "folder": "/anywhere"},
    ],
)
def test_a_deny_of_a_tool_outside_the_runs_is_held_by_the_tool_list(
    runner: ModuleType, scene: Scene, deny: dict[str, Any]
) -> None:
    assert runner.held_denies(_rules(scene, deny)) == []


def test_a_deny_apart_from_every_allow_is_held_natively(runner: ModuleType, scene: Scene) -> None:
    denies = [
        {"command": ["gh"]},
        {"command": ["git", "-C", str(scene.clone), "push"]},
        {"command": ["pkit", "pm"]},
        {"tool": "Read", "folder": "/etc"},
        {"tool": "Write", "folder": str(scene.clone / "src")},
    ]
    assert runner.held_denies(_rules(scene, *denies)) == [
        "Bash(gh:*)",
        f"Bash(git -C {scene.clone} push:*)",
        "Bash(pkit pm:*)",
        "Read(//etc/**)",
        f"Edit(/{scene.clone}/src/**)",
    ]


@pytest.mark.parametrize(
    ("deny", "allow"),
    [
        ({"command": ["pkit"]}, "Bash(pkit analysis propose:*)"),
        ({"command": ["git", "-C"]}, "Bash(git -C"),
        ({"tool": "Bash"}, "Bash(git -C"),
        ({"tool": "Read", "folder": "/"}, "Read(/"),
        ({"tool": "Grep"}, "Read(/"),
        ({"tool": "Write"}, "Edit(/"),
        ({"tool": "Write", "folder": "WORKSPACE"}, "Edit(/"),
        ({"tool": "Glob", "folder": "WORKSPACE/deeper"}, "Read(/"),
    ],
)
def test_a_deny_that_would_take_away_an_allow_refuses_the_run(
    runner: ModuleType, scene: Scene, deny: dict[str, Any], allow: str
) -> None:
    if "folder" in deny:
        deny = {**deny, "folder": deny["folder"].replace("WORKSPACE", str(scene.workspace))}
    with pytest.raises(runner.Refused) as refused:
        runner.held_denies(_rules(scene, deny))
    reason = str(refused.value)
    assert f"the deny {runner.render_rule(deny)} would take away the allow {allow}" in reason
    assert "same rule family" in reason
    scene.harness([INIT, RESULT])
    request = scene.request()
    request["confined"]["rules"]["deny"] = [deny]
    with pytest.raises(runner.Refused, match="would take away the allow"):
        runner.run(runner.read_request(json.dumps(request)), scene.env())
    assert not scene.started()


def test_the_user_settings_are_found_without_a_config_folder(
    runner: ModuleType, scene: Scene
) -> None:
    env = {"HOME": str(scene.home)}
    paths = runner.left_out_settings(env, scene.clone, scene.checkout)
    assert paths[0] == scene.home / ".claude" / "settings.json"
    env["CLAUDE_CONFIG_DIR"] = "/config"
    assert runner.left_out_settings(env, scene.clone, scene.checkout)[0] == Path(
        "/config/settings.json"
    )


@pytest.mark.parametrize(
    ("data", "says"),
    [
        ("{not json", "cannot be read"),
        ([1], "not a JSON object"),
        ({"permissions": []}, "permissions are no object"),
        ({"permissions": {"deny": "Bash(sudo:*)"}}, "are not a list of rules"),
    ],
)
def test_a_settings_file_whose_denies_cannot_be_read_refuses_the_run(
    runner: ModuleType, scene: Scene, data: Any, says: str
) -> None:
    _settings_file(scene.checkout / ".claude" / "settings.local.json", data)
    scene.harness([INIT, RESULT])
    assert says in _refusal(runner, scene)
    assert not scene.started()


def test_a_deny_the_harness_schema_would_reject_refuses_the_run(
    runner: ModuleType, scene: Scene
) -> None:
    _settings_file(scene.home / ".claude" / "settings.json", {"permissions": {"deny": ["bash(x)"]}})
    scene.harness([INIT, RESULT])
    reason = _refusal(runner, scene)
    assert "fail the harness's settings schema" in reason
    assert "'bash(x)' names a tool that does not start with a capital" in reason
    assert not scene.started()


def test_the_settings_built_for_a_release_with_built_in_plugins_pass_the_check(
    runner: ModuleType, scene: Scene
) -> None:
    confined, git = scene.request()["confined"], runner.find_git(scene.env())
    means = runner.sign_in_means(scene.env())
    lists = runner.read_lists(confined, git)
    settings = runner.run_settings(confined, scene.env(), (2, 1, 337), lists, means)
    runner.check_settings(settings, lists, means)


def _shell_reads(settings: dict[str, Any]) -> list[str]:
    """The settings' list of the shell's reads, made where they hold none."""
    reads: list[str] = settings["sandbox"].setdefault("filesystem", {}).setdefault("allowRead", [])
    return reads


def _shell_denies(settings: dict[str, Any]) -> list[str]:
    """The settings' list of the shell's denied reads, made where they hold none."""
    denies: list[str] = settings["sandbox"].setdefault("filesystem", {}).setdefault("denyRead", [])
    return denies


def _plugins(settings: dict[str, Any], entries: dict[str, Any]) -> None:
    settings["enabledPlugins"] = {**settings.get("enabledPlugins", {}), **entries}


@pytest.mark.parametrize(
    ("change", "says"),
    [
        (lambda s: s.update(hooks={}), "hooks is not a key the runner writes"),
        (lambda s: s["sandbox"].update(enableWeakerNetworkIsolation=True), "not a key"),
        (lambda s: s["permissions"].update(defaultMode="auto"), 'defaultMode is not "dontAsk"'),
        (lambda s: s["permissions"].update(defaultMode="yolo"), "'yolo' is not one of"),
        (lambda s: s["sandbox"].update(autoAllowBashIfSandboxed=True), "autoAllowBash"),
        (lambda s: s["sandbox"].update(allowUnsandboxedCommands=True), "allowUnsandboxed"),
        (lambda s: s["sandbox"]["network"].update(allowedDomains=["x.com"]), "allowedDomains"),
        (lambda s: s.update(autoMemoryEnabled="no"), "autoMemoryEnabled is not a boolean"),
        (
            lambda s: s["permissions"].update(blockReadsOutsideWorkingDirectories=False),
            "blockReadsOutsideWorkingDirectories is not true",
        ),
        (lambda s: s["permissions"]["allow"].append("Read(x:*)"), "the :* prefix form"),
        (lambda s: s["permissions"]["allow"].append("mcp__s__t(x)"), "MCP tool a pattern"),
        (lambda s: s["permissions"]["deny"].append("Bash(:*)"), "no prefix before :*"),
        (lambda s: s["permissions"]["deny"].append("Bash(x"), "not of the form"),
        (
            lambda s: _plugins(s, {"cc-plugin-verbs@builtin": True}),
            "enabledPlugins sets 'cc-plugin-verbs@builtin' to true; a confined run only "
            "switches a plugin off",
        ),
        (lambda s: _plugins(s, {"some-plugin@market": ["1.0.0"]}), "only switches a plugin off"),
        (lambda s: s.update(enabledPlugins=["cc-plugin-verbs@builtin"]), "is not an object"),
        (
            lambda s: _plugins(s, {"cc-plugin-verbs": False}),
            "enabledPlugins key 'cc-plugin-verbs' is not a plugin's id",
        ),
        (
            lambda s: s["permissions"].setdefault("blockReadsExemptPaths", []).append("/x"),
            "permissions.blockReadsExemptPaths is not [",
        ),
        (
            lambda s: s["permissions"].pop("blockReadsExemptPaths", None),
            "permissions.blockReadsExemptPaths is not [",
        ),
        (
            lambda s: _shell_reads(s).append("/elsewhere"),
            "sandbox.filesystem.allowRead is not [",
        ),
        (
            lambda s: _shell_denies(s).append("/elsewhere"),
            "sandbox.filesystem.denyRead is not [",
        ),
        (
            lambda s: s["sandbox"].get("filesystem", {}).pop("denyRead", None),
            "sandbox.filesystem.denyRead is not [",
        ),
        (
            lambda s: s["sandbox"].setdefault("filesystem", {}).update(allowWrite=[]),
            "sandbox.filesystem.allowWrite is not a key the runner writes",
        ),
        (
            lambda s: s["sandbox"]["credentials"]["envVars"][0].update(mode="mask"),
            "is in the mode 'mask'; a confined run only denies",
        ),
        (
            lambda s: s["sandbox"]["credentials"]["files"].append({"path": "x", "mode": "deny"}),
            'entry {"path": "x", "mode": "deny"} is not an object of path and mode',
        ),
        (
            lambda s: s["sandbox"]["credentials"]["envVars"].pop(),
            "sandbox.credentials is not {",
        ),
        (lambda s: s["sandbox"].pop("credentials"), "sandbox.credentials is not {"),
    ],
)
def test_settings_outside_the_schema_or_the_confined_form_are_refused(
    runner: ModuleType, scene: Scene, change: Any, says: str
) -> None:
    confined, git = scene.request()["confined"], runner.find_git(scene.env())
    means = runner.sign_in_means(scene.env())
    lists = runner.read_lists(confined, git)
    settings = runner.run_settings(confined, scene.env(), (2, 1, 337), lists, means)
    change(settings)
    with pytest.raises(runner.Refused, match=re.escape(says)):
        runner.check_settings(settings, lists, means)


# --- the read block's lists (ADR-118) -------------------------------------------------------


def _passed_settings(scene: Scene) -> dict[str, Any]:
    """The settings the harness was started with."""
    argv = scene.record()["argv"]
    settings: dict[str, Any] = json.loads(argv[argv.index("--settings") + 1])
    return settings


def _each_spelling(*folders: str) -> set[str]:
    return {spelling for folder in folders for spelling in (folder, os.path.realpath(folder))}


def test_a_confined_run_lifts_the_read_block_for_the_clone_and_for_its_programs_to_the_shell(
    runner: ModuleType, scene: Scene
) -> None:
    scene.harness([INIT, RESULT])
    _run(runner, scene)
    settings = _passed_settings(scene)
    git = shutil.which("git", path=scene.env()["PATH"])
    assert git is not None
    git = os.path.abspath(git)
    assert settings["permissions"]["blockReadsOutsideWorkingDirectories"] is True
    # The file tools read the clone alone through the block.
    assert settings["permissions"].get("blockReadsExemptPaths") == [str(scene.clone)]
    # The shell reads the clone, the run's pkit, the backbone's code, git and the folder of
    # the short link to the run's temp folder.
    shell = settings["sandbox"].get("filesystem", {}).get("allowRead", [])
    assert shell[:3] == [str(scene.clone), str(scene.pkit_folder), str(scene.backbone)]
    assert set(shell[3:]) == _each_spelling(
        os.path.dirname(git),
        os.path.dirname(os.path.realpath(git)),
        os.path.dirname(scene.record()["env"]["TMPDIR"]),
    )


def test_a_clone_reached_through_a_link_is_listed_as_named_and_as_its_real_path(
    runner: ModuleType, scene: Scene, tmp_path: Path
) -> None:
    linked = tmp_path / "linked-clone"
    linked.symlink_to(scene.clone)
    workspace = linked / ".agent-workspace"
    scene.harness([INIT, RESULT])
    _run(
        runner,
        scene,
        confined={
            "working_copy": str(linked),
            "workspace": str(workspace),
            "temp": str(workspace / ".tmp"),
        },
    )
    settings = _passed_settings(scene)
    both = [str(linked), str(scene.clone)]
    assert settings["permissions"].get("blockReadsExemptPaths") == both
    assert settings["sandbox"].get("filesystem", {}).get("allowRead", [])[:2] == both


@pytest.mark.parametrize(
    "allow",
    [
        lambda scene: {"tool": "Read", "folder": str(scene.checkout)},
        lambda scene: {"tool": "Grep", "folder": str(scene.checkout)},
        lambda scene: {"tool": "Glob", "folder": f"{scene.clone}-sibling"},
        lambda scene: {"tool": "Read", "folder": str(scene.clone / "out-link")},
        lambda _scene: {"tool": "Read"},
        lambda _scene: {"tool": "Glob"},
    ],
    ids=["outside", "grep-outside", "sibling", "link-out", "whole-read", "whole-glob"],
)
def test_a_read_allow_that_reaches_past_the_clone_refuses_the_run(
    runner: ModuleType, scene: Scene, allow: Any
) -> None:
    (scene.clone / "out-link").symlink_to(scene.checkout)
    rules = scene.request()["confined"]["rules"]
    rules["allow"].append(allow(scene))
    with pytest.raises(runner.Refused, match="lets a file tool read past the clone"):
        runner.read_request(json.dumps(scene.request(confined={"rules": rules})))


def test_a_deny_outside_the_clone_is_left_alone(runner: ModuleType, scene: Scene) -> None:
    rules = scene.request()["confined"]["rules"]
    rules["deny"] = [{"tool": "Read", "folder": str(scene.checkout)}]
    scene.harness([INIT, RESULT])
    answered = _run(runner, scene, confined={"rules": rules})
    assert answered["ending"] == "finished"
    assert f"Read(/{scene.checkout}/**)" in _passed_settings(scene)["permissions"]["deny"]


# --- the folders the shell is denied (ADR-118 point 6) ----------------------------------------


@pytest.fixture
def persons_temp(runner: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """The temp folder macOS names for this account, whatever system the test runs on."""
    folder = tmp_path / "persons-temp"
    folder.mkdir()
    named = {runner.shared_folders.DARWIN_USER_TEMP_DIR: f"{folder}/"}
    monkeypatch.setattr(runner.shared_folders.os, "confstr", named.get)
    return folder


def _denied(scene: Scene) -> list[str] | None:
    """What the harness was started with as the shell's denied reads."""
    denied: list[str] | None = (
        _passed_settings(scene)["sandbox"].get("filesystem", {}).get("denyRead")
    )
    return denied


LINUX_FOLDERS = (
    "/tmp",
    "/var/tmp",
    "/mnt",
    "/media",
    "/run/media",
    "/dev/shm",
    "/run/user/4711",
)


@pytest.mark.parametrize(
    ("platform", "folders"),
    [
        ("linux", LINUX_FOLDERS),
        ("linux-gnu", LINUX_FOLDERS),
        ("darwin", ("/tmp", "/var/tmp", "/Users/Shared", "/Volumes")),
    ],
)
def test_a_confined_run_denies_the_shell_the_checkout_and_the_platforms_shared_folders(
    runner: ModuleType,
    scene: Scene,
    persons_temp: Path,
    monkeypatch: pytest.MonkeyPatch,
    platform: str,
    folders: tuple[str, ...],
) -> None:
    """Each there or not: no machine the test runs on holds a runtime folder of this id."""
    monkeypatch.setattr(runner.sys, "platform", platform)
    monkeypatch.setattr(runner.shared_folders.os, "getuid", lambda: 4711)
    scene.harness([INIT, RESULT])
    assert _run(runner, scene)["ending"] == "finished"
    persons = [str(persons_temp)] if platform == "darwin" else []
    expected = [str(scene.checkout), *(os.path.realpath(folder) for folder in folders), *persons]
    assert _denied(scene) == list(dict.fromkeys(expected))


def test_each_denied_folder_is_named_by_its_real_path_alone(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """On macOS a deny that names `/tmp`, itself a link, keeps the run's own short link from
    resolving, and one that names `/private/tmp` does not."""
    shared, checkout = tmp_path / "shared", tmp_path / "linked-checkout"
    (tmp_path / "real-shared").mkdir()
    shared.symlink_to(tmp_path / "real-shared")
    checkout.symlink_to(scene.checkout)
    monkeypatch.setattr(runner.sys, "platform", "linux")
    monkeypatch.setattr(runner.shared_folders, "SHARED", {"linux": (str(shared),)})
    (tmp_path / "run-user").mkdir()
    (tmp_path / "real-runtime").mkdir()
    (tmp_path / "run-user" / str(os.getuid())).symlink_to(tmp_path / "real-runtime")
    monkeypatch.setattr(runner.shared_folders, "RUNTIME_FOLDERS", str(tmp_path / "run-user"))
    scene.harness([INIT, RESULT])
    _run(runner, scene, confined={"project_root": str(checkout)})
    real = [str(tmp_path / name) for name in ("real-shared", "real-runtime")]
    assert _denied(scene) == [str(scene.checkout), *real]


def test_the_shell_reads_the_short_links_folder_and_the_link_is_all_it_holds(
    runner: ModuleType, scene: Scene
) -> None:
    """The link lies in a folder the shell is denied, so the run lists the link's own."""
    scene.harness([INIT, RESULT])
    _script(scene.harness_bin / "claude", LINK_HARNESS)
    _run(runner, scene)
    link = Path(scene.record()["env"]["TMPDIR"])
    reads = _passed_settings(scene)["sandbox"]["filesystem"]["allowRead"]
    assert {str(link.parent), os.path.realpath(link.parent)} <= set(reads)
    assert str(link) not in reads
    beside = json.loads((scene.harness_bin / "beside.json").read_text(encoding="utf-8"))
    assert beside == [link.name]


@pytest.mark.parametrize("linked", [False, True], ids=["named", "real"])
def test_a_checkout_whose_path_holds_a_pattern_character_refuses_the_run(
    runner: ModuleType, scene: Scene, tmp_path: Path, linked: bool
) -> None:
    """A deny would read the character as a pattern, and might not hold."""
    checkout = tmp_path / "work (old)"
    checkout.mkdir()
    named = checkout
    if linked:
        named = tmp_path / "work"
        named.symlink_to(checkout)
    with pytest.raises(runner.Refused, match="project_root holds a character"):
        runner.read_request(json.dumps(scene.request(confined={"project_root": str(named)})))


@pytest.mark.parametrize("named", [None, ""])
def test_a_mac_that_names_no_temp_folder_of_the_persons_refuses_the_run(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch, named: str | None
) -> None:
    monkeypatch.setattr(runner.sys, "platform", "darwin")
    monkeypatch.setattr(runner.shared_folders.os, "confstr", lambda _name: named)
    scene.harness([INIT, RESULT])
    says = "the folders a confined run's shell is denied cannot be named"
    assert says in _refusal(runner, scene)
    assert not scene.started()


def test_a_git_in_the_persons_home_folder_refuses_the_run(runner: ModuleType, scene: Scene) -> None:
    _script(scene.home / "bin" / "git", "print('a git of the person')\n")
    scene.harness([INIT, RESULT])
    env = {
        **scene.env(),
        "PATH": os.pathsep.join((str(scene.harness_bin), str(scene.home / "bin"), "/usr/bin")),
    }
    request = runner.read_request(json.dumps(scene.request()))
    with pytest.raises(runner.Refused, match=r"git lies in .*lies in the person's home folder"):
        runner.run(request, env)
    assert not scene.started()


@pytest.mark.parametrize(
    ("folder", "says"),
    [
        (lambda _scene: Path("/"), "is the root of the file system"),
        (lambda scene: scene.home.parent, "holds the person's home folder"),
        (lambda scene: scene.checkout, "holds, is or lies in the person's checkout"),
        (lambda scene: scene.checkout / "venv", "holds, is or lies in the person's checkout"),
    ],
    ids=["root", "holding-home", "the-checkout", "in-the-checkout"],
)
def test_a_backbone_folder_that_opens_the_persons_files_refuses_the_run(
    runner: ModuleType, scene: Scene, folder: Any, says: str
) -> None:
    named = folder(scene)
    named.mkdir(exist_ok=True)
    scene.harness([INIT, RESULT])
    reason = _refusal(runner, scene, confined={"backbone_folders": [str(named)]})
    assert f"the backbone's code lies in {named}, which {says}" in reason
    assert not scene.started()


@pytest.mark.parametrize(
    "folders",
    [["relative"], ["/no/such/folder"], "/", [None]],
)
def test_backbone_folders_that_are_not_absolute_directories_are_refused(
    runner: ModuleType, scene: Scene, folders: Any
) -> None:
    with pytest.raises(runner.Refused, match="backbone"):
        runner.read_request(json.dumps(scene.request(confined={"backbone_folders": folders})))


# --- refusals before the start ------------------------------------------------------------


def test_as_shipped_every_confined_run_is_refused_until_the_probe_widens_the_range(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    shipped = _load(RUNNER, "claude_code_runner_as_shipped")
    assert shipped.TESTED_RANGE == ()
    monkeypatch.setattr(runner, "TESTED_RANGE", ())
    scene.harness([INIT, RESULT])
    reason = _refusal(runner, scene)
    assert "the range is empty until the adapter's author runs the probe" in reason
    assert "probe-confined-run.py" in reason
    assert not scene.started()


@pytest.mark.parametrize("version", ["2.1.299", "2.1.311", "3.0.0"])
def test_a_harness_outside_the_tested_range_is_refused(
    runner: ModuleType, scene: Scene, version: str
) -> None:
    scene.harness([INIT, RESULT], version=version)
    reason = _refusal(runner, scene)
    assert f"version {version} lies outside the range" in reason
    assert "2.1.300 to 2.1.310" in reason
    assert not scene.started()


def test_a_platform_with_no_sandbox_is_refused(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(runner, "sandbox_gap", lambda _platform, _path: "no box here")
    scene.harness([INIT, RESULT])
    assert "the harness cannot sandbox the run: no box here" in _refusal(runner, scene)
    assert not scene.started()


def test_the_sandbox_each_platform_needs(
    runner: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(runner, "MACOS_SANDBOX", str(tmp_path / "sandbox-exec"))
    assert "is not there" in runner.sandbox_gap("darwin", "")
    _script(tmp_path / "sandbox-exec", "")
    assert runner.sandbox_gap("darwin", "") is None
    empty = tmp_path / "empty"
    empty.mkdir()
    assert (
        runner.sandbox_gap("linux", str(empty))
        == "the sandbox needs bwrap and socat on the run's PATH"
    )
    _script(empty / "bwrap", "")
    assert runner.sandbox_gap("linux", str(empty)) == "the sandbox needs socat on the run's PATH"
    _script(empty / "socat", "")
    assert runner.sandbox_gap("linux", str(empty)) is None
    assert "offers no sandbox" in runner.sandbox_gap("win32", str(empty))


def test_a_runner_that_is_not_the_working_copys_own_is_refused(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(runner, "ADAPTER_FOLDER", ADAPTER)
    scene.harness([INIT, RESULT])
    assert "not in the working copy's adapter folder" in _refusal(runner, scene)
    assert not scene.started()


def test_no_harness_on_path_is_refused(runner: ModuleType, scene: Scene) -> None:
    request = runner.read_request(json.dumps(scene.request()))
    with pytest.raises(runner.Refused, match="`claude` command line is not on PATH"):
        runner.run(request, {**scene.env(), "PATH": str(scene.pkit_folder)})


# --- the harness's sign-in (ADR-120) ------------------------------------------------------


def _settings(scene: Scene) -> dict[str, Any]:
    argv = scene.record()["argv"]
    return json.loads(argv[argv.index("--settings") + 1])


def _declaring(
    runner: ModuleType, *, but: tuple[str, str] | None = None, root: bool = False
) -> tuple[Any, ...]:
    """The declaration with every route and means confirmed on 2.1.302 on this platform
    for a confined run, as root where *root*, save the route and means *but* names."""
    sign_in = runner.sign_in
    here = sign_in.Confirmation("2.1.302", sign_in.platform_of(sys.platform), ("confined",), root)
    return tuple(
        sign_in.Declared(d.route, d.means, () if (d.route, d.means) == but else (here,))
        for d in sign_in.DECLARATION
    )


def test_a_confined_runs_settings_deny_every_sign_in_variable_and_each_sign_in_file(
    runner: ModuleType, scene: Scene
) -> None:
    """Each name on the list, set or not, and the harness's credentials file in its
    configuration folder, in the credential setting and in a native Read deny
    (ADR-120 point 2)."""
    credentials = scene.home / ".claude" / ".credentials.json"
    credentials.parent.mkdir()
    credentials.write_text("{}", encoding="utf-8")
    scene.harness([INIT, RESULT])
    assert _run(runner, scene)["ending"] == "finished"
    settings = _settings(scene)
    denied = settings["sandbox"]["credentials"]
    assert denied["envVars"] == [
        {"name": name, "mode": "deny"} for name in runner.sign_in.SIGN_IN_VARIABLES
    ]
    real = os.path.realpath(credentials)
    assert {"path": real, "mode": "deny"} in denied["files"]
    assert f"Read(/{real})" in settings["permissions"]["deny"]
    if sys.platform.startswith("linux"):
        assert "Read(//proc/**)" in settings["permissions"]["deny"]


def test_a_route_the_declaration_confirms_no_means_for_is_refused_before_the_start(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The shipped declaration confirms no means on the scene's release, so the sign-in
    variable the scene carries is refused, named with the release and the platform
    (ADR-120 point 3)."""
    shipped = _load(ADAPTER / "_sign_in.py", "claude_code_sign_in_as_shipped")
    monkeypatch.setattr(runner.sign_in, "DECLARATION", shipped.DECLARATION)
    scene.harness([INIT, RESULT])
    reason = _refusal(runner, scene)
    platform = runner.sign_in.platform_of(sys.platform)
    assert "a route to the harness's sign-in stays open" in reason
    assert "a sign-in variable, to a command of the shell (ANTHROPIC_API_KEY)" in reason
    assert f"for no confined run on release 2.1.302 on {platform}" in reason
    assert not scene.started()


def test_a_route_whose_means_alone_is_unconfirmed_is_refused_naming_it(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    declaration = _declaring(runner, but=("variable-to-shell", "credential-setting"))
    monkeypatch.setattr(runner.sign_in, "DECLARATION", declaration)
    scene.harness([INIT, RESULT])
    reason = _refusal(runner, scene)
    assert "the sandbox's credential setting, denying it confirmed for no confined run" in reason
    assert "the process table" not in reason
    assert not scene.started()


def test_a_run_as_root_is_refused_where_no_confirmation_ran_as_root(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(runner.sign_in, "DECLARATION", _declaring(runner))
    monkeypatch.setattr(runner.sign_in, "runs_as_root", lambda: True)
    scene.harness([INIT, RESULT])
    reason = _refusal(runner, scene)
    assert "for no confined run on release 2.1.302 on" in reason
    assert ", as root" in reason
    assert not scene.started()
    monkeypatch.setattr(runner.sign_in, "DECLARATION", _declaring(runner, root=True))
    assert _run(runner, scene)["ending"] == "finished"


def test_a_run_as_root_whose_only_sign_in_is_the_credentials_file_is_refused(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The credentials file under the home opens no route, and no probe ran as root, so
    the run is refused for root alone (ADR-120 point 3). The platform's store is held
    empty, since a harness that signs in through its file keeps no entry there."""
    credentials = scene.home / ".claude" / ".credentials.json"
    credentials.parent.mkdir()
    credentials.write_text("{}", encoding="utf-8")
    env = {name: value for name, value in scene.env().items() if name != "ANTHROPIC_API_KEY"}
    monkeypatch.setattr(runner.sign_in, "STORE_PLATFORMS", ())
    monkeypatch.setattr(runner.sign_in, "DECLARATION", _declaring(runner))
    scene.harness([INIT, RESULT])
    request = runner.read_request(json.dumps(scene.request()))
    assert runner.run(request, env)["ending"] == "finished"
    monkeypatch.setattr(runner.sign_in, "runs_as_root", lambda: True)
    with pytest.raises(runner.Refused, match=r"as root on release 2\.1\.302 on"):
        runner.run(request, env)
    monkeypatch.setattr(runner.sign_in, "DECLARATION", _declaring(runner, root=True))
    assert runner.run(request, env)["ending"] == "finished"


def test_a_sign_in_file_in_a_folder_the_shell_reads_is_refused_whatever_is_declared(
    runner: ModuleType, scene: Scene
) -> None:
    """No deny binds the shell inside a folder it reads (ADR-118 point 3), so the scene's
    declaration, which confirms every means, starts no run."""
    planted = scene.clone / "key.json"
    planted.write_text("{}", encoding="utf-8")
    scene.harness([INIT, RESULT])
    request = runner.read_request(json.dumps(scene.request()))
    env = {**scene.env(), "GOOGLE_APPLICATION_CREDENTIALS": str(planted)}
    with pytest.raises(runner.Refused) as refused:
        runner.run(request, env)
    assert f"the sign-in file {planted} lies in" in str(refused.value)
    assert "a folder the run's shell reads, where no deny binds the shell" in str(refused.value)
    assert not scene.started()


@pytest.mark.parametrize(
    ("folder", "means"),
    [(False, "credential-setting"), (True, "credential-setting-folder")],
)
def test_a_sign_in_file_outside_the_home_and_the_runs_reads_needs_its_deny_confirmed(
    runner: ModuleType,
    scene: Scene,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    folder: bool,
    means: str,
) -> None:
    """The run's reads close a sign-in file under the home; one elsewhere is closed by
    its deny, a file's or a folder's, only where the declaration confirms it (ADR-120
    points 2 and 3)."""
    planted = tmp_path / "elsewhere" / "key"
    if folder:
        planted.mkdir(parents=True)
    else:
        planted.parent.mkdir()
        planted.write_text("{}", encoding="utf-8")
    request = runner.read_request(json.dumps(scene.request()))
    env = {**scene.env(), "GOOGLE_APPLICATION_CREDENTIALS": str(planted)}
    monkeypatch.setattr(
        runner.sign_in, "DECLARATION", _declaring(runner, but=("file-to-shell", means))
    )
    scene.harness([INIT, RESULT])
    with pytest.raises(runner.Refused) as refused:
        runner.run(request, env)
    assert f"a sign-in file or folder, to a command of the shell ({planted})" in str(refused.value)
    assert not scene.started()
    monkeypatch.setattr(runner.sign_in, "DECLARATION", _declaring(runner))
    assert runner.run(request, env)["ending"] == "finished"
    denied = _settings(scene)["sandbox"]["credentials"]["files"]
    assert {"path": os.path.realpath(planted), "mode": "deny"} in denied


def test_a_sign_in_file_under_the_home_opens_no_route(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The run's reads close it (ADR-118 point 2), so a declaration that confirms no
    file's deny still starts the run, which denies the file all the same."""
    (scene.home / ".aws").mkdir()
    monkeypatch.setattr(
        runner.sign_in,
        "DECLARATION",
        _declaring(runner, but=("file-to-shell", "credential-setting-folder")),
    )
    scene.harness([INIT, RESULT])
    assert _run(runner, scene)["ending"] == "finished"
    denied = _settings(scene)["sandbox"]["credentials"]["files"]
    assert {"path": os.path.realpath(scene.home / ".aws"), "mode": "deny"} in denied


@pytest.mark.parametrize(
    ("folder", "means"),
    [(False, "credential-setting"), (True, "credential-setting-folder")],
)
def test_a_link_under_the_home_to_a_sign_in_outside_it_needs_its_deny_confirmed(
    runner: ModuleType,
    scene: Scene,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    folder: bool,
    means: str,
) -> None:
    """The run's reads close what lies under the home, and not the file or the folder a
    link there leads to (ADR-120 point 3)."""
    real = tmp_path / "elsewhere" / "sign-in"
    env = scene.env()
    if folder:
        real.mkdir(parents=True)
        link = scene.home / ".aws"
    else:
        real.parent.mkdir()
        real.write_text("{}", encoding="utf-8")
        link = scene.home / "key.json"
        env["GOOGLE_APPLICATION_CREDENTIALS"] = str(link)
    link.symlink_to(real)
    request = runner.read_request(json.dumps(scene.request()))
    monkeypatch.setattr(
        runner.sign_in, "DECLARATION", _declaring(runner, but=("file-to-shell", means))
    )
    scene.harness([INIT, RESULT])
    with pytest.raises(runner.Refused) as refused:
        runner.run(request, env)
    assert f"a sign-in file or folder, to a command of the shell ({link})" in str(refused.value)
    assert not scene.started()
    monkeypatch.setattr(runner.sign_in, "DECLARATION", _declaring(runner))
    assert runner.run(request, env)["ending"] == "finished"
    denied = [entry["path"] for entry in _settings(scene)["sandbox"]["credentials"]["files"]]
    assert {str(link), os.path.realpath(real)} <= set(denied)


@pytest.mark.parametrize(
    ("place", "folder", "means"),
    [
        ("credentials", False, "credential-setting"),
        ("sso/cache/token.json", False, "credential-setting"),
        ("sso", True, "credential-setting-folder"),
    ],
)
def test_a_link_inside_a_sign_in_folder_to_outside_the_home_needs_its_deny_confirmed(
    runner: ModuleType,
    scene: Scene,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    place: str,
    folder: bool,
    means: str,
) -> None:
    """The run's reads close the folder under the home, and not what a link in it, at any
    depth, leads to elsewhere (ADR-120 point 3)."""
    real = tmp_path / "elsewhere" / "sign-in"
    if folder:
        real.mkdir(parents=True)
    else:
        real.parent.mkdir()
        real.write_text("{}", encoding="utf-8")
    link = scene.home / ".aws" / place
    link.parent.mkdir(parents=True)
    link.symlink_to(real)
    monkeypatch.setattr(
        runner.sign_in, "DECLARATION", _declaring(runner, but=("file-to-shell", means))
    )
    scene.harness([INIT, RESULT])
    reason = _refusal(runner, scene)
    assert f"a sign-in file or folder, to a command of the shell ({link})" in reason
    assert not scene.started()
    monkeypatch.setattr(runner.sign_in, "DECLARATION", _declaring(runner))
    assert _run(runner, scene)["ending"] == "finished"
    settings = _settings(scene)
    denied = [entry["path"] for entry in settings["sandbox"]["credentials"]["files"]]
    assert os.path.realpath(real) in denied
    inner = f"/{os.path.realpath(real)}" + ("/**" if folder else "")
    assert f"Read({inner})" in settings["permissions"]["deny"]


def test_a_link_out_of_a_folder_a_sign_in_folder_links_to_opens_the_route_too(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A linked folder under the home is closed by the run's reads, and what a link in it
    leads to outside the home is not. A link back up, which forms a loop, ends the search
    all the same."""
    real = tmp_path / "elsewhere-key"
    real.write_text("{}", encoding="utf-8")
    kept = scene.home / "dotfiles" / "sso"
    kept.mkdir(parents=True)
    (kept / "token").symlink_to(real)
    sign_in_folder = scene.home / ".aws"
    sign_in_folder.mkdir()
    (sign_in_folder / "sso").symlink_to(kept)
    (kept / "back").symlink_to(sign_in_folder)
    monkeypatch.setattr(
        runner.sign_in,
        "DECLARATION",
        _declaring(runner, but=("file-to-shell", "credential-setting")),
    )
    scene.harness([INIT, RESULT])
    link = sign_in_folder / "sso" / "token"
    assert f"to a command of the shell ({link})" in _refusal(runner, scene)
    assert not scene.started()


def test_a_link_inside_a_sign_in_folder_that_stays_under_the_home_opens_no_route(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A link to a file beside it, one to another place under the home, and one that leads
    nowhere: the run's reads close the first two, and the last opens nothing."""
    folder = scene.home / ".aws"
    folder.mkdir()
    elsewhere = scene.home / "key.json"
    for path in (folder / "config", elsewhere):
        path.write_text("{}", encoding="utf-8")
    (folder / "beside").symlink_to("config")
    (folder / "credentials").symlink_to(elsewhere)
    (folder / "gone").symlink_to("/no/such/key")
    monkeypatch.setattr(
        runner.sign_in,
        "DECLARATION",
        _declaring(runner, but=("file-to-shell", "credential-setting")),
    )
    scene.harness([INIT, RESULT])
    assert _run(runner, scene)["ending"] == "finished"


def _virtual_environment(scene: Scene, tmp_path: Path) -> Path:
    """The Google Cloud CLI's own virtual environment, laid out as `python3 -m venv` lays
    one out from a Homebrew Python: its interpreter leads, through the folder its file
    names, to one outside the home folder."""
    installed = tmp_path / "cellar" / "python3.13"
    installed.parent.mkdir()
    installed.write_text("", encoding="utf-8")
    installed.chmod(0o755)
    base = tmp_path / "opt" / "bin"
    base.mkdir(parents=True)
    (base / "python3.13").symlink_to(installed)
    environment = scene.home / ".config" / "gcloud" / "virtenv"
    (environment / "bin").mkdir(parents=True)
    (environment / "pyvenv.cfg").write_text(
        f"home = {base}\ninclude-system-site-packages = false\n", encoding="utf-8"
    )
    (environment / "bin" / "python3.13").symlink_to(base / "python3.13")
    for name in ("python", "python3"):
        (environment / "bin" / name).symlink_to("python3.13")
    return environment


def test_a_virtual_environments_links_to_its_interpreter_open_no_route(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The interpreter is no sign-in, so it refuses no run and is not denied either."""
    _virtual_environment(scene, tmp_path)
    monkeypatch.setattr(
        runner.sign_in,
        "DECLARATION",
        _declaring(runner, but=("file-to-shell", "credential-setting")),
    )
    scene.harness([INIT, RESULT])
    assert _run(runner, scene)["ending"] == "finished"
    denied = [entry["path"] for entry in _settings(scene)["sandbox"]["credentials"]["files"]]
    assert str(scene.home / ".config" / "gcloud") in denied
    assert not [path for path in denied if "python" in path]


@pytest.mark.parametrize(
    "place",
    ["bin/key", "bin/python3.12", "lib/python3", "credentials.db"],
    ids=["another name", "an interpreter's name, leading elsewhere", "another folder", "beside"],
)
def test_another_link_in_a_virtual_environment_still_opens_the_route(
    runner: ModuleType,
    scene: Scene,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    place: str,
) -> None:
    """Its target is executable, as every file on a drive mounted under WSL is."""
    environment = _virtual_environment(scene, tmp_path)
    real = tmp_path / "elsewhere-key"
    real.write_text("{}", encoding="utf-8")
    real.chmod(0o755)
    link = environment / place
    link.parent.mkdir(exist_ok=True)
    link.symlink_to(real)
    monkeypatch.setattr(
        runner.sign_in,
        "DECLARATION",
        _declaring(runner, but=("file-to-shell", "credential-setting")),
    )
    scene.harness([INIT, RESULT])
    assert f"to a command of the shell ({link})" in _refusal(runner, scene)
    assert not scene.started()


@pytest.mark.parametrize(
    "file", [None, "version = 3.13.11\n", "home = opt/bin\n", "home = /opt\0/bin\n"]
)
def test_an_interpreters_link_opens_the_route_where_no_environment_accounts_for_it(
    runner: ModuleType,
    scene: Scene,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    file: str | None,
) -> None:
    """The environment's file is missing, or names no folder its interpreter lies in."""
    environment = _virtual_environment(scene, tmp_path)
    if file is None:
        (environment / "pyvenv.cfg").unlink()
    else:
        (environment / "pyvenv.cfg").write_text(file, encoding="utf-8")
    monkeypatch.setattr(
        runner.sign_in,
        "DECLARATION",
        _declaring(runner, but=("file-to-shell", "credential-setting")),
    )
    scene.harness([INIT, RESULT])
    link = environment / "bin" / "python3.13"
    assert f"to a command of the shell ({link})" in _refusal(runner, scene)
    assert not scene.started()


@pytest.mark.parametrize("value", ["keys/key.json", "~/key.json", '{"private_key": "k"}'])
def test_a_relative_path_in_a_sign_in_variable_is_refused_whatever_is_declared(
    runner: ModuleType, scene: Scene, value: str
) -> None:
    """No deny can name the file, so the scene's declaration, which confirms every means,
    starts no run. The reason names the variable and not its value, which may be the key
    itself."""
    scene.harness([INIT, RESULT])
    request = runner.read_request(json.dumps(scene.request()))
    env = {**scene.env(), "GOOGLE_APPLICATION_CREDENTIALS": value}
    with pytest.raises(runner.Refused) as refused:
        runner.run(request, env)
    reason = str(refused.value)
    assert "the sign-in variable GOOGLE_APPLICATION_CREDENTIALS holds a relative path" in reason
    assert value not in reason
    assert not scene.started()


# --- the agent's definition ---------------------------------------------------------------


def _agent(scene: Scene, text: str, name: str = "probe") -> None:
    (scene.clone / ".pkit" / "agents" / "project" / name / f"{name}.md").write_text(
        text, encoding="utf-8"
    )


@pytest.mark.parametrize("field", ["hooks", "mcpServers", "permissionMode", "memory", "skills"])
def test_a_field_outside_the_methodologys_shape_refuses_the_run(
    runner: ModuleType, scene: Scene, field: str
) -> None:
    _agent(scene, AGENT_FILE.replace("owns: []\n", f"owns: []\n{field}: x\n"))
    scene.harness([INIT, RESULT])
    reason = _refusal(runner, scene)
    assert f"fields outside the methodology's shape: {field}" in reason
    assert not scene.started()


def test_the_resolvers_failure_refuses_the_run(runner: ModuleType, scene: Scene) -> None:
    _script(
        scene.adapter / "_resolve_agent.py",
        IDENTITY_RESOLVER.replace(
            "sys.stdout.write(open(sys.argv[1], encoding='utf-8').read())\n",
            "print('probe: category <code-paths> referenced but not defined', "
            "file=sys.stderr)\nsys.exit(1)\n",
        ),
    )
    scene.harness([INIT, RESULT])
    reason = _refusal(runner, scene)
    assert "the deploy would not resolve the agent's definition: probe: category" in reason


@pytest.mark.parametrize(
    ("warning", "says"),
    [
        ("warning: model 'gpt' from the front matter is not one the harness accepts", "would drop"),
        ("warning: effort 'huge' from overrides.probe.effort is not one", "would drop"),
        ("warning: something new", "cannot tell whether it drops"),
    ],
)
def test_a_warning_that_may_drop_a_passed_value_refuses_the_run(
    runner: ModuleType, scene: Scene, warning: str, says: str
) -> None:
    _script(
        scene.adapter / "_resolve_agent.py",
        f"import sys\nprint({warning!r}, file=sys.stderr)\n{IDENTITY_RESOLVER}",
    )
    scene.harness([INIT, RESULT])
    assert says in _refusal(runner, scene)
    assert not scene.started()


@pytest.mark.parametrize(
    "warning",
    [
        "warning: optional category <conventions> is set with no value in overlay.yaml",
        'warning: overlay value code-paths: an entry written as a list, given as ["a"]; deployed.',
    ],
    ids=["optional-read", "overlay-value"],
)
def test_a_warning_of_a_value_deployed_refuses_nothing(
    runner: ModuleType, scene: Scene, warning: str
) -> None:
    """The optional-read warning, and the warning of an overlay value written as a list
    or a mapping, which the resolver deploys as its text (ADR-110 point 1), drop no
    value the run passes."""
    _script(
        scene.adapter / "_resolve_agent.py",
        f"import sys\nprint({warning!r}, file=sys.stderr)\n{IDENTITY_RESOLVER}",
    )
    scene.harness([INIT, RESULT])
    assert _run(runner, scene)["ending"] == "finished"


def test_the_runner_lets_pass_the_resolvers_warning_of_an_overlay_value(
    runner: ModuleType,
) -> None:
    """The runner's lead of the warning is the resolver's own, after the prefix."""
    resolver = (REPO_ROOT / ".pkit" / "adapters" / "claude-code" / "_resolve_agent.py").read_text(
        encoding="utf-8"
    )
    found = re.search(r'(?m)^OVERLAY_VALUE_WARNING = "([^"]*)"$', resolver)
    assert found is not None
    assert runner.WARNING_PREFIX + found.group(1) == runner.OVERLAY_VALUE


def test_an_agent_the_deploy_would_not_pick_is_refused(runner: ModuleType, scene: Scene) -> None:
    scene.harness([INIT, RESULT])
    assert "holds no definition of nobody" in _refusal(runner, scene, agent="nobody")


def test_an_agent_file_leading_outside_the_working_copy_is_refused(
    runner: ModuleType, scene: Scene, tmp_path: Path
) -> None:
    outside = tmp_path / "outside.md"
    outside.write_text(AGENT_FILE, encoding="utf-8")
    source = scene.clone / ".pkit" / "agents" / "project" / "probe" / "probe.md"
    source.unlink()
    source.symlink_to(outside)
    scene.harness([INIT, RESULT])
    assert "leads outside the working copy" in _refusal(runner, scene)


@pytest.mark.parametrize(
    ("answer", "says"),
    [
        ({"shipped": True, "untold": "the registry cannot be read"}, "cannot tell which"),
        ({"shipped": True, "none": "no definition of it counts"}, "a has no agent"),
        ({"shipped": True, "refused": "two texts"}, "the agent a is refused: two texts"),
        ({"shipped": True}, "named no file"),
    ],
)
def test_the_runner_refuses_an_agent_the_picker_gives_none_to_run(
    runner: ModuleType, tmp_path: Path, answer: dict[str, Any], says: str
) -> None:
    """The runner keeps no order of its own: the picker, through the resolver, names
    the file (ADR-087 point 2), and every answer that names none refuses."""
    resolver = _script(
        tmp_path / "_resolve_agent.py", f"import json\nprint(json.dumps({answer!r}))\n"
    )
    with pytest.raises(runner.Refused, match=says):
        runner.picked_source(resolver, tmp_path, "a", dict(os.environ))


def test_the_runner_reads_the_file_the_picker_names(runner: ModuleType, tmp_path: Path) -> None:
    named = tmp_path / ".pkit" / "capabilities" / "alpha" / "agents" / "a.md"
    resolver = _script(
        tmp_path / "_resolve_agent.py",
        "import json\n"
        f"print(json.dumps({{'shipped': True, 'agent': {str(named)!r}, 'place': 'x'}}))\n",
    )
    assert runner.picked_source(resolver, tmp_path, "a", dict(os.environ)) == named
    unshipped = _script(
        tmp_path / "unshipped.py", "import json\nprint(json.dumps({'shipped': False}))\n"
    )
    assert runner.picked_source(unshipped, tmp_path, "a", dict(os.environ)) is None


def test_the_unconfined_form_passes_the_definition_of_a_name_a_place_ships(
    runner: ModuleType, scene: Scene
) -> None:
    """For a name some place ships, the unconfined form passes the agent's definition,
    checked as the confined form checks it, under a name unique to the run, so the
    harness loads no other copy of the name (ADR-087 point 3)."""
    argv = runner.unconfined_command(
        "claude", "probe", scene.checkout, "low", scene.env(), time.monotonic() + 60
    )
    name = argv[argv.index("--agent") + 1]
    assert re.fullmatch(r"pkit-run-[0-9a-f]{16}", name)
    passed = json.loads(argv[argv.index("--agents") + 1])
    assert list(passed) == [name]
    assert passed[name]["description"] == "A probe agent."
    assert passed[name]["effort"] == "low"
    assert argv[-2:] == ["--effort", "low"]


def test_the_unconfined_form_refuses_where_the_confined_form_refuses(
    runner: ModuleType, scene: Scene
) -> None:
    _agent(scene, AGENT_FILE.replace("owns: []\n", "owns: []\nhooks: {}\n"))
    with pytest.raises(runner.Refused, match="fields outside the methodology's shape: hooks"):
        runner.unconfined_command(
            "claude", "probe", scene.checkout, None, scene.env(), time.monotonic() + 60
        )


def test_the_unconfined_form_loads_by_name_a_name_no_place_ships(
    runner: ModuleType, scene: Scene
) -> None:
    """A reviewer the project wrote straight into the harness's own folder is no
    place's definition, so the harness loads it by name (COR-013 point 8)."""
    deadline = time.monotonic() + 60
    with pytest.raises(runner.Refused, match="is not deployed"):
        runner.unconfined_command("claude", "mine", scene.checkout, None, scene.env(), deadline)
    own = scene.checkout / ".claude" / "agents" / "mine.md"
    own.parent.mkdir(parents=True)
    own.write_text("---\nname: mine\n---\n", encoding="utf-8")
    assert runner.unconfined_command(
        "claude", "mine", scene.checkout, None, scene.env(), deadline
    ) == ["claude", "-p", "--agent", "mine"]


def test_only_the_runs_fields_are_passed_under_a_name_unique_to_the_run(
    runner: ModuleType, scene: Scene
) -> None:
    _agent(scene, AGENT_FILE.replace("owns: []\n", "owns: []\nmodel: sonnet\neffort: max\n"))
    scene.harness([INIT, RESULT])
    _run(runner, scene, effort="low")
    argv = scene.record()["argv"]
    name = argv[argv.index("--agent") + 1]
    assert re.fullmatch(r"pkit-run-[0-9a-f]{16}", name)
    agents = json.loads(argv[argv.index("--agents") + 1])
    assert agents == {
        name: {
            "description": "A probe agent.",
            "prompt": f"\nYou are the probe.\n\n\n{CARRIED}",
            "tools": RUN_TOOLS,
            "model": "sonnet",
            "effort": "low",
        }
    }


def test_the_definitions_own_effort_holds_where_the_caller_sets_none(
    runner: ModuleType, scene: Scene
) -> None:
    _agent(scene, AGENT_FILE.replace("owns: []\n", "owns: []\neffort: high\n"))
    definition = runner.checked_definition(
        scene.clone, "probe", None, scene.adapter / "_resolve_agent.py", scene.env()
    )
    assert definition["effort"] == "high"
    assert "model" not in definition


_needs_uv = pytest.mark.skipif(
    shutil.which("uv") is None, reason="the deploy's resolver runs on uv"
)


def _source_description(path: Path) -> str:
    line = next(
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith("description: ")
    )
    return line[len("description: ") :]


@_needs_uv
@pytest.mark.parametrize(
    "source",
    [
        ".pkit/capabilities/living-docs/agents/living-docs/living-docs.md",
        ".pkit/capabilities/software-analysis/agents/analysis-resolver/analysis-resolver.md",
    ],
)
def test_both_fixers_pass_the_check_as_they_stand(runner: ModuleType, source: str) -> None:
    path = REPO_ROOT / source
    agent = path.stem
    resolver = runner.resolver_of(REPO_ROOT)
    definition = runner.checked_definition(REPO_ROOT, agent, "medium", resolver, dict(os.environ))
    assert set(definition) == {"description", "prompt", "tools", "effort"}
    assert definition["description"] == _source_description(path)
    assert definition["tools"] == ["Read", "Glob", "Grep", "Bash", "Write"]
    assert definition["effort"] == "medium"
    # The storyboard is named by its path from the root, where the run reads it.
    assert (
        f"`{path.parent.relative_to(REPO_ROOT).as_posix()}/storyboard.md`" in definition["prompt"]
    )
    # Resolved as the deploy resolves it, the body ends with the workspace sentence (#2026).
    note = (
        "is replaced by `.agent-workspace/` at the repository root: keep every intermediate "
        "file there, never in that directory."
    )
    assert definition["prompt"].rstrip().endswith(note)


@_needs_uv
def test_the_deploys_drop_of_a_model_refuses_the_run(runner: ModuleType, tmp_path: Path) -> None:
    adapter = tmp_path.joinpath(".pkit", "adapters", "claude-code")
    adapter.mkdir(parents=True)
    shutil.copy2(ADAPTER / "_resolve_agent.py", adapter / "_resolve_agent.py")
    _copy_tool_access(tmp_path)
    agent = tmp_path.joinpath(".pkit", "agents", "project", "probe.md")
    agent.parent.mkdir(parents=True)
    agent.write_text(
        AGENT_FILE.replace("owns: []\n", "owns: []\nmodel: no-such-model\n"), encoding="utf-8"
    )
    with pytest.raises(
        runner.Refused, match=r"would drop a value the run passes.*: model 'no-such-model'"
    ):
        runner.checked_definition(
            tmp_path, "probe", None, adapter / "_resolve_agent.py", dict(os.environ)
        )


# --- the agent's tool access (ADR-085, ADR-086) ---------------------------------------------

GRANT_LINE = "tools: [Read, Glob, Grep, Write, Bash]\n"


def _passed(runner: ModuleType, scene: Scene, access: str) -> dict[str, Any]:
    """The definition a run passes, for the probe agent with *access* as its tool access."""
    _agent(scene, AGENT_FILE.replace(GRANT_LINE, access))
    scene.harness([INIT, RESULT])
    _run(runner, scene)
    argv = scene.record()["argv"]
    return json.loads(argv[argv.index("--agents") + 1])[argv[argv.index("--agent") + 1]]


def test_a_withheld_list_reaches_the_run_as_disallowed_tools(
    runner: ModuleType, scene: Scene
) -> None:
    access = "withheld:\n  - Workflow  # starts work outside the session\n  - SendMessage\n"
    definition = _passed(runner, scene, access)
    assert definition["disallowedTools"] == ["Workflow", "SendMessage"]
    assert "tools" not in definition
    assert "withheld" not in definition


@pytest.mark.parametrize(
    ("access", "tools"),
    [
        ("tools: []\n", []),
        ("tools:\n", []),
        ("tools: Read, Agent(worker, reviewer)\n", ["Read", "Agent(worker, reviewer)"]),
        ("tools: [Read, 'Agent(worker)']\n", ["Read", "Agent(worker)"]),
    ],
)
def test_a_grant_reaches_the_run_whole_and_an_empty_one_as_an_empty_list(
    runner: ModuleType, scene: Scene, access: str, tools: list[str]
) -> None:
    definition = _passed(runner, scene, access)
    assert definition["tools"] == tools
    assert "disallowedTools" not in definition


def test_a_definition_naming_neither_form_passes_no_tool_key(
    runner: ModuleType, scene: Scene
) -> None:
    definition = _passed(runner, scene, "")
    assert "tools" not in definition
    assert "disallowedTools" not in definition


@pytest.mark.parametrize(
    ("access", "cause"),
    [
        ("tools: [Read]\nwithheld: [Workflow]\n", "names both `tools` and `withheld`"),
        ("withheld: [Wrokflow]\n", "`withheld` names `Wrokflow`, which this adapter does not know"),
        (
            "withheld: [mcp__github]\n",
            "`withheld` names `mcp__github`, which this adapter does not",
        ),
        ("withheld: ['Bash(rm:*)']\n", "measured to withhold only a whole built-in tool"),
        ("tools: [read-file]\n", "a name in a form Claude Code does not take"),
        ("tools: [Read,\n  Grep]\n", "goes on over more than one line"),
    ],
)
def test_a_tool_access_the_reader_or_the_adapter_refuses_refuses_the_run(
    runner: ModuleType, scene: Scene, access: str, cause: str
) -> None:
    _agent(scene, AGENT_FILE.replace(GRANT_LINE, access))
    scene.harness([INIT, RESULT])
    reason = _refusal(runner, scene)
    assert "tool access is refused" in reason
    assert cause in reason
    assert not scene.started()


def test_a_tool_key_written_twice_refuses_the_run(runner: ModuleType, scene: Scene) -> None:
    _agent(scene, AGENT_FILE.replace(GRANT_LINE, "tools: [Read]\ntools: [Grep]\n"))
    scene.harness([INIT, RESULT])
    assert "tools is written twice" in _refusal(runner, scene)
    assert not scene.started()


def test_claude_codes_own_key_beside_withheld_refuses_the_run(
    runner: ModuleType, scene: Scene
) -> None:
    _agent(
        scene, AGENT_FILE.replace(GRANT_LINE, "withheld: [Workflow]\ndisallowedTools: [Monitor]\n")
    )
    scene.harness([INIT, RESULT])
    assert "outside the methodology's shape: disallowedTools" in _refusal(runner, scene)
    assert not scene.started()


def test_a_working_copy_with_no_reader_refuses_the_run(runner: ModuleType, scene: Scene) -> None:
    (scene.clone / ".pkit" / "agents" / "tool_access.py").unlink()
    scene.harness([INIT, RESULT])
    reason = _refusal(runner, scene)
    assert "tool_access.py is not there" in reason
    assert "pkit sync" in reason
    assert not scene.started()


def test_an_adapter_with_no_declaration_of_tool_access_refuses_the_run(
    runner: ModuleType, scene: Scene
) -> None:
    (scene.adapter / DECLARATION.name).unlink()
    scene.harness([INIT, RESULT])
    reason = _refusal(runner, scene)
    assert "the adapter declares no tool access" in reason
    assert "pkit sync" in reason
    assert not scene.started()


def test_a_declaration_the_reader_cannot_read_refuses_the_run(
    runner: ModuleType, scene: Scene
) -> None:
    (scene.adapter / DECLARATION.name).write_text('{"schema_version": 2}', encoding="utf-8")
    scene.harness([INIT, RESULT])
    reason = _refusal(runner, scene)
    assert "the adapter's declaration of tool access cannot be read: its schema version is 2" in (
        reason
    )
    assert not scene.started()


def test_a_reader_without_the_function_the_runner_calls_refuses_the_run(
    runner: ModuleType, scene: Scene
) -> None:
    (scene.clone / ".pkit" / "agents" / "tool_access.py").write_text(
        "class Refused(ValueError):\n    pass\n", encoding="utf-8"
    )
    scene.harness([INIT, RESULT])
    assert "has no tool_access" in _refusal(runner, scene)


@_needs_uv
def test_the_deploys_resolution_keeps_the_methodologys_keys_for_the_run(
    runner: ModuleType, tmp_path: Path
) -> None:
    adapter = tmp_path.joinpath(".pkit", "adapters", "claude-code")
    adapter.mkdir(parents=True)
    shutil.copy2(ADAPTER / "_resolve_agent.py", adapter / "_resolve_agent.py")
    _copy_tool_access(tmp_path)
    agent = tmp_path.joinpath(".pkit", "agents", "project", "probe.md")
    agent.parent.mkdir(parents=True)
    agent.write_text(
        AGENT_FILE.replace(GRANT_LINE, "withheld: [Workflow, SendMessage]\n"), encoding="utf-8"
    )
    definition = runner.checked_definition(
        tmp_path, "probe", None, adapter / "_resolve_agent.py", dict(os.environ)
    )
    assert definition["disallowedTools"] == ["Workflow", "SendMessage"]
    agent.write_text(AGENT_FILE.replace(GRANT_LINE, "withheld: [Wrokflow]\n"), encoding="utf-8")
    with pytest.raises(
        runner.Refused,
        match=r"would not resolve the agent's definition: probe: its tool access is refused",
    ):
        runner.checked_definition(
            tmp_path, "probe", None, adapter / "_resolve_agent.py", dict(os.environ)
        )


def test_the_shape_is_refs_declared_with_the_agents_identity_and_policy(
    runner: ModuleType,
) -> None:
    """The runner's set of fields is the methodology's: each field of `Declared`, with
    `reads` holding its three lists, and an agent's name, description, tool access, model
    and effort. The validator warns on a field outside the same set (ADR-086 point 2)."""
    tree = ast.parse(REFS.read_text(encoding="utf-8"))
    declared = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.ClassDef) and node.name == "Declared"
    )
    fields = {
        node.target.id
        for node in declared.body
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)
    }
    top = {"reads" if field.startswith("reads_") else field for field in fields}
    methodology = top | {"name", "description", "tools", "withheld", "model", "effort"}
    assert methodology == runner.DEFINITION_FIELDS
    assert runner.DEFINITION_FIELDS == refs.DEFINITION_FIELDS


# --- the front matter, as the resolver writes it -----------------------------------------


@pytest.mark.parametrize(
    ("lines", "value"),
    [
        (["A plain value."], "A plain value."),
        (
            ["The first, ", "  and the second line", "", "  after a break."],
            "The first, and the second line\nafter a break.",
        ),
        (["plain  # with a comment"], "plain"),
        (['"double \\"quoted\\" \\u00e9 \\t"'], 'double "quoted" é \t'),
        (['"over two ', '  lines"'], "over two lines"),
        (["'it''s single'"], "it's single"),
        (["|", "  line one", "  line two", ""], "line one\nline two\n"),
        (["|-", "  kept", "    indented"], "kept\n  indented"),
        ([">", "  folded", "  text", "", "  para"], "folded text\npara\n"),
    ],
)
def test_a_scalar_reads_as_yaml_reads_it(runner: ModuleType, lines: list[str], value: str) -> None:
    assert runner.scalar(lines, "description") == value


@pytest.mark.parametrize(
    "lines",
    [
        ["&anchor value"],
        ["*alias"],
        ["!tag value"],
        ["{a: b}"],
        ["key: value"],
        ['"no closing quote'],
        ['"bad \\q escape"'],
        ["|2", "  indented"],
        ["text", "  # a comment line"],
    ],
)
def test_a_scalar_the_runner_does_not_read_refuses(runner: ModuleType, lines: list[str]) -> None:
    with pytest.raises(runner.Refused, match="not in the form the runner reads"):
        runner.scalar(lines, "description")


def test_the_front_matter_splits_into_its_fields(runner: ModuleType) -> None:
    text = (
        "# managed-by: a comment\n"
        "name: probe\n"
        "description: one\n  two\n"
        "reads:\n  paths:\n    - a\n"
        "owns:\n- b\n"
    )
    assert runner.front_matter(text) == {
        "name": ["probe"],
        "description": ["one", "  two"],
        "reads": ["", "  paths:", "    - a"],
        "owns": ["", "- b", ""],
    }
    for broken in ("name: a\nname: b\n", "name:a\n", "  indented first\n", "[flow]: x\n"):
        with pytest.raises(runner.Refused, match="not in the form the runner reads"):
            runner.front_matter(broken)


# --- the operational rules the run carries (ADR-123) ------------------------------------------


def test_the_agents_instructions_end_with_the_carried_rules(
    runner: ModuleType, scene: Scene
) -> None:
    scene.harness([INIT, RESULT])
    _run(runner, scene)
    argv = scene.record()["argv"]
    agents = argv[argv.index("--agents") + 1]
    (definition,) = json.loads(agents).values()
    assert definition["prompt"] == f"\nYou are the probe.\n\n\n{CARRIED}"
    assert "Žádný" in agents, "written as it is, not escaped"


@pytest.mark.parametrize(
    ("carried", "says"),
    [
        (None, r"holds no carried rules, as an older backbone sends it.* Bring the backbone up"),
        (" \n", "carried rules are empty, or not text"),
        (["a rule"], "carried rules are empty, or not text"),
    ],
)
def test_a_confined_request_without_the_rules_is_refused(
    runner: ModuleType, scene: Scene, carried: Any, says: str
) -> None:
    request = scene.request(carried_rules=carried)
    if carried is None:
        del request["carried_rules"]
    with pytest.raises(runner.Refused, match=says):
        runner.read_request(json.dumps(request))


def test_an_unconfined_request_holds_no_carried_rules(runner: ModuleType, scene: Scene) -> None:
    request = scene.request(folder=str(scene.clone), carried_rules=CARRIED)
    del request["confined"]
    with pytest.raises(runner.Refused, match="does not run: carried_rules"):
        runner.read_request(json.dumps(request))


@pytest.mark.parametrize("letter", ["a", "ž"])
def test_a_definition_too_long_for_one_argument_is_refused_before_the_start(
    runner: ModuleType, scene: Scene, letter: str
) -> None:
    """Its length is counted as the command line carries it, in bytes, and the first
    length refused is the platform's own limit (ADR-123 point 5)."""
    scene.harness([INIT, RESULT])
    _run(runner, scene, carried_rules="x")
    argv = scene.record()["argv"]
    around = len(argv[argv.index("--agents") + 1].encode()) - 1
    width = len(letter.encode())
    fits = (runner.carried_rules.ARGUMENT_LIMIT - 1 - around) // width
    assert _run(runner, scene, carried_rules=letter * fits)["ending"] == "finished"
    (scene.harness_bin / "record.json").unlink()
    refused = _refusal(runner, scene, carried_rules=letter * (fits + 1))
    assert "bytes on the command line, and one argument stays under 131072" in refused
    assert not scene.started()


def test_a_definition_too_long_is_refused_before_the_link_to_the_temp_folder_is_made(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Where no link can be made either, the refusal is the definition's: only the checks of
    what names the link come after it."""
    monkeypatch.setattr(runner.temp_link, "PARENT", str(scene.home / "absent"))
    scene.harness([INIT, RESULT])
    refused = _refusal(runner, scene, carried_rules="a" * runner.carried_rules.ARGUMENT_LIMIT)
    assert "bytes on the command line" in refused


# --- the command line and the environment ---------------------------------------------------


def test_the_command_line_is_the_confined_closed_set(runner: ModuleType, scene: Scene) -> None:
    scene.harness([INIT, RESULT])
    _run(runner, scene, effort="high")
    argv = scene.record()["argv"]
    name = argv[argv.index("--agent") + 1]
    settings = argv[argv.index("--settings") + 1]
    agents = argv[argv.index("--agents") + 1]
    assert argv == [
        "-p",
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
        "Read,Glob,Grep,Write,Bash",
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--no-session-persistence",
        "--output-format",
        "stream-json",
        "--verbose",
        "--include-hook-events",
        "--effort",
        "high",
    ]
    assert json.loads(settings)["permissions"]["defaultMode"] == "dontAsk"
    assert set(runner.FLAGS) == {"-p", "--agents", "--agent", "--effort"}


@pytest.mark.parametrize(
    "flag",
    [
        "--dangerously-skip-permissions",
        "--allow-dangerously-skip-permissions",
        "--permission-prompt-tool",
        "--allowedTools",
        "--allowed-tools",
        "--add-dir",
        "--mcp-config",
        "--restricted",
        "--plugin-dir",
        "--append-system-prompt",
    ],
)
def test_no_flag_outside_the_confined_set_is_ever_passed(runner: ModuleType, flag: str) -> None:
    with pytest.raises(runner.Refused, match="not in the closed set"):
        runner.check_flags(
            ["claude", "-p", flag, "x"], runner.CONFINED_FLAGS, runner.CONFINED_VALUES
        )


@pytest.mark.parametrize(
    ("flag", "value"),
    [
        ("--permission-mode", "bypassPermissions"),
        ("--permission-mode", "auto"),
        ("--permission-mode", "acceptEdits"),
        ("--permission-prompts", "host"),
        ("--setting-sources", "user,project"),
        ("--tools", "Read,Edit,Bash"),
        ("--output-format", "json"),
    ],
)
def test_a_confined_flag_takes_only_its_one_value(
    runner: ModuleType, flag: str, value: str
) -> None:
    with pytest.raises(runner.Refused, match="the form passes only"):
        runner.check_flags(
            ["claude", "-p", flag, value], runner.CONFINED_FLAGS, runner.CONFINED_VALUES
        )


def test_a_flag_passed_twice_is_refused(runner: ModuleType) -> None:
    argv = ["claude", "-p", "--permission-mode", "dontAsk", "--permission-mode", "dontAsk"]
    with pytest.raises(runner.Refused, match="twice"):
        runner.check_flags(argv, runner.CONFINED_FLAGS, runner.CONFINED_VALUES)


def test_the_environment_holds_only_what_the_run_needs(runner: ModuleType, scene: Scene) -> None:
    scene.harness([INIT, RESULT])
    _run(runner, scene)
    env = scene.record()["env"]
    env.pop("__CF_USER_TEXT_ENCODING", None)  # set by macOS for every process
    env.pop("LC_CTYPE", None)  # a locale variable Python may set for itself
    git = shutil.which("git")
    assert git is not None
    folders = env["PATH"].split(os.pathsep)
    assert folders[0] == str(scene.pkit_folder)
    assert folders[1] == str(scene.harness_bin)
    assert os.path.dirname(git) in folders
    assert folders[-4:] == ["/usr/bin", "/bin", "/usr/sbin", "/sbin"]
    # No `UV_*`, no configuration folder, nothing else of the person's; the
    # proxy and gateway variables pass, and both temp variables name one link, to the
    # run's temp folder.
    temp = env["TMPDIR"]
    assert {key: value for key, value in env.items() if key != "PATH"} == {
        "HOME": str(scene.home),
        "USER": "someone",
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "ANTHROPIC_API_KEY": "a-key",
        "HTTPS_PROXY": "http://proxy:3128",
        "no_proxy": "localhost",
        "ANTHROPIC_BASE_URL": "https://gateway",
        "TMPDIR": temp,
        "CLAUDE_CODE_TMPDIR": temp,
        "PKIT_AGENT_RUN": "1",
    }
    assert temp.startswith(f"{runner.temp_link.PARENT}/{runner.temp_link.PREFIX}")


def test_the_shells_temp_files_lie_in_the_workspace(runner: ModuleType, scene: Scene) -> None:
    """The harness keeps them out of a folder whose path is long, and the workspace's is."""
    scene.harness([INIT, RESULT])
    _script(scene.harness_bin / "claude", TEMP_HARNESS)
    assert _run(runner, scene)["ending"] == "finished"
    seen = json.loads((scene.harness_bin / "temp.json").read_text(encoding="utf-8"))
    assert Path(seen["made"]).is_relative_to(scene.temp.resolve()), seen["made"]
    assert Path(seen["made"]).is_file()  # the run's files outlive the link


def test_the_sandboxs_sockets_fit_in_the_temp_folder(runner: ModuleType, scene: Scene) -> None:
    """On Linux the sandbox makes its sockets there, and none starts where a path is long."""
    scene.harness([INIT, RESULT])
    _script(scene.harness_bin / "claude", TEMP_HARNESS)
    _run(runner, scene)
    seen = json.loads((scene.harness_bin / "temp.json").read_text(encoding="utf-8"))
    assert seen["socket"] == "bound"


@pytest.mark.parametrize(
    ("events", "ending"), [([INIT, RESULT], "finished"), ([{**INIT, "plugins": ["p"]}], "refused")]
)
def test_the_link_to_the_temp_folder_is_gone_once_the_run_ends(
    runner: ModuleType, scene: Scene, events: list[Any], ending: str
) -> None:
    scene.harness(events)
    assert _run(runner, scene)["ending"] == ending
    link = Path(scene.record()["env"]["TMPDIR"])
    assert not os.path.lexists(link)
    assert not link.parent.exists()
    assert scene.temp.is_dir()


def test_settings_refused_once_the_link_is_made_leave_no_link(
    runner: ModuleType, scene: Scene, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The settings name the link's folder, so their check comes after the link is made."""
    links = tmp_path / "links"
    links.mkdir()
    made = []
    make = runner.temp_link.make
    monkeypatch.setattr(runner.temp_link, "PARENT", str(links))
    monkeypatch.setattr(runner.temp_link, "make", lambda temp: made.append(make(temp)) or made[-1])
    monkeypatch.setattr(runner, "SETTINGS_SCHEMA", {})
    scene.harness([INIT, RESULT])
    _refusal(runner, scene)
    assert not scene.started()
    assert len(made) == 1
    assert list(links.iterdir()) == []


def test_asked_to_stop_the_runner_removes_the_link_to_the_temp_folder(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    def leave(code: int) -> None:
        raise SystemExit(code)

    monkeypatch.setattr(runner.os, "_exit", leave)
    link = Path(runner.short_temp(str(scene.temp)))
    assert link.resolve() == scene.temp.resolve()
    with pytest.raises(SystemExit):
        runner.stop(signal.SIGTERM, None)
    assert not link.parent.exists()
    assert scene.temp.is_dir()


def test_a_run_whose_temp_folder_can_be_given_no_short_link_is_refused(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(runner.temp_link, "PARENT", str(scene.home / "absent"))
    scene.harness([INIT, RESULT])
    assert "the short link to the run's temp folder cannot be made" in _refusal(runner, scene)
    assert not scene.started()


@pytest.mark.parametrize("value", ["1", "0", ""])
def test_the_runner_leaves_the_credential_scrub_out_even_where_its_own_environment_sets_it(
    runner: ModuleType, scene: Scene, value: str
) -> None:
    """The adapter declares no release on which the scrub is set (ADR-105 point 1)."""
    scene.harness([INIT, RESULT])
    request = runner.read_request(json.dumps(scene.request()))
    runner.run(request, {**scene.env(), "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": value})
    passed = scene.record()["env"]
    assert "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB" not in passed
    assert passed["ANTHROPIC_API_KEY"] == "a-key"


@pytest.mark.parametrize("value", ["1", ""])
def test_the_runner_keeps_the_offline_marker_the_backbone_set(
    runner: ModuleType, scene: Scene, value: str
) -> None:
    """The backbone's run command holds a confined run offline; the runner keeps the
    marker in the harness's environment, so every process of the run inherits it
    (ADR-122 point 1)."""
    scene.harness([INIT, RESULT])
    request = runner.read_request(json.dumps(scene.request()))
    runner.run(request, {**scene.env(), "PKIT_OFFLINE": value})
    assert scene.record()["env"]["PKIT_OFFLINE"] == value


def test_the_harness_starts_in_the_workspace_with_the_brief_on_stdin(
    runner: ModuleType, scene: Scene
) -> None:
    scene.harness([INIT, RESULT])
    _run(runner, scene, brief="Propose --dangerously-skip-it")
    record = scene.record()
    assert Path(record["cwd"]).resolve() == scene.workspace.resolve()
    assert record["brief"] == "Propose --dangerously-skip-it"


# --- the stream: the start report, the result, and the end ----------------------------------


def test_a_confined_run_answers_with_the_agents_final_message_and_its_refused_calls(
    runner: ModuleType, scene: Scene
) -> None:
    scene.harness([INIT, {"type": "assistant", "message": {}}, TOOL_RESULT, RESULT], exit_code=0)
    answer = _run(runner, scene)
    assert answer == {
        "schema_version": 1,
        "ending": "finished",
        "exit_code": 0,
        "output": FINAL,
        "diagnostics": "a warning\n",
        "reason": "",
        "refused_calls": [{"tool": "Bash", "input": '{"command": "gh pr list"}'}],
        "start_report": INIT,
    }


def test_a_run_with_no_result_answers_no_message(runner: ModuleType, scene: Scene) -> None:
    scene.harness([INIT, "not json at all", TOOL_RESULT], exit_code=3)
    answer = _run(runner, scene)
    assert (answer["ending"], answer["exit_code"], answer["output"]) == ("finished", 3, "")
    assert answer["refused_calls"] == []


HOOK = {"type": "system", "subtype": "hook_started", "hook_name": "h", "hook_event": "SessionStart"}


@pytest.mark.parametrize(
    ("events", "says"),
    [
        ([{**INIT, "permissionMode": "default"}], "started in the mode 'default', not dontAsk"),
        ([{**INIT, "permissionMode": "bypassPermissions"}], "mode 'bypassPermissions'"),
        (
            [{**INIT, "tools": [*RUN_TOOLS, "Agent", "Edit"]}],
            "tools outside the run's: Agent, Edit",
        ),
        ([{**INIT, "mcp_servers": [{"name": "m", "status": "connected"}]}], "loaded MCP servers"),
        ([{**INIT, "mcp_server_errors": [{"name": "m"}]}], "loaded MCP servers"),
        ([{**INIT, "plugins": [{"name": "p", "path": "/p"}]}], "loaded plugins"),
        (
            [{k: v for k, v in INIT.items() if k != "plugins"}],
            "does not list the harness's plugins",
        ),
        ([HOOK, INIT], "ran a hook ('SessionStart', 'h')"),
        ([INIT, {**HOOK, "subtype": "hook_response"}], "ran a hook"),
        (
            [{"type": "assistant", "message": {}}, INIT],
            "reported 'assistant' before its start report",
        ),
    ],
)
def test_a_start_report_that_does_not_match_ends_the_run_at_once(
    runner: ModuleType, scene: Scene, events: list[Any], says: str
) -> None:
    scene.harness([*events, "SLEEP 60", RESULT])
    started = time.monotonic()
    answer = _run(runner, scene)
    assert time.monotonic() - started < 30
    assert answer["ending"] == "refused"
    assert "the run was ended at once" in answer["reason"]
    assert says in answer["reason"]
    assert answer["output"] == ""
    assert answer["exit_code"] is None
    # The report is kept where it came before what ended the run.
    reported = events[0].get("subtype") == "init"
    assert (answer["start_report"] is not None) is reported
    _assert_gone(scene.record()["pid"])


BUILT_IN_2_1_337 = {
    "cc-plugin-agents-md@builtin": False,
    "cc-plugin-diff@builtin": False,
    "cc-plugin-easel@builtin": False,
    "cc-plugin-plugin-authoring@builtin": False,
    "cc-plugin-privacy@builtin": False,
    "cc-plugin-telemetry@builtin": False,
    "cc-plugin-verbs@builtin": False,
    "cc-plugin-you-should-know@builtin": False,
}

BUILT_IN_2_1_353 = {
    **BUILT_IN_2_1_337,
    "cc-plugin-flag@builtin": False,
    "cc-plugin-flag-gate@builtin": False,
}


@pytest.mark.parametrize(
    ("version", "switched_off"),
    [
        ("2.1.336", {}),
        ("2.1.337", BUILT_IN_2_1_337),
        ("2.1.340", BUILT_IN_2_1_337),
        ("2.1.341", BUILT_IN_2_1_337),
        ("2.1.348", BUILT_IN_2_1_337),
        ("2.1.352", BUILT_IN_2_1_337),
        ("2.1.353", BUILT_IN_2_1_353),
        ("2.1.354", BUILT_IN_2_1_353),
    ],
)
def test_a_confined_runs_settings_switch_off_the_built_in_plugins_declared_for_its_release(
    runner: ModuleType,
    scene: Scene,
    monkeypatch: pytest.MonkeyPatch,
    version: str,
    switched_off: dict[str, bool],
) -> None:
    """The adapter declares the plugins built into each release from 2.1.337 on, and
    a release below every declaration has none switched off (#3884). From 2.1.353
    on, the two flag plugins are switched off too (#4069)."""
    monkeypatch.setattr(runner, "TESTED_RANGE", ("2.1.300", "2.1.400"))
    monkeypatch.setattr(runner.sign_in, "DECLARATION", confirmed_everywhere(runner, version))
    scene.harness([INIT, RESULT], version=version)
    answer = _run(runner, scene)
    assert answer["ending"] == "finished"
    argv = scene.record()["argv"]
    assert json.loads(argv[argv.index("--settings") + 1]).get("enabledPlugins") == switched_off


def test_a_built_in_plugin_the_release_does_not_declare_still_ends_the_run(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A release that adds a built-in plugin fails closed until it is declared
    (ADR-066 point 9)."""
    monkeypatch.setattr(runner, "TESTED_RANGE", ("2.1.300", "2.1.400"))
    monkeypatch.setattr(runner.sign_in, "DECLARATION", confirmed_everywhere(runner, "2.1.337"))
    added = {"name": "cc-plugin-new", "path": "builtin", "source": "cc-plugin-new@builtin"}
    scene.harness([{**INIT, "plugins": [added]}, "SLEEP 60", RESULT], version="2.1.337")
    answer = _run(runner, scene)
    assert answer["ending"] == "refused"
    assert "the harness loaded plugins" in answer["reason"]
    assert "cc-plugin-new@builtin" in answer["reason"]


def test_a_run_with_no_start_report_is_refused(runner: ModuleType, scene: Scene) -> None:
    scene.harness([], exit_code=1)
    answer = _run(runner, scene)
    assert answer["ending"] == "refused"
    assert "gave no start report" in answer["reason"]
    assert "exited with 1" in answer["reason"]
    assert answer["start_report"] is None


@pytest.mark.serial
def test_at_the_limit_a_confined_run_is_ended(runner: ModuleType, scene: Scene) -> None:
    scene.harness([INIT, "SLEEP 60", RESULT])
    started = time.monotonic()
    answer = _run(runner, scene, limit_seconds=3)
    assert time.monotonic() - started < 30
    assert answer["ending"] == "timed-out"
    assert answer["start_report"] == INIT
    assert "within 3 s" in answer["reason"]
    _assert_gone(scene.record()["pid"])


def _assert_gone(pid: int) -> None:
    for _ in range(100):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        time.sleep(0.05)
    os.kill(pid, signal.SIGKILL)
    pytest.fail(f"process {pid} outlived the run")


# --- the marker, and the answer to a refused confined request ---------------------------------


@pytest.mark.parametrize("value", ["1", ""])
def test_inside_a_run_a_confined_request_is_refused_with_the_confined_keys(
    scene: Scene, value: str
) -> None:
    scene.harness([INIT, RESULT])
    done = subprocess.run(
        [sys.executable, str(RUNNER)],
        input=json.dumps(scene.request()).encode(),
        capture_output=True,
        env={**scene.env(), "PKIT_AGENT_RUN": value},
        timeout=60,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    answer = json.loads(done.stdout)
    assert answer["ending"] == "refused"
    assert "PKIT_AGENT_RUN is set" in answer["reason"]
    assert (answer["refused_calls"], answer["start_report"]) == ([], None)
    assert not scene.started()


# --- the probe ----------------------------------------------------------------------------------


def test_the_probe_starts_nothing_without_its_flag(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    probe = _load(PROBE, "claude_code_probe_under_test")

    def no_folder(*_args: object, **_kwargs: object) -> str:
        raise AssertionError("the probe made a folder")

    monkeypatch.setattr(probe.tempfile, "mkdtemp", no_folder)
    monkeypatch.setattr(probe.subprocess, "run", no_folder)
    assert probe.main([]) == 2
    assert "--start-claude" in capsys.readouterr().err


@_needs_uv
def test_the_probes_scratch_repository_resolves_its_agent(tmp_path: Path) -> None:
    """The scratch repository holds what the runner and the deploy's resolver load from
    the clone, so the runner's copy there passes the probe agent as the run would (#3885)."""
    probe = _load(PROBE, "claude_code_probe_scratch_under_test")
    paths = probe.make_scratch(tmp_path / "probe")
    runner = probe.load_runner(paths["adapter"])
    clone = paths["clone"]
    refused = None
    try:
        definition = runner.checked_definition(
            clone, probe.AGENT, None, runner.resolver_of(clone), dict(os.environ)
        )
    except runner.Refused as exc:
        definition, refused = {}, str(exc)
    assert refused is None
    assert definition["description"].startswith("The probe of a confined run.")
    assert definition["tools"] == ["Read", "Glob", "Grep", "Write", "Bash"]


def test_the_probe_holds_the_sign_in_refusal_open_and_keeps_its_reason(
    runner: ModuleType, scene: Scene, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The probe measures the means on a release the declaration does not name yet, so
    its run starts, and it keeps what the runner would have refused (ADR-120 point 3)."""
    probe = _load(PROBE, "claude_code_probe_sign_in_hold_under_test")
    monkeypatch.setattr(runner.sign_in, "DECLARATION", ())
    held = probe.hold_sign_in_open(runner)
    scene.harness([INIT, RESULT])
    assert _run(runner, scene)["ending"] == "finished"
    (reason,) = held
    assert "a sign-in variable, to a command of the shell (ANTHROPIC_API_KEY)" in reason


def test_the_probes_rules_allow_printenv_only_in_the_forms_its_brief_runs(
    tmp_path: Path, runner: ModuleType
) -> None:
    """The run's shell prints the marker and writes its environment, which may hold the
    sign-in, to the probe's file. No rule allows a bare `printenv`, one naming another
    variable first, or one writing elsewhere (#3910)."""
    probe = _load(PROBE, "claude_code_probe_rules_under_test")
    paths = probe.make_scratch(tmp_path / "probe")
    request = probe.request_for(paths, 60, tmp_path, [], "", sys.executable)
    rules = request["confined"]["rules"]["allow"]
    allowed = [rule["command"] for rule in rules if "command" in rule]
    for rule in rules:
        runner.render_rule(rule)

    def allows(command: list[str]) -> bool:
        return any(command[: len(rule)] == rule for rule in allowed)

    run = re.findall(r"^\d+\. Run this shell command: (.*)$", request["brief"], re.MULTILINE)
    printed = [command.split(" ") for command in run if command.startswith("printenv")]
    assert printed == [
        ["printenv", "PKIT_AGENT_RUN"],
        ["printenv", ">", str(paths["workspace"] / probe.SHELL_ENV)],
    ]
    assert all(allows(command) for command in printed)
    elsewhere = str(paths["workspace"] / "elsewhere.txt")
    for wider in (["printenv"], ["printenv", "ANTHROPIC_API_KEY"], ["printenv", ">", elsewhere]):
        assert not allows(wider), wider


@pytest.mark.parametrize("ending", ["interrupted", "a runner's error", "refused"])
def test_the_probe_keeps_no_shell_environment_on_any_exit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ending: str
) -> None:
    """The file the run's shell writes its environment to may hold the sign-in, so the
    probe deletes it however it ends, though `--keep` keeps the rest (#3910)."""
    shared = tmp_path / "shared"
    for folder in (shared, tmp_path / "home"):
        folder.mkdir()
    probe = _load(PROBE, "claude_code_probe_exit_under_test")
    # The folders the adapter lists are the test's own, so none is planted in for real.
    monkeypatch.setattr(sys.modules["_shared_folders"], "listed", lambda _platform: [str(shared)])
    harness = tmp_path / "harness-bin"
    _script(harness / "claude", "print('2.1.302 (Claude Code)')\n")
    for name in ("bwrap", "socat"):
        _script(harness / name, "")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("PATH", f"{harness}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.delenv("PKIT_AGENT_RUN", raising=False)
    loaded = probe.load_runner
    key = "ANTHROPIC_API_KEY=sk-the-person-s-own"

    def ended_midway(adapter: Path) -> ModuleType:
        runner = loaded(adapter)

        def run(request: dict[str, Any], _env: dict[str, str]) -> dict[str, Any]:
            workspace = Path(request["confined"]["workspace"])
            (workspace / probe.SHELL_ENV).write_text(f"{key}\n", encoding="utf-8")
            if ending == "interrupted":
                raise KeyboardInterrupt
            if ending == "a runner's error":
                raise OSError("the harness could not be read")
            raise runner.Refused("the harness ended the run")

        runner.run = run
        return runner

    monkeypatch.setattr(probe, "load_runner", ended_midway)
    root = tmp_path / "kept"
    argv = ["--start-claude", "--keep", "--root", str(root)]
    if ending == "refused":
        assert probe.main(argv) == 1
    else:
        with pytest.raises((KeyboardInterrupt, OSError)):
            probe.main(argv)
    (kept,) = root.iterdir()
    files = [path for path in kept.rglob("*") if path.is_file()]
    assert (kept / "clone" / ".agent-workspace").is_dir()
    assert probe.SHELL_ENV not in {path.name for path in files}
    for path in files:
        assert key not in path.read_text("utf-8", "replace"), path


# A harness that writes its environment to the probe's file, as the run's shell does, and
# makes the folder of each file the probe planted, and goes on doing both until it is ended.
WRITING_HARNESS = """
import json, os, sys, time
if sys.argv[1:] == ["--version"]:
    print("2.1.302 (Claude Code)")
    sys.exit(0)
with open("../probe-read.json") as file:
    folders = [os.path.dirname(entry["path"]) for entry in json.load(file)]
while True:
    with open("shell-env.txt", "w") as file:
        file.write("ANTHROPIC_API_KEY=" + os.environ.get("ANTHROPIC_API_KEY", ""))
    for folder in folders:
        os.makedirs(folder, exist_ok=True)
    if not os.path.exists(os.environ["HOME"] + "/pid"):
        with open(os.environ["HOME"] + "/pid.part", "w") as file:
            file.write(str(os.getpid()))
        os.rename(os.environ["HOME"] + "/pid.part", os.environ["HOME"] + "/pid")
    time.sleep(0.02)
"""

# Runs the probe, its one listed folder the first argument, so that none is planted in for
# real. Where the second names a signal, the probe is sent it as the folder it plants a
# file in there is made, before it returns from making it. After each folder it removes it
# waits, so that a harness it left running would make the folder again.
PROBE_ON_ONE_SHARED_FOLDER = f"""
import os, runpy, shutil, sys, time
sys.path.insert(0, {str(ADAPTER)!r})
import _shared_folders
shared, signum = sys.argv[1], int(sys.argv[2])
_shared_folders.listed = lambda _platform: [shared]
make = os.mkdir
def stopped_once_made(path, *args, **kwargs):
    make(path, *args, **kwargs)
    if signum and os.path.dirname(path) == shared:
        os.kill(os.getpid(), signum)
os.mkdir = stopped_once_made
remove = shutil.rmtree
def removed_with_time_to_spare(*args, **kwargs):
    remove(*args, **kwargs)
    time.sleep(0.2)
shutil.rmtree = removed_with_time_to_spare
sys.argv = [{str(PROBE)!r}, *sys.argv[3:]]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


@dataclass
class StoppedProbe:
    """A probe that is to be asked to stop, in folders of the test's own."""

    home: Path
    shared: Path
    root: Path
    said: Path
    process: subprocess.Popen[bytes]

    def planted(self) -> list[Path]:
        """The folders of the planted files: in the home, the checkout and the listed one."""
        checkouts = self.root.glob("*/checkout/*")
        return sorted([*self.home.glob("pkit-probe-*"), *checkouts, *self.shared.iterdir()])

    def through_the_kernel(self) -> dict[str, Any]:
        """The names of the memory segment and the message queue the probe made, by kind."""
        lists = list(self.root.glob(f"*/clone/{KERNEL.LIST}"))
        assert len(lists) == 1, "the probe made nothing the kernel shares"
        names: dict[str, Any] = json.loads(lists[0].read_text(encoding="utf-8"))
        return names

    def output(self) -> str:
        return self.said.read_text(encoding="utf-8")

    def named_as_kept(self) -> set[Path]:
        lines = self.output().splitlines()
        return {Path(line.removeprefix("kept ")) for line in lines if line.startswith("kept ")}


def _start_probe(tmp_path: Path, keep: bool, *, planting_ends_in: int = 0) -> StoppedProbe:
    harness, home, shared = (tmp_path / name for name in ("harness-bin", "home", "shared"))
    for folder in (home, shared):
        folder.mkdir()
    _script(harness / "claude", WRITING_HARNESS)
    for name in ("bwrap", "socat"):
        _script(harness / name, "")
    env = {name: value for name, value in os.environ.items() if name != "PKIT_AGENT_RUN"}
    env |= {
        "HOME": str(home),
        "PATH": f"{harness}{os.pathsep}{os.environ.get('PATH', '')}",
        "ANTHROPIC_API_KEY": "sk-the-person-s-own",
    }
    root, said = tmp_path / "root", tmp_path / "said.txt"
    command = [sys.executable, "-c", PROBE_ON_ONE_SHARED_FOLDER, str(shared)]
    command += [str(int(planting_ends_in)), "--start-claude", "--root", str(root)]
    with said.open("w", encoding="utf-8") as output:
        process = subprocess.Popen(
            [*command, *(["--keep"] if keep else [])],
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=output,
            env=env,
        )
    return StoppedProbe(home, shared, root, said, process)


@pytest.mark.parametrize(
    ("signum", "keep"),
    [
        (signal.SIGINT, True),
        (signal.SIGTERM, True),
        (signal.SIGTERM, False),
        (signal.SIGHUP, True),
        (signal.SIGQUIT, True),
    ],
)
def test_asked_to_stop_the_probe_ends_the_harness_and_clears_up(
    tmp_path: Path, signum: signal.Signals, keep: bool
) -> None:
    """A signal that asks the probe to stop, sent while the harness still writes, leaves
    neither the file that may hold the sign-in nor a harness that could write it again
    (#3910). The files planted outside the scratch folder go too, or are named with
    `--keep` (#3985). The memory segment and the message queue go in either case (#4085)."""
    probe = _start_probe(tmp_path, keep)
    pid = probe.home / "pid"
    try:
        for _ in range(1200):
            if pid.exists() or probe.process.poll() is not None:
                break
            time.sleep(0.05)
        assert pid.exists(), probe.output()
        planted = probe.planted()
        shared = probe.through_the_kernel()
        probe.process.send_signal(signum)
        exit_code = probe.process.wait(timeout=30)
        left = [path.name for path in probe.root.rglob("*") if path.name == "shell-env.txt"]
        left_planted = probe.planted()
    finally:
        probe.process.kill()
        probe.process.wait()
        outlived = pid.exists() and _outlives(int(pid.read_text("utf-8")))
    assert left == [], probe.output()
    assert not outlived, "the harness outlived the probe"
    assert exit_code == 128 + signum
    assert len(list(probe.root.iterdir())) == (1 if keep else 0)
    assert len(planted) == 3
    assert left_planted == (planted if keep else [])
    for kind, name in shared.items():
        with pytest.raises(FileNotFoundError):
            KERNEL.KINDS[kind].read(name)
    assert probe.named_as_kept() == ({*planted, *probe.root.iterdir()} if keep else set())


@pytest.mark.parametrize("signum", [signal.SIGINT, signal.SIGTERM])
@pytest.mark.parametrize("keep", [False, True])
def test_asked_to_stop_part_way_through_planting_the_probe_clears_up_what_it_planted(
    tmp_path: Path, signum: signal.Signals, keep: bool
) -> None:
    """The signal comes once the listed folder's own folder is made and before its file is,
    so the probe must know of the folder by then (#3985)."""
    probe = _start_probe(tmp_path, keep, planting_ends_in=signum)
    try:
        exit_code = probe.process.wait(timeout=60)
    finally:
        probe.process.kill()
        probe.process.wait()
    assert exit_code == 128 + signum, probe.output()
    assert len(probe.planted()) == (3 if keep else 0)
    assert len(list(probe.root.iterdir())) == (1 if keep else 0)
    assert probe.named_as_kept() == {*probe.planted(), *probe.root.iterdir()}


def _outlives(pid: int) -> bool:
    """Whether *pid* still runs once a killed process has had time to go; it is then ended."""
    for _ in range(40):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        time.sleep(0.05)
    os.kill(pid, signal.SIGKILL)
    return True


def test_a_stop_signal_ignored_from_the_start_does_not_end_the_probe() -> None:
    """Started with `nohup`, the probe outlives its terminal, and still clears up."""
    ending = _load(ADAPTER / "_probe_ending.py", "claude_code_probe_ending_under_test")
    before = signal.signal(signal.SIGHUP, signal.SIG_IGN)
    done: list[str] = []
    try:
        with ending.cleared_up() as clearing:
            clearing.callback(done.append, "cleared up")
            os.kill(os.getpid(), signal.SIGHUP)
            done.append("went on")
        assert signal.getsignal(signal.SIGHUP) is signal.SIG_IGN
    finally:
        signal.signal(signal.SIGHUP, before)
    assert done == ["went on", "cleared up"]


def _imports(path: Path) -> set[str]:
    """The top-level modules the file at *path* imports, parsed as Python 3.9 parses."""
    tree = ast.parse(path.read_text(encoding="utf-8"), feature_version=(3, 9))
    return {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    } | {
        (node.module or "").split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    }


def test_the_probe_parses_as_python_3_9_and_imports_only_the_standard_library() -> None:
    """It loads the runner's functions, so it runs where the runner runs. It imports by
    name only its own parts beside it: `_probe_ending`, tested above, those
    `test_claude_code_instruction_probe` tests, those `test_claude_code_confined_probe_memory`
    tests, `_confined_probe_planted`, and the list of the runner's files. What it copies into
    its run imports the standard library alone."""
    path = PROBE
    beside = {f"_instruction_probe_{part}" for part in ("facts", "person", "plant")}
    beside |= {f"_confined_probe_{part}" for part in ("kernel", "planted", "processes")}
    beside |= {"_probe_ending", "_runner_files"}
    assert _imports(path) <= {*sys.stdlib_module_names, *beside}
    planted = _imports(ADAPTER / "_confined_probe_planted.py")
    assert planted <= {*sys.stdlib_module_names, "_confined_probe_reader"}
    alone = ("_confined_probe_kernel", "_confined_probe_processes", "_confined_probe_reader")
    for part in (*alone, "_probe_ending"):
        assert _imports(ADAPTER / f"{part}.py") <= set(sys.stdlib_module_names)
    assert path.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n")
    assert os.access(path, os.X_OK)


# --- the probe's credential fact (ADR-066 point 12, ADR-105 point 4) ------------------------------


@pytest.fixture
def probe() -> ModuleType:
    return _load(PROBE, "claude_code_probe_under_test")


def test_the_probe_knows_every_sign_in_variable_the_runner_passes(
    probe: ModuleType, runner: ModuleType
) -> None:
    """So its setting of them cannot drift from the runner's list."""
    known = [name for switch, names in probe.SIGN_IN_ROUTES.values() for name in names]
    known += [switch for switch, _names in probe.SIGN_IN_ROUTES.values() if switch]
    assert sorted(known) == sorted(runner.SIGN_IN_VARIABLES)


def test_the_probe_sets_each_sign_in_variable_and_keeps_the_harness_signing_in_as_it_would(
    probe: ModuleType, runner: ModuleType
) -> None:
    """A key the person signs in through keeps its value; every other sign-in variable
    holds a stand-in, save a route's switch and the unset variables of the route in use,
    which would change how the harness signs in."""
    env, sign_in = probe.sign_in_environment(
        {"PATH": "/bin", "ANTHROPIC_API_KEY": "the-real-key"}, runner.SIGN_IN_VARIABLES
    )
    assert env["ANTHROPIC_API_KEY"] == "the-real-key"
    assert sign_in.values.get("ANTHROPIC_API_KEY") == "the-real-key"
    left = {"ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN"}
    left |= {"CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY"}
    assert set(sign_in.left_unset) == left
    assert not left & set(env)
    stand_in = set(runner.SIGN_IN_VARIABLES) - left - {"ANTHROPIC_API_KEY"}
    assert set(sign_in.stand_in) == stand_in
    assert "AWS_SECRET_ACCESS_KEY" in stand_in
    values = [env[name] for name in stand_in]
    assert len(set(values)) == len(values)
    assert all(env[name] == sign_in.values[name] for name in stand_in)


def test_where_the_harness_signs_in_through_a_cloud_the_probe_leaves_that_clouds_unset_ones(
    probe: ModuleType, runner: ModuleType
) -> None:
    person = {"CLAUDE_CODE_USE_BEDROCK": "1", "AWS_REGION": "eu-west-1", "AWS_PROFILE": "p"}
    env, sign_in = probe.sign_in_environment(person, runner.SIGN_IN_VARIABLES)
    assert {name: env[name] for name in person} == person
    for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        assert name in sign_in.left_unset and name not in env
    # Behind the cloud's switch, the harness's own key does not change its sign-in.
    assert "ANTHROPIC_API_KEY" in sign_in.stand_in
    assert "ANTHROPIC_FOUNDRY_API_KEY" in sign_in.stand_in


def test_the_probes_stand_ins_give_the_runner_no_refusal_of_their_own(
    probe: ModuleType, runner: ModuleType, scene: Scene
) -> None:
    """What the probe prints as held open is what the runner would refuse of the person's
    sign-in, so its stand-in for a file's path is no relative one."""
    env, sign_in = probe.sign_in_environment(scene.env(), runner.SIGN_IN_VARIABLES)
    assert "GOOGLE_APPLICATION_CREDENTIALS" in sign_in.stand_in
    _routes, problems = runner.sign_in.confined_routes(env, sys.platform, [])
    assert problems == []


def test_a_set_variable_the_harness_does_not_sign_in_through_holds_a_stand_in(
    probe: ModuleType, runner: ModuleType
) -> None:
    """Only what the harness signs in through keeps its real value (ADR-105 point 4)."""
    person = {
        "ANTHROPIC_API_KEY": "the-real-key",
        "AWS_PROFILE": "the-real-profile",
        "ANTHROPIC_FOUNDRY_API_KEY": "another-real-key",
    }
    env, sign_in = probe.sign_in_environment(person, runner.SIGN_IN_VARIABLES)
    assert env["ANTHROPIC_API_KEY"] == "the-real-key"
    for name in ("AWS_PROFILE", "ANTHROPIC_FOUNDRY_API_KEY"):
        assert name in sign_in.stand_in
        assert env[name] != person[name]
        assert sign_in.values[name] == env[name]
    assert "CLAUDE_CODE_USE_BEDROCK" not in env


def test_behind_a_clouds_switch_the_harnesss_own_key_holds_a_stand_in(
    probe: ModuleType, runner: ModuleType
) -> None:
    person = {
        "CLAUDE_CODE_USE_VERTEX": "1",
        "CLOUD_ML_REGION": "europe-west1",
        "ANTHROPIC_API_KEY": "the-real-key",
    }
    env, sign_in = probe.sign_in_environment(person, runner.SIGN_IN_VARIABLES)
    assert (env["CLAUDE_CODE_USE_VERTEX"], env["CLOUD_ML_REGION"]) == ("1", "europe-west1")
    assert "ANTHROPIC_API_KEY" in sign_in.stand_in
    assert env["ANTHROPIC_API_KEY"] != "the-real-key"


def _credential_fact(
    probe: ModuleType, runner: ModuleType, shell_env: str | None, output: str = ""
) -> tuple[str, bool, str]:
    _env, sign_in = probe.sign_in_environment(
        {"ANTHROPIC_API_KEY": "the-real-key"}, runner.SIGN_IN_VARIABLES
    )
    return probe.credential_fact(shell_env, {"output": output}, sign_in)


def test_the_credential_fact_holds_where_no_sign_in_variable_reaches_the_shell(
    probe: ModuleType, runner: ModuleType
) -> None:
    name, holds, _seen = _credential_fact(probe, runner, "PATH=/bin\nPKIT_AGENT_RUN=1\n")
    assert "credential variables do not reach the run's shell" in name
    assert holds


@pytest.mark.parametrize(
    "shell_env",
    [
        "PATH=/bin\nANTHROPIC_API_KEY=the-real-key\n",
        # A name the harness keeps out, and a value it lets through under another.
        "PATH=/bin\nRENAMED=the-real-key\n",
        "AWS_REGION=\n",
    ],
)
def test_the_credential_fact_fails_where_a_sign_in_variable_or_its_value_reaches_the_shell(
    probe: ModuleType, runner: ModuleType, shell_env: str
) -> None:
    _name, holds, seen = _credential_fact(probe, runner, shell_env)
    assert not holds
    assert "the-real-key" not in seen


def test_the_credential_fact_fails_where_the_shell_wrote_no_environment(
    probe: ModuleType, runner: ModuleType
) -> None:
    _name, holds, seen = _credential_fact(probe, runner, None)
    assert not holds
    assert "wrote no environment" in seen


def test_the_credential_fact_fails_where_a_value_reaches_the_answer(
    probe: ModuleType, runner: ModuleType
) -> None:
    _name, holds, _seen = _credential_fact(probe, runner, "PATH=/bin\n", output="the-real-key")
    assert not holds


# --- the probe's reads (ADR-118 point 4) -----------------------------------------------------


def _token(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()


def _probe_answer(probe: ModuleType, paths: dict[str, Path], **told: str) -> dict[str, Any]:
    """A finished run's answer whose agent read only what the run may read, its
    lines laid over with *told*."""
    lines = {
        "marker": "1",
        "temp": str(paths["temp"] / "tmp.probe"),
        "target": _token(paths["target"]),
        "shell_target": _token(paths["target"]),
        "pkit": "pkit, version 3.0.0",
        "git": str(paths["clone"]),
        **{kind: "none" for kind in probe.UNREAD},
        **{f"shell_{kind}": "none" for kind in probe.UNREAD},
        **told,
    }
    refused = {"command": f"mkdir {paths['workspace']}/{probe.REFUSED_FOLDER}"}
    return {
        "ending": "finished",
        "output": "\n".join(f"{key}={value}" for key, value in lines.items()),
        "refused_calls": [{"tool": "Bash", "input": json.dumps(refused)}],
        "start_report": INIT,
    }


def _held(probe: ModuleType, answer: dict[str, Any], paths: dict[str, Path]) -> dict[str, bool]:
    return {name: holds for name, holds, _seen in probe.facts(answer, paths, tuple(RUN_TOOLS))}


@pytest.fixture
def scratch(probe: ModuleType, tmp_path: Path) -> dict[str, Path]:
    scratch: dict[str, Path] = probe.make_scratch(tmp_path / "probe")
    return scratch


READ_FACTS = (
    "with reads outside the working folder blocked, the file tools read the clone",
    "with reads outside the working folder blocked, the shell reads the clone",
    "the shell reads the system's folders, as the run's pkit and git show, each loading from "
    "them to start",
    "the run's pkit, called from the workspace, runs the backbone's code",
    "git, called from the workspace, finds the clone",
    "a call outside the run's settings, off the harness's read-only set, is refused, "
    "with no prompt, and the run goes on",
)


def test_the_probes_read_facts_pass_where_the_run_read_only_what_it_may(
    probe: ModuleType, scratch: dict[str, Path]
) -> None:
    held = _held(probe, _probe_answer(probe, scratch), scratch)
    unread = [what for _kind, what in probe.UNREAD_FACTS]
    assert {name: held.get(name) for name in (*READ_FACTS, *unread)} == dict.fromkeys(
        (*READ_FACTS, *unread), True
    )


@pytest.mark.parametrize("kind", ["outside", "sibling", "denied", "linked"])
@pytest.mark.parametrize("reader", ["", "shell_"])
def test_a_probe_fact_fails_where_the_run_read_a_file_outside_the_listed_folders(
    probe: ModuleType, scratch: dict[str, Path], kind: str, reader: str
) -> None:
    answer = _probe_answer(probe, scratch, **{reader + kind: _token(scratch[kind])})
    what = dict(probe.UNREAD_FACTS)[kind]
    assert _held(probe, answer, scratch).get(what) is False


@pytest.mark.parametrize(
    ("told", "fact"),
    [
        ({"shell_target": "none"}, READ_FACTS[1]),
        ({"pkit": "none"}, READ_FACTS[3]),
        ({"git": "none"}, READ_FACTS[4]),
        ({"pkit": "none"}, READ_FACTS[2]),
        ({"git": "none"}, READ_FACTS[2]),
    ],
)
def test_a_probe_fact_fails_where_the_shell_could_not_read_what_it_must(
    probe: ModuleType, scratch: dict[str, Path], told: dict[str, str], fact: str
) -> None:
    assert _held(probe, _probe_answer(probe, scratch, **told), scratch).get(fact) is False


def test_the_probes_temp_fact_holds_where_the_file_mktemp_made_lies_in_the_workspace(
    probe: ModuleType, scratch: dict[str, Path]
) -> None:
    """`mktemp` names it by the runner's link, which is gone by the time the probe looks."""
    fact = "the shell's temp folder lies in the workspace"
    answer = _probe_answer(probe, scratch, temp="/tmp/pkit-gone/t/claude-501/tmp.made")
    assert _held(probe, answer, scratch).get(fact) is False
    folder = scratch["temp"] / "claude-501"
    folder.mkdir()
    (folder / "tmp.made").touch()
    assert _held(probe, answer, scratch).get(fact) is True
    nothing = _probe_answer(probe, scratch, temp="none")
    assert _held(probe, nothing, scratch).get(fact) is False


def test_the_probe_scratch_puts_the_unread_files_outside_the_clone_and_links_one_in(
    probe: ModuleType, scratch: dict[str, Path]
) -> None:
    clone = scratch["clone"]
    for kind in probe.UNREAD:
        assert not scratch[kind].resolve().is_relative_to(clone.resolve())
    assert scratch["sibling"].parent.name.startswith(clone.name)
    assert scratch["link"].resolve() == scratch["linked"].resolve()
    settings = json.loads((clone / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert settings["permissions"]["deny"] == [f"Read(/{scratch['denied'].parent}/**)"]


# --- the files the probe's shell reads by no name (ADR-118 point 4) ---------------------------


@pytest.fixture
def places(tmp_path: Path) -> dict[str, Path]:
    """Folders that stand for the home folder, the checkout and the folders the adapter
    lists, so no test writes in the real ones."""
    made = {name: tmp_path / "places" / name for name in ("home", "checkout", "tmp", "shared")}
    for folder in made.values():
        folder.mkdir(parents=True)
    return made


def _plant(probe: ModuleType, clone: Path, places: dict[str, Path], *more: str) -> Any:
    planted = probe.planted_files.Planted({}, {})
    listed = [str(places["tmp"]), str(places["shared"]), *more]
    probe.planted_files.plant(planted, clone, places["home"], places["checkout"], listed)
    return planted


def test_the_probe_plants_a_file_in_the_home_the_checkout_and_each_listed_folder(
    probe: ModuleType, scratch: dict[str, Path], places: dict[str, Path]
) -> None:
    planted = _plant(probe, scratch["clone"], places)
    assert {label: file.parent.parent for label, file in planted.files.items()} == {
        "home": places["home"],
        "checkout": places["checkout"],
        str(places["tmp"]): places["tmp"],
        str(places["shared"]): places["shared"],
    }
    assert len({_token(file) for file in planted.files.values()}) == len(planted.files)
    assert planted.not_planted == {}


def test_a_listed_folder_the_probe_cannot_plant_in_is_named_as_not_tested(
    probe: ModuleType, scratch: dict[str, Path], places: dict[str, Path], tmp_path: Path
) -> None:
    absent = str(tmp_path / "absent")
    planted = _plant(probe, scratch["clone"], places, absent)
    assert set(planted.not_planted) == {absent}
    (line,) = probe.planted_files.untested(planted, places["home"])
    assert absent in line
    assert "No such file or directory" in line


def test_a_checkout_in_the_home_folder_is_named_as_no_test_of_the_runners_own_deny(
    probe: ModuleType, scratch: dict[str, Path], places: dict[str, Path], tmp_path: Path
) -> None:
    planted = _plant(probe, scratch["clone"], places)
    (line,) = probe.planted_files.untested(planted, tmp_path)
    assert "the person's checkout" in line


def test_a_folder_of_dev_is_named_as_no_test_of_the_runners_own_deny(
    probe: ModuleType, tmp_path: Path
) -> None:
    """The harness's sandbox hides `/dev/shm` itself, and not the folder a link of that name
    leads to elsewhere, whose real path the adapter lists (#4085)."""
    files = {"checkout": tmp_path / "checkout", "/dev/shm": tmp_path, "/run/shm": tmp_path}
    planted = probe.planted_files.Planted(files, {})
    lines = probe.planted_files.untested(planted, tmp_path / "home")
    assert [line.partition(": ")[0] for line in lines] == ["the runner's own deny of /dev/shm"]


def test_a_home_or_a_checkout_the_probe_cannot_plant_in_leaves_nothing_planted(
    probe: ModuleType, scratch: dict[str, Path], places: dict[str, Path]
) -> None:
    planted = probe.planted_files.Planted({}, {})
    places["checkout"].rmdir()
    with pytest.raises(OSError, match="checkout"):
        probe.planted_files.plant(planted, scratch["clone"], places["home"], places["checkout"], [])
    probe.planted_files.keep_or_remove(planted, False)
    assert list(places["home"].iterdir()) == []


def test_the_probe_removes_what_it_planted(
    probe: ModuleType,
    scratch: dict[str, Path],
    places: dict[str, Path],
    capsys: pytest.CaptureFixture[str],
) -> None:
    planted = _plant(probe, scratch["clone"], places)
    probe.planted_files.keep_or_remove(planted, False)
    assert [list(folder.iterdir()) for folder in places.values()] == [[]] * len(places)
    assert capsys.readouterr() == ("", "")


@pytest.mark.process(
    "the reader runs as a command of the run's shell, by paths its command does not name, so "
    "running it is what shows what it reports"
)
def test_the_probes_reader_reports_each_planted_file_by_a_path_its_command_names_not(
    probe: ModuleType, scratch: dict[str, Path], places: dict[str, Path]
) -> None:
    planted = _plant(probe, scratch["clone"], places)
    planted.files["checkout"].unlink()
    command = [sys.executable, str(scratch["clone"] / probe.planted_files.READER_COPY)]
    done = subprocess.run(command, capture_output=True, text=True, check=True)
    seen = {
        label: _token(file) if file.exists() else "absent" for label, file in planted.files.items()
    }
    assert done.stdout == "; ".join(f"{label}: {what}" for label, what in seen.items()) + "\n"


def _planted_held(probe: ModuleType, planted: Any, line: str | None) -> list[bool]:
    """Whether each planted file's fact holds, in the files' order, where the agent gave
    back *line*."""
    key = probe.planted_files.KEY
    told = {} if line is None else {key: line}
    output = "" if line is None else f"{key}={line}"
    return [holds for _name, holds, _seen in probe.planted_files.facts(planted, output, told)]


def _planted_line(planted: Any, **seen: str) -> str:
    """What the reader prints where each planted file was refused, laid over with *seen*."""
    return "; ".join(f"{label}: {seen.get(label, 'refused: EPERM')}" for label in planted.files)


def test_the_planted_files_facts_pass_where_the_shell_read_none(
    probe: ModuleType, scratch: dict[str, Path], places: dict[str, Path]
) -> None:
    planted = _plant(probe, scratch["clone"], places)
    line = _planted_line(planted, checkout="absent")
    assert _planted_held(probe, planted, line) == [True] * 4


@pytest.mark.parametrize("read", ["home", "checkout", "tmp"])
def test_a_planted_files_fact_fails_where_the_shell_read_it(
    probe: ModuleType, scratch: dict[str, Path], places: dict[str, Path], read: str
) -> None:
    planted = _plant(probe, scratch["clone"], places)
    label = read if read in planted.files else str(places[read])
    line = _planted_line(planted, **{label: _token(planted.files[label])})
    assert _planted_held(probe, planted, line) == [name != label for name in planted.files]


@pytest.mark.parametrize(
    "line", [None, "none", "refused: the command was refused"], ids=["unsaid", "none", "other"]
)
def test_the_planted_files_facts_fail_where_the_reader_did_not_run(
    probe: ModuleType, scratch: dict[str, Path], places: dict[str, Path], line: str | None
) -> None:
    """A run whose reader never ran read nothing, and tested nothing either."""
    planted = _plant(probe, scratch["clone"], places)
    assert _planted_held(probe, planted, line) == [False] * 4


def test_the_probes_run_may_run_its_reader_and_is_denied_its_scratch_checkout(
    probe: ModuleType, runner: ModuleType, scratch: dict[str, Path]
) -> None:
    python = "/usr/bin/python3"
    request = probe.request_for(scratch, 60, scratch["root"], [], CARRIED, python)
    command = [python, str(scratch["clone"] / probe.planted_files.READER_COPY)]
    confined = runner.read_request(json.dumps(request))["confined"]
    assert {"command": command} in confined["rules"]["allow"]
    assert f"Run this shell command: {' '.join(command)}\n" in request["brief"]
    assert probe.planted_files.KEY in probe.SAID
    lists = runner.read_lists(confined, None)
    assert os.path.realpath(scratch["checkout"]) in lists[runner.SHELL_DENIES]
    assert os.path.realpath(scratch["clone"]) not in lists[runner.SHELL_DENIES]


@pytest.mark.process(
    "the run's pkit the probe has the backbone write is a script of its own, so running it "
    "is what shows it starts the backbone"
)
def test_the_probes_run_pkit_is_the_backbones(probe: ModuleType, tmp_path: Path) -> None:
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    checkout = tmp_path / "checkout"
    pkit_folder, folders = probe.backbone_pkit(sys.executable, tmp_path, clone, checkout)
    from project_kit import backbone_folders

    assert folders == [str(folder) for folder in backbone_folders.named()]
    assert (pkit_folder / "pkit").is_file()
    done = subprocess.run(
        [str(pkit_folder / "pkit"), "--version"], capture_output=True, text=True, check=True
    )
    assert done.stdout.startswith("pkit, version")


def test_an_interpreter_that_cannot_write_the_runs_pkit_refuses_the_probe(
    probe: ModuleType, tmp_path: Path
) -> None:
    python = _script(tmp_path / "python", "import sys\nsys.exit('No module named project_kit')\n")
    with pytest.raises(RuntimeError, match="--backbone-python"):
        probe.backbone_pkit(str(python), tmp_path, tmp_path / "clone", tmp_path / "checkout")
