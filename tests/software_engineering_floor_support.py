"""What the tests of software-engineering's floor of checks share: the check run as a process
over an adopter, and a Python environment for its Python bundle (software-engineering
DEC-005)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.adopter_repo import AdopterRepo

#: software-engineering's folder in an adopter, relative to its root.
SE_REL = Path(".pkit") / "capabilities" / "software-engineering"


def run_check(
    repo: AdopterRepo, *args: str, environment: Path | None = None
) -> tuple[int, dict[str, Any], str]:
    """Run the floor's check as a process with `--json`, `environment` named as the active
    one where given; its exit code, its document and its standard error."""
    env = {**os.environ}
    env.pop("PKIT_OFFLINE", None)
    env.pop("VIRTUAL_ENV", None)
    if environment is not None:
        env["VIRTUAL_ENV"] = str(environment)
    proc = subprocess.run(
        [sys.executable, str(repo.root / SE_REL / "scripts" / "check.py"), *args, "--json"],
        cwd=repo.root,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    try:
        document = json.loads(proc.stdout)
    except ValueError:
        pytest.fail(f"no document: {proc.stdout}\n{proc.stderr}")
    return proc.returncode, document, proc.stderr


def python_environment(folder: Path) -> Path:
    """`folder`, laid out as a Python environment whose `bin/ruff` is the ruff beside this
    interpreter and whose `bin/python`, which runs the counter and the finder, is this
    interpreter."""
    ruff = Path(sys.executable).parent / "ruff"
    assert ruff.is_file(), "ruff is a development package of project-kit"
    (folder / "bin").mkdir()
    (folder / "bin" / "ruff").symlink_to(ruff)
    (folder / "bin" / "python").symlink_to(sys.executable)
    return folder
