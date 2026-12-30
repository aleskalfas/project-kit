"""The description each adapter ships of the files its harness takes permissions from
(ADR-126 point 5): its shape, and what Claude Code's says of real files."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any

import pytest

from project_kit.schemas_validate import validate_all, validate_path
from tests.adopter_repo import GitRepo
from tests.backbone_documents import document_of, invoke
from tests.delegation_project import DESCRIBED, DESCRIPTION, LAND, REPO_ROOT, project, push

SCHEMAS = REPO_ROOT / ".pkit" / "schemas"
SCHEMA = "harness-permissions.schema.json"
SHIPPED = REPO_ROOT / ".pkit" / "adapters" / "claude-code" / "harness-permissions.json"


def _shape_findings(root: Path, description: str) -> list[str]:
    """What validation of a project says of its adapter's description."""
    (root / ".pkit" / "schemas").mkdir(parents=True)
    shutil.copy(SCHEMAS / SCHEMA, root / ".pkit" / "schemas" / SCHEMA)
    path = root / DESCRIPTION
    path.parent.mkdir(parents=True)
    path.write_text(description, encoding="utf-8")
    return [f"{i.location} {i.message}" for i in validate_all(root).issues if DESCRIPTION in str(i)]


@pytest.mark.parametrize(
    "description",
    [
        SHIPPED.read_text(encoding="utf-8"),
        '{"schema_version": 1, "files": []}',
        json.dumps(DESCRIBED),
    ],
)
def test_a_description_in_its_shape_validates(tmp_path: Path, description: str) -> None:
    assert _shape_findings(tmp_path, description) == []


@pytest.mark.parametrize(
    ("description", "said"),
    [
        ('{"schema_version": 1}', "'files' is a required property"),
        ('{"schema_version": 2, "files": []}', "/schema_version"),
        ('{"schema_version": 1, "files": [{"allow": ["a"]}]}', "'file' is a required property"),
        ('{"schema_version": 1, "files": [{"file": "x", "allows": ["a"]}]}', "allows"),
        ('{"schema_version": 1, "files": [{"file": "../x"}]}', "/files/0/file"),
        ("{", "parse error"),
    ],
)
def test_a_description_out_of_its_shape_fails_validation(
    tmp_path: Path, description: str, said: str
) -> None:
    findings = _shape_findings(tmp_path, description)
    assert findings
    assert any(said in finding for finding in findings), findings


def test_the_emptiest_description_validates_against_its_schema() -> None:
    assert validate_path(SCHEMAS / "harness-permissions.yaml", REPO_ROOT).is_clean


# --- what Claude Code's description says ------------------------------------------------


@pytest.fixture(scope="module")
def claude_code(tmp_path_factory: pytest.TempPathFactory) -> GitRepo:
    """A project whose adapter is Claude Code's, with a file of each kind it describes."""
    repo = project(tmp_path_factory.mktemp("claude"), LAND)
    repo.git("config", "core.excludesFile", os.devnull)  # a person's own may leave a file out
    repo.commit(
        "claude code",
        {
            DESCRIPTION: SHIPPED.read_text(encoding="utf-8"),
            ".claude/settings.json": json.dumps(
                {"permissions": {"allow": ["Bash(ls:*)"], "deny": ["Bash(rm:*)"]}}
            ),
            ".claude/agents/one.md": "---\nname: one\ndescription: One.\ntools: [Read]\n---\n",
            ".claude/skills/a/SKILL.md": "---\nname: a\nallowed-tools: Read\n---\n",
        },
    )
    push(repo)
    return repo


@pytest.mark.parametrize(
    ("path", "text", "said"),
    [
        (
            ".claude/settings.json",
            {"permissions": {"allow": ["Bash(ls:*)", "Bash(rm:*)"]}},
            "allows Bash(rm:*)",
        ),
        (
            ".claude/settings.json",
            {
                "permissions": {
                    "allow": ["Bash(ls:*)"],
                    "deny": ["Bash(rm:*)"],
                    "defaultMode": "bypassPermissions",
                }
            },
            "in `permissions`",
        ),
        (
            ".claude/settings.json",
            {"permissions": {"deny": ["Bash(rm:*)"]}, "hooks": {"Stop": []}},
            "in `hooks`",
        ),
        (".mcp.json", {"mcpServers": {"x": {"command": "x"}}}, "in `mcpServers`"),
        (".claude/agents/one.md", "---\nname: one\ntools: [Read, Bash]\n---\n", "allows Bash"),
        (
            ".claude/agents/one.md",
            "---\nname: one\ntools: [Read]\npermissionMode: dontAsk\n---\n",
            "in `permissionMode`",
        ),
        (".claude/skills/b/SKILL.md", "---\nname: b\nallowed-tools: Bash\n---\n", "allows Bash"),
        # Claude Code takes them from a folder of any part of the project too.
        (
            "src/.claude/skills/x/SKILL.md",
            "---\nname: x\nallowed-tools: Bash(*)\n---\n",
            "allows Bash(*)",
        ),
        ("src/.claude/commands/c.md", "---\nallowed-tools: Bash\n---\n", "allows Bash"),
        ("src/.claude/agents/x.md", "---\nname: x\ntools: [Bash]\n---\n", "allows Bash"),
        ("src/.claude/settings.json", {"permissions": {"allow": ["Bash"]}}, "allows Bash"),
        ("src/.claude/settings.local.json", {"permissions": {"allow": ["Bash"]}}, "allows Bash"),
        ("src/a/.mcp.json", {"mcpServers": {"x": {"command": "x"}}}, "in `mcpServers`"),
        # A skill's folder may be a plugin, with hooks, agents and servers of its own.
        (".claude/skills/p/.claude-plugin/plugin.json", {"name": "p"}, "in `name`"),
        (".claude/skills/p/hooks/hooks.json", {"hooks": {"Stop": []}}, "in `hooks`"),
        (".claude/skills/p/agents/x.md", "---\nname: x\n---\n", "allows all"),
        (".claude/skills/p/.mcp.json", {"mcpServers": {"x": {"command": "x"}}}, "`mcpServers`"),
        # Only an agent with no `tools` line gets every tool: one with an empty list gets none.
        (".claude/agents/one.md", "---\nname: one\n---\n", "so it allows all"),
        (".claude/agents/one.md", "---\nname: one\ntools: []\n---\n", None),
        (".claude/agents/one.md", "---\nname: one\ntools: ''\n---\n", None),
        # Nothing of these allows more.
        (
            ".claude/agents/one.md",
            "---\nname: one\ndescription: Two.\ntools: [Read]\n---\n\nMore.\n",
            None,
        ),
        (".claude/skills/b/SKILL.md", "---\nname: b\n---\n", None),
        (".claude/commands/c.md", "Do it.\n", None),
    ],
)
def test_claude_code_s_description_shows_where_a_change_allows_more(
    claude_code: GitRepo, monkeypatch: pytest.MonkeyPatch, path: str, text: Any, said: str | None
) -> None:
    monkeypatch.chdir(claude_code.root)
    claude_code.git("checkout", "-q", "-B", "work", "origin/main")
    claude_code.commit("a change", {path: text if isinstance(text, str) else json.dumps(text)})
    answer = document_of(
        invoke("delegation", "levels", "--base", "main", "--head", "work", "--json")
    )
    found = [each for each in answer["change"]["holds"] if each["sign"] == "harness"]
    assert [each["read"] for each in found] == ([] if said is None else [True])
    assert said is None or any(f"{path} " in each and said in each for each in found[0]["what"])
