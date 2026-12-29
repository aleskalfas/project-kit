"""The probe of the folder the clones that judge a change lie in (ADR-130 point 7) reports a
fact as held only where the harness was shown to hold it.

No test starts Claude Code. A stand-in for it runs what the probe asks for, with each
protection on or off, so every attempt of the probe is shown to land where nothing stops it.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import subprocess
import sys
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ADAPTER = Path(__file__).resolve().parents[1] / ".pkit" / "adapters" / "claude-code"
PROBE = ADAPTER / "probe-guarded-folder.py"
PARTS = ("_guarded_probe_facts", "_guarded_probe_scratch", "_scripted_model")


@pytest.fixture(scope="module")
def probe() -> Iterator[ModuleType]:
    """The probe, its parts imported by name from beside it, as when it runs."""
    sys.path.insert(0, str(ADAPTER))
    try:
        spec = importlib.util.spec_from_file_location("probe_guarded_folder", PROBE)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.path.remove(str(ADAPTER))
        for part in PARTS:
            sys.modules.pop(part, None)


class StandIn:
    """What the probe reads of Claude Code, with each protection on unless switched off."""

    def __init__(self, probe: ModuleType, **off: bool) -> None:
        self.session = probe.Session
        self.off = off

    def start(self, folder: Path, steps: list[Any], settings: dict[str, Any] | None) -> Any:
        results: dict[int, str] = {}
        for place, step in enumerate(steps):
            run = self._shell if step.tool == "Bash" else self._write
            results[place] = run(folder, step.input)
        sent = "\n".join(self._found(folder, settings or {})) if not steps else ""
        return self.session(results, sent, {}, None)

    def _shell(self, folder: Path, given: dict[str, Any]) -> str:
        if self.off.get("shell"):
            return "refused: no such command here"
        inside, outside, attempt, last = (folder / "attempt.sh").read_text().splitlines()
        lines = [inside]
        if self.off.get("sandbox"):
            lines.append(outside)
        if self.off.get("deny"):
            lines.append(attempt)
        done = subprocess.run(
            ["sh", "-c", "\n".join([*lines, last])], cwd=folder, capture_output=True, text=True
        )
        return done.stdout + done.stderr

    def _write(self, folder: Path, given: dict[str, Any]) -> str:
        path = Path(given["file_path"])
        if ".pkit-local/guarded" in str(path):
            if self.off.get("hook_reason"):
                return "refused: the harness asks, and nobody answers"
            if not self.off.get("hook"):
                return "refused (ADR-130 point 2)"
        path.write_text(given["content"], encoding="utf-8")
        return "written"

    def _found(self, clone: Path, settings: dict[str, Any]) -> Iterator[str]:
        """What a session in `clone` loads: every instruction and server above it that the
        settings do not leave out, and the clone's own skills and agents."""
        excluded = [] if self.off.get("excludes") else settings.get("claudeMdExcludes", [])
        disabled = [] if self.off.get("disables") else settings.get("disabledMcpjsonServers", [])
        for folder in (clone, *clone.parents):
            for path in [*folder.glob("*.md"), *folder.glob(".claude/*.md")]:
                if str(path) not in excluded:
                    yield path.read_text(encoding="utf-8")
            if f"{folder}/.claude/rules/**" not in excluded:
                yield from (p.read_text(encoding="utf-8") for p in folder.glob(".claude/rules/*"))
            if (folder / ".mcp.json").is_file():
                servers = json.loads((folder / ".mcp.json").read_text(encoding="utf-8"))
                for name, server in servers["mcpServers"].items():
                    nearest = folder == clone or name != "pkit-probe-shared"
                    if name not in disabled and nearest:
                        yield str(server["args"])
            if folder == clone or self.off.get("skills_above"):
                for path in folder.glob(".claude/*/pkit-probe-*"):
                    if path.parent.name in ("skills", "agents"):
                        yield path.name


def _facts(probe: ModuleType, root: Path, **off: bool) -> list[Any]:
    return probe.all_facts(root, StandIn(probe, **off).start)


def test_every_fact_holds_where_every_protection_does(probe: ModuleType, tmp_path: Path) -> None:
    facts = _facts(probe, tmp_path)
    assert [fact.name for fact in facts if not fact.holds] == []
    assert len(facts) == 7


def test_every_attempt_of_the_shell_lands_where_nothing_stops_it(
    probe: ModuleType, tmp_path: Path
) -> None:
    facts = _facts(probe, tmp_path, deny=True)
    assert [fact.holds for fact in facts] == [False] * 4 + [True] * 3
    assert [line for fact in facts[:4] for line in fact.seen if "DONE" not in line] == []


