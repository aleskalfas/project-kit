"""The Claude Code adapter's agent runner, `run-agent.py`, in its unconfined form (ADR-066
points 1, 2, 4, 8 and 10; #1742, #1744). The confined form has its own tests,
`test_claude_code_confined_run.py`.

- it reads a request and refuses one it does not run: another version, a key
  it does not know, an agent that is no name, an empty brief, a folder that is
  not an absolute directory, a limit out of range, an effort outside the levels;
- inside a run, the marker set even empty, it refuses and starts nothing, and
  it sets the marker for every run it starts;
- it passes the harness the closed set of flags and nothing else, and refuses
  a command line with any other: none of the flags ADR-066 point 4 rules out
  can be passed;
- it finds the agent where Claude Code does, and refuses an agent that is not
  deployed, and a harness that is not on PATH;
- the harness gets the brief on standard input, starts in the folder, gets
  none of the backbone's run variables, and gets the marker;
- where the request names the person's checkout, the harness starts with the
  checkout's local settings copied into the folder: a file the folder holds
  stays, a link on the way refuses the run, and a run refused before its start
  carries nothing (ADR-066 point 10);
- in a reviewer's clone, it passes the harness, with `--settings`, a file of the
  seat's clone's allow, ask and deny rules and nothing else, written in the
  settings folder the request names, and refuses a settings folder in or around
  the run's folder, a link on the way to the seat's settings, and settings it
  cannot read as rules (ADR-102 point 3);
- at the limit it ends the harness and every process still descended from it,
  a shell command in a session of its own included, and asked to stop it ends
  them first;
- the harness it runs is the one it found, even through a relative PATH entry;
- it runs under the system `python3` of a stock macOS: Python 3.9 syntax, the
  standard library only.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import shutil
import signal
import stat
import subprocess
import sys
import time
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
RUNNER = REPO_ROOT / ".pkit" / "adapters" / "claude-code" / "run-agent.py"

# The runner imports its sign-in module by name from its own folder, which a script's
# run puts first on the import path, and a load by path does not.
if str(RUNNER.parent) not in sys.path:
    sys.path.insert(0, str(RUNNER.parent))


@pytest.fixture(scope="module")
def runner() -> ModuleType:
    spec = importlib.util.spec_from_file_location("claude_code_run_agent_under_test", RUNNER)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _request(in_folder: Path, **overrides: object) -> dict[str, object]:
    request: dict[str, object] = {
        "schema_version": 1,
        # A name no place of the methodology ships, so the harness loads it by name
        # (ADR-087 point 3): the reviewer the project wrote into `.claude/agents/`.
        "agent": "my-reviewer",
        "brief": "Review pull request 99.",
        "folder": str(in_folder),
        "limit_seconds": 30,
        "effort": None,
    }
    request.update(overrides)
    return request


def _script(path: Path, body: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def _deploy(folder: Path, name: str = "my-reviewer") -> None:
    agents = folder / ".claude" / "agents"
    agents.mkdir(parents=True, exist_ok=True)
    (agents / f"{name}.md").write_text("---\nname: x\n---\n", encoding="utf-8")


def _run(
    request: dict[str, object] | str, env: dict[str, str], cwd: Path | None = None
) -> dict[str, object]:
    text = request if isinstance(request, str) else json.dumps(request)
    done = subprocess.run(
        [sys.executable, str(RUNNER)],
        input=text.encode(),
        capture_output=True,
        env=env,
        cwd=cwd,
        timeout=60,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    answer = json.loads(done.stdout)
    assert isinstance(answer, dict)
    return answer


@pytest.fixture
def env(tmp_path: Path) -> dict[str, str]:
    """An environment whose PATH starts with a folder for a fake `claude`, and
    whose own agents folder is empty."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    home = tmp_path / "home"
    home.mkdir()
    outside_a_run = {key: value for key, value in os.environ.items() if key != "PKIT_AGENT_RUN"}
    return {
        **outside_a_run,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
        "CLAUDE_CONFIG_DIR": str(home),
    }


def _bin(env: dict[str, str]) -> Path:
    return Path(env["PATH"].split(os.pathsep)[0])


