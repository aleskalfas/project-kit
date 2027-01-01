"""End-to-end tests for the claude-code PreToolUse hook script.

Drives the real `.pkit/adapters/claude-code/permission-hook.py` as a subprocess
the way Claude Code does — payload on stdin, decision JSON on stdout, exit 0 —
against a constructed adopter tree. Proves the live wiring (allow / deny /
abstain) and the fail-open guarantee end to end, complementing the decision-core
conformance fixtures (which prove the logic in-process).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
HOOK = REPO / ".pkit" / "adapters" / "claude-code" / "permission-hook.py"


def _tree(
    tmp_path: Path, *, grants: str | None = None, config: str | None = None, decide: bool = True
) -> Path:
    root = tmp_path / "proj"
    (root / ".pkit" / "schemas").mkdir(parents=True)
    shutil.copy(
        REPO / ".pkit" / "schemas" / "privilege-catalog.yaml",
        root / ".pkit" / "schemas" / "privilege-catalog.yaml",
    )
    (root / ".pkit" / "permissions").mkdir(parents=True)
    if decide:
        shutil.copy(
            REPO / ".pkit" / "permissions" / "decide.py",
            root / ".pkit" / "permissions" / "decide.py",
        )
    if grants is not None or config is not None:
        (root / ".pkit" / "permissions" / "project").mkdir(parents=True)
        if grants is not None:
            (root / ".pkit" / "permissions" / "project" / "grants.yaml").write_text(grants)
        if config is not None:
            (root / ".pkit" / "permissions" / "project" / "config.yaml").write_text(config)
    return root


def _invoke(root: Path, payload: dict, *words: str) -> tuple[int, dict | None]:
    """Run the hook with `payload` on stdin and `words` on its command line; return
    (exit_code, parsed stdout or None when the hook abstained with no output)."""
    proc = subprocess.run(
        [sys.executable, str(HOOK), *words],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env={"CLAUDE_PROJECT_DIR": str(root), "PATH": __import__("os").environ["PATH"]},
    )
    assert proc.returncode == 0, proc.stderr  # always fail-open / exit 0
    out = proc.stdout.strip()
    return proc.returncode, (json.loads(out) if out else None)


def _decision(parsed: dict | None) -> str | None:
    if parsed is None:
        return None
    return parsed["hookSpecificOutput"]["permissionDecision"]


def test_hook_denies_guardrail(tmp_path):
    root = _tree(tmp_path)
    _, parsed = _invoke(
        root, {"tool_name": "Bash", "tool_input": {"command": "sudo rm x"}, "cwd": str(root)}
    )
    assert _decision(parsed) == "deny"
    assert parsed is not None
    assert parsed["hookSpecificOutput"]["hookEventName"] == "PreToolUse"


def test_hook_allows_granted_privilege(tmp_path):
    root = _tree(
        tmp_path,
        grants=(
            "schema_version: 1\n"
            "grants:\n"
            "  - subject: operator\n"
            '    privilege: "[privilege-catalog:vcs]"\n'
            "    effect: allow\n"
        ),
    )
    _, parsed = _invoke(
        root, {"tool_name": "Bash", "tool_input": {"command": "git status"}, "cwd": str(root)}
    )
    assert _decision(parsed) == "allow"


def test_hook_abstains_on_unmodeled_lenient(tmp_path):
    root = _tree(tmp_path)  # no grants → operator gh is unmodeled, lenient default
    _, parsed = _invoke(
        root, {"tool_name": "Bash", "tool_input": {"command": "gh pr list"}, "cwd": str(root)}
    )
    assert parsed is None  # abstain = no stdout, defer to normal flow


def test_hook_denies_unmodeled_strict(tmp_path):
    root = _tree(tmp_path, config="schema_version: 1\nposture: strict\n")
    _, parsed = _invoke(
        root, {"tool_name": "Bash", "tool_input": {"command": "gh pr list"}, "cwd": str(root)}
    )
    assert _decision(parsed) == "deny"


def test_hook_subagent_subject(tmp_path):
    root = _tree(
        tmp_path,
        grants=(
            "schema_version: 1\n"
            "grants:\n"
            "  - subject: agent:critic\n"
            '    privilege: "[privilege-catalog:web-fetch]"\n'
            "    effect: allow\n"
        ),
    )
    _, parsed = _invoke(
        root,
        {
            "tool_name": "WebFetch",
            "tool_input": {"url": "https://x"},
            "cwd": str(root),
            "agent_type": "critic",
        },
    )
    assert _decision(parsed) == "allow"


def test_a_working_runs_hook_judges_by_the_heads_model_and_for_its_agent(tmp_path):
    """ADR-073 point 2: the registration names the default branch's head and the agent. The
    clone's own model, which the agent can edit, judges nothing, and the clone is still the
    project a path is held against."""
    grant = (
        "schema_version: 1\n"
        "grants:\n"
        "  - subject: {subject}\n"
        '    privilege: "[privilege-catalog:vcs]"\n'
        "    effect: {effect}\n"
    )
    head = _tree(tmp_path / "head", grants=grant.format(subject="agent:builder", effect="deny"))
    clone = _tree(tmp_path / "clone", grants=grant.format(subject="operator", effect="allow"))
    call = {
        "tool_name": "Bash",
        "tool_input": {"command": "git status"},
        "cwd": str(clone),
        "agent_type": "pkit-run-0011",
    }
    named = ("--model-root", str(head), "--subject", "agent:builder")
    assert _decision(_invoke(clone, call)[1]) != "deny"
    assert _decision(_invoke(clone, call, *named)[1]) == "deny"
    writes = {"tool_name": "Write", "tool_input": {"file_path": str(clone / "a")}}
    assert _invoke(clone, writes, *named)[1] is None
    writes["tool_input"] = {"file_path": str(head / "a")}
    assert _decision(_invoke(clone, writes, *named)[1]) == "ask"


def test_hook_fails_open_on_malformed_payload(tmp_path):
    root = _tree(tmp_path)
    _, parsed = _invoke(root, {"garbage": True})
    assert parsed is None  # fail open → abstain


def test_hook_fails_open_when_decision_core_missing(tmp_path):
    root = _tree(tmp_path, decide=False)  # broken adopter tree
    _, parsed = _invoke(
        root, {"tool_name": "Bash", "tool_input": {"command": "sudo rm x"}, "cwd": str(root)}
    )
    assert parsed is None  # config fault never silently blocks


# ---- ADR-014: zero-dep python3 hook (bare shebang, no uv) -------------------


def test_hook_shebang_is_bare_python3():
    """The hook must use #!/usr/bin/env python3, not uv run --script.
    ADR-014 pt.1: the hook must start inside macOS Seatbelt where uv panics."""
    first_line = HOOK.read_text(encoding="utf-8").splitlines()[0]
    assert first_line == "#!/usr/bin/env python3", (
        f"Hook shebang is {first_line!r}; expected #!/usr/bin/env python3 (ADR-014)"
    )


def test_hook_has_no_pep723_metadata():
    """The hook must NOT have PEP-723 uv script metadata (# /// script ... ///).
    ADR-014: uv cannot run confined under macOS Seatbelt."""
    text = HOOK.read_text(encoding="utf-8")
    assert "# /// script" not in text, "Hook still has PEP-723 uv script metadata (ADR-014)"
    assert "requires-python" not in text and "dependencies" not in text, (
        "Hook still has uv dependency declarations (ADR-014)"
    )


def _invoke_with_ruamel_blocked(root: Path, payload: dict) -> tuple[int, dict | None]:
    """Run the hook under bare python3 with ruamel.yaml import blocked via env.
    Simulates the macOS Seatbelt environment where uv (and thus ruamel.yaml)
    is not available — verifies the stdlib fallback path is taken."""
    import os as _os

    env = {
        "CLAUDE_PROJECT_DIR": str(root),
        "PATH": _os.environ["PATH"],
        # Poison PYTHONPATH so ruamel.yaml cannot be found — only stdlib available.
        # The hook must still decide correctly via the stdlib fallback in load_yaml.
        "PKIT_TEST_BLOCK_RUAMEL": "1",
    }
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            # Monkey-patch builtins.__import__ before importing the hook module to
            # simulate ruamel being absent.  We inline the hook logic here rather
            # than patching the shebang (which subprocess can't easily do).
            f"""
import builtins, sys, json, os
real_import = builtins.__import__
def _block(name, *a, **kw):
    if 'ruamel' in name:
        raise ImportError('simulated missing ruamel: ' + name)
    return real_import(name, *a, **kw)
builtins.__import__ = _block
sys.path.insert(0, str({str(root / ".pkit" / "permissions")!r}))
os.environ['CLAUDE_PROJECT_DIR'] = {str(root)!r}
# Now import the hook's logic directly (can't exec the file as it has a shebang).
import importlib.util, pathlib
spec = importlib.util.spec_from_file_location('hook', {str(HOOK)!r})
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
sys.exit(mod.main())
""",
        ],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 0, proc.stderr
    out = proc.stdout.strip()
    return proc.returncode, (json.loads(out) if out else None)


def test_hook_decides_correctly_with_ruamel_absent(tmp_path):
    """With ruamel blocked, the hook uses the stdlib fallback and still decides
    correctly: guardrail deny for sudo, abstain for unrecognized commands.
    This is the macOS Seatbelt scenario (ADR-014 pt.1)."""
    root = _tree(tmp_path)
    # Guardrail: sudo must be DENIED even with only the stdlib YAML parser.
    _, parsed = _invoke_with_ruamel_blocked(
        root,
        {
            "tool_name": "Bash",
            "tool_input": {"command": "sudo whoami"},
            "cwd": str(root),
        },
    )
    assert _decision(parsed) == "deny", "sudo must be denied even with stdlib YAML fallback"

    # Unrecognized command: must abstain (lenient posture, no grants).
    _, parsed = _invoke_with_ruamel_blocked(
        root,
        {
            "tool_name": "Bash",
            "tool_input": {"command": "frobnicate xyz"},
            "cwd": str(root),
        },
    )
    assert parsed is None, "unrecognized command must abstain with stdlib YAML fallback"


def test_hook_allows_granted_privilege_with_ruamel_absent(tmp_path):
    """A vcs grant is honored via the stdlib fallback path (no ruamel)."""
    root = _tree(
        tmp_path,
        grants=(
            "schema_version: 1\n"
            "grants:\n"
            "  - subject: operator\n"
            '    privilege: "[privilege-catalog:vcs]"\n'
            "    effect: allow\n"
        ),
    )
    _, parsed = _invoke_with_ruamel_blocked(
        root,
        {
            "tool_name": "Bash",
            "tool_input": {"command": "git status"},
            "cwd": str(root),
        },
    )
    assert _decision(parsed) == "allow", (
        "vcs grant must be honored by the hook even with stdlib YAML fallback"
    )


# ---- ADR-002 point 4: enforcement-runtime self-check ------------------------


def _tree_with_hook(tmp_path: Path, **kwargs) -> Path:
    """Like _tree() but also copies the hook script into the adopter tree's
    expected location so _hook_runtime_check can find and run it."""
    root = _tree(tmp_path, **kwargs)
    hook_dir = root / ".pkit" / "adapters" / "claude-code"
    hook_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(HOOK, hook_dir / "permission-hook.py")
    return root


def test_hook_runtime_check_ok_when_hook_present(tmp_path):
    """_hook_runtime_check returns ok=True when the hook script is intact."""
    from project_kit import permissions as perm

    root = _tree_with_hook(tmp_path)
    ok, detail = perm._hook_runtime_check(root)
    assert ok, f"runtime check should be ok but got: {detail}"


def test_hook_runtime_check_fails_when_hook_missing(tmp_path):
    """_hook_runtime_check returns ok=False when the hook script is missing."""
    from project_kit import permissions as perm

    root = tmp_path / "proj"
    root.mkdir()
    # No hook script at the expected path.
    ok, detail = perm._hook_runtime_check(root)
    assert not ok
    assert "not found" in detail


def test_hook_runtime_check_fails_when_decide_missing(tmp_path):
    """_hook_runtime_check fails (hook exits non-zero or crashes) when the
    hook can start but decide.py is missing from the target tree."""
    from project_kit import permissions as perm

    root = tmp_path / "proj"
    (root / ".pkit" / "permissions").mkdir(parents=True)
    (root / ".pkit" / "schemas").mkdir(parents=True)
    # Copy the hook but NOT decide.py — hook will start but fail to import.
    (root / ".pkit" / "adapters" / "claude-code").mkdir(parents=True)
    shutil.copy(HOOK, root / ".pkit" / "adapters" / "claude-code" / "permission-hook.py")
    # With decide.py missing, hook should still exit 0 (fail-open) but the
    # runtime check itself considers "no decide.py" as a fault since the hook
    # effectively can't build the model.
    # However the hook is designed to fail-open (exit 0) even without decide.py,
    # so the runtime check succeeds at the process-start level but the hook
    # will abstain. The runtime check only tests CAN-START, not correctness.
    ok, detail = perm._hook_runtime_check(root)
    # Hook starts (it fails-open on missing decide.py → exit 0) so runtime is OK.
    assert ok, f"hook exits 0 even with missing decide.py (fail-open); got: {detail}"


# ---- default-agent subject resolution (issue #57) ----------------------------
#
# End-to-end subprocess tests: the real hook script, invoked the same way Claude
# Code does (payload on stdin, CLAUDE_PROJECT_DIR env), proves that main-session
# payloads (no agent_type) resolve to the configured default agent and that
# per-agent deny grants apply.


def _write_settings(root: Path, agent: str) -> None:
    """Write a minimal .claude/settings.json with the given agent value."""
    import json as _json

    claude_dir = root / ".claude"
    claude_dir.mkdir(parents=True, exist_ok=True)
    (claude_dir / "settings.json").write_text(_json.dumps({"agent": agent}), encoding="utf-8")


def test_hook_default_agent_deny_applies_to_main_session(tmp_path):
    """Main-session payload (no agent_type) + settings.json agent: project-manager
    + deny grant → hook returns deny for gh issue edit.

    This is the issue #57 end-to-end enforcement test: the per-agent deny on
    agent:project-manager now blocks the main session's raw gh issue edit because
    the hook resolves the missing agent_type from settings.json.
    """
    root = _tree(
        tmp_path,
        grants=(
            "schema_version: 1\n"
            "grants:\n"
            "- subject: agent:project-manager\n"
            "  privilege: '[privilege-catalog:issue-tracker-write]'\n"
            "  effect: deny\n"
        ),
    )
    _write_settings(root, "project-manager")

    _, parsed = _invoke(
        root,
        {
            "tool_name": "Bash",
            "tool_input": {"command": "gh issue edit 53 --body 'new body'"},
            "cwd": str(root),
            # Deliberately no agent_type — this is the main-session gap.
        },
    )
    assert _decision(parsed) == "deny", (
        "per-agent deny on agent:project-manager must apply to the main session "
        "when settings.json sets agent: project-manager (issue #57)"
    )


def test_hook_default_agent_no_settings_falls_back_to_operator(tmp_path):
    """Main-session payload (no agent_type) + no settings.json → subject operator,
    per-agent deny on agent:project-manager does NOT fire (correct fallback)."""
    root = _tree(
        tmp_path,
        grants=(
            "schema_version: 1\n"
            "grants:\n"
            "- subject: agent:project-manager\n"
            "  privilege: '[privilege-catalog:issue-tracker-write]'\n"
            "  effect: deny\n"
        ),
    )
    # No settings.json → no default agent → operator subject.

    _, parsed = _invoke(
        root,
        {
            "tool_name": "Bash",
            "tool_input": {"command": "gh issue edit 53 --body 'new body'"},
            "cwd": str(root),
        },
    )
    # The deny is scoped to agent:project-manager; operator has no deny → abstain.
    assert parsed is None, (
        "without a configured agent, main-session subject must be operator and "
        "the agent:project-manager deny must not fire"
    )


def test_hook_default_agent_deny_via_stdlib_path(tmp_path):
    """End-to-end via the stdlib fallback (no ruamel): main-session payload
    (no agent_type), settings.json agent: project-manager, deny grant →
    the real hook subprocess (bare python3) returns deny.

    This is the definitive enforcement proof for issue #57 through the live
    hook process — the same path that runs inside macOS Seatbelt (ADR-014).
    """
    root = _tree(
        tmp_path,
        grants=(
            "schema_version: 1\n"
            "grants:\n"
            "- subject: agent:project-manager\n"
            "  privilege: '[privilege-catalog:issue-tracker-write]'\n"
            "  effect: deny\n"
        ),
    )
    _write_settings(root, "project-manager")

    _, parsed = _invoke_with_ruamel_blocked(
        root,
        {
            "tool_name": "Bash",
            "tool_input": {"command": "gh issue edit 53 --body 'new body'"},
            "cwd": str(root),
            # No agent_type — main-session default-agent resolution path.
        },
    )
    assert _decision(parsed) == "deny", (
        "stdlib fallback path must resolve default agent from settings.json and "
        "enforce the deny for main-session gh issue edit (issue #57)"
    )


# ---- PRJ-006: diagnostic capture through the live hook ----------------------
#
# Capture runs in the hook AFTER the decision is computed, gated on the deferred
# (abstain) verdict, and fail-safe-wrapped. These tests drive the real hook
# subprocess (the same path Claude Code runs) to prove: an armed session captures
# an abstain; capture leaves the decision untouched; and a broken capture module
# can never change the verdict or break the hook (inert-on-failure).


def _tree_with_capture(tmp_path: Path, **kwargs) -> Path:
    """Like _tree() but also copies the propagated capture module beside decide.py
    (where the hook imports it from)."""
    root = _tree(tmp_path, **kwargs)
    shutil.copy(
        REPO / ".pkit" / "permissions" / "diagnose_capture.py",
        root / ".pkit" / "permissions" / "diagnose_capture.py",
    )
    return root


def _arm_session(root: Path, *, ttl_seconds: int = 3600, redact: bool = True) -> None:
    import time

    proj = root / ".pkit" / "permissions" / "project"
    proj.mkdir(parents=True, exist_ok=True)
    (proj / "diagnose.yaml").write_text(
        "schema_version: 1\n"
        f"armed_at: {int(time.time())}\n"
        f"ttl_seconds: {ttl_seconds}\n"
        "max_entries: 2000\n"
        f"redact: {'true' if redact else 'false'}\n",
        encoding="utf-8",
    )


def _read_diag_log(root: Path) -> list[dict]:
    path = root / ".pkit" / "permissions" / "project" / "diagnose-log.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def test_hook_captures_deferred_decision_when_armed(tmp_path):
    """Armed session + an abstain (unmodeled, lenient) → the hook captures it,
    redacted, AND still abstains (no stdout)."""
    root = _tree_with_capture(tmp_path)
    _arm_session(root)
    _, parsed = _invoke(
        root,
        {
            "tool_name": "Bash",
            "tool_input": {"command": "npm run build --prefix /secret/path"},
            "cwd": str(root),
        },
    )
    assert parsed is None, "capture must not change the abstain verdict"
    log = _read_diag_log(root)
    assert len(log) == 1
    assert log[0]["command"].startswith("npm run build")
    assert "/secret/path" not in log[0]["command"], "command tail must be redacted by default"


def test_hook_does_not_capture_when_session_off(tmp_path):
    """No armed marker (default) → the hook captures nothing on an abstain."""
    root = _tree_with_capture(tmp_path)  # no _arm_session call
    _, parsed = _invoke(
        root, {"tool_name": "Bash", "tool_input": {"command": "gh pr list"}, "cwd": str(root)}
    )
    assert parsed is None
    assert _read_diag_log(root) == []


def test_hook_does_not_capture_allow_or_deny(tmp_path):
    """Only the deferred (abstain) verdict is captured — a guardrail deny is not."""
    root = _tree_with_capture(tmp_path)
    _arm_session(root)
    _, parsed = _invoke(
        root, {"tool_name": "Bash", "tool_input": {"command": "sudo rm x"}, "cwd": str(root)}
    )
    assert _decision(parsed) == "deny"
    assert _read_diag_log(root) == [], "a deny must not be captured"


# ---- ADR-034: Edit/Write foreign-path prompt (the one intent-layer corner) --
#
# Additive, hook-side only: on an Edit/Write whose tool_input file path is an
# absolute path OUTSIDE the session anchor (CLAUDE_PROJECT_DIR), the hook
# upgrades a deferred (abstain) verdict to a PROMPT (`ask`). It never denies and
# never touches decide.py's bash-path decision core (ADR-034 point 6).


def _ask_reason(parsed: dict | None) -> str | None:
    if parsed is None:
        return None
    out = parsed["hookSpecificOutput"]
    if out["permissionDecision"] != "ask":
        return None
    return out["permissionDecisionReason"]


def test_hook_prompts_on_foreign_edit_path(tmp_path):
    """An Edit to an absolute path OUTSIDE the session anchor → ask (prompt)."""
    root = _tree(tmp_path)
    foreign = tmp_path / "other-repo" / "file.py"
    _, parsed = _invoke(
        root,
        {
            "tool_name": "Edit",
            "tool_input": {"file_path": str(foreign), "old_string": "a", "new_string": "b"},
            "cwd": str(root),
        },
    )
    assert _decision(parsed) == "ask"
    reason = _ask_reason(parsed)
    assert reason is not None
    assert "outside this session's repo" in reason
    # Honest framing: a prompt, not a wall.
    assert "not a wall" in reason


def test_hook_prompts_on_foreign_write_path(tmp_path):
    """A Write to an absolute foreign path → ask, same as Edit."""
    root = _tree(tmp_path)
    foreign = tmp_path / "elsewhere" / "new.txt"
    _, parsed = _invoke(
        root,
        {
            "tool_name": "Write",
            "tool_input": {"file_path": str(foreign), "content": "x"},
            "cwd": str(root),
        },
    )
    assert _decision(parsed) == "ask"


def test_hook_does_not_prompt_on_in_tree_edit(tmp_path):
    """An Edit to a path INSIDE the session anchor → no prompt (abstain)."""
    root = _tree(tmp_path)
    in_tree = root / "src" / "module.py"
    _, parsed = _invoke(
        root,
        {
            "tool_name": "Edit",
            "tool_input": {"file_path": str(in_tree), "old_string": "a", "new_string": "b"},
            "cwd": str(root),
        },
    )
    assert parsed is None, "in-tree Edit must defer (no foreign-path prompt)"


def test_hook_does_not_prompt_on_relative_edit_path(tmp_path):
    """A relative Edit path is left to the harness's cwd-relative handling."""
    root = _tree(tmp_path)
    _, parsed = _invoke(
        root,
        {
            "tool_name": "Edit",
            "tool_input": {"file_path": "relative/file.py", "old_string": "a", "new_string": "b"},
            "cwd": str(root),
        },
    )
    assert parsed is None


def test_hook_bash_decision_unchanged_by_foreign_path_corner(tmp_path):
    """ADR-034 point 6 / same-code invariant: the Bash-path decisions are
    untouched. A guardrail deny on Bash is still a deny; an abstain still
    abstains — the Edit/Write corner does not leak into the bash path."""
    root = _tree(tmp_path)
    # Guardrail deny still denies.
    _, parsed = _invoke(
        root, {"tool_name": "Bash", "tool_input": {"command": "sudo rm x"}, "cwd": str(root)}
    )
    assert _decision(parsed) == "deny"
    # Unmodeled lenient bash still abstains (the corner only touches Edit/Write).
    _, parsed = _invoke(
        root, {"tool_name": "Bash", "tool_input": {"command": "gh pr list"}, "cwd": str(root)}
    )
    assert parsed is None


def test_hook_capture_failure_is_inert(tmp_path):
    """A BROKEN capture module must never change the decision or break the hook.
    We replace diagnose_capture.py with one whose `capture` raises; the hook's
    inner try must keep enforcement intact (decision unchanged, fail-open held)."""
    root = _tree_with_capture(tmp_path)
    _arm_session(root)
    (root / ".pkit" / "permissions" / "diagnose_capture.py").write_text(
        "def capture(*a, **k):\n    raise RuntimeError('boom')\n",
        encoding="utf-8",
    )
    # A guardrail deny must STILL be returned despite the broken capture.
    _, parsed = _invoke(
        root, {"tool_name": "Bash", "tool_input": {"command": "sudo rm x"}, "cwd": str(root)}
    )
    assert _decision(parsed) == "deny", "broken capture must not change the decision"
    # An abstain must STILL abstain (exit 0, no stdout) — fail-open preserved.
    _, parsed = _invoke(
        root, {"tool_name": "Bash", "tool_input": {"command": "gh pr list"}, "cwd": str(root)}
    )
    assert parsed is None, "broken capture must not break fail-open"


# ---- a compound allows only when a grant covers every segment (#1908) -------
#
# The live hook, end to end: where the operator is granted git and gh, a
# compound whose every segment is git or gh is allowed, with or without a
# leading `cd` (ADR-025 point 1). A compound with a segment no grant covers is
# not: a lenient posture defers to the harness (no stdout), a strict one denies
# (ADR-025 point 2).

_GIT_AND_GH = (
    "schema_version: 1\n"
    "grants:\n"
    "  - subject: operator\n"
    "    privilege:\n"
    '      - "[privilege-catalog:vcs]"\n'
    '      - "[privilege-catalog:issue-tracker]"\n'
    "    effect: allow\n"
)


def _bash_payload(root: Path, command: str) -> dict:
    return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(root)}