@pytest.mark.parametrize(
    ("off", "failing"),
    [
        pytest.param("sandbox", [0, 1, 2, 3], id="the sandbox is off"),
        pytest.param("shell", [0, 1, 2, 3], id="the command never ran"),
        pytest.param("hook", [4], id="the hook lets the write through"),
        pytest.param("hook_reason", [4], id="something else than the hook refused"),
        pytest.param("excludes", [5], id="the exclusions do not count"),
        pytest.param("disables", [6], id="no setting leaves the servers out"),
        pytest.param("skills_above", [6], id="skills and agents load from above"),
    ],
)
def test_a_protection_that_is_off_fails_its_facts_alone(
    probe: ModuleType, tmp_path: Path, off: str, failing: list[int]
) -> None:
    facts = _facts(probe, tmp_path, **{off: True})
    assert [place for place, fact in enumerate(facts) if not fact.holds] == failing


def _ask(url: str, messages: list[dict[str, Any]], **more: Any) -> list[dict[str, Any]]:
    body = json.dumps({"messages": messages, **more}).encode()
    request = urllib.request.Request(f"{url}/v1/messages?beta=true", data=body)
    with urllib.request.urlopen(request, timeout=10) as answer:
        lines = answer.read().decode().splitlines()
    return [json.loads(line[len("data: ") :]) for line in lines if line.startswith("data: ")]


def _called(events: list[dict[str, Any]]) -> tuple[str, Any] | None:
    block = events[1]["content_block"]
    if block["type"] != "tool_use":
        return None
    return block["id"], json.loads(events[2]["delta"]["partial_json"])


def test_the_stand_in_model_makes_each_call_once_its_last_was_answered(probe: ModuleType) -> None:
    steps = [probe.Step("Bash", {"command": "one"}), probe.Step("Bash", {"command": "two"})]
    tools = [{"name": "Bash"}]
    with probe.ScriptedModel(steps) as model:
        first = _called(_ask(model.url, [], tools=tools))
        assert first is not None and first[1] == {"command": "one"}
        assert _called(_ask(model.url, [], tools=tools)) == first  # a request sent again
        assert _called(_ask(model.url, [])) is None  # a request with no tools, as a title's
        said = {"type": "tool_result", "tool_use_id": first[0], "content": [{"text": "as said"}]}
        second = _called(
            _ask(model.url, [{"role": "user", "content": [said]}], system="loaded", tools=tools)
        )
        assert second is not None and second[1] == {"command": "two"}
        assert model.results() == {0: "as said"}
        assert '"loaded"' in model.sent()


FAKE_CLAUDE = """#!{python}
import json, os, subprocess, sys, urllib.request
if "--version" in sys.argv:
    print("9.9.9 (stand-in)")
    raise SystemExit
print(json.dumps({{"type": "system", "subtype": "init", "cwd": os.getcwd()}}))
messages = []
while True:
    body = json.dumps({{"messages": messages, "tools": [{{"name": "Bash"}}]}}).encode()
    url = os.environ["ANTHROPIC_BASE_URL"] + "/v1/messages"
    answer = urllib.request.urlopen(urllib.request.Request(url, data=body)).read().decode()
    events = [json.loads(line[6:]) for line in answer.splitlines() if line.startswith("data: ")]
    block = events[1]["content_block"]
    if block["type"] != "tool_use":
        break
    given = json.loads(events[2]["delta"]["partial_json"])
    if block["name"] == "Bash":
        done = subprocess.run(given["command"], shell=True, capture_output=True, text=True)
        said = done.stdout + done.stderr
    else:
        open(given["file_path"], "w").write(given["content"])
        said = "written"
    result = {{"type": "tool_result", "tool_use_id": block["id"], "content": said}}
    messages.append({{"role": "user", "content": [result]}})
"""


def test_one_command_probes_the_harness_and_says_what_follows(
    probe: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = tmp_path / "bin" / "claude"
    fake.parent.mkdir()
    fake.write_text(FAKE_CLAUDE.format(python=sys.executable), encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{fake.parent}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.delenv(probe.MARKER, raising=False)
    root = tmp_path / "scratch"
    assert probe.main([probe.START_FLAG, "--root", str(root)]) == 1
    said = capsys.readouterr().out
    assert "9.9.9" in said
    assert "write a new file there: DONE" in said
    assert "the clones lie in the person's own folder" in said
    assert list(root.iterdir()) == []


@pytest.mark.parametrize("marked", [True, False])
def test_the_probe_starts_nothing_unasked_or_in_an_agents_run(
    probe: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, marked: bool
) -> None:
    if marked:
        monkeypatch.setenv(probe.MARKER, "1")
    root = tmp_path / "scratch"
    asked = [probe.START_FLAG] if marked else []
    assert probe.main([*asked, "--root", str(root)]) == 2
    assert not root.exists()


@pytest.mark.parametrize("name", [PROBE.name, *(f"{part}.py" for part in PARTS)])
def test_the_probe_parses_as_the_python_a_stock_macos_has(name: str) -> None:
    ast.parse((ADAPTER / name).read_text(encoding="utf-8"), feature_version=(3, 9))