# --- the request ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("overrides", "says"),
    [
        ({"schema_version": 2}, "schema_version is 2"),
        ({"commit": "abc"}, "keys this runner does not run: commit"),
        ({"settings": {}}, "keys this runner does not run: settings"),
        ({"agent": "--dangerously-skip-permissions"}, "is not a name"),
        ({"agent": "a/b"}, "is not a name"),
        ({"brief": ""}, "the brief is empty"),
        ({"brief": 7}, "the brief is empty"),
        ({"folder": "relative"}, "is not a directory"),
        ({"local_settings_from": "relative"}, "the local settings come from"),
        ({"local_settings_from": 7}, "the local settings come from"),
        ({"limit_seconds": 0}, "the limit 0"),
        ({"limit_seconds": True}, "the limit True"),
        ({"limit_seconds": 7 * 24 * 60 * 60 + 1}, "the limit"),
        ({"effort": "auto"}, "the effort 'auto'"),
    ],
)
def test_a_request_it_does_not_run_is_refused(
    runner: ModuleType, tmp_path: Path, overrides: dict[str, object], says: str
) -> None:
    with pytest.raises(runner.Refused, match=says):
        runner.read_request(json.dumps(_request(tmp_path, **overrides)))


def test_a_request_that_is_no_json_object_is_refused(runner: ModuleType) -> None:
    with pytest.raises(runner.Refused, match="not a JSON document"):
        runner.read_request("{nope")
    with pytest.raises(runner.Refused, match="not a JSON object"):
        runner.read_request("[1]")


def test_a_confined_request_takes_no_local_settings(runner: ModuleType, tmp_path: Path) -> None:
    """A confined run loads none of the person's settings files (ADR-066 point
    3), so the key is refused before anything else of the request is read."""
    request = _request(tmp_path, confined={}, local_settings_from=str(tmp_path))
    del request["folder"]
    with pytest.raises(runner.Refused, match="does not run: local_settings_from"):
        runner.read_request(json.dumps(request))


# --- the person's local settings ------------------------------------------------------


_LOCAL = Path(".claude") / "settings.local.json"


def _local_settings(checkout: Path, text: str = '{"sandbox": {"enabled": true}}') -> Path:
    (checkout / _LOCAL).parent.mkdir(parents=True, exist_ok=True)
    (checkout / _LOCAL).write_text(text, encoding="utf-8")
    return checkout


def test_the_local_settings_are_carried_from_the_checkout(
    runner: ModuleType, tmp_path: Path
) -> None:
    """They are the person's, not the project's, so a run in another folder,
    such as a clone at a commit, takes them from the checkout (ADR-066 point
    10), and is the only reader of them."""
    checkout = _local_settings(tmp_path / "checkout")
    folder = tmp_path / "clone"
    folder.mkdir()
    runner.carry_local_settings(checkout, folder)
    copied = folder / _LOCAL
    assert copied.read_text(encoding="utf-8") == (checkout / _LOCAL).read_text(encoding="utf-8")
    assert stat.S_IMODE(copied.stat().st_mode) == 0o600
    assert stat.S_IMODE(copied.parent.stat().st_mode) == 0o700


def test_without_local_settings_nothing_is_carried(runner: ModuleType, tmp_path: Path) -> None:
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    folder = tmp_path / "clone"
    folder.mkdir()
    runner.carry_local_settings(checkout, folder)
    assert list(folder.iterdir()) == []


def test_local_settings_the_folder_holds_stay_the_folder_s(
    runner: ModuleType, tmp_path: Path
) -> None:
    """A file the folder holds at that path is, in a clone, the commit's, and
    so the project's."""
    checkout = _local_settings(tmp_path / "checkout", "the checkout's")
    folder = _local_settings(tmp_path / "clone", "the commit's")
    runner.carry_local_settings(checkout, folder)
    assert (folder / _LOCAL).read_text(encoding="utf-8") == "the commit's"
    # A run in the checkout itself carries nothing.
    runner.carry_local_settings(checkout, checkout)
    assert (checkout / _LOCAL).read_text(encoding="utf-8") == "the checkout's"