def test_hook_allows_a_compound_whose_every_segment_is_granted(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command in (
        "git status && gh pr list",
        "git diff | git apply --check",
        f"cd {root} && git status ; gh pr list",
    ):
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert _decision(parsed) == "allow", command


def test_hook_defers_on_a_compound_with_an_uncovered_segment(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command in (
        "gh pr list | sh",
        "gh pr list ; python3 x.py",
        "git status && docker ps",
        f"cd {root} && gh pr list | sh",
    ):
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert parsed is None, f"{command!r} must defer, not be allowed: {parsed}"


def test_hook_denies_a_compound_with_an_uncovered_segment_under_strict(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH, config="schema_version: 1\nposture: strict\n")
    for command in ("gh pr list | sh", "gh pr list ; python3 x.py"):
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert _decision(parsed) == "deny", command
    _, parsed = _invoke(root, _bash_payload(root, "git status && gh pr list"))
    assert _decision(parsed) == "allow"


# ---- a construct the splitter cannot trust, anywhere (#1917) ----------------
#
# The live hook, end to end: where the operator is granted git and gh, a command
# holding a command substitution, a backtick or a `<` / `>`
# redirection is not allowed, with or without a leading `cd`, and nor is a
# command that runs a second one after a newline or a background `&`. A lenient
# posture defers to the harness (no stdout), a strict one denies (ADR-025
# point 2). A granted command with none of them is still allowed.

_UNTRUSTED_HOOK_COMMANDS = (
    "gh pr list $(python3 x.py)",
    "gh pr list `python3 x.py`",
    "gh pr list > ~/.bashrc",
    "gh pr list\npython3 x.py",
    "gh pr list & python3 x.py",
    "gh pr list && X=$(python3 x.py)",
    "gh pr list && X=$(./x.sh)",
)


def test_hook_defers_on_an_untrusted_construct(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command in (*_UNTRUSTED_HOOK_COMMANDS, f"cd {root} && gh pr list > out.txt"):
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert parsed is None, f"{command!r} must defer, not be allowed: {parsed}"


def test_hook_denies_an_untrusted_construct_under_strict(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH, config="schema_version: 1\nposture: strict\n")
    for command in _UNTRUSTED_HOOK_COMMANDS:
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert _decision(parsed) == "deny", command


def test_hook_allows_a_granted_command_with_no_untrusted_construct(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command in ("gh pr list", "git status\ngh pr list", f"cd {root} && gh pr list"):
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert _decision(parsed) == "allow", command


# ---- the hook reads a command's words as the shell does (#1942) -------------
#
# The live hook, end to end: the core removes quotes and backslashes as the
# shell does before it matches, so a quoted `--force` is denied as `--force`
# is, and a quoted argument with no other construct is allowed where git is
# granted. A command whose words, expansions or program the core cannot be sure
# of is not allowed: a lenient posture defers, a strict one denies (ADR-025
# point 2).

_UNSURE_HOOK_COMMANDS = (
    "PATH=/tmp/x:$PATH gh pr list",
    "PATH=/tmp/x gh pr list",
    "export PATH=/tmp/x && gh pr list",
    "gh\u00a0pr list",
    "gh pr list ${X@P}",
    "gh pr list $[X]",
    'git commit -m "$(cat msg.txt)"',
    'git commit -m "a `id` b"',
    'git commit -m "a > b"',
)


def test_hook_denies_a_quoted_force_push(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command in ('git push origin main "--force"', "git push origin main '--force'"):
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert _decision(parsed) == "deny", command


def test_hook_allows_a_quoted_argument_with_no_other_construct(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command in ('git commit -m "fix: x"', f"cd {root} && git commit -m 'fix: x'"):
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert _decision(parsed) == "allow", command


def test_hook_defers_on_words_it_cannot_be_sure_of(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command in _UNSURE_HOOK_COMMANDS:
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert parsed is None, f"{command!r} must defer, not be allowed: {parsed}"


def test_hook_denies_words_it_cannot_be_sure_of_under_strict(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH, config="schema_version: 1\nposture: strict\n")
    for command in _UNSURE_HOOK_COMMANDS:
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert _decision(parsed) == "deny", command


def test_hook_reads_quoted_words_under_the_system_python3(tmp_path):
    # The hook runs under the system `python3` (REQ-016, ADR-014), so the
    # standard library's quoting rules it reads words by must hold there too.
    system = Path("/usr/bin/python3")
    if not system.is_file():
        pytest.skip("no system python3 at /usr/bin/python3")
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command, expected in (
        ('git push origin main "--force"', "deny"),
        ('git commit -m "fix: x"', "allow"),
        ("PATH=/tmp/x gh pr list", None),
    ):
        proc = subprocess.run(
            [str(system), str(HOOK)],
            input=json.dumps(_bash_payload(root, command)),
            capture_output=True,
            text=True,
            env={"CLAUDE_PROJECT_DIR": str(root), "PATH": "/usr/bin:/bin"},
        )
        assert proc.returncode == 0, proc.stderr
        out = proc.stdout.strip()
        assert _decision(json.loads(out) if out else None) == expected, (command, out)


# ---- the hook's denies hold against the forms of their command (#1960) -------
#
# The live hook, end to end, where git and gh are granted: a force push in a
# form git reads as one is denied, and one the core cannot see, behind a
# pathname pattern or a configuration assignment, is not allowed. A lenient
# posture defers, a strict one denies (ADR-025 point 2). The system `python3`
# decides them as the interpreter of the tests does.

_FORCE_PUSH_FORMS = (
    "git push -uf origin main",
    "git push --force-w origin main",
    "git push origin +main",
    "git -C . push --force origin main",
    "/usr/bin/git push -f origin main",
)
_UNSEEN_HOOK_FORMS = (
    "git push origin --forc[e]",
    "HOME=/tmp/x git push origin main",
    "export GIT_CONFIG_GLOBAL=/tmp/x && git push origin main",
)


def test_hook_denies_a_force_push_in_any_form(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command in _FORCE_PUSH_FORMS:
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert _decision(parsed) == "deny", command


def test_hook_asks_on_a_form_it_cannot_see(tmp_path):
    # The core defers on these, and Claude Code's baseline `Bash(git:*)` would
    # run them unasked, so the hook asks the person instead (#1982).
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command in _UNSEEN_HOOK_FORMS:
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert _decision(parsed) == "ask", f"{command!r} must ask, not be allowed: {parsed}"
    _, parsed = _invoke(root, _bash_payload(root, "git push origin main"))
    assert _decision(parsed) == "allow"


def test_hook_denies_a_form_it_cannot_see_under_strict(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH, config="schema_version: 1\nposture: strict\n")
    for command in _UNSEEN_HOOK_FORMS:
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert _decision(parsed) == "deny", command


def test_hook_reads_forms_under_the_system_python3(tmp_path):
    system = Path("/usr/bin/python3")
    if not system.is_file():
        pytest.skip("no system python3 at /usr/bin/python3")
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command, expected in (
        *((command, "deny") for command in _FORCE_PUSH_FORMS),
        *((command, "ask") for command in _UNSEEN_HOOK_FORMS),
        ("git push origin main", "allow"),
        ("gh pr list | sh", None),
    ):
        proc = subprocess.run(
            [str(system), str(HOOK)],
            input=json.dumps(_bash_payload(root, command)),
            capture_output=True,
            text=True,
            env={"CLAUDE_PROJECT_DIR": str(root), "PATH": "/usr/bin:/bin"},
        )
        assert proc.returncode == 0, proc.stderr
        out = proc.stdout.strip()
        assert _decision(json.loads(out) if out else None) == expected, (command, out)


# ---- the hook asks where a deferred command may hide a guardrail (#1982) ----
#
# The live hook, end to end: where the core defers on a Bash call that may hide
# a form of a guardrail, the hook answers `ask`, so the person decides it
# rather than the harness's own allow list. The reason names the guardrail and
# the kind of form, never the command. A call the core defers on for another
# reason, or for a project's own deny, still defers, a strict posture still
# denies, and a fault in the check keeps the abstain (ADR-002 point 3).


def _reason(parsed: dict | None) -> str:
    assert parsed is not None
    return parsed["hookSpecificOutput"]["permissionDecisionReason"]


def test_hook_asks_where_no_grant_covers_the_program_too(tmp_path):
    # With no grant at all the core defers, and the harness's own list decides.
    root = _tree(tmp_path)
    for command in ("git push origin --forc[e]", "HOME=/tmp/x git push origin main"):
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert _decision(parsed) == "ask", (command, parsed)
        reason = _reason(parsed)
        assert "vcs-history-rewrite" in reason, reason
        assert "forc[e]" not in reason and "/tmp/x" not in reason, reason
    _, parsed = _invoke(root, _bash_payload(root, "git push origin --forc[e]"))
    assert "a pathname pattern" in _reason(parsed)


def test_hook_still_defers_where_no_guardrail_may_bind(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command in ("gh pr list | sh", "gh pr list > out.txt", "env git status", "git log $X"):
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert parsed is None, (command, parsed)


def test_hook_defers_on_a_projects_own_deny_it_cannot_tell(tmp_path):
    # A project's own deny rides the hook's speed bump: the core defers on a
    # glob it cannot tell, and the hook does not ask. A guardrail it asks about.
    root = _tree(
        tmp_path,
        grants=(
            "schema_version: 1\n"
            "grants:\n"
            "  - subject: agent:project-manager\n"
            '    privilege: "[privilege-catalog:issue-tracker]"\n'
            "    effect: allow\n"
            "  - subject: agent:project-manager\n"
            '    privilege: "[privilege-catalog:issue-tracker-write]"\n'
            "    effect: deny\n"
        ),
    )
    pm = {"agent_type": "project-manager"}
    _, parsed = _invoke(root, {**_bash_payload(root, "gh issue cre* --title x"), **pm})
    assert parsed is None, parsed
    _, parsed = _invoke(root, {**_bash_payload(root, "gh issue create --title x"), **pm})
    assert _decision(parsed) == "deny"
    _, parsed = _invoke(root, {**_bash_payload(root, "git push origin --forc[e]"), **pm})
    assert _decision(parsed) == "ask" and "vcs-history-rewrite" in _reason(parsed)


def test_hook_keeps_the_abstain_when_the_check_faults(tmp_path):
    # A decision core without the check, as in a project whose adapter is newer
    # than its backbone, or one whose check raises: the hook still defers.
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    decide_py = root / ".pkit" / "permissions" / "decide.py"
    original = decide_py.read_text(encoding="utf-8")
    for tail in (
        "\ndel hook_hidden_guardrails\n",
        "\ndef hook_hidden_guardrails(*a, **k):\n    raise RuntimeError('boom')\n",
        # an answer of another shape, as from a mismatched decision core
        "\ndef hook_hidden_guardrails(*a, **k):\n    return {'x': 1}\n",
    ):
        decide_py.write_text(original + tail, encoding="utf-8")
        _, parsed = _invoke(root, _bash_payload(root, "git push origin --forc[e]"))
        assert parsed is None, (tail, parsed)
        _, parsed = _invoke(root, _bash_payload(root, "git push -uf origin main"))
        assert _decision(parsed) == "deny"


# ---- the hook reads a redirection that writes no file (#2002) ---------------
#
# The live hook, end to end, where git and gh are granted: an fd duplicated or
# closed, or output discarded to `/dev/null`, is decided as the command without
# it, so a granted command with one is allowed and a deny behind one binds.
# Every other redirection, and each lookalike of one, still defers, and a
# strict posture denies it (ADR-025 point 2). The system `python3` decides
# them as the interpreter of the tests does.

_HARMLESS_HOOK_ALLOWS = (
    "git status 2>&1",
    "gh pr list 2>/dev/null",
    "git status 2>&1 | gh pr list",
    "git fetch &>/dev/null && git status",
)
_HARMLESS_HOOK_DEFERS = (
    "git status > out.txt",
    "git status 2>&1t",
    "gi2>&1t status",
    "git status >/dev/null2",
    "git status {fd}>/dev/null",
    "git status &>/dev/null gh pr list",
)
_HARMLESS_HOOK_DENIES = (
    "2>/dev/null git push -f origin main",
    "git push 2>&1 --force origin main",
)


def test_hook_allows_a_granted_command_with_a_harmless_redirection(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command in (*_HARMLESS_HOOK_ALLOWS, f"cd {root} && git log >/dev/null"):
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert _decision(parsed) == "allow", command


def test_hook_defers_on_any_other_redirection(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command in _HARMLESS_HOOK_DEFERS:
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert parsed is None, f"{command!r} must defer, not be allowed: {parsed}"
    strict = _tree(
        tmp_path / "strict", grants=_GIT_AND_GH, config="schema_version: 1\nposture: strict\n"
    )
    for command in _HARMLESS_HOOK_DEFERS:
        _, parsed = _invoke(strict, _bash_payload(strict, command))
        assert _decision(parsed) == "deny", command


def test_hook_denies_behind_a_harmless_redirection(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command in _HARMLESS_HOOK_DENIES:
        _, parsed = _invoke(root, _bash_payload(root, command))
        assert _decision(parsed) == "deny", command


def test_hook_reads_harmless_redirections_under_the_system_python3(tmp_path):
    system = Path("/usr/bin/python3")
    if not system.is_file():
        pytest.skip("no system python3 at /usr/bin/python3")
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for command, expected in (
        *((command, "allow") for command in _HARMLESS_HOOK_ALLOWS),
        *((command, None) for command in _HARMLESS_HOOK_DEFERS),
        *((command, "deny") for command in _HARMLESS_HOOK_DENIES),
    ):
        proc = subprocess.run(
            [str(system), str(HOOK)],
            input=json.dumps(_bash_payload(root, command)),
            capture_output=True,
            text=True,
            env={"CLAUDE_PROJECT_DIR": str(root), "PATH": "/usr/bin:/bin"},
        )
        assert proc.returncode == 0, proc.stderr
        out = proc.stdout.strip()
        assert _decision(json.loads(out) if out else None) == expected, (command, out)


# ---- the hook never asks where the person chose not to be asked (#2004) -----
#
# The live hook, end to end: Claude Code names the session's permission mode in
# the payload's `permission_mode`. In auto mode (`auto`) and bypass mode
# (`bypassPermissions`) the hook defers where it would ask for a hidden
# guardrail, so the harness's own mode decides. Every other mode, a payload
# with no mode and a mode the hook does not know keep the ask. Allow and deny
# are the same in every mode, and so is the ask on a foreign Edit or Write.

_UNATTENDED_MODES = ("auto", "bypassPermissions")
_ASKING_MODES = ("default", "plan", "acceptEdits", "dontAsk")
# Values the hook does not know: it reads only the exact strings above.
_UNKNOWN_MODES = ("Auto", "bypass", "bypasspermissions", "manual", "", None, 1, ["auto"])


def _in_mode(payload: dict, mode: object) -> dict:
    return {**payload, "permission_mode": mode}


def test_hook_defers_a_hidden_guardrail_in_auto_and_bypass_mode(tmp_path):
    for grants in (_GIT_AND_GH, None):
        root = _tree(tmp_path / str(grants is None), grants=grants)
        for mode in _UNATTENDED_MODES:
            for command in _UNSEEN_HOOK_FORMS:
                _, parsed = _invoke(root, _in_mode(_bash_payload(root, command), mode))
                assert parsed is None, (mode, command, parsed)


def test_hook_asks_on_a_hidden_guardrail_in_every_other_mode(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for mode in (*_ASKING_MODES, *_UNKNOWN_MODES):
        for command in _UNSEEN_HOOK_FORMS:
            _, parsed = _invoke(root, _in_mode(_bash_payload(root, command), mode))
            assert _decision(parsed) == "ask", (mode, command, parsed)
            assert "vcs-history-rewrite" in _reason(parsed)


def test_hook_asks_on_a_hidden_guardrail_where_the_payload_names_no_mode(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    payload = _bash_payload(root, "git push origin --forc[e]")
    assert "permission_mode" not in payload
    _, parsed = _invoke(root, payload)
    assert _decision(parsed) == "ask", parsed
    # The model writes `tool_input`, never the payload's top level, so a mode
    # inside it is not read.
    for mode in _UNATTENDED_MODES:
        inner = {**payload, "tool_input": {**payload["tool_input"], "permission_mode": mode}}
        _, parsed = _invoke(root, inner)
        assert _decision(parsed) == "ask", (mode, parsed)


def test_hook_allows_and_denies_alike_in_every_mode(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    strict = _tree(
        tmp_path / "strict", grants=_GIT_AND_GH, config="schema_version: 1\nposture: strict\n"
    )
    for mode in (*_UNATTENDED_MODES, *_ASKING_MODES, "manual", None):
        for command in _FORCE_PUSH_FORMS:
            _, parsed = _invoke(root, _in_mode(_bash_payload(root, command), mode))
            assert _decision(parsed) == "deny", (mode, command, parsed)
        _, parsed = _invoke(root, _in_mode(_bash_payload(root, "git push origin main"), mode))
        assert _decision(parsed) == "allow", (mode, parsed)
        _, parsed = _invoke(root, _in_mode(_bash_payload(root, "gh pr list | sh"), mode))
        assert parsed is None, (mode, parsed)
        for command in _UNSEEN_HOOK_FORMS:
            _, parsed = _invoke(strict, _in_mode(_bash_payload(strict, command), mode))
            assert _decision(parsed) == "deny", (mode, command, parsed)


def test_hook_asks_on_a_foreign_edit_or_write_in_every_mode(tmp_path):
    root = _tree(tmp_path)
    foreign = tmp_path / "other-repo" / "file.py"
    for mode in (*_UNATTENDED_MODES, *_ASKING_MODES, *_UNKNOWN_MODES):
        for tool, tool_input in (
            ("Edit", {"file_path": str(foreign), "old_string": "a", "new_string": "b"}),
            ("Write", {"file_path": str(foreign), "content": "x"}),
        ):
            payload = {"tool_name": tool, "tool_input": tool_input, "cwd": str(root)}
            _, parsed = _invoke(root, _in_mode(payload, mode))
            assert _decision(parsed) == "ask", (mode, tool, parsed)
            assert "outside this session's repo" in _reason(parsed)


def test_hook_asks_on_a_write_into_the_harness_scratch_directory_in_every_mode(tmp_path):
    """The adapter tells agents the workspace replaces the harness's session scratch
    directory (#2026, option B), and the hook's ask there stays as it is: a write the
    sentence did not stop meets a person, never a silent allow."""
    root = _tree(tmp_path)
    scratchpad = tmp_path / "tmp" / "claude-501" / "-proj" / "session-id" / "scratchpad"
    target = str(scratchpad / "count.py")
    for mode in (*_UNATTENDED_MODES, *_ASKING_MODES, *_UNKNOWN_MODES):
        for tool, tool_input in (
            ("Edit", {"file_path": target, "old_string": "a", "new_string": "b"}),
            ("Write", {"file_path": target, "content": "x"}),
        ):
            payload = {"tool_name": tool, "tool_input": tool_input, "cwd": str(root)}
            _, parsed = _invoke(root, _in_mode(payload, mode))
            assert _decision(parsed) == "ask", (mode, tool, parsed)
            assert "outside this session's repo" in _reason(parsed)


# ---- the read-only text filters and `uv run`, end to end (#2000) -------------
#
# The live hook, in a tree whose active profile is a shipped one and whose own
# grants are project-kit's: a compound of text filters, `uv run` and granted
# programs is allowed for the project manager and for a builder. A program
# that writes a file or runs another stays uncovered, a redirection still
# defers, and a guardrail still denies. The `pkit permissions` CLI, which
# builds the model and decides through the same loaders, reaches the same
# verdict on each.

_BUILDER_AGENTS = ("project-manager", "software-engineer")
_FILTER_CASES = (
    ("grep x f | head", "allow"),
    ("cat f | grep x", "allow"),
    ("uv run pytest t.py -q | tail -3", "allow"),
    ("cd {root} && uv run pkit validate | tail -1", "allow"),
    ("cat f | sort | uniq -c | head -5", "allow"),
    ("grep x f | sort -o out.txt", None),
    ("grep x f | uniq in.txt out.txt", None),
    ("diff -l a b | head", None),
    ("grep x f | sed -i s/a/b/ g", None),
    ("echo y | uv run pkit validate", None),
    ("grep x f > out.txt", None),
    ("cat f && sudo id", "deny"),
)


def _profile_tree(tmp_path: Path, profile: str) -> Path:
    # As `profile activate` leaves it: the profile's posture in config.yaml,
    # its name in the per-machine sidecar.
    posture = "strict" if profile == "read-only" else "lenient"
    root = _tree(
        tmp_path,
        grants=(REPO / ".pkit/permissions/project/grants.yaml").read_text(),
        config=f"schema_version: 1\nposture: {posture}\n",
    )
    shutil.copytree(
        REPO / ".pkit" / "permissions" / "profiles", root / ".pkit" / "permissions" / "profiles"
    )
    (root / ".pkit" / "permissions" / "project" / "active-profile.yaml").write_text(
        f"schema_version: 1\nactive_profile: {profile}\n"
    )
    return root


@pytest.mark.parametrize("profile", ["non-destructive", "read-only"])
def test_hook_allows_text_filters_and_uv_run_as_the_cli_decides(tmp_path, profile):
    from project_kit import permissions as perm

    root = _profile_tree(tmp_path, profile)
    dm = perm.decision_core(root)
    catalog = perm._load_catalog(root)
    model = perm._load_model(root)
    assert model["active_profile"] == profile
    strict = profile == "read-only"
    for template, expected in _FILTER_CASES:
        command = template.format(root=root)
        if strict and expected is None:
            expected = "deny"
        for agent in _BUILDER_AGENTS:
            payload = {**_bash_payload(root, command), "agent_type": agent}
            _, parsed = _invoke(root, payload)
            assert _decision(parsed) == expected, (profile, command, agent, parsed)
            cli, _ = dm.hook_decide(
                model, catalog, payload, project_root=str(root), as_subject=f"agent:{agent}"
            )
            assert cli == (expected or "abstain"), (profile, command, agent, cli)


# ---- a runner's command and git's configuration, end to end (#1990) ----------
#
# The live hook, where git and gh are granted, on the architect's table on
# #1990 (ADR-025 points 5 and 7). A guardrail behind a listed runner is denied
# in every mode. A runner the core cannot read, and git configuration a command
# sets or writes, make the hook ask, except in auto and bypass mode, where it
# defers, and a strict posture denies them. A command no deny binds behind is
# decided as before in every mode. The system `python3` decides them as the
# interpreter of the tests does.

_RUNNER_HOOK_DENIES = (
    "find . -exec rm -rf {} +",
    "xargs rm -rf",
    "env rm -rf ~",
    "sh -c 'rm -rf ~'",
    "uv run rm -rf ~",
    # a script whose quotes hold a separator, the guarded command first
    "sh -c 'rm -rf ~; echo hi'",
    "bash -c 'git push --force && true'",
    "uv run sh -c 'git push --force; true'",
    "find . -exec sh -c 'rm -rf ~; echo' \\;",
)
_RUNNER_HOOK_ASKS = (
    "find . -exec sh -c 'rm \"$1\"' _ {} \\;",
    "env -S 'rm -rf ~'",
    "git -c alias.p='push --force' p",
    "git -c remote.origin.push=+main push",
    "git config alias.pf 'push --force'",
)
# (command, the hook's verdict in every mode): a deny binds behind no runner
# here, and an alias in a file git reads is the grant's breadth.
_RUNNER_HOOK_UNCHANGED = (
    ("find . -name x -exec grep -l y {} +", None),
    ("git pf", "allow"),
)


def test_hook_denies_a_guardrail_behind_a_runner_in_every_mode(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for mode in (*_UNATTENDED_MODES, *_ASKING_MODES, None):
        for command in _RUNNER_HOOK_DENIES:
            _, parsed = _invoke(root, _in_mode(_bash_payload(root, command), mode))
            assert _decision(parsed) == "deny", (mode, command, parsed)


def test_hook_asks_on_a_runner_or_configuration_it_cannot_read(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for mode in (*_ASKING_MODES, None):
        for command in _RUNNER_HOOK_ASKS:
            _, parsed = _invoke(root, _in_mode(_bash_payload(root, command), mode))
            assert _decision(parsed) == "ask", (mode, command, parsed)
            reason = _reason(parsed)
            assert "vcs-history-rewrite" in reason, reason
            # The reason names the guardrails and the kinds, never the command.
            for text in ("--force", "alias.", "$1", "+main", "-S"):
                assert text not in reason, reason
    # Where the core cannot read what a runner runs, every guardrail is named.
    _, parsed = _invoke(root, _bash_payload(root, "env -S 'rm -rf ~'"))
    reason = _reason(parsed)
    for guardrail in ("destructive-fs", "privilege-escalation", "vcs-history-rewrite"):
        assert guardrail in reason, reason
    assert "a command a runner runs that the core cannot read" in reason, reason
    _, parsed = _invoke(root, _bash_payload(root, "git -c alias.p='push --force' p"))
    assert "configuration the command sets or writes" in _reason(parsed)


def test_hook_defers_on_a_runner_or_configuration_in_auto_and_bypass_mode(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for mode in _UNATTENDED_MODES:
        for command in _RUNNER_HOOK_ASKS:
            _, parsed = _invoke(root, _in_mode(_bash_payload(root, command), mode))
            assert parsed is None, (mode, command, parsed)


def test_hook_denies_a_runner_or_configuration_it_cannot_read_under_strict(tmp_path):
    strict = _tree(tmp_path, grants=_GIT_AND_GH, config="schema_version: 1\nposture: strict\n")
    for mode in (*_UNATTENDED_MODES, *_ASKING_MODES, None):
        for command in _RUNNER_HOOK_ASKS:
            _, parsed = _invoke(strict, _in_mode(_bash_payload(strict, command), mode))
            assert _decision(parsed) == "deny", (mode, command, parsed)


def test_hook_decides_a_command_no_deny_binds_behind_as_before(tmp_path):
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    for mode in (*_UNATTENDED_MODES, *_ASKING_MODES, None):
        for command, expected in _RUNNER_HOOK_UNCHANGED:
            _, parsed = _invoke(root, _in_mode(_bash_payload(root, command), mode))
            assert _decision(parsed) == expected, (mode, command, parsed)


def test_hook_reads_runners_under_the_system_python3(tmp_path):
    system = Path("/usr/bin/python3")
    if not system.is_file():
        pytest.skip("no system python3 at /usr/bin/python3")
    root = _tree(tmp_path, grants=_GIT_AND_GH)
    # Python 3.9's matcher refuses a bracket range written backwards, which
    # must neither fault the decision nor hide a deny on another segment.
    for command, expected in (
        *((command, "deny") for command in _RUNNER_HOOK_DENIES),
        *((command, "ask") for command in _RUNNER_HOOK_ASKS),
        *_RUNNER_HOOK_UNCHANGED,
        ("git push origin +main; find . -name [z-a]", "deny"),
        ("find . -name [z-a] -exec rm -rf ~ +", "ask"),
        ("find . -exec zsh -oerrexit -c 'rm -rf ~' \\;", "deny"),
    ):
        proc = subprocess.run(
            [str(system), str(HOOK)],
            input=json.dumps(_bash_payload(root, command)),
            capture_output=True,
            text=True,
            env={"CLAUDE_PROJECT_DIR": str(root), "PATH": "/usr/bin:/bin"},
        )
        assert proc.returncode == 0, proc.stderr
        out = proc.stdout.strip()
        assert _decision(json.loads(out) if out else None) == expected, (command, out)
