"""A small project whose default branch holds a delegation setting (ADR-126).

It carries only what the reading needs of the backbone, copied from this repository: the
readers of an agent's definition, its records, its tools and the overlay, and the schema
that marks the configuration's keys. Beside them stand a few agents of the project's own,
and one adapter, which describes the files its harness takes permissions from.
A shared remote stands beside the project, so its tip is one a merge may rest on.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from tests.adopter_repo import GitRepo
from tests.backbone_documents import document_of, invoke

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG = ".pkit/project/config.yaml"

#: The configuration's schema, whose marks say which keys' every change a person sees.
SCHEMA = ".pkit/schemas/backbone/config.schema.json"

#: What the readings load or read from the project's own tree.
_BACKBONE = (
    ".pkit/agents/definition_source.py",
    ".pkit/agents/overlay_values.py",
    ".pkit/agents/tool_access.py",
    ".pkit/lifecycle/capability_records.py",
    SCHEMA,
)

#: The project's agents: `keeper` declares that it takes the delegate's role.
AGENTS = {
    "keeper": "---\nname: keeper\nreads:\n  records:\n    - COR-064\n    - COR-072\n---\n",
    "judge": "---\nname: judge\n---\n",
    "reader": "---\nname: reader\n---\n",
}

MANIFEST = ".pkit/manifest.yaml"
#: The registry, holding the one adapter.
COMPONENTS = """\
components:
  - {kind: adapter, name: acme, manifest: .pkit/adapters/acme/project/manifest.yaml}
"""
DESCRIPTION = ".pkit/adapters/acme/harness-permissions.json"
#: What the adapter's harness takes permissions from: its settings, and the agents it runs.
DESCRIBED: dict[str, Any] = {
    "schema_version": 1,
    "files": [
        {
            "file": ".acme/settings.json",
            "allow": ["permissions.allow"],
            "ask": ["permissions.ask"],
            "deny": ["permissions.deny"],
            "counts": ["*"],
        },
        {"file": ".acme/agents/**/*.md", "allow": ["tools"], "unlisted_allowed": True},
    ],
}

#: A setting that hands on all this build can: each condition of a merge that rests on
#: the setting holds.
LAND = """\
delegation:
  level: land
  areas:
    payments:
      paths: ["src/payments/**"]
      level: ask
    notes:
      paths: ["notes/**"]
      level: answer
  tests: ["tests/**"]
  packages:
    - file: pyproject.toml
      keys: [project.dependencies]
  declaration:
    delegate: keeper
    merge-publishes: [VERSION]
    reviewers:
      merge: [judge, reader]
"""

FILES = {
    "src/app.py": "app = 1\n",
    "src/payments/pay.py": "pay = 1\n",
    "notes/one.md": "# One\n",
    "tests/test_app.py": "def test_app(): ...\n",
    "pyproject.toml": '[project]\ndependencies = ["click"]\n',
    "VERSION": "1.0.0\n",
}


def project(folder: Path, config: str | None, *, remote: bool = True) -> GitRepo:
    """The project at `folder`/project, its config committed on `main` and pushed."""
    repo = GitRepo.init(folder / "project")
    for path in _BACKBONE:
        target = repo.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / path, target)
    agents = {f".pkit/agents/project/{name}.md": text for name, text in AGENTS.items()}
    backbone = {MANIFEST: COMPONENTS, DESCRIPTION: json.dumps(DESCRIBED), CONFIG: config}
    repo.write({**FILES, **agents, **backbone})
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", "the project")
    if remote:
        bare = folder / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
        repo.git("remote", "add", "origin", f"../{bare.name}")  # so a copy has its own
        push(repo)
    return repo


def copied(built: GitRepo, folder: Path) -> GitRepo:
    """A copy of a project one test built, with its remote, for another to change. Building
    one takes a dozen runs of git, and copying it takes none."""
    shutil.copytree(
        built.root.parent,
        folder,
        symlinks=True,
        ignore=shutil.ignore_patterns("__pycache__"),
        dirs_exist_ok=True,
    )
    return GitRepo(folder / built.root.name)


def push(repo: GitRepo) -> str:
    """The project's `main` as its remote's tip, fetched."""
    repo.git("push", "-q", "origin", "main")
    repo.git("fetch", "-q", "origin")
    return repo.head()


def worktree(repo: GitRepo, name: str) -> GitRepo:
    """A linked worktree beside the project, on a branch of its own from `main`."""
    folder = repo.root.parent / name
    repo.git("worktree", "add", "-q", "-b", name, str(folder), "main")
    return GitRepo(folder)


def change_answered(repo: GitRepo, head: str | None = None) -> dict[str, Any]:
    """The answer for the change `head` holds, HEAD unless named, judged in a checkout of
    the tip, as a component that merges judges it. HEAD is on `main` before and after."""
    head, tip = head or repo.head(), repo.git("rev-parse", "origin/main").stdout.strip()
    repo.git("checkout", "-q", "--detach", tip)
    named = ("--base", "main", "--head", head, "--host-tip", tip)
    answer = document_of(invoke("delegation", "levels", *named, "--json"))
    repo.git("checkout", "-q", "main")
    return answer["change"]


def signs_found(signs: list[dict[str, Any]]) -> dict[str, str]:
    """Each sign read, with what it found."""
    return {each["sign"]: "; ".join(each["what"]) for each in signs if each["read"]}


def signs_unread(signs: list[dict[str, Any]]) -> dict[str, str]:
    """Each sign that could not be read, with what the answer says of it."""
    return {each["sign"]: each["says"] for each in signs if not each["read"]}