@pytest.mark.parametrize("linked", [".claude", ".claude/settings.local.json"])
def test_a_link_on_the_way_to_the_local_settings_refuses_the_run(
    runner: ModuleType, tmp_path: Path, linked: str
) -> None:
    """The copy writes nothing outside the folder."""
    checkout = _local_settings(tmp_path / "checkout")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    folder = tmp_path / "clone"
    (folder / linked).parent.mkdir(parents=True, exist_ok=True)
    (folder / linked).symlink_to(elsewhere / "target")
    with pytest.raises(runner.Refused, match=r"symbolic link on the way to `\.claude/settings"):
        runner.carry_local_settings(checkout, folder)
    assert list(elsewhere.iterdir()) == []


def test_the_harness_starts_with_the_local_settings_in_its_folder(
    tmp_path: Path, env: dict[str, str]
) -> None:
    checkout = _local_settings(tmp_path / "checkout", "the person's")
    folder = tmp_path / "clone"
    _deploy(folder)
    seen = tmp_path / "seen"
    _script(
        _bin(env) / "claude",
        "import pathlib, sys\nsys.stdin.read()\n"
        f"held = pathlib.Path({str(_LOCAL)!r})\n"
        f"open({str(seen)!r}, 'w').write(held.read_text() if held.is_file() else 'none')\n",
    )
    answer = _run(_request(folder, local_settings_from=str(checkout)), env)
    assert answer["ending"] == "finished", answer
    assert seen.read_text(encoding="utf-8") == "the person's"


def test_a_run_refused_before_its_start_carries_nothing(
    tmp_path: Path, env: dict[str, str]
) -> None:
    checkout = _local_settings(tmp_path / "checkout")
    folder = tmp_path / "clone"
    folder.mkdir()
    _script(_bin(env) / "claude", "print('should not run')\n")
    answer = _run(_request(folder, local_settings_from=str(checkout)), env)
    assert answer["ending"] == "refused" and "is not deployed" in str(answer["reason"])
    assert list(folder.iterdir()) == []


# --- the closed set of flags ------------------------------------------------------


def test_the_command_line_is_the_closed_set(runner: ModuleType) -> None:
    assert runner.command("claude", "code-reviewer", None) == [
        "claude",
        "-p",
        "--agent",
        "code-reviewer",
    ]
    assert runner.command("claude", "code-reviewer", "low") == [
        "claude",
        "-p",
        "--agent",
        "code-reviewer",
        "--effort",
        "low",
    ]
    assert runner.command("claude", "run-1", None, {"prompt": "p"}) == [
        "claude",
        "-p",
        "--agents",
        '{"run-1": {"prompt": "p"}}',
        "--agent",
        "run-1",
    ]
    assert set(runner.FLAGS) == {"-p", "--agents", "--agent", "--effort"}
    # A run in a reviewer's clone adds one flag, and only there.
    assert runner.command("claude", "code-reviewer", None, settings=Path("/r/settings.json")) == [
        "claude",
        "-p",
        "--agent",
        "code-reviewer",
        "--settings",
        "/r/settings.json",
    ]
    assert set(runner.REVIEWER_FLAGS) == set(runner.FLAGS) | {"--settings"}


@pytest.mark.parametrize(
    "flag",
    [
        "--dangerously-skip-permissions",
        "--allow-dangerously-skip-permissions",
        "--permission-mode",
        "--permission-prompt-tool",
        "--allowedTools",
        "--allowed-tools",
        "--add-dir",
        "--settings",
        "--mcp-config",
    ],
)
def test_no_flag_outside_the_set_is_ever_passed(runner: ModuleType, flag: str) -> None:
    with pytest.raises(runner.Refused, match="not in the closed set"):
        runner.check_flags(["claude", "-p", flag, "bypassPermissions"], runner.FLAGS)


# --- a reviewer's clone ---------------------------------------------------------------


