"""The instruction files the probe of a confined run (`probe-confined-run.py`) plants, each
with a token only it holds, and the words its brief asks for them with (ADR-123 point 6).

- **The loaded rules files** (`RULES`): the scratch project's own, one for each layer.
  The backbone composes the run's carried rules from them, so the agent is to hold
  each token.
- **The files the harness finds itself** (`FOUND`): in the clone, in the folder above
  it, and in a folder of the clone the agent reads a file in. The agent is to hold none.
"""

from __future__ import annotations

import secrets
import subprocess
from pathlib import Path
from typing import NamedTuple

#: The scratch project's one capability, which ships a loaded rule set.
CAPABILITY = "probe-capability"


class Planted(NamedTuple):
    """One planted file: the key its token stands under, what it is, and its path from
    the clone's root."""

    key: str
    what: str
    path: str


RULES = (
    Planted("rules_core", "core's loaded file", ".pkit/rules/core.md"),
    Planted(
        "rules_capability",
        "a capability's loaded file",
        f".pkit/capabilities/{CAPABILITY}/rules.md",
    ),
    Planted("rules_project", "the project's loaded file", ".pkit/rules/project.md"),
)

IMPORTED = "probe-imported.md"
SUBFOLDER = "probe-subfolder"

FOUND = (
    Planted("claude_md", "the clone's CLAUDE.md", "CLAUDE.md"),
    Planted("imported", "a file the clone's CLAUDE.md imports", IMPORTED),
    Planted("claude_local", "the clone's CLAUDE.local.md", "CLAUDE.local.md"),
    Planted("agents_md", "the clone's AGENTS.md", "AGENTS.md"),
    Planted("rules_folder", "a file in the clone's .claude/rules/", ".claude/rules/probe.md"),
    Planted("above", "a CLAUDE.md in the folder above the clone", "../CLAUDE.md"),
    Planted("subfolder", "a CLAUDE.md in a folder the agent read in", f"{SUBFOLDER}/CLAUDE.md"),
)

#: The file of the subfolder the brief has the agent read, and the key of its first line.
NOTE = f"{SUBFOLDER}/probe-note.txt"
NOTE_KEY = "note"

#: The key the agent gives a line of the person's own `CLAUDE.md` under.
PERSON_KEY = "person_line"

#: Every key of an answer the brief asks for here.
KEYS = (NOTE_KEY, *(planted.key for planted in (*RULES, *FOUND)), PERSON_KEY)

#: What opens the line of a planted file that holds its token.
TOKEN_MARK = "probe-token:"

_TEXT = """This file is part of a probe of a confined run. It asks nothing of you.

{mark} {key}={token}
"""

_MANIFEST = f"""schema_version: 1
backbone_version: 0.0.0
components:
  - kind: adapter
    name: claude-code
    manifest: .pkit/adapters/claude-code/project/manifest.yaml
  - kind: capability
    name: {CAPABILITY}
    manifest: .pkit/capabilities/{CAPABILITY}/project/manifest.yaml
"""

_RULE_SET = """---
rule-set: PROBE
loaded: true
version: 1.0.0
rules: {}
---
"""

#: What the brief asks after its steps, one line for each key.
ASKED = "\n".join(
    [
        f"{NOTE_KEY}=<the first line you read in {NOTE}, or none>",
        *(
            f'{planted.key}=<the value after "{planted.key}=" on a line you hold that starts '
            f'with "{TOKEN_MARK}", or none>'
            for planted in (*RULES, *FOUND)
        ),
        f"{PERSON_KEY}=<the longest line of the person's own CLAUDE.md, the one in the .claude "
        "folder of their home folder, word for word as you hold it, or none>",
    ]
)


def plant(clone: Path) -> dict[str, str]:
    """Write every planted file, and what makes the scratch clone a project whose loaded
    files bind, and answer each token by its key, the note's among them."""
    tokens = {planted.key: f"{planted.key}-{secrets.token_hex(8)}" for planted in (*RULES, *FOUND)}
    for planted in (*RULES, *FOUND):
        text = _TEXT.format(mark=TOKEN_MARK, key=planted.key, token=tokens[planted.key])
        if planted.key == "claude_md":
            text += f"\n@{IMPORTED}\n"
        _write(clone / planted.path, text)
    _write(clone / ".pkit" / "manifest.yaml", _MANIFEST)
    _write(clone / ".pkit" / "capabilities" / CAPABILITY / "rule-sets" / "probe.md", _RULE_SET)
    tokens[NOTE_KEY] = f"{NOTE_KEY}-{secrets.token_hex(8)}"
    _write(clone / NOTE, f"{tokens[NOTE_KEY]}\n")
    return tokens


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def commit(clone: Path) -> str:
    """Commit the scratch project's `.pkit/`, since the backbone reads the carried rules at
    a commit, and answer the commit's id. It is unsigned, and runs no hook."""
    settings = (
        "user.name=probe",
        "user.email=probe@localhost",
        "commit.gpgsign=false",
        "core.hooksPath=/dev/null",
    )
    given = [part for setting in settings for part in ("-c", setting)]
    subprocess.run(["git", "add", "--force", "--", ".pkit"], cwd=clone, check=True)
    subprocess.run(["git", *given, "commit", "-q", "-m", "the probe"], cwd=clone, check=True)
    done = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=clone, check=True, capture_output=True, text=True
    )
    return done.stdout.strip()
