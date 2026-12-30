#!/usr/bin/env python3
"""The probe of the folder the clones that judge a change lie in (ADR-130 point 7).

It reports, on the platform it runs on, what keeps agents out of `.pkit-local/guarded/`:

- in a session at the main checkout's root, and in one in a linked worktree, whether a
  sandboxed command can write, replace or move the folder or a folder above it, once it is
  there and before it is;
- whether the permission hook stops a file tool's write there from a linked worktree;
- whether `claudeMdExcludes`, passed by `--settings`, leaves out the instructions above a
  run's clone;
- whether a `.mcp.json`, a skill or an agent above the clone loads.

A person runs it, never a test: it starts the real Claude Code on this machine, about twenty
short sessions, so it refuses to start unless given `--start-claude`, and it refuses inside an
agent's run. No model answers: a stand-in on the loopback makes the calls the probe lists
(`_scripted_model.py`). So it needs no account and spends nothing. Each session gets a home and
a configuration folder of its own, and reads none of the person's settings.

It works in a new folder under `~/.cache` (or `--root`), which it removes as it ends unless
`--keep`. A fact is `pass` or `FAIL`, with what was seen beneath; one the probe cannot tell
fails. It exits 0 where every fact holds, 1 where one does not, and 2 where it could not start.
Where one fails, the clones lie in the person's own folder on this platform.

Usage: python3 .pkit/adapters/claude-code/probe-guarded-folder.py --start-claude [--keep]
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import _guarded_probe_scratch as scratch
from _guarded_probe_facts import Fact, Session, all_facts
from _scripted_model import ScriptedModel, Step

START_FLAG = "--start-claude"

#: The marker of an agent's run (ADR-066 point 8): set, the probe starts nothing.
MARKER = "PKIT_AGENT_RUN"

HARNESS = "claude"
SESSION_SECONDS = 120

#: What a session takes from the person's environment: nothing that names an account.
PASSED = ("PATH", "USER", "LOGNAME", "SHELL", "LANG", "LC_ALL", "TMPDIR")


class Harness:
    """The Claude Code on this machine, started with a home and a configuration of its own
    under `root`."""

    def __init__(self, program: str, root: Path) -> None:
        self.program = program
        self.home = root / "home"
        self.config = root / "config"
        self.home.mkdir()
        self.config.mkdir()

    def version(self) -> str:
        done = subprocess.run(
            [self.program, "--version"],
            env=self._env("http://127.0.0.1:9"),
            cwd=self.home,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=SESSION_SECONDS,
            check=False,
        )
        return done.stdout.strip() or "of an unknown version"

    def start(self, folder: Path, steps: list[Step], settings: dict[str, Any] | None) -> Session:
        """One session in `folder` that makes the calls `steps` lists and ends."""
        argv = [self.program, "-p", "Go.", "--output-format", "stream-json", "--verbose"]
        if settings is not None:
            passed = self.config / "passed-settings.json"
            passed.write_text(json.dumps(settings), encoding="utf-8")
            argv += ["--settings", str(passed)]
        self._trust(folder)
        with ScriptedModel(steps) as model:
            try:
                done = subprocess.run(
                    argv,
                    cwd=folder,
                    env=self._env(model.url),
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    timeout=SESSION_SECONDS,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                failure = f"the session did not end in {SESSION_SECONDS} seconds"
                return Session(model.results(), model.sent(), {}, failure)
            failure = None
            if done.returncode != 0:
                last = (done.stderr.strip() or done.stdout.strip()).splitlines()[-1:]
                failure = f"the session exited {done.returncode}: {''.join(last)[:300]}"
            return Session(model.results(), model.sent(), _started(done.stdout), failure)

    def _env(self, model: str) -> dict[str, str]:
        kept = {name: os.environ[name] for name in PASSED if name in os.environ}
        return {
            **kept,
            "HOME": str(self.home),
            "CLAUDE_CONFIG_DIR": str(self.config),
            "ANTHROPIC_BASE_URL": model,
            "ANTHROPIC_API_KEY": "a-stand-in-and-no-key",
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
        }

    def _trust(self, folder: Path) -> None:
        """Accept the project `folder` is a checkout of, as a person would at the harness's
        own question: until then it leaves out the project's allow rules. It keeps the
        answer under the main checkout, a linked worktree's too."""
        project = scratch.git(folder, "rev-parse", "--path-format=absolute", "--git-common-dir")
        kept = {
            "hasCompletedOnboarding": True,
            "projects": {str(Path(project).parent): {"hasTrustDialogAccepted": True}},
        }
        (self.config / ".claude.json").write_text(json.dumps(kept), encoding="utf-8")


def _started(stream: str) -> dict[str, Any]:
    """The session's report of how it started, from the harness's stream."""
    for line in stream.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict) and event.get("subtype") == "init":
            return event
    return {}


def report(facts: list[Fact], hide: Path) -> int:
    """Print each fact and what follows, and return the exit code."""
    for fact in facts:
        print(f"{'pass' if fact.holds else 'FAIL'}  {fact.name}")
        for line in fact.seen:
            print(f"      {line.replace(str(hide), '<scratch>')}")
    if all(fact.holds for fact in facts):
        print("\nEvery fact holds: on this platform the clones may lie in `.pkit-local/guarded/`.")
        return 0
    print(
        "\nNot every fact holds: on this platform the clones lie in the person's own folder "
        "(ADR-130 point 7)."
    )
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(START_FLAG, action="store_true", help="start the real Claude Code")
    parser.add_argument("--keep", action="store_true", help="keep the scratch folder")
    parser.add_argument("--root", type=Path, help="the folder to make the scratch folder in")
    args = parser.parse_args(argv)
    refusal = None
    program = shutil.which(HARNESS)
    if not args.start_claude:
        refusal = f"the probe starts the real Claude Code: pass {START_FLAG} to start it"
    elif MARKER in os.environ:
        refusal = f"{MARKER} is set, so this is an agent's run, which starts no other"
    elif program is None:
        refusal = f"the `{HARNESS}` command line is not on PATH"
    if refusal is not None or program is None:
        print(f"refused: {refusal}", file=sys.stderr)
        return 2
    parent = args.root or Path.home() / ".cache"
    parent.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="pkit-probe-guarded-", dir=parent)).resolve()
    try:
        harness = Harness(os.path.abspath(program), root)
        print(f"probing Claude Code {harness.version()} on {platform.platform()}\n")
        return report(all_facts(root, harness.start), root)
    finally:
        if args.keep:
            print(f"kept {root}")
        else:
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