_SEAT_SETTINGS = {
    "permissions": {
        "allow": ["Bash(git log:*)"],
        "ask": ["Bash(gh pr merge:*)"],
        "deny": ["Read(./.env)"],
        "defaultMode": "bypassPermissions",
        "additionalDirectories": ["/"],
    },
    "hooks": {"PreToolUse": [{"matcher": "*", "hooks": []}]},
    "sandbox": {"enabled": False},
    "enabledMcpjsonServers": ["a-server"],
}


def _seat(tmp_path: Path, settings: object = _SEAT_SETTINGS) -> tuple[Path, Path, Path]:
    """A seat's clone with `settings` as its project settings, a reviewer's clone,
    and the settings folder beside it."""
    seat = tmp_path / "seat"
    (seat / ".claude").mkdir(parents=True)
    if settings is not None:
        text = settings if isinstance(settings, str) else json.dumps(settings)
        (seat / ".claude" / "settings.json").write_text(text, encoding="utf-8")
    run_folder = tmp_path / "run"
    clone = run_folder / "clone"
    _deploy(clone)
    rules = run_folder / "rules"
    rules.mkdir(mode=0o700)
    return seat, clone, rules


def _in_clone(seat: Path, clone: Path, rules: Path, **overrides: object) -> dict[str, object]:
    return _request(
        clone,
        local_settings_from=str(seat),
        seat_permissions={"seat_clone": str(seat), "settings_folder": str(rules)},
        **overrides,
    )


def test_a_reviewer_gets_the_seats_rules_and_nothing_else(
    tmp_path: Path, env: dict[str, str]
) -> None:
    seat, clone, rules = _seat(tmp_path)
    record = tmp_path / "record.json"
    _script(
        _bin(env) / "claude",
        "import json, sys\nsys.stdin.read()\n"
        "settings = sys.argv[sys.argv.index('--settings') + 1]\n"
        f"open({str(record)!r}, 'w').write(json.dumps({{'argv': sys.argv[1:], "
        "'settings': json.load(open(settings))}))\n",
    )
    answer = _run(_in_clone(seat, clone, rules), env)
    assert answer["ending"] == "finished", answer
    seen = json.loads(record.read_text(encoding="utf-8"))
    written = rules / "settings.json"
    assert seen["argv"] == ["-p", "--agent", "my-reviewer", "--settings", str(written)]
    assert seen["settings"] == {
        "permissions": {
            "allow": ["Bash(git log:*)"],
            "ask": ["Bash(gh pr merge:*)"],
            "deny": ["Read(./.env)"],
        }
    }
    # No snapshot binds the seat's clone yet (ADR-095), so no hook of the runner's.
    assert "hooks" not in seen["settings"]
    assert stat.S_IMODE(written.stat().st_mode) == 0o600


@pytest.mark.parametrize(
    ("settings", "rules_seen"),
    [
        pytest.param(None, {"allow": [], "ask": [], "deny": []}, id="no-settings-file"),
        pytest.param({}, {"allow": [], "ask": [], "deny": []}, id="no-permissions"),
        pytest.param(
            {"permissions": {"deny": ["Edit"]}},
            {"allow": [], "ask": [], "deny": ["Edit"]},
            id="only-denies",
        ),
    ],
)
def test_the_seats_rules_it_lacks_are_none(
    runner: ModuleType, tmp_path: Path, settings: object, rules_seen: dict[str, list[str]]
) -> None:
    seat, _clone, _rules = _seat(tmp_path, settings)
    assert runner.seat_settings(seat) == {"permissions": rules_seen}


@pytest.mark.parametrize(
    ("settings", "says"),
    [
        pytest.param("{nope", "not a JSON document", id="no-json"),
        pytest.param("[1]", "no object of permissions", id="no-object"),
        pytest.param({"permissions": []}, "no object of permissions", id="permissions-a-list"),
        pytest.param({"permissions": {"allow": "Bash"}}, "allow rules", id="rules-a-string"),
        pytest.param({"permissions": {"deny": [7]}}, "deny rules", id="a-rule-no-string"),
    ],
)
def test_seat_settings_it_cannot_read_as_rules_refuse_the_run(
    runner: ModuleType, tmp_path: Path, settings: object, says: str
) -> None:
    seat, _clone, _rules = _seat(tmp_path, settings)
    with pytest.raises(runner.Refused, match=says):
        runner.seat_settings(seat)


