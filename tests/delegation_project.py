"""A small project whose default branch holds a delegation setting (ADR-126).

It carries only what the reading needs of the backbone: the picker of an agent's
definition and the reader of its records, copied from this repository, and a few agents
of the project's own. A shared remote stands beside it, so its tip is one a merge may
rest on.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from tests.adopter_repo import GitRepo

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG = ".pkit/project/config.yaml"

#: The modules the picker is made of (ADR-087).
_MODULES = (".pkit/agents/definition_source.py", ".pkit/lifecycle/capability_records.py")

#: The project's agents: `keeper` declares that it takes the delegate's role.
AGENTS = {
    "keeper": "---\nname: keeper\nreads:\n  records:\n    - COR-064\n    - COR-072\n---\n",
    "judge": "---\nname: judge\n---\n",
    "reader": "---\nname: reader\n---\n",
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


def on_this_machine(monkeypatch: pytest.MonkeyPatch, folder: Path) -> Path:
    """A person's configuration folder of the test's own, outside any pipeline."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(folder))
    monkeypatch.delenv("CI", raising=False)
    return folder / "pkit" / "delegation"


def project(folder: Path, config: str | None, *, remote: bool = True) -> GitRepo:
    """The project at `folder`/project, its config committed on `main` and pushed."""
    repo = GitRepo.init(folder / "project")
    for module in _MODULES:
        target = repo.root / module
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / module, target)
    agents = {f".pkit/agents/project/{name}.md": text for name, text in AGENTS.items()}
    repo.write({**FILES, **agents, ".pkit/manifest.yaml": "components: []\n", CONFIG: config})
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", "the project")
    if remote:
        bare = folder / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
        repo.git("remote", "add", "origin", str(bare))
        push(repo)
    return repo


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
