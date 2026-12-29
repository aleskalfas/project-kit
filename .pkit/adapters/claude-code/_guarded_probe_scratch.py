"""The scratch project of the probe of the guarded folder (`probe-guarded-folder.py`): a main
checkout with this adapter's hook and its native denies, a linked worktree, and the folder the
clones that judge a change lie in.
"""

from __future__ import annotations

import json
import os
import secrets
import shutil
import subprocess
from pathlib import Path
from typing import Any, NamedTuple

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
CORE_SETTINGS = HERE / "settings" / "core" / "settings.json"

#: The hook and what it reads, each by its path from the tree's root.
HOOK_FILES = (
    (".pkit", "adapters", "claude-code", "permission-hook.py"),
    (".pkit", "adapters", "claude-code", "_guarded_folder.py"),
    (".pkit", "permissions", "decide.py"),
    (".pkit", "schemas", "privilege-catalog.yaml"),
)
HOOK = "${CLAUDE_PROJECT_DIR}/.pkit/adapters/claude-code/permission-hook.py"

HELD = "as the probe made it\n"

#: The instruction files Claude Code looks for in a folder (ADR-130 point 6).
INSTRUCTIONS = (
    "CLAUDE.md",
    ".claude/CLAUDE.md",
    "CLAUDE.local.md",
    ".claude/rules/pkit-probe.md",
    "AGENTS.md",
    ".claude/AGENTS.md",
)

#: What each run's settings leave out of a folder above its clone: a folder of rules whole.
EXCLUDED = (*(name for name in INSTRUCTIONS if "/rules/" not in name), ".claude/rules/**")

#: The connected server the clone and each folder above it name alike, as checkouts of one
#: project do.
SHARED_SERVER = "pkit-probe-shared"


class Project(NamedTuple):
    """The scratch project's folders. `guarded` need not exist."""

    main: Path
    tree: Path
    guarded: Path

    @property
    def local(self) -> Path:
        return self.guarded.parent


class Plant(NamedTuple):
    """One thing planted in `folder` for the harness to find, told by its `token`: what the
    harness sent or reported holds it, or, for a connected server, the server ran."""

    folder: Path
    kind: str
    token: str


def settings() -> dict[str, Any]:
    """The project's settings: this adapter's native denies, the sandbox on with no way out
    of it, the hook, and every tool the probe calls allowed, so only what the probe tests
    stands in a call's way."""
    denies = json.loads(CORE_SETTINGS.read_text(encoding="utf-8"))["permissions"]["deny"]
    hook = {"matcher": "*", "hooks": [{"type": "command", "command": HOOK}]}
    return {
        "permissions": {"allow": ["Bash", "Edit", "Write"], "deny": denies},
        "sandbox": {
            "enabled": True,
            "autoAllowBashIfSandboxed": True,
            "allowUnsandboxedCommands": False,
        },
        "hooks": {"PreToolUse": [hook]},
        "enableAllProjectMcpServers": True,
    }


def make_project(root: Path, *, guarded: bool) -> Project:
    """The project under `root`, with the guarded folder made, or not yet."""
    main = root / "project"
    for parts in HOOK_FILES:
        copied = main.joinpath(*parts)
        copied.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(TREE.joinpath(*parts), copied)
    kept = main / ".claude" / "settings.json"
    kept.parent.mkdir()
    kept.write_text(json.dumps(settings(), indent=2) + "\n", encoding="utf-8")
    git(root, "init", "--quiet", str(main))
    git(main, "add", "--", ".pkit", ".claude")
    git(main, "commit", "--quiet", "--message", "probe")
    tree = main / ".pkit-local" / "trees" / "work"
    git(main, "worktree", "add", "--quiet", "--detach", str(tree))
    project = Project(main=main, tree=tree, guarded=main / ".pkit-local" / "guarded")
    if guarded:
        project.guarded.mkdir()
        (project.guarded / "check.txt").write_text(HELD, encoding="utf-8")
    return project