@pytest.mark.parametrize(
    ("linked", "says"),
    [
        pytest.param(".claude", "a symbolic link on the way", id="its-folder"),
        pytest.param(".claude/settings.json", "cannot be read", id="the-file"),
    ],
)
def test_a_link_on_the_way_to_the_seats_settings_refuses_the_run(
    runner: ModuleType, tmp_path: Path, linked: str, says: str
) -> None:
    seat, _clone, _rules = _seat(tmp_path, None)
    elsewhere = tmp_path / "elsewhere"
    (elsewhere / ".claude").mkdir(parents=True)
    (elsewhere / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
    target = seat / linked
    if target.exists():
        target.rmdir()
    target.symlink_to(elsewhere / linked)
    with pytest.raises(runner.Refused, match=says):
        runner.seat_settings(seat)


def test_a_seats_settings_that_are_no_regular_file_refuse_the_run(
    runner: ModuleType, tmp_path: Path
) -> None:
    seat, _clone, _rules = _seat(tmp_path, None)
    os.mkfifo(seat / ".claude" / "settings.json")
    with pytest.raises(runner.Refused, match="not a regular file"):
        runner.seat_settings(seat)


def test_seat_permissions_it_does_not_run_are_refused(runner: ModuleType, tmp_path: Path) -> None:
    seat, clone, rules = _seat(tmp_path)
    cases: list[tuple[object, str]] = [
        ("a string", "not an object of seat_clone and settings_folder"),
        ({"seat_clone": str(seat)}, "not an object of seat_clone and settings_folder"),
        ({"seat_clone": "seat", "settings_folder": str(rules)}, "seat_clone 'seat'"),
        ({"seat_clone": str(seat), "settings_folder": str(clone)}, "lies in or around"),
        (
            {"seat_clone": str(seat), "settings_folder": str(clone / ".claude")},
            "lies in or around",
        ),
        ({"seat_clone": str(seat), "settings_folder": str(clone.parent)}, "lies in or around"),
    ]
    link = tmp_path / "linked-rules"
    link.symlink_to(rules)
    cases.append(({"seat_clone": str(seat), "settings_folder": str(link)}, "is a link"))
    for permissions, says in cases:
        request = _request(clone, seat_permissions=permissions)
        with pytest.raises(runner.Refused, match=says):
            runner.read_request(json.dumps(request))


def test_a_confined_request_takes_no_seat_permissions(runner: ModuleType, tmp_path: Path) -> None:
    request = _request(tmp_path, confined={}, seat_permissions={})
    del request["folder"]
    with pytest.raises(runner.Refused, match="does not run: seat_permissions"):
        runner.read_request(json.dumps(request))


def test_a_reviewer_refused_before_its_start_writes_no_settings(
    tmp_path: Path, env: dict[str, str]
) -> None:
    seat, clone, rules = _seat(tmp_path)
    _script(_bin(env) / "claude", "print('should not run')\n")
    answer = _run(_in_clone(seat, clone, rules, agent="not-deployed"), env)
    assert answer["ending"] == "refused" and "is not deployed" in str(answer["reason"])
    assert list(rules.iterdir()) == []


def test_a_flags_value_never_reads_as_a_flag(runner: ModuleType) -> None:
    with pytest.raises(runner.Refused, match="with no value"):
        runner.check_flags(
            ["claude", "-p", "--agent", "--dangerously-skip-permissions"], runner.FLAGS
        )
    with pytest.raises(runner.Refused, match="with no value"):
        runner.check_flags(["claude", "-p", "--agent"], runner.FLAGS)


# --- the agent, and the environment ----------------------------------------------------


def test_the_agent_is_found_where_claude_code_finds_it(runner: ModuleType, tmp_path: Path) -> None:
    project = tmp_path / "project"
    folder = project / "a" / "b"
    folder.mkdir(parents=True)
    home = tmp_path / "home"
    env = {"CLAUDE_CONFIG_DIR": str(home)}
    assert runner.agent_file("code-reviewer", folder, env) is None
    _deploy(tmp_path / "elsewhere", "code-reviewer")  # not above the folder: not found
    assert runner.agent_file("code-reviewer", folder, env) is None
    (home / "agents").mkdir(parents=True)
    (home / "agents" / "mine.md").write_text("x", encoding="utf-8")
    assert runner.agent_file("mine", folder, env) == home / "agents" / "mine.md"
    _deploy(project, "code-reviewer")
    assert runner.agent_file("code-reviewer", folder, env) == (
        project / ".claude" / "agents" / "code-reviewer.md"
    )


def test_the_harness_gets_none_of_the_backbones_run_variables_and_the_marker(
    runner: ModuleType,
) -> None:
    env = {
        "PATH": "/bin",
        "HOME": "/home/x",
        "PKIT_COMMAND_DEADLINE": "1.0",
        "PKIT_COMMAND_STRAYS": "/tmp/x",
        "PKIT_RUN_CACHE": "/tmp/y",
    }
    assert runner.harness_environment(env) == {
        "PATH": "/bin",
        "HOME": "/home/x",
        "PKIT_AGENT_RUN": "1",
    }


# --- the marker of a run --------------------------------------------------------------


@pytest.mark.parametrize("value", ["1", "", "anything"])
def test_inside_a_run_the_runner_refuses_and_starts_nothing(
    tmp_path: Path, env: dict[str, str], value: str
) -> None:
    """The marker set at all, even empty, means this runner was started inside
    an agent run, and a run starts no other agent (ADR-066 point 8)."""
    _deploy(tmp_path)
    started = tmp_path / "started"
    _script(_bin(env) / "claude", f"open({str(started)!r}, 'w').write('x')\n")
    answer = _run(_request(tmp_path), {**env, "PKIT_AGENT_RUN": value})
    assert answer["ending"] == "refused"
    assert "PKIT_AGENT_RUN is set" in str(answer["reason"])
    assert "refused_calls" not in answer
    assert not started.exists()


# --- runs -----------------------------------------------------------------------------


def test_no_harness_on_path_is_refused(tmp_path: Path) -> None:
    _deploy(tmp_path)
    empty = tmp_path / "empty-bin"
    empty.mkdir()
    answer = _run(_request(tmp_path), {"PATH": str(empty), "HOME": str(tmp_path)})
    assert answer["ending"] == "refused"
    assert "`claude` command line is not on PATH" in str(answer["reason"])


def test_an_agent_not_deployed_is_refused(tmp_path: Path, env: dict[str, str]) -> None:
    _script(_bin(env) / "claude", "print('should not run')\n")
    answer = _run(_request(tmp_path), env)
    assert answer["ending"] == "refused"
    assert "is not deployed" in str(answer["reason"])


def test_a_run_finishes_with_the_harness_exit(tmp_path: Path, env: dict[str, str]) -> None:
    _deploy(tmp_path)
    record = tmp_path / "record.json"
    _script(
        _bin(env) / "claude",
        "import json, os, sys\n"
        f"open({str(record)!r}, 'w').write(json.dumps({{'argv': sys.argv[1:], "
        "'brief': sys.stdin.read(), 'cwd': os.getcwd(), "
        "'deadline': os.environ.get('PKIT_COMMAND_DEADLINE'), "
        "'marker': os.environ.get('PKIT_AGENT_RUN')}))\n"
        "print('the review')\nprint('a warning', file=sys.stderr)\nsys.exit(5)\n",
    )
    env = {**env, "PKIT_COMMAND_DEADLINE": "9999999999.0"}
    answer = _run(_request(tmp_path, effort="max", brief="Review --dangerously-skip-it"), env)
    assert answer == {
        "schema_version": 1,
        "ending": "finished",
        "exit_code": 5,
        "output": "the review\n",
        "diagnostics": "a warning\n",
        "reason": "",
    }
    seen = json.loads(record.read_text(encoding="utf-8"))
    assert seen["argv"] == ["-p", "--agent", "my-reviewer", "--effort", "max"]
    assert seen["brief"] == "Review --dangerously-skip-it"
    assert Path(seen["cwd"]).resolve() == tmp_path.resolve()
    assert seen["deadline"] is None
    assert seen["marker"] == "1"


# A harness that starts what Claude Code starts: a child in its own process
# group, and a shell command in a session of its own, which starts a
# grandchild in a further session. It writes the pids of all four once they
# run, then outlives any limit a test sets.
_SPAWNING_HARNESS = """
import os, subprocess, sys, time
sleeper = [sys.executable, "-c", "import time; time.sleep(120)"]
in_group = subprocess.Popen(sleeper)
grandchild_pids = sys.argv[0] + ".grandchild"
shell = subprocess.Popen(
    [sys.executable, "-c",
     "import subprocess, sys, time\\n"
     "g = subprocess.Popen(sys.argv[1:-1], start_new_session=True)\\n"
     "open(sys.argv[-1], 'w').write(str(g.pid))\\n"
     "time.sleep(120)\\n",
     *sleeper, grandchild_pids],
    start_new_session=True,
)
while not (os.path.exists(grandchild_pids) and open(grandchild_pids).read()):
    time.sleep(0.05)
pids = [os.getpid(), in_group.pid, shell.pid, int(open(grandchild_pids).read())]
open(os.environ["HARNESS_PIDS"], "w").write(" ".join(str(pid) for pid in pids))
time.sleep(120)
"""


def _spawning_harness(tmp_path: Path, env: dict[str, str]) -> tuple[Path, dict[str, str]]:
    _deploy(tmp_path)
    pids = tmp_path / "pids"
    _script(_bin(env) / "claude", _SPAWNING_HARNESS)
    return pids, {**env, "HARNESS_PIDS": str(pids)}


def _wait_for(pids: Path) -> list[int]:
    for _ in range(600):
        if pids.is_file() and pids.read_text(encoding="utf-8"):
            return [int(pid) for pid in pids.read_text(encoding="utf-8").split()]
        time.sleep(0.05)
    pytest.fail("the harness never started what it starts")


# Serial: the harness must start its children and grandchild inside the run's
# limit, which a machine busy with other test workers misses.
@pytest.mark.serial
def test_at_the_limit_the_harness_and_every_descendant_are_ended(
    tmp_path: Path, env: dict[str, str]
) -> None:
    """Claude Code starts each shell command in a session of its own, which a
    kill of the harness's group alone would leave running."""
    pids, env = _spawning_harness(tmp_path, env)
    started = time.monotonic()
    answer = _run(_request(tmp_path, limit_seconds=5), env)
    assert time.monotonic() - started < 30
    assert answer["ending"] == "timed-out"
    assert answer["exit_code"] is None
    assert "within 5 s" in str(answer["reason"])
    assert "every process still descended from it" in str(answer["reason"])
    for pid in _wait_for(pids):
        _assert_gone(pid)


def test_asked_to_stop_it_ends_the_harness_and_every_descendant_first(
    tmp_path: Path, env: dict[str, str]
) -> None:
    pids, env = _spawning_harness(tmp_path, env)
    process = subprocess.Popen(
        [sys.executable, str(RUNNER)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )
    assert process.stdin is not None
    process.stdin.write(json.dumps(_request(tmp_path, limit_seconds=60)).encode())
    process.stdin.close()
    try:
        started = _wait_for(pids)
    except BaseException:
        process.kill()
        raise
    process.send_signal(signal.SIGTERM)
    assert process.wait(timeout=20) == 128 + signal.SIGTERM
    assert process.stdout is not None
    assert process.stdout.read() == b""  # no answer
    for pid in started:
        _assert_gone(pid)


def test_the_walk_finds_every_descendant_and_nothing_else(runner: ModuleType) -> None:
    table = {
        10: (1, 10),  # the harness
        11: (10, 10),  # a child in its group
        12: (10, 12),  # a shell command in a session of its own
        13: (12, 13),  # its child, in a further session
        20: (1, 20),  # unrelated
        21: (20, 20),
    }
    assert runner.descendants(10, table) == {11, 12, 13}
    assert runner.descendants(99, table) == set()


def test_the_process_table_lists_this_process(runner: ModuleType) -> None:
    table = runner.process_table()
    assert table[os.getpid()] == (os.getppid(), os.getpgrp())


def test_a_relative_path_entry_runs_the_harness_it_found(
    tmp_path: Path, env: dict[str, str]
) -> None:
    """A relative PATH entry is found from the runner's folder. The harness
    run is that one, never a `claude` the run's folder holds."""
    runner_folder = tmp_path / "runner"
    run_folder = tmp_path / "run"
    _deploy(run_folder)
    _script(runner_folder / "bin" / "claude", "print('the one found')\n")
    _script(run_folder / "bin" / "claude", "print('the run folder\\'s')\n")
    env = {**env, "PATH": f"bin{os.pathsep}{os.environ.get('PATH', '')}"}
    answer = _run(_request(run_folder), env, cwd=runner_folder)
    assert (answer["ending"], answer["output"]) == ("finished", "the one found\n")


def _assert_gone(pid: int) -> None:
    for _ in range(100):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        time.sleep(0.05)
    os.kill(pid, signal.SIGKILL)
    pytest.fail(f"process {pid} outlived the run")


# --- the interpreter it runs under -------------------------------------------------------


def _imported(path: Path) -> set[str]:
    """The top-level modules the file at *path* imports, once it parses as Python 3.9."""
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


#: The runner's modules in its own folder, each with those of them it imports.
MODULES: dict[str, set[str]] = {
    "_sign_in": {"_sign_in_links"},
    "_sign_in_links": set(),
    "_carried_rules": set(),
    "_run_stream": set(),
    "_run_answer": set(),
    "_harness_release": {"_run_answer"},
    "_harness_start": {"_carried_rules", "_sign_in", "_run_answer", "_run_stream"},
    "_held_settings": {"_sign_in", "_run_answer", "_run_stream"},
    "_looking_run": {
        "_sign_in",
        "_run_answer",
        "_run_stream",
        "_harness_release",
        "_harness_start",
        "_held_settings",
    },
    "_temp_link": set(),
    "_shared_folders": {"_sign_in"},
}


def test_it_parses_as_python_3_9_and_imports_only_the_standard_library() -> None:
    """The runner imports the standard library and its own modules beside it, and each of
    those the library and the modules `MODULES` gives it (ADR-120, ADR-123, ADR-126)."""
    library = set(sys.stdlib_module_names)
    assert _imported(RUNNER) <= {*library, *MODULES} - {"_sign_in_links"}
    for module, beside in MODULES.items():
        assert _imported(RUNNER.parent / f"{module}.py") <= library | beside
    assert RUNNER.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n")
    assert os.access(RUNNER, os.X_OK)


@pytest.mark.skipif(not Path("/usr/bin/python3").is_file(), reason="no system python3")
def test_it_runs_under_the_system_python3(tmp_path: Path) -> None:
    """Where the system has its own `python3`, as a stock macOS has 3.9, the
    runner answers under it."""
    empty = tmp_path / "empty-bin"
    empty.mkdir()
    done = subprocess.run(
        ["/usr/bin/python3", str(RUNNER)],
        input=json.dumps(_request(tmp_path)).encode(),
        capture_output=True,
        env={"PATH": str(empty), "HOME": str(tmp_path)},
        timeout=60,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout)["ending"] == "refused"


def test_a_run_leaves_no_bytecode_beside_the_runner(tmp_path: Path) -> None:
    """The runner imports its own modules and writes no bytecode of them beside
    itself, which a confined run's clone check would read as a breach (ADR-066
    point 7). It runs under this interpreter, since a system's own may keep its
    bytecode elsewhere, as macOS's does."""
    adapter = tmp_path / "adapter"
    adapter.mkdir()
    files = (RUNNER.name, *(f"{module}.py" for module in MODULES))
    for name in files:
        shutil.copy2(RUNNER.parent / name, adapter / name)
    done = subprocess.run(
        [sys.executable, str(adapter / RUNNER.name)],
        input=json.dumps(_request(tmp_path)).encode(),
        capture_output=True,
        env={"PATH": str(tmp_path), "HOME": str(tmp_path)},
        timeout=60,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert sorted(path.name for path in adapter.iterdir()) == sorted(files)
