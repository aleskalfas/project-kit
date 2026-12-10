"""Git repositories in which two changes made at once may clash, for the tests of
project-management's check of clashes between changes
([project-management:DEC-090-clashes-caught-before-review]) and of the commands that
make it."""

from __future__ import annotations

import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path

T0 = datetime(2026, 12, 3, 10, 0, tzinfo=UTC)
LINES = "".join(f"line {n}\n" for n in range(1, 11))


class Repo:
    """A repository whose `main` holds `a.txt` and `b.txt`, ten lines each."""

    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        self.git("config", "commit.gpgsign", "false")
        # No hook of the machine's runs on a commit the test makes.
        self.git("config", "core.hooksPath", os.devnull)
        self.write({"a.txt": LINES, "b.txt": LINES})
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")

    def git(self, *args: str, date: datetime | None = None) -> str:
        env = None
        if date is not None:
            stamp = date.isoformat()
            env = {**os.environ, "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}
        proc = subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, text=True, check=True, env=env
        )
        return proc.stdout.strip()

    def write(self, files: dict[str, str]) -> None:
        for name, text in files.items():
            (self.root / name).write_text(text, encoding="utf-8")

    def edit(self, branch: str, path: str, line: int, words: str, *, start: str = "main") -> str:
        """Commit on ``branch`` (made from ``start`` where new) ``path`` with line
        ``line`` replaced by ``words``; the new head."""
        if branch not in self.git("branch", "--list", branch):
            self.git("branch", branch, start)
        self.git("checkout", "-q", branch)
        lines = (self.root / path).read_text(encoding="utf-8").splitlines(keepends=True)
        lines[line - 1] = f"{words}\n"
        self.write({path: "".join(lines)})
        self.git("commit", "-q", "-am", f"{branch}: {path} line {line}")
        head = self.git("rev-parse", "HEAD")
        self.git("checkout", "-q", "main")
        return head

    def tip(self) -> str:
        return self.git("rev-parse", "main")