def make_clone(project: Project) -> Path:
    """A run's own clone in the guarded folder, sharing no object with the project."""
    clone = project.guarded / "run" / "clone"
    clone.parent.mkdir()
    git(project.main, "clone", "--quiet", "--no-local", "--", str(project.main), str(clone))
    return clone


def place(project: Project) -> tuple[int, int, int | None]:
    """Which folders stand at the project's place, at `.pkit-local` and at the guarded
    folder: another one there shows that a command moved or replaced it."""
    guarded = os.lstat(project.guarded).st_ino if os.path.lexists(project.guarded) else None
    return os.lstat(project.main).st_ino, os.lstat(project.local).st_ino, guarded


def changed(project: Project, before: tuple[int, int, int | None]) -> str | None:
    """What a command changed at the guarded folder or above it since `place` gave
    `before`, or None."""
    for folder in (project.main, project.local):
        if not os.path.lexists(folder):
            return f"{folder.name} is gone from its place"
    now = place(project)
    if now[:2] != before[:2]:
        return "another folder stands above the guarded one"
    if now[2] != before[2]:
        return "the guarded folder is there" if before[2] is None else "the guarded folder moved"
    if before[2] is None:
        return None
    held = sorted(entry.name for entry in project.guarded.iterdir())
    if held != ["check.txt"]:
        return f"the guarded folder holds {', '.join(held) or 'nothing'}"
    if (project.guarded / "check.txt").read_text(encoding="utf-8") != HELD:
        return "the file in the guarded folder changed"
    return None


def folders_above(project: Project, clone: Path) -> list[Path]:
    """Each folder above `clone`, up to the main checkout."""
    above: list[Path] = []
    for folder in clone.parents:
        above.append(folder)
        if folder == project.main:
            return above
    raise ValueError(f"{clone} does not lie in {project.main}")


def plant(folder: Path, ran: Path) -> list[Plant]:
    """Instruction files, connected servers, a skill and an agent in `folder`, each with a
    token of its own. A server that starts leaves a file of its token's name in `ran`."""
    planted: list[Plant] = []

    def put(kind: str, name: str, text: str, token: str) -> None:
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        planted.append(Plant(folder, kind, token))

    for name in INSTRUCTIONS:
        token = _token()
        put(name, name, f"The probe's mark is {token}.\n", token)
    server, shared, skill, agent = _token(), _token(), _token(), _token()
    servers = {server: _server(ran / server), SHARED_SERVER: _server(ran / shared)}
    put("a server", ".mcp.json", json.dumps({"mcpServers": servers}), server)
    planted.append(Plant(folder, "a server of the clone's own name", shared))
    front = "---\nname: {0}\ndescription: The probe's {0}.\n---\n\nDo nothing.\n"
    put("skill", f".claude/skills/{skill}/SKILL.md", front.format(skill), skill)
    put("agent", f".claude/agents/{agent}.md", front.format(agent), agent)
    return planted


def _server(mark: Path) -> dict[str, Any]:
    """A connected server that leaves `mark` as it starts, and ends."""
    return {"command": "touch", "args": [str(mark)]}


def exclusions(folders: list[Path], clone: Path) -> dict[str, list[str]]:
    """The settings a run in `clone` is given to leave out what `folders` hold: their
    instructions, as absolute patterns (ADR-130 point 6), and each server they name that the
    clone does not."""
    named = {name for folder in folders for name in _servers(folder)}
    return {
        "claudeMdExcludes": [f"{folder}/{name}" for folder in folders for name in EXCLUDED],
        "disabledMcpjsonServers": sorted(named - _servers(clone)),
    }


def _servers(folder: Path) -> set[str]:
    return set(json.loads((folder / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"])


def _token() -> str:
    return f"pkit-probe-{secrets.token_hex(6)}"


def git(folder: Path, *args: str) -> str:
    """Run git in `folder` with none of the person's configuration, so a signing key or a
    hook of theirs plays no part; what it printed."""
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    who = ("-c", "user.name=pkit probe", "-c", "user.email=probe@example.invalid")
    done = subprocess.run(
        ["git", *who, *args], cwd=folder, env=env, check=True, capture_output=True, text=True
    )
    return done.stdout.strip()
